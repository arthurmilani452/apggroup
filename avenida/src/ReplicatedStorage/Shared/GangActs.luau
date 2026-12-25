--[[
	GangActs: as duas cenas da quadrilha (Config.Gang), em números. Puro: só CFrame e Vector3. O instante inteiro sai de uma conta só, então a cena é
	a mesma no jogo (GangFX), nas fotos e nos testes.
	  Toque (2 s)   entrou alguém: o bando agacha, pula junto e as mãos se encontram no alto, cada um na do vizinho. Os braços são calculados
	                (Aim) para a palma cair no ponto do encontro, com bonecos de qualquer tamanho
	  Baú (2,6 s)   o baú cai, dá dois pulinhos com a luz vazando da tampa, ela estoura, as moedas voam e o emblema sobe na luz
	  • GangActs.Five(t, bodies, aspect, still?) -> Five   bodies = { Body }, de 1 a 6; still = "menos movimento": a foto do encontro, no alto do pulo
	  • GangActs.Chest(t, coins, still?) -> Chest          coins = quantas moedas voam; still = já aberto, parado
	  • GangActs.Aim(body, target) -> x, z, cotovelo       os ângulos do braço direito (radianos) que levam a palma até target, visto do ombro
	  • GangActs.See(point, camera, fov, aspect) -> x, y, perto   onde o ponto aparece no quadro (0 a 1) e a parte da altura dele que 1 stud ocupa
	  • GangActs.Length.Five e .Chest; GangActs.Meet e GangActs.Burst = o instante do encontro das mãos e o da tampa
	  • GangActs.Box e GangActs.Lid: as peças do baú { forma, tamanho, onde, cor }; Box no chão, a frente no -Z; Lid a partir da dobradiça (GangActs.Hinge)
	Poses nas convenções do BodyClips, em radianos.
]]

local GangActs = {}

local V = Vector3.new
local rad = math.rad

GangActs.Length = { Five = 2, Chest = 2.6 }
GangActs.Meet = 0.56
GangActs.Burst = 0.9

export type Body = {
	Side: number, Rise: number, -- a junta do ombro direito: para o lado e do chão (studs)
	Out: number, Upper: number, Lower: number, -- com o braço caído: quanto a palma fica para fora do ombro, ombro -> cotovelo e cotovelo -> palma
	Leg: number, -- do quadril ao tornozelo (0 = o boneco R6, que não dobra o joelho)
	Tall: number, Scale: number,
}
export type Five = {
	Bodies: { { Floor: CFrame, Pose: { [string]: { number } } } },
	Meets: { Vector3 }, -- onde as mãos de cada dupla de vizinhos se encontram
	Camera: CFrame, Fov: number,
	Clap: number, -- 0 a 1: o estalo (os risquinhos abrindo); 0 antes e depois dele
	Word: number, Card: number, -- o tamanho do TOCA AQUI! e o do cartão (1 = o normal)
}
export type Chest = {
	At: CFrame, Fat: number, High: number, -- o baú, e o quanto ele achata: larguras e altura
	Lid: number, -- a tampa, em radianos (0 = fechada)
	Coins: { CFrame },
	Badge: Vector3, BadgeSize: number, -- o meio do emblema, e o tamanho dele em partes do normal
	Leak: number, Light: number, -- a luz na fresta e a luz atrás do emblema, de 0 a 1
	Title: number, Money: number, Count: number, All: number, -- o tamanho dos dois letreiros; quanto o dinheiro já contou; o tamanho da cena toda
}

local function ramp(t: number, a: number, b: number): number
	return math.clamp((t - a) / (b - a), 0, 1)
end

local function smooth(k: number): number
	return k * k * (3 - 2 * k)
end

-- chega passando um pouquinho e volta (a mola dos letreiros)
local function spring(k: number): number
	if k <= 0 then
		return 0
	elseif k >= 1 then
		return 1
	end
	local u = k - 1
	return 1 + 2.7 * u * u * u + 1.7 * u * u
end

-- um pulo: sai do chão em a, volta em b
local function hop(t: number, a: number, b: number, high: number): number
	local k = ramp(t, a, b)
	return high * 4 * k * (1 - k)
end

-- desce e sobe entre a e b, com o fundo em m
local function dip(t: number, a: number, m: number, b: number): number
	return if t < m then smooth(ramp(t, a, m)) else 1 - smooth(ramp(t, m, b))
end

local function hash(n: number): number
	return (math.sin(n * 127.1 + 311.7) * 43758.5453) % 1
end

function GangActs.See(point: Vector3, camera: CFrame, fov: number, aspect: number): (number, number, number)
	local p = camera:PointToObjectSpace(point)
	local span = 2 * math.max(0.01, -p.Z) * math.tan(rad(fov) / 2)
	return 0.5 + p.X / (span * aspect), 0.5 - p.Y / span, 1 / span
end

---------------------------------------------------------------------
-- O toque
---------------------------------------------------------------------

function GangActs.Aim(body: Body, target: Vector3): (number, number, number)
	local out, upper, lower = body.Out, body.Upper, body.Lower
	local straight = math.sqrt(out ^ 2 + (upper + lower) ^ 2)
	local far = math.clamp(target.Magnitude, 0.3, straight)
	local d = target.Unit * far
	-- o cotovelo dobra para a distância dar certo
	local bend = if lower > 0 then math.acos(math.clamp((far ^ 2 - out ^ 2 - upper ^ 2 - lower ^ 2) / (2 * upper * lower), -0.6, 1)) else 0
	local along, ahead = upper + lower * math.cos(bend), -lower * math.sin(bend)
	local z = math.asin(math.clamp(d.X / math.sqrt(out ^ 2 + along ^ 2), -1, 1)) - math.atan2(out, along)
	local y = out * math.sin(z) - along * math.cos(z)
	local x = math.atan2(d.Z, d.Y) - math.atan2(ahead, y)
	x = (x + math.pi / 2) % (2 * math.pi) - math.pi / 2 -- de trás das costas (-90) até passar do alto (270)
	return x, z, bend
end

-- o quanto cada dupla de vizinhos fica virada uma para a outra (graus), pela quantidade de gente
local ARC = { 0, 50, 42, 38, 34, 31 }
local LEAP, HOP = 1.15, 0.42 -- a altura do pulo do toque e a do pulinho de festa (studs)
local MEET = GangActs.Meet

-- os braços fora do toque: { t, ombro para cima, ombro para fora, cotovelo } em graus; Meet = a conta do Aim entra ali
local ARM = {
	{ 0, 14, 10, 22 }, { 0.2, -46, 14, 30 }, { MEET - 0.03, "Meet" }, { MEET + 0.08, "Meet" }, { 0.86, 166, 18, 14 }, { 1.03, 150, 27, 44 },
	{ 1.24, 174, 19, 6 }, { 1.45, 150, 28, 46 }, { 1.64, 172, 20, 10 }, { 2, 170, 21, 14 },
} :: { { any } }

local function arm(t: number, meet: { number }): { number }
	local a, b = ARM[1], ARM[#ARM]
	for i = 1, #ARM - 1 do
		if t >= ARM[i][1] and t <= ARM[i + 1][1] then
			a, b = ARM[i], ARM[i + 1]
			break
		end
	end
	local function read(key: { any }): { number }
		return if key[2] == "Meet" then meet else { rad(key[2]), rad(key[3]), rad(key[4]) }
	end
	local from, to = read(a), read(b)
	local k = if a == b then 1 else ramp(t, a[1], b[1])
	k = if b[2] == "Meet" and a[2] ~= "Meet" then k * k else smooth(k) -- a mão chega batendo: acelera até o encontro
	return { from[1] + (to[1] - from[1]) * k, from[2] + (to[2] - from[2]) * k, from[3] + (to[3] - from[3]) * k }
end

function GangActs.Five(time: number, bodies: { Body }, aspect: number, still: boolean?): Five
	local count = #bodies
	local t = if still then MEET else math.clamp(time, 0, GangActs.Length.Five)
	-- em meia roda aberta para a câmera (que fica no -Z): os rostos aparecem e as mãos dos vizinhos se alcançam
	local function half(b: Body): number
		return b.Side + b.Out * 0.9 + (b.Upper + b.Lower) * 0.14
	end
	local mean = 0
	for _, b in bodies do
		mean += half(b) / count
	end
	local arc = rad(ARC[math.clamp(count, 1, #ARC)])
	local wide = if count > 1 then mean / math.sin(arc / 2) else 0
	local angles = { 0 }
	for i = 2, count do
		angles[i] = angles[i - 1] + 2 * math.asin(math.clamp((half(bodies[i - 1]) + half(bodies[i])) / 2 / wide, 0, 0.95))
	end
	local middle = angles[count] / 2
	local floors: { CFrame } = {}
	for i = 1, count do
		local a = angles[i] - middle
		floors[i] = CFrame.new(wide * math.sin(a), 0, wide * math.cos(a) - wide) * CFrame.Angles(0, a * 0.75, 0)
	end
	-- todos pulam juntos, e o mais baixinho pula mais alto: as mãos chegam na mesma altura. O pulinho de festa sai um depois do outro
	local reached, tops = 0, {}
	for _, b in bodies do
		reached = math.max(reached, b.Rise + b.Upper + b.Lower)
	end
	for i, b in bodies do
		tops[i] = LEAP + math.min(1.7, reached - b.Rise - b.Upper - b.Lower)
	end
	local function lift(i: number, at: number): number
		local late = (i - 1) % 3 * 0.035
		return hop(at, MEET - 0.3, MEET + 0.3, tops[i]) + hop(at, 1.05 + late, 1.4 + late, HOP)
	end
	-- o ponto do encontro: entre os dois, um tico para a frente, na altura em que os dois alcançam
	local meets: { Vector3 } = {}
	for i = 1, count - 1 do
		local share = half(bodies[i]) / (half(bodies[i]) + half(bodies[i + 1]))
		local spot = floors[i].Position:Lerp(floors[i + 1].Position, share) + V(0, 0, -0.3)
		local high = math.huge
		for k, side in { [i] = 1, [i + 1] = -1 } do
			local b = bodies[k]
			local joint = floors[k] * V(b.Side * side, b.Rise + tops[k], 0)
			local reach = math.sqrt(b.Out ^ 2 + (b.Upper + b.Lower) ^ 2) * 0.985
			local flat = V(spot.X - joint.X, 0, spot.Z - joint.Z).Magnitude
			high = math.min(high, joint.Y + math.sqrt(math.max(0.09, reach ^ 2 - flat ^ 2)))
		end
		meets[i] = V(spot.X, high, spot.Z)
	end

	local five: Five = { Bodies = {}, Meets = meets, Camera = CFrame.identity, Fov = 26, Clap = 0, Word = 1, Card = 1 }
	for i, b in bodies do
		local up = lift(i, t)
		local late = (i - 1) % 3 * 0.035
		local drop = if b.Leg <= 0 then 0 else math.min(b.Leg * 0.5, 0.46 * dip(t, 0, 0.19, 0.29) + 0.34 * dip(t, 0.85, 0.94, 1.06 + late) + 0.16 * dip(t, 1.39 + late, 1.46 + late, 1.6 + late))
		local fold = if b.Leg > 0 then math.acos(1 - drop / b.Leg) else 0
		local air = math.clamp(up / LEAP, 0, 1)
		local lean = drop / 0.46
		-- os braços: o de dentro vai para o encontro; o de fora (nas pontas) só comemora
		local function hand(side: number, meet: Vector3?): { number }
			local goal = { rad(170), rad(20), rad(10) }
			if meet then
				local joint = floors[i] * V(b.Side * side, b.Rise + tops[i], 0)
				local aim = floors[i]:VectorToObjectSpace(meet - joint)
				local x, z, bend = GangActs.Aim(b, V(aim.X * side, aim.Y, aim.Z))
				goal = { x, z, bend }
			end
			return if still then goal else arm(t, goal)
		end
		local right, left = hand(1, meets[i]), hand(-1, meets[i - 1])
		local kick = if (i % 2 == 0) then 1 else 0 -- no ar, cada um com um joelho mais alto
		local rock = if still then 0 else math.sin((t - MEET) * 9 + i) * smooth(ramp(t, 0.9, 1.1)) * 4
		five.Bodies[i] = {
			Floor = floors[i],
			Pose = {
				Root = { 0, 0, 0, 0, (up - drop) / b.Scale, 0 },
				Waist = { rad(-20 * lean), 0, rad(rock), 0, 0, 0 },
				Neck = { rad(14 * air + 10 * lean), 0, rad(-rock), 0, 0, 0 },
				RightShoulder = { right[1], 0, right[2], 0, 0, 0 }, RightElbow = { right[3], 0, 0, 0, 0, 0 },
				LeftShoulder = { left[1], 0, -left[2], 0, 0, 0 }, LeftElbow = { left[3], 0, 0, 0, 0, 0 },
				RightHip = { fold + rad((12 + 44 * kick) * air), 0, rad(6 * air), 0, 0, 0 }, RightKnee = { -2 * fold - rad((30 + 40 * kick) * air), 0, 0, 0, 0, 0 }, RightAnkle = { fold - rad(12 * air), 0, 0, 0, 0, 0 },
				LeftHip = { fold + rad((56 - 44 * kick) * air), 0, rad(-6 * air), 0, 0, 0 }, LeftKnee = { -2 * fold - rad((70 - 40 * kick) * air), 0, 0, 0, 0, 0 }, LeftAnkle = { fold - rad(12 * air), 0, 0, 0, 0, 0 },
			},
		}
	end

	-- a câmera: reta, na distância em que cabem todos, das canelas até as mãos lá no alto; um empurrãozinho no estalo
	local low, high = 0.5, reached + LEAP + 0.45
	local lens = math.tan(rad(five.Fov) / 2)
	local eye, back = (low + high) / 2, 0
	for i, b in bodies do
		for _, side in { -1, 1 } do -- até a ponta dos dedos do braço aberto
			local tip = floors[i] * V(side * (b.Side + b.Out + 0.55 * (b.Upper + b.Lower)), 0, 0)
			back = math.max(back, math.abs(tip.X) / (lens * aspect) - tip.Z, (high - low) / 2 / lens - tip.Z)
		end
	end
	local push = if still then 0 else dip(t, MEET - 0.04, MEET + 0.03, MEET + 0.3)
	five.Camera = CFrame.lookAt(V(0, eye, -back * (1 - 0.05 * push)), V(0, eye, 100))
	if not still then
		five.Clap = if t >= MEET and t < MEET + 0.34 then ramp(t, MEET, MEET + 0.34) else 0
		five.Word = spring(ramp(t, MEET, MEET + 0.2))
		five.Card = spring(ramp(t, 0, 0.22)) * (1 - smooth(ramp(t, 1.84, 2)))
	end
	return five
end

---------------------------------------------------------------------
-- O baú
---------------------------------------------------------------------

local WOOD, DARK, LIGHT, GOLD, RICH, HOLE, GLOW = 0xB4682E, 0x7C4420, 0xCF8641, 0xFFC634, 0xE39A1B, 0x2C1710, 0xFFF3B0
local WIDE, TALL, DEEP = 3.4, 1.5, 2.3
local BURST = GangActs.Burst

GangActs.Hinge = V(0, TALL + 0.1, DEEP / 2)
type Piece = { any }

-- uma caixa de cantos redondos: três blocos cruzados, as quinas em cilindro e as pontas em bola
local function soft(list: { Piece }, size: Vector3, r: number, at: CFrame, color: number)
	local x, y, z = size.X - 2 * r, size.Y - 2 * r, size.Z - 2 * r
	table.insert(list, { "Block", V(size.X, y, z), at, color })
	table.insert(list, { "Block", V(x, size.Y, z), at, color })
	table.insert(list, { "Block", V(x, y, size.Z), at, color })
	for _, a in { -1, 1 } do
		for _, b in { -1, 1 } do
			table.insert(list, { "Cylinder", V(x, 2 * r, 2 * r), at * CFrame.new(0, a * y / 2, b * z / 2), color })
			table.insert(list, { "Cylinder", V(y, 2 * r, 2 * r), at * CFrame.new(a * x / 2, 0, b * z / 2) * CFrame.Angles(0, 0, math.pi / 2), color })
			table.insert(list, { "Cylinder", V(z, 2 * r, 2 * r), at * CFrame.new(a * x / 2, b * y / 2, 0) * CFrame.Angles(0, math.pi / 2, 0), color })
			for _, c in { -1, 1 } do
				table.insert(list, { "Ball", V(2 * r, 2 * r, 2 * r), at * CFrame.new(a * x / 2, b * y / 2, c * z / 2), color })
			end
		end
	end
end

-- o cano de ouro que dá a volta na boca
local function pipe(list: { Piece }, y: number, z0: number, thick: number)
	for _, s in { -1, 1 } do
		table.insert(list, { "Cylinder", V(WIDE, thick, thick), CFrame.new(0, y, z0 + s * DEEP / 2), GOLD })
		table.insert(list, { "Cylinder", V(DEEP, thick, thick), CFrame.new(s * WIDE / 2, y, z0) * CFrame.Angles(0, math.pi / 2, 0), GOLD })
		for _, b in { -1, 1 } do
			table.insert(list, { "Ball", V(thick, thick, thick), CFrame.new(s * WIDE / 2, y, z0 + b * DEEP / 2), GOLD })
		end
	end
end

local function build(): ({ Piece }, { Piece })
	local box: { Piece }, lid: { Piece } = {}, {}
	soft(box, V(WIDE, TALL - 0.1, DEEP), 0.22, CFrame.new(0, TALL / 2 + 0.05, 0), WOOD)
	for _, y in { 0.52, 1.02 } do -- as juntas das tábuas
		table.insert(box, { "Block", V(WIDE - 0.4, 0.05, DEEP + 0.03), CFrame.new(0, y, 0), DARK })
		table.insert(box, { "Block", V(WIDE + 0.03, 0.05, DEEP - 0.4), CFrame.new(0, y, 0), DARK })
	end
	for _, s in { -1, 1 } do -- as cintas e os pés
		soft(box, V(0.42, TALL - 0.04, DEEP + 0.16), 0.08, CFrame.new(s * 1.05, TALL / 2 + 0.05, 0), GOLD)
		for _, z in { -0.8, 0.8 } do
			table.insert(box, { "Ball", V(0.46, 0.46, 0.46), CFrame.new(s * 1.35, 0.16, z), RICH })
		end
		for _, y in { 0.32, 1.2 } do -- os rebites
			table.insert(box, { "Ball", V(0.17, 0.17, 0.17), CFrame.new(s * 1.05, y, -DEEP / 2 - 0.08), RICH })
		end
	end
	pipe(box, TALL, 0, 0.26)
	-- a fechadura
	local face = CFrame.new(0, TALL - 0.34, -DEEP / 2 - 0.12) * CFrame.Angles(0, math.pi / 2, 0)
	table.insert(box, { "Cylinder", V(0.2, 0.98, 0.98), face, RICH })
	table.insert(box, { "Cylinder", V(0.28, 0.8, 0.8), face, GOLD })
	table.insert(box, { "Cylinder", V(0.32, 0.24, 0.24), face * CFrame.new(0, 0.08, 0), HOLE })
	table.insert(box, { "Block", V(0.32, 0.3, 0.12), face * CFrame.new(0, -0.1, 0), HOLE })
	-- a boca: o escuro, o monte de ouro e as moedas por cima
	table.insert(box, { "Block", V(WIDE - 0.2, 0.06, DEEP - 0.2), CFrame.new(0, TALL + 0.02, 0), HOLE })
	table.insert(box, { "Egg", V(WIDE - 0.5, 1, DEEP - 0.45), CFrame.new(0, TALL - 0.02, 0), RICH })
	for i = 1, 11 do
		local a, r = i * 2.4, 0.28 + 0.9 * math.sqrt(hash(i))
		local x, z = r * math.cos(a) * 1.2, r * math.sin(a) * 0.72
		local rise = math.sqrt(math.max(0, 1 - (x / 1.45) ^ 2 - (z / 0.92) ^ 2)) * 0.48
		table.insert(box, { "Cylinder", V(0.11, 0.62, 0.62), CFrame.new(x, TALL + rise + 0.04, z) * CFrame.Angles(0, i * 1.7, 0) * CFrame.Angles(0, 0, math.pi / 2 + (hash(i * 3) - 0.5) * 0.9), if i % 3 == 0 then 0xFFE07A else GOLD })
	end

	-- a tampa, em barril: tábuas em volta do arco, com as cintas por cima e as pontas fechadas em ripas. O zero é a dobradiça; a boca, no y = 0
	local arc, flat = DEEP / 2, 0.82 -- o raio, e quanto o barril é achatado
	local steps = 7
	for i = 1, steps do
		local a = math.pi * (i - 0.5) / steps
		local z, y = -arc + math.cos(a) * -arc, math.sin(a) * arc * flat
		local tilt = CFrame.new(0, y, z) * CFrame.Angles(math.atan2(-math.cos(a) * flat, math.sin(a)), 0, 0)
		table.insert(lid, { "Block", V(WIDE, 0.24, 0.52), tilt, if i % 2 == 0 then LIGHT else WOOD })
		for _, s in { -1, 1 } do
			table.insert(lid, { "Block", V(0.42, 0.34, 0.56), CFrame.new(s * 1.05, 0, 0) * tilt, GOLD })
		end
	end
	for i = 1, steps - 1 do -- a junta redonda entre uma tábua e a outra
		local a = math.pi * i / steps
		local at = CFrame.new(0, math.sin(a) * arc * flat, -arc - math.cos(a) * arc)
		table.insert(lid, { "Cylinder", V(WIDE, 0.25, 0.25), at, if i % 2 == 0 then LIGHT else WOOD })
		for _, s in { -1, 1 } do
			table.insert(lid, { "Cylinder", V(0.42, 0.35, 0.35), CFrame.new(s * 1.05, 0, 0) * at, GOLD })
		end
	end
	for _, s in { -1, 1 } do
		for i = -2, 2 do
			local z = i * 0.42
			local tall = math.sqrt(arc ^ 2 - z ^ 2) * flat
			table.insert(lid, { "Block", V(0.16, tall, 0.44), CFrame.new(s * (WIDE / 2 - 0.1), tall / 2, z - arc), if i % 2 == 0 then WOOD else DARK })
		end
	end
	table.insert(lid, { "Block", V(WIDE - 0.3, 0.06, DEEP - 0.3), CFrame.new(0, 0.42, -arc), DARK }) -- o forro
	pipe(lid, 0, -arc, 0.26)
	return box, lid
end
GangActs.Box, GangActs.Lid = build()
GangActs.Coin = { V(0.12, 0.66, 0.66), GOLD, V(0.15, 0.44, 0.44), 0xFFE07A } -- a moeda que voa: a de baixo e o miolo mais claro
GangActs.Glow = { V(WIDE - 0.3, 0.12, DEEP - 0.3), CFrame.new(0, TALL + 0.1, 0), GLOW } -- a luz na fresta
GangActs.Shade = { V(WIDE + 1.1, 0.05, DEEP + 1), 0x0B1026 } -- a sombra no chão

local GRAVITY = 24

-- uma moeda: sobe, cai no chão em volta do baú, quica uma vez e deita
local function coin(i: number, t: number): CFrame
	local s = t - BURST - 0.012 * (i % 7)
	local turn, side = hash(i * 1.3), hash(i * 7.7)
	if s <= 0 then
		return CFrame.new(0, TALL - 0.6, 0) -- ainda dentro dele
	end
	local a = (i % 2 * 2 - 1) * rad(24 + 100 * side) -- para os dois lados, mais para a frente do que para trás
	local far = 2.3 + 1.7 * turn
	local up, from = 9.5 + 4.5 * hash(i * 3.1), TALL + 0.5
	local land = (up + math.sqrt(up ^ 2 + 2 * GRAVITY * (from - 0.07))) / GRAVITY
	local again = 0.3 * (GRAVITY * land - up)
	local rest = land + 2 * again / GRAVITY
	local y = if s < land then from + up * s - GRAVITY * s * s / 2 elseif s < rest then 0.07 + again * (s - land) - GRAVITY * (s - land) ^ 2 / 2 else 0.07
	local out = far * (math.min(s, land) + 0.45 * (math.clamp(s, land, rest) - land)) / land
	local lie = smooth(ramp(s, land * 0.92, rest)) -- vai deitando
	local spin = (9 + 6 * turn) * math.min(s, rest)
	local flying = CFrame.Angles(spin, i * 2.1, 0) * CFrame.Angles(0, 0, math.pi / 2 * 0.4)
	return CFrame.new(math.sin(a) * out * 1.05, math.max(0.07, y), -math.cos(a) * out * 0.8) * flying:Lerp(CFrame.Angles(0, i * 2.1, math.pi / 2), lie)
end

function GangActs.Chest(time: number, coins: number, still: boolean?): Chest
	local t = if still then 2 else math.clamp(time, 0, GangActs.Length.Chest)
	local after = t - BURST
	-- cai, amassa, dois pulinhos (o segundo maior), e estica quando a tampa estoura
	local fall = if still then 0 else 4.2 * (1 - ramp(t, 0, 0.2) ^ 2)
	local one, two = if still then 0 else hop(t, 0.34, 0.52, 0.45), if still then 0 else hop(t, 0.6, 0.82, 0.8)
	local squash = if still then 0 else 0.2 * dip(t, 0.19, 0.23, 0.33) + 0.12 * dip(t, 0.51, 0.55, 0.61) + 0.2 * dip(t, 0.81, 0.87, 0.91) - 0.16 * dip(t, 0.9, 0.97, 1.12)
	local rock = if still then 0 else rad(7) * math.sin(ramp(t, 0.34, 0.52) * math.pi) - rad(9) * math.sin(ramp(t, 0.6, 0.82) * math.pi)
	local leak = if still then 0 else math.max(math.sin(ramp(t, 0.36, 0.54) * math.pi) * 0.55, math.sin(ramp(t, 0.62, 0.84) * math.pi))
	local open = if still then 1 else spring(ramp(t, BURST, BURST + 0.2))
	local rise = if still then 1 else spring(ramp(after, 0.03, 0.36))
	local float = if still then 0 else 0.07 * math.sin(after * 4.2) * ramp(after, 0.36, 0.6)
	local chest: Chest = {
		At = CFrame.new(0, fall + one + two, 0) * CFrame.Angles(0, rad(-17), rock),
		Fat = 1 + squash * 0.45, High = 1 - squash,
		Lid = if after < 0 then rad(11) * leak else rad(112) * open,
		Coins = table.create(coins),
		Badge = V(0, TALL * 0.7 + (4.15 - TALL * 0.7) * rise + float, 0),
		BadgeSize = 0.25 + 0.75 * rise,
		Leak = leak, Light = if still then 1 else smooth(ramp(after, 0, 0.18)),
		Title = if still then 1 else spring(ramp(after, 0.04, 0.24)),
		Money = if still then 1 else spring(ramp(after, 0.3, 0.5)),
		Count = if still then 1 else smooth(ramp(after, 0.36, 0.95)),
		All = if still then 1 else 1 - smooth(ramp(t, 2.42, 2.6)),
	}
	for i = 1, coins do
		chest.Coins[i] = coin(i, if still then 9 else t)
	end
	return chest
end

-- a câmera do baú: de frente, um pouco de cima; do chão até o emblema
GangActs.ChestCamera = { At = CFrame.lookAt(V(0, 4.3, -13.6), V(0, 2.45, 0)), Fov = 32 }

return GangActs
