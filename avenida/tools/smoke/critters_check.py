#!/usr/bin/env python3
"""
Confere os bichinhos (Task 35) num servidor do Roblox de verdade (Open Cloud, Luau Execution).

    python3 avenida/tools/smoke/critters_check.py            # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/critters_check.py --script   # só imprime o script Luau que seria enviado

O Critters é da tela de cada jogador e a sessão não tem cliente: o script enviado carrega o Critters.luau DE VERDADE num
ModuleScript, trocando só três linhas do texto (o jogador local vira uma pasta falsa com o atributo LowGfx, a câmera vira uma
tabela com o CFrame e a lista de jogadores vira uma lista falsa, com um "jogador" que é só uma HumanoidRootPart), põe o Shared e
o Game do repositório no lugar e monta no mapa publicado as pastas Map.Walkways e Map.Critters do gerador de agora. Os pedestres
são de mentira (um Each com 12 pedestres parados nas pistas da zona 1, que o check mexe). O laço roda no Heartbeat da sessão.
Confere:
  1. sem ReplicatedStorage.Models3D: os bichinhos de blocos aparecem (pombos na praça, com a câmera lá), nenhuma peça colide,
     entra em consulta ou dispara toque, todas ancoradas;
  2. os 4 modelos chegam depois (InsertService:LoadAsset pelos IDs do Config.Models e o Models.Prepare de verdade): em
     Config.Critters.Retry s os blocos viram os modelos (MeshParts), sem a peça Pivot;
  3. cada bando bica dentro do lugar dele, no chão; um jogador a 7 studs de um pombo: esse bando sobe (os outros ficam), batendo
     as asas (a AsaD gira em relação ao corpo); o jogador sai: o bando pousa de novo no lugar dele;
  4. a câmera na Praia: os caranguejos aparecem dentro da areia e andam de lado;
  5. 1 em cada 4 pedestres (as vagas 4, 8 e 12) com o bicho certo (Cachorro, Gato, Cachorro) no lugar do CritterRules.PetSpot,
     ao lado do dono (o pé do bicho a Config.Critters.Pets.Side de lado e no máximo 0,8 na frente); o dono anda e o bicho vai
     junto; o dono some e o bicho também;
  6. gráficos baixos (LowGfx): metade dos pombos; de volta, todos;
  7. o Natal (o atributo Natal do Workspace e um GorroNatal de mentira, que chegam com os bichos já na tela): cada um dos quatro
     põe o gorro no lugar do NatalScreenRules.Hats, com o giro do corpo, e ele anda junto (a posição em relação ao corpo não muda);
     com gráficos baixos, ou quando o evento acaba, sai;
  8. nenhum erro nem aviso no LogService.
A chave da API não aparece aqui: o proxy de rede põe o cabeçalho (veja luau_exec.py). Nunca imprima cabeçalhos.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import luau_exec  # noqa: E402

CRITTERS = os.path.join(game_check.SRC, "StarterPlayer", "StarterPlayerScripts", "Critters.luau")
SWAP = [
    ("local player = Players.LocalPlayer", "local player = Players.LocalPlayer or _G.CrittersTestPlayer"),
    ("local camera = Workspace.CurrentCamera", "local camera = _G.CrittersTestCamera or Workspace.CurrentCamera"),
    ("for _, p in Players:GetPlayers() do", "for _, p in _G.CrittersTestPlayers or Players:GetPlayers() do"),
]


def critters_source():
    src = game_check.read(CRITTERS)
    for old, new in SWAP:
        if src.count(old) != 1:
            raise SystemExit(f"Critters.luau: '{old}' não achado uma vez só (atualize o critters_check.py)")
        src = src.replace(old, new)
    return src


def map_folders():
    """As pastas Map.Walkways e Map.Critters do gerador de agora (Inst)."""
    sys.path.insert(0, os.path.join(game_check.AVENIDA, "builder"))
    import common
    import world

    state, boxes, anchors = common.RNG.getstate(), list(common.BOXES), list(common.ANCHORS)
    try:
        common.reset()
        m = world.build_world({})[0]
        return m.find("Walkways"), m.find("Critters")
    finally:  # devolve o sorteio e os registros do gerador como estavam
        common.RNG.setstate(state)
        common.BOXES[:] = boxes
        common.ANCHORS[:] = anchors


def centers():
    """A tabela Luau CENTERS: para o cachorro e o gato, a MeshPart do pelo (Pelo_<cor>) e o centro dela no frame do bicho (o
    models.json, part_centers): o pé do bicho é o CFrame dessa peça menos esse centro."""
    with open(os.path.join(game_check.AVENIDA, "art", "blender", "out", "models.json"), encoding="utf-8") as f:
        rows = {r["name"]: r for r in json.load(f)}
    out = []
    for n in ("Cachorro", "Gato"):
        part = next(p for p in rows[n]["part_centers"] if p.startswith("Pelo_"))
        c = rows[n]["part_centers"][part]
        out.append(f'{n} = {{ part = "{part}", c = {{ {", ".join(repr(v) for v in c)} }} }}')
    return "{ " + ", ".join(out) + " }"


def build_script():
    walkways, critters = map_folders()
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(game_check.modules(game_check.GAME)),
        "local CRITTERS_SOURCE = " + game_check.long_string(critters_source()),
        "local WALKWAYS = " + game_check.lua_inst(walkways),
        "local CRITTER_SPOTS = " + game_check.lua_inst(critters),
        "local CENTERS = " + centers(),
        """
local HttpService = game:GetService("HttpService")
local InsertService = game:GetService("InsertService")
local LogService = game:GetService("LogService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")
local Workspace = game:GetService("Workspace")
local out = { logs = {} }

local logConn = LogService.MessageOut:Connect(function(message, kind)
	if kind == Enum.MessageType.MessageError or kind == Enum.MessageType.MessageWarning then
		table.insert(out.logs, string.sub(message, 1, 300))
	end
end)

-- servidor reaproveitado: tira o que a rodada anterior pôs
for _, old in {
	ReplicatedStorage:FindFirstChild("Shared"), ReplicatedStorage:FindFirstChild("Models3D"),
	ReplicatedStorage:FindFirstChild("CrittersCheck"), ServerScriptService:FindFirstChild("Game"),
	Workspace:FindFirstChild("Critters"), Workspace:FindFirstChild("CrittersCheckPlayer"),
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
local holder = makeFolder(ReplicatedStorage, "CrittersCheck", { { "Critters", CRITTERS_SOURCE } })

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
for _, name in { "Walkways", "Critters" } do
	local old = map:FindFirstChild(name)
	if old then
		old:Destroy()
	end
end
buildNode(WALKWAYS, map)
buildNode(CRITTER_SPOTS, map)

local Config = require(Shared.Config)
local CR = require(Shared.CritterRules)
local WalkPlan = require(Shared.WalkPlan)
local C = Config.Critters
local P, K, PET = C.Pigeons, C.Crabs, C.Pets
out.perFlock, out.perArea, out.retry, out.petSide, out.range = P.PerFlock, K.PerArea, C.Retry, PET.Side, C.Range

local function areasOf(name)
	local list = {}
	for _, p in map.Critters:GetChildren() do
		if p.Name == name then
			local cf = p.CFrame
			table.insert(list, { Pos = { cf.X, cf.Y, cf.Z }, Size = { p.Size.X, p.Size.Y, p.Size.Z },
				Yaw = math.atan2(-cf.LookVector.X, -cf.LookVector.Z) })
		end
	end
	return CR.Areas(list)
end
local flocks, sands = areasOf("Pombos"), areasOf("Areia")
out.flocks, out.sands = #flocks, #sands
out.near = 0 -- os bandos que a câmera da praça alcança; o do Centro Financeiro só aparece para quem chega lá
for _, a in flocks do
	out.near += if math.sqrt(a.X ^ 2 + a.Z ^ 2) <= C.Range then 1 else 0
end

-- os pedestres de mentira: 12 parados nas pistas da zona 1 (o check mexe neles)
local parts = {}
for _, p in map.Walkways:GetChildren() do
	local cf = p.CFrame
	table.insert(parts, { Pos = { cf.X, cf.Y, cf.Z }, Size = { p.Size.X, p.Size.Y, p.Size.Z },
		Yaw = math.atan2(-cf.LookVector.X, -cf.LookVector.Z), Zone = p:GetAttribute("Zone"),
		PetSide = p:GetAttribute("PetSide"), PetBlocks = p:GetAttribute("PetBlocks") })
end
local lanes = WalkPlan.Lanes(parts)
local zone1 = {}
for i, lane in lanes do
	if lane.Zone == 1 then
		table.insert(zone1, i)
	end
end
local walkers = {}
for id = 1, 12 do
	walkers[id] = { Lane = zone1[(id - 1) % #zone1 + 1], T = 0.2 + 0.05 * id, Dir = if id % 2 == 0 then 1 else -1, Speed = 5,
		Wait = 0, FleeLeft = 0, Outfit = 1 }
end
local count = 12
local fakePeds = {
	Each = function(fn)
		for id = 1, count do
			local w = walkers[id]
			fn(id, w, lanes[w.Lane], true)
		end
	end,
}

-- o jogador local, a câmera e a lista de jogadores de mentira
local fakePlayer = Instance.new("Folder")
fakePlayer.Name = "JogadorFalso"
local camera = { CFrame = CFrame.new(0, 8, 0) }
local character = Instance.new("Model")
character.Name = "CrittersCheckPlayer"
local root = Instance.new("Part")
root.Name = "HumanoidRootPart"
root.Anchored = true
root.CanCollide = false
root.Size = Vector3.new(2, 2, 1)
root.CFrame = CFrame.new(0, -500, 0)
root.Parent = character
character.Parent = Workspace
_G.CrittersTestPlayer = fakePlayer
_G.CrittersTestCamera = camera
_G.CrittersTestPlayers = { { Character = character } }

-- o que está na tela: cada bicho (o nome do Model), a caixa, as peças e as que colidem
local function snap()
	local list = {}
	local folder = Workspace:FindFirstChild("Critters")
	for _, m in if folder then folder:GetChildren() else {} do
		local r = { model = m, kind = m.Name, parts = 0, solid = 0, loose = 0, mesh = 0, pivot = m:FindFirstChild("Pivot", true) ~= nil }
		for _, d in m:GetDescendants() do
			if d:IsA("BasePart") then
				r.parts += 1
				if d.CanCollide or d.CanQuery or d.CanTouch then
					r.solid += 1
				end
				if not d.Anchored then
					r.loose += 1
				end
				if d:IsA("MeshPart") then
					r.mesh += 1
				end
				if string.sub(d.Name, 1, 5) == "AsaD_" then
					r.wing = d.CFrame
				elseif string.sub(d.Name, 1, 6) == "Corpo_" or string.sub(d.Name, 1, 6) == "Casco_" then
					r.body = d.CFrame
				end
			end
		end
		local box, size = m:GetBoundingBox()
		r.x, r.z, r.bottom = box.X, box.Z, box.Y - size.Y / 2
		-- o pé do bicho (a Pivot do desenho): o CFrame da peça do pelo menos o centro dela no desenho (o models.json)
		local ref = CENTERS[m.Name]
		local fur = ref and m:FindFirstChild(ref.part)
		r.foot = if fur then fur.CFrame:PointToWorldSpace(Vector3.new(-ref.c[1], -ref.c[2], -ref.c[3])) else box.Position
		list[m] = r
	end
	return list
end
local function summary(list, kind)
	local s = { n = 0, solid = 0, loose = 0, mesh = 0, pivot = 0 }
	for _, r in list do
		if r.kind == kind then
			s.n += 1
			s.solid += r.solid
			s.loose += r.loose
			s.mesh += if r.mesh > 0 then 1 else 0
			s.pivot += if r.pivot then 1 else 0
		end
	end
	return s
end
-- o lugar mais perto do bicho (a distância do meio do bicho até o retângulo, no chão) e a altura do pé acima do chão dele
local function where(r, areas)
	local best, bd = nil, math.huge
	for i, a in areas do
		local dx, dz = r.x - a.X, r.z - a.Z
		local c, s = math.cos(a.Yaw), math.sin(a.Yaw)
		local u, v = dx * c - dz * s, dx * s + dz * c
		local d = math.sqrt(math.max(math.abs(u) - a.HalfX, 0) ^ 2 + math.max(math.abs(v) - a.HalfZ, 0) ^ 2)
		if d < bd then
			best, bd = i, d
		end
	end
	return best, bd, if best then r.bottom - areas[best].Y else 0
end

-- 1) sem Models3D: os de blocos
local Critters = require(holder.Critters)
local okStart, errStart = pcall(Critters.Start, fakePeds)
out.start = { ok = okStart, err = if okStart then false else tostring(errStart) }
task.wait(1.0)
local s1 = snap()
out.blocks = { pombo = summary(s1, "Pombo"), pet = summary(s1, "Cachorro"), gato = summary(s1, "Gato") }

-- 2) os modelos chegam
local models = Instance.new("Folder")
models.Name = "Models3D"
local Models = require(GameFolder.Models)
out.loaded = {}
for _, name in { "Pombo", "Caranguejo", "Cachorro", "Gato" } do
	local ok, result = pcall(InsertService.LoadAsset, InsertService, Config.Models[name])
	if ok then
		local inner = result
		local kids = result:GetChildren()
		if #kids == 1 and kids[1]:IsA("Model") then
			inner = kids[1]
			inner.Parent = nil
		end
		inner.Name = name
		Models.Prepare(inner)
		inner.Parent = models
		out.loaded[name] = true
	else
		out.loaded[name] = tostring(result)
	end
end
models.Parent = ReplicatedStorage
task.wait(C.Retry + 0.8)
local s2 = snap()
out.real = { pombo = summary(s2, "Pombo"), cachorro = summary(s2, "Cachorro"), gato = summary(s2, "Gato") }

-- 3) os pombos: no chão do lugar; o jogador chega a 7 studs de um pombo do 1º bando
local function pigeons(list)
	local rows = {}
	for _, r in list do
		if r.kind == "Pombo" then
			local i, d, h = where(r, flocks)
			local wing = 0
			if r.wing and r.body then
				wing = math.acos(math.clamp(r.wing.UpVector:Dot(r.body.UpVector), -1, 1))
			end
			table.insert(rows, { flock = i, d = d, h = h, wing = wing, x = r.x, z = r.z })
		end
	end
	return rows
end
out.ground = pigeons(s2)
local target = nil
for _, row in out.ground do
	if row.flock == 1 and (target == nil or row.x > target.x) then
		target = row
	end
end
if target then
	local a = flocks[1]
	local dx, dz = target.x - a.X, target.z - a.Z
	local d = math.max(math.sqrt(dx * dx + dz * dz), 1e-3)
	root.CFrame = CFrame.new(target.x + dx / d * 7, a.Y + 3, target.z + dz / d * 7)
end
task.wait(0.5)
local wings = {}
for _ = 1, 6 do
	task.wait(0.1)
	for _, row in pigeons(snap()) do
		if row.flock == 1 then
			table.insert(wings, row.wing)
		end
	end
end
out.wings = wings
task.wait(P.TakeOff)
out.scared = pigeons(snap())
root.CFrame = CFrame.new(0, -500, 0)
task.wait(P.ReturnAfter + P.Landing + 1.5)
out.landed = pigeons(snap())

-- 3b) os bandos de longe: a câmera chega perto e eles aparecem, no chão do lugar deles
out.far = {}
for i, a in flocks do
	if math.sqrt(a.X ^ 2 + a.Z ^ 2) > C.Range then
		camera.CFrame = CFrame.new(a.X, 8, a.Z + 30)
		task.wait(1.0)
		local far = { n = 0, bad = 0 }
		for _, row in pigeons(snap()) do
			if row.flock == i then
				far.n += 1
				far.bad += if row.d < 1 and math.abs(row.h) < 0.3 then 0 else 1
			end
		end
		table.insert(out.far, far)
	end
end

-- 4) a câmera na Praia: os caranguejos
local sum = { x = 0, z = 0 }
for _, a in sands do
	sum.x += a.X / #sands
	sum.z += 0
end
camera.CFrame = CFrame.new(sum.x, 8, 0)
task.wait(1.0)
local function crabs(list)
	local rows = {}
	for m, r in list do
		if r.kind == "Caranguejo" then
			local i, d, h = where(r, sands)
			rows[m] = { area = i, d = d, h = h, body = r.body, solid = r.solid }
		end
	end
	return rows
end
local c1 = crabs(snap())
task.wait(0.15)
local c2 = crabs(snap())
out.crabs = {}
for m, r in c1 do
	local s = c2[m]
	if s and r.body and s.body then
		local move = s.body.Position - r.body.Position
		local flat = Vector3.new(move.X, 0, move.Z)
		local same = r.body.LookVector:Dot(s.body.LookVector) > 0.9999
		table.insert(out.crabs, { d = s.d, h = s.h, solid = s.solid, moved = flat.Magnitude,
			ahead = if same and flat.Magnitude > 1e-3 then math.abs(flat.Unit:Dot(s.body.LookVector)) else -1 })
	end
end

-- 5) os bichos dos pedestres, com a câmera no meio da zona 1
local middle = CFrame.new(Config.Map.AvenueStartX + Config.Map.ZoneLength / 2, 8, 0)
camera.CFrame = middle
task.wait(1.0)
local function pets(list)
	local rows = {}
	for _, r in list do
		if r.kind == "Cachorro" or r.kind == "Gato" then
			table.insert(rows, r)
		end
	end
	return rows
end
local function petRows()
	local rows = {}
	for _, r in pets(snap()) do
		local best, bd, beside = nil, math.huge, false
		for id = 1, count do
			local x, _, z, _, mode = CR.PetSpot(walkers[id], lanes[walkers[id].Lane], PET)
			local d = math.sqrt((r.x - x) ^ 2 + (r.z - z) ^ 2)
			if d < bd then
				best, bd, beside = id, d, mode == "beside"
			end
		end
		-- de lado e na frente do dono: o meio do modelo em relação ao pé do dono, no frame de quem anda
		local w = walkers[best]
		local lane = lanes[w.Lane]
		local x0, _, z0 = WalkPlan.At(w, lane)
		local len = math.sqrt((lane.B[1] - lane.A[1]) ^ 2 + (lane.B[3] - lane.A[3]) ^ 2)
		local fx, fz = (lane.B[1] - lane.A[1]) / len * w.Dir, (lane.B[3] - lane.A[3]) / len * w.Dir
		local px, pz = r.foot.X - x0, r.foot.Z - z0
		table.insert(rows, { kind = r.kind, id = best, d = bd, solid = r.solid, beside = beside,
			lateral = math.abs(-px * fz + pz * fx), ahead = px * fx + pz * fz })
	end
	return rows
end
out.pets = petRows()
do -- o dono da vaga 4 anda 4 studs na pista dele
	local lane = lanes[walkers[4].Lane]
	local len = math.sqrt((lane.B[1] - lane.A[1]) ^ 2 + (lane.B[3] - lane.A[3]) ^ 2)
	walkers[4].T = math.clamp(walkers[4].T + 4 / len, 0, 1)
end
task.wait(1.0)
out.follow = petRows()
count = 7
task.wait(0.5)
out.after = petRows()

-- 6) gráficos baixos
camera.CFrame = CFrame.new(0, 8, 0)
task.wait(0.5)
local function shown(kind)
	local n = 0
	for _, r in snap() do
		if r.kind == kind then
			n += 1
		end
	end
	return n
end
out.allPigeons = shown("Pombo")
fakePlayer:SetAttribute("LowGfx", true)
task.wait(0.5)
out.lowPigeons = shown("Pombo")
fakePlayer:SetAttribute("LowGfx", false)
task.wait(0.5)
out.backPigeons = shown("Pombo")
do -- ligados pelo próprio jogo (LowGfxAuto): quem sobra só sai quando ninguém está vendo
	local r = {}
	out.auto = r
	camera.CFrame = CFrame.lookAt(Vector3.new(0, 45, 1), Vector3.zero)
	task.wait(0.5)
	local eye, seen = camera.CFrame, {}
	r.gone, r.goneFar = 0, {}
	local rest = {}
	for m, item in snap() do -- os que dá para ver: no quadro e a menos de Range (o bando de mais longe está parado: sai na hora)
		local d = Vector3.new(item.x, item.bottom, item.z) - eye.Position -- (pela caixa: o BulkMoveTo não leva o pivô do Model junto)
		if item.kind == "Pombo" then
			local sight = d.Magnitude < C.Range and d.Unit:Dot(eye.LookVector) > math.cos(math.rad(55))
			table.insert(if sight then seen else rest, m)
			rest[m] = d.Magnitude
		end
	end
	r.before, r.inView = shown("Pombo"), #seen
	fakePlayer:SetAttribute("LowGfxAuto", true)
	fakePlayer:SetAttribute("LowGfx", true)
	task.wait(1)
	for _, m in seen do
		r.gone += if m.Parent == nil then 1 else 0
	end
	for _, m in rest do
		if typeof(m) == "Instance" and m.Parent == nil then
			table.insert(r.goneFar, math.floor(rest[m]))
		end
	end
	camera.CFrame = CFrame.new(0, 8, 0) * CFrame.Angles(math.rad(89), 0, 0) -- olhando para o céu
	task.wait(0.5)
	r.away = shown("Pombo")
	fakePlayer:SetAttribute("LowGfx", false)
	task.wait(0.5)
	r.back = shown("Pombo")
	fakePlayer:SetAttribute("LowGfxAuto", nil)
	camera.CFrame = CFrame.new(0, 8, 0)
end

-- 7) o Natal: o gorro (de mentira: a barra e a copa) chega com os bichos já na tela
local Hats = require(Shared.NatalScreenRules).Hats
count = 12
local cap = Instance.new("Model")
cap.Name = "GorroNatal"
for name, spec in { Pivot = { 0, 0.1 }, Pele_F4F9FF = { 0, 0.2 }, Gorro_E8303E = { 0.35, 0.5 } } do
	local p = Instance.new("Part")
	p.Name, p.Size, p.Anchored, p.CFrame, p.Parent = name, Vector3.new(1, spec[2], 1), true, CFrame.new(20, 3 + spec[1], 7), cap
end
local BODY = { Pombo = "Corpo_", Caranguejo = "Casco_", Cachorro = "Pelo_", Gato = "Pelo_" }
local function find(model, prefix)
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") and string.sub(d.Name, 1, #prefix) == prefix then
			return d
		end
	end
	return nil
end
-- { quantos bichos do tipo, quantos com as duas peças do gorro, o pior erro de lugar (studs) e de giro, largura da barra, colidem }
local function hats(kind)
	local source = models[kind]
	local part = find(source, BODY[kind])
	local offset = source:FindFirstChild("Pivot", true).CFrame:ToObjectSpace(part.CFrame)
	local spot = Hats[kind]
	local want = offset:Inverse() * CFrame.new(spot.At[1], spot.At[2], spot.At[3]) * CFrame.Angles(math.rad(spot.Tilt), 0, 0)
	local row = { n = 0, on = 0, off = 0, turn = 0, wide = 0, solid = 0, pivots = 0 }
	for m, item in snap() do
		if item.kind == kind then
			row.n += 1
			row.solid += item.solid + item.loose
			row.pivots += if item.pivot then 1 else 0
			local bar, top, body = find(m, "Pele_F4F9FF"), find(m, "Gorro_E8303E"), m:FindFirstChild(part.Name, true)
			if bar and top and body then
				local seat = body.CFrame:ToObjectSpace(bar.CFrame)
				row.on += 1
				row.off = math.max(row.off, (seat.Position - want.Position).Magnitude)
				row.turn = math.max(row.turn, 1 - seat.UpVector:Dot(want.UpVector), 1 - seat.LookVector:Dot(want.LookVector))
				row.wide = bar.Size.X
			end
		end
	end
	return row
end
local views = { Pombo = CFrame.new(0, 8, 0), Caranguejo = CFrame.new(sum.x, 8, 0), Cachorro = middle, Gato = middle }
local function round(names)
	local rows = {}
	for _, kind in names do
		camera.CFrame = views[kind]
		task.wait(C.Retry + 0.8)
		rows[kind] = hats(kind)
		rows[kind].scale = Hats[kind].Scale
	end
	return rows
end
Workspace:SetAttribute("Natal", true)
out.hatsWaiting = round({ "Pombo" })
cap.Parent = models
out.hats = round({ "Pombo", "Caranguejo", "Cachorro", "Gato" })
fakePlayer:SetAttribute("LowGfx", true)
out.hatsLow = round({ "Pombo" })
fakePlayer:SetAttribute("LowGfx", false)
out.hatsBack = round({ "Pombo" })
Workspace:SetAttribute("Natal", nil)
out.hatsOver = round({ "Pombo", "Gato" })

for _, f in { Workspace:FindFirstChild("Critters"), character, models } do
	if f then
		f:Destroy()
	end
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

    row(out["start"]["ok"], "Critters.Start sem erro" + (f" ({out['start']['err']})" if out["start"]["err"] else ""))
    row(out["flocks"] >= 3 and out["sands"] >= 2, f"{out['flocks']} bandos e {out['sands']} trechos de areia no Map.Critters")
    b, birds = out["blocks"], out["near"] * out["perFlock"]
    row(out["near"] >= 3 and b["pombo"]["n"] == birds and b["pombo"]["mesh"] == 0,
        f"sem Models3D: {b['pombo']['n']} pombos de blocos (PerFlock {out['perFlock']} x {out['near']} bandos perto da praça)")
    row(all(s["solid"] == 0 and s["loose"] == 0 for s in b.values()), "os de blocos: nada colide, entra em consulta ou toca; tudo ancorado")
    row(all(v is True for v in out["loaded"].values()), "os 4 modelos carregam pelo Config.Models: " + json.dumps(out["loaded"]))
    r = out["real"]
    row(r["pombo"]["n"] == birds and r["pombo"]["mesh"] == r["pombo"]["n"] and r["pombo"]["pivot"] == 0,
        f"em Retry ({out['retry']} s) os blocos viram o modelo: {r['pombo']['mesh']} de {r['pombo']['n']} pombos com MeshParts, sem Pivot")
    row(r["cachorro"]["mesh"] == r["cachorro"]["n"] >= 1 and r["gato"]["mesh"] == r["gato"]["n"] >= 1,
        f"os bichos dos pedestres também ({r['cachorro']['n']} cachorros, {r['gato']['n']} gatos)")
    row(all(s["solid"] == 0 and s["loose"] == 0 for s in r.values()), "os modelos: nada colide, entra em consulta ou toca; tudo ancorado")
    g = out["ground"]
    row(len(g) == birds and all(p["d"] < 1.0 and abs(p["h"]) < 0.3 for p in g),
        f"no chão, cada pombo no lugar do bando dele (pior: {max((p['d'] for p in g), default=0):.2f} fora, "
        f"{max((abs(p['h']) for p in g), default=0):.2f} de altura)")
    up = [p for p in out["scared"] if p["flock"] == 1 or p["h"] > 3]
    rest = [p for p in out["scared"] if p not in up]
    row(sum(1 for p in out["scared"] if p["h"] > 8) >= out["perFlock"] and all(abs(p["h"]) < 0.3 for p in rest),
        f"o jogador a 7 studs: o bando sobe ({sum(1 for p in out['scared'] if p['h'] > 8)} pombos a mais de 8 studs), os outros ficam")
    row(max(out["wings"], default=0) > 0.3, f"batem as asas (a AsaD gira até {max(out['wings'], default=0):.2f} rad do corpo)")
    land = out["landed"]
    row(all(p["d"] < 1.0 and abs(p["h"]) < 0.3 for p in land) and len(land) == len(g),
        "o jogador sai: o bando pousa de novo no lugar dele")
    row(len(out["far"]) == out["flocks"] - out["near"] and all(f["n"] == out["perFlock"] and f["bad"] == 0 for f in out["far"]),
        f"os bandos de longe aparecem quando a câmera chega, no chão do lugar deles ({[f['n'] for f in out['far']]})")
    cr = out["crabs"]
    row(len(cr) == out["sands"] * out["perArea"], f"na Praia: {len(cr)} caranguejos (PerArea {out['perArea']} x {out['sands']})")
    row(all(c["d"] < 0.6 and abs(c["h"]) < 0.3 and c["solid"] == 0 for c in cr),
        f"dentro da areia, no chão (pior: {max((c['d'] for c in cr), default=0):.2f} fora)")
    side = [c for c in cr if c["ahead"] >= 0]
    row(len(side) >= 2 and all(c["ahead"] < 0.05 for c in side),
        f"andam de lado ({len(side)} andando, " + ", ".join(f"{c['ahead']:.3f}" for c in side) + " para a frente)")
    pets = sorted(out["pets"], key=lambda p: p["id"] or 0)
    row([(p["id"], p["kind"]) for p in pets] == [(4, "Cachorro"), (8, "Gato"), (12, "Cachorro")],
        "1 em cada 4 pedestres com o bicho certo: " + ", ".join(f"{p['id']} {p['kind']}" for p in pets))
    row(all(p["d"] < 0.6 and p["solid"] == 0 for p in pets), "cada bicho no lugar do PetSpot (" + ", ".join(f"{p['d']:.2f}" for p in pets) + ")")
    side = [p for p in pets if p["beside"]]
    row(len(side) >= 2 and all(p["lateral"] >= out["petSide"] - 0.1 and -0.1 <= p["ahead"] <= 0.8 for p in side),
        "ao lado do dono (" + ", ".join(f"{p['lateral']:.2f} de lado, {p['ahead']:.2f} na frente" for p in side)
        + f"; Side {out['petSide']}, no máximo 0,8 na frente)")
    follow = [p for p in out["follow"] if p["id"] == 4]
    row(len(follow) == 1 and follow[0]["d"] < 0.6, "o dono anda 4 studs e o bicho vai junto")
    row(sorted(p["id"] for p in out["after"]) == [4], "o dono some (só 7 pedestres): o bicho dele some junto")
    row(out["lowPigeons"] == out["allPigeons"] // 2 and out["backPigeons"] == out["allPigeons"],
        f"gráficos baixos: {out['lowPigeons']} de {out['allPigeons']} pombos; de volta: {out['backPigeons']}")
    a = out.get("auto") or {}
    gone = a.get("goneFar") or []
    row(a.get("inView", 0) >= 6 and a.get("gone") == 0 and all(d > out["range"] for d in gone) and a.get("before") == a.get("back") == out["allPigeons"]
        and a.get("away") == out["lowPigeons"],
        f"ligados pelo jogo: dos {a.get('inView')} pombos à vista somem {a.get('gone')} (na hora, só os de longe: {gone} studs); sem ninguém olhando ficam "
        f"{a.get('away')} de {a.get('before')}; de volta: {a.get('back')}")
    hats = out["hats"]
    row(out["hatsWaiting"]["Pombo"]["on"] == 0, "o evento ligado e o GorroNatal ainda não chegou: sem gorro, e nada quebra")
    row(all(h["n"] >= 1 and h["on"] == h["n"] and h["pivots"] == 0 and h["solid"] == 0 for h in hats.values()) and len(hats) == 4,
        "o gorro chega: " + ", ".join(f"{k} {h['on']} de {h['n']}" for k, h in sorted(hats.items())) + "; nada colide, tudo ancorado, sem Pivot")
    row(all(h["off"] < 0.01 and h["turn"] < 1e-3 and abs(h["wide"] - h["scale"]) < 0.01 for h in hats.values()),
        "na cabeça, com o giro e o tamanho dela, e andando junto (pior: " + ", ".join(f"{k} {h['off']:.4f}" for k, h in sorted(hats.items())) + " studs)")
    row(out["hatsLow"]["Pombo"]["on"] == 0 and out["hatsLow"]["Pombo"]["n"] > 0 and out["hatsBack"]["Pombo"]["on"] == out["hatsBack"]["Pombo"]["n"] == birds
        and all(h["on"] == 0 and h["n"] > 0 for h in out["hatsOver"].values()),
        f"gráficos baixos: sem gorro; de volta: {out['hatsBack']['Pombo']['on']}; o evento acaba: sem gorro")
    row(not out["logs"], "nenhum erro nem aviso no LogService" + ("" if not out["logs"] else ": " + " | ".join(out["logs"][:3])))
    return failures


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return
    state, results, error, _logs = luau_exec.run(script, timeout="180s", wait=240)
    if state != "COMPLETE":
        print(f"FALHA tarefa {state}: {error}")
        sys.exit(1)
    failures = check(json.loads(results[0]))
    print(f"\n{failures} falha(s)")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
