--[[
	HitShow (ModuleScript em ReplicatedStorage.Shared): o desenho animado dos golpes em números. Diz, a cada instante, que peças aparecem, onde, de que
	tamanho e com quanta transparência; não cria nada. Quem desenha é o HitPieces (na tela do jogador) e o filme de estudo (tools/preview): os dois
	leem daqui, então o que se vê no filme é o que o jogo pede.
	  • HitShow.Swing(golpe, relógio, parado?, leve?)   a lua que nasce na arma, o anel e a poeira do pé. No quadro da raiz de quem bate
	  • HitShow.Hit(arma, especial, e, chão, leve?)     a estrela (ou os raios) do acerto e o risco de poeira. No quadro da pancada: -Z é para onde ela vai
	  • HitShow.Knock(arma, t, leve?)                   o que acompanha o nocaute. No quadro de quem cai: -Z é quem bateu; On = "Head" é no quadro da cabeça
	  • HitShow.Word(nocaute?, distância?)            onde fica a palavra (POU!, HOME RUN!), do ponto do acerto
	  • HitShow.Look(arma, t)                           a cara do corpo no nocaute: { Flash, Dark, Bones } (clarão, chamuscado, esqueletinho)
	  • HitShow.Stretch(golpe, relógio)                 quanto a arma estica no meio do golpe (1 = nada)
	  • HitShow.Cap(t, tempo, altura)                   o boné no ar: { quanto do caminho, altura, giro } (0 e 1 = na cabeça)
	Peça = { Name, CF, Size, Alpha, Face?, On?, Color?, Flap? }. Name é um modelo do Blender (GolpesPecas.py), com Size em escala, ou "Ball"/"Block" em studs.
	Face = de frente para a câmera; On = "Muzzle" (a ponta da arma), "Head" ou "Halo" (em volta da cabeça, sem girar
	com ela); Flap = quanto a asa do passarinho sobe (-1 a 1).
	Leve (gráficos baixos ou muita gente batendo): só a lua e a estrela.
]]
local WeaponMoves = require(script.Parent.WeaponMoves)

local HitShow = {}

export type Piece = { Name: string, CF: CFrame, Size: Vector3, Alpha: number, Face: boolean?, On: string?, Color: { number }?, Flap: number? }

local rad = math.rad
local INK, WHITE, SMOKE = { 40, 28, 56 }, { 255, 252, 240 }, { 92, 88, 104 }
local FLOOR = -3.19 -- o chão, da raiz do boneco padrão
local CHEST = Vector3.new(0, 0.45, 0) -- o golpe gira em volta do peito
local LEAN = rad(28) -- o tombo do giro deitado
local BEFORE, AFTER = 0.05, 0.17 -- a lua vive disto antes a isto depois da pancada (segundos)

-- o meio da caixa de cada modelo (o models.json): o Roblox põe a origem do modelo aí, e as contas daqui usam a origem do desenho
HitShow.Center = {
	LuaSoco = Vector3.new(1.372, 0, -0.551),
	LuaChinelo = Vector3.new(1.362, -0.048, -0.056),
	LuaTaco = Vector3.new(0.021, 0, -0.004),
	LuaPeDeCabra = Vector3.new(1.634, 0, -0.37),
	LuaAluminio = Vector3.new(1.915, 0, -0.159),
	EstrelaPancada = Vector3.new(0.07, 0.075, 0),
	AnelChao = Vector3.new(0.112, 0.349, -0.117),
	PoeiraRedonda = Vector3.new(0.009, 0.463, 0),
	RaioChoque = Vector3.new(0.061, -0.025, 0),
	PassarinhoTonto = Vector3.new(0, 0.1, 0.026),
	SolaCarimbo = Vector3.new(0.006, 0.005, 0),
} :: { [string]: Vector3 }

-- a lua de cada arma: o raio, a largura e o giro (graus) dela no desenho, onde fica a barriga e as duas cores. A versão de
-- reserva usa os mesmos números
HitShow.Moons = {
	Soco = { Name = "LuaSoco", R = 2.7, Wide = 1.25, Sweep = 128, Belly = 0.74, Main = { 255, 196, 44 }, Light = { 255, 246, 196 } },
	Chinelo = { Name = "LuaChinelo", R = 2.7, Wide = 0.86, Sweep = 158, Belly = 0.7, Main = { 96, 214, 84 }, Light = { 232, 255, 190 } },
	TacoMadeira = { Name = "LuaTaco", R = 3.5, Wide = 1.05, Sweep = 292, Belly = 0.78, Main = { 255, 150, 52 }, Light = { 255, 238, 176 } },
	PeDeCabra = { Name = "LuaPeDeCabra", R = 3.2, Wide = 1.0, Sweep = 132, Belly = 0.6, Main = { 240, 66, 60 }, Light = { 255, 214, 178 } },
	TacoAluminio = { Name = "LuaAluminio", R = 3.8, Wide = 1.7, Sweep = 138, Belly = 0.8, Main = { 120, 176, 226 }, Light = { 246, 252, 255 } },
} :: { [string]: any }

-- o acerto: o tamanho da estrela, e quantos raios no lugar dela (a Pistola)
local STAR: { [string]: { number } } = { Soco = { 0.58 }, Chinelo = { 0.52 }, TacoMadeira = { 0.7 }, PeDeCabra = { 0.62 }, Estilingue = { 0.46 }, TacoAluminio = { 0.84 }, Pistola = { 0.42, 3 } }

local function clamp(u: number): number
	return math.clamp(u, 0, 1)
end

local function smooth(u: number): number
	u = clamp(u)
	return u * u * (3 - 2 * u)
end

local function out2(u: number): number
	u = clamp(u)
	return 1 - (1 - u) * (1 - u)
end

-- nasce pequeno, passa do tamanho e assenta
local function pop(t: number, time: number): number
	local v = clamp(t / time) - 1
	return 0.35 + 0.65 * (1 + 2.7 * v * v * v + 1.7 * v * v)
end

-- o sorteio que é sempre o mesmo (a poeira nº i não pula de um quadro para o outro)
local function dice(i: number, k: number): number
	local v = math.sin(i * 12.9898 + k * 78.233) * 43758.5453
	return v - math.floor(v)
end

local function put(list: { Piece }, name: string, cf: CFrame, size: Vector3 | number, alpha: number, more: any?)
	if alpha >= 0.99 then
		return
	end
	local p: Piece = { Name = name, CF = cf, Size = if type(size) == "number" then Vector3.new(size, size, size) else size, Alpha = math.max(0, alpha) }
	for k, v in more or {} do
		(p :: any)[k] = v
	end
	table.insert(list, p)
end

-- poeira redonda abrindo em volta de um ponto do chão. e = segundos desde que levantou
local function dust(list: { Piece }, at: Vector3, e: number, count: number, size: number, reach: number, life: number, from: number?, arc: number?)
	if e < 0 or e >= life then
		return
	end
	local u = e / life
	for i = 1, count do
		local a = (from or 0) + (arc or math.pi * 2) * ((i - 0.5) / count + (dice(i, count) - 0.5) * 0.5 / count)
		local go = reach * out2(u) * (0.7 + 0.5 * dice(i, 3))
		local s = size * (0.55 + 0.6 * dice(i, 7)) * (0.4 + 0.6 * out2(u * 2.2)) * (1 - 0.75 * smooth((u - 0.55) / 0.45))
		put(list, "PoeiraRedonda", CFrame.new(at + Vector3.new(math.sin(a) * go, 0.18 * u * size, -math.cos(a) * go)) * CFrame.Angles(0, i * 2.1, 0), s, smooth((u - 0.7) / 0.3) * 0.7)
	end
end

-- o anel que abre no chão até o raio `reach`
local function ring(list: { Piece }, at: Vector3, e: number, reach: number, life: number, tall: number?)
	if e < 0 or e >= life then
		return
	end
	local u = e / life
	local s = math.max(0.2, reach / 1.25 * out2(u))
	put(list, "AnelChao", CFrame.new(at) * CFrame.Angles(0, u * 0.7, 0), Vector3.new(s, (tall or 1) * (1.3 - u), s), smooth((u - 0.45) / 0.55))
end

---------------------------------------------------------------------
-- O golpe
---------------------------------------------------------------------

type Arc = { From: number, To: number, R: number, Up: Vector3, Way: Vector3, List: { number } }
local arcs: { [string]: Arc } = {}
local STEP = 1 / 60

-- a lua gira em volta do peito, no plano em que a arma passa na hora da pancada, e a ponta dela segue a ponta da arma
local function arcOf(name: string, legs: boolean?): Arc
	local key = if legs then name .. "Legs" else name
	local done = arcs[key]
	if done then
		return done
	end
	local move = WeaponMoves.Moves[name]
	local tip = if move.Weapon then WeaponMoves.Kits[move.Weapon].Tip or 0 else 0
	local hit = move.Hit
	local at = WeaponMoves.Spot(name, tip, hit, legs)
	local way = at - CHEST
	local r = way.Magnitude
	-- o plano: a média do caminho da ponta em volta da pancada (um instante só entorta)
	local up, was = Vector3.zero, WeaponMoves.Spot(name, tip, hit - 0.09, legs) - CHEST
	for k = 1, 8 do
		local p = WeaponMoves.Spot(name, tip, hit - 0.09 + 0.02 * k, legs) - CHEST
		up += was:Cross(p)
		was = p
	end
	up = if up.Magnitude > 0.05 then up.Unit else Vector3.yAxis
	way = (way - up * way:Dot(up)).Unit
	-- giro deitado, visto de lado ou de trás, vira um risco: tomba a lua em volta da linha da pancada, com o lado direito (o da arma) mais baixo
	local flat = math.acos(math.clamp(math.abs(up.Y), 0, 1))
	if flat < LEAN then
		up = CFrame.fromAxisAngle(way, LEAN - flat) * up
	end
	local from, to = hit - BEFORE, hit + AFTER
	if move.Sweep then
		from, to = move.Sweep[1], move.Sweep[2] + 0.1
	end
	-- o ângulo da ponta em cada instante, contado da pancada (zero) para trás e para a frente: numa marretada a arma dá mais de meia volta em 0,05 s
	local count = math.ceil((to - from) / STEP)
	local list, middle = {}, math.clamp(math.floor((hit - from) / STEP + 0.5), 0, count)
	local function angle(k: number, last: number): number
		local p = WeaponMoves.Spot(name, tip, math.min(from + k * STEP, move.Length), legs) - CHEST
		p -= up * p:Dot(up)
		if p.Magnitude <= 0.4 then
			return last
		end
		local a = math.atan2(way:Cross(p):Dot(up), way:Dot(p))
		return a + math.pi * 2 * math.floor((last - a) / (math.pi * 2) + 0.5)
	end
	list[middle + 1] = angle(middle, 0)
	for k = middle + 1, count do -- a arma pode voltar; a lua só vai
		list[k + 1] = math.max(list[k], angle(k, list[k]))
	end
	for k = middle - 1, 0, -1 do
		list[k + 1] = math.min(list[k + 2], angle(k, list[k + 2]))
	end
	local arc = { From = from, To = to, R = math.clamp(r, 2.3, 3.9) + 0.15, Up = up, Way = way, List = list }
	arcs[key] = arc
	return arc
end
HitShow.Arc = arcOf

function HitShow.Swing(name: string, clock: number, legs: boolean?, light: boolean?): { Piece }
	local move = WeaponMoves.Moves[name]
	local weapon = if move.Weapon then move.Weapon else "Soco"
	local hit = move.Hit
	local list: { Piece } = {}
	local moon = HitShow.Moons[weapon]
	if moon then
		local arc = arcOf(name, legs)
		if clock >= arc.From and clock < arc.To then
			local u = (clock - arc.From) / (arc.To - arc.From)
			local k = (clock - arc.From) / STEP
			local i = math.floor(k)
			local a, b = arc.List[math.min(i + 1, #arc.List)], arc.List[math.min(i + 2, #arc.List)]
			local turn = a + (b - a) * (k - i)
			local head = CFrame.fromAxisAngle(arc.Up, turn) * arc.Way
			local at = CFrame.fromMatrix(CHEST, arc.Up:Cross(-head), arc.Up, -head)
			local s = arc.R / moon.R * (0.62 + 0.42 * out2(u / 0.22) + 0.06 * u)
			local thin = 1 - 0.85 * smooth((u - 0.42) / 0.58)
			local alpha = smooth((u - 0.5) / 0.5)
			put(list, moon.Name, at, Vector3.new(s, s * thin * (if move.Special then 1.2 else 1), s), alpha)
			if move.Special and not light then -- o especial deixa outra por dentro
				put(list, moon.Name, at * CFrame.Angles(0, -0.42, 0), Vector3.new(s * 0.72, s * 0.7 * thin, s * 0.72), 0.25 + 0.75 * alpha)
			end
		end
	end
	if light then
		return list
	end
	if weapon == "Estilingue" or weapon == "Pistola" then -- o estalo na ponta
		local e = clock - hit
		if e >= 0 and e < 0.1 then
			local s = (if weapon == "Pistola" then 0.46 else 0.32) * pop(e, 0.04) * (1 - smooth((e - 0.05) / 0.05))
			put(list, "EstrelaPancada", CFrame.Angles(0, 0, e * 9), s, 0, { Face = true, On = "Muzzle" })
		end
	end
	if move.Slam then -- a marretada
		local at = Vector3.new(0.2, FLOOR + 0.04, -4.4)
		ring(list, at, clock - hit, 4.6, 0.34, 1.5)
		dust(list, at, clock - hit, 5, 0.95, 2.6, 0.42)
	elseif move.Sweep then
		ring(list, Vector3.new(0, FLOOR + 0.04, 0), clock - hit, 7, 0.38, 1.3)
		dust(list, Vector3.new(0, FLOOR, 0), clock - hit, 4, 0.6, 1.9, 0.36)
	elseif legs then
		dust(list, Vector3.new(0.3, FLOOR, -0.7), clock - hit + 0.02, if move.Special then 4 else 2, if move.Special then 0.7 else 0.5, 1.2, 0.32, rad(60), rad(240))
	end
	return list
end

-- a arma espicha na direção dela no meio do golpe: uns 30% na pancada, e volta
function HitShow.Stretch(name: string, clock: number): number
	local move = WeaponMoves.Moves[name]
	local hit = move.Hit
	if not hit or not move.Weapon or move.Weapon == "Pistola" or move.Weapon == "Estilingue" then
		return 1
	end
	local from, to = hit - 0.05, hit + 0.02
	if move.Sweep then
		from, to = move.Sweep[1], move.Sweep[2]
	end
	return 1 + 0.32 * smooth((clock - from) / 0.05) * (1 - smooth((clock - to) / 0.09))
end

---------------------------------------------------------------------
-- O acerto
---------------------------------------------------------------------

function HitShow.Hit(weapon: string, special: boolean?, e: number, floor: number, light: boolean?): { Piece }
	local list: { Piece } = {}
	local look = STAR[weapon]
	local life = if special then 0.24 else 0.19
	if e >= 0 and e < life then
		local shut = smooth((e - life * 0.55) / (life * 0.45))
		local s = look[1] * (if special then 1.3 else 1) * pop(e, 0.05) * (1 - 0.7 * shut)
		for i = 1, look[2] or 1 do
			local turn = if look[2] then rad(120 * i + 14 * math.floor(e / 0.04)) else rad(-10 + 60 * e)
			local at = if look[2] then CFrame.Angles(0, 0, turn) * CFrame.new(0, 0.62, 0) else CFrame.Angles(0, 0, turn)
			put(list, if look[2] then "RaioChoque" else "EstrelaPancada", at, s, shut, { Face = true })
		end
	end
	if not light then -- os pés riscando o chão para trás
		dust(list, Vector3.new(0, floor, -0.5 - 0.9 * out2(e / 0.3)), e - 0.05, if special then 3 else 2, 0.5, 0.7, 0.34, rad(-70), rad(140))
	end
	return list
end

-- onde fica a palavra, do ponto do acerto, no quadro da pancada (x para a direita de quem bate, y para cima, -Z para a frente): sempre do lado de fora.
-- No acerto, para lá de quem apanhou; no nocaute, do lado de quem bateu (a vítima precisa do lugar para voar). far = a distância entre os dois
function HitShow.Word(knock: boolean?, far: number?): Vector3
	return if knock then Vector3.new(1.4, 3.35, math.clamp((far or 3) - 0.6, 1.2, 4.2)) else Vector3.new(1.1, 2.3, -1.8)
end

---------------------------------------------------------------------
-- O nocaute
---------------------------------------------------------------------

-- estrelinhas (ou passarinhos) rodando em volta da cabeça
local function halo(list: { Piece }, name: string, count: number, t: number, from: number, to: number, r: number, y: number, size: number, speed: number)
	if t < from or t >= to then
		return
	end
	local k = smooth((t - from) / 0.12) * (1 - smooth((t - to + 0.15) / 0.15))
	for i = 1, count do
		local a = t * speed + math.pi * 2 * i / count
		local at = Vector3.new(math.cos(a) * r, y + 0.12 * math.sin(a * 2 + i), math.sin(a) * r)
		if name == "PassarinhoTonto" then -- voa para a frente dele, batendo as asas (o Flap)
			put(list, name, CFrame.lookAt(at, at + Vector3.new(-math.sin(a), 0.1, math.cos(a))), size * k, 0, { On = "Halo", Flap = 0.9 * math.sin(t * 46 + i) })
		else
			put(list, name, CFrame.new(at) * CFrame.Angles(0, 0, a * 2), size * k, 0, { On = "Halo", Face = true })
		end
	end
end

function HitShow.Knock(weapon: string, t: number, light: boolean?): { Piece }
	local list: { Piece } = {}
	local ground = Vector3.new(0, FLOOR, 0)
	if weapon == "Soco" then -- o pião
		if t >= 0.1 and t < 0.92 then
			local u = (t - 0.1) / 0.82
			local s = 0.62 + 0.12 * math.sin(t * 20)
			put(list, "LuaSoco", CFrame.new(0, 0.5, 0.2) * CFrame.Angles(rad(6), t * 24, 0), Vector3.new(s, s * 0.8, s), 0.1 + 0.9 * smooth((u - 0.7) / 0.3))
			if not light then
				put(list, "LuaSoco", CFrame.new(0, -1.7, 0.2) * CFrame.Angles(0, t * 24 + 2.6, 0), Vector3.new(s * 0.72, s * 0.6, s * 0.72), 0.2 + 0.8 * smooth((u - 0.6) / 0.4))
			end
		end
		dust(list, ground, t - 0.08, 3, 0.5, 1.1, 0.4)
		dust(list, ground + Vector3.new(0, 0, 1.1), t - 1.02, 5, 0.75, 1.9, 0.42)
		halo(list, "EstrelaPancada", 4, t, 1.08, 2.0, 1.15, 0.95, 0.27, 5)
	elseif weapon == "Chinelo" then -- a tábua, com a sola na cara
		if t < 1.75 then
			local s = pop(t, 0.09)
			put(list, "SolaCarimbo", CFrame.new(0, 0.02, -0.64) * CFrame.Angles(0, 0, rad(-14)), Vector3.new(0.78 * s, 0.72 * s, 1), smooth((t - 1.5) / 0.25), { On = "Head" })
		end
		ring(list, ground + Vector3.new(0, 0.04, 2.6), t - 0.65, 2.7, 0.32, 0.9)
		dust(list, ground + Vector3.new(0, 0, 2.4), t - 0.65, 6, 0.8, 2.4, 0.45)
		dust(list, ground + Vector3.new(0, 0, 2.4), t - 0.85, 3, 0.5, 1.6, 0.35)
	elseif weapon == "TacoMadeira" then -- HOME RUN
		dust(list, ground, t - 0.07, 4, 0.8, 1.5, 0.4)
		if t >= 0.12 and t < 0.66 then -- a fumacinha da subida
			for i = 1, 5 do
				local born = 0.1 + i * 0.075
				local e = t - born
				if e >= 0 and e < 0.32 then
					local v = clamp((born - 0.1) / 0.5)
					put(list, "PoeiraRedonda", CFrame.new(0, 5.2 * math.sin(v * math.pi * 0.92) * 0.95 - 0.6, 0.6 + v * 5), 0.62 * (1 - e / 0.32 * 0.7), smooth(e / 0.32) * 0.8)
				end
			end
		end
		ring(list, ground + Vector3.new(0, 0.04, 5.8), t - 0.65, 2.8, 0.34, 1.2)
		dust(list, ground + Vector3.new(0, 0, 5.8), t - 0.65, 6, 0.95, 2.4, 0.45)
		ring(list, ground + Vector3.new(0, 0.04, 2.75), t - 1.07, 2.1, 0.3, 0.9)
		dust(list, ground + Vector3.new(0, 0, 2.75), t - 1.07, 4, 0.7, 1.8, 0.4)
		halo(list, "EstrelaPancada", 3, t, 1.25, 1.95, 1.0, 0.75, 0.25, 5)
	elseif weapon == "PeDeCabra" then -- a fisgada
		dust(list, ground, t - 0.05, 3, 0.6, 1.2, 0.36)
		ring(list, ground + Vector3.new(0, 0.04, -1.5), t - 0.53, 2.9, 0.34, 1.4)
		dust(list, ground + Vector3.new(0, 0, -1.5), t - 0.53, 6, 0.9, 2.2, 0.45)
		dust(list, ground + Vector3.new(0, 0, 1), t - 1.35, 4, 0.65, 1.7, 0.4)
		if t >= 0.6 and t < 1.2 then -- estrelas saindo do pé, que está em cima
			for i = 1, 3 do
				local a = t * 6 + math.pi * 2 * i / 3
				local k = smooth((t - 0.6) / 0.1) * (1 - smooth((t - 1.05) / 0.15))
				put(list, "EstrelaPancada", CFrame.new(math.cos(a) * 1.1, 2.3, -1.5 + math.sin(a) * 1.1) * CFrame.Angles(0, 0, a), 0.27 * k, 0, { Face = true })
			end
		end
	elseif weapon == "Estilingue" then -- zonzo
		if t < 2.05 then
			local k = pop(t, 0.12) * (1 - smooth((t - 1.9) / 0.15))
			for side = -1, 1, 2 do
				put(list, "Ball", CFrame.new(side * 0.25, 0.12, -0.56), Vector3.new(0.46, 0.5, 0.2) * k, 0, { On = "Head", Color = WHITE })
				local a = t * 15 * side
				put(list, "Ball", CFrame.new(side * 0.25 + math.cos(a) * 0.11, 0.12 + math.sin(a) * 0.12, -0.65), Vector3.new(0.17, 0.17, 0.1) * k, 0, { On = "Head", Color = INK })
			end
		end
		halo(list, "PassarinhoTonto", if light then 1 else 3, t, 0.16, 2.1, 1.35, 1.05, 0.72, 4.4)
		dust(list, ground + Vector3.new(1.2, 0, 2), t - 1.6, 5, 0.75, 2.1, 0.45)
	elseif weapon == "TacoAluminio" then -- o prego
		ring(list, ground + Vector3.new(0, 0.05, 0), t - 0.1, 5.2, 0.42, 2)
		dust(list, ground, t - 0.1, 7, 1.05, 2.5, 0.5)
		if t >= 0.12 and t < 1.6 then -- a terra levantada em volta do buraco
			for i = 1, 7 do
				local a = math.pi * 2 * i / 7
				local k = smooth((t - 0.1) / 0.07) * (1 - smooth((t - 1.5) / 0.1))
				put(list, "Block", CFrame.new(math.cos(a) * 1.35, FLOOR + 0.1, math.sin(a) * 1.35) * CFrame.Angles(0.5 * math.sin(a), -a, 0.7), Vector3.new(0.75, 0.42, 0.6) * k, 0, { Color = if i % 2 == 0 then { 196, 160, 116 } else { 226, 196, 150 } })
			end
		end
		halo(list, "EstrelaPancada", 4, t, 0.3, 1.24, 1.1, 0.95, 0.28, 5.5)
		dust(list, ground, t - 1.4, 5, 0.8, 1.9, 0.42)
		dust(list, ground, t - 1.75, 3, 0.55, 1.4, 0.34)
	elseif weapon == "Pistola" then -- o choque
		if t < 0.62 then
			local beat = math.floor(t / 0.05)
			for i = 1, if light then 1 else 3 do
				local a = math.pi * 2 * (i / 3 + dice(beat, i) * 0.3) + beat
				put(list, "RaioChoque", CFrame.new(math.cos(a) * 1.35, -0.6 + 2 * dice(beat, i + 5), math.sin(a) * 1.35) * CFrame.Angles(0, 0, rad(-40 + 80 * dice(beat, i + 9))), 0.42 + 0.24 * dice(beat, i + 2), 0, { Face = true })
			end
		end
		for i = 1, if light then 2 else 6 do -- a fumacinha sai da cabeça
			local e = t - 0.66 - i * 0.13
			if e >= 0 and e < 0.6 then
				put(list, "Ball", CFrame.new((dice(i, 1) - 0.5) * 0.7 + 0.15 * math.sin(e * 9 + i), 0.55 + 1.7 * e, (dice(i, 2) - 0.5) * 0.6), Vector3.new(1, 1, 1) * (0.28 + 0.75 * e), 0.15 + 0.85 * smooth(e / 0.6), { On = "Halo", Color = SMOKE })
			end
		end
		dust(list, ground + Vector3.new(0, 0, -2.6), t - 1.37, 5, 0.75, 2.2, 0.42)
	end
	return list
end

function HitShow.Look(weapon: string, t: number): { Flash: number, Dark: number, Bones: boolean }
	local look = { Flash = if t < 0.06 then 1 - t / 0.09 else 0, Dark = 0, Bones = false }
	if weapon == "Pistola" and t >= 0.05 then
		if t < 0.6 then
			look.Bones = math.floor((t - 0.05) / 0.07) % 2 == 0
			look.Dark = if look.Bones then 1 else 0
			look.Flash = 0
		else
			look.Dark = 0.72 * (1 - smooth((t - 1.7) / 0.4))
		end
	end
	return look
end

-- os ossos do esqueletinho: { peça do R15, tamanho e lugar em partes do tamanho dela, forma }. Passam um tiquinho da pele: aparecem de qualquer lado
HitShow.Bones = {
	{ "Head", { 1.06, 1.02, 1.06 }, { 0, 0.02, 0 }, "Ball", WHITE },
	{ "Head", { 0.27, 0.3, 0.2 }, { -0.21, 0.06, -0.47 }, "Ball", INK },
	{ "Head", { 0.27, 0.3, 0.2 }, { 0.21, 0.06, -0.47 }, "Ball", INK },
	{ "Head", { 0.42, 0.07, 0.1 }, { 0, -0.26, -0.47 }, "Block", INK },
	{ "UpperTorso", { 0.16, 0.95, 1.1 }, { 0, 0, 0 }, "Block", WHITE },
	{ "UpperTorso", { 0.86, 0.13, 1.1 }, { 0, 0.26, 0 }, "Block", WHITE },
	{ "UpperTorso", { 0.8, 0.13, 1.1 }, { 0, 0, 0 }, "Block", WHITE },
	{ "UpperTorso", { 0.66, 0.13, 1.1 }, { 0, -0.26, 0 }, "Block", WHITE },
	{ "LowerTorso", { 0.62, 0.7, 1.12 }, { 0, 0, 0 }, "Block", WHITE },
	{ "RightUpperArm", { 0.3, 0.8, 1.08 }, { 0, 0, 0 }, "Block", WHITE },
	{ "RightUpperArm", { 1.08, 0.8, 0.3 }, { 0, 0, 0 }, "Block", WHITE },
	{ "RightLowerArm", { 0.3, 0.8, 1.08 }, { 0, 0, 0 }, "Block", WHITE },
	{ "RightLowerArm", { 1.08, 0.8, 0.3 }, { 0, 0, 0 }, "Block", WHITE },
	{ "LeftUpperArm", { 0.3, 0.8, 1.08 }, { 0, 0, 0 }, "Block", WHITE },
	{ "LeftUpperArm", { 1.08, 0.8, 0.3 }, { 0, 0, 0 }, "Block", WHITE },
	{ "LeftLowerArm", { 0.3, 0.8, 1.08 }, { 0, 0, 0 }, "Block", WHITE },
	{ "LeftLowerArm", { 1.08, 0.8, 0.3 }, { 0, 0, 0 }, "Block", WHITE },
	{ "RightUpperLeg", { 0.32, 0.8, 1.08 }, { 0, 0, 0 }, "Block", WHITE },
	{ "RightUpperLeg", { 1.08, 0.8, 0.32 }, { 0, 0, 0 }, "Block", WHITE },
	{ "RightLowerLeg", { 0.32, 0.8, 1.08 }, { 0, 0, 0 }, "Block", WHITE },
	{ "RightLowerLeg", { 1.08, 0.8, 0.32 }, { 0, 0, 0 }, "Block", WHITE },
	{ "LeftUpperLeg", { 0.32, 0.8, 1.08 }, { 0, 0, 0 }, "Block", WHITE },
	{ "LeftUpperLeg", { 1.08, 0.8, 0.32 }, { 0, 0, 0 }, "Block", WHITE },
	{ "LeftLowerLeg", { 0.32, 0.8, 1.08 }, { 0, 0, 0 }, "Block", WHITE },
	{ "LeftLowerLeg", { 1.08, 0.8, 0.32 }, { 0, 0, 0 }, "Block", WHITE },
} :: { any }

function HitShow.HasBones(weapon: string): boolean
	return weapon == "Pistola"
end

-- os segundos do nocaute em que o corpo bate no chão (o som)
HitShow.Thumps = { Soco = { 1.04 }, Chinelo = { 0.66, 0.86 }, TacoMadeira = { 0.66, 1.08 }, PeDeCabra = { 0.54, 1.36 }, Estilingue = { 1.62 }, TacoAluminio = { 0.13, 1.76 }, Pistola = { 1.38 } } :: { [string]: { number } }

function HitShow.Cap(t: number, time: number, tall: number): { number }
	local u = clamp(t / time)
	return { smooth(u), tall * 4 * u * (1 - u), math.pi * 2 * smooth(u) * (if time > 1 then 3 else 1) }
end

return HitShow
