--[[
	RobGlass: o vidro das cenas das vitrines (Shared/RobItems): a caixa em volta do item, o vidro da frente, a trinca que cresce, os cacos que
	saem exatamente pelas linhas da trinca (com câmera lenta), o buraco redondo do corte, a estrela da pancada e os raios do troféu. Puro: só
	CFrame e Vector3; o mesmo instante dá sempre o mesmo desenho. Quem desenha: o RobCase, no jogo, e as fotos de estudo (tools/preview/roubo).
	O estouro abre do meio para fora: perto da pancada os cacos saem na hora e vêm para a câmera; os da beirada ficam mais um instante no lugar
	(trincados), soltam e caem. Cada caco tem uma face clara e uma escura, alguns faíscam, e no chão eles quicam duas vezes antes de deitar.

	O vidro da loja (uma malha só, que junta todas as vitrines) some enquanto a cena roda, e a cena desenha o dela. Uma cena diz:
	  Case  = { meio lado, altura }     os outros três lados da caixa (o vidro fica em x e z = meio lado)
	  Pane  = { x, y da base, z, largura, altura, quanto sobe }     o vidro da frente (o canal Pane levanta)
	  Break = { x, y, para onde, de, até, ritmo }     onde a pancada pega (é o meio da teia); para onde os cacos voam: 1 = para dentro da loja
	          (+Z), -1 = para a rua; e a câmera lenta: de tantos a tantos segundos depois do estouro eles andam nesse ritmo
	  Cut   = { x, y, z, raio }, CutGlass = true     o corte redondo: no 1º Burst a rodela sai e o vidro fica com o buraco
	  o canal Web (0 a 1) é o quanto a trinca já andou
	  • RobGlass.Sheet(largura, altura, furo?, liso?) -> { { tipo, x, y, largura, altura, giro } }   as peças de um vidro, do meio dele: Glass,
	                                                        Shine e Edge (liso = sem os riscos de brilho)
	  • RobGlass.Case(act) -> { { CFrame, largura, altura, liso } }                              os três lados fixos
	  • RobGlass.Cracks(act, quanto, estouro?) -> { { de, até, grossura } }                      a teia, no quadro do pedestal; estouro = segundos
	                                                        depois dele: só as linhas dos pedaços que ainda não saíram
	  • RobGlass.Plate(de, até, grossura) -> (CFrame, tamanho)                                   a sombra de uma linha da teia: a chapinha por trás dela
	  • RobGlass.Shards(act, idade, parte?, sobra?) -> { { CFrame, tamanho, brilho, corpo } }     os cacos (cunhas) tantos segundos depois do estouro
	                                                        (corpo = de 0, quase invisível, a 1; sobra = quanto falta para a cena acabar)
	  • RobGlass.Glints(act, idade, parte?) -> { { Vector3, tamanho, giro } }                    as faíscas de luz em cima de alguns cacos
	  • RobGlass.Star(semente, idade, força) -> { { CFrame, tamanho } }                          a estrela da pancada (no plano XY, no meio dela)
	  • RobGlass.Rays(tempo, tamanho) -> { { CFrame, tamanho } }                                 os raios atrás do troféu (no plano XY)
]]

local RobGlass = {}

RobGlass.Tint = { 205, 240, 255 }
RobGlass.Chip = { 120, 205, 246 } -- os cacos: mais azuis que o vidro inteiro, para aparecer na frente da parede clara
RobGlass.Clear = 0.97 -- a transparência do vidro: com luz perto, uma folha quase invisível já embaça tudo atrás dela; quem mostra que ali tem
-- vidro são os riscos, a beirada e a trinca (o material Glass do Roblox esconde o que é transparente atrás dele: aqui é plástico liso)
RobGlass.StarTime = 0.17
RobGlass.Stay = 2.3 -- quanto os cacos ficam (s, no relógio deles)

local SECTORS = 9
local FALL = 19
local LOOSE = 0.05 -- a cada stud de distância da pancada, o caco demora isto para soltar (s, no relógio deles)
local HOPS = { 0.36, 0.15 } -- os pulinhos no chão: a parte da velocidade da queda que sobra em cada um
local GLINTS = 8

local function hash(i: number, k: number): number -- de 0 a 1, sempre o mesmo para o mesmo par
	local v = math.sin(i * 12.9898 + k * 78.233) * 43758.5453
	return v - math.floor(v)
end

---------------------------------------------------------------------
-- As folhas de vidro
---------------------------------------------------------------------

-- um vidro de desenho animado: quase invisível, com dois riscos de brilho na diagonal e a beirada clara. furo = { x, y, raio }, do meio dele
function RobGlass.Sheet(w: number, h: number, hole: { number }?, plain: boolean?): { { any } }
	local out: { { any } } = {}
	if hole then
		local x, y, r = hole[1], hole[2], hole[3]
		table.insert(out, { "Glass", (x - r - w / 2) / 2, 0, w / 2 + x - r, h, 0 })
		table.insert(out, { "Glass", (x + r + w / 2) / 2, 0, w / 2 - x - r, h, 0 })
		local n = 12
		for i = 1, n do -- tiras em cima e embaixo do círculo, mais finas onde ele é em pé
			local a, b = -r * math.cos(math.pi * (i - 1) / n), -r * math.cos(math.pi * i / n)
			local half = r * math.sin(math.pi * (i - 0.5) / n)
			local top, low = h / 2 - y - half, h / 2 + y - half
			table.insert(out, { "Glass", x + (a + b) / 2, h / 2 - top / 2, b - a, top, 0 })
			table.insert(out, { "Glass", x + (a + b) / 2, low / 2 - h / 2, b - a, low, 0 })
		end
	else
		table.insert(out, { "Glass", 0, 0, w, h, 0 })
	end
	if not plain then -- os riscos ficam nos cantos, longe do meio (onde o item e o rosto aparecem)
		table.insert(out, { "Shine", 0.5 - w / 2, h / 2 - 0.56, 0.11, 0.95, -40 })
		table.insert(out, { "Shine", 0.7 - w / 2, h / 2 - 0.7, 0.045, 0.85, -40 })
		table.insert(out, { "Shine", w / 2 - 0.45, 0.55 - h / 2, 0.07, 0.7, -40 })
	end
	local e = 0.07
	table.insert(out, { "Edge", 0, h / 2 - e / 2, w, e, 0 })
	table.insert(out, { "Edge", 0, e / 2 - h / 2, w, e, 0 })
	table.insert(out, { "Edge", w / 2 - e / 2, 0, e, h, 0 })
	table.insert(out, { "Edge", e / 2 - w / 2, 0, e, h, 0 })
	return out
end

function RobGlass.Case(act: any): { { any } }
	local case = act.Case
	if not case then
		return {}
	end
	local half, tall = case[1], case[2]
	local wide = 2 * half - 0.24 -- entre as colunas
	local y = tall / 2
	return {
		{ CFrame.new(half, y, 0) * CFrame.Angles(0, math.pi / 2, 0), wide, tall - 0.06, false },
		{ CFrame.new(-half, y, 0) * CFrame.Angles(0, -math.pi / 2, 0), wide, tall - 0.06, false },
		{ CFrame.new(0, y, half), wide, tall - 0.06, true }, -- o de trás é o que fica mais perto da câmera: liso
	}
end

---------------------------------------------------------------------
-- A teia: raios que saem da pancada e dois anéis tortos. Os cacos são os pedaços entre as linhas
---------------------------------------------------------------------

type Seg = { a: Vector3, b: Vector3, from: number, to: number, thick: number }
type Shard = { at: Vector3, far: number, wedges: { { any } } }
type Web = { segs: { Seg }, shards: { Shard }, reach: number }

-- um triângulo em duas cunhas (a peça Wedge: o ângulo reto fica em -Y, +Z), contando do meio dele
local function wedges(a: Vector3, b: Vector3, c: Vector3, mid: Vector3, out: { { any } })
	local ab, ac, bc = b - a, c - a, c - b
	local x, y, z = ab:Dot(ab), ac:Dot(ac), bc:Dot(bc)
	if x > y and x > z then
		c, a = a, c
	elseif y > z and y > x then
		a, b = b, a
	end
	ab, ac, bc = b - a, c - a, c - b
	local normal = ac:Cross(ab)
	if normal.Magnitude < 0.01 then
		return
	end
	local right = normal.Unit
	local up = bc:Cross(right).Unit
	local back = bc.Unit
	local tall = math.abs(ab:Dot(up))
	table.insert(out, { CFrame.fromMatrix((a + b) / 2 - mid, right, up, back), Vector3.new(0.07, tall, math.abs(ab:Dot(back))) })
	table.insert(out, { CFrame.fromMatrix((a + c) / 2 - mid, -right, up, -back), Vector3.new(0.07, tall, math.abs(ac:Dot(back))) })
end

local webs: { [any]: Web } = setmetatable({}, { __mode = "k" }) :: any

local function weave(act: any): Web
	local p, hit = act.Pane, act.Break
	local w, h = p[4], p[5]
	local low, z = p[2], p[3]
	local O = Vector3.new(hit[1], hit[2], z)
	local left, right, bottom, top = p[1] - w / 2, p[1] + w / 2, low, low + h
	-- as direções: em volta toda, tortas, e quatro delas acertam os cantos do vidro
	local angles = {}
	for i = 1, SECTORS do
		angles[i] = 2 * math.pi * (i - 0.5 + 0.55 * (hash(i, 1) - 0.5)) / SECTORS
	end
	for _, corner in { { right, top }, { left, top }, { left, bottom }, { right, bottom } } do
		local a = math.atan2(corner[2] - O.Y, corner[1] - O.X) % (2 * math.pi)
		local best, gap = 1, math.huge
		for i, v in angles do
			local d = math.abs((v - a + math.pi) % (2 * math.pi) - math.pi)
			if d < gap then
				best, gap = i, d
			end
		end
		angles[best] = a
	end
	table.sort(angles)
	local function edge(a: number): number -- até onde o vidro vai nessa direção
		local x, y = math.cos(a), math.sin(a)
		local far = math.huge
		if math.abs(x) > 1e-5 then
			far = math.min(far, ((if x > 0 then right else left) - O.X) / x)
		end
		if math.abs(y) > 1e-5 then
			far = math.min(far, ((if y > 0 then top else bottom) - O.Y) / y)
		end
		return far
	end
	local points: { { Vector3 } } = {}
	local reach = 0
	for i, a in angles do
		local far = edge(a)
		reach = math.max(reach, far)
		local one = math.min(0.55 * (0.75 + 0.5 * hash(i, 2)), far * 0.34)
		local two = math.min(1.45 * (0.75 + 0.5 * hash(i, 3)), far * 0.68)
		local bend = 0.16 * (hash(i, 4) - 0.5) -- o raio entorta no segundo anel
		points[i] = {
			O + Vector3.new(math.cos(a), math.sin(a), 0) * one,
			O + Vector3.new(math.cos(a + bend), math.sin(a + bend), 0) * two,
			O + Vector3.new(math.cos(a), math.sin(a), 0) * far,
		}
	end
	local segs: { Seg }, shards: { Shard } = {}, {}
	local function line(a: Vector3, b: Vector3, thick: number, ring: boolean?)
		local from, to = (a - O).Magnitude, (b - O).Magnitude
		if ring then
			from = math.max(from, to)
			to = from + 0.35
		end
		table.insert(segs, { a = a, b = b, from = from, to = math.max(to, from + 0.05), thick = thick })
	end
	local function shard(corners: { Vector3 })
		local mid = Vector3.zero
		for _, v in corners do
			mid += v / #corners
		end
		local list = {}
		wedges(corners[1], corners[2], corners[3], mid, list)
		if corners[4] then
			wedges(corners[1], corners[3], corners[4], mid, list)
		end
		table.insert(shards, { at = mid, far = (mid - O).Magnitude, wedges = list })
	end
	for i, now in points do
		local after = points[i % #points + 1]
		-- os raios afinam para fora e nem todo pedaço do anel racha: inteira e igual, ela pareceria uma teia de aranha
		line(O, now[1], 0.06)
		line(now[1], now[2], 0.036)
		line(now[2], now[3], 0.02)
		if hash(i, 6) > 0.3 then
			line(now[1], after[1], 0.034, true)
		end
		if hash(i, 7) > 0.45 then
			line(now[2], after[2], 0.022, true)
		end
		-- o miolo moído: riscos curtos entre os raios
		local half = (O + now[1]):Lerp(O + after[1], 0.5) - O
		line(O, O:Lerp(half, 0.5 + 0.5 * hash(i, 8)), 0.05)
		shard({ O, now[1], after[1] })
		shard({ now[1], now[2], after[2], after[1] })
		-- o pedaço de fora é grande: racha em dois, um para cada lado
		if hash(i, 5) > 0.5 then
			line(now[2], after[3], 0.016)
			shard({ now[2], now[3], after[3] })
			shard({ now[2], after[3], after[2] })
		else
			line(after[2], now[3], 0.016)
			shard({ now[2], now[3], after[2] })
			shard({ after[2], now[3], after[3] })
		end
	end
	return { segs = segs, shards = shards, reach = reach }
end

function RobGlass.Web(act: any): Web
	local web = webs[act]
	if not web then
		web = weave(act)
		webs[act] = web
	end
	return web
end

-- a trinca anda do meio para fora: cada linha cresce quando a frente passa por ela
function RobGlass.Cracks(act: any, amount: number, since: number?): { { any } }
	local out = {}
	if amount <= 0.01 or not act.Break then
		return out
	end
	local web = RobGlass.Web(act)
	local front = amount * web.reach
	local gone = if since then RobGlass.Warp(act, since) / LOOSE else -1 -- até que distância os cacos já soltaram
	for _, s in web.segs do
		local u = math.clamp((front - s.from) / (s.to - s.from), 0, 1)
		if u > 0.03 and s.from > gone then
			table.insert(out, { s.a, s.a:Lerp(s.b, u), s.thick })
		end
	end
	return out
end

-- a linha branca some na frente de uma parede clara: uma chapinha escura e fina, mais larga que ela, faz o contorno dos dois lados
function RobGlass.Plate(a: Vector3, b: Vector3, thick: number): (CFrame, Vector3)
	local way = b - a
	local dir = way.Unit
	return CFrame.fromMatrix((a + b) / 2, dir, Vector3.zAxis:Cross(dir), Vector3.zAxis), Vector3.new(way.Magnitude + thick, thick * 2.3 + 0.02, 0.02)
end

-- a câmera lenta: o relógio dos cacos
function RobGlass.Warp(act: any, age: number): number
	local b = act.Break
	local from, to, rate = b and b[4], b and b[5] or 0, b and b[6] or 1
	if not from or age <= from then
		return age
	elseif age < to then
		return from + (age - from) * rate
	end
	return from + (to - from) * rate + age - to
end

-- o quanto os cacos já aparecem: no primeiro instante estão todos juntos na frente da câmera e virariam um clarão branco
function RobGlass.Solid(age: number): number
	return 1 - 0.55 * math.exp(-14 * math.max(0, age))
end

-- onde está o caco i (e como está virado) no relógio dele
type Fly = { at: Vector3, turn: CFrame, free: number } -- free = há quanto tempo soltou (negativo = ainda no lugar)

local function flight(act: any, i: number, s: Shard, clock: number): Fly
	local hit = act.Break
	local way, case = hit[3] or 1, act.Case or { 1.9, 5 }
	local O = Vector3.new(hit[1], hit[2], act.Pane[3])
	local floor = act.Floor or -4
	local free = clock - s.far * LOOSE * (0.8 + 0.4 * hash(i, 52)) -- a onda da pancada chega primeiro perto dela
	if free <= 0 then
		return { at = s.at, turn = CFrame.identity, free = free }
	end
	local side = (s.at - O) / math.max(0.2, s.far)
	local near = math.exp(-0.5 * s.far)
	local push = way * (2.4 + (14 + 8 * hash(i, 42)) * near + 3 * hash(i, 43))
	local vx, vy = side.X * (1.6 + 4.2 * hash(i, 44)), side.Y * (1.2 + 3 * hash(i, 45)) + 1 + 2.6 * hash(i, 46)
	local function where(t: number): Vector3
		local glide = (1 - math.exp(-1.5 * t)) / 1.5 -- o ar segura
		return Vector3.new(s.at.X + vx * glide, s.at.Y + vy * t - FALL * t * t, s.at.Z + push * glide)
	end
	local function landing(y: number): number -- quando ele chega nessa altura
		return (vy + math.sqrt(math.max(0, vy * vy + 4 * FALL * (s.at.Y - y)))) / (2 * FALL)
	end
	-- dentro da caixa ele para no tampo; fora, no chão da loja
	local rest = landing(0.05)
	local spot = where(rest)
	if math.abs(spot.X) > case[1] or math.abs(spot.Z) > case[1] then
		rest = landing(floor + 0.05)
	end
	local axis = (Vector3.new(hash(i, 48) - 0.48, hash(i, 49) - 0.5, 0.6 * (hash(i, 50) - 0.5))).Unit
	local spin = (3 + 9 * hash(i, 51)) * (0.4 + near)
	if free < rest then
		return { at = where(free), turn = CFrame.fromAxisAngle(axis, free * spin), free = free }
	end
	-- no chão: dois pulinhos, cada um menor, ainda rodando, e deita
	local at, crash = where(rest), 2 * FALL * rest - vy
	local drift = Vector3.new(vx, 0, push) * math.exp(-1.5 * rest) * 0.5
	local flat = CFrame.Angles(0, 6.28 * hash(i, 47), 0) * CFrame.Angles(math.pi / 2, 0, 0)
	local late = free - rest
	local gone, turned = 0, CFrame.fromAxisAngle(axis, rest * spin)
	for n, k in HOPS do
		local up = crash * k * (0.7 + 0.6 * hash(i, 53))
		local long = up / FALL
		if late < gone + long then
			local t = late - gone
			local turn = turned * CFrame.fromAxisAngle(axis, t * spin * 1.6)
			return { at = at + drift * (gone + t) + Vector3.new(0, up * t - FALL * t * t, 0), turn = if n == #HOPS then turn:Lerp(flat, t / long) else turn, free = free }
		end
		gone += long
		turned *= CFrame.fromAxisAngle(axis, long * spin * 1.6)
	end
	return { at = at + drift * gone, turn = flat, free = free }
end

local GLARE = Vector3.new(0.35, 0.5, 0.79)

function RobGlass.Shards(act: any, age: number, share: number?, left: number?): { { any } }
	local out = {}
	if not act.Break or age < 0 then
		return out
	end
	local clock = RobGlass.Warp(act, age)
	if clock > RobGlass.Stay then
		return out
	end
	local k = math.clamp(math.min(RobGlass.Stay - clock, left or 9) / 0.25, 0, 1) -- no fim eles encolhem e somem
	for i, s in RobGlass.Web(act).shards do
		if hash(i, 41) > (share or 1) then
			continue
		end
		local fly = flight(act, i, s, clock)
		local bright = math.abs(fly.turn.LookVector:Dot(GLARE)) ^ 10 -- de vez em quando um deles pega a luz
		local body = math.clamp(0.25 + fly.free * 16, 0.25, 1) -- ainda no lugar, é um vidro: quase não se vê
		for n, piece in s.wedges do
			local cf: CFrame, size: Vector3 = piece[1], piece[2]
			-- uma face clara e outra escura, como um cristal; os grandes brilham menos: inteiros, eles pareceriam papel
			local spark = (if n % 2 == 1 then 0.34 else 0) + 0.66 * bright * math.min(1, 0.12 / (size.Y * size.Z))
			table.insert(out, { CFrame.new(fly.at) * fly.turn * CFrame.new(cf.Position * k) * cf.Rotation, Vector3.new(size.X, size.Y * k, size.Z * k), spark, body })
		end
	end
	return out
end

-- a luz que pisca em cima de alguns cacos enquanto eles voam: perto da pancada primeiro
function RobGlass.Glints(act: any, age: number, share: number?): { { any } }
	local out = {}
	if not act.Break or age < 0.03 then
		return out
	end
	local clock = RobGlass.Warp(act, age)
	if clock > 1.1 then
		return out
	end
	local shards = RobGlass.Web(act).shards
	for n = 1, math.ceil(GLINTS * (share or 1)) do
		local i = 1 + math.floor(hash(n, 71) * #shards)
		local fly = flight(act, i, shards[i], clock)
		local pulse = math.max(0, math.sin(age * (9 + 5 * hash(n, 72)) + 6.28 * hash(n, 73))) ^ 2
		if fly.free > 0 and pulse > 0.05 then
			table.insert(out, { fly.at, (0.5 + 0.7 * hash(n, 74)) * pulse, 0.5 * (hash(n, 75) - 0.5) + age * 1.2 })
		end
	end
	return out
end

---------------------------------------------------------------------
-- A estrela da pancada e os raios do troféu. No plano XY: a ponta de cada cunha fica no meio (raios) ou para fora (estrela)
---------------------------------------------------------------------

function RobGlass.Star(seed: number, age: number, power: number): { { any } }
	local out = {}
	if age < 0 or age >= RobGlass.StarTime then
		return out
	end
	local u = age / RobGlass.StarTime
	local grow = math.min(1, age / 0.035)
	for i = 1, 11 do
		local a = 2 * math.pi * (i + 0.7 * (hash(seed + i, 61) - 0.5)) / 11
		local long = power * (if i % 2 == 0 then 1.1 else 2) * (0.75 + 0.5 * hash(seed + i, 62)) * grow * (1 - u * u * 0.6)
		local from = 0.18 + 1.5 * power * u * u
		local dir = Vector3.new(math.cos(a), math.sin(a), 0)
		-- a cunha: +Y para a ponta (fora), fina no X
		table.insert(out, { CFrame.fromMatrix(dir * (from + long / 2), Vector3.zAxis, dir, Vector3.zAxis:Cross(dir)), Vector3.new(0.05, long, 0.3 * power * (1 - u)) })
	end
	return out
end

function RobGlass.Rays(now: number, size: number): { { any } }
	local out = {}
	for i = 1, 12 do
		local a = 2 * math.pi * i / 12 + now * 0.55
		local long = size * (if i % 2 == 0 then 1 else 0.72) * (1 + 0.06 * math.sin(now * 5 + i * 2.1))
		local dir = Vector3.new(math.cos(a), math.sin(a), 0)
		-- a ponta no meio: +Y para dentro
		table.insert(out, { CFrame.fromMatrix(dir * long / 2, Vector3.zAxis, -dir, Vector3.zAxis:Cross(-dir)), Vector3.new(0.04, long, long * 0.2) })
	end
	return out
end

return RobGlass
