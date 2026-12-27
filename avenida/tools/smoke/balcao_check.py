#!/usr/bin/env python3
"""
Confere os ATENDENTES DOS BALCÕES (PedestrianBodies, CraftedBody, Clerks, CounterRules) num servidor do Roblox de verdade (Open Cloud, Luau Execution): o corpo que o
servidor monta, o lugar de cada um atrás do balcão da loja publicada, o cumprimento, o susto, o esconderijo, a espiada e a volta, e quanto isso custa por quadro.

    python3 avenida/tools/smoke/balcao_check.py            # roda e julga
    python3 avenida/tools/smoke/balcao_check.py --script   # só escreve o script

Os jogadores são tabelas (nenhum DataStore é tocado) e as lojas são as do lugar publicado. Os modelos que ainda não têm número entram como dublês (turmas_check): uma caixa
no lugar de cada peça. Não exercitado: como fica na tela (as fotos são da prévia), o som, e um celular de verdade.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import cenas_check  # noqa: E402
import game_check  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402
import turmas_check  # noqa: E402

CREWS = ("AtendentesBalcao.py", "AtendentesBarraca.py", "Pedreiro.py")
GAME = ("Models", "Registry", "PedestrianBodies", "CraftedBody", "GuardBody")
SCREEN = ("PanelKit", "Skin", "Cutscenes", "Clerks")


def client_sources():
    names, pending = [], [*SCREEN, *turmas_check.CLIENT_FAKES]
    while pending:
        name = pending.pop(0)
        if name not in names and os.path.exists(os.path.join(screens_check.CLIENT, name + ".luau")):
            names.append(name)
            if name not in turmas_check.CLIENT_FAKES:
                pending += re.findall(r'require\(script\.Parent:WaitForChild\("(\w+)"\)\)', screens_check.client_source(name))
    return [(n, (cenas_check if n in turmas_check.CLIENT_FAKES else screens_check).client_source(n)) for n in names]


def build_script():
    turmas_check.CREWS = CREWS
    game = [(n, t) for n, t in game_check.modules(game_check.GAME) if n in GAME]
    client = client_sources()
    texts = [t for _, t in game + client] + [BODY, turmas_check.world()]
    crews = [n for n in ("ClerkClips", "VendorClips", "WorksClips") if os.path.exists(os.path.join(game_check.SHARED, n + ".luau"))]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_used(*texts, *(f'("{n}")' for n in crews))),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list(client),
        turmas_check.PREP.replace("--STAND-INS--", turmas_check.stand_ins()), museum_check.HEAD, turmas_check.world(), BODY, "return HttpService:JSONEncode(out)",
    ])


BODY = r"""
local C, BodyClips = Config.Counter, require(Shared.BodyClips)
C.Far, Config.BodyAnim.Far = 5000, 5000 -- (só no teste: a avenida inteira de uma vez)
local looks = { { Config.ClerkLook, "ClerkBodies", "ClerkClips" }, { Config.VendorLook, "VendorBodies", "VendorClips" }, { Config.WorksLook, "WorksBodies", "WorksClips" } }
local wanted = {}
for _, row in looks do for _, person in if row[1] then row[1].People else {} do table.insert(wanted, person.Kind) end end
r.wanted = wanted
local function round(n) return math.round(n * 100) / 100 end
local function v3(p) return { round(p.X), round(p.Y), round(p.Z) } end

-- o servidor monta os corpos (só os do balcão: o povo e os rivais têm os seus testes)
Config.Pedestrians.Outfits, Config.Rivals.On = 0, false
require(GameFolder.PedestrianBodies).Init()
local t0 = os.clock()
local function ready()
	for _, row in looks do
		if row[1] and #row[1].People > 0 then
			local f = ReplicatedStorage:FindFirstChild(row[2])
			if not (f and f:GetAttribute("Ready")) then return false end
		end
	end
	return true
end
while not ready() and os.clock() - t0 < 40 do task.wait() end
r.bodies = {}
for _, row in looks do
	local f = ReplicatedStorage:FindFirstChild(row[2])
	for _, m in if f then f:GetChildren() else {} do
		local wear, joints = m:FindFirstChild("Wear"), 0
		for _, d in m:GetDescendants() do if d:IsA("Motor6D") or d:IsA("AnimationConstraint") then joints += 1 end end
		table.insert(r.bodies, { m:GetAttribute("Person"), wear and #wear:GetChildren() or 0, joints, m:FindFirstChild("Stand") ~= nil, m:GetAttribute("HipHeight") })
	end
end

-- a tela de uma pessoa; e, em cada loja, um freguês
local guests, all = {}, {}
_G.Tela.Players.GetPlayers = function() return all end
look(CFrame.lookAt(Vector3.new(700, 90, 0), Vector3.new(700, 0, -60)))
local Clerks = require(Client.Clerks)
local cost = { n = 0, sum = 0, worst = 0 }
local realStep = Clerks.Step
Clerks.Step = function(dt)
	local t = os.clock()
	realStep(dt)
	local ms = (os.clock() - t) * 1000
	cost.n += 1 cost.sum += ms cost.worst = math.max(cost.worst, ms)
end
task.spawn(BodyAnim.Start)
Clerks.Start()
local Cook = require(Client.ClipCook)
local t1 = os.clock()
task.wait(0.3)
while Cook.Busy() and os.clock() - t1 < 40 do task.wait() end
r.cooked = round(os.clock() - t1)
during(0.6)
cost.n, cost.sum, cost.worst = 0, 0, 0

local params = OverlapParams.new()
params.FilterType = Enum.RaycastFilterType.Exclude
params.FilterDescendantsInstances = { Workspace.Clerks, stage }
r.places = {}
local function shopOf(kind) return Workspace.Shops:FindFirstChild(kind) or Workspace.SmallShops:FindFirstChild(kind) end
for kind, life in Clerks.Lives do
	local shop = shopOf(kind)
	local counter = shop and shop:FindFirstChild("Counter")
	local row = { at = v3(life.Root.Position), look = v3(life.Root.CFrame.LookVector), shown = life.Shown, doing = life.Kind, stand = life.Stand ~= nil and v3(life.Stand:GetPivot().Position), inside = {} }
	local core = life.Root.CFrame * CFrame.new(0, 0.6, 0)
	for _, p in Workspace:GetPartBoundsInBox(core, Vector3.new(1.2, 2.4, 0.8), params) do
		if p.Transparency < 0.9 then table.insert(row.inside, p.Parent.Name .. "/" .. p.Name) end
	end
	if counter then
		row.top = round(counter.Position.Y + counter.Size.Y / 2)
		local rel = counter.CFrame:PointToObjectSpace(life.Root.Position)
		row.rel = v3(rel)
		row.size = v3(counter.Size)
	end
	local now = bodyNow(life.Model)
	row.head = round(now.Head.Position.Y)
	-- as peças que aparecem num trecho do clipe existem no corpo; e os sons, na lista
	row.missing = {}
	local wear = life.Model:FindFirstChild("Wear")
	for _, prop in life.Person.Props or {} do if not (wear and wear:FindFirstChild(prop.Label)) then table.insert(row.missing, prop.Label) end end
	for _, beat in life.Person.Beats or {} do if beat.Sound and (Config.Sounds[beat.Sound] or "") == "" then table.insert(row.missing, "som " .. beat.Sound) end end
	row.clips = {}
	for _, k in { "Idle", "Greet", "Scare", "Hide", "Peek", "Rise" } do
		local clip = BodyClips.Get(life.Clips.Name(life.Person.Id, k))
		if not clip or clip.Make then table.insert(row.missing, "clipe " .. k) else row.clips[k] = round(clip.Length) end
	end
	r.places[kind] = row
end

-- quadro a quadro: o que cada um faz, e a cabeça mais alta em cada coisa
local seen, high = {}, {}
local watching = RealRun.Heartbeat:Connect(function()
	for kind, life in Clerks.Lives do
		local k = life.Kind or "nada"
		seen[kind] = seen[kind] or {}
		seen[kind][k] = (seen[kind][k] or 0) + 1
		if life.Shown and life.Kind and life.Clock.at > 0.35 then
			local head = bodyNow(life.Model).Head
			high[kind] = high[kind] or {}
			high[kind][k] = math.max(high[kind][k] or -1e3, head.Position.Y)
		end
	end
end)
local function now() local o = {} for kind, life in Clerks.Lives do o[kind] = life.Kind or "nada" end return o end

-- um freguês chega em cada balcão
local id = 100
for kind, life in Clerks.Lives do
	id += 1
	local body = Instance.new("Model")
	local root = Instance.new("Part")
	root.Name, root.Size, root.Anchored, root.CanQuery, root.CanCollide, root.Transparency = "HumanoidRootPart", Vector3.new(2, 2, 1), true, false, false, 1
	root.CFrame = CFrame.new(life.Root.Position + life.Root.CFrame.LookVector * 9)
	root.Parent = body
	Instance.new("Humanoid").Parent = body
	body.PrimaryPart, body.Parent = root, stage
	local p = { UserId = id, Character = body, GetAttribute = function() return nil end, Name = kind }
	guests[kind] = p
	table.insert(all, p)
end
during(0.5)
r.greet = now()
during(3.2)
r.after = now()

-- o assalto pelo caixa, em todas ao mesmo tempo (o pedreiro não tem caixa)
for kind, p in guests do
	local shop = shopOf(kind)
	local register = shop and shop:FindFirstChild("Register")
	if register then register:SetAttribute("HeldBy", p.UserId) end
end
during(0.35)
r.scare = now()
during(1.4)
r.hide = now()
during(7)
r.still = now()
for kind, p in guests do -- acabou, e a pessoa foi embora
	local shop = shopOf(kind)
	local register = shop and shop:FindFirstChild("Register")
	if register then register:SetAttribute("HeldBy", 0) end
	p.Character.PrimaryPart.CFrame = CFrame.new(0, 2000, 0)
end
during(C.Calm + 2.6)
r.calm = now()
watching:Disconnect()
r.seen, r.high = seen, high
r.cost = { frames = cost.n, mean = round(cost.sum / math.max(1, cost.n)), worst = round(cost.worst) }

-- nos gráficos leves, ninguém
attributes:SetAttribute("LowGfx", true)
during(0.3)
r.low = {}
for kind, life in Clerks.Lives do r.low[kind] = life.Shown or life.Model.Parent ~= nil end
attributes:SetAttribute("LowGfx", nil)
"""


def check(result):
    lines, bad = [], [0]
    get = result["r"].get

    def row(ok, text):
        bad[0] += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    wanted = sorted(get("wanted") or [])
    places = get("places") or {}
    shops = [k for k in wanted if k != "Obra"]
    row(len(wanted) > 0 and sorted(places) == wanted, f"um atendente em cada balcão ({len(places)} de {len(wanted)}: {sorted(set(wanted) ^ set(places)) or 'todos'})")
    bodies = get("bodies") or []
    row(len(bodies) == len(wanted) and all(b[1] > 4 and b[2] >= 15 for b in bodies), f"o corpo de cada um, com as juntas e o que é dele ({[[b[0], b[1], b[2]] for b in bodies]})")
    row(all(p["shown"] and p["doing"] == "Idle" for p in places.values()), f"na mania dele ({ {k: p['doing'] for k, p in places.items() if p['doing'] != 'Idle'} or 'todos'})")
    row(not any(p["inside"] for p in places.values()), f"ninguém nasce dentro de um móvel ({ {k: p['inside'][:3] for k, p in places.items() if p['inside']} or 'nenhum'})")
    row(not any(p["missing"] for p in places.values()), f"as peças, os sons e os clipes da ficha existem ({ {k: p['missing'] for k, p in places.items() if p['missing']} or 'todos'})")
    # (quem fica do lado do balcão, no tapete de quem entra, não tem o que passar por cima)
    behind = [k for k in shops if places.get(k, {}).get("top") and abs(places[k]["rel"][0]) < places[k]["size"][0] / 2]
    row(all(places[k]["head"] - places[k]["top"] > 0.8 for k in behind), f"o rosto aparece por cima do balcão ({ {k: round(places[k]['head'] - places[k]['top'], 2) for k in behind} }; na frente dele: {sorted(set(shops) - set(behind)) or 'ninguém'})")
    greet, after = get("greet") or {}, get("after") or {}
    row(greet and all(v == "Greet" for v in greet.values()), f"cumprimenta quem chega ({ {k: v for k, v in greet.items() if v != 'Greet'} or 'todos'})")
    row(after and all(v == "Idle" for v in after.values()), f"e volta para o que fazia ({ {k: v for k, v in after.items() if v != 'Idle'} or 'todos'})")
    scare, hide, still, calm = (get(k) or {} for k in ("scare", "hide", "still", "calm"))
    row(all(scare.get(k) in ("Scare", "Hide") for k in shops), f"assalto: leva um susto ({ {k: scare.get(k) for k in shops} })")
    row(all(hide.get(k) in ("Hide", "Peek") for k in shops), f"se esconde ({ {k: hide.get(k) for k in shops} })")
    row(all(still.get(k) in ("Hide", "Peek") for k in shops), f"e fica escondido enquanto dura ({ {k: still.get(k) for k in shops} })")
    seen, high = get("seen") or {}, get("high") or {}
    row(all((seen.get(k) or {}).get("Peek") for k in shops), f"espia no meio ({ {k: (seen.get(k) or {}).get('Peek', 0) for k in shops} } quadros)")
    row(all(calm.get(k) in ("Idle", "Rise") for k in shops) and all((seen.get(k) or {}).get("Rise") for k in shops), f"acabou: levanta e volta à mania ({ {k: calm.get(k) for k in shops} })")
    # quem fica em cima de um caixote (o Tio Pipo) se esconde atrás do que está em cima do balcão: a cabeça passa um pouco do tampo, mas desce tanto quanto as outras
    low = {k: round((high.get(k) or {}).get("Hide", 99) - places[k]["top"], 2) for k in behind}
    drop = {k: round((high.get(k) or {}).get("Idle", 0) - (high.get(k) or {}).get("Hide", 99), 2) for k in behind}
    row(len(behind) > 0 and all(low[k] < 0.8 and drop[k] > 2.5 for k in behind), f"escondido, a cabeça some atrás do balcão (acima do tampo: {low}; desceu: {drop})")
    if "Obra" in wanted:
        row(hide.get("Obra") in ("Idle", "Greet"), f"o pedreiro não tem nada com isso ({hide.get('Obra')})")
    cost = get("cost") or {}
    row(cost.get("frames", 0) > 100 and cost.get("mean", 9) < 0.6, f"custa pouco: {cost.get('mean')} ms por quadro com todos à vista, no pior {cost.get('worst')} ms; as contas ficam prontas em {get('cooked')} s")
    row(get("low") is not None and not any((get("low") or {}).values()), f"nos gráficos leves, ninguém ({get('low')})")
    errors = [q["text"][:240] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Clerks|PedestrianBodies|BodyAnim|ClipCook|FX)\]", q["text"])]
    row(not errors, f"nenhum erro na Saída {errors[:4] if errors else ''}")
    return lines, bad[0]


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    result = game_check.run_one("dos atendentes", script, "200s")
    if result is None:
        return 1
    if "--dump" in sys.argv:
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=1)
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"\n{sum(1 for x in lines if x.startswith('ok'))} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
