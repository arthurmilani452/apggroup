--[[
	TapFX (ModuleScript em StarterPlayer > StarterPlayerScripts): o GATO DA MÁQUINA em cada tela (Config.Tap e Config.TapLook). Quem tem gato em quem é o
	servidor que diz (Game/Tap), no atributo Taps de ReplicatedStorage.Dispute; aqui só se mostra:
	  • a caixinha na parede da vítima, com a cara do gatinho no buraco: ele espia, ri, e se esconde de quem pode arrancar o fio
	  • o fio rente ao chão, da caixinha à casa do ladrão, com as notinhas correndo dentro dele, e a patinha onde ele entra
	  • dentro da casa: o gatinho pula da mão do ladrão, morde a máquina e o rabo dele vira o fio
	  • arrancaram: ele pula da caixinha, mia, corre em volta do bueiro e mergulha. Acabou o tempo: some numa fumacinha
	As poses e os tempos são do Shared/TapActs, e o caminho do fio é do Shared/TapRules. A câmera de ninguém é presa. Quem entra acha tudo pronto e quieto.
	Antes das faíscas, procura os efeitos do dono em ReplicatedStorage/VFX: GatoChega, GatoSolta e GatoSome (docs/animacoes-do-dono.md).
	  TapFX.Start()          liga tudo (ClientMain)
	  TapFX.Ended(dados)     um gato acabou: { plot, from, how = "cut" | "time" | "gone" } (o aviso TapEnd). Pode chegar antes ou depois da lista
	Sem os modelos (ID 0), tudo é montado em peças redondas (Shared/DisputeLook).
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Acts = require(Shared:WaitForChild("TapActs"))
local Rules = require(Shared:WaitForChild("TapRules"))
local Kit = require(script.Parent:WaitForChild("DisputeKit"))
local FX = require(script.Parent:WaitForChild("FX"))
local MalaModel = require(script.Parent:WaitForChild("MalaModel"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))

local TapFX = {}

local C, L = Config.Tap, Config.TapLook
local W, E = C.Wire, L.Escape
local CAT, BOX, PAW, NOTE, PIT = "GatoMaquina", "CaixaGato", "PataGato", "NotaFio", "RuaBueiro"
local FACE: { [string]: boolean } = { Cabeca = true, Queixo = true, Pisca = true, Astuto = true } -- o que aparece dele no buraco da caixinha
local HINGE = Vector3.new(1.06, 0, -0.68) -- a dobradiça da portinha
local LID = { "Aro", "Tampa", "Relevo", "Moeda" } -- o que escorrega no bueiro: ele inteiro, com a cara do porquinho; o que fica é a beira e o buraco
local DARK = { 5, 6, 12 }
-- { nome, cor, material, a altura do meio, o raio }, no tamanho do modelo
local PITS: { any } = { { "Beira", { 48, 56, 78 }, Enum.Material.SmoothPlastic, 0.03, 1.34 }, { "Bueiro", DARK, Enum.Material.Neon, 0.036, 1.13 } } -- Neon: sem luz nem brilho do sol, preto de buraco
local PALM = 0.2 -- o furo da patinha fica a tanto abaixo do meio dela
local KNEE = math.cos(math.rad(W.Knee))
local CHECK = 0.25 -- de quanto em quanto tempo confere a casa, o botão e a máquina (s)
local NEW = 4 -- o que entrou há menos que isto entra em cena; o mais velho já estava lá (s)
local PATIENCE = 0.6 -- o fim e o porquê chegam em qualquer ordem: espera até isto (s)
local MENDS = 5 -- depois de uma falha, tenta de novo daqui a tanto (s)
local STILL = 2.47 -- "menos movimento": o instante em que ele está com a cara para fora, olhando para a frente
local GONE = 0.3 -- quanto uma peça leva para sumir (s)
local OLD = 1000 -- há quanto tempo está ali o que já estava ali
local ARM = 20 -- o ladrão está a no máximo tantos studs da máquina
local HIGH = 1.5 -- de que altura o raio procura o chão: o que é mais alto que isto não é chão

type Rig = any
type Piece = { Part: BasePart, Knee: BasePart?, From: number, To: number, A: Vector3, B: Vector3, State: number }
type Wire = { Folder: Instance, Pieces: { Piece }, Points: { Vector3 }, Ways: { Vector3 }, Ups: { Vector3 }, Length: number, A: number, B: number }
type Flee = { T0: number, Rig: Rig, Look: number, Floor: number, Beat: string, Dust: number, Open: boolean, Pit: Rig?, Hole: { BasePart }? }
type Den = {
	Anchor: CFrame, Stage: number, Rig: Rig, Plate: Rig?, Tail: Instance, Tubes: { BasePart }, Last: { Vector3 }?, Goal: CFrame, From: CFrame?, T0: number, Tug: number, Look: number,
	Bitten: boolean,
}
type Cat = {
	Plot: number, From: number, T0: number, Level: number, Frame: CFrame, Door: Vector3, Base: CFrame, Goal: CFrame,
	Box: Rig, Face: Rig?, Paw: Rig, Wire: Wire, Notes: { Rig }, Shown: { [Rig]: boolean },
	Prompt: ProximityPrompt?, Links: { RBXScriptConnection }, Hold: number?, Fear: number, Pull: number,
	Stamp: string, Come: number?, Lost: number?, Over: number?, Leave: number?, Flee: Flee?, Den: Den?,
}

local cats: { [string]: Cat } = {}
local endings: { [string]: { How: string, At: number } } = {}
local broken = 0 -- até quando ninguém desenha, depois de uma falha
local started = false
local guard = Kit.Guard("TapFX")
local sound = Kit.Sound

local ground = RaycastParams.new()
ground.FilterType = Enum.RaycastFilterType.Include
ground.RespectCanCollide = true

---------------------------------------------------------------------
-- As contas pequenas
---------------------------------------------------------------------

local function eye(): Vector3
	local camera = Workspace.CurrentCamera
	return if camera then camera.CFrame.Position else Vector3.zero
end

-- o piso ali; other = o que vale se o raio não achar (um banco ou um vaso não são chão)
local function floorAt(x: number, z: number, other: number): number
	local hit = Workspace:Raycast(Vector3.new(x, HIGH, z), Vector3.new(0, -2 * HIGH, 0), ground)
	local y = if hit then hit.Position.Y else other
	return if y < 0.5 then y else other
end

-- só o que é do mapa: gente, carro e bicho não levantam o fio
local function aim()
	local list = {}
	for _, name in { "Map", "Plots" } do
		local one = Workspace:FindFirstChild(name)
		if one then
			table.insert(list, one)
		end
	end
	ground.FilterDescendantsInstances = list
end

local function only(rig: Rig?, keep: { [string]: boolean }): Rig?
	for i = if rig then #rig.Parts else 0, 1, -1 do
		if not keep[(rig :: Rig).Labels[i]] then
			(rig :: Rig).Parts[i]:Destroy()
			for _, list in { (rig :: Rig).Parts, (rig :: Rig).Labels, (rig :: Rig).Rest, (rig :: Rig).Sizes, (rig :: Rig).Colors } :: { { any } } do
				table.remove(list, i)
			end
		end
	end
	return rig
end

local function pipe(parent: Instance, name: string): BasePart
	local part = FX.Block(parent, Vector3.one, L.Color, Enum.PartType.Cylinder)
	part.Name, part.CastShadow = name, false
	return part
end

-- o cilindro de a até b (o comprido dele é o X)
local function lay(part: BasePart, a: Vector3, b: Vector3, r: number)
	local way = b - a
	local size = way.Magnitude
	part.Size = Vector3.new(size + r * 0.5, r * 2, r * 2)
	part.CFrame = CFrame.lookAt((a + b) / 2, b, if math.abs(way.Y) > 0.9 * size then Vector3.xAxis else Vector3.yAxis) * CFrame.Angles(0, math.pi / 2, 0)
end

local function up(at: Vector3): CFrame -- a fumacinha que sobe do chão
	return CFrame.new(at) * CFrame.Angles(math.pi / 2, 0, 0)
end

-- o nosso efeito, quando o do dono (FX.Template) não tocou
local function ours(played: boolean, at: CFrame, kind: any)
	if not played then
		FX.Puff(at, kind)
	end
end

-- quem está mais perto dali: o meio do corpo dele
local function nearest(at: Vector3, far: number): BasePart?
	local best: BasePart? = nil
	for _, player in Players:GetPlayers() do
		local _, root = SceneKit.Body(player)
		if root and (root.Position - at).Magnitude < far then
			best, far = root, (root.Position - at).Magnitude
		end
	end
	return best
end

---------------------------------------------------------------------
-- O fio
---------------------------------------------------------------------

local function flat(cf: CFrame): any
	return { X = cf.X, Z = cf.Z, Fx = -cf.LookVector.X, Fz = -cf.LookVector.Z }
end

local function string_(here: CFrame, there: CFrame, level: number, lane: number): Wire
	local route = Rules.Route(flat(here), flat(there), level, lane)
	local points: { Vector3 }, ways: { Vector3 }, ups: { Vector3 }, rows, floor = {}, {}, {}, {}, 0.1
	aim()
	for i, p in route.Points do
		local y = p.Y
		if p.Floor then
			floor = floorAt(p.X, p.Z, floor)
			y = floor + W.Radius
		end
		points[i], rows[i] = Vector3.new(p.X, y, p.Z), { p.X, y, p.Z }
	end
	for i, p in points do
		-- as costas da notinha ficam para o chão ou para a parede
		local way = ((points[i + 1] or p) - (points[i - 1] or p)).Unit
		local out = if route.Points[i].Floor then Vector3.yAxis elseif i < #points / 2 then -here.LookVector else -there.LookVector
		local top = out - way * out:Dot(way)
		ways[i], ups[i] = way, if top.Magnitude > 0.4 then top.Unit else Vector3.yAxis
	end
	local folder = Instance.new("Folder")
	folder.Name = "FioGato"
	local pieces: { Piece } = {}
	local before: Vector3? = nil
	for i, pair in Rules.Pieces(rows, W.Loose[if SceneKit.Low() then 2 else 1], W.Piece) do
		local part = pipe(folder, "Fio")
		part.Transparency = 1
		local a, b = points[pair[1]], points[pair[2]]
		local way = (b - a).Unit
		local knee: BasePart? = nil
		if before and way:Dot(before) < KNEE then
			local ball = FX.Block(folder, Vector3.one * 2.08 * W.Radius, L.Color, Enum.PartType.Ball) -- um tico maior: esconde a beirada dos dois
			ball.Name, ball.CastShadow, ball.Transparency, ball.CFrame = "Dobra", false, 1, CFrame.new(a)
			knee = ball
		end
		before = way
		pieces[i] = {
			Part = part, Knee = knee, From = (pair[1] - 1) * W.Step, To = math.min(route.Length, (pair[2] - 1) * W.Step), A = a, B = b, State = 0,
		}
	end
	folder.Parent = FX.Folder()
	return { Folder = folder, Pieces = pieces, Points = points, Ways = ways, Ups = ups, Length = route.Length, A = 0, B = 0 }
end

-- mostra só o pedaço do fio de `from` a `to` studs; mexe só no que mudou
local function show(wire: Wire, from: number, to: number)
	if wire.A == from and wire.B == to then
		return
	end
	wire.A, wire.B = from, to
	for _, piece in wire.Pieces do
		local a, b = math.max(from, piece.From), math.min(to, piece.To)
		local state = if b - a < 0.02 then 0 elseif b - a > piece.To - piece.From - 1e-4 then 1 else 2 -- 0 = nada dele, 1 = inteiro, 2 = um pedaço
		if state ~= piece.State or state == 2 then
			piece.State = state
			piece.Part.Transparency = if state == 0 then 1 else 0
			if piece.Knee then
				piece.Knee.Transparency = if state > 0 and from <= piece.From then 0 else 1
			end
			if state > 0 then
				local size = piece.To - piece.From
				lay(piece.Part, piece.A:Lerp(piece.B, (a - piece.From) / size), piece.A:Lerp(piece.B, (b - piece.From) / size), W.Radius)
			end
		end
	end
end

-- o lugar a `s` studs do começo, virado para onde o dinheiro anda
local function spot(wire: Wire, s: number): CFrame
	local i = math.clamp(math.floor(s / W.Step) + 1, 1, #wire.Points - 1)
	local k = math.clamp((s - (i - 1) * W.Step) / math.max(1e-3, math.min(W.Step, wire.Length - (i - 1) * W.Step)), 0, 1)
	local at = wire.Points[i]:Lerp(wire.Points[i + 1], k)
	return CFrame.lookAt(at, at + wire.Ways[i]:Lerp(wire.Ways[i + 1], k), wire.Ups[i]:Lerp(wire.Ups[i + 1], k))
end

---------------------------------------------------------------------
-- Nasce e some
---------------------------------------------------------------------

local function dropFlee(cat: Cat)
	local f = cat.Flee
	if f then
		cat.Flee = nil
		MalaModel.Drop(f.Rig)
		if f.Pit then
			MalaModel.Drop(f.Pit)
		end
		for _, part in f.Hole or {} do
			part:Destroy()
		end
	end
end

local function dropDen(cat: Cat)
	local den = cat.Den
	if den then
		cat.Den = nil
		MalaModel.Drop(den.Rig)
		if den.Plate then
			MalaModel.Drop(den.Plate)
		end
		den.Tail:Destroy()
	end
end

local function drop(cat: Cat)
	dropFlee(cat)
	dropDen(cat)
	for _, rig in { cat.Box, cat.Face, cat.Paw } :: { any } do
		MalaModel.Drop(rig)
	end
	for _, rig in cat.Notes do
		MalaModel.Drop(rig)
	end
	cat.Wire.Folder:Destroy()
	for _, link in cat.Links do
		link:Disconnect()
	end
end

local function build(plot: number, from: number, t0: number): Cat?
	local here, door = Kit.Plot(plot)
	local there, gate = Kit.Plot(from)
	if not (here and door and there and gate) then
		return nil
	end
	local level = Kit.Level(plot)
	local at = C.Box[level]
	local box, face, paw = Kit.Model(BOX), only(Kit.Model(CAT), FACE), Kit.Model(PAW)
	local wire = string_(here, there, level, plot)
	local notes = {}
	for i = 1, if SceneKit.Low() then 1 else math.max(1, math.floor(wire.Length / L.Notes[1])) do
		notes[i] = Kit.Model(NOTE)
	end
	return {
		Plot = plot, From = from, T0 = t0, Level = level, Frame = here, Door = door,
		Base = here * CFrame.new(door.X + at[1], at[2], door.Z) * CFrame.Angles(0, math.pi, 0),
		Goal = there * CFrame.new(gate.X + W.In[1], W.In[2] + PALM, gate.Z) * CFrame.Angles(0, math.pi, 0),
		Box = box, Face = face, Paw = paw, Wire = wire, Notes = notes, Shown = {}, Links = {}, Fear = 0, Pull = 0, Stamp = "",
		Come = if os.clock() - t0 > NEW then t0 else nil,
	}
end

---------------------------------------------------------------------
-- A fuga
---------------------------------------------------------------------

local function flee(cat: Cat, now: number)
	-- ele mia para quem está por perto (quem arrancou o fio), ou para a praça
	local land = cat.Frame * Vector3.new(E.Land[1], 0, E.Land[2])
	local who, look = nearest(land, 16), 180
	if who then
		local at = cat.Frame:PointToObjectSpace(who.Position)
		look = math.deg(math.atan2(E.Land[1] - at.X, E.Land[2] - at.Z))
	end
	local rig = Kit.Model(CAT)
	if rig then
		aim()
		cat.Flee = { T0 = now, Rig = rig, Look = look, Floor = 0.1, Beat = "box", Dust = 0, Open = false }
	end
	if cat.Face then
		MalaModel.Drop(cat.Face)
		cat.Face = nil
	end
	local hole = cat.Base * CFrame.new(0, L.HoleUp, -1)
	ours(FX.Template("GatoSolta", hole), hole, L.Spark)
	sound("TapCut", "Boing", cat.Base.Position, 0.8, 1.3)
end

-- um quadro da fuga: até onde a portinha abriu (graus)
local function fleeing(cat: Cat, f: Flee, now: number, dt: number): number
	local t, beats, place = now - f.T0, Acts.EscapeBeats, C.Box[cat.Level]
	local step = Acts.Escape(t, { cat.Door.X + place[1], place[2] }, f.Look)
	if not step then
		dropFlee(cat)
		cat.Leave = now
		return 122
	end
	local at = cat.Frame * Vector3.new(step.X, 0, step.Z)
	f.Floor += (floorAt(at.X, at.Z, f.Floor) - f.Floor) * (1 - math.exp(-25 * dt))
	local high = cat.Frame.Y + f.Floor * math.clamp((t - beats.Leap) / (beats.Land - beats.Leap), 0, 1) + step.High
	if step.Beat ~= "gone" then
		MalaModel.Put(f.Rig, CFrame.new(at.X, high, at.Z) * cat.Frame.Rotation * CFrame.Angles(0, math.rad(step.Yaw), 0), Acts.Moves(step.Pose), step.Scale)
	end
	local floor = Vector3.new(at.X, cat.Frame.Y + f.Floor + 0.15, at.Z)
	if step.Beat ~= f.Beat then
		f.Beat = step.Beat
		if step.Beat == "land" then
			FX.Puff(up(floor), L.Dust)
		elseif step.Beat == "meow" then
			sound("TapMeow", "DogWhine", floor, 0.9, 1.9)
		elseif step.Beat == "run" then
			sound("TapRun", "RivalPassos", floor, 0.7, 1.7)
			f.Pit = Kit.Model(PIT)
			local list: { BasePart } = {}
			for i, one in PITS do
				local part = FX.Block(FX.Folder(), Vector3.one * 0.1, one[2], Enum.PartType.Cylinder)
				part.Name, part.CastShadow, part.Transparency, part.Material = one[1], false, 1, one[3]
				list[i] = part
			end
			f.Hole = list
		elseif step.Beat == "gone" then
			MalaModel.Put(f.Rig, CFrame.new(0, 4000, 0))
			sound("RivalTampa", "RivalTampa", floor, 0.6)
		end
	end
	if step.Beat == "run" and now > f.Dust and not SceneKit.Low() then
		f.Dust = now + E.Stride / E.Run
		FX.Puff(up(floor), L.Dust, 0.5)
	end
	if f.Hole then
		local size = E.Hole[3] * math.max(step.Pit, 0.02)
		local hole = cat.Frame * Vector3.new(E.Hole[1], 0, E.Hole[2])
		local pit = CFrame.new(hole.X, cat.Frame.Y + floorAt(hole.X, hole.Z, f.Floor), hole.Z) * cat.Frame.Rotation
		if step.Lid > 0.05 and not f.Open then
			f.Open = true
			sound("RivalTampa", "RivalTampa", hole, 0.5)
		end
		if f.Pit then
			local slide = CFrame.new(Acts.Slide * step.Lid, 0.13 * math.min(1, step.Lid * 6), 0) * CFrame.Angles(0, math.rad(80 * step.Lid), 0)
			local moves = {}
			for _, label in LID do
				moves[label] = slide
			end
			MalaModel.Put(f.Pit, pit, moves, size)
		end
		for i, part in f.Hole do
			local one = PITS[i]
			part.Transparency = if step.Pit > 0.03 and (step.Lid > 0.03 or not f.Pit) then 0 else 1
			part.Size = Vector3.new(0.06 * size, 2 * one[5] * size, 2 * one[5] * size)
			part.CFrame = pit * CFrame.new(0, one[4] * size, 0) * CFrame.Angles(0, 0, math.pi / 2)
		end
	end
	return step.Door
end

---------------------------------------------------------------------
-- Na rua
---------------------------------------------------------------------

local function finish(cat: Cat, how: string, now: number, still: boolean)
	cat.Over = now
	local near = (cat.Base.Position - eye()).Magnitude < L.See
	if how == "cut" and near and not still then
		flee(cat, now)
	end
	if not cat.Flee then
		cat.Leave = now
		if near then
			local front = cat.Base * CFrame.new(0, 0, -0.6)
			ours(FX.Template("GatoSome", front), front, L.Poof)
		end
	end
end

-- o medo e o puxão, que chegam e passam aos poucos
local function nerves(cat: Cat, now: number, dt: number, still: boolean)
	local prompt, afraid, pulled = cat.Prompt, cat.Over ~= nil, 0
	if prompt and prompt.Parent and prompt.Enabled and not cat.Over then
		local _, root = SceneKit.Body()
		afraid = root ~= nil and (root.Position - cat.Base.Position).Magnitude < L.Fear
		pulled = if cat.Hold then math.clamp((now - cat.Hold) / C.CutHold, 0, 1) else 0
	end
	cat.Fear += ((if afraid then 1 else 0) - cat.Fear) * (if still then 1 else 1 - math.exp(-10 * dt))
	cat.Pull += (pulled - cat.Pull) * (if still then 1 else 1 - math.exp(-25 * dt))
end

local function street(cat: Cat, now: number, dt: number, from: Vector3, still: boolean)
	local wire, over = cat.Wire, if cat.Over then now - cat.Over else nil
	local t = if still then OLD else now - cat.T0
	nerves(cat, now, dt, still)

	-- o fio e a patinha: cresce até a casa do ladrão, e no fim recolhe para lá
	local a, b = Acts.Wire(t, wire.Length, over)
	show(wire, a, b)
	if not cat.Come and not over and b >= wire.Length - 0.01 then
		cat.Come = now
		if not still and (cat.Goal.Position - from).Magnitude < L.See then
			FX.Puff(cat.Goal * CFrame.new(0, -PALM, -0.5), L.Arrive)
			sound("TapArrive", "Tchaching", cat.Goal.Position, 0.4, 1.25)
		end
	end

	-- as notinhas: as de longe da câmera nem se mexem
	local come, pulse = cat.Come, 0
	local flow = if come then (if still then wire.Length / #cat.Notes / 2 / L.Notes[2] else now - come) else 0
	for n, rig in cat.Notes do
		local s, size = Acts.Note(flow, n, #cat.Notes, wire.Length)
		local at = if come and size > 0.02 and s > a + 2 and (still or s <= flow * L.Notes[2] + 0.01) then spot(wire, s) else nil
		if at and (at.Position - from).Magnitude < L.See then
			MalaModel.Put(rig, at, nil, size)
			cat.Shown[rig] = true
			pulse = math.max(pulse, 1 - math.abs(wire.Length - 3 - s) / 4)
		elseif cat.Shown[rig] then
			cat.Shown[rig] = nil
			MalaModel.Put(rig, CFrame.new(0, 4000, 0))
		end
	end

	-- a caixinha só é mexida quando muda: nasce, sacode, abre a porta ou some
	local size = (if still then 1 else Acts.Pop(t)) * (if cat.Leave then 1 - math.clamp((now - cat.Leave) / GONE, 0, 1) else 1)
	local door = if cat.Flee then fleeing(cat, cat.Flee, now, dt) elseif over and not cat.Face then 122 else 0
	local shake = if cat.Pull > 0.02 and not still then L.Pull * cat.Pull else 0
	local base = if shake > 0 then cat.Base * CFrame.new(shake * math.sin(now * 53), 0.7 * shake * math.sin(now * 61), 0) else cat.Base
	local grown = if come then (if still then 1 else Acts.Pop(now - come)) else 0
	grown *= (if over then 1 - math.clamp((over - L.Back + GONE) / GONE, 0, 1) else 1) * (1 + 0.1 * math.sin(math.pi * math.clamp(pulse, 0, 1)))
	local stamp = `{size}/{door}/{grown}/{shake > 0 and now}`
	if stamp ~= cat.Stamp then
		cat.Stamp = stamp
		local moves = if door > 0 then { Porta = CFrame.new(HINGE) * CFrame.Angles(0, -math.rad(door), 0) * CFrame.new(-HINGE) } else nil
		MalaModel.Put(cat.Box, if size > 0.01 then base else CFrame.new(0, 4000, 0), moves, math.max(size, 0.01))
		MalaModel.Put(cat.Paw, if grown > 0.01 then cat.Goal else CFrame.new(0, 4000, 0), nil, math.max(grown, 0.01))
	end

	-- a cara no buraco
	local face = cat.Face
	if face and (cat.Base.Position - from).Magnitude < L.Near then
		local out, pose = Acts.Peek(if still then STILL elseif t >= OLD then now + 1.7 * cat.Plot else t, cat.Fear, cat.Pull)
		local hole = Acts.Hole(out)
		MalaModel.Put(face, base * CFrame.new(hole.Position * size), Acts.Moves(pose), L.HeadScale * math.max(size, 0.01))
	end
end

---------------------------------------------------------------------
-- Dentro da casa
---------------------------------------------------------------------

-- a máquina da vítima, quando o salão dela está nesta tela (o MintFX tira do mundo a de quem está fora)
local function machineOf(index: number): (CFrame?, number)
	local _, _, plot = Kit.Plot(index)
	local built = if plot and Config.Home.On then plot:FindFirstChild("Built") else nil
	local mint = built and built:FindFirstChild("Mint")
	local anchor = mint and mint:FindFirstChild("Anchor")
	if mint and anchor and anchor:IsA("BasePart") then
		for _, one in mint:GetChildren() do
			local stage = tonumber(one:GetAttribute("Stage"))
			if stage and L.Bite[stage] then
				return anchor.CFrame, stage
			end
		end
	end
	return nil, 0
end

-- põe o gatinho na máquina. hand = acabou de sair da mão do ladrão
local function enter(cat: Cat, anchor: CFrame, stage: number, now: number, hand: boolean)
	local rig = Kit.Model(CAT)
	if not rig then
		return
	end
	local row = L.Bite[stage]
	local goal = anchor * CFrame.new(row[1], 0, row[3]) * CFrame.Angles(0, math.pi + math.rad(row[4]), 0)
	local rest = goal * Acts.Bite(0, row[2])
	local from: CFrame? = nil
	if hand then
		local who = nearest(rest.Position, ARM)
		local at = if who then who.CFrame * Vector3.new(0, -0.6, -1.4) else rest * Vector3.new(0, 1.6, 4)
		from = CFrame.new(at) * rest.Rotation
	end
	local tail = Instance.new("Folder")
	tail.Name, tail.Parent = "RaboFio", FX.Folder()
	cat.Den = {
		Anchor = anchor, Stage = stage, Rig = rig, Tail = tail, Tubes = {}, Goal = goal, From = from, T0 = if hand then now else now - 10 - cat.Plot, Tug = 0, Look = 100, Bitten = not hand,
	}
end

local function cord(den: Den, at: CFrame, pose: any)
	if den.Last and SceneKit.Low() then
		return -- nos gráficos leves o rabo-fio é montado uma vez só
	end
	local points, last = Acts.Cord(at, pose, den.Anchor), den.Last
	for i = 1, #points - 1 do
		local part = den.Tubes[i]
		if not part then
			part = pipe(den.Tail, "Rabo")
			den.Tubes[i] = part
		end
		if not last or (last[i] - points[i]).Magnitude + (last[i + 1] - points[i + 1]).Magnitude > 0.004 then
			lay(part, points[i], points[i + 1], L.Cord.Radius)
		end
	end
	den.Last = points
end

local function indoors(cat: Cat, den: Den, now: number, dt: number, still: boolean)
	local row, over = L.Bite[den.Stage], cat.Over
	if over then -- larga a máquina, dá um pulinho para trás e some
		den.Tail:ClearAllChildren()
		table.clear(den.Tubes)
		if den.Plate then
			MalaModel.Drop(den.Plate)
			den.Plate = nil
		end
		local away, high, pose = Acts.Quit(now - over)
		local rest = den.Goal * Acts.Bite(0, row[2])
		if away and high and pose and not still then
			MalaModel.Put(den.Rig, rest * CFrame.new(0, high, away), Acts.Moves(pose), L.Size)
			return
		end
		dropDen(cat)
		if not still then
			FX.Puff(up(rest * Vector3.new(0, 0.6, 1.7)), L.Poof)
		end
		return
	end
	local t = now - den.T0
	if den.From and not still then
		local k, high, pose = Acts.Enter(t)
		if k and high and pose then
			MalaModel.Put(den.Rig, den.From:Lerp(den.Goal * Acts.Bite(0, row[2]), k) + Vector3.new(0, high, 0), Acts.Moves(pose), L.Size)
			return
		end
	end
	local fangs = den.Anchor * Vector3.new(row[1], row[2], row[3])
	if not den.Bitten then
		den.Bitten = true
		if not still then
			local teeth = CFrame.lookAt(fangs, fangs - den.Goal.LookVector + Vector3.new(0, 0.6, 0))
			ours(FX.Template("GatoChega", teeth), teeth, L.Spark)
		end
		sound("TapBite", "DogBite", fangs, 0.9, 1.7)
	end
	-- de vez em quando ele olha para quem está jogando nesta tela
	local _, root = SceneKit.Body()
	local seen = root and den.Goal:PointToObjectSpace(root.Position)
	local want = if seen and seen.Magnitude < 25 then math.deg(math.atan2(-seen.X, -seen.Z)) else 100
	den.Look += (math.clamp(want, -112, 112) - den.Look) * (1 - math.exp(-8 * dt))
	local at, pose = Acts.Bite(if still then 1 else t, row[2], den.Look)
	local place, moves = den.Goal * at, Acts.Moves(pose)
	moves.Rabo = false -- o rabo dele agora é o fio
	MalaModel.Put(den.Rig, place, moves, L.Size)
	cord(den, place, pose)
	if not den.Plate then
		den.Plate = Kit.Model(PAW)
		if den.Plate then
			MalaModel.Put(den.Plate, den.Anchor * CFrame.new(L.Cord.At[1], L.Cord.At[2] + PALM, L.Cord.At[3]) * CFrame.Angles(0, -math.pi / 2, 0))
		end
	end
	-- uma faisquinha a cada puxão
	local tug = math.floor((t + 1.53) / 1.7)
	if tug ~= den.Tug then
		den.Tug = tug
		if not still and not SceneKit.Low() and pose.HeadY == 0 then
			FX.Puff(CFrame.lookAt(fangs, fangs - den.Goal.LookVector + Vector3.new(0, 0.9, 0)), L.Bit)
		end
	end
end

---------------------------------------------------------------------
-- A cada quadro, e de vez em quando
---------------------------------------------------------------------

local function step(dt: number)
	local now, still, from = os.clock(), SceneKit.Still(), eye()
	for key, cat in cats do
		if cat.Lost and not cat.Over then
			local word = endings[cat.Plot .. ":" .. cat.From]
			if word or now - cat.Lost > PATIENCE then
				finish(cat, if word then word.How else "gone", now, still)
			end
		end
		local den = cat.Den
		if den and (den.Anchor.Position - from).Magnitude < L.Near then
			indoors(cat, den, now, dt, still)
		elseif den and cat.Over then
			dropDen(cat)
		end
		street(cat, now, dt, from, still)
		local over, leave = cat.Over, cat.Leave
		if over and leave and not cat.Den and not cat.Flee and (still or (now - over > L.Back and now - leave > GONE)) then
			cats[key] = nil
			drop(cat)
		end
	end
	MalaModel.Flush()
end

-- a lista do servidor mudou. first = quem está nesta tela acabou de entrar, ou ela está se refazendo: nada entra em cena
local function read(first: boolean?)
	local folder = Kit.Folder()
	if not folder or os.clock() < broken then
		return
	end
	local now, utc, seen = os.clock(), Workspace:GetServerTimeNow(), {}
	for _, tap in Rules.Decode(folder:GetAttribute("Taps")) do
		local key = tap.Plot .. ":" .. tap.From .. ":" .. tap.At
		seen[key] = true
		if not cats[key] then
			local fresh = not first and utc - tap.At < NEW
			local cat = build(tap.Plot, tap.From, if fresh then now else now - OLD)
			if cat then
				cats[key] = cat
				endings[tap.Plot .. ":" .. tap.From] = nil
				if fresh then
					local anchor, stage = machineOf(tap.Plot)
					if anchor then
						enter(cat, anchor, stage, now, true)
					end
					if not SceneKit.Still() and (cat.Base.Position - eye()).Magnitude < L.See then
						local hole = cat.Base * CFrame.new(0, L.HoleUp, -1)
						ours(FX.Template("GatoChega", hole), hole, L.Spark)
						sound("TapBite", "DogBite", cat.Base.Position, 0.8, 1.7)
					end
				end
			end
		end
	end
	for key, cat in cats do
		if not seen[key] then
			cat.Lost = cat.Lost or now
		end
	end
end

local function wipe()
	for key, cat in cats do
		cats[key] = nil
		pcall(drop, cat)
	end
end

-- o botão ARRANCAR de cada casa (a caixinha invisível do servidor)
local function prompts()
	local found: { [number]: ProximityPrompt } = {}
	for _, one in Workspace:GetChildren() do
		local prompt = if one.Name == "TapBox" then one:FindFirstChild("CutPrompt") else nil
		if prompt and prompt:IsA("ProximityPrompt") then
			found[tonumber(prompt:GetAttribute("PlotIndex")) or 0] = prompt
		end
	end
	for _, cat in cats do
		local prompt = found[cat.Plot]
		if prompt ~= cat.Prompt then
			for _, link in cat.Links do
				link:Disconnect()
			end
			cat.Prompt, cat.Links, cat.Hold = prompt, {}, nil
			if prompt then
				table.insert(cat.Links, prompt.PromptButtonHoldBegan:Connect(function()
					cat.Hold = os.clock()
					sound("TapWind", "Decoder", cat.Base.Position, 0.5, 1.6)
				end))
				table.insert(cat.Links, prompt.PromptButtonHoldEnded:Connect(function()
					cat.Hold = nil
				end))
			end
		end
	end
end

-- algum modelo dele chegou depois das peças? Só troca com ele quieto: no meio da chegada, espera
local function late(cat: Cat, now: number): boolean
	if not cat.Come or now - cat.Come < NEW then
		return false
	end
	return Kit.Late(cat.Box) or Kit.Late(cat.Face) or Kit.Late(cat.Paw) or Kit.Late(cat.Notes[1])
end

local function check()
	local now = os.clock()
	for key, cat in cats do
		-- a casa subiu de nível, o modelo chegou depois, ou alguém limpou a pasta dos efeitos: monta de novo, sem barulho
		local whole = cat.Wire.Folder.Parent and cat.Box and cat.Box.Model.Parent
		if not cat.Lost and (Kit.Level(cat.Plot) ~= cat.Level or not whole or late(cat, now)) then
			local fresh = build(cat.Plot, cat.From, now - OLD)
			if fresh then
				drop(cat)
				cats[key] = fresh
				cat = fresh
			end
		end
		local anchor, stage = machineOf(cat.Plot)
		local den = cat.Den
		local other = den and not cat.Lost and now - den.T0 > NEW and (Kit.Late(den.Rig) or Kit.Late(den.Plate))
		if den and (not anchor or stage ~= den.Stage or (anchor.Position - den.Anchor.Position).Magnitude > 0.05 or other) then
			dropDen(cat)
			den = nil
		end
		if anchor and not den and not cat.Lost then
			enter(cat, anchor, stage, now, false)
		end
	end
	for key, word in endings do
		if now - word.At > 10 then
			endings[key] = nil
		end
	end
	if next(cats) then
		prompts()
	end
end

function TapFX.Ended(data: any)
	if type(data) == "table" and data.plot and data.from then
		endings[data.plot .. ":" .. data.from] = { How = tostring(data.how), At = os.clock() }
	end
end

function TapFX.Start()
	if started or not C.On then
		return
	end
	started = true
	local folder = Kit.Folder()
	if not folder then
		return
	end
	Workspace:WaitForChild("Plots", 60)
	local function failed()
		wipe()
		broken = os.clock() + MENDS -- sem repetir o erro a cada quadro; depois disso, tudo volta parado no lugar
	end
	if not guard("primeira", function()
		read(true)
	end) then
		failed()
	end
	folder:GetAttributeChangedSignal("Taps"):Connect(function()
		if not guard("lista", read) then
			failed()
		end
	end)
	RunService.PreRender:Connect(function(dt)
		if next(cats) and not guard("quadro", function()
			step(dt)
		end) then
			failed()
		end
	end)
	while true do
		if broken > 0 and os.clock() > broken then
			broken = 0
			guard("de novo", function()
				read(true)
			end)
		end
		guard("conferência", check)
		task.wait(CHECK)
	end
end

return TapFX
