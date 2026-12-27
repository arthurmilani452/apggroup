--[[
	Critters (ModuleScript em StarterPlayer > StarterPlayerScripts): os bichinhos (Task 35, spec A.9 item 3), só na tela de cada
	jogador. Puro enfeite: nada colide, entra em consulta ou dispara toque, e o servidor nem sabe deles.
	  • Critters.Start(pedestrians)   liga o laço (o ClientMain chama, num pcall, com o módulo Pedestrians)
	  • Critters.Scare(x, z, reach, seconds)   um susto: os bandos a até `reach` dali voam e só voltam depois (o DELEGADO ROBÔ chegando)
	O que aparece:
	  - pombos: um bando (Config.Critters.Pigeons.PerFlock) em cada peça fantasma Pombos da pasta Workspace.Map.Critters (o
	    gerador, world.build_critters), andando em volta e bicando o chão; um jogador a até FleeRadius (8) studs de um pombo faz o
	    bando voar para longe, batendo as asas (as peças AsaE e AsaD do modelo giram na dobradiça Hinge), e ele volta e pousa
	    depois, quando ninguém está perto;
	  - caranguejos: PerArea em cada peça Areia (um trecho de areia da Praia), andando de lado sem sair dele;
	  - cachorros e gatos: 1 em cada 4 pedestres (o número da vaga dele no Pedestrians, sempre o mesmo bicho para a mesma vaga)
	    anda com um AO LADO dele, como na guia (no lado da pista com mais espaço, o PetSide do gerador; perto de um trecho
	    bloqueado espera no lado ou vai atrás do dono, sem pular e sem passar pelo corpo dele), correndo atrás quando o dono corre
	    do alarme.
	As contas são do Shared/CritterRules (testado no Lune); aqui só se monta e mexe. Os modelos são o Pombo, o Caranguejo, o
	Cachorro e o Gato de ReplicatedStorage.Models3D (o Models do servidor carrega pelo Config.Models), postos pela peça Pivot (o
	chão, no meio do bicho); sem o modelo, um bichinho de blocos, trocado pelo modelo quando ele chega (procura a cada Retry s).
	Bicho de juntas (Config.CritterLook: o modelo novo, quando ele tem número): perna, asa, pescoço e rabo se mexem de verdade, nas contas do
	Shared/CritterMoves. Cada junta é um CFrame a mais, e a peça dela vai junto. As contas das juntas só rodam perto da câmera e na frente dela
	(CritterLook.Near); longe, com gráficos baixos ou com menos movimento, o corpo anda duro como sempre (só a asa de quem voa continua batendo).
	No Natal (o atributo Natal do Workspace, posto pelo servidor) cada um põe o gorro: as peças do modelo GorroNatal, uma por cor, entram
	na lista de peças do bicho, na cabeça dele (NatalScreenRules.Hats), e andam no mesmo BulkMoveTo. Sem gorro com gráficos baixos,
	no bichinho de blocos e enquanto o GorroNatal não chega.
	Como fica leve:
	  - um laço só (RunService.Heartbeat) a 30 passos por segundo, e um Workspace:BulkMoveTo por passo para todas as peças;
	  - bando ou trecho de areia a mais de Config.Critters.Range studs da câmera fica parado, sem conta nenhuma; o bicho de um
	    pedestre longe da câmera também (o pedestre fica parado);
	  - "gráficos baixos" (atributo LowGfx do jogador): fica 1 em cada Config.Critters.LowGfx pombos e caranguejos;
	  - o laço roda num pcall: um erro avisa uma vez, tira os bichinhos e não derruba nada da tela; os cachorros e gatos dos
	    pedestres rodam num pcall só deles (revisão final): um erro neles avisa uma vez e tira só eles, e os pombos e
	    caranguejos continuam.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local CR = require(Shared:WaitForChild("CritterRules"))
local CM = require(Shared:WaitForChild("CritterMoves"))
local NatalScreenRules = require(Shared:WaitForChild("NatalScreenRules"))
local WorldLifeRules = require(Shared:WaitForChild("WorldLifeRules"))

local Critters = {}

local C = Config.Critters
local P, K, PET = C.Pigeons, C.Crabs, C.Pets
local LOOK = Config.CritterLook
local TICK = 1 / 30 -- 30 passos por segundo
local MAX_STEP = 0.25 -- um quadro muito longo (a tela travou) anda no máximo isto (s)
local CRAB_SEED = 20261218
local HIP = CFrame.new(0, 0.3, 0) -- o pombo bica girando em volta do quadril
local player = Players.LocalPlayer

-- o bichinho de blocos de cada bicho (sem o modelo): { forma, tamanho, posição (o pé na origem, a frente -Z), cor }
local BALL, BLOCK = Enum.PartType.Ball, Enum.PartType.Block
local FALLBACK = {
	Pombo = {
		{ BALL, Vector3.new(0.8, 0.8, 0.8), Vector3.new(0, 0.6, 0.05), Color3.fromRGB(158, 166, 200) },
		{ BALL, Vector3.new(0.5, 0.5, 0.5), Vector3.new(0, 1.12, -0.4), Color3.fromRGB(118, 126, 176) },
		{ BLOCK, Vector3.new(0.12, 0.1, 0.25), Vector3.new(0, 1.1, -0.7), Color3.fromRGB(255, 200, 60) },
	},
	Caranguejo = {
		{ BLOCK, Vector3.new(1.3, 0.45, 0.9), Vector3.new(0, 0.38, 0.05), Color3.fromRGB(240, 84, 54) },
		{ BALL, Vector3.new(0.45, 0.45, 0.45), Vector3.new(0.7, 0.45, -0.85), Color3.fromRGB(255, 112, 72) },
		{ BALL, Vector3.new(0.45, 0.45, 0.45), Vector3.new(-0.7, 0.45, -0.85), Color3.fromRGB(255, 112, 72) },
	},
	Cachorro = {
		{ BLOCK, Vector3.new(0.9, 0.85, 1.5), Vector3.new(0, 0.9, 0.08), Color3.fromRGB(214, 146, 74) },
		{ BLOCK, Vector3.new(0.9, 0.9, 0.9), Vector3.new(0, 1.5, -0.7), Color3.fromRGB(214, 146, 74) },
	},
	Gato = {
		{ BLOCK, Vector3.new(0.7, 0.65, 1.25), Vector3.new(0, 0.64, 0.05), Color3.fromRGB(248, 150, 58) },
		{ BLOCK, Vector3.new(0.75, 0.72, 0.72), Vector3.new(0, 1.08, -0.56), Color3.fromRGB(248, 150, 58) },
	},
}

-- o esqueleto do bicho de juntas: o nome de cada uma, o pai (0 = o bicho inteiro), o pulo do ponto do pai até o dela, a pose (o CritterMoves escreve) e onde
-- ela está neste passo
type Rig = { names: { string }, parent: { number }, at: { Vector3 }, hop: { CFrame }, pose: { [string]: CFrame }, frames: { CFrame } }
-- um bicho na tela: as peças e onde cada uma fica em relação ao pivô (o pé); as asas do pombo de hoje giram na dobradiça. source = o modelo de que ele foi
-- copiado ("" = blocos). Com rig: joint = a junta de cada peça (0 = nenhuma) e near = onde ela fica em relação à junta
type Body = {
	model: Model, source: string, hat: boolean, parts: { BasePart }, offsets: { CFrame }, wing: { number },
	rig: Rig?, joint: { number }, near: { CFrame },
}
type Holder = { kind: string, body: Body?, shown: boolean, fat: boolean?, go: number?, gaze: number? }
-- o bicho de um pedestre: onde está agora (corre atrás do lugar dele) e se o pedestre ainda existe (seen); mood = o passeio do de juntas (CR.PetStep)
type Pet = { kind: string, body: Body?, shown: boolean, x: number, y: number, z: number, seen: boolean, jump: number?, mood: CR.Stroller? }

local folder: Folder? = nil
local conn: RBXScriptConnection? = nil
local started = false
local low = false
local calm = false -- menos movimento
local view: CFrame? = nil -- a câmera neste passo

local flocks: { { f: CR.Flock, birds: { Holder }, first: number } } = {}
local beaches: { { area: CR.Area, crabs: { CR.Crab }, bodies: { Holder }, first: number } } = {}
local pets: { [number]: Pet } = {}
local petsOn = true -- desliga se os bichos dos pedestres derem erro (só eles param)

local rng = Random.new()
local function rand(a: number, b: number): number
	return rng:NextNumber(a, b)
end

local function localFolder(): Folder
	local f = folder
	if f and f.Parent then
		return f
	end
	local created = Instance.new("Folder")
	created.Name = "Critters"
	created.Parent = Workspace
	folder = created
	return created
end

local function quiet(p: BasePart)
	p.Anchored = true
	p.CanCollide = false
	p.CanTouch = false
	p.CanQuery = false
end

---------------------------------------------------------------------
-- corpos: o modelo do Blender ou o bichinho de blocos
---------------------------------------------------------------------

local function template(kind: string): Model?
	local models = ReplicatedStorage:FindFirstChild("Models3D")
	local found = models and models:FindFirstChild(kind)
	return if found and found:IsA("Model") then found else nil
end

-- o modelo deste bicho: o de juntas, se ele já chegou; senão o de sempre (nil = blocos)
local function sourceOf(kind: string): (Model?, any)
	local look = LOOK[kind]
	local new = look and template(look.Model)
	if new then
		return new, look
	end
	return template(kind), nil
end

-- uma cópia do modelo com o pivô na peça Pivot dele (que sai), sem script nenhum
local function copy(source: Model): Model
	local model = source:Clone()
	model.PrimaryPart = nil
	local pivot = model:FindFirstChild("Pivot", true)
	if pivot and pivot:IsA("BasePart") then
		model.WorldPivot = pivot.CFrame
		pivot:Destroy()
	else
		local box, size = model:GetBoundingBox()
		model.WorldPivot = box * CFrame.new(0, -size.Y / 2, 0)
	end
	for _, d in model:GetDescendants() do
		if d:IsA("LuaSourceContainer") then
			d:Destroy()
		end
	end
	return model
end

-- é para os bichinhos usarem gorro agora?
local function hatOn(): boolean
	return not low and Workspace:GetAttribute("Natal") == true and template("GorroNatal") ~= nil
end

-- põe a peça na lista do corpo: `place` é onde ela fica em relação ao pivô (o pé), e joint, de que junta ela é
local function attach(body: Body, part: BasePart, place: CFrame, wing: number, joint: number)
	table.insert(body.parts, part)
	table.insert(body.offsets, place)
	table.insert(body.wing, wing)
	if body.rig then
		table.insert(body.joint, joint)
		table.insert(body.near, if joint == 0 then place else CFrame.new(-body.rig.at[joint]) * place)
	end
end

-- o gorro vira peças do bicho: na cabeça, caído para trás, no tamanho dela. No de juntas ele vai com a Cabeca; push = o quanto ela saiu do lugar (o gordo)
local function addHat(body: Body, spot: any, joint: number, push: Vector3)
	local source = template("GorroNatal")
	if not (spot and source) then
		return
	end
	local hat = copy(source)
	hat:ScaleTo(hat:GetScale() * spot.Scale)
	local origin = hat.WorldPivot
	local seat = CFrame.new(spot.At[1], spot.At[2], spot.At[3]) * CFrame.Angles(math.rad(spot.Tilt), 0, 0) + push
	for _, d in hat:GetDescendants() do
		if d:IsA("BasePart") then
			quiet(d)
			attach(body, d, seat * origin:ToObjectSpace(d.CFrame), 0, joint)
		end
	end
	for _, part in body.parts do
		part.Parent = body.model
	end
	hat:Destroy()
end

-- o esqueleto, do Config.CritterLook. fat: os pontos das juntas acompanham o corpo esticado (os pés só se afastam: a perna continua do mesmo tamanho)
local function rigOf(look: any, fat: Vector3): Rig
	local rig: Rig = { names = {}, parent = {}, at = {}, hop = {}, pose = {}, frames = {} }
	for j, spec in look.Joints do
		local at = Vector3.new(spec.At[1], spec.At[2], spec.At[3])
		at *= if string.sub(spec.Label, 1, 2) == "Pe" then Vector3.new(fat.X, 1, fat.Z) else fat
		local up = if spec.Parent then table.find(rig.names, spec.Parent) or 0 else 0
		rig.names[j], rig.parent[j], rig.at[j] = spec.Label, up, at
		rig.hop[j] = CFrame.new(if up == 0 then at else at - rig.at[up])
		rig.pose[spec.Label], rig.frames[j] = CFrame.new(), CFrame.new()
	end
	return rig
end

-- estica a peça nos eixos do modelo (as peças vêm em pé, mas podem vir viradas de 90 em 90 graus)
local function stretch(part: BasePart, place: CFrame, by: Vector3)
	local function along(axis: Vector3): number
		return math.abs(axis.X) * by.X + math.abs(axis.Y) * by.Y + math.abs(axis.Z) * by.Z
	end
	part.Size *= Vector3.new(along(place.RightVector), along(place.UpVector), along(place.LookVector))
end

local function build(kind: string, fat: boolean?): Body
	local source, look = sourceOf(kind)
	local model: Model
	if source then
		model = copy(source)
	else
		model = Instance.new("Model")
		for i, spec in FALLBACK[kind] or FALLBACK.Pombo do
			local p = Instance.new("Part")
			p.Name = "Bloco" .. i
			p.Shape = spec[1]
			p.Size = spec[2]
			p.CFrame = CFrame.new(spec[3])
			p.Color = spec[4]
			p.Material = Enum.Material.SmoothPlastic
			p.TopSurface = Enum.SurfaceType.Smooth
			p.BottomSurface = Enum.SurfaceType.Smooth
			p.Parent = model
		end
		model.WorldPivot = CFrame.new()
	end
	model.Name = kind
	local origin = model.WorldPivot
	local plump = if fat and look and look.Fat then look.Fat else nil
	local by = if plump then Vector3.new(plump.Size[1], plump.Size[2], plump.Size[3]) else Vector3.one
	local rig = if look then rigOf(look, by) else nil
	local body: Body = {
		model = model, source = if source then source.Name else "", hat = source ~= nil and hatOn(), parts = {}, offsets = {}, wing = {}, rig = rig, joint = {}, near = {},
	}
	local head, push = 0, Vector3.zero
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			quiet(d)
			local place = origin:ToObjectSpace(d.CFrame)
			local label = string.match(d.Name, "^([^_]+)_") or d.Name
			if rig then
				local j = table.find(rig.names, label) or 0
				if plump and table.find(plump.Labels, label) then
					stretch(d, place, by)
					place = place.Rotation + place.Position * by
				elseif plump and j > 0 then
					local at = look.Joints[j].At
					place += rig.at[j] - Vector3.new(at[1], at[2], at[3])
				end
				attach(body, d, place, 0, j)
			else
				-- a asa do pombo: +1 a direita (AsaD), -1 a esquerda (AsaE); 0 o resto
				attach(body, d, place, if label == "AsaD" then 1 elseif label == "AsaE" then -1 else 0, 0)
			end
		end
	end
	if body.hat then
		if rig then
			head = if look.Hat then table.find(rig.names, look.Hat.On or "Cabeca") or 0 else 0
			if head > 0 then
				local at = look.Joints[head].At
				push = rig.at[head] - Vector3.new(at[1], at[2], at[3])
			end
		end
		addHat(body, if rig then look.Hat else NatalScreenRules.Hats[kind], head, push)
	end
	return body
end

-- o corpo do bicho (montado na primeira vez; o de blocos vira o modelo quando ele chega, em refresh)
local function bodyOf(h: Holder): Body
	local body = h.body
	if not body then
		body = build(h.kind, h.fat)
		h.body = body
	end
	return body :: Body
end

local function show(h: Holder, on: boolean)
	h.shown = on
	local body = h.body
	if body then
		body.model.Parent = if on then localFolder() else nil
	end
end

local function drop(h: Holder)
	if h.body then
		h.body.model:Destroy()
		h.body = nil
	end
end

---------------------------------------------------------------------
-- o passo: junta as peças e os CFrames de todo mundo e manda de uma vez (BulkMoveTo)
---------------------------------------------------------------------

local moveParts: { BasePart } = {}
local moveFrames: { CFrame } = {}
local hingeR = CFrame.new(P.Hinge[1], P.Hinge[2], P.Hinge[3])
local hingeL = CFrame.new(-P.Hinge[1], P.Hinge[2], P.Hinge[3])

-- posed: no bicho de juntas, a pose do rig vale (sem ela, ele anda duro)
local function place(h: Holder, cf: CFrame, wing: number, posed: boolean?)
	if not h.shown then
		return
	end
	local body = bodyOf(h)
	if body.model.Parent == nil then
		body.model.Parent = localFolder()
	end
	local rig = body.rig
	if rig and posed then
		local frames, pose = rig.frames, rig.pose
		for j, name in rig.names do
			local up = rig.parent[j]
			frames[j] = (if up == 0 then cf else frames[up]) * rig.hop[j] * pose[name]
		end
		for i, part in body.parts do
			local j = body.joint[i]
			table.insert(moveParts, part)
			table.insert(moveFrames, (if j == 0 then cf else frames[j]) * body.near[i])
		end
		return
	end
	local flapR = if wing ~= 0 then hingeR * CFrame.Angles(0, 0, wing) * hingeR:Inverse() else nil
	local flapL = if wing ~= 0 then hingeL * CFrame.Angles(0, 0, -wing) * hingeL:Inverse() else nil
	for i, part in body.parts do
		local side = body.wing[i]
		local frame = cf
		if side == 1 and flapR then
			frame = cf * flapR
		elseif side == -1 and flapL then
			frame = cf * flapL
		end
		table.insert(moveParts, part)
		table.insert(moveFrames, frame * body.offsets[i])
	end
end

local threats: { { number } } = {}
local function readThreats()
	local n = 0
	for _, p in Players:GetPlayers() do
		local char = p.Character
		local root = char and char:FindFirstChild("HumanoidRootPart")
		if root and root:IsA("BasePart") then
			n += 1
			local pos = root.Position
			local t = threats[n]
			if t then
				t[1], t[2], t[3] = pos.X, pos.Y, pos.Z
			else
				threats[n] = { pos.X, pos.Y, pos.Z }
			end
		end
	end
	for k = #threats, n + 1, -1 do
		threats[k] = nil
	end
end

local function far(eye: Vector3?, x: number, y: number, z: number): boolean
	return eye ~= nil and (x - eye.X) ^ 2 + (y - eye.Y) ^ 2 + (z - eye.Z) ^ 2 > C.Range * C.Range
end

-- perto da câmera e na frente dela: só aí as contas das juntas rodam
local function lively(x: number, y: number, z: number): boolean
	if low or calm or view == nil then
		return false
	end
	local way = Vector3.new(x, y, z) - view.Position
	return way.Magnitude < LOOK.Near and way:Dot(view.LookVector) > -8
end

-- vai de `from` até `to` sem pular: no máximo `step` por vez
local function toward(from: number, to: number, step: number): number
	return from + math.clamp(to - from, -step, step)
end

local scare: { X: number, Z: number, Reach: number, Until: number }? = nil

function Critters.Scare(x: number, z: number, reach: number, seconds: number)
	scare = { X = x, Z = z, Reach = reach, Until = os.clock() + seconds }
end

local function stepPigeons(eye: Vector3?, now: number, dt: number)
	local boo = if scare and os.clock() < scare.Until then scare else nil
	for _, g in flocks do
		local a = g.f.Area
		if not far(eye, a.X, a.Y, a.Z) then
			local loud = boo ~= nil and (a.X - boo.X) ^ 2 + (a.Z - boo.Z) ^ 2 < boo.Reach ^ 2
			CR.FlockStep(g.f, if loud then { { a.X, a.Y, a.Z } } else threats, now, dt, P)
			local flying = g.f.U > 0
			local live = flying or lively(a.X, a.Y, a.Z)
			for i, h in g.birds do
				if h.shown then
					local x, y, z, yaw, pitch, wing = CR.Pigeon(g.f, i, now, P)
					local cf = CFrame.new(x, y, z) * CFrame.Angles(0, yaw, 0)
					local rig = bodyOf(h).rig
					if rig and live then
						local act, u, step, open = CR.PigeonAct(g.f, i, now, P)
						if flying then
							local tilt, roll = CR.FlightTilt(g.f)
							cf *= CFrame.Angles(tilt, 0, roll)
						elseif act ~= "Walk" then
							CM.Pose("Pombo", "Walk", step, 0, rig.pose) -- parado, os pés ficam onde ele parou
						end
						CM.Pose("Pombo", act, u, open, rig.pose)
					elseif pitch ~= 0 then
						cf = cf * HIP * CFrame.Angles(pitch, 0, 0) * HIP:Inverse()
					end
					place(h, cf, wing, live)
				end
			end
		end
	end
end

local function stepCrabs(eye: Vector3?, now: number, dt: number)
	for _, b in beaches do
		local a = b.area
		if not far(eye, a.X, a.Y, a.Z) then
			local live = lively(a.X, a.Y, a.Z)
			for i, c in b.crabs do
				local h = b.bodies[i]
				local rig = if h.shown then bodyOf(h).rig else nil
				local seen, gaze = false, 0
				if rig then
					seen, gaze = CR.CrabShy(c, a, threats, dt, LOOK.Caranguejo.Shy)
				end
				local x, y, z, yaw, moving = CR.CrabStep(c, a, dt, rand, K)
				if rig and live then
					local pose = rig.pose
					local go = toward(h.go or 0, if moving then 1 else 0, 7 * dt)
					h.go, h.gaze = go, toward(h.gaze or 0, gaze, 9 * dt)
					CM.Pose("Caranguejo", "Walk", (c.Went or 0) / CM.Stride("Caranguejo", "Walk") + 0.37 * i, go, pose)
					if go < 1 then
						CM.Pose("Caranguejo", "Stop", now + 1.7 * i, 1 - go, pose)
					end
					if (c.Fear or 0) > 0 then
						CM.Pose("Caranguejo", "Threat", now + i, c.Fear :: number, pose)
					end
					if seen then
						CM.Gaze("Caranguejo", h.gaze :: number, 1, pose)
					end
					place(h, CFrame.new(x, y, z) * CFrame.Angles(0, yaw, 0), 0, true)
				elseif h.shown then
					-- andando, balança de um lado para o outro e quica de leve
					local wob = if moving then math.sin(now * 14 + i) else 0
					place(h, CFrame.new(x, y + 0.04 * math.abs(wob), z) * CFrame.Angles(0, yaw, math.rad(7) * wob), 0)
				end
			end
		end
	end
end

-- os studs de um passo inteiro de cada bicho, do parado (0) à corrida (3)
local strides: { [string]: (number) -> number } = {}
for _, kind in PET.Kinds do
	strides[kind] = function(go: number): number
		return if go > 1 then CM.Stride(kind, "Trot", go - 1) else CM.Stride(kind, "Walk")
	end
end

-- o cachorro e o gato de juntas: andam, trotam e correm conforme o chão que passa; o dono para, sentam
local function stepStroller(p: Pet, rig: Rig, id: number, w: any, lane: any, now: number, dt: number)
	local look = LOOK[p.kind]
	local tx, ty, tz, yaw = CR.PetSpot(w, lane, PET)
	local m = p.mood
	if m == nil then
		m = CR.Stroller(p.x, p.z, yaw)
		p.mood = m
	end
	local s = m :: CR.Stroller
	local ox, oz = lane.A[1] + (lane.B[1] - lane.A[1]) * w.T, lane.A[3] + (lane.B[3] - lane.A[3]) * w.T
	CR.PetStep(s, tx, tz, yaw, ox, oz, dt, rand, PET, look, strides[p.kind])
	p.x, p.y, p.z = s.X, ty, s.Z
	local pose = rig.pose
	if s.Sit > 0 then
		CM.Pose(p.kind, "Sit", now + id, s.Sit, pose)
		CM.Gaze(p.kind, s.Gaze, s.Sit, pose)
		if s.Habit then
			CM.Pose(p.kind, look.Rest.Habit, s.Habit :: number, s.Keen, pose)
		end
	elseif s.Go > 1 then
		CM.Pose(p.kind, "Trot", s.Step, s.Go - 1, pose)
	else
		CM.Pose(p.kind, "Walk", s.Step, s.Go, pose)
	end
	place(p, CFrame.new(p.x, p.y + (p.jump or 0), p.z) * CFrame.Angles(0, s.Yaw, 0), 0, true)
end

local function stepPets(pedestrians: any, now: number, dt: number)
	for _, pet in pets do
		pet.seen = false
	end
	if type(pedestrians) == "table" and type(pedestrians.Each) == "function" then
		pedestrians.Each(function(id: number, w: any, lane: any, awake: boolean)
			local kind = CR.PetFor(id, PET)
			if not (kind and lane) then
				return
			end
			local pet = pets[id]
			if pet == nil or pet.kind ~= kind then
				if pet then
					drop(pet)
				end
				local tx, ty, tz = CR.PetSpot(w, lane, PET)
				pet = { kind = kind, body = nil, shown = true, x = tx, y = ty, z = tz, seen = true }
				pets[id] = pet :: Pet
			end
			local p = pet :: Pet
			p.seen = true
			if not awake then
				return -- o dono está longe da câmera e parado: o bicho também
			end
			local rig = bodyOf(p).rig
			if rig and lively(p.x, p.y, p.z) then
				stepStroller(p, rig, id, w, lane, now, dt)
				return
			end
			p.mood = nil -- longe: anda duro, sem conta de junta nenhuma
			local tx, ty, tz, yaw = CR.PetSpot(w, lane, PET)
			local dx, dz = tx - p.x, tz - p.z
			local d = math.sqrt(dx * dx + dz * dz)
			if d > PET.Snap then
				p.x, p.z = tx, tz -- o dono renasceu em outra pista
			elseif d > 1e-3 then
				local k = math.min(1, PET.Follow * dt / d)
				p.x, p.z = p.x + dx * k, p.z + dz * k
				if d > 1 then
					yaw = math.atan2(-dx, -dz) -- correndo para o lugar: olha para onde corre
				end
			end
			p.y = ty
			local walking = (w.Wait <= 0) or d > 0.3
			local hop = if walking then PET.Hop * math.abs(math.sin(math.pi * PET.StepRate * now + id)) else 0
			place(p, CFrame.new(p.x, p.y + hop + (p.jump or 0), p.z) * CFrame.Angles(0, yaw, 0), 0)
		end)
	end
	for id, pet in pets do
		if not pet.seen then
			drop(pet)
			pets[id] = nil
		end
	end
end

-- gráficos baixos: fica 1 em cada C.LowGfx pombos e caranguejos (a contagem passa por todos, bando por bando)
local function applyLow()
	low = player:GetAttribute("LowGfx") == true
	for _, g in flocks do
		for i, h in g.birds do
			show(h, WorldLifeRules.Shown(g.first + i, low, C.LowGfx))
		end
	end
	for _, b in beaches do
		for i, h in b.bodies do
			show(h, WorldLifeRules.Shown(b.first + i, low, C.LowGfx))
		end
	end
end

-- o modelo que chegou depois: troca o bichinho por ele (os blocos pelo modelo, o de sempre pelo de juntas). E o gorro que é para pôr ou tirar
local function upgrade()
	local hat = hatOn()
	local names: { [string]: string } = {}
	for kind in FALLBACK do
		local source = sourceOf(kind)
		names[kind] = if source then source.Name else ""
	end
	local function check(h: any)
		local body = h.body
		if body and (body.source ~= names[h.kind] or (body.source ~= "" and body.hat ~= hat)) then
			drop(h)
			show(h, h.shown)
		end
	end
	for _, g in flocks do
		g.f.Gait = if names.Pombo == LOOK.Pombo.Model then LOOK.Pombo.Gait else nil -- o de juntas passeia, para e bica; o de sempre roda sem parar
		for _, h in g.birds do
			check(h)
		end
	end
	for _, b in beaches do
		for _, h in b.bodies do
			check(h)
		end
	end
	for _, pet in pets do
		check(pet)
	end
end

---------------------------------------------------------------------
-- os lugares e o laço
---------------------------------------------------------------------

local function readAreas(): ({ CR.Area }, { CR.Area })
	local map = Workspace:WaitForChild("Map", 10)
	local spots = map and map:WaitForChild("Critters", 10)
	local pigeons, sands = {}, {}
	for _, p in if spots then spots:GetChildren() else {} do
		if p:IsA("BasePart") and (p.Name == "Pombos" or p.Name == "Areia") then
			local cf = p.CFrame
			local look = cf.LookVector
			local spec = { Pos = { cf.X, cf.Y, cf.Z }, Size = { p.Size.X, p.Size.Y, p.Size.Z }, Yaw = math.atan2(-look.X, -look.Z) }
			table.insert(if p.Name == "Pombos" then pigeons else sands, spec)
		end
	end
	-- em ordem fixa (a mesma em toda tela): pelo X e depois pelo Z
	local function order(a: any, b: any): boolean
		return if a.Pos[1] ~= b.Pos[1] then a.Pos[1] < b.Pos[1] else a.Pos[3] < b.Pos[3]
	end
	table.sort(pigeons, order)
	table.sort(sands, order)
	return CR.Areas(pigeons), CR.Areas(sands)
end

local function stop()
	if conn then
		conn:Disconnect()
		conn = nil
	end
	for _, g in flocks do
		for _, h in g.birds do
			pcall(drop, h)
		end
	end
	for _, b in beaches do
		for _, h in b.bodies do
			pcall(drop, h)
		end
	end
	for _, pet in pets do
		pcall(drop, pet)
	end
	table.clear(flocks)
	table.clear(beaches)
	table.clear(pets)
	if folder then
		folder:Destroy()
		folder = nil
	end
end

-- os bichos dos pedestres de agora: fn(pet), com kind, x, y e z só para ler. jump é a altura (studs) de um pulo por cima do passo dele: o
-- Crowd usa isto para o cachorro pular latindo quando o alarme toca (quem põe também zera)
function Critters.Pets(fn: (Pet) -> ())
	for _, pet in pets do
		fn(pet)
	end
end

function Critters.Start(pedestrians: any)
	if started then
		return
	end
	started = true
	local pigeonAreas, sandAreas = readAreas()
	local count = 0
	for k, area in pigeonAreas do
		local g = { f = CR.Flock(area, P.PerFlock, k, P), birds = {}, first = count }
		for i = 1, P.PerFlock do
			g.birds[i] = { kind = "Pombo", body = nil, shown = true, fat = i == (k * 2) % P.PerFlock + 1 } -- um gordo em cada bando
		end
		count += P.PerFlock
		table.insert(flocks, g)
	end
	count = 0
	for k, area in sandAreas do
		local b = { area = area, crabs = CR.Crabs(area, K.PerArea, CRAB_SEED + k, K), bodies = {}, first = count }
		for i = 1, K.PerArea do
			b.bodies[i] = { kind = "Caranguejo", body = nil, shown = true }
		end
		count += K.PerArea
		table.insert(beaches, b)
	end
	applyLow()
	upgrade()
	player:GetAttributeChangedSignal("LowGfx"):Connect(function()
		pcall(applyLow)
	end)
	local acc, since, now = 0, 0, 0
	conn = RunService.Heartbeat:Connect(function(frame: number)
		acc += frame
		if acc < TICK then
			return
		end
		local dt = math.min(acc, MAX_STEP)
		acc = 0
		local ok, err = pcall(function()
			now += dt
			since += dt
			if since >= C.Retry then
				since = 0
				upgrade()
			end
			local camera = Workspace.CurrentCamera
			view = if camera then camera.CFrame else nil
			local eye = if view then view.Position else nil
			calm = player:GetAttribute("LessMotion") == true
			readThreats()
			table.clear(moveParts)
			table.clear(moveFrames)
			stepPigeons(eye, now, dt)
			stepCrabs(eye, now, dt)
			if petsOn then
				local mark = #moveParts
				local okPets, petErr = pcall(stepPets, pedestrians, now, dt)
				if not okPets then
					-- só os cachorros e gatos param: tira o que eles já tinham posto para mover e os corpos deles
					warn("[Critters] os bichos dos pedestres pararam:", petErr)
					petsOn = false
					for k = #moveParts, mark + 1, -1 do
						moveParts[k] = nil
						moveFrames[k] = nil
					end
					for _, pet in pets do
						pcall(drop, pet)
					end
					table.clear(pets)
				end
			end
			if #moveParts > 0 then
				Workspace:BulkMoveTo(moveParts, moveFrames, Enum.BulkMoveMode.FireCFrameChanged)
			end
		end)
		if not ok then
			warn("[Critters] parou:", err)
			stop()
		end
	end)
end

return Critters
