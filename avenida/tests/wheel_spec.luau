--[[
	A Roda das Frutas (Shared/WheelRides, Config.Wheel): o giro pela hora do servidor (sem tranco, igual em toda tela, mesmo na que soube da mudança
	um pouco depois), a fila, quem senta em qual cabine, as paradas, até quando dá para pular, quem não pode subir e as contas do voo.
]]
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local W = t.require("ReplicatedStorage/Shared/WheelRides")
	local C = Config.Wheel
	local PODS, RADIUS = 12, 17.2 -- os do mapa (builder/fruit_wheel.py)
	local T0 = 1766620000 -- a hora do servidor é um número grande: as contas têm de aguentar
	local function near(a, b, e, msg)
		t.check(math.abs(a - b) <= (e or 1e-6), ("%s: %.5f e %.5f"):format(msg or "", a, b))
	end
	local function always()
		return true
	end

	-- os números do pedido: vazia no ritmo de sempre, a subida em uns 12 s, a parada lá em cima, o voo
	t.eq(C.Idle, 3, "vazia: meia volta por minuto, como sempre")
	t.check(C.Fly.Speed == 34 and C.Fly.Fall == 9, "o voo: 34 studs/s para a frente, caindo 9 por segundo")
	t.check(C.Lead >= 0.2 and C.Lead <= 0.4, "o aviso sai um pouco antes")
	t.check(C.Top >= 6 and C.Top <= 9, "lá em cima: a cena e o tempo de apertar o PULA!")

	---------------------------------------------------------------------
	-- o giro
	---------------------------------------------------------------------
	local half = { From = 0, Speed = 0, Start = T0, To = 180 }
	local brake, stop = W.Times(half, C)
	near(stop - T0, 12, 0.25, "a meia volta leva uns 12 s")
	t.check(brake > T0 and brake < stop, "freia antes de parar")
	near(W.Turn(half, T0 - 5, C), 0, 1e-9, "antes da hora, parada")
	near(W.Turn(half, stop + 60, C), 180, 1e-9, "depois, parada no alto")
	near(W.Turn(half, T0 + (stop - T0) / 2, C), 90, 1e-3, "na metade do tempo, na metade do caminho")

	-- qualquer percurso: contínuo, a velocidade nunca passa do passo, a arrancada nunca passa da combinada, e chega certo
	local function smooth(plan, from, to, what)
		local dt = 1 / 240
		local a, v = W.Turn(plan, from, C)
		local now = from
		while now < to do
			now += dt
			local a2, v2 = W.Turn(plan, now, C)
			t.check(math.abs(a2 - a - (v + v2) / 2 * dt) < 1e-3, what .. ": pulou de lugar em " .. now - T0)
			t.check(math.abs(v2 - v) <= C.Ramp * dt * 1.01 + 1e-6, what .. ": tranco em " .. now - T0)
			t.check(v2 >= -1e-9 and v2 <= C.Cruise + 1e-9, what .. ": velocidade " .. v2)
			a, v = a2, v2
		end
	end
	for _, d in { 0.4, 3, 12, 30, 90, 180, 330 } do
		for _, v0 in { 0, C.Idle } do
			local plan = { From = 47.3, Speed = v0, Start = T0, To = 47.3 + d }
			local _, over = W.Times(plan, C)
			smooth(plan, T0 - 1, over + 1, "de " .. v0 .. " em " .. d .. " graus")
			local a, v = W.Turn(plan, over, C)
			near(a, 47.3 + d, 1e-4, "chega em " .. d)
			near(v, 0, 1e-4, "e para")
		end
	end
	local idle = { From = 10, Speed = 0, Start = T0 }
	smooth(idle, T0 - 1, T0 + 5, "a volta ao ritmo de vazia")
	smooth({ From = 10, Speed = C.Cruise, Start = T0 }, T0 - 1, T0 + 5, "a que ficou vazia no meio do caminho")
	local a1 = W.Turn(idle, T0 + 100, C)
	near(W.Turn(idle, T0 + 220, C) - a1, 360, 1e-6, "vazia: uma volta em 2 minutos")
	t.eq(select(2, W.Times(idle, C)), math.huge, "vazia não para")

	-- o recado que vai no atributo do modelo: ida e volta
	for _, plan in { half, idle, { From = 123.4567, Speed = 2.75, Start = T0 + 0.123, To = 330 } } do
		local back = W.Read(W.Write(plan))
		t.check(back ~= nil, "lê o que escreveu")
		near(back.From, plan.From, 1e-3, "From")
		near(back.Speed, plan.Speed, 1e-3, "Speed")
		near(back.Start, plan.Start, 1e-3, "Start")
		t.eq(back.To, plan.To, "To")
	end
	for _, bad in { "", "a;b;c;d", "1;2", "1;2;3", "nan;0;1;2", 7, false } do
		t.eq(W.Read(bad), nil, "recado torto: " .. tostring(bad))
	end

	-- as cabines: a 1 do lado direito com a roda em 0 (como no builder), embaixo a 10 e em cima a 4
	near(W.PodAngle(0, 1, PODS), 0, 1e-9, "cabine 1")
	near(W.PodAngle(0, 4, PODS), 90, 1e-9, "cabine 4 no alto")
	near(W.PodAngle(370, 1, PODS), 10, 1e-9, "a volta inteira não conta")
	local x, y = W.Pin(0, 10, PODS, RADIUS)
	near(x, 0, 1e-9, "a de baixo fica no meio")
	near(y, -RADIUS, 1e-9, "um raio abaixo do eixo")
	for n = 0, 11 do
		local low, high = W.AtBottom(n * 30, PODS), W.AtTop(n * 30, PODS)
		near(W.PodAngle(n * 30, low, PODS), 270, 1e-9, "quem está embaixo na parada " .. n)
		near(W.PodAngle(n * 30, high, PODS), 90, 1e-9, "quem está em cima na parada " .. n)
	end

	---------------------------------------------------------------------
	-- a fila, as cabines e as paradas
	---------------------------------------------------------------------
	-- um servidor de mentira: 60 passos por segundo; anota o que aconteceu e confere o giro o tempo todo
	local function server(seconds, actions, fit)
		local ring = W.New(T0, PODS)
		local log, plans = {}, { { Since = T0, Plan = ring.Plan } }
		local dt = 1 / 60
		local a, v = W.Turn(ring.Plan, T0, C)
		local now = T0
		local todo = 1
		while now < T0 + seconds do
			now += dt
			while actions[todo] and now - T0 >= actions[todo][1] do
				local result = actions[todo][2](ring, now, log)
				actions[todo].result = result
				todo += 1
			end
			local before = ring.Plan
			for _, e in W.Step(ring, now, C, fit or always) do
				table.insert(log, { At = now - T0, Kind = e.Kind, Id = e.Id, Pod = e.Pod })
			end
			if ring.Plan ~= before then
				table.insert(plans, { Since = now, Plan = ring.Plan })
			end
			local a2, v2 = W.Turn(ring.Plan, now, C)
			-- o ângulo pode voltar voltas inteiras (o número não cresce para sempre): na tela é o mesmo lugar
			local step = (a2 - a + 180) % 360 - 180
			t.check(step > -1e-3 and step <= C.Cruise * dt * 1.05, ("a roda pulou %.3f graus em %.2f s"):format(step, now - T0))
			t.check(math.abs(v2 - v) <= C.Ramp * dt * 1.05 + 1e-6, ("tranco de %.2f graus/s em %.2f s"):format(v2 - v, now - T0))
			a, v = a2, v2
		end
		return ring, log, plans
	end
	local function ask(id)
		return function(ring)
			return W.Ask(ring, id)
		end
	end
	local function of(log, id, kind)
		for _, e in log do
			if e.Id == id and e.Kind == kind then
				return e
			end
		end
		return nil
	end
	-- a tela que soube de cada mudança `late` segundos depois mostra a roda no mesmo lugar
	local function screens(plans, seconds, late)
		local dt, worst = 1 / 60, 0
		local now = T0
		local server_, screen = 1, 1
		while now < T0 + seconds do
			now += dt
			while plans[server_ + 1] and plans[server_ + 1].Since <= now do
				server_ += 1
			end
			while plans[screen + 1] and plans[screen + 1].Since + late <= now do
				screen += 1
			end
			local here, there = W.Turn(plans[server_].Plan, now, C), W.Turn(plans[screen].Plan, now, C)
			worst = math.max(worst, math.abs((here - there + 180) % 360 - 180))
		end
		return worst
	end

	-- uma pessoa: a cabine chega logo, ela senta, sobe em uns 12 s, para no alto, desce e sai no deck; aí a roda volta ao ritmo de vazia
	do
		local ring, log, plans = server(60, { { 1, ask("ana") } })
		local seat, top, out = of(log, "ana", "Seat"), of(log, "ana", "Top"), of(log, "ana", "Out")
		t.check(seat and top and out, "sentou, chegou no alto e saiu")
		t.check(seat.At - 1 <= 3.6, "a cabine chega em até 3,6 s: " .. seat.At - 1)
		near(top.At - seat.At, C.Load + 12, 0.7, "sobe em uns 12 s")
		near(out.At - top.At, C.Top + 12, 0.7, "a parada no alto e a descida")
		t.check(seat.Pod == top.Pod and seat.Pod == out.Pod, "a mesma cabine")
		t.eq(#log, 3, "e mais nada")
		t.eq(next(ring.Riders), nil, "a roda ficou vazia")
		t.eq(ring.Plan.To, nil, "e voltou ao ritmo de vazia")
		near(select(2, W.Turn(ring.Plan, T0 + 60, C)), C.Idle, 1e-6, "devagar")
		t.check(screens(plans, 60, C.Lead) < 1e-6, "o recado chega antes de valer: " .. screens(plans, 60, C.Lead))
		t.check(screens(plans, 60, 0.5) < 2.5, "meio segundo atrasado quase não se vê")
	end

	-- a cabine está mesmo embaixo quando alguém senta, e no alto quando a cena começa
	do
		local ring
		local seen = 0
		local r, log = server(40, { { 0.4, ask("ana") } })
		ring = r
		t.check(ring ~= nil and #log > 0, "andou")
		local again = W.New(T0, PODS)
		local now, asked = T0, false
		while now < T0 + 40 do
			now += 1 / 60
			if not asked and now >= T0 + 0.4 then
				W.Ask(again, "ana")
				asked = true
			end
			for _, e in W.Step(again, now, C, always) do
				local at = W.PodAngle(W.Turn(again.Plan, now, C), e.Pod, PODS)
				near(at, if e.Kind == "Top" then 90 else 270, 0.05, e.Kind)
				seen += 1
			end
		end
		t.eq(seen, 3, "sentou, chegou no alto e saiu")
	end

	-- outra pessoa no meio da subida: a roda para na primeira cabine livre e as duas passam pelo alto e saem embaixo
	do
		local _, log, plans = server(120, { { 1, ask("ana") }, { 8, ask("bia") } })
		local ana, bia = of(log, "ana", "Seat"), of(log, "bia", "Seat")
		t.check(bia.At - 8 <= 4, "não espera a primeira chegar lá em cima: " .. bia.At - 8)
		t.check(ana.Pod ~= bia.Pod, "cada uma na sua cabine")
		for _, id in { "ana", "bia" } do
			t.check(of(log, id, "Top") and of(log, id, "Out"), id .. " foi até o alto e saiu")
		end
		t.check(of(log, "ana", "Top").At < of(log, "bia", "Top").At, "na ordem de quem subiu")
		t.check(screens(plans, 120, C.Lead) < 1e-6, "e nenhuma tela dá tranco")
	end

	-- quem pede com a roda parada no alto entra na cabine de baixo, sem esperar ela andar
	do
		local _, log = server(120, { { 1, ask("ana") }, { 18.5, ask("bia") } })
		local top, seat = of(log, "ana", "Top"), of(log, "bia", "Seat")
		t.check(top.At < 18.5 and seat.At - 18.5 < 0.1, "entra na hora: " .. seat.At)
	end

	-- a roda cheia: doze cabines, uma por pessoa; a décima terceira fica para a próxima, e todo mundo sobe e sai
	do
		local list = {}
		for i = 1, 13 do
			table.insert(list, { i * 0.2, ask("p" .. i) })
		end
		local ring, log = server(420, list)
		t.eq(list[13].result, "full", "não cabe mais ninguém")
		local pods = {}
		for i = 1, 12 do
			t.eq(list[i].result, nil, "p" .. i .. " entrou na fila")
			local seat = of(log, "p" .. i, "Seat")
			t.check(seat ~= nil and of(log, "p" .. i, "Top") ~= nil and of(log, "p" .. i, "Out") ~= nil, "p" .. i .. " deu a volta")
			t.check(not pods[seat.Pod], "duas pessoas na cabine " .. seat.Pod)
			pods[seat.Pod] = true
		end
		t.eq(next(ring.Riders), nil, "todos saíram")
		t.eq(ring.Plan.To, nil, "e a roda voltou ao ritmo de vazia")
	end

	-- pedir de novo na fila ou já sentado não faz nada
	do
		local ring = W.New(T0, PODS)
		t.eq(W.Ask(ring, "ana"), nil, "entra na fila")
		t.eq(W.Ask(ring, "ana"), "waiting", "já está na fila")
		ring = select(1, server(8, { { 0.5, ask("ana") } }))
		t.eq(W.Ask(ring, "ana"), "riding", "já está na roda")
	end

	-- quem sai do deck perde a vez (e a roda não fica parada esperando)
	do
		local ring, log = server(20, { { 1, ask("ana") } }, function()
			return false
		end)
		t.eq(#log, 1, "só o aviso")
		t.eq(log[1].Kind, "Lost", "perdeu a vez")
		t.eq(ring.Plan.To, nil, "a roda segue vazia")
	end
	do
		local _, log = server(20, { { 1, ask("ana") }, { 1.1, ask("bia") } }, function(id)
			return id ~= "ana"
		end)
		t.check(of(log, "ana", "Lost") and of(log, "bia", "Seat"), "a próxima da fila entra no lugar")
		near(of(log, "ana", "Lost").At, of(log, "bia", "Seat").At, 1e-6, "na mesma parada")
	end

	-- saiu do jogo no meio (ou caiu, ou pulou): a cabine fica livre e a roda não vai até o alto à toa
	do
		local ring, log = server(25, { { 1, ask("ana") }, { 8, function(ring)
			return W.Leave(ring, "ana")
		end } })
		t.check(of(log, "ana", "Top") == nil and of(log, "ana", "Out") == nil, "sem parada para quem já não está")
		t.eq(ring.Plan.To, nil, "volta ao ritmo de vazia")
		near(select(2, W.Turn(ring.Plan, T0 + 25, C)), C.Idle, 1e-6, "sem parar no caminho")
		t.eq(W.Leave(ring, "ana"), nil, "sair duas vezes não faz nada")
	end
	do -- desistiu ainda na fila
		local ring, log = server(20, { { 1, ask("ana") }, { 1.2, function(ring)
			return W.Leave(ring, "ana")
		end } })
		t.eq(#log, 0, "ninguém senta")
		t.eq(ring.Plan.To, nil, "e a roda segue")
	end

	-- pular: do alto até C.Past graus depois; antes e depois disso, não. Quem pulou não segura a roda parada
	do
		local jumps = {}
		local ring = W.New(T0, PODS)
		local now, first, last, topAt = T0, nil, nil, nil
		W.Ask(ring, "ana")
		while now < T0 + 50 do
			now += 1 / 60
			for _, e in W.Step(ring, now, C, always) do
				if e.Kind == "Top" then
					topAt = now
				end
			end
			if W.CanJump(ring, "ana", now, C) then
				first = first or now
				last = now
			elseif first and not jumps.done then
				jumps.done = true
				near(W.PodAngle(W.Turn(ring.Plan, now, C), W.Leave(ring, "ana") :: number, PODS), 90 + C.Past, 0.5, "até passar do ponto")
			end
		end
		local early = (topAt :: number) - (first :: number)
		t.check(early >= 0 and early < 0.3, "vale assim que ela chega no alto (no fim da freada)")
		t.check((last :: number) - (first :: number) > C.Top + 2, "e ainda um pouco na descida")
		t.eq(W.CanJump(ring, "ninguem", now, C), false, "quem não está na roda não pula")
	end
	do -- o passo do servidor vem a cada C.CheckEvery: quem aperta logo que a roda para, antes dele, também pula
		local ring, now, stop = W.New(T0, PODS), T0, nil
		W.Ask(ring, "ana")
		while not stop and now < T0 + 40 do
			now += C.CheckEvery
			W.Step(ring, now, C, always)
			local rider, plan = ring.Riders.ana, ring.Plan
			local _, at = W.Times(plan, C)
			if rider and plan.To and W.AtTop(plan.To, PODS) == rider.Pod and at < now + C.CheckEvery then
				stop = at
			end
		end
		t.check(not W.CanJump(ring, "ana", (stop :: number) - 1, C), "um segundo antes de parar, ainda não")
		t.check(W.CanJump(ring, "ana", (stop :: number) + 0.001, C), "no instante em que ela para, sim")
	end
	do
		local ring, log = server(40, { { 1, ask("ana") }, { 20, function(ring, now)
			local can = W.CanJump(ring, "ana", now, C)
			W.Leave(ring, "ana")
			return can
		end } })
		t.check(of(log, "ana", "Out") == nil, "não sai embaixo: já foi")
		local speed = select(2, W.Turn(ring.Plan, T0 + 22, C))
		t.check(speed > 0, "a roda não fica parada para ninguém")
	end

	---------------------------------------------------------------------
	-- quem não pode subir: a primeira razão, na ordem
	---------------------------------------------------------------------
	local ok = { Alive = true, Riding = false, Since = math.huge, Knocked = false, Carrying = false, Chased = false, Invading = false, Distance = 3, Reach = 12 }
	local function with(changes)
		local s = table.clone(ok)
		for k, value in changes do
			s[k] = value
		end
		return W.Refuse(s, C.Cooldown)
	end
	t.eq(W.Refuse(ok, C.Cooldown), nil, "em paz, perto do deck: sobe")
	t.eq(with({ Alive = false }), "character")
	t.eq(with({ Riding = true }), "riding")
	t.eq(with({ Since = C.Cooldown - 0.1 }), "cooldown")
	t.eq(with({ Knocked = true }), "knocked")
	t.eq(with({ Carrying = true }), "carrying", "com malote não: a roda não vira fuga")
	t.eq(with({ Chased = true }), "chased", "nem com a polícia atrás")
	t.eq(with({ Invading = true }), "invading", "nem de dentro de uma casa")
	t.eq(with({ Distance = 12.5 }), "far", "longe do deck (tela modificada)")
	t.eq(with({ Knocked = true, Carrying = true, Chased = true }), "knocked", "na ordem")

	---------------------------------------------------------------------
	-- o pulinho e o balanço
	---------------------------------------------------------------------
	local u0, lift0 = W.Hop(0)
	local u1, lift1 = W.Hop(1)
	t.check(u0 == 0 and lift0 == 0 and u1 == 1 and lift1 == 0, "sai do chão e chega no banco")
	local mid, high = W.Hop(0.5)
	t.check(mid > 0.3 and mid < 0.7 and high == 1, "por cima, no meio")
	t.eq(W.Hop(-3), 0, "antes")
	t.eq(W.Hop(9), 1, "depois")

	-- a cabine balança quando a roda anda e para, pouco (elas quase se encostam: tests/test_roda.py), e sossega
	do
		local swing = { Angle = 0, Speed = 0 }
		local plan = { From = 270, Speed = 0, Start = T0, To = 450 }
		local worst, now = 0, T0 - 1
		while now < T0 + 30 do
			now += 1 / 60
			W.Swing(swing, plan, now, 1 / 60, 1, PODS, RADIUS, C)
			worst = math.max(worst, math.abs(swing.Angle))
		end
		t.check(worst > 0.3 and worst <= C.Swing.Max, "balança até " .. worst .. " graus")
		t.check(math.abs(swing.Angle) < 0.05, "e para: " .. swing.Angle)
		-- a tela que engasgou (um quadro de 1 s) não solta a cabine
		for _ = 1, 20 do
			W.Swing(swing, plan, T0 + 5, 1, 1, PODS, RADIUS, C)
			t.check(math.abs(swing.Angle) <= C.Swing.Max, "engasgo: " .. swing.Angle)
		end
	end

	-- a cena do alto: sai da cara de quem está sentado, sem tranco dentro de cada tomada, e sobra tempo para o PULA! com a roda ainda parada
	local S = C.Scene
	local whole = 0
	local function same(got, want, msg)
		t.eq(got and table.concat(got, " "), table.concat(want, " "), msg)
	end
	for n, shot in S.Shots do
		local at, look, lens = W.Scene(whole, S)
		same(at, shot.From, "a tomada " .. n .. " começa no lugar dela")
		same(look, shot.Look[1], "e olha para onde pede")
		near(lens, shot.Lens[1], 1e-9, "com a lente dela")
		local last = at
		for i = 1, 60 do
			local now = W.Scene(whole + shot.Time * i / 60 - 1e-6, S)
			local step = math.sqrt((now[1] - last[1]) ^ 2 + (now[2] - last[2]) ^ 2 + (now[3] - last[3]) ^ 2)
			t.check(step < 0.6, ("a tomada %d dá um tranco: %.2f studs num quadro"):format(n, step))
			t.check(now[1] ^ 2 + now[2] ^ 2 + now[3] ^ 2 > 36, "a câmera não entra na cabine")
			last = now
		end
		near(last[1], shot.To[1], 1e-3, "e acaba no fim")
		whole += shot.Time
	end
	t.eq((W.Scene(whole + 1e-6, S)), nil, "acabou")
	same((W.Scene(-1, S)), S.Shots[1].From, "antes da hora: o primeiro quadro")
	t.check(whole >= 3 and whole <= 5, "uma cena curta")
	t.check(whole + S.Out + 1.5 <= C.Top, "dá tempo de apertar o PULA! com a roda parada")

	---------------------------------------------------------------------
	-- o voo
	---------------------------------------------------------------------
	local F = C.Fly
	local y0, up0 = W.Fall(0, C)
	near(y0, 0, 1e-9, "sai do banco")
	t.check(up0 > 0, "com um pulinho")
	local lastY, lastV = 0, up0
	for i = 1, 600 do
		local now = i / 100
		local yy, vv = W.Fall(now, C)
		near(yy - lastY, (vv + lastV) / 2 / 100, 1e-3, "a altura é a conta da velocidade")
		t.check(vv >= -F.Fall - 1e-9 and vv <= up0 + 1e-9, "nunca cai mais rápido que o guarda-sol")
		lastY, lastV = yy, vv
	end
	near(lastV, -F.Fall, 1e-9, "caindo devagar")
	local air = W.AirTime(35, C)
	near(W.Fall(air, C), -35, 1e-6, "o tempo no ar")
	t.check(air > 3.8 and air < 5, "uns 4 s: " .. air)
	t.check(air * F.Speed > 130 and air * F.Speed < 175, "e uns 150 studs")

	-- o direcional vira o voo aos poucos, pelo lado mais curto; sem ele, segue reto
	near(W.Steer(10, nil, 1, C), 10, 1e-9, "reto")
	near(W.Steer(0, 90, 0.1, C), F.Turn * 0.1, 1e-9, "vira aos poucos")
	near(W.Steer(0, -90, 0.1, C), -F.Turn * 0.1, 1e-9, "para o outro lado")
	near(W.Steer(0, 5, 1, C), 5, 1e-9, "sem passar do ponto")
	near((W.Steer(170, -170, 0.05, C) + 360) % 360, 170 + F.Turn * 0.05, 1e-6, "pelo lado mais curto")

	-- o servidor confere: a distância e o tempo, com folga para a rede; ninguém sobe com o guarda-sol
	for i = 0, 40 do
		local now = i / 10
		local drop = W.Fall(now, C)
		t.eq(W.Astray(now, F.Speed * now, drop, 35, C), nil, "quem voa certo passa em " .. now)
		-- a posição que o servidor vê é de até 0,3 s atrás
		local late = math.max(0, now - 0.3)
		t.eq(W.Astray(now, F.Speed * late, (W.Fall(late, C)), 35, C), nil, "com a rede atrasada, em " .. now)
	end
	t.eq(W.Astray(2, F.Speed * 2 + F.Slack + 30, W.Fall(2, C), 35, C), "far", "longe demais")
	t.eq(W.Astray(3, F.Speed * 3, 10, 35, C), "high", "subindo")
	t.eq(W.Astray(air + F.Late + 0.1, 100, -20, 35, C), "late", "tempo demais no ar")
	t.eq(W.Astray(1, 0 / 0, 0, 35, C), "far", "número torto")
end
