--[[
	PanelKit (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Peças em comum dos painéis grandes (Base e Ferro-Velho), para os dois terem a mesma cara:
	  • PanelKit.Init(playerGui, toast)  - cria o ScreenGui dos painéis e guarda a função de aviso do ClientMain
	  • PanelKit.Shell(opts)             - a tela escurece (toque fecha) + a janela "Calçadão" (Toy.Build): faixa com o título, o desenho que sai
	                                       dela e o X + Esc; só uma janela por vez. A cor e o desenho vêm do Config.UI.Kit.Windows pelo Name (ou de
	                                       Color e Icon). Fecha descendo em
	                                       Config.UI.Motion.CloseTime (sem receber toque; abrir outra termina na hora). No controle, começa no botão
	                                       "Primary" e volta para quem abriu
	  • PanelKit.Adopt(nome, tela, fechar) - uma tela que não é do Shell (a roda de danças) entra na mesma fila: abrir outra janela fecha ela, e o Esc
	                                       e o B também. Devolve a função que ela chama quando fecha. PanelKit.Choose(botão): no controle, escolhe
	  • PanelKit.Plate(...)              - o quadro colorido com os raios de gibi; PanelKit.Sticker(...): o desenho solto por cima dele
	  • PanelKit.Face(...)               - o retrato de uma pessoa, redondo ou de canto redondo
	  • PanelKit.Chip(...)               - "pílula" com ícone/legenda e valor
	  • PanelKit.Style(botão, texto, "green"|"gray", texto) - cor e texto de um botão de compra
	  • PanelKit.Buy(botão, tipo, id, snapshot) - confere igual ao servidor (PurchaseRules), chama Buy:InvokeServer sem duplicar; devolve true se comprou
	  • PanelKit.Stage(área, modelo, giro) - a peça 3D girando no quadro
	  • PanelKit.Inside(parte, posição)  - teste de caixa no espaço local da parte (igual ao do servidor)
	O servidor decide tudo: aqui só pedimos e mostramos a resposta.
]]

local ContextActionService = game:GetService("ContextActionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local Format = require(Shared:WaitForChild("Format"))
local Locale = require(Shared:WaitForChild("Locale"))
local PurchaseRules = require(Shared:WaitForChild("PurchaseRules"))

local UI = require(script.Parent:WaitForChild("UIKit"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local Toy = require(script.Parent:WaitForChild("Toy"))

local C = UI.Colors
local P = Config.UI.Panel
local Kit = Config.UI.Kit

local UISound = require(script.Parent:WaitForChild("UISound"))
local Rules = require(Shared:WaitForChild("MotionRules"))
local GuiService = game:GetService("GuiService")
local Input = game:GetService("UserInputService")
local Tweens = game:GetService("TweenService")
local PanelKit = {}
local closing: TextButton? = nil
local lastBuy: number? = nil

local host: ScreenGui? = nil
local toastFn: ((string, string?) -> ())? = nil
local buyRemote: RemoteFunction? = nil
local pending = false -- uma compra no ar por vez (sem compra dupla por clique duplo)
local current: { Close: () -> () }? = nil

-- quem quer saber que uma compra vai ser pedida (BaseUp): recebe (tipo, id, state) e devolve uma função que ouve se deu certo
PanelKit.OnBuy = nil :: ((string, string?, any) -> ((boolean) -> ())?)?

function PanelKit.Init(playerGui: Instance, toast: (string, string?) -> ())
	toastFn = toast
	buyRemote = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Buy") :: RemoteFunction
	host = UI.create("ScreenGui", {
		Name = "AvenidaPanels",
		ResetOnSpawn = false,
		IgnoreGuiInset = true,
		DisplayOrder = P.DisplayOrder,
		ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
		Parent = playerGui,
	})
end

function PanelKit.Toast(key: string, kind: string?, args: { [string]: any }?)
	if toastFn then
		toastFn(Locale.T(key, args), kind or "bad")
	end
end

function PanelKit.Money(n: number): string
	return "$" .. Format.Short(n)
end

function PanelKit.Full(n: number): string
	return Format.Number(math.floor(n + 0.5), 0, if Locale.Language() == "pt" then "." else ",")
end

function PanelKit.IsOpen(): boolean
	return current ~= nil
end

function PanelKit.CloseCurrent()
	if current then
		current.Close()
	end
end

function PanelKit.Adopt(name: string, root: GuiObject, close: () -> ()): () -> ()
	PanelKit.CloseCurrent()
	local opener, action, handle = GuiService.SelectedObject, "AvenidaClose" .. name, { Close = close }
	current = handle
	ContextActionService:BindActionAtPriority(action, function(_, state)
		if state == Enum.UserInputState.Begin then
			close()
		end
		return Enum.ContextActionResult.Pass
	end, false, Enum.ContextActionPriority.High.Value, Enum.KeyCode.Escape, Enum.KeyCode.ButtonB)
	return function()
		ContextActionService:UnbindAction(action)
		if current == handle then
			current = nil
		end
		local chosen = GuiService.SelectedObject
		if chosen and chosen:IsDescendantOf(root) then
			GuiService.SelectedObject = if opener and opener.Parent then opener else nil
		end
	end
end

function PanelKit.Choose(button: GuiObject)
	if Input.PreferredInput == Enum.PreferredInput.Gamepad or GuiService:IsTenFootInterface() then
		GuiService.SelectedObject = button
	end
end

function PanelKit.RootPart(): BasePart?
	local character = Players.LocalPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") then
		return root
	end
	return nil
end

function PanelKit.Inside(part: BasePart, position: Vector3): boolean
	local rel = part.CFrame:PointToObjectSpace(position)
	local half = part.Size / 2
	return math.abs(rel.X) <= half.X and math.abs(rel.Y) <= half.Y and math.abs(rel.Z) <= half.Z
end

---------------------------------------------------------------------
-- Painel: fundo, janela, cabeçalho, X, Esc
---------------------------------------------------------------------
export type PanelShell = {
	Panel: Frame,
	Band: Frame, -- a faixa do cabeçalho: o detalhe de cada janela vai em cima dela (o ZIndex dela é 5, o do título 7, o do desenho 8 e o do X 9)
	Body: Frame, -- o miolo, onde a tela põe o conteúdo
	Room: () -> (number, number), -- a largura e a altura do miolo, em pixels de referência
	Fitted: BindableEvent, -- dispara quando o miolo muda de tamanho (girou o celular)
	Close: () -> (),
}

-- opts: Name, Width, Height, Title, OnClose, TallHeight (altura com o celular em pé); Color (a cor da faixa) e Icon (o desenho, no AssetIds), quando não são
-- os do Config.UI.Kit.Windows. Theme e HeaderColor são o jeito antigo de pedir a cor: valem para a janela que não está na lista
function PanelKit.Shell(opts: { [string]: any }): PanelShell
	assert(host, "PanelKit.Init não foi chamado")
	PanelKit.CloseCurrent()
	if closing then
		closing:Destroy()
		closing = nil
	end
	local opener = GuiService.SelectedObject
	UISound.Play("UiOpen")

	local scrim = UI.create("TextButton", {
		Name = opts.Name .. "Scrim",
		Selectable = false,
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = C.Shadow,
		BackgroundTransparency = if UI.lessMotion() then 1 - P.ScrimOpacity else 1,
		AutoButtonColor = false,
		Text = "",
		ZIndex = 1,
		Parent = host,
	})

	local panel = UI.create("Frame", {
		Name = opts.Name,
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.fromOffset(opts.Width, opts.Height),
		Skin = false, -- quem veste o painel é o Toy
		Active = true, -- tocar dentro do painel não fecha (nem passa para o fundo)
		SelectionGroup = true,
		ZIndex = 2,
		Parent = scrim,
	}, { UI.corner(P.Radius), UI.border(C.Ink, 5) })
	UI.autoScale(panel)
	local own = Kit.Windows[opts.Name]
	local color, icon = opts.Color or (if own then Color3.fromHex(own[1]) else opts.HeaderColor), opts.Icon
	for i = 2, if own and not icon then #own else 0 do
		if (AssetIds[own[i]] or "") ~= "" then
			icon = own[i]
			break
		end
	end
	local fit, _, band, art = Toy.Build(panel, opts.Theme or "caixa", opts.Title, color, icon)
	local body = UI.create("Frame", { Name = "Body", BackgroundTransparency = 1, ZIndex = 6, Parent = panel })
	local fitted = UI.create("BindableEvent", { Name = "Fitted", Parent = panel })
	local room: Toy.Room
	local aspect = UI.aspect(opts.Width / opts.Height)
	aspect.Parent = panel

	-- no celular deitado a janela para antes da beira da tela; o que não couber rola dentro dela
	local function resize()
		local scale = UI.currentScale()
		local view = UI.viewport()
		local tall = if view.Y > view.X then opts.TallHeight or opts.Height else opts.Height
		local w = math.min(opts.Width, math.floor(P.MaxWidthFrac * view.X / scale))
		local h = math.min(tall, math.floor(P.MaxHeightFrac * view.Y / scale))
		panel.Position, panel.Size = UDim2.new(0.5, 0, 0.5, math.floor((opts.Low or P.Low) * scale)), UDim2.fromOffset(w, h)
		aspect.AspectRatio = w / h
		room = fit(w, h)
		body.Position, body.Size = UDim2.fromOffset(room.X, room.Y), UDim2.fromOffset(room.W, room.H)
		fitted:Fire()
	end
	resize()
	local viewportConn: RBXScriptConnection? = nil
	local camera = workspace.CurrentCamera
	if camera then
		viewportConn = camera:GetPropertyChangedSignal("ViewportSize"):Connect(resize)
	end

	local closed = false
	local actionName = "AvenidaClose" .. opts.Name
	local handle: any = {}
	local function close()
		if closed then
			return
		end
		closed = true
		ContextActionService:UnbindAction(actionName)
		if viewportConn then
			viewportConn:Disconnect()
		end
		if current == handle then
			current = nil
		end
		scrim.Interactable = false
		for _, child in scrim:GetDescendants() do
			if child:IsA("GuiButton") then
				child.Selectable = false
				child.Interactable = false
			end
		end
		if GuiService.SelectedObject and GuiService.SelectedObject:IsDescendantOf(scrim) then
			GuiService.SelectedObject = if opener and opener.Parent then opener else nil
		end
		UISound.Play("UiClose")
		if UI.lessMotion() then
			scrim:Destroy()
		else
			closing = scrim
			local duration = Config.UI.Motion.CloseTime
			local info = TweenInfo.new(duration, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
			Tweens:Create(scrim, info, { BackgroundTransparency = 1 }):Play()
			Tweens:Create(panel, info, { Position = UDim2.fromScale(0.5, 1.55) }):Play()
			task.delay(duration, function()
				if closing == scrim then
					closing = nil
					scrim:Destroy()
				end
			end)
		end
		if opts.OnClose then
			opts.OnClose()
		end
	end
	handle.Close = close
	current = handle

	local cross = UI.cross({ AnchorPoint = Vector2.new(0.5, 0.5), Position = Toy.CloseAt(), ZIndex = 9, Parent = panel }, close)
	scrim.Activated:Connect(close)
	ContextActionService:BindActionAtPriority(actionName, function(_, state)
		if state == Enum.UserInputState.Begin then
			close()
		end
		return Enum.ContextActionResult.Pass -- o menu do Roblox ainda abre; só fechamos o painel
	end, false, Enum.ContextActionPriority.High.Value, Enum.KeyCode.Escape, Enum.KeyCode.ButtonB)

	-- a tela escurece, a janela cresce e, um instante depois, o desenho entra girando
	UI.popIn(panel)
	if not UI.lessMotion() then
		Tweens:Create(scrim, TweenInfo.new(Kit.Open.Scrim), { BackgroundTransparency = 1 - P.ScrimOpacity }):Play()
		if art then
			art.Rotation = Kit.Icon.Tilt - Kit.Icon.Spin
			UI.popIn(art, Kit.Icon.Delay)
			Tweens:Create(art, TweenInfo.new(0.3, Enum.EasingStyle.Back, Enum.EasingDirection.Out, 0, false, Kit.Icon.Delay), { Rotation = Kit.Icon.Tilt }):Play()
		end
	end
	task.defer(function()
		if not closed and (Input.PreferredInput == Enum.PreferredInput.Gamepad or GuiService:IsTenFootInterface()) then
			local primary = body:FindFirstChild("Primary", true)
			GuiService.SelectedObject = primary or body:FindFirstChildWhichIsA("GuiButton", true) or cross
		end
	end)
	return {
		Panel = panel, Band = band, Body = body, Fitted = fitted, Close = close,
		Room = function()
			return room.W, room.H
		end,
	}
end

---------------------------------------------------------------------
-- O quadro colorido com os raios de gibi, atrás de um desenho. Radius (16) = o canto; os raios têm o mesmo (o corte da moldura é reto)
---------------------------------------------------------------------
function PanelKit.Plate(parent: Instance, name: string, color: Color3, props: { [string]: any }): Frame
	local radius = props.Radius or 16
	props.Radius = nil
	props.Name, props.BackgroundColor3, props.ClipsDescendants, props.Parent = name, color, true, parent
	local frame = UI.create("Frame", props, { UI.corner(radius), UI.border(C.Ink, 3), UI.shine() })
	if AssetIds.kit_raios then
		UI.create("ImageLabel", {
			Name = "Rays", Position = UDim2.fromOffset(1, 1), Size = UDim2.new(1, -2, 1, -2), BackgroundTransparency = 1, Image = AssetIds.kit_raios,
			ImageTransparency = 0.72, ScaleType = Enum.ScaleType.Crop, ZIndex = props.ZIndex, Parent = frame,
		}, { UI.corner(radius) })
	end
	return frame
end

-- o desenho solto (sem quadro em volta), centrado em `center`: passa por cima da beirada do cartão, um pouco torto
-- a foto que o Roblox tem do boneco da pessoa; por baixo, o ladrãozinho, para quem a foto não chegou. radius = o canto (a metade do lado = redondo)
local BACKS = { "#BFE6FF", "#FFE2A8", "#CDF5C4", "#FFD0DF", "#DCD2FF", "#FFD6B8" }
function PanelKit.Face(parent: Instance, userId: number, position: UDim2, side: number, z: number, radius: number): Frame
	local frame = UI.create("Frame", {
		Name = "Face", Position = position, Size = UDim2.fromOffset(side, side), BackgroundColor3 = Color3.fromHex(BACKS[userId % #BACKS + 1]), Skin = false, ClipsDescendants = true, ZIndex = z, Parent = parent,
	}, { UI.corner(radius), UI.border(C.Ink, 3) })
	PanelKit.Sticker(frame, "Mask", "cara_3", UDim2.fromScale(0.5, 0.56), side * 0.9, z)
	UI.create("ImageLabel", { Name = "Photo", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Image = ("rbxthumb://type=AvatarHeadShot&id=%d&w=150&h=150"):format(userId), ZIndex = z + 1, Parent = frame }, { UI.corner(radius) })
	return frame
end

function PanelKit.Sticker(parent: Instance, name: string, image: string, center: UDim2, size: number, z: number, tilt: number?): ImageLabel
	return UI.create("ImageLabel", {
		Name = name, AnchorPoint = Vector2.new(0.5, 0.5), Position = center, Size = UDim2.fromOffset(size, size), Rotation = tilt or 0, BackgroundTransparency = 1,
		Image = AssetIds[image] or "", ScaleType = Enum.ScaleType.Fit, ZIndex = z, Parent = parent,
	})
end

---------------------------------------------------------------------
-- Pílula: ícone (ou rótulo) + legenda pequena + valor. Devolve o rótulo do valor.
---------------------------------------------------------------------
function PanelKit.Chip(parent: Instance, props: { [string]: any }, caption: string?, imageId: string?, iconText: string?): TextLabel
	props.BackgroundColor3 = props.BackgroundColor3 or C.Row
	local chip = UI.create("Frame", props, { UI.corner(12), UI.border(C.Dark, 2) })
	chip.Parent = parent
	local left = 8
	if iconText then
		UI.icon({
			Name = "Icon",
			Position = UDim2.fromOffset(8, 6),
			Size = UDim2.new(0, 32, 1, -12),
			ZIndex = props.ZIndex,
			StrokeThickness = 1.5,
			Parent = chip,
		}, imageId, iconText)
		left = 44
	end
	local captionH = if caption then 22 else 0 -- 12 pixels no celular
	if caption then
		UI.label({
			Name = "Caption",
			Position = UDim2.fromOffset(left, 3),
			Size = UDim2.new(1, -left - 8, 0, captionH),
			Text = caption,
			TextColor3 = C.TextSoft,
			TextXAlignment = Enum.TextXAlignment.Left,
			StrokeThickness = 1,
			ZIndex = props.ZIndex,
			Parent = chip,
		})
	end
	return UI.label({
		Name = "Value",
		Position = UDim2.fromOffset(left, 3 + captionH),
		Size = UDim2.new(1, -left - 8, 1, -6 - captionH),
		Text = "",
		TextXAlignment = Enum.TextXAlignment.Left,
		ZIndex = props.ZIndex,
		Parent = chip,
	})
end

---------------------------------------------------------------------
-- Botões de compra
---------------------------------------------------------------------
function PanelKit.Style(btn: TextButton, txt: TextLabel, state: string, text: string)
	btn.BackgroundColor3 = if state == "green" then C.Buy else C.Off
	btn:SetAttribute("ActionText", text)
	txt.Text = if btn:GetAttribute("Busy") then Locale.T("UI_BUYING") else text
	btn:SetAttribute("State", state)
	if not btn:GetAttribute("Busy") then
		btn.Active = true
		UI.fade(btn, 0)
	end
end

-- Pede a compra. Confere antes com as mesmas regras do servidor (PurchaseRules) e só chama o servidor se vale.
function PanelKit.Buy(btn: TextButton, kind: string, id: string?, snapshot: any): boolean
	if pending or not Rules.Allowed(os.clock(), lastBuy, Config.UI.Motion.BuyQuiet) or type(snapshot) ~= "table" or not buyRemote then
		return false
	end
	local valid, _, reason = PurchaseRules.Validate(snapshot, kind, id)
	if not valid then
		PanelKit.Toast(reason or "NO_MONEY", "bad")
		UI.shake(btn)
		return false
	end
	pending = true
	local caption = btn:FindFirstChildOfClass("TextLabel")
	if caption then
		btn:SetAttribute("ActionText", caption.Text)
		caption.Text = Locale.T("UI_BUYING")
	end
	btn:SetAttribute("Busy", true)
	btn.Active = false
	UI.fade(btn, 0.45)
	local remote = buyRemote :: RemoteFunction
	local listen = PanelKit.OnBuy
	local heard, after = false, nil
	if listen then
		heard, after = pcall(listen, kind, id, snapshot)
	end
	local called, ok, reasonKey = pcall(function()
		return remote:InvokeServer(kind, id)
	end)
	pending = false
	if heard and type(after) == "function" then
		pcall(after, called and ok == true)
	end
	lastBuy = os.clock()
	if caption and caption.Parent then
		caption.Text = btn:GetAttribute("ActionText")
	end
	btn:SetAttribute("Busy", nil)
	if btn.Parent then
		btn.Active = true
		UI.fade(btn, 0)
	end
	if called and ok == true then
		UISound.Play("UiBuy")
		local root = PanelKit.RootPart()
		if root and kind ~= "MintLook" then -- o visual da máquina é de graça: nada foi comprado
			Juice.MoneyPop(root, Locale.T("BOUGHT_POP"), C.Green)
		end
		if btn.Parent then
			UI.pulse(btn, 0.03)
		end
		return true
	elseif called and type(reasonKey) == "string" then
		UISound.Play("UiDeny")
		PanelKit.Toast(reasonKey, "bad")
	else
		PanelKit.Toast("BUY_ERROR", "bad")
	end
	return false
end

-- Rolagem padrão dos painéis: AutomaticCanvasSize = Y (o conteúdo manda no tamanho), barra fina
function PanelKit.Scroller(props: { [string]: any }, children: { Instance }?): ScrollingFrame
	props.BackgroundTransparency = 1
	props.BorderSizePixel = 0
	props.CanvasSize = UDim2.new()
	props.AutomaticCanvasSize = Enum.AutomaticSize.Y
	props.ScrollingDirection = Enum.ScrollingDirection.Y
	props.ScrollBarThickness = P.ScrollBar
	props.ScrollBarImageColor3 = C.TextSoft
	return UI.create("ScrollingFrame", props, children)
end

---------------------------------------------------------------------
-- Uma peça 3D girando num quadro (o Ferro-Velho e a LOJA): arrasta para virar; sozinha, balança de um lado para o outro (`spinning` = a pressa)
---------------------------------------------------------------------
function PanelKit.Stage(area: GuiObject, model: Model, spinning: number): ViewportFrame
	local view = UI.create("ViewportFrame", {
		Name = "Weapon",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Ambient = Color3.fromRGB(176, 176, 196),
		LightColor = C.Paper,
		LightDirection = Vector3.new(-0.5, -0.9, -1),
		Active = true,
		ZIndex = 6,
		Parent = area,
	})
	local fov = 30
	local camera = UI.create("Camera", { FieldOfView = fov, Parent = view })
	view.CurrentCamera = camera
	model.Parent = view
	-- a caixa sai nos eixos em que a arma foi desenhada (Y em pé, -Z para a frente), não nos da pega (um cilindro deitado)
	model.PrimaryPart = nil
	model.WorldPivot = CFrame.new(model.WorldPivot.Position)
	local center, size = model:GetBoundingBox()
	local fromCenter = center:ToObjectSpace(model:GetPivot())
	-- tacos, pé de cabra e estilingue ficam em pé, tombados; o que é comprido para a frente (chinelo, pistola) é visto de cima
	local tall = size.Y >= size.X and size.Y >= size.Z
	local wide = math.sqrt(size.X ^ 2 + size.Z ^ 2) -- a largura no pior ponto do giro
	-- a prancha (e o que mais for fino e comprido) fica atravessada na diagonal, mostrando a parte de cima: enche o quadro
	local flat = not tall and size.Y < wide * 0.35
	local slant = if flat then 0.5 else 0
	local lean = if tall then 0.62 elseif flat then 0.8 else 0.42
	local pose = if tall then CFrame.Angles(0, 0, -lean) else CFrame.Angles(0, 0, -slant) * CFrame.Angles(lean, 0, 0.12)
	local h = size.Y * math.cos(lean) + wide * math.sin(lean)
	local w = if tall then size.Y * math.sin(lean) + wide * math.cos(lean) else wide * math.cos(slant)
	local function frame()
		local px = view.AbsoluteSize
		local aspect = if px.Y > 0 then math.clamp(px.X / px.Y, 0.5, 2) else 1
		local half = math.tan(math.rad(fov / 2))
		-- de lado, o fim da peça que gira: perto da câmera ela parece maior, longe do meio ela passa da borda; esta é a menor distância que serve
		local distance = math.max(h / 2 / half + wide / 4, w / 2 * math.sqrt(1 + 1 / (half * aspect) ^ 2)) * 1.03
		camera.CFrame = CFrame.new(0, 0, distance)
	end
	-- o lado comprido de frente; sozinha, ela balança em volta dele (o arrasto escolhe outro meio)
	local home, clock = if size.Z > size.X then math.pi / 2 - 0.3 else 0.3, 0
	local yaw = home
	local function turn()
		model:PivotTo(pose * CFrame.Angles(0, yaw, 0) * fromCenter)
	end
	frame()
	turn()
	view:GetPropertyChangedSignal("AbsoluteSize"):Connect(frame)
	local drag: InputObject?, startX, startYaw = nil, 0, 0
	view.InputBegan:Connect(function(event: InputObject)
		if event.UserInputType == Enum.UserInputType.MouseButton1 or event.UserInputType == Enum.UserInputType.Touch then
			drag, startX, startYaw = event, event.Position.X, yaw
		end
	end)
	view.InputChanged:Connect(function(event: InputObject)
		if drag and (event == drag or event.UserInputType == Enum.UserInputType.MouseMovement) then
			yaw = startYaw + (event.Position.X - startX) * 0.025
			home, clock = yaw, 0
			turn()
		end
	end)
	view.InputEnded:Connect(function(event: InputObject)
		if event == drag or event.UserInputType == Enum.UserInputType.MouseButton1 then
			drag = nil
		end
	end)
	-- balança sozinha enquanto ninguém arrasta; para quando o cartão troca de peça ou a loja fecha
	if not UI.lessMotion() then
		local spin = RunService.RenderStepped:Connect(function(dt: number)
			if not drag then
				clock += dt * spinning
				yaw = home + math.sin(clock) * 0.6
				turn()
			end
		end)
		view.Destroying:Once(function()
			spin:Disconnect()
		end)
	end
	return view
end

return PanelKit
