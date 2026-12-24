--[[
	ArmoredTruck (ModuleScript em StarterPlayer > StarterPlayerScripts)
	O carro-forte na tela (Config.Armored e Config.Armored.Look; as contas no Shared/ArmoredRules). O servidor (Game/Armored) só manda quanto ele já
	andou, a vida e a fase, nos atributos do Workspace.CarroForte. Aqui ele vira o caminhão com cara de buldogue: as rodas giram, a lata balança e
	amassa, o vira-lata de quepe resmunga, a boca come o pastel enquanto ele está na praça (o pastel é o relógio da pausa) e, quando estoura, as portas
	de trás voam. O tapume das NOVAS ZONAS enrola para cima na passagem e os cones saem da frente. Nada prende a câmera nem o boneco: andando, a tela
	só põe o próprio boneco de lado; parado, ele é sólido.
	Menos movimento: sem tremor, sem tranco e sem peça voando. Gráficos leves: sem fumaça, farelo nem nota escapando. Longe, um passo de vez em quando.
	Enquanto o modelo não foi enviado (sem ID), um caminhão de peças com as mesmas partes.
	  ArmoredTruck.Start()
	  ArmoredTruck.Eta(): number?  - no último minuto, quanto falta para ele parar na praça (o relógio do canto, no Hud); nil = nada a mostrar
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local ArmoredRules = require(Shared:WaitForChild("ArmoredRules"))
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local FX = require(script.Parent:WaitForChild("FX"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local ArmoredTruck = {}

local C = Config.Armored
local L = C.Look
local player = Players.LocalPlayer

type Piece = { Part: BasePart, Rel: CFrame, Label: string }
type Board = {
	Gui: BillboardGui, Bar: Frame, Fill: (number, Color3?, number?) -> (), Caption: TextLabel, Say: Frame, Line: TextLabel, SayUntil: number, Life: number,
}
type Truck = {
	Model: Model, Start: number, S: number, V: number, Base: CFrame, Slept: number,
	Folder: Folder, Pieces: { Piece }, Live: { Piece }, Parts: { BasePart }, Frames: { CFrame }, Carry: { [string]: CFrame },
	Stage: number, Phase: string, Broken: boolean, Bites: number,
	Kick: Vector3, KickV: Vector3, Lean: number, -- a mola do tranco: x = tomba, y = pula, z = empina
	Anchor: BasePart, Solid: BasePart, Horn: BillboardGui, HornAt: number, Light: BasePart?, Lit: boolean, Board: Board, Painted: number, Smoked: number,
}
local truck: Truck? = nil
local leaked = 0

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

local function low(): boolean
	return player:GetAttribute("LowGfx") == true
end

local function rootNow(): BasePart?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

local function eyeAt(): Vector3
	local camera = Workspace.CurrentCamera
	return if camera then camera.CFrame.Position else Vector3.zero
end

local function near(at: Vector3): boolean
	return (at - eyeAt()).Magnitude < L.Near
end

---------------------------------------------------------------------
-- O caminhão
---------------------------------------------------------------------

-- sem o modelo: as mesmas partes em peças { parte, tamanho, lugar, cor, forma }
local GREEN, CREAM, STEEL, NAVY, GOLD = { 28, 160, 130 }, { 255, 236, 200 }, { 198, 208, 218 }, { 40, 46, 78 }, { 255, 196, 48 }
local BLOCKS: { { any } } = {
	{ "Chassi", { 5.2, 0.9, 12.6 }, { 0, 1.5, -0.2 }, NAVY },
	{ "Lata0", { 6.3, 3.9, 8.6 }, { 0, 3.9, 2.1 }, GREEN }, { "Lata0", { 5.9, 1.5, 8.2 }, { 0, 6.6, 2.1 }, CREAM },
	{ "Lata0", { 5.6, 2, 3.6 }, { 0, 2.9, -4.6 }, GREEN }, { "Lata0", { 5.8, 0.5, 3.6 }, { 0, 7, -3.6 }, CREAM },
	{ "Encosto", { 5.6, 2.8, 0.3 }, { 0, 5.2, -2.1 }, NAVY },
	{ "Olho", { 1.7, 1.7, 1.7 }, { -1.4, 3.6, -5.6 }, { 252, 250, 244 }, "Ball" }, { "Olho", { 1.7, 1.7, 1.7 }, { 1.4, 3.6, -5.6 }, { 252, 250, 244 }, "Ball" },
	{ "Pupila", { 0.7, 0.7, 0.7 }, { -1.2, 3.5, -6.3 }, NAVY, "Ball" }, { "Pupila", { 0.7, 0.7, 0.7 }, { 1.2, 3.5, -6.3 }, NAVY, "Ball" },
	{ "Queixo", { 6.2, 1.1, 1.1 }, { 0, 1.2, -6.7 }, STEEL }, { "Parachoque", { 5.9, 1.06, 0.9 }, { 0, 1.25, 6.35 }, STEEL },
	{ "Dente", { 0.5, 0.9, 0.5 }, { 1.3, 1.95, -6.9 }, CREAM },
	{ "RodaF", { 6.4, 2.7, 2.7 }, { 0, 1.35, -4.45 }, { 48, 48, 58 }, "Cylinder" }, { "RodaT", { 6.4, 2.7, 2.7 }, { 0, 1.35, 3.7 }, { 48, 48, 58 }, "Cylinder" },
	{ "RodaF", { 6.6, 1.3, 1.3 }, { 0, 1.35, -4.45 }, CREAM }, { "RodaT", { 6.6, 1.3, 1.3 }, { 0, 1.35, 3.7 }, CREAM },
	{ "PortaE", { 2.3, 3.8, 0.4 }, { -1.18, 3.9, 6.4 }, STEEL }, { "PortaD", { 2.3, 3.8, 0.4 }, { 1.18, 3.9, 6.4 }, STEEL },
	{ "PortaD", { 0.4, 1.5, 1.5 }, { 1.2, 3.8, 6.6 }, GOLD, "Cylinder", 90 },
	{ "PlacaE", { 0.2, 1.8, 5.6 }, { -3.24, 4.89, 2.25 }, CREAM }, { "PlacaD", { 0.2, 1.8, 5.6 }, { 3.24, 4.89, 2.25 }, CREAM },
	{ "CaoCabeca", { 1.4, 1.4, 1.4 }, { -1.05, 5.2, -3.25 }, { 222, 150, 76 }, "Ball" }, { "CaoCabeca", { 0.4, 1.3, 1.3 }, { -1.05, 5.9, -3.25 }, NAVY, "Cylinder", 0, 90 },
	{ "Santo", { 1.1, 0.7, 0.7 }, { 1.25, 4.5, -4.15 }, { 70, 150, 255 }, "Cylinder", 0, 90 }, { "Santo", { 0.6, 0.6, 0.6 }, { 1.25, 5.2, -4.15 }, { 238, 190, 150 }, "Ball" },
	{ "Luz", { 0.9, 0.9, 0.9 }, { 0.55, 7.4, -2.5 }, { 255, 150, 30 }, "Ball" }, { "Buzina", { 1.6, 0.8, 0.8 }, { -1.75, 7.6, -3.8 }, GOLD, "Cylinder", 90 },
	{ "Bandeira", { 0.05, 1, 1.5 }, { -3.4, 5.6, -4.3 }, { 252, 250, 244 } },
}

local function build(): { Piece }
	local pieces: { Piece } = {}
	local made = FX.Prop(L.Model)
	if made then
		local pivot = made:FindFirstChild("Pivot", true)
		local at = if pivot and pivot:IsA("BasePart") then pivot.CFrame else made:GetPivot()
		for _, part in made:GetDescendants() do
			if part:IsA("BasePart") and part ~= pivot then
				local label = string.match(part.Name, "^(.-)_%x%x%x%x%x%x") or part.Name
				-- a sombra é a da lata e das rodas: o resto está dentro dela
				part.CastShadow = string.match(label, "^Lata") ~= nil or string.match(label, "^Roda") ~= nil
				table.insert(pieces, { Part = part, Rel = at:ToObjectSpace(part.CFrame), Label = label })
			end
		end
		for _, piece in pieces do
			piece.Part.Parent = nil
		end
		made:Destroy()
		return pieces
	end
	for _, b in BLOCKS do
		local size, at = b[2], b[3]
		local part = FX.Block(FX.Folder(), Vector3.new(size[1], size[2], size[3]), b[4], if b[5] then (Enum.PartType :: any)[b[5]] else nil)
		part.Name, part.CastShadow = b[1], true
		part.Parent = nil
		table.insert(pieces, { Part = part, Rel = CFrame.new(at[1], at[2], at[3]) * CFrame.Angles(0, math.rad(b[6] or 0), math.rad(b[7] or 0)), Label = b[1] })
	end
	return pieces
end

-- o que está escrito nele: uma chapa invisível com a letra, presa na parte de que faz parte (se a parte voa, a letra vai junto)
local function painted(pieces: { Piece }, label: string, at: CFrame, w: number, h: number, back: Color3?, lines: { { Text: string, Top: number, High: number, Color: { number }, Title: boolean? } })
	local part = FX.Block(FX.Folder(), Vector3.new(w, h, 0.05), { 255, 255, 255 })
	part.Transparency = 1
	part.Parent = nil
	local gui = UI.create("SurfaceGui", { Name = "Paint", Face = Enum.NormalId.Front, SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud, PixelsPerStud = 60, LightInfluence = 1, MaxDistance = L.Near, Parent = part })
	local host: Instance = gui
	if back then
		host = UI.create("Frame", { Name = "Back", Size = UDim2.fromScale(1, 1), BackgroundColor3 = back, Skin = false, Parent = gui }, { UI.corner(10), UI.border(rgb(L.Paint.Navy), 5) })
	end
	for i, line in lines do
		UI.label({
			Name = "Line" .. i, AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, line.Top), Size = UDim2.fromScale(0.92, line.High), Text = line.Text, TextWrapped = true,
			Font = if line.Title then UI.TitleFont else UI.Font, TextColor3 = rgb(line.Color), StrokeThickness = 0, Parent = host,
		})
	end
	table.insert(pieces, { Part = part, Rel = at, Label = label })
end

local function letter(pieces: { Piece })
	local P = L.Paint
	local B, R, K, G = L.Board, L.Bumper, L.Sticker, L.Plate
	for _, side in { -1, 1 } do
		painted(pieces, if side < 0 then "PlacaE" else "PlacaD", CFrame.new(side * B.X, B.Y, B.Z) * CFrame.Angles(0, math.rad(-90 * side), 0), B.W, B.H, nil, {
			{ Text = Locale.T("ARMORED_BOARD"), Top = 0.06, High = 0.56, Color = P.Red, Title = true },
			{ Text = Locale.T("ARMORED_BOARD_SMALL"), Top = 0.64, High = 0.3, Color = P.Navy },
		})
	end
	local rear = CFrame.Angles(0, math.rad(180), 0)
	painted(pieces, "Parachoque", CFrame.new(0, R.Y, R.Z) * rear, R.W, R.H, nil, { { Text = Locale.T("ARMORED_BUMPER"), Top = 0.04, High = 0.92, Color = P.Navy, Title = true } })
	painted(pieces, "PortaE", CFrame.new(K.X, K.Y, K.Z) * rear * CFrame.Angles(0, 0, math.rad(K.Tilt)), K.W, K.H, rgb(P.Yellow), { { Text = Locale.T("ARMORED_STICKER"), Top = 0.08, High = 0.84, Color = P.Navy, Title = true } })
	painted(pieces, "Queixo", CFrame.new(0, G.Y, G.Z), G.W, G.H, rgb(P.White), { { Text = G.Text, Top = 0.12, High = 0.8, Color = P.Navy, Title = true } })
end

local function snack(pieces: { Piece })
	local S = L.Snack
	local made = FX.Prop(S.Model)
	local lying = CFrame.new(0, S.Y, S.Z) * CFrame.Angles(math.rad(-90), 0, 0)
	if made then
		made:ScaleTo(made:GetScale() * S.Scale)
		local pivot = made:FindFirstChild("Pivot", true)
		local at = made:GetBoundingBox()
		for _, part in made:GetDescendants() do
			if part:IsA("BasePart") and part ~= pivot then
				table.insert(pieces, { Part = part, Rel = lying * at:ToObjectSpace(part.CFrame), Label = "Pastel" })
			end
		end
		for _, piece in pieces do
			piece.Part.Parent = nil
		end
		made:Destroy()
		return
	end
	local part = FX.Block(FX.Folder(), Vector3.new(2.4, 2.6, 0.8), S.Crumb)
	part.Parent = nil
	table.insert(pieces, { Part = part, Rel = lying, Label = "Pastel" })
end

-- que parte aparece em cada momento
local function seen(t: Truck, label: string): boolean
	local dent = string.match(label, "^Lata(%d)$")
	if dent then
		return tonumber(dent) == t.Stage or (dent == "0" and #t.Pieces < 60) -- (o de peças só tem a lata nova)
	elseif label == "Roxo" then
		return t.Stage >= 1
	elseif label == "Curativo" then
		return t.Stage >= 2
	elseif label == "Galo" then
		return t.Stage >= 3
	elseif label == "Dente" then
		return t.Stage < 2
	elseif label == "Bandeira" then
		return t.Broken
	elseif label == "PortaE" or label == "PortaD" then
		return not t.Broken
	elseif label == "Pastel" then
		return t.Phase == "parked"
	end
	return true
end

local function arrange(t: Truck)
	t.Live, t.Parts, t.Frames = {}, {}, {}
	for _, piece in t.Pieces do
		local on = seen(t, piece.Label)
		if on then
			table.insert(t.Live, piece)
			table.insert(t.Parts, piece.Part)
		end
		if (piece.Part.Parent ~= nil) ~= on then
			piece.Part.Parent = if on then t.Folder else nil
		end
	end
end

---------------------------------------------------------------------
-- A vida, o balão do cachorro e a buzina
---------------------------------------------------------------------

local function buildBoard(anchor: BasePart): Board
	local B = L.Bar
	local high = B.Say + B.Gap + B.Caption + B.H
	local gui = UI.create("BillboardGui", { Name = "AvenidaArmored", AlwaysOnTop = true, LightInfluence = 0, ResetOnSpawn = false, MaxDistance = B.Max, SizeOffset = Vector2.new(0, 0.5), Adornee = anchor })
	local root = UI.create("Frame", { Name = "Root", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromOffset(B.W, high), BackgroundTransparency = 1, Parent = gui })
	UI.autoScale(root)
	local say = UI.create("Frame", { Name = "Say", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 0, B.Say), Size = UDim2.fromOffset(B.SayW, B.Say - 4), BackgroundColor3 = UI.Colors.White, Skin = false, Visible = false, Parent = root }, {
		UI.corner(18), UI.border(UI.Colors.Dark, 3),
	})
	local line = UI.label({ Name = "Text", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, -18, 1, -8), Text = "", TextWrapped = true, TextColor3 = UI.Colors.Dark, StrokeThickness = 0, Parent = say })
	UI.create("UITextSizeConstraint", { MaxTextSize = B.Text, Parent = line })
	local caption = UI.label({ Name = "Caption", Position = UDim2.fromOffset(0, B.Say + B.Gap), Size = UDim2.new(1, 0, 0, B.Caption), Text = "", Font = UI.TitleFont, StrokeThickness = 3.5, Parent = root })
	local bar, fill = Toy.Bar(root, { Name = "Life", Position = UDim2.fromOffset(0, B.Say + B.Gap + B.Caption), Size = UDim2.new(1, 0, 0, B.H) }, UI.Colors.Green, UI.Colors.Gold)
	fill(1);
	(gui :: BillboardGui).Parent = player:FindFirstChildOfClass("PlayerGui")
	return { Gui = gui, Bar = bar, Fill = fill, Caption = caption, Say = say, Line = line, SayUntil = 0, Life = 1 }
end

local function say(t: Truck, key: string)
	local b = t.Board
	b.Line.Text = Locale.T(key)
	b.Say.Visible = true
	b.SayUntil = os.clock() + L.SayTime
	UI.popIn(b.Say)
end

local function paint(t: Truck, now: number)
	local b, B = t.Board, L.Bar
	local scale = UI.currentScale()
	local size = UDim2.fromOffset(B.W * scale, (B.Say + B.Gap + B.Caption + B.H) * scale)
	if b.Gui.Size ~= size then
		b.Gui.Size = size
	end
	if b.Say.Visible and os.clock() > b.SayUntil then
		b.Say.Visible = false
	end
	local fighting = t.Phase == "roll" or t.Phase == "parked"
	b.Bar.Visible, b.Caption.Visible = fighting, fighting
	if not fighting then
		return
	end
	local ends = tonumber(t.Model:GetAttribute("Until"))
	b.Caption.Text = UI.upper(if t.Phase == "parked" and ends then Locale.T("ARMORED_PARKED", { time = Locale.Time(ends - now) }) else Locale.T("ARMORED_ROAD"))
	local life = tonumber(t.Model:GetAttribute("Life")) or 1
	if life ~= b.Life then
		b.Fill(life, if life > C.Stages[2] then UI.Colors.Green elseif life > C.Stages[3] then UI.Colors.Orange else UI.Colors.Red, 0.15)
		b.Life = life
	end
end

local function honk(t: Truck)
	local clock = os.clock()
	if clock - t.HornAt < L.HornGap then
		return
	end
	t.HornAt = clock
	local label = t.Horn:FindFirstChild("Text")
	if label and label:IsA("TextLabel") then
		local scale = UI.currentScale()
		t.Horn.Size = UDim2.fromOffset(170 * scale, 52 * scale)
		t.Horn.Enabled = true
		UI.pulse(label, 0.45)
	end
end

local function buildHorn(anchor: BasePart): BillboardGui
	local gui = UI.create("BillboardGui", { Name = "AvenidaHorn", AlwaysOnTop = false, LightInfluence = 0, ResetOnSpawn = false, MaxDistance = L.Near, Enabled = false, Adornee = anchor, StudsOffset = Vector3.new(-2.5, -0.4, 0) })
	UI.label({ Name = "Text", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.94, 0.8), Text = Locale.T("ARMORED_HORN"), Font = UI.TitleFont, TextColor3 = UI.Colors.Gold, StrokeThickness = 4, Rotation = -8, Parent = gui });
	(gui :: BillboardGui).Parent = player:FindFirstChildOfClass("PlayerGui")
	return gui
end

---------------------------------------------------------------------
-- A coroa de quem mais bateu
---------------------------------------------------------------------

local crown: { Player: Player, Model: Model?, Tag: BillboardGui?, Until: number }? = nil -- (o letreiro é para os outros: em cima da própria cabeça sobe o "+$")

local function uncrown()
	local c = crown
	if c then
		if c.Model then
			c.Model:Destroy()
		end
		if c.Tag then
			c.Tag:Destroy()
		end
		crown = nil
	end
end

local function crownFor(id: number)
	uncrown()
	local who = Players:GetPlayerByUserId(id)
	if not who then
		return
	end
	local K = L.Crown
	local model = FX.Prop("Coroa")
	if model then
		local pivot = model:FindFirstChild("Pivot", true)
		if pivot and pivot:IsA("BasePart") then
			model.WorldPivot = pivot.CFrame
		end
		model:ScaleTo(model:GetScale() * K.Size)
		model.Name, model.Parent = "Crown", FX.Folder()
	end
	crown = { Player = who, Model = model, Tag = nil, Until = os.clock() + C.Prize.Crown }
	if who == player then
		return
	end
	local scale = UI.currentScale()
	local tag = UI.create("BillboardGui", { Name = "AvenidaCrown", AlwaysOnTop = false, LightInfluence = 0, ResetOnSpawn = false, MaxDistance = L.Near, Size = UDim2.fromOffset(K.TagW * scale, K.TagH * scale), StudsOffsetWorldSpace = Vector3.new(0, K.Up + K.TagUp, 0) })
	UI.label({ Name = "Text", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(1, 0.86), Text = UI.upper(Locale.T("ARMORED_CROWN")), Font = UI.TitleFont, TextColor3 = UI.Colors.Gold, StrokeThickness = 3.5, Parent = tag });
	(tag :: BillboardGui).Parent = player:FindFirstChildOfClass("PlayerGui");
	(crown :: any).Tag = tag
end

local function wear()
	local c = crown
	if not c then
		return
	end
	local character = c.Player.Character
	local head = character and character:FindFirstChild("Head")
	if os.clock() > c.Until or not c.Player.Parent then
		uncrown()
	elseif head and head:IsA("BasePart") then
		if c.Tag then
			c.Tag.Adornee = head
		end
		if c.Model then
			c.Model:PivotTo(CFrame.new(head.Position + Vector3.new(0, head.Size.Y / 2 + 0.25, 0)) * CFrame.Angles(0, if UI.lessMotion() then 0 else os.clock() * 1.6, 0))
		end
	end
end

---------------------------------------------------------------------
-- O portão das NOVAS ZONAS: o tapume enrola para cima e os cones pulam de lado
---------------------------------------------------------------------

type Gate = { Open: number, Want: boolean, Folder: Folder, Dark: BasePart, Bar: BasePart, Bands: { BasePart }, Posts: { BasePart }, Cones: { { Part: BasePart, Home: CFrame, Aside: Vector3 } } }
local gate: Gate? = nil

local function buildGate(): Gate
	local G = L.Gate
	local folder = UI.create("Folder", { Name = "Gate", Parent = FX.Folder() })
	local dark = FX.Block(folder, Vector3.new(0.1, 0.1, G.W), G.Dark)
	local bar = FX.Block(folder, Vector3.new(G.W + 1.4, 1, 1), G.Frame, Enum.PartType.Cylinder)
	local g: Gate = { Open = 0, Want = false, Folder = folder, Dark = dark, Bar = bar, Bands = {}, Posts = {}, Cones = {} }
	for _ = 1, 4 do
		table.insert(g.Bands, FX.Block(folder, Vector3.new(1.3, 1.05, 1.05), G.Band, Enum.PartType.Cylinder))
	end
	for _ = 1, 2 do
		table.insert(g.Posts, FX.Block(folder, Vector3.new(G.Post, 0.1, G.Post), G.Frame))
	end
	local cones = Workspace:FindFirstChild("BarrierCones", true)
	for _, part in if cones then cones:GetDescendants() else {} do
		if part:IsA("BasePart") and math.abs(part.Position.Z) < G.Cones then
			local k = math.round(part.Position.Z / G.ConeStep)
			table.insert(g.Cones, { Part = part, Home = part.CFrame, Aside = if k == 0 then Vector3.new(-2.6, 0, G.ConeStep * 1.5) else Vector3.new(0, 0, G.ConeStep * 0.5 * k) })
		end
	end
	return g
end

local function drawGate(g: Gate)
	local G = L.Gate
	local k = g.Open * g.Open * (3 - 2 * g.Open)
	local high = math.max(G.H * k, 0.05)
	g.Dark.Size = Vector3.new(0.1, high, G.W)
	g.Dark.CFrame = CFrame.new(G.X, L.Ground + high / 2, 0)
	local turn = CFrame.Angles(0, math.rad(90), 0) * CFrame.Angles(k * 9, 0, 0)
	local at = CFrame.new(G.X - 0.25, L.Ground + high, 0)
	g.Bar.CFrame = at * turn
	for i, band in g.Bands do
		band.CFrame = at * CFrame.new(0, 0, (i - 2.5) * G.W / 4) * turn
	end
	for i, post in g.Posts do
		post.Size = Vector3.new(G.Post, high, G.Post)
		post.CFrame = CFrame.new(G.X - 0.2, L.Ground + high / 2, (if i == 1 then -1 else 1) * G.W / 2)
	end
	for _, cone in g.Cones do
		cone.Part.CFrame = cone.Home + cone.Aside * k + Vector3.new(0, math.sin(math.pi * k) * G.Hop, 0)
	end
end

local function stepGate(want: boolean, dt: number)
	local G = L.Gate
	local g = gate
	if not g then
		if not want or math.abs(eyeAt().X - G.X) > G.Far then
			return
		end
		g = buildGate()
		gate = g
	end
	local now = g :: Gate
	if now.Want ~= want then
		now.Want = want
		FX.Sound("Pistons", Vector3.new(G.X, 5, 0))
	end
	local goal = if want then 1 else 0
	if now.Open == goal then
		if not want then
			drawGate(now)
			now.Folder:Destroy()
			gate = nil
		end
		return
	end
	now.Open = if want then math.min(now.Open + dt / G.Time, 1) else math.max(now.Open - dt / G.Time, 0)
	drawGate(now)
end

---------------------------------------------------------------------
-- As pancadas
---------------------------------------------------------------------

local function bill(from: CFrame, velocity: Vector3)
	local K = L.Leak
	local part = FX.Block(FX.Folder(), Vector3.new(K.Bill[1], K.Bill[2], K.Bill[3]), K.Color)
	part.Name = "FxBill"
	FX.Toss(part, from, velocity, Vector3.new(math.random() * 8, math.random() * 6, math.random() * 8), K.Life, L.Ground + 0.1)
end

local function kick(t: Truck, side: number, power: number)
	local K = L.Kick
	if UI.lessMotion() then
		return
	end
	local v = t.KickV + Vector3.new(K.Tap * side * power, K.Lift * power, 0)
	t.KickV = Vector3.new(math.clamp(v.X, -K.Tap * 1.6, K.Tap * 1.6), math.min(v.Y, math.max(K.Max, K.Lift * power)), v.Z)
end

local function struck(at: any)
	local t = truck
	local pos = if typeof(at) == "Vector3" then at elseif typeof(at) == "Instance" and at:IsA("BasePart") then at.Position else nil
	if not (t and pos) then
		return
	end
	local here = t.Base:PointToObjectSpace(pos)
	local side = if here.X >= 0 then 1 else -1
	kick(t, side, 0.6)
	local clock = os.clock()
	if clock - leaked > L.Leak.Gap and near(pos) and not low() and not UI.lessMotion() then
		leaked = clock
		-- escapa pela fresta das portas de trás
		local rear = t.Base * CFrame.new((math.random() - 0.5) * 3, 4.6, C.Size.Long / 2 + 0.2)
		bill(rear, t.Base.LookVector * -(5 + math.random() * 6) + t.Base.RightVector * (math.random() - 0.5) * 10 + Vector3.new(0, 14 + math.random() * 8, 0))
	end
end

local function copyOf(t: Truck, label: string): Model?
	local model = Instance.new("Model")
	for _, piece in t.Pieces do
		if piece.Label == label then
			piece.Part:Clone().Parent = model
		end
	end
	if #model:GetChildren() == 0 then
		return nil
	end
	model.WorldPivot = model:GetBoundingBox()
	return model
end

local function dent(t: Truck, stage: number)
	local face = t.Base * CFrame.new(0, 4, 0)
	FX.Sound("Glass_Crack", face.Position)
	kick(t, if stage % 2 == 0 then -1 else 1, 2)
	say(t, "ARMORED_SAY_" .. stage)
	if not near(face.Position) or low() then
		return
	end
	FX.Puff(face * CFrame.new(0, 3, 0) * CFrame.Angles(math.rad(90), 0, 0), Config.FX.Door.Dust)
	if stage == 2 and not UI.lessMotion() then
		local tooth = copyOf(t, "Dente")
		if tooth then
			FX.Toss(tooth, tooth:GetPivot(), t.Base.LookVector * 12 + t.Base.RightVector * 6 + Vector3.new(0, 26, 0), Vector3.new(9, 4, 7), 2.4, L.Ground + 0.3)
		end
	end
end

local function burst(t: Truck)
	local rear = t.Base * CFrame.new(0, 4, C.Size.Long / 2)
	local calm = UI.lessMotion()
	FX.Sound("Glass_Break", rear.Position)
	FX.Play("Heist", rear.Position - Vector3.new(0, 3.5, 0))
	say(t, "ARMORED_SAY_4")
	if calm then
		return
	end
	t.KickV = Vector3.new(0, L.Kick.Hop, 0)
	if not near(rear.Position) then
		return
	end
	Juice.Shake(0.5, 0.5)
	local back, right = -t.Base.LookVector, t.Base.RightVector
	for _, side in { -1, 1 } do
		local door = copyOf(t, if side < 0 then "PortaE" else "PortaD")
		if door then
			FX.Toss(door, door:GetPivot(), back * 24 + right * side * 13 + Vector3.new(0, 34 + side * 3, 0), Vector3.new(5, side * 7, side * 2), 2.6, L.Ground + 0.5)
		end
	end
	local snackLeft = copyOf(t, "Pastel")
	if snackLeft then
		FX.Toss(snackLeft, snackLeft:GetPivot(), -back * 14 + Vector3.new(0, 30, 0), Vector3.new(7, 2, 5), 2.2, L.Ground + 0.5)
	end
	for _ = 1, math.ceil(L.Leak.Bills * (if low() then Config.FX.LowPuff else 1)) do
		bill(rear * CFrame.new((math.random() - 0.5) * 3.6, (math.random() - 0.5) * 2.6, 0), back * (8 + math.random() * 20) + right * (math.random() - 0.5) * 26 + Vector3.new(0, 20 + math.random() * 18, 0))
	end
end

---------------------------------------------------------------------
-- O quadro
---------------------------------------------------------------------

local function v3(c: { number }): Vector3
	return Vector3.new(c[1], c[2], c[3])
end

local function about(body: CFrame, point: Vector3, turn: CFrame): CFrame
	return body * CFrame.new(point) * turn * CFrame.new(-point)
end

local HINGE_E, HINGE_D = Vector3.new(-L.Hinge[1], L.Hinge[2], L.Hinge[3]), v3(L.Hinge)
local HEAD, SAINT, HORN, HANG, POLE = v3(L.Head), v3(L.Saint), v3(L.Horn), v3(L.Hang), v3(L.Pole)

local function spring(t: Truck, dt: number)
	local K = L.Kick
	if t.Kick.Magnitude < 1e-3 and t.KickV.Magnitude < 1e-2 then
		t.Kick, t.KickV = Vector3.zero, Vector3.zero
		return
	end
	local steps = math.ceil(dt * 90)
	for _ = 1, steps do
		local h = dt / steps
		t.KickV += (t.Kick * -K.Stiff - t.KickV * K.Damp) * h
		t.Kick += t.KickV * h
	end
end

local function pose(t: Truck, clock: number, now: number)
	local calm, base, F = UI.lessMotion(), t.Base, t.Carry
	local k = t.Kick
	local live = if calm then 0 else 1
	local limp = if t.Phase == "leave" and t.Broken then math.sin(clock * 7) * 0.05 * live else 0
	local bounce = (math.sin(clock * 8.5) * L.Bob * math.min(t.V / C.Speed.Road, 1) + math.sin(clock * 43) * L.Tremble) * live
	local body = base * CFrame.new(0, math.max(bounce + k.Y, -0.3), 0) * CFrame.Angles(t.Lean, 0, k.X + limp + 0.014 * t.Stage)
	local wheels = base * CFrame.new(0, math.max(k.Y - 0.3, 0), 0)
	for label, z in L.Axles do
		F[label] = wheels * CFrame.new(0, L.Wheel, z) * CFrame.Angles(-t.S / L.Wheel, 0, 0) * CFrame.new(0, -L.Wheel, -z)
	end
	local rattle = math.clamp(math.abs(k.X) + math.abs(k.Y) * 0.3, 0, 0.18) + 0.03 * t.Stage
	F.PortaE = about(body, HINGE_E, CFrame.Angles(0, -rattle, 0))
	F.PortaD = about(body, HINGE_D, CFrame.Angles(0, rattle * 0.8, 0))
	-- o cachorro: olha para os lados, abaixa a cada amassado e, estourado, treme de raiva
	local shiver = if t.Broken then math.sin(clock * 24) * 0.1 * live else 0
	F.CaoCabeca = about(body, HEAD, CFrame.new(0, -L.Duck * t.Stage - math.abs(k.Y) * 0.4, 0) * CFrame.Angles(math.sin(clock * 4.6) * 0.06 * live, math.sin(clock * 1.3) * 0.28 * live + shiver, k.X))
	F.Santo = about(body, SAINT, CFrame.Angles(0, 0, math.sin(clock * 6) * 0.07 * live - k.X * 2.4))
	F.Buzina = about(body, HORN, if os.clock() - t.HornAt < 0.5 and not calm then CFrame.Angles(math.sin(clock * 46) * 0.12, 0, 0) else CFrame.identity)
	-- a boca: mastiga enquanto tem pastel
	local chew = if t.Phase == "parked" then math.abs(math.sin(clock * 5.5)) * L.Chew * live else 0
	F.Queixo = body * CFrame.new(0, -chew, 0)
	F.Pastel = body * CFrame.new(0, -chew * 0.4, L.Snack.Eat * t.Bites / L.Snack.Bites)
	if t.Stage >= 2 then
		F.PlacaE = about(body, HANG, CFrame.Angles(0.27 + math.sin(clock * 5) * 0.02 * live + math.abs(k.X), 0, 0))
	else
		F.PlacaE = body
	end
	F.Bandeira = about(body, POLE, CFrame.Angles(0, math.sin(clock * 7) * 0.22 * live, math.sin(clock * 3.5) * 0.12 * live))
	for i, piece in t.Live do
		t.Frames[i] = (F[piece.Label] or body) * piece.Rel
	end
	Workspace:BulkMoveTo(t.Parts, t.Frames, Enum.BulkMoveMode.FireCFrameChanged)
	t.Anchor.CFrame = base + Vector3.new(0, L.Bar.Up, 0)
	-- a luz do teto pisca
	local light = t.Light
	local lit = calm or now % 1 < 0.5
	if light and lit ~= t.Lit then
		t.Lit = lit
		light.Color = if lit then Color3.fromRGB(255, 176, 40) else Color3.fromRGB(150, 84, 24)
		local glow = light:FindFirstChildOfClass("PointLight")
		if glow then
			glow.Enabled = lit
		end
	end
end

-- os pedaços do pastel que já foram: um a cada parte da pausa
local function eat(t: Truck, now: number)
	local ends = tonumber(t.Model:GetAttribute("Until"))
	if t.Phase ~= "parked" or not ends then
		return
	end
	local bites = math.clamp(math.floor((1 - (ends - now) / C.Stay) * (L.Snack.Bites + 0.5)), 0, L.Snack.Bites)
	if bites == t.Bites then
		return
	end
	t.Bites = bites
	local mouth = t.Base * CFrame.new(0, L.Snack.Y, L.Snack.Z)
	if near(mouth.Position) and not low() and not UI.lessMotion() then
		FX.Puff(mouth * CFrame.Angles(math.rad(50), 0, 0), L.Crumbs)
	end
end

-- o próprio boneco e ele: andando, a tela põe o boneco de lado (nunca derruba); parado, ele é sólido
local function meet(t: Truck, dt: number)
	local root = rootNow()
	local solid = t.Solid
	local still = t.Phase == "parked" or t.Phase == "cash"
	if not root then
		return
	end
	local at = t.Base:PointToObjectSpace(root.Position)
	local wide, long = C.Size.Wide / 2 + 1.3, C.Size.Long / 2 + 1.2
	local inside = math.abs(at.X) < wide and math.abs(at.Z) < long and at.Y > -3 and at.Y < C.Size.High + 1.5
	if still and not solid.CanCollide and not inside then
		solid.CFrame = t.Base * CFrame.new(0, C.Size.High / 2, 0)
		solid.CanCollide = true
	elseif not still and solid.CanCollide then
		solid.CanCollide = false
	end
	if inside and not solid.CanCollide and not root.Anchored then
		local side = if at.X >= 0 then 1 else -1
		root.CFrame += t.Base.RightVector * side * math.min(C.Ahead.Slide * dt, wide - math.abs(at.X) + 0.05)
	end
end

local function look(t: Truck, first: boolean?)
	local phase = t.Model:GetAttribute("Phase")
	local stage = ArmoredRules.Stage(tonumber(t.Model:GetAttribute("Life")) or 1)
	local broken = phase == "cash" or (phase == "leave" and stage >= #C.Stages and (tonumber(t.Model:GetAttribute("Life")) or 1) <= 0)
	if phase == t.Phase and stage == t.Stage and broken == t.Broken and not first then
		return
	end
	local parked, broke, left = phase == "parked" and t.Phase ~= "parked", broken and not t.Broken, phase == "leave" and t.Phase ~= "leave"
	local worse = stage > t.Stage
	if not first then
		if broke then
			burst(t) -- antes de esconder: as portas que voam são cópias das que estão nele
		elseif worse then
			dent(t, stage)
		end
	end
	t.Phase, t.Stage, t.Broken = tostring(phase), stage, broken
	arrange(t)
	if first then
		return
	end
	if parked then
		honk(t)
	elseif left and not broken then
		say(t, "ARMORED_SAY_5")
	end
	local top = tonumber(t.Model:GetAttribute("Top"))
	if broke and top then
		crownFor(top)
	end
end

local function begin(model: Model)
	local pieces = build()
	letter(pieces)
	snack(pieces)
	local folder = UI.create("Folder", { Name = "CarroForteTela", Parent = FX.Folder() })
	local function ghost(name: string, size: Vector3): BasePart
		local part = FX.Block(folder, size, { 255, 255, 255 })
		part.Name, part.Transparency = name, 1
		return part
	end
	local anchor = ghost("Anchor", Vector3.one * 0.2)
	local solid = ghost("Solid", Vector3.new(C.Size.Wide - 0.2, C.Size.High - 0.4, C.Size.Long))
	local motion = model:GetAttribute("Motion")
	local s = if typeof(motion) == "Vector3" then motion.X else 0
	local t: Truck = {
		Model = model, Start = tonumber(model:GetAttribute("Start")) or Workspace:GetServerTimeNow(), S = s, V = 0, Base = CFrame.identity, Slept = 0,
		Folder = folder, Pieces = pieces, Live = {}, Parts = {}, Frames = {}, Carry = {},
		Stage = 0, Phase = "", Broken = false, Bites = 0, Kick = Vector3.zero, KickV = Vector3.zero, Lean = 0,
		Anchor = anchor, Solid = solid, Horn = buildHorn(anchor), HornAt = -1e9, Light = nil, Lit = true, Board = buildBoard(anchor), Painted = 0, Smoked = 0,
	}
	for _, piece in pieces do
		if piece.Label == "Luz" then
			t.Light = piece.Part
			piece.Part.Material = Enum.Material.Neon
			if not low() then
				UI.create("PointLight", { Range = 16, Brightness = 1.4, Color = Color3.fromRGB(255, 176, 40), Shadows = false, Parent = piece.Part })
			end
		end
	end
	truck = t
	look(t, true)
end

local function finish()
	local t = truck
	if not t then
		return
	end
	truck = nil
	for _, piece in t.Pieces do
		piece.Part:Destroy()
	end
	t.Folder:Destroy()
	t.Board.Gui:Destroy()
	t.Horn:Destroy()
end

local function step(dt: number)
	wear()
	local t = truck
	if not t then
		if gate then
			stepGate(false, dt)
		end
		return
	end
	local now, clock = Workspace:GetServerTimeNow(), os.clock()
	-- onde ele está agora: o que o servidor mandou por último mais o que ele andou desde então
	local motion = t.Model:GetAttribute("Motion")
	if typeof(motion) == "Vector3" then
		local moving = t.Phase == "roll" or t.Phase == "leave"
		local goal = motion.X + (if moving then motion.Y * math.clamp(now - t.Start - motion.Z, 0, 0.5) else 0)
		local v = if moving then motion.Y else 0
		local lean = math.clamp((v - t.V) / math.max(dt, 1 / 120) * 0.004, -0.06, 0.06)
		t.Lean += ((if UI.lessMotion() then 0 else lean) - t.Lean) * (1 - math.exp(-5 * dt))
		t.V += (v - t.V) * (1 - math.exp(-6 * dt))
		t.S += v * dt
		t.S = if math.abs(goal - t.S) > 20 then goal else t.S + (goal - t.S) * (1 - math.exp(-8 * dt))
	end
	local x, z, ux, uz = ArmoredRules.At(t.S)
	local at = Vector3.new(x, L.Ground, z)
	t.Base = CFrame.lookAt(at, at + Vector3.new(ux, 0, uz))
	look(t)
	meet(t, dt)
	stepGate(if t.Phase == "leave" then x > L.Gate.Back else t.Phase == "roll" and x > L.Gate.Shut, dt)
	local far = (at - eyeAt()).Magnitude
	t.Slept += dt
	if far > L.Far and t.Slept < L.FarStep then
		return
	end
	t.Slept = 0
	spring(t, math.min(dt, 0.1))
	eat(t, now)
	pose(t, clock, now)
	-- parou no caminho com gente na frente: buzina
	if t.Phase == "roll" and typeof(motion) == "Vector3" and motion.Y < C.Speed.Crawl + 0.5 and motion.X > C.Speed.GateLong and ArmoredRules.Eta(motion.X) > 1 then
		honk(t)
	end
	if t.Horn.Enabled and os.clock() - t.HornAt > L.HornTime then
		t.Horn.Enabled = false
	end
	if clock - t.Painted > 0.1 then
		t.Painted = clock
		paint(t, now)
	end
	if t.Broken and far < L.Near and clock - t.Smoked > L.Smoke.Gap and not low() and not UI.lessMotion() then
		t.Smoked = clock
		FX.Puff(t.Base * CFrame.new(-1.2, 4.4, -5.2) * CFrame.Angles(math.rad(90), 0, 0), L.Smoke)
	end
end

function ArmoredTruck.Eta(): number?
	local lesson = player:GetAttribute("Tutorial")
	if type(lesson) ~= "number" or lesson <= Config.Tutorial.Steps then
		return nil -- quem ainda está na lição não é chamado
	end
	local t = truck
	local now = Workspace:GetServerTimeNow()
	local left = if t then ArmoredRules.Eta(t.S) else ArmoredRules.Next(now) - now + ArmoredRules.Eta(0)
	if t and t.Phase ~= "roll" then
		return nil
	end
	return if left <= C.Counter then left else nil
end

function ArmoredTruck.Start()
	local function watch(child: Instance)
		if child:IsA("Model") and child.Name == "CarroForte" and child:GetAttribute("Start") ~= nil then
			finish()
			begin(child)
		end
	end
	Workspace.ChildAdded:Connect(watch)
	Workspace.ChildRemoved:Connect(function(child)
		local t = truck
		if t and t.Model == child then
			finish()
		end
	end)
	for _, child in Workspace:GetChildren() do
		watch(child)
	end
	local effect = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Effect");
	(effect :: any).OnClientEvent:Connect(function(_: any, at: any, extra: any)
		if type(extra) == "table" and extra.Truck == true then
			struck(at)
		end
	end)
	local warned = false
	RunService.Heartbeat:Connect(function(dt: number)
		local ok, err = pcall(step, dt)
		if not ok and not warned then
			warned = true
			warn("[ArmoredTruck]", err)
		end
	end)
end

return ArmoredTruck
