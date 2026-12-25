--[[
	Pedestres nas calçadas (Task 34, spec A.5): as contas puras do Shared/WalkPlan (a tela, StarterPlayerScripts/Pedestrians, só
	mostra) e as pistas do lugar gerado (as peças fantasmas Lane da pasta Workspace.Map.Walkways, do world.build_walkways):
	- "pista do pedestre só na calçada": toda pista das zonas 1 a 5 tem as duas pontas em cima de uma placa da calçada (o pé
	  inteiro nela), com 24,9 < |z| < 34,95, na mesma linha ao longo da avenida e dentro da caixa da zona dela; toda pista da praça (zona
	  0) fica dentro da praça, no chão dela, longe do chafariz, do balcão do Ferro-Velho e do Spawn. Nunca na pista dos carros,
	  dentro de loja ou na água;
	- Lanes: o segmento do meio da peça, ao longo do lado maior, no chão (o fundo da peça);
	- Step vai e volta entre A e B sem sair do segmento, e a pausa no fim respeita Config.Pedestrians.Pause;
	- Flee vira para longe do ponto, corre a FleeSpeed e volta ao normal depois de FleeTime;
	- Spawn com a mesma semente sai igual; Near inclui a zona, as vizinhas e a praça (0).
]]
local roblox = require("@lune/roblox")

local PLACE = "avenida/place/AvenidaDoAssalto.rbxlx"
local BODY = 1.0 -- o raio do corpo do pedestre (world.WALK["body"]: os ombros do R15 têm 2 studs)
local FOOT = 0.5 -- meia largura dos pés: o pé inteiro fica na calçada

local function near(a: number, b: number, e: number?): boolean
	return math.abs(a - b) <= (e or 1e-6)
end

-- distância no chão (x, z) do segmento a-b até a caixa de pé da peça (centro, eixos e meio-tamanho no chão); 0 se cruzar
local function segToBox(a: { number }, b: { number }, part: any): number
	local cf, size = part.CFrame, part.Size
	local c = cf.Position
	local right, look = cf.RightVector, cf.LookVector
	local ux, uz, vx, vz = right.X, right.Z, -look.X, -look.Z
	local hu, hv = size.X / 2, size.Z / 2
	local function loc(x: number, z: number): (number, number)
		local dx, dz = x - c.X, z - c.Z
		return dx * ux + dz * uz, dx * vx + dz * vz
	end
	local au, av = loc(a[1], a[3])
	local bu, bv = loc(b[1], b[3])
	-- cruza? (corte de Liang-Barsky na caixa)
	local t0, t1 = 0, 1
	local crosses = true
	for _, axis in { { au, bu - au, hu }, { av, bv - av, hv } } do
		local p0, dp, h = axis[1], axis[2], axis[3]
		if math.abs(dp) < 1e-12 then
			if math.abs(p0) > h then
				crosses = false
			end
		else
			local s0, s1 = (-h - p0) / dp, (h - p0) / dp
			if s0 > s1 then
				s0, s1 = s1, s0
			end
			t0, t1 = math.max(t0, s0), math.min(t1, s1)
			if t0 > t1 then
				crosses = false
			end
		end
	end
	if crosses then
		return 0
	end
	-- sem cruzar: a menor distância está numa ponta do segmento ou num canto da caixa
	local function pointBox(u: number, v: number): number
		return math.sqrt(math.max(math.abs(u) - hu, 0) ^ 2 + math.max(math.abs(v) - hv, 0) ^ 2)
	end
	local function pointSeg(u: number, v: number): number
		local du, dv = bu - au, bv - av
		local k = math.clamp(((u - au) * du + (v - av) * dv) / math.max(du * du + dv * dv, 1e-12), 0, 1)
		return math.sqrt((au + k * du - u) ^ 2 + (av + k * dv - v) ^ 2)
	end
	local best = math.min(pointBox(au, av), pointBox(bu, bv))
	for _, cu in { -hu, hu } do
		for _, cv in { -hv, hv } do
			best = math.min(best, pointSeg(cu, cv))
		end
	end
	return best
end

-- distância no chão do segmento a-b até o ponto (x, z)
local function segToPoint(a: { number }, b: { number }, x: number, z: number): number
	local dx, dz = b[1] - a[1], b[3] - a[3]
	local k = math.clamp(((x - a[1]) * dx + (z - a[3]) * dz) / math.max(dx * dx + dz * dz, 1e-12), 0, 1)
	return math.sqrt((a[1] + k * dx - x) ^ 2 + (a[3] + k * dz - z) ^ 2)
end

return function(t)
	local WalkPlan = t.require("ReplicatedStorage/Shared/WalkPlan")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local cfg = Config.Pedestrians

	-- o Config (valores da Task 34)
	t.eq(cfg.PerPlayer, 12, "12 pedestres por jogador")
	t.eq(cfg.LowGfx, 6, "6 com gráficos baixos")
	t.eq(cfg.Outfits, 12, "12 pessoas")
	t.check(cfg.Speed[1] == 4 and cfg.Speed[2] == 6.5, "velocidade de 4 a 6,5")
	t.check(cfg.Pause[1] == 2.4 and cfg.Pause[2] == 5, "pausa de 2,4 a 5 s (dá para ver a mania de cada um)")
	t.eq(cfg.FleeRadius, 60, "corre do alarme a até 60 studs")
	t.eq(cfg.FleeTime, 6, "corre por 6 s")
	t.eq(cfg.FleeSpeed, 14, "a 14 studs/s")
	local look = Config.PedestrianLook
	t.eq(#look.People, cfg.Outfits, "uma pessoa por corpo")
	t.eq(look.BodyWait, 15, "sem corpos em 15 s: sem pedestres")

	---------------------------------------------------------------- Lanes
	do
		local lanes = WalkPlan.Lanes({
			{ Pos = { 10, 0.8, 5 }, Size = { 20, 1, 2 }, Yaw = 0, Zone = 1 },
			{ Pos = { 10, 0.75, 5 }, Size = { 20, 1, 2 }, Yaw = math.pi / 2, Zone = 0 },
			{ Pos = { -3, 1.3, 2 }, Size = { 2, 2, 30 }, Yaw = 0, Zone = 4 },
		})
		t.eq(#lanes, 3, "uma pista por peça")
		local a, b = lanes[1].A, lanes[1].B
		t.check(near(a[1], 0) and near(a[2], 0.3) and near(a[3], 5), "A na ponta -X, no chão (o fundo da peça)")
		t.check(near(b[1], 20) and near(b[2], 0.3) and near(b[3], 5), "B na ponta +X")
		t.eq(lanes[1].Zone, 1, "a zona da peça")
		-- girada 90 graus: o X da peça olha -Z do mundo (CFrame.Angles(0, yaw, 0).RightVector = (cos, 0, -sen))
		a, b = lanes[2].A, lanes[2].B
		t.check(near(a[1], 10) and near(a[3], 15) and near(b[1], 10) and near(b[3], -5), "girada: ao longo de Z")
		t.check(near(a[2], 0.25), "girada: no chão")
		-- o lado maior é o Z da peça
		a, b = lanes[3].A, lanes[3].B
		t.check(near(a[1], -3) and near(a[3], -13) and near(b[1], -3) and near(b[3], 17), "ao longo do lado maior (Z)")
		t.check(near(a[2], 0.3), "lado maior Z: no chão")
	end

	---------------------------------------------------------------- Near
	do
		local lanes = {}
		for i, z in { 0, 1, 2, 3, 4, 5, 1, 3, 0 } do
			lanes[i] = { A = { 0, 0, 0 }, B = { 1, 0, 0 }, Zone = z }
		end
		local function zones(list: { number }): string
			local seen = {}
			for _, i in list do
				table.insert(seen, lanes[i].Zone)
			end
			table.sort(seen)
			return table.concat(seen, ",")
		end
		t.eq(zones(WalkPlan.Near(lanes, 2)), "0,0,1,1,2,3,3", "zona 2: ela, a 1, a 3 e a praça")
		t.eq(zones(WalkPlan.Near(lanes, 0)), "0,0,1,1", "praça: ela e a zona 1")
		t.eq(zones(WalkPlan.Near(lanes, 5)), "0,0,4,5", "zona 5: ela, a 4 e a praça")
		t.eq(zones(WalkPlan.Near(lanes, 1)), "0,0,1,1,2", "zona 1: ela, a 2 e a praça")
		local list = WalkPlan.Near(lanes, 3)
		for k = 2, #list do
			t.check(list[k] > list[k - 1], "Near em ordem, sem repetir")
		end
	end

	---------------------------------------------------------------- Spawn
	do
		local lanes = {
			{ A = { 0, 0.3, 19.5 }, B = { 200, 0.3, 19.5 }, Zone = 1 },
			{ A = { 0, 0.3, -19.5 }, B = { 120, 0.3, -19.5 }, Zone = 1 },
			{ A = { 300, 0.3, 19.5 }, B = { 400, 0.3, 19.5 }, Zone = 2 },
			{ A = { 900, 0.3, 19.5 }, B = { 999, 0.3, 19.5 }, Zone = 5 },
		}
		local idx = { 1, 2, 3 }
		local w1 = WalkPlan.Spawn(lanes, idx, 12, 42, cfg)
		local w2 = WalkPlan.Spawn(lanes, idx, 12, 42, cfg)
		local w3 = WalkPlan.Spawn(lanes, idx, 12, 43, cfg)
		t.eq(#w1, 12, "12 pedestres")
		local same, diff = true, false
		local outfits = {}
		for k, w in w1 do
			for _, key in { "Lane", "T", "Dir", "Speed", "Wait", "FleeLeft", "Outfit" } do
				if w[key] ~= w2[k][key] then
					same = false
				end
				if w[key] ~= w3[k][key] then
					diff = true
				end
			end
			t.check(w.Lane == 1 or w.Lane == 2 or w.Lane == 3, "só nas pistas pedidas")
			t.check(w.T >= 0 and w.T <= 1, "T no segmento")
			t.check(w.Dir == 1 or w.Dir == -1, "Dir +1 ou -1")
			t.check(w.Speed >= cfg.Speed[1] and w.Speed <= cfg.Speed[2], "velocidade no intervalo")
			t.eq(w.Wait, 0, "começa andando")
			t.eq(w.FleeLeft, 0, "começa sem correr")
			t.check(w.Outfit >= 1 and w.Outfit <= cfg.Outfits, "roupa de 1 a Outfits")
			outfits[w.Outfit] = true
		end
		t.check(same, "Spawn com a mesma semente sai igual")
		t.check(diff, "outra semente, outros pedestres")
		local n = 0
		for _ in outfits do
			n += 1
		end
		t.eq(n, cfg.Outfits, "12 pedestres usam as 8 roupas")
		t.eq(#WalkPlan.Spawn(lanes, {}, 12, 42, cfg), 0, "sem pista, sem pedestre")
		t.eq(#WalkPlan.Spawn(lanes, idx, 0, 42, cfg), 0, "nenhum pedido")
		t.check(WalkPlan.Seed(1) ~= WalkPlan.Seed(2), "cada zona tem a sua semente")
		t.eq(WalkPlan.Seed(3), WalkPlan.Seed(3), "a semente da zona é fixa")
	end

	---------------------------------------------------------------- Step
	local mid = function(a: number, b: number): number
		return (a + b) / 2
	end
	do
		local lane = { A = { 10, 0.3, 19.5 }, B = { 40, 0.3, 19.5 }, Zone = 1 }
		local w = { Lane = 1, T = 0.5, Dir = 1, Speed = 5, Wait = 0, FleeLeft = 0, Outfit = 1 }
		local dt = 1 / 30
		local minX, maxX, turns, lastDir = math.huge, -math.huge, 0, w.Dir
		local outside, badYaw = 0, 0
		local px = 25
		for _ = 1, 30 * 40 do
			local x, y, z, yaw = WalkPlan.Step(w, lane, dt, mid, cfg)
			minX, maxX = math.min(minX, x), math.max(maxX, x)
			if x < 10 - 1e-9 or x > 40 + 1e-9 or not near(z, 19.5) or not near(y, 0.3) or w.T < 0 or w.T > 1 then
				outside += 1
			end
			-- olhando para onde anda: CFrame.Angles(0, yaw, 0).LookVector = (-sen, 0, -cos)
			if x ~= px and math.sign(x - px) ~= math.sign(-math.sin(yaw)) then
				badYaw += 1
			end
			if w.Dir ~= lastDir then
				turns += 1
				lastDir = w.Dir
			end
			px = x
		end
		t.eq(outside, 0, "Step nunca sai do segmento")
		t.check(minX <= 10 + 1e-6 and maxX >= 40 - 1e-6, "Step vai e volta entre A e B")
		t.check(turns >= 4, "vira nas pontas (" .. turns .. " vezes em 40 s)")
		t.eq(badYaw, 0, "olha para onde anda")
		-- a velocidade é a do pedestre
		local w2 = { Lane = 1, T = 0.5, Dir = -1, Speed = 6, Wait = 0, FleeLeft = 0, Outfit = 1 }
		local x0 = WalkPlan.At(w2, lane)
		local x1 = WalkPlan.Step(w2, lane, 0.5, mid, cfg)
		t.check(near(x0 - x1, 3, 1e-6), "anda Speed * dt (6 * 0,5 = 3)")
		-- pista de comprimento zero não quebra
		local dot = { A = { 1, 0.3, 1 }, B = { 1, 0.3, 1 }, Zone = 0 }
		local x, y, z = WalkPlan.Step({ Lane = 1, T = 0, Dir = 1, Speed = 5, Wait = 0, FleeLeft = 0, Outfit = 1 }, dot, dt, mid, cfg)
		t.check(near(x, 1) and near(y, 0.3) and near(z, 1), "pista de um ponto só fica parada")
	end

	---------------------------------------------------------------- a pausa no fim respeita Pause
	do
		local lane = { A = { 0, 0.3, 0 }, B = { 10, 0.3, 0 }, Zone = 1 }
		local asked: { { number } } = {}
		local function rand(a: number, b: number): number
			table.insert(asked, { a, b })
			return b
		end
		local w = { Lane = 1, T = 0.9, Dir = 1, Speed = 5, Wait = 0, FleeLeft = 0, Outfit = 1 }
		local dt = 1 / 30
		local still, moved, stopAt = 0, false, nil
		local px = WalkPlan.At(w, lane)
		for i = 1, 30 * 6 do -- 0,2 s até B, 5 s parado e 0,8 s voltando (não chega em A)
			local x = WalkPlan.Step(w, lane, dt, rand, cfg)
			if stopAt == nil and w.Wait > 0 then
				stopAt = i
				t.eq(w.Dir, -1, "virou na ponta B")
				t.check(near(x, 10), "parou na ponta B")
				t.check(w.Wait >= cfg.Pause[1] and w.Wait <= cfg.Pause[2], "a pausa sorteada está em Pause")
			elseif stopAt and not moved then
				if near(x, px) then
					still += 1
				else
					moved = true
				end
			end
			px = x
		end
		t.eq(#asked, 1, "sorteia a pausa uma vez por ponta")
		t.check(asked[1] and asked[1][1] == cfg.Pause[1] and asked[1][2] == cfg.Pause[2], "sorteia entre Pause[1] e Pause[2]")
		t.check(moved, "volta a andar depois da pausa")
		t.check(math.abs(still * dt - cfg.Pause[2]) <= 2 * dt, ("parado o tempo da pausa (%.2f s)"):format(still * dt))
		-- sorteio do jeito do Roblox (Random:NextNumber) fica dentro de Pause
		local rng = 0
		local function spread(a: number, b: number): number
			rng = (rng * 7 + 3) % 11
			return a + (b - a) * rng / 10
		end
		local w2 = { Lane = 1, T = 0, Dir = 1, Speed = 6.5, Wait = 0, FleeLeft = 0, Outfit = 1 }
		local worst = 0
		for _ = 1, 30 * 60 do
			WalkPlan.Step(w2, lane, dt, spread, cfg)
			worst = math.max(worst, w2.Wait)
		end
		t.check(worst <= cfg.Pause[2] + 1e-9 and worst >= cfg.Pause[1], "a pausa nunca passa de Pause[2]")
	end

	---------------------------------------------------------------- Flee
	do
		local lane = { A = { 0, 0.3, 19.5 }, B = { 300, 0.3, 19.5 }, Zone = 1 }
		local w = { Lane = 1, T = 0.5, Dir = 1, Speed = 5, Wait = 2, FleeLeft = 0, Outfit = 1 }
		WalkPlan.Flee(w, lane, 160, 26, cfg) -- o alarme à frente (+X): vira para -X
		t.eq(w.Dir, -1, "Flee vira para longe do ponto")
		t.eq(w.FleeLeft, cfg.FleeTime, "corre por FleeTime")
		t.eq(w.Wait, 0, "parado, sai correndo")
		local dt = 1 / 30
		local x0 = WalkPlan.At(w, lane)
		local fastOk = true
		local px = x0
		local steps = math.floor(cfg.FleeTime / dt + 0.5)
		for _ = 1, steps do
			local x = WalkPlan.Step(w, lane, dt, mid, cfg)
			if not near(px - x, cfg.FleeSpeed * dt, 1e-6) then
				fastOk = false
			end
			px = x
		end
		t.check(fastOk, "corre a FleeSpeed enquanto foge")
		t.check(near(x0 - px, cfg.FleeSpeed * cfg.FleeTime, 1e-3), "foge FleeSpeed * FleeTime")
		t.check(w.FleeLeft <= 1e-9, "acabou o FleeTime")
		local x = WalkPlan.Step(w, lane, dt, mid, cfg)
		t.check(near(px - x, w.Speed * dt, 1e-6), "volta ao normal (Speed) depois de FleeTime")
		t.eq(w.Dir, -1, "segue para o mesmo lado")
		-- do outro lado: vira para +X
		local w2 = { Lane = 1, T = 0.5, Dir = -1, Speed = 5, Wait = 0, FleeLeft = 0, Outfit = 1 }
		WalkPlan.Flee(w2, lane, 100, -26, cfg)
		t.eq(w2.Dir, 1, "Flee do outro lado vira para +X")
		-- encurralado na ponta: fica lá até acabar o FleeTime (não volta para o alarme) e depois segue a vida
		local w3 = { Lane = 1, T = 0.02, Dir = 1, Speed = 5, Wait = 0, FleeLeft = 0, Outfit = 1 }
		WalkPlan.Flee(w3, lane, 50, 19.5, cfg)
		t.eq(w3.Dir, -1, "foge para a ponta A")
		local towards = 0
		local qx = WalkPlan.At(w3, lane)
		for _ = 1, math.floor(cfg.FleeTime / dt) do
			local nx = WalkPlan.Step(w3, lane, dt, mid, cfg)
			if nx > qx + 1e-9 then
				towards += 1
			end
			qx = nx
		end
		t.eq(towards, 0, "encurralado na ponta não volta para o alarme")
		t.check(near(qx, 0), "fica na ponta A")
		for _ = 1, 30 * 5 do
			WalkPlan.Step(w3, lane, dt, mid, cfg)
		end
		t.check(WalkPlan.At(w3, lane) > 1, "depois do FleeTime, vira e anda de novo")
	end

	---------------------------------------------------------------- "pista do pedestre só na calçada" (o lugar gerado)
	local game = roblox.deserializePlace(t.readFile(PLACE))
	local ws = game:GetService("Workspace")
	local map = ws:FindFirstChild("Map")
	local walkways = map and map:FindFirstChild("Walkways")
	t.check(walkways ~= nil and walkways:IsA("Folder"), "pasta Workspace.Map.Walkways no lugar gerado (python3 avenida/builder/build.py)")
	if not (map and walkways) then
		return
	end
	local parts = {}
	for _, p in walkways:GetChildren() do
		t.check(p:IsA("BasePart") and p.Name == "Lane", "só peças Lane na Walkways: " .. p.Name)
		if p:IsA("BasePart") then
			local cf = p.CFrame
			local lv = cf.LookVector
			t.check(near(cf.UpVector.Y, 1, 1e-6), "Lane deitada no chão (só giro em Y)")
			table.insert(parts, {
				Pos = { cf.Position.X, cf.Position.Y, cf.Position.Z },
				Size = { p.Size.X, p.Size.Y, p.Size.Z },
				Yaw = math.atan2(-lv.X, -lv.Z),
				Zone = p:GetAttribute("Zone"),
			})
		end
	end
	local lanes = WalkPlan.Lanes(parts)

	-- as placas da calçada (AvenueDecor.Sidewalk) e as caixas das zonas (Workspace.Zones)
	local slabs = {}
	for _, s in map:FindFirstChild("AvenueDecor"):GetChildren() do
		if s.Name == "Sidewalk" and s:IsA("BasePart") then
			local c, size = s.CFrame.Position, s.Size
			table.insert(slabs, { x0 = c.X - size.X / 2, x1 = c.X + size.X / 2, z0 = c.Z - size.Z / 2, z1 = c.Z + size.Z / 2, top = c.Y + size.Y / 2 })
		end
	end
	t.check(#slabs >= 2 * 2 * Config.Map.ActiveZones, "as placas da calçada: em cada zona, duas de cada lado (a travessa corta a calçada)")
	local zoneX = {}
	for _, box in ws:FindFirstChild("Zones"):GetChildren() do
		local n = box:GetAttribute("Zone")
		if type(n) == "number" then
			local c, size = box.CFrame.Position, box.Size
			zoneX[n] = { c.X - size.X / 2, c.X + size.X / 2 }
		end
	end
	local function onSidewalk(p: { number }): boolean
		for _, s in slabs do
			if p[1] >= s.x0 - 1e-6 and p[1] <= s.x1 + 1e-6 and p[3] - FOOT >= s.z0 - 1e-6 and p[3] + FOOT <= s.z1 + 1e-6 and near(p[2], s.top, 0.06) then
				return true
			end
		end
		return false
	end

	-- a praça: o raio da zona segura, o chafariz, o balcão do Ferro-Velho e o Spawn
	local plazaR = map:FindFirstChild("Plaza").Size.Y / 2
	local basin = map:FindFirstChild("PlazaDecor"):FindFirstChild("PlazaFountain"):FindFirstChild("FountainBasin")
	local basinR = math.max(basin.Size.Y, basin.Size.Z) / 2
	local counter = map:FindFirstChild("JunkShop"):FindFirstChild("Counter")
	local spawn = map:FindFirstChild("Spawn")
	t.check(plazaR == Config.Map.PlazaRadius and basinR > 10 and counter and spawn, "achou a praça, o chafariz, o balcão e o Spawn")

	local count: { [number]: number } = {}
	for i, lane in lanes do
		local z = lane.Zone
		local a, b = lane.A, lane.B
		local where = ("pista %d (zona %s, %.1f,%.1f -> %.1f,%.1f)"):format(i, tostring(z), a[1], a[3], b[1], b[3])
		t.check(type(z) == "number" and z >= 0 and z <= Config.Map.ActiveZones and z == math.floor(z), where .. ": atributo Zone de 0 a 5")
		count[z] = (count[z] or 0) + 1
		local len = math.sqrt((b[1] - a[1]) ^ 2 + (b[3] - a[3]) ^ 2)
		t.check(len >= 8, where .. ": pista de pelo menos 8 studs")
		if z >= 1 then
			for _, p in { a, b } do
				t.check(math.abs(p[3]) > 24.9 and math.abs(p[3]) < 34.95, where .. ": 24,9 < |z| < 34,95")
				t.check(onSidewalk(p), where .. ": a ponta em cima de uma placa da calçada (o pé inteiro nela)")
				local zx = zoneX[z]
				t.check(zx and p[1] >= zx[1] - 0.01 and p[1] <= zx[2] + 0.01, where .. ": dentro da caixa da zona")
			end
			-- as duas pontas na mesma linha ao longo da avenida: o segmento inteiro fica na faixa da calçada
			t.check(near(a[3], b[3], 1e-3) and near(a[2], b[2], 1e-6), where .. ": ao longo da avenida, no mesmo |z|")
		else
			for _, p in { a, b } do
				t.check(math.sqrt(p[1] ^ 2 + p[3] ^ 2) <= plazaR - BODY, where .. ": dentro da praça")
				t.check(p[2] >= 0.1 and p[2] <= 0.31, where .. ": no chão da praça")
			end
			t.check(segToPoint(a, b, 0, 0) >= basinR + BODY, where .. ": fora do chafariz")
			t.check(segToBox(a, b, counter) >= BODY, where .. ": fora do balcão do Ferro-Velho")
			t.check(segToBox(a, b, spawn) >= BODY, where .. ": fora do Spawn")
		end
	end
	for zone = 0, Config.Map.ActiveZones do
		t.check((count[zone] or 0) >= 2, ("pelo menos 2 pistas na zona %d (veio %d)"):format(zone, count[zone] or 0))
	end
	for zone in count do
		t.check(zone <= Config.Map.ActiveZones, "nenhuma pista depois da barreira (zona " .. zone .. ")")
	end
end
