return function(t)
	local CB = t.require("ReplicatedStorage/Shared/CombatRules")

	local function p(o)
		local b = { Id = 1, Knocked = false, ProtectedUntil = 0, InPlaza = false, Carrying = false }
		for k, v in o or {} do
			b[k] = v
		end
		return b
	end
	local a, v = p({ Id = 1 }), p({ Id = 2 })
	t.check(CB.CanHit(a, v, 10), "caso básico")
	t.check(not CB.CanHit(a, a, 10), "não bate em si")
	t.check(not CB.CanHit(a, p({ Id = 2, InPlaza = true }), 10), "praça sem malote")
	t.check(CB.CanHit(a, p({ Id = 2, InPlaza = true, Carrying = true }), 10), "praça com malote")
	t.check(not CB.CanHit(a, p({ Id = 2, Knocked = true }), 10), "tonto não leva")
	t.check(not CB.CanHit(p({ Id = 1, Knocked = true }), v, 10), "tonto não ataca")
	t.check(not CB.CanHit(p({ Id = 1, Carrying = true }), v, 10), "carregando não ataca")
	t.check(not CB.CanHit(a, p({ Id = 2, ProtectedUntil = 12 }), 10), "protegido")
	t.check(CB.CanHit(a, p({ Id = 2, ProtectedUntil = 12 }), 12), "proteção acabou")

	t.eq(CB.Damage("PeDeCabra", 1, false, "gate"), 66)
	t.eq(CB.Damage("PeDeCabra", 1, false, "player"), 22)
	t.eq(CB.Damage("Soco", 1, false, "gate"), 5, "sem GateMult")
	t.eq(CB.Damage("TacoMadeira", 1, true, "player"), 7.5, "dono em casa leva metade")
	t.eq(CB.Damage("TacoMadeira", 1, true, "guard"), 15)
	t.eq(CB.Damage("TacoMadeira", 1, true, "gate"), 15, "portão não tem metade")
	t.eq(CB.Damage("TacoMadeira", 3, false, "player"), 15 * 1.3, "estrelas")

	local o = { X = 0, Y = 0, Z = 0 }
	local look = { X = 0, Y = 0, Z = -2 } -- não é unitário
	local function deg(d)
		local r = math.rad(d)
		return { X = math.sin(r) * 3, Y = 0, Z = -math.cos(r) * 3 }
	end
	t.check(CB.InCone(o, look, deg(0), 5, 70))
	t.check(CB.InCone(o, look, deg(30), 5, 70), "30 graus acerta")
	t.check(not CB.InCone(o, look, deg(40), 5, 70), "40 graus erra")
	t.check(not CB.InCone(o, look, deg(0), 2.9, 70), "fora do alcance")
	t.check(CB.InCone(o, look, deg(0), 3, 70), "alcance inclusivo")
	t.check(CB.InCone(o, look, o, 5, 70), "alvo na origem")
end
