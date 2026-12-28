#!/usr/bin/env python3
"""
Confere os VIZINHOS (Config.Neighbors: as casas de quem está fora do jogo) num servidor do Roblox de verdade (Open Cloud, Luau Execution), com os
sistemas do jogo (Plots, Economy, Carry, Combat, Guards, Invasion, Home, HomeGuards, Revenge, Tomorrow e Neighbors) e o DataStoreService de verdade.

    python3 avenida/tools/smoke/vizinhos_check.py            # roda e julga
    python3 avenida/tools/smoke/vizinhos_check.py --script   # só escreve o script

Os DataStores são os da conferência: os dois nomes com "_check" no fim, nunca os do jogo, só com gente inventada (ids negativos); no fim as chaves são
apagadas. O save dos jogadores é uma tabela: nenhum save é lido nem gravado. Não exercitado: como fica na tela, o som, a rede entre a tela e o servidor,
um celular de verdade e a física (o segurança e o cachorro ficam nos lugares deles).
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import casa_check  # noqa: E402
import game_check  # noqa: E402

EXTRA_SYSTEMS = ("Guards", "HomeGuards", "Revenge", "Tomorrow", "Neighbors")
CLEAN = 'Workspace:FindFirstChild("Homes") }'
START = "Registry[name] = require(GameFolder[name])\n"
REAL_PLAYER = 'if typeof(attacker) ~= "Instance" or not attacker:IsA("Player") then'


def swap(text, old, new, where):
    if text.count(old) != 1:
        raise SystemExit(f"{where} mudou (atualize o vizinhos_check.py): {old}")
    return text.replace(old, new)


def game_sources():
    # quem bate no portão aqui é de mentira (uma tabela), como no portao_check
    return [(name, swap(text, REAL_PLAYER, 'if type(attacker) ~= "table" then', name) if name == "Invasion" else text) for name, text in casa_check.game_sources()]


def server_script():
    casa_check.WANTED = tuple(casa_check.WANTED) + tuple(s for s in EXTRA_SYSTEMS if s not in casa_check.WANTED)
    names = ", ".join(json.dumps(s) for s in casa_check.systems())
    head = swap(casa_check.HEAD, CLEAN, CLEAN[:-2] + ', Workspace:FindFirstChild("HomeGuards"), Workspace:FindFirstChild("Guards") }', "a limpeza do casa_check")
    head = swap(head, START, START + '\t\tif Registry[name].StoreSuffix then Registry[name].StoreSuffix = "_check" end -- nunca os DataStores do jogo\n\t\tConfig.Neighbors.On = true -- desligados no jogo (dono, 28/12: "Tirar essas casas"): ligam só aqui\n', "o começo do casa_check")
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(game_sources()),
        f"local SYSTEMS = {{ {names} }}",
        casa_check.HOOK, game_check.default_data(), head, casa_check.BODY, SERVER, casa_check.TAIL,
    ])


SERVER = r"""
	machines() scenes()
	local N, V, NRules = Config.Neighbors, Config.Revenge, require(Shared.NeighborRules)
	local Neighbors, HG = Registry.Neighbors, Registry.HomeGuards
	Neighbors.PlayerList = function() return people end
	HG.PlayerList = function() return people end
	N.Again, N.Gap = 4, 0.5 -- só neste teste: procura de novo e levanta a próxima mais depressa
	local logged, sent, got = {}, {}, {}
	Registry.Analytics.Log = function(who, name, value, fields) table.insert(logged, who.Name .. " " .. name .. " " .. math.floor(value) .. (if fields and fields.zona then " zona " .. fields.zona else "")) end
	Registry.Remotes.State = { FireClient = function(_, who, snapshot) sent[who] = snapshot end }
	Registry.Remotes.Event = { FireClient = function(_, who, kind, data) if kind == "Delivered" then got[who.Name] = data end end }

	-- os DataStores da conferência, limpos antes e depois
	local Service = game:GetService("DataStoreService")
	local cards, letters = Service:GetDataStore(N.Store .. "_check"), Service:GetDataStore(N.Notes .. "_check")
	local fresh = Instance.new("DataStoreGetOptions")
	fresh.UseCache = false
	local ids = {}
	local function clean()
		for farm = 3, 7 do pcall(function() cards:RemoveAsync("m" .. farm) end) end
		for id in ids do
			pcall(function() cards:RemoveAsync("u_" .. id) end)
			pcall(function() letters:RemoveAsync("u_" .. id) end)
		end
	end
	local function read(store, key) local okRead, value = pcall(function() return (store:GetAsync(key, fresh)) end) return if okRead then value else "ERRO " .. tostring(value) end
	r.names = { N.Store, N.Notes, Neighbors.StoreSuffix }
	clean()

	-- quanto custa levantar uma casa
	local took, settle = {}, Plots.Settle
	Plots.Settle = function(index, ghost)
		local t0 = os.clock()
		local done = settle(index, ghost)
		table.insert(took, math.floor((os.clock() - t0) * 1000))
		return done
	end
	local function person(name, over)
		local p = fake(name, over)
		p.profile.CanSave, p.profile.Final = true, false
		ids[p.UserId] = true
		return p
	end
	local function leave(p) -- como o Main: cada sistema se despede, e o terreno fica vago
		for _, name in SYSTEMS do
			if Registry[name].OnPlayerRemoving then Registry[name].OnPlayerRemoving(p) end
		end
		if Plots.IndexOf(p) then Plots.Release(p) end
		table.remove(people, table.find(people, p))
		p.Parent = nil
		p.Character:Destroy()
	end
	local function join(p) Neighbors.OnLoaded(p) return Plots.Assign(p) end
	local function homeOf(p) return Neighbors.PlotOf(p.UserId) end
	local function at_(p, i) pivot(p, baseOf(i) * CFrame.new(0, 0.6 + standing(p), 24)) end
	local function keeper(i) for _, m in Workspace.Guards:GetChildren() do if m:GetAttribute("HomeGuard") == i then return m end end return nil end
	local function crack(p, i) -- o decodificador no pistão, até a porta soltar
		atDoor(p, i)
		return press(p, doorPrompt(i, "DecoderPrompt")) and waitFor(function() return builtOf(i):GetAttribute("DoorFree") == true end, 12)
	end
	local function raid(p, i)
		if not goIn(p, i, "RaidPrompt") then return "não entrou" end
		local stuck = walk(p, hallOf(i), { 0, -35.4 })
		if stuck then return stuck end
		task.wait(0.3)
		press(p, vaultPrompt(i, "StealPrompt"))
		return Carry.IsCarrying(p)
	end
	local function bring(p, i)
		walk(p, hallOf(Home.InsideOf(p) or i), { 0, -1.3 })
		waitFor(function() return p.attrs.HomeIn == nil end, 3)
		task.wait(0.4)
		if Carry.Get(p) then Carry.Get(p).PickedAt -= 120 end
		at_(p, i)
		return waitFor(function() return not Carry.IsCarrying(p) end, 4)
	end

	-- 1) três jogadores saem do jogo: fica a ficha pública de cada um, e nada mais
	local shopsOf = { [3] = nil }
	for id, shop in Config.SmallShops do if shop.Zone == 3 then shopsOf[3] = id end end
	local bia = person("Bia", { House = 3, Fence = 2, Farm = 6, Treadmill = { Tier = 3, Level = 22 }, Wallet = 777777, Vault = 5555, Pistons = { Ferro = 1, Aco = 0, Blindado = 0 } })
	local tinho = person("Tinho", { House = 2, Fence = 1, Farm = 5, Treadmill = { Tier = 2, Level = 12 }, Wallet = 777777, Pistons = { Ferro = 1, Aco = 0, Blindado = 0 } })
	local nina = person("Nina", { House = 2, Fence = 1, Farm = 4, Treadmill = { Tier = 1, Level = 5 }, Wallet = 777777, Guards = { Dog = 1, Guard = 1 } })
	for _, p in { bia, tinho, nina } do leave(p) end
	task.wait(5)
	local card = read(cards, "u_" .. bia.UserId)
	r.card = { type(card), if type(card) == "table" then card.Name else tostring(card) }
	local fields = {}
	for key in if type(card) == "table" then card else {} do table.insert(fields, tostring(key)) end
	table.sort(fields)
	r.fields = fields
	r.secret = string.find(HttpService:JSONEncode(card or ""), "777777", 1, true) == nil and string.find(HttpService:JSONEncode(card or ""), "5555", 1, true) == nil
	local band = read(cards, "m6")
	r.band = { type(band), if type(band) == "table" and band[1] then band[1].Name else tostring(band) }

	-- 2) a Ana entra sozinha: três casas sobem, com a placa, e cada uma é a casa de verdade daquela pessoa
	local ana = person("Ana", { House = 2, Farm = 5, Treadmill = { Tier = 2, Level = 12 }, Decoders = { Comum = 2, Raro = 0, Epico = 0 }, Stats = { ShopsRobbed = { [shopsOf[3]] = true } } })
	local a = join(ana)
	at_(ana, a)
	local t1 = os.clock()
	r.three = waitFor(function() return #Neighbors.Bases() == 3 end, 25)
	r.wait = math.floor(os.clock() - t1)
	r.took = took
	r.homes = {}
	for _, base in Neighbors.Bases() do
		local plot = Plots.Models()[base.Plot]
		local built = plot:FindFirstChild("Built")
		local plate = built and built:FindFirstChild("Plate")
		local who = plate and plate:FindFirstChild("Who", true)
		local n = 0
		for _, d in if built then built:GetDescendants() else {} do if d:IsA("BasePart") then n += 1 end end
		table.insert(r.homes, { name = base.Name, plot = base.Plot, income = base.Income, level = base.Level, plate = who and who.Text, away = plot:GetAttribute("Away"), owner = plot:GetAttribute("OwnerName"),
			empty = Plots.OwnerOf(plot) == nil, holder = Plots.HolderOf(plot) ~= nil, door = (doorPrompt(base.Plot, "DecoderPrompt") ~= nil) == (base.Id ~= nina.UserId) and (doorPrompt(base.Plot, "RaidPrompt") ~= nil) == (base.Id == nina.UserId), enter = doorPrompt(base.Plot, "EnterPrompt") == nil,
			steal = vaultPrompt(base.Plot, "StealPrompt") ~= nil, collect = sees(ana, vaultPrompt(base.Plot, "Prompt")), parts = n, house = Workspace.Homes["Home" .. base.Plot]:GetAttribute("Level") })
	end
	local b, d3 = homeOf(bia), homeOf(nina)
	r.guards = { Workspace.HomeGuards:FindFirstChild("Cao" .. tostring(d3)) ~= nil, keeper(d3) == nil }

	-- 2b) o portão dela apanha como qualquer outro, e abre
	local function gate() return builtOf(b).Gate end
	local g0 = gate():GetAttribute("HP")
	Invasion.DamageGate(b, 40, ana)
	local g1 = gate():GetAttribute("HP")
	Invasion.DamageGate(b, 1e6, ana)
	r.gate = { g0, g1, gate():GetAttribute("Open") == true, gate().CanCollide, Plots.Models()[b]:GetAttribute("Alarm") }

	-- 3) a invasão: pistão e decodificador como sempre; o jogo paga o da lojinha dela, o cofre do vizinho não perde nada, e o decodificador volta
	local ghost = Plots.HolderOf(Plots.Models()[b])
	local pile = ghost.Data.Vault
	r.open = crack(ana, b)
	r.spent = ana.profile.Data.Decoders.Comum
	r.raid = raid(ana, b)
	local bag = Carry.Get(ana)
	r.bag = bag and { bag.Kind, bag.Amount, bag.Neighbor, bag.VictimId == bia.UserId }
	r.loot = { (NRules.Loot(ana.profile.Data)), Config.SmallShops[shopsOf[3]].Money }
	r.decoder = { ana.profile.Data.Decoders.Comum, noted("Ana NEIGHBOR_DECODERS") }
	r.pile = { pile > 0, ghost.Data.Vault > 0, ghost.Data.Vault < pile }
	r.daily = ana.profile.Data.Neighbors and #ana.profile.Data.Neighbors.Done
	-- com o malote nas costas e a porta ainda aberta, a máquina dela aceita o gato: a invasão de hoje é esta
	walk(ana, hallOf(b), { 13, -23.5 })
	local mint = builtOf(b):FindFirstChild("Mint")
	r.tap = { Invasion.CanTap(b, ana, if mint then mint.Anchor.Position else rootOf(ana).Position) }
	local purse = ana.profile.Data.Wallet
	r.home = bring(ana, a)
	r.paid = { math.floor(ana.profile.Data.Wallet - purse), got.Ana and got.Ana.amount }
	r.event = table.find(logged, "Ana vizinho " .. tostring(r.loot[1]) .. " zona 3") ~= nil
	-- de novo no mesmo dia: com a porta ainda aberta o cofre diz não; com ela fechada, a porta diz antes de gastar o decodificador, e o portão também
	r.twice = { raid(ana, b), noted("Ana ALREADY_STOLE") }
	walk(ana, hallOf(b), { 0, -1.3 })
	waitFor(function() return ana.attrs.HomeIn == nil and doorPrompt(b, "DecoderPrompt") ~= nil and builtOf(b):GetAttribute("DoorFree") ~= true end, 20)
	table.clear(notes)
	task.wait(Inv.NotifyEvery)
	atDoor(ana, b)
	r.twice[3] = press(ana, doorPrompt(b, "DecoderPrompt"))
	r.twice[4], r.twice[5] = noted("Ana NEIGHBOR_DONE"), ana.profile.Data.Decoders.Comum

	-- 4) o malote de outro vizinho, largado no salão: nunca volta para o dono, e vai para a porta quando a casa fecha
	Inv.OpenFor = 11 -- dá para entrar e segurar o cofre, e fecha antes de o malote do chão sumir
	local t = homeOf(tinho)
	r.raid2 = crack(ana, t) and raid(ana, t)
	Carry.Drop(ana, "knocked")
	waitFor(function() return bagOnFloor("invasion") ~= nil end, 2)
	bag = bagOnFloor("invasion")
	r.floor = bag and { bag:GetAttribute("Neighbor") == true, hallOf(t):PointToObjectSpace(bag:GetPivot().Position).Z < -2 }
	walk(ana, hallOf(t), { 0, -1.3 })
	waitFor(function() return ana.attrs.HomeIn == nil end, 3)
	r.swept = waitFor(function()
		local on = bagOnFloor("invasion")
		return on ~= nil and math.abs(baseOf(t):PointToObjectSpace(on:GetPivot().Position).X) < 20 and baseOf(t):PointToObjectSpace(on:GetPivot().Position).Z > -2 and math.abs(baseOf(t):PointToObjectSpace(on:GetPivot().Position).Y) < 6
	end, Inv.OpenFor + 4)
	Inv.OpenFor = 16
	-- o segurança da Nina só aparece com gente de fora no salão, e quem ele derruba voa para a calçada; o cachorro morde quem fica no quintal. Tudo com a dona fora do jogo
	r.keeper = { goIn(ana, d3, "RaidPrompt"), waitFor(function() return keeper(d3) ~= nil end, 4), keeper(d3) and keeper(d3):GetAttribute("Level") }
	Registry.Combat.DamagePlayer(ana, 1e3, nil, "house")
	r.toss = { ana.Character:GetAttribute("Knocked") == true, waitFor(function() return ana.attrs.HomeIn == nil end, 4), at(ana, baseOf(d3)), table.find(logged, "Ana " .. Config.HomeGuards.EventToss .. " 1") ~= nil }
	waitFor(function() return ana.Character:GetAttribute("Knocked") ~= true end, 12)
	pivot(ana, baseOf(d3) * CFrame.new(0, 0.1 + standing(ana), 22))
	r.bite = waitFor(function() return table.find(logged, "Ana " .. Config.HomeGuards.EventBite .. " 1") ~= nil end, 12)

	-- 5) a Bia volta: a casa dela sai na hora, ela sabe quem foi, e a marca da vingança nasce no save dela mesma
	task.wait(1)
	r.letter = read(letters, "u_" .. bia.UserId)
	at_(ana, a)
	local back = person("Bia", { House = 3, Fence = 2, Farm = 6, Wallet = 100, Stats = { ShopsRobbed = {} } })
	ids[back.UserId] = nil
	back.UserId = bia.UserId
	Neighbors.OnLoaded(back)
	r.left = { homeOf(bia) == nil, builtOf(b) == nil, Plots.Models()[b]:GetAttribute("Away") == nil }
	local mine = Plots.Assign(back)
	at_(back, mine)
	r.told = waitFor(function() return Neighbors.Back(back) ~= nil end, 6)
	r.who = Neighbors.Back(back)
	local mark = (back.profile.Data.Revenge or { List = {} }).List[1]
	r.mark = mark and { mark.Name, mark.Took, mark.Id == ana.UserId }
	waitFor(function() return sent[back] ~= nil and sent[back].Tomorrow ~= nil and sent[back].Tomorrow.Raid ~= nil end, 3)
	r.state = sent[back] and sent[back].Tomorrow and sent[back].Tomorrow.Raid
	r.once = read(letters, "u_" .. bia.UserId) == nil

	-- 6) a Ana sai: a casa dela vem para a praça na frente das outras, e a vingança paga com ela fora
	leave(ana)
	r.revenge = waitFor(function() return homeOf(ana) ~= nil end, 30)
	local z = homeOf(ana)
	if z then
		r.raid3 = raid(back, z)
		bag = Carry.Get(back)
		r.juros = bag and { bag.Amount, bag.Revenge and bag.Revenge.Extra, bag.Neighbor }
		purse = back.profile.Data.Wallet
		bring(back, mine)
		r.avenged = { math.floor(back.profile.Data.Wallet - purse), got.Bia and got.Bia.revenge and got.Bia.revenge.Extra, #back.profile.Data.Revenge.List }
		r.seal = Plots.Models()[z]:GetAttribute("Juros") ~= nil
		r.event2 = false
		for _, line in logged do if string.find(line, "Bia vizinho_vinganca", 1, true) then r.event2 = true end end
	end

	-- 7) a praça enche: cada um que chega ganha um terreno, e o vizinho com gente dentro é o último a sair
	waitFor(function() return #Neighbors.Bases() >= 2 end, 20)
	local crowd = {}
	for n = 1, 7 do crowd[n] = person("Gente" .. n, { House = 1, Farm = 1 }) end
	local full = Neighbors.Bases()
	local last = 0 -- uma casa sem pistão (a porta abre para qualquer um): qual vizinho está em qual terreno é sorteio
	for _, base in full do
		if last == 0 and doorPrompt(base.Plot, "RaidPrompt") then last = base.Plot end
	end
	r.entered = goIn(back, last, "RaidPrompt")
	local seats, stays = {}, nil
	local taken = {}
	for n, p in crowd do -- sem esperar nada entre um e outro
		seats[n] = Plots.Assign(p) or 0
		if taken[seats[n]] then r.doubled = seats[n] end
		taken[seats[n]] = true
		if seats[n] == last then stays = n end
	end
	r.full = { #full, seats, last, stays, #Neighbors.Bases() }
	task.wait(0.3)
	local spot = at(back, baseOf(last))
	r.street = { Home.InsideOf(back) == nil, back.attrs.HomeIn == nil, noted("Bia NEIGHBOR_GONE"), spot, { footing(back, rootOf(back).CFrame) } }
	r.clear = {}
	for i, plot in Plots.Models() do
		if plot:GetAttribute("Away") ~= nil or (builtOf(i) and builtOf(i):FindFirstChild("Plate")) or not Plots.OwnerOf(plot) then table.insert(r.clear, i) end
	end

	-- 8) DataStore fora do ar: as vagas ficam vazias, como hoje
	N.Cache = 0
	Neighbors.Open = function() error("DataStore fora do ar (de mentira)") end
	for n = 1, 7 do if table.find(people, crowd[n]) then leave(crowd[n]) end end
	at_(back, mine)
	task.wait(9)
	r.down = { #Neighbors.Bases(), builtOf(mine) ~= nil }
	clean()
	r.cleaned = { read(cards, "u_" .. bia.UserId) == nil, read(cards, "m6") == nil }
"""


def check(result):
    lines, bad = [], 0

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    get = result["r"].get
    row(all(i["ok"] for i in result["inits"]), f"os sistemas ligam ({[i for i in result['inits'] if not i['ok']] or len(result['inits'])})")
    row(not get("err"), f"tudo roda sem erro {get('err') or ''}")
    row(get("names") == ["Vizinhos_v1", "VizinhosRecados_v1", "_check"], f"os nomes dos DataStores, com o sufixo da conferência ({get('names')})")
    row(get("card") == ["table", "Bia"] and get("band") == ["table", "Bia"], f"quem saiu ficou na chave dela e na faixa do nível da máquina ({get('card')}, {get('band')})")
    row(get("fields") == ["At", "Dog", "Farm", "Fence", "Guard", "House", "Id", "Look", "Name", "Pistons", "Speed", "Tier"] and get("secret") is True, f"só o que se vê da rua, sem dinheiro ({get('fields')}, {get('secret')})")
    row(get("three") is True, f"a Ana sozinha: três casas na praça em {get('wait')} s")
    homes = {h["name"]: h for h in get("homes") or []}
    row(set(homes) == {"Bia", "Tinho", "Nina"} and all(h["plate"] == h["name"] == h["owner"] and h["away"] is True for h in homes.values()), f"cada uma com o nome na placa ({ {k: (h.get('plate'), h['plot']) for k, h in homes.items()} })")
    row(all(h["empty"] and h["holder"] and h["door"] and h["enter"] and h["steal"] and h["collect"] is False for h in homes.values()) and bool(homes), "ninguém daqui é dono delas, ninguém recolhe o cofre, e a porta e o cofre pedem invasão")
    want = {"Bia": (55, 22, 3), "Tinho": (30, 12, 2), "Nina": (15, 5, 2)}
    row({k: (h["income"], h["level"], h["house"]) for k, h in homes.items()} == want, f"a máquina, a esteira e o salão são os dela ({ {k: (h['income'], h['level'], h['house']) for k, h in homes.items()} })")
    row(all(h["parts"] <= 420 for h in homes.values()), f"peças de cada casa ({[h['parts'] for h in homes.values()]}); cada uma levantou em {get('took')} ms")
    row(get("guards") == [True, True] and get("keeper") == [True, True, 1], f"o cachorro da Nina está no quintal, e o segurança aparece com gente no salão ({get('guards')}, {get('keeper')})")
    t = get("toss") or [False, False, [0, 0, 0], False]
    row(get("bite") is True and t[0] is True and t[1] is True and t[2][2] > 35 and t[3] is True, f"o cachorro morde e o segurança joga na calçada, com o dono fora do jogo ({get('bite')}, {t})")
    g = get("gate") or [0, 0, False, True, None]
    row(g[0] > g[1] > 0 and g[2:] == [True, False, True], f"o portão apanha, abre e o alarme toca ({g})")
    loot = get("loot") or [0, 1]
    row(get("spent") == 1 and get("open") is True and get("raid") is True, f"o pistão pede o decodificador, a porta abre e o cofre dá o malote ({get('spent')}, {get('open')}, {get('raid')})")
    row(loot[0] == loot[1] > 0 and get("bag") == ["invasion", loot[0], True, True], f"o jogo paga o da lojinha da zona dela: ${loot[0]} ({get('bag')})")
    row(get("pile") == [True, True, True], f"a pilha que se vê no cofre baixa, e nunca acaba ({get('pile')})")
    row(get("decoder") == [2, True], f"o decodificador gasto volta para ela ({get('decoder')})")
    row((get("tap") or [None])[0] is True, f"depois do cofre, com a porta ainda aberta, a máquina dela aceita o gato ({get('tap')})")
    row(get("daily") == 1 and get("twice") == [False, True, True, True, 2], f"cada vizinho uma vez por dia: o cofre e a porta dizem, sem gastar o decodificador ({get('daily')}, {get('twice')})")
    row(get("home") is True and get("paid") == [loot[0], loot[0]] and get("event") is True, f"em casa cai na carteira, e a medição conta ({get('home')}, {get('paid')}, {get('event')})")
    row(get("raid2") is True and get("floor") == [True, True] and get("swept") is True, f"malote largado no salão do vizinho vai para a porta quando a casa fecha ({get('raid2')}, {get('floor')}, {get('swept')})")
    letter = get("letter") if isinstance(get("letter"), list) else []
    row(len(letter) == 1 and letter[0].get("Name") == "Ana" and letter[0].get("Took") == loot[0], f"o recado espera por ela ({get('letter')})")
    row(get("left") == [True, True, True], f"a Bia volta: a casa de vizinha sai na hora ({get('left')})")
    row(get("told") is True and (get("who") or [{}])[0].get("Name") == "Ana" and (get("state") or [{}])[0].get("Name") == "Ana", f"ela sabe quem foi, e o State leva para o cartão ({get('who')}, {get('state')})")
    row(get("mark") == ["Ana", loot[0], True] and get("once") is True, f"a marca da vingança nasce no save dela mesma, e o recado se apaga ({get('mark')}, {get('once')})")
    j, v = get("juros") or [0, 0, None], get("avenged") or [0, 0, 9]
    row(get("revenge") is True and get("raid3") is True and j[0] > 0 and (j[1] or 0) > 0 and j[2] is True, f"a Ana saiu: a casa dela vem para a praça, e a vingança promete ${j[1]} além de ${j[0]} ({get('revenge')}, {get('raid3')})")
    row(v[0] == j[0] + (j[1] or 0) and v[1] == j[1] and v[2] == 0 and get("seal") is True and get("event2") is True, f"paga com ela fora, e o carimbo fica no portão dela ({v}, {get('seal')}, {get('event2')})")
    f = get("full") or [0, [], 0, None, 9]
    seats = [s for s in f[1] if s]
    row(get("entered") is True and len(seats) == 6 and len(set(seats)) == 6 and not get("doubled") and f[4] == 0, f"seis chegam de uma vez: cada um tem um terreno, e o sétimo não ({f})")
    row(f[3] == 6, f"o vizinho com gente dentro foi o último a sair ({f[3]})")
    s = get("street") or [False] * 5
    row(s[:3] == [True, True, True] and s[3][2] > -2 and abs(s[4][0]) < 1 and len(s[4]) == 1, f"quem estava dentro foi para a rua, em pé e solto, com o aviso ({s})")
    row(get("clear") in ({}, []), f"nenhuma placa sobrou nos terrenos ({get('clear')})")
    row(get("down") == [0, True], f"DataStore fora do ar: vagas vazias, e o jogo segue ({get('down')})")
    row(get("cleaned") == [True, True], f"as chaves da conferência foram apagadas ({get('cleaned')})")
    errors = [q["text"][:240] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Home|HomeGuards|Guards|Plots|Revenge|Carry|Economy|Invasion|PlotBuilder|Neighbors|Tomorrow)\]", q["text"])]
    row(not errors, f"nenhum erro na Saída {errors[:4] if errors else ''}")
    return lines, bad


def main():
    script = server_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    result = game_check.run_one("dos vizinhos", script, "240s")
    if result is None:
        return 1
    if "--dump" in sys.argv:
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False)
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
