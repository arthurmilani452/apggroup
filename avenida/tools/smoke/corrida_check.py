#!/usr/bin/env python3
"""
Confere a CORRIDA DO CAMBURÃO (Config.Race) num servidor do Roblox de verdade (Open Cloud), com o código de avenida/src.

    python3 avenida/tools/smoke/corrida_check.py            # confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/corrida_check.py --script   # só escreve o script

O servidor: Race, Economy, Carry, Combat e Escape de verdade, ligados um no outro, com corredores falsos (bonecos R15) de ponta a ponta: quem entra, quem é
recusado, a largada por vez, a arrancada, a garrafinha, a chegada, o prêmio, o recorde de todos os servidores, o pódio, quem sai no meio, quem cai, quem não
chega e quem tenta trapacear. O relógio é de mentira (uma corrida inteira cabe em um segundo) e as pernas também: a física não roda aqui, então a conferência
anda cada boneco exatamente o que o WalkSpeed dele deixa. O mapa publicado ainda é o antigo: o chão da corrida é uma peça posta aqui.
O MemoryStore é um dublê (uma tabela): nada de verdade é lido nem gravado, e nenhum jogador de verdade é tocado.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402

GAME = ("Analytics", "Economy", "Carry", "Combat", "Escape", "Race")


def game_sources():
    """Os módulos da corrida e tudo que eles pedem; no Race, os jogadores e o MemoryStore são os dublês."""
    texts = dict(game_check.modules(game_check.GAME))
    seen, pending = set(), list(GAME) + ["Registry", "Pace"]
    while pending:
        name = pending.pop()
        if name not in seen:
            seen.add(name)
            pending.extend(game_check.game_requires(texts[name]))
    for service in ("Players", "MemoryStoreService"):
        old = f'game:GetService("{service}")'
        assert texts["Race"].count(old) == 1, service
        texts["Race"] = texts["Race"].replace(old, f"(_G.Tela.{service} :: any)")
    return [(n, t) for n, t in sorted(texts.items()) if n in seen]


def build_script():
    main = game_check.read(game_check.MAIN)
    assert 'table.insert(SYSTEMS, "Race")' in main, "o Main.server.luau não liga o Race"
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(game_sources()),
        game_check.default_data(),
        museum_check.HEAD.replace(', Workspace:FindFirstChild("BigHeists")', ""), SERVER, "return HttpService:JSONEncode(out)",
    ])


SERVER = r"""
-- os dublês: o MemoryStore (uma tabela que também sabe falhar) e quem está no servidor
local store = { data = {}, fail = false, gets = 0, sets = 0, seconds = nil, name = nil }
local people = {}
_G.Tela = {
	Players = { GetPlayers = function() return table.clone(people) end },
	MemoryStoreService = { GetHashMap = function(_, name)
		store.name = name
		return {
			GetAsync = function(_, key)
				store.gets += 1
				if store.fail then error("fora do ar") end
				return store.data[key]
			end,
			UpdateAsync = function(_, key, fn, seconds)
				if store.fail then error("fora do ar") end
				local new = fn(store.data[key])
				if new ~= nil then
					HttpService:JSONEncode(new) -- o de verdade só guarda o que vira JSON
					store.data[key], store.seconds = new, seconds
					store.sets += 1
				end
				return new
			end,
		}
	end },
}

local ok, err = xpcall(function()
	local Config, RR, TR = require(Shared.Config), require(Shared.RaceRules), require(Shared.TreadmillRules)
	local Formulas = require(Shared.Formulas)
	local C = Config.Race
	local Registry = require(GameFolder.Registry)
	local events, notes = {}, {}
	local rec = { FireClient = function() end, FireAllClients = function() end }
	Registry.Remotes = { Effect = rec, Alarm = rec, Notify = rec, State = rec,
		Event = { FireAllClients = function() end, FireClient = function(_, who, kind, data) table.insert(events, { who = who, kind = kind, data = data }) end },
		NotifyPlayer = function(who, key) table.insert(notes, { who = who, key = key }) end, NotifyAll = function() end }
	Registry.Data = { Get = function(p) return p.profile end }
	Registry.RateLimit = { Allow = function() return true end }
	local lots, logs = {}, {}
	Registry.Plots = { Of = function() return nil end, Models = function() return lots end, OwnerOf = function(plot) return plot.owner end, HolderOf = function(plot) return plot.owner end,
		IsInside = function(p, plot) return plot.inside == p end, IndexOf = function() return nil end }
	local ranked = {}
	Registry.Ranking = { Earned = function(p, n) ranked[p] = (ranked[p] or 0) + n end }
	Registry.Store = { SpeedTimes = function(p) return p.turbo or 1 end, Has = function() return false end }
	for _, name in { "Economy", "Carry", "Combat", "Escape", "Race" } do
		Registry[name] = require(GameFolder[name])
	end
	local Race, Economy, Carry, Combat, Escape = Registry.Race, Registry.Economy, Registry.Carry, Registry.Combat, Registry.Escape
	Registry.Analytics = { Log = function(p, event, value, fields) table.insert(logs, { p = p, event = event, value = value, runners = fields and fields.runners }) end }
	Economy.Push = function() end

	-- o chão da corrida (o mapa publicado é o antigo): uma peça comprida, logo abaixo de onde o raio do servidor começa
	local TOP = 9
	local floor = Instance.new("Part")
	floor.Name, floor.Anchored, floor.Size, floor.Position, floor.Parent = "ChaoDoEnsaio", true, Vector3.new(1500, 1, 120), Vector3.new(640, TOP - 0.5, 0), Workspace

	local bones = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	local noop = { Connect = function() return { Disconnect = function() end } end }
	local lastId = 100
	local function person(name, level, over)
		local body = bones:Clone()
		body.Name, body.Parent = name, Workspace
		body.HumanoidRootPart.Anchored = true
		body:PivotTo(CFrame.new(300, TOP + 3, 0))
		body:SetAttribute("Stamina", 100)
		body:SetAttribute("MaxStamina", 100)
		body:SetAttribute("Knocked", false)
		body:SetAttribute("Carrying", 0)
		lastId += 1
		local data = defaultData()
		data.Tutorial, data.Wallet, data.Farm = Config.Tutorial.Steps + 1, 1000, 3
		data.Treadmill = { Tier = 6, Level = level, Bar = 0 }
		local attrs = Instance.new("Folder")
		local p = { Name = name, DisplayName = name .. "!", UserId = lastId, Parent = Players, Character = body, CharacterRemoving = noop, profile = { Data = data }, legs = 0,
			GetAttribute = function(_, k) return attrs:GetAttribute(k) end, SetAttribute = function(_, k, v) attrs:SetAttribute(k, v) end,
			GetAttributeChangedSignal = function(_, k) return attrs:GetAttributeChangedSignal(k) end }
		for k, v in over or {} do (p :: any)[k] = v end
		Economy.RefreshSpeed(p :: any)
		table.insert(people, p)
		return p
	end
	local function gone(p) -- saiu do jogo, como o Main faz: o gancho dos sistemas e depois some
		Race.OnPlayerRemoving(p)
		p.Parent = nil
		p.Character:Destroy()
		table.remove(people, table.find(people, p))
	end
	local function clear() for _, p in table.clone(people) do gone(p) end end
	local function walk(p) return p.Character.Humanoid.WalkSpeed end
	local function at(p) return p.Character.HumanoidRootPart.Position end
	local function said(p, key) local n = 0 for _, note in notes do if note.who == p and note.key == key then n += 1 end end return n end
	local function got(p, kind) local list = {} for _, e in events do if e.who == p and e.kind == kind then table.insert(list, e.data) end end return list end
	local function near(a, b, slack) return type(a) == "number" and math.abs(a - b) <= slack end

	-- o relógio e as pernas de mentira: um passo do servidor a cada C.Check, e cada um anda o que o WalkSpeed dele deixa
	local noon = math.floor(Workspace:GetServerTimeNow() / 86400) * 86400 + 15 * 3600 -- meio-dia em Brasília
	local clock = noon
	Race.Now = function() return clock end
	local function advance(to, watch)
		while clock < to - 1e-6 do
			clock = math.min(to, clock + C.Check)
			for _, p in people do
				local body = p.Character
				if p.legs ~= 0 and body and body.Parent then
					local here = body.HumanoidRootPart.Position
					local side = math.clamp((p.aim or 0) - here.Z, -0.6, 0.6) -- sem mira, corre pela linha do meio, onde não passa garrafinha
					body:PivotTo(body:GetPivot() + Vector3.new(-walk(p) * p.legs * C.Check, 0, side))
					if p.stop and here.X <= p.stop then p.legs = 0 end
				end
			end
			Race.Step(clock)
			if watch then watch() end
		end
	end
	local round = 0
	local function nextStart() round += 1 return noon + round * C.Every + C.Offset end
	local function minutes(m, p) return RR.Money(m, Formulas.FarmIncome(p.profile.Data.Farm)) end

	-- 1) quem entra e quem não entra
	Race.Step(clock)
	local start = nextStart()
	local slow, mid, fast, late = person("Lento", 0), person("Medio", 10), person("Rapido", 80, { turbo = 2 }), person("Atrasado", 40)
	r.turbo = { walk(fast), TR.Speed(80) * 2 }
	advance(start - C.Card - 1)
	r.early = { Race.Join(slow), slow:GetAttribute("RaceIn") == nil, #notes }
	advance(start - C.Card + 1)
	local reasons = {}
	local function refused(key, p, undo)
		notes = {}
		reasons[key] = Race.Join(p) == false and said(p, key) == 1 and #notes == 1 and p:GetAttribute("RaceIn") == nil
		undo()
	end
	slow.profile.Data.Tutorial = 2
	refused("RACE_NO_LEARNING", slow, function() slow.profile.Data.Tutorial = Config.Tutorial.Steps + 1 end)
	slow.Character:SetAttribute("Knocked", true)
	refused("RACE_NO_DOWN", slow, function() slow.Character:SetAttribute("Knocked", false) end)
	local bag = Carry.Give(slow, { Kind = "shop", Amount = 50, ShopId = "Pastelaria" })
	refused("RACE_NO_CARRYING", slow, function() Carry.OnPlayerRemoving(slow) slow.Character:SetAttribute("Carrying", 0) end)
	slow:SetAttribute("Chased", true)
	refused("RACE_NO_CHASED", slow, function() slow:SetAttribute("Chased", nil) end)
	lots = { { owner = mid, inside = slow } }
	refused("RACE_NO_INVADING", slow, function() lots = {} end)
	Registry.Zipline = { IsRiding = function(p) return p == slow end }
	refused("RACE_NO_BUSY", slow, function() Registry.Zipline = nil end)
	r.reasons, r.bag = reasons, bag == true
	notes, events = {}, {}
	r.join = { Race.Join(slow), Race.Join(mid), Race.Join(fast), Race.Join(late), slow:GetAttribute("RaceIn") == start }
	Race.Leave(mid)
	r.leave = mid:GetAttribute("RaceIn") == nil
	Race.Join(mid)

	-- 2) a hora: quem ficou com a polícia atrás depois de apertar fica de fora; os outros vão para a linha
	late:SetAttribute("Chased", true)
	mid:SetAttribute("Medal", 1) -- a da corrida passada cai agora
	advance(start - 0.05)
	r.before = { Workspace:GetAttribute("RaceAt") == nil, near(at(slow).X, 300, 0.01) }
	advance(start + 0.05)
	r.at = Workspace:GetAttribute("RaceAt") == start
	r.late = { said(late, "RACE_NO_CHASED"), late:GetAttribute("Racing") == nil, late:GetAttribute("RaceIn") == nil, near(at(late).X, 300, 0.01) }
	late:SetAttribute("Chased", nil)
	r.medalGone = mid:GetAttribute("Medal") == nil
	local runners = { slow, mid, fast }
	r.line = {}
	for i, p in runners do
		local x, z = RR.Spot(i, 3)
		local root = p.Character.HumanoidRootPart
		local low = math.huge
		for _, limb in p.Character:GetChildren() do if limb:IsA("BasePart") and limb.Transparency < 1 then low = math.min(low, limb.Position.Y - limb.Size.Y / 2) end end
		r.line[i] = { near(at(p).X, x, 0.01) and near(at(p).Z, z, 0.01), root.CFrame.LookVector.X, low - TOP, walk(p), p:GetAttribute("Racing") == true, p:GetAttribute("RaceIn") == nil }
	end
	-- a rede: por mais de um segundo o servidor ainda lê a posição antiga do aparelho do lento (a perua acabou de levá-lo). Não é trapaça
	local spot = slow.Character:GetPivot()
	slow.Character:PivotTo(CFrame.new(300, TOP + 3, 0))
	advance(start + 1.6)
	slow.Character:PivotTo(spot)
	advance(start + 2)
	r.stale = { slow:GetAttribute("Racing") == true, said(slow, "RACE_FAST"), #got(slow, "RaceOut") }
	local waits = RR.Waits({ TR.Speed(0), TR.Speed(10), TR.Speed(80) })
	r.waits = {}
	for i, p in runners do r.waits[i] = near(p:GetAttribute("RaceGo"), RR.Go(start) + waits[i], 1e-3) end
	r.wait = waits
	r.told = { #got(slow, "RaceStart"), #got(slow, "RaceStart")[1].List, got(slow, "RaceStart")[1].Ghost == nil, #got(late, "RaceStart") }

	-- 3) os outros sistemas sabem
	r.others = {
		Unseen = (Escape.StateOf(slow)) == true, Seen = (Escape.StateOf(late)) == false,
		Hit = Combat.DamagePlayer(slow, 30, nil, "police"), Stamina = slow.Character:GetAttribute("Stamina"),
		Give = (Carry.Give(slow, { Kind = "shop", Amount = 50, ShopId = "Pastelaria" })), Tool = (Escape.Use(slow, "Smoke")),
		Racing = Race.IsRacing(slow) and not Race.IsRacing(late),
	}
	Economy.RefreshSpeed(fast)
	r.held = walk(fast) -- nem o turbo faz sair antes

	-- 4) cada um sai na sua vez; a arrancada
	for _, p in runners do p.legs = 1 p.stop = C.To - 12 end
	local opened = {}
	local function watch() for _, p in runners do if not opened[p] and walk(p) > 0 then opened[p] = clock end end end
	local go = RR.Go(start)
	advance(go - 0.05, watch)
	Race.Push(slow, go - 0.05) -- dentro da janela, um tiquinho antes
	Race.Push(mid, go - 0.05) -- a vez dele ainda não chegou: queimou a chance
	r.still = { near(at(slow).X, (RR.Spot(1, 3)), 0.01), walk(slow) }
	advance(go + 1, watch)
	r.dash = { walk(slow), got(slow, "RaceDash")[1].Result, got(mid, "RaceDash")[1].Result, slow.Character:GetAttribute("RaceBoost") ~= nil }
	advance(go + C.Dash.Seconds + 0.5, watch)
	r.after = walk(slow)
	advance(go + waits[3] + 1, watch)
	r.opened = {}
	for i, p in runners do r.opened[i] = opened[p] and opened[p] - p:GetAttribute("RaceGo") or -1 end
	r.speeds = { walk(slow), walk(mid), walk(fast), TR.Speed(0), TR.Speed(10), TR.Speed(80) }
	-- uma garrafinha: o lento mira na próxima à frente
	local bottles = RR.Bottles(start)
	local target = nil
	for _, b in bottles do if b.X < at(slow).X - 30 and (not target or b.X > target.X) then target = b end end
	slow.aim = target.Z
	local boosted = 0
	advance(clock + (at(slow).X - target.X) / TR.Speed(0) + 1, function() boosted = math.max(boosted, walk(slow)) end)
	slow.aim = nil
	r.bottle = { boosted, TR.Speed(0) * C.Bottle.Times }

	-- 5) a chegada
	local wallets = {}
	for _, p in runners do wallets[p] = p.profile.Data.Wallet end
	advance(RR.Over(start) - 0.5)
	r.finish = {}
	for i, p in runners do
		local e = got(p, "RaceFinish")[1] or {}
		r.finish[i] = { Time = p:GetAttribute("RaceTime") or 0, Place = p:GetAttribute("RacePlace") or 0, Paid = p.profile.Data.Wallet - wallets[p], Ranked = ranked[p] or 0, Event = e,
			Racing = p:GetAttribute("Racing") == true, Walk = walk(p), Save = p.profile.Data.Race, Run = RR.Run(TR.Speed(p.profile.Data.Treadmill.Level)), Medal = p:GetAttribute("Medal") or 0 }
	end
	r.money = { minutes(C.Prize.Places[1], slow), minutes(C.Prize.Places[2], slow), minutes(C.Prize.Places[3], slow) }
	-- o recorde: é o melhor tempo, foi para os outros servidores com a chave do dia e a hora de sumir, e o tênis dourado é de quem o fez
	task.wait(0.1)
	advance(clock + 1.2)
	local day = tostring(RR.Day(clock))
	r.record = { Shown = Workspace:GetAttribute("RaceRecord"), Best = fast:GetAttribute("RaceTime"), Store = store.data[day] and store.data[day].Time, Id = store.data[day] and store.data[day].Id == fast.UserId,
		Splits = store.data[day] and #store.data[day].Splits, Name = store.name, Until = (store.seconds or 0) - RR.Until(clock), King = fast:GetAttribute("RaceKing") == true, Other = slow:GetAttribute("RaceKing") == nil }
	-- 6) o pódio: uma vez só, para todo mundo, com a câmera só para quem ainda está ali
	local pod = got(late, "RacePodium")
	r.podium = { Times = #got(slow, "RacePodium"), Everyone = #pod, List = {}, Watch = got(slow, "RacePodium")[1] and got(slow, "RacePodium")[1].Watch, Far = pod[1] and pod[1].Watch }
	for i, row in pod[1] and pod[1].List or {} do r.podium.List[i] = { row.Place, row.Id == runners[row.Place].UserId or row.Id, row.Time } end
	r.over = { Workspace:GetAttribute("RaceAt") == nil, Workspace:GetAttribute("RaceLast") == nil, Workspace:GetAttribute("RaceEnd") == nil }
	r.logs = #logs
	clear()

	-- 7) quem trapaceia: o que pula para a chegada, o que mexe na velocidade e o que sai antes da vez; e o honesto não perde nada com isso
	start = nextStart()
	advance(start - 30)
	local jump, speeder, rusher, fair = person("Pulo", 10), person("Veloz", 10), person("Afobado", 60), person("Honesto", 10)
	for _, p in people do Race.Join(p) end
	events, notes = {}, {}
	advance(RR.Go(start) - 1)
	rusher.Character:PivotTo(CFrame.new(C.From - 60, TOP + 3, 0)) -- antes do JÁ!
	local his = rusher:GetAttribute("RaceGo")
	advance(RR.Go(start) + 1)
	jump.Character:PivotTo(CFrame.new(C.To - 3, TOP + 3, 0))
	speeder.legs, fair.legs, fair.stop = 2.5, 1, C.To - 5
	advance(his)
	r.rusher = { rusher:GetAttribute("Racing") == nil, said(rusher, "RACE_FAST") } -- na vez dele já está fora: não chegou a correr
	advance(RR.Over(start) - 5)
	r.cheats = {}
	for i, p in { jump, speeder, rusher } do
		r.cheats[i] = { p:GetAttribute("RaceTime") == nil, p.profile.Data.Wallet == 1000, p.profile.Data.Race.Runs == 0, said(p, "RACE_FAST"), p:GetAttribute("Racing") == nil, walk(p) == TR.Speed(p.profile.Data.Treadmill.Level) }
	end
	r.fair = { fair:GetAttribute("RacePlace"), fair:GetAttribute("RaceTime"), RR.Run(TR.Speed(10)) }
	clear()

	-- 8) quem sai do jogo no meio, quem morre, quem desiste e quem dorme na linha: nenhum deles segura o pódio de quem chegou
	start = nextStart()
	advance(start - 30)
	local quit, dead, bored, asleep, ends = person("Saiu", 10), person("Caiu", 10), person("Desistiu", 10), person("Dormiu", 10), person("Chegou", 50)
	local hitch = person("Caroneiro", 10) -- entrou só para a perua o levar até o fim da avenida
	hitch.Character:PivotTo(CFrame.new(120, TOP + 3, 7))
	for _, p in people do Race.Join(p) end
	events, notes = {}, {}
	advance(start + 1)
	local taken = at(hitch).X
	advance(start + 3)
	Race.Leave(hitch)
	r.hitch = { taken > C.From, (at(hitch) - Vector3.new(120, TOP + 3, 7)).Magnitude < 0.01, hitch:GetAttribute("Racing") == nil, walk(hitch) == TR.Speed(10), (got(hitch, "RaceOut")[1] or {}).Why, hitch.profile.Data.Race.Runs }
	-- a arrancada com a rede lenta: vale o ping que o servidor mede, não o que a tela diz
	asleep.GetNetworkPing = function() return 0.4 end
	advance(RR.Go(start) + 0.5)
	Race.Push(asleep, RR.Go(start) + 0.05)
	Race.Push(quit, RR.Go(start) + 0.05)
	r.ping = { got(asleep, "RaceDash")[1].Result, got(quit, "RaceDash")[1].Result }
	for _, p in { quit, dead, bored, ends } do p.legs = 1 end
	ends.stop = C.To - 5
	advance(RR.Go(start) + 8)
	gone(quit)
	local oldBody = dead.Character
	dead.Character = bones:Clone()
	dead.Character.Parent = Workspace
	oldBody:Destroy()
	Race.Leave(bored)
	bored.legs = 0
	advance(clock + 0.3)
	r.bored = (at(bored) - Vector3.new(300, TOP + 3, 0)).Magnitude < 0.01 -- correu um pedacinho e desistiu: também volta
	r.left = { dead:GetAttribute("Racing") == nil, (got(dead, "RaceOut")[1] or {}).Why, bored:GetAttribute("Racing") == nil, (got(bored, "RaceOut")[1] or {}).Why, walk(bored) == TR.Speed(10),
		dead.profile.Data.Wallet + bored.profile.Data.Wallet == 2000 }
	local crossed, done = nil, nil
	advance(RR.Over(start) - 0.2, function()
		if ends:GetAttribute("RaceTime") and not crossed then crossed = clock end
		if #got(ends, "RacePodium") > 0 and not done then done = clock end
	end)
	r.waited = { crossed ~= nil, done and crossed and done - crossed or -1, asleep:GetAttribute("Racing") == true, Workspace:GetAttribute("RaceAt") == start }
	clear()
	-- quem não chega a tempo: o que correu de verdade ganha a participação, o que dormiu não
	start = nextStart()
	advance(start - 30)
	asleep = person("Dormiu", 10)
	local weak = person("Fraco", 0)
	for _, p in people do Race.Join(p) end
	advance(start + 1)
	weak.legs = 0.47 -- a 47% do nível 0 a pista leva 101 s: passa do limite
	advance(RR.Over(start) - 0.2)
	r.stillOn = { asleep:GetAttribute("Racing") == true, weak:GetAttribute("Racing") == true }
	local where = at(weak)
	weak.legs = 0
	advance(RR.Over(start) + 0.3)
	r.limit = { (got(asleep, "RaceOut")[1] or {}).Why, asleep.profile.Data.Wallet - 1000, (got(weak, "RaceOut")[1] or {}).Why, weak.profile.Data.Wallet - 1000, minutes(C.Prize.Join, weak), weak.profile.Data.Race.Runs, asleep.profile.Data.Race.Runs,
		(at(weak) - where).Magnitude < 5, walk(weak) == TR.Speed(0) }
	advance(start + RR.Long())
	r.closed = Workspace:GetAttribute("RaceAt") == nil
	clear()

	-- 9) sozinho corre contra o fantasma do recorde de hoje; o recorde melhor de outro servidor chega no último minuto e não é apagado
	start = nextStart()
	store.data[day] = { Time = 15, Id = 77, Splits = { 3.1, 6.2, 9.4, 12.4 } } -- melhor que o do nível 80 (15,8 s)
	local solo = person("Sozinho", 80)
	solo.profile.Data.Race = { Day = RR.Day(clock), Runs = C.Prize.Full, Best = 60 }
	events = {}
	advance(start - 40)
	task.wait(0.1)
	r.pulled = { Workspace:GetAttribute("RaceRecord") == 15 }
	Race.Join(solo)
	advance(start + 0.2)
	solo.legs, solo.stop = 1, C.To - 5
	local ghost = (got(solo, "RaceStart")[1] or {}).Ghost
	r.ghost = ghost ~= nil and ghost.Time == 15 and #ghost.Splits == 4
	advance(RR.Over(start) - 20)
	task.wait(0.1)
	advance(clock + 1.2)
	r.solo = { solo:GetAttribute("RacePlace"), solo.profile.Data.Wallet - 1000, minutes((C.Prize.Places[1] + C.Prize.Own) * C.Prize.Rest, solo), store.data[day].Time, Workspace:GetAttribute("RaceRecord"), solo.profile.Data.Race.Runs, solo:GetAttribute("RaceKing") == nil }
	clear()

	-- 10) o MemoryStore fora do ar: vale o recorde daqui, a corrida não para. E à meia-noite de Brasília o recorde zera
	store.fail = true
	clock = noon + 86400 -- o dia seguinte
	round = 144
	Race.Step(clock)
	task.wait(0.1)
	r.midnight = Workspace:GetAttribute("RaceRecord") == nil
	start = nextStart()
	advance(start - 30)
	local alone = person("Teimoso", 80)
	Race.Join(alone)
	advance(start + 0.2)
	alone.legs, alone.stop = 1, C.To - 5
	advance(RR.Over(start) - 20)
	task.wait(0.1)
	advance(clock + 1.2)
	r.offline = { alone:GetAttribute("RaceTime") ~= nil, Workspace:GetAttribute("RaceRecord") == alone:GetAttribute("RaceTime"), alone:GetAttribute("RaceKing") == true, store.data[tostring(RR.Day(clock))] == nil }
	store.fail = false
	clear()

	-- 11) ninguém apertou CORRER: nada acontece. O servidor acordou tarde: a perua não sai mais nesta volta
	start = nextStart()
	advance(start + 5)
	r.nobody = Workspace:GetAttribute("RaceAt") == nil
	start = nextStart()
	advance(start - 10)
	local slept = person("Travou", 10)
	Race.Join(slept)
	clock = start + 20
	Race.Step(clock)
	r.stuck = { Workspace:GetAttribute("RaceAt") == nil, slept:GetAttribute("Racing") == nil }
	clear()
	floor:Destroy()
end, debug.traceback)
r.serverErr = if ok then false else tostring(err)
"""

OURS = ("[Race]", "[Economy]", "[Carry]", "[Combat]", "[Escape]")
WARNED = ("[Race] o recorde dos outros servidores não veio", "[Race] o recorde não foi para os outros servidores")  # o MemoryStore fora do ar, de propósito


def near(a, b, slack):
    return isinstance(a, (int, float)) and abs(a - b) <= slack


def check(result):
    lines, bad = [], 0

    def row(ok, text, got=None):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok    " if ok else "FALHOU ") + text + ("" if ok or got is None else f" (veio {json.dumps(got, ensure_ascii=False)[:600]})"))

    r = result["r"]
    if r.get("serverErr"):
        row(False, "a parte do servidor não terminou: " + r["serverErr"])
        return lines, bad
    row(r["early"] == [False, True, 0], "antes do último minuto o CORRER não vale", r["early"])
    row(r["bag"] and len(r["reasons"]) == 6 and all(r["reasons"].values()),
        "aprendendo, tonto, com malote, com a polícia atrás, na base dos outros ou na tirolesa: não entra, com um aviso só, o certo", r["reasons"])
    row(r["join"] == [True] * 5 and r["leave"], "no último minuto o CORRER guarda o lugar, e dá para desistir e voltar", [r["join"], r["leave"]])
    row(all(r["before"]) and r["at"], "nada acontece antes da hora, e na hora a corrida começa", [r["before"], r["at"]])
    row(r["late"] == [1, True, True, True], "quem ficou com a polícia atrás depois de apertar fica de fora, com o aviso, onde estava", r["late"])
    row(all(x[0] and x[1] < -0.999 and -0.1 < x[2] < 0.6 and x[3] == 0 and x[4] and x[5] for x in r["line"]),
        "na linha: cada um no lugar dele, virado para a praça, de pé no chão e parado", r["line"])
    row(r["stale"] == [True, 0, 0], "uma posição antiga que ainda chega do aparelho dele logo depois da perua não tira ninguém da corrida", r["stale"])
    row(all(r["waits"]) and r["wait"][0] == 0 and 0 < r["wait"][1] < r["wait"][2] <= 14, f"a largada por vez: {r['wait']} s de espera", r["waits"])
    row(r["told"] == [1, 3, True, 0], "a tela de cada corredor recebe a largada com os três (e sem fantasma, porque não está sozinho)", r["told"])
    o = r["others"]
    row(o["Unseen"] and o["Seen"] and o["Racing"] and o["Hit"] is False and o["Stamina"] == 100 and o["Give"] is False and o["Tool"] is False,
        "a polícia não o vê, golpe não o acerta, ele não pega malote nem usa a fumaça; quem não corre continua normal", o)
    row(r["turbo"][0] == r["turbo"][1] and r["held"] == 0, "nem o turbo da loja faz alguém sair antes da vez", [r["turbo"], r["held"]])
    row(all(0 <= x <= 0.11 for x in r["opened"]), "cada um pode andar na hora exata dele (no passo seguinte, no pior caso)", r["opened"])
    row(r["still"] == [True, 0] and near(r["dash"][0], 30, 0.01) and r["dash"][1:] == ["hit", "early", True] and near(r["after"], 24, 0.01),
        "arrancada: no JÁ! dá 125% por 3 s (24 vira 30 e volta); antes da vez queima a chance", [r["still"], r["dash"], r["after"]])
    row(all(near(a, b, 0.01) for a, b in zip(r["speeds"][:3], r["speeds"][3:])), "correndo, cada um tem a velocidade da esteira (sem o turbo)", r["speeds"])
    row(near(r["bottle"][0], r["bottle"][1], 0.01), "a garrafinha dá 120%", r["bottle"])
    f = r["finish"]
    row(near(f[0]["Time"], f[0]["Run"] - 1.6, 0.6) and all(near(x["Time"], x["Run"], 0.4) for x in f[1:]) and not any(x["Racing"] for x in f),
        "o tempo de cada um é o das pernas dele, contado da saída dele (o lento ganhou um pouco com a arrancada e a garrafinha)",
        [[x["Time"], x["Run"]] for x in f])
    row(sorted(x["Place"] for x in f) == [1, 2, 3] and all(x["Paid"] == r["money"][x["Place"] - 1] == x["Ranked"] == x["Event"]["Money"] for x in f),
        f"o prêmio é o do lugar, uma vez só, e conta no ranking: {r['money']}", [[x["Place"], x["Paid"], x["Ranked"]] for x in f])
    row(all(x["Save"]["Runs"] == 1 and x["Save"]["Best"] == x["Time"] and x["Medal"] == x["Place"] for x in f), "o save guarda a corrida e o melhor tempo; a medalha é a do lugar", f)
    row(near(f[2]["Walk"], r["turbo"][1], 0.01) and near(f[0]["Walk"], 24, 0.01), "ao cruzar, tudo volta ao normal (o turbo também)", [x["Walk"] for x in f])
    k = r["record"]
    row(k["Shown"] == k["Best"] == k["Store"] and k["Id"] and k["Splits"] == 4 and k["Name"] == "CorridaRecorde" and k["Until"] >= 3600 and k["King"] and k["Other"],
        f"o recorde de hoje ({k['Shown']} s) é de quem o fez (tênis dourado), foi para os outros servidores e some sozinho depois da meia-noite", k)
    p = r["podium"]
    row(p["Times"] == 1 and p["Everyone"] == 1 and p["Watch"] is True and p["Far"] is False and [x[0] for x in p["List"]] == [1, 2, 3] and all(r["over"]),
        "o pódio sai uma vez, com os três; a câmera vai só para quem está ali; depois a corrida some", [p, r["over"]])
    row(r["logs"] == 3, "cada corredor vira uma linha no registro", r["logs"])
    row(r["rusher"] == [True, 1] and all(x == [True, True, True, 1, True, True] for x in r["cheats"]),
        "quem pula para a chegada, corre demais ou sai antes da vez: fora, sem tempo, sem prêmio, com um aviso, e a velocidade dele volta", [r["rusher"], r["cheats"]])
    row(r["fair"][0] == 1 and near(r["fair"][1], r["fair"][2] + 1.1, 0.4), "e o honesto do lado chega em primeiro", r["fair"])
    row(r["hitch"] == [True, True, True, True, "left", 0] and r["bored"],
        "desistir antes do JÁ! (ou logo depois) devolve a pessoa para onde a perua a pegou: não é carona", [r["hitch"], r["bored"]])
    row(r["ping"] == ["hit", "late"], "arrancada: num celular lento vale o ping que o servidor mede; numa rede boa, 0,25 s", r["ping"])
    row(r["left"] == [True, "died", True, "left", True, True], "quem morre ou desiste no meio sai na hora, sem prêmio, e volta ao normal", r["left"])
    w = r["waited"]
    row(w[0] and near(w[1], 1.5, 0.3) and w[2] and w[3], "quem dormiu na linha não segura o pódio de quem chegou, e ainda pode correr até o limite", w)
    m = r["limit"]
    row(r["stillOn"] == [True, True] and m[0] == "time" and m[1] == 0 and m[2] == "time" and m[3] == m[4] and m[5] == 1 and m[6] == 0 and m[7] and m[8],
        "no limite de 90 s: quem correu de verdade ganha a participação e fica onde está; quem dormiu, nada", m)
    row(r["closed"], "e a corrida acaba dentro do tempo dela")
    row(r["pulled"] == [True] and r["ghost"], "o recorde melhor de outro servidor chega antes da largada, e quem corre sozinho tem o fantasma dele", [r["pulled"], r["ghost"]])
    s = r["solo"]
    row(s[0] == 1 and s[1] == s[2] and s[3] == 15 == s[4] and s[5] == 7 and s[6], "a 7ª corrida do dia paga um quarto, com o bônus de bater o próprio tempo; um tempo pior não apaga o recorde", s)
    row(r["midnight"], "à meia-noite de Brasília o recorde zera")
    row(all(r["offline"]), "com o MemoryStore fora do ar vale o recorde deste servidor", r["offline"])
    row(r["nobody"] and all(r["stuck"]), "sem ninguém, nada acontece; e se o servidor engasga na hora, a perua não sai atrasada", [r["nobody"], r["stuck"]])
    return lines, bad


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    lines, over = game_check.sized([("do camburao", script)])
    print("\n".join(lines))
    if over:
        return 1
    result = game_check.run_one("do camburao", script, "240s")
    if result is None:
        return 1
    lines, bad = check(result)
    errors = [x for x in result["logs"] if (x["kind"] == "MessageError" or any(t in x["text"] for t in OURS)) and not any(w in x["text"] for w in WARNED)]
    print("\n".join(lines))
    print(("ok    " if not errors else "FALHOU ") + f"o Output fica sem erro nem aviso do jogo ({len(result['logs'])} linhas) " + "; ".join(x["text"][:200] for x in errors[:5]))
    bad += 1 if errors else 0
    print(f"\n{len(lines) + 1 - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
