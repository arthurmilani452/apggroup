--[[
	PanelKit (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Peças em comum dos painéis grandes (Base e Ferro-Velho), para os dois terem a mesma cara:
	  • PanelKit.Init(playerGui, toast)  - cria o ScreenGui dos painéis e guarda a função de aviso do ClientMain
	  • PanelKit.Shell(opts)             - fundo escuro (toque fecha) + painel azul-marinho + cabeçalho + botão X + Esc; só um painel por vez.
	                                       Fecha descendo em Config.UI.Motion.CloseTime (sem receber toque; abrir outro termina na
	                                       hora). No controle, começa no botão "Primary" e volta para quem abriu
	  • PanelKit.Plate(...)              - o quadro colorido com os raios de gibi; PanelKit.Sticker(...): o desenho solto por cima dele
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
local TextService = game:GetService("TextService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local Format = require(Shared:WaitForChild("Format"))
local Locale = require(Shared:WaitForChild("Locale"))
local PurchaseRules = require(Shared:WaitForChild("PurchaseRules"))

local UI = require(script.Parent:WaitForChild("UIKit"))
local Juice = require(script.Parent:WaitForChild("Juice"))

local C = UI.Colors
local P = Config.UI.Panel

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

function PanelKit.CloseCurrent()
	if current then
		current.Close()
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
-- a moldura do celular: o painel vira a capinha, com a tela dentro. Deitado, a câmera fica na esquerda; em pé, em cima.
-- Devolve a tela, a função que a arruma e o raio dos cantos dela
local function phoneCase(panel: Frame, S: { [string]: any }): (Frame, (boolean) -> (), number)
	panel.BackgroundColor3 = C.Ink;
	(panel:FindFirstChildOfClass("UICorner") :: UICorner).CornerRadius = UDim.new(0, S.Radius)
	local rim = panel:FindFirstChildOfClass("UIStroke") :: UIStroke
	rim.Color, rim.Thickness = C.Before, 3
	rim.Name = "Case"
	local radius = S.Radius - S.Bezel
	local face = UI.create("Frame", { Name = "Face", BackgroundColor3 = C.Night, ZIndex = 2, Parent = panel }, { UI.corner(radius) })
	local function dot(name: string, color: Color3): Frame
		return UI.create("Frame", { Name = name, AnchorPoint = Vector2.new(0.5, 0.5), BackgroundColor3 = color, ZIndex = 3, Parent = panel }, { UI.corner(99) })
	end
	local lens, speaker, home = dot("Lens", C.Before), dot("Speaker", C.Row), dot("Home", C.Before)
	return face, function(tall: boolean)
		local short, long = S.Bezel, S.BezelLong
		local x, y = if tall then short else long, if tall then long else short
		face.Position, face.Size = UDim2.fromOffset(x, y), UDim2.new(1, -2 * x, 1, -2 * y)
		local function at(part: Frame, side: number, along: number, length: number, width: number)
			local far = if side == 0 then long / 2 else -long / 2
			part.Position = if tall then UDim2.new(0.5, along, side, far) else UDim2.new(side, far, 0.5, along)
			part.Size = if tall then UDim2.fromOffset(length, width) else UDim2.fromOffset(width, length)
		end
		at(lens, 0, -64, 13, 13)
		at(speaker, 0, 0, 84, 7)
		at(home, 1, 0, 120, 6)
	end, radius
end

export type PanelShell = {
	Panel: Frame,
	Body: Frame,
	Header: Frame,
	Close: () -> (),
}

-- opts: Name, Width, Height, Title, HeaderColor (a plaquinha do título), OnClose, TallHeight (altura com o celular em pé),
-- Phone (= Config.UI.Phone): o painel vira um aparelho de celular (moldura grossa, câmera e botões do lado) e a tela fica dentro dele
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
		BackgroundTransparency = 1 - P.ScrimOpacity,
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
		BackgroundColor3 = C.Night,
		Skin = false, -- o contorno do kit entra embaixo, depois que se sabe se é o celular
		Active = true, -- tocar dentro do painel não fecha (nem passa para o fundo)
		SelectionGroup = true,
		ZIndex = 2,
		Parent = scrim,
	}, { UI.corner(P.Radius), UI.border(C.Ink, 5) })
	UI.autoScale(panel)
	local radius = P.Radius
	local face, placeCase = panel, nil
	if opts.Phone then
		face, placeCase, radius = phoneCase(panel, opts.Phone)
	else
		UI.dress(panel, { Kind = "painel", Top = 6 }) -- por cima do cabeçalho, para esconder os cantos retos
	end
	-- a retícula de quadrinho sobe do chão do painel
	if AssetIds.kit_pontos then
		UI.create("ImageLabel", {
			Name = "Halftone", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -3), Size = UDim2.new(1, -6, 0, 156), BackgroundTransparency = 1, Image = AssetIds.kit_pontos,
			ImageColor3 = C.Picked, ImageTransparency = 0.6, ScaleType = Enum.ScaleType.Tile, TileSize = UDim2.fromOffset(40, 156), ZIndex = 2, Parent = face,
		}, { UI.corner(radius) })
	end
	local aspect = UI.aspect(opts.Width / opts.Height)
	aspect.Parent = panel

	-- no celular deitado o painel usa até 96% da altura (e da largura); o resto rola dentro dele
	local function resize()
		local scale = UI.currentScale()
		local view = UI.viewport()
		local tall = if view.Y > view.X then opts.TallHeight or opts.Height else opts.Height
		local w = math.min(opts.Width, math.floor(P.MaxHeightFrac * view.X / scale))
		local h = math.min(tall, math.floor(P.MaxHeightFrac * view.Y / scale))
		panel.Size = UDim2.fromOffset(w, h)
		aspect.AspectRatio = w / h
		if placeCase then
			placeCase(h > w)
		end
	end
	resize()
	local viewportConn: RBXScriptConnection? = nil
	local camera = workspace.CurrentCamera
	if camera then
		viewportConn = camera:GetPropertyChangedSignal("ViewportSize"):Connect(resize)
	end

	local header = UI.create("Frame", {
		Name = "Header",
		Size = UDim2.new(1, 0, 0, P.HeaderH),
		BackgroundColor3 = C.NightRow,
		ZIndex = 3,
		Parent = face,
	}, { UI.corner(radius) })
	-- tapa os cantos de baixo do cabeçalho (só os de cima ficam redondos)
	UI.create("Frame", {
		Name = "HeaderFill",
		Position = UDim2.new(0, 0, 1, -radius),
		Size = UDim2.new(1, 0, 0, radius),
		BackgroundColor3 = C.NightRow,
		BorderSizePixel = 0,
		ZIndex = 3,
		Parent = header,
	})
	-- o título numa plaquinha torta, na cor do painel, que passa um pouco para fora do contorno (no celular ela fica dentro da tela)
	local wide = TextService:GetTextSize(opts.Title, P.TitleSize, UI.TitleFont, Vector2.new(4000, 200)).X
	local plate = UI.create("Frame", {
		Name = "TitlePlate",
		Position = UDim2.fromOffset(P.Pad, if opts.Phone then 7 else -9),
		Size = UDim2.fromOffset(math.min(wide, opts.TitleWidth or 280) + 40, P.HeaderH - 6),
		Rotation = -1.6,
		BackgroundColor3 = opts.HeaderColor,
		Skin = { Button = true },
		ZIndex = 8,
		Parent = face,
	}, { UI.corner(12), UI.border(C.Ink, 4) })
	UI.label({
		Name = "Title",
		Position = UDim2.fromOffset(18, 6),
		Size = UDim2.new(1, -36, 1, -17),
		Text = opts.Title,
		Font = UI.TitleFont,
		TextColor3 = if opts.HeaderColor == C.Action then C.Ink else C.White,
		StrokeThickness = if opts.HeaderColor == C.Action then 0 else 3,
		ZIndex = 9,
		Parent = plate,
	})

	local body = UI.create("Frame", {
		Name = "Body",
		Position = UDim2.fromOffset(P.Pad, P.HeaderH + P.Pad),
		Size = UDim2.new(1, -2 * P.Pad, 1, -(P.HeaderH + 2 * P.Pad)),
		BackgroundTransparency = 1,
		ZIndex = 3,
		Parent = face,
	})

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

	local closeButton = UI.button({
		Name = "CloseButton",
		AnchorPoint = Vector2.new(1, 0.5),
		Position = UDim2.new(1, -12, 0.5, 0),
		Size = UDim2.fromOffset(P.CloseSize, P.CloseSize),
		BackgroundColor3 = C.Danger,
		ZIndex = 5,
		Parent = header,
	}, "X", close)
	closeButton:SetAttribute("PressSound", "") -- fechar já tem o som dele
	scrim.Activated:Connect(close)
	ContextActionService:BindActionAtPriority(actionName, function(_, state)
		if state == Enum.UserInputState.Begin then
			close()
		end
		return Enum.ContextActionResult.Pass -- o menu do Roblox ainda abre; só fechamos o painel
	end, false, Enum.ContextActionPriority.High.Value, Enum.KeyCode.Escape, Enum.KeyCode.ButtonB)

	UI.popIn(panel)
	task.defer(function()
		if not closed and (Input.PreferredInput == Enum.PreferredInput.Gamepad or GuiService:IsTenFootInterface()) then
			local primary = body:FindFirstChild("Primary", true)
			GuiService.SelectedObject = primary or body:FindFirstChildWhichIsA("GuiButton", true) or closeButton
		end
	end)
	return { Panel = panel, Body = body, Header = header, Close = close }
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
	btn.BackgroundColor3 = if state == "green" then C.Buy else C.Gray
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
	local called, ok, reasonKey = pcall(function()
		return remote:InvokeServer(kind, id)
	end)
	pending = false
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
		if root then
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
-- Uma peça 3D girando num quadro (o Ferro-Velho e a LOJA): arrasta para virar; sozinha, gira `spinning` radianos por segundo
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
	local lean = if tall then 0.62 else 0.42
	local pose = if tall then CFrame.Angles(0, 0, -lean) else CFrame.Angles(lean, 0, 0.12)
	local wide = math.sqrt(size.X ^ 2 + size.Z ^ 2) -- a largura no pior ponto do giro
	local h = size.Y * math.cos(lean) + wide * math.sin(lean)
	local w = if tall then size.Y * math.sin(lean) + wide * math.cos(lean) else wide
	local function frame()
		local px = view.AbsoluteSize
		local aspect = if px.Y > 0 then math.clamp(px.X / px.Y, 0.5, 2) else 1
		local distance = math.max(h, w / aspect) / 2 / math.tan(math.rad(fov / 2)) * 1.05 + wide / 2
		camera.CFrame = CFrame.new(0, 0, distance)
	end
	local yaw = 0.7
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
			turn()
		end
	end)
	view.InputEnded:Connect(function(event: InputObject)
		if event == drag or event.UserInputType == Enum.UserInputType.MouseButton1 then
			drag = nil
		end
	end)
	-- gira devagar sozinha enquanto ninguém arrasta; para quando o cartão troca de peça ou a loja fecha
	if not UI.lessMotion() then
		local spin = RunService.RenderStepped:Connect(function(dt: number)
			if not drag then
				yaw += spinning * dt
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
