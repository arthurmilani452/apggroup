--[[
	Bichinhos (Task 35, spec A.9 item 3): as contas puras do Shared/CritterRules (a tela, StarterPlayerScripts/Critters, só
	mostra) e os lugares do mapa gerado (as peças fantasmas da pasta Workspace.Map.Critters, do world.build_critters):
	- "o pombo voa e volta": o bando bica o chão dentro do lugar dele; um jogador a até Config.Critters.Pigeons.FleeRadius (8)
	  studs de um pombo faz o bando voar para longe (a 8,2 não, nem 9 studs acima); lá longe fica enquanto alguém está perto do
	  lugar e, depois de ReturnAfter s sem ninguém, volta e pousa onde estava; quem chega no pouso espanta de novo;
	- "o caranguejo fica na areia": anda de lado (no eixo X dele) e nunca sai do trecho de areia; cada trecho do mapa é areia de
	  terreno de verdade (o TerrainPlan: Sand, sem água), na Praia, sem nada em cima (calçada, toalha, quiosque, coqueiro...);
	- os bandos de pombos ficam na praça, no chão dela, sem nada em volta e longe das pistas dos pedestres;
	- 1 em cada 4 pedestres anda com um cachorro ou um gato, sempre o mesmo pelo número dele; o bicho anda AO LADO do dono (de
	  lado pelo menos a meia largura do dono, a do bicho e uma folga; no máximo 0,8 na frente), no lado da pista com mais espaço
	  (PetSide do gerador), o mesmo lado a pista inteira; nos trechos bloqueados (PetBlocks) anda atrás do dono, na linha da pista;
	  nunca na pista dos carros, no meio-fio ou dentro de uma loja, e não atravessa nada do mapa (fora os postes).
]]
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local PLACE = "avenida/place/AvenidaDoAssalto.rbxlx"
local BODY = 1.0 -- o raio do corpo do pedestre (world.WALK["body"])
local HEAD = 4.0 -- até esta altura acima do chão o que estiver em cima do lugar atrapalha o bicho (world.CRITTERS["head"])
local MODELS = "avenida/art/blender/out/models.json"
local GAP = 0.1 -- a folga entre o bicho e o dono, de lado
local WALK0, WALK1 = 24.9, 34.95 -- a calçada: |z| do meio-fio até a frente das lojas (travessas.WALK0 e WALK1)
local PET_HEIGHT = 2.2 -- até esta altura acima do chão o que estiver no caminho bate no bicho (world.CRITTERS["pet"]["height"])
local FLAT = 0.06 -- o que fica até isso acima do chão o bicho pisa por cima (world.CRITTERS["flat"])

local function near(a: number, b: number, e: number?): boolean
	return math.abs(a - b) <= (e or 1e-6)
end

local function hdist(ax: number, az: number, bx: number, bz: number): number
	return math.sqrt((ax - bx) ^ 2 + (az - bz) ^ 2)
end

-- distância no chão do ponto (x, z) até o retângulo do lugar (0 dentro)
local function pointArea(area: any, x: number, z: number): number
	local dx, dz = x - area.X, z - area.Z
	local c, s = math.cos(area.Yaw), math.sin(area.Yaw)
	local u, v = dx * c - dz * s, dx * s + dz * c
	return math.sqrt(math.max(math.abs(u) - area.HalfX, 0) ^ 2 + math.max(math.abs(v) - area.HalfZ, 0) ^ 2)
end

return function(t)
	local CR = t.require("ReplicatedStorage/Shared/CritterRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Rng = t.require("ReplicatedStorage/Shared/Rng")
	local C = Config.Critters
	local P, K, Pet = C.Pigeons, C.Crabs, C.Pets

	-- o Config (valores da tarefa)
	t.eq(P.FleeRadius, 8, "o pombo voa quando um jogador chega a 8 studs")
	t.eq(Pet.Every, 4, "1 em cada 4 pedestres anda com um bicho")
	t.check(Pet.Kinds[1] == "Cachorro" and Pet.Kinds[2] == "Gato" and #Pet.Kinds == 2, "cachorros e gatos")
	t.check(P.ReturnRadius > P.FleeRadius, "só pousa com o jogador longe (mais longe que o que espanta)")
	t.check(C.LowGfx == 2, "gráficos baixos: metade dos pombos e dos caranguejos")

	---------------------------------------------------------------- Areas e Inside
	do
		local areas = CR.Areas({
			{ Pos = { 10, 0.5, 20 }, Size = { 8, 1, 4 }, Yaw = 0 },
			{ Pos = { 0, 1, 0 }, Size = { 8, 2, 4 }, Yaw = math.pi / 2 },
		})
		t.eq(#areas, 2, "um lugar por peça")
		local a = areas[1]
		t.check(near(a.X, 10) and near(a.Y, 0) and near(a.Z, 20) and near(a.HalfX, 4) and near(a.HalfZ, 2), "o retângulo no chão (o fundo da peça)")
		t.check(CR.Inside(a, 13.9, 21.9, 0), "dentro")
		t.check(not CR.Inside(a, 14.1, 20, 0), "fora em X")
		t.check(not CR.Inside(a, 10, 22.1, 0), "fora em Z")
		t.check(not CR.Inside(a, 13.5, 20, 1), "com folga: a 0,5 da borda fica fora")
		-- girada 90 graus: o X da peça olha -Z do mundo e o Z dela olha +X
		local b = areas[2]
		t.check(near(b.Y, 0), "girada: no chão")
		t.check(CR.Inside(b, 1.9, -3.9, 0), "girada: dentro")
		t.check(not CR.Inside(b, 3.9, 0, 0), "girada: fora (o lado curto fica em X do mundo)")
	end

	---------------------------------------------------------------- pombos: bicam, voam e voltam
	do
		local area = CR.Areas({ { Pos = { 0, 0.75, 0 }, Size = { 8, 1, 8 }, Yaw = 0 } })[1] -- chão em 0,25
		local f = CR.Flock(area, P.PerFlock, 1, P)
		t.eq(#f.Birds, P.PerFlock, "um bando de PerFlock pombos")
		t.eq(f.Mode, "chao", "o bando começa no chão")
		local now = 0
		local last: { [number]: { number } } = {}
		local fastest = 0
		local function birds(): { { number } }
			local out = {}
			for i = 1, #f.Birds do
				local x, y, z, yaw, pitch, wing = CR.Pigeon(f, i, now, P)
				out[i] = { x, y, z, yaw, pitch, wing }
			end
			return out
		end
		local function step(threats: { { number } }, dt: number)
			now += dt
			CR.FlockStep(f, threats, now, dt, P)
			local list = birds()
			for i, b in list do
				local prev = last[i]
				if prev then
					fastest = math.max(fastest, math.sqrt((b[1] - prev[1]) ^ 2 + (b[2] - prev[2]) ^ 2 + (b[3] - prev[3]) ^ 2) / dt)
				end
				last[i] = b
			end
			return list
		end

		-- 60 s sem ninguém: bicam o chão dentro do lugar, de asa fechada
		local inside, ground, folded, pecked = true, true, true, false
		for _ = 1, 600 do
			for _, b in step({}, 0.1) do
				inside = inside and CR.Inside(area, b[1], b[3], P.Body - 1e-6)
				ground = ground and near(b[2], 0.25)
				folded = folded and b[6] == 0
				pecked = pecked or b[5] < -0.5 * math.rad(P.Peck.Angle)
			end
		end
		t.check(inside, "no chão, cada pombo fica dentro do lugar do bando (com o corpo)")
		t.check(ground and folded, "no chão: no chão do lugar e de asa fechada")
		t.check(pecked, "bicam o chão (abaixam a cabeça)")
		t.eq(f.Mode, "chao", "ninguém perto: o bando fica")

		-- um jogador a 8,2 studs do pombo mais perto (o do lado +X): fica; 9 studs bem em cima de um pombo: fica
		local list = birds()
		local edge = list[1]
		for _, b in list do
			if b[1] > edge[1] then
				edge = b
			end
		end
		local outside = { edge[1] + 8.2, 0.25 + 3, edge[3] }
		step({ outside }, 1 / 30)
		local closest = math.huge
		for _, b in birds() do
			closest = math.min(closest, hdist(b[1], b[3], outside[1], outside[3]))
		end
		t.check(closest > P.FleeRadius, ("o jogador ficou a mais de 8 studs de todos (%.2f)"):format(closest))
		t.eq(f.Mode, "chao", "a 8,2 studs o bando fica")
		list = birds()
		step({ { list[2][1], list[2][2] + 9.5, list[2][3] } }, 1 / 30)
		t.eq(f.Mode, "chao", "9,5 studs bem em cima: o bando fica")

		-- chega a 7,9 studs: o bando voa, para longe do jogador e para o alto, batendo as asas
		list = birds()
		edge = list[1]
		for _, b in list do
			if b[1] > edge[1] then
				edge = b
			end
		end
		local player = { edge[1] + 7.9, 0.25 + 3, edge[3] }
		step({ player }, 1 / 30)
		t.check(f.Mode ~= "chao", "a 7,9 studs o bando voa")
		local flapUp, flapDown = false, false
		for _ = 1, math.ceil((P.TakeOff + 0.5) * 30) do
			for _, b in step({ player }, 1 / 30) do
				flapUp = flapUp or b[6] > 0.2
				flapDown = flapDown or b[6] < -0.2
			end
		end
		t.eq(f.Mode, "longe", "depois do TakeOff o bando está lá longe")
		local far, high = math.huge, math.huge
		for _, b in birds() do
			far = math.min(far, hdist(b[1], b[3], player[1], player[3]))
			high = math.min(high, b[2] - 0.25)
		end
		t.check(far >= P.Distance * 0.75, ("voaram para longe do jogador (o mais perto a %.1f)"):format(far))
		t.check(high >= P.Height * 0.75, ("e para o alto (o mais baixo a %.1f)"):format(high))
		t.check(flapUp and flapDown, "batem as asas no voo")

		-- o jogador fica lá: o bando não volta (nem começa a pousar), nem depois de muito tempo
		local stayed = true
		for _ = 1, math.ceil(P.ReturnAfter * 3 * 10) do
			step({ { 2, 3.25, 2 } }, 0.1)
			stayed = stayed and f.Mode == "longe" and f.U == 1
		end
		t.check(stayed, "com o jogador no lugar, o bando fica lá longe")

		-- o jogador vai embora: volta e pousa onde estava, dentro do lugar e no chão
		local gone = { 300, 3.25, 300 }
		for _ = 1, math.ceil((P.Landing + 1) * 30) do
			step({ gone }, 1 / 30)
		end
		t.eq(f.Mode, "chao", "sem ninguém perto, o bando volta e pousa")
		t.eq(f.U, 0, "pousado")
		inside, ground, folded = true, true, true
		for _, b in birds() do
			inside = inside and CR.Inside(area, b[1], b[3], P.Body - 1e-6)
			ground = ground and near(b[2], 0.25)
			folded = folded and b[6] == 0
		end
		t.check(inside and ground and folded, "pousa no lugar do bando, no chão e de asa fechada")

		-- alguém chega no meio do pouso: sobem de novo
		step({ player }, 1 / 30)
		for _ = 1, math.ceil((P.TakeOff + 0.5) * 30) do
			step({ player }, 1 / 30)
		end
		for _ = 1, math.ceil(P.ReturnAfter * 10) do
			step({ gone }, 0.1)
		end
		local guard = 0
		while f.Mode ~= "volta" or f.U > 0.6 do
			step({ gone }, 1 / 30)
			guard += 1
			if guard > 2000 then
				break
			end
		end
		t.check(f.Mode == "volta" and f.U <= 0.6, "pousando (a meio caminho)")
		local before = f.U
		step({ { 1, 3.25, -1 } }, 1 / 30)
		step({ { 1, 3.25, -1 } }, 1 / 30)
		t.check(f.Mode == "foge" and f.U > before, "alguém chega no pouso: o bando sobe de novo")
		t.check(fastest <= 80, ("o voo é contínuo, sem pulos (o mais rápido a %.1f studs/s)"):format(fastest))

		-- outro bando, outro lugar: começa diferente (as voltas no chão não são iguais em todo bando)
		local g = CR.Flock(area, P.PerFlock, 2, P)
		local x1 = CR.Pigeon(f, 1, 0, P)
		local x2 = CR.Pigeon(g, 1, 0, P)
		t.check(not near(x1, x2, 1e-3) or not near(f.Birds[1].Phase, g.Birds[1].Phase), "cada bando é diferente")
	end

	---------------------------------------------------------------- caranguejos: de lado, dentro da areia
	local function crabRun(area: any, seed: number, seconds: number)
		local crabs = CR.Crabs(area, K.PerArea, seed, K)
		local rng = Rng.new(seed + 1)
		local function rand(a: number, b: number): number
			return rng:NextNumber(a, b)
		end
		local res = { inside = true, ground = true, sideways = true, travel = 0, yaws = {}, edge = false, count = #crabs }
		local prev = {}
		local time = 0
		while time < seconds do
			local dt = rng:NextNumber(1 / 60, 0.25)
			time += dt
			for i, c in crabs do
				local x, y, z, yaw, moving = CR.CrabStep(c, area, dt, rand, K)
				res.inside = res.inside and CR.Inside(area, x, z, K.Radius - 1e-6)
				res.ground = res.ground and near(y, area.Y)
				res.yaws[math.floor(yaw * 100 + 0.5)] = true
				res.edge = res.edge or not CR.Inside(area, x, z, K.Radius + 0.3)
				local p = prev[i]
				if p and moving and p.yaw == yaw then
					local dx, dz = x - p.x, z - p.z
					local d = math.sqrt(dx * dx + dz * dz)
					res.travel += d
					-- a frente do caranguejo (o LookVector de CFrame.Angles(0, yaw, 0)) é (-sen, 0, -cos): anda de lado
					local ahead = math.abs(dx * -math.sin(yaw) + dz * -math.cos(yaw))
					res.sideways = res.sideways and ahead <= 1e-6 + 1e-6 * d
				end
				prev[i] = { x = x, z = z, yaw = yaw }
			end
		end
		return res
	end
	do
		local area = CR.Areas({ { Pos = { 100, 0.5, 50 }, Size = { 16, 1, 8 }, Yaw = 0.3 } })[1]
		local res = crabRun(area, 7, 300)
		t.eq(res.count, K.PerArea, "PerArea caranguejos no trecho")
		t.check(res.inside, "o caranguejo nunca sai do trecho de areia (com o corpo)")
		t.check(res.ground, "no chão do trecho")
		t.check(res.sideways, "anda de lado (no eixo X dele)")
		t.check(res.travel > 60, ("anda de verdade (%.1f studs em 300 s)"):format(res.travel))
		local turns = 0
		for _ in res.yaws do
			turns += 1
		end
		t.check(turns >= 6, "vira de vez em quando")
		t.check(res.edge, "chega na beira do trecho (e não passa)")
		-- mesma semente, mesmos caranguejos
		local a1, a2 = CR.Crabs(area, 3, 11, K), CR.Crabs(area, 3, 11, K)
		t.check(a1[2].U == a2[2].U and a1[2].V == a2[2].V and a1[2].Yaw == a2[2].Yaw, "o mesmo sorteio para a mesma semente")
		-- trecho menor que o caranguejo: fica no meio, sem sair
		local tiny = CR.Areas({ { Pos = { 0, 0.5, 0 }, Size = { 1, 1, 1 }, Yaw = 0 } })[1]
		local small = crabRun(tiny, 3, 20)
		local ok = true
		for _, c in CR.Crabs(tiny, 2, 3, K) do
			local x, _, z = CR.CrabStep(c, tiny, 0.2, function(a: number)
				return a
			end, K)
			ok = ok and CR.Inside(tiny, x, z, 0)
		end
		t.check(ok and small.ground, "trecho pequeno: o caranguejo fica no meio")
	end

	-- o dono anda a pista inteira no sentido dir, em passos de `step` studs: onde fica o bicho a cada passo (no frame da pista:
	-- along desde A, lat + à direita de A para B), o maior pulo do bicho entre dois passos, a menor folga entre o pé do bicho (a
	-- caixa hl x hw, olhando para onde o dono anda) e o corpo do dono (um círculo de raio BODY) e quantos pontos em cada jeito
	local function walkLane(lane: any, dir: number, step: number, hl: number, hw: number): any
		local a, b = lane.A, lane.B
		local len = math.sqrt((b[1] - a[1]) ^ 2 + (b[3] - a[3]) ^ 2)
		local ux, uz = (b[1] - a[1]) / len, (b[3] - a[3]) / len
		local res = { jump = 0, clear = math.huge, modes = { beside = 0, wait = 0, step = 0, heel = 0 }, points = {}, len = len }
		local prev = nil
		local n = math.ceil(len / step - 1e-9)
		for k = 0, n do
			local here = if dir == 1 then math.min(k * step, len) else math.max(len - k * step, 0)
			local w = { Lane = 1, T = here / len, Dir = dir, Speed = 5, Wait = 0, FleeLeft = 0, Outfit = 1 }
			local x, y, z, yaw, mode = CR.PetSpot(w, lane, Pet)
			local along = (x - a[1]) * ux + (z - a[3]) * uz
			local lat = -(x - a[1]) * uz + (z - a[3]) * ux
			res.modes[mode] = (res.modes[mode] or 0) + 1
			if prev then
				res.jump = math.max(res.jump, math.sqrt((x - prev[1]) ^ 2 + (z - prev[2]) ^ 2))
			end
			prev = { x, z }
			local gap = math.sqrt(math.max(math.abs(along - here) - hl, 0) ^ 2 + math.max(math.abs(lat) - hw, 0) ^ 2)
			res.clear = math.min(res.clear, gap)
			table.insert(res.points, { here = here, along = along, lat = lat, x = x, y = y, z = z, yaw = yaw, mode = mode })
		end
		return res
	end

	---------------------------------------------------------------- cachorros e gatos dos pedestres
	do
		local kinds = {}
		local count = { Cachorro = 0, Gato = 0 }
		for id = 1, 400 do
			local k = CR.PetFor(id, Pet)
			kinds[id] = k
			if k then
				count[k] += 1
			end
			t.check(CR.PetFor(id, Pet) == k, "sempre o mesmo bicho para o mesmo pedestre")
		end
		t.check(kinds[4] == "Cachorro" and kinds[8] == "Gato" and kinds[12] == "Cachorro", "o 4º com cachorro, o 8º com gato, o 12º com cachorro")
		t.check(count.Cachorro == 50 and count.Gato == 50, "1 em cada 4 pedestres, metade cachorro e metade gato")
		local twelve = 0
		for id = 1, 12 do
			twelve += if kinds[id] then 1 else 0
		end
		t.eq(twelve, 3, "3 bichos entre os 12 pedestres")

		-- ao lado: a meia largura do dono (o corpo do pedestre), a do bicho (a maior, do models.json) e a folga; no máximo 0,8 na frente
		local rows = {}
		for _, row in serde.decode("json", t.readFile(MODELS)) do
			rows[row.name] = row
		end
		local half, long = 0, 0
		for _, kind in Pet.Kinds do
			half = math.max(half, -rows[kind].min[1], rows[kind].max[1])
			long = math.max(long, -rows[kind].min[3], rows[kind].max[3])
		end
		t.check(Pet.Side >= BODY + half + GAP - 1e-9, ("de lado: %.2f >= dono %.2f + bicho %.2f + folga %.2f"):format(Pet.Side, BODY, half, GAP))
		t.check(Pet.Ahead >= 0 and Pet.Ahead <= 0.8, "no máximo 0,8 na frente do dono (a guia)")
		t.check(Pet.Heel >= BODY + long + GAP - 1e-9, "atrás do dono, o focinho não encosta nele")

		local lane = { A = { 0, 0.3, 0 }, B = { 20, 0.3, 0 }, Zone = 1, PetSide = 1, PetBlocks = "" }
		local w = { Lane = 1, T = 0.5, Dir = 1, Speed = 5, Wait = 0, FleeLeft = 0, Outfit = 1 }
		local x, y, z, yaw, mode = CR.PetSpot(w, lane, Pet)
		t.check(mode == "beside" and near(x, 10 + Pet.Ahead) and near(y, 0.3) and near(z, Pet.Side), "ao lado do dono (à direita de A para B), um pouco na frente")
		t.check(near(yaw, -math.pi / 2), "olhando para onde o dono anda (+X)")
		w.Dir = -1
		x, _, z, yaw, mode = CR.PetSpot(w, lane, Pet)
		t.check(mode == "beside" and near(x, 10 - Pet.Ahead) and near(z, Pet.Side) and near(yaw, math.pi / 2),
			"o dono vira: o bicho fica no mesmo lado da pista (agora à esquerda dele), um pouco na frente")
		lane.PetSide = -1
		x, _, z = CR.PetSpot(w, lane, Pet)
		t.check(near(z, -Pet.Side), "PetSide -1: do outro lado da pista")
		lane.PetSide = nil
		x, _, z = CR.PetSpot(w, lane, Pet)
		t.check(near(z, Pet.Side), "sem PetSide: à direita de A para B")
		w.T, w.Dir = 1, 1
		x, _, z, _, mode = CR.PetSpot(w, lane, Pet)
		t.check(mode == "wait" and near(x, 20) and near(z, Pet.Side), "na ponta da pista o bicho espera ao lado (não passa da ponta)")

		-- o exemplo da revisão: o dono sai da ponta (Dir -1) com 10 studs bloqueados ali; e no começo da pista (Dir +1)
		local lane40 = { A = { 0, 0.3, 0 }, B = { 40, 0.3, 0 }, Zone = 1, PetSide = 1, PetBlocks = "29.95:40.05" }
		local w1 = { Lane = 1, T = (40 - 4.1) / 40, Dir = -1, Speed = 5, Wait = 0, FleeLeft = 0, Outfit = 1 }
		local w2 = { Lane = 1, T = (40 - 4.2) / 40, Dir = -1, Speed = 5, Wait = 0, FleeLeft = 0, Outfit = 1 }
		local x1, _, z1, _, m1 = CR.PetSpot(w1, lane40, Pet)
		local x2, _, z2, _, m2 = CR.PetSpot(w2, lane40, Pet)
		t.check(m1 == "wait" and m2 == "wait" and near(x1, 29.95) and near(x2, 29.95) and near(z1, Pet.Side) and near(z2, Pet.Side),
			("ponta bloqueada: o bicho espera ao lado, na beira do trecho livre (%.2f, %.2f -> %.2f, %.2f)"):format(x1, z1, x2, z2))
		local lane40b = { A = { 0, 0.3, 0 }, B = { 40, 0.3, 0 }, Zone = 1, PetSide = 1, PetBlocks = "-0.05:4.7" }
		for _, lane_ in { lane40, lane40b } do
			for _, dir in { 1, -1 } do
				local res = walkLane(lane_, dir, 0.1, long, half)
				t.check(res.jump <= 0.3, ("pista %s, Dir %d: o bicho não pula (o maior passo %.2f)"):format(lane_.PetBlocks, dir, res.jump))
				t.check(res.clear >= BODY - 1e-9, ("pista %s, Dir %d: nunca encosta no dono (folga %.2f)"):format(lane_.PetBlocks, dir, res.clear))
				t.check(res.modes.heel == 0 and res.modes.step == 0, "ponta bloqueada: espera ao lado, sem ir para trás do dono")
				for _, q in res.points do
					if q.lat > 1e-6 and (q.along < 4.7 - 1e-6 and lane_ == lane40b or q.along > 29.95 + 1e-6 and lane_ == lane40) then
						t.check(false, ("o bicho ao lado num trecho bloqueado (%.2f)"):format(q.along))
						break
					end
				end
			end
		end

		-- um trecho bloqueado no meio da pista: o bicho para no lado dele e deixa o dono passar, entra atrás do dono, vai atrás
		-- dele pelo trecho e sai de novo para o lado depois; sem pular e sem encostar no dono
		local lane60 = { A = { 0, 0.3, 0 }, B = { 60, 0.3, 0 }, Zone = 1, PetSide = 1, PetBlocks = "28:32" }
		local R = 2 * (Pet.Ahead + Pet.Heel)
		for _, dir in { 1, -1 } do
			local res = walkLane(lane60, dir, 0.1, long, half)
			t.check(res.jump <= 0.3, ("meio da pista, Dir %d: o bicho não pula (o maior passo %.2f)"):format(dir, res.jump))
			t.check(res.clear >= BODY - 1e-9, ("meio da pista, Dir %d: nunca encosta no dono (folga %.2f)"):format(dir, res.clear))
			t.check(res.modes.beside > 0 and res.modes.step > 0 and res.modes.heel > 0, ("Dir %d: ao lado, a troca e atrás do dono"):format(dir))
			local wrong = ""
			for _, q in res.points do
				if q.lat > 1e-6 and q.along > 28 - 1e-6 and q.along < 32 + 1e-6 then
					wrong = ("fora da linha no trecho bloqueado em %.2f (%.2f de lado)"):format(q.along, q.lat)
				end
				if q.mode == "heel" and not (near(q.lat, 0, 1e-6) and near(q.along, q.here - dir * Pet.Heel, 1e-6)) then
					wrong = ("atrás do dono fora do lugar em %.2f"):format(q.here)
				end
				if q.mode == "beside" and not (near(q.lat, Pet.Side, 1e-6) and near(q.along, q.here + dir * Pet.Ahead, 1e-6)) then
					wrong = ("ao lado fora do lugar em %.2f"):format(q.here)
				end
				-- o dono a mais de R (a troca) do trecho: ao lado
				local far = if dir == 1 then q.here < 28 - Pet.Ahead - R - 1e-6 or q.here > 32 + Pet.Heel + R + 1e-6
					else q.here > 32 + Pet.Ahead + R + 1e-6 or q.here < 28 - Pet.Heel - R - 1e-6
				local nearEnd = q.here > 60 - Pet.Ahead - 1e-6 or q.here < Pet.Ahead + 1e-6 -- na ponta, espera ao lado
				if far and q.mode ~= "beside" and not (nearEnd and q.mode == "wait") then
					wrong = ("longe do trecho e não está ao lado em %.2f (%s)"):format(q.here, q.mode)
				end
			end
			t.check(wrong == "", ("meio da pista, Dir %d: %s"):format(dir, wrong))
		end
		-- dois trechos perto um do outro: vai atrás do dono pelos dois, sem sair entre eles
		local lane80 = { A = { 0, 0.3, 0 }, B = { 80, 0.3, 0 }, Zone = 1, PetSide = 1, PetBlocks = "30:32;38:40" }
		for _, dir in { 1, -1 } do
			local res = walkLane(lane80, dir, 0.1, long, half)
			local out = 0
			for _, q in res.points do
				if q.here >= 30 and q.here <= 40 and q.mode ~= "heel" then
					out += 1
				end
			end
			t.check(out == 0 and res.jump <= 0.3 and res.clear >= BODY - 1e-9, ("dois trechos perto, Dir %d: atrás do dono pelos dois"):format(dir))
		end
		-- um trecho perto da ponta (sem lugar para a troca): vira ponta bloqueada, o bicho espera ao lado
		local lane60b = { A = { 0, 0.3, 0 }, B = { 60, 0.3, 0 }, Zone = 1, PetSide = 1, PetBlocks = "5:7" }
		for _, dir in { 1, -1 } do
			local res = walkLane(lane60b, dir, 0.1, long, half)
			local blocked = false
			for _, q in res.points do
				blocked = blocked or (q.along < 7 - 1e-6 and q.lat > 1e-6)
			end
			t.check(res.modes.heel == 0 and not blocked and res.jump <= 0.3 and res.clear >= BODY - 1e-9,
				("trecho perto da ponta, Dir %d: espera ao lado na beira do trecho livre"):format(dir))
		end
	end

	---------------------------------------------------------------- o mapa gerado
	local game = roblox.deserializePlace(t.readFile(PLACE))
	local ws = game:GetService("Workspace")
	local map = ws:FindFirstChild("Map")
	local folder = map and map:FindFirstChild("Critters")
	t.check(folder ~= nil and folder:IsA("Folder"), "pasta Workspace.Map.Critters no lugar gerado (python3 avenida/builder/build.py)")
	if not (map and folder) then
		return
	end
	local flockParts, sandParts = {}, {}
	for _, p in folder:GetChildren() do
		t.check(p:IsA("BasePart") and (p.Name == "Pombos" or p.Name == "Areia"), "só peças Pombos e Areia na Critters: " .. p.Name)
		if p:IsA("BasePart") then
			t.check(p.Transparency == 1 and not p.CanCollide and not p.CanTouch and not p.CanQuery and p.Anchored, p.Name .. ": peça fantasma")
			t.check(near(p.CFrame.UpVector.Y, 1, 1e-6), p.Name .. ": deitada no chão (só giro em Y)")
			local cf, lv = p.CFrame, p.CFrame.LookVector
			local spec = { Pos = { cf.Position.X, cf.Position.Y, cf.Position.Z }, Size = { p.Size.X, p.Size.Y, p.Size.Z }, Yaw = math.atan2(-lv.X, -lv.Z) }
			table.insert(if p.Name == "Pombos" then flockParts else sandParts, spec)
		end
	end
	local flocks, sands = CR.Areas(flockParts), CR.Areas(sandParts)
	t.check(#flocks >= 4, ("pelo menos 3 bandos de pombos na praça e um no Centro Financeiro (%d)"):format(#flocks))
	t.check(#sands >= 2, ("pelo menos 2 trechos de areia com caranguejos (%d)"):format(#sands))

	-- a caixa alinhada (x, z) e a altura de cada peça que aparece ou colide (e do Spawn): o que atrapalha um bicho
	local boxes = {}
	for _, p in ws:GetDescendants() do
		if p:IsA("BasePart") and not p:IsA("Terrain") and (p.CanCollide or p.Transparency < 1 or p:IsA("SpawnLocation")) then
			local cf, s = p.CFrame, p.Size
			local r, u, l = cf.RightVector, cf.UpVector, cf.LookVector
			local hx = math.abs(r.X) * s.X / 2 + math.abs(u.X) * s.Y / 2 + math.abs(l.X) * s.Z / 2
			local hy = math.abs(r.Y) * s.X / 2 + math.abs(u.Y) * s.Y / 2 + math.abs(l.Y) * s.Z / 2
			local hz = math.abs(r.Z) * s.X / 2 + math.abs(u.Z) * s.Y / 2 + math.abs(l.Z) * s.Z / 2
			local c = cf.Position
			table.insert(boxes, { p = p, x0 = c.X - hx, x1 = c.X + hx, y0 = c.Y - hy, y1 = c.Y + hy, z0 = c.Z - hz, z1 = c.Z + hz })
		end
	end
	-- o que fica em cima do lugar (entre step e HEAD acima do chão dele; o Spawn de qualquer altura)
	local function blockers(area: any, step: number): { string }
		local out = {}
		local hx = math.abs(math.cos(area.Yaw)) * area.HalfX + math.abs(math.sin(area.Yaw)) * area.HalfZ
		local hz = math.abs(math.sin(area.Yaw)) * area.HalfX + math.abs(math.cos(area.Yaw)) * area.HalfZ
		for _, b in boxes do
			if b.x1 > area.X - hx and b.x0 < area.X + hx and b.z1 > area.Z - hz and b.z0 < area.Z + hz then
				local spawn = b.p:IsA("SpawnLocation")
				if spawn or (b.y1 > area.Y + step and b.y0 < area.Y + HEAD) then
					table.insert(out, b.p:GetFullName())
				end
			end
		end
		return out
	end

	-- os bandos: na praça, no chão dela, sem nada em cima e longe das pistas dos pedestres
	local plazaR = Config.Map.PlazaRadius
	local walkways = map:FindFirstChild("Walkways")
	local lanes = {}
	for _, p in if walkways then walkways:GetChildren() else {} do
		local cf, lv = p.CFrame, p.CFrame.LookVector
		local s = p.Size
		local ax = if s.X >= s.Z then cf.RightVector else -lv
		local half = math.max(s.X, s.Z) / 2
		local g = cf.Position.Y - s.Y / 2
		table.insert(lanes, {
			A = { cf.Position.X - ax.X * half, g, cf.Position.Z - ax.Z * half },
			B = { cf.Position.X + ax.X * half, g, cf.Position.Z + ax.Z * half },
			Zone = p:GetAttribute("Zone"),
			PetSide = p:GetAttribute("PetSide"),
			PetBlocks = p:GetAttribute("PetBlocks"),
		})
	end
	t.check(#lanes > 20, "as pistas dos pedestres (Map.Walkways)")
	local suits = 0 -- os bandos do Centro Financeiro (a zona 6): na grama aparada, fora da praça
	for i, area in flocks do
		local where = ("bando %d (%.1f, %.1f)"):format(i, area.X, area.Z)
		local corner = math.sqrt(area.HalfX ^ 2 + area.HalfZ ^ 2)
		local x6 = Config.Map.AvenueStartX + 5 * Config.Map.ZoneLength
		local suit = area.X - area.HalfX > x6 and area.X + area.HalfX < x6 + Config.Map.ZoneLength
		if suit then
			suits += 1
			t.check(near(area.Y, Config.Terrain.Top + 0.05, 1e-3), where .. ": na grama da zona 6 (o topo da camada do chão)")
			t.check(math.abs(area.Z) - area.HalfZ > 35, where .. ": fora da calçada")
		else
			t.check(math.sqrt(area.X ^ 2 + area.Z ^ 2) + corner <= plazaR - 1, where .. ": dentro da praça")
			t.check(area.Y >= 0.1 and area.Y <= 0.31, where .. ": no chão da praça")
		end
		t.check(math.min(area.HalfX, area.HalfZ) >= P.Body + P.Wander + 0.5, where .. ": cabe o bando")
		local over = blockers(area, 0.5)
		t.check(#over == 0, where .. ": sem nada em cima (" .. table.concat(over, ", ") .. ")")
		local gap = math.huge
		for _, lane in lanes do
			if lane.Zone == (if suit then 6 else 0) then
				for k = 0, 200 do
					local a, b = lane.A, lane.B
					gap = math.min(gap, pointArea(area, a[1] + (b[1] - a[1]) * k / 200, a[3] + (b[3] - a[3]) * k / 200))
				end
			end
		end
		t.check(gap >= BODY + 1, ("%s: longe das pistas dos pedestres (%.2f)"):format(where, gap))
	end
	t.check(suits == 1, ("um bando de pombos no Centro Financeiro (%d)"):format(suits))

	-- os trechos de areia: na Praia, areia de terreno (Sand, sem água, no topo do chão), sem nada em cima
	local TP = t.require("ReplicatedStorage/Shared/TerrainPlan")
	local T = Config.Terrain
	local grid = TP.Rasterize(TP.Build(Config), T.Voxel, T.SurfaceLift)
	local zoneBox = nil
	for _, box in ws:FindFirstChild("Zones"):GetChildren() do
		if box:GetAttribute("Zone") == T.Beach.Zone then
			zoneBox = box
		end
	end
	t.check(zoneBox ~= nil, "a caixa da Praia (Workspace.Zones)")
	for i, area in sands do
		local where = ("areia %d (%.1f, %.1f)"):format(i, area.X, area.Z)
		t.check(near(area.Y, T.Top + 0.05, 1e-3), where .. ": o chão é a areia (o topo da camada em xadrez)")
		t.check(math.min(area.HalfX, area.HalfZ) > K.Radius, where .. ": cabe um caranguejo")
		local bad = 0
		for _, u in { -1, -0.5, 0, 0.5, 1 } do
			for _, v in { -1, -0.5, 0, 0.5, 1 } do
				local c, s = math.cos(area.Yaw), math.sin(area.Yaw)
				local lu, lv = u * area.HalfX, v * area.HalfZ
				local x, z = area.X + lu * c + lv * s, area.Z - lu * s + lv * c
				local col = TP.SurfaceAt(grid, x, z)
				if not (col and col.Material == "Sand" and col.Water == nil and col.Top and near(col.Top, T.Top, 1e-6)) then
					bad += 1
				end
				if zoneBox then
					local rel = zoneBox.CFrame:PointToObjectSpace(roblox.Vector3.new(x, zoneBox.CFrame.Position.Y, z))
					if math.abs(rel.X) > zoneBox.Size.X / 2 or math.abs(rel.Z) > zoneBox.Size.Z / 2 then
						bad += 1
					end
				end
			end
		end
		t.eq(bad, 0, where .. ": pontos fora da areia da Praia")
		local over = blockers(area, 0.05)
		t.check(#over == 0, where .. ": sem nada em cima da areia (" .. table.concat(over, ", ") .. ")")
		local res = crabRun(area, 20 + i, 120)
		t.check(res.inside and res.ground, where .. ": os caranguejos ficam na areia")
	end

	-- os bichos dos pedestres: em toda pista do mapa, a cada 0,1 stud do dono e nos dois sentidos, o bicho (a caixa do maior: o
	-- meio comprimento e a meia largura) fica ao lado (no PetSide, a Side da linha) ou atrás do dono na linha; nunca na pista dos
	-- carros, no meio-fio ou numa loja, e não atravessa nada do mapa que aparece ou colide (os postes não contam)
	local lampOf = {}
	for _, d in ws:GetDescendants() do
		if d:IsA("Model") and (d.Name == "StreetLamp" or d.Name == "GardenLamp") then
			for _, q in d:GetDescendants() do
				lampOf[q] = true
			end
		end
	end
	-- o pé de cada peça no chão: círculo (cilindro em pé e bola), caixa girada (peça só girada em Y) ou a caixa alinhada das quinas
	local feet, cells = {}, {}
	local function shapeOf(p: any): string
		local ok, value = pcall(function()
			return p.Shape
		end)
		return if ok and value then value.Name else "Block"
	end
	for _, b in boxes do
		local p = b.p
		if not lampOf[p] and p.Parent and p.Parent.Name ~= "Walkways" then
			local cf, s = p.CFrame, p.Size
			local axes = { cf.RightVector, cf.UpVector, -cf.LookVector }
			local sizes = { s.X / 2, s.Y / 2, s.Z / 2 }
			local up = nil
			for k = 1, 3 do
				if math.abs(math.abs(axes[k].Y) - 1) < 1e-4 then
					up = k
				end
			end
			local shape = shapeOf(p)
			local f
			if shape == "Ball" then
				f = { circle = true, x = cf.Position.X, z = cf.Position.Z, r = math.min(sizes[1], sizes[2], sizes[3]) }
			elseif shape == "Cylinder" and up == 1 then
				f = { circle = true, x = cf.Position.X, z = cf.Position.Z, r = math.min(sizes[2], sizes[3]) }
			elseif up then
				local i, j = if up == 1 then 2 else 1, if up == 3 then 2 else 3
				f = { x = cf.Position.X, z = cf.Position.Z, ux = axes[i].X, uz = axes[i].Z, vx = axes[j].X, vz = axes[j].Z, hu = sizes[i], hv = sizes[j] }
			else
				f = { x = (b.x0 + b.x1) / 2, z = (b.z0 + b.z1) / 2, ux = 1, uz = 0, vx = 0, vz = 1, hu = (b.x1 - b.x0) / 2, hv = (b.z1 - b.z0) / 2 }
			end
			f.p, f.y0, f.y1, f.spawn = p, b.y0, b.y1, p:IsA("SpawnLocation")
			table.insert(feet, f)
			for i = math.floor(b.x0 / 8), math.floor(b.x1 / 8) do
				for j = math.floor(b.z0 / 8), math.floor(b.z1 / 8) do
					local key = i * 100000 + j
					cells[key] = cells[key] or {}
					table.insert(cells[key], f)
				end
			end
		end
	end
	-- distância no chão do segmento a-b até o ponto (u, v) e até o pé f (0 se cruzar)
	local function segPoint(ax: number, az: number, bx: number, bz: number, x: number, z: number): number
		local dx, dz = bx - ax, bz - az
		local k = math.clamp(((x - ax) * dx + (z - az) * dz) / math.max(dx * dx + dz * dz, 1e-12), 0, 1)
		return math.sqrt((ax + k * dx - x) ^ 2 + (az + k * dz - z) ^ 2)
	end
	local function segFoot(ax: number, az: number, bx: number, bz: number, f: any): number
		if f.circle then
			return math.max(0, segPoint(ax, az, bx, bz, f.x, f.z) - f.r)
		end
		local function loc(x: number, z: number): (number, number)
			return (x - f.x) * f.ux + (z - f.z) * f.uz, (x - f.x) * f.vx + (z - f.z) * f.vz
		end
		local au, av = loc(ax, az)
		local bu, bv = loc(bx, bz)
		local t0, t1, crosses = 0, 1, true
		for _, axis in { { au, bu - au, f.hu }, { av, bv - av, f.hv } } do
			local p0, dp, h = axis[1], axis[2], axis[3]
			if math.abs(dp) < 1e-12 then
				crosses = crosses and math.abs(p0) <= h
			else
				local s0, s1 = (-h - p0) / dp, (h - p0) / dp
				if s0 > s1 then
					s0, s1 = s1, s0
				end
				t0, t1 = math.max(t0, s0), math.min(t1, s1)
				crosses = crosses and t0 <= t1
			end
		end
		if crosses then
			return 0
		end
		local best = math.huge
		for _, q in { { au, av }, { bu, bv } } do
			best = math.min(best, math.sqrt(math.max(math.abs(q[1]) - f.hu, 0) ^ 2 + math.max(math.abs(q[2]) - f.hv, 0) ^ 2))
		end
		for _, cu in { -f.hu, f.hu } do
			for _, cv in { -f.hv, f.hv } do
				best = math.min(best, segPoint(au, av, bu, bv, cu, cv))
			end
		end
		return best
	end
	local hl = 0
	local hw = 0
	do
		local rows = {}
		for _, row in serde.decode("json", t.readFile(MODELS)) do
			rows[row.name] = row
		end
		for _, kind in Pet.Kinds do
			hw = math.max(hw, -rows[kind].min[1], rows[kind].max[1])
			hl = math.max(hl, -rows[kind].min[3], rows[kind].max[3])
		end
	end
	local bad, offside, besideCount, total = {}, {}, 0, 0
	local jumpWorst, clearWorst = 0, math.huge
	for li, lane in lanes do
		local a, b = lane.A, lane.B
		local len = math.sqrt((b[1] - a[1]) ^ 2 + (b[3] - a[3]) ^ 2)
		local ux, uz = (b[1] - a[1]) / len, (b[3] - a[3]) / len
		t.check(lane.PetSide == 1 or lane.PetSide == -1, ("pista %d: PetSide +1 ou -1"):format(li))
		t.check(type(lane.PetBlocks) == "string", ("pista %d: PetBlocks"):format(li))
		local g = a[2]
		local sideSign = if lane.PetSide == -1 then -1 else 1
		for _, dir in { 1, -1 } do
			local res = walkLane(lane, dir, 0.1, hl, hw)
			jumpWorst, clearWorst = math.max(jumpWorst, res.jump), math.min(clearWorst, res.clear)
			for _, q in res.points do
				local here, along, lat, x, y, z, mode = q.here, q.along, q.lat, q.x, q.y, q.z, q.mode
				total += 1
				local where = ("pista %d (%.1f, %.1f) em %.1f, Dir %d"):format(li, a[1], a[3], here, dir)
				if mode == "beside" then
					besideCount += 1
					if not (near(lat, sideSign * Pet.Side, 1e-6) and near(along, here + dir * Pet.Ahead, 1e-6)) then
						table.insert(offside, where .. (": ao lado em %.2f de lado, %.2f na frente"):format(lat, (along - here) * dir))
					end
				elseif mode == "wait" then
					if not near(lat, sideSign * Pet.Side, 1e-6) then
						table.insert(offside, where .. (": esperando fora do lado (%.2f)"):format(lat))
					end
				elseif mode == "heel" then
					if not (near(lat, 0, 1e-6) and near(along, here - dir * Pet.Heel, 1e-6)) then
						table.insert(offside, where .. (": atrás a %.2f, %.2f de lado"):format(along - here, lat))
					end
				elseif not (lat * sideSign >= -1e-6 and lat * sideSign <= Pet.Side + 1e-6) then
					table.insert(offside, where .. (": trocando fora do lado (%.2f)"):format(lat))
				end
				if not near(y, g, 1e-6) or along < -1e-6 or along > len + 1e-6 then
					table.insert(offside, where .. ": fora da pista")
				end
				-- o pé do bicho: hl para a frente e para trás (ele olha para onde o dono anda), hw de lado
				local fx, fz = ux * dir, uz * dir
				local p0x, p0z, p1x, p1z = x - fx * hl, z - fz * hl, x + fx * hl, z + fz * hl
				if lane.Zone ~= 0 then -- a calçada: nem a pista dos carros (nem o meio-fio) nem a loja
					for _, pt in { { p0x, p0z }, { p1x, p1z } } do
						for _, sgn in { -1, 1 } do
							local zz = math.abs(pt[2] + sgn * fx * hw)
							if zz < WALK0 - 1e-6 or zz > WALK1 + 1e-6 then
								table.insert(bad, where .. (": fora da calçada (|z| %.2f)"):format(zz))
							end
						end
					end
				elseif math.sqrt(x * x + z * z) + hl > plazaR then
					table.insert(bad, where .. ": fora da praça")
				end
				local seen = {}
				for i = math.floor((x - hl - 1) / 8), math.floor((x + hl + 1) / 8) do
					for j = math.floor((z - hl - 1) / 8), math.floor((z + hl + 1) / 8) do
						for _, f in cells[i * 100000 + j] or {} do
							if not seen[f] then
								seen[f] = true
								if (f.spawn or (f.y1 > g + FLAT and f.y0 < g + PET_HEIGHT)) and segFoot(p0x, p0z, p1x, p1z, f) < hw - 1e-6 then
									table.insert(bad, where .. " (" .. mode .. "): bate em " .. f.p:GetFullName())
								end
							end
						end
					end
				end
			end
		end
		-- o dono vira nas pontas: o bicho continua no lado dele (vai de um ponto a outro do lado, sem passar pelo dono)
		for _, T in { 0, 1 } do
			local pa = { CR.PetSpot({ Lane = 1, T = T, Dir = 1, Speed = 5, Wait = 0, FleeLeft = 0, Outfit = 1 }, lane, Pet) }
			local pb = { CR.PetSpot({ Lane = 1, T = T, Dir = -1, Speed = 5, Wait = 0, FleeLeft = 0, Outfit = 1 }, lane, Pet) }
			local la = -(pa[1] - a[1]) * uz + (pa[3] - a[3]) * ux
			local lb = -(pb[1] - a[1]) * uz + (pb[3] - a[3]) * ux
			local move = math.sqrt((pa[1] - pb[1]) ^ 2 + (pa[3] - pb[3]) ^ 2)
			if not (near(la, sideSign * Pet.Side, 1e-6) and near(lb, sideSign * Pet.Side, 1e-6) and move <= 2 * Pet.Ahead + 1e-6) then
				table.insert(offside, ("pista %d: na ponta %d o dono vira e o bicho sai do lado dele (%.2f, %.2f; %.2f)"):format(li, T, la, lb, move))
			end
		end
	end
	t.check(jumpWorst <= 0.3, ("o bicho não pula enquanto o dono anda (o maior passo: %.2f studs por passo de 0,1)"):format(jumpWorst))
	t.check(clearWorst >= BODY - 1e-9, ("o bicho nunca encosta no corpo do dono (a menor folga: %.2f)"):format(clearWorst))
	t.check(#offside == 0, "o bicho fica ao lado do dono (ou atrás, na linha): " .. table.concat(offside, " | ", 1, math.min(#offside, 4)))
	t.check(#bad == 0, ("o bicho não sai da calçada nem atravessa nada (%d): "):format(#bad) .. table.concat(bad, " | ", 1, math.min(#bad, 6)))
	-- eram 9 em cada 10 com as lixeiras pequenas; as de esconder (pedido do dono, 24/12) tomam a beira da calçada, e ali o bicho passa atrás do dono
	t.check(besideCount >= 0.75 * total, ("ao lado do dono na maior parte do caminho (%d de %d pontos)"):format(besideCount, total))
	-- revisão final (T35): os bichos dos pedestres rodam num pcall só deles; um erro ali não para os pombos e caranguejos
	do
		local src = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/Critters.luau")
		local at = string.find(src, "pcall(stepPets, pedestrians, now, dt)", 1, true)
		t.check(at ~= nil, "stepPets num pcall próprio")
		t.check(string.find(src, "\t\t\tstepPets(pedestrians, now, dt)", 1, true) == nil, "nenhuma chamada solta do stepPets no laço")
		local crabs = string.find(src, "stepCrabs(eye, now, dt)", 1, true)
		t.check(crabs ~= nil and at ~= nil and crabs < at, "os caranguejos andam antes (e não dependem dos bichos)")
		if at then
			local block = string.sub(src, at, at + 600)
			t.check(string.find(block, "petsOn = false", 1, true) ~= nil and string.find(block, "pcall(drop, pet)", 1, true) ~= nil,
				"um erro tira só os bichos dos pedestres")
		end
	end
end
