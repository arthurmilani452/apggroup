--[[
	police_spec: as regras puras da polícia (Shared/PoliceRules; parte C, Task 1; decisões C-1 e C-4 do plano
	2026-12-18-avenida-fase3-parteC-policia).
	  - Config.Police com os números do plano;
	  - ZoneAt: 0 na praça, nas bases e no mar de trás; 1 a ActiveZones pela faixa em X, com |z| <= Config.Terrain.Edge.Side (o mundo todo entre os muros);
	  - Safe: praça e tudo com ZoneAt == 0; a calçada da zona 3 não é segura;
	  - LevelToEscape (C-1): nível de esteira que passa a velocidade da polícia, que corre mais atrás de quem treinou: 11, 21, 36, 51 e 61 nas zonas 2 a 6;
	  - Pick: tutorial, lugar seguro, agressor, alarme, mais perto, fora da zona e alvo mantido;
	  - GiveUp (15 s) e Reinforce (a zona e 1 livre da vizinha, a de baixo primeiro).
]]
return function(t)
	local R = t.require("ReplicatedStorage/Shared/PoliceRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local M = Config.Map
	local P = Config.Police

	-- Config
	t.check(P ~= nil, "Config.Police existe")
	t.eq(P.PerZone[2], 1, "PerZone 2"); t.eq(P.PerZone[3], 2, "PerZone 3")
	t.eq(P.PerZone[4], 2, "PerZone 4"); t.eq(P.PerZone[5], 2, "PerZone 5"); t.eq(P.PerZone[6], 2, "PerZone 6")
	t.check(P.PerZone[1] == nil, "nenhum policial na zona 1 (tutorial)")
	t.eq(P.Max, 9, "Max")
	local all = 0
	for zone = 2, M.ActiveZones do
		all += P.PerZone[zone] or 0
	end
	t.check(all <= P.Max, "o teto do servidor deixa a última zona sem polícia")
	t.eq(P.Speed[2], 21, "Speed 2"); t.eq(P.Speed[3], 27, "Speed 3"); t.eq(P.Speed[4], 33, "Speed 4"); t.eq(P.Speed[5], 39, "Speed 5")
	t.eq(P.Speed[6], 45, "Speed 6")
	t.eq(P.Cooldown, 1.2, "Cooldown")
	-- a briga: com a arma da zona, o policial cai com poucas pancadas; e ele deixa a pessoa (fôlego sem melhoria) tonta com poucas também
	local breath = Config.Upgrades.Stamina.Base
	for zone, want in { [2] = { "Chinelo", 4, 5 }, [3] = { "TacoMadeira", 3, 4 }, [4] = { "PeDeCabra", 3, 4 }, [5] = { "Estilingue", 5, 3 }, [6] = { "TacoAluminio", 3, 3 } } do
		t.eq(math.ceil(R.Health(zone) / Config.Weapons[want[1]].Damage), want[2], ("zona %d: pancadas de %s para derrubar o policial"):format(zone, want[1]))
		t.eq(math.ceil(breath / R.Damage(zone)), want[3], ("zona %d: cassetadas para deixar a pessoa tonta"):format(zone))
		t.check(R.Health(zone) > (P.Health[zone - 1] or 0) and R.Damage(zone) >= (P.Damage[zone - 1] or 0), ("zona %d: a briga não fica mais fácil que na anterior"):format(zone))
		t.check(math.ceil(R.Health(zone) / Config.Weapons.Soco.Damage) <= (if zone == 6 then 20 else 16), ("zona %d: nem no soco vira novela"):format(zone))
	end
	t.eq(P.Health[1], nil, "zona 1 não tem policial")
	t.eq(P.ChaseRadius, 90, "ChaseRadius"); t.eq(P.Near, 15, "Near"); t.eq(P.GiveUpAfter, 15, "GiveUpAfter")
	t.eq(P.DownTime, 20, "DownTime"); t.eq(P.Reinforce, 1, "Reinforce"); t.eq(P.WakeCheck, 2, "WakeCheck")
	t.eq(R.Speed(4), 33, "Speed(4)")
	t.check(P.Reach > Config.GuardAI.AttackReach and P.Reach < P.Near, "o cassetete alcança um pouco mais que a mão do segurança: na corrida nova, 0,2 s são de 4 a 9 studs")

	-- zona
	local start = M.AvenueStartX
	t.eq(R.ZoneAt(0, 0), 0, "a praça é zona 0")
	t.eq(R.ZoneAt(start + 1, 0), 1, "logo depois da praça é a zona 1")
	t.eq(R.ZoneAt(start + M.ZoneLength + 1, 0), 2, "a zona 2 começa uma ZoneLength depois")
	t.eq(R.ZoneAt(start + M.ZoneLength * 4 + 1, 0), 5, "a zona 5")
	t.eq(R.ZoneAt(start + M.ZoneLength * 5 + 1, 0), 6, "a zona 6")
	t.eq(R.ZoneAt(start + M.ZoneLength * M.ActiveZones + 1, 0), 0, "depois da última zona ativa é 0")
	local side = Config.Terrain.Edge.Side
	t.eq(R.ZoneAt(start + 10, M.ZoneWidth / 2 + 1), 1, "atrás das lojas (além de ZoneWidth / 2) ainda é da zona")
	t.eq(R.ZoneAt(start + 10, -(M.ZoneWidth / 2 + 100)), 1, "nem 100 studs para o lado da calçada tira da zona")
	t.eq(R.ZoneAt(start + 10, side), 1, "o muro invisível ainda é da zona")
	t.eq(R.ZoneAt(start + 10, side + 1), 0, "além do muro invisível é 0")
	t.eq(R.ZoneAt(-100, 0), 0, "o mar de trás é 0")
	local ang = math.rad(M.PlotAngles[1])
	t.eq(R.ZoneAt(M.PlotRadius * math.cos(ang), M.PlotRadius * math.sin(ang)), 0, "o ponto de uma base é 0")

	-- lugar seguro
	t.check(R.Safe(0, 0), "a praça é segura")
	t.check(R.Safe(M.PlazaRadius, 0), "a borda da praça é segura")
	t.check(R.Safe(M.PlotRadius * math.cos(ang), M.PlotRadius * math.sin(ang)), "uma base é segura")
	t.check(not R.Safe(start + M.ZoneLength * 2 + 50, 0), "a calçada da zona 3 não é segura")
	t.check(not R.Safe(start + M.ZoneLength * 2 + 50, M.ZoneWidth / 2 + 100), "o quintal atrás das lojas da zona 3 não é seguro")
	t.check(not R.Safe(start + M.ZoneLength * 2 + 50, -(side - 5)), "o fundo do mapa, junto do muro, não é seguro")

	-- nível de esteira para fugir (C-1)
	t.eq(R.LevelToEscape(2), 11, "esteira para fugir da zona 2")
	t.eq(R.LevelToEscape(3), 21, "esteira para fugir da zona 3")
	t.eq(R.LevelToEscape(4), 36, "esteira para fugir da zona 4")
	t.eq(R.LevelToEscape(5), 51, "esteira para fugir da zona 5")
	t.eq(R.LevelToEscape(6), 61, "esteira para fugir da zona 6")
	for z = 2, 6 do
		local L = R.LevelToEscape(z)
		local T = Config.Treadmill
		local function gap(level: number): number -- quanto o ladrão com o malote ganha por segundo
			local legs = T.Base + T.Per * level
			return Config.Carry.SpeedMult * legs - R.Speed(z, legs)
		end
		t.check(gap(L) > 0, "no nível " .. L .. " passa a polícia da zona " .. z)
		t.check(gap(L - 1) <= 1e-9, "um nível a menos não passa (zona " .. z .. ")")
		-- quem treina mais foge com mais folga, e nem no máximo a folga vira passeio
		t.check(gap(T.MaxLevel) > gap(L) and gap(T.MaxLevel) <= 12, "no nível 80 a folga da zona " .. z .. " é de " .. gap(T.MaxLevel) .. " studs/s")
	end

	-- escolha do alvo (zona 3)
	local zx = start + M.ZoneLength * 2 + 100
	local function officer(extra: any): any
		local o: any = { Zone = 3, X = zx, Z = 0, AttackerUntil = 0 }
		for k, v in extra or {} do o[k] = v end
		return o
	end
	local function person(id: number, dx: number, extra: any): any
		local p: any = { Id = id, X = zx + dx, Z = 0, Carrying = true, Holding = nil, Tutorial = false, Knocked = false }
		for k, v in extra or {} do p[k] = v end
		return p
	end
	local now = 100

	t.eq(R.Pick(officer(), { person(1, 10) }, now), 1, "quem carrega é escolhido")
	t.eq(R.Pick(officer(), { person(1, 10, { Carrying = false }) }, now), nil, "quem não carrega não é escolhido")
	t.eq(R.Pick(officer(), { person(1, 10, { Tutorial = true }) }, now), nil, "tutorial: quem carrega e está no tutorial não é escolhido")
	t.eq(R.Pick(officer(), { person(1, 10, { Knocked = true }) }, now), nil, "nocauteado não é escolhido")
	t.eq(R.Pick(officer(), { person(1, 10, { Tutorial = true, Carrying = true }), person(2, 20) }, now), 2, "o do tutorial é pulado")
	-- lugar seguro: a praça (a 0, 0) e uma base
	t.eq(R.Pick(officer({ X = 0, Z = 0 }), { person(1, 0, { X = 0, Z = 0 }) }, now), nil, "lugar seguro: quem carrega na praça não é escolhido")
	local bx, bz = M.PlotRadius * math.cos(ang), M.PlotRadius * math.sin(ang)
	t.eq(R.Pick(officer({ X = bx, Z = bz }), { person(1, 0, { X = bx, Z = bz }) }, now), nil, "lugar seguro: quem carrega na base não é escolhido")
	-- fora da zona do policial
	t.eq(R.Pick(officer(), { person(1, 0, { X = start + M.ZoneLength + 100 }) }, now), nil, "zona: quem está em outra zona não é escolhido")
	-- fora do raio
	t.eq(R.Pick(officer(), { person(1, P.ChaseRadius + 1) }, now), nil, "fora do ChaseRadius não é escolhido")
	t.eq(R.Pick(officer(), { person(1, P.ChaseRadius - 1) }, now), 1, "dentro do ChaseRadius é escolhido")
	-- mais perto
	t.eq(R.Pick(officer(), { person(1, 30), person(2, 10), person(3, 20) }, now), 2, "entre dois que carregam, o mais perto")
	-- agressor
	t.eq(R.Pick(officer({ AttackerId = 1, AttackerUntil = now + 5 }), { person(1, 40, { Carrying = false }), person(2, 5) }, now), 1, "o agressor ganha de quem carrega")
	t.eq(R.Pick(officer({ AttackerId = 1, AttackerUntil = now - 1 }), { person(1, 40, { Carrying = false }), person(2, 5) }, now), 2, "o agressor vencido não conta")
	t.eq(R.Pick(officer({ AttackerId = 1, AttackerUntil = now + 5 }), { person(1, 40, { Tutorial = true, Carrying = false }), person(2, 5) }, now), 2, "o agressor no tutorial não é escolhido")
	t.eq(R.Pick(officer({ AttackerId = 1, AttackerUntil = now + 5 }), { person(1, 0, { X = 0, Z = 0, Carrying = false }), person(2, 5) }, now), 2, "o agressor em lugar seguro não é escolhido")
	-- alarme
	t.eq(R.Pick(officer({ AlarmShop = "Pastelaria" }), { person(1, 5), person(2, 40, { Carrying = false, Holding = "Pastelaria" }) }, now), 2, "quem segura E na loja do alarme ganha de quem carrega")
	t.eq(R.Pick(officer({ AlarmShop = "Pastelaria" }), { person(1, 5), person(2, 40, { Carrying = false, Holding = "Outra" }) }, now), 1, "quem segura outra loja não conta")
	-- alvo mantido
	t.eq(R.Pick(officer({ Target = 1 }), { person(1, 30), person(2, 5) }, now), 1, "com o alvo ainda válido, fica com ele")
	t.eq(R.Pick(officer({ Target = 1 }), { person(1, 30, { Knocked = true }), person(2, 5) }, now), 2, "alvo inválido: escolhe outro")
	t.eq(R.Pick(officer({ Target = 9 }), { person(2, 5) }, now), 2, "alvo que saiu: escolhe outro")
	t.eq(R.Pick(officer(), {}, now), nil, "ninguém por perto")

	-- fuga: sumido e rastro frio (plano da fuga, Task 1)
	t.eq(R.Pick(officer(), { person(1, 5, { Vanished = true }) }, now), nil, "sumido não é alvo")
	t.eq(R.Pick(officer({ Target = 1 }), { person(1, 5, { Vanished = true }) }, now), nil, "quem some deixa de ser o alvo de antes")
	t.eq(R.Pick(officer(), { person(1, 14, { PickRadius = 15 }) }, now), 1, "raio do rastro frio: a 14 é alvo")
	t.eq(R.Pick(officer(), { person(1, 16, { PickRadius = 15 }) }, now), nil, "raio do rastro frio: a 16 não")
	t.eq(R.Pick(officer(), { person(1, 49) }, now), 1, "sem rastro frio: a 49 é alvo")
	t.eq(R.Pick(officer({ AttackerId = 1, AttackerUntil = now + 5 }), { person(1, 5, { Carrying = false, Vanished = true }) }, now), nil, "atacante sumido não é alvo")
	t.eq(R.Pick(officer({ AlarmShop = "Posto" }), { person(1, 5, { Carrying = false, Holding = "Posto", Vanished = true }) }, now), nil, "quem segura o caixa sumido não é alvo")

	-- desistência
	t.check(not R.GiveUp(0, 14.9), "14,9 s não desiste")
	t.check(R.GiveUp(0, 15), "15 s desiste")
	t.check(not R.GiveUp(100, 114.9), "relativo ao lastNear: não desiste")
	t.check(R.GiveUp(100, 115), "relativo ao lastNear: desiste")

	-- reforço
	local officers = {
		{ Id = "p4a", Zone = 4, Busy = false }, { Id = "p4b", Zone = 4, Busy = true },
		{ Id = "p3b", Zone = 3, Busy = false }, { Id = "p3a", Zone = 3, Busy = false },
		{ Id = "p5a", Zone = 5, Busy = false },
	}
	local got = R.Reinforce(4, officers)
	table.sort(got)
	t.eq(table.concat(got, ","), "p3a,p4a,p4b", "Reinforce(4): os 2 da zona 4 e 1 livre da zona 3 (o de menor Id)")
	local busy3 = {
		{ Id = "p4a", Zone = 4, Busy = false }, { Id = "p3a", Zone = 3, Busy = true }, { Id = "p5a", Zone = 5, Busy = false },
	}
	local g2 = R.Reinforce(4, busy3)
	table.sort(g2)
	t.eq(table.concat(g2, ","), "p4a,p5a", "sem livre embaixo, vale a de cima")
	local g3 = R.Reinforce(2, { { Id = "a", Zone = 2, Busy = false }, { Id = "b", Zone = 3, Busy = true } })
	t.eq(table.concat(g3, ","), "a", "sem vizinha livre, só os da zona")
	t.eq(#R.Reinforce(9, officers), 0, "zona sem polícia: nada")
end
