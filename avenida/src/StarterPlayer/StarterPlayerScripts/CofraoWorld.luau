--[[
	CofraoWorld (ModuleScript em StarterPlayer > StarterPlayerScripts): o Banco Cofrão se mexendo, na tela de todo mundo. O servidor (Game/Cofrao) só
	escreve o estado do golpe nos atributos do modelo; cada tela desenha dali, com as contas do CofraoRules e o relógio do servidor. Quem entra no
	meio vê certo. Sem o Banco no mapa (a zona 6 fechada), não faz nada.
	  a porta      as trancas recolhem em roda, o volante gira e ela abre para o saguão; na volta, bate e as trancas correm
	  a furadeira  o tatuzão aparece na frente da porta, cava, esquenta, e sai pulando do caminho quando ela abre
	  o cofre      a luz dourada, as moedas rolando para fora e o ponteiro do relógio
	  a rua        a placa BANCO ABRE EM 4:32 pendurada na porta e a moeda que o porco do telhado engole; de perto ele pisca e abana as orelhas
	  o corpo      ninguém fica no caminho da porta nem dentro da furadeira: a tela de cada um leva o próprio boneco para o lado
	  CofraoWorld.Start()
	  CofraoWorld.Bank(): Bank?                   o Banco no mapa (Model e Frame, o quadro do prédio), ou nil
	  CofraoWorld.View(): CofraoRules.View?       os números do golpe, como o servidor os escreveu
	  CofraoWorld.Heat(view, now): (n, n, bool)   o progresso, o calor e se está fervendo, com o toque do ESFRIAR já contado
	  CofraoWorld.Cooled(now)                     o ESFRIAR foi apertado: o calor cai na hora e sai o vapor (o servidor confirma em seguida)
	Gráficos leves: sem faísca, fumaça, moeda rolando nem luz nova. Menos movimento: a porta abre; nada treme, pula ou rola.
]]

local ContentProvider = game:GetService("ContentProvider")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local CofraoRules = require(Shared:WaitForChild("CofraoRules"))
local Config = require(Shared:WaitForChild("Config"))
local CritterMoves = require(Shared:WaitForChild("CritterMoves"))
local Locale = require(Shared:WaitForChild("Locale"))
local FX = require(script.Parent:WaitForChild("FX"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local CofraoWorld = {}

local C = Config.Cofrao
local L = Config.CofraoLook
local D = L.Drill
local player = Players.LocalPlayer

type Piece = { Part: BasePart, Rel: CFrame }
type Drill = {
	Body: { Piece }, Bit: { Piece }, Needle: { Piece }, All: { BasePart },
	Nose: BasePart, Hot: BasePart, Solid: BasePart, Jets: { ParticleEmitter }, Hum: Sound?,
	At: CFrame?, -- onde o corpo está desenhado
	Born: number, Spin: number,
	Made: boolean, -- é a do Blender?
}
export type Bank = {
	Model: Model, Frame: CFrame, Register: Instance?,
	Phase: string?, -- a fase da última vez que a tela olhou
	Door: Model?, Hinge: CFrame, Leaf: { Piece }, Wheel: { Piece }, Pins: { { Piece } }, Axes: { Vector3 }, Hub: Vector3,
	Clock: Model?, Dial: CFrame, Hand: { Piece },
	Pig: Model?, Slot: CFrame, Coin: { Piece },
	Ears: { Piece }, EarAt: Vector3, Whites: { { Part: BasePart, Color: Color3 } }, Asleep: boolean, Flap: boolean, -- a cara do porco: de olho fechado? abanando as orelhas?
	Dirty: boolean, Pose: string, Clicks: number, Shut: boolean,
	Drill: Drill?, Coins: { BasePart }, Lamp: PointLight?, Sign: { Parts: { BasePart }, Time: TextLabel, Text: string }?,
	Far: number,
}
local bank: Bank? = nil
local cooled: { At: number, Heat: number, Stamp: number }? = nil -- o ESFRIAR apertado que o servidor ainda não confirmou

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

local function vec(v: { number }): Vector3
	return Vector3.new(v[1], v[2], v[3])
end

local function low(): boolean
	return player:GetAttribute("LowGfx") == true
end

local function ease(k: number): number
	k = math.clamp(k, 0, 1)
	return k * k * (3 - 2 * k)
end

---------------------------------------------------------------------
-- As peças que se mexem
---------------------------------------------------------------------

-- o lugar de cada peça com tudo fechado, que é como o servidor a mandou: guardado na primeira vez que a tela a vê
local homes: { [BasePart]: CFrame } = setmetatable({}, { __mode = "k" }) :: any

-- as peças de cada rótulo de uma âncora (os Models <rótulo> que o Swaps monta, ou os da versão em blocos), no quadro dela
local function gather(anchor: Model, at: CFrame): { [string]: { Piece } }
	local out: { [string]: { Piece } } = {}
	for _, part in anchor:GetDescendants() do
		local group = part.Parent
		if part:IsA("BasePart") and group and group ~= anchor and anchor:GetAttribute("Pivot_" .. group.Name) ~= nil then
			local rel = homes[part] or at:ToObjectSpace(part.CFrame)
			homes[part] = rel
			local list = out[group.Name] or {}
			out[group.Name] = list
			table.insert(list, { Part = part, Rel = rel })
		end
	end
	return out
end

local function collect(b: Bank)
	b.Dirty, b.Pose = false, ""
	if b.Door then
		local found = gather(b.Door, b.Hinge)
		b.Leaf, b.Wheel = found.Disco or {}, found.Volante or {}
		for i = 1, C.Door.Pins do
			b.Pins[i] = found["Pino" .. i] or {}
			b.Axes[i] = b.Door:GetAttribute("Axis_Pino" .. i) or Vector3.zero
		end
		b.Hub = b.Door:GetAttribute("Pivot_Volante") or Vector3.zero
	end
	if b.Clock then
		b.Hand = gather(b.Clock, b.Dial).Ponteiro or {}
	end
	if b.Pig then
		for _, eye in b.Whites do
			eye.Part.Color = eye.Color
		end
		local found = gather(b.Pig, b.Slot)
		b.Coin, b.Ears, b.Whites, b.Asleep = found.Moeda or {}, found.Orelhas or {}, {}, false
		b.EarAt = b.Pig:GetAttribute("Pivot_Orelhas") or Vector3.zero
		for _, piece in found.Olhos or {} do
			if piece.Part.Color.R > 0.9 then -- (só o branco: a pupila já é da cor da máscara)
				table.insert(b.Whites, { Part = piece.Part, Color = piece.Part.Color })
			end
		end
	end
end

local parts: { BasePart }, frames: { CFrame } = {}, {}
local function put(list: { Piece }, at: CFrame)
	for _, piece in list do
		table.insert(parts, piece.Part)
		table.insert(frames, at * piece.Rel)
	end
end

local function flush()
	if #parts > 0 then
		Workspace:BulkMoveTo(parts, frames, Enum.BulkMoveMode.FireCFrameChanged)
		table.clear(parts)
		table.clear(frames)
	end
end

---------------------------------------------------------------------
-- A porta e o relógio
---------------------------------------------------------------------

local function spot(b: Bank, at: { number }): Vector3
	return b.Frame * vec(at)
end

local function drawDoor(b: Bank, phase: string, left: number)
	-- parada, não gasta nada: só o que anda é escrito de novo
	local moving = phase == "Opening" or phase == "Closing"
	local pose = if moving then "" else phase
	if not moving and b.Pose == pose then
		return
	end
	b.Pose = pose
	local swing = b.Hinge * CFrame.Angles(0, -math.rad(C.Door.Angle) * CofraoRules.DoorTurn(phase, left), 0)
	put(b.Leaf, swing)
	put(b.Wheel, swing * CFrame.new(b.Hub) * CFrame.Angles(0, 0, math.rad(CofraoRules.Wheel(phase, left))) * CFrame.new(-b.Hub))
	local out = 0
	for i, list in b.Pins do
		local k = CofraoRules.Pin(i, phase, left)
		put(list, swing * CFrame.new(b.Axes[i] * (C.Door.Slide * k)))
		out += if k > 0.5 then 1 else 0
	end
	-- o barulho: um estalo por tranca, cada um mais agudo; e o tranco da porta batendo
	if moving and out ~= b.Clicks then
		FX.Sound("UiTab", spot(b, C.Door.At), 0.7, 0.8 + 0.06 * out)
	end
	b.Clicks = out
	local shut = CofraoRules.DoorTurn(phase, left) <= 0
	if phase == "Closing" and shut and not b.Shut then
		FX.Sound("Pistons", spot(b, C.Door.At), 1, 0.7)
		local camera = Workspace.CurrentCamera
		if camera and (camera.CFrame.Position - spot(b, C.Door.At)).Magnitude < 60 then
			Juice.Shake(0.35, 0.3)
		end
		if not low() then
			for _, y in { 2.4, 8, 13.6 } do
				FX.Puff(b.Frame * CFrame.new(if y == 8 then -7.6 else 0, y, 29.6), Config.FX.Door.Dust, 0.6)
			end
		end
	end
	b.Shut = shut
end

local function drawHand(b: Bank, phase: string, left: number)
	if phase == "Open" then
		put(b.Hand, b.Dial * CFrame.Angles(0, 0, 2 * math.pi * (1 - math.clamp(left / C.Open, 0, 1))))
	end
end

---------------------------------------------------------------------
-- A furadeira
---------------------------------------------------------------------

-- sem o modelo do Blender: o mesmo tatu em peças { rótulo, tamanho, lugar, cor, forma, giro em Y }
local SHELL, BAND, SKIN, INK, IRON, RUBBER = { 240, 124, 40 }, { 255, 176, 84 }, { 246, 206, 160 }, { 30, 26, 44 }, { 176, 186, 200 }, { 226, 58, 62 }
local BLOCKS: { { any } } = {
	{ "Casco", { 4.2, 4.2, 4.2 }, { 0, 4.3, -2.2 }, SHELL, "Ball" }, { "Casco", { 3.3, 3.3, 3.3 }, { 0, 4.2, -3.5 }, BAND, "Ball" },
	{ "Casco", { 0.5, 4.5, 4.5 }, { 0, 4.3, -1.6 }, BAND, "Cylinder", 90 }, { "Pele", { 2.9, 2.9, 2.9 }, { 0, 4.3, -0.7 }, SKIN, "Ball" },
	{ "Mascara", { 0.9, 2.9, 2.9 }, { 0, 4.7, -0.6 }, INK, "Cylinder", 90 }, { "Olho", { 0.9, 0.9, 0.9 }, { -0.7, 5.2, 0.2 }, { 255, 255, 255 }, "Ball" },
	{ "Olho", { 0.9, 0.9, 0.9 }, { 0.7, 5.2, 0.2 }, { 255, 255, 255 }, "Ball" }, { "Mandril", { 0.9, 1.7, 1.7 }, { 0, 4.2, 0 }, IRON, "Cylinder", 90 },
	{ "Broca", { 0.5, 1.4, 1.4 }, { 0, 4.2, 0.55 }, IRON, "Cylinder", 90 }, { "Broca", { 0.4, 0.95, 0.95 }, { 0, 4.2, 0.85 }, BAND, "Cylinder", 90 },
	{ "Broca", { 0.4, 0.5, 0.5 }, { 0, 4.2, 1.1 }, IRON, "Cylinder", 90 }, { "Broca", { 0.4, 1.7, 0.4 }, { 0, 4.2, 0.6 }, BAND },
	{ "Perna", { 2.9, 0.7, 0.7 }, { -1.3, 1.4, -1.4 }, IRON, "Cylinder", 0, 90 }, { "Perna", { 2.9, 0.7, 0.7 }, { 1.3, 1.4, -1.4 }, IRON, "Cylinder", 0, 90 },
	{ "Perna", { 2.9, 0.7, 0.7 }, { 0, 1.4, -4 }, IRON, "Cylinder", 0, 90 }, { "Pata", { 1.3, 1.3, 1.3 }, { -1.3, 0.4, -1.4 }, SKIN, "Ball" },
	{ "Pata", { 1.3, 1.3, 1.3 }, { 1.3, 0.4, -1.4 }, SKIN, "Ball" }, { "Pata", { 1.3, 1.3, 1.3 }, { 0, 0.4, -4 }, SKIN, "Ball" },
	{ "Manopla", { 1.3, 0.6, 0.6 }, { -1.52, 4.24, -4.2 }, RUBBER, "Cylinder", 90 }, { "Manopla", { 1.3, 0.6, 0.6 }, { 1.52, 4.24, -4.2 }, RUBBER, "Cylinder", 90 },
	{ "Mostrador", { 0.4, 2, 2 }, { 0, 5.7, -3.4 }, { 255, 255, 255 }, "Cylinder", 90, D.DialTilt }, { "Ponteiro", { 0.2, 0.9, 0.16 }, { 0.39, 5.5, -3.7 }, RUBBER, nil, 0, -120 },
}

local function jet(parent: BasePart, name: string, kind: any, rate: number): ParticleEmitter
	local e = Instance.new("ParticleEmitter")
	e.Name, e.Texture, e.Rate, e.EmissionDirection = name, kind.Texture, rate, Enum.NormalId.Front
	e.Lifetime, e.Speed = NumberRange.new(kind.Life * 0.6, kind.Life), NumberRange.new(kind.Speed * 0.4, kind.Speed)
	e.SpreadAngle, e.Size, e.Transparency = Vector2.new(kind.Spread, kind.Spread), NumberSequence.new(kind.Size[1], kind.Size[2]), NumberSequence.new(kind.Alpha, 1)
	e.Color, e.LightEmission, e.Acceleration, e.Drag = ColorSequence.new(rgb(kind.Color)), kind.Glow or 0, Vector3.new(0, kind.Rise, 0), kind.Drag
	e.Rotation, e.Enabled, e.Parent = NumberRange.new(0, 360), false, parent
	return e
end

local function buildDrill(b: Bank): Drill
	local folder = FX.Folder()
	local d: Drill = {
		Body = {}, Bit = {}, Needle = {}, All = {}, Jets = {}, Hum = nil, At = nil, Born = os.clock(), Spin = 0, Made = false,
		Nose = FX.Block(folder, Vector3.one * 0.2, SHELL), Hot = FX.Block(folder, Vector3.one, D.Hot.Color, Enum.PartType.Cylinder), Solid = FX.Block(folder, vec(D.Solid.Size), SHELL),
	}
	local function add(part: BasePart, label: string, rel: CFrame)
		table.insert(if label == "Broca" then d.Bit elseif label == "Ponteiro" then d.Needle else d.Body, { Part = part, Rel = rel })
		table.insert(d.All, part)
	end
	local made = FX.Made(D.Model)
	d.Made = made ~= nil
	if made then
		local at = made.WorldPivot
		for _, part in made:GetDescendants() do
			if part:IsA("BasePart") then
				add(part, string.match(part.Name, "^(.-)_%x%x%x%x%x%x") or part.Name, at:ToObjectSpace(part.CFrame))
			end
		end
		for _, part in d.All do
			part.Parent = folder
		end
		made:Destroy()
	else
		for _, row in BLOCKS do
			local part = FX.Block(folder, vec(row[2]), row[4], if row[5] then (Enum.PartType :: any)[row[5]] else nil)
			add(part, row[1], CFrame.new(vec(row[3])) * CFrame.Angles(0, math.rad(row[6] or 0), math.rad(row[7] or 0)))
		end
	end
	for _, part in d.All do
		part.CastShadow = not low()
	end
	d.Nose.Name, d.Nose.Transparency = "CofraoNose", 1
	d.Hot.Name, d.Hot.Material, d.Hot.Transparency = "CofraoHot", Enum.Material.Neon, 1
	d.Solid.Name, d.Solid.Transparency, d.Solid.CFrame = "CofraoSolid", 1, b.Frame * CFrame.new(vec(D.Solid.At))
	if not low() then
		table.insert(d.Jets, jet(d.Nose, "Spark", D.Spark, D.Rate.Spark))
		table.insert(d.Jets, jet(d.Nose, "Smoke", D.Smoke, D.Rate.Smoke))
	end
	d.Hum = FX.Loop("CofraoFura", d.Nose) or FX.Loop("Treadmill", d.Nose)
	return d
end

local function dropDrill(b: Bank, puff: boolean)
	local d = b.Drill
	if not d then
		return
	end
	b.Drill = nil
	if puff and d.At then
		FX.Sound("Smoke", d.At.Position, 0.5, 1.3)
		FX.Puff(d.At * CFrame.new(0, 3, -2) * CFrame.Angles(math.rad(90), 0, 0), Config.FX.Door.Dust, 1.6)
	end
	for _, part in d.All do
		part:Destroy()
	end
	d.Nose:Destroy()
	d.Hot:Destroy()
	d.Solid:Destroy()
end

-- da porta até o canto em que ela espera, em pulinhos
local function drillAt(b: Bank, phase: string, left: number, progress: number): CFrame
	local aside = CofraoRules.Aside(phase, left)
	local home = vec(C.DrillAt) + Vector3.new(0, 0, D.Dig * (if phase == "Drilling" then progress else 1 - aside))
	local at = home:Lerp(vec(D.Aside), aside)
	local hop = if UI.lessMotion() then 0 else math.abs(math.sin(aside * D.Hops * math.pi)) * D.Hop
	return b.Frame * CFrame.new(at + Vector3.new(0, hop, 0)) * CFrame.Angles(0, math.rad(D.Turn) * ease(aside * 1.4), 0)
end

-- um modelo do miolo, que o servidor empresta enquanto o golpe corre (Game/Cofrao)
local function lent(name: string): Instance?
	local models = ReplicatedStorage:FindFirstChild("Models3D")
	return models and models:FindFirstChild(name)
end

-- a furadeira começou: as malhas das pilhas já vão baixando, para o cofre abrir cheio
local function preload()
	local list = {}
	for _, name in C.Models do
		local model = lent(name)
		if model then
			table.insert(list, model)
		end
	end
	if #list > 0 then
		task.spawn(pcall, ContentProvider.PreloadAsync, ContentProvider, list)
	end
end

local function drawDrill(b: Bank, view: any, phase: string, left: number, now: number, dt: number)
	if phase ~= "Drilling" and phase ~= "Opening" and phase ~= "Open" and phase ~= "Closing" then
		dropDrill(b, true)
		return
	end
	local d = b.Drill
	if not d then
		local new = buildDrill(b)
		b.Drill, d = new, new
		FX.Sound("Pistons", spot(b, C.DrillAt), 0.7, 1.25)
		FX.Puff(b.Frame * CFrame.new(vec(C.DrillAt) + Vector3.new(0, 1, -2)) * CFrame.Angles(math.rad(90), 0, 0), Config.FX.Door.Dust)
		preload()
	elseif not d.Made and lent(D.Model) then -- o modelo chegou depois: a mesma furadeira continua, agora com ele
		dropDrill(b, false)
		local new = buildDrill(b)
		new.Born, new.Spin = d.Born, d.Spin
		b.Drill, d = new, new
	end
	local drill = d :: Drill
	local still = UI.lessMotion()
	local clock = os.clock()
	local progress, heat, boil = CofraoWorld.Heat(view, now)
	local busy = phase == "Drilling" and not boil and view.Crew > 0
	local at = drillAt(b, phase, left, progress)
	if phase == "Drilling" and not still then
		local age = (clock - drill.Born) / 0.4
		if age < 1 then
			at += Vector3.new(0, 5 * (1 - ease(age)) , 0) -- chega caindo no lugar
		elseif busy then
			local shake = D.Tremble * (1 + heat)
			at *= CFrame.new(math.sin(clock * 71) * shake, math.sin(clock * 83 + 1) * shake, math.sin(clock * 59) * shake * 1.6)
		elseif boil then
			at *= CFrame.Angles(math.sin(clock * 9) * 0.02, 0, math.sin(clock * 13) * 0.035)
		end
	end
	if drill.At ~= at then
		drill.At = at
		put(drill.Body, at)
	end
	drill.Spin += dt * (if busy then D.Spin elseif phase == "Opening" and left > C.Scene - 0.4 then D.Spin * 0.4 else 0)
	local axis = vec(D.Bit)
	put(drill.Bit, at * CFrame.new(axis) * CFrame.Angles(0, 0, math.rad(drill.Spin)) * CFrame.new(-axis))
	local pin, tilt = vec(D.Dial), math.rad(D.DialTilt)
	put(drill.Needle, at * CFrame.new(pin) * CFrame.fromAxisAngle(Vector3.new(0, -math.sin(tilt), math.cos(tilt)), math.rad(D.Sweep) * (if phase == "Drilling" then heat else 0)) * CFrame.new(-pin))

	-- a ponta: o metal em brasa cresce com o progresso; faísca furando, fumaça esquentando
	local tip = vec(D.Tip)
	drill.Nose.CFrame = at * CFrame.new(tip)
	local hot = if phase == "Drilling" then ease(progress * 1.6) else 0
	drill.Hot.Transparency = 1 - 0.85 * hot
	if hot > 0 then
		local size = D.Hot.From + (D.Hot.To - D.Hot.From) * progress + (if busy and not still then math.sin(clock * 22) * 0.06 else 0)
		drill.Hot.Size = Vector3.new(0.12, size, size)
		drill.Hot.CFrame = b.Frame * CFrame.new(vec(C.DrillAt) + tip + Vector3.new(0, 0, 0.02)) * CFrame.Angles(0, math.rad(90), 0)
	end
	for _, one in drill.Jets do
		one.Enabled = if one.Name == "Spark" then busy else phase == "Drilling" and (boil or heat >= Config.Cofrao.Heat.Yellow)
	end
	local hum = drill.Hum
	if hum then
		local on = phase == "Drilling" and (busy or boil)
		if hum.Playing ~= on then
			hum.Playing = on
		end
		hum.PlaybackSpeed = if boil then 0.55 else D.Pitch[1] + (D.Pitch[2] - D.Pitch[1]) * heat
	end
end

---------------------------------------------------------------------
-- A luz dourada e as moedas
---------------------------------------------------------------------

local function drawGold(b: Bank, phase: string, left: number)
	local G = L.Gold
	local turn = CofraoRules.DoorTurn(phase, left)
	local lamp = b.Lamp
	if turn <= 0 or low() then
		if lamp then
			(lamp.Parent :: Instance):Destroy()
			b.Lamp = nil
		end
		return
	end
	if not lamp then
		local host = FX.Block(FX.Folder(), Vector3.one * 0.2, G.Color)
		host.Name, host.Transparency, host.CFrame = "CofraoGold", 1, b.Frame * CFrame.new(vec(G.At))
		local light = Instance.new("PointLight")
		light.Color, light.Range, light.Shadows, light.Parent = rgb(G.Color), G.Range, false, host
		b.Lamp, lamp = light, light
	end
	(lamp :: PointLight).Brightness = if phase == "Opening" then G.Bright * turn elseif phase == "Open" then G.Rest + (G.Bright - G.Rest) * math.clamp((left - C.Open + 1.5) / 1.5, 0, 1) else G.Rest * turn
end

local function drawCoins(b: Bank, phase: string, left: number)
	local K = L.Coins
	local on = (phase == "Opening" or phase == "Open" or phase == "Closing") and not low() and not UI.lessMotion()
	if not on then
		if #b.Coins > 0 then
			for _, coin in b.Coins do
				coin:Destroy()
			end
			b.Coins = {}
		end
		return
	end
	if #b.Coins == 0 then
		for i = 1, K.Count do
			local coin = FX.Block(FX.Folder(), Vector3.new(K.Size[1], K.Size[2], K.Size[2]), K.Color, Enum.PartType.Cylinder)
			coin.Name, coin.Transparency = "CofraoCoin", 1
			b.Coins[i] = coin
		end
	end
	local t = if phase == "Opening" then C.Scene - left elseif phase == "Open" then C.Scene + C.Open - left else C.Scene + C.Open + C.Closing - left
	local fade = if phase == "Closing" then math.clamp(1 - left / 0.5, 0, 1) else 0
	for i, coin in b.Coins do
		local c = CofraoRules.Coin(i, t)
		coin.Transparency = if c then fade else 1
		if c then
			table.insert(parts, coin)
			local high = K.Size[2] / 2 + (K.Size[1] / 2 - K.Size[2] / 2) * c.Tilt + 0.02
			table.insert(frames, b.Frame * CFrame.new(c.X, high, c.Z) * CFrame.Angles(0, -c.Heading, 0) * CFrame.Angles(0, 0, c.Tilt * math.pi / 2) * CFrame.Angles(-c.Roll, 0, 0))
		end
	end
end

---------------------------------------------------------------------
-- A rua: a placa da porta e o porco
---------------------------------------------------------------------

local function buildSign(b: Bank)
	local S = L.Sign
	local folder = FX.Folder()
	local size, at = vec(S.Size), b.Frame * CFrame.new(vec(S.At))
	local list: { BasePart } = {}
	local function piece(name: string, s: Vector3, where: CFrame, color: { number }, shape: Enum.PartType?): BasePart
		local part = FX.Block(folder, s, color, shape)
		part.Name, part.CFrame = name, at * where
		table.insert(list, part)
		return part
	end
	-- a chapa azul de pontas redondas, o aro dourado em volta e as duas correntes
	local flat, high, rim = size.X - size.Y, size.Y, S.Rim
	local round = CFrame.Angles(0, math.rad(90), 0)
	for _, side in { -1, 1 } do
		local x = side * flat / 2
		piece("Rim", Vector3.new(flat, rim, rim), CFrame.new(0, side * high / 2, 0), S.Gold, Enum.PartType.Cylinder)
		piece("Rim", Vector3.new(size.Z * 1.5, high + rim, high + rim), CFrame.new(x, 0, 0) * round, S.Gold, Enum.PartType.Cylinder)
		piece("End", Vector3.new(size.Z * 1.9, high - rim, high - rim), CFrame.new(x, 0, 0) * round, S.Color, Enum.PartType.Cylinder)
		for k = 1, 4 do -- elos deitados e de pé, um dentro do outro
			local link = CFrame.new(x, high / 2 + S.Chain * (k - 0.5) / 4, 0)
			piece("Link", Vector3.new(S.Chain / 3.4, 0.24, 0.24), link * CFrame.Angles(0, 0, math.rad(if k % 2 == 0 then 90 else 82)), S.Gold, Enum.PartType.Cylinder)
		end
	end
	local face = piece("Face", Vector3.new(flat, high - rim, size.Z * 1.9 + 0.02), CFrame.new(), S.Color)
	local pane = piece("Pane", Vector3.new(size.X - 0.9, high - rim, 0.05), CFrame.new(0, 0, -face.Size.Z / 2 - 0.04), S.Color)
	pane.Transparency = 1
	local gui = UI.create("SurfaceGui", { Name = "Time", Face = Enum.NormalId.Front, SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud, PixelsPerStud = S.PixelsPerStud, LightInfluence = 0, MaxDistance = S.Distance, Parent = pane })
	UI.label({ Name = "Title", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0.09), Size = UDim2.fromScale(0.84, 0.28), Text = UI.upper(Locale.T("COFRAO_SIGN")), StrokeThickness = 0, Parent = gui })
	local time = UI.label({ Name = "Left", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0.35), Size = UDim2.fromScale(0.8, 0.6), Text = "", Font = UI.TitleFont, TextColor3 = UI.Colors.Action, StrokeThickness = 3, Parent = gui })
	b.Sign = { Parts = list, Time = time, Text = "" }
end

local function drawSign(b: Bank, phase: string, now: number)
	local opens = tonumber(b.Register and b.Register:GetAttribute("ReopenAt")) or 0
	local sign = b.Sign
	if opens <= now or not (phase == "Closed" or phase == "Closing") then
		if sign then
			for _, part in sign.Parts do
				part:Destroy()
			end
			b.Sign = nil
		end
		return
	end
	if not sign then
		buildSign(b)
		sign = b.Sign
	end
	local s = sign :: any
	local text = Locale.Time(opens - now)
	if s.Text ~= text then
		s.Text, s.Time.Text = text, text
	end
end

local function drawPig(b: Bank, now: number)
	local P = L.Pig
	if #b.Coin == 0 then
		return
	end
	local t = now % P.Every
	local down = 0
	if not UI.lessMotion() then
		if t < P.Time then
			down = (t / P.Time) ^ 2 -- cai na fenda
		elseif t < P.Time + 0.5 then
			down = 1
		elseif t < P.Time + 0.5 + P.Back then
			local k = (t - P.Time - 0.5) / P.Back
			down = 1 - ease(k) - 0.08 * math.sin(k * math.pi) * k -- e volta, passando um tiquinho do lugar
		end
	end
	if t < P.Time + 1 + P.Back then -- (um segundo a mais no lugar: de longe, a tela só olha de vez em quando)
		put(b.Coin, b.Slot * CFrame.new(0, -P.Drop * down, 0))
	end
end

-- a cara do porco, só para quem está perto: a cor só troca quando ele abre ou fecha os olhos, e a orelha só anda enquanto abana
local function drawFace(b: Bank, now: number, near: boolean)
	local F, P = Config.CofraoPig, L.Pig
	local on = near and not low() and not UI.lessMotion()
	local gulp = (now - P.Time) % P.Every -- desde que ele engoliu a moeda
	local shut = on and (gulp < F.Gulp or CritterMoves.Blink(now, F.Every, F.Time))
	if shut ~= b.Asleep then
		b.Asleep = shut
		for _, eye in b.Whites do
			eye.Part.Color = if shut then rgb(F.Shut) else eye.Color
		end
	end
	local turn = if on then CritterMoves.EarFlap(gulp, P.Every / 2, F.Ears.Time, F.Ears.Flaps, F.Ears.Angle) else nil
	if turn or b.Flap then
		b.Flap = turn ~= nil
		put(b.Ears, b.Slot * CFrame.new(b.EarAt) * CFrame.Angles(math.rad(turn or 0), 0, 0) * CFrame.new(-b.EarAt))
	end
end

---------------------------------------------------------------------
-- O próprio boneco: fora do caminho da porta e de dentro da furadeira
---------------------------------------------------------------------

local function body(): BasePart?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") and not root.Anchored then root else nil
end

local function tend(b: Bank, phase: string, left: number, dt: number)
	local d = b.Drill
	if phase ~= "Drilling" and phase ~= "Opening" and phase ~= "Closing" then
		return
	end
	local root = body()
	if not root then
		return
	end
	local rel = b.Frame:PointToObjectSpace(root.Position)
	if rel.Y > 14 or rel.Y < -2 then
		return
	end
	local x, z = rel.X, rel.Z
	if phase == "Drilling" then
		-- quem estava onde ela apareceu sai pelo lado mais perto; só depois ela vira parede para ele
		local S = D.Solid
		local w, back, front = S.Size[1] / 2 + 1.3, S.At[3] - S.Size[3] / 2 - 1.3, S.At[3] + S.Size[3] / 2 + 1.3
		local inside = math.abs(x) < w and z > back and z < front
		if d then
			d.Solid.CanCollide = not inside
		end
		if inside then
			if z - back < w - math.abs(x) then
				z = back
			else
				x = if x < 0 then -w else w
			end
		end
	else
		if d then
			d.Solid.CanCollide = false
		end
		if CofraoRules.DoorTurn(phase, left) > 0 or (phase == "Opening" and left < C.Scene * (1 - C.Door.Swing[1]) + 0.5) then
			x, z = CofraoRules.Clear(x, z)
		end
	end
	local go = Vector3.new(x - rel.X, 0, z - rel.Z)
	if go.Magnitude > 0.01 then
		root.CFrame += b.Frame:VectorToWorldSpace(go.Unit * math.min(go.Magnitude, L.Slide * dt))
	end
end

---------------------------------------------------------------------
-- O golpe
---------------------------------------------------------------------

function CofraoWorld.Bank(): Bank?
	return if bank and bank.Model.Parent then bank else nil
end

function CofraoWorld.View(): any
	local b = CofraoWorld.Bank()
	if not b then
		return nil
	end
	local m = b.Model
	local function n(name: string): number
		return tonumber(m:GetAttribute(name)) or 0
	end
	return {
		Phase = m:GetAttribute("State") or "Closed", Until = n("Until"), StallUntil = n("Stall"), Crew = n("Crew"), Progress = n("Progress"), Rate = n("Rate"), Heat = n("Heat"), Warm = n("Warm"), Stamp = n("Stamp"),
	}
end

function CofraoWorld.Heat(view: any, now: number): (number, number, boolean)
	local progress, heat = CofraoRules.At(view, now)
	local boil = now < view.StallUntil
	local c = cooled
	if c then
		-- o servidor respondeu quando o calor dele ficou menor do que seria sem o toque; se não responder, vale a verdade dele
		local answered = view.Stamp > c.Stamp and view.Heat < c.Heat + (view.Stamp - c.At) / C.Heat.Boil - 0.1
		if boil or answered or now - c.At > L.Wait or view.Phase ~= "Drilling" then
			cooled = nil
		else
			heat = math.clamp((now - c.At) / C.Heat.Boil, 0, 1)
		end
	end
	return progress, heat, boil
end

function CofraoWorld.Cooled(now: number)
	local b, view = CofraoWorld.Bank(), CofraoWorld.View()
	if not (b and view) then
		return
	end
	local _, heat = CofraoWorld.Heat(view, now)
	cooled = { At = now, Heat = heat, Stamp = view.Stamp }
	local at = b.Frame * CFrame.new(vec(C.DrillAt) + vec(D.Tip) + Vector3.new(0, 0.6, -0.6))
	FX.Sound("Smoke", at.Position, 0.7, 1.6)
	for _, side in { -1, 1 } do
		FX.Puff(at * CFrame.Angles(0, math.rad(90 * side), 0) * CFrame.Angles(math.rad(30), 0, 0), D.Steam, 0.5)
	end
end

local function turned(b: Bank, from: string?, to: string)
	b.Dirty = true -- a versão do Blender pode ter entrado depois
	if from == nil then
		return
	end
	if to == "Opening" then
		FX.Sound("ShutterUp", spot(b, C.Door.At), 1, 0.62)
	elseif to == "Open" then
		FX.Sound("Tchaching", spot(b, C.Door.At), 0.9, 0.9)
	elseif to == "Closing" then
		FX.Sound("ShutterUp", spot(b, C.Door.At), 1, 0.7)
	end
end

local function step(dt: number)
	local b = CofraoWorld.Bank()
	local view = b and CofraoWorld.View()
	if not (b and view) then
		return
	end
	local now = Workspace:GetServerTimeNow()
	local phase, left = view.Phase, view.Until - now
	if phase ~= b.Phase then
		turned(b, b.Phase, phase)
		b.Phase = phase
	end
	tend(b, phase, left, dt)
	-- de longe, um passo de vez em quando: a porta e a placa certas, sem gastar a cada quadro
	local camera, near = Workspace.CurrentCamera, true
	if camera and (camera.CFrame.Position - b.Frame.Position).Magnitude > L.Near then
		near = false
		b.Far += dt
		if b.Far < L.Tick then
			return
		end
		dt, b.Far = b.Far, 0
	end
	if b.Dirty then
		collect(b)
	end
	drawDoor(b, phase, left)
	drawHand(b, phase, left)
	drawDrill(b, view, phase, left, now, dt)
	drawGold(b, phase, left)
	drawCoins(b, phase, left)
	drawSign(b, phase, now)
	drawPig(b, now)
	drawFace(b, now, near)
	flush()
end

local function adopt(model: Instance)
	local base = model:WaitForChild("Frame", 30)
	if not (base and base:IsA("BasePart") and model:IsA("Model")) then
		return
	end
	local function anchor(name: string): (Model?, CFrame)
		local m = model:WaitForChild(name, 10)
		local ghost = m and m:WaitForChild("Anchor", 10)
		return if m and m:IsA("Model") and ghost then m else nil, if ghost and ghost:IsA("BasePart") then ghost.CFrame else base.CFrame
	end
	local door, hinge = anchor("Door")
	local clock, dial = anchor("Clock")
	local pig, slot = anchor("Pig")
	bank = {
		Model = model, Frame = base.CFrame, Register = model:WaitForChild("Register", 10), Phase = nil,
		Door = door, Hinge = hinge, Leaf = {}, Wheel = {}, Pins = {}, Axes = {}, Hub = Vector3.zero,
		Clock = clock, Dial = dial, Hand = {}, Pig = pig, Slot = slot, Coin = {}, Ears = {}, EarAt = Vector3.zero, Whites = {}, Asleep = false, Flap = false,
		Dirty = true, Pose = "", Clicks = 0, Shut = true, Drill = nil, Coins = {}, Lamp = nil, Sign = nil, Far = 0,
	}
	for _, m in { door, clock, pig } do
		m.DescendantAdded:Connect(function()
			if bank and bank.Model == model then
				bank.Dirty = true
			end
		end)
	end
end

function CofraoWorld.Start()
	local heists = Workspace:WaitForChild("BigHeists", 30)
	if not heists then
		return
	end
	local function look(child: Instance)
		if child.Name == C.Id then
			task.spawn(adopt, child) -- as peças dele ainda podem estar chegando
		end
	end
	heists.ChildAdded:Connect(look)
	for _, child in heists:GetChildren() do
		look(child)
	end
	local warned = false
	RunService.Heartbeat:Connect(function(dt: number)
		if not bank then
			return
		end
		local ok, err = pcall(step, dt)
		if not ok then
			table.clear(parts)
			table.clear(frames)
			if not warned then
				warned = true
				warn("[CofraoWorld]", err)
			end
		end
	end)
end

return CofraoWorld
