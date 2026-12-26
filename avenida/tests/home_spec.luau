--[[
	A casa por dentro (Game/Home): as contas do Shared/HomeRules e quem está onde (Home.Make) com relógio, jogadores e teleporte falsos.
	O salão, as portas e os prompts de verdade quem confere é o tools/smoke/casa_check.py, no servidor do Roblox.
]]
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local L = t.require("ReplicatedStorage/Shared/HomeLayout")
	local R = t.require("ReplicatedStorage/Shared/HomeRules")
	local Home = t.require("ServerScriptService/Game/Home")
	local C = Config.Home

	-------------------------------------------------------------------
	-- as contas
	-------------------------------------------------------------------
	t.eq(R.Where(0, 3, -20), "in", "no meio da sala")
	t.eq(R.Where(L.Enter[1], 3, L.Enter[2]), "in", "quem acabou de entrar não está no vão da porta")
	for n = 1, 3 do
		t.eq(R.Where(L.Enter[1] + R.Side(n), 3, L.Enter[2]), "in", "nem quem entrou junto (" .. n .. ")")
	end
	t.eq(R.Where(0, 3, -0.8), "door", "encostado na porta por dentro")
	t.eq(R.Where(L.Door.W / 2 - 0.1, 3, -L.Leave), "door", "a beirada do vão")
	t.eq(R.Where(L.Door.W / 2 + 0.5, 3, -0.8), "in", "encostado na parede ao lado da porta não sai")
	t.eq(R.Where(0, 3, -L.Leave - 0.3), "in", "chegando perto ainda não")
	t.eq(R.Where(0, L.Door.H + 1, -0.8), "in", "pulando por cima do vão não")
	t.eq(R.Where(0, -257, 0), "out", "na rua, embaixo")
	t.eq(R.Where(0, -8, -20), "out", "caiu do salão")
	t.eq(R.Where(40, 3, -20), "out", "do lado de fora")
	t.check(R.Side(1) == 0 and R.Side(2) == -R.Side(3) and R.Side(4) == 0, "um no meio, um de cada lado")
	t.eq(R.WalkTime(true), C.WalkFirst); t.eq(R.WalkTime(false), C.WalkTime)
	t.eq(R.Level(0), 1); t.eq(R.Level(3), 3); t.eq(R.Level(9), L.Levels); t.eq(R.Level(nil), 1)

	local function ask(over)
		local s = { Owner = true, Free = false, Ready = true, Busy = false, Since = 10, Far = 5 }
		for k, v in over do
			s[k] = v
		end
		return R.CanEnter(s)
	end
	t.check(ask({}), "o dono entra com a porta trancada")
	local ok, why = ask({ Owner = false })
	t.check(not ok and why == "DOOR_LOCKED", "os de fora, só destrancada")
	t.check(ask({ Owner = false, Free = true }), "destrancada, entram")
	for _, bad in { { Ready = false }, { Busy = true }, { Since = C.EnterEvery - 0.1 }, { Far = C.Prompt + C.Slack + 1 } } do
		t.check(not ask(bad), "não entra")
	end

	-- o salão é fechado: cada parede, o piso e o teto cobrem a face inteira, e nada entra nas faixas livres nem em quem chega
	for level = 1, L.Levels do
		local solids = R.Solids(level)
		local function hits(x, y, z)
			for _, b in solids do
				if not b.Wedge and math.abs(x - b.At[1]) < b.Size[1] / 2 and math.abs(y - b.At[2]) < b.Size[2] / 2 and math.abs(z - b.At[3]) < b.Size[3] / 2 then
					return b.Name
				end
			end
			return nil
		end
		local room = L.Room
		for x = room.X0 + 0.5, room.X1 - 0.5, 3 do
			for z = room.Z0 + 0.5, room.Z1 - 0.5, 3 do
				t.eq(hits(x, -1, z), "Floor", "piso inteiro"); t.eq(hits(x, room.H + 1, z), "Ceiling", "teto inteiro")
			end
			for y = 0.5, room.H - 0.5, 3 do
				t.eq(hits(x, y, room.Z0 - 1), "WallBack", "fundo"); t.eq(hits(x, y, room.Z1 + 1), "WallFront", "a parede da porta")
			end
		end
		for z = room.Z0 + 0.5, room.Z1 - 0.5, 3 do
			for y = 0.5, room.H - 0.5, 3 do
				t.eq(hits(room.X0 - 1, y, z), "WallL", "esquerda"); t.eq(hits(room.X1 + 1, y, z), "WallR", "direita")
			end
		end
		for _, c in L.Clear do
			for x = c.X0 + 0.2, c.X1 - 0.2, 0.7 do
				for z = c.Z0 + 0.2, c.Z1 - 0.2, 0.7 do
					local name = hits(x, 3, z)
					t.check(name == nil, ("nível %d: %s na faixa livre (%.1f, %.1f)"):format(level, tostring(name), x, z))
				end
			end
		end
		t.check(#solids <= 28, "poucas peças por salão")
	end
	-- o cofre grande: em cima do palco, com lugar dos lados e na frente; dá para alcançar dos dois prompts
	local size, center = R.Vault()
	t.check(center[2] - size[2] / 2 >= L.Stage.Top, "o cofre em cima do palco")
	t.check(center[3] - size[3] / 2 > L.Stage.Z0 and center[3] + size[3] / 2 < L.Stage.Z1, "o cofre cabe no palco")
	local reach = math.sqrt((center[2] - L.Stage.Top - 3) ^ 2 + (size[3] / 2 + 1.5) ^ 2)
	t.check(reach < Config.Invasion.PromptDistance and reach < Config.Economy.PromptDistance, "de frente para o cofre os prompts aparecem")
	-- a casinha da rua
	-- os móveis grandes de cada nível viram corpo, e quem está no lugar de um deles é achado
	local kept = (L :: any).Solids
	;(L :: any).Solids = { [2] = { { 12, 18, 0, 3.5, -22, -15 } } }
	t.eq(#R.Solids(2), #R.Solids(1) + 1, "um corpo a mais no nível 2")
	t.check(R.InFurniture(2, 14, 3, -18) and R.InFurniture(2, 11.5, 3, -18), "no meio do sofá, ou com o ombro nele")
	t.check(not R.InFurniture(1, 14, 3, -18) and not R.InFurniture(2, 0, 3, -18) and not R.InFurniture(2, 14, 6.6, -18), "outro nível, longe, ou em cima dele")
	;(L :: any).Solids = kept
	-- a máquina de dinheiro: cada um dos visuais cabe na faixa dela, longe do teto; quem estava no lugar sai para o caminho do meio
	local band = L.Clear[4]
	t.check(band.Z0 > L.Room.Z0 and L.Living.Z0 >= band.Z1 and band.X0 > L.Stage.X1, "a faixa dela não pega o cofre nem o canto de morar")
	for n, look in Config.PlotLook.Mint.Stages do
		local boxes = R.Machine(look.Bodies)
		t.eq(#boxes, #look.Bodies)
		for _, b in boxes do
			t.check(b[1] > band.X0 and b[2] < band.X1 and b[5] > band.Z0 and b[6] < band.Z1 and b[4] < L.Room.H - 4, "máquina " .. n .. " na faixa")
			local x, z = (b[1] + b[2]) / 2, (b[5] + b[6]) / 2
			t.check(R.InMachine(look.Bodies, x, 3, z), "máquina " .. n .. ": no meio dela")
			t.check(not R.InMachine(look.Bodies, x, b[4] + C.Body[2], z), "em cima dela não está preso")
			local front = R.MachineFront(z)
			t.check(not R.InMachine(look.Bodies, front[1], 3, front[2]) and R.Where(front[1], 3, front[2]) == "in", "máquina " .. n .. ": na frente está livre")
			for level = 1, L.Levels do
				t.check(not R.InFurniture(level, front[1], 3, front[2]), "e sem móvel")
			end
		end
	end
	-- a placa de melhorar, em pé na frente dela, meio de lado: na faixa, sem cortar o corpo nem o monte de nenhuma das 15
	local sign, spot = Config.FX.Mint.Home.Sign, L.Machine
	t.eq(spot.Yaw, 180, "as contas da placa são para a máquina virada para o caminho do meio")
	local mid, turn = { spot.X - sign.X, spot.Z - sign.Z }, math.rad(sign.Turn + 180)
	local wide, deep = { -math.cos(turn), math.sin(turn) }, { -math.sin(turn), -math.cos(turn) } -- o lado e o fundo dela no salão
	local halfW, halfD = sign.W / 2 + 0.2, 0.25
	local spanX, spanZ = math.abs(wide[1]) * halfW + math.abs(deep[1]) * halfD, math.abs(wide[2]) * halfW + math.abs(deep[2]) * halfD
	t.check(mid[1] - spanX > band.X0 - 0.01 and mid[1] + spanX < band.X1 and mid[2] - spanZ > band.Z0 and mid[2] + spanZ < band.Z1 + 0.01, "a placa na faixa da máquina")
	t.check(-deep[1] < -0.15 and -deep[2] > 0.5, "olhando a porta e o caminho do meio")
	-- quem entra vê a máquina inteira: da porta, a placa fica ao lado do corpo dela, não na frente da boca
	local eye, mouth = { 0, -4 }, { spot.X - 4, spot.Z }
	local function bearing(x: number, z: number): number
		return math.deg(math.atan2(x - eye[1], eye[2] - z))
	end
	t.check(bearing(mid[1] + spanX, mid[2]) < bearing(mouth[1], mouth[2]), "da porta, a placa não tapa a boca da máquina")
	for n, look in Config.PlotLook.Mint.Stages do
		for k, b in R.Machine(look.Bodies) do
			local cx, cz, hx, hz = (b[1] + b[2]) / 2 - mid[1], (b[5] + b[6]) / 2 - mid[2], (b[2] - b[1]) / 2, (b[6] - b[5]) / 2
			local apart = math.abs(cx) > hx + spanX or math.abs(cz) > hz + spanZ
			for _, axis in { { wide, halfW }, { deep, halfD } } do
				local way = axis[1] :: { number }
				apart = apart or math.abs(cx * way[1] + cz * way[2]) > hx * math.abs(way[1]) + hz * math.abs(way[2]) + (axis[2] :: number)
			end
			t.check(apart, "a placa não corta a máquina " .. n .. ", caixa " .. k)
		end
	end
	-- ninguém fica preso atrás dela: de qualquer canto livre da faixa se anda até o caminho do meio, com cada uma das 15 e os móveis de cada nível
	local function pocket(level: number, bodies: { { number } }): string?
		local walls, body, step = R.Machine(bodies), 1, 0.5
		for _, b in R.Solids(level) do
			if b.Name == "Solid" then
				table.insert(walls, { b.At[1] - b.Size[1] / 2, b.At[1] + b.Size[1] / 2, 0, b.At[2] + b.Size[2] / 2, b.At[3] - b.Size[3] / 2, b.At[3] + b.Size[3] / 2 })
			end
		end
		local x0, z0 = 8, L.Room.Z0 + body
		local wide, deep = math.floor((L.Room.X1 - body - x0) / step), math.floor((L.Room.Z1 - body - z0) / step)
		local function free(i: number, j: number): boolean
			local x, z = x0 + i * step, z0 + j * step
			for _, b in walls do
				if b[4] > 1.2 and x > b[1] - body and x < b[2] + body and z > b[5] - body and z < b[6] + body then -- mais baixo que isso se sobe andando
					return false
				end
			end
			return true
		end
		local reached, queue = {}, {}
		local function visit(i: number, j: number)
			local key = i * 1000 + j
			if i >= 0 and i <= wide and j >= 0 and j <= deep and not reached[key] and free(i, j) then
				reached[key] = true
				table.insert(queue, key)
			end
		end
		visit(0, math.floor((-24 - z0) / step)) -- o caminho do meio, na altura dela
		while #queue > 0 do
			local key = table.remove(queue) :: number
			local i, j = key // 1000, key % 1000
			visit(i + 1, j)
			visit(i - 1, j)
			visit(i, j + 1)
			visit(i, j - 1)
		end
		for i = 0, wide do
			for j = 0, deep do
				local x, z = x0 + i * step, z0 + j * step
				if x >= band.X0 and z >= band.Z0 and z <= band.Z1 and not reached[i * 1000 + j] and free(i, j) then
					return `{x}, {z}`
				end
			end
		end
		return nil
	end
	for level = 1, L.Levels do
		for n, look in Config.PlotLook.Mint.Stages do
			t.eq(pocket(level, look.Bodies), nil, `casa {level}, máquina {n}: um canto sem saída`)
		end
	end
	t.check(pocket(1, { { -10, 3, -6, 6, 9 }, { -8, 3, 6, 9.5, 9 }, { -8, 3, -9.5, -6, 9 } }) == nil and pocket(1, { { -5, 3, -9.8, 9.8, 9 }, { -10.3, -5, 8, 9.8, 9 }, { -10.3, -5, -9.8, -8, 9 } }) ~= nil,
		"o teste acha um canto fechado")
	local first = R.Machine(Config.PlotLook.Mint.Stages[1].Bodies)
	t.check(first[2][1] < first[1][1], "o monte de notas do lado do caminho do meio")
	t.check(R.InHouse(1, 0, 3, -5) and not R.InHouse(1, 0, 3, 2) and not R.InHouse(1, 40, 3, -5) and not R.InHouse(1, 0, 40, -5), "dentro da casinha")
	t.check(R.InHouse(4, 11, 3, -20) and not R.InHouse(1, 11, 3, -20), "a casa maior engole mais")

	-------------------------------------------------------------------
	-- quem está onde
	-------------------------------------------------------------------
	local HIGH = -L.Up -- a altura da rua, no frame do salão
	local function world()
		local w = { now = 100, players = {}, owner = {}, signals = {}, placed = {}, notes = {}, swept = {}, later = {}, stuck = {} }
		w.sys = Home.Make({
			Now = function() return w.now end,
			Players = function() return table.clone(w.players) end,
			Indexes = function() return { 1, 2 } end,
			Owner = function(i) return w.owner[i] end,
			Level = function() return 2 end,
			Machine = function() return w.machine end,
			Body = function(p, i)
				if not p.at then
					return nil
				end
				local there = p.hall ~= nil and p.hall ~= i -- no salão da outra base, 500 studs para o lado
				return {
					Ready = p.ready ~= false, Far = if p.hall then 260 elseif p.door == i then 4 else 90,
					X = p.at[1], Y = p.at[2], Z = p.at[3] + (if there then 500 else 0),
				}
			end,
			Stuck = function(p) return w.stuck[p] end,
			Place = function(p, i, into, side, at)
				if not p.at then
					return false
				end
				p.hall, p.door = if into then i else nil, if into then nil else i
				p.at = if at then { at[1] + side, 3, at[2] } elseif into then { L.Enter[1] + side, 3, L.Enter[2] } else { side, HIGH + 3, -12 }
				w.stuck[p] = nil
				table.insert(w.placed, p.name .. (if into then " dentro " else " fora ") .. i)
				return true
			end,
			SetIn = function(p, i) p.homeIn = i end,
			Signal = function(p, e) table.insert(w.signals, ("%s %s %d%s"):format(p.name, e.step, e.plot, if e.raid then " invasor" else "")); w.last = e end,
			Notify = function(p, key) table.insert(w.notes, p.name .. " " .. key) end,
			Sweep = function(i, all) table.insert(w.swept, i .. (if all then " tudo" else "")) end,
			Later = function(s, fn) table.insert(w.later, { at = w.now + s, fn = fn }) end,
		})
		function w.join(name, door)
			local p = { name = name, UserId = #w.players + 1, door = door, at = { 0, HIGH + 3, -12 } }
			table.insert(w.players, p)
			return p
		end
		-- o tempo passa em passos do laço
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
		return w
	end

	-- o dono entra, colhe e sai andando para a porta
	local w = world()
	local ana = w.join("Ana", 1)
	w.owner[1] = ana
	t.check(w.sys.Enter(ana, 1), "o dono pode entrar")
	t.eq(w.signals[1], "Ana enter 1"); t.eq(w.last.time, C.WalkFirst, "a primeira vez é mais devagar"); t.eq(w.last.by, 1); t.eq(w.last.level, 2)
	t.check(not w.sys.Enter(ana, 1), "o segundo pedido não conta")
	w.run(C.WalkFirst - 0.15)
	t.check(ana.homeIn == nil and #w.placed == 0, "ainda na rua enquanto a porta abre")
	w.run(0.2)
	t.eq(ana.homeIn, 1, "dentro"); t.eq(w.placed[1], "Ana dentro 1"); t.eq(w.sys.InsideOf(ana), 1)
	t.check(not w.sys.Leave(ana, 1), "não sai no mesmo instante")
	w.run(3)
	t.eq(#w.placed, 1, "parado na entrada não sai sozinho")
	ana.at = { 0, 3, -35 }
	w.run(2)
	t.check(not w.sys.Leave(ana, 1), "lá do cofre o SAIR não vale")
	ana.at = { 0.5, 3, -0.7 }
	w.run(0.1)
	t.eq(w.signals[2], "Ana leave 1", "encostou na porta: vai sair"); t.eq(w.last.time, C.WalkTime)
	t.eq(ana.homeIn, 1, "ainda dentro enquanto a porta abre")
	w.run(C.WalkTime + 0.1)
	t.check(ana.homeIn == nil and w.placed[2] == "Ana fora 1" and #w.placed == 2, "na frente da porta")
	w.run(3)
	t.eq(#w.signals, 2, "sem sinal sobrando")
	t.check(w.sys.Enter(ana, 1), "entra de novo"); t.eq(w.last.time, C.WalkTime, "da segunda vez é rápido")
	w.run(2)
	ana.at = { 0, 3, -4 }
	t.check(w.sys.Leave(ana, 1), "pelo SAIR"); w.run(1)
	t.check(ana.homeIn == nil and ana.door == 1, "na rua")

	-- os de fora: só destrancada; a porta fecha e eles saem, o dono fica
	w = world()
	ana = w.join("Ana", 1); w.owner[1] = ana
	local beto, caio = w.join("Beto", 1), w.join("Caio", 1)
	t.check(not w.sys.Enter(beto, 1), "trancada"); t.eq(w.notes[1], "Beto DOOR_LOCKED")
	w.sys.OnDoor(1, true)
	t.check(w.sys.Enter(beto, 1) and w.sys.Enter(ana, 1), "destrancada: entram os dois"); t.eq(w.signals[1], "Beto enter 1 invasor")
	w.run(1.3)
	t.check(beto.homeIn == 1 and ana.homeIn == 1, "os dois lá dentro")
	t.check(beto.at[1] ~= ana.at[1], "um do lado do outro")
	w.sys.OnDoor(1, true) -- o Rebuild repete o sinal: ninguém sai
	t.check(beto.homeIn == 1, "comprar com invasor dentro não expulsa ninguém")
	t.check(w.sys.Enter(caio, 1)); w.run(0.3)
	w.sys.OnDoor(1, false)
	t.check(beto.homeIn == nil and beto.door == 1 and beto.hall == nil, "fechou: o invasor na frente da porta")
	t.check(ana.homeIn == 1, "o dono fica"); t.eq(w.swept[1], "1", "os malotes do chão")
	w.run(2)
	t.check(caio.homeIn == nil and caio.hall == nil, "quem estava entrando não entra")
	t.eq(w.signals[#w.signals], "Caio out 1 invasor", "e a tela dele desfaz a porta")
	t.check(not w.sys.Enter(caio, 1), "trancada de novo")

	-- comprou a casa nova lá dentro e um móvel apareceu em cima da pessoa: volta para a entrada, sem sair
	w = world()
	ana = w.join("Ana", 1); w.owner[1] = ana
	w.sys.Enter(ana, 1); w.run(2)
	local solids = (L :: any).Solids
	;(L :: any).Solids = { [2] = { { 12, 18, 0, 3.5, -22, -15 } } }
	ana.at = { 0, 3, -20 }
	w.sys.OnLevel(1)
	t.eq(#w.placed, 1, "longe do móvel: fica onde está")
	ana.at = { 14, 3, -18 }
	w.sys.OnLevel(2)
	t.eq(#w.placed, 1, "a casa do lado não mexe com ela")
	w.sys.OnLevel(1)
	t.check(ana.homeIn == 1 and w.placed[2] == "Ana dentro 1" and ana.at[3] == L.Enter[2], "no lugar do móvel: entrada")
	;(L :: any).Solids = solids

	-- a máquina de dinheiro trocou de tamanho com gente no lugar dela: só quem ficou dentro do corpo novo sai, para a frente dela
	w = world()
	ana = w.join("Ana", 1); w.owner[1] = ana
	beto = w.join("Beto", 1)
	w.sys.OnDoor(1, true)
	w.sys.Enter(ana, 1); w.sys.Enter(beto, 1); w.run(2)
	ana.at, beto.at = { L.Machine.X, 3, L.Machine.Z }, { 0, 3, -20 }
	w.sys.OnMachine(1)
	t.eq(#w.placed, 2, "base sem a máquina grande: nada")
	w.machine = Config.PlotLook.Mint.Stages[10].Bodies
	w.sys.OnMachine(2)
	t.eq(#w.placed, 2, "a máquina do vizinho não mexe com ela")
	w.sys.OnMachine(1)
	t.eq(w.placed[3], "Ana dentro 1"); t.eq(#w.placed, 3, "quem estava no caminho fica onde está")
	t.check(ana.homeIn == 1 and ana.at[3] == L.Machine.Z and not R.InMachine(w.machine, ana.at[1], ana.at[2], ana.at[3]), "na frente dela")
	w.sys.OnMachine(1)
	t.eq(#w.placed, 3, "de novo não mexe")

	-- o dono sai do jogo com gente dentro
	w = world()
	ana = w.join("Ana", 1); w.owner[1] = ana
	beto, caio = w.join("Beto", 1), w.join("Caio", 1)
	w.sys.OnDoor(1, true)
	w.sys.Enter(beto, 1); w.sys.Enter(ana, 1); w.run(1.3); w.sys.Enter(caio, 1); w.run(0.2)
	table.remove(w.players, 1); w.sys.Forget(ana); ana.at = nil; w.owner[1] = nil
	w.sys.OnRelease(1)
	t.check(beto.homeIn == nil and beto.door == 1, "o invasor vai para a rua"); t.eq(w.swept[1], "1 tudo")
	w.run(2)
	t.check(caio.homeIn == nil and caio.hall == nil, "e ninguém entra numa casa sem dono")
	t.check(not w.sys.Enter(beto, 1), "sem dono não tem casa")
	w.owner[1] = caio -- dono novo no mesmo terreno: trancada para os outros
	t.check(not w.sys.Enter(beto, 1) and w.sys.Enter(caio, 1), "dono novo")

	-- mudou de ideia no meio: foi embora, foi nocauteado, sumiu
	for _, case in { "longe", "nocaute", "sumiu" } do
		w = world()
		ana = w.join("Ana", 1); w.owner[1] = ana
		w.sys.Enter(ana, 1); w.run(0.3)
		if case == "longe" then ana.door = nil elseif case == "nocaute" then ana.ready = false else ana.at = nil end
		w.run(2)
		t.check(ana.homeIn == nil and #w.placed == 0, case .. ": não entra"); t.eq(w.signals[#w.signals], "Ana out 1", case .. ": a tela desfaz")
	end

	-- dentro: renasceu (o corpo novo nasce no terreno), foi para casa de outro jeito, caiu do salão, o corpo sumiu
	local function insideAna()
		local x = world()
		local p = x.join("Ana", 1); x.owner[1] = p
		x.sys.Enter(p, 1); x.run(3)
		return x, p
	end
	w, ana = insideAna()
	ana.hall, ana.at = nil, { 0, HIGH + 3, 10 }
	w.run(0.1)
	t.check(ana.homeIn == nil and #w.placed == 1 and w.signals[2] == "Ana out 1", "renasceu no terreno: só limpa")
	w, ana = insideAna()
	ana.at = { 0, -9, -20 }
	w.run(0.1)
	t.check(ana.homeIn == nil and w.placed[2] == "Ana fora 1", "caiu do salão: frente da porta")
	w, ana = insideAna()
	ana.at = nil
	w.run(0.1)
	t.check(ana.homeIn == nil and #w.placed == 1, "o corpo sumiu: limpa")
	w, ana = insideAna()
	ana.ready = false; ana.at = { 0, 3, -0.7 }
	w.run(3)
	t.check(ana.homeIn == 1 and #w.placed == 1, "desmaiado na porta não sai")
	ana.ready = true; w.run(1)
	t.check(ana.homeIn == nil, "acordou: sai")
	-- saindo e renascendo no meio: ninguém é puxado de volta para a porta do outro
	w, ana = insideAna()
	ana.at = { 0, 3, -0.7 }; w.run(0.1)
	ana.hall, ana.at = nil, { 40, HIGH + 3, 60 }
	w.run(2)
	t.check(ana.homeIn == nil and #w.placed == 1, "renasceu saindo: fica onde nasceu")

	-- a posição velha que ainda chega da tela não desfaz nem repete nada
	w = world()
	ana = w.join("Ana", 1); w.owner[1] = ana
	w.sys.Enter(ana, 1); w.run(C.WalkFirst)
	t.eq(ana.homeIn, 1)
	local new = ana.at
	ana.at, ana.hall = { 0, HIGH + 3, -12 }, nil
	w.run(0.3)
	t.eq(ana.homeIn, 1, "atraso da rede: continua dentro")
	ana.at, ana.hall = new, 1
	w.run(2)
	t.check(ana.homeIn == 1 and #w.placed == 1, "e segue dentro")

	-- apareceu no salão sem entrar (cliente modificado), e preso na casinha da rua
	w = world()
	ana = w.join("Ana", 1); w.owner[1] = ana
	beto = w.join("Beto")
	beto.hall, beto.at = 1, { 0, 3, -30 }
	w.run(0.1)
	t.check(beto.homeIn == nil and w.placed[1] == "Beto fora 1", "sem passar pela porta: rua")
	w.run(2)
	w.stuck[ana] = 1
	w.run(0.1)
	t.eq(w.placed[2], "Ana fora 1", "preso na casinha: frente da porta")
	t.check(not w.sys.Leave(beto, 1), "SAIR de quem não está dentro")

	-- o segurança da casa joga na rua: caído na calçada, sem passar pela porta nem pelo clarão de quem foi posto para fora
	w = world()
	ana = w.join("Ana", 1); w.owner[1] = ana
	beto = w.join("Beto", 1)
	w.sys.OnDoor(1, true)
	w.sys.Enter(beto, 1); w.run(C.WalkFirst + 0.1)
	t.eq(beto.homeIn, 1, "invadiu")
	t.eq(w.sys.Toss(beto, 2, { 0, 43.5 }, 1.25), false, "não está naquela casa")
	t.eq(beto.homeIn, 1, "e continua onde estava")
	beto.ready = false
	t.eq(w.sys.Toss(beto, 1, { 0, 43.5 }, 1.25), true, "voou")
	t.check(beto.homeIn == nil and beto.at[3] == 43.5 and beto.hall == nil, "e caiu na calçada")
	t.eq(w.signals[#w.signals], "Beto toss 1 invasor", "as telas mostram o voo")
	t.eq(w.last.time, 1.25, "do tamanho certo")
	local count = #w.placed
	w.run(3)
	t.check(#w.placed == count and beto.homeIn == nil, "ninguém o puxa para outro lugar")
	t.eq(w.sys.Toss(beto, 1, { 0, 43.5 }, 1.25), false, "na rua não há quem jogar")

	-- saiu do jogo: nada sobra
	w, ana = insideAna()
	w.sys.Forget(ana)
	t.eq(w.sys.InsideOf(ana), nil)
end
