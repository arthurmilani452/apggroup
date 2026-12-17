--[[
	CritterRules (ModuleScript em ReplicatedStorage > Shared): as contas dos bichinhos (Task 35, spec A.9 item 3). Puro (sem
	serviços do Roblox; testado no Lune, avenida/tests/critters_spec.luau). Quem mostra é a tela de cada jogador
	(StarterPlayerScripts/Critters); os lugares são as peças fantasmas da pasta Workspace.Map.Critters (o gerador,
	world.build_critters): Pombos (o chão de um bando na praça) e Areia (um trecho de areia da Praia com caranguejos).
	  CritterRules.Areas(parts) -> { Area }
	      cada peça { Pos = {x, y, z}, Size = {x, y, z}, Yaw (radianos, o giro em Y do CFrame) } vira o retângulo do chão dela:
	      Area = { X, Y (o chão: o fundo da peça), Z, HalfX, HalfZ (meio lado no X e no Z da peça), Yaw }
	  CritterRules.Inside(area, x, z, pad) -> boolean     o ponto (x, z) está no retângulo encolhido pad de cada lado
	Pombos (cfg = Config.Critters.Pigeons):
	  CritterRules.Flock(area, count, index, cfg) -> Flock
	      o bando número `index` no lugar: Flock = { Area, Mode, U, Wait, DirX, DirZ, Birds }. Mode "chao" (bicando o chão),
	      "foge" (voando para longe), "longe" (dando voltas lá no alto) ou "volta" (pousando); U vai de 0 (no chão) a 1 (lá
	      longe); Dir é para onde fugiu (no chão, de tamanho 1). Cada pombo anda em volta do lugar dele (Birds[i].U e .V, no
	      frame do lugar), com o corpo (cfg.Body) dentro do lugar
	  CritterRules.FlockStep(f, threats, t, dt, cfg)
	      threats = { {x, y, z} } (os jogadores). Um a até cfg.FleeRadius de um pombo (no chão, e até isso de altura) e o bando
	      foge para o outro lado em cfg.TakeOff s; lá longe espera cfg.ReturnAfter s e só pousa (em cfg.Landing s) quando ninguém
	      está a até cfg.ReturnRadius do meio do lugar; quem chega nesse raio durante o pouso espanta de novo
	  CritterRules.Pigeon(f, i, t, cfg) -> (x, y, z, yaw, pitch, wing)
	      onde o pombo i está no instante t: o pé, o giro em Y (olhando para onde vai; CFrame.Angles(0, yaw, 0)), o pitch em
	      volta do X dele (negativo: bicando, a cabeça para baixo) e o giro das asas (0 fechadas; no voo batem cfg.Flap graus
	      cfg.FlapRate vezes por segundo, positivo para cima)
	Caranguejos (cfg = Config.Critters.Crabs):
	  CritterRules.Crabs(area, count, seed, cfg) -> { Crab }
	      Crab = { U, V (no frame do lugar), Yaw (o giro do corpo em relação ao lugar), Dir (+1 para a direita dele, -1 para a
	      esquerda), Speed, Left (s de andar até parar), Wait (s parado) }, espalhados no X do lugar (cada um na sua fatia) e
	      sempre os mesmos para a mesma semente
	  CritterRules.CrabStep(c, area, dt, rand, cfg) -> (x, y, z, yaw, moving)
	      anda dt s de lado (no eixo X do corpo) sem sair do lugar (o corpo, cfg.Radius, fica dentro: na beira, volta); depois
	      de Left s para rand(cfg.Pause) s, vira até cfg.Turn graus e sorteia o lado
	Cachorros e gatos (cfg = Config.Critters.Pets; os pedestres são os do Shared/WalkPlan):
	  CritterRules.PetFor(id, cfg) -> string?      o bicho do pedestre de número id: 1 em cada cfg.Every, os cfg.Kinds em roda
	  CritterRules.PetSpot(w, lane, cfg) -> (x, y, z, yaw, beside)
	      onde fica o bicho do pedestre w (um WalkPlan.Walker) na pista dele, olhando para onde o dono anda: AO LADO do dono
	      (beside), cfg.Side da linha da pista no lado lane.PetSide (+1 à direita de quem anda de A para B, -1 à esquerda; o
	      gerador escolhe o lado com mais espaço, o mesmo a pista inteira) e cfg.Ahead na frente dele, sem passar da ponta; nos
	      trechos de lane.PetBlocks ("de:até;..." em studs desde A, onde ao lado bateria em alguma coisa) fica atrás do dono, na
	      linha da pista, a cfg.Heel dele (na frente, se atrás passa do começo), a pelo menos cfg.Inset das pontas
]]

local Rng = require(script.Parent.Rng)

local CritterRules = {}

export type Area = { X: number, Y: number, Z: number, HalfX: number, HalfZ: number, Yaw: number }
export type Bird = { U: number, V: number, Phase: number, Turn: number, Peck: number, Lift: number }
export type Flock = { Area: Area, Mode: string, U: number, Wait: number, DirX: number, DirZ: number, Birds: { Bird } }
export type Crab = { U: number, V: number, Yaw: number, Dir: number, Speed: number, Left: number, Wait: number }

function CritterRules.Areas(parts: { any }): { Area }
	local out: { Area } = {}
	for _, p in parts do
		table.insert(out, {
			X = p.Pos[1],
			Y = p.Pos[2] - p.Size[2] / 2,
			Z = p.Pos[3],
			HalfX = p.Size[1] / 2,
			HalfZ = p.Size[3] / 2,
			Yaw = p.Yaw or 0,
		})
	end
	return out
end

-- CFrame.Angles(0, yaw, 0): o X do lugar olha (cos, 0, -sen) e o Z dele (sen, 0, cos)
local function toWorld(a: Area, u: number, v: number): (number, number)
	local c, s = math.cos(a.Yaw), math.sin(a.Yaw)
	return a.X + u * c + v * s, a.Z - u * s + v * c
end

local function turnWorld(a: Area, du: number, dv: number): (number, number)
	local c, s = math.cos(a.Yaw), math.sin(a.Yaw)
	return du * c + dv * s, -du * s + dv * c
end

local function toLocal(a: Area, x: number, z: number): (number, number)
	local dx, dz = x - a.X, z - a.Z
	local c, s = math.cos(a.Yaw), math.sin(a.Yaw)
	return dx * c - dz * s, dx * s + dz * c
end

function CritterRules.Inside(a: Area, x: number, z: number, pad: number): boolean
	local u, v = toLocal(a, x, z)
	return math.abs(u) <= a.HalfX - pad and math.abs(v) <= a.HalfZ - pad
end

-- o giro em Y de quem olha para (dx, dz): CFrame.Angles(0, yaw, 0).LookVector = (-sen, 0, -cos)
local function yawOf(dx: number, dz: number): number
	return math.atan2(-dx, -dz)
end

local function lerp(range: { number }, u: number): number
	return range[1] + (range[2] - range[1]) * u
end

-- frações fixas e bem espalhadas para o pombo k (a razão áurea e outras irracionais)
local function frac(k: number, mul: number, offset: number): number
	local v = k * mul + offset
	return v - math.floor(v)
end

---------------------------------------------------------------------
-- pombos
---------------------------------------------------------------------

function CritterRules.Flock(area: Area, count: number, index: number, cfg: any): Flock
	local birds: { Bird } = {}
	-- os pombos em girassol dentro do lugar: o meio de cada volta a até R do meio, a volta (Wander) e o corpo (Body) dentro
	local R = math.max(math.min(area.HalfX, area.HalfZ) - cfg.Wander - cfg.Body, 0)
	for k = 1, count do
		local n = index * count + k
		local f1, f2, f3 = frac(n, 0.618034, 0.11), frac(n, 0.414214, 0.3), frac(n, 0.732051, 0.6)
		local r = R * math.sqrt((k - 0.5) / count)
		local a = k * 2.399963 + index * 1.3
		birds[k] = {
			U = r * math.cos(a),
			V = r * math.sin(a),
			Phase = 2 * math.pi * f3,
			Turn = (if n % 2 == 0 then 1 else -1) * lerp(cfg.WanderSpeed, f1),
			Peck = lerp(cfg.Peck.Period, f2),
			Lift = (2 * f1 - 1) * cfg.Lift,
		}
	end
	return { Area = area, Mode = "chao", U = 0, Wait = 0, DirX = 1, DirZ = 0, Birds = birds }
end

-- o pombo no chão: a volta em volta do lugar dele (o ponto e a velocidade, no mundo)
local function groundAt(f: Flock, b: Bird, t: number, cfg: any): (number, number, number, number)
	local a = b.Phase + b.Turn * t
	local x, z = toWorld(f.Area, b.U + cfg.Wander * math.cos(a), b.V + cfg.Wander * math.sin(a))
	local vx, vz = turnWorld(f.Area, -cfg.Wander * b.Turn * math.sin(a), cfg.Wander * b.Turn * math.cos(a))
	return x, z, vx, vz
end

-- alguém a até r do meio do lugar (no chão e de altura)
local function nearHome(f: Flock, threats: { { number } }, r: number): boolean
	local a = f.Area
	for _, th in threats do
		if (th[1] - a.X) ^ 2 + (th[3] - a.Z) ^ 2 <= r * r and math.abs(th[2] - a.Y) <= r then
			return true
		end
	end
	return false
end

function CritterRules.FlockStep(f: Flock, threats: { { number } }, t: number, dt: number, cfg: any)
	local a = f.Area
	if f.Mode == "chao" then
		local r = cfg.FleeRadius
		for _, th in threats do
			if math.abs(th[2] - a.Y) <= r then
				for _, b in f.Birds do
					local x, z = groundAt(f, b, t, cfg)
					if (th[1] - x) ^ 2 + (th[3] - z) ^ 2 <= r * r then
						-- foge para o outro lado de quem chegou
						local dx, dz = a.X - th[1], a.Z - th[3]
						local d = math.sqrt(dx * dx + dz * dz)
						if d < 1e-6 then
							dx, dz, d = 1, 0, 1
						end
						f.DirX, f.DirZ = dx / d, dz / d
						f.Mode, f.Wait = "foge", 0
						return
					end
				end
			end
		end
	elseif f.Mode == "foge" then
		f.U = math.min(f.U + dt / cfg.TakeOff, 1)
		if f.U >= 1 then
			f.Mode, f.Wait = "longe", 0
		end
	elseif f.Mode == "longe" then
		f.Wait += dt
		if f.Wait >= cfg.ReturnAfter and not nearHome(f, threats, cfg.ReturnRadius) then
			f.Mode = "volta"
		end
	elseif f.Mode == "volta" then
		if nearHome(f, threats, cfg.ReturnRadius) then
			f.Mode = "foge" -- alguém chegou no pouso: sobe de novo pelo mesmo caminho
		else
			f.U = math.max(f.U - dt / cfg.Landing, 0)
			if f.U <= 0 then
				f.Mode = "chao"
			end
		end
	end
end

function CritterRules.Pigeon(f: Flock, i: number, t: number, cfg: any): (number, number, number, number, number, number)
	local b = f.Birds[i]
	local a = f.Area
	local gx, gz, vx, vz = groundAt(f, b, t, cfg)
	if f.U <= 0 then
		-- bica o chão: na parte Peck.Share de cada Peck s abaixa a cabeça e volta
		local u = ((t + b.Phase / (2 * math.pi) * b.Peck) % b.Peck) / b.Peck
		local share = cfg.Peck.Share
		local pitch = if u < share then -math.rad(cfg.Peck.Angle) * math.sin(math.pi * u / share) else 0
		return gx, a.Y, gz, yawOf(vx, vz), pitch, 0
	end
	-- no ar: do chão até o ponto lá longe (para o lado Dir, cada um espalhado como no chão), subindo rápido no começo, e lá
	-- dando voltas de raio Circle
	local U = f.U
	local s = U * U * (3 - 2 * U)
	local rise = 1 - (1 - U) * (1 - U)
	local ox, oz = turnWorld(a, b.U, b.V)
	local fx = a.X + f.DirX * cfg.Distance + ox * cfg.Scatter
	local fz = a.Z + f.DirZ * cfg.Distance + oz * cfg.Scatter
	local c = b.Phase + cfg.CircleSpeed * t
	local x = gx + (fx - gx) * s + cfg.Circle * math.cos(c) * s
	local z = gz + (fz - gz) * s + cfg.Circle * math.sin(c) * s
	local hx, hz
	if f.Mode == "foge" then
		hx, hz = f.DirX, f.DirZ
	elseif f.Mode == "volta" then
		hx, hz = -f.DirX, -f.DirZ
	else
		hx, hz = -math.sin(c), math.cos(c)
	end
	local wing = math.rad(cfg.Flap) * math.sin(2 * math.pi * cfg.FlapRate * t + b.Phase)
	return x, a.Y + (cfg.Height + b.Lift) * rise, z, yawOf(hx, hz), 0, wing
end

---------------------------------------------------------------------
-- caranguejos
---------------------------------------------------------------------

-- o meio lado que o meio do caranguejo pode andar (o corpo, cfg.Radius, fica dentro)
local function room(a: Area, cfg: any): (number, number)
	return math.max(a.HalfX - cfg.Radius, 0), math.max(a.HalfZ - cfg.Radius, 0)
end

function CritterRules.Crabs(area: Area, count: number, seed: number, cfg: any): { Crab }
	local rng = Rng.new(seed)
	local hu, hv = room(area, cfg)
	local out: { Crab } = {}
	for k = 1, count do
		table.insert(out, {
			U = -hu + 2 * hu * (k - 1 + rng:NextFloat()) / count, -- cada um na sua fatia do trecho: começam espalhados
			V = rng:NextNumber(-hv, hv),
			Yaw = rng:NextNumber(-math.pi, math.pi),
			Dir = if rng:Chance(0.5) then 1 else -1,
			Speed = rng:NextNumber(cfg.Speed[1], cfg.Speed[2]),
			Left = rng:NextNumber(cfg.Walk[1], cfg.Walk[2]),
			Wait = rng:NextNumber(0, cfg.Pause[2]),
		})
	end
	return out
end

-- quanto (de 0 a 1) do passo (du, dv) cabe a partir de p no meio lado h, em cada eixo
local function fits(p: number, d: number, h: number): number
	if math.abs(d) < 1e-12 then
		return 1
	end
	local wall = if d > 0 then h else -h
	return math.clamp((wall - p) / d, 0, 1)
end

function CritterRules.CrabStep(c: Crab, area: Area, dt: number, rand: (number, number) -> number, cfg: any): (number, number, number, number, boolean)
	local moving = false
	if c.Wait > 0 then
		c.Wait = math.max(c.Wait - dt, 0)
	else
		moving = true
		local hu, hv = room(area, cfg)
		-- de lado: o X do corpo (girado Yaw no lugar) é (cos, -sen) no frame do lugar
		local d = c.Dir * c.Speed * dt
		local du, dv = math.cos(c.Yaw) * d, -math.sin(c.Yaw) * d
		local k = math.min(fits(c.U, du, hu), fits(c.V, dv, hv))
		c.U = math.clamp(c.U + du * k, -hu, hu)
		c.V = math.clamp(c.V + dv * k, -hv, hv)
		if k < 1 then
			c.Dir = -c.Dir -- bateu na beira da areia: volta
		end
		c.Left -= dt
		if c.Left <= 0 then
			c.Wait = rand(cfg.Pause[1], cfg.Pause[2])
			c.Left = rand(cfg.Walk[1], cfg.Walk[2])
			c.Yaw += math.rad(rand(-cfg.Turn, cfg.Turn))
			c.Dir = if rand(0, 1) < 0.5 then -1 else 1
		end
	end
	local x, z = toWorld(area, c.U, c.V)
	return x, area.Y, z, area.Yaw + c.Yaw, moving
end

---------------------------------------------------------------------
-- cachorros e gatos
---------------------------------------------------------------------

function CritterRules.PetFor(id: number, cfg: any): string?
	if id % cfg.Every ~= 0 then
		return nil
	end
	return cfg.Kinds[(id // cfg.Every - 1) % #cfg.Kinds + 1]
end

-- os trechos bloqueados de uma pista (o atributo PetBlocks: "de:até;..." em studs desde A), lidos de novo só quando o texto muda
local blocksOf: { [any]: { text: string, list: { { number } } } } = setmetatable({}, { __mode = "k" }) :: any

local function blocks(lane: any): { { number } }
	local text = if type(lane.PetBlocks) == "string" then lane.PetBlocks else ""
	local cached = blocksOf[lane]
	if cached == nil or cached.text ~= text then
		local list = {}
		for a, b in string.gmatch(text, "([%d%.%-]+):([%d%.%-]+)") do
			table.insert(list, { tonumber(a) :: number, tonumber(b) :: number })
		end
		cached = { text = text, list = list }
		blocksOf[lane] = cached
	end
	return cached.list
end

function CritterRules.PetSpot(w: any, lane: any, cfg: any): (number, number, number, number, boolean)
	local a, b = lane.A, lane.B
	local dx, dz = b[1] - a[1], b[3] - a[3]
	local len = math.sqrt(dx * dx + dz * dz)
	if len < 1e-6 then
		return a[1], a[2], a[3], 0, false
	end
	local ux, uz = dx / len, dz / len
	local fx, fz = ux * w.Dir, uz * w.Dir -- para onde o dono olha
	local here = w.T * len
	-- ao lado: no lado PetSide da pista (à direita de quem anda de A para B: (-uz, ux)), um pouco na frente do dono, sem passar
	-- da ponta
	local at = math.clamp(here + w.Dir * cfg.Ahead, 0, len)
	local free = true
	for _, block in blocks(lane) do
		if at >= block[1] and at <= block[2] then
			free = false
			break
		end
	end
	local side = 0
	if free then
		side = (if lane.PetSide == -1 then -1 else 1) * cfg.Side
	else
		-- trecho bloqueado: atrás do dono, na linha da pista (na frente, se atrás passa do começo dela)
		at = here - w.Dir * cfg.Heel
		if at < cfg.Inset or at > len - cfg.Inset then
			at = here + w.Dir * cfg.Heel
		end
		at = math.clamp(at, math.min(cfg.Inset, len / 2), math.max(len - cfg.Inset, len / 2))
	end
	local k = at / len
	return a[1] + dx * k - uz * side, a[2] + (b[2] - a[2]) * k, a[3] + dz * k + ux * side, yawOf(fx, fz), free
end

return CritterRules
