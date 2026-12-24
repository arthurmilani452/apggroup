-- O hacker da vitrine do Lendário (Config.Hacker, Shared/HackRules, Game/Hacker): os números, os três desafios, quanto demora e a sessão inteira
local luau = require("@lune/luau")

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local R = t.require("ReplicatedStorage/Shared/HackRules")
	local Rng = t.require("ReplicatedStorage/Shared/Rng")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local LootSpots = t.require("ReplicatedStorage/Shared/LootSpots")
	local H = Config.Hacker
	local KINDS = { "Dial", "Lights", "Wires" }

	local function near(a, b)
		return math.abs(a - b) < 1e-9
	end

	-- as cinco lojas que têm lugar de Lendário, e só elas; mais travas nas zonas de longe
	local legendary, count = {}, 0
	for _, spot in LootSpots do
		if spot.Rarity == "Lendario" then
			legendary[spot.ShopId] = true
		end
	end
	local byZone = {}
	for id, def in H.Shops do
		count += 1
		t.check(legendary[id] == true, id .. " não tem lugar de Lendário")
		byZone[Config.Shops[id].Zone] = def.Locks
	end
	t.eq(count, 5)
	t.eq(table.concat(byZone, ","), "2,2,3,3,4")
	for _, kind in KINDS do
		for name, list in H[kind] :: any do
			t.check(type(list) ~= "table" or #list == 4, kind .. "." .. name .. ": quatro linhas")
		end
	end
	t.eq((Config.Loot.Hold :: any).Lendario, nil, "o Lendário não se segura")
	t.eq(Config.Loot.Value.Lendario, 12, "o que ele paga não mudou")

	-- o desafio de cada trava: os três antes de repetir, nunca o mesmo duas vezes seguidas
	for seed = 1, 300 do
		local plan = R.Plan(4, Rng.new(seed))
		t.eq(#plan, 4)
		local three = {}
		for i, kind in plan do
			t.check(H[kind] ~= nil, "desafio que não existe")
			t.check(kind ~= plan[i - 1], "o mesmo desafio duas vezes seguidas")
			if i <= 3 then
				three[kind] = true
			end
		end
		t.check(three.Dial and three.Lights and three.Wires, "os três antes de repetir")
	end

	-- o ponteiro
	for seed = 1, 200 do
		for level = 1, 4 do
			local r = R.New("Dial", level, Rng.new(seed), 100, H.Lead)
			t.eq(r.Total, H.Dial.Hits[level])
			t.eq(#r.Bands, r.Total)
			t.check(near(r.Start, 100 + H.Lead) and near(r.Stop, r.Start + H.Dial.Seconds))
			local half = H.Dial.Band[level] / 2
			for i, c in r.Bands do
				t.check(c - half > 0 and c + half < 1, "a faixa cabe no mostrador")
				t.check(i == 1 or math.abs(c - r.Bands[i - 1]) > 2 * half, "duas faixas no mesmo lugar")
			end
		end
	end
	local r = R.New("Dial", 1, Rng.new(3), 100, H.Lead)
	t.check(near(R.Pointer(r, r.Start), 0) and near(R.Pointer(r, r.Start + 1.2), 1) and near(R.Pointer(r, r.Start + 2.4), 0), "vai e volta")
	t.check(near(R.Pointer(r, r.Start - 5), 0), "antes de valer fica parado")
	-- a hora em que o ponteiro passa no meio da faixa `c`, depois de `from`
	local function when(round, c, from)
		local sweep = H.Dial.Sweep[math.min(round.Level, 4)]
		for lap = 0, 40 do
			for _, x in { lap * 2 + c, lap * 2 + 2 - c } do
				local at = round.Start + x * sweep
				if at >= from then
					return at
				end
			end
		end
		error("não passa")
	end
	local at = when(r, r.Bands[1], r.Start + 0.2)
	t.eq(R.Answer(r, 1, at, nil, at + 0.1), "next", "acertou a primeira, com 0,1 s de rede")
	t.eq(R.Answer(r, 1, at, nil, at + 0.12), "stale", "a mesma batida de novo não conta nem erra")
	t.eq(R.Answer(r, 2, at + 0.05, nil, at + 0.2), "stale", "toque duplo")
	local at2 = when(r, r.Bands[2], at + 0.3)
	t.eq(R.Answer(r, 2, at2, nil, at2 + 0.05), "won")
	t.eq(R.Answer(r, 2, at2, nil, at2 + 0.06), "stale", "depois de vencer nada mais conta")
	r = R.New("Dial", 1, Rng.new(4), 100, H.Lead)
	local far = if r.Bands[1] > 0.5 then 0.02 else 0.98
	local miss = when(r, far, r.Start + 0.1)
	t.eq(R.Answer(r, 1, miss, nil, miss + 0.05), "wrong", "fora da faixa")
	r = R.New("Dial", 1, Rng.new(5), 100, H.Plug)
	t.eq(R.Answer(r, 1, r.Start - 0.3, nil, r.Start), "stale", "enquanto pluga ainda não vale")
	t.eq(R.Answer(r, 1, 108, nil, 105), "stale", "hora do futuro (cliente modificado)")
	t.eq(R.Answer(r, 1, 103, nil, 105), "stale", "hora velha demais")
	t.eq(R.Answer(r, 1, r.Stop + 0.1, nil, r.Stop + 0.2), "late")

	-- as luzes
	for seed = 1, 200 do
		for level = 1, 4 do
			local s = R.New("Lights", level, Rng.new(seed), 50, H.Lead)
			t.eq(#s.Order, H.Lights.Length[level])
			for i, pad in s.Order do
				t.check(pad >= 1 and pad <= H.Lights.Pads and pad % 1 == 0)
				t.check(pad ~= s.Order[i - 1], "a mesma luz duas vezes seguidas")
			end
			t.check(near(s.Stop - R.ShownAt(s), H.Lights.Seconds), "o tempo só conta depois das luzes")
		end
	end
	local s = R.New("Lights", 1, Rng.new(9), 50, H.Lead)
	t.eq(R.Answer(s, 1, s.Order[1], nil, 50.5), "stale", "antes de as luzes acabarem não vale")
	local now = R.ShownAt(s) + 0.5
	t.eq(R.Answer(s, 1, s.Order[1], nil, now), "next")
	t.eq(R.Answer(s, 2, s.Order[2], nil, now + 0.3), "next")
	t.eq(R.Answer(s, 3, s.Order[3], nil, now + 0.6), "won")
	s = R.New("Lights", 1, Rng.new(9), 50, H.Lead)
	t.eq(R.Answer(s, 1, s.Order[1] % 4 + 1, nil, now), "wrong")
	t.eq(s.Done, true)

	-- os fios
	for seed = 1, 200 do
		for level = 1, 4 do
			local w = R.New("Wires", level, Rng.new(seed), 10, H.Lead)
			local n = H.Wires.Count[level]
			t.eq(#w.Top, n)
			t.eq(#w.Bottom, n)
			local seen, crossed = {}, false
			for i, k in w.Top do
				t.check(k >= 1 and k <= H.Wires.Kinds and not seen[k], "tipo repetido")
				seen[k] = true
				t.check(table.find(w.Bottom, k) ~= nil, "fio sem par")
				crossed = crossed or w.Bottom[i] ~= k
			end
			t.check(crossed, "todos em pé: não é desafio")
		end
	end
	local w = R.New("Wires", 1, Rng.new(2), 10, H.Lead)
	t.eq(R.Answer(w, 1, 9, 1, 12), "bad", "fio que não existe")
	t.eq(R.Answer(w, 1, 1, nil, 12), "bad", "sem o encaixe")
	t.eq(R.Answer(w, 1, 1, table.find(w.Bottom, w.Top[1]), 12), "next")
	t.eq(R.Answer(w, 2, 1, table.find(w.Bottom, w.Top[1]), 12.1), "stale", "fio já ligado")
	t.eq(R.Answer(w, 2, 3, table.find(w.Bottom, w.Top[3]), 12.3), "next", "em qualquer ordem")
	t.eq(R.Answer(w, 3, 2, table.find(w.Bottom, w.Top[2]), 12.6), "won")
	w = R.New("Wires", 1, Rng.new(2), 10, H.Lead)
	t.eq(R.Answer(w, 1, 1, table.find(w.Bottom, w.Top[2]), 12), "wrong")

	-- lixo e tempo, iguais nos três
	for kind, a in { Dial = 100.9, Lights = 1, Wires = 1 } do
		local x = R.New(kind, 1, Rng.new(1), 100, H.Lead, H.First)
		t.check(near(x.Seconds, H[kind].Seconds + H.First), "a primeira vez dá mais tempo")
		for _, junk in { 0 / 0, math.huge, "1", {}, true } do
			t.eq(R.Answer(x, junk, a, 1, 101), "bad")
			t.eq(R.Answer(x, 1, junk, 1, 101), "bad")
			t.eq(R.Answer(x, 1, a, junk, 101), "bad")
		end
		t.eq(R.Answer(x, 7, a, 1, 101), "stale", "passo que não é o da vez")
		t.eq(x.Done, false)
		t.eq(R.Late(x, x.Stop + H.Slack - 0.01), false)
		t.eq(R.Late(x, x.Stop + H.Slack + 0.01), true)
		t.eq(R.Answer(x, 1, a, 1, x.Stop + H.Slack + 0.01), "late")
		t.eq(R.Late(x, x.Stop + 50), false, "já acabou: não acaba duas vezes")
		local view = R.View(x)
		t.eq(view.total, x.Total)
		t.eq(view.kind, kind)
	end

	-- quanto demora para quem acerta tudo, do toque ao item na mão: perto de 10 a 15 s, e a sessão nunca acaba no meio. A pessoa de mentira
	-- olha a tela por 0,5 s, bate no verde na passagem seguinte, repete uma luz a cada 0,45 s e liga um fio a cada 0,8 s
	local function solve(round)
		if round.Kind == "Dial" then
			local time = round.Start + 0.5
			for _, c in round.Bands do
				time = when(round, c, time) + 0.35
			end
			return time - 0.35
		elseif round.Kind == "Lights" then
			return R.ShownAt(round) + 0.3 + 0.45 * round.Total
		end
		return round.Start + 0.5 + 0.8 * round.Total
	end
	for id, def in H.Shops do
		local total, worst = 0, 0
		for seed = 1, 200 do
			local rng = Rng.new(seed)
			local plan = R.Plan(def.Locks, rng)
			local clock, lead = 0, H.Plug
			for k, kind in plan do
				local round = R.New(kind, def.Level + k - 1, rng, clock, lead)
				lead = H.Lead
				local done = solve(round)
				t.check(done < round.Stop, id .. ": sobra tempo para quem acerta")
				clock = done + (if k < def.Locks then H.Pause else 0)
			end
			total += clock
			worst = math.max(worst, clock)
		end
		local mean = total / 200
		t.check(mean > 6.5 and mean < 15.5, string.format("%s: %.1f s até a última trava", id, mean))
		t.check(worst + def.Locks * H.First < H.Session, id .. ": a sessão cabe com folga")
	end

	-- os textos, nas duas línguas
	for _, lang in { "pt", "en" } do
		local text = Strings[lang]
		for _, key in {
			"PROMPT_HACK", "HACK_PLUG", "HACK_DIAL", "HACK_LIGHTS_SHOW", "HACK_LIGHTS", "HACK_WIRES", "HACK_WRONG", "HACK_LATE", "HACK_OPEN", "HACK_DOWN_1",
			"HACK_DOWN_2", "HACK_DOWN_3", "HACK_RETRY", "HACK_BUSY", "HACK_AWAY", "HACK_GONE", "HACK_RUN", "HACK_HURT", "HACK_TIP_Dial", "HACK_TIP_Lights", "HACK_TIP_Wires",
		} do
			t.check(type(text[key]) == "string" and #text[key] > 0, lang .. ": falta " .. key)
		end
	end

	-- o texto do servidor: um caminho só de entrega, o alarme só no erro e na abertura, e ninguém pega o Lendário segurando
	local loot = t.readFile("avenida/src/ServerScriptService/Game/Loot.luau")
	local _, gives = string.gsub(loot, "Carry%.Give%(", "")
	t.eq(gives, 1, "uma entrega só no Loot")
	local hacker = t.readFile("avenida/src/ServerScriptService/Game/Hacker.luau")
	local _, delivers = string.gsub(hacker, "%.Deliver%(", "")
	t.eq(delivers, 1, "o hacker entrega num lugar só")
	local _, alarms = string.gsub(hacker, "\talarm%(", "")
	t.eq(alarms, 2, "o alarme toca no erro e na abertura, e em mais lugar nenhum")

	-------------------------------------------------------------------
	-- A sessão do servidor, com relógio, vitrine e jogadores de mentira
	-------------------------------------------------------------------
	local function world(shopId)
		local w: any = { now = 1000, events = {}, notes = {}, alarms = 0, delivered = 0, index = 7, live = true, why = {}, attrs = {} }
		local model = {
			SetAttribute = function(_, k, v)
				w.attrs[k] = v
			end,
			GetAttribute = function(_, k)
				return w.attrs[k]
			end,
		}
		w.vault = {
			ShopId = shopId, Model = model,
			Refuse = function(player)
				return if not w.live then "LOOT_TAKEN" else w.why[player]
			end,
			Round = function()
				return w.index
			end,
			Live = function()
				return w.live
			end,
			Deliver = function()
				if not w.live then
					return false
				end
				w.live = false
				w.delivered += 1
				return true
			end,
		}
		local registry = {
			Remotes = {
				Event = {
					FireClient = function(_, player, kind, data)
						table.insert(w.events, { player = player, kind = kind, data = data })
					end,
				},
				NotifyPlayer = function(_, key)
					table.insert(w.notes, key)
				end,
				HackKey = { OnServerEvent = { Connect = function() end } },
			},
			Shops = {
				StartAlarm = function()
					w.alarms += 1
				end,
			},
			Loot = {
				Vaults = function()
					return { w.vault }
				end,
			},
		}
		local services = {
			ReplicatedStorage = { Shared = { Config = Config, HackRules = R, Rng = Rng } },
			Workspace = {
				GetServerTimeNow = function()
					return w.now
				end,
			},
		}
		local env = setmetatable({
			game = {
				GetService = function(_, name)
					return services[name]
				end,
			},
			script = { Parent = { Registry = registry } },
			require = function(x)
				return x
			end,
			task = { spawn = function() end },
			warn = print,
		}, { __index = _G })
		w.sys = luau.load(hacker, { debugName = "Hacker", environment = env })()
		w.sys.Init()
		function w.last(kind)
			for i = #w.events, 1, -1 do
				if w.events[i].kind == kind then
					return w.events[i].data
				end
			end
			return nil
		end
		-- responde a rodada de agora só com o que a tela recebeu; stopAt = para antes desta resposta
		function w.play(player, stopAt)
			local v = w.last("HackRound")
			local round: any = { Kind = v.kind, Level = v.level, Start = v.start, Stop = v.stop, Seconds = v.seconds, Total = v.total, Step = 1, Done = false }
			local time = math.max(w.now, R.ShownAt(round)) + 0.3
			for step = 1, v.total do
				if step == stopAt then
					return v, step
				end
				local a, b
				if v.kind == "Dial" then
					time = when(round, v.bands[step], time)
					a = time
				elseif v.kind == "Lights" then
					a = v.order[step]
				else
					a, b = step, table.find(v.bottom, v.top[step])
				end
				w.now = time + 0.05
				w.sys.Answer(player, v.id, step, a, b)
				time += 0.35
			end
			return v, nil
		end
		function w.step(seconds)
			local stop = w.now + seconds
			while w.now < stop - 1e-6 do
				w.now = math.min(stop, w.now + H.Tick)
				w.sys.Step(w.now)
			end
		end
		return w
	end
	-- uma pessoa de mentira: o boneco parado num lugar (x), com os atributos dele
	local function person(id)
		local p: any = { UserId = id, Parent = true, x = 0, hits = {} }
		local root = setmetatable({
			IsA = function()
				return true
			end,
		}, {
			__index = function(_, key)
				return if key == "Position" then setmetatable({ x = p.x }, {
					__sub = function(a, b)
						return { Magnitude = math.abs(a.x - b.x) }
					end,
				}) else nil
			end,
		})
		p.Character = {
			GetAttribute = function(_, key)
				return p.hits[key]
			end,
			FindFirstChild = function()
				return root
			end,
		}
		return p
	end
	local ana, beto = person(11), person(22)

	for id, def in H.Shops do
		-- a rodada boa: uma trava por acerto, sem alarme até abrir, e o item uma vez só
		local w = world(id)
		t.eq(w.attrs.Locks, def.Locks, id .. ": as travas à vista")
		t.eq(w.attrs.Popped, 0)
		w.sys.Begin(ana, w.vault)
		t.eq(w.attrs.HeldBy, 11, id .. ": a vitrine é de quem tocou primeiro")
		t.check(near(w.last("HackRound").start, 1000 + H.Plug), id .. ": espera plugar")
		w.sys.Begin(beto, w.vault)
		t.eq(w.notes[#w.notes], "HACK_BUSY", "um hacker por vez")
		local kinds = {}
		for lock = 1, def.Locks do
			local v = w.play(ana, nil)
			t.eq(v.lock, lock, id .. ": a trava da vez")
			t.eq(v.locks, def.Locks)
			table.insert(kinds, v.kind)
			t.eq(w.attrs.Popped, lock, id .. ": uma trava por acerto")
			if lock < def.Locks then
				t.eq(w.alarms, 0, id .. ": acertando é silencioso")
				t.eq(w.delivered, 0)
				w.step(H.Pause + H.Tick)
			end
		end
		t.check(kinds[1] ~= kinds[2], id .. ": os desafios misturam")
		t.eq(w.alarms, 0, id .. ": abriu, e a cena passa em silêncio")
		t.eq(w.sys.Busy(ana), true, id .. ": e o laser ainda não queima quem está ali")
		w.step(H.Ring - H.Tick)
		t.eq(w.alarms, 0)
		w.step(H.Tick * 2)
		t.eq(w.alarms, 1, id .. ": o item saiu de lá, o alarme toca")
		t.eq(w.sys.Busy(ana), false)
		t.eq(w.delivered, 1)
		t.eq(w.last("HackEnd").reason, "open")
		t.eq(w.attrs.HeldBy, 0)
		w.play(ana, nil)
		w.step(2)
		w.sys.Begin(ana, w.vault)
		t.eq(w.delivered, 1, id .. ": uma entrega só")
		t.eq(w.attrs.Popped, def.Locks, id .. ": aberta e vazia até a rodada virar")
		-- a polícia devolveu o item: as travas fecham de novo
		w.live = true
		w.step(H.Tick * 2)
		t.eq(w.attrs.Popped, 0, id .. ": item de volta, vitrine trancada")
	end

	-- pegou e já saiu correndo: o alarme toca na hora
	local quick = world("Pastelaria")
	quick.sys.Begin(ana, quick.vault)
	quick.play(ana, nil)
	quick.step(H.Pause + H.Tick)
	quick.play(ana, nil)
	quick.step(H.Tick * 2)
	t.eq(quick.alarms, 0)
	ana.x += H.Near + 0.1
	quick.step(H.Tick)
	t.eq(quick.alarms, 1, "saiu do lugar com o item")
	quick.step(H.Ring * 2)
	t.eq(quick.alarms, 1, "um alarme só")

	-- o segurança acertou: larga o aparelho, sem outro alarme, e a trava que já soltou espera
	local guard = world("Eletronicos")
	ana.hits.LastHit = 900 -- a pancada de antes de começar não conta
	t.eq(guard.sys.Busy(ana), false)
	guard.sys.Begin(ana, guard.vault)
	t.eq(guard.sys.Busy(ana), true)
	guard.play(ana, nil)
	guard.step(H.Pause)
	t.eq(guard.attrs.HeldBy, 11)
	ana.hits.LastHit = guard.now
	guard.step(H.Tick)
	t.eq(guard.last("HackEnd").reason, "hit")
	t.eq(guard.notes[#guard.notes], "HACK_HURT")
	t.eq(guard.attrs.HeldBy, 0)
	t.eq(guard.alarms, 0)
	t.eq(guard.sys.Busy(ana), false)
	guard.step(Config.Alarm.Duration + 5)
	t.eq(guard.attrs.Popped, 1, "o alarme acabou e a trava ainda está solta: dá para voltar")
	guard.sys.Begin(ana, guard.vault)
	t.eq(guard.last("HackRound").lock, 2, "e continua de onde parou")
	guard.sys.Release(ana)
	t.check(string.find(t.readFile("avenida/src/ServerScriptService/Game/Guards.luau"), "Registry.Hacker.Busy(player)", 1, true) ~= nil, "o laser da Joalheria passa na frente da vitrine")

	-- errou: choque, alarme, e a trava que faltava continua
	local w = world("Joalheria")
	w.sys.Begin(ana, w.vault)
	w.play(ana, nil)
	w.step(H.Pause + H.Tick)
	local v = w.last("HackRound")
	w.now = R.ShownAt({ Stop = v.stop, Seconds = v.seconds }) + 0.4
	local wrong, plug
	if v.kind == "Dial" then
		wrong = when({ Level = v.level, Start = v.start }, if v.bands[1] > 0.5 then 0.02 else 0.98, w.now)
		w.now = wrong + 0.05
	elseif v.kind == "Lights" then
		wrong = v.order[1] % 4 + 1
	else
		wrong, plug = 1, table.find(v.bottom, v.top[2])
	end
	w.sys.Answer(ana, v.id, 1, wrong, plug)
	t.eq(w.attrs.Shock, 1, "choque")
	t.eq(w.alarms, 1, "errou: o alarme toca")
	t.eq(w.last("HackFail").reason, "wrong")
	t.eq(w.attrs.Popped, 1, "a trava que já soltou fica solta")
	t.eq(w.attrs.HeldBy, 11, "ele continua no aparelho")
	w.step(H.Retry - 0.3)
	t.eq(w.last("HackRound").id, v.id, "antes da hora não recomeça")
	w.step(0.5)
	t.check(w.last("HackRound").id ~= v.id and w.last("HackRound").kind == v.kind and w.last("HackRound").lock == 2, "a mesma trava de novo")
	w.sys.Answer(ana, v.id, 1, 1, 1)
	t.eq(w.attrs.Shock, 1, "resposta da rodada velha não vale")
	-- foi embora: sem outro alarme, a vitrine fica livre e, um tempo depois, fecha tudo
	w.why[ana] = ""
	local solved = w.last("HackRound")
	w.now = R.ShownAt({ Stop = solved.stop, Seconds = solved.seconds }) + 0.4
	w.play(ana, nil)
	t.eq(w.attrs.Popped, 1, "de longe nem o acerto conta")
	w.step(H.Tick)
	t.eq(w.last("HackEnd").reason, "away")
	t.eq(w.notes[#w.notes], "HACK_AWAY")
	t.eq(w.alarms, 1)
	t.eq(w.attrs.HeldBy, 0)
	w.step(H.ResetAfter - 1)
	t.eq(w.attrs.Popped, 1, "outro ainda pode continuar de onde parou")
	w.sys.Begin(beto, w.vault)
	t.eq(w.last("HackRound").lock, 2, "e continua")
	w.sys.Answer(beto, w.last("HackRound").id, "stop")
	t.eq(w.last("HackEnd").reason, "stop")
	w.step(H.ResetAfter + 1)
	t.eq(w.attrs.Popped, 0, "ninguém mexeu: as travas fecham")

	-- tonto, malote na mão, rodada virada, fuga e quem largou o celular
	for key, reason in { ROB_KNOCKED = "knocked", ROB_CARRYING = "stop" } do
		w = world("Posto")
		w.sys.Begin(ana, w.vault)
		w.why[ana] = key
		w.step(H.Tick)
		t.eq(w.last("HackEnd").reason, reason)
		t.eq(w.alarms, 0, key .. ": sem alarme")
		w.sys.Begin(ana, w.vault)
		t.eq(w.notes[#w.notes], key, "e avisa por que não pode")
		t.eq(w.attrs.HeldBy, 0)
	end
	w = world("Posto")
	w.sys.Begin(ana, w.vault)
	w.play(ana, nil)
	w.index += 1
	w.step(H.Tick * 2)
	t.eq(w.last("HackEnd").reason, "gone", "a rodada virou no meio")
	t.eq(w.attrs.Popped, 0, "vitrine nova, travas fechadas")
	t.eq(w.delivered, 0)
	w = world("Posto")
	w.sys.Begin(ana, w.vault)
	t.eq(w.sys.Release(ana), true, "fumaça: larga")
	t.eq(w.sys.Release(ana), false)
	t.eq(w.attrs.HeldBy, 0)
	w = world("Posto")
	w.sys.Begin(ana, w.vault)
	w.step(H.Plug + 20)
	t.eq(w.last("HackEnd").reason, "idle", "nem encostou na tela: um choque só e acabou")
	t.eq(w.attrs.Shock, 1)
	t.eq(w.attrs.HeldBy, 0)
	-- lixo do cliente modificado
	w = world("Pastelaria")
	w.sys.Answer(ana, 1, 1, 1, 1)
	w.sys.Begin(ana, w.vault)
	v = w.last("HackRound")
	for _, junk in { 0 / 0, math.huge, {}, "won", true } do
		w.sys.Answer(ana, junk, junk, junk, junk)
		w.sys.Answer(ana, v.id, junk, junk, junk)
		w.sys.Answer(ana, v.id, 1, junk, junk)
	end
	t.eq(w.attrs.Popped, 0)
	t.eq(w.delivered, 0)
	t.eq(w.attrs.HeldBy, 11, "o lixo não derruba a sessão")
end
