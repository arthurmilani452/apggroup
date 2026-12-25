--[[
	A Roda das Frutas no servidor (Game/Wheel): Wheel.Make com relógio, corpos e movimentos falsos. As contas do giro, da fila e do voo quem confere
	é o wheel_spec.luau; a roda, o prompt e o corpo de verdade, o tools/smoke/roda_check.py, no servidor do Roblox.
]]
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local R = t.require("ReplicatedStorage/Shared/WheelRides")
	local Wheel = t.require("ServerScriptService/Game/Wheel")
	local C = Config.Wheel
	local TICK, TOP, DECK = 0.1, 45, 1.5

	-- a roda de mentira: a altura da cabine sai das mesmas contas; quem voa vai para a frente na velocidade certa, a não ser que o teste mude
	local function world()
		local w = { now = 5000, notes = {}, log = {}, plans = {} }
		local function say(p, what)
			table.insert(w.log, p.name .. " " .. what)
		end
		w.sys = Wheel.Make({
			Now = function() return w.now end,
			Pods = 12,
			Reach = 13,
			Floor = 0,
			Body = function(p) return p.body end,
			Grounded = function(p) return p.body ~= nil and p.body.Y <= (p.ground or 3) end,
			Publish = function(text) table.insert(w.plans, text) end,
			Sit = function(p, pod, now)
				say(p, "senta"); p.pod, p.seated, p.state = pod, now, "seat"
				if w.broken then
					error("de propósito")
				end
			end,
			Place = function(p, pod, angle)
				local _, y = R.Pin(angle, pod, 12, 17)
				p.body.Y, p.placed = 25 + y, (p.placed or 0) + 1
			end,
			Stand = function(p) say(p, "levanta"); p.state = "out" end,
			Free = function(p) say(p, "no deck"); p.state, p.body.Y, p.body.Far = "free", DECK + 3, 5 end,
			Fly = function(p, pod, angle, now)
				say(p, "voa"); p.state, p.body.X, p.body.Y, p.body.Z = "fly", 0, TOP, 0
				return 0, TOP, 0
			end,
			Land = function(p, back) say(p, if back then "volta ao deck" else "pousa"); p.state = "free" end,
			Drop = function(p) say(p, "larga"); p.state = "free" end,
			Notify = function(p, key) table.insert(w.notes, p.name .. " " .. key) end,
		})
		function w.join(name)
			return { name = name, body = { Alive = true, Knocked = false, Busy = false, Moved = false, Carrying = false, Chased = false, Invading = false, Far = 5, X = 0, Y = DECK + 3, Z = 0 } }
		end
		function w.run(seconds, fly)
			for _ = 1, math.round(seconds / TICK) do
				w.now += TICK
				if fly then
					fly(TICK)
				end
				w.sys.Step()
			end
		end
		-- anda até acontecer (no máximo `most` segundos)
		function w.untilTrue(most, check)
			local from = w.now
			while not check() and w.now - from < most do
				w.run(TICK)
			end
			return check()
		end
		return w
	end
	local function glide(p, speed, fall)
		return function(dt)
			p.body.X += (speed or C.Fly.Speed) * dt
			p.body.Y -= (fall or C.Fly.Fall) * dt
		end
	end

	-------------------------------------------------------------------
	-- a volta inteira, sentado
	-------------------------------------------------------------------
	local w = world()
	local ana = w.join("Ana")
	w.run(3)
	t.check(R.Read(w.plans[1]) ~= nil, "a roda começa com um plano que as telas entendem")
	local quiet = #w.plans
	w.run(20)
	t.eq(#w.plans, quiet, "vazia, ela não manda mais nada")
	t.check(w.sys.Ask(ana), "do deck, pode")
	t.eq(w.notes[1], "Ana WHEEL_COMING", "a cabine vem vindo"); t.check(not w.sys.IsRiding(ana), "na fila ainda está no chão, solta")
	t.check(w.untilTrue(8, function() return ana.state == "seat" end), "a cabine para embaixo e a pessoa senta")
	t.check(w.sys.IsRiding(ana), "está na roda")
	t.check(not w.sys.Ask(ana), "não senta duas vezes")
	w.run(C.HopTime + C.PlaceEvery + 0.2)
	t.check(ana.placed ~= nil, "sentada: o servidor sabe onde ela está")
	local seatedAt = w.now
	t.check(not w.sys.Jump(ana), "embaixo não pula")
	t.check(w.untilTrue(20, function() return ana.body.Y > 25 + 17 - 0.01 end), "chega no alto")
	local climb = w.now - seatedAt
	t.check(climb > 9 and climb < 15, ("uns 12 s até o alto (%.1f)"):format(climb))
	t.check(w.untilTrue(C.Top + 30, function() return ana.state == "out" end), "não pulou: volta sentada e levanta")
	t.check(w.sys.IsRiding(ana), "descendo o degrau ainda é da roda")
	w.run(C.HopTime + 0.15)
	t.eq(ana.state, "free"); t.eq(w.log[#w.log], "Ana no deck"); t.check(not w.sys.IsRiding(ana), "solta no deck")
	t.check(not w.sys.Ask(ana), "logo depois, não"); w.run(C.Cooldown + 0.1)
	t.check(w.sys.Ask(ana), "depois do intervalo, de novo")

	-------------------------------------------------------------------
	-- o pulo do alto, até a areia
	-------------------------------------------------------------------
	local function lift(name)
		local at = world()
		local p = at.join(name or "Ana")
		at.sys.Ask(p)
		at.untilTrue(30, function() return at.sys.Jump(p) end)
		return at, p
	end
	w, ana = lift()
	t.eq(ana.state, "fly", "pulou lá do alto"); t.check(w.sys.IsRiding(ana), "voando ainda conta: sem malote e sem golpe")
	t.check(not w.sys.Jump(ana), "um pulo só"); t.check(not w.sys.Ask(ana), "voando não entra na fila")
	w.run(3, glide(ana)); t.eq(ana.state, "fly", "o voo na velocidade certa passa na conferência")
	w.run(4, glide(ana)); t.eq(w.log[#w.log], "Ana pousa", "pousou na areia"); t.check(not w.sys.IsRiding(ana))
	w.run(1); t.eq(#w.log, 3, "senta, voa, pousa e mais nada")

	w, ana = lift()
	w.run(2, glide(ana, C.Fly.Speed * 2.2)); t.eq(w.log[#w.log], "Ana volta ao deck", "rápido demais: volta para o deck")
	w, ana = lift()
	w.run(20, function() end); t.eq(w.log[#w.log], "Ana pousa", "parado no ar: o voo acaba sozinho")
	w, ana = lift()
	w.run(1.5, glide(ana, 10, -20)); t.eq(w.log[#w.log], "Ana pousa", "subindo de guarda-sol: acaba o voo")
	w, ana = lift()
	ana.ground = 30; w.run(3, glide(ana)); t.eq(w.log[#w.log], "Ana pousa", "um telhado no caminho também é chão")

	-- fora da hora: subindo, muito depois do alto, da fila ou sem estar na roda
	w = world(); ana = w.join("Ana")
	t.check(not w.sys.Jump(ana), "do chão não pula")
	w.sys.Ask(ana); t.check(not w.sys.Jump(ana), "da fila também não")
	w.untilTrue(8, function() return ana.state == "seat" end); w.run(6)
	t.check(not w.sys.Jump(ana), "subindo não")
	w.untilTrue(20, function() return ana.body.Y > 25 + 17 - 0.01 end); w.run(C.Top + 7)
	t.check(ana.state == "seat" and not w.sys.Jump(ana), "já na descida não")

	-------------------------------------------------------------------
	-- quem não sobe
	-------------------------------------------------------------------
	w = world(); ana = w.join("Ana")
	ana.body.Carrying = true; t.check(not w.sys.Ask(ana)); t.eq(w.notes[1], "Ana WHEEL_NOT_NOW", "com malote: um aviso")
	ana.body.Carrying, ana.body.Chased = false, true; t.check(not w.sys.Ask(ana)); t.eq(w.notes[2], "Ana WHEEL_NOT_NOW", "com a polícia atrás: o mesmo")
	t.eq(#w.notes, 2)
	ana.body.Chased = false
	for _, bad in { { Alive = false }, { Knocked = true }, { Busy = true }, { Invading = true }, { Far = 60 } } do
		local body = table.clone(ana.body)
		for k, v in bad do
			body[k] = v
		end
		t.check(not w.sys.Ask({ name = "Outro", body = body }), "não sobe")
	end
	t.check(not w.sys.Ask({ name = "Ninguém" }), "sem corpo não sobe")
	t.eq(#w.notes, 2, "e sem aviso à toa"); w.run(10); t.eq(#w.log, 0)

	-- na fila: quem sai de perto, pega um malote ou some perde a vez, e a roda não senta ninguém
	for _, case in { { "Far", 40, "WHEEL_LOST" }, { "Carrying", true, "WHEEL_NOT_NOW" }, { "Alive", false, nil } } do
		w = world(); ana = w.join("Ana"); w.run(5); w.sys.Ask(ana)
		ana.body[case[1]] = case[2]; w.run(12)
		t.eq(#w.log, 0, "não sentou"); t.eq(w.notes[2], if case[3] then "Ana " .. case[3] else nil)
	end

	-- cheia: doze sobem, o décimo terceiro espera; cada um na sua cabine
	w = world()
	local all, pods = {}, {}
	for n = 1, 12 do
		all[n] = w.join("P" .. n); t.check(w.sys.Ask(all[n]), "cabe o " .. n)
	end
	local late = w.join("Tarde")
	t.check(not w.sys.Ask(late)); t.eq(w.notes[#w.notes], "Tarde WHEEL_FULL")
	w.run(12)
	for _, p in all do
		if p.pod then
			t.check(not pods[p.pod], "uma pessoa por cabine"); pods[p.pod] = true
		end
	end
	t.check(next(pods) ~= nil, "os primeiros já sentaram")
	w.run(420)
	for _, p in all do
		t.eq(p.state, "free", p.name .. " deu a volta e saiu")
	end

	-------------------------------------------------------------------
	-- ninguém fica preso
	-------------------------------------------------------------------
	for _, why in { "dead", "gone", "knocked", "moved", "left" } do
		for _, stage in { "seat", "top", "out", "fly" } do
			w = world(); ana = w.join("Ana"); w.sys.Ask(ana)
			w.untilTrue(8, function() return ana.state == "seat" end)
			if stage == "top" then
				w.untilTrue(20, function() return ana.body.Y > 25 + 17 - 0.01 end)
			elseif stage == "out" then
				w.untilTrue(50, function() return ana.state == "out" end)
			elseif stage == "fly" then
				w.untilTrue(30, function() return w.sys.Jump(ana) end)
			end
			local what = why .. " em " .. stage
			if why == "left" then
				w.sys.Forget(ana)
			elseif why == "gone" then
				ana.body = nil
			else
				ana.body[if why == "dead" then "Alive" elseif why == "knocked" then "Knocked" else "Moved"] = why ~= "dead"
			end
			w.run(TICK * 2)
			if not (why == "moved" and stage == "fly") then -- voando, quem confere o lugar é a conta do voo
				t.eq(w.log[#w.log], "Ana larga", what); t.check(not w.sys.IsRiding(ana), what)
				local said = #w.log
				w.run(40); t.eq(#w.log, said, what .. ": nada mais mexe nela")
				local beto = w.join("Beto")
				t.check(w.sys.Ask(beto) and w.untilTrue(8, function() return beto.state == "seat" end), what .. ": a cabine serve ao próximo")
			end
		end
	end

	-- se o passo quebrar no meio, todo mundo volta para o chão e a roda recomeça
	w = world(); ana = w.join("Ana"); w.sys.Ask(ana); w.untilTrue(8, function() return ana.state == "seat" end)
	local beto = w.join("Beto")
	w.untilTrue(30, function() return w.sys.Jump(ana) end)
	w.sys.Ask(beto); w.broken = true
	local ok = pcall(function() w.run(12) end)
	t.check(not ok, "o erro aparece")
	w.broken = false; w.sys.Reset()
	t.check(ana.state == "free" and beto.state == "free", "os dois soltos"); t.check(not w.sys.IsRiding(ana) and not w.sys.IsRiding(beto))
	w.run(C.Cooldown + 0.1); t.check(w.sys.Ask(beto) and w.untilTrue(8, function() return beto.state == "seat" end), "e ela volta a funcionar")

	-- cada plano novo começa igual ao velho: a tela que recebe C.Lead depois não vê a cabine pular
	w = world(); w.run(1)
	for n = 1, 4 do
		w.sys.Ask(w.join("G" .. n)); w.run(3)
	end
	w.run(60)
	t.check(#w.plans > 5, "muitas paradas")
	for n = 2, #w.plans do
		local old, new = R.Read(w.plans[n - 1]), R.Read(w.plans[n])
		if new.Start > old.Start then
			local a, b = R.Turn(old, new.Start, C), R.Turn(new, new.Start, C)
			t.check(math.abs((a - b + 180) % 360 - 180) < 0.02, "sem tranco no plano " .. n)
		end
	end
end
