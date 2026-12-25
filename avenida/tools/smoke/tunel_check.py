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

import casa_check  # noqa: E402
import game_check  # noqa: E402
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
	local SAVES = { 3, 14, 23, 31, 41, 48 }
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
		local badge = hudGui.Left.Base:FindFirstChild("Badge", true)
		r.badge = { badge.Visible }
		Hud.News(true, "Tunnel") table.insert(r.badge, badge.Visible)
		Hud.News(true) table.insert(r.badge, badge.Visible)
		Hud.News(false) table.insert(r.badge, badge.Visible)
		Hud.News(false, "Tunnel") table.insert(r.badge, badge.Visible)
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
    row(get("zero") == [True, "PRÓXIMA PARADA", "BAIRRO", "CHEGA 3 s ANTES", "CAVAR $150K", "FALTAM $149K"] and get("rich") == "OBRA DE 5 min", f"sem nenhuma parada: a próxima, o preço, o que ela poupa e quanto falta (ou o tempo da obra) ({get('zero')}, {get('rich')})")
    row((get("poor") or [9])[0] == 0 and get("order") == "Uma parada de cada vez, na ordem da linha", f"sem dinheiro nada é pedido; uma parada lá da frente diz que é uma de cada vez ({get('poor')}, {get('order')})")
    row(get("once") == 1, f"dez toques no CAVAR, um pedido ({get('once')})")
    d = get("digging") or [None] * 4
    row(d[0] == "CAVANDO" and re.fullmatch(r"(5:00|4:5\d)", str(d[1])) is not None and d[2:] == [True, True], f"cavando: a barra com o tempo, sem botão, e o Doutor Tatu na linha ({d})")
    row(get("same") is True, "o State que chega a toda hora não refaz o mapa")
    row(get("before") == ["BAIRRO", "CAVANDO"] and (get("after") or [0, 0, 0])[1:] == ["PRÓXIMA PARADA", "DESERTO"], f"a obra acaba com o mapa aberto: a parada abre e a próxima aparece ({get('before')} -> {get('after')})")
    row(get("pick") == ["BAIRRO", "CHEGA 3 s ANTES"], f"tocar numa parada aberta escolhe o destino ({get('pick')})")
    row((get("wait") or [9])[0] == 0 and "O carrinho está voltando" in str((get("wait") or [0, ""])[1]) and get("ready") == "VIAJAR!", f"na espera o botão conta, e depois volta ({get('wait')}, {get('ready')})")
    row(get("went") == [1, 1, False, True, 1] and get("closed") is False, f"VIAJAR! fecha o mapa e pede a parada escolhida, uma vez; o X fecha sem viajar ({get('went')}, {get('closed')})")
    row(get("full") == [True, "LINHA COMPLETA", "CENTRO FINANCEIRO"], f"com as seis, a linha completa ({get('full')})")
    note = get("note") or {}
    row(note.get("pc_noite") == ["TunnelText: O Doutor Tatu terminou: PRAIA!"] and note.get("celular_juntas") == ["MalaText: O Zé e o Doutor Tatu terminaram!"] and note.get("celular_mala") == ["MalaText: O Zé destrancou: MALA RARA!"], f"a linha no cartão da noite: a do túnel, a das duas juntas e a da mala ({note})")
    row((get("hud") or [False])[0] is True and get("badge") == [False, True, True, True, False], f"o ! da Base: um aviso não apaga o do outro ({get('hud')}, {get('badge')})")
    row(get("left") == 0, f"nada sobra na tela ({get('left')})")
    sliced, tight = screens_check.skin_fit(result.get("shots") or {})
    row(sliced > 60 and not tight, f"as bordas do kit cabem em tudo ({sliced} imagens; apertadas: {tight[:6]})")
    row(not result["logs"], f"o Output fica sem erro nem aviso {result['logs'][:3]}")
    return lines, bad[0]


def main():
    parts = [("do servidor", server_script, check_server, "--servidor"), ("da tela", screen_script, check_screen, "--tela")]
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
