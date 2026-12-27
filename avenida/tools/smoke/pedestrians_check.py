#!/usr/bin/env python3
"""
Confere os pedestres das calçadas (Task 34) num servidor do Roblox de verdade (Open Cloud, Luau Execution).

    python3 avenida/tools/smoke/pedestrians_check.py            # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/pedestrians_check.py --script   # só imprime o script Luau que seria enviado

O Pedestrians é da tela de cada jogador e a sessão não tem cliente: o script enviado carrega o Pedestrians.luau DE VERDADE em
dois ModuleScripts (duas tentativas independentes), trocando só duas linhas do texto (o jogador local vira uma pasta falsa com o
atributo LowGfx e a câmera vira uma tabela com o CFrame), põe o Shared e o Game do repositório no lugar, e monta no mapa
publicado a pasta Map.Walkways do gerador de agora (world.build_walkways) e, nas lojas que não têm, a porta da frente do gerador
(como o game_check). O laço roda no Heartbeat da sessão, e o quadro do BodyAnim também (sem física não há PreSimulation). Confere:
  1. sem a pasta ReplicatedStorage.PedestrianBodies, o Start desiste em Config.PedestrianLook.BodyWait s: nenhum pedestre e
     nenhum aviso;
  2. a reserva (sem os modelos): o PedestrianBodies.Init de verdade veste uma pessoa por corpo no R15 do Roblox, com todas as peças do Extras;
  3. o boneco do Blender: com um dublê de cada modelo Ped... e Pov... em ServerStorage.Models3D (uma caixa no lugar de cada peça; a malha só existe depois do
     envio), cada corpo tem as 15 peças e as 15 juntas do R15, as cores da pessoa, os pés no chão e tudo o mais soldado;
  4. com esses corpos, Workspace.Pedestrians com Config.Pedestrians.PerPlayer bonecos, cada um numa rua da pessoa dele, nenhuma peça colidindo, em
     consulta ou com toque, e só a HumanoidRootPart ancorada;
  5. cada boneco perto da câmera em cima de uma pista das de WalkPlan.Near da zona da câmera (o pé no chão dela, pela HipHeight), andando a até
     Speed[2] studs/s com o corpo inteiro junto da raiz e uma animação tocando no Animator; a até Near studs, com o clipe próprio e a sola no chão;
  6. o tchau para o jogador que passa na frente;
  7. o alarme (Pedestrians.Siren com a peça Alarm da Pastelaria): quem está a até FleeRadius da porta da frente pula de susto no lugar, de boca aberta, e
     corre a FleeSpeed para longe dela (ou fica na ponta da pista, encurralado); quem está mais longe segue no passo de antes;
  8. "menos movimento": nenhum clipe próprio, e no alarme corre direto;
  9. gráficos baixos (LowGfx): Config.Pedestrians.LowGfx bonecos; a câmera na zona 4: os de perto nas pistas de Near(4), cada um na rua dele;
 10. nenhum erro nem aviso no LogService.
A chave da API não aparece aqui: o proxy de rede põe o cabeçalho (veja luau_exec.py). Nunca imprima cabeçalhos.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import luau_exec  # noqa: E402

CLIENT = os.path.join(game_check.SRC, "StarterPlayer", "StarterPlayerScripts")
PEDESTRIANS = os.path.join(CLIENT, "Pedestrians.luau")
MODELS = os.path.join(game_check.AVENIDA, "art", "blender", "out", "models.json")
SWAP = [
    ("local player = Players.LocalPlayer", "local player = Players.LocalPlayer or _G.PedestriansTestPlayer"),
    ("local camera = Workspace.CurrentCamera", "local camera = _G.PedestriansTestCamera or Workspace.CurrentCamera"),
]


def pedestrians_source():
    src = game_check.read(PEDESTRIANS)
    for old, new in SWAP:
        if src.count(old) != 1:
            raise SystemExit(f"Pedestrians.luau: '{old}' não achado uma vez só (atualize o pedestrians_check.py)")
        src = src.replace(old, new)
    return src


def body_anim_source():
    """O BodyAnim da tela, com a câmera de mentira da conferência (ele só mexe em quem está perto dela)."""
    src, camera = game_check.read(os.path.join(CLIENT, "BodyAnim.luau")), "local camera = workspace.CurrentCamera"
    if src.count(camera) != 1:
        raise SystemExit(f"BodyAnim.luau: '{camera}' não achado uma vez só (atualize o pedestrians_check.py)")
    return src.replace(camera, "local camera = _G.PedestriansTestCamera or workspace.CurrentCamera")


def stand_ins():
    """Um dublê de cada modelo do povo da rua: o nome e o meio de cada peça (models.json)."""
    with open(MODELS, encoding="utf-8") as f:
        rows = [m for m in json.load(f) if m["script"] in ("Pedestres.py", "PovoA.py", "PovoB.py")]
    return "{\n" + "".join("\t%s = { %s },\n" % (m["name"], ", ".join('{ "%s", %g, %g, %g }' % (part, *at) for part, at in sorted(m["part_centers"].items())))
                           for m in rows) + "}"


def walkways():
    """A pasta Map.Walkways do gerador de agora (Inst)."""
    sys.path.insert(0, os.path.join(game_check.AVENIDA, "builder"))
    import common
    import world

    state, boxes, anchors = common.RNG.getstate(), list(common.BOXES), list(common.ANCHORS)
    try:
        common.reset()
        return world.build_world({})[0].find("Walkways")
    finally:  # devolve o sorteio e os registros do gerador como estavam
        common.RNG.setstate(state)
        common.BOXES[:] = boxes
        common.ANCHORS[:] = anchors


def build_script():
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list([m for m in game_check.modules(game_check.GAME) if m[0] in ("PedestrianBodies", "CraftedBody", "PoliceBody")]),
        "local PEDESTRIANS_SOURCE = " + game_check.long_string(game_check.slim(pedestrians_source())),
        "local BODY_ANIM_SOURCE = " + game_check.long_string(game_check.slim(body_anim_source())),
        "local STAND_INS = " + stand_ins(),
        "local WALKWAYS = " + game_check.lua_inst(walkways()),
        "local FRONT_DOORS = {\n" + "".join(f"\t[{json.dumps(sid)}] = {game_check.lua_inst(door)},\n"
                                            for sid, door in game_check.front_doors().items()) + "}",
        """
local HttpService = game:GetService("HttpService")
local LogService = game:GetService("LogService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local ServerScriptService = game:GetService("ServerScriptService")
local ServerStorage = game:GetService("ServerStorage")
local Workspace = game:GetService("Workspace")
local out = { logs = {} }

local logConn = LogService.MessageOut:Connect(function(message, kind)
	if kind == Enum.MessageType.MessageError or kind == Enum.MessageType.MessageWarning then
		table.insert(out.logs, string.sub(message, 1, 300))
	end
end)

-- servidor reaproveitado: tira o que a rodada anterior pôs; sem Remotes (o Effect.OnClientEvent só liga na tela)
for _, old in {
	ReplicatedStorage:FindFirstChild("Shared"), ReplicatedStorage:FindFirstChild("PedestrianBodies"),
	ReplicatedStorage:FindFirstChild("PedestriansCheck"), ReplicatedStorage:FindFirstChild("Remotes"),
	ServerScriptService:FindFirstChild("Game"), Workspace:FindFirstChild("Pedestrians"),
} do
	old:Destroy()
end
local function makeFolder(parent, name, list)
	local folder = Instance.new("Folder")
	folder.Name = name
	for _, item in list do
		local m = Instance.new("ModuleScript")
		m.Name = item[1]
		m.Source = item[2]
		m.Parent = folder
	end
	folder.Parent = parent
	return folder
end
local Shared = makeFolder(ReplicatedStorage, "Shared", SHARED_SOURCES)
local GameFolder = makeFolder(ServerScriptService, "Game", GAME_SOURCES)
local holder = makeFolder(ReplicatedStorage, "PedestriansCheck", { { "BodyAnim", BODY_ANIM_SOURCE }, { "PedestriansA", PEDESTRIANS_SOURCE }, { "PedestriansB", PEDESTRIANS_SOURCE } })

-- o mapa: as pistas do gerador de agora e a porta da frente das lojas que não têm
local function enumItem(current, value)
	for _, item in current.EnumType:GetEnumItems() do
		if item.Value == value then
			return item
		end
	end
	return current
end
local function buildNode(node, parent)
	local inst = Instance.new(node.class)
	inst.Name = node.name
	for key, value in node.props do
		if type(value) == "table" and value.token then
			inst[key] = enumItem(inst[key], value.token)
		else
			inst[key] = value
		end
	end
	for key, value in node.attributes do
		inst:SetAttribute(key, value)
	end
	for _, child in node.children do
		buildNode(child, inst)
	end
	inst.Parent = parent
	return inst
end
local map = Workspace:FindFirstChild("Map")
local oldWalk = map:FindFirstChild("Walkways")
if oldWalk then
	oldWalk:Destroy()
end
buildNode(WALKWAYS, map)
local shopsFolder = Workspace:FindFirstChild("Shops")
local pastelaria
for _, shop in shopsFolder:GetChildren() do
	local id = shop:GetAttribute("ShopId")
	if type(id) == "string" and FRONT_DOORS[id] and not shop:FindFirstChild("FrontDoor") then
		buildNode(FRONT_DOORS[id], shop)
	end
	if id == "Pastelaria" then
		pastelaria = shop
	end
end

local Config = require(Shared.Config)
local PedClips = require(Shared.PedClips)
local PedRig = require(Shared.PedRig)
local WalkPlan = require(Shared.WalkPlan)
local BodyAnim = require(holder.BodyAnim)
RunService.Heartbeat:Connect(BodyAnim.Step)
local P, LOOK = Config.Pedestrians, Config.PedestrianLook

-- as pistas, lidas como a tela lê
local parts = {}
for _, p in map.Walkways:GetChildren() do
	local cf = p.CFrame
	table.insert(parts, { Pos = { cf.X, cf.Y, cf.Z }, Size = { p.Size.X, p.Size.Y, p.Size.Z },
		Yaw = math.atan2(-cf.LookVector.X, -cf.LookVector.Z), Zone = p:GetAttribute("Zone") })
end
local lanes = WalkPlan.Lanes(parts)
out.lanes = #lanes

-- o jogador local e a câmera de mentira: na zona 1, no meio da avenida
local fakePlayer = Instance.new("Folder")
fakePlayer.Name = "JogadorFalso"
local character = Instance.new("Model") -- player.Character
character.Name = "Character"
local myRoot = Instance.new("Part")
myRoot.Name, myRoot.Anchored, myRoot.Position, myRoot.Parent = "HumanoidRootPart", true, Vector3.new(0, 500, 0), character
character.Parent = fakePlayer
local function middle(zone) return Config.Map.AvenueStartX + Config.Map.ZoneLength * (zone - 0.5) end -- o X do meio de uma zona
local camera = { CFrame = CFrame.new(middle(1), 6, 0) }
_G.PedestriansTestPlayer = fakePlayer
_G.PedestriansTestCamera = camera
out.range = LOOK.Range
out.perPlayer, out.lowGfx = P.PerPlayer, P.LowGfx
out.speed, out.fleeSpeed, out.fleeRadius = P.Speed[2], P.FleeSpeed, P.FleeRadius

-- 1) sem corpos: desiste em BodyWait s, em silêncio
do
	local A = require(holder.PedestriansA)
	local t0 = os.clock()
	local ok, err = pcall(A.Start)
	task.wait(0.5)
	out.noBodies = { ok = ok, err = if ok then false else tostring(err), seconds = os.clock() - t0,
		folder = Workspace:FindFirstChild("Pedestrians") ~= nil, wait = LOOK.BodyWait, logs = #out.logs }
end

-- a pose de agora (ou, com rest, a do boneco em pé), pelas juntas: sem física na sessão as peças não acompanham o Transform
local function poseOf(m, rest)
	local at, joints = { [m.HumanoidRootPart] = m.HumanoidRootPart.CFrame }, {}
	for _, j in m:GetDescendants() do
		if j:IsA("Motor6D") and j.Part0 and j.Part1 then
			table.insert(joints, { j.Part0, j.Part1, j.C0, if rest then CFrame.identity else j.Transform, j.C1 })
		elseif j:IsA("AnimationConstraint") and j.Attachment0 and j.Attachment1 then
			table.insert(joints, { j.Attachment0.Parent, j.Attachment1.Parent, j.Attachment0.CFrame, if rest then CFrame.identity else j.Transform, j.Attachment1.CFrame })
		end
	end
	for _ = 1, 6 do
		for _, j in joints do
			if at[j[1]] and not at[j[2]] then at[j[2]] = at[j[1]] * j[3] * j[4] * j[5]:Inverse() end
		end
	end
	return function(name) return at[m:FindFirstChild(name)] end
end
-- a altura da sola mais baixa em cima do chão do boneco
local function soleOf(m)
	local person = LOOK.People[m:GetAttribute("Outfit")]
	local now, rest = poseOf(m, false), poseOf(m, true)
	local root = m.HumanoidRootPart
	local ground = root.CFrame * CFrame.new(0, -m:GetAttribute("HipHeight") - root.Size.Y / 2, 0)
	local lowest = math.huge
	for _, side in { "Right", "Left" } do
		for _, c in { { -0.2, -0.6 }, { 0.2, -0.6 }, { -0.2, 0.35 }, { 0.2, 0.35 } } do
			local x, y, z = PedRig.Place(LOOK, person, side .. "Foot", { (if side == "Right" then 0.39 else -0.39) + c[1], 0, c[2] })
			local foot = side .. "Foot"
			local p = now(foot) * rest(foot):PointToObjectSpace((ground * CFrame.new(x, y, z)).Position)
			lowest = math.min(lowest, p.Y - ground.Y)
		end
	end
	return lowest
end

-- 2) os corpos de verdade: primeiro a reserva, depois o boneco do Blender (com os dublês)
local PedestrianBodies = require(GameFolder.PedestrianBodies)
local function bodiesNow()
	local t1 = os.clock()
	local ok, err = pcall(PedestrianBodies.Init)
	local folder
	repeat
		task.wait(0.1)
		folder = ReplicatedStorage:FindFirstChild("PedestrianBodies")
	until (folder and folder:GetAttribute("Ready")) or os.clock() - t1 > 50
	local r = { ok = ok, err = if ok then false else tostring(err), folder = folder ~= nil, seconds = os.clock() - t1, list = {} }
	for _, m in if folder then folder:GetChildren() else {} do
		local k = m:GetAttribute("Outfit")
		local person = LOOK.People[k]
		local wear, root = m:FindFirstChild("Wear"), m:FindFirstChild("HumanoidRootPart")
		local b = { id = m:GetAttribute("Person"), right = person ~= nil and person.Id == m:GetAttribute("Person"), wear = if wear then #wear:GetChildren() else -1, extras = #person.Extras,
			parts = 0, motors = 0, loose = {}, bad = 0, limbs = 0, colors = 0, wantColors = 0, hip = m:GetAttribute("HipHeight") }
		for _, d in m:GetDescendants() do
			if d:IsA("BasePart") then
				b.parts += 1
				if d.CanCollide or d.CanQuery or d.CanTouch or not d.Massless or d.Anchored ~= (d == root) then b.bad += 1 end
			elseif d:IsA("Motor6D") or d:IsA("AnimationConstraint") then
				b.motors += 1
			elseif d:IsA("LuaSourceContainer") or d:IsA("Humanoid") then
				b.bad += 1
			end
		end
		local rest = poseOf(m, true)
		for _, limb in PedRig.Limbs do
			if limb ~= "HumanoidRootPart" and rest(limb) then b.limbs += 1 end
		end
		for _, piece in PedRig.Pieces(LOOK, person) do
			if piece.main then
				b.wantColors += 1
				local p, c = m:FindFirstChild(piece.limb), piece.color
				if p and math.abs(p.Color.R * 255 - c[1]) + math.abs(p.Color.G * 255 - c[2]) + math.abs(p.Color.B * 255 - c[3]) < 3 then b.colors += 1 end
			end
		end
		-- a mão direita e a cabeça onde a conta diz (só no boneco do Blender)
		for _, piece in PedRig.Pieces(LOOK, person) do
			local limb, label = piece.limb, piece.piece
			for _, row in if piece.main then STAND_INS.PedCorpo else {} do
				if string.sub(row[1], 1, #label + 1) == label .. "_" and rest(limb) then
					local x, y, z = PedRig.Place(LOOK, person, limb, { if piece.left then -row[2] else row[2], row[3], row[4] })
					local at = root.CFrame * CFrame.new(x, y - b.hip - root.Size.Y / 2, z)
					table.insert(b.loose, (rest(limb).Position - at.Position).Magnitude)
				end
			end
		end
		b.sole = soleOf(m)
		b.kids = {}
		for _, name in { "Olho", "Pupila", "Susto" } do b.kids[name] = m:FindFirstChild(name) ~= nil end
		b.scream, b.eyes = person.Scream ~= nil, person.Eyes == true -- com Eyes, os olhos vêm nas peças só da pessoa
		table.insert(r.list, b)
	end
	return r
end
local oldStore = ServerStorage:FindFirstChild("Models3D")
if oldStore then
	oldStore:Destroy()
end
out.reserve = bodiesNow()
-- a reserva também toca os clipes de cada um
do
	local folder = ReplicatedStorage:FindFirstChild("PedestrianBodies")
	local vo = folder and folder:FindFirstChild("Pedestrian1")
	if vo then
		local m = vo:Clone()
		m.HumanoidRootPart.CFrame = CFrame.new(camera.CFrame.Position) * CFrame.new(0, 0, -10)
		m.Parent = Workspace
		PedClips.Register(require(Shared.BodyClips).Clips, LOOK)
		local before = poseOf(m, false)("RightHand")
		local stop = BodyAnim.Play(m, PedClips.Name("Vo", "Scare"))
		local moved = 0
		for _ = 1, 12 do
			task.wait()
			moved = math.max(moved, (poseOf(m, false)("RightHand").Position - before.Position).Magnitude)
		end
		out.reservePlays = stop ~= nil and moved or -1
		m:Destroy()
	end
	if folder then
		folder:Destroy()
	end
end
local store = Instance.new("Folder")
store.Name = "Models3D"
for name, list in STAND_INS do
	local m = Instance.new("Model")
	m.Name = name
	for _, row in list do
		local part = Instance.new("Part")
		part.Name, part.Size, part.CFrame, part.Anchored = row[1], Vector3.new(0.3, 0.3, 0.3), CFrame.new(20 + row[2], 100 + row[3], -30 + row[4]), true
		part.Parent = m
	end
	m.Parent = store
end
store.Parent = ServerStorage
out.init = bodiesNow()
local B = require(holder.PedestriansB)
local okB, errB = pcall(B.Start)
out.start = { ok = okB, err = if okB then false else tostring(errB) }
out.nearBy = LOOK.Near

-- a pista embaixo do boneco (o pé = a raiz menos a HipHeight e meia raiz): índice e distância no chão
local function laneOf(pos, foot)
	local best, bestD = nil, math.huge
	for i, lane in lanes do
		local a, b = lane.A, lane.B
		local dx, dz = b[1] - a[1], b[3] - a[3]
		local k = math.clamp(((pos.X - a[1]) * dx + (pos.Z - a[3]) * dz) / math.max(dx * dx + dz * dz, 1e-9), 0, 1)
		local d = math.sqrt((a[1] + k * dx - pos.X) ^ 2 + (a[3] + k * dz - pos.Z) ^ 2) + math.abs(foot - a[2])
		if d < bestD then
			best, bestD = i, d
		end
	end
	return best, bestD
end
local function snap()
	local list = {}
	local folder = Workspace:FindFirstChild("Pedestrians")
	for _, m in if folder then folder:GetChildren() else {} do
		local root = m:FindFirstChild("HumanoidRootPart")
		local head = m:FindFirstChild("Head")
		local r = { model = m, parts = 0, solid = 0, anchored = 0, rootAnchored = root.Anchored }
		for _, d in m:GetDescendants() do
			if d:IsA("BasePart") then
				r.parts += 1
				if d.CanCollide or d.CanQuery or d.CanTouch then
					r.solid += 1
				end
				if d.Anchored and d ~= root then
					r.anchored += 1
				end
			end
		end
		r.pos = root.Position
		r.head = (head.Position - root.Position).Magnitude
		local i, d = laneOf(r.pos, r.pos.Y - m:GetAttribute("HipHeight") - root.Size.Y / 2)
		r.lane, r.laneD, r.zone = i, d, lanes[i] and lanes[i].Zone
		r.cam = (r.pos - camera.CFrame.Position).Magnitude
		local controller = m:FindFirstChildOfClass("AnimationController")
		local animator = controller and controller:FindFirstChildOfClass("Animator")
		r.playing = if animator then #animator:GetPlayingAnimationTracks() else -1
		local person = LOOK.People[m:GetAttribute("Outfit")]
		r.home = person.Zones == nil or table.find(person.Zones, r.zone) ~= nil
		r.sole = soleOf(m)
		list[m] = r
	end
	B.Each(function(_, _, _, _, m, acting)
		if list[m] then
			list[m].acting = acting
		end
	end)
	return list
end
local function rows(a, b, dt, extra)
	local outRows = {}
	for m, r in a do
		local s = b[m]
		if s then
			local row = { parts = r.parts, solid = r.solid, anchored = r.anchored, rootAnchored = r.rootAnchored, laneD = s.laneD,
				zone = s.zone, cam = s.cam, playing = s.playing, head0 = r.head, head1 = s.head, home = s.home, acting = s.acting, sole = s.sole, who = m:GetAttribute("Person"),
				speed = math.sqrt((s.pos.X - r.pos.X) ^ 2 + (s.pos.Z - r.pos.Z) ^ 2) / dt }
			if extra then
				extra(row, r, s)
			end
			table.insert(outRows, row)
		end
	end
	return outRows
end

-- nada escrito em cima de ninguém: nem letreiro, nem balão, em nenhuma peça do povo, andando, no susto ou na corrida
out.words = 0
local function words()
	for _, home in { Workspace:FindFirstChild("Pedestrians"), ReplicatedStorage:FindFirstChild("PedestrianBodies") } do
		for _, d in home:GetDescendants() do
			if d:IsA("LayerCollector") or d:IsA("GuiObject") then
				out.words += 1
			end
		end
	end
end

task.wait(1.5)
words()
local s1, c1 = snap(), os.clock()
task.wait(1.0)
local s2, c2 = snap(), os.clock()
out.walk = rows(s1, s2, c2 - c1)
local near = {}
for _, i in WalkPlan.Near(lanes, 1) do
	near[i] = true
end
out.near1 = {}
for m, r in s2 do
	table.insert(out.near1, { near = near[r.lane] == true, cam = r.cam, laneD = r.laneD })
end

-- a sola no chão durante o passo de quem está perto
out.soles = {}
for _ = 1, 12 do
	task.wait(0.09)
	for m, r in snap() do
		if r.acting then
			local who = m:GetAttribute("Person")
			local o = out.soles[who] or { r.sole, r.sole }
			out.soles[who] = { math.min(o[1], r.sole), math.max(o[2], r.sole) }
		end
	end
end

-- o tchau: o jogador para 6 studs na frente de cada um de perto, até alguém levantar a mão
out.wave = false
do
	local t0 = os.clock()
	while not out.wave and os.clock() - t0 < 30 do -- um tchau a cada Wave.Every s na rua toda
		for m, r in snap() do
			if r.acting and not out.wave then
				myRoot.CFrame = m.HumanoidRootPart.CFrame * CFrame.new(0, 0, -6)
				local best = -99
				for _ = 1, 45 do
					task.wait()
					local now = poseOf(m, false)
					local head = now("Head").Position.Y
					best = math.max(best, now("RightHand").Position.Y - head, now("LeftHand").Position.Y - head)
				end
				if best > 0.1 then
					out.wave = { who = m:GetAttribute("Person"), up = best, seconds = os.clock() - t0 }
				end
			end
		end
	end
	myRoot.Position = Vector3.new(0, 500, 0)
end

-- 3) o alarme da Pastelaria: corre da porta da frente
local door = pastelaria and pastelaria:FindFirstChild("FrontDoor") and pastelaria.FrontDoor:FindFirstChild("Center")
out.door = door ~= nil
if door then
	local o = door.Position
	local s3 = snap()
	camera.CFrame = CFrame.new(o.X, 6, 0)
	-- a rua é comprida e são doze: espera até haver dois na frente da loja, com o clipe próprio (se ninguém passar em 60 s, a conferência diz)
	local wait0 = os.clock()
	repeat
		task.wait(0.3)
		s3 = snap()
		local here = 0
		for _, r in s3 do
			here += if r.acting and math.sqrt((r.pos.X - o.X) ^ 2 + (r.pos.Z - o.Z) ^ 2) < P.FleeRadius - 4 then 1 else 0
		end
	until here >= 2 or os.clock() - wait0 > 60
	out.waited = os.clock() - wait0
	local from = {} -- a distância na hora do alarme (quem está perto da beirada do raio já passou dela quando a corrida é medida)
	for m, r in s3 do
		from[m] = math.sqrt((r.pos.X - o.X) ^ 2 + (r.pos.Z - o.Z) ^ 2)
	end
	local okS, errS = pcall(B.Siren, pastelaria:FindFirstChild("Alarm"))
	out.siren = { ok = okS, err = if okS then false else tostring(errS) }
	-- o susto: a altura do pulo e a boca aberta, antes de sair do lugar
	local c0 = os.clock()
	out.scare = {}
	while os.clock() - c0 < P.FleeRadius / LOOK.Scare.Speed + LOOK.Scare.Time + 0.15 do
		task.wait()
		for m, r in s3 do
			local d0 = from[m]
			if d0 <= P.FleeRadius and r.acting and m.Parent then
				local who = m:GetAttribute("Person")
				local k = who .. " " .. m:GetAttribute("Outfit") .. " " .. math.floor(d0)
				local row = out.scare[k] or { who = who, jump = 0, mouth = false, eyes = 0 }
				row.jump = math.max(row.jump, soleOf(m))
				local mouth, eye = m:FindFirstChild("Susto"), m:FindFirstChild("Olho")
				local own = m.Wear:FindFirstChild(LOOK.People[m:GetAttribute("Outfit")].Scream or "-")
				row.mouth = row.mouth or (mouth ~= nil and mouth.Transparency == 0) or (own ~= nil and own.Size.Y > 0.5)
				row.eyes = math.max(row.eyes, if eye then eye.Size.Y else 0)
				out.scare[k] = row
			end
		end
	end
	words()
	s3 = snap()
	local c3 = os.clock()
	task.wait(0.6)
	words()
	local s4, c4 = snap(), os.clock()
	out.flee = rows(s3, s4, c4 - c3, function(row, r, s)
		row.from = from[r.model] or 999
		row.d0 = math.sqrt((r.pos.X - o.X) ^ 2 + (r.pos.Z - o.Z) ^ 2)
		row.d1 = math.sqrt((s.pos.X - o.X) ^ 2 + (s.pos.Z - o.Z) ^ 2)
		local lane = lanes[s.lane]
		local ea = math.sqrt((s.pos.X - lane.A[1]) ^ 2 + (s.pos.Z - lane.A[3]) ^ 2)
		local eb = math.sqrt((s.pos.X - lane.B[1]) ^ 2 + (s.pos.Z - lane.B[3]) ^ 2)
		row.atEnd = math.min(ea, eb) < 0.05
	end)
end

-- "menos movimento": nenhum clipe próprio e, no alarme, corre direto (depois de todo mundo parar de correr)
if door then
	local o = door.Position
	task.wait(P.FleeTime)
	fakePlayer:SetAttribute("LessMotion", true)
	task.wait(0.5)
	local s6 = snap()
	out.still = { acting = 0, count = 0, susto = 0 }
	for m, r in s6 do
		out.still.count += 1
		out.still.acting += if r.acting then 1 else 0
		local mouth = m:FindFirstChild("Susto")
		out.still.susto += if mouth and mouth.Transparency == 0 then 1 else 0
	end
	-- um alarme a 14 studs de quem está mais longe das pontas da pista dele
	local best, free = nil, 0
	for _, r in s6 do
		local lane = lanes[r.lane]
		local room = math.min(math.sqrt((r.pos.X - lane.A[1]) ^ 2 + (r.pos.Z - lane.A[3]) ^ 2), math.sqrt((r.pos.X - lane.B[1]) ^ 2 + (r.pos.Z - lane.B[3]) ^ 2))
		if room > free then
			best, free = r, room
		end
	end
	o = best.pos + Vector3.new(0, 0, if best.pos.Z > 0 then 14 else -14)
	camera.CFrame = CFrame.new(o.X, 6, 0)
	task.wait(0.2)
	B.Siren(o)
	task.wait(0.1)
	s6 = snap()
	local c6 = os.clock()
	task.wait(0.35)
	local s7, c7 = snap(), os.clock()
	out.stillFlee = rows(s6, s7, c7 - c6, function(row, r, s)
		row.d0 = math.sqrt((r.pos.X - o.X) ^ 2 + (r.pos.Z - o.Z) ^ 2)
		local lane = lanes[s.lane]
		local ea = math.sqrt((s.pos.X - lane.A[1]) ^ 2 + (s.pos.Z - lane.A[3]) ^ 2)
		local eb = math.sqrt((s.pos.X - lane.B[1]) ^ 2 + (s.pos.Z - lane.B[3]) ^ 2)
		row.atEnd = math.min(ea, eb) < 0.05
	end)
	fakePlayer:SetAttribute("LessMotion", nil)
end

-- 4) gráficos baixos e a câmera na zona 4
fakePlayer:SetAttribute("LowGfx", true)
task.wait(1.2)
out.lowCount = #Workspace.Pedestrians:GetChildren()
camera.CFrame = CFrame.new(middle(4), 6, 0)
task.wait(1.5)
local s5 = snap()
out.zone4 = {}
local near4 = {}
for _, i in WalkPlan.Near(lanes, 4) do
	near4[i] = true
end
for _, r in s5 do
	table.insert(out.zone4, { near = near4[r.lane] == true, cam = r.cam, laneD = r.laneD, zone = r.zone, home = r.home, who = r.model:GetAttribute("Person") })
end
fakePlayer:SetAttribute("LowGfx", false)
task.wait(1.2)
out.highCount = #Workspace.Pedestrians:GetChildren()
-- ligados pelo próprio jogo (LowGfxAuto): quem sobra sai do fim da lista, e só quando ninguém está vendo; e o segundo degrau
do
	local r = { low = P.LowGfx, more = P.LowMore }
	out.auto = r
	local function last()
		local n, who = 0, nil
		B.Each(function(k, _, _, _, model)
			if k > n then
				n, who = k, model
			end
		end)
		return n, who
	end
	local eyeAt = camera.CFrame.Position
	local _, tail = last()
	r.before = last()
	fakePlayer:SetAttribute("LowGfxAuto", true)
	fakePlayer:SetAttribute("LowGfx", true)
	for _ = 1, 15 do -- olhando para o último da lista
		camera.CFrame = CFrame.lookAt(eyeAt, tail:GetPivot().Position)
		task.wait(0.1)
	end
	r.watched, r.tail = last(), tail.Parent ~= nil
	camera.CFrame = CFrame.new(eyeAt) * CFrame.Angles(math.rad(89), 0, 0) -- olhando para o céu
	task.wait(1.5)
	r.away = last()
	fakePlayer:SetAttribute("LowGfxMore", true)
	task.wait(1.5)
	r.moreNow = last()
	for _, name in { "LowGfx", "LowGfxMore", "LowGfxAuto" } do
		fakePlayer:SetAttribute(name, nil)
	end
	task.wait(1.2)
	r.back = last()
end

for _, f in { Workspace:FindFirstChild("Pedestrians"), ReplicatedStorage:FindFirstChild("PedestrianBodies"), store } do
	f:Destroy()
end
logConn:Disconnect()
return HttpService:JSONEncode(out)
""",
    ])


def check(out):
    failures = 0

    def row(ok, text):
        nonlocal failures
        if not ok:
            failures += 1
        print(("OK   " if ok else "FALHA ") + text)

    nb = out["noBodies"]
    row(nb["ok"] and not nb["folder"] and nb["logs"] == 0 and nb["wait"] - 0.5 <= nb["seconds"] <= nb["wait"] + 3,
        f"sem corpos: o Start desiste em {nb['seconds']:.1f} s (BodyWait {nb['wait']}), sem pedestre e sem aviso"
        + (f" ({nb['err']})" if nb["err"] else ""))
    row(out["init"]["ok"] and out["init"]["folder"] and out["start"]["ok"],
        "PedestrianBodies.Init e Pedestrians.Start sem erro, a pasta dos corpos no ReplicatedStorage"
        + "".join(f" ({x['err']})" for x in (out["init"], out["start"]) if x["err"]))
    for name, key in (("a reserva (R15 do Roblox)", "reserve"), ("o boneco do Blender (dublês)", "init")):
        got = out[key]["list"]
        ids = sorted(b["id"] or "" for b in got)
        row(len(got) == len(set(ids)) == 12 and all(b["right"] for b in got), f"{name}: {len(got)} pessoas em {out[key]['seconds']:.1f} s: {', '.join(ids)}")
        row(all(b["bad"] == 0 and b["limbs"] == 15 and b["colors"] == b["wantColors"] == 15 for b in got),
            f"{name}: os 15 membros presos na raiz, com as cores da pessoa, nada colidindo nem com script; peças por corpo: "
            + ", ".join(str(b["parts"]) for b in got))
        row(all(abs(b["sole"]) < 0.06 for b in got) if key == "init" else True,
            f"{name}: a sola a " + ", ".join(f"{b['sole']:.2f}" for b in got) + " do chão")
    got = out["reserve"]["list"]
    row(all(b["wear"] == b["extras"] for b in got), "a reserva veste todas as peças do Extras (" + ", ".join(f"{b['id']} {b['wear']}/{b['extras']}" for b in got) + ")")
    row(out.get("reservePlays", -1) > 0.5, f"o susto mexe a mão da reserva em {out.get('reservePlays', -1):.2f} studs")
    got = out["init"]["list"]
    row(all(b["motors"] == 15 and len(b["loose"]) == 15 and max(b["loose"]) < 0.02 for b in got),
        f"boneco do Blender: 15 juntas e os 15 membros onde a conta diz (pior: {max((max(b['loose']) for b in got if b['loose']), default=9):.4f})")
    row(all(b["kids"]["Olho"] == b["kids"]["Pupila"] != b["eyes"] and b["kids"]["Susto"] != b["scream"] and b["wear"] >= 7 for b in got),
        "boneco do Blender: olhos, boca de susto e as peças só da pessoa (" + ", ".join(f"{b['id']} {b['wear']}" for b in got) + ")")
    walk = out["walk"]
    row(len(walk) == out["perPlayer"], f"Workspace.Pedestrians com {len(walk)} bonecos (PerPlayer {out['perPlayer']})")
    row(all(w["solid"] == 0 and w["anchored"] == 0 and w["rootAnchored"] and w["parts"] >= 15 for w in walk),
        "nenhuma peça dos bonecos colide, entra em consulta ou dispara toque; só a raiz ancorada")
    near = [w for w in walk if w["cam"] < out["range"] - 20]
    row(len(near) >= 4, f"{len(near)} bonecos perto da câmera (a até {out['range']} studs)")
    row(all(w["laneD"] < 0.05 for w in near), "os de perto em cima de uma pista, com o pé no chão dela (pior: "
        f"{max((w['laneD'] for w in near), default=0):.3f})")
    row(all(n["near"] for n in out["near1"] if n["cam"] < out["range"] - 20), "câmera na zona 1: os de perto nas pistas de Near(1)")
    row(all(w["speed"] <= out["speed"] + 0.3 for w in near) and sum(1 for w in near if w["speed"] > 1) >= len(near) // 2,
        "andam a até Speed[2] (" + ", ".join(f"{w['speed']:.1f}" for w in near) + " studs/s)")
    row(all(0.8 < w["head0"] < 4 and abs(w["head1"] - w["head0"]) < 0.5 for w in near),
        "o corpo inteiro anda junto com a raiz (a cabeça fica a " + ", ".join(f"{w['head1']:.2f}" for w in near[:6]) + " studs dela)")
    row(all(w["playing"] >= 1 for w in near), "uma animação tocando no Animator de cada um de perto")
    row(all(w["home"] for w in walk), "cada um numa rua da pessoa dele (" + ", ".join(f"{w['who']} zona {w['zone']}" for w in walk) + ")")
    close = [w for w in walk if w["cam"] < out["nearBy"] - 8]
    row(close and all(w["acting"] for w in close) and not any(w["acting"] for w in walk if w["cam"] > out["nearBy"] + 8),
        f"o clipe próprio toca nos {len(close)} a até {out['nearBy']} studs, e em nenhum mais longe")
    soles = out["soles"]
    row(soles and all(-0.12 < lo and hi < 0.3 for lo, hi in soles.values()),
        "a sola acompanha o chão no passo: " + ", ".join(f"{who} {lo:.2f} a {hi:.2f}" for who, (lo, hi) in soles.items()))
    wave = out["wave"]
    row(bool(wave), f"o tchau: {wave['who']} levantou a mão {wave['up']:.2f} acima da cabeça" if wave else "o tchau: ninguém acenou para o jogador")
    row(out.get("door") and out.get("siren", {}).get("ok"), "Pedestrians.Siren com a peça Alarm da Pastelaria, sem erro")
    flee = [f for f in out.get("flee", []) if f["cam"] < out["range"] - 20]
    inside = [f for f in flee if f["from"] <= out["fleeRadius"]]
    outside = [f for f in flee if out["fleeRadius"] + 2 < f["from"] < 999]
    row(len(inside) >= 2, f"{len(inside)} bonecos a até FleeRadius ({out['fleeRadius']}) da porta da Pastelaria (esperou {out.get('waited', 0):.0f} s)")
    row(all((f["speed"] > out["fleeSpeed"] * 0.7 and f["d1"] > f["d0"]) or f["atEnd"] for f in inside),
        "os de perto correm para longe da porta (" + ", ".join(f"{f['speed']:.1f} studs/s, {f['d0']:.0f}->{f['d1']:.0f}"
                                                         + (" na ponta" if f["atEnd"] else "") for f in inside) + ")")
    scare = list(out["scare"].values()) if isinstance(out.get("scare"), dict) else []
    row(scare and all(s["jump"] > 0.4 and s["mouth"] for s in scare),
        "o susto antes de correr: " + ", ".join(f"{s['who']} pulou {s['jump']:.2f}{' de boca aberta' if s['mouth'] else ' SEM BOCA'}" for s in scare))
    row(all(f["speed"] <= out["speed"] + 0.3 for f in outside), "os mais longe seguem andando (" + ", ".join(f"{f['speed']:.1f}" for f in outside) + ")")
    calm = out.get("still") or {}
    row(calm.get("count") == out["perPlayer"] and calm.get("acting") == 0 and calm.get("susto") == 0, f"menos movimento: nenhum clipe próprio nem cara de susto em {calm.get('count')} bonecos")
    ran = [f for f in out.get("stillFlee", []) if f["d0"] <= out["fleeRadius"] - 4]
    row(ran and all(f["speed"] > out["fleeSpeed"] * 0.7 or f["atEnd"] for f in ran), "menos movimento: no alarme corre direto (" + ", ".join(f"{f['speed']:.1f}" + (" na ponta" if f["atEnd"] else "") for f in ran) + ")")
    row(out["lowCount"] == out["lowGfx"] and out["highCount"] == out["perPlayer"],
        f"gráficos baixos: {out['lowCount']} bonecos (LowGfx {out['lowGfx']}); de volta: {out['highCount']}")
    a = out.get("auto") or {}
    row(a.get("before") == out["perPlayer"] == a.get("watched") and a.get("tail") is True and a.get("away") == a.get("low") and a.get("moreNow") == a.get("more")
        and a.get("back") == out["perPlayer"],
        f"ligados pelo jogo: ninguém some à vista ({a.get('watched')} de {a.get('before')}); sem ninguém olhando ficam {a.get('away')}, no segundo degrau "
        f"{a.get('moreNow')}, e desligado voltam {a.get('back')}")
    z4 = [z for z in out["zone4"] if z["cam"] < out["range"] - 20]
    row(len(z4) >= 1 and all(z["near"] and z["laneD"] < 0.05 for z in z4),
        f"câmera na zona 4: os {len(z4)} de perto nas pistas de Near(4) (zonas {sorted({z['zone'] for z in z4})})")
    row(all(z["home"] for z in out["zone4"]), "e cada um na rua dele: " + ", ".join(f"{z['who']} zona {z['zone']}" for z in out["zone4"]))
    row(out.get("words") == 0, f"nenhum texto nem balão em cima de gente da rua, andando, no susto e na corrida ({out.get('words')})")
    row(not out["logs"], "nenhum erro nem aviso no LogService" + ("" if not out["logs"] else ": " + " | ".join(out["logs"][:3])))
    return failures


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return
    size = len(script.encode("utf-8"))
    if size > game_check.SIZE_LIMIT:
        sys.exit(f"FALHA o script tem {size} bytes, acima de {game_check.SIZE_LIMIT}: o Open Cloud o recusaria")
    state, results, error, _logs = luau_exec.run(script, timeout="180s", wait=240)
    if state != "COMPLETE":
        print(f"FALHA tarefa {state}: {error}")
        sys.exit(1)
    failures = check(json.loads(results[0]))
    print(f"\n{failures} falha(s)")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
