--[[
	O portão da base (Shared/GateRules, Config.FX.Gate, Config.PlotLook.GateLeaf):
	- quem abre: o dono e quem está no grupo de saída do terreno (a mesma regra do servidor); invasor nunca, nem encostado;
	- abre para quem vem vindo, dos dois lados, e fecha depois que passa, sem ficar abrindo e fechando; com um estranho na rua,
	  abre em cima da hora e fecha logo atrás do dono;
	- andando, correndo ou voando de velocidade comprada, com 60 ou 20 quadros, a folha nunca passa pela pessoa;
	- a folha nunca passa do batente (não entra no poste nem no pilar), dá um tranquinho e para; fechada, fica em 0;
	- a pancada balança pouco e acaba; arrombado, a folha torta fica apoiada no chão e o cadeado voa, quica e para na frente do portão.
]]

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Rules = t.require("ReplicatedStorage/Shared/GateRules")
	local r = Config.FX.Gate
	local Exit = Config.Plots.Groups.Exit
	local WIDTH = Config.PlotLook.GateWidth / 2 - r.Hinge + r.Hinge - 0.1 -- da dobradiça à ponta da folha, no máximo

	---------------------------------------------------------------- quem abre
	t.check(Rules.Key(7, 7, "OwnerPlot3", Exit, 3), "o dono abre")
	t.check(Rules.Key(7, 9, Exit .. "3", Exit, 3), "quem está dentro sai")
	t.check(not Rules.Key(7, 9, Exit .. "4", Exit, 3), "o grupo de saída de outro terreno não abre este")
	t.check(not Rules.Key(7, 9, "Default", Exit, 3) and not Rules.Key(nil, 9, nil, Exit, 3), "invasor e terreno vazio: não abre")

	local function person(x: number, z: number, vx: number, vz: number, key: boolean): any
		return { x = x, z = z, vx = vx, vz = vz, key = key }
	end
	for _, z in { 0.6, 2, 5, 9 } do
		t.check(not Rules.Wants(false, 1, { person(0, z, 0, -16, false) }, r), "invasor vindo de " .. z .. ": fechado")
	end

	---------------------------------------------------------------- a pessoa atravessando o portão, quadro a quadro
	-- a pessoa é um cilindro (tronco e braços) de raio BODY; a folha, uma linha da dobradiça à ponta
	local BODY = 1.1
	local function touches(px: number, pz: number, s: number, a: number): boolean
		for k = 1, 12 do
			local x, z = Rules.Point(s, a, WIDTH * k / 12, r)
			if (x - px) ^ 2 + (z - pz) ^ 2 < BODY * BODY then
				return true
			end
		end
		return false
	end
	type Walk = { opened: number?, closed: number?, flips: number, crossed: boolean, wide: number, way: number, hits: number, wayOut: number }
	-- from = z de onde sai (mais = rua), x = por onde passa, speed, fps; stop = para nesse z; stranger = um estranho parado na rua
	local function walk(from: number, x: number, speed: number, fps: number, stop: number?, stranger: any?): Walk
		local dt = 1 / fps
		local dir = if from > 0 then -1 else 1
		local z, last = from, if stop then stop else -from
		local open, came, way = false, 1, 1
		local E, D = Rules.Leaf(), Rules.Leaf()
		local out: Walk = { flips = 0, crossed = false, wide = 0, way = 0, hits = 0, wayOut = 0 }
		local clock, look = 0, 0
		while clock < 40 / speed + 4 do
			clock += dt
			local moving = (last - z) * dir > 0
			if moving then
				z += dir * speed * dt
			end
			look += dt
			if look >= r.Check then
				look = 0
				local me = person(x, z, 0, if moving then dir * speed else 0, true)
				local want, who = Rules.Wants(open, came, if stranger then { me, stranger } else { me }, r)
				if want ~= open then
					open = want
					out.flips += 1
					if want and who then
						came = if who.z < 0 then -1 else 1
						way = Rules.Side(who, r)
						out.opened, out.way = math.abs(z), way
					else
						out.closed = z
					end
					local k = if want then Rules.Quick(speed, r) else r.Close
					Rules.Send(E, want, way, 98, k, 0, r)
					Rules.Send(D, want, way, 98, k, r.Second, r)
				end
			end
			for s, leaf in { [-1] = E, [1] = D } do
				local hit = Rules.Step(leaf, dt, if open then r.Bounce else r.CloseBounce, r)
				if hit > r.Loud then
					out.hits += 1
				end
				if math.abs(z) < 6 and touches(x, z, s, leaf.a) then
					out.crossed = true
				end
				out.wide = math.max(out.wide, math.abs(leaf.a))
			end
		end
		t.check(E.k == 0 and D.k == 0, "as folhas param")
		out.wayOut = math.max(math.abs(E.a), math.abs(D.a))
		return out
	end

	for _, speed in { 8, 16, 24, 32, 48, 64 } do
		for _, fps in { 60, 20 } do
			for _, from in { 26, -26 } do
				for _, x in { 0, 1.2, -1.6 } do
					local w = walk(from, x, speed, fps)
					local label = ("a %d studs/s, %d quadros, vindo %s, em x %.1f"):format(speed, fps, if from > 0 then "da rua" else "de dentro", x)
					t.check(w.opened ~= nil and w.opened >= 7.5, label .. ": abre antes de chegar (" .. tostring(w.opened) .. ")")
					t.check(w.flips == 2 and w.closed ~= nil and w.closed * from < 0, label .. ": abre uma vez e fecha depois de passar")
					t.check(not w.crossed, label .. ": a folha não passa pela pessoa")
					t.check(w.wide <= 98 + 1e-6 and w.wide > 97, label .. ": abre até o batente e não passa dele")
					t.check(w.way == 1, label .. ": abre para o quintal")
					t.check(w.wayOut < 1e-6, label .. ": fecha certinho no lugar")
				end
			end
		end
	end
	-- parado perto, no portão aberto: não fica batendo; indo embora sem passar, fecha
	for _, stop in { 7, 4, -4 } do
		t.eq(walk(26, 0, 16, 60, stop).flips, 1, "parou a " .. stop .. ": o portão espera aberto")
	end
	-- um estranho na rua, do lado: o dono entra e o portão fecha logo atrás dele; e não fica abrindo de novo com ele no quintal
	local thief = person(2, 5, 0, 0, false)
	for _, speed in { 16, 32 } do
		local alone, seen = walk(26, 0, speed, 60), walk(26, 0, speed, 60, nil, thief)
		t.check(seen.flips == 2 and not seen.crossed, "com um estranho: abre uma vez só e não passa no dono")
		t.check(seen.opened < alone.opened and math.abs(seen.closed) < math.abs(alone.closed) - 3, "com um estranho: abre em cima da hora e fecha logo atrás")
		local leaving = walk(-26, 0, speed, 60, nil, thief)
		t.check(leaving.flips == 2 and not leaving.crossed and leaving.way == 1, "saindo com um estranho na rua: abre antes, sem passar em ninguém")
	end
	-- parado perto com um estranho na rua: o portão não fica aberto à toa; no meio do vão, espera
	t.check(not Rules.Wants(true, 1, { person(0, -4.6, 0, 0, true), thief }, r), "o dono parou lá dentro com o ladrão na rua: fecha")
	t.check(Rules.Wants(true, 1, { person(0, -4.6, 0, 0, true) }, r), "sem ninguém na rua, espera aberto")
	t.check(Rules.Wants(true, 1, { person(0, 0.5, 0, 0, true), thief }, r), "no meio do vão, espera aberto")
	-- nasceu colado no portão, do lado de dentro: abre para a rua, para longe dele
	t.eq(Rules.Side(person(0, -3, 0, 16, true), r), -1, "colado no portão, de dentro: abre para a rua")
	t.eq(Rules.Side(person(0, 3, 0, -16, true), r), 1, "vindo da rua: sempre para o quintal")

	---------------------------------------------------------------- o batente e o poste
	local posts = { { 4.1, 0.45 }, { 4.1, 0.45 }, { 4.05, 1.0 } } -- a face do poste do lado do vão e até onde ele vai para dentro
	for level, post in posts do
		local stop = Config.PlotLook.GateLeaf.Stop[level]
		for a = 0, stop, 2 do
			for along = 0, 3.7, 0.1 do
				local x, z = Rules.Point(1, a, along, r)
				if math.abs(z) <= post[2] then
					-- a grossura da folha para o lado do poste
					local thick = 0.18 * math.abs(math.sin(math.rad(a)))
					t.check(x + thick <= post[1] + 1e-6, ("cercado %d: a %d graus, a folha entra no poste (%.2f)"):format(level, a, x + thick))
				end
			end
		end
	end

	---------------------------------------------------------------- a pancada
	local last = 0
	for _, damage in { 1, 5, 20, 60 } do
		local power = Rules.Power(damage, 250, r)
		t.check(power >= r.Hit[1] and power <= r.Hit[2] and power >= last, "pancada de " .. damage .. ": " .. power)
		last = power
	end
	t.eq(Rules.Power(0, 250, r), 0, "sem dano, sem tremida")
	local peak = 0
	for k = 0, 100 do
		peak = math.max(peak, math.abs(Rules.Rattle(k / 100, r.Hit[2], r)))
	end
	t.check(peak > r.Hit[2] * 0.5 and peak <= r.Hit[2], "a tremida cabe no tamanho dela (" .. peak .. ")")
	t.check(Rules.Rattle(0.02, 5, r) > 0, "a pancada empurra para dentro primeiro")
	t.eq(Rules.Rattle(r.RattleTime, 5, r), 0, "a tremida acaba")
	t.check(Rules.Sag(600, 600, r) == 0 and Rules.Sag(300, 600, r) > 0 and Rules.Sag(0, 600, r) == r.Sag, "cede conforme apanha")

	---------------------------------------------------------------- arrombado
	for level, tilt in r.Tilt do
		local sink = 3.6 * math.sin(math.rad(tilt)) -- quanto a ponta de baixo desceria (o GateFX levanta a folha isso, menos a folga do pé)
		t.check(sink < 0.9, "cercado " .. level .. ": a folha torta não sai voando do chão (" .. sink .. ")")
	end
	t.check(r.Crooked < math.min(table.unpack(Config.PlotLook.GateLeaf.Stop)), "a torta para antes do batente")
	t.check(math.abs(Rules.Fall(3, r) - 1) < 0.01 and Rules.Fall(0, r) == 0, "tomba, balança e para")
	for _, y in { 1.9, 5.4 } do
		local high, away, hops = 0, 0, 0
		for k = 0, 300 do
			local x, up, z, turn, n = Rules.Flight(k / 100, y, r)
			t.check(up >= r.Lock.Floor - 1e-6, "o cadeado não entra no chão")
			t.check(math.abs(x) < 3.9 and z >= 0 and z < 6, ("o cadeado cai na frente do portão (%.1f, %.1f)"):format(x, z))
			t.check(turn >= 0 and turn <= 1 and n >= hops, "gira e quica para a frente")
			high, away, hops = math.max(high, up), z, n
		end
		t.check(high > y + 1 and away > 3, "voa alto e cai longe da folha (" .. high .. ", " .. away .. ")")
		local _, floor, _, turn = Rules.Flight(3, y, r)
		t.check(floor == r.Lock.Floor and turn == 1, "no fim, parado no chão")
	end
	-- pendurado na folha: balança para fora e nunca entra nela
	local a, v = 0, 0
	local most = 0
	for k = 1, 240 do
		a, v = Rules.Dangle(a, v, if k < 30 then 30 else 0, 1 / 60, r)
		t.check(a >= 0 and a <= r.Dangle.Max, "o cadeado não entra na folha")
		most = math.max(most, a)
	end
	t.check(most > 20 and math.abs(a) < 1, "balança e para")

	for _, group in { r.Sounds.Stop, r.Sounds.Shut } do
		t.eq(#group, 3, "um som por cercado")
	end
	for name, s in r.Sounds do
		for _, one in if s.Name then { s } else s do
			t.check(type(Config.Sounds[one.Name]) == "string" and Config.Sounds[one.Name] ~= "", name .. ": o som " .. one.Name .. " já existe")
		end
	end
end
