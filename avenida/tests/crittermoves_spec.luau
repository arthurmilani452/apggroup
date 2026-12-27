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
}
-- os estados e o t de um ciclo (nil = não é ciclo: vai de 0 a 1)
local STATES = {
	Pombo = { Walk = 1, Peck = 0, Look = 0, Fly = 1, Glide = 0 },
}
-- quem vai por cima de um Walk
local OVER = { Pombo = { Peck = true, Look = true } }
local SPEEDS = { Pombo = { 0.175, 0.35 } } -- studs/s, a mais devagar e a mais rápida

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
				local stride = CM.Stride(kind, state)
				local walked, down, before = 0, {}, {}
				local pose = fresh(kind)
				for i = 1, 1200 do
					local speed = slow + (fast - slow) * (0.5 + 0.5 * math.sin(i / 37))
					walked += speed / 30
					CM.Pose(kind, state, walked / stride, speed, pose)
					local at = frames(kind, pose)
					local touching = 0
					for label, sole in SOLES[kind] do
						local p = at[label] * Vector3.new(sole[1], sole[2], sole[3])
						local x, y, z = p.X, p.Y, p.Z - walked -- o corpo anda para -Z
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
					t.check(touching >= 1 or state == "Trot", `{kind} {state}: nenhum pé no chão no quadro {i}`)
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
end
