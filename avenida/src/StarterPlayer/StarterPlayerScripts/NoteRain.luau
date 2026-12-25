--[[
	NoteRain (ModuleScript em StarterPlayer > StarterPlayerScripts)
	A chuva de notas na tela (Config.NoteRain; as contas no Shared/NoteRules): as notas que o Game/NoteRain soltou para este jogador, e só ele vê.
	Saem voando do lugar que estourou (o carro-forte) ou caem do céu balançando, quicam e ficam girando no chão até alguém passar: a nota voa para
	o corpo, o som sobe um tom e o "+$" soma. A tela pega na hora em que ele encosta; se o servidor não confirmar em Wait segundos, ela volta.
	Nos últimos segundos piscam de tamanho e somem. O dinheiro é sempre o do servidor. A cara da nota é a das notas do começo (Config.Start.Look).
	Menos movimento: já aparecem no lugar, paradas. Gráficos leves: sem o brilho no chão nem as estrelinhas.
	O data.Look = "Coin" troca a nota pela moeda do porquinho (a senha do dia, Config.DailyCode.Coin): o resto é igual.
	  NoteRain.Start()
	  NoteRain.Add(data) / NoteRain.Got(data) - os avisos NotesDrop e NotesGot do servidor (a conferência ao vivo também os chama)
	  NoteRain.Sum(amount)                    - soma no "+$" de cima da cabeça (as pilhas do Banco Cofrão, o CofraoPiles, usam o mesmo)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Format = require(Shared:WaitForChild("Format"))
local NoteRules = require(Shared:WaitForChild("NoteRules"))
local FX = require(script.Parent:WaitForChild("FX"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local NoteRain = {}

local C = Config.NoteRain
local S = Config.Start
local L = S.Look
local player = Players.LocalPlayer

type Note = {
	Model: Model, Parts: { BasePart }, Rel: { CFrame }, Size: { Vector3 }, Gold: boolean, Kind: string,
	Glow: BasePart?,
	At: CFrame, -- o meio dela no chão, de frente para quem estava ali
	Floor: Vector3,
	Now: number, -- o tamanho em que está desenhada
	Taken: number?, From: CFrame?, Gone: boolean?,
}
type Rain = {
	Id: number, Points: { NoteRules.Point }, Values: { number }, From: Vector3?, At: number, Seconds: number, Sky: boolean, Floor: number,
	Mask: number, Taken: number, Notes: { Note }, Over: number?,
}
local rains: { Rain } = {}
local folder: Folder? = nil
local spare: { [string]: { Model } } = {} -- as já usadas de cada tipo, para não montar tudo de novo na próxima chuva
local last: Vector3? = nil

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

---------------------------------------------------------------------
-- As notas
---------------------------------------------------------------------

-- a moeda do porquinho (a senha do dia): um disco gordo com o focinho em relevo, dos dois lados; a dos marcos é cor-de-rosa, e maior
local function coinModel(gold: boolean): Model
	local M = Config.DailyCode.Coin
	local made = Instance.new("Model")
	made.Name = "MoedaPorco"
	local skin = if gold then M.Pink else M.Gold
	local function disc(wide: number, thick: number, color: { number }, x: number, y: number)
		local part = FX.Block(made, Vector3.new(thick, wide, wide), color, Enum.PartType.Cylinder)
		part.CFrame = CFrame.new(x, y, 0) * CFrame.Angles(0, math.rad(90), 0)
	end
	disc(M.Size, 0.36, skin.Rim, 0, 0)
	disc(M.Size * 0.8, 0.42, skin.Face, 0, 0)
	disc(M.Size * 0.5, 0.5, skin.Rim, 0, 0)
	for side = -1, 1, 2 do
		disc(M.Size * 0.12, 0.56, skin.Dark, side * M.Size * 0.1, 0)
	end
	made.WorldPivot = CFrame.identity
	made:ScaleTo(if gold then C.Gold.Scale else 1)
	return made
end

-- a do Blender (NotaChao) ou, se ela ainda não foi enviada, uma de peças do mesmo tamanho; a dourada é a mesma, de outra cor
local function noteModel(gold: boolean, kind: string): Model
	local ready = spare[kind] and table.remove(spare[kind])
	if ready then
		return ready
	elseif string.sub(kind, 1, 4) == "Coin" then
		return coinModel(gold)
	end
	local model = FX.Prop("NotaChao")
	if not model then
		local made = Instance.new("Model")
		made.Name, model = "NotaChao", made
		local function piece(size: Vector3, color: { number }, neon: boolean?)
			local part = FX.Block(made, size, color)
			if neon then
				part.Material = Enum.Material.Neon
			end
			return part
		end
		piece(Vector3.new(3.3, 1.8, 0.3), L.Bill)
		piece(Vector3.new(2.9, 1.4, 0.36), L.Pale, true)
		piece(Vector3.new(2.6, 1.1, 0.42), L.Bill)
		piece(Vector3.new(0.52, 0.95, 0.95), L.Gold).CFrame = CFrame.Angles(0, math.rad(90), 0)
		made.WorldPivot = CFrame.identity
	end
	local built = model :: Model
	built:ScaleTo(built:GetScale() * L.Scale * C.Scale * (if gold then C.Gold.Scale else 1))
	if gold then
		for _, part in built:GetDescendants() do
			if part:IsA("BasePart") and part.Color.G >= part.Color.R then
				part.Color = rgb(C.Gold.Bill):Lerp(Color3.new(1, 1, 1), math.clamp(part.Color.R, 0, 1) * 0.6)
			end
		end
	end
	return built
end

-- a altura do chão embaixo do ponto
local function groundAt(x: number, z: number, y: number): number
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	local skip: { Instance } = {}
	for _, other in Players:GetPlayers() do
		if other.Character then
			table.insert(skip, other.Character)
		end
	end
	params.FilterDescendantsInstances = skip
	params.RespectCanCollide = true
	local hit = Workspace:Raycast(Vector3.new(x, y + L.Above, z), Vector3.new(0, -L.Above - 12, 0), params)
	return if hit then hit.Position.Y else y
end

local function place(): Folder
	local f = folder
	if not (f and f.Parent) then
		f = UI.create("Folder", { Name = "AvenidaNoteRain", Parent = Workspace })
		folder = f
	end
	return f :: Folder
end

local function retire(note: Note)
	if not note.Gone then
		note.Gone = true
		note.Model.Parent = nil
		for n, part in note.Parts do
			part.Size = note.Size[n]
			part.CFrame = note.Rel[n]
		end
		note.Model.WorldPivot = CFrame.identity
		spare[note.Kind] = spare[note.Kind] or {}
		table.insert(spare[note.Kind], note.Model)
	end
	if note.Glow then
		note.Glow:Destroy()
		note.Glow = nil
	end
end

local function build(rain: Rain, gold: number, look: string?)
	local root = rootNow()
	for i, p in rain.Points do
		local floor = Vector3.new(p.X, groundAt(p.X, p.Z, rain.Floor), p.Z)
		local at = floor + Vector3.new(0, C.Lift, 0)
		local face = if root then Vector3.new(root.Position.X, at.Y, root.Position.Z) else at + Vector3.zAxis
		local golden = i > #rain.Points - gold
		local kind = (if look == "Coin" then "Coin" else "Bill") .. (if golden then "+" else "")
		local model = noteModel(golden, kind)
		local note: Note = {
			Model = model, Parts = {}, Rel = {}, Size = {}, Gold = golden, Kind = kind, Floor = floor, Now = -1,
			At = if (face - at).Magnitude > 0.5 then CFrame.lookAt(at, face) else CFrame.new(at),
		}
		local pivot = model:GetPivot()
		for _, d in model:GetDescendants() do
			if d:IsA("BasePart") then
				table.insert(note.Parts, d)
				table.insert(note.Rel, pivot:ToObjectSpace(d.CFrame))
				table.insert(note.Size, d.Size)
			end
		end
		rain.Notes[i] = note
	end
end

-- onde a nota está e virada para onde: voando do estouro, caindo do céu, quicando ou girando no lugar
local function pose(rain: Rain, i: number, note: Note, age: number, still: boolean): CFrame
	local lean = CFrame.Angles(math.rad(L.Tilt), 0, 0)
	if still then
		return note.At * lean
	end
	local since = age - (i - 1) * C.Wave
	local air = NoteRules.Lands(1, rain.Sky)
	local at = note.At.Position
	if since < air then
		local k = math.clamp(since / air, 0, 1)
		local from = rain.From
		if from then
			local spot = from:Lerp(at, k) + Vector3.new(0, C.Arc * 4 * k * (1 - k), 0)
			return CFrame.new(spot) * note.At.Rotation * CFrame.Angles((1 - k) * (7 + i % 4), k * 9 + i, (1 - k) * (i % 3 - 1) * 5)
		end
		local swing = math.sin(k * 9 + i) * (1 - k)
		return CFrame.new(at + Vector3.new(swing * C.Sway, C.Height * (1 - k), math.cos(k * 7 + i * 2) * (1 - k) * C.Sway))
			* note.At.Rotation * CFrame.Angles(math.rad(70) * (1 - k), k * 5 + i, swing)
	end
	local down = since - air
	local lift = math.sin(down * 2 * math.pi / L.BobTime + i * 0.8) * L.Bob
	if down < C.Bounce.Time then
		local k = down / C.Bounce.Time
		lift = math.abs(math.sin(k * math.pi * 2)) * C.Bounce.High * (1 - k) + lift * k
	end
	return note.At * CFrame.new(0, lift, 0) * CFrame.Angles(0, math.rad(down * L.Spin + i * 28), 0) * lean
end

local function scaled(note: Note, size: number, frame: CFrame)
	local k = math.max(size, 0.02)
	for n, part in note.Parts do
		local rel = note.Rel[n]
		part.Size = note.Size[n] * k
		part.CFrame = frame * CFrame.new(rel.Position * k) * rel.Rotation
	end
	note.Now = size
	if not note.Model.Parent then
		note.Model.Parent = place()
	end
end

---------------------------------------------------------------------
-- "+$571": soma as notas em cima da cabeça
---------------------------------------------------------------------

local sum, sumAt = 0, -1e9
local sumGui: BillboardGui? = nil
local sumLabel: TextLabel? = nil

local function addSum(root: BasePart, amount: number, now: number)
	local W = C.Sum
	sum = if now - sumAt > W.Hold + W.Fade then amount else sum + amount
	sumAt = now
	local gui, label = sumGui, sumLabel
	if not (gui and label and gui.Parent) then
		gui = UI.create("BillboardGui", { Name = "AvenidaNoteSum", AlwaysOnTop = true, LightInfluence = 0, ResetOnSpawn = false, StudsOffsetWorldSpace = Vector3.new(0, W.Up, 0) })
		label = UI.label({ Name = "Text", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(1, 0.8), Font = UI.TitleFont, TextColor3 = UI.Colors.Gain, StrokeThickness = 3.5, Parent = gui });
		(gui :: BillboardGui).Parent = player:FindFirstChildOfClass("PlayerGui")
		sumGui, sumLabel = gui, label
	end
	if gui and label then
		local scale = UI.currentScale()
		gui.Adornee, gui.Enabled, gui.Size = root, true, UDim2.fromOffset(W.W * scale, W.H * scale)
		label.Text = "+$" .. Format.Short(sum)
		UI.pulse(label, 0.3)
	end
end

local function paintSum(now: number)
	local gui, label = sumGui, sumLabel
	if not (gui and label and gui.Enabled) then
		return
	end
	local k = math.clamp((now - sumAt - C.Sum.Hold) / C.Sum.Fade, 0, 1)
	label.TextTransparency = k
	local stroke = label:FindFirstChildOfClass("UIStroke")
	if stroke then
		stroke.Transparency = k
	end
	gui.Enabled = k < 1
end

---------------------------------------------------------------------
-- O quadro
---------------------------------------------------------------------

local function take(rain: Rain, i: number, note: Note, root: BasePart, age: number, now: number)
	note.Taken, note.From = now, pose(rain, i, note, age, UI.lessMotion())
	rain.Taken = NoteRules.Add(rain.Taken, i)
	addSum(root, rain.Values[i], now)
	local count = #rain.Notes
	FX.Sound(if note.Gold then "Grab_Raro" else "Grab_Comum", nil, S.Volume, NoteRules.Pitch(count - NoteRules.Left(rain.Taken, count), count))
	if note.Glow then
		note.Glow.Transparency = 1
	end
	if not low() then
		FX.Puff(CFrame.new(note.At.Position) * CFrame.Angles(math.rad(90), 0, 0), S.Spark)
	end
end

local function drawNote(rain: Rain, i: number, note: Note, root: BasePart?, age: number, now: number, eye: Vector3, parts: { BasePart }, frames: { CFrame })
	local still = UI.lessMotion()
	local grabbed = note.Taken
	if grabbed and note.From then
		-- voa para o meio do corpo, encolhendo
		local k = math.clamp((now - grabbed) / L.Fly, 0, 1)
		if k >= 1 or not root then
			note.Model.Parent = nil
			note.Now = -1
		else
			scaled(note, 1 - 0.75 * k * k, (note.From :: CFrame):Lerp(root.CFrame * CFrame.new(0, 0.4, 0), k * k))
		end
		return
	end
	local size = NoteRules.Size(age, i, rain.Seconds, rain.Sky)
	if rain.Over then
		size *= math.clamp(1 - (now - rain.Over) / L.Pop, 0, 1)
	end
	if size <= 0 then
		return
	end
	local landed = age >= NoteRules.Lands(i, rain.Sky)
	if landed and not note.Glow and not low() then
		local G = C.Disc
		local glow = FX.Block(place(), Vector3.new(0.08, G.Size, G.Size), if note.Gold then C.Gold.Glow else L.Glow.Color, Enum.PartType.Cylinder)
		glow.Name, glow.Material, glow.Transparency = "Glow", Enum.Material.Neon, G.Alpha
		glow.CFrame = CFrame.new(note.Floor + Vector3.new(0, 0.05, 0)) * CFrame.Angles(0, 0, math.rad(90))
		note.Glow = glow
	end
	local frame = pose(rain, i, note, age, still)
	if math.abs(size - note.Now) > 0.004 or not note.Model.Parent then
		scaled(note, size, frame)
	elseif not still and (note.At.Position - eye).Magnitude < (if low() then L.Near / 2 else L.Near) then
		for k, part in note.Parts do
			table.insert(parts, part)
			table.insert(frames, frame * note.Rel[k])
		end
	end
end

local function step(now: number)
	paintSum(now)
	if #rains == 0 then
		last = nil
		return
	end
	local root = rootNow()
	local clock = Workspace:GetServerTimeNow()
	local camera = Workspace.CurrentCamera
	local eye = if camera then camera.CFrame.Position else Vector3.zero
	local at = root and root.Position
	local before = last or at
	last = at
	if at and before and (at - before).Magnitude > C.Jump then
		before = at
	end
	local awake = root ~= nil and (root.Parent :: Instance):GetAttribute("Knocked") ~= true
	local parts: { BasePart }, frames: { CFrame } = {}, {}
	for k = #rains, 1, -1 do
		local rain = rains[k]
		local age = clock - rain.At
		if age > rain.Seconds + 0.4 or (rain.Over and now - rain.Over > L.Pop) then
			for _, note in rain.Notes do
				retire(note)
			end
			table.remove(rains, k)
			continue
		end
		-- as que o servidor pagou e as que a tela acabou de pegar
		rain.Taken = rain.Mask
		for i, note in rain.Notes do
			if note.Taken and not NoteRules.Has(rain.Mask, i) then
				if now - note.Taken < C.Wait then
					rain.Taken = NoteRules.Add(rain.Taken, i)
				else
					note.Taken, note.From = nil, nil -- o servidor não viu: volta para o chão
					if note.Glow then
						note.Glow.Transparency = C.Disc.Alpha
					end
				end
			end
		end
		if root and at and before and not rain.Over then
			if awake and at.Y - rain.Floor <= C.High then
				for _, i in NoteRules.Sweep(rain.Points, rain.Taken, { X = before.X, Z = before.Z }, { X = at.X, Z = at.Z }, C.Reach, age, rain.Sky) do
					take(rain, i, rain.Notes[i], root, age, now)
				end
			end
			for i, note in rain.Notes do
				if not note.Taken and NoteRules.Has(rain.Mask, i) then
					take(rain, i, note, root, age, now) -- o servidor viu primeiro
				end
			end
		end
		for i, note in rain.Notes do
			drawNote(rain, i, note, root, age, now, eye, parts, frames)
		end
	end
	if #parts > 0 then
		Workspace:BulkMoveTo(parts, frames, Enum.BulkMoveMode.FireCFrameChanged)
	end
end

function NoteRain.Add(data: any)
	local rain: Rain = {
		Id = data.Id, Points = data.Points, Values = data.Values, From = data.From, At = data.At, Seconds = data.Seconds, Sky = data.From == nil,
		Floor = data.Floor or 0, Mask = 0, Taken = 0, Notes = {},
	}
	build(rain, data.Gold or 0, data.Look)
	table.insert(rains, rain)
	FX.Sound("Notas", data.From, 1)
end

function NoteRain.Got(data: any)
	for _, rain in rains do
		if rain.Id == data.Id then
			rain.Mask = data.Mask
			rain.Over = if data.Over then os.clock() else rain.Over
		end
	end
end

function NoteRain.Sum(amount: number)
	local root = rootNow()
	if root then
		addSum(root, amount, os.clock())
	end
end

function NoteRain.Start()
	local Remotes = ReplicatedStorage:WaitForChild("Remotes")
	Remotes:WaitForChild("Event").OnClientEvent:Connect(function(kind: any, data: any)
		if type(data) ~= "table" then
			return
		elseif kind == "NotesDrop" then
			NoteRain.Add(data)
		elseif kind == "NotesGot" then
			NoteRain.Got(data)
		end
	end)
	local warned = false
	RunService.Heartbeat:Connect(function()
		local ok, err = pcall(step, os.clock())
		if not ok and not warned then
			warned = true
			warn("[NoteRain]", err)
		end
	end)
end

return NoteRain
