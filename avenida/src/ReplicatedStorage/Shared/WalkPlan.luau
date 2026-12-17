--[[
	WalkPlan (ModuleScript em ReplicatedStorage > Shared): as contas dos pedestres das calçadas (Task 34, spec A.5). Puro (sem
	serviços do Roblox; testado no Lune, avenida/tests/walkplan_spec.luau). Quem mostra é a tela de cada jogador
	(StarterPlayerScripts/Pedestrians); as pistas são as peças fantasmas Lane da pasta Workspace.Map.Walkways (o gerador,
	world.build_walkways), cada uma com o atributo Zone (0 na praça, 1 a 5 nas zonas).
	  WalkPlan.Lanes(parts) -> { Lane }
	      cada peça { Pos = {x, y, z}, Size = {x, y, z}, Yaw (radianos, o giro em Y do CFrame), Zone } vira a pista do meio
	      dela, ao longo do lado maior (X ou Z), no chão (o fundo da peça): Lane = { A = {x, y, z}, B = {x, y, z}, Zone }; o PetSide
	      e o PetBlocks da peça (Task 35, os atributos do gerador para os bichos dos pedestres) passam para a pista como estão
	  WalkPlan.Near(lanes, zone) -> { number }
	      os índices (em ordem) das pistas da zona, das zonas vizinhas e da praça (0)
	  WalkPlan.Spawn(lanes, indices, count, seed, cfg) -> { Walker }
	      count pedestres nas pistas `indices` (mais gente na pista mais comprida), sempre os mesmos para a mesma semente:
	      Walker = { Lane, T (0 em A, 1 em B), Dir (+1 para B, -1 para A), Speed, Wait, FleeLeft, Outfit (1 a cfg.Outfits) }
	  WalkPlan.Step(w, lane, dt, rand, cfg) -> (x, y, z, yaw)
	      anda dt s: na ponta vira e para um tempo sorteado por rand(cfg.Pause[1], cfg.Pause[2]); correndo (FleeLeft) vai a
	      cfg.FleeSpeed e, na ponta, fica lá até acabar (não volta para o alarme). Devolve o pé e o giro em Y (olhando para onde
	      andou; CFrame.Angles(0, yaw, 0))
	  WalkPlan.At(w, lane) -> (x, y, z, yaw)       onde o pedestre está, sem andar
	  WalkPlan.Flee(w, lane, fromX, fromZ, cfg)    vira para longe do ponto e corre a cfg.FleeSpeed por cfg.FleeTime
	  WalkPlan.Seed(zone) -> number                a semente dos pedestres de quem está na zona
	cfg = Config.Pedestrians.
]]

local Rng = require(script.Parent.Rng)

local WalkPlan = {}

export type Lane = { A: { number }, B: { number }, Zone: number, PetSide: number?, PetBlocks: string? }
export type Walker = { Lane: number, T: number, Dir: number, Speed: number, Wait: number, FleeLeft: number, Outfit: number }
export type Part = { Pos: { number }, Size: { number }, Yaw: number, Zone: number, PetSide: number?, PetBlocks: string? }

local SEED = 20261217

function WalkPlan.Lanes(parts: { Part }): { Lane }
	local out: { Lane } = {}
	for _, p in parts do
		local c, s, yaw = p.Pos, p.Size, p.Yaw or 0
		-- CFrame.Angles(0, yaw, 0): o X da peça olha (cos, 0, -sen) e o Z dela (sen, 0, cos)
		local ax, az, half
		if s[1] >= s[3] then
			ax, az, half = math.cos(yaw), -math.sin(yaw), s[1] / 2
		else
			ax, az, half = math.sin(yaw), math.cos(yaw), s[3] / 2
		end
		local y = c[2] - s[2] / 2
		table.insert(out, {
			A = { c[1] - ax * half, y, c[3] - az * half },
			B = { c[1] + ax * half, y, c[3] + az * half },
			Zone = p.Zone,
			PetSide = p.PetSide, -- Task 35: o lado do bicho do pedestre e os trechos bloqueados (CritterRules.PetSpot)
			PetBlocks = p.PetBlocks,
		})
	end
	return out
end

function WalkPlan.Near(lanes: { Lane }, zone: number): { number }
	local out = {}
	for i, lane in lanes do
		local z = lane.Zone
		if z == zone or z == 0 or math.abs(z - zone) == 1 then
			table.insert(out, i)
		end
	end
	return out
end

local function length(lane: Lane): number
	return math.sqrt((lane.B[1] - lane.A[1]) ^ 2 + (lane.B[3] - lane.A[3]) ^ 2)
end

function WalkPlan.Spawn(lanes: { Lane }, indices: { number }, count: number, seed: number, cfg: any): { Walker }
	local out: { Walker } = {}
	if #indices == 0 or count <= 0 then
		return out
	end
	local rng = Rng.new(seed)
	local total = 0
	for _, i in indices do
		total += math.max(length(lanes[i]), 1e-6)
	end
	local first = rng:NextInt(0, cfg.Outfits - 1) -- as roupas em roda a partir de uma sorteada: todas aparecem
	for k = 1, count do
		local pick = rng:NextFloat() * total
		local lane = indices[#indices]
		for _, i in indices do
			pick -= math.max(length(lanes[i]), 1e-6)
			if pick < 0 then
				lane = i
				break
			end
		end
		table.insert(out, {
			Lane = lane,
			T = rng:NextFloat(),
			Dir = if rng:Chance(0.5) then 1 else -1,
			Speed = rng:NextNumber(cfg.Speed[1], cfg.Speed[2]),
			Wait = 0,
			FleeLeft = 0,
			Outfit = (first + k - 1) % cfg.Outfits + 1,
		})
	end
	return out
end

-- o giro em Y de quem olha para (dx, dz): CFrame.Angles(0, yaw, 0).LookVector = (-sen, 0, -cos)
local function yawOf(dx: number, dz: number): number
	return math.atan2(-dx, -dz)
end

function WalkPlan.At(w: Walker, lane: Lane): (number, number, number, number)
	local a, b = lane.A, lane.B
	local t = w.T
	return a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t, a[3] + (b[3] - a[3]) * t,
		yawOf((b[1] - a[1]) * w.Dir, (b[3] - a[3]) * w.Dir)
end

function WalkPlan.Step(w: Walker, lane: Lane, dt: number, rand: (number, number) -> number, cfg: any): (number, number, number, number)
	local a, b = lane.A, lane.B
	local len = length(lane)
	local dir = w.Dir -- o lado para onde anda neste passo (o giro devolvido olha para ele)
	if len > 1e-6 and dt > 0 then
		-- o tempo do passo: correndo (o que sobra do FleeLeft), parado (o que sobra da pausa) e andando (o resto)
		local run = math.min(dt, math.max(w.FleeLeft, 0))
		w.FleeLeft = math.max(w.FleeLeft - run, 0)
		local rest = dt - run
		if run > 0 then
			w.Wait = 0
		else
			local hold = math.min(rest, math.max(w.Wait, 0))
			w.Wait = math.max(w.Wait - hold, 0)
			rest -= hold
		end
		local move = run * cfg.FleeSpeed + rest * w.Speed
		if move > 0 then
			local t = w.T + dir * move / len
			if t >= 1 or t <= 0 then
				t = math.clamp(t, 0, 1)
				if w.FleeLeft <= 0 then -- na ponta: vira e para um pouco (correndo, fica lá até acabar)
					w.Dir = -dir
					w.Wait = rand(cfg.Pause[1], cfg.Pause[2])
				end
			end
			w.T = t
		end
	end
	local t = w.T
	return a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t, a[3] + (b[3] - a[3]) * t,
		yawOf((b[1] - a[1]) * dir, (b[3] - a[3]) * dir)
end

function WalkPlan.Flee(w: Walker, lane: Lane, fromX: number, fromZ: number, cfg: any)
	local x, _, z = WalkPlan.At(w, lane)
	local away = (x - fromX) * (lane.B[1] - lane.A[1]) + (z - fromZ) * (lane.B[3] - lane.A[3])
	w.Dir = if away >= 0 then 1 else -1
	w.FleeLeft = cfg.FleeTime
	w.Wait = 0
end

function WalkPlan.Seed(zone: number): number
	return SEED + 7919 * zone
end

return WalkPlan
