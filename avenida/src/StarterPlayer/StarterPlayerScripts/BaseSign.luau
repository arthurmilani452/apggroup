--[[
	BaseSign (ModuleScript em StarterPlayer > StarterPlayerScripts): a placa de melhorar que fica ao lado de uma peça da própria base (a esteira,
	a máquina de dinheiro). Só o dono vê a dele: dois pés, a chapa e a tela nela, com o botão do preço e o "!" pulando quando dá para comprar.
	  BaseSign.New({ Name, Frame, Size, Buy, Look? }) -> Sign   Frame = o pé da placa no mapa (a frente olha o -Z dele); Size = { W, H, Up, Far };
	                                                 Buy(botão) = tocou no preço; Look(botão) = o segundo botão, menor (trocar o visual)
	  sign.Paint(título, ganho, preço?, dá para comprar?)       preço nil = no máximo: o botão some
	  sign.Drop()
	Entre a câmera e a placa pode estar a frente do muro, que é invisível mas segura o corpo de todos, e o Roblox não deixa o toque passar por ela.
	Aí o toque chega aqui como um toque no mundo, e a placa vê sozinha se ele caiu num botão dela:
	  BaseSign.Spot(ponto na chapa, largura, altura, tela) -> Vector2   onde o toque caiu, em pontos da tela
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local CombatRules = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("CombatRules"))
local Locale = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Locale"))
local FX = require(script.Parent:WaitForChild("FX"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local BaseSign = {}

local C = UI.Colors
local PASS = 8 -- quantas peças que se vê através o toque atravessa, no máximo

export type Sign = {
	Folder: Folder, Gui: SurfaceGui, Button: TextButton, Alert: BillboardGui,
	Paint: (string, string, string?, boolean) -> (), Drop: () -> (),
}

-- a frente da chapa olha para o -Z dela: a direita de quem lê é o -X, e o alto da tela é o +Y
function BaseSign.Spot(point: Vector3, wide: number, tall: number, canvas: Vector2): Vector2
	return Vector2.new((0.5 - point.X / wide) * canvas.X, (0.5 - point.Y / tall) * canvas.Y)
end

local function inside(button: GuiObject, spot: Vector2): boolean
	local at, size = button.AbsolutePosition, button.AbsoluteSize
	return button.Visible and button.Active and spot.X >= at.X and spot.Y >= at.Y and spot.X <= at.X + size.X and spot.Y <= at.Y + size.Y
end

-- o ponto da chapa que esse toque acertou, atravessando só o que se vê através (a frente do muro, a grade). nil = outra coisa no caminho
local function hit(board: BasePart, x: number, y: number, far: number): Vector3?
	local camera = Workspace.CurrentCamera
	if not camera then
		return nil
	end
	local ray = camera:ViewportPointToRay(x, y)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { Players.LocalPlayer.Character :: Instance? }
	for _ = 1, PASS do
		local result = Workspace:Raycast(ray.Origin, ray.Direction * far, params)
		if not result then
			return nil
		elseif result.Instance == board then
			return if board.CFrame:VectorToObjectSpace(result.Normal).Z < -0.9 then board.CFrame:PointToObjectSpace(result.Position) else nil
		elseif not CombatRules.Passes(result.Instance) then
			return nil
		end
		params:AddToFilter(result.Instance)
	end
	return nil
end

function BaseSign.New(o: { Name: string, Frame: CFrame, Size: any, Buy: (TextButton) -> (), Look: ((TextButton) -> ())? }): Sign
	local P = o.Size
	local folder = Instance.new("Folder")
	folder.Name = o.Name
	local function block(name: string, size: Vector3, at: CFrame, tone: Color3): Part
		local p = Instance.new("Part")
		p.Name, p.Size, p.CFrame, p.Color = name, size, o.Frame * at, tone
		p.Material = Enum.Material.SmoothPlastic
		p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery = true, false, false, false
		p.Parent = folder
		return p
	end
	for _, side in { -1, 1 } do
		local foot = block("Foot", Vector3.new(P.Up + 0.4, 0.42, 0.42), CFrame.new(side * P.W * 0.32, P.Up / 2, 0.12) * CFrame.Angles(0, 0, math.pi / 2), C.Night)
		foot.Shape = Enum.PartType.Cylinder
	end
	block("Rim", Vector3.new(P.W + 0.4, P.H + 0.4, 0.3), CFrame.new(0, P.Up + P.H / 2, 0.1), C.Action)
	local board = block("Board", Vector3.new(P.W, P.H, 0.3), CFrame.new(0, P.Up + P.H / 2, 0), C.Night)
	board.CanQuery = true -- o toque na tela da placa
	folder.Parent = FX.Folder()
	local screen = Instance.new("SurfaceGui")
	screen.Name = o.Name
	screen.Face = Enum.NormalId.Front
	screen.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	screen.PixelsPerStud = 60
	screen.LightInfluence = 0
	screen.MaxDistance = P.Far
	screen.ResetOnSpawn = false
	screen.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	screen.Adornee = board
	local title = UI.label({ Name = "Title", Position = UDim2.fromScale(0.05, 0.06), Size = UDim2.fromScale(0.9, 0.25), Text = "", TextColor3 = C.Action, Parent = screen })
	local gain = UI.label({ Name = "Gain", Position = UDim2.fromScale(0.05, 0.33), Size = UDim2.fromScale(0.9, 0.2), Text = "", TextColor3 = C.Gain, Parent = screen })
	local wide = if o.Look then 0.54 else 0.8 -- com os dois botões, o do preço é o maior
	local pressed = 0 -- a hora do último toque que valeu: o mesmo dedo não compra duas vezes
	local button: TextButton
	button = UI.button({
		Name = "Buy", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(if o.Look then 0.05 + wide / 2 else 0.5, 0.58), Size = UDim2.fromScale(wide, 0.34), BackgroundColor3 = C.Buy, Parent = screen,
	}, "", function()
		pressed = os.clock()
		o.Buy(button)
	end)
	local look: TextButton? = nil
	if o.Look then
		local made: TextButton
		made = UI.button({
			Name = "Look", AnchorPoint = Vector2.new(1, 0), Position = UDim2.fromScale(0.95, 0.58), Size = UDim2.fromScale(0.33, 0.34), BackgroundColor3 = C.Purple, Parent = screen,
		}, Locale.T("MINT_LOOK"), function()
			pressed = os.clock();
			(o.Look :: any)(made)
		end)
		look = made
	end
	-- o toque que a frente do muro segurou (processed = a tela já o usou)
	local function world(x: number, y: number, processed: boolean)
		if processed or not screen.Enabled then
			return
		end
		task.delay(0.1, function() -- se o botão recebeu o toque do jeito dele, este não conta
			local point = if os.clock() - pressed > 0.4 and screen.Parent then hit(board, x, y, P.Far) else nil
			if not point then
				return
			end
			local spot = BaseSign.Spot(point, P.W, P.H, screen.AbsoluteSize)
			if inside(button, spot) then
				pressed = os.clock()
				o.Buy(button)
			elseif look and inside(look, spot) then
				pressed = os.clock();
				(o.Look :: any)(look)
			end
		end)
	end
	local links = {
		UserInputService.TouchTapInWorld:Connect(function(at: Vector2, processed: boolean)
			world(at.X, at.Y, processed)
		end),
		UserInputService.InputBegan:Connect(function(input: InputObject, processed: boolean)
			if input.UserInputType == Enum.UserInputType.MouseButton1 then
				local at = UserInputService:GetMouseLocation() -- (o do InputObject não conta a barra do alto)
				world(at.X, at.Y, processed)
			end
		end),
	}
	local alert = Instance.new("BillboardGui")
	alert.Name = "Alert"
	alert.Size = UDim2.fromScale(2, 2.6)
	alert.StudsOffsetWorldSpace = Vector3.new(0, P.H / 2 + 1.7, 0)
	alert.LightInfluence = 0
	alert.MaxDistance = P.Far
	alert.Adornee = board
	alert.Enabled = false
	UI.label({ Name = "Text", Size = UDim2.fromScale(1, 1), Text = "!", Font = UI.TitleFont, TextColor3 = C.Danger, StrokeThickness = 4, Parent = alert })
	alert.Parent = board
	if not UI.lessMotion() then
		TweenService:Create(alert, TweenInfo.new(0.45, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true), { StudsOffsetWorldSpace = Vector3.new(0, P.H / 2 + 2.3, 0) }):Play()
	end
	screen.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
	return {
		Folder = folder, Gui = screen, Button = button, Alert = alert,
		Paint = function(name: string, what: string, price: string?, can: boolean)
			title.Text, gain.Text = name, what
			button.Visible = price ~= nil
			alert.Enabled = can
			button.BackgroundColor3 = if can then C.Buy else C.Track
			local caption = button:FindFirstChildOfClass("TextLabel")
			if caption and price and button:GetAttribute("Busy") ~= true then
				caption.Text = price
			end
			if look then -- sem o do preço, o do visual fica no meio
				look.AnchorPoint = Vector2.new(if price then 1 else 0.5, 0)
				look.Position = UDim2.fromScale(if price then 0.95 else 0.5, 0.58)
			end
		end,
		Drop = function()
			for _, link in links do
				link:Disconnect()
			end
			screen:Destroy()
			folder:Destroy()
		end,
	}
end

return BaseSign
