--[[
	maze_spec: o Jardim da Madame, o labirinto do Bairro Nobre (Shared/MazeRules), com a GRADE de verdade, a do builder/labirinto.py.
	  o desenho    três saídas, nenhum beco, retas curtas e as cercas falsas que valem a pena
	  o caminho    o policial nunca atravessa a cerca, nem a falsa, e de qualquer lugar chega a qualquer lugar (dentro, fora e nas pontas)
	  a vista      só em linha reta; parado no meio da cerca falsa, a pessoa é vista
	  a busca      viu: corre atrás; perdeu: vai até onde a viu, olha, anda em voltas com o "?" e desiste. Ninguém fica preso nem escondido para sempre
	  a fuga       uma simulação com as mesmas regras do Game/Police (laço de 0,2 s): quanto o labirinto ajuda
	AVENIDA_TABELA=1 lune run avenida/tests/run maze   mostra a tabela da fuga
]]
return function(t)
	local process = require("@lune/process")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local R = t.require("ReplicatedStorage/Shared/MazeRules")
	local PR = t.require("ReplicatedStorage/Shared/PoliceRules")

	local source = t.readFile("avenida/builder/labirinto.py")
	local function number(name: string): number
		return tonumber(string.match(source, "\n" .. name .. " = ([%d%.]+)")) :: number
	end
	local pitch, thick = string.match(source, "PASSO, GROSSA, ALTA = ([%d%.]+), ([%d%.]+)")
	local grade = string.gsub(string.match(source, 'GRADE = """\n(.-)\n"""') :: string, "\n", "/")
	local PITCH, THICK, STATUE = tonumber(pitch) :: number, tonumber(thick) :: number, number("ESTATUA")
	local maze = R.Read(grade, PITCH, THICK, STATUE)
	local M = Config.Maze
	local BODY = M.Body
	local N, SIDE = maze.N, maze.Side

	local function cell(row: number, col: number): number
		return (row + 1) * SIDE + col + 2
	end
	local inside = {}
	for row = 0, N - 1 do
		for col = 0, N - 1 do
			table.insert(inside, cell(row, col))
		end
	end

	-- a grade ----------------------------------------------------------------------------------------------------------------------------
	t.eq(N, 6, "seis celas por lado")
	t.eq(#maze.Exits, 3, "três saídas")
	t.check(R.Read("+-+/| |", 10, 2) == nil and R.Read("", 10, 2) == nil, "uma grade torta não vira labirinto (e o servidor segue como antes)")
	for _, c in inside do
		t.check(#maze.Open[c] >= 2, ("a cela %d não é beco"):format(c))
		t.check(#R.Route(maze, c, cell(-1, 3)) > 1, ("da cela %d dá para sair"):format(c))
		local u, w = R.Center(maze, c)
		t.eq(R.Cell(maze, u, w), c, "o meio da cela é dela")
	end
	local falses = 0
	for _, wall in maze.Walls do
		if wall.False then
			falses += 1
			local u, w = (wall.U0 + wall.U1) / 2, (wall.W0 + wall.W1) / 2
			local flat = wall.U1 - wall.U0 > wall.W1 - wall.W0
			local a = R.Cell(maze, if flat then u else u - PITCH / 2, if flat then w + PITCH / 2 else w)
			local b = R.Cell(maze, if flat then u else u + PITCH / 2, if flat then w - PITCH / 2 else w)
			t.check(#R.Route(maze, a, b) - 1 >= 10, "a cerca falsa corta um caminho comprido, até por fora: " .. #R.Route(maze, a, b) - 1)
		end
	end
	t.eq(falses, 2, "duas cercas falsas")

	-- o caminho do policial -----------------------------------------------------------------------------------------------------------------
	local rng = 20261225
	local function rand(a: number, b: number): number
		rng = (rng * 1103515245 + 12345) % 2147483648
		return a + (b - a) * (rng / 2147483648)
	end
	-- anda um corpo até (u, w) pelo Way, no passo do laço da polícia: (chegou?, atravessou uma cerca?, studs)
	local function walk(u: number, w: number, toU: number, toW: number): (boolean, boolean, number)
		local crossed, far = false, 0
		for _ = 1, 400 do
			local gu, gw = R.Way(maze, u, w, toU, toW, BODY)
			local d = math.sqrt((gu - u) ^ 2 + (gw - w) ^ 2)
			if d < 2 and math.sqrt((toU - u) ^ 2 + (toW - w) ^ 2) < 2 + THICK / 2 + BODY + 1 then
				return true, crossed, far
			end
			local step = math.min(d, 3)
			if step < 1e-6 then
				return false, crossed, far
			end
			local nu, nw = u + (gu - u) / d * step, w + (gw - w) / d * step
			crossed = crossed or R.Blocked(maze, u, w, nu, nw, BODY * 0.6)
			u, w, far = nu, nw, far + step
		end
		return false, crossed, far
	end
	local function spot(): (number, number) -- um lugar em que um corpo cabe, dentro ou em volta
		while true do
			local u, w = rand(-maze.Half - 9, maze.Half + 9), rand(-maze.Half - 9, maze.Half + 9)
			if not R.Blocked(maze, u, w, u, w, BODY) then
				return u, w
			end
		end
	end
	local arrived, hit = 0, 0
	for _ = 1, 400 do
		local u, w = spot()
		local toU, toW = spot()
		local ok, crossed = walk(u, w, toU, toW)
		arrived += if ok then 1 else 0
		hit += if crossed then 1 else 0
	end
	t.eq(arrived, 400, "de qualquer lugar ele chega a qualquer lugar")
	t.eq(hit, 0, "sem nunca atravessar uma cerca")
	do -- de longe, na avenida, o caminho é a linha reta de sempre
		local u, w = R.Way(maze, -80, 100, 60, 95, BODY)
		t.check(u == 60 and w == 95, "fora do labirinto, nada muda")
	end

	-- a vista -------------------------------------------------------------------------------------------------------------------------------
	local c00u, c00w = R.Center(maze, cell(0, 0))
	local c01u, c01w = R.Center(maze, cell(0, 1))
	local c10u, c10w = R.Center(maze, cell(1, 0))
	local c03u, c03w = R.Center(maze, cell(0, 3))
	t.check(R.Sees(maze, c00u, c00w, c01u, c01w), "no mesmo corredor, vê")
	t.check(not R.Sees(maze, c00u, c00w, c03u, c03w), "atrás da cerca, não vê")
	t.check(not R.Sees(maze, c10u, c10w, c01u, c01w), "virou a esquina, não vê")
	for _, wall in maze.Walls do
		if wall.False then
			local u, w = (wall.U0 + wall.U1) / 2, (wall.W0 + wall.W1) / 2
			local flat = wall.U1 - wall.U0 > wall.W1 - wall.W0
			local au, aw, bu, bw = u, w + 4, u, w - 4
			if not flat then
				au, aw, bu, bw = u + 4, w, u - 4, w
			end
			t.check(not R.Sees(maze, au, aw, bu, bw), "a cerca falsa tapa a vista do policial")
			t.check(R.Sees(maze, au, aw, u, w) and R.Sees(maze, bu, bw, u, w), "mas parado no meio das folhas ele vê, dos dois lados")
			local gu, gw = R.Way(maze, au, aw, u, w, BODY)
			t.check(math.abs(gu - u) + math.abs(gw - w) <= THICK / 2 + BODY + 0.1, "e chega nela pelo lado em que está")
			t.check(math.abs(gu - u) + math.abs(gw - w) <= Config.Police.Reach, "ao alcance do cassetete")
		end
	end
	t.check(not R.Sees(maze, 0, 8, 0, -8), "a estátua da Madame também tapa")

	-- a câmera: a do Roblox, 12,5 studs atrás e um pouco acima de quem corre --------------------------------------------------------------------
	do
		local screens = {}
		for _, wall in maze.Walls do
			table.insert(screens, { U0 = wall.U0, U1 = wall.U1, W0 = wall.W0, W1 = wall.W1, Low = 0, Top = 6.3 })
		end
		local u, w = R.Center(maze, cell(5, 1))
		local function hides(du: number, dw: number, pitch: number): { number }
			local back = 12.5 * math.cos(math.rad(pitch))
			return R.Hides(screens, u, w, 3, u + du * back, w + dw * back, 4.5 + 12.5 * math.sin(math.rad(pitch)))
		end
		local front, behind = hides(0, 1, 20), hides(0, -1, 20)
		t.check(#front == 1 and screens[front[1]].W0 > w, "a cerca entre a câmera e a pessoa fica transparente, e só ela")
		t.check(#behind == 1 and screens[behind[1]].W1 < w, "olhando do outro lado, a outra")
		t.eq(#hides(-1, 0, 20), 0, "com a câmera no corredor, nenhuma")
		t.eq(#hides(0, 1, 60), 0, "nem com a câmera bem de cima")
		screens = { { U0 = u - 2, U1 = u + 2, W0 = w + 3, W1 = w + 6, Low = 6, Top = 10 } }
		t.eq(#hides(0, 1, 10), 0, "o bicho em cima do pilar só some quando a vista passa por ele")
		t.eq(#hides(0, 1, 50), 1, "e some")
	end

	-- a busca -------------------------------------------------------------------------------------------------------------------------------
	local cfg = { GiveUp = Config.Police.GiveUpAfter * M.Patience, Look = M.Look, Ask = M.Ask, Body = BODY, Left = false }
	t.check(cfg.GiveUp >= 5 and cfg.GiveUp <= 9, "perdeu a pessoa: fica alguns segundos procurando e desiste")
	do
		local out, order = R.Hunt(maze, nil, 7, { U = 0, W = 60 }, { U = 30, W = 58 }, 0, cfg)
		t.check(out == nil and order == nil, "na rua, longe do labirinto, nada muda")
	end
	do -- viu, perdeu, foi até lá, olhou, andou, desistiu
		local me, prey = { U = c10u, W = c10w }, { U = c00u, W = c00w }
		local h, order = R.Hunt(maze, nil, 7, me, prey, 0, cfg)
		t.check(h ~= nil and order == nil, "na linha reta: está vendo, corre atrás como sempre")
		prey = { U = c03u, W = c03w } -- sumiu para longe
		h, order = R.Hunt(maze, h, 7, me, prey, 0.2, cfg)
		t.check(order and order.Goal and not order.Slow and not order.Ask, "sumiu: corre até onde viu")
		t.check(math.abs(order.Goal.U - c00u) < 0.1 and math.abs(order.Goal.W - c00w) < 0.1, "o lugar em que a viu, e não o de agora")
		me = { U = c00u, W = c00w }
		h, order = R.Hunt(maze, h, 7, me, prey, 1, cfg)
		t.check(order and order.Ask and not order.Goal, "chegou e não tem ninguém: para, olha para os lados e sai o '?'")
		h, order = R.Hunt(maze, h, 7, me, prey, 1.2, cfg)
		t.check(order and not order.Ask, "um '?' só, não um por passo")
		h, order = R.Hunt(maze, h, 7, me, prey, 1 + cfg.Look + 0.1, cfg)
		t.check(order and order.Goal and order.Slow, "e sai andando, mais devagar")
		h, order = R.Hunt(maze, h, 7, me, prey, 1 + cfg.Ask + 0.1, cfg)
		t.check(order and order.Ask, "de tempos em tempos, outro '?'")
		h, order = R.Hunt(maze, h, 7, me, prey, cfg.GiveUp + 0.01, cfg)
		t.check(h == nil and order and order.Quit, "não achou: desiste")
	end
	do -- achou de novo no meio da busca: volta a correr atrás, e outra pessoa começa do zero
		local me = { U = c10u, W = c10w }
		local h, order = R.Hunt(maze, nil, 7, me, { U = c00u, W = c00w }, 0, cfg)
		h, order = R.Hunt(maze, h, 7, me, { U = c01u, W = c01w }, 0.2, cfg)
		t.check(order and order.Goal, "virou a esquina: vai até ela")
		me = { U = c00u, W = c00w }
		h, order = R.Hunt(maze, h, 7, me, { U = c01u, W = c01w }, 1.2, cfg)
		t.check(order == nil and h.Last == 1.2 and h.Cell == nil, "chegou na esquina e a vê: corre atrás de novo")
		h, order = R.Hunt(maze, h, 8, me, { U = c03u, W = c03w }, 6, cfg)
		t.check(h.Id == 8 and h.Last == 6 and order.Goal, "outra pessoa: começa do zero")
	end
	for _, left in { true, false } do -- andando em voltas, nunca para, nunca sai pelo arco e não fica no mesmo par de celas
		for _, start in inside do
			local seen, here, came = { [start] = true }, start, nil
			local different = 1
			for _ = 1, 12 do
				local other = R.Wander(maze, here, came, left)
				t.check(table.find(maze.Open[here], other) ~= nil, "a próxima cela é vizinha e sem cerca no meio")
				local u, w = R.Center(maze, other)
				t.check(R.Inside(maze, u, w), "não sai do labirinto")
				if not seen[other] then
					seen[other] = true
					different += 1
				end
				here, came = other, here
			end
			t.check(different >= 4, ("da cela %d ele roda por %d celas"):format(start, different))
		end
	end

	-- a fuga --------------------------------------------------------------------------------------------------------------------------------
	--[[
		A pessoa entra pelo arco da frente com o policial a gap studs e anda pelas celas sem saber o caminho: em cada cela escolhe uma das outras saídas,
		de preferência a que ele não vê, e nunca vai de encontro a ele. how: "rua" = a perseguição de hoje, sem labirinto; "sabe" = o labirinto, mas o policial sempre sabe onde
		ela está; "regras" = como ficou; "falsa" = como ficou, e a pessoa usa a cerca falsa quando passa por uma
	]]
	local AI, P = Config.GuardAI, Config.Police
	local SPEED = PR.Speed(5)
	local DT = 1 / 30
	local function run(seed: number, pace: number, how: string, gap: number)
		rng = seed * 7919 + 17
		for _ = 1, 5 do
			rand(0, 1)
		end
		local me = { u = c03u, w = maze.Half + 1, cell = cell(-1, 3), came = nil :: number?, goal = cell(0, 3) }
		local cop = { u = c03u + rand(-3, 3), w = maze.Half + 1 + gap, speed = SPEED, gu = nil :: number?, gw = nil :: number?, state = nil :: any, near = 0, nextHit = 0, lost = false, asks = 0 }
		local open = how == "rua"
		local reach, quick = if open then P.Reach else M.Reach, if open then SPEED else SPEED * M.Run
		local hits, lostTime, nextTick, now = 0, 0, 0, 0
		while now < 45 do
			now += DT
			-- a pessoa
			if open then
				me.w -= pace * DT
			else
				local u, w = R.Center(maze, me.goal)
				local d = math.sqrt((u - me.u) ^ 2 + (w - me.w) ^ 2)
				if d < 3.5 then
					me.came, me.cell = me.cell, me.goal
					local best, bestScore = me.came, -1e9
					local list = table.clone(maze.Open[me.cell])
					local magic = nil
					if how == "falsa" then
						for _, wall in maze.Walls do
							local cu, cw = (wall.U0 + wall.U1) / 2, (wall.W0 + wall.W1) / 2
							if wall.False and math.abs(cu - u) + math.abs(cw - w) < PITCH / 2 + 0.1 then
								magic = R.Cell(maze, u + (cu - u) * 2, w + (cw - w) * 2)
								table.insert(list, magic)
							end
						end
					end
					for _, other in list do
						local ou, ow = R.Center(maze, other)
						if R.Inside(maze, ou, ow) and other ~= me.came then
							local score = rand(0, 1)
							if other == magic then
								score += 2
							elseif not R.Sees(maze, cop.u, cop.w, ou, ow) then
								score += 0.5 -- prefere a esquina que o policial não vê
							elseif math.sqrt((ou - cop.u) ^ 2 + (ow - cop.w) ^ 2) < math.sqrt((u - cop.u) ^ 2 + (w - cop.w) ^ 2) then
								score -= 2 -- e não vai de encontro a ele
							end
							if score > bestScore then
								best, bestScore = other, score
							end
						end
					end
					me.goal = best :: number
					u, w = R.Center(maze, me.goal)
				end
				if how == "falsa" and R.Blocked(maze, me.u, me.w, u, w) then
					local mu, mw = R.Center(maze, me.cell) -- passa pela cerca falsa pelo meio dela
					u, w = (mu + u) / 2 + (u - mu) * 0.3, (mw + w) / 2 + (w - mw) * 0.3
				else
					u, w = R.Way(maze, me.u, me.w, u, w, 1) -- corta a esquina por dentro, como gente
				end
				d = math.sqrt((u - me.u) ^ 2 + (w - me.w) ^ 2)
				if d > 1e-3 then
					me.u += (u - me.u) / d * math.min(d, pace * DT)
					me.w += (w - me.w) / d * math.min(d, pace * DT)
				end
			end
			-- o policial
			if now >= nextTick then
				nextTick += AI.Tick
				local dist = math.sqrt((me.u - cop.u) ^ 2 + (me.w - cop.w) ^ 2)
				local order = nil
				if how == "regras" or how == "falsa" then
					cop.state, order = R.Hunt(maze, cop.state, 7, { U = cop.u, W = cop.w }, { U = me.u, W = me.w }, now, cfg)
				end
				if order and order.Quit then
					return { hits = hits, gone = now }
				end
				if order == nil and dist <= P.Near then
					cop.near = now
				end
				if PR.GiveUp(cop.near, now) then
					return { hits = hits, gone = now }
				end
				cop.speed = if order and order.Slow then SPEED * M.Pace else quick
				local tu, tw = me.u, me.w
				if order then
					lostTime += AI.Tick
					tu, tw = if order.Goal then order.Goal.U else cop.u, if order.Goal then order.Goal.W else cop.w
				elseif dist <= reach and now >= cop.nextHit and (open or R.Sees(maze, cop.u, cop.w, me.u, me.w)) then
					hits += 1
					cop.nextHit = now + P.Cooldown
					if hits >= 3 then
						return { hits = hits, caught = now }
					end
					tu, tw = cop.u, cop.w
				end
				if open then
					cop.gu, cop.gw = tu, tw
				else
					cop.gu, cop.gw = R.Way(maze, cop.u, cop.w, tu, tw, BODY)
				end
			end
			local gu, gw = cop.gu :: number, cop.gw :: number
			local d = math.sqrt((gu - cop.u) ^ 2 + (gw - cop.w) ^ 2)
			if d > 0.05 then
				local step = math.min(d, cop.speed * DT)
				local nu, nw = cop.u + (gu - cop.u) / d * step, cop.w + (gw - cop.w) / d * step
				t.check(open or not R.Blocked(maze, cop.u, cop.w, nu, nw, BODY * 0.6), "o policial atravessou uma cerca")
				cop.u, cop.w = nu, nw
			end
		end
		return { hits = hits, stay = true }
	end
	local RUNS = 100
	local GAPS = { 10, 20, 30 }
	local function tally(pace: number, how: string)
		local all = { free = 0, caught = 0, blows = 0, time = 0, byGap = {} }
		for _, gap in GAPS do
			local free = 0
			for seed = 1, RUNS do
				local out = run(seed, pace, how, gap)
				if out.gone then
					free += 1
					all.time += out.gone
				elseif out.caught then
					all.caught += 1
				end
				all.blows += out.hits
			end
			table.insert(all.byGap, free / RUNS)
			all.free += free
		end
		local n = RUNS * #GAPS
		all.time = if all.free > 0 then all.time / all.free else 0
		all.free, all.caught, all.blows = all.free / n, all.caught / n, all.blows / n
		return all
	end
	local show = process.env.AVENIDA_TABELA == "1"
	local result = {}
	for _, pace in { 33, 37.5, 42 } do
		for _, how in { "rua", "sabe", "regras", "falsa" } do
			local r = tally(pace, how)
			result[how .. pace] = r
			if show then
				print(("velocidade %d, %-6s  escapou %3d%% (de perto %3d%%, %3d%%, de longe %3d%%)  pego %3d%%  desiste em %4.1f s  cassetadas %.1f"):format(
					pace, how, r.free * 100, r.byGap[1] * 100, r.byGap[2] * 100, r.byGap[3] * 100, r.caught * 100, r.time, r.blows))
			end
		end
	end
	for _, pace in { 33, 37.5 } do -- quem é mais lento que o policial do Bairro Nobre (39)
		local street, knows, rules, trick = result["rua" .. pace], result["sabe" .. pace], result["regras" .. pace], result["falsa" .. pace]
		t.check(street.byGap[1] + street.byGap[2] < 0.05, "na rua, com ele perto, quem é mais lento é pego")
		t.check(knows.free < 0.05, "e no labirinto também, se ele soubesse sempre onde ela está")
		t.check(rules.free >= street.free + 0.3, "o labirinto despista de verdade")
		t.check(rules.free <= 0.8, "mas não é de graça: dá para ser pego lá dentro")
		t.check(trick.free >= rules.free + 0.15 and trick.free < 1, "quem conhece as cercas falsas escapa quase sempre")
	end
	for key, r in result do
		if string.sub(key, 1, 6) == "regras" or string.sub(key, 1, 5) == "falsa" then
			t.check(r.free + r.caught > 0.97, key .. ": a perseguição lá dentro sempre acaba (ele desiste ou alcança)")
		end
	end
end
