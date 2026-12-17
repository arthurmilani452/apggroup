#!/usr/bin/env python3
"""
Confere os pedestres das calçadas (Task 34) num servidor do Roblox de verdade (Open Cloud, Luau Execution).

    python3 avenida/tools/smoke/pedestrians_check.py            # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/pedestrians_check.py --script   # só imprime o script Luau que seria enviado

O Pedestrians é da tela de cada jogador e a sessão não tem cliente: o script enviado carrega o Pedestrians.luau DE VERDADE em
dois ModuleScripts (duas tentativas independentes), trocando só duas linhas do texto (o jogador local vira uma pasta falsa com o
atributo LowGfx e a câmera vira uma tabela com o CFrame), põe o Shared e o Game do repositório no lugar, e monta no mapa
publicado a pasta Map.Walkways do gerador de agora (world.build_walkways) e, nas lojas que não têm, a porta da frente do gerador
(como o game_check). O laço roda no Heartbeat da sessão. Confere:
  1. sem a pasta ReplicatedStorage.PedestrianBodies, o Start desiste em Config.PedestrianLook.BodyWait s: nenhum pedestre e
     nenhum aviso;
  2. com os corpos do PedestrianBodies.Init de verdade: Workspace.Pedestrians com Config.Pedestrians.PerPlayer bonecos, nenhuma
     peça colidindo, em consulta ou com toque, e só a HumanoidRootPart ancorada;
  3. cada boneco perto da câmera em cima de uma pista das de WalkPlan.Near da zona da câmera (o pé no chão dela, pela
     HipHeight), andando a até Speed[2] studs/s com o corpo inteiro junto da raiz e uma animação tocando no Animator;
  4. o alarme (Pedestrians.Siren com a peça Alarm da Pastelaria): quem está a até FleeRadius da porta da frente corre a
     FleeSpeed para longe dela (ou fica na ponta da pista, encurralado); quem está mais longe segue no passo de antes;
  5. gráficos baixos (LowGfx): Config.Pedestrians.LowGfx bonecos; a câmera na zona 4: os de perto nas pistas de Near(4);
  6. nenhum erro nem aviso no LogService.
A chave da API não aparece aqui: o proxy de rede põe o cabeçalho (veja luau_exec.py). Nunca imprima cabeçalhos.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import luau_exec  # noqa: E402

PEDESTRIANS = os.path.join(game_check.SRC, "StarterPlayer", "StarterPlayerScripts", "Pedestrians.luau")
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
        "local GAME_SOURCES = " + game_check.lua_list(game_check.modules(game_check.GAME)),
        "local PEDESTRIANS_SOURCE = " + game_check.long_string(pedestrians_source()),
        "local WALKWAYS = " + game_check.lua_inst(walkways()),
        "local FRONT_DOORS = {\n" + "".join(f"\t[{json.dumps(sid)}] = {game_check.lua_inst(door)},\n"
                                            for sid, door in game_check.front_doors().items()) + "}",
        """
local HttpService = game:GetService("HttpService")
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
local holder = makeFolder(ReplicatedStorage, "PedestriansCheck", { { "PedestriansA", PEDESTRIANS_SOURCE }, { "PedestriansB", PEDESTRIANS_SOURCE } })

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
local WalkPlan = require(Shared.WalkPlan)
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
local camera = { CFrame = CFrame.new(150, 6, 0) }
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

-- 2) os corpos de verdade
local okInit, errInit = pcall(function()
	require(GameFolder.PedestrianBodies).Init()
end)
local t1 = os.clock()
while not ReplicatedStorage:FindFirstChild("PedestrianBodies") and os.clock() - t1 < 25 do
	task.wait(0.2)
end
out.init = { ok = okInit, err = if okInit then false else tostring(errInit), folder = ReplicatedStorage:FindFirstChild("PedestrianBodies") ~= nil }
local B = require(holder.PedestriansB)
local okB, errB = pcall(B.Start)
out.start = { ok = okB, err = if okB then false else tostring(errB) }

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
		list[m] = r
	end
	return list
end
local function rows(a, b, dt, extra)
	local outRows = {}
	for m, r in a do
		local s = b[m]
		if s then
			local row = { parts = r.parts, solid = r.solid, anchored = r.anchored, rootAnchored = r.rootAnchored, laneD = s.laneD,
				zone = s.zone, cam = s.cam, playing = s.playing, head0 = r.head, head1 = s.head,
				speed = math.sqrt((s.pos.X - r.pos.X) ^ 2 + (s.pos.Z - r.pos.Z) ^ 2) / dt }
			if extra then
				extra(row, r, s)
			end
			table.insert(outRows, row)
		end
	end
	return outRows
end

task.wait(1.5)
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

-- 3) o alarme da Pastelaria: corre da porta da frente
local door = pastelaria and pastelaria:FindFirstChild("FrontDoor") and pastelaria.FrontDoor:FindFirstChild("Center")
out.door = door ~= nil
if door then
	local o = door.Position
	local s3 = snap()
	local okS, errS = pcall(B.Siren, pastelaria:FindFirstChild("Alarm"))
	out.siren = { ok = okS, err = if okS then false else tostring(errS) }
	local c3 = os.clock()
	task.wait(0.6)
	local s4, c4 = snap(), os.clock()
	out.flee = rows(s3, s4, c4 - c3, function(row, r, s)
		row.d0 = math.sqrt((r.pos.X - o.X) ^ 2 + (r.pos.Z - o.Z) ^ 2)
		row.d1 = math.sqrt((s.pos.X - o.X) ^ 2 + (s.pos.Z - o.Z) ^ 2)
		local lane = lanes[s.lane]
		local ea = math.sqrt((s.pos.X - lane.A[1]) ^ 2 + (s.pos.Z - lane.A[3]) ^ 2)
		local eb = math.sqrt((s.pos.X - lane.B[1]) ^ 2 + (s.pos.Z - lane.B[3]) ^ 2)
		row.atEnd = math.min(ea, eb) < 0.05
	end)
end

-- 4) gráficos baixos e a câmera na zona 4
fakePlayer:SetAttribute("LowGfx", true)
task.wait(1.2)
out.lowCount = #Workspace.Pedestrians:GetChildren()
camera.CFrame = CFrame.new(745, 6, 0)
task.wait(1.5)
local s5 = snap()
out.zone4 = {}
local near4 = {}
for _, i in WalkPlan.Near(lanes, 4) do
	near4[i] = true
end
for _, r in s5 do
	table.insert(out.zone4, { near = near4[r.lane] == true, cam = r.cam, laneD = r.laneD, zone = r.zone })
end
fakePlayer:SetAttribute("LowGfx", false)
task.wait(1.2)
out.highCount = #Workspace.Pedestrians:GetChildren()

for _, f in { Workspace:FindFirstChild("Pedestrians"), ReplicatedStorage:FindFirstChild("PedestrianBodies") } do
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
    row(out.get("door") and out.get("siren", {}).get("ok"), "Pedestrians.Siren com a peça Alarm da Pastelaria, sem erro")
    flee = [f for f in out.get("flee", []) if f["cam"] < out["range"] - 20]
    inside = [f for f in flee if f["d0"] <= out["fleeRadius"]]
    outside = [f for f in flee if f["d0"] > out["fleeRadius"] + 2]
    row(len(inside) >= 2, f"{len(inside)} bonecos a até FleeRadius ({out['fleeRadius']}) da porta da Pastelaria")
    row(all((f["speed"] > out["fleeSpeed"] * 0.7 and f["d1"] > f["d0"]) or f["atEnd"] for f in inside),
        "os de perto correm para longe da porta (" + ", ".join(f"{f['speed']:.1f} studs/s, {f['d0']:.0f}->{f['d1']:.0f}"
                                                         + (" na ponta" if f["atEnd"] else "") for f in inside) + ")")
    row(all(f["speed"] <= out["speed"] + 0.3 for f in outside), "os mais longe seguem andando (" + ", ".join(f"{f['speed']:.1f}" for f in outside) + ")")
    row(out["lowCount"] == out["lowGfx"] and out["highCount"] == out["perPlayer"],
        f"gráficos baixos: {out['lowCount']} bonecos (LowGfx {out['lowGfx']}); de volta: {out['highCount']}")
    z4 = [z for z in out["zone4"] if z["cam"] < out["range"] - 20]
    row(len(z4) >= 1 and all(z["near"] and z["laneD"] < 0.05 for z in z4),
        f"câmera na zona 4: os {len(z4)} de perto nas pistas de Near(4) (zonas {sorted({z['zone'] for z in z4})})")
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
