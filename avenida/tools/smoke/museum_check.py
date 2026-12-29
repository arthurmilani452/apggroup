#!/usr/bin/env python3
"""
Confere o golpe do Museu do Sol num servidor do Roblox de verdade (Open Cloud, Luau Execution).

    python3 avenida/tools/smoke/museum_check.py            # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/museum_check.py --script   # só imprime o script Luau que seria enviado

O molde do police_check: os módulos de verdade de avenida/src no lugar dos do lugar publicado, o prédio montado pelo gerador de agora
(builder/museum.py) e jogadores falsos (tabela com UserId e um corpo R15 ancorado). O golpe corre inteiro pelo código do jogo:
Museum.Begin e Museum.Answer (o que o prompt e o remote chamam), Shops (alarme, espera, Robbed), Carry (malote, entrega e pagamento) e a
Police (que loja está com alarme). Não exercitado aqui: o toque num botão de verdade e a tela de um jogador.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402

WANTED = ("Models", "Swaps", "Carry", "ShopStock", "Shops", "Museum", "Chase", "Police")
ALWAYS = ("Registry", "Remotes", "Data", "RateLimit")


def game_sources():
    texts = dict(game_check.modules(game_check.GAME))
    seen, pending = set(), list(WANTED) + list(ALWAYS)
    while pending:
        name = pending.pop()
        if name not in seen:
            seen.add(name)
            pending.extend(game_check.game_requires(texts[name]))
    return [(n, t) for n, t in sorted(texts.items()) if n in seen]


def blender_centers():
    """{peça: centro} do prédio, como o Blender exportou (sem espelhar nem girar, o jogo tem de cair igual)."""
    with open(os.path.join(game_check.AVENIDA, "art", "blender", "out", "models.json"), encoding="utf-8") as f:
        return next(m for m in json.load(f) if m["name"] == "MuseuPredio")["part_centers"]


def build_node_source():
    """O buildNode do game_check (a árvore do gerador vira Instances), do texto dele, para os dois montarem igual."""
    text = game_check.read(os.path.join(HERE, "game_check.py"))
    code = text[text.index("local function enumItem(current, value)"):text.index("out.doorsBuilt = {{}}")]
    return code.replace("{{", "{").replace("}}", "}")


def build_script():
    order = [s for s in game_check.systems() if s in WANTED]
    if set(order) != set(WANTED):
        raise SystemExit("o Main.server.luau não liga todos os sistemas do museu")
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(game_sources()),
        "local SYSTEMS = { " + ", ".join(json.dumps(s) for s in order) + " }",
        "local TREE = " + game_check.lua_inst(game_check.museum_tree()),
        HEAD, build_node_source(), BODY,
    ])


HEAD = r"""
local HttpService = game:GetService("HttpService")
local LogService = game:GetService("LogService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")
local Workspace = game:GetService("Workspace")

local out = { inits = {}, logs = {}, r = {} }
local r = out.r
LogService.MessageOut:Connect(function(message, kind)
	if kind == Enum.MessageType.MessageError or kind == Enum.MessageType.MessageWarning then
		table.insert(out.logs, { kind = kind.Name, text = string.sub(message, 1, 300) })
	end
end)
for _, inst in { ReplicatedStorage:FindFirstChild("Remotes"), ReplicatedStorage:FindFirstChild("Models3D"), Workspace:FindFirstChild("Police"),
	Workspace:FindFirstChild("Drops"), Workspace:FindFirstChild("BigHeists") } do
	inst:Destroy()
end
for _, old in { ReplicatedStorage:FindFirstChild("Shared"), ServerScriptService:FindFirstChild("Game") } do
	old:Destroy()
end
local function makeFolder(parent, name, list)
	local folder = Instance.new("Folder")
	folder.Name = name
	for _, item in list do
		local m = Instance.new("ModuleScript")
		m.Name, m.Source, m.Parent = item[1], item[2], folder
	end
	folder.Parent = parent
	return folder
end
local Shared = makeFolder(ReplicatedStorage, "Shared", SHARED_SOURCES)
local GameFolder = makeFolder(ServerScriptService, "Game", GAME_SOURCES)
"""

BODY = r"""
buildNode(TREE, Workspace)
local Config = require(Shared.Config)
local H = Config.BigHeists.MuseuSol
-- só os modelos deste golpe (o models_check confere todos)
local only = { MuseuPredio = true, MuseuReliquia = true, Malote = true }
for name in table.clone(Config.Models) do
	if not only[name] then Config.Models[name] = nil end
end
local Registry = require(GameFolder.Registry)
Registry.Remotes = require(GameFolder.Remotes)
Registry.Data = require(GameFolder.Data)
Registry.RateLimit = require(GameFolder.RateLimit)
for _, name in SYSTEMS do
	local ok, err = pcall(function()
		Registry[name] = require(GameFolder[name])
		Registry[name].Init()
	end)
	table.insert(out.inits, { name = name, ok = ok, err = if ok then false else tostring(err) })
end
local Museum, Carry, Shops = Registry.Museum, Registry.Carry, Registry.Shops
local R = require(Shared.MuseumRules)
local model = Workspace.BigHeists.MuseuSol
local pedestal = model.Register
local prompt = pedestal:FindFirstChild("Prompt")
r.prompt = prompt ~= nil and prompt:IsA("ProximityPrompt") and prompt:GetAttribute("ActionKey") == "PROMPT_MUSEUM"
	and prompt:GetAttribute("ObjectKey") == "SHOP_MuseuSol" and prompt:GetAttribute("For") == "All"
	and prompt.HoldDuration == H.Hold and prompt.MaxActivationDistance == H.PromptDistance
r.remote = ReplicatedStorage.Remotes:FindFirstChild("HeistKey") ~= nil and ReplicatedStorage.Remotes.HeistKey:IsA("RemoteEvent")

-- os modelos do Blender no lugar dos blocos
local function modelInfo(anchor)
	local clone = anchor:FindFirstChild("Model3D")
	if not clone then return nil end
	local box, size = clone:GetBoundingBox()
	return { x = box.X, y = box.Y, z = box.Z, sx = size.X, sy = size.Y, sz = size.Z, group = clone:FindFirstChild("Sol") ~= nil }
end
r.relic = modelInfo(model.Relic)
r.pieces = {} -- o centro de cada peça, para comparar com o do Blender (models.json)
do
	local clone = model.Shell:FindFirstChild("Model3D")
	for _, d in if clone then clone:GetDescendants() else {} do
		if d:IsA("BasePart") then r.pieces[d.Name] = { d.Position.X, d.Position.Y, d.Position.Z } end
	end
end
-- o caminho: raios da calçada até o pedestal batem primeiro no pedestal, em toda a largura de quem passa
r.way = true
local params = RaycastParams.new()
params.FilterType = Enum.RaycastFilterType.Include
params.FilterDescendantsInstances = { model }
for _, dx in { -3, 0, 3 } do
	for _, y in { 1, 3, 5 } do
		local from = Vector3.new(pedestal.Position.X + dx, y, -20)
		local goal = Vector3.new(pedestal.Position.X + math.clamp(dx, -1.5, 1.5), y, pedestal.Position.Z + 1.7)
		local hit = Workspace:Raycast(from, (goal - from) * 1.05, params)
		if hit and hit.Instance ~= pedestal then r.way = false r.wayHit = hit.Instance:GetFullName() end
	end
end

-- daqui em diante, gravadores no lugar dos remotes, do save e da carteira
local events, notes, wallet, sirens = {}, {}, 0, 0
local noop = { Connect = function() return { Disconnect = function() end } end }
Registry.Remotes = {
	Event = { FireClient = function(_, who, kind, data) table.insert(events, { who = who, kind = kind, data = data }) end },
	Effect = { FireClient = function() end, FireAllClients = function(_, name) if name == "Siren" then sirens += 1 end end },
	NotifyPlayer = function(_, key) table.insert(notes, key) end, NotifyAll = function() end,
}
Registry.Data = { Get = function(p) return p.profile end }
Registry.Economy = { AddWallet = function(_, n) wallet += n end, AddVault = function(_, n) return n end, Push = function(p) p.pushes += 1 end }
Registry.Plots = { Of = function(p) return p.plot end, IsInside = function() return true end, Rebuild = function() end }
Registry.Analytics, Registry.Tutorial, Registry.Zipline = nil, nil, nil

local nextId = -24300000
local function fake(offset)
	nextId -= 1
	local rig = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	rig.Name, rig.Parent = "MuseumCheck", Workspace
	rig.HumanoidRootPart.Anchored = true
	rig:PivotTo(CFrame.new(pedestal.Position + (offset or Vector3.new(0, 0, 5))))
	-- save antigo: sem a tabela ShopsRobbed
	local data = { Treadmill = { Tier = 1, Level = 80, Bar = 0 }, Stats = { Robberies = 0, Delivered = 0 }, Weapons = {}, Blueprints = {}, Decoders = {}, Pistons = {}, Parts = 0 }
	return { Name = "MuseumCheck", UserId = nextId, Parent = Players, Character = rig, CharacterRemoving = noop, pushes = 0,
		profile = { Data = data }, GetAttribute = function() return nil end, SetAttribute = function() end }
end
local function last(kind)
	for i = #events, 1, -1 do
		if events[i].kind == kind then return events[i].data end
	end
	return nil
end
local function calmAlarm() -- a espera do alarme anterior não pode esconder o seguinte
	sirens = 0
end
local function wrongOf(key) return key % R.SYMBOLS + 1 end

local ok, err = pcall(function()
	-- 1) o golpe inteiro
	local a = fake()
	Museum.Begin(a)
	local first = last("MuseumStep")
	r.begin = Museum.Player() == a and pedestal:GetAttribute("HeldBy") == a.UserId and first ~= nil and first.step == 1 and first.total == 4
		and first.left > 15 and first.left <= 16 and first.keys == nil
	local other = fake()
	Museum.Begin(other)
	r.oneAtATime = Museum.Player() == a
	Museum.Answer(other, 1, first.key) -- quem não está no desafio
	r.otherIgnored = last("MuseumStep").step == 1 and Museum.Player() == a
	for _, junk in { { "1", 2 }, { {}, {} }, { 1, 9 }, { 1, 0 / 0 }, { nil, nil } } do
		Museum.Answer(a, junk[1], junk[2])
	end
	r.junkIgnored = Museum.Player() == a and last("MuseumStep").step == 1
	task.wait(1.1) -- o limite de respostas por segundo enche de novo
	local lessons = {}
	Registry.Tutorial = { OnEvent = function(who, name, info) table.insert(lessons, { who == a, name, info.shop }) end }
	for i = 1, 4 do
		local s = last("MuseumStep")
		Museum.Answer(a, s.step, s.key)
		if i == 1 then
			Museum.Answer(a, s.step, s.key) -- toque duplo
			r.doubleTap = Museum.Player() == a and last("MuseumStep").step == 2
		end
	end
	Registry.Tutorial = nil
	r.lesson = #lessons == 1 and lessons[1][1] and lessons[1][2] == "RegisterDone" and lessons[1][3] == "MuseuSol"
	local m = Carry.Get(a)
	r.won = Museum.Player() == nil and pedestal:GetAttribute("HeldBy") == 0 and m ~= nil and m.Amount == 1100 and m.Kind == "shop" and m.ShopId == "MuseuSol"
	r.wonEnd = last("MuseumEnd") and last("MuseumEnd").reason
	r.robbed = last("Robbed")
	r.noAlarm = sirens == 0 and not Shops.AlarmOn("MuseuSol")
	local bag = a.Character:FindFirstChild("MaloteBack")
	r.bag = bag ~= nil and bag:FindFirstChildWhichIsA("BasePart", true) ~= nil and bag:FindFirstChild("Sol_FFC23A_Metal", true) ~= nil
	r.bagSize = if bag then bag:GetExtentsSize().Magnitude else 0
	r.cooldown = Shops.Cooldowns(a).MuseuSol and Shops.Cooldowns(a).MuseuSol - os.time()
	Museum.Answer(a, 4, 1) -- depois do fim
	Museum.Begin(a)
	r.closed = Museum.Player() == nil
	-- a entrega: paga uma vez só
	r.before = wallet
	a.plot = {}
	task.wait(Config.Carry.CheckEvery * 6 + 0.5)
	r.paid = wallet
	r.delivered = last("Delivered")
	r.stats = a.profile.Data.Stats
	r.parts = a.profile.Data.Parts
	r.empty = Carry.Get(a) == nil

	-- 2) errar
	calmAlarm()
	local b = fake()
	Museum.Begin(b)
	Museum.Answer(b, 1, wrongOf(last("MuseumStep").key))
	r.wrong = { over = Museum.Player() == nil, reason = last("MuseumEnd").reason, sirens = sirens, on = Shops.AlarmOn("MuseuSol"), light = model.Alarm.Light.Enabled,
		bag = Carry.Get(b) ~= nil, wait = Shops.ClosedFor(b, "MuseuSol"), note = notes[#notes] }
	Museum.Begin(b)
	r.retryBlocked = Museum.Player() == nil
	-- a polícia enxerga o alarme do museu e escolhe um reforço
	local t0 = os.clock()
	Registry.Police.Source = function() return { b } end -- alguém na zona: ela acorda
	repeat
		task.wait(0.2)
		for _, o in if Workspace:FindFirstChild("Police") then Workspace.Police:GetChildren() else {} do
			local hum = o:FindFirstChildOfClass("Humanoid")
			if hum and (hum.WalkToPoint - (model.FrontDoor.Center.Position + Vector3.new(0, 0, 4))).Magnitude < 12 then r.police = true end
		end
	until r.police or os.clock() - t0 > 12

	-- 3) afastar-se
	calmAlarm()
	local c = fake()
	Museum.Begin(c)
	c.Character:PivotTo(CFrame.new(pedestal.Position + Vector3.new(0, 0, H.Leave + 3)))
	task.wait(0.6)
	r.away = { over = Museum.Player() == nil, reason = last("MuseumEnd").reason, sirens = sirens, bag = Carry.Get(c) ~= nil }

	-- 4) nocaute e saída: sem alarme, pedestal livre
	calmAlarm()
	local d = fake()
	Museum.Begin(d)
	d.Character:SetAttribute("Knocked", true)
	task.wait(0.6)
	r.knocked = { over = Museum.Player() == nil, reason = last("MuseumEnd").reason, sirens = sirens, held = pedestal:GetAttribute("HeldBy") }
	local e = fake()
	Museum.Begin(e)
	r.leftBegan = Museum.Player() == e
	Museum.OnPlayerRemoving(e)
	r.left = { over = Museum.Player() == nil, sirens = sirens, held = pedestal:GetAttribute("HeldBy") }

	-- 5) começar de longe e com malote
	local f = fake(Vector3.new(0, 0, 40))
	Museum.Begin(f)
	r.farBlocked = Museum.Player() == nil
	local g = fake()
	Carry.Give(g, { Kind = "shop", Amount = 60, ShopId = "Pastelaria" })
	Museum.Begin(g)
	r.carryBlocked = Museum.Player() == nil

	-- 6) pegou outro malote no meio: não paga, não gasta a espera
	local h = fake()
	Museum.Begin(h)
	Carry.Give(h, { Kind = "shop", Amount = 60, ShopId = "Pastelaria" })
	for _ = 1, 4 do
		local s = last("MuseumStep")
		Museum.Answer(h, s.step, s.key)
	end
	r.double = { over = Museum.Player() == nil, reason = last("MuseumEnd").reason, amount = Carry.Get(h) and Carry.Get(h).Amount, wait = Shops.ClosedFor(h, "MuseuSol"), sirens = sirens }

	-- 7) o tempo acaba (16 s de verdade, encurtados pelo relógio do golpe seguinte)
	calmAlarm()
	H.Seconds = 1
	local i = fake()
	Museum.Begin(i)
	task.wait(1.6)
	r.late = { over = Museum.Player() == nil, reason = last("MuseumEnd").reason, sirens = sirens, bag = Carry.Get(i) ~= nil }
end)
r.err = if ok then false else tostring(err)
return HttpService:JSONEncode(out)
"""


def check(result):
    lines, bad = [], 0

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    r = result["r"]
    broken = [f"{i['name']}: {i['err']}" for i in result["inits"] if not i["ok"]]
    row(not broken, f"os {len(result['inits'])} sistemas ligam {broken or ''}")
    row(not r.get("err"), f"a cena inteira correu {r.get('err') or ''}")
    row(r.get("prompt") is True and r.get("remote") is True, f"o pedestal tem o prompt e existe o remote HeistKey ({r.get('prompt')}, {r.get('remote')})")
    m = r.get("relic") or {}
    want = {k: v for k, v in blender_centers().items() if k != "Pivot"}
    got = r.get("pieces") or {}
    game_check.museum_tree()  # põe a pasta do gerador no caminho
    import museum

    origin = (museum.X, 0, museum.Z)  # onde o gerador põe o prédio
    off = max((abs(got.get(k, [1e9] * 3)[i] - (v[i] + origin[i])) for k, v in want.items() for i in range(3)), default=1e9)
    row(set(got) == set(want) and off < 0.1, f"o prédio 3D está em pé, com a frente para a rua: as {len(want)} peças caem onde o Blender as fez (maior desvio {round(off, 3)})")
    row(m.get("group") is True and 7 < m.get("y", 0) < 10 and m.get("sx", 9) < 5, f"a máscara 3D está em cima do pedestal e gira inteira ({m})")
    row(r.get("way") is True, f"o caminho da calçada ao pedestal está livre {r.get('wayHit') or ''}")
    row(r.get("begin") is True, "segurar no pedestal começa: um símbolo por vez, 16 s, e a tela não recebe os próximos")
    row(r.get("oneAtATime") is True and r.get("otherIgnored") is True, "um jogador por vez, e a resposta de quem está fora não conta")
    row(r.get("junkIgnored") is True, "pedido inválido não derruba o golpe")
    row(r.get("doubleTap") is True, "toque duplo no símbolo certo não é erro")
    robbed = r.get("robbed") or {}
    row(r.get("lesson") is True, "vencer avisa o tutorial uma vez, como o caixa das lojas")
    row(r.get("won") is True and r.get("wonEnd") == "won" and robbed.get("first") is True and robbed.get("shopId") == "MuseuSol" and r.get("noAlarm") is True,
        f"acertar os quatro dá o malote de $1.100, sem alarme, e avisa a primeira vez ({r.get('won')}, {r.get('wonEnd')}, {robbed}, sem alarme {r.get('noAlarm')})")
    row(r.get("bag") is True and 1 < r.get("bagSize", 0) < 6, f"a máscara vai nas costas (tamanho {r.get('bagSize')})")
    row(123 <= (r.get("cooldown") or 0) <= 125 and r.get("closed") is True, f"o museu fecha para quem venceu ({r.get('cooldown')} s)")
    d = r.get("delivered") or {}
    row(r.get("before") == 0 and r.get("paid") == 1100 and d.get("amount") == 1100 and d.get("origin") == "MuseuSol" and r.get("empty") is True
        and (r.get("stats") or {}).get("Robberies") == 1 and (r.get("stats") or {}).get("ShopsRobbed") == {"MuseuSol": True} and r.get("parts") == 5,
        f"a entrega paga $1.100 uma vez só e soma peças num save antigo (pago {r.get('paid')}, {r.get('stats')}, peças {r.get('parts')})")
    w = r.get("wrong") or {}
    row(w.get("over") is True and w.get("reason") == "wrong" and w.get("sirens") == 1 and w.get("on") is True and w.get("light") is True and w.get("bag") is False
        and 5 <= w.get("wait", 0) <= 6 and w.get("note") == "MUSEUM_WRONG" and r.get("retryBlocked") is True, f"errar encerra, toca o alarme e não dá malote ({w})")
    row(r.get("police") is True, "a polícia corre para a porta do museu quando o alarme toca")
    a = r.get("away") or {}
    row(a.get("over") is True and a.get("reason") == "away" and a.get("sirens") == 1 and a.get("bag") is False, f"sair de perto encerra e toca o alarme ({a})")
    t = r.get("late") or {}
    row(t.get("over") is True and t.get("reason") == "late" and t.get("sirens") == 1 and t.get("bag") is False, f"acabar o tempo encerra e toca o alarme ({t})")
    k, g = r.get("knocked") or {}, r.get("left") or {}
    row(k.get("over") is True and k.get("reason") == "knocked" and k.get("sirens") == 0 and k.get("held") == 0, f"nocaute solta o pedestal sem alarme ({k})")
    row(r.get("leftBegan") is True and g.get("over") is True and g.get("sirens") == 0 and g.get("held") == 0, f"sair do jogo solta o pedestal ({g})")
    row(r.get("farBlocked") is True and r.get("carryBlocked") is True, "não começa de longe nem com malote na mão")
    x = r.get("double") or {}
    row(x.get("over") is True and x.get("reason") == "carrying" and x.get("amount") == 60 and x.get("wait") == 0 and x.get("sirens") == 0,
        f"com outro malote na mão não paga e não gasta a espera ({x})")
    errors = [q for q in result["logs"] if re.search(r"\[(Museum|Shops|Carry|Swaps|Models|Police|Chase)\]", q["text"]) or q["kind"] == "MessageError"]
    row(not errors, f"o Output fica sem erro nem aviso do jogo {[q['text'][:160] for q in errors[:4]]}")
    return lines, bad


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    size = len(script.encode("utf-8"))
    print(f"info  script: {size} bytes de {game_check.SIZE_LIMIT}")
    if size > game_check.SIZE_LIMIT:
        print("FALHOU o script passa do limite do Open Cloud")
        return 1
    result = game_check.run_one("do museu", script, "120s")
    if result is None:
        return 1
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
