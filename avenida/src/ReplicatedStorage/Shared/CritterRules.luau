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
	  Flock.Gait = Config.CritterLook.Pombo.Gait liga o passeio do pombo de juntas: em vez de rodar sem parar, ele anda, para (bica ou olha em volta) e
	  anda de novo, na mesma volta e na mesma velocidade. Sem Gait, tudo como sempre
	  CritterRules.PigeonAct(f, i, t, cfg) -> (state, u, step, how)      (só com Gait)
	      o que ele faz, nos nomes do CritterMoves: "Walk" (u = step, o passo), "Peck" e "Look" (u = a parte da parada, de 0 a 1; step = o passo em que
	      ele parou, sempre com os dois pés no chão), "Fly" (u = as batidas de asa) e "Glide" (u de 0 a 1). how = no chão, quanto ele vira num passo inteiro
	      (radianos, + para a esquerda dele: a volta dele é apertada); no ar, o quanto a asa está aberta
	  CritterRules.FlightTilt(f) -> (pitch, roll)    o corpo no ar: empina para subir e para pousar, e deita na curva lá no alto
	Caranguejos (cfg = Config.Critters.Crabs):
	  CritterRules.Crabs(area, count, seed, cfg) -> { Crab }
	      Crab = { U, V (no frame do lugar), Yaw (o giro do corpo em relação ao lugar), Dir (+1 para a direita dele, -1 para a
	      esquerda), Speed, Left (s de andar até parar), Wait (s parado) }, espalhados no X do lugar (cada um na sua fatia) e
	      sempre os mesmos para a mesma semente
	  CritterRules.CrabStep(c, area, dt, rand, cfg) -> (x, y, z, yaw, moving)
	      anda dt s de lado (no eixo X do corpo) sem sair do lugar (o corpo, cfg.Radius, fica dentro: na beira, volta); depois
	      de Left s para rand(cfg.Pause) s, vira até cfg.Turn graus e sorteia o lado. c.Went soma o que ele andou de lado (studs, + para a direita dele)
	  CritterRules.CrabShy(c, area, threats, dt, shy) -> (seen, gaze)      (só no caranguejo de juntas, antes do CrabStep; shy = CritterLook.Caranguejo.Shy)
	      quem chega a shy.Near: ele se assusta (c.Fear sobe até 1: as garras no alto) e corre de lado, virado para a pessoa, até ela ficar a shy.Far; aí
	      bufa shy.Huff s parado. Batendo na beira da areia, para shy.Bay s e encara ela antes de correr para o outro lado. seen = tem alguém a shy.See; gaze = para que lado olhar (radianos, + para a esquerda dele)
	  CritterRules.CrabFace(c, yaw, dt, look) -> yaw      (só no de juntas, depois do CrabStep; look = o CritterLook dele)
	      para onde o corpo aparece virado: o CrabStep vira ele de uma vez quando ele para, e aqui ele gira no lugar até lá (look.Turn graus por segundo;
	      no susto, look.Shy.Turn). c.Spun soma o que ele girou (radianos, + para a esquerda dele) e c.Spin é o quanto está girando (0 a 1)
	Cachorros e gatos (cfg = Config.Critters.Pets; os pedestres são os do Shared/WalkPlan):
	  CritterRules.PetFor(id, cfg) -> string?      o bicho do pedestre de número id: 1 em cada cfg.Every, os cfg.Kinds em roda
	  CritterRules.PetSpot(w, lane, cfg) -> (x, y, z, yaw, mode)
	      onde fica o bicho do pedestre w (um WalkPlan.Walker) na pista dele, olhando para onde o dono anda; muda aos poucos
	      enquanto o dono anda (sem pulos) e nunca passa pelo corpo do dono. mode:
	        "beside"  AO LADO do dono: cfg.Side da linha da pista no lado lane.PetSide (+1 à direita de quem anda de A para B, -1 à
	                  esquerda; o gerador escolhe o lado com mais espaço, o mesmo a pista inteira) e cfg.Ahead na frente dele;
	        "wait"    no lado, parado na beira do trecho livre: perto de uma ponta da pista (e dos trechos bloqueados das pontas,
	                  lane.PetBlocks "de:até;..." em studs desde A) o dono passa e o bicho espera, sem ir para trás dele;
	        "heel"    num trecho bloqueado do meio da pista: atrás do dono, na linha da pista, a cfg.Heel dele;
	        "step"    a troca entre os dois: o bicho para no lado e deixa o dono passar, e entra atrás dele (e ao contrário)
	  CritterRules.Stroller(x, z, yaw) -> Stroller
	  CritterRules.PetStep(m, tx, tz, yaw, ox, oz, dt, rand, cfg, look, stride)      (só no bicho de juntas; look = o CritterLook dele)
	      anda dt s atrás do lugar (tx, tz), virado para yaw, sem pular nem virar de uma vez. O dono (ox, oz) parou: ele senta, olha para o dono e, de vez
	      em quando, faz a mania dele; o dono foi: ele levanta e corre até alcançar. Muda m: X, Z, Yaw; Go = 0 parado, 1 anda, 2 trota, 3 corre;
	      Amp = o quanto o passo aparece (0 a 1: cresce quando ele arranca e some quando ele para, que é o Halt);
	      Step = o passo (stride(Go) = os studs de um passo inteiro); Sit = o quanto já sentou; Habit = a mania, de 0 a 1 (nil: não está fazendo);
	      Keen = o quanto dela aparece (1; chamado no meio, vai a 0);
	      Gaze = para que lado a cabeça olha (radianos, + para a esquerda dele)
]]

local Rng = require(script.Parent.Rng)

local CritterRules = {}

export type Area = { X: number, Y: number, Z: number, HalfX: number, HalfZ: number, Yaw: number }
export type Bird = { U: number, V: number, Phase: number, Turn: number, Peck: number, Lift: number }
export type Gait = { Go: number, Stop: number, Ramp: number, Stride: number, Rest: number, Peck: number, Open: number }
export type Flock = { Area: Area, Mode: string, U: number, Wait: number, DirX: number, DirZ: number, Birds: { Bird }, Gait: Gait? }
export type Crab = {
	U: number, V: number, Yaw: number, Dir: number, Speed: number, Left: number, Wait: number,
	Went: number?, Fear: number?, Scared: boolean?, Hurry: number?, Fled: number?, -- Went: o CrabStep; os outros: o CrabShy (Fled = para que lado fugia)
	Face: number?, Spun: number?, Spin: number?, -- o CrabFace
	Feet: any?, -- onde cada pata pisou (é do CritterMoves.Tread)
}

export type Stroller = {
	X: number, Z: number, Yaw: number, Speed: number, Go: number, Amp: number, Halt: boolean, Step: number, Still: number, Sit: number, Next: number,
	Gaze: number, Habit: number?, Keen: number, ToX: number, ToZ: number, -- o lugar dele no passo passado
	Feet: any, -- onde cada pata pisou (é do CritterMoves.Stroll)
}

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

-- o passeio do pombo de juntas: Go vezes o Peck dele andando e Stop vezes parado. Devolve quantos studs ele andou até t, a parte da parada (de 0 a 1; -1 =
-- andando) e o número da ida. Cada ida tem uma conta certa de meios passos: ele sempre para com os dois pés no chão
local function stroll(b: Bird, t: number, cfg: any, gait: Gait): (number, number, number)
	local go, stop = gait.Go * b.Peck, gait.Stop * b.Peck
	local at = t + b.Phase / (2 * math.pi) * (go + stop)
	local n = math.floor(at / (go + stop))
	local r = at - n * (go + stop)
	local half = gait.Stride / 2
	local long = half * math.max(1, math.floor(cfg.Wander * math.abs(b.Turn) * (go - gait.Ramp) / half + 0.5))
	if r >= go then
		return (n + 1) * long, (r - go) / stop, n
	end
	-- sai e para devagar (Ramp s de cada lado)
	local k = gait.Ramp
	local u = if r < k then r * r / (2 * k) elseif r > go - k then go - k - (go - r) ^ 2 / (2 * k) else r - k / 2
	return (n + u / (go - k)) * long, -1, n
end

-- em qual das paradas ele bica (nas outras olha em volta)
local function pecks(b: Bird, n: number, gait: Gait): boolean
	return frac(n, 0.618034, b.Phase) < gait.Peck
end

-- o pombo no chão: a volta em volta do lugar dele (o ponto e a velocidade, no mundo)
local function groundAt(f: Flock, b: Bird, t: number, cfg: any): (number, number, number, number)
	local a = b.Phase + b.Turn * t
	if f.Gait then
		a = b.Phase + (stroll(b, t, cfg, f.Gait)) / cfg.Wander * (if b.Turn < 0 then -1 else 1)
	end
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
	if f.U <= 0 and f.Gait then
		-- o de juntas bica com o pescoço; este pitch é só para quando ele anda duro (longe ou com gráficos baixos)
		local _, rest, n = stroll(b, t, cfg, f.Gait)
		local dip = if rest >= 0 and pecks(b, n, f.Gait) then math.abs(math.sin(3 * math.pi * rest)) else 0
		return gx, a.Y, gz, yawOf(vx, vz), -math.rad(cfg.Peck.Angle) * dip, 0
	elseif f.U <= 0 then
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

local FLAPS, SOAR = 6, 4 -- lá no alto: tantas batidas de asa e depois plana pelo tempo de outras tantas

function CritterRules.PigeonAct(f: Flock, i: number, t: number, cfg: any): (string, number, number, number)
	local b = f.Birds[i]
	local gait = f.Gait :: Gait
	if f.U > 0 then
		local beats = cfg.FlapRate * t + b.Phase / (2 * math.pi)
		local n = beats % (FLAPS + SOAR)
		if f.Mode == "longe" and n >= FLAPS then
			return "Glide", (n - FLAPS) / SOAR, 0, 1
		end
		return "Fly", beats, 0, math.min(1, f.U * (if f.Mode == "volta" then cfg.Landing else cfg.TakeOff) / gait.Open)
	end
	local walked, rest, n = stroll(b, t, cfg, gait)
	local step = gait.Rest + walked / gait.Stride
	local turn = gait.Stride / cfg.Wander * (if b.Turn < 0 then 1 else -1)
	if rest < 0 then
		return "Walk", step, step, turn
	end
	return if pecks(b, n, gait) then "Peck" else "Look", rest, step, turn
end

function CritterRules.FlightTilt(f: Flock): (number, number)
	if f.Mode == "foge" then
		return math.rad(34) * (1 - f.U), 0
	elseif f.Mode == "volta" then
		return math.rad(20) * (1 - f.U), 0
	end
	return 0, math.rad(-16)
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
		local d = c.Dir * c.Speed * (c.Hurry or 1) * dt
		local du, dv = math.cos(c.Yaw) * d, -math.sin(c.Yaw) * d
		local k = math.min(fits(c.U, du, hu), fits(c.V, dv, hv))
		c.U = math.clamp(c.U + du * k, -hu, hu)
		c.V = math.clamp(c.V + dv * k, -hv, hv)
		c.Went = (c.Went or 0) + d * k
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

function CritterRules.CrabShy(c: Crab, area: Area, threats: { { number } }, dt: number, shy: any): (boolean, number)
	local x, z = toWorld(area, c.U, c.V)
	local best, dx, dz = math.huge, 0, 0
	for _, th in threats do
		if math.abs(th[2] - area.Y) <= shy.Far then
			local d = math.sqrt((th[1] - x) ^ 2 + (th[3] - z) ^ 2)
			if d < best then
				best, dx, dz = d, th[1] - x, th[3] - z
			end
		end
	end
	local seen = best < shy.See
	local yaw = area.Yaw + c.Yaw
	local gaze = if seen then (yawOf(dx, dz) - yaw + math.pi) % (2 * math.pi) - math.pi else 0
	local scared = c.Scared == true
	if best < shy.Near and not scared then
		-- o susto: primeiro as garras, parado; depois corre, para o lado de lá
		c.Scared, scared = true, true
		c.Wait, c.Hurry = shy.Rise, shy.Run
		c.Dir = if gaze > 0 then 1 else -1
		c.Fled = c.Dir
	elseif scared and best > shy.Far then
		c.Scared, scared = false, false
		c.Wait, c.Hurry = shy.Huff, nil
	end
	local fear = c.Fear or 0
	if scared then
		if c.Fled ~= c.Dir then
			c.Fled, c.Wait = c.Dir, shy.Bay -- bateu na beira da areia
		end
		fear = math.min(fear + dt / shy.Rise, 1)
		c.Left = math.max(c.Left, 0.5) -- não para enquanto a pessoa está ali
		-- de cara para ela, torto Off graus: correndo de lado, vai embora sem dar as costas
		c.Yaw += math.clamp(gaze - c.Dir * math.rad(shy.Off), -math.rad(shy.Turn) * dt, math.rad(shy.Turn) * dt)
	elseif c.Wait <= 0 then
		fear = 0 -- voltou a andar
	elseif c.Wait < 0.3 * shy.Huff then
		fear = math.min(fear, c.Wait / (0.3 * shy.Huff))
	end
	c.Fear = fear
	return seen, gaze
end

function CritterRules.CrabFace(c: Crab, yaw: number, dt: number, look: any): number
	local from = c.Face or yaw
	local left = (yaw - from + math.pi) % (2 * math.pi) - math.pi
	-- primeiro levanta as patas, depois roda: a volta começa devagar e pega o ritmo junto com elas
	local spin = math.clamp((c.Spin or 0) + (if math.abs(left) > 1e-4 then 16 else -9) * dt, 0, 1)
	local most = math.rad(if c.Scared then 1.3 * look.Shy.Turn else look.Turn) * spin * dt -- (no susto, um pouco mais que o CrabShy: não fica para trás)
	local turn = math.clamp(left, -most, most)
	c.Face, c.Spun, c.Spin = from + turn, (c.Spun or 0) + turn, spin
	return from + turn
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

-- O plano do bicho numa pista (lido de novo só quando o PetBlocks muda): os trechos bloqueados ("de:até;..." em studs desde A)
-- viram (1) o trecho livre do lado [P0, P1], sem os bloqueados das pontas, onde o bicho ao lado espera quando o dono passa dele
-- (o bicho fica no lado, nunca vai para trás do dono perto da ponta), e (2) os trechos do meio (heels), juntados quando ficam a
-- menos de 2R + Heel + Ahead um do outro (não dá para sair e entrar de novo); um trecho a menos de R + Heel do trecho livre
-- (sem lugar para a troca) conta como da ponta. R = 2 (Ahead + Heel): o caminho da troca, em studs que o dono anda.
type Plan = { text: string, len: number, p0: number, p1: number, heels: { { number } } }
local plans: { [any]: Plan } = setmetatable({}, { __mode = "k" }) :: any

local function planOf(lane: any, len: number, cfg: any): Plan
	local text = if type(lane.PetBlocks) == "string" then lane.PetBlocks else ""
	local cached = plans[lane]
	if cached and cached.text == text and cached.len == len then
		return cached
	end
	local list = {}
	for a, b in string.gmatch(text, "([%d%.%-]+):([%d%.%-]+)") do
		table.insert(list, { tonumber(a) :: number, tonumber(b) :: number })
	end
	table.sort(list, function(x, y)
		return x[1] < y[1]
	end)
	local R = 2 * (cfg.Ahead + cfg.Heel)
	local merged = {}
	for _, block in list do
		local last = merged[#merged]
		if last and block[1] - last[2] < 2 * R + cfg.Heel + cfg.Ahead then
			last[2] = math.max(last[2], block[2])
		else
			table.insert(merged, { block[1], block[2] })
		end
	end
	local p0, p1 = 0, len
	local first, last = 1, #merged
	while first <= last and merged[first][1] < p0 + R + cfg.Heel do
		p0 = math.max(p0, merged[first][2])
		first += 1
	end
	while last >= first and merged[last][2] > p1 - R - cfg.Heel do
		p1 = math.min(p1, merged[last][1])
		last -= 1
	end
	local heels = {}
	for k = first, last do
		table.insert(heels, merged[k])
	end
	if p0 > p1 then -- o lado inteiro bloqueado (não acontece no mapa): espera no meio
		p0 = (p0 + p1) / 2
		p1 = p0
	end
	local plan: Plan = { text = text, len = len, p0 = p0, p1 = p1, heels = heels }
	plans[lane] = plan
	return plan
end

-- de 0 (ao lado) a 2 (atrás do dono) com o dono em `here`, andando para dir: em cada trecho do meio a troca anda junto com o
-- dono por R studs antes dele (de 0 a 1: o bicho para no lado e deixa o dono passar; de 1 a 2: entra atrás dele) e por R depois
-- (de 2 a 1: sai para o lado; de 1 a 0: corre de volta para a frente dele)
local function heelLevel(plan: Plan, here: number, dir: number, cfg: any): number
	local half = cfg.Ahead + cfg.Heel -- R / 2
	local q = dir * here -- no sentido em que o dono anda
	local level = 0
	for _, block in plan.heels do
		local lo, hi = if dir == 1 then block[1] else -block[2], if dir == 1 then block[2] else -block[1]
		local enter = math.clamp((q - (lo - cfg.Ahead - 2 * half)) / half, 0, 2)
		local leave = math.clamp(((hi + cfg.Heel + 2 * half) - q) / half, 0, 2)
		level = math.max(level, math.min(enter, leave))
	end
	return level
end

function CritterRules.PetSpot(w: any, lane: any, cfg: any): (number, number, number, number, string)
	local a, b = lane.A, lane.B
	local dx, dz = b[1] - a[1], b[3] - a[3]
	local len = math.sqrt(dx * dx + dz * dz)
	if len < 1e-6 then
		return a[1], a[2], a[3], 0, "wait"
	end
	local ux, uz = dx / len, dz / len
	local dir = if w.Dir == -1 then -1 else 1
	local fx, fz = ux * dir, uz * dir -- para onde o dono olha
	local here = w.T * len
	local plan = planOf(lane, len, cfg)
	local level = heelLevel(plan, here, dir, cfg)
	local side = (if lane.PetSide == -1 then -1 else 1) * cfg.Side
	local at, lat, mode
	if level <= 1 then
		-- no lado (PetSide, à direita de quem anda de A para B: (-uz, ux)): de Ahead na frente do dono (0) até Heel atrás dele
		-- (1), no trecho livre; fora dele, espera na beira
		local want = here + dir * (cfg.Ahead - (cfg.Ahead + cfg.Heel) * level)
		at, lat = math.clamp(want, plan.p0, plan.p1), side
		mode = if level > 0 then "step" elseif math.abs(at - want) > 1e-9 then "wait" else "beside"
	else
		-- atrás do dono, Heel dele: do lado (1) até a linha da pista (2)
		at, lat = here - dir * cfg.Heel, side * (2 - level)
		mode = if level >= 2 then "heel" else "step"
	end
	local k = at / len
	return a[1] + dx * k - uz * lat, a[2] + (b[2] - a[2]) * k, a[3] + dz * k + ux * lat, yawOf(fx, fz), mode
end

function CritterRules.Stroller(x: number, z: number, yaw: number): Stroller
	return {
		X = x, Z = z, Yaw = yaw, Speed = 0, Go = 0, Amp = 0, Halt = true, Step = 0, Still = 0, Sit = 0, Next = 0, Keen = 1, Gaze = 0, ToX = x, ToZ = z, Feet = nil,
	}
end

local function wrap(a: number): number
	return a - 2 * math.pi * math.floor(a / (2 * math.pi) + 0.5)
end

local function toward(from: number, to: number, step: number): number
	return from + math.clamp(to - from, -step, step)
end

function CritterRules.PetStep(
	m: Stroller, tx: number, tz: number, yaw: number, ox: number, oz: number, dt: number, rand: (number, number) -> number, cfg: any, look: any,
	stride: (number) -> number
)
	local gait, rest = look.Gait, look.Rest
	local dx, dz = tx - m.X, tz - m.Z
	local d = math.sqrt(dx * dx + dz * dz)
	if d > cfg.Snap then
		m.X, m.Z, m.Yaw, dx, dz, d = tx, tz, yaw, 0, 0, 0 -- o dono renasceu em outra pista
	end
	-- sentado ele não desliza: primeiro levanta, depois acelera até alcançar o lugar, um pouco mais rápido que ele
	local up = m.Sit <= 0
	local chase = math.sqrt((tx - m.ToX) ^ 2 + (tz - m.ToZ) ^ 2) / dt + gait.Catch
	local reach = if up then math.min(cfg.Follow, chase, m.Speed + gait.Burst * dt) * dt else 0
	m.ToX, m.ToZ = tx, tz
	local k = if d > 1e-6 then math.min(1, reach / d) else 0
	local moved = d * k
	m.X, m.Z, m.Speed = m.X + dx * k, m.Z + dz * k, moved / dt
	if d > 1 then
		yaw = yawOf(dx, dz) -- correndo para o lugar: olha para onde corre
	end
	local turn = wrap(yaw - m.Yaw)
	local spun = if up then math.clamp(turn, -math.rad(gait.Turn) * dt, math.rad(gait.Turn) * dt) else 0
	m.Yaw = wrap(m.Yaw + spun)

	-- quanto ele anda, e o passo
	local walked = moved + math.abs(spun) * gait.Girth
	local speed = walked / dt
	local want = 0
	if speed > gait.Still then
		want = 1 + math.clamp((speed - gait.Slow) / (gait.Full - gait.Slow), 0, 1) + math.clamp((speed - gait.Run) / (gait.Top - gait.Run), 0, 1)
	end
	-- parando, o passo some (Amp) no jeito em que ele estava: não passa pelos outros até chegar no parado
	m.Halt = want == 0
	m.Amp = toward(m.Amp, if m.Halt then 0 else 1, gait.Change[if m.Halt then 2 else 1] * dt)
	if not m.Halt then
		m.Go = if m.Go < 1 then 1 else toward(m.Go, want, gait.Shift * dt)
	elseif m.Amp <= 0 then
		m.Go = 0
	end
	m.Step += walked / stride(m.Go)

	-- parado: senta, e a mania vem de vez em quando. Se o dono chama no meio dela, ele larga (Keen vai a zero, da pose em que estava)
	local called = d - moved > 0.3 or math.abs(turn) > 0.5
	m.Still = if called or want > 0 then 0 else m.Still + dt
	local habit = m.Habit
	if habit then
		habit += dt / rest.For
		if called or m.Keen < 1 then
			m.Keen -= dt / rest.Drop
		end
		m.Habit = if habit < 1 and m.Keen > 0 then habit else nil
		if not m.Habit then
			m.Next = 0
		end
	elseif m.Sit >= 1 and not called then
		-- sentou agora (ou acabou a mania): sorteia quando vem a próxima
		m.Next = if m.Next <= 0 then rand(rest.Every[1], rest.Every[2]) else m.Next - dt
		if m.Next <= 0 then
			m.Habit, m.Keen = 0, 1
		end
	elseif m.Sit <= 0 then
		m.Next = 0
	end
	if m.Habit or (m.Still > rest.After and m.Go <= 0) then
		m.Sit = toward(m.Sit, 1, dt / rest.Down)
	else
		m.Sit = toward(m.Sit, 0, dt / rest.Up)
	end
	local gaze = 0
	if rest.Owner and m.Sit > 0.5 and not m.Habit then
		gaze = math.clamp(wrap(yawOf(ox - m.X, oz - m.Z) - m.Yaw), -1.1, 1.1)
	end
	m.Gaze = toward(m.Gaze, gaze, 4 * dt)
end

return CritterRules
