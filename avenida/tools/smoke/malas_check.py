#!/usr/bin/env python3
"""
Confere as malas trancadas (Config.Malas) num servidor do Roblox de verdade (Open Cloud, Luau Execution), em três corridas.

    python3 avenida/tools/smoke/malas_check.py                  # as três
    python3 avenida/tools/smoke/malas_check.py --servidor       # do roubo ao prêmio: Carry, Malas, Home, Plots e Economy de verdade
    python3 avenida/tools/smoke/malas_check.py --mundo          # a bancada viva, a mala na mão e as quatro cenas de abrir, num corpo R15
    python3 avenida/tools/smoke/malas_check.py --tela           # o painel em sete telas, a linha do cartão da noite, o "!" da Base e o mural
    python3 avenida/tools/smoke/malas_check.py --dump <a.json>  # também grava a árvore das telas, para o estudo de composição
    python3 avenida/tools/smoke/malas_check.py --script         # só escreve os scripts

O jogador é uma tabela e o Data é um gravador: nenhum DataStore é tocado. Não exercitado: como fica na tela, o som, a física do corpo andando, a
rede entre a tela e o servidor e um celular de verdade.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import casa_cena_check  # noqa: E402
import casa_check  # noqa: E402
import game_check  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402


def server_script():
    casa_check.WANTED = casa_check.WANTED + (("Malas",) if "Malas" not in casa_check.WANTED else ())
    names = ", ".join(json.dumps(s) for s in casa_check.systems())
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(casa_check.game_sources()),
        f"local SYSTEMS = {{ {names} }}",
        casa_check.HOOK, game_check.default_data(), casa_check.HEAD, casa_check.BODY, SERVER, casa_check.TAIL,
    ])


SERVER = r"""
	local Malas, MR, M = Registry.Malas, require(Shared.MalaRules), Config.Malas
	local sent, saves, got = {}, {}, {}
	Registry.Remotes.State = { FireClient = function(_, who, snapshot) sent[who] = snapshot end }
	Registry.Remotes.Event = { FireClient = function(_, who, kind, data) if kind == "Delivered" then table.insert(got, data) end end }
	Registry.Data.Save = function(p) -- como o Data de verdade: a foto do save é tirada antes de qualquer espera
		table.insert(saves, { Wallet = p.profile.Data.Wallet, Malas = #p.profile.Data.Malas.List })
		task.wait(0.1)
	end
	local ana, beto = fake("Ana", { House = 1, Farm = 3, Wallet = 100 }), fake("Beto", { House = 1 })
	local a, b = Plots.Assign(ana), Plots.Assign(beto)
	for _, p in { ana, beto } do p.profile.CanSave, p.profile.Final = true, false end
	local d = ana.profile.Data
	local plot = Plots.Models()[a]
	local function put(p, cf) -- o jogo leva a pessoa: a conta do teleporte recomeça dali
		local from = rootOf(p).Position
		pivot(p, cf)
		Carry.Shift(p, rootOf(p).Position - from)
	end
	local function street(p) put(p, CFrame.new(0, 3.2, -60)) end
	local function bring(p, i) -- leva o malote para o terreno
		task.wait(0.4)
		put(p, baseOf(i) * CFrame.new(0, standing(p) + 0.4, 22))
		return waitFor(function() return not Carry.IsCarrying(p) end, 5)
	end
	local function mark(p) return p.Character:GetAttribute("Mala") end
	local function rob(p, place) task.wait(0.3) street(p) return if Carry.Give(p, { Kind = "shop", Amount = 60, ShopId = place }) then mark(p) or "nada" else "sem malote" end
	Carry.PlayerOf = function(id) for _, p in people do if p.UserId == id then return p end end return nil end
	local Book = require(Shared.ShopBook)

	-- 1) um botão em cada casa, só para o dono, no meio da frente da bancada; e a bancada segura o corpo
	local L2 = L.Malas
	local bench = CFrame.new(L2.X, 0, L2.Z) * CFrame.Angles(0, math.rad(L2.Yaw), 0)
	r.points = {}
	for i in Plots.Models() do
		local point = Workspace.Homes["Home" .. i]:FindFirstChild("MalaPoint")
		local one = point and point:FindFirstChild("MalaPrompt")
		local at_ = point and (hallOf(i) * bench):PointToObjectSpace(point.Position)
		table.insert(r.points, one ~= nil and one:GetAttribute("For") == "Owner" and one:GetAttribute("PlotIndex") == i and one:GetAttribute("ObjectKey") == "MALA_BENCH"
			and (at_ - Vector3.new(0, M.PromptAt[1], M.PromptAt[2])).Magnitude < 0.05 and not point.CanCollide and not point.CanQuery)
	end
	local prompt = Workspace.Homes["Home" .. a].MalaPoint.MalaPrompt
	local solid = Workspace.Homes["Home" .. a]:FindFirstChild("Bench")
	r.solid = solid ~= nil and { solid.CanCollide, solid.Transparency, (hallOf(a) * bench * CFrame.new(0, L2.Size[2] / 2, L2.Size[3] / 2)):ToObjectSpace(solid.CFrame).Position.Magnitude }

	-- 2) a 2ª entrega da vida traz uma Comum: vem com o malote, na mão, saindo de onde o roubo foi
	d.Stats.Delivered = 1
	street(ana)
	r.first = { Carry.Give(ana, { Kind = "shop", Amount = 60, ShopId = "Pastelaria" }) }
	local register = Instance.new("Part")
	register.Anchored, register.CFrame, register.Parent = true, CFrame.new(3, 4, -58), Workspace
	Malas.Popped(ana, register)
	local from = ana.Character:GetAttribute("MalaFrom")
	r.hand = { mark(ana), Carry.Get(ana).Mala, from ~= nil and (from - register.Position).Magnitude < 0.01 }
	-- caiu: vai junto no chão; o Beto pega o malote e leva a mala (e não vira a do começo dele)
	Carry.Drop(ana, "knocked")
	local bag = bagOnFloor("shop")
	r.dropped = { mark(ana) == nil, bag ~= nil and bag:GetAttribute("Mala") }
	put(beto, CFrame.new(bag:GetPivot().Position + Vector3.new(0, 2.6, 2)))
	press(beto, bag:FindFirstChild("Prompt", true))
	r.picked = { mark(beto), beto.Character:GetAttribute("MalaFrom") == nil, mark(ana) == nil }
	r.betoGot = { bring(beto, b), got[#got] and got[#got].mala, #beto.profile.Data.Malas.List, beto.profile.Data.Malas.Given }
	-- ela já contou na mão da Ana: com outra conta levando a garantida, a mesma não vem de novo
	r.counted = d.Malas.Given
	-- o segundo malote do mesmo roubo não sorteia, nem com a devida na conta; entregue o malote, o roubo seguinte sorteia. A polícia levou: a vez volta
	d.Malas.Dry = 99
	r.same = { rob(ana, "Pastelaria"), bring(ana, a), rob(ana, "Pastelaria") ~= "nada", d.Malas.Dry }
	Carry.Drop(ana, "police")
	table.insert(r.same, d.Malas.Dry)
	-- a do começo que some sem ninguém ficar com ela (a polícia, o tempo no chão) ainda vem
	local function novice() d.Malas, d.Stats.Delivered = { List = {}, Dry = 0, Given = 0, Found = {} }, 1 end
	novice()
	r.back = { rob(ana, Book.InZone(1)), d.Malas.Given }
	Carry.Drop(ana, "police")
	table.insert(r.back, d.Malas.Given)
	local long = Config.Carry.DropTime
	Config.Carry.DropTime = 1
	table.insert(r.back, rob(ana, Book.InZone(2)))
	Carry.Drop(ana, "knocked")
	table.insert(r.back, d.Malas.Given)
	task.wait(1.5)
	Config.Carry.DropTime = long
	table.insert(r.back, d.Malas.Given)
	-- entregue, abre em 3 minutos, no primeiro lugar
	rob(ana, Book.InZone(3))
	local start = os.time()
	r.home = { bring(ana, a) }
	local note = got[#got].mala
	r.kept = note and { note.Kind, note.Slot, note.Time, math.abs(note.Ready - start - 180) <= 6, plot:GetAttribute("Malas") == MR.Encode(d.Malas), mark(ana) == nil, d.Malas.Given }
	r.tell = sent[ana] and sent[ana].Malas and sent[ana].Malas.Worth

	-- 3) abrir: de fora, longe, cedo, de outra pessoa, com lixo: nada
	local ask = ReplicatedStorage.Remotes.Malas
	local function open(p, slot) task.wait(0.4) return { Malas.Open(p, slot) } end
	r.server = ask:IsA("RemoteFunction")
	r.outside = open(ana, 1)
	goIn(ana, a, "EnterPrompt")
	put(ana, hallOf(a) * CFrame.new(18, standing(ana), -8))
	r.far = open(ana, 1)
	put(ana, hallOf(a) * CFrame.new(0, standing(ana), -5))
	r.way = walk(ana, hallOf(a), { -5.6, -6.3 }) or "livre"
	r.reach = { sees(ana, prompt), sees(beto, prompt) }
	r.hold = walk(ana, hallOf(a), { -12, -5.2 }) -- a bancada segura
	put(ana, hallOf(a) * CFrame.new(-5.2, standing(ana), -6.3))
	r.early = open(ana, 1)
	r.junk = {}
	for _, slot in { 2, 3, 0, 4, 1.5, -1, 0 / 0, "1", {} } do
		task.wait(0.35)
		table.insert(r.junk, (Malas.Open(ana, slot)))
	end
	task.wait(0.35)
	table.insert(r.junk, (Malas.Open(ana, nil)))
	r.untouched = { #d.Malas.List, #saves }

	-- 4) na hora: vinte pedidos juntos, um prêmio; a carteira e a bancada na mesma gravação
	d.Malas.List[1].Ready = os.time() - 1
	task.wait(1.2)
	table.clear(saves)
	local wallet, good, prize = d.Wallet, 0, nil
	for _ = 1, 20 do
		task.spawn(function() local ok_, one = Malas.Open(ana, 1) if ok_ then good += 1 prize = one end end)
	end
	task.wait(0.5)
	r.open = { good, prize and d.Wallet - wallet - prize.Money - prize.Extra, #d.Malas.List, #saves, saves[1] and saves[1].Malas, saves[1] and saves[1].Wallet - d.Wallet, plot:GetAttribute("Malas") == MR.Encode(d.Malas) }
	r.prize = prize
	r.worth = { prize and prize.Money, r.tell and r.tell.Comum }

	-- 5) o Museu e o Banco sempre dão; a invasão nunca; a polícia leva; a bancada cheia não ganha
	local function rolls(m, times)
		local seen = {}
		for _ = 1, times do
			local record = table.clone(m)
			nextId -= 1
			local kind = Malas.Roll({ UserId = nextId, profile = ana.profile }, record) or "nada" -- cada sorteio, um golpe
			seen[kind] = (seen[kind] or 0) + 1
			if (record.Mala or "nada") ~= kind then seen.errado = true end
		end
		return seen
	end
	d.Stats.Delivered = 40
	d.Malas = { List = {}, Dry = 0, Given = 2, Found = {} }
	r.museum, r.bank = rolls({ Kind = "shop", ShopId = "MuseuSol", Amount = 1100 }, 200), rolls({ Kind = "shop", ShopId = "Cofrao", Amount = 9000, Load = 1 }, 200)
	r.raid = rolls({ Kind = "invasion", Amount = 500, VictimId = 1 }, 200)
	d.Malas = { List = {}, Dry = 0, Given = 2, Found = {} }
	local had = rob(ana, "MuseuSol")
	Carry.Drop(ana, "police")
	r.police = { had ~= "nada", mark(ana) == nil, #d.Malas.List }
	-- o Banco: perdeu o malote lá dentro e pegou outra pilha. A mala é uma só, e continua no malote que caiu
	d.Tutorial, d.Weapons.TacoAluminio = Config.Tutorial.Steps + 1, 1 -- o malote do Banco pede no chão o mesmo que lá dentro (CofraoRules.MayPick)
	d.Treadmill = { Tier = 1, Level = 80, Bar = 0 } -- e correr o que a zona dele pede (Config.SpeedGate)
	r.pile = { rob(ana, "Cofrao") }
	Carry.Drop(ana, "knocked")
	bag = bagOnFloor("shop")
	table.insert(r.pile, rob(ana, "Cofrao"))
	bring(ana, a)
	table.insert(r.pile, #d.Malas.List)
	put(ana, CFrame.new(bag:GetPivot().Position + Vector3.new(0, 2.6, 2)))
	press(ana, bag:FindFirstChild("Prompt", true))
	table.insert(r.pile, mark(ana) == r.pile[1] and bring(ana, a) and #d.Malas.List)
	d.Tutorial, d.Weapons.TacoAluminio = 0, nil
	d.Malas = { List = {}, Dry = 0, Given = 2, Found = {} }
	for n = 1, 4 do -- três cabem; a quarta foi ganha com um lugar vago e chegou depois de ele encher
		street(ana)
		if n == 4 then d.Malas.List[3] = nil end
		Carry.Give(ana, { Kind = "shop", Amount = 9000, ShopId = "Cofrao", Load = 0.5 })
		if n == 4 then table.insert(d.Malas.List, { Slot = 3, Kind = "Comum", Ready = 0 }) end
		bring(ana, a)
	end
	local slots = {}
	for _, one in d.Malas.List do slots[one.Slot] = one.Kind end
	r.full = { #d.Malas.List, slots[1] ~= nil and slots[2] ~= nil and slots[3] == "Comum", got[#got].mala, rolls({ Kind = "shop", ShopId = "Cofrao", Amount = 9000 }, 20) }

	-- 6) os oito achados: cada um uma vez, a bancada dourada no último; o que a tela de quem visita lê
	goIn(ana, a, "EnterPrompt")
	put(ana, hallOf(a) * CFrame.new(-5.2, standing(ana), -6.3))
	local finds, golden, rich = {}, 0, 0
	for _ = 1, 9 do
		d.Malas.List = { { Slot = 1, Kind = "Lendaria", Ready = 0 } }
		local one = open(ana, 1)[2]
		if type(one) == "table" then
			if one.Find then finds[one.Find] = (finds[one.Find] or 0) + 1 end
			golden += if one.All then 1 else 0
			rich += if one.Rich then 1 else 0
		end
	end
	local kinds, most = 0, 0
	for _, n in finds do kinds += 1 most = math.max(most, n) end
	r.finds = { kinds, most, golden, rich, MR.Golden(MR.Decode(plot:GetAttribute("Malas")).Found) }

	-- 7) o save que não grava, o antigo e o estragado
	ana.profile.CanSave = false
	d.Malas.List = { { Slot = 1, Kind = "Rara", Ready = 0 } }
	r.locked = { open(ana, 1)[1], Malas.Roll(ana, { Kind = "shop", ShopId = "Cofrao", Amount = 1 }) == nil, #d.Malas.List }
	ana.profile.CanSave = true
	d.Malas = nil
	r.old = { open(ana, 1)[1], Malas.State(ana) ~= nil, Malas.Roll(ana, { Kind = "shop", ShopId = "Cofrao", Amount = 1 }) ~= nil }
	d.Malas = { List = "x", Dry = "y", Given = 0 / 0, Found = { Nada = true } }
	r.broken = { open(ana, 1)[1], Malas.Roll(ana, { Kind = "shop", ShopId = Book.InZone(4), Amount = 1 }) ~= nil, d.Malas.Given }
	-- 8) sai do jogo com a própria mala na mão: ela não fica no chão, e a do começo ainda vem. O terreno fica sem nada
	novice()
	r.left = { rob(ana, Book.InZone(5)), d.Malas.Given }
	for _, one in Workspace.Drops:GetChildren() do one:Destroy() end
	Carry.OnPlayerRemoving(ana)
	bag = bagOnFloor("shop")
	r.left[3], r.left[4] = d.Malas.Given, bag ~= nil and bag:GetAttribute("Mala") == nil
	Plots.Release(ana)
	r.gone = plot:GetAttribute("Malas")
	register:Destroy()
"""


def rows(title):
    lines, bad = [], [0]

    def row(ok, text):
        bad[0] += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + f"{title}: " + text)

    return lines, bad, row


def check_server(result):
    lines, bad, row = rows("servidor")
    get = result["r"].get
    row(all(i["ok"] for i in result["inits"]), f"os sistemas ligam ({[i for i in result['inits'] if not i['ok']] or len(result['inits'])})")
    row(not get("err"), f"tudo roda sem erro {get('err') or ''}")
    row(get("points") == [True] * 7, f"o botão da bancada nas sete casas, só do dono, sem segurar ninguém ({get('points')})")
    s = get("solid") or [False, 0, 9]
    row(s and s[0] is True and s[1] == 1 and s[2] < 0.05, f"o corpo invisível da bancada no lugar dela ({s})")
    row((get("first") or [False])[0] is True and get("hand") == ["Comum", "Comum", True], f"a 2ª entrega da vida traz uma Comum, na mão, saindo de onde foi o roubo ({get('hand')})")
    row(get("dropped") == [True, "Comum"] and get("picked") == ["Comum", True, True], f"o malote cai com ela, e quem pega leva ({get('dropped')}, {get('picked')})")
    g = get("betoGot") or [False, None, 0, 9]
    row(g[0] is True and (g[1] or {}).get("Kind") == "Comum" and (g[1] or {}).get("Time") == 1800 and g[2] == 1 and g[3] == 0, f"com o Beto ela leva a meia hora de sempre, e a do começo dele continua guardada ({g})")
    row(get("counted") == 1, f"a garantida conta na hora em que é dada: outra conta leva, e a mesma não vem de novo ({get('counted')})")
    row(get("same") == ["nada", True, True, 0, 100], f"o segundo malote do mesmo roubo não sorteia; entregue o malote, sorteia; a polícia levou, a vez volta ({get('same')})")
    row(get("back") == ["Comum", 1, 0, "Comum", 1, 0], f"a do começo que some sem ninguém ficar com ela ainda vem ({get('back')})")
    row(get("home") == [True] and get("kept") == ["Comum", 1, 180, True, True, True, 1], f"a do começo da Ana abre em 3 minutos, no primeiro lugar da bancada ({get('kept')})")
    w = get("tell") or {}
    row(len(w) == 5 and 0 < w["Comum"] < w["Rara"] < w["Epica"] < w["Lendaria"] and w["Amanha"] == w["Epica"], f"o State diz quanto cada uma pagaria, e a do amanhã paga como a épica ({w})")
    row(get("server") is True and get("outside") == [False, "MALA_FAR"] and get("far") == [False, "MALA_FAR"], f"da rua e do outro lado da sala não abre ({get('outside')}, {get('far')})")
    row(get("way") == "livre" and get("reach") == [True, False] and (get("hold") or "").startswith("Bench"), f"da entrada se chega na bancada, só o dono vê o botão, e ela segura quem anda ({get('way')}, {get('reach')}, {get('hold')})")
    row(get("early") == [False, "MALA_WAIT"] and get("junk") == [False] * 10 and get("untouched") == [1, 0], f"antes da hora, lugar vazio ou pedido estranho: nada ({get('early')}, {get('untouched')})")
    o = get("open") or [0] * 7
    row(o == [1, 0, 0, 1, 0, 0, True], f"vinte pedidos juntos: um prêmio, uma gravação, com a carteira e a bancada certas ({o}, {get('prize')})")
    v = get("worth") or [0, 1]
    row(v[0] == v[1], f"pagou o que o painel dizia ({v})")
    m, k = get("museum") or {}, get("bank") or {}
    row(set(m) == {"Rara", "Epica", "Lendaria"} and sum(m.values()) == 200, f"o Museu do Sol sempre dá, e nunca a comum ({m})")
    row(set(k) == {"Epica", "Lendaria"} and sum(k.values()) == 200, f"o Banco sempre dá uma das duas melhores ({k})")
    row(get("raid") == {"nada": 200}, f"a invasão de casa nunca ({get('raid')})")
    row(get("police") == [True, True, 0], f"a polícia pegou: a mala some ({get('police')})")
    k = get("pile") or [None] * 4
    row(k[0] in ("Epica", "Lendaria") and k[1:] == ["nada", 0, 1], f"o Banco dá uma mala por golpe: a segunda pilha, com outro malote, não traz outra ({k})")
    f = get("full") or [0, False, {}, {}]
    row(f[0] == 3 and f[1] is True and (f[2] or {}).get("Full") is True and f[3] == {"nada": 20}, f"cabem três; a que chega com a bancada cheia fica de fora, e cheia não se ganha outra ({f})")
    row(get("finds") == [8, 1, 1, 1, True], f"os oito achados, um de cada, a bancada dourada no último, e a nona paga mais ({get('finds')})")
    row(get("locked") == [False, True, 1], f"save que não grava: não abre, não sorteia, não some nada ({get('locked')})")
    row(get("old") == [False, True, True] and get("broken") == [False, True, 1], f"save antigo e estragado seguem jogando ({get('old')}, {get('broken')})")
    row(get("left") == ["Comum", 1, 0, True], f"sair do jogo com a mala na mão: ela não fica no chão, e a do começo ainda vem ({get('left')})")
    row(get("gone") is None, f"quem sai leva as malas ({get('gone')})")
    errors = [q["text"][:240] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Home|Plots|Malas|Carry|Economy|Combat|PlotBuilder)\]", q["text"])]
    row(not errors, f"nenhum erro na Saída {errors[:4] if errors else ''}")
    return lines, bad[0]


def world_source(name, plain=casa_cena_check.client_source):
    """O texto de um módulo da tela, com os dublês: o "servidor" das malas é o do teste."""
    text = plain(name)
    if name == "PanelKit":
        text = screens_check.swap(text, 'ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Buy") :: RemoteFunction', "_G.Tela.Buy :: any", name)
    if name == "MalaScene":
        text = screens_check.swap(text, "ReplicatedStorage.Remotes.Malas:InvokeServer(slot)", "_G.Tela.Malas(slot)", name)
    return text


def world_script():
    casa_cena_check.CLIENTS = screens_check.with_needs(casa_cena_check.CLIENTS + ("Malas",))
    casa_cena_check.client_source = world_source
    _, game, clients = casa_cena_check.sources()
    shared = [(n, casa_cena_check.slim(t)) for n, t in screens_check.shared_sources()]  # todos: o RobActs pede os dele pelo nome guardado numa lista
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(shared),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list(clients),
        "local WANTED = { " + ", ".join(f'"{n}"' for n in casa_cena_check.MODELS) + " }",
        casa_cena_check.stand_ins(), museum_check.HEAD, casa_cena_check.STAGE,
        "local prompts = _G.Tela.ProximityPromptService\nfor _, name in { 'PromptTriggered', 'PromptButtonHoldBegan', 'PromptButtonHoldEnded', 'PromptShown', 'PromptHidden' } do prompts[name] = signal() end\n_G.Tela.ContextActionService = { BindActionAtPriority = function() end, BindAction = function() end, UnbindAction = function() end }",
        casa_cena_check.PALCO, WORLD,
    ])


WORLD = r"""
local MR, Acts, Pose, Locale = require(Shared.MalaRules), require(Shared.MalaActs), require(Shared.MalaPose), require(Shared.Locale)
local PanelKit, BodyAnim = require(Client.PanelKit), require(Client.BodyAnim)
local Bench, Opened, Hand, Panel, Malas = require(Client.MalaBench), require(Client.MalaScene), require(Client.MalaHand), require(Client.MalaPanel), require(Client.Malas)
local toasts, news = {}, {}
PanelKit.Init(playerGui, function(text) table.insert(toasts, text) end)
local floors = {}
for i = 1, 2 do -- o piso do salão, que no jogo é do servidor
	local slab = Instance.new("Part")
	slab.Name, slab.Anchored, slab.Size, slab.CFrame, slab.Parent = "Slab", true, Vector3.new(60, 2, 54), hall(i) * CFrame.new(0, -1, -22), Workspace
	floors[i] = slab
end
local function now() return Workspace:GetServerTimeNow() end
local state = { List = {}, Dry = 0, Given = 0, Found = {} }
local function put_(i) plots[i or 1]:SetAttribute("Malas", MR.Encode(state)) end
local server = { asked = 0, say = nil, find = nil, money = 1234 }
_G.Tela.Malas = function(slot) -- quem abre e paga
	server.asked += 1
	task.wait(0.15)
	if server.say then return false, server.say end
	local one = MR.At(state, slot)
	table.remove(state.List, table.find(state.List, one))
	if server.find then state.Found[server.find] = true end
	put_()
	return true, { Kind = one.Kind, Slot = slot, Money = server.money, Extra = if server.find then 300 else 0, Find = server.find, New = server.find ~= nil, Rich = false, All = MR.Golden(state.Found) }
end
local drops = Instance.new("Folder") -- no jogo, o Carry a cria quando o servidor liga
drops.Name, drops.Parent = "Drops", Workspace
task.spawn(Malas.Start, function(on) table.insert(news, on) end)
local SPOT = CFrame.new(L.Malas.X, 0, L.Malas.Z) * CFrame.Angles(0, math.rad(L.Malas.Yaw), 0) -- a bancada no salão
local function before(i, x, z) -- em pé na frente da bancada, olhando para ela
	local at = hall(i) * SPOT
	local spot = (at * CFrame.new(x or 0, standing, z or -4.6)).Position
	put(CFrame.lookAt(spot, spot - at.LookVector))
	root.AssemblyLinearVelocity = Vector3.zero
end
local function inside(i) put(hall(i) * CFrame.new(0, standing, L.Enter[2])) player:SetAttribute("HomeIn", i) end
local function outside() player:SetAttribute("HomeIn", nil) root.Anchored = true put(base(1) * CFrame.new(0, FLOOR + standing, 30)) end
local function board() local b = Bench.Now() return b and b.board.Text end
local function mid(rig) -- o meio do que está à vista (as peças guardadas ficam lá no alto), no quadro da bancada
	local low, high = Vector3.one * math.huge, Vector3.one * -math.huge
	for _, part in rig.Parts do
		if part.Position.Y < 3000 then
			local at = Bench.Now().Frame:PointToObjectSpace(part.Position)
			low, high = low:Min(at), high:Max(at)
		end
	end
	return (low + high) / 2
end
local function xyz(v) return { math.round(v.X * 100) / 100, math.round(v.Y * 100) / 100, math.round(v.Z * 100) / 100 } end
local function solids(folder) local n, hard = 0, 0 for _, d in folder:GetDescendants() do if d:IsA("BasePart") then n += 1 if d.CanCollide or d.CanTouch or d.CanQuery or not d.Anchored then hard += 1 end end end return { n, hard } end
local function limbs() local out_ = {} for _, d in me:GetChildren() do if d:IsA("BasePart") then out_[d.Name] = d.CanCollide end end return out_ end
local function same(a, b) for k, v in a do if b[k] ~= v then return k end end return true end
local function paw() local b = Bench.Now() local list = {} for i, part in b.ze.Parts do if b.ze.Labels[i] == "BracoD" or b.ze.Labels[i] == "Cabeca" then table.insert(list, part.Position) end end return list end
local function moved(a, b) local most = 0 for i, v in a do most = math.max(most, (v - b[i]).Magnitude) end return math.round(most * 1000) / 1000 end

-- 1) a bancada dentro de casa: o que está no atributo, a placa, o Zé trabalhando, e nada nascendo por quadro
run("bancada", function()
	state.List = { { Slot = 1, Kind = "Rara", Ready = now() + 6131.5 }, { Slot = 3, Kind = "Lendaria", Ready = now() + 43000 } }
	state.Found = { MeiaDaSorte = true, PatoReal = true }
	put_()
	r.vazia = Bench.Now() == nil and Workspace:FindFirstChild("AvenidaMalas") == nil
	inside(1)
	r.nasceu = untilTrue(function() return Bench.Now() ~= nil end, 4)
	task.wait(0.4)
	local b = Bench.Now()
	local cases, finds = {}, {}
	for slot, case in b.cases do cases[tostring(slot)] = { case.kind, xyz(mid(case.rig)) } end
	for id, find in b.finds do finds[id] = xyz(mid(find.rig)) end
	r.malas, r.ganchos, r.pecas = cases, finds, solids(b.Folder)
	r.lugar = (b.Frame.Position - (hall(1) * SPOT).Position).Magnitude
	r.perto = board()
	r.letreiro = b.Folder.MalaLetreiro.SurfaceGui.Text.Text
	put(hall(1) * CFrame.new(18, standing, -38))
	task.wait(0.2)
	r.longe = board()
	before(1)
	local a, most = paw(), 0
	local t0 = os.clock()
	while os.clock() - t0 < 2 do task.wait() most = math.max(most, moved(a, paw())) end
	r.trabalha = most
	local stop, frames, cost = counter(), 0, 0
	watch = function() frames += 1 end
	task.wait(2)
	watch = nil
	r.nasce = { stop(), frames }
	-- a primeira destranca: o número vira aviso, e a mala pula no lugar dela
	state.List[1].Ready = now() - 5
	put_()
	task.wait(0.3)
	r.destrancada = board()
	local case, hop = b.cases[1], 0
	local rest = mid(case.rig)
	t0 = os.clock()
	while os.clock() - t0 < 2.5 do task.wait() hop = math.max(hop, (mid(case.rig) - rest).Magnitude) end
	r.pula = hop
	state.List = {}
	put_()
	task.wait(0.2)
	r.semMala = { next(b.cases) == nil, board() }
	-- os oito achados: dourada
	local part = b.rig.Parts[1]
	local plain = part.Color
	for _, find in Config.Malas.Finds do state.Found[find.Id] = true end
	put_()
	task.wait(0.2)
	r.dourada = { part.Color ~= plain, b.golden, size(b.finds) }
	state.Found = {}
	put_()
	task.wait(0.2)
	r.comum = { part.Color == plain, b.golden, size(b.finds) }
	-- menos movimento: tudo parado
	player:SetAttribute("LessMotion", true)
	task.wait(0.3)
	a, most = paw(), 0
	t0 = os.clock()
	while os.clock() - t0 < 1.2 do task.wait() most = math.max(most, moved(a, paw())) end
	r.parado = most
	player:SetAttribute("LessMotion", nil)
	-- sair e voltar: a mesma bancada, sem montar outra
	local folder = b.Folder
	outside()
	r.saiu = { untilTrue(function() return Bench.Now() == nil end, 3), folder.Parent == nil }
	inside(1)
	untilTrue(function() return Bench.Now() ~= nil end, 3)
	r.voltou = { Bench.Now() == b, folder.Parent == Workspace }
	outside()
	untilTrue(function() return Bench.Now() == nil end, 3)
	-- na casa dos outros: dá para ver, ninguém abre, e o Zé se esconde
	state.List, state.Found = { { Slot = 2, Kind = "Epica", Ready = 0 } }, {}
	put_(2)
	inside(2)
	untilTrue(function() return Bench.Now() ~= nil end, 4)
	before(2)
	local head = 99 -- (de vez em quando ele espia por cima do tampo)
	local begin_ = os.clock()
	while os.clock() - begin_ < 3 do
		task.wait()
		local top = -99
		for i, part_ in Bench.Now().ze.Parts do if Bench.Now().ze.Labels[i] == "Cabeca" then top = math.max(top, Bench.Now().Frame:PointToObjectSpace(part_.Position).Y) end end
		head = math.min(head, top)
	end
	server.asked = 0
	Opened.Open(2)
	r.visita = { Bench.Now().raid, Bench.Now().cases[2] ~= nil, head, server.asked, Opened.Busy() }
	outside()
	state.List = {}
	put_(2)
	untilTrue(function() return Bench.Now() == nil end, 3)
end)

-- 2) as quatro cenas de abrir, num corpo R15 solto
local function scene(kind, slot, find, how)
	local got = {}
	state.List = { { Slot = slot, Kind = kind, Ready = 0 }, { Slot = if slot == 2 then 1 else 2, Kind = "Comum", Ready = now() + 900 } }
	state.Found = {}
	put_()
	server.find, server.asked, server.say = find, 0, nil
	inside(1)
	untilTrue(function() return Bench.Now() ~= nil end, 4)
	before(1, (slot - 2) * 2.7)
	root.Anchored = false
	task.wait(0.5)
	camera.CameraType = Enum.CameraType.Custom
	local b, start, limbsWere, light = Bench.Now(), root.Position, limbs(), lightNow()
	local film, held, taken, flash, hud, most, begin, shown, gone, words = 0, 0, 0, 1, false, 0, nil, nil, nil, nil
	local jump, last, dark, tall, near, frames, slow = 0, nil, 1e9, 0, 99, 0, 0
	local names = {}
	watch = function(dt)
		local t = os.clock()
		if Opened.Busy() then
			frames += 1
			slow = math.max(slow, dt)
		end
		if camera.CameraType == Enum.CameraType.Scriptable then
			film += dt
			begin = begin or t
			if last then jump = math.max(jump, (camera.CFrame.Position - last).Magnitude / math.max(dt, 1 / 240)) end
			last = camera.CFrame.Position
			local at = (hall(1)):PointToObjectSpace(last)
			near = math.min(near, at.X - L.Room.X0, L.Room.X1 - at.X, at.Z - L.Room.Z0, L.Room.Z1 - at.Z, at.Y, L.Room.H - at.Y)
			hud = hud or playerGui.AvenidaHud.Enabled
		end
		if root.Anchored then held += dt end
		if BodyAnim.Taken(me) then taken += dt end
		local cinema = playerGui:FindFirstChild("AvenidaCinema")
		if cinema and cinema:FindFirstChild("Flash") then flash = math.min(flash, cinema.Flash.BackgroundTransparency) end
		local folder = Workspace:FindFirstChild("AvenidaMalaCena")
		if folder then
			local n = 0
			for _, d in folder:GetDescendants() do if d:IsA("BasePart") and d.Position.Y < 3000 then n += 1 if d.CanCollide or d.CanQuery or d.CanTouch then names.solida = d.Name end end end
			most = math.max(most, n)
		end
		dark = math.min(dark, Lighting.Brightness)
		local gui = playerGui:FindFirstChild("AvenidaMala")
		if gui and not shown and gui:FindFirstChild("MalaPrize") then
			shown = t
			words = { gui.MalaPrize.Prize.Text, gui.MalaPrize.Money.Text, gui.MalaPrize.AbsoluteSize.X, gui.MalaPrize.AbsoluteSize.Y }
		elseif shown and not gui and not gone then
			gone = t
		end
	end
	table.clear(toasts)
	local t0 = os.clock()
	task.spawn(Opened.Open, slot)
	task.wait()
	got.busy = Opened.Busy()
	if how then how(b) end
	got.done = untilTrue(function() return not Opened.Busy() end, 14)
	got.time = os.clock() - t0
	got.freed = untilTrue(function() return not root.Anchored and not BodyAnim.Taken(me) end, 3)
	untilTrue(function() return playerGui:FindFirstChild("AvenidaMala") == nil end, 6)
	task.wait(0.2)
	watch = nil
	got.film, got.held, got.taken, got.flash, got.hud, got.parts, got.dark, got.near, got.jump = film, held, taken, flash, hud, most, dark, near, jump
	got.wait = begin and begin - t0
	got.words, got.read = words, shown and gone and gone - shown
	got.late = shown and begin and shown - begin
	got.hard, got.frames, got.slow = names.solida, frames, slow
	got.camera, got.fov, got.huds = camera.CameraType.Name, camera.FieldOfView, { playerGui.AvenidaHud.Enabled, playerGui.AvenidaRoute.Enabled }
	got.left = { Workspace:FindFirstChild("AvenidaMalaCena") ~= nil, playerGui:FindFirstChild("AvenidaMala") ~= nil, playerGui:FindFirstChild("AvenidaCinema") ~= nil }
	got.limbs, got.light = same(limbsWere, limbs()), apart(light, lightNow())
	got.toasts, got.asked = table.clone(toasts), server.asked
	local now_ = Bench.Now()
	if now_ then
		got.bench = { now_ == b, now_.scene == nil, now_.cases[slot] == nil, now_.cases[if slot == 2 then 1 else 2] ~= nil, size(now_.finds), board() }
		got.back = { xyz(now_.Frame:PointToObjectSpace(root.Position)), (root.Position - start).Magnitude, root.Position.Y - start.Y }
		local other = now_.cases[if slot == 2 then 1 else 2]
		got.other = other and xyz(mid(other.rig))
	end
	root.Anchored = true
	return got
end
r.cenas = {}
for _, one in { { "Comum", 2 }, { "Rara", 1, "DentaduraDeOuro" }, { "Epica", 3, "PerucaDoPrefeito" }, { "Lendaria", 2, "CoxinhaDeDiamante" } } do
	run("cena_" .. one[1], function() r.cenas[one[1]] = scene(one[1], one[2], one[3]) r.cenas[one[1]].length = Acts.Length[one[1]] end)
	watch = nil
end
-- PULAR: vai direto para o prêmio
run("pular", function()
	r.pular = scene("Lendaria", 2, "OvoFritoDeCristal", function()
		untilTrue(function() return playerGui:FindFirstChild("AvenidaCinema") ~= nil and playerGui.AvenidaCinema:FindFirstChild("Skip") ~= nil end, 2)
		task.wait(0.8)
		press[playerGui.AvenidaCinema.Skip]()
	end)
end)
watch = nil
-- menos movimento: curta, sem câmera, sem clarão, sem prender o corpo
run("calma", function()
	player:SetAttribute("LessMotion", true)
	r.calma = scene("Epica", 3, "ChuleEngarrafado")
end)
player:SetAttribute("LessMotion", nil)
watch = nil
-- o servidor disse não: nada passa, e o aviso diz por quê
run("recusa", function()
	r.recusa = scene("Rara", 2, nil, function() server.say = "MALA_WAIT" end)
	server.say = nil
end)
watch = nil
-- saiu de casa no meio da cena
run("sai", function()
	r.sai = scene("Epica", 2, "PerucaDoPrefeito", function()
		task.wait(1.5)
		outside()
		root.Anchored = false
	end)
end)
watch = nil
root.Anchored = true

-- 3) a mala na mão: o salto do balcão, a mão esquerda, em pé, o chão, a entrega
run("mao", function()
	outside()
	untilTrue(function() return Bench.Now() == nil end, 3)
	table.clear(toasts)
	local counter_ = root.Position + root.CFrame.LookVector * 6
	me:SetAttribute("Mala", "Rara")
	me:SetAttribute("MalaFrom", counter_)
	untilTrue(function() return Workspace:FindFirstChild("AvenidaMalaNaMao") ~= nil and Workspace.AvenidaMalaNaMao:FindFirstChild("MalaRara") ~= nil end, 2)
	local folder = Workspace.AvenidaMalaNaMao
	local rig = folder.MalaRara
	local first, high, t0 = nil, -99, os.clock()
	while os.clock() - t0 < 1.1 do
		task.wait()
		local at = (rig:GetBoundingBox()).Position
		if at.Y < 3000 then
			first = first or (at - counter_).Magnitude
			high = math.max(high, at.Y - root.Position.Y)
		end
	end
	local hand = me.LeftHand
	local box, size_ = rig:GetBoundingBox()
	r.mao = { first, high, (box.Position - hand.Position).Magnitude, root.CFrame:PointToObjectSpace(box.Position).X, box.UpVector.Y, table.clone(toasts), solids(folder)[2], { size_.X, size_.Y, size_.Z } }
	put(me:GetPivot() + Vector3.new(0, 0, 8))
	task.wait(0.1)
	r.segue = ((rig:GetBoundingBox()).Position - hand.Position).Magnitude
	-- chegou em casa: pula da mão para a porta
	table.clear(toasts)
	Malas.Delivered({ amount = 10, mala = { Kind = "Rara", Slot = 1, Time = 7200, Ready = now() + 7200 } })
	me:SetAttribute("Mala", nil)
	me:SetAttribute("MalaFrom", nil)
	task.wait(0.2)
	r.entrega = { #folder:GetChildren(), table.clone(toasts) }
	r.entregou = untilTrue(function() return #folder:GetChildren() == 0 end, 4)
	-- não coube
	table.clear(toasts)
	Malas.Delivered({ amount = 10, mala = { Kind = "Comum", Full = true } })
	Malas.Delivered({ amount = 10 })
	r.cheia = table.clone(toasts)
	-- quem está numa cena não larga a mão: ela espera
	BodyAnim.Pose(me, { LeftShoulder = CFrame.identity }, 1)
	me:SetAttribute("Mala", "Epica")
	task.wait(0.8)
	local waiting = folder:FindFirstChild("MalaEpica")
	r.espera = { waiting ~= nil, waiting and (waiting:GetBoundingBox()).Position.Y > 3000 }
	BodyAnim.Pose(me, nil)
	task.wait(1.2)
	r.depois = waiting and ((waiting:GetBoundingBox()).Position - hand.Position).Magnitude
	me:SetAttribute("Mala", nil)
	task.wait(0.2)
	-- outro jogador (R6), e o malote no chão
	other:SetAttribute("Mala", "Comum")
	other:PivotTo(me:GetPivot() + Vector3.new(6, 0, 0))
	task.wait(1.4)
	local his = folder:FindFirstChild("MalaComum")
	r.outro = his and ((his:GetBoundingBox()).Position - other["Left Arm"].Position).Magnitude
	other:SetAttribute("Mala", nil)
	local bag = Instance.new("Model")
	local sack = Instance.new("Part")
	sack.Anchored, sack.Size, sack.CFrame, sack.Parent = true, Vector3.new(2, 2, 2), CFrame.new(root.Position + Vector3.new(4, 1 - standing, 0)), bag
	bag.Name = "MaloteDrop"
	bag:SetAttribute("Mala", "Lendaria")
	bag.Parent = drops
	task.wait(0.3)
	local low = folder:FindFirstChild("MalaLendaria")
	local lowBox, lowSize = nil, nil
	if low then lowBox, lowSize = low:GetBoundingBox() end
	r.chao = low and { (lowBox.Position - sack.Position).Magnitude, lowBox.Position.Y - lowSize.Y / 2 - (sack.Position.Y - 1) }
	bag:Destroy()
	task.wait(0.2)
	r.limpo = #folder:GetChildren()
end)

-- 4) os avisos: o "!" da Base, a etiqueta do mural, o cartão da noite, o painel pelo botão da bancada
run("avisos", function()
	table.clear(toasts)
	table.clear(news)
	state.List, state.Found = { { Slot = 1, Kind = "Rara", Ready = now() + 3725 } }, {}
	put_()
	Malas.SetSnapshot({ Malas = { Worth = { Comum = 480, Rara = 1440, Epica = 3840, Lendaria = 9600 } } })
	task.wait(1.3)
	r.etiqueta = { Malas.Tag(), Malas.NightNote() == nil, #toasts }
	-- com dinheiro no cofre da noite, é o cartão dele que conta
	local night = { Money = 900 }
	r.temNoite = require(Shared.NightRules).Take(night) == 900
	Malas.SetSnapshot({ Night = night, Malas = { Worth = {} } })
	state.List[1].Ready = now() - 3
	put_()
	task.wait(1.4)
	r.noite = { #toasts, news[#news], Malas.Tag() }
	local draw = Malas.NightNote()
	local host = Instance.new("Frame")
	host.Size, host.Parent = UDim2.fromOffset(480, 300), playerGui.AvenidaPanels
	if draw then draw(host, 20, 50) end
	r.linha = draw and { host:FindFirstChild("MalaText", true).Text, host.MalaNote.Position.Y.Offset, host.MalaNote.Size.Y.Offset }
	host:Destroy()
	Malas.SetSnapshot({ Malas = { Worth = { Comum = 480, Rara = 1440, Epica = 3840, Lendaria = 9600 } } })
	task.wait(1.3)
	r.umaVez = #toasts -- já contada no cartão
	table.insert(state.List, { Slot = 2, Kind = "Epica", Ready = now() - 3 })
	put_()
	task.wait(1.4)
	r.aviso = table.clone(toasts)
	-- o painel
	inside(1)
	untilTrue(function() return Bench.Now() ~= nil end, 4)
	before(1)
	local point = Instance.new("Part")
	point.Anchored, point.Transparency, point.Size, point.CanCollide = true, 1, Vector3.one * 0.5, false
	point.CFrame = hall(1) * SPOT * CFrame.new(0, Config.Malas.PromptAt[1], Config.Malas.PromptAt[2])
	point.Parent = Workspace
	local prompt = Instance.new("ProximityPrompt")
	prompt:SetAttribute("ObjectKey", "MALA_BENCH")
	prompt.Parent = point
	_G.Tela.ProximityPromptService.PromptTriggered:Fire(prompt, player)
	task.wait(0.5)
	r.painel = { Panel.Shown() }
	put(hall(1) * CFrame.new(18, standing, -38))
	r.fecha = untilTrue(function() return not Panel.Shown() end, 2)
	before(1)
	_G.Tela.ProximityPromptService.PromptTriggered:Fire(prompt, player)
	task.wait(0.5)
	local button = playerGui.AvenidaPanels:FindFirstChild("Primary", true)
	server.find, server.asked = nil, 0
	root.Anchored = false
	if button then press[button]() end
	task.wait(1)
	r.abriu = { button ~= nil, Panel.Shown(), Opened.Busy(), server.asked }
	untilTrue(function() return not Opened.Busy() end, 10)
	root.Anchored = true
	point:Destroy()
	outside()
	task.wait(1.3)
	r.apaga = { news[#news], #state.List }
	state.List = {}
	put_()
	task.wait(1.3)
	r.apagou = news[#news]
end)
r.erros = {}
for _, line in out.logs do if string.find(line.text, "Mala") or string.find(line.text, "Cutscenes") or string.find(line.text, "ClientCheck") or string.find(line.text, "HomeInside") then table.insert(r.erros, line.text) end end
beat:Disconnect()
Workspace.CurrentCamera = oldCamera
task.wait(0.2)
return HttpService:JSONEncode(out)
"""


def near(a, b, slack):
    return isinstance(a, (int, float)) and abs(a - b) <= slack


def check_world(result):
    lines, bad, row = rows("mundo")
    r = result.get("r") or {}
    get = r.get
    for key in sorted(k for k in r if k.startswith("erro_")):
        row(False, f"a parte {key[5:]} parou no meio: {r[key][:300]}")
    # a bancada
    p = get("pecas") or [0, 1]
    row(get("vazia") is True and get("nasceu") is True and p[0] > 50 and p[1] == 0 and near(get("lugar"), 0, 0.01), f"a bancada só existe com a pessoa em casa, no lugar dela, e nenhuma das {p[0]} peças segura nem cai")
    m, g = get("malas") or {}, get("ganchos") or {}
    row({k: v[0] for k, v in m.items()} == {"1": "Rara", "3": "Lendaria"} and near(m["1"][1][0], -2.7, 0.1) and near(m["3"][1][0], 2.7, 0.1) and all(3 < v[1][1] < 4.3 for v in m.values()), f"as malas do atributo, cada uma no lugar dela em cima do tampo ({m})")
    row(set(g) == {"MeiaDaSorte", "PatoReal"} and near(g["MeiaDaSorte"][0], -3, 0.4) and near(g["PatoReal"][0], 3, 0.4), f"os achados nos ganchos deles ({g})")
    row(re.fullmatch(r"1:42:\d\d", get("perto") or "") is not None and get("longe") == "ABRO QUASE TUDO" and get("letreiro") == "ZÉ GAZUA", f"de perto a placa conta o tempo da que abre primeiro; de longe, o que o Zé faz ({get('perto')}, {get('longe')})")
    row(get("destrancada") == "DESTRANCADA!" and 0.05 < (get("pula") or 0) < 0.6 and get("semMala") == [True, "ABRO QUASE TUDO"], f"destrancou: a placa avisa e a mala pula no lugar ({get('destrancada')}, {get('pula'):.2f} studs); sem mala, volta o de sempre")
    n = get("nasce") or [{"x": 9}, 0]
    row((get("trabalha") or 0) > 0.3 and get("parado") == 0 and n[1] > 60 and sum(v for k, v in dict(n[0] or {}).items() if k.startswith("Model ")) <= 1 and sum(dict(n[0] or {}).values()) <= 16, f"o Zé trabalha ({get('trabalha')} studs) sem criar peça por quadro (em {n[1]} quadros: {n[0] or 'nada'}; no máximo uma ferramenta nova), e com menos movimento fica parado")
    row(get("dourada") == [True, True, 8] and get("comum") == [True, False, 0], f"com os oito achados a bancada fica de ouro, e sem eles volta ({get('dourada')}, {get('comum')})")
    row(get("saiu") == [True, True] and get("voltou") == [True, True], "sair de casa tira a bancada do mundo; voltar usa a mesma, sem montar outra")
    v = get("visita") or [0, 0, 9, 9, 0]
    row(v[:2] == [True, True] and v[2] < 3.4 and v[3:] == [0, False], f"na casa dos outros: as malas à vista, o Zé escondido (a cabeça a {v[2]:.2f}, o tampo a 2,9) e nada abre")
    # as cenas
    cenas = get("cenas") or {}
    for kind, name in (("Comum", "MALA COMUM"), ("Rara", "Dentadura de ouro"), ("Epica", "Peruca do prefeito"), ("Lendaria", "Coxinha de diamante")):
        c = cenas.get(kind) or {}
        row(c.get("busy") is True and c.get("done") is True and c.get("asked") == 1 and near(c.get("film"), c.get("length", 0), 0.12), f"{kind}: a cena inteira, de {c.get('film', 0):.1f} s, com um pedido só ao servidor")
        row(c.get("near", 0) > 1 and c.get("hud") is False and 0.25 < c.get("flash", 0) < 0.95 and not c.get("hard"), f"{kind}: a câmera nunca sai da sala (a {c.get('near', 0):.1f} studs da parede mais perto), as telas do jogo saem da frente e o clarão deixa ver ({1 - c.get('flash', 1):.2f})")
        w = c.get("words") or ["", "", 0, 0]
        row(w[0] == name and w[1] == ("+$1.234" if kind == "Comum" else "+$1.534") and w[2] < 844 * 0.5 and c.get("read", 0) >= 2.5, f"{kind}: a tarjinha diz o que saiu e quanto, pequena ({w[2]:.0f} x {w[3]} num celular de 844 x 390), por {c.get('read', 0):.1f} s")
        bench = c.get("bench") or [0] * 6
        row(bench[:4] == [True] * 4 and bench[4] == (0 if kind == "Comum" else 1) and re.fullmatch(r"14:\d\d", str(bench[5])) is not None, f"{kind}: depois, a oficina volta ao serviço: a mala aberta sai, a outra fica, o achado está no gancho e a placa conta a próxima ({bench})")
        back = c.get("back") or [[0, 0, 0], 9, 9]
        row(c.get("freed") is True and c.get("limbs") is True and back[0][2] < -1.2 and abs(back[2]) < 0.1 and back[1] < 6, f"{kind}: o corpo solto, de pé no chão, na frente da bancada ({back})")
        row(c.get("camera") == "Custom" and near(c.get("fov"), 70, 0.1) and c.get("left") == [False] * 3 and (c.get("light") or [9])[0] < 0.01 and (c.get("huds") or [0])[0] is True, f"{kind}: a câmera, a lente, a luz da sala e as telas do jogo voltam, e nada da cena fica")
    row([cenas.get(k, {}).get("parts", 0) for k in ("Comum", "Rara", "Epica", "Lendaria")][3] <= 160, f"no máximo {max([c.get('parts', 0) for c in cenas.values()] or [0])} pecinhas de uma vez")
    c = get("pular") or {}
    row(c.get("done") is True and c.get("film", 9) < 1.2 and (c.get("words") or [""])[0] == "Ovo frito de cristal" and c.get("read", 0) >= 2.5 and c.get("freed") is True and c.get("camera") == "Custom" and (c.get("bench") or [0])[:4] == [True] * 4, f"PULAR vai direto para o prêmio (cena de {c.get('film', 0):.1f} s, tarjinha de {c.get('read', 0):.1f} s), e tudo volta")
    c = get("calma") or {}
    row(c.get("done") is True and c.get("film") == 0 and c.get("held") == 0 and c.get("taken") == 0 and c.get("flash") == 1 and c.get("time", 9) < 2.2 and (c.get("light") or [9])[0] < 0.01 and (c.get("words") or [""])[0] == "Chulé engarrafado" and c.get("read", 0) >= 2.5,
        f"menos movimento: {c.get('time', 0):.1f} s, sem câmera, sem clarão, sem escurecer, com o corpo livre e a mesma tarjinha")
    c = get("recusa") or {}
    row(c.get("film") == 0 and c.get("toasts") == ["Calma! O Zé ainda não achou o segredo"] and (c.get("bench") or [0, 0, True])[1:3] == [True, False] and c.get("busy") is True and c.get("done") is True, f"o servidor disse não: um aviso, e a mala continua lá ({c.get('toasts')})")
    c = get("sai") or {}
    row(c.get("done") is True and c.get("freed") is True and c.get("camera") == "Custom" and c.get("left") == [False] * 3 and c.get("limbs") is True and (c.get("words") or [""])[0] == "Peruca do prefeito", "saiu de casa no meio da cena: o corpo solto, a câmera de volta, e a tarjinha diz o que ganhou")
    # a mão
    h = get("mao") or [9, 0, 9, 9, 0, [], 1, [0, 0, 0]]
    row(h[0] < 1.6 and h[1] > 1.5 and h[2] < 0.9 and h[3] < -0.9 and h[4] > 0.99 and h[6] == 0, f"a mala salta do balcão, faz a curva e fica na mão ESQUERDA, em pé ({h[:5]})")
    row(h[5] == ["MALA RARA"] and near(get("segue"), h[2], 0.05), f"quem ganhou lê o nome uma vez, e ela segue a mão ({h[5]})")
    row(get("entrega") == [1, ["O Zé vai abrir! Fica pronta em 2:00:00"]] and get("entregou") is True, f"chegou em casa: ela pula da mão para a porta, e o aviso diz em quanto tempo abre ({get('entrega')})")
    row(get("cheia") == ["A bancada do Zé está cheia. A mala ficou de fora!"], f"não coube: um aviso; sem mala, nenhum ({get('cheia')})")
    row(get("espera") == [True, True] and (get("depois") or 9) < 0.9, f"com a cena do roubo no corpo ela espera, e depois vai para a mão ({get('espera')}, {get('depois')})")
    c = get("chao") or [9, 9]
    row((get("outro") or 9) < 1.8 and c[0] < 2.6 and abs(c[1]) < 0.15 and get("limpo") == 0, f"a dos outros também se vê (até no boneco R6); no chão, em pé do lado do malote ({c}); e nada sobra")
    # os avisos
    e = get("etiqueta") or [""]
    row(re.fullmatch(r"MALA 1:0[12]:\d\d", e[0] or "") is not None and e[1:] == [True, 0], f"trancada: só o tempo na foto da base, sem aviso ({e})")
    row(get("temNoite") is True and get("noite") == [0, True, "MALA PRONTA!"] and get("linha") == ["O Zé destrancou: MALA RARA!", 20, 50] and get("umaVez") == 0, f"com o cofre da noite esperando, é a linha do cartão dele que conta, e só ela ({get('linha')})")
    row(get("aviso") == ["O Zé destrancou: MALA ÉPICA! Abra em casa."] and get("apaga") == [True, 1] and get("apagou") is False, f"destrancou com a pessoa jogando: um aviso e o \"!\" na Base, que apaga quando não sobra mala pronta ({get('aviso')})")
    row(get("painel") == [True] and get("fecha") is True and get("abriu") == [True, False, True, 1], f"o botão da bancada abre o painel, andar para longe fecha, e o ABRIR! começa a cena ({get('abriu')})")
    row(not get("erros"), f"nenhum erro na Saída {(get('erros') or [''])[:4]}")
    return lines, bad[0]


ICONS = sorted(f[:-4] for f in os.listdir(os.path.join(os.path.dirname(game_check.SRC), "art", "icons")) if re.match(r"(mala|achado)_", f))


def screen_script():
    screens_check.MODULES = screens_check.with_needs(screens_check.MODULES + ("Malas",))
    plain = screens_check.client_source

    def source(name):
        text = plain(name)
        if name == "MalaScene":  # quem abre é o servidor: aqui ninguém abre
            text = screens_check.swap(text, "ReplicatedStorage.Remotes.Malas:InvokeServer(slot)", "_G.Tela.Malas(slot)", name)
        return text

    screens_check.client_source = source
    return screens_check.build_script("local MALA_ICONS = { " + ", ".join(f'"{n}"' for n in ICONS) + " }\n" + SCREEN)


SCREEN = r"""
local ok, err = xpcall(function()
	_G.Tela.RunService.PreRender, _G.Tela.RunService.PreSimulation = step, signal()
	for _, name in MALA_ICONS do -- desenhados e ainda não enviados ao Roblox: só neste teste, um ID de mentira
		AssetIds[name] = "estudo://" .. name
		images["estudo://" .. name] = name
	end
	images[""] = nil
	local Rules, Panel, Malas = require(Shared.MalaRules), require(Client.MalaPanel), require(Client.Malas)
	local mine = snapshot({ Malas = { Worth = { Comum = 480, Rara = 1440, Epica = 3840, Lendaria = 9600 } } })
	Malas.SetSnapshot(mine)
	local function bench(list, found)
		local state = { List = {}, Dry = 0, Given = 2, Found = {} }
		for slot = 1, 3 do
			local one = list[slot]
			if one then table.insert(state.List, { Slot = slot, Kind = one[1], Ready = math.floor(Workspace:GetServerTimeNow() + one[2]) }) end
		end
		for _, id in found or {} do state.Found[id] = true end
		plot:SetAttribute("Owner", 1)
		plot:SetAttribute("Malas", Rules.Encode(state))
	end
	local function words(name) -- os textos de um pedaço, na ordem em que foram postos
		local list, o = {}, find(name)
		for _, d in if o then o:GetDescendants() else {} do
			if (d:IsA("TextLabel") or d:IsA("TextButton")) and d.Text ~= "" then table.insert(list, d.Text) end
		end
		return list
	end
	Locale.Set("pt")
	local opened = {}
	local function open(slot) table.insert(opened, slot) end
	local SOME, ALL = { "MeiaDaSorte", "PatoReal", "ChuleEngarrafado" }, {}
	for _, f in Config.Malas.Finds do table.insert(ALL, f.Id) end
	local full = { { "Comum", -60 }, { "Rara", 6130 }, { "Lendaria", 40080 } }

	-- 1) o que cada lugar diz; tocar num achado conta o que é
	bench(full, SOME)
	Panel.Open(mine, open)
	settle()
	r.places = { words("Place1"), words("Place2"), words("Place3") }
	r.finds = { find("Finds").Text, words("About") }
	tap("PatoReal")
	r.duck = words("About")
	tap("CoxinhaDeDiamante")
	r.missing = words("About")
	-- 2) o mesmo State não refaz nada; a mala que destranca com o painel aberto ganha o botão; ABRIR! fecha e pede o lugar certo
	local keep = find("Place2"):FindFirstChild("Cash")
	Panel.Update(mine)
	r.same = keep ~= nil and find("Place2"):FindFirstChild("Cash") == keep
	bench({ { "Comum", -60 }, { "Rara", 2 }, { "Lendaria", 40080 } }, SOME)
	Panel.Update(mine)
	r.turn = { find("Open") ~= nil }
	task.wait(4.5)
	r.turn[2] = find("Open") ~= nil
	press[find("Open")]()
	settle()
	r.opened = { opened[1], #opened, Panel.Shown() }
	-- 3) as fotos
	local VIEWS = { pc = { 1280, 720, "pt" }, pc_en = { 1280, 720, "en" }, celular = { 750, 381, "pt" }, celular_en = { 750, 381, "en" }, empe = { 390, 844, "pt" }, empe_en = { 390, 844, "en" }, tablet = { 1375, 1032, "pt" } }
	local STATES = { cheia = { full, SOME }, vaga = { { [2] = { "Epica", -5 } }, {} }, vazia = { {}, {} }, todos = { { { "Epica", 20000 }, { "Lendaria", -5 }, { "Rara", 100 } }, ALL } }
	for name, v in VIEWS do
		view = Vector2.new(v[1], v[2])
		Locale.Set(v[3])
		for what, s in STATES do
			if what == "cheia" or (v[3] == "pt" and name ~= "tablet") then
				bench(s[1], s[2])
				Panel.Open(mine, open)
				task.wait(1.2)
				shot(name .. "_" .. what)
				PanelKit.CloseCurrent()
				settle()
			end
		end
	end
	-- 4) a linha no cartão do cofre da noite
	local formulas = require(Shared.Formulas)
	_G.Tela.NightVault = { InvokeServer = function() return true, 1 end }
	player:SetAttribute("Tutorial", 6)
	player:SetAttribute("LessMotion", true)
	r.note = {}
	for name, v in { pc_noite = VIEWS.pc, celular_noite = VIEWS.celular, empe_noite = VIEWS.empe } do
		view = Vector2.new(v[1], v[2])
		Locale.Set(v[3])
		bench(if name == "pc_noite" then { { "Comum", -60 }, { "Lendaria", -60 } } else { { "Rara", -60 } }, SOME)
		local copy = Client.NightCard:Clone()
		copy.Parent = Client
		local one = require(copy)
		one.Extra = Malas.NightNote
		one.SetSnapshot(snapshot({ Farm = 6, House = 3, Night = { Money = math.floor(formulas.FarmIncome(6) * 1440), Away = 8 * 3600 } }))
		local limit = os.clock() + 8
		while os.clock() < limit and not find("Primary") do task.wait() end
		r.note[name] = words("MalaNote")
		shot(name)
		PanelKit.CloseCurrent()
		settle()
	end
	player:SetAttribute("LessMotion", nil)
	-- 5) o "!" no botão da Base e o tempo na foto "Minha base" do mural
	view = Vector2.new(1280, 720)
	Locale.Set("pt")
	bench(full, SOME)
	r.tag = Malas.Tag()
	bench({ { "Rara", 6130 } }, SOME)
	r.tag2 = Malas.Tag()
	bench({}, SOME)
	r.tag3 = Malas.Tag() == nil
	bench({ { "Rara", 6130 } }, SOME)
	r.phone = { pcall(function()
		local Phone = require(Client.PhonePanel)
		Phone.BaseTag = Malas.Tag
		Phone.Update(mine)
		Phone.Toggle()
		task.wait(1)
		press[find("Tiles").Map.Zone0]() -- a Minha base fica na praça
		task.wait(0.5)
		shot("pc_mural")
		Phone.Toggle()
		settle()
	end) }
	r.hud = { pcall(function()
		local Hud = require(Client.Hud)
		for k, v in { MaxStamina = 100, Stamina = 100, BaseWalkSpeed = 20.8 } do body:SetAttribute(k, v) end
		player.CharacterAdded = signal()
		local hudGui = Instance.new("ScreenGui")
		hudGui.Name, hudGui.Parent = "AvenidaHud", playerGui
		Hud.Mount(hudGui)
		Hud.Update(snapshot({ Wallet = 5 }))
		task.wait(0.2)
		local function lit() return (Hud.Waiting().Base or 0) > 0 and hudGui.Left.Menu:FindFirstChild("Badge", true).Visible end -- conta no ladrilho da BASE e acende a bolinha do MENU
		r.badge = { lit() }
		Hud.News(true)
		out.shots.pc_topo = { w = 1280, h = 720, lang = "pt", tree = round(dump(hudGui)) }
		r.badge[2] = lit()
		Hud.News(false)
		r.badge[3] = lit()
	end) }
	r.left = #panels:GetChildren()
end, function(e) return debug.traceback(tostring(e), 2) end)
r.err = if ok then nil else tostring(err)
task.wait(0.2)
return answer_(out)
"""


def check_screen(result):
    lines, bad, row = rows("tela")
    get = result["r"].get
    row(not get("err"), f"o painel monta em tudo, sem erro {get('err') or ''}")
    one, two, three = get("places") or [[], [], []]
    row("ABRIR!" in one and "$480" in one and "15%" in " ".join(one), f"a que já destrancou: o que tem dentro e o ABRIR! ({one})")
    row(any("1:42:" in t for t in two), f"a que falta: o tempo ({two})")
    row(any("11:0" in t for t in three) and "100%" in " ".join(three), f"a de ouro: o achado é certo ({three})")
    row(get("duck") != get("missing") and len(get("duck") or []) == 2 and len(get("missing") or []) == 2, f"tocar num achado conta o que é; no que falta, de onde ele vem ({get('finds')}, {get('duck')}, {get('missing')})")
    row(get("same") is True and get("turn") == [False, True], f"um State igual não refaz nada; destrancou com o painel aberto, o botão aparece ({get('same')}, {get('turn')})")
    row(get("opened") == [2, 1, False], f"o ABRIR! fecha o painel e pede o lugar certo, uma vez ({get('opened')})")
    note = get("note") or {}
    row(len(note) == 3 and all(note.values()), f"a linha das malas no cartão da noite ({note})")
    row(get("tag") and "1:42:" in (get("tag2") or "") and get("tag3") is True, f"a etiqueta da Minha base ({get('tag')}, {get('tag2')})")
    row((get("phone") or [False])[0] is True, f"o mural abre com a etiqueta ({get('phone')})")
    row((get("hud") or [False])[0] is True and get("badge") == [False, True, False], f"a novidade da Base acende a bolinha do MENU e apaga ({get('hud')}, {get('badge')})")
    row(get("left") == 0, f"nada sobra na tela ({get('left')})")
    sliced, tight = screens_check.skin_fit(result.get("shots") or {})
    row(sliced > 60 and not tight, f"as bordas do kit cabem em tudo ({sliced} imagens; apertadas: {tight[:6]})")
    row(not result["logs"], f"o Output fica sem erro nem aviso {result['logs'][:3]}")
    return lines, bad[0]


def main():
    parts = [("do servidor", server_script, check_server, "--servidor"), ("do mundo", world_script, check_world, "--mundo"), ("da tela", screen_script, check_screen, "--tela")]
    only = [p for p in parts if p[3] in sys.argv] or parts
    if "--script" in sys.argv:
        for _, script, _, _ in only:
            print(script())
        return 0
    lines, bad = [], 0
    for name, script, judge, _ in only:
        one = game_check.run_one(name, script(), "240s")
        if one is None:
            return 1
        more, worse = judge(one)
        lines, bad = lines + more, bad + worse
        if one.get("shots") and "--dump" in sys.argv:
            with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
                json.dump(one, f, ensure_ascii=False)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
