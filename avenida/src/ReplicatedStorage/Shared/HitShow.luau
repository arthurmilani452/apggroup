--[[
	HitShow (ModuleScript em ReplicatedStorage.Shared): o desenho animado dos golpes em números. Diz, a cada instante, que peças aparecem, onde, de que
	tamanho e com quanta transparência; não cria nada. Quem desenha é o HitPieces (na tela do jogador) e o filme de estudo (tools/preview): os dois
	leem daqui, então o que se vê no filme é o que o jogo pede.
	  • HitShow.Swing(golpe, relógio, parado?, leve?)   a lua que nasce na arma, o anel e a poeira do pé. No quadro da raiz de quem bate
	  • HitShow.Hit(arma, especial, e, chão, leve?)     a estrela (ou os raios) do acerto e o risco de poeira. No quadro da pancada: -Z é para onde ela vai
	  • HitShow.Knock(arma, t, leve?)                   o que acompanha o nocaute. No quadro de quem cai: -Z é quem bateu; On = "Head" é no quadro da cabeça
	  • HitShow.Look(arma, t)                           a cara do corpo no nocaute: { Flash, Dark, Bones } (clarão, chamuscado, esqueletinho)
	  • HitShow.Fly(arma, u, t, distância, leve?)       o que voa das três de zoeira (a rede que abre girando, as bolas de espuma, o maço). No quadro do tiro: a origem é
	                                                    o cano e -Z é o alvo; u = quanto do caminho (0 a 1), t = segundos desde que saiu
	  • HitShow.Land(arma, t, leve?, chão?)             o estouro de onde ela chegou (as notas que voam e caem). No quadro da pancada; nil depois que acabou
	  • HitShow.Net(t, falta, leve?)                    a rede nas pernas de quem ficou preso. No quadro da raiz dele; falta = segundos até soltar
	  • HitShow.Foam(t, leve?)                          a espuma grudada em quem levou o jato (On = "Head" e "Chest"); nil depois que escorreu
	  • HitShow.Stretch(golpe, relógio)                 quanto a arma estica no meio do golpe (1 = nada)
	  • HitShow.Cap(t, tempo, altura)                   o boné no ar: { quanto do caminho, altura, giro } (0 e 1 = na cabeça)
	Peça = { Name, CF, Size, Alpha, Face?, On?, Color?, Flap? }. Name é um modelo do Blender (GolpesPecas.py), com Size em escala, ou "Ball"/"Block" em studs.
	Face = de frente para a câmera; On = "Chest" (o peito), "Muzzle" (a ponta da arma), "Head" ou "Halo" (em volta da cabeça, sem girar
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
	RedeVoando = Vector3.zero, -- (os quatro das armas de zoeira: o meio de cada um entra aqui com o modelo)
	RedePreso = Vector3.zero,
	BolaEspuma = Vector3.zero,
	MacoGrana = Vector3.zero,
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
local STAR: { [string]: { number } } = { Soco = { 0.58 }, Chinelo = { 0.52 }, TacoMadeira = { 0.7 }, PeDeCabra = { 0.62 }, Estilingue = { 0.46 }, TacoAluminio = { 0.84 }, Pistola = { 0.42, 3 },
	LancaRede = { 0.36 }, EscopetaEspuma = { 0.6 }, BazucaGrana = { 0.7 } }
-- as de cano: o estalo é na ponta, e elas não espicham
local GUNS = { Estilingue = 0.32, Pistola = 0.46, LancaRede = 0.4, EscopetaEspuma = 0.7, BazucaGrana = 0.8 }
HitShow.Guns = GUNS
local FOAM, FOAM2 = { 250, 249, 255 }, { 214, 226, 250 }
local CASH, CASH2, BAND = { 132, 216, 128 }, { 74, 176, 92 }, { 250, 236, 176 }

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
	local spark = GUNS[weapon]
	if spark then -- o estalo na ponta
		local e = clock - hit
		if e >= 0 and e < 0.1 and weapon ~= "EscopetaEspuma" then
			local s = spark * pop(e, 0.04) * (1 - smooth((e - 0.05) / 0.05))
			put(list, "EstrelaPancada", CFrame.Angles(0, 0, e * 9), s, 0, { Face = true, On = "Muzzle" })
		end
		if weapon == "EscopetaEspuma" and e >= 0 and e < 0.34 then -- o espirro de espuma em volta do bico
			for i = 1, 5 do
				local a = i * 2.4
				local go = (0.5 + 0.7 * dice(i, 4)) * out2(e / 0.3)
				put(list, "Ball", CFrame.new(math.cos(a) * go, math.sin(a) * go * 0.8 - e * e * 5, 0), Vector3.one * (0.34 + 0.3 * dice(i, 8)) * pop(e, 0.06) * (1 - smooth((e - 0.2) / 0.14)), 0, { On = "Muzzle", Color = if i % 2 == 0 then FOAM else FOAM2 })
			end
		elseif weapon ~= "Estilingue" and weapon ~= "Pistola" and e >= 0.03 and e < 0.42 then -- a fumacinha redonda que sai do cano
			for i = 1, if weapon == "BazucaGrana" then 4 else 2 do
				local a = i * 2.1
				local u = (e - 0.03) / 0.39
				put(list, "PoeiraRedonda", CFrame.new(math.cos(a) * 0.5 * u, 0.9 * u + 0.2 * math.sin(a), 0.3 * math.sin(a)), (if weapon == "BazucaGrana" then 0.7 else 0.42) * (0.5 + u) * (1 - 0.6 * smooth((u - 0.5) / 0.5)), smooth((u - 0.4) / 0.6), { On = "Muzzle" })
			end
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
	if not hit or not move.Weapon or GUNS[move.Weapon] then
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

---------------------------------------------------------------------
-- As três de zoeira: o que voa, o estouro, a rede nas pernas e a espuma grudada
---------------------------------------------------------------------

function HitShow.Fly(weapon: string, u: number, t: number, far: number, light: boolean?): { Piece }
	local list: { Piece } = {}
	local tall = far * (if weapon == "BazucaGrana" then 0.08 elseif weapon == "LancaRede" then 0.06 else 0.02)
	local function at(v: number): Vector3
		return Vector3.new(0, tall * 4 * v * (1 - v), -far * v)
	end
	if weapon == "LancaRede" then -- sai embolada, abre girando e chega do tamanho da pessoa
		local open = 0.3 + 0.9 * out2(u * 1.5)
		put(list, "RedeVoando", CFrame.new(at(u)) * CFrame.Angles(rad(8) * math.sin(t * 14), rad(8) * math.cos(t * 14), t * 11), Vector3.new(open, open, 1), 0)
		if not light then -- os pesos puxam um rabo de poeirinha
			for i = 1, 3 do
				local v = u - i * 0.07
				if v > 0 then
					put(list, "PoeiraRedonda", CFrame.new(at(v)), 0.3 * (1 - i * 0.22), 0.45)
				end
			end
		end
	elseif weapon == "EscopetaEspuma" then -- um cacho de bolas que vai abrindo
		for i = 1, if light then 4 else 13 do
			local a, wide = i * 2.4, far * (0.05 + 0.22 * dice(i, 2)) * u
			local late = math.clamp(u * (1.15 - 0.62 * dice(i, 5)), 0, 1)
			local s = (0.44 + 0.5 * dice(i, 9)) * (0.6 + 0.9 * u)
			put(list, if i % 3 == 0 then "Ball" else "BolaEspuma", CFrame.new(at(late) + Vector3.new(math.cos(a) * wide, math.sin(a) * wide * 0.5, 0)) * CFrame.Angles(t * 6 + i, i, 0), if i % 3 == 0 then Vector3.one * s else s * 0.9, 0, if i % 3 == 0 then { Color = FOAM } else nil)
		end
	elseif weapon == "BazucaGrana" then -- o maço dando cambalhota, soltando uma nota ou outra
		put(list, "MacoGrana", CFrame.new(at(u)) * CFrame.Angles(-t * 13, t * 3, 0), pop(t, 0.08), 0)
		for i = 1, if light then 0 else 5 do
			local v = u - i * 0.09
			if v > 0 then
				local fall = i * 0.09
				put(list, "Block", CFrame.new(at(v) + Vector3.new(0.5 * math.sin(i * 3.1), -fall * 3, 0)) * CFrame.Angles(t * 8 + i, i * 1.7, t * 5), Vector3.new(0.7, 0.06, 0.38), 0, { Color = if i % 2 == 0 then CASH else CASH2 })
			end
		end
	end
	return list
end

-- quanto dura o estouro de cada uma (s)
HitShow.LandTime = { BazucaGrana = 1.25 } :: { [string]: number }
function HitShow.Land(weapon: string, t: number, light: boolean?, floor: number?): { Piece }?
	local long = HitShow.LandTime[weapon]
	if not long or t >= long then
		return nil
	end
	local list: { Piece } = {}
	if t < 0.24 then
		local shut = smooth((t - 0.13) / 0.11)
		put(list, "EstrelaPancada", CFrame.Angles(0, 0, t * 5), 1.35 * pop(t, 0.06) * (1 - 0.6 * shut), shut, { Face = true })
	end
	if t >= 0.04 and t < 0.5 and not light then -- a nuvem redonda
		for i = 1, 5 do
			local a, u = i * 1.26, (t - 0.04) / 0.46
			local go = 2.6 * out2(u) * (0.7 + 0.4 * dice(i, 3))
			put(list, "PoeiraRedonda", CFrame.new(math.cos(a) * go, 0.4 + 0.8 * u + 0.5 * math.sin(i * 2), math.sin(a) * go), (0.75 + 0.35 * dice(i, 6)) * (1 - 0.7 * smooth((u - 0.5) / 0.5)), smooth((u - 0.45) / 0.55))
		end
	end
	for i = 1, if light then 7 else 20 do -- as notas: sobem de uma vez e descem balançando
		local a = i * 2.39996
		local speed, high = 3.2 + 4.5 * dice(i, 1), 5 + 4.5 * dice(i, 2)
		local rise = out2(t / 0.42)
		local x = speed * (1 - math.exp(-t * 3.2)) / 1.4
		local y = high * 0.55 * rise - (if t > 0.3 then 4.6 * (t - 0.3) else 0) + 0.12 * math.sin(t * 9 + i)
		local sway = 0.5 * math.sin(t * 6 + i * 1.3)
		put(list, "Block", CFrame.new(math.cos(a) * x + sway, math.max(floor or -2.4, y), math.sin(a) * x) * CFrame.Angles(0.5 * math.sin(t * 7 + i), a + t * 2, 0.8 * math.sin(t * 5 + i * 2)), Vector3.new(0.95, 0.06, 0.52) * (1 - 0.9 * smooth((t - long + 0.25) / 0.25)), 0,
			{ Color = if i % 5 == 0 then BAND elseif i % 2 == 0 then CASH else CASH2 })
	end
	return list
end

-- em volta das coxas e das canelas. Fecha de uma vez, aperta a cada pulinho e, no fim, abre e cai no chão
function HitShow.Net(t: number, left: number, light: boolean?): { Piece }
	local list: { Piece } = {}
	local shut = pop(t, 0.12)
	local loose = 1 - smooth(left / 0.16)
	local beat = 0.05 * math.sin(t * 20)
	put(list, "RedePreso", CFrame.new(0, -1.95 - 0.9 * loose, 0) * CFrame.Angles(0, 0.3 * math.sin(t * 6), 0), Vector3.new(shut * (1 + beat + 0.7 * loose), shut * (1 - beat - 0.75 * loose), shut * (1 + beat + 0.7 * loose)), loose * 0.7)
	if not light then
		dust(list, Vector3.new(0, FLOOR, 0), t, 4, 0.5, 1.3, 0.34)
	end
	return list
end

HitShow.FoamTime = 1.5
local BLOBS = { -- onde cada bola gruda: { em quem, x, y, z, tamanho }
	{ "Head", 0.26, 0.24, -0.5, 0.5 }, { "Head", -0.3, -0.06, -0.52, 0.46 }, { "Head", 0.06, -0.36, -0.5, 0.6 }, { "Head", 0, 0.6, -0.08, 0.7 },
	{ "Chest", 0.4, 0.5, -0.5, 0.7 }, { "Chest", -0.42, 0.24, -0.5, 0.64 }, { "Chest", 0.02, -0.1, -0.52, 0.76 }, { "Chest", 0.7, 0.05, -0.2, 0.5 }, { "Chest", -0.78, 0.6, -0.14, 0.56 },
}
function HitShow.Foam(t: number, light: boolean?): { Piece }?
	if t >= HitShow.FoamTime then
		return nil
	end
	local list: { Piece } = {}
	for i, b in BLOBS do
		if not light or i % 2 == 1 then
			local born = 0.02 * i
			local slip = 0.9 * smooth((t - 0.55 - 0.05 * i) / 0.8) -- escorre
			local s = b[5] * 1.35 * pop(t - born, 0.12) * (1 - smooth((t - 1.05 - 0.04 * i) / 0.3))
			if t > born and s > 0.02 then
				put(list, "Ball", CFrame.new(b[2], b[3] - slip, b[4]), Vector3.new(s, s * (1 + 0.4 * slip), s * 0.8), 0, { On = b[1], Color = if i % 3 == 0 then FOAM2 else FOAM })
			end
		end
	end
	return list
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
	elseif weapon == "LancaRede" then -- o pacote que rola
		local fall = smooth((t - 0.6) / 0.28)
		if t < 1.78 then -- a rede vai com o corpo: em pé, tombando de lado e rolando deitada
			local roll = 2.5 * (if t < 1.28 then out2((t - 1.02) / 0.26) elseif t < 1.36 then 1 else 1 - smooth((t - 1.36) / 0.32))
			local turn = math.pi * 2 * (if t < 1.28 then out2((t - 1.02) / 0.26) elseif t < 1.36 then 1 else 1 - smooth((t - 1.36) / 0.32))
			local s = 1.12 * pop(t, 0.12) * (1 + 0.04 * math.sin(t * 24))
			put(list, "RedePreso", CFrame.new(0.2 + 1.6 * fall, -1.1 - 1.15 * fall, math.max(0, roll)) * CFrame.Angles(math.max(0, turn), 0, -math.pi / 2 * fall), Vector3.new(s, s * 1.5, s), 0)
		elseif t < 2.05 then -- arrebentou: os pedaços voam
			for i = 1, 6 do
				local a, e = i * 1.05, t - 1.78
				put(list, "Block", CFrame.new(1 + math.cos(a) * 6 * e, -1.6 + 4 * e - 9 * e * e, math.sin(a) * 6 * e) * CFrame.Angles(e * 14, a, e * 9), Vector3.new(0.5, 0.07, 0.07), smooth(e / 0.27), { Color = if i % 2 == 0 then { 243, 235, 220 } else { 255, 138, 43 } })
			end
		end
		dust(list, ground + Vector3.new(1.6, 0, 0), t - 0.87, 6, 0.85, 2.2, 0.45)
		dust(list, ground + Vector3.new(1.6, 0, 1.4), t - 1.1, 4, 0.6, 1.6, 0.4)
		halo(list, "EstrelaPancada", 3, t, 1.85, 2.28, 1.05, 0.8, 0.26, 5)
	elseif weapon == "EscopetaEspuma" then -- o tobogã de espuma: um rastro branco no chão e a barba que fica
		for i = 1, if light then 4 else 9 do
			local born = 0.3 + i * 0.05
			local e = t - born
			if e >= 0 and t < 2.0 then
				local z = 2.1 + 2.5 * out2((born - 0.34) / 0.66)
				put(list, "Ball", CFrame.new((dice(i, 2) - 0.5) * 1.6, FLOOR + 0.12, z), Vector3.new(1.1 + 0.6 * dice(i, 6), 0.42, 1 + 0.5 * dice(i, 4)) * pop(e, 0.14) * (1 - smooth((t - 1.7) / 0.3)), 0, { Color = if i % 3 == 0 then FOAM2 else FOAM })
			end
		end
		if not light and t > 0.36 and t < 1.1 then -- a espuma que espirra da roda
			for i = 1, 5 do
				local a, u = t * 15 + i * 1.26, (t * 3 + i * 0.2) % 1
				put(list, "Ball", CFrame.new(math.cos(a) * (0.8 + 1.4 * u), -2.4 + 1.6 * u * (1 - u), 2.1 + 2.5 * out2((t - 0.34) / 0.66) + math.sin(a) * (0.8 + 1.4 * u)), Vector3.one * 0.42 * (1 - u), 0, { Color = FOAM })
			end
		end
		local beard = pop(t - 0.05, 0.14) * (1 - smooth((t - 1.95) / 0.3))
		if t > 0.05 and t < 2.25 then
			for i, b in { { 0, -0.42, -0.5, 0.62 }, { 0.3, -0.24, -0.46, 0.42 }, { -0.3, -0.24, -0.46, 0.42 }, { 0, 0.62, 0, 0.8 }, { 0.2, 0.9, 0.06, 0.46 } } do
				put(list, "Ball", CFrame.new(b[1], b[2], b[3]), Vector3.one * b[4] * beard, 0, { On = "Head", Color = if i == 2 then FOAM2 else FOAM })
			end
		end
		dust(list, ground + Vector3.new(0, 0, 3.4), t - 1.64, 4, 0.7, 1.7, 0.4)
		halo(list, "EstrelaPancada", 3, t, 1.7, 2.3, 1.05, 0.95, 0.26, 5)
	elseif weapon == "BazucaGrana" then -- a chuva de notas
		ring(list, ground + Vector3.new(0, 0.05, 0), t - 0.05, 5.4, 0.42, 1.8)
		dust(list, ground, t - 0.05, 6, 1, 2.6, 0.5)
		for i = 1, if light then 7 else 18 do -- descem em volta de onde ele cai, balançando
			local a, r = i * 2.39996, 0.8 + 3.2 * math.sqrt(dice(i, 1))
			local start = 0.25 + 0.75 * dice(i, 2)
			local e = t - start
			if e >= 0 and t < 2.3 then
				local y = math.max(FLOOR + 0.06, 6.2 - 5.2 * e)
				local lying = y <= FLOOR + 0.07
				put(list, "Block", CFrame.new(math.cos(a) * r + (if lying then 0 else 0.6 * math.sin(e * 5 + i)), y, 2.2 + math.sin(a) * r) * CFrame.Angles(if lying then 0 else 0.7 * math.sin(e * 6 + i), a, if lying then 0 else 0.8 * math.cos(e * 5 + i)),
					Vector3.new(0.95, 0.06, 0.52) * smooth(e / 0.1) * (1 - smooth((t - 2.05) / 0.25)), 0, { Color = if i % 6 == 0 then BAND elseif i % 2 == 0 then CASH else CASH2 })
			end
		end
		if t > 1.12 and t < 1.6 then -- e a que cai na cara
			put(list, "Block", CFrame.new(0, 0.05, -0.64 - 0.8 * (1 - smooth((t - 1.12) / 0.16))) * CFrame.Angles(rad(90), 0, rad(12)), Vector3.new(1, 0.05, 0.56), 0, { On = "Head", Color = CASH })
		end
		dust(list, ground + Vector3.new(0, 0, 2.2), t - 0.83, 7, 1, 2.6, 0.48)
		halo(list, "EstrelaPancada", 3, t, 1.76, 2.36, 1.05, 0.9, 0.26, 5)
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
HitShow.Thumps = { Soco = { 1.04 }, Chinelo = { 0.66, 0.86 }, TacoMadeira = { 0.66, 1.08 }, PeDeCabra = { 0.54, 1.36 }, Estilingue = { 1.62 }, TacoAluminio = { 0.13, 1.76 }, Pistola = { 1.38 },
	LancaRede = { 0.38, 0.88, 1.36 }, EscopetaEspuma = { 0.34, 1.64 }, BazucaGrana = { 0.84, 1.03 } } :: { [string]: { number } }
-- o segundo em que o corpo já está no chão e ainda não se levantou: o boneco do Blender (que fica sentado, tonto, e só depois levanta) sai do nocaute daqui
HitShow.Floor = { Soco = 1.5, Chinelo = 1.45, TacoMadeira = 1.4, PeDeCabra = 1.86, Estilingue = 1.9, TacoAluminio = 1.8, Pistola = 1.92, LancaRede = 1.7, EscopetaEspuma = 1.66, BazucaGrana = 1.76 } :: { [string]: number }

function HitShow.Cap(t: number, time: number, tall: number): { number }
	local u = clamp(t / time)
	return { smooth(u), tall * 4 * u * (1 - u), math.pi * 2 * smooth(u) * (if time > 1 then 3 else 1) }
end

return HitShow
