#!/usr/bin/env python3
"""
Confere os ATENDENTES DOS BALCÕES (PedestrianBodies, CraftedBody, Clerks, CounterRules) num servidor do Roblox de verdade (Open Cloud, Luau Execution): o corpo que o
servidor monta, o lugar de cada um atrás do balcão da loja publicada, o cumprimento, o susto, o esconderijo, a espiada e a volta, e quanto isso custa por quadro.

    python3 avenida/tools/smoke/balcao_check.py            # roda e julga
    python3 avenida/tools/smoke/balcao_check.py --noel     # o Ladrão Noel da praça: entra no lugar da estátua dele, acena e dá o presente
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
import smallshops_check  # noqa: E402
import screens_check  # noqa: E402
import turmas_check  # noqa: E402

CREWS = ("AtendentesBalcao.py", "AtendentesNovos.py", "AtendentesNovosB.py", "AtendentesNovosC.py", "AtendentesBarraca.py", "Pedreiro.py")
NOEL_CREW = ("LadraoNoel.py",)
GAME = ("Models", "Registry", "PedestrianBodies", "CraftedBody", "BeastBody", "PoliceBody", "GuardBody")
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


def build_script(noel=False):
    turmas_check.CREWS = NOEL_CREW if noel else CREWS
    body = NOEL if noel else BODY
    game = [(n, t) for n, t in game_check.modules(game_check.GAME) if n in GAME]
    client = client_sources()
    texts = [t for _, t in game + client] + [body, turmas_check.world()]
    crews = [n for n in ("ClerkClips", "VendorClips", "WorksClips", "NoelClips") if os.path.exists(os.path.join(game_check.SHARED, n + ".luau"))]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_used(*texts, *(f'("{n}")' for n in crews))),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list(client),
        turmas_check.PREP.replace("--STAND-INS--", turmas_check.stand_ins()),
        # as lojinhas são as do gerador de agora: as que ainda não foram para o ar também têm balcão
        "local TREE = " + game_check.lua_inst(smallshops_check.small_tree()),
        museum_check.HEAD.replace('Workspace:FindFirstChild("BigHeists") }', 'Workspace:FindFirstChild("SmallShops") }'),
        museum_check.build_node_source(), "buildNode(TREE, Workspace)", turmas_check.world(), body, "return HttpService:JSONEncode(out)",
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
		table.insert(r.bodies, { m:GetAttribute("Person"), wear and #wear:GetChildren() or 0, joints, m:FindFirstChild("Stand") ~= nil, m:GetAttribute("HipHeight"), m:GetAttribute("Whole") == #m:GetDescendants() })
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

# O Ladrão Noel da praça: a estátua é a do mapa (aqui, um dublê com a âncora no lugar que o Game/Natal dá), e o vivo só entra no lugar dela com as contas prontas
NOEL = r"""
local C, BodyClips = Config.Counter, require(Shared.BodyClips)
local function round(n) return math.round(n * 100) / 100 end
local person = Config.NoelLook.People[1]
r.id, r.kind = person.Id, person.Kind

local at = Config.Natal.GiverAt
local floor = CFrame.new(at[1], at[2], at[3]) * CFrame.Angles(0, math.rad(Config.Natal.GiverTurn), 0)
local map = Workspace:FindFirstChild("Map")
r.published = map ~= nil and map:FindFirstChild("Natal") ~= nil
if not map then map = Instance.new("Folder") map.Name, map.Parent = "Map", Workspace end
local natal = Instance.new("Folder")
natal.Name = "Natal"
local statue = Instance.new("Model")
statue.Name = "LadraoNoel"
statue:SetAttribute("Model3D", "LadraoNoel")
local function bit(name, offset, size, alpha)
	local p = Instance.new("Part")
	p.Name, p.Size, p.Anchored, p.CanCollide, p.CanQuery, p.Transparency, p.CastShadow = name, size, true, false, false, alpha, alpha == 0
	p.CFrame = floor * CFrame.new(offset)
	p.Parent = statue
	return p
end
bit("Anchor", Vector3.zero, Vector3.one, 1)
local coat = bit("Casaco", Vector3.new(0, 2.4, 0), Vector3.new(2, 4.8, 2), 0)
local gift = bit("Presente", Vector3.new(0, 2.5, -1.4), Vector3.one, 0)
statue.Parent = natal
natal.Parent = map
local function veiled() return { coat.LocalTransparencyModifier, gift.LocalTransparencyModifier, coat.CastShadow } end

-- o servidor monta o corpo dele, porque é Natal
Config.Pedestrians.Outfits, Config.Rivals.On = 0, false
r.season = require(Shared.NatalRules).Active(Config.Natal, os.time())
require(GameFolder.PedestrianBodies).Init()
local t0 = os.clock()
local function box() return ReplicatedStorage:FindFirstChild("NoelBodies") end
while not (box() and box():GetAttribute("Ready")) and os.clock() - t0 < 40 do task.wait() end
r.bodies = {}
for _, m in if box() then box():GetChildren() else {} do
	local wear, joints = m:FindFirstChild("Wear"), 0
	for _, d in m:GetDescendants() do if d:IsA("Motor6D") or d:IsA("AnimationConstraint") then joints += 1 end end
	table.insert(r.bodies, { m:GetAttribute("Person"), wear and #wear:GetChildren() or 0, joints, m:GetAttribute("Whole") == #m:GetDescendants() })
end

-- a tela de quem nasce na praça: a 20 studs dele, olhando para ele
local all = {}
_G.Tela.Players.GetPlayers = function() return all end
local near, far = floor * CFrame.new(0, 6, -20), floor * CFrame.new(0, 8, -(C.Far + 30))
look(CFrame.lookAt(near.Position, floor.Position + Vector3.new(0, 3, 0)))
local Clerks = require(Client.Clerks)
local Cook = require(Client.ClipCook)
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

-- enquanto as contas não ficam prontas, é a estátua; e nunca os dois nem nenhum
local both, none, waited = 0, 0, 0
local function life() return Clerks.Lives[person.Kind] end
local watching = RealRun.Heartbeat:Connect(function()
	local l = life()
	if not l then return end
	local alive, stone = l.Model.Parent ~= nil and l.Shown, coat.LocalTransparencyModifier < 1
	if alive and stone then both += 1 elseif not alive and not stone then none += 1 end
	if not alive then waited += 1 end
end)
local t1 = os.clock()
while not (life() and life().Shown) and os.clock() - t1 < 40 do task.wait() end
r.came = round(os.clock() - t1)
while Cook.Busy() and os.clock() - t1 < 40 do task.wait() end
local l = life()
assert(l, "o Noel não entrou na tela")
r.shown, r.veil, r.doing = l.Shown, veiled(), l.Kind
r.place = round((l.Root.Position * Vector3.new(1, 0, 1) - floor.Position * Vector3.new(1, 0, 1)).Magnitude)
r.front = round(l.Root.CFrame.LookVector:Dot(floor.LookVector))
r.missing = {}
local wear = l.Model:FindFirstChild("Wear")
for _, prop in person.Props do if not (wear and wear:FindFirstChild(prop.Label)) then table.insert(r.missing, prop.Label) end end
for _, beat in person.Beats do if beat.Sound and Config.Sounds[beat.Sound] == nil then table.insert(r.missing, "som " .. beat.Sound) end end
for _, k in { "Idle", "Greet", "Give" } do
	local clip = BodyClips.Get(l.Clips.Name(person.Id, k))
	if not clip or clip.Make then table.insert(r.missing, "clipe " .. k) end
end
-- as peças que chegam depois na estátua (o modelo no lugar dos blocos) também somem
local late = bit("Gorro", Vector3.new(0, 5, 0), Vector3.one, 0)
during(0.2)
r.late = late.LocalTransparencyModifier

-- uma volta da mania: a barba no lugar ou caída, nunca as duas nem nenhuma; e a sola no chão
local function on(label)
	for _, p in wear:GetChildren() do if p.Name == label and p:IsA("BasePart") and p.Transparency < 0.5 then return true end end
	return false
end
local beard = { up = 0, down = 0, both = 0, none = 0 }
local low, high = math.huge, -math.huge
local function sole()
	local y = math.huge
	for _, name in { "LeftFoot", "RightFoot" } do
		local foot = l.Model:FindFirstChild(name)
		if foot then
			local cf, half = bodyNow(l.Model)[name], foot.Size / 2
			for _, x in { -1, 1 } do for _, z in { -1, 1 } do y = math.min(y, (cf * Vector3.new(x * half.X, -half.Y, z * half.Z)).Y) end end
		end
	end
	return y - floor.Position.Y
end
cost.n, cost.sum, cost.worst = 0, 0, 0
local t2 = os.clock()
while os.clock() - t2 < 8.5 do
	during(0.05)
	if l.Kind == "Idle" then
		local up, down = on("HeadBarba"), on("HeadBarbaCaida")
		local k = if up and down then "both" elseif up then "up" elseif down then "down" else "none"
		beard[k] += 1
		local y = sole()
		low, high = math.min(low, y), math.max(high, y)
	end
end
r.beard, r.sole = beard, { round(low), round(high) }
r.cost = { frames = cost.n, mean = round(cost.sum / math.max(1, cost.n)), worst = round(cost.worst) }

-- alguém chega: ele acena
local body = Instance.new("Model")
local root = Instance.new("Part")
root.Name, root.Size, root.Anchored, root.CanQuery, root.CanCollide, root.Transparency = "HumanoidRootPart", Vector3.new(2, 2, 1), true, false, false, 1
root.CFrame = floor * CFrame.new(0, 3, -9)
root.Parent = body
Instance.new("Humanoid").Parent = body
body.PrimaryPart, body.Parent = root, stage
all[1] = { UserId = 7001, Character = body, GetAttribute = function() return nil end, Name = "Freguesa" }
during(0.5)
r.greet = l.Kind
during(3.4)
r.after = l.Kind

-- o presente do dia: ele tira do saco e a mão chega na pessoa no segundo que a tela espera (Natal.Hand)
r.hand = Clerks.Act(person.Kind, "Give")
local trail, t3 = {}, os.clock()
while l.Kind == "Give" and os.clock() - t3 < 6 do
	table.insert(trail, { round(l.Clock.at), on("HandRPresente") })
	task.wait()
end
r.trail, r.gave = trail, l.Kind
r.none = Clerks.Act("Ninguem", "Give") == nil

-- longe: a estátua volta, inteira e com a sombra; de perto outra vez, o vivo
all[1] = nil
look(CFrame.lookAt(far.Position, floor.Position))
during(0.3)
r.far = { l.Shown, l.Model.Parent ~= nil, veiled(), Clerks.Act(person.Kind, "Give") == nil }
look(CFrame.lookAt(near.Position, floor.Position))
during(0.3)
r.back = { l.Shown, veiled() }
-- "menos movimento": parado na primeira pose, com a barba no lugar
attributes:SetAttribute("LessMotion", true)
during(4)
r.still = { l.Shown, on("HeadBarba"), on("HeadBarbaCaida"), on("HandRPresente") }
attributes:SetAttribute("LessMotion", nil)
-- gráficos leves: só a estátua
attributes:SetAttribute("LowGfx", true)
during(0.3)
r.low = { l.Shown, veiled() }
attributes:SetAttribute("LowGfx", nil)
watching:Disconnect()
r.both, r.nobody, r.waited = both, none, waited
"""


def check_noel(result):
    lines, bad = [], [0]
    get = result["r"].get

    def row(ok, text):
        bad[0] += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    row(get("season") is True, "hoje é Natal no jogo: o servidor monta o Noel")
    bodies = get("bodies") or []
    row(len(bodies) == 1 and bodies[0][1] > 6 and bodies[0][2] >= 15 and bodies[0][3] is True, f"um corpo só, com as juntas e o que é dele, e a contagem das peças certa ({bodies})")
    row(get("shown") is True and get("came", 99) < 12, f"entra no lugar da estátua assim que as contas ficam prontas ({get('came')} s; antes, {get('waited')} quadros de estátua)")
    row(get("both") == 0 and get("nobody") == 0, f"nunca os dois, nunca nenhum ({get('both')}, {get('nobody')} quadros)")
    veil = get("veil") or []
    row(veil[:2] == [1, 1] and veil[2:] == [False] and get("late") == 1, f"a estátua some inteira, com a sombra, e a peça que chega depois também ({veil}, {get('late')})")
    row(get("place", 9) < 0.05 and get("front", 0) > 0.99, f"no pé da estátua, de frente para o mesmo lado ({get('place')} studs, {get('front')})")
    row(not get("missing"), f"as peças, os sons e os clipes da ficha existem ({get('missing') or 'todos'})")
    beard = get("beard") or {}
    row(beard.get("up", 0) > 50 and beard.get("down", 0) > 15 and beard.get("both") == 0 and beard.get("none") == 0, f"a barba no lugar ou caída, uma de cada vez ({beard})")
    sole = get("sole") or [-9, 9]
    row(-0.2 < sole[0] and sole[1] < 0.75, f"a sola no chão durante a mania ({sole})")
    row(get("greet") == "Greet" and get("after") == "Idle", f"acena para quem chega e volta à mania ({get('greet')}, {get('after')})")
    hand, trail = get("hand") or 0, get("trail") or []
    held = [t for t, on in trail if on]
    bare = [t for t, on in trail if not on]
    row(0.9 < hand < 1.3 and get("gave") == "Idle" and get("none") is True, f"dá o presente: a mão chega em {hand} s, e depois ele volta à mania ({get('gave')})")
    row(any(0.7 < t < hand - 0.05 for t in held) and any(hand + 0.05 < t < hand + 0.4 for t in bare) and not any(hand + 0.05 < t < hand + 0.3 for t in held),
        f"o presente sai do saco, chega na mão e some dela na hora do cartão (na mão: {held[:1]} a {[t for t in held if t < hand][-1:]}; de volta: {[t for t in held if t > hand][:1]})")
    far, back = get("far") or [], get("back") or []
    row(far[:2] == [False, False] and far[2] == [0, 0, True] and far[3] is True, f"de longe volta a estátua, com a sombra ({far})")
    row(back[:1] == [True] and back[1][:2] == [1, 1], f"de perto, ele outra vez ({back})")
    row(get("still") == [True, True, False, True], f"com menos movimento, a primeira pose, de barba e presente ({get('still')})")
    low = get("low") or []
    row(low[:1] == [False] and low[1] == [0, 0, True], f"nos gráficos leves, só a estátua ({low})")
    cost = get("cost") or {}
    row(cost.get("frames", 0) > 60 and cost.get("mean", 9) < 0.3, f"custa pouco: {cost.get('mean')} ms por quadro, no pior {cost.get('worst')} ms")
    errors = [q["text"][:240] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Clerks|PedestrianBodies|BodyAnim|ClipCook|FX)\]", q["text"])]
    row(not errors, f"nenhum erro na Saída {errors[:4] if errors else ''}")
    return lines, bad[0]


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
    row(len(bodies) == len(wanted) and all(b[1] > 4 and b[2] >= 15 and b[5] is True for b in bodies), f"o corpo de cada um, com as juntas e o que é dele, e a contagem das peças certa ({[[b[0], b[1], b[2]] for b in bodies]})")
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
    noel = "--noel" in sys.argv
    script = build_script(noel)
    if "--script" in sys.argv:
        print(script)
        return 0
    result = game_check.run_one("do Ladrão Noel" if noel else "dos atendentes", script, "200s")
    if result is None:
        return 1
    if "--dump" in sys.argv:
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=1)
    lines, bad = (check_noel if noel else check)(result)
    print("\n".join(lines))
    print(f"\n{sum(1 for x in lines if x.startswith('ok'))} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
