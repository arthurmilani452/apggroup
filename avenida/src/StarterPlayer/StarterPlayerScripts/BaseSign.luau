--[[
	BaseSign (ModuleScript em StarterPlayer > StarterPlayerScripts): a placa de melhorar que fica ao lado de uma peça da própria base (a esteira,
	a máquina de dinheiro). Só o dono vê a dele: dois pés, a chapa e a tela nela, com o botão do preço e o "!" pulando quando dá para comprar.
	  BaseSign.New({ Name, Frame, Size, Buy, Look? }) -> Sign   Frame = o pé da placa no mapa (a frente olha o -Z dele); Size = { W, H, Up, Far };
	                                                 Buy(botão) = tocou no preço; Look(botão) = o segundo botão, menor (trocar o visual)
	  sign.Paint(título, ganho, preço?, dá para comprar?)       preço nil = no máximo: o botão some
	  sign.Drop()
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Locale = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Locale"))
local FX = require(script.Parent:WaitForChild("FX"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local BaseSign = {}

local C = UI.Colors

export type Sign = {
	Folder: Folder, Gui: SurfaceGui, Button: TextButton, Alert: BillboardGui,
	Paint: (string, string, string?, boolean) -> (), Drop: () -> (),
}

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
	local button: TextButton
	button = UI.button({
		Name = "Buy", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(if o.Look then 0.05 + wide / 2 else 0.5, 0.58), Size = UDim2.fromScale(wide, 0.34), BackgroundColor3 = C.Buy, Parent = screen,
	}, "", function()
		o.Buy(button)
	end)
	local look: TextButton? = nil
	if o.Look then
		local made: TextButton
		made = UI.button({
			Name = "Look", AnchorPoint = Vector2.new(1, 0), Position = UDim2.fromScale(0.95, 0.58), Size = UDim2.fromScale(0.33, 0.34), BackgroundColor3 = C.Purple, Parent = screen,
		}, Locale.T("MINT_LOOK"), function()
			(o.Look :: any)(made)
		end)
		look = made
	end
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
			screen:Destroy()
			folder:Destroy()
		end,
	}
end

return BaseSign
