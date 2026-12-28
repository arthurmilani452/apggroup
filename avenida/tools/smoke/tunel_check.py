#!/usr/bin/env python3
"""
Confere o túnel da casa (Config.Tunnel) num servidor do Roblox de verdade (Open Cloud, Luau Execution), em três corridas.

    python3 avenida/tools/smoke/tunel_check.py                  # as três
    python3 avenida/tools/smoke/tunel_check.py --servidor       # a obra, a cobrança, a viagem e as recusas: Home, Plots, Escape, Carry e Economy de verdade
    python3 avenida/tools/smoke/tunel_check.py --mundo          # o alçapão vivo e a cena da viagem, num corpo R15
    python3 avenida/tools/smoke/tunel_check.py --tela           # o mapa das linhas em sete telas, a linha do cartão da noite e o "!" da Base
    python3 avenida/tools/smoke/tunel_check.py --dump <a.json>  # também grava a árvore das telas, para o estudo de composição
    python3 avenida/tools/smoke/tunel_check.py --script         # só escreve os scripts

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

REMOTE = 'ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Tunnel", 20) :: any'


def rows(title):
    lines, bad = [], [0]

    def row(ok, text):
        bad[0] += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + f"{title}: " + text)

    return lines, bad, row


# ------------------------------------------------------------------ o servidor

def server_script():
    casa_check.WANTED = casa_check.WANTED + tuple(n for n in ("Escape", "Tunnel") if n not in casa_check.WANTED)
    names = ", ".join(json.dumps(s) for s in casa_check.systems())
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(casa_check.game_sources()),
        f"local SYSTEMS = {{ {names} }}",
        casa_check.HOOK, game_check.default_data(), casa_check.HEAD, casa_check.BODY, SERVER, casa_check.TAIL,
    ])


SERVER = r"""
	local Tunnel, Escape, TR, T = Registry.Tunnel, Registry.Escape, require(Shared.TunnelRules), Config.Tunnel
	local sent, saves, rides, ends = {}, {}, {}, {}
	Registry.Remotes.State = { FireClient = function(_, who, snapshot) sent[who] = snapshot end }
	Registry.Remotes.Event = {
		FireClient = function(_, who, kind, data) if kind == "TunnelEnd" then table.insert(ends, { who.Name, data.Stop, data.Arrived }) end end,
		FireAllClients = function(_, kind, data) if kind == "TunnelRide" then table.insert(rides, data) end end,
	}
	Registry.Data.Save = function(p) -- como o Data de verdade: a foto do save é tirada antes de qualquer espera
		table.insert(saves, { Wallet = p.profile.Data.Wallet, Level = p.profile.Data.Tunnel.Level, Digging = p.profile.Data.Tunnel.Digging })
		task.wait(0.1)
	end
	local ana, beto = fake("Ana", { House = 3, Wallet = 1e6 }), fake("Beto", { House = 1, Wallet = 1e6 })
	local a, b = Plots.Assign(ana), Plots.Assign(beto)
	for _, p in { ana, beto } do p.profile.CanSave, p.profile.Final = true, false end
	for _, k in { "Stamina", "MaxStamina" } do ana.Character:SetAttribute(k, 1e6) end -- um soco não a derruba
	local d, plot = ana.profile.Data, Plots.Models()[a]
	local HL = L.Tunnel
	local function hatchOf(i) return hallOf(i) * CFrame.new(HL.X, 0, HL.Z) * CFrame.Angles(0, math.rad(HL.Yaw), 0) end
	local function put(p, cf) -- o jogo leva a pessoa: a conta do teleporte recomeça dali
		local from = rootOf(p).Position
		rootOf(p).Anchored = true
		pivot(p, cf)
		Carry.Shift(p, rootOf(p).Position - from)
	end
	local function atHatch(p, i) put(p, hatchOf(i) * CFrame.new(0, standing(p), 3.6)) end
	local function ask(fn, ...) task.wait(0.4) return { fn(...) } end -- 3 pedidos por segundo
	local function point(i) return Workspace.Homes["Home" .. i]:FindFirstChild("TunnelPoint") end

	-- 1) o botão: só na casa de tijolo, só do dono, na frente do alçapão; e ele nasce quando a casa sobe
	local one = waitFor(function() return point(a) ~= nil end, 3) and point(a):FindFirstChild("TunnelPrompt")
	local spot = one and hatchOf(a):PointToObjectSpace(point(a).Position)
	r.point = one and { one:GetAttribute("For"), one:GetAttribute("PlotIndex") == a, one:GetAttribute("ObjectKey"), (spot - Vector3.new(0, T.PromptAt[1], T.PromptAt[2])).Magnitude < 0.05, point(a).CanCollide or point(a).CanQuery }
	local empty = 0
	for i in Plots.Models() do empty += if i ~= a and point(i) == nil then 1 else 0 end
	r.empty = empty
	-- 2) a tampa de cada parada, na zona certa e perto do meio dela
	r.mouths = {}
	for n, def in T.Stops do
		local mouth = Tunnel.Mouth(n)
		r.mouths[n] = mouth and { math.round(mouth.Position.X * 10) / 10, math.round(math.abs(mouth.Position.X - TR.Middle(def.Zone)) * 10) / 10, math.round(math.abs(mouth.Position.Z) * 10) / 10 } or "sem tampa"
	end

	-- 3) cavar: da rua, do outro lado da sala, na casa do outro, com a casa pequena: nada
	put(ana, CFrame.new(0, 3.2, -60))
	r.street = { ask(Tunnel.Dig, ana, 1), ask(Tunnel.Ride, ana, 1) }
	goIn(ana, a, "EnterPrompt")
	put(ana, hallOf(a) * CFrame.new(-18, standing(ana), -20))
	r.far = { ask(Tunnel.Dig, ana, 1), sees(ana, one) }
	put(ana, hallOf(a) * CFrame.new(0, standing(ana), -5))
	r.way = walk(ana, hallOf(a), { 4, -6.4 }) or "livre"
	r.over = walk(ana, hallOf(a), { 11, -6.4 }) or "livre" -- o alçapão não segura ninguém
	atHatch(ana, a)
	r.sees = { sees(ana, one), sees(beto, one) }
	goIn(beto, b, "EnterPrompt")
	atHatch(beto, b)
	r.small = { ask(Tunnel.Dig, beto, 1), beto.profile.Data.Wallet }
	-- a casa do Beto sobe: o alçapão aparece lá também
	beto.profile.Data.House = 3
	Plots.Rebuild(beto)
	r.grown = waitFor(function() return point(b) ~= nil end, 4)

	-- 4) a compra: lixo não compra; vinte pedidos juntos, um pagamento, uma gravação, com a obra e a carteira na mesma
	r.junk = {}
	for _, stop in { 2, 0, 7, 1.5, -1, 0 / 0, "1", {} } do table.insert(r.junk, ask(Tunnel.Dig, ana, stop)[1]) end
	table.insert(r.junk, ask(Tunnel.Dig, ana, nil)[1])
	r.untouched = { d.Wallet, #saves, d.Tunnel.Digging }
	task.wait(1.1)
	local good = 0
	local start = os.time()
	for _ = 1, 20 do task.spawn(function() if Tunnel.Dig(ana, 1) then good += 1 end end) end
	for _ = 1, 4 do task.wait(0.4) if Tunnel.Dig(ana, 1) then good += 1 end end
	r.buy = { good, d.Wallet, #saves, saves[1] and saves[1].Wallet, saves[1] and saves[1].Digging == d.Tunnel.Digging, math.abs(d.Tunnel.Digging - start - 300) <= 1, plot:GetAttribute("Tunnel") == TR.Encode(d.Tunnel) }
	r.told = { sent[ana] and sent[ana].Tunnel and sent[ana].Tunnel.Digging == d.Tunnel.Digging, sent[ana] and sent[ana].Tunnel and sent[ana].Tunnel.Saves }
	r.wait = { ask(Tunnel.Ride, ana, 1), ask(Tunnel.Dig, ana, 2) }
	-- a hora chegou, com ela fora ou dentro do jogo: já leva, e um pedido atrasado não paga a seguinte
	d.Tunnel.Digging = os.time() - 1
	r.late = { ask(Tunnel.Dig, ana, 1), d.Wallet }
	r.seen = { ask(Tunnel.Seen, ana)[1], d.Tunnel.Level, d.Tunnel.Digging, ask(Tunnel.Seen, ana)[1] }

	-- 5) as recusas da viagem, com os sistemas de verdade
	local function still() return Home.InsideOf(ana) == a and not Escape.IsHidden(ana) and (rootOf(ana).Position - hatchOf(a).Position).Magnitude < 7 end
	local function refused(...) local got = ask(Tunnel.Ride, ana, 1) return { got[1], got[2], still(), ... } end
	d.Tunnel = { Level = 6, Digging = 0 }
	r.no = {}
	ana.Character:SetAttribute("Mala", "Comum") -- a mala vem com o malote; sozinha também não passa
	r.no.mala = refused()
	ana.Character:SetAttribute("Mala", nil)
	ana.attrs.Chased = true
	r.no.police = refused()
	ana.attrs.Chased = nil
	ana.attrs.Jailed = true
	r.no.jail = refused()
	ana.attrs.Jailed = nil
	for name, fn in { Race = "IsRacing", Wheel = "IsRiding", Zipline = "IsRiding" } do
		local was = Registry[name]
		Registry[name] = { [fn] = function() return true end }
		r.no[name] = refused()
		Registry[name] = was
	end
	ana.Character:SetAttribute("Knocked", true)
	r.no.floor = refused()
	ana.Character:SetAttribute("Knocked", nil)
	-- o malote de verdade: pego na rua e levado para dentro no mesmo instante, antes de o jogo o entregar
	task.wait(0.4)
	r.gave = Carry.Give(ana, { Kind = "shop", Amount = 60, ShopId = "Pastelaria" })
	r.no.bag = { Tunnel.Ride(ana, 1) }
	table.insert(r.no.bag, not Escape.IsHidden(ana))
	Carry.Drop(ana, "police")
	-- dentro da casa do Beto, no alçapão dele: nem viaja nem cava
	local realInside = Home.InsideOf
	atHatch(ana, b)
	Home.InsideOf = function(p) return if p == ana then b else realInside(p) end
	r.no.other = { ask(Tunnel.Ride, ana, 1), ask(Tunnel.Dig, ana, 1), Escape.IsHidden(ana) }
	Home.InsideOf = realInside
	goIn(ana, a, "EnterPrompt")

	-- 6) a viagem: vinte pedidos juntos, um vai; some, aparece na tampa certa, em pé, fora do salão, e 3 s ninguém bate nela
	local function ride(stop)
		atHatch(ana, a)
		rootOf(ana).Anchored = false
		return Tunnel.Ride(ana, stop)
	end
	task.wait(1.1)
	local gone = 0
	atHatch(ana, a)
	rootOf(ana).Anchored = false
	local t0 = os.clock()
	for _ = 1, 20 do task.spawn(function() if Tunnel.Ride(ana, 2) then gone += 1 end end) end
	local hidden, unseen = Escape.IsHidden(ana), 0
	for _, part in ana.Character:GetDescendants() do if (part:IsA("BasePart") or part:IsA("Decal")) and part.Transparency < 1 then unseen += 1 end end
	local hit = Combat.DamagePlayer(ana, 5, nil)
	local moved = waitFor(function() return ana.attrs.HomeIn == nil end, 4) and os.clock() - t0
	waitFor(function() return not Escape.IsHidden(ana) end, 5)
	local took = os.clock() - t0
	local mouth, at_ = Tunnel.Mouth(2), rootOf(ana).Position
	local flat = Vector3.new(at_.X - mouth.Position.X, 0, at_.Z - mouth.Position.Z).Magnitude
	local safe = Combat.DamagePlayer(ana, 5, nil)
	rootOf(ana).Anchored = true
	r.trip = { gone, hidden, unseen, hit, moved, took, flat, at_.Y - standing(ana) - mouth.Position.Y, Home.InsideOf(ana) == nil, safe }
	r.notice = { #rides, rides[1] and rides[1].Stop, rides[1] and rides[1].Plot == a, rides[1] and rides[1].Seconds, rides[1] and rides[1].To ~= nil and (rides[1].To - mouth.Position).Magnitude < 1, ends[1] }
	r.oneway = ask(Tunnel.Ride, ana, 1) -- da rua não se volta
	-- ela volta a pé (aqui, de teleporte) e quer ir de novo: os 20 s
	goIn(ana, a, "EnterPrompt")
	atHatch(ana, a)
	r.rest = ask(Tunnel.Ride, ana, 2)
	r.restShown = sent[ana] and sent[ana].Tunnel and sent[ana].Tunnel.Wait
	waitFor(function() return os.clock() - t0 > took + T.Safe + 0.4 end, 6)
	r.unsafe = Combat.DamagePlayer(ana, 5, nil)
	-- as outras cinco paradas
	T.Rest = 0
	Tunnel.OnPlayerRemoving(ana) -- a espera de antes sai da memória
	r.all = {}
	for _, stop in { 1, 3, 4, 5, 6 } do
		if Home.InsideOf(ana) ~= a then goIn(ana, a, "EnterPrompt") end
		task.wait(0.4)
		local ok_, why = ride(stop)
		waitFor(function() return not Escape.IsHidden(ana) end, 5)
		rootOf(ana).Anchored = true
		local to, now = Tunnel.Mouth(stop).Position, rootOf(ana).Position
		r.all[tostring(stop)] = { if ok_ then true else why or false, Vector3.new(now.X - to.X, 0, now.Z - to.Z).Magnitude < 0.6, math.round((now.Y - standing(ana) - to.Y) * 100) / 100, Home.InsideOf(ana) == nil }
	end

	-- 7) no meio do caminho a polícia o acha: volta para o alçapão, e a tela sabe
	goIn(ana, a, "EnterPrompt")
	task.wait(0.4)
	table.clear(ends)
	r.back = { ride(3) }
	task.wait(1)
	ana.attrs.Chased = true
	waitFor(function() return not Escape.IsHidden(ana) end, 5)
	rootOf(ana).Anchored = true
	r.back = { r.back[1], Home.InsideOf(ana) == a, (rootOf(ana).Position - (hatchOf(a) * CFrame.new(0, standing(ana), 3.6)).Position).Magnitude < 1, ends[1], noted("Ana TUNNEL_BACK") }
	ana.attrs.Chased = nil

	-- 8) o save que não grava, o antigo e o estragado; e quem sai leva a obra
	atHatch(ana, a)
	ana.profile.CanSave = false
	d.Wallet, d.Tunnel = 1e9, { Level = 0, Digging = 0 }
	r.locked = { ask(Tunnel.Dig, ana, 1)[1], d.Wallet }
	ana.profile.CanSave = true
	d.Tunnel = nil
	r.old = { Tunnel.State(ana) ~= nil, ask(Tunnel.Dig, ana, 1)[1], d.Tunnel and d.Tunnel.Level }
	d.Tunnel = { Level = "x", Digging = 0 / 0 }
	r.broken = { Tunnel.State(ana).Level, ask(Tunnel.Dig, ana, 1)[1] }
	Plots.Release(ana)
	r.gone = plot:GetAttribute("Tunnel")
	-- o terreno passa para alguém de casa pequena: o alçapão some
	local caio = fake("Caio", { House = 1 })
	r.closed = Plots.Assign(caio) == a and waitFor(function() return point(a) == nil end, 3)
"""


def check_server(result):
    lines, bad, row = rows("servidor")
    get = result["r"].get
    row(all(i["ok"] for i in result["inits"]), f"os sistemas ligam ({[i for i in result['inits'] if not i['ok']] or len(result['inits'])})")
    row(not get("err"), f"tudo roda sem erro {get('err') or ''}")
    row(get("point") == ["Owner", True, "TUNNEL_HATCH", True, False] and get("empty") == 6 and get("grown") is True, f"o botão do alçapão só na casa de tijolo, só do dono, e nasce quando a casa sobe ({get('point')}, {get('empty')} sem, {get('grown')})")
    m = get("mouths") or []
    row(len(m) == 6 and all(isinstance(x, list) and x[1] <= 60 and x[2] <= 30 for x in m), f"cada parada tem uma tampa na zona dela, perto do meio (x, distância do meio, z: {m})")
    s = get("street") or [[None] * 2] * 2
    row(s == [[False, "TUNNEL_NOT_YOURS"]] * 2 and get("far") == [[False, "TUNNEL_FAR"], False], f"da rua e do outro lado da sala não se cava nem viaja ({s}, {get('far')})")
    row(get("way") == "livre" and get("over") == "livre" and get("sees") == [True, False], f"da entrada se chega ao alçapão, passa-se por cima, e só o dono vê o botão ({get('way')}, {get('over')}, {get('sees')})")
    row(get("small") == [[False, "TUNNEL_HOUSE"], 1000000], f"casa pequena: não cava nem cobra ({get('small')})")
    row(get("junk") == [False] * 9 and get("untouched") == [1000000, 0, 0], f"pedido torto ou fora da ordem: nada ({get('untouched')})")
    row(get("buy") == [1, 850000, 1, 850000, True, True, True], f"vinte e quatro pedidos: um pagamento, uma gravação, a obra e a carteira juntas ({get('buy')})")
    t = get("told") or [False, []]
    row(t[0] is True and len(t[1] or []) == 6 and t[1] == sorted(t[1]) and t[1][0] > 0, f"o State diz a hora e quantos segundos cada parada poupa ({t})")
    row(get("wait") == [[False, "TUNNEL_CLOSED"], [False, "TUNNEL_DIGGING"]], f"cavando: ainda não leva, e não começa outra ({get('wait')})")
    row(get("late") == [[False, "TUNNEL_ORDER"], 850000] and get("seen") == [1, 1, 0], f"pronta: o pedido atrasado não paga a seguinte, e ver o mapa inaugura uma vez ({get('late')}, {get('seen')})")
    no = get("no") or {}
    row(no.get("bag") == [False, "TUNNEL_BAG", True] and get("gave") is True, f"com o malote nas costas não viaja ({no.get('bag')})")
    row(no.get("mala") == [False, "TUNNEL_BAG", True], f"com a mala na mão não viaja ({no.get('mala')})")
    row(no.get("police") == [False, "TUNNEL_CHASED", True], f"com a polícia atrás não viaja ({no.get('police')})")
    row(no.get("other") == [[False, "TUNNEL_NOT_YOURS"], [False, "TUNNEL_NOT_YOURS"], False], f"da casa dos outros não viaja nem cava ({no.get('other')})")
    row(all(no.get(k) == [False, "TUNNEL_NOT_NOW", True] for k in ("jail", "Race", "Wheel", "Zipline", "floor")), f"preso, no chão, na corrida, na roda ou na tirolesa: não ({ {k: no.get(k) for k in ('jail', 'Race', 'Wheel', 'Zipline', 'floor')} })")
    v = get("trip") or [0] * 10
    row(v[0] == 1 and v[1] is True and v[2] == 0 and v[3] is False, f"vinte pedidos juntos, uma viagem; ela some por inteiro e ninguém a acerta no caminho ({v[:4]})")
    row(isinstance(v[4], (int, float)) and 2.0 <= v[4] <= 2.45 and 2.5 <= v[5] <= 3.1, f"sai do salão aos 2,1 s e aparece aos 2,6 s ({v[4]}, {v[5]})")
    row(v[6] < 0.6 and -0.3 < v[7] < 0.6 and v[8] is True and v[9] is False and get("unsafe") is True, f"em pé na tampa da Praia, fora do salão, e por 3 s ninguém bate nela ({v[6:]}, depois: {get('unsafe')})")
    row(get("notice") == [1, 2, True, 2.6, True, ["Ana", 2, True]], f"as telas são avisadas uma vez, e a dela sabe que chegou ({get('notice')})")
    row(get("oneway") == [False, "TUNNEL_NOT_YOURS"] and get("rest") == [False, "TUNNEL_WAIT"] and 0 < (get("restShown") or 0) <= 20, f"só ida; e a próxima espera 20 s ({get('oneway')}, {get('rest')}, {get('restShown')})")
    a = get("all") or {}
    row(len(a) == 5 and all(x[0] is True and x[1] is True and -0.3 < x[2] < 0.6 and x[3] is True for x in a.values()), f"as outras cinco paradas ({a})")
    row(get("back") == [True, True, True, ["Ana", 3, False], True], f"a polícia o acha no meio do caminho: volta para o alçapão ({get('back')})")
    row(get("locked") == [False, 1e9] and get("old") == [True, True, 0] and get("broken") == [0, True], f"save que não grava não vende; o antigo e o estragado seguem jogando ({get('locked')}, {get('old')}, {get('broken')})")
    row(get("gone") is None and get("closed") is True, f"quem sai leva a obra, e quem chega com a casa pequena não herda o alçapão ({get('gone')}, {get('closed')})")
    errors = [q["text"][:240] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Home|Plots|Tunnel|Escape|Carry|Economy|Combat|PlotBuilder)\]", q["text"])]
    row(not errors, f"nenhum erro na Saída {errors[:4] if errors else ''}")
    return lines, bad[0]


# ------------------------------------------------------------------ o mundo

def world_source(name, plain=casa_cena_check.client_source):
    """O texto de um módulo da tela, com os dublês: o "servidor" do túnel é o do teste."""
    text = plain(name)
    if name == "PanelKit":
        text = screens_check.swap(text, 'ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Buy") :: RemoteFunction', "_G.Tela.Buy :: any", name)
    if name == "MalaScene":
        text = screens_check.swap(text, "ReplicatedStorage.Remotes.Malas:InvokeServer(slot)", "_G.Tela.Malas(slot)", name)
    if name == "Tunnel":
        text = screens_check.swap(text, REMOTE, "_G.Tela.Tunnel :: any", name)
    return text


def world_script():
    casa_cena_check.CLIENTS = screens_check.with_needs(casa_cena_check.CLIENTS + ("Malas", "Tunnel"))
    casa_cena_check.client_source = world_source
    _, game, clients = casa_cena_check.sources()
    shared = [(n, casa_cena_check.slim(t)) for n, t in screens_check.shared_sources()]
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
local TR, Pose, Locale = require(Shared.TunnelRules), require(Shared.TunnelPose), require(Shared.Locale)
local PanelKit = require(Client.PanelKit)
local Hole, Ride, Map, Tunnel = require(Client.TunnelHole), require(Client.TunnelRide), require(Client.TunnelMap), require(Client.Tunnel)
local T = Config.Tunnel
local toasts, news, asked = {}, {}, {}
PanelKit.Init(playerGui, function(text) table.insert(toasts, text) end)
for i = 1, 2 do -- o piso do salão, que no jogo é do servidor
	local slab = Instance.new("Part")
	slab.Name, slab.Anchored, slab.Size, slab.CFrame, slab.Parent = "Slab", true, Vector3.new(60, 2, 54), hall(i) * CFrame.new(0, -1, -22), Workspace
end
local function now() return Workspace:GetServerTimeNow() end
local function put_(level, digging, i) plots[i or 1]:SetAttribute("Tunnel", TR.Encode({ Level = level, Digging = math.floor(digging or 0) })) task.wait(0.25) end
local answer = function() return true end
_G.Tela.Tunnel = { InvokeServer = function(_, what, stop) table.insert(asked, { what, stop }) task.wait(0.1) return answer(what, stop) end }
task.spawn(Tunnel.Start, function(on) table.insert(news, on) end)
local SPOT = CFrame.new(L.Tunnel.X, 0, L.Tunnel.Z) * CFrame.Angles(0, math.rad(L.Tunnel.Yaw), 0) -- o alçapão no salão
local function before(i, z) -- em pé na frente do alçapão, olhando para ele
	local at = hall(i) * SPOT
	local spot = (at * CFrame.new(0, standing, z or 3.6)).Position
	put(CFrame.lookAt(spot, spot + at.LookVector))
	root.AssemblyLinearVelocity = Vector3.zero
end
local function inside(i) put(hall(i) * CFrame.new(0, standing, L.Enter[2])) player:SetAttribute("HomeIn", i) end
local function outside() player:SetAttribute("HomeIn", nil) root.Anchored = true put(base(1) * CFrame.new(0, FLOOR + standing, 30)) end
local function words(b) return { b.Top.Text, b.Low.Text, "#" .. b.Low.TextColor3:ToHex(), "#" .. b.Top.TextColor3:ToHex() } end
local function wall(h) local paper = h.wall:FindFirstChild("Paper") return paper and { paper.Count.Text.Text, paper.Next.Text.Text } or { "", "" } end -- a tábua do mapa, na parede
local function xyz(v) return { math.round(v.X * 100) / 100, math.round(v.Y * 100) / 100, math.round(v.Z * 100) / 100 } end
local function box(rig, label) -- a caixa das peças de um rótulo, no quadro do alçapão
	local low, high = Vector3.one * math.huge, Vector3.one * -math.huge
	for i, part in rig.Parts do
		if not label or rig.Labels[i] == label then
			local at = Hole.Now().Frame:PointToObjectSpace(part.Position)
			low, high = low:Min(at), high:Max(at)
		end
	end
	return low, high
end
local function solids(folder) local n, hard = 0, 0 for _, d in folder:GetDescendants() do if d:IsA("BasePart") then n += 1 if d.CanCollide or d.CanTouch or d.CanQuery or not d.Anchored then hard += 1 end end end return { n, hard } end
local function spots() local list = {} for _, rig in { Hole.Now().tatu, Hole.Now().hatch } do for _, part in rig.Parts do table.insert(list, part.Position) end end return list end
local function moved(a, b) local most = 0 for i, v in a do most = math.max(most, (v - b[i]).Magnitude) end return math.round(most * 1000) / 1000 end
local function stir(time) local a, most, t0 = spots(), 0, os.clock() while os.clock() - t0 < time do task.wait() most = math.max(most, moved(a, spots())) end return most end
local function lamps() local n = 0 for _, d in Hole.Now().Folder:GetDescendants() do if d:IsA("PointLight") and d.Enabled then n += 1 end end return n end

-- 1) o alçapão dentro de casa: cada estado da obra, a placa, o tatu vivo, e nada nascendo por quadro
run("alcapao", function()
	put_(0)
	r.vazio = Hole.Now() == nil and Workspace:FindFirstChild("AvenidaTunel") == nil
	inside(1)
	r.nasceu = untilTrue(function() return Hole.Now() ~= nil end, 4)
	before(1)
	task.wait(0.4)
	local h = Hole.Now()
	r.pecas, r.lugar = solids(h.Folder), (h.Frame.Position - (hall(1) * SPOT).Position).Magnitude
	r.zero = { words(h.sign), (box(h.tatu)).Y }
	local at = hall(1):ToObjectSpace(h.paper.CFrame)
	local low, high = Vector3.one * math.huge, Vector3.one * -math.huge
	for _, part in h.map.Parts do local v = hall(1):PointToObjectSpace(part.Position) low, high = low:Min(v), high:Max(v) end
	r.tabua = { wall(h), xyz(at.Position), xyz(at.LookVector), xyz(low), xyz(high) }
	-- a obra
	put_(2, now() + 6131)
	task.wait(0.3)
	local _, top = box(h.hatch, "Tampa")
	local leaf = h.wall:FindFirstChild("Paper")
	r.cavando = { words(h.sign), words(h.lid), top.Y, stir(2.5) }
	r.tabuaObra = { wall(h), leaf == h.wall:FindFirstChild("Paper") }
	local stop, frames = counter(), 0
	watch = function() frames += 1 end
	task.wait(6.8) -- um ciclo inteiro
	watch = nil
	stop()
	stop, frames = counter(), 0
	watch = function() frames += 1 end
	task.wait(6.8)
	watch = nil
	r.nasce = { stop(), frames }
	r.luzes = lamps()
	player:SetAttribute("LowGfx", true)
	task.wait(0.2)
	r.leve = { lamps(), stir(1) }
	player:SetAttribute("LowGfx", nil)
	player:SetAttribute("LessMotion", true)
	task.wait(0.4)
	r.parado = { stir(1.3), words(h.sign)[2] }
	player:SetAttribute("LessMotion", nil)
	-- pronta, e a linha inteira
	put_(2, now() - 5)
	r.pronta = { words(h.sign), stir(1.2), select(2, box(h.hatch, "Tampa")).Y }
	r.tabuaPronta = wall(h)
	put_(6)
	local cap
	for i, part in h.tatu.Parts do if h.tatu.Labels[i] == "Capacete" and part.Material ~= Enum.Material.Neon then cap = part break end end
	r.cheia = { words(h.sign), h.gold, cap and cap.Reflectance > 0 }
	r.tabuaCheia = wall(h)
	put_(2)
	r.volta = { h.gold, cap and cap.Reflectance == 0, words(h.lid) }
	-- alguém embarca na minha frente (outra pessoa da casa): o tatu abre a tampa e fecha; a minha câmera não sai do lugar
	Tunnel.On("TunnelRide", { UserId = 2, Plot = 1, Stop = 2, Seconds = T.Ride, To = Vector3.zero })
	local high, t0 = 0, os.clock()
	while os.clock() - t0 < 1.4 do task.wait() high = math.max(high, select(2, box(h.hatch, "Tampa")).Y) end
	r.outro = { high, camera.CameraType.Name, words(h.lid)[1] }
	task.wait(1.6)
	r.fechou = { h.trip == nil, select(2, box(h.hatch, "Tampa")).Y }
	-- sair e voltar: o mesmo, sem montar outro
	local folder = h.Folder
	outside()
	r.saiu = { untilTrue(function() return Hole.Now() == nil end, 3), folder.Parent == nil }
	inside(1)
	untilTrue(function() return Hole.Now() ~= nil end, 3)
	r.voltou = { Hole.Now() == h, folder.Parent == Workspace }
	outside()
	untilTrue(function() return Hole.Now() == nil end, 3)
	-- na casa dos outros: a pequena não tem; na de tijolo ele se esconde, e a placa não conta a obra para ladrão
	inside(2)
	task.wait(1)
	r.pequena = Hole.Now() == nil
	outside()
	task.wait(0.3)
	homes.Home2:SetAttribute("Level", 3)
	put_(1, now() + 500, 2)
	inside(2)
	untilTrue(function() return Hole.Now() ~= nil end, 4)
	before(2)
	local peak, begin_ = -99, os.clock()
	while os.clock() - begin_ < 8 do task.wait() peak = math.max(peak, select(2, box(Hole.Now().tatu)).Y) end
	r.visita = { Hole.Now().raid, words(Hole.Now().sign)[2], peak }
	outside()
	untilTrue(function() return Hole.Now() == nil end, 3)
end)
watch = nil

-- 2) a viagem, num corpo R15: o "servidor" some com ele, leva aos 2,1 s e devolve aos 2,6 s (como o Escape.Ride)
local MOUTH = Vector3.new(400, 0.2, -9)
local function hide(on)
	me:SetAttribute("Hidden", on or nil)
	for _, d in me:GetDescendants() do
		if (d:IsA("BasePart") and d ~= root) or d:IsA("Decal") then
			if on then d:SetAttribute("Era", d.Transparency) d.Transparency = 1 else d.Transparency = d:GetAttribute("Era") or 0 end
		end
	end
end
local function scene(stop, opts)
	opts = opts or {}
	local got = {}
	inside(1)
	untilTrue(function() return Hole.Now() ~= nil end, 4)
	before(1, opts.z)
	camera.CameraType = Enum.CameraType.Custom
	camera.CFrame = CFrame.lookAt(root.Position + (hall(1) * SPOT):VectorToWorldSpace(Vector3.new(-5, 6, 10)), root.Position)
	task.wait(0.4)
	if opts.open then opts.open(got) end
	local high = hall(1) * CFrame.new(0, 170, 0)
	local film, most, hud, hard, begin, worst, closest, seen, back, jump, last, slow, frames, sides = 0, 0, false, nil, nil, 0, 99, 0, nil, 0, nil, 0, 0, 0
	local phases, heads = {}, 0
	watch = function(dt)
		local t = os.clock()
		if camera.CameraType == Enum.CameraType.Scriptable then
			film += dt
			frames += 1
			begin = begin or t
			slow = math.max(slow, dt)
			hud = hud or playerGui.AvenidaHud.Enabled
			local rel = high:PointToObjectSpace(camera.CFrame.Position)
			local folder = Workspace:FindFirstChild("AvenidaTunelViagem")
			if folder then
				local n = 0
				for _, d in folder:GetDescendants() do if d:IsA("BasePart") and d.Position.Y < 3000 then n += 1 if d.CanQuery or d.CanTouch or not d.Anchored or d.CanCollide and not d:FindFirstAncestor("Statue") then hard = d.Name end end end -- (o Roblox liga sozinho o tronco de todo boneco; o da cena está preso)
				most = math.max(most, n)
			end
			if math.abs(rel.X) < 14 and math.abs(rel.Y) < 14 then
				phases.tunel = (phases.tunel or 0) + dt
				worst, sides = math.max(worst, math.abs(rel.X)), math.max(sides, rel.Y)
				local head = folder and folder:FindFirstChild("Head", true)
				if head and head.Transparency < 0.5 then
					local on = _G.Tela.Project(camera, head.Position)
					if on.Z > 0 and on.X > 0 and on.X < view.X and on.Y > 0 and on.Y < view.Y then heads += 1 end
					closest = math.min(closest, (head.Position - camera.CFrame.Position).Magnitude)
				end
				seen += 1
			elseif camera.CFrame.Position.Y > 100 then
				phases.salao = (phases.salao or 0) + dt
			else
				phases.rua = (phases.rua or 0) + dt
			end
			last = camera.CFrame
		elseif last and not back then
			back = t
			got.gap = (camera.CFrame.Position - last.Position).Magnitude
			got.swing = math.deg(math.acos(math.clamp(camera.CFrame.LookVector:Dot(last.LookVector), -1, 1)))
		end
	end
	local t0 = os.clock()
	local body = {}
	for _, d in me:GetChildren() do if d:IsA("BasePart") then body[d.Name] = d.CanCollide end end
	hide(true)
	root.Anchored = true
	Tunnel.On("TunnelRide", { UserId = 1, Model = me, Plot = 1, Stop = stop, Seconds = T.Ride, To = MOUTH })
	got.called = os.clock() - t0
	if opts.during then
		opts.during(got, t0)
	else
		task.wait(T.Jump)
		camera.CFrame *= CFrame.identity
		put(CFrame.lookAlong(MOUTH + Vector3.new(0, standing, 0), Vector3.xAxis))
		player:SetAttribute("HomeIn", nil)
		task.wait(T.Ride - T.Jump)
		hide(false)
		Tunnel.On("TunnelEnd", { Stop = stop, Arrived = true })
	end
	got.free = untilTrue(function() return camera.CameraType == Enum.CameraType.Custom and not Cutscenes.Busy() end, 4)
	got.time = os.clock() - t0
	task.wait(1)
	watch = nil
	got.film, got.parts, got.hud, got.hard, got.phases, got.frames, got.slow = film, most, hud, hard, phases, frames, slow
	got.start = begin and begin - t0
	got.wall, got.roof, got.head, got.seen = worst, sides, closest, if seen > 0 then heads / seen else 0
	got.fov, got.huds = camera.FieldOfView, { playerGui.AvenidaHud.Enabled, playerGui.AvenidaRoute.Enabled }
	got.left = { Workspace:FindFirstChild("AvenidaTunelViagem") ~= nil, playerGui:FindFirstChild("AvenidaCinema") ~= nil, playerGui:FindFirstChild("AvenidaTunelCorte") ~= nil, Scene.Quiet }
	got.body = true
	for _, d in me:GetChildren() do if d:IsA("BasePart") and (body[d.Name] ~= d.CanCollide or d ~= root and d.Transparency > 0.9 and (d:GetAttribute("Era") or 0) < 0.9) then got.body = d.Name end end
	return got
end
put_(3)
run("viagem", function() r.viagem = scene(2) end)
watch = nil
run("ouro", function() -- a linha completa: o carrinho dourado; e de longe, na beira do alcance
	outside() put_(6) task.wait(0.3)
	r.ouro = scene(6, { z = 7.5, open = function(got) Ride.Prepare() got.cart = nil end })
	put_(3)
end)
watch = nil
run("leve", function()
	outside() task.wait(0.3)
	player:SetAttribute("LowGfx", true)
	r.viagemLeve = scene(3)
	player:SetAttribute("LowGfx", nil)
end)
watch = nil
player:SetAttribute("LowGfx", nil)
run("calma", function() -- menos movimento: um corte com a placa da parada
	outside() task.wait(0.3)
	player:SetAttribute("LessMotion", true)
	r.calma = scene(4, { during = function(got, t0)
		task.wait(0.5)
		local cut = playerGui:FindFirstChild("AvenidaTunelCorte")
		got.sign = cut and { cut.Earth.Ring.Band.Stop.Text, cut.Earth.Ring.Visible, cut.Earth.BackgroundTransparency < 0.05 }
		task.wait(T.Jump - 0.5)
		put(CFrame.lookAlong(MOUTH + Vector3.new(0, standing, 0), Vector3.xAxis))
		player:SetAttribute("HomeIn", nil)
		task.wait(T.Ride - T.Jump)
		hide(false)
		Tunnel.On("TunnelEnd", { Stop = 4, Arrived = true })
		task.wait(0.5)
	end })
	player:SetAttribute("LessMotion", nil)
end)
watch = nil
player:SetAttribute("LessMotion", nil)
run("re", function() -- o servidor mandou de volta no meio: a cena para na hora
	outside() task.wait(0.3)
	r.re = scene(5, { during = function(got, t0)
		task.wait(1.1)
		hide(false)
		Tunnel.On("TunnelEnd", { Stop = 5, Arrived = false })
		local t = os.clock()
		untilTrue(function() return camera.CameraType == Enum.CameraType.Custom end, 3)
		got.fast = os.clock() - t
	end })
end)
watch = nil
run("sozinha", function() -- e se nenhum aviso chegar, ela acaba sozinha
	outside() task.wait(0.3)
	r.sozinha = scene(1, { during = function() task.wait(3.4) hide(false) end })
end)
watch = nil

run("dono", function() -- os efeitos do dono (ReplicatedStorage/VFX) entram no lugar dos nossos
	outside() task.wait(0.3)
	local shelf, made = ReplicatedStorage:FindFirstChild("VFX"), false
	if not shelf then shelf, made = Instance.new("Folder"), true shelf.Name, shelf.Parent = "VFX", ReplicatedStorage end
	local mine, born, at = {}, {}, {}
	for _, name in { "TunelTerra", "TunelFaisca", "TunelTremor" } do
		local part = Instance.new("Part")
		part.Name, part.Size, part.Transparency, part.Anchored = name, Vector3.one, 1, true
		born[name] = 0
		part.Parent = shelf
		table.insert(mine, part)
	end
	local ours, was = { Clods = 0, Rumble = 0 }, { Clods = Pose.Clods, Rumble = Pose.Rumble }
	for name, fn in was do Pose[name] = function(...) ours[name] += 1 return fn(...) end end
	local link = Workspace.DescendantAdded:Connect(function(d) if born[d.Name] then born[d.Name] += 1 at[d.Name] = d.CFrame end end)
	put_(3, now() + 5000)
	inside(1)
	untilTrue(function() return Hole.Now() ~= nil end, 4)
	task.wait(0.5)
	local first = born.TunelTerra
	task.wait(Pose.Cycle)
	local spot = hall(1) * SPOT
	r.donoTerra = { born.TunelTerra - first, ours.Clods, at.TunelTerra and (at.TunelTerra.Position - spot.Position).Magnitude, at.TunelTerra and at.TunelTerra.LookVector:Dot(-spot.LookVector) }
	outside() put_(3) task.wait(0.3)
	r.dono = scene(2)
	local rail = at.TunelFaisca and (hall(1) * CFrame.new(0, 170, 0)):PointToObjectSpace(at.TunelFaisca.Position)
	r.donoViagem = { born.TunelFaisca, rail and xyz(rail), born.TunelTremor, at.TunelTremor and (at.TunelTremor.Position - MOUTH).Magnitude, ours.Rumble }
	link:Disconnect()
	for name, fn in was do Pose[name] = fn end
	for _, part in mine do part:Destroy() end
	if made then shelf:Destroy() end
end)
watch = nil

-- 3) o mapa pelo botão do alçapão: monta a viagem de antemão, viaja sem engasgar, fecha quando a pessoa se afasta
run("mapa", function()
	outside() task.wait(0.3)
	table.clear(asked)
	table.clear(toasts)
	local point = Instance.new("Part")
	point.Anchored, point.Transparency, point.Size, point.CanCollide = true, 1, Vector3.one * 0.5, false
	point.CFrame = hall(1) * SPOT * CFrame.new(0, T.PromptAt[1], T.PromptAt[2])
	point.Parent = Workspace
	local prompt = Instance.new("ProximityPrompt")
	prompt:SetAttribute("ObjectKey", "TUNNEL_HATCH")
	prompt.Parent = point
	local function tap() _G.Tela.ProximityPromptService.PromptTriggered:Fire(prompt, player) task.wait(0.6) end
	local calls = #news
	Tunnel.SetSnapshot({ House = 1, Wallet = 1e6, Tunnel = { Level = 1, Digging = math.floor(now()) - 9, Saves = { 12, 29, 45, 60, 72, 86 } } })
	task.wait(1.3)
	r.semCasa = { #news - calls, #toasts, Tunnel.NightNote() == nil } -- limpou a ficha com a obra andando: sem casa de tijolo, nenhum aviso
	Tunnel.SetSnapshot({ House = 3, Wallet = 1e6, Tunnel = { Level = 1, Digging = math.floor(now()) - 9, Saves = { 12, 29, 45, 60, 72, 86 } } })
	task.wait(1.3)
	r.sino = { news[#news], table.clone(toasts) }
	inside(1)
	untilTrue(function() return Hole.Now() ~= nil end, 4)
	before(1)
	tap()
	r.abre = { Map.Shown(), asked[1] and asked[1][1], Workspace:FindFirstChild("AvenidaTunelViagem") == nil }
	put(hall(1) * CFrame.new(-18, standing, -30))
	r.fecha = untilTrue(function() return not Map.Shown() end, 2)
	Tunnel.SetSnapshot({ House = 3, Wallet = 1e6, Tunnel = { Level = 2, Digging = 0, Saves = { 12, 29, 45, 60, 72, 86 } } })
	task.wait(1.3)
	r.apagou = news[#news]
	before(1)
	table.clear(asked)
	tap()
	local go = playerGui.AvenidaPanels:FindFirstChild("Primary", true)
	answer = function() return false, "TUNNEL_CHASED" end
	table.clear(toasts)
	if go then press[go]() end
	task.wait(0.5)
	r.nao = { go ~= nil, asked[1], Map.Shown(), table.clone(toasts), camera.CameraType.Name }
	answer = function() return true end
	point:Destroy()
	outside()
end)
r.erros = {}
for _, line in out.logs do if string.find(line.text, "Tunnel") or string.find(line.text, "Cutscenes") or string.find(line.text, "ClientCheck") or string.find(line.text, "Mala") or string.find(line.text, "HomeInside") then table.insert(r.erros, line.text) end end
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
    p = get("pecas") or [0, 1]
    row(get("vazio") is True and get("nasceu") is True and p[0] > 60 and p[1] == 0 and near(get("lugar"), 0, 0.01), f"o alçapão só existe com a pessoa em casa, no lugar dele, e nenhuma das {p[0]} peças segura ninguém nem cai")
    z = get("zero") or [["", ""], 0]
    row(z[0][:2] == ["OBRAS DOUTOR TATU", "PRAZO É PRAZO (MAIS OU MENOS)"] and -0.1 < z[1] < 0.9, f"sem obra: a placa dele, e ele em pé no chão, do lado da tampa ({z})")
    b = get("tabua") or [["", ""]] + [[9, 9, 9]] * 4
    row(b[0] == ["0/6", "BAIRRO  $150K"] and near(b[1][0], 7, 0.05) and -0.8 < b[1][2] < -0.3 and b[2] == [0, 0, -1] and b[3][0] > 4.1 and b[4][0] < 9.8 and b[4][1] < 5 and b[4][2] <= 0, f"a tábua do mapa fica na parede da porta, virada para a sala, sem tocar na porta nem no quadro de cima, com a próxima parada e o preço ({b})")
    row(get("tabuaObra") == [["2/6", "CAVANDO: DESERTO"], True] and get("tabuaPronta") == ["3/6", "CIDADE NEON  $5M"] and get("tabuaCheia") == ["6/6", "LINHA COMPLETA"], f"a tábua cresce quando a obra acaba, e não se pinta de novo à toa ({get('tabuaObra')}, {get('tabuaPronta')}, {get('tabuaCheia')})")
    c = get("cavando") or [["", ""], ["", ""], 0, 0]
    row(re.fullmatch(r"1:4[12]:\d\d", c[0][1]) is not None and c[1][0] == "DESERTO" and c[1][1][:3] == c[0][1][:3] and c[2] > 2.5 and c[3] > 0.6, f"cavando: a placa e a tampa em pé contam o tempo da parada, e o tatu trabalha ({c})")
    n = get("nasce") or [{"x": 9}, 0]
    row(n[1] > 200 and sum(dict(n[0] or {}).values()) <= 6, f"nada nasce por quadro (em {n[1]} quadros, já aquecido: {n[0] or 'nada'})")
    row(0 < (get("luzes") or 0) <= 2 and (get("leve") or [9])[0] == 0 and (get("leve") or [0, 0])[1] > 0.1, f"no máximo duas luzes; nos gráficos leves, nenhuma, e ele segue vivo ({get('luzes')}, {get('leve')})")
    row((get("parado") or [9])[0] == 0 and re.fullmatch(r"1:4\d:\d\d", (get("parado") or [0, ""])[1]) is not None, f"menos movimento: tudo parado, e a placa segue certa ({get('parado')})")
    q = get("pronta") or [["", ""], 0, 9]
    row(q[0][1] == "PODE PASSAR!" and q[1] > 0.3 and q[2] < 1, f"pronta: a placa avisa, a tampa desce e ele faz festa ({q})")
    f = get("cheia") or [["", ""], 0, 0]
    row(f[0][1] == "LINHA COMPLETA" and f[1:] == [True, True] and (get("volta") or [1, 0])[:2] == [False, True], f"as seis: LINHA COMPLETA e o capacete de ouro; sem elas, volta ({f}, {get('volta')})")
    o = get("outro") or [0, "", ""]
    row(o[0] > 2.5 and o[1:] == ["Custom", "PRAIA"] and (get("fechou") or [0, 9])[0] is True and get("fechou")[1] < 1.2, f"outra pessoa embarca: a tampa abre e fecha, e a minha câmera não sai do lugar ({o}, {get('fechou')})")
    row(get("saiu") == [True, True] and get("voltou") == [True, True], "sair de casa tira o alçapão do mundo; voltar usa o mesmo, sem montar outro")
    v = get("visita") or [0, "", 9]
    row(get("pequena") is True and v[0] is True and v[1] == "PRAZO É PRAZO (MAIS OU MENOS)" and v[2] < 1.3, f"casa pequena não tem; na dos outros ele se esconde (a cabeça a {v[2]:.2f}) e a placa não conta a obra ({v})")
    # a viagem
    for key, name, parts in (("viagem", "a viagem", 700), ("ouro", "a viagem com a linha completa, embarcando de longe", 700), ("viagemLeve", "a viagem nos gráficos leves", 520)):
        s = get(key) or {}
        ph = s.get("phases") or {}
        row(s.get("free") is True and near(s.get("film"), 2.95, 0.2) and (s.get("start") or 9) < 0.35 and near(ph.get("tunel"), 1.58, 0.2) and (ph.get("salao") or 0) > 0.3 and (ph.get("rua") or 0) > 0.5, f"{name}: {s.get('film', 0):.2f} s de cena, salão, túnel e rua ({ph}), começando em {s.get('start') or 0:.2f} s")
        row((s.get("wall") or 9) < 1.91 and 3 < (s.get("roof") or 0) < 4 and (s.get("head") or 0) > 2.5 and (s.get("seen") or 0) > 0.95, f"{name}: a câmera nunca encosta na terra nem nas vigas (a {s.get('wall', 0):.2f} do meio, a {s.get('roof', 0):.2f} do chão), e o boneco está no quadro em {100 * (s.get('seen') or 0):.0f}% dele")
        row(0 < s.get("parts", 0) <= parts and not s.get("hard") and s.get("hud") is False, f"{name}: no máximo {s.get('parts')} peças, nenhuma sólida, e as telas do jogo saem da frente ({s.get('hard')})")
        row(s.get("left") == [False] * 4 and s.get("huds") == [True, True] and near(s.get("fov"), 70, 0.1) and s.get("body") is True and s.get("gap", 9) < 4 and s.get("swing", 99) < 25, f"{name}: depois, nada fica, o corpo e as telas voltam, e a câmera do jogo assume sem pulo ({s.get('gap')} studs, {s.get('swing')} graus)")
    c = get("calma") or {}
    row(c.get("film") == 0 and c.get("sign") == ["CIDADE NEON", True, True] and c.get("left") == [False] * 4 and c.get("body") is True and c.get("parts") == 0, f"menos movimento: um corte com a placa da parada, sem câmera e sem montar o túnel ({c.get('sign')}, {c.get('left')})")
    b = get("re") or {}
    row(b.get("free") is True and (b.get("fast") if b.get("fast") is not None else 9) < 0.6 and b.get("left") == [False] * 4 and b.get("body") is True, f"o servidor mandou de volta: a cena para na hora ({b.get('fast')}, {b.get('left')})")
    a = get("sozinha") or {}
    row(a.get("free") is True and near(a.get("film"), 2.95, 0.2) and a.get("left") == [False] * 4, f"sem aviso nenhum, ela acaba sozinha ({a.get('film')}, {a.get('left')})")
    e, w, d = get("donoTerra") or [0, 9, 9, 0], get("donoViagem") or [0, [9, 9, 9], 0, 9, 9], get("dono") or {}
    row(e[0] == 5 and e[1] == 0 and near(e[2], 0, 0.01) and near(e[3], 1, 0.01), f"o efeito do dono entra no lugar da terra: três pazadas e dois espirros por ciclo, no buraco, de frente para a pessoa ({e})")
    row(w[0] == 3 and near(w[1][0], 0, 0.3) and -111 < w[1][2] < -90 and w[2] == 1 and near(w[3], 0, 0.01) and w[4] == 0 and d.get("free") is True and d.get("left") == [False] * 4, f"e no da faísca da freada (três, no trilho) e do tremor da tampa (um, na rua) ({w})")
    row(get("sino") == [True, ["O Doutor Tatu terminou: PRAIA!"]] and get("apagou") is False, f"o ! da Base acende com a parada pronta, com um aviso, e apaga quando ela é vista ({get('sino')}, {get('apagou')})")
    row(get("semCasa") == [0, 0, True], f"quem limpou a ficha com a obra andando só é avisado quando tiver a casa de tijolo outra vez ({get('semCasa')})")
    row(get("abre") == [True, "Seen", True] and get("fecha") is True, f"o botão do alçapão abre o mapa e inaugura; longe dele o mapa se fecha ({get('abre')}, {get('fecha')})")
    n = get("nao") or [0, [], 0, [], ""]
    row(n[0] is True and n[1] == ["Ride", 2] and n[2] is False and n[3] == ["Com a polícia atrás, não! Despiste ela primeiro"] and n[4] == "Custom", f"o servidor disse não: um aviso, e nada de cena ({n})")
    errors = [t[:240] for t in get("erros") or []] + [q["text"][:240] for q in result["logs"] if q["kind"] == "MessageError"]
    row(not errors, f"nenhum erro na Saída {errors[:4] if errors else ''}")
    return lines, bad[0]


# ------------------------------------------------------------------ a tela

def screen_script():
    screens_check.MODULES = screens_check.with_needs(screens_check.MODULES + ("Malas", "Tunnel"))
    plain = screens_check.client_source
    swap = screens_check.swap

    def source(name):
        text = plain(name)
        if name == "MalaScene":  # aqui ninguém abre mala
            text = swap(text, "ReplicatedStorage.Remotes.Malas:InvokeServer(slot)", "_G.Tela.Malas(slot)", name)
        if name == "Tunnel":  # quem cobra e leva é o servidor: aqui, o do teste
            text = swap(text, REMOTE, "_G.Tela.Tunnel :: any", name)
        return text

    screens_check.client_source = source
    # a forma de cada bloco do quadro 3D (a bola, o cilindro) também vai na árvore, para o estudo desenhar o Doutor Tatu
    screens_check.PRELUDE = swap(screens_check.PRELUDE, 'mesh = d:IsA("MeshPart")', 'mesh = d:IsA("MeshPart"), shape = d:FindFirstChildOfClass("SpecialMesh") and d:FindFirstChildOfClass("SpecialMesh").MeshType.Name or d:IsA("Part") and d.Shape.Name or nil', "screens_check")
    screens_check.PRELUDE = swap(screens_check.PRELUDE, 'local model = o:FindFirstChildOfClass("Model")', 'local model = o:FindFirstChildWhichIsA("Model", true)', "screens_check")
    return screens_check.build_script(SCREEN)


SCREEN = r"""
local ok, err = xpcall(function()
	_G.Tela.RunService.PreRender, _G.Tela.RunService.PreSimulation = step, signal()
	images[""] = nil
	local Rules, Map, Tunnel, Malas = require(Shared.TunnelRules), require(Client.TunnelMap), require(Client.Tunnel), require(Client.Malas)
	local C = Config.Tunnel
	local asked, reply = {}, function() return true, nil end
	_G.Tela.Tunnel = { InvokeServer = function(_, what, stop) table.insert(asked, { what, stop }) return reply(what, stop) end }
	local SAVES = { 12, 29, 45, 60, 72, 86 } -- o que o servidor manda hoje para quem ainda não melhorou a velocidade
	local function now() return Workspace:GetServerTimeNow() end
	local function line(level, digging, over)
		local s = snapshot({ House = 3, Wallet = 900000, Tunnel = { Level = level, Digging = digging, Saves = SAVES } })
		for k, v in over or {} do s[k] = v end
		return s
	end
	local function text(name) local o = find(name) return if o then (if o:IsA("TextLabel") then o.Text else o:FindFirstChildOfClass("TextLabel").Text) else nil end
	local acts, went, dug, closed = nil, {}, {}, {}
	local digAnswer = function() return true end
	acts = { Ride = function(n) table.insert(went, n) end, Dig = function(n) table.insert(dug, n) return digAnswer() end, Closed = function(leaving) table.insert(closed, leaving) end }
	Locale.Set("pt")

	-- 1) sem nenhuma parada: só a próxima, com o preço, o tempo e o que ela poupa
	Map.Open(line(0, 0, { Wallet = 1000 }), acts)
	settle()
	r.zero = { find("Go") == nil, text("Head"), find("Next").Stop.Text, find("Next").Saves.Text, text("Primary"), find("Next").More.Text }
	tap("Primary")
	r.poor = { #dug, toasts[#toasts] }
	tap("Stop3")
	r.order = toasts[#toasts]
	-- 2) com dinheiro: cavar uma vez, mesmo com dez toques; e o State igual não refaz o mapa
	Map.Update(line(0, 0))
	r.rich = find("Next").More.Text
	digAnswer = function() task.wait(0.3) return true end
	local button = find("Primary")
	for _ = 1, 10 do task.spawn(press[button]) end
	task.wait(0.5)
	r.once = #dug
	Map.Update(line(0, math.floor(now() + C.Stops[1].Time)))
	r.digging = { find("Next").Head.Text, find("Next").Left.Text, find("Primary") == nil, find("Tatu") ~= nil }
	PanelKit.CloseCurrent()
	settle()
	-- 3) o State que chega a toda hora (a moeda da máquina) não refaz nada; a obra que acaba com o mapa aberto abre a parada
	local done = math.floor(now() + 2)
	Map.Open(line(1, done), acts)
	local keep = find("Board")
	Map.Update(line(1, done, { Wallet = 900001 }))
	r.same = keep == find("Board")
	r.before = { find("Go").Stop.Text, find("Next").Head.Text }
	task.wait(4.5)
	r.after = { find("Go").Stop.Text, find("Next").Head.Text, find("Next").Stop.Text }
	-- 4) escolher o destino e viajar: fecha o mapa, pede a parada certa, uma vez, e diz que saiu para viajar
	tap("Stop1")
	r.pick = { find("Go").Stop.Text, find("Go").Saves.Text }
	Map.Update(line(1, done, { Tunnel = { Level = 1, Digging = done, Saves = SAVES, Wait = 1.6 } }))
	tap("Primary")
	r.wait = { #went, toasts[#toasts] }
	task.wait(2)
	r.ready = text("Primary")
	local n = #closed
	tap("Primary")
	settle()
	r.went = { #went, went[1], Map.Shown(), closed[#closed], #closed - n }
	Map.Open(line(2, 0), acts)
	settle()
	find("CloseButton")
	press[find("CloseButton")]()
	settle()
	r.closed = closed[#closed]
	-- 5) a linha completa
	Map.Open(line(6, 0), acts)
	settle()
	r.full = { find("Next") == nil, find("Full").Title.Text, find("Go").Stop.Text }
	PanelKit.CloseCurrent()
	settle()

	-- 6) as fotos
	local VIEWS = { pc = { 1280, 720, "pt" }, pc_en = { 1280, 720, "en" }, celular = { 812, 375, "pt" }, celular_en = { 812, 375, "en" }, mini = { 667, 375, "pt" }, empe = { 390, 844, "pt" }, empe_en = { 390, 844, "en" }, tablet = { 1024, 768, "pt" } }
	local STATES = {
		zero = { line(0, 0) }, meio = { line(3, 0, { Wallet = 7.4e6 }) }, pobre = { line(3, 0) }, cavando = { line(2, 0) }, nova = { line(3, 0, { Wallet = 7.4e6 }), 3 }, cheia = { line(6, 0) }, cinco = { line(5, 0, { Wallet = 9e7 }) },
	}
	for name, v in VIEWS do
		view = Vector2.new(v[1], v[2])
		Locale.Set(v[3])
		for what, s in STATES do
			if what == "meio" or what == "cavando" or v[3] == "pt" and name ~= "tablet" and name ~= "mini" then
				if what == "cavando" then s[1].Tunnel.Digging = math.floor(now() + C.Stops[3].Time * 0.42) end
				Map.Open(s[1], acts, s[2])
				task.wait(0.7)
				shot(name .. "_" .. what)
				PanelKit.CloseCurrent()
				settle()
			end
		end
	end

	-- a folha da tábua que fica na parede do salão: o título, quantas paradas e uma argola de cor para cada parada aberta
	r.paper = {}
	for open = 0, 6 do
		view = Vector2.new(372, 220)
		local gui = Instance.new("ScreenGui")
		local paper = Map.Paper(gui, view.X, view.Y, open, open == 2)
		local rings = 0
		for _, d in paper.Area:GetChildren() do if d.Name == "Hole" then rings += 1 end end
		table.insert(r.paper, { paper.Count.Text.Text, rings, paper.Next.Text.Text, #gui:GetDescendants() })
		out.shots["tabua_" .. open] = { w = view.X, h = view.Y, lang = Locale.Language(), tree = round(dump(gui)) }
		gui:Destroy()
	end

	-- 7) a linha no cartão do cofre da noite: a do túnel sozinha, e com a mala do Zé
	local formulas, MR = require(Shared.Formulas), require(Shared.MalaRules)
	_G.Tela.NightVault = { InvokeServer = function() return true, 1 end }
	player:SetAttribute("Tutorial", 6)
	player:SetAttribute("LessMotion", true)
	plot:SetAttribute("Owner", 1)
	r.note = {}
	for name, v in { pc_noite = VIEWS.pc, celular_noite = VIEWS.celular, empe_noite = VIEWS.empe, celular_juntas = VIEWS.celular, celular_mala = VIEWS.celular } do
		view = Vector2.new(v[1], v[2])
		Locale.Set("pt")
		local bag = string.find(name, "juntas") or string.find(name, "mala")
		plot:SetAttribute("Malas", MR.Encode({ List = if bag then { { Slot = 1, Kind = "Rara", Ready = math.floor(now() - 60) } } else {}, Dry = 0, Given = 2, Found = {} }))
		local copy = Client.NightCard:Clone()
		copy.Parent = Client
		local one = require(copy)
		local s = line(1, if name == "celular_mala" then 0 else math.floor(now() - 90), { Farm = 6, Night = { Money = math.floor(formulas.FarmIncome(6) * 1440), Away = 8 * 3600 } })
		Tunnel.SetSnapshot(s)
		one.Extra = function() return Tunnel.NightNote(Malas.NightNote) end
		one.SetSnapshot(s)
		local limit = os.clock() + 8
		while os.clock() < limit and not find("Primary") do task.wait() end
		local list = {}
		for _, d in panels:GetDescendants() do if d:IsA("TextLabel") and (d.Name == "TunnelText" or d.Name == "MalaText") then table.insert(list, d.Name .. ": " .. d.Text) end end
		r.note[name] = list
		shot(name)
		PanelKit.CloseCurrent()
		settle()
	end
	player:SetAttribute("LessMotion", nil)
	-- 8) o "!" no botão da Base: aceso pela mala OU pelo túnel, e um não apaga o do outro
	view = Vector2.new(1280, 720)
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
		Hud.News(true, "Tunnel") table.insert(r.badge, lit())
		Hud.News(true) table.insert(r.badge, lit())
		Hud.News(false) table.insert(r.badge, lit())
		Hud.News(false, "Tunnel") table.insert(r.badge, lit())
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
    row(not get("err"), f"o mapa monta em tudo, sem erro {get('err') or ''}")
    row(get("zero") == [True, "PRÓXIMA PARADA", "BAIRRO", "CHEGA 12 s ANTES", "CAVAR $150K", "FALTAM $149K"] and get("rich") == "OBRA DE 5 min", f"sem nenhuma parada: a próxima, o preço, o que ela poupa e quanto falta (ou o tempo da obra) ({get('zero')}, {get('rich')})")
    row((get("poor") or [9])[0] == 0 and get("order") == "Uma parada de cada vez, na ordem da linha", f"sem dinheiro nada é pedido; uma parada lá da frente diz que é uma de cada vez ({get('poor')}, {get('order')})")
    row(get("once") == 1, f"dez toques no CAVAR, um pedido ({get('once')})")
    d = get("digging") or [None] * 4
    row(d[0] == "CAVANDO" and re.fullmatch(r"(5:00|4:5\d)", str(d[1])) is not None and d[2:] == [True, True], f"cavando: a barra com o tempo, sem botão, e o Doutor Tatu na linha ({d})")
    row(get("same") is True, "o State que chega a toda hora não refaz o mapa")
    row(get("before") == ["BAIRRO", "CAVANDO"] and (get("after") or [0, 0, 0])[1:] == ["PRÓXIMA PARADA", "DESERTO"], f"a obra acaba com o mapa aberto: a parada abre e a próxima aparece ({get('before')} -> {get('after')})")
    row(get("pick") == ["BAIRRO", "CHEGA 12 s ANTES"], f"tocar numa parada aberta escolhe o destino ({get('pick')})")
    row((get("wait") or [9])[0] == 0 and "O carrinho está voltando" in str((get("wait") or [0, ""])[1]) and get("ready") == "VIAJAR!", f"na espera o botão conta, e depois volta ({get('wait')}, {get('ready')})")
    row(get("went") == [1, 1, False, True, 1] and get("closed") is False, f"VIAJAR! fecha o mapa e pede a parada escolhida, uma vez; o X fecha sem viajar ({get('went')}, {get('closed')})")
    row(get("full") == [True, "LINHA COMPLETA", "CENTRO FINANCEIRO"], f"com as seis, a linha completa ({get('full')})")
    paper = get("paper") or []
    foot = ["BAIRRO  $150K", "PRAIA  $600K", "CAVANDO: DESERTO", "CIDADE NEON  $5M", "BAIRRO NOBRE  $12M", "CENTRO FINANCEIRO  $25M", "LINHA COMPLETA"]
    row([p[:3] for p in paper] == [[f"{n}/6", n, foot[n]] for n in range(7)] and max(p[3] for p in paper) < 200, f"a folha da tábua da parede: quantas paradas, uma argola de cor em cada uma aberta e a próxima com o preço ({paper})")
    note = get("note") or {}
    row(note.get("pc_noite") == ["TunnelText: O Doutor Tatu terminou: PRAIA!"] and note.get("celular_juntas") == ["MalaText: O Zé e o Doutor Tatu terminaram!"] and note.get("celular_mala") == ["MalaText: O Zé destrancou: MALA RARA!"], f"a linha no cartão da noite: a do túnel, a das duas juntas e a da mala ({note})")
    row((get("hud") or [False])[0] is True and get("badge") == [False, True, True, True, False], f"a novidade da Base: um aviso não apaga o do outro ({get('hud')}, {get('badge')})")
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
