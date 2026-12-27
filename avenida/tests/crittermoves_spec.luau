--[[
	Os bichos com juntas: o Shared/CritterMoves (as poses) com as juntas do Config.CritterLook, e o passeio novo do pombo no Shared/CritterRules.
	  - cada estado só escreve em junta que existe, com giro de verdade, e o que é ciclo emenda (o quadro do fim é o do começo);
	  - o pé não patina: enquanto ele está no chão, o ponto que pisa fica parado no mundo, em qualquer velocidade e quando ela muda no meio do passo;
	  - o pé que volta passa por cima do chão, e nenhum afunda;
	  - sem o passeio (Flock.Gait), o bando de hoje continua igual
]]
local roblox = require("@lune/roblox")
local CFrame, Vector3 = roblox.CFrame, roblox.Vector3

-- onde cada pé pega no chão com o bicho desenhado parado (a ponta do dedo, no do pombo: o calcanhar levanta antes)
local SOLES = {
	Pombo = { PeE = { -0.145, 0, -0.17 }, PeD = { 0.145, 0, -0.17 } },
	Caranguejo = {
		Pata1E = { -1.12, 0, -0.23 }, Pata1D = { 1.12, 0, -0.23 }, Pata2E = { -1.12, 0, 0.17 }, Pata2D = { 1.12, 0, 0.17 },
		Pata3E = { -1.12, 0, 0.55 }, Pata3D = { 1.12, 0, 0.55 },
	},
}
-- para onde o corpo anda no Walk (os outros vão para a frente, -Z) e quantos pés ficam no chão, no mínimo
local WAY = { Caranguejo = { 1, 0 } }
local STAND = { Pombo = 1, Caranguejo = 3 }
-- os estados e o t de um ciclo (nil = não é ciclo: vai de 0 a 1)
local STATES = {
	Pombo = { Walk = 1, Peck = 0, Look = 0, Fly = 1, Glide = 0 },
	Caranguejo = { Walk = 1, Stop = 0, Threat = 0 },
}
-- quem vai por cima de um Walk
local OVER = { Pombo = { Peck = true, Look = true }, Caranguejo = { Stop = true, Threat = true } }
local SPEEDS = { Pombo = { 0.175, 0.35 }, Caranguejo = { 1.5, 3.9 } } -- studs/s, a mais devagar e a mais rápida

return function(t)
	t.env.CFrame, t.env.Vector3 = CFrame, Vector3
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local CM = t.require("ReplicatedStorage/Shared/CritterMoves")
	local CR = t.require("ReplicatedStorage/Shared/CritterRules")
	local LOOK = Config.CritterLook

	local function fresh(kind: string): { [string]: any }
		local pose = {}
		for _, j in LOOK[kind].Joints do
			pose[j.Label] = CFrame.new()
		end
		return pose
	end

	-- a pose de cada junta no quadro do modelo (a conta da tela)
	local function frames(kind: string, pose: { [string]: any }): { [string]: any }
		local out = {}
		for _, j in LOOK[kind].Joints do
			local at = CFrame.new(j.At[1], j.At[2], j.At[3])
			out[j.Label] = (if j.Parent then out[j.Parent] else CFrame.new()) * at * pose[j.Label] * at:Inverse()
		end
		return out
	end

	local function posed(kind: string, state: string, at: number, speed: number?): { [string]: any }
		local pose = fresh(kind)
		if OVER[kind] and OVER[kind][state] then
			CM.Pose(kind, "Walk", 0.06, 0, pose)
		end
		CM.Pose(kind, state, at, speed or 1, pose)
		return pose
	end

	local function gap(a: any, b: any): number
		return (a.Position - b.Position).Magnitude + (a.RightVector - b.RightVector).Magnitude + (a.UpVector - b.UpVector).Magnitude
	end

	for kind, states in STATES do
		local look = LOOK[kind]
		-- as juntas: nome só uma vez, o pai antes do filho
		local known = {}
		for _, j in look.Joints do
			t.check(not known[j.Label], kind .. ": duas juntas " .. j.Label)
			t.check(j.Parent == nil or known[j.Parent], kind .. ": o pai de " .. j.Label .. " vem depois dela")
			known[j.Label] = true
		end
		t.check(type(Config.Models[look.Model]) == "number", kind .. ": " .. look.Model .. " fora do Config.Models")
		t.check((Config.Models[look.Old] or 0) > 0, kind .. ": sem o modelo de hoje")

		for state, loop in states do
			t.check(CM.Has(kind, state), kind .. " não sabe " .. state)
			local last = nil
			for i = 0, 120 do
				local u = i / 120
				local pose = posed(kind, state, u)
				for label, cf in pose do
					t.check(known[label], `{kind} {state}: junta desconhecida {label}`)
					local p = cf.Position
					t.check(p.X == p.X and p.Magnitude < 2.5 and math.abs(cf.RightVector.Magnitude - 1) < 1e-3, `{kind} {state} {u}: {label} torto`)
				end
				-- sem pulo: de um quadro para o outro nada vai longe (um ciclo tem 120 quadros aqui)
				if last then
					for label, cf in pose do
						t.check(gap(cf, last[label]) < 0.55, `{kind} {state} {u}: {label} pula ({gap(cf, last[label])})`)
					end
				end
				last = pose
			end
			if loop > 0 then
				local a, b = posed(kind, state, 0.37), posed(kind, state, 0.37 + loop)
				for label in a do
					t.check(gap(a[label], b[label]) < 1e-3, `{kind} {state}: {label} não emenda`)
				end
			end
		end

		-- o pé não patina: anda reto, mudando de velocidade no meio, e o pé que está no chão não sai do lugar
		for state in { Walk = true, Trot = true } do
			if SOLES[kind] and states[state] then
				local slow, fast = SPEEDS[kind][1], SPEEDS[kind][2]
				local way = WAY[kind] or { 0, -1 }
				local stride = CM.Stride(kind, state)
				local walked, down, before = 0, {}, {}
				local pose = fresh(kind)
				for i = 1, 1200 do
					local speed = slow + (fast - slow) * (0.5 + 0.5 * math.sin(i / 37))
					walked += speed / 30
					CM.Pose(kind, state, walked / stride, if kind == "Caranguejo" then 1 else speed, pose)
					local at = frames(kind, pose)
					local touching = 0
					for label, sole in SOLES[kind] do
						local p = at[label] * Vector3.new(sole[1], sole[2], sole[3])
						local x, y, z = p.X + way[1] * walked, p.Y, p.Z + way[2] * walked
						t.check(y > -0.02, `{kind} {state}: {label} afunda {y}`)
						local ground = y < 0.004
						if ground then
							touching += 1
							if before[label] then
								local slip = math.sqrt((x - before[label][1]) ^ 2 + (z - before[label][2]) ^ 2)
								t.check(slip < 0.012, `{kind} {state}: {label} patina {slip} no quadro {i}`)
								down[label] = (down[label] or 0) + 1
							end
						end
						before[label] = if ground then { x, z } else nil
					end
					t.check(touching >= STAND[kind] or state == "Trot", `{kind} {state}: só {touching} pés no chão no quadro {i}`)
				end
				for label in SOLES[kind] do
					t.check((down[label] or 0) > 300, `{kind} {state}: {label} quase não pisa ({down[label]})`)
				end
			end
		end
	end

	---------------------------------------------------------------------
	-- o pombo
	---------------------------------------------------------------------
	local P = Config.Critters.Pigeons
	local gait = LOOK.Pombo.Gait
	t.eq(gait.Stride, CM.Stride("Pombo", "Walk"), "o passo do passeio é o do movimento")

	-- a bicada chega no chão, e quem desce é o pescoço
	local BEAK, TAIL = Vector3.new(0, 1.21, -0.82), Vector3.new(0, 0.6, 0.98)
	local lowest, dips, wasDown = 9, 0, false
	for i = 0, 300 do
		local at = frames("Pombo", posed("Pombo", "Peck", i / 300))
		local beak = (at.Cabeca * BEAK).Y
		lowest = math.min(lowest, beak)
		if beak < 0.12 and not wasDown then
			dips += 1
		end
		wasDown = beak < 0.12
		t.check((at.Corpo * TAIL).Y < 1.35, "o rabo sobe demais na bicada")
	end
	t.check(lowest > -0.03 and lowest < 0.06, "a ponta do bico no chão: " .. lowest)
	t.eq(dips, 3, "três bicadas")

	-- a cabeça vai e vem duas vezes por passo, e a estocada é mais rápida que a volta
	local forward, back = 0, 0
	local lastZ = posed("Pombo", "Walk", 0).Cabeca.Position.Z
	for i = 1, 400 do
		local z = posed("Pombo", "Walk", i / 400).Cabeca.Position.Z
		if z < lastZ then
			forward += 1
		else
			back += 1
		end
		lastZ = z
	end
	t.check(forward > 100 and forward < 0.42 * 400 and back > forward, "a estocada da cabeça: " .. forward)

	-- a asa: fechada fica onde foi desenhada; aberta, a ponta vai para o lado, e a esquerda é o espelho da direita
	local TIP = Vector3.new(0.11, 0.62, 0.88)
	local shut = frames("Pombo", posed("Pombo", "Fly", 0.4, 0))
	t.check((shut.AsaD * TIP - TIP).Magnitude < 1e-4, "asa fechada fora do lugar")
	for i = 0, 20 do
		local open = frames("Pombo", posed("Pombo", "Fly", i / 20, 1))
		local right = open.AsaD * TIP
		local left = open.AsaE * Vector3.new(-TIP.X, TIP.Y, TIP.Z)
		t.check(right.X > 0.6 and math.abs(right.X + left.X) < 1e-4 and math.abs(right.Y - left.Y) < 1e-4 and math.abs(right.Z - left.Z) < 1e-4, "a asa aberta")
	end

	-- o passeio: na mesma volta de hoje, sem correr mais que hoje, e parando sempre com os dois pés no chão
	local area = { X = 10, Y = 1, Z = -20, HalfX = 6, HalfZ = 5, Yaw = 0.4 }
	for index = 1, 3 do
		local f, old = CR.Flock(area, P.PerFlock, index, P), CR.Flock(area, P.PerFlock, index, P)
		f.Gait = gait
		for i, b in f.Birds do
			local seen: { [string]: number } = {}
			local x, _, z = CR.Pigeon(f, i, 0, P)
			local _, _, step0 = CR.PigeonAct(f, i, 0, P)
			for k = 1, 30 * 60 do
				local now = k / 30
				local nx, _, nz, yaw = CR.Pigeon(f, i, now, P)
				local act, u, step = CR.PigeonAct(f, i, now, P)
				seen[act] = (seen[act] or 0) + 1
				t.check(CR.Inside(area, nx, nz, P.Body), "o pombo sai do lugar")
				local moved = math.sqrt((nx - x) ^ 2 + (nz - z) ^ 2)
				t.check(moved * 30 < P.Wander * P.WanderSpeed[2] * 1.35, "o pombo corre: " .. moved * 30)
				-- o passo é o chão andado (a volta é redonda: a corda é um pouco menor que o arco)
				t.check(math.abs((step - step0) * gait.Stride - moved) < 0.002, "o passo não é o chão andado")
				if moved > 1e-3 then
					-- anda para onde olha
					t.check(-math.sin(yaw) * (nx - x) - math.cos(yaw) * (nz - z) > 0.9 * moved, "o pombo anda de lado")
				end
				if act ~= "Walk" then
					t.check(moved < 0.002 and u >= 0 and u <= 1, "parado, ele não anda")
					local rest = (step - gait.Rest) * 2
					t.check(math.abs(rest - math.floor(rest + 0.5)) < 1e-6, "parou no meio do passo")
				end
				x, z, step0 = nx, nz, step
			end
			t.check((seen.Walk or 0) > 900 and (seen.Peck or 0) > 60, "anda e bica")
			t.check(math.abs(b.Turn) == math.abs(old.Birds[i].Turn), "a velocidade de hoje")
		end
		t.check(old.Gait == nil, "sem o modelo novo, o passeio de sempre")
	end
	-- parado, os dois pés no chão
	for _, step in { gait.Rest, gait.Rest + 0.5 } do
		local at = frames("Pombo", posed("Pombo", "Walk", step))
		for label, sole in SOLES.Pombo do
			t.check(math.abs((at[label] * Vector3.new(sole[1], sole[2], sole[3])).Y) < 1e-3, "o pé no ar na parada")
		end
		t.check(at.Cabeca.Position.Magnitude < 0.12, "a cabeça no meio do vai e vem na parada")
	end
	-- no ar: batendo as asas, e planando de vez em quando só lá no alto
	local f = CR.Flock(area, P.PerFlock, 1, P)
	f.Gait = gait
	local acts: { [string]: number } = {}
	for k = 1, 30 * 12 do
		CR.FlockStep(f, { { area.X, area.Y, area.Z } }, k / 30, 1 / 30, P)
		if f.U > 0 then
			local act, _, _, open = CR.PigeonAct(f, 2, k / 30, P)
			acts[f.Mode .. act] = (acts[f.Mode .. act] or 0) + 1
			t.check(open > 0 and open <= 1 and (f.U < 0.2 or open == 1), "a asa abre")
		end
	end
	t.check((acts.fogeFly or 0) > 20 and acts.fogeGlide == nil and (acts.longeFly or 0) > 60 and (acts.longeGlide or 0) > 40, "o voo")

	---------------------------------------------------------------------
	-- o caranguejo
	---------------------------------------------------------------------
	local K, shy = Config.Critters.Crabs, LOOK.Caranguejo.Shy
	local TOP = Vector3.new(0.6, 0.7, -1.4) -- a ponta da garra grande, desenhada
	t.check((frames("Caranguejo", posed("Caranguejo", "Threat", 0.2, 1)).GarraD * TOP).Y > 1.5, "a garra sobe na ameaça")
	t.check((frames("Caranguejo", posed("Caranguejo", "Stop", 1.2, 1)).GarraD * TOP).Y < 1.35, "a garra fica baixa quando ele está calmo")
	-- as duas garras abrem e fecham
	for _, finger in { "DedoE", "DedoD" } do
		local low_, high = 9, -9
		for i = 0, 200 do
			local _, y = posed("Caranguejo", "Stop", i / 20, 1)[finger]:ToEulerAnglesXYZ()
			local x = posed("Caranguejo", "Stop", i / 20, 1)[finger]:ToEulerAnglesXYZ()
			low_, high = math.min(low_, x), math.max(high, x)
			t.check(math.abs(y) < 1e-3, "o dedo só abre e fecha")
		end
		t.check(high - low_ > math.rad(25), finger .. " não abre")
	end
	-- parado, nenhuma pata fica no ar, em qualquer ponto do passo
	for i = 0, 40 do
		local pose = fresh("Caranguejo")
		CM.Pose("Caranguejo", "Walk", i / 40, 0, pose)
		local at = frames("Caranguejo", pose)
		for label, sole in SOLES.Caranguejo do
			t.check(math.abs((at[label] * Vector3.new(sole[1], sole[2], sole[3])).Y) < 1e-3, "pata no ar com ele parado")
		end
	end
	-- as pupilas vão para o lado de quem chega e não saem do branco
	for _, yaw in { -3, -1, -0.4, 0, 0.4, 1, 3 } do
		local pose = posed("Caranguejo", "Stop", 0, 1)
		CM.Gaze("Caranguejo", yaw, 1, pose)
		local x = pose.Olhos.Position.X
		t.check(math.abs(x) <= 0.071 and (yaw == 0 or x * yaw < 0), "o olhar para " .. yaw)
	end

	-- o susto: só de perto; garras para cima, corre de lado sem sair da areia e de olho na pessoa, e se acalma quando ela vai embora
	local sand = { X = -30, Y = 2, Z = 40, HalfX = 9, HalfZ = 6, Yaw = 0.7 }
	local function rand(a: number, b: number): number
		return (a + b) / 2
	end
	for seed = 1, 6 do
		local c = CR.Crabs(sand, 1, seed, K)[1]
		local x, _, z = CR.CrabStep(c, sand, 0, rand, K)
		local seen, gaze = CR.CrabShy(c, sand, { { x + 5.3, 5, z } }, 1 / 30, shy)
		t.check(seen and (c.Fear or 0) == 0 and not c.Scared, "a 5,3 studs ele só olha")
		seen = CR.CrabShy(c, sand, { { x + 20, 5, z } }, 1 / 30, shy)
		t.check(not seen, "a 20 studs ele nem olha")
		CR.CrabShy(c, sand, { { x + 1, 12, z } }, 1 / 30, shy)
		t.check(not c.Scared, "quem passa por cima não assusta")
		local px, pz = x + 3, z + 1
		local ran, sideways, looks, inside = 0, true, 0, true
		for k = 1, 30 * 6 do
			_, gaze = CR.CrabShy(c, sand, { { px, 5, pz } }, 1 / 30, shy)
			local nx, _, nz, yaw = CR.CrabStep(c, sand, 1 / 30, rand, K)
			local dx, dz = nx - x, nz - z
			local d = math.sqrt(dx * dx + dz * dz)
			ran += d
			sideways = sideways and math.abs(-math.sin(yaw) * dx - math.cos(yaw) * dz) < 0.02 + 0.1 * d
			inside = inside and CR.Inside(sand, nx, nz, 0)
			t.check(d * 30 < K.Speed[2] * shy.Run + 0.01, "corre demais: " .. d * 30)
			if k > 30 and math.abs(gaze) < math.rad(shy.Off + 25) then
				looks += 1
			end
			if k == 10 then
				t.check(c.Fear == 1, "as garras já subiram")
			end
			x, z = nx, nz
			-- a pessoa vai atrás dele
			px, pz = px + math.clamp(x + 2.5 - px, -0.1, 0.1), pz + math.clamp(z - pz, -0.1, 0.1)
		end
		t.check(ran > 6 and sideways and inside, `foge de lado, na areia ({ran}, {sideways}, {inside})`)
		t.check(looks > 100, "de cara para a pessoa: " .. looks)
		for _ = 1, 30 * 3 do
			CR.CrabShy(c, sand, { { x + 40, 5, z } }, 1 / 30, shy)
			CR.CrabStep(c, sand, 1 / 30, rand, K)
		end
		t.check(c.Fear == 0 and not c.Scared and c.Hurry == nil, "calmo de novo")
	end
	-- c.Went é o que ele andou de lado, com o sinal do lado
	do
		local c = CR.Crabs(sand, 1, 3, K)[1]
		c.Wait, c.Left = 0, 5
		local x, _, z = CR.CrabStep(c, sand, 0, rand, K)
		local went = c.Went or 0
		local nx, _, nz, yaw = CR.CrabStep(c, sand, 0.1, rand, K)
		local right = math.cos(yaw) * (nx - x) - math.sin(yaw) * (nz - z)
		t.check(math.abs((c.Went or 0) - went - right) < 1e-6 and math.abs(right) > 0.05, "o Went")
	end
end
