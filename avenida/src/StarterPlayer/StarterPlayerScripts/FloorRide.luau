--[[
	FloorRide (ModuleScript em StarterPlayer > StarterPlayerScripts): a VIAGEM de quem está no elevador, na tela dele: as duas folhas de aço fecham na frente de tudo, a plaquinha
	diz para onde vai e a luz dos andares passa por elas; chegou, elas abrem. A troca de sala acontece atrás delas, então nada aparece se montando.
	  FloorRide.Shut(de, para)      começa a fechar (de e para = os andares; 1 = o salão)
	  FloorRide.Open()              abre; já aberta, não faz nada
	  FloorRide.Closed() -> bool    a tela já está coberta
	  FloorRide.Busy() -> bool
	"Menos movimento": as folhas não correm nem passa luz: a tela escurece e volta.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local LevelBook = require(Shared:WaitForChild("LevelBook"))
local Locale = require(Shared:WaitForChild("Locale"))
local FloorPanel = require(script.Parent:WaitForChild("FloorPanel"))
local FX = require(script.Parent:WaitForChild("FX"))
local PanelBits = require(script.Parent:WaitForChild("PanelBits"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local FloorRide = {}

local SHUT, OPEN = 0.38, 0.42 -- fechar e abrir (s)
local BEAMS = 0.62 -- de quanto em quanto tempo a luz de um andar passa pela porta (s)
local STEEL, LINE, SEAM = Color3.fromHex("#6F778C"), Color3.fromHex("#8D95AA"), Color3.fromHex("#2A2E40")
local MIDDLE = Vector2.new(0.5, 0.5)
local player = Players.LocalPlayer

type Ride = { Gui: ScreenGui, Leaves: { Frame }, Beams: { Frame }, Plate: Frame, Arrow: Frame, Up: boolean, Still: boolean, From: number, K: number, Opening: number?, Start: number, Link: RBXScriptConnection? }
local ride: Ride? = nil

local function smooth(u: number): number
	u = math.clamp(u, 0, 1)
	return u * u * (3 - 2 * u)
end

local function drop()
	local r = ride
	ride = nil
	if r then
		if r.Link then
			r.Link:Disconnect()
		end
		r.Gui:Destroy()
	end
end

-- k = quanto está fechada (0 a 1)
local function paint(r: Ride, k: number, now: number)
	r.K = k
	if r.Still then
		for _, leaf in r.Leaves do
			leaf.BackgroundTransparency = 1 - k
			for _, part in leaf:GetChildren() do
				if part:IsA("GuiObject") then
					part.Visible = k > 0.98
				end
			end
		end
	else
		r.Leaves[1].Position = UDim2.new(-0.5 * (1 - k), -4 * (1 - k), 0, 0)
		r.Leaves[2].Position = UDim2.new(0.5 + 0.5 * (1 - k), 4 * (1 - k), 0, 0)
	end
	r.Plate.Visible = k > 0.98
	local u = ((now - r.Start) / BEAMS) % 1
	for _, beam in r.Beams do -- subindo, a luz do andar que passou desce pela porta; descendo, sobe
		beam.Visible = not r.Still and k > 0.98
		beam.Position = UDim2.fromScale(0, if r.Up then u * 1.4 - 0.3 else 1.1 - u * 1.4)
	end
	if not r.Still then
		r.Arrow.Position = UDim2.new(r.Arrow.Position.X.Scale, r.Arrow.Position.X.Offset, 0.5, math.sin(u * math.pi * 2) * 4)
	end
end

local function leaf(gui: ScreenGui, side: number): (Frame, Frame)
	local one = UI.create("Frame", {
		Name = if side == 1 then "Left" else "Right", Size = UDim2.new(0.5, 2, 1, 0), BackgroundColor3 = STEEL, BorderSizePixel = 0, ClipsDescendants = true, Skin = false, ZIndex = 1, Parent = gui,
	}, { UI.create("UIGradient", { Rotation = 90, Color = ColorSequence.new(Color3.new(1, 1, 1), Color3.fromRGB(196, 198, 210)) }) })
	-- os vincos da chapa e a borracha do meio
	for i = 1, 3 do
		UI.create("Frame", { Name = "Groove", Position = UDim2.new(i / 4, -1, 0, 0), Size = UDim2.new(0, 3, 1, 0), BackgroundColor3 = LINE, BackgroundTransparency = 0.35, BorderSizePixel = 0, Skin = false, ZIndex = 2, Parent = one })
	end
	UI.create("Frame", { Name = "Seam", Position = if side == 1 then UDim2.new(1, -7, 0, 0) else UDim2.new(), Size = UDim2.new(0, 7, 1, 0), BackgroundColor3 = SEAM, BorderSizePixel = 0, Skin = false, ZIndex = 3, Parent = one })
	local beam = UI.create("Frame", { Name = "Beam", Size = UDim2.fromScale(1, 0.24), BackgroundColor3 = Color3.fromRGB(255, 236, 200), BorderSizePixel = 0, Skin = false, Visible = false, ZIndex = 4, Parent = one }, {
		UI.create("UIGradient", { Rotation = 90, Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.5, 0.84), NumberSequenceKeypoint.new(1, 1) }) }),
	})
	return one, beam
end

-- a plaquinha do meio: a seta, o desenho do minério e o nome do andar
local function plate(gui: ScreenGui, to: number, up: boolean): (Frame, Frame)
	local text = if to > 1 then Locale.T("ORE_" .. LevelBook.Ores[to].Id) else Locale.T("LIFT_HALL")
	local wide = PanelBits.Wide(text, 52) + 236
	local box = UI.create("Frame", { Name = "Where", AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.42), Size = UDim2.fromOffset(wide, 104), BackgroundColor3 = Color3.fromHex("#1E2236"), Skin = false, Visible = false, ZIndex = 6, Parent = gui }, {
		UI.corner(52), UI.border(Color3.fromHex("#C9A24A"), 4),
	})
	UI.autoScale(box)
	local arrow = UI.create("Frame", { Name = "Arrow", AnchorPoint = MIDDLE, Position = UDim2.new(0, 60, 0.5, 0), Size = UDim2.fromOffset(44, 44), BackgroundTransparency = 1, Rotation = if up then 0 else 180, ZIndex = 7, Parent = box })
	for _, turn in { -45, 45 } do -- duas perninhas: a seta para cima
		UI.create("Frame", { Name = "Leg", AnchorPoint = MIDDLE, Position = UDim2.fromScale(if turn < 0 then 0.32 else 0.68, 0.5), Size = UDim2.fromOffset(36, 12), Rotation = turn, BackgroundColor3 = Color3.fromHex("#FFD84A"), BorderSizePixel = 0, Skin = false, ZIndex = 7, Parent = arrow }, { UI.corner(6) })
	end
	if to > 1 then
		FloorPanel.Badge(box, to, 66, 7).Position = UDim2.new(0, 126, 0.5, 0)
	else
		PanelKit.Sticker(box, "Hall", PanelBits.Icon("base", "casa"), UDim2.new(0, 126, 0.5, 0), 74, 7, -4)
	end
	PanelBits.Text(box, "Name", text, 52, { 172, 0, wide - 200, 100 }, { ZIndex = 7, StrokeThickness = 4 })
	return box, arrow
end

function FloorRide.Shut(from: number, to: number)
	drop()
	local gui = UI.create("ScreenGui", { Name = "AvenidaLift", DisplayOrder = Config.Home.Scene.Order, IgnoreGuiInset = true, ResetOnSpawn = false, ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Parent = player:WaitForChild("PlayerGui") })
	local a, beamA = leaf(gui, 1)
	local b, beamB = leaf(gui, 2)
	local up = to > from
	local box, arrow = plate(gui, to, up)
	local r: Ride = { Gui = gui, Leaves = { a, b }, Beams = { beamA, beamB }, Plate = box, Arrow = arrow, Up = up, Still = UI.lessMotion(), From = from, K = 0, Opening = nil, Start = os.clock(), Link = nil }
	ride = r
	if r.Still then
		b.Position = UDim2.fromScale(0.5, 0)
	end
	paint(r, 0, r.Start)
	FX.Sound("ShutterUp", nil, 0.2, 1.3)
	r.Link = RunService.PreRender:Connect(function()
		local now = os.clock()
		if ride ~= r then
			return
		elseif not r.Opening then
			paint(r, smooth((now - r.Start) / SHUT), now)
			return
		end
		local u = (now - r.Opening) / OPEN
		if u >= 1 then
			drop()
		else
			paint(r, 1 - smooth(u), now)
		end
	end)
end

function FloorRide.Open()
	local r = ride
	if r and not r.Opening then
		if r.K < 0.5 then -- nem chegou a fechar (o pedido não valeu)
			drop()
			return
		end
		r.Opening = os.clock()
		FX.Sound("UiTab", nil, 0.5, 0.75) -- o "plim" de quem chegou
		FX.Sound("ShutterUp", nil, 0.2, 1.5)
	end
end

function FloorRide.Closed(): boolean
	return ride ~= nil and (ride :: Ride).K > 0.98
end

function FloorRide.Busy(): boolean
	return ride ~= nil
end

return FloorRide
