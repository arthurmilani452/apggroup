--[[
	Tirolesa (Task 28, spec A.9 item 4): o tempo e a posição ao longo do cabo (ZiplineRules.RootAt e Ease), quem pode descer
	(ZiplineRules.Refuse), os números do Config.Zipline e o morro da tirolesa no TerrainPlan (o único morro dentro dos muros:
	sobe-se andando e o topo é plano para a torre).
]]
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Z = t.require("ReplicatedStorage/Shared/ZiplineRules")
	local TP = t.require("ReplicatedStorage/Shared/TerrainPlan")
	local C = Config.Zipline
	local EPS = 1e-6
	local near = function(a, b, e)
		return math.abs(a - b) <= (e or EPS)
	end

	-- os números do plano (verbatim) e os de apoio
	t.eq(C.Time, 6, "a descida leva 6 s")
	t.eq(C.Cooldown, 2, "intervalo de 2 s entre descidas")
	t.check(C.Drop > 0 and C.Drop < C.Time / 4, "a queda na areia é a parte curta do fim")
	t.check(C.Hang > 3 and C.Hang < 6, "a raiz fica uns braços abaixo do cabo")
	t.check(C.Ease >= 0 and C.Ease <= 1, "a curva da descida mistura reta e suave")
	t.check(C.Rate >= 1 and C.Rate <= 4, "toques no prompt por segundo")

	-- a curva da descida: começa em 0, acaba em 1, sempre andando para a frente, sai e chega devagar (sem parar) e nunca
	-- passa de (1 + Ease / 2) vezes a velocidade média
	t.eq(Z.Ease(0, C.Ease), 0, "começa no começo")
	t.eq(Z.Ease(1, C.Ease), 1, "acaba no fim")
	t.eq(Z.Ease(-1, C.Ease), 0, "antes de começar")
	t.eq(Z.Ease(2, C.Ease), 1, "depois de acabar")
	local prev, fastest, slowest = 0, 0, math.huge
	local n = 600
	for i = 1, n do
		local s = Z.Ease(i / n, C.Ease)
		local speed = (s - prev) * n
		fastest = math.max(fastest, speed)
		slowest = math.min(slowest, speed)
		t.check(s >= prev - EPS, "a roldana não volta")
		prev = s
	end
	t.check(fastest <= 1 + C.Ease / 2 + 1e-3, "no máximo " .. (1 + C.Ease / 2) .. " vezes a média: " .. fastest)
	t.check(slowest > 0.3, "nunca para no meio do cabo: " .. slowest)
	t.check(Z.Ease(0.5, C.Ease) > 0.49 and Z.Ease(0.5, C.Ease) < 0.51, "na metade do tempo, na metade do cabo")
	t.check(near(Z.Ease(0.3, 0), 0.3), "Ease 0: reta")

	-- a raiz de quem desce, num cabo de teste
	local line = {
		Start = { X = 10, Y = 40, Z = 20 },
		Stop = { X = 210, Y = 12, Z = -80 },
		Landing = { X = 210, Y = -0.05, Z = -80 },
		Hang = C.Hang,
		Time = C.Time,
		Drop = C.Drop,
		Ease = C.Ease,
	}
	local stand = 3
	local slide = C.Time - C.Drop
	local function root(e)
		local x, y, z = Z.RootAt(line, e, stand)
		return { X = x, Y = y, Z = z }
	end
	local function same(p, q, e, msg)
		t.check(near(p.X, q.X, e) and near(p.Y, q.Y, e) and near(p.Z, q.Z, e),
			("%s: (%.3f, %.3f, %.3f) e (%.3f, %.3f, %.3f)"):format(msg, p.X, p.Y, p.Z, q.X, q.Y, q.Z))
	end
	same(root(0), { X = 10, Y = 40 - C.Hang, Z = 20 }, EPS, "no começo: embaixo da roldana")
	same(root(-3), root(0), EPS, "antes de começar fica no começo")
	same(root(slide), { X = 210, Y = 12 - C.Hang, Z = -80 }, 1e-9, "a roldana para no Stop")
	same(root(C.Time), { X = 210, Y = -0.05 + stand, Z = -80 }, 1e-9, "no fim: de pé na areia")
	same(root(C.Time + 10), root(C.Time), EPS, "depois do fim fica na areia")
	-- deslizando: sempre na linha do cabo (a raiz Hang abaixo dele), andando para o fim
	local dx, dy, dz = 200, -28, -100
	local last = -1
	for i = 1, 50 do
		local e = slide * i / 51
		local p = root(e)
		local k = (p.X - 10) / dx
		t.check(k > last, "anda para o fim")
		last = k
		t.check(near(p.Y + C.Hang, 40 + dy * k, 1e-6) and near(p.Z, 20 + dz * k, 1e-6), "na linha do cabo em " .. e .. " s")
		t.check(near(k, Z.Ease(e / slide, C.Ease), 1e-9), "a fração do cabo é a da curva")
	end
	-- a metade do tempo de deslizar fica perto da metade do cabo
	local mid = root(slide / 2)
	t.check(math.abs((mid.X - 10) / dx - 0.5) < 0.01, "na metade do tempo, na metade do cabo")
	-- caindo na areia: em cima do Landing, só descendo, e cada vez mais rápido (gravidade)
	local fall = {}
	for i = 0, 10 do
		local p = root(slide + C.Drop * i / 10)
		t.check(near(p.X, 210) and near(p.Z, -80), "cai em linha reta em cima do Landing")
		table.insert(fall, p.Y)
	end
	for i = 2, #fall do
		t.check(fall[i] <= fall[i - 1] + EPS, "só desce")
		t.check(fall[i] >= -0.05 + stand - EPS, "nunca passa da areia")
	end
	t.check(fall[2] - fall[3] > fall[1] - fall[2], "cai cada vez mais rápido")

	-- quem pode descer: a primeira razão que falhar, na ordem
	local ok = { Alive = true, Riding = false, Since = math.huge, Knocked = false, Carrying = false, Distance = 3, Reach = 12 }
	local function with(changes)
		local s = table.clone(ok)
		for k, v in changes do
			s[k] = v
		end
		return Z.Refuse(s, C.Cooldown)
	end
	t.eq(Z.Refuse(ok, C.Cooldown), nil, "vivo, parado, longe do intervalo, sem malote e no deck: desce")
	t.eq(with({ Alive = false }), "character", "sem personagem vivo")
	t.eq(with({ Riding = true }), "riding", "já está descendo")
	t.eq(with({ Since = C.Cooldown - 0.1 }), "cooldown", "acabou de descer")
	t.eq(with({ Since = C.Cooldown + 0.01 }), nil, "passou o intervalo")
	t.eq(with({ Knocked = true }), "knocked", "tonto")
	t.eq(with({ Carrying = true }), "carrying", "com malote")
	t.eq(with({ Distance = 12.5 }), "far", "longe do prompt (cliente modificado)")
	t.eq(with({ Riding = true, Carrying = true }), "riding", "descendo vem antes")
	t.eq(with({ Knocked = true, Carrying = true }), "knocked", "tonto vem antes do malote")

	-- o morro da tirolesa no terreno
	local T = Config.Terrain
	local M = T.Mound
	t.check(M ~= nil and #M.Tiers >= 3, "Config.Terrain.Mound com degraus")
	local plan = TP.Build(Config)
	local grid = TP.Rasterize(plan, T.Voxel, T.SurfaceLift)
	local top = M.Tiers[#M.Tiers][2]
	local function at(x: number, z: number)
		return TP.SurfaceAt(grid, x, z)
	end
	-- cada degrau com a superfície no voxel (4k + SurfaceLift: o FillCylinder arredonda) e de 4 em 4 para dentro
	for i, tier in M.Tiers do
		t.check((tier[2] - T.SurfaceLift) % T.Voxel == 0, "degrau no voxel: " .. tier[2])
		if i > 1 then
			local prevTier = M.Tiers[i - 1]
			t.check(tier[2] - prevTier[2] <= T.Voxel, "degrau de no máximo um voxel")
			t.check(prevTier[1] - tier[1] >= 2 * T.Voxel, "degrau de pelo menos 2 voxels de largura (sobe-se andando)")
		end
	end
	t.check(M.Tiers[1][2] - T.Top <= T.Voxel, "o primeiro degrau sai do chão com no máximo um voxel")
	-- o topo: plano na altura do último degrau onde a torre fica (até 2 voxels antes da beirada)
	local plateau = M.Tiers[#M.Tiers][1] - 2 * T.Voxel
	for dx = -plateau, plateau, 2 do
		for dz = -plateau, plateau, 2 do
			if dx * dx + dz * dz <= plateau * plateau then
				local col = at(M.X + dx, M.Z + dz)
				t.check(col and col.Top and near(col.Top, top) and col.Water == nil and col.Material == M.Material,
					("topo do morro plano em %g, %g"):format(dx, dz))
			end
		end
	end
	-- sobe-se andando: em 16 rumos, do pé ao topo, a superfície nunca desce para dentro; e duas colunas vizinhas (de 4 studs,
	-- dos lados e na diagonal) nunca diferem mais de um voxel (o terreno arredonda o degrau numa rampa; com os degraus de 2
	-- voxels de largura, conferidos acima, a rampa média fica em uns 27 graus)
	for k = 0, 15 do
		local a = 2 * math.pi * k / 16
		local prevY = -math.huge
		for r = M.Tiers[1][1] + T.Voxel, 0, -2 do
			local col = at(M.X + r * math.cos(a), M.Z + r * math.sin(a))
			local y = col and col.Top or -math.huge
			t.check(y >= prevY - EPS, ("rumo %d: não desce subindo o morro (r = %g)"):format(k, r))
			prevY = y
		end
	end
	local V = T.Voxel
	local r1 = M.Tiers[1][1] + V
	for x = M.X - r1, M.X + r1, V do
		for z = M.Z - r1, M.Z + r1, V do
			local here = at(x, z)
			for _, d in { { V, 0 }, { 0, V }, { V, V }, { V, -V } } do
				local there = at(x + d[1], z + d[2])
				if here and there and here.Top and there.Top then
					t.check(math.abs(here.Top - there.Top) <= V + EPS, ("colunas vizinhas em %g, %g: no máximo um voxel"):format(x, z))
				end
			end
		end
	end
	-- o morro fica dentro dos muros, na zona 1 (o Bairro), e o chão em volta dele continua no nível
	local E = T.Edge
	local r0 = M.Tiers[1][1]
	local Map = Config.Map
	t.check(M.X - r0 >= Map.AvenueStartX + T.Voxel and M.X + r0 <= Map.AvenueStartX + Map.ZoneLength - T.Voxel, "na zona 1")
	t.check(math.abs(M.Z) + r0 <= E.Side - T.Voxel, "dentro dos muros")
	for k = 0, 23 do
		local a = 2 * math.pi * k / 24
		local col = at(M.X + (r0 + 2 * T.Voxel) * math.cos(a), M.Z + (r0 + 2 * T.Voxel) * math.sin(a))
		t.check(col and near(col.Top, T.Top), "chão no nível em volta do morro")
	end
end
