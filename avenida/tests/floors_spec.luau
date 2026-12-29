--[[
	Os ANDARES POR DENTRO da base: os números (Shared/FloorBook), as contas (Shared/FloorRules), a economia inteira do caminho, o elevador (Game/Home), o monte
	(Game/Floors) e o roubo (InvasionRules), com relógio, jogadores e teleporte falsos. A colisão, os botões e a invasão de verdade quem confere é o
	tools/smoke/andares_check.py, no servidor do Roblox. As telas: floors_tela_spec.luau.
]]
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Book = t.require("ReplicatedStorage/Shared/FloorBook")
	local Hall = t.require("ReplicatedStorage/Shared/HomeLayout")
	local HomeRules = t.require("ReplicatedStorage/Shared/HomeRules")
	local L = t.require("ReplicatedStorage/Shared/FloorLayout")
	local LevelBook = t.require("ReplicatedStorage/Shared/LevelBook")
	local LevelRules = t.require("ReplicatedStorage/Shared/LevelRules")
	local R = t.require("ReplicatedStorage/Shared/FloorRules")
	local Invasion = t.require("ReplicatedStorage/Shared/InvasionRules")
	local Home = t.require("ServerScriptService/Game/Home")
	local Floors = t.require("ServerScriptService/Game/Floors")
	local costs, income = Config.Farm.Costs, Config.Farm.Income
	local NOW, FULL = 1798500000, Book.Full
	local LAST = #LevelBook.Ores

	-------------------------------------------------------------------
	-- que andares a base tem
	-------------------------------------------------------------------
	t.eq(LAST, 8, "oito minérios"); t.eq(#Book.Times, LAST - 1, "sete andares, um por minério da Pedra em diante"); t.eq(#Book.Sizes, 5, "cinco tamanhos do monte")
	for n = 1, 30 do
		local _, index = LevelRules.Ore(n)
		t.eq(R.Top(n), if n < 4 then 1 else index, "o andar mais alto do nível " .. n)
		for _, floor in { 0, 1, 2.5, 9, -2, 0 / 0, "2", true } do
			t.check(not R.Has(n, floor), "não existe o andar " .. tostring(floor))
		end
		for floor = 2, LAST do
			t.eq(R.Has(n, floor), n >= LevelBook.Ores[floor].From, "nível " .. n .. ", andar " .. floor)
		end
	end
	t.eq(R.Ore(5).Id, "Ouro", "o andar é o número do minério")
	Book.On = false
	t.check(R.Top(30) == 1 and not R.Has(30, 2) and #R.Clean({ Since = { 1 } }, 30, NOW).Since == 0, "desligado: nenhum andar, em nenhum nível")
	Book.On = true

	-------------------------------------------------------------------
	-- o monte: enche em Full, também com o dono fora, até um cheio
	-------------------------------------------------------------------
	local save = R.Clean(nil, 11, NOW)
	t.eq(#save.Since, 3, "Pedra, Ferro e Aço"); t.eq(R.Fill(save, 2, NOW), 0, "o save antigo começa vazio")
	t.eq(R.Fill(save, 2, NOW + FULL / 2), 0.5, "metade do tempo, meio cheio"); t.eq(R.Fill(save, 2, NOW + FULL * 40), 1, "nunca passa de um cheio")
	t.eq(R.Fill(save, 5, NOW + FULL), 0, "andar que ele não tem"); t.eq(R.Fill(nil, 2, NOW), 0); t.eq(R.Fill({ Since = "x" }, 2, NOW), 0)
	local sizes = {}
	for _, fill in { 0, 0.04, 0.05, 0.24, 0.25, 0.5, 0.75, 0.97, 0.98, 1 } do
		table.insert(sizes, R.Size(fill))
	end
	t.eq(table.concat(sizes, " "), "0 0 1 1 2 3 4 4 5 5", "o tamanho do monte")
	t.eq(R.Take(save, 2, NOW + FULL * 0.03), 0, "quase nada: não sai"); t.eq(save.Since[1], NOW, "e o relógio não recomeça")
	t.eq(R.Take(save, 2, NOW + FULL / 4), 0.25, "leva o que tem"); t.eq(R.Take(save, 2, NOW + FULL / 4), 0, "a segunda vez não tem nada")
	t.eq(R.Fill(save, 3, NOW + FULL / 4), 0.25, "o do lado não muda")
	R.Back(save, 2, 0.25, NOW + FULL / 2)
	t.check(math.abs(R.Fill(save, 2, NOW + FULL / 2) - 0.5) < 1e-9, "o que volta soma com o que já encheu de novo")
	R.Back(save, 2, 3, NOW + FULL)
	t.eq(R.Fill(save, 2, NOW + FULL), 1, "sem passar de um cheio")
	R.Back(save, 8, 1, NOW); R.Back(save, 3, -1, NOW); R.Back(save, 3, 0 / 0, NOW)
	t.check(save.Since[7] == nil and R.Fill(save, 3, NOW) == 0, "devolver para um andar que não existe, ou um número torto, não muda nada")

	-- save torto e relógio que volta
	local bad = R.Clean({ Since = { 0 / 0, -5, "agora", NOW + 1e6, math.huge, NOW - 100, 0 } }, 30, NOW)
	t.eq(#bad.Since, 7, "todos os sete")
	for i, since in bad.Since do
		t.eq(since, if i == 6 then NOW - 100 else NOW, "o torto começa vazio, o bom fica (" .. i .. ")")
	end
	t.eq(R.Fill({ Since = { NOW + 500 } }, 2, NOW), 0, "relógio no futuro não enche nem dá número negativo")
	for _, raw in { false, 7, "x", {}, { Since = 5 }, { Since = { [9] = 1 } } } do
		t.eq(#R.Clean(raw, 4, NOW).Since, 1, "sempre um relógio por andar")
	end
	local up = R.Clean({ Since = { NOW - FULL } }, 7, NOW)
	t.check(R.Fill(up, 2, NOW) == 1 and R.Fill(up, 3, NOW) == 0, "a base subiu: o de antes fica cheio, o novo começa vazio")
	t.eq(#R.Clean(up, 1, NOW).Since, 0, "recomeçou do zero (a ficha limpa): sem andares")
	-- o texto do terreno
	t.eq(R.Encode(up, 7), (NOW - FULL) .. "," .. NOW); t.eq(R.Encode(nil, 7), "0,0", "sem save ainda"); t.eq(R.Encode(up, 3), "")
	local read = R.Decode(R.Encode(up, 7))
	t.check(R.Fill(read, 2, NOW) == 1 and R.Fill(read, 3, NOW) == 0 and R.Fill(R.Decode("0,0"), 2, NOW) == 0 and #R.Decode(nil).Since == 0, "a tela lê o mesmo")

	-------------------------------------------------------------------
	-- a economia
	-------------------------------------------------------------------
	-- o dono: o caminho do nível 1 ao 30, com e sem os andares. Cada nível demora o preço do próximo dividido pelo que entra por segundo: a máquina e, para quem rouba, `rob`
	-- vezes ela (os mesmos números do tests/level_spec: uma hora roubando vale uma hora da máquina). Pior caso: recolhe cada monte no segundo em que ele enche
	local function path(rob: number, floors: boolean): number
		local total = 0
		for n = 1, 29 do
			local extra = 0
			for floor = 2, if floors then R.Top(n) else 1 do
				extra += R.Own(n, floor, 1) / FULL
			end
			total += costs[n + 1] / (income[n] * (1 + rob) + extra)
		end
		return total
	end
	local shorter = {}
	for _, rob in { 0, 0.15, 0.5, 1, 2 } do
		local cut = 1 - path(rob, true) / path(rob, false)
		t.check(cut > 0 and cut < 0.05, ("recolher tudo encurta o caminho em %.2f%% (rouba %g da máquina): o teto é 5%%"):format(cut * 100, rob))
		table.insert(shorter, math.floor(cut * 1000 + 0.5) / 10)
	end
	print("  o dono: o caminho 1-30 fica mais curto em % (rouba 0, 0,15, 0,5, 1 e 2 vezes a máquina): " .. table.concat(shorter, " "))
	for n = 4, 30 do
		for floor = 2, R.Top(n) do
			t.eq(R.Own(n, floor, 1), math.floor(income[n] * Book.Own * Book.Times[floor - 1] + 0.5))
			t.check(floor == 2 or R.Own(n, floor, 1) > R.Own(n, floor - 1, 1), "o de cima vale mais para o dono")
			t.check(R.Own(n, floor, 1) < 0.1 * Config.House[LevelRules.Gives(n).House].Minutes * 60 * income[n] * 2, "um andar nunca chega perto do cofre dele")
		end
	end
	t.eq(R.Own(4, 2, 0.5), 300, "meio cheio, metade (15 por segundo x 40 s / 2)"); t.eq(R.Own(4, 2, 0), 0)

	-- o ladrão: na escala DELE, sempre menos do que o cofre cheio do mesmo dono paga, e nenhum malote compra dois níveis
	local function data(shops) return { Stats = { ShopsRobbed = shops } } end
	t.eq(R.Zone(data({})), 1); t.eq(R.Zone(nil), 1); t.eq(R.Zone({ Stats = { ShopsRobbed = "x" } }), 1)
	t.eq(R.Zone(data({ Pastelaria = true, Eletronicos = true })), 4, "a zona mais alta que ele já roubou"); t.eq(R.Zone(data({ Joalheria = false, Nada = true })), 1, "só o que existe e roubou")
	local function worth(thief: number, floor: number, zone: number, fill: number?): number
		local bag = R.Bag(floor, zone, fill or 1)
		return LevelRules.Bag({ Kind = "invasion", Floor = floor, Amount = bag.Amount, Rate = bag.Rate, Level = 30 }, thief)
	end
	for thief = 1, 30 do
		for zone = 1, 6 do
			for floor = 2, LAST do
				local got, owner = worth(thief, floor, zone), LevelBook.Ores[floor].From
				local vault = Config.Invasion.StealCut * Config.House[LevelRules.Gives(owner).House].Minutes * 60 * income[thief]
				t.check(got > 0 and got <= vault * 0.51, ("ladrão no %d, zona %d, andar %d: %d passa da metade do cofre (%d)"):format(thief, zone, floor, got, vault))
				t.check(floor == 2 or got > worth(thief, floor - 1, zone), "o andar de cima vale mais")
				if thief <= 28 then
					t.check(got < costs[thief + 1] + costs[thief + 2], ("ladrão no %d: um malote nunca compra dois níveis"):format(thief))
				end
				if thief >= 4 and thief <= 29 then
					t.check(got < costs[thief + 1] * 0.31, "e do nível 4 em diante nem um terço do próximo")
				end
			end
			local low, high = worth(thief, 2, zone), worth(thief, 8, zone)
			t.check(math.abs(high / low - 2.2) < 0.05, "do primeiro ao sétimo: 2,2 vezes")
			t.check(math.abs(worth(thief, 5, zone, 0.5) / worth(thief, 5, zone) - 0.5) < 0.02, "meio monte, metade")
		end
	end
	t.eq(worth(1, 2, 1), 150, "um novato leva o preço da zona dele: 60 do caixa x 2,5"); t.eq(worth(7, 2, 3), 3750); t.eq(worth(30, 2, 5), math.floor(100000 * LevelRules.Loot(30) + 0.5), "o rico, na dele")
	local rich = R.Bag(8, 5, 1)
	t.check(LevelRules.Bag({ Kind = "invasion", Floor = 8, Amount = rich.Amount, Rate = rich.Rate }, 1) <= Book.Most * income[1], "o malote de um rico que cai na mão de um novato vale na escala do novato")
	t.eq(LevelRules.Bag({ Kind = "invasion", Amount = 1000, Level = 2 }, 1), 500, "o malote do cofre continua como era")
	print(("  o ladrão, na base completa (zona 5), em segundos da máquina dele: Pedra %d, Diamante %d; o cofre cheio, 480"):format(worth(30, 2, 5) / income[30], worth(30, 8, 5) / income[30]))
	-- roubar andares não rende mais que roubar cofres: seis bases completas e cheias, sem parar
	local all, vaults = 0, 6 * 480 * (FULL / 1200)
	for floor = 2, LAST do
		all += 6 * worth(30, floor, 6) / income[30]
	end
	t.check(all < vaults * 0.6, "esvaziar os andares de todo mundo rende bem menos que os cofres deles no mesmo tempo")

	-- a subida e a volta cabem na porta aberta (OpenFor), e o andar mais alto é o mais apertado
	local last = 0
	for floor = 2, LAST do
		local walk, bag = 40, 48 * Config.Carry.SpeedMult -- a velocidade lá dentro (Config.Indoors)
		local spent = Config.Home.WalkFirst + 25 / walk + 2 * R.Time(1, floor) + 12 / walk + R.Hold(floor) + 12 / bag + 25 / bag + Config.Home.WalkTime
		t.check(spent > last and spent < Config.Invasion.OpenFor * 0.75, ("andar %d: %.1f s de %d"):format(floor, spent, Config.Invasion.OpenFor))
		t.check(R.Hold(floor) > Config.Invasion.StealHold and R.Hold(floor) > 3 * Book.Hold.Own, "o ladrão segura mais que no cofre, e bem mais que o dono")
		last = spent
	end
	t.eq(R.Time(1, 2), R.Time(2, 1), "descer demora o mesmo que subir"); t.check(math.abs(R.Time(1, 2) - 1.7) < 1e-9 and math.abs(R.Time(1, 8) - 2.6) < 1e-9 and R.Time(3, 5) == R.Time(1, 5), "uns 2 s")

	-------------------------------------------------------------------
	-- o lugar de cada coisa
	-------------------------------------------------------------------
	-- o elevador do salão: livre nas quatro casas, fora de tudo que já existe
	local function overlaps(a, x0, x1, z0, z1): boolean
		return a[1] < x1 - 1e-6 and a[2] > x0 + 1e-6 and a[3] < z1 - 1e-6 and a[4] > z0 + 1e-6
	end
	local W = L.Lift
	local lift = { Hall.Lift.X - W.D, Hall.Lift.X + W.Front, Hall.Lift.Z - W.W / 2, Hall.Lift.Z + W.W / 2 } -- a porta olha para +X
	t.check(math.abs(lift[1] - Hall.Room.X0) < 1e-6, "encostado na parede da esquerda"); t.check(W.H < Hall.Room.H and lift[3] > Hall.Room.Z0 and lift[4] < Hall.Room.Z1)
	for i, c in Hall.Clear do
		t.check(not overlaps(lift, c.X0, c.X1, c.Z0, c.Z1), "fora da faixa livre " .. i)
	end
	for level = 1, Hall.Levels do
		for _, b in HomeRules.Solids(level) do
			if b.Name ~= "Floor" and b.Name ~= "Ceiling" and b.Name ~= "Bench" and b.Name ~= "Ramp" and string.sub(b.Name, 1, 4) ~= "Wall" then
				t.check(not overlaps(lift, b.At[1] - b.Size[1] / 2, b.At[1] + b.Size[1] / 2, b.At[3] - b.Size[3] / 2, b.At[3] + b.Size[3] / 2), ("casa %d: o elevador em cima de %s"):format(level, b.Name))
			end
		end
		for side = 1, 3 do -- quem sai dele cai no vazio, sem móvel nem pedestal
			local at = R.Out(1, HomeRules.Side(side))
			t.check(not HomeRules.InFurniture(level, at[1], 3, at[2]) and HomeRules.Where(at[1], 3, at[2]) == "in" and not R.InLift(at[1], 3, at[2]), "a saída dele, casa " .. level)
			for _, hero in Hall.Heroes.At do
				t.check(math.abs(at[1] - hero[1]) > Config.Home.Hero[1] / 2 + 1 or math.abs(at[2] - hero[2]) > Config.Home.Hero[1] / 2 + 1, "nem dentro de um pedestal")
			end
			t.check(R.NearLift(1, at[1], 3, at[2]), "e dá para voltar a chamá-lo dali")
		end
	end
	t.check(lift[2] < Hall.Malas.X - Hall.Malas.Size[3] and lift[2] < Hall.Tunnel.X - Hall.Tunnel.Size / 2, "longe da bancada das malas e do alçapão")
	t.check(R.InLift(Hall.Lift.X - 1.5, 3, Hall.Lift.Z) and not R.InLift(0, 3, -20) and not R.InLift(Hall.Lift.X - 1.5, 15, Hall.Lift.Z), "dentro da cabine")
	t.check(not R.NearLift(1, 0, 3, Hall.Enter[2]) and not R.NearLift(1, 0, 3, -35) and not R.NearLift(2, Hall.Lift.X, 3, Hall.Lift.Z), "da entrada, do cofre ou de outro andar não se chama o elevador")
	-- os andares: um em cima do outro, longe do salão e entre si, dentro do terreno
	t.check(R.Up(2) > Hall.Room.H + 60 and L.Step - L.Room.H >= 40, "ninguém vê um do outro")
	for floor = 2, LAST do
		local up = R.Up(floor)
		local spots = { { 0, L.Enter[2] }, { L.Room.X0 + 1, L.Room.Z0 + 1 }, { L.Room.X1 - 1, -1 }, { 0, W.D - 1 } }
		for _, at in spots do
			t.eq(R.Where(at[1], up + 3, L.Z + at[2]), floor, "dentro do andar " .. floor)
			t.check(not HomeRules.InRoom(at[1], up + 3, L.Z + at[2]), "que não é o salão")
		end
		t.eq(R.Where(0, up - 8, L.Z - 10), nil, "caiu dele"); t.eq(R.Where(0, up + 30, L.Z - 10), nil, "entre um e outro"); t.eq(R.Where(40, up + 3, L.Z - 10), nil, "do lado de fora")
		local out = R.Out(floor, 0)
		t.check(R.Where(out[1], up + 3, out[2]) == floor and R.NearLift(floor, out[1], up + 3, out[2]) and out[3] == 0, "a saída do elevador lá em cima, olhando para o monte")
		t.check(R.NearPile(floor, 0, up + 3, L.Z + L.Pedestal.Z + 4) and not R.NearPile(floor, 0, up + 3, L.Z + L.Pedestal.Z + 14) and not R.NearPile(floor, 0, 3, L.Z + L.Pedestal.Z + 4), "perto do monte")
	end
	t.eq(R.Where(0, 3, -20), nil, "o salão não é andar"); t.eq(R.Where(0, -257, 0), nil, "nem a rua")
	-- a sala é fechada: piso, teto e as quatro paredes inteiras, com a cabine atrás do vão e o pedestal no meio
	local function hits(solids, x: number, y: number, z: number): string?
		for _, b in solids do
			if math.abs(x - b.At[1]) < b.Size[1] / 2 and math.abs(y - b.At[2]) < b.Size[2] / 2 and math.abs(z - b.At[3]) < b.Size[3] / 2 then
				return b.Name
			end
		end
		return nil
	end
	local solids, room = R.Solids(), L.Room
	for x = room.X0 + 0.5, room.X1 - 0.5, 1.7 do
		for z = room.Z0 + 0.5, room.Z1 - 0.5, 1.7 do
			t.eq(hits(solids, x, -1, z), "Floor"); t.eq(hits(solids, x, room.H + 1, z), "Ceiling")
			t.check(hits(solids, x, 3, z) == nil or hits(solids, x, 3, z) == "Pedestal", "só o pedestal no meio da sala")
		end
		for y = 0.5, room.H - 0.5, 1.7 do
			t.eq(hits(solids, x, y, room.Z0 - 1), "WallBack")
			t.check(hits(solids, x, y, 0.65) ~= nil or hits(solids, x, y, W.D + 1) == "WallCabin", "a parede da frente, com a porta do elevador fechada")
		end
	end
	for z = room.Z0 + 0.5, room.Z1 - 0.5, 1.7 do
		for y = 0.5, room.H - 0.5, 1.7 do
			t.eq(hits(solids, room.X0 - 1, y, z), "WallL"); t.eq(hits(solids, room.X1 + 1, y, z), "WallR")
		end
	end
	t.eq(hits(solids, 0, 3, W.Leaf[1] + 0.1), "LiftDoor", "a folha da porta segura todo mundo"); t.eq(hits(solids, 0, 3, 2), nil, "a cabine é oca"); t.eq(hits(R.LiftSolids(), 0, 3, W.Leaf[1] + 0.1), "LiftDoor")
	t.check(#solids <= 14 and #R.LiftSolids() == 4, "poucas peças")
	t.check(math.abs(L.Pedestal.Z) - L.Pedestal.R > 8 and L.Pedestal.R < L.Around, "do elevador ao monte se anda à vontade")

	-------------------------------------------------------------------
	-- o elevador: quem vai aonde (Game/Home)
	-------------------------------------------------------------------
	local C = Config.Home
	local HIGH = -Hall.Up
	local function world()
		local w = { now = 100, players = {}, owner = {}, signals = {}, placed = {}, notes = {}, later = {}, tops = { 5, 1 }, lost = {} }
		w.sys = Home.Make({
			Now = function() return w.now end,
			Players = function() return table.clone(w.players) end,
			Indexes = function() return { 1, 2 } end,
			Owner = function(i) return w.owner[i] end,
			Level = function() return 2 end,
			Machine = function() return nil end,
			Body = function(p, i)
				return if p.at then { Ready = p.ready ~= false, Far = if p.at[2] > HIGH / 2 then 260 else 4, X = p.at[1], Y = p.at[2], Z = p.at[3] + (if i == 2 then 500 else 0) } else nil
			end,
			Stuck = function() return nil end,
			Place = function(p, i, into, side, at, floor)
				local spot = at or Hall.Enter
				p.at = if into then { spot[1] + side, R.Up(floor or 1) + 3, spot[2] } else { side, HIGH + 3, -12 }
				table.insert(w.placed, p.name .. " " .. (if not into then "rua" elseif floor and floor > 1 then "andar " .. floor else "salao"))
				return true
			end,
			SetIn = function(p, i) p.homeIn = i end,
			SetFloor = function(p, floor) p.floor = floor end,
			Signal = function(p, e) table.insert(w.signals, p.name .. " " .. e.step); w.last = e end,
			Notify = function(p, key) table.insert(w.notes, p.name .. " " .. key) end,
			Sweep = function() end,
			Later = function(s, fn) table.insert(w.later, { at = w.now + s, fn = fn }) end,
			Top = function(i) return w.tops[i] end,
			Upstairs = function(p) table.insert(w.lost, p.name) end,
		})
		function w.join(name)
			local p = { name = name, UserId = #w.players + 1, at = { 0, HIGH + 3, -12 } }
			table.insert(w.players, p)
			return p
		end
		function w.run(seconds)
			local stop = w.now + seconds
			while w.now < stop - 1e-9 do
				w.now = math.min(stop, w.now + C.Tick)
				for k = #w.later, 1, -1 do
					if w.later[k].at <= w.now + 1e-9 then
						table.remove(w.later, k).fn()
					end
				end
				w.sys.Step()
			end
		end
		function w.gate(p, floor) -- anda até a porta do elevador
			local at = R.Out(floor or 1, 0)
			p.at = { at[1], R.Up(floor or 1) + 3, at[2] }
		end
		function w.up(p, floor) -- entra na base 1 e sobe
			w.sys.Enter(p, 1); w.run(2); w.gate(p); w.sys.Ride(p, floor); w.run(3)
			t.check(p.floor == floor and p.homeIn == 1, p.name .. " no andar " .. floor)
		end
		return w
	end
	local w = world()
	local ana = w.join("Ana"); w.owner[1] = ana
	t.check(not w.sys.Ride(ana, 2), "da rua não se chama o elevador")
	w.sys.Enter(ana, 1); w.run(2)
	t.check(not w.sys.Ride(ana, 2), "da entrada também não: é na porta dele")
	w.gate(ana)
	for _, to in { 6, 0, 1.5, 9, "2", 0 / 0, false } do
		local ok, why = w.sys.Ride(ana, to)
		t.check(not ok and why == "LIFT_NONE", "não existe: " .. tostring(to))
	end
	t.check(not w.sys.Ride(ana, 1), "já está no salão")
	local ok, _, time = w.sys.Ride(ana, 3)
	t.check(ok and time == R.Time(1, 3), "vai"); t.eq(w.last.step .. w.last.from .. w.last.to, "lift13", "o sinal diz de onde e para onde")
	t.check(not w.sys.Ride(ana, 4), "uma viagem por vez"); t.check(not w.sys.Leave(ana, 1), "nem sai pela porta no meio")
	w.run(time - 0.15); t.eq(ana.floor, nil, "a porta ainda está fechada"); w.run(0.3)
	t.check(ana.floor == 3 and ana.homeIn == 1 and w.sys.FloorOf(ana) == 3 and w.sys.InsideOf(ana) == 1, "chegou, e continua dentro da casa")
	t.eq(R.Where(table.unpack(ana.at)), 3, "o corpo está lá")
	w.run(5); t.eq(ana.floor, 3, "fica o quanto quiser")
	-- o vão da porta da rua fica embaixo: de cima ninguém sai por ele
	ana.at = { 0, R.Up(3) + 3, -4 }
	t.check(not w.sys.Leave(ana, 1), "o SAIR do salão não vale lá em cima, mesmo pedido de longe")
	w.gate(ana, 3)
	t.check(w.sys.Ride(ana, 5)); w.run(3); t.eq(ana.floor, 5, "de um andar direto a outro"); w.gate(ana, 5)
	t.check(w.sys.Ride(ana, 1)); w.run(3)
	t.check(ana.floor == nil and ana.homeIn == 1 and HomeRules.Where(table.unpack(ana.at)) == "in", "de volta ao salão")
	t.eq(table.concat(w.placed, ", "), "Ana salao, Ana andar 3, Ana andar 5, Ana salao")
	-- a viagem confere de novo no fim: saiu da porta, caiu, renasceu
	w.gate(ana); w.sys.Ride(ana, 2); ana.at = { 0, 3, -20 }; w.run(3)
	t.check(ana.floor == nil and w.signals[#w.signals] == "Ana stay" and ana.at[3] == -20, "foi embora da porta: fica onde está")
	w.gate(ana); w.sys.Ride(ana, 2); ana.ready = false; ana.at = { Hall.Lift.X - 1.5, 3, Hall.Lift.Z }; w.run(3); ana.ready = true
	t.check(ana.floor == nil and not R.InLift(table.unpack(ana.at)), "derrubado na cabine: volta para a frente dela")
	w.gate(ana); w.sys.Ride(ana, 2); w.run(1); ana.at = { 0, HIGH + 3, -12 }; w.run(3)
	t.check(ana.homeIn == nil and ana.floor == nil and ana.at[2] == HIGH + 3, "renasceu no meio da viagem: está na rua, e fica nela")
	-- caiu do andar, ou foi parar noutro sem o elevador
	w.up(ana, 4); ana.at = { 0, R.Up(4) - 20, -20 }; w.run(2)
	t.check(ana.homeIn == nil and ana.floor == nil and ana.at[2] < HIGH / 2, "caiu do andar: rua")
	w.up(ana, 2); ana.at = { 0, R.Up(4) + 3, -20 }; w.run(2)
	t.check(ana.homeIn == nil and ana.at[2] < HIGH / 2, "apareceu noutro andar sem o elevador: rua")
	ana.at = { 0, R.Up(2) + 3, -20 }; w.run(2)
	t.check(ana.homeIn == nil and ana.at[2] < HIGH / 2, "da rua direto para um andar, também")

	-- os de fora: a porta fecha e eles vão para a rua, de qualquer andar, e o malote de quem estava lá em cima fica
	w = world(); ana = w.join("Ana"); w.owner[1] = ana
	local beto, caio, duda = w.join("Beto"), w.join("Caio"), w.join("Duda")
	w.sys.OnDoor(1, true)
	w.up(ana, 2); w.up(beto, 4); w.sys.Enter(caio, 1); w.run(2)
	w.sys.Enter(duda, 1); w.run(2); w.gate(duda); w.sys.Ride(duda, 5); w.run(1)
	w.sys.OnDoor(1, false)
	t.check(beto.homeIn == nil and beto.floor == nil and beto.at[2] < HIGH / 2, "o de cima vai para a rua"); t.check(caio.homeIn == nil and duda.homeIn == nil, "o do salão e o que subia também")
	t.eq(table.concat(w.lost, " "), "Beto", "só quem já estava lá em cima perde o malote")
	w.run(4); t.check(duda.floor == nil and duda.at[2] < HIGH / 2, "a viagem dele acabou ali"); t.eq(ana.floor, 2, "o dono fica")
	w.sys.OnDoor(1, true); w.up(beto, 3); w.gate(beto, 3); w.sys.Ride(beto, 1); w.run(0.5); w.sys.OnDoor(1, false)
	t.eq(#w.lost, 2, "descendo quando ela fechou: ainda não tinha descido")
	w.run(2); w.sys.OnDoor(1, true); w.up(beto, 3); w.sys.OnRelease(1)
	t.check(beto.homeIn == nil and ana.homeIn == nil and ana.floor == nil and #w.lost == 2, "o dono saiu do jogo: todos na rua, e ninguém perde nada por isso")
	-- jogado para fora, foi pelo túnel, saiu do jogo
	w = world(); ana = w.join("Ana"); w.owner[1] = ana
	w.up(ana, 2); w.sys.Gone(ana); t.eq(ana.floor, nil, "foi embora por outro caminho")
	ana.at = { 0, HIGH + 3, -12 }; w.run(2); w.up(ana, 2); w.sys.Forget(ana); t.eq(w.sys.FloorOf(ana), nil, "saiu do jogo")
	-- a base muda de nível em volta de quem está dentro
	w = world(); ana = w.join("Ana"); w.owner[1] = ana
	w.up(ana, 3); w.tops[1] = 6; w.sys.OnFloors(1); w.sys.OnLevel(1)
	t.check(ana.floor == 3 and #w.placed == 2, "subiu de nível: quem está num andar nem sente")
	w.tops[1] = 1; w.sys.OnFloors(1)
	t.check(ana.floor == nil and ana.homeIn == 1 and w.placed[3] == "Ana salao", "recomeçou do zero: o andar acabou, e a pessoa volta para o salão")
	ana.at = { Hall.Lift.X - 1.5, 3, Hall.Lift.Z }; w.sys.OnFloors(1); t.eq(#w.placed, 3, "sem elevador, aquele canto é chão"); w.tops[1] = 2; w.sys.OnFloors(1)
	t.eq(#w.placed, 4, "o elevador nasceu em cima dela: vai para a entrada")
	-- sem os andares (as conferências antigas não os conhecem)
	w = world(); w.tops[1] = 1; ana = w.join("Ana"); w.owner[1] = ana
	w.sys.Enter(ana, 1); w.run(2); w.gate(ana)
	t.check(not w.sys.Ride(ana, 2) and #w.signals == 1, "base de madeira: não há elevador")

	-------------------------------------------------------------------
	-- o monte no servidor (Game/Floors)
	-------------------------------------------------------------------
	local function shop()
		local s = { now = NOW, paid = {}, notes = {}, logs = {}, changed = 0, locked = false, bonus = 1 }
		s.sys = Floors.Make({
			Now = function() return s.now end,
			Profile = function(p) return p.profile end,
			Bonus = function(_, amount) return amount * s.bonus end,
			Locked = function() return s.locked end,
			Pay = function(p, amount) p.profile.Data.Wallet += amount; table.insert(s.paid, amount) end,
			Changed = function() s.changed += 1 end,
			Tell = function(p, key) table.insert(s.notes, p.name .. " " .. key) end,
			Log = function(p, event, value, fields) table.insert(s.logs, ("%s %s %d %s"):format(p.name, event, value, fields.minerio)) end,
		})
		function s.join(name, farm, floors)
			return { name = name, profile = { CanSave = true, Data = { Farm = farm, Wallet = 0, Floors = floors, Stats = { ShopsRobbed = { Joalheria = true } } } } }
		end
		return s
	end
	local s = shop()
	local dona = s.join("Dona", 15, { Since = { NOW - FULL, NOW - FULL / 2, NOW, NOW - FULL * 9 } })
	t.eq(s.sys.Full(dona, 2), 1); t.eq(s.sys.Full(dona, 3), 0.5); t.eq(s.sys.Full(dona, 4), 0); t.eq(s.sys.Full(dona, 6), 0, "a base dela não tem Esmeralda"); t.check(s.sys.Any(dona))
	local got, why, amount = s.sys.Collect(dona, 2)
	t.check(got and amount == R.Own(15, 2, 1) and dona.profile.Data.Wallet == amount, "recolheu"); t.eq(s.logs[1], ("Dona andar %d Pedra"):format(amount))
	got, why = s.sys.Collect(dona, 2)
	t.check(not got and why == "FLOOR_EMPTY" and #s.paid == 1, "a segunda vez, no mesmo instante, não paga"); t.check(not s.sys.Collect(dona, 7) and not s.sys.Collect(dona, "2") and not s.sys.Collect(dona, 1), "andar que não existe")
	s.locked = true
	got, why = s.sys.Collect(dona, 5)
	t.check(not got and why == "FLOOR_LOCKED" and s.sys.Full(dona, 5) == 1, "durante a invasão ninguém esvazia na frente do ladrão"); s.locked = false
	s.bonus = 1.25; _, _, amount = s.sys.Collect(dona, 3); t.eq(amount, math.floor(R.Own(15, 3, 0.5) * 1.25), "com os bônus da máquina dela"); s.bonus = 1
	-- o ladrão: sai do monte uma vez só, e o que volta, volta
	local leo = s.join("Leo", 12)
	local m, lost = s.sys.Take(dona, leo, 5)
	t.check(m.Kind == "invasion" and m.Floor == 5 and m.Amount == R.Bag(5, 5, 1).Amount and lost == R.Own(15, 5, 1), "o malote do Ouro, na zona do ladrão")
	t.eq(s.sys.Take(dona, leo, 5), nil, "vazio: o segundo ladrão não leva"); t.eq(s.sys.Full(dona, 5), 0); t.eq(s.sys.Take(dona, dona, 2), nil, "ninguém rouba a si mesmo")
	s.now += 600
	local refill = 600 / FULL
	t.check(s.sys.Back(m, dona, m.Amount / 2) and math.abs(s.sys.Full(dona, 5) - (0.5 + refill)) < 1e-6, "voltou metade (a fuga da cadeia)"); t.eq(s.notes[1], "Dona FLOOR_BACK")
	t.check(s.sys.Back(m, dona, m.Amount, true) and s.sys.Full(dona, 5) == 1 and #s.notes == 1, "calado, e nunca mais que um cheio")
	t.check(not s.sys.Back(m, nil, 5) and not s.sys.Back({ Floor = 5 }, dona, 5) and not s.sys.Back(nil, dona, 5), "malote torto, ou dono que já saiu: nada")
	-- o dono está saindo, ou o save é só de leitura: nada muda de mão
	dona.profile.Final = true
	t.check(s.sys.Take(dona, leo, 5) == nil and not s.sys.Collect(dona, 5) and not s.sys.Any(dona) and s.sys.State(dona) == nil, "save fechado"); dona.profile.Final = nil
	dona.profile.CanSave = false; t.check(s.sys.Take(dona, leo, 5) == nil and not s.sys.Collect(dona, 5)); dona.profile.CanSave = true
	-- save antigo, e a base que sobe
	local novo = s.join("Novo", 4, nil)
	s.sys.Open(novo); t.eq(#novo.profile.Data.Floors.Since, 1); t.eq(s.sys.Any(novo), false, "quem já jogava começa com o andar vazio")
	s.now += FULL; novo.profile.Data.Farm = 7; s.sys.Open(novo)
	t.check(s.sys.Full(novo, 2) == 1 and s.sys.Full(novo, 3) == 0, "o andar novo nasce vazio, o de antes continua cheio")
	local state = s.sys.State(novo)
	t.check(#state.Worth == 2 and state.Worth[2] == R.Own(7, 3, 1) and state.Zone == 5, "o que a tela sabe")
	t.eq(#s.sys.State(s.join("Pobre", 2)).Worth, 0, "na madeira, nenhum")

	-------------------------------------------------------------------
	-- as travas da invasão: um malote por ladrão, dois andares por abertura
	-------------------------------------------------------------------
	local door = Invasion.new()
	ok, why = Invasion.TryFloor(door, 1, 2, Book.PerRaid, 10); t.check(not ok and why == "DOOR_LOCKED", "porta fechada")
	door.Open, door.OpenUntil = true, 35
	t.check(Invasion.TryFloor(door, 1, 2, Book.PerRaid, 10), "o primeiro leva")
	ok, why = Invasion.TryFloor(door, 1, 3, Book.PerRaid, 11); t.check(not ok and why == "ALREADY_STOLE", "um por ladrão")
	t.eq(Invasion.TrySteal(door, 1, 1000, 11), 0, "quem levou o do andar não leva o do cofre na mesma abertura")
	t.eq(Invasion.TrySteal(door, 2, 1000, 11), 400, "o outro leva o do cofre"); ok, why = Invasion.TryFloor(door, 2, 3, Book.PerRaid, 12); t.check(not ok and why == "ALREADY_STOLE", "e aí não leva o do andar")
	t.check(Invasion.TryFloor(door, 3, 5, Book.PerRaid, 12), "o terceiro, o segundo andar")
	ok, why = Invasion.TryFloor(door, 4, 6, Book.PerRaid, 13); t.check(not ok and why == "FLOOR_LIMIT", "dois por invasão")
	t.eq(Invasion.TrySteal(door, 4, 1000, 13), 400, "o cofre não entra na conta dos andares"); ok = Invasion.TryFloor(door, 5, 6, Book.PerRaid, 35); t.check(not ok, "acabou o tempo")
	t.eq(Invasion.Tick(door, 3, 36), "closed"); t.check(door.ProtectedUntil > 36 and next(door.StoleThisOpening) == nil, "roubo de andar também dá a proteção depois")
	door = Invasion.new(); door.Open, door.OpenUntil = true, 35; Invasion.TryFloor(door, 1, 2, 2, 1)
	t.check((Invasion.ProtectionOnLeave(door, Config.Invasion) or 0) > 35, "e o dono que sai antes de a porta fechar também a guarda")
end
