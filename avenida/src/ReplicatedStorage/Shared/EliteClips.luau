--!strict
--[[
	EliteClips (ModuleScript em ReplicatedStorage > Shared): o jeito de cada segurança das lojas ricas se mexer (Config.EliteLook.People, pelo Id). Lógica pura
	(só números, testada no Lune), feita como o RivalClips: escreve os clipes no BodyClips, e quem toca é o BodyAnim. Um ID em Config.Animations com o mesmo
	nome ganha.
	  EliteClips.Register(clips, look)     cria em BodyClips.Clips os clipes de todo mundo: Eli<Id><tipo>. Os compridos só fazem as contas quando tocam (ClipRig.Lazy)
	  EliteClips.Name(id, kind)            o nome do clipe
	  EliteClips.Rate(person, kind, speed) a velocidade do clipe para o pé não patinar a `speed` studs/s (Walk e Run; os outros, 1)
	  EliteClips.Kinds                     os tipos: { Idle = true, ... }
	Os tipos: Idle (a mania dele, em laço), Walk (o passeio, de 5 a 12 studs/s), Run (a corrida, de 12 a 46), Alert (o susto, e aponta para a pessoa), SwingA e SwingB
	(os dois golpes: a arma chega na frente em menos de 0,1 s), Hit (levou uma), Fall (cai sentado e fica tonto), Up (levanta e bate a poeira), Tired (cansou) e
	Gloat (derrubou a pessoa).
	Fall espera no tonto (HoldFrom e HoldAt): BodyAnim.Play(model, nome, { seconds = EliteClips.FallTime + o tempo tonto }). O Up começa sentado, como o Fall acaba.
	As contas (o pé que não patina, a mão que chega, a arma virada para onde se quer) são do ClipRig. Tudo no tamanho de cada um (Scale): x para a direita dele, y
	para cima, -z para a frente, studs.
]]

local Rig = require(script.Parent.ClipRig)

local EliteClips = {}

type V = { number }
type Body = Rig.Body
type Fn = Rig.Fn
type Sit = Rig.Sit

local TAU = 2 * math.pi
local IDLE, MOVE, ACT, HURT = Rig.Idle, Rig.Move, Rig.Act, Rig.Hurt -- quem ganha quando dois tocam juntos
EliteClips.FallTime = Rig.FallTime
local smooth, during, track, turn, mul, on = Rig.smooth, Rig.during, Rig.track, Rig.turn, Rig.mul, Rig.on
local foot, stand, arm, hand, touch, head, hold, chest = Rig.foot, Rig.stand, Rig.arm, Rig.hand, Rig.touch, Rig.head, Rig.hold, Rig.chest
local gait, beats, blend = Rig.gait, Rig.beats, Rig.blend

---------------------------------------------------------------------
-- a arma na mão
---------------------------------------------------------------------

-- para onde a ponta da arma vai: tilt (0 = para cima, -90 = para a frente, 90 = para trás, 180 = para baixo), side (+ = para a esquerda dele) e spin (o giro
-- dela em volta dela mesma)
local function way(tilt: number, side: number?, spin: number?): V
	local m = turn({ tilt, 0, 0 })
	if spin then
		m = mul(m, turn({ 0, spin, 0 }))
	end
	return if side then mul(turn({ 0, side, 0 }), m) else m
end

local DOWN = { 0.7, -0.8, 0.35 } -- para onde o cotovelo aponta

-- a mão da arma num ponto do mundo
local function wield(b: Body, x: number, y: number, z: number, m: V, pole: V?)
	hold(b, "Right", x, y, z, pole or DOWN, m, b.tool)
end

-- a mão da arma indo com o tronco: o ponto e o giro são do boneco em pé
local function wear(b: Body, x: number, y: number, z: number, m: V, pole: V?)
	local r, o = chest(b)
	local p = on(r, { x, y, z })
	hold(b, "Right", p[1] + o[1], p[2] + o[2], p[3] + o[3], pole or DOWN, mul(r, m), b.tool)
end

-- a bandeja: a mão vai com o tronco, mas ela fica sempre deitada (a taça está grudada, e ele faz questão)
local function serve(b: Body, x: number, y: number, z: number, pole: V?)
	local r, o = chest(b)
	local p = on(r, { x, y, z })
	hold(b, "Right", p[1] + o[1], p[2] + o[2], p[3] + o[3], pole or { 0.6, -1, 0.2 }, turn({ 0, 0, 0 }), b.tool)
end

-- o caminho macio entre pontos: { { quando, { x, y, z } }, ... }
local function glide(u: number, points: { { any } }): V
	local last = points[1]
	for _, p in points do
		if u <= p[1] then
			local k, out = smooth((u - last[1]) / math.max(1e-6, p[1] - last[1])), {}
			for i, v in last[2] do
				out[i] = v + (p[2][i] - v) * k
			end
			return out
		end
		last = p
	end
	return last[2]
end

---------------------------------------------------------------------
-- o que os seis fazem do mesmo modo, cada um com os seus números
---------------------------------------------------------------------

type Style = { [string]: any }

--[[ O golpe: Rows = o que muda em cada instante (T, em segundos; o que falta fica como estava antes):
	Hand = a mão da arma (mundo); Way = para onde a arma aponta (tilt, side, spin); Waist, Neck, Root = como na pose; Left = a outra mão (vai com o tronco) ou, com
	Both, as duas na arma (a tantos studs uma da outra); Feet = { x e z do pé direito, x e z do esquerdo }; Up = quanto os pés saem do chão.
	A primeira linha já é a arma lá atrás e a segunda é ela na pessoa. ]]
local FIELDS = { "Hand", "Way", "Waist", "Neck", "Root", "Left", "Feet", "Up" }
local BLOW = 0.5
local function blow(g: any): Fn
	local rows, last = {}, {} :: any
	for i, row in g.Rows do
		local full: any = { T = row.T }
		for _, name in FIELDS do
			full[name] = row[name] or last[name]
		end
		rows[i], last = full, full
	end
	return function(b: Body, u: number)
		local function now(name: string): V
			local points = {}
			for i, row in rows do
				points[i] = { row.T, row[name] }
			end
			return glide(u * BLOW, points)
		end
		local h, w, f, up = now("Hand"), now("Way"), now("Feet"), now("Up")[1]
		b.pose.Root, b.pose.Waist, b.pose.Neck = now("Root"), now("Waist"), now("Neck")
		b.pose.Root[5] += up / b.tall
		foot(b, "Right", f[1], up, f[2], -34 * math.min(1, up * 3), 10)
		foot(b, "Left", -f[3], up, f[4], -34 * math.min(1, up * 3), 10)
		local m = if g.Level then turn({ 0, 0, 0 }) else way(w[1], w[2], w[3])
		wield(b, h[1], h[2], h[3], m, g.Pole)
		if g.Both then
			local d = on(m, { 0, g.Both, 0 })
			hand(b, "Left", -h[1] - d[1], h[2] + d[2], h[3] + d[3], { 1, -0.5, 0.2 })
		else
			local l = now("Left")
			touch(b, "Left", l[1], l[2], l[3], { 1, -0.6, 0.4 })
		end
	end
end
-- quando se tira cada quadro do golpe: juntinhos na pancada
local BEATS: V = { 0, 0.08, 0.16, 0.21, 0.26, 0.33, 0.4, 0.48, 0.56, 0.66, 0.77, 0.88, 1 }

--[[ O susto: dá um pulo no lugar, de braços para cima, cai e aponta para a pessoa. g: High = o pulo (studs do boneco padrão), Low = o quanto abaixa na queda, Lean = o
	tronco no fim, Finger = a altura do braço que aponta (graus), Weapon(b, up, k) = a arma (up = no alto do pulo; k = já apontando) ]]
local function startle(g: any): Fn
	return function(b: Body, u: number)
		local up = math.sin(math.pi * math.clamp((u - 0.05) / 0.45, 0, 1))
		local low = track(u, { { 0, 0.5 }, { 0.08, 0.8 }, { 0.2, 0 }, { 0.48, 0 }, { 0.58, 1 }, { 0.8, 0.35 }, { 1, 0.35 } })
		local k = smooth((u - 0.46) / 0.16)
		b.pose.Root = { 0, 0, 0, 0, g.High * up - g.Low * low, 0 }
		b.pose.Waist = { 10 * up + (g.Lean or -14) * k, -16 * k, 0 }
		b.pose.Neck = { 12 * up - 0.4 * (g.Lean or -14) * k, 16 * k, 0 }
		local x, y = (0.42 + 0.1 * up + 0.12 * k) * b.wide, (g.High * 1.05 * up) * b.tall
		foot(b, "Right", x, y, -b.toe + 0.22 * k, -34 * up, 12)
		foot(b, "Left", -x, y, -b.toe - 0.3 * k, -34 * up, 12)
		arm(b, "Left", { 150 * (1 - k) + (g.Finger or 86) * k, 34 * (1 - k) - 14 * k, 26 * (1 - k) + 6 * math.sin(math.pi * math.clamp((u - 0.62) / 0.3, 0, 1)) }, { 0, 0, 24 * (1 - k) })
		g.Weapon(b, up, k)
	end
end

--[[ Levou uma: dobra, vira a cara e o braço voa. g: Back = quanto vai para trás (graus), Fold = quanto a barriga dobra, Turn = para que lado a cara vira, Low = quanto
	abaixa, Face = a mão livre vai na cara (altura e z dela, no boneco em pé), Weapon(b, k) = a arma ]]
local function flinch(g: any): Fn
	return function(b: Body, u: number)
		local k = track(u, { { 0, 0.45 }, { 0.18, 1 }, { 0.5, 0.82 }, { 1, 0 } })
		b.pose.Root = { g.Back * k, 12 * k * g.Turn, -5 * k * g.Turn, 0, -g.Low * k - 0.03, 0.12 * k }
		b.pose.Waist = { -g.Fold * k - 3 * (1 - k), 14 * k * g.Turn, 6 * k * g.Turn }
		b.pose.Neck = { -8 * k, 30 * k * g.Turn, 15 * k * g.Turn }
		foot(b, "Right", 0.42 * b.wide, 0, -b.toe + 0.34 * k, -22 * k, 12)
		foot(b, "Left", -0.42 * b.wide - 0.06 * k, 0, -b.toe - 0.1 * k, 0, 12)
		head(b, "Left", 0.75 - 0.5 * k, g.Face[1] - 1.2 * (1 - k), g.Face[2], { 1, -0.6, 0 }, { 0, 0, 16 })
		g.Weapon(b, k)
	end
end

--[[ Cansou: dobrado, uma mão no joelho, bufando, e de vez em quando enxuga a testa. g: Fold = o tanto que dobra, Low = o tanto que abaixa, Puff = quantas bufadas,
	Knee e Brow = a mão livre no joelho (mundo) e na testa (boneco em pé), Weapon(b, p, w) = a arma (p = a bufada, w = enxugando) ]]
local function puff(g: any): Fn
	return function(b: Body, u: number)
		local p, w = math.sin(g.Puff * TAU * u), during(u, 0.4, 0.96, 0.2)
		b.pose.Root = { 0, 0, 1.5 * math.sin(TAU * u), 0, -g.Low - 0.03 * p, 0.14 }
		b.pose.Waist = { -g.Fold + 6 * p + 0.25 * g.Fold * w, 0, 0 }
		b.pose.Neck = { 0.35 * g.Fold - 9 * p + 8 * w, 0, 6 * math.sin(TAU * u) }
		stand(b, { 0.56 * b.wide, -b.toe * 0.8, 0, 18 })
		local n = g.Knee
		hand(b, "Left", n[1], n[2], n[3], { 1, 0.2, 0.3 })
		if w > 0 then
			local free = b.pose
			b.pose = table.clone(free)
			head(b, "Left", g.Brow[1] + 0.3 * math.sin(2 * TAU * u), g.Brow[2], g.Brow[3], { 1, -0.4, 0 }, { 0, 0, 20 })
			local wipe = b.pose
			b.pose = free
			blend(b, wipe, w)
		end
		g.Weapon(b, p, w)
	end
end

-- levanta e bate a poeira da roupa: Rise = a parte do clipe em que ele levanta; Dust = onde a mão livre bate (boneco em pé), uma vez em cada
local RISE = 0.54
local function rise(style: Style): Fn
	local up = Rig.getUp(style.Sit, style.Up, style.UpHop)
	return function(b: Body, u: number)
		up(b, math.min(1, u / RISE))
		local k = during(u, RISE - 0.06, 1.02, 0.12) * (1 - smooth((u - 0.94) / 0.06))
		if k > 0 then
			local free = b.pose
			b.pose = table.clone(free)
			local q = (u - RISE) / (1 - RISE)
			local d = glide(q, style.Dust)
			local slap = math.abs(math.sin(4 * math.pi * q))
			b.pose.Waist = { -20 + 5 * slap, 14, 0 }
			b.pose.Neck = { -14, 10, 0 }
			touch(b, "Left", d[1] + 0.3 * slap, d[2] + 0.12 * slap, d[3] - 0.36 * slap, { 1, -0.3, 0.3 }, { -20, 0, 0 })
			local dust = b.pose
			b.pose = free
			blend(b, dust, k)
		end
		style.Steady(b, u, "Up")
	end
end

---------------------------------------------------------------------
-- cada um do seu jeito. O trio do fliperama
---------------------------------------------------------------------

local STYLES: { [string]: Style } = {}
EliteClips.Styles = STYLES

-- PIXEL: comprido e curvado, joga em tudo. Ombro a 3,74 e cabeça a 4,86 do chão; o teclado tem 2,1 da mão até a ponta
STYLES.Eletronicos1 = {
	Sit = { Root = { 10, 0, 0, 0, -1.5, 0.3 }, Waist = { -10, 0, 0 }, R = { 0.45, 0.1, -1.9, 38, 14 }, L = { 0.62, 0.0, -1.3, 0, 20 }, Hands = { 0.85, 0.5, 0.8 } },
	-- o teclado no colo de quem está tonto (e o dedo ainda procura a tecla)
	Steady = function(b: Body, u: number, kind: string)
		local k = if kind == "Fall" then smooth((u - 0.7) / 0.3) else 1 - smooth(u / 0.4)
		if k > 0.01 then
			local free = b.pose
			b.pose = table.clone(free)
			wear(b, 0.8, 2.62, -0.62, turn({ -74, 0, 90 }))
			touch(b, "Left", 0.35, 2.85, -0.75, { 1, -0.4, 0.2 }, { -24, 0, 0 })
			local lap = b.pose
			b.pose = free
			blend(b, lap, k)
		end
	end,
	-- joga no teclado um jogo que só ele vê, vira junto na curva, perde, dá três cabeçadas no teclado e começa de novo
	Idle = function(b: Body, u: number)
		local lost = track(u, { { 0.52, 0 }, { 0.55, 1 }, { 0.92, 1 }, { 1, 0 } })
		local rage = track(u, { { 0.6, 0 }, { 0.65, 1 }, { 0.82, 1 }, { 0.87, 0 } })
		local sad = track(u, { { 0.82, 0 }, { 0.88, 1 }, { 0.94, 1 }, { 1, 0 } })
		local knock = math.abs(math.sin(3 * math.pi * math.clamp((u - 0.65) / 0.18, 0, 1)))
		local s = math.sin(3 * TAU * u) * (1 - lost)
		b.pose.Root = { 0, 6 * s, 3 * s, 0.11 * s, -0.12 - 0.03 * math.abs(s) - 0.06 * sad, 0 }
		b.pose.Waist = { -20 + 14 * lost - 14 * knock - 20 * sad, 12 * s, -9 * s }
		b.pose.Neck = { -8 + 16 * lost - 8 * rage - 32 * knock - 24 * sad, 8 * s, -7 * s }
		stand(b, { 0.4, -0.5, 0, 12 }, { 0.44, -0.62, 0, 14 })
		wear(b, 0.88, 2.86 + 0.62 * rage - 0.35 * sad + 0.06 * s, -0.9 - 0.3 * rage + 0.2 * sad, turn({ -58 - 16 * rage, 0, 90 }))
		local tap = math.abs(math.sin(13 * TAU * u)) * (1 - lost)
		local l = glide(rage, { { 0, { 0.42 + 0.34 * math.sin(5 * TAU * u) * (1 - lost), 3.14 - 0.4 * sad + 0.16 * tap, -0.95 } }, { 1, { 1.0, 3.46, -1.2 } } })
		touch(b, "Left", l[1], l[2], l[3], { 1, -0.6, 0.3 }, { -30 * (1 - rage), 0, 0 })
	end,
	-- arrasta o pé, com o teclado no ombro e o outro braço pendurado: o mundo de verdade é devagar
	Walk = {
		Loops = 2, Step = 1.3, Duty = 0.42, Lift = 0.15, Land = 14, Off = -26, Air = -14, Track = 0.85, High = -0.1, Bounce = 0.05, Lean = -20, Head = 8, Nod = 5, Look = 30, Sway = 2, Twist = 5,
		Arms = function(b: Body, _: number, _: number, c: number)
			wear(b, 0.98, 3.1, -0.62, way(44, -8, 180), { 0.8, -0.8, 0 })
			arm(b, "Left", { 24 + 16 * c, 3, 8 }, { 8 * c, 0, 0 })
		end,
	},
	-- corrida de ninja de desenho: o corpo deitado, a cabeça esticada na frente, os dois braços retos lá atrás e o teclado de cauda
	Run = {
		Loops = 4, Step = 2.05, Duty = 0.2, Lift = 0.74, Land = -22, Off = -56, Air = -84, Track = 0.45, High = -0.3, Bounce = 0.07, Lean = -58, Head = 47, Nod = 3, Look = 12, Sway = 7, Side = 0.12, Twist = 3,
		Arms = function(b: Body, u: number, m: number, c: number)
			local flap = math.sin(2 * TAU * u)
			wear(b, 0.98 + 0.05 * m, 2.72 + 0.05 * c, 1.32, way(116 + 5 * flap, -8, 180), { 0.4, 0.4, 0.2 })
			touch(b, "Left", 0.98 - 0.05 * m, 2.72 - 0.05 * c, 1.36, { 0.4, 0.4, 0.2 }, { -14 - 12 * flap, 0, 0 })
		end,
	},
	Alert = { High = 0.5, Low = 0.16, Lean = -20, Weapon = function(b: Body, up: number, k: number)
		wear(b, 1.1 - 0.1 * k, 4.6 * up + 3.3 * (1 - up), -0.35 - 0.2 * k, way(-10 + 40 * k, -10, 180))
	end },
	-- a tacada: o teclado vem do lado, de tecla na frente
	SwingA = { Rows = {
		{ T = 0, Hand = { 1.1, 3.5, 0.5 }, Way = { -86, -140, -90 }, Waist = { -4, -40, 0 }, Neck = { 2, 34, 0 }, Root = { 0, -10, 0, 0.04, -0.12, 0.06 }, Left = { 0.8, 3.0, -0.9 }, Feet = { 0.4, -0.1, 0.42, -1.0 }, Up = { 0 } },
		{ T = 0.08, Hand = { 0.42, 3.5, -1.42 }, Way = { -90, 0, -90 }, Waist = { -14, 16, 0 }, Neck = { 6, -8, 0 }, Root = { 0, 6, 0, 0, -0.2, -0.16 }, Left = { 1.1, 2.9, -0.2 } },
		{ T = 0.14, Hand = { -0.55, 3.55, -1.25 }, Way = { -90, 78, -90 }, Waist = { -12, 46, 0 }, Neck = { 4, -30, 0 } },
		{ T = 0.21, Hand = { -0.95, 3.75, -0.55 }, Way = { -74, 132, -90 }, Waist = { -8, 56, 0 }, Neck = { 4, -40, 0 }, Left = { 1.2, 2.7, 0.3 } },
		{ T = 0.33, Hand = { 0.1, 3.3, -1.1 }, Way = { -66, 60, -60 }, Waist = { -10, 20, 0 }, Neck = { 4, -14, 0 }, Root = { 0, 0, 0, 0, -0.12, 0 } },
		{ T = 0.5, Hand = { 0.86, 2.6, -0.6 }, Way = { -70, 10, 0 }, Waist = { -6, 0, 0 }, Neck = { 2, 0, 0 }, Root = { 0, 0, 0, 0, -0.06, 0 }, Left = { 0.9, 2.4, -0.3 }, Feet = { 0.4, -0.4, 0.42, -0.6 } },
	} },
	-- a de quem perdeu: com as duas mãos, de cima para baixo, até quase quebrar
	SwingB = { Both = 0.42, Rows = {
		{ T = 0, Hand = { 0.72, 5.2, 0.1 }, Way = { 46, 20, 180 }, Waist = { 16, 0, 0 }, Neck = { 0, 0, 0 }, Root = { 4, 0, 0, 0, 0, 0.1 }, Left = { 0.3, 3, -1 }, Feet = { 0.42, -0.2, 0.42, -0.9 }, Up = { 0 } },
		{ T = 0.08, Hand = { 0.24, 3.9, -1.35 }, Way = { -72, 0, 180 }, Waist = { -22, 0, 0 }, Neck = { 10, 0, 0 }, Root = { 0, 0, 0, 0, -0.14, -0.12 } },
		{ T = 0.13, Hand = { 0.22, 2.5, -1.4 }, Way = { -104, 0, 180 }, Waist = { -38, 0, 0 }, Neck = { 14, 0, 0 }, Root = { 0, 0, 0, 0, -0.3, -0.16 } },
		{ T = 0.2, Hand = { 0.22, 2.0, -1.3 }, Way = { -122, 0, 180 }, Waist = { -46, 0, 0 }, Neck = { 20, 0, 0 }, Root = { 0, 0, 0, 0, -0.36, -0.14 } },
		{ T = 0.26, Hand = { 0.22, 2.35, -1.3 }, Way = { -106, 0, 180 } },
		{ T = 0.5, Hand = { 0.7, 2.7, -0.7 }, Way = { -70, 0, 180 }, Waist = { -8, 0, 0 }, Neck = { 4, 0, 0 }, Root = { 0, 0, 0, 0, -0.06, 0 }, Feet = { 0.4, -0.4, 0.42, -0.6 } },
	} },
	Hit = { Back = 14, Fold = 26, Turn = 1, Low = 0.16, Face = { 4.9, -1.0 }, Weapon = function(b: Body, k: number)
		wear(b, 1.0 + 0.5 * k, 2.6 + 0.9 * k, -0.6, way(-70 + 30 * k, -40 * k, 0))
	end },
	Tired = { Fold = 48, Low = 0.24, Puff = 2, Knee = { 0.5, 1.5, -0.62 }, Brow = { 0.15, 5.2, -0.95 }, Weapon = function(b: Body, p: number)
		wield(b, 0.62, 2.22 + 0.02 * p, -1.05, way(180, 0, 0), { 1, 0.4, 0.4 }) -- o teclado de bengala
	end },
	-- ganhou! O teclado para o alto, pulinho e soco no ar
	Gloat = function(b: Body, u: number)
		local hop = math.abs(math.sin(3 * math.pi * math.min(1, u / 0.84))) * (if u < 0.84 then 1 else 0)
		local k = during(u, 0, 1, 0.1)
		b.pose.Root = { 0, 10 * math.sin(3 * math.pi * u) * k, 0, 0, 0.34 * hop - 0.08, 0 }
		b.pose.Waist, b.pose.Neck = { 8 * k, 0, 6 * math.sin(3 * math.pi * u) * k }, { 12 * k, 0, 0 }
		foot(b, "Right", 0.42, 0.33 * hop * b.tall, -0.55, -34 * hop, 10)
		foot(b, "Left", -0.42, 0.33 * hop * b.tall, -0.55, -34 * hop, 10)
		wear(b, 0.95, 2.7 + 2.3 * k, -0.5 + 0.1 * k, way(-70 + 70 * k, 0, 180 * k))
		touch(b, "Left", 1.0, 2.6 + (1.5 + 0.7 * hop) * k, -0.55, { 1, -0.8, 0.1 })
	end,
	Dust = { { 0, { 0.3, 3.4, -0.62 } }, { 0.45, { 0.3, 3.2, -0.62 } }, { 0.6, { 0.45, 2.3, -0.5 } }, { 1, { 0.45, 2.1, -0.5 } } },
	Up = { { 0, 0 }, { 0.2, -0.06 }, { 0.75, 1 } },
	UpHop = 0,
}

-- BATERIA: pesado e contente. Ombro a 3,06 e cabeça a 4,18; o joystick pende 1,55 abaixo da mão (o fio sai para o lado dos dedos)
STYLES.Eletronicos2 = {
	Sit = { Root = { 0, 0, 0, 0, -1.42, 0.2 }, Waist = { -4, 0, 0 }, R = { 0.62, 0.08, -1.62, 34, 18 }, L = { 0.62, 0.08, -1.62, 34, 18 }, Hands = { 1.5, 0.4, 0.2 } },
	Steady = function(b: Body, u: number, kind: string) -- o joystick largado no chão, do lado
		local k = if kind == "Fall" then 1 else 1 - smooth((u - 0.2) / 0.4)
		Rig.aim(b, "Right", way(-94 - 80 * (1 - k), -14 * k, 0), b.tool)
	end,
	-- come salgadinho sem parar e limpa a mão na jaqueta
	Idle = function(b: Body, u: number)
		local chew = during(u, 0.17, 0.34, 0.03) + during(u, 0.5, 0.68, 0.03)
		local mouth = during(u, 0.12, 0.22, 0.05) + during(u, 0.45, 0.55, 0.05)
		local wipe = during(u, 0.7, 0.92, 0.05)
		local bag = during(u, -0.1, 0.1, 0.06) + during(u, 0.33, 0.43, 0.05) + during(u, 0.95, 1.1, 0.05)
		local side = math.sin(TAU * u)
		local n = math.sin(22 * TAU * u) * chew
		b.pose.Root = { 0, 0, -2.5 * side, 0.1 * side, -0.05, 0 }
		b.pose.Waist = { 3 - 7 * bag + 4 * mouth, 8 * bag, 3 * side }
		b.pose.Neck = { -14 * bag + 8 * mouth + 5 * n + 4 * wipe, 14 * bag - 26 * during(u, 0.56, 0.74, 0.05) + 20 * during(u, 0.2, 0.32, 0.04), 3 * n }
		stand(b, { 0.56, -0.84, 0, 16 }, { 0.58, -0.8, 0, 18 })
		local w = math.sin(5 * TAU * u) * wipe
		local l = glide(u, {
			{ 0, { 0.52, 2.2, -0.86 } }, { 0.04, { 0.52, 2.12, -0.84 } }, { 0.08, { 0.52, 2.3, -0.9 } }, { 0.15, { 0.16, 3.66, -1.02 } }, { 0.2, { 0.16, 3.66, -1.02 } }, { 0.3, { 0.6, 2.75, -1.1 } },
			{ 0.36, { 0.52, 2.12, -0.84 } }, { 0.41, { 0.52, 2.3, -0.9 } }, { 0.48, { 0.16, 3.66, -1.02 } }, { 0.53, { 0.16, 3.66, -1.02 } }, { 0.62, { 0.7, 2.75, -1.05 } }, { 0.72, { 0.5, 2.75, -0.98 } }, { 0.9, { 0.5, 2.6, -0.98 } },
			{ 1, { 0.52, 2.2, -0.86 } },
		})
		touch(b, "Left", l[1] + 0.26 * w, l[2] + 0.1 * math.abs(w), l[3], { 1, -0.5, 0.3 }, { -20 * bag, 0, 0 })
		wield(b, 1.62, 2.32 + 0.05 * side, -0.3, way(180 + 9 * math.sin(3 * TAU * u), 0, 0), { 1, -0.6, 0.6 })
	end,
	-- anda de pato, o joystick balançando do lado que nem bolsinha
	Walk = {
		Loops = 2, Step = 1.1, Duty = 0.42, Lift = 0.16, Land = 6, Off = -20, Air = -8, Out = 16, Track = 1.15, High = -0.03, Bounce = 0.07, Lean = 4, Head = 0, Look = 34, Sway = 10, Side = 0.14, Twist = 9,
		Arms = function(b: Body, _: number, m: number, c: number)
			wear(b, 1.62, 2.4, -0.25 + 0.2 * c, way(180 + 26 * c, 0, 0), { 1, -0.6, 0.6 })
			arm(b, "Left", { 6 - 20 * c, 30 + 6 * m, 24 })
		end,
	},
	-- pesado: cada passo treme tudo, e o joystick zunindo em volta da mão
	Run = {
		Loops = 2, Step = 1.8, Duty = 0.23, Lift = 0.44, Land = 8, Off = -38, Air = -24, Out = 14, Track = 1.1, High = -0.06, Bounce = 0.2, Lean = -16, Head = 10, Nod = 8, Look = 14, Sway = 9, Side = 0.12, Twist = 8, Pump = 6,
		Arms = function(b: Body, u: number, _: number, c: number)
			local a = TAU * u
			touch(b, "Right", 2.1, 3.9, 0.25, { 0.4, -0.9, 0.1 }, { 66 * math.sin(a), 0, 66 * math.cos(a) })
			arm(b, "Left", { 30 - 44 * c, 26, 84 })
		end,
	},
	Alert = { High = 0.34, Low = 0.2, Lean = -12, Weapon = function(b: Body, up: number, k: number)
		wear(b, 1.6, 2.7 + 1.3 * up, -0.35, way(180 - 130 * up, -50 * up, 0), { 1, -0.6, 0.4 })
	end },
	-- o joystick vem do lado, no fim do fio
	SwingA = { Rows = {
		{ T = 0, Hand = { 1.75, 3.1, 0.45 }, Way = { -92, -150, 0 }, Waist = { 0, -42, 0 }, Neck = { 0, 36, 0 }, Root = { 0, -8, 0, 0.08, -0.08, 0.04 }, Left = { 1.3, 2.7, -0.7 }, Feet = { 0.6, -0.4, 0.6, -1.15 }, Up = { 0 } },
		{ T = 0.08, Hand = { 0.6, 3.0, -1.2 }, Way = { -90, -4, 0 }, Waist = { -10, 14, 0 }, Neck = { 6, -8, 0 }, Root = { 0, 8, 0, -0.04, -0.16, -0.14 } },
		{ T = 0.14, Hand = { -0.2, 3.1, -1.25 }, Way = { -88, 66, 0 }, Waist = { -8, 40, 0 }, Neck = { 4, -26, 0 }, Left = { 1.6, 2.7, 0 } },
		{ T = 0.22, Hand = { -0.55, 3.3, -0.95 }, Way = { -80, 140, 0 }, Waist = { -6, 50, 0 }, Neck = { 4, -36, 0 } },
		{ T = 0.34, Hand = { 0.9, 2.9, -1.0 }, Way = { -120, 40, 0 }, Waist = { -6, 10, 0 }, Neck = { 2, -6, 0 }, Root = { 0, 0, 0, 0, -0.08, 0 } },
		{ T = 0.5, Hand = { 1.6, 2.4, -0.35 }, Way = { -180, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, Root = { 0, 0, 0, 0, -0.05, 0 }, Left = { 1.4, 2.0, -0.2 }, Feet = { 0.56, -0.84, 0.56, -0.84 } },
	} },
	-- a marretada: sobe por trás da cabeça e cai com a barriga junto
	SwingB = { Rows = {
		{ T = 0, Hand = { 1.0, 4.3, 0.2 }, Way = { 74, 0, 0 }, Waist = { 14, -10, 0 }, Neck = { 0, 8, 0 }, Root = { 4, 0, 0, 0, 0.02, 0.1 }, Left = { 1.4, 3.6, -0.6 }, Feet = { 0.62, -0.5, 0.62, -1.1 }, Up = { 0.12 } },
		{ T = 0.08, Hand = { 0.5, 3.3, -1.25 }, Way = { -70, 0, 0 }, Waist = { -18, 8, 0 }, Neck = { 8, -6, 0 }, Root = { 0, 0, 0, 0, -0.08, -0.12 }, Up = { 0.05 } },
		{ T = 0.13, Hand = { 0.42, 2.1, -1.35 }, Way = { -108, 0, 0 }, Waist = { -32, 12, 0 }, Neck = { 14, -8, 0 }, Root = { 0, 0, 0, 0, -0.26, -0.12 }, Left = { 1.5, 2.2, 0.3 }, Up = { 0 } },
		{ T = 0.2, Hand = { 0.42, 1.7, -1.3 }, Way = { -124, 0, 0 }, Waist = { -36, 12, 0 }, Neck = { 18, -8, 0 }, Root = { 0, 0, 0, 0, -0.3, -0.1 } },
		{ T = 0.27, Hand = { 0.5, 2.2, -1.3 }, Way = { -100, 0, 0 } },
		{ T = 0.5, Hand = { 1.6, 2.4, -0.35 }, Way = { -180, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, Root = { 0, 0, 0, 0, -0.05, 0 }, Left = { 1.4, 2.0, -0.2 }, Feet = { 0.56, -0.84, 0.56, -0.84 } },
	} },
	Hit = { Back = 8, Fold = 18, Turn = -1, Low = 0.12, Face = { 3.9, -1.05 }, Weapon = function(b: Body, k: number)
		wear(b, 1.6 + 0.2 * k, 2.4 + 0.5 * k, -0.35, way(180 - 60 * k, -50 * k, 0), { 1, -0.6, 0.6 })
	end },
	Tired = { Fold = 34, Low = 0.24, Puff = 2, Knee = { 0.72, 1.28, -0.8 }, Brow = { 0.15, 4.45, -1.05 }, Weapon = function(b: Body, p: number)
		wield(b, 0.95, 1.5 + 0.02 * p, -0.95, way(-142, 0, 0), { 1, 0.3, 0.5 }) -- o joystick pousado no chão
	end },
	-- ri com a barriga, dando tapa nela
	Gloat = function(b: Body, u: number)
		local k = during(u, 0, 1, 0.1)
		local ha = math.sin(8 * TAU * u) * k
		b.pose.Root = { 4 * k, 0, 0, 0, -0.06 + 0.035 * ha, 0 }
		b.pose.Waist, b.pose.Neck = { 12 * k + 4 * ha, 0, 0 }, { 14 * k + 5 * ha, 0, 5 * math.sin(2 * TAU * u) * k }
		stand(b, { 0.64, -0.84, 0, 18 })
		local slap = math.abs(math.sin(4 * math.pi * u)) * k
		touch(b, "Left", 0.42 + 0.3 * slap, 2.6 + 0.1 * slap, -0.98 - 0.5 * slap, { 1, -0.4, 0.2 })
		wear(b, 1.62, 2.4 + 0.5 * k, -0.35, way(180 + 30 * math.sin(3 * TAU * u) * k, 0, 0), { 1, -0.6, 0.6 })
	end,
	Dust = { { 0, { 0.4, 2.8, -1.02 } }, { 0.5, { 0.5, 2.5, -1.02 } }, { 0.7, { 1.05, 1.9, 0.2 } }, { 1, { 1.05, 1.8, 0.3 } } },
	-- pega embalo uma vez, duas, e vai
	Up = { { 0, 0 }, { 0.16, 0.12 }, { 0.3, -0.05 }, { 0.8, 1 } },
	UpHop = 0,
}

-- BUGADA: pequena e elétrica, patina no chão liso. Ombro a 2,5 e cabeça a 3,6; o pau de selfie tem 2,7 da mão até a ponta
STYLES.Eletronicos3 = {
	Sit = { Root = { 6, 0, 0, 0, -1.4, 0.2 }, Waist = { 0, 0, 0 }, R = { 0.36, 0.06, -1.24, 32, 8 }, L = { 0.5, 0.0, -0.95, 0, 26 }, Hands = { 1.0, 0.36, 0.4 } },
	Steady = function(b: Body, u: number, kind: string) -- a foto do tombo: tonta, mas filmando
		local k = if kind == "Fall" then smooth((u - 0.55) / 0.3) else 1 - smooth(u / 0.5)
		if k > 0.01 then
			local free = b.pose
			b.pose = table.clone(free)
			wear(b, 1.0, 2.25, -0.7, way(-34, -34, 0))
			local film = b.pose
			b.pose = free
			blend(b, film, k)
		end
	end,
	-- faz pose, tira a foto, confere, não gosta e tira outra
	Idle = function(b: Body, u: number)
		local one, two = during(u, 0.03, 0.4, 0.07), during(u, 0.62, 0.97, 0.07)
		local see = during(u, 0.4, 0.62, 0.05)
		local click = during(u, 0.24, 0.3, 0.02) + during(u, 0.84, 0.9, 0.02)
		local no = math.sin(16 * TAU * u) * during(u, 0.48, 0.6, 0.03)
		b.pose.Root = { 0, -14 * one + 16 * two, 5 * one - 4 * two, 0.1 * one - 0.1 * two, -0.05 - 0.12 * two + 0.05 * click, 0 }
		b.pose.Waist = { 4 * one - 14 * two - 8 * see, -10 * one + 14 * two, 7 * one - 9 * two }
		b.pose.Neck = { 10 * one + 22 * two - 4 * see, 14 * one - 18 * two + 14 * no, 16 * one - 20 * two }
		foot(b, "Right", 0.34 + 0.14 * two, 0, -0.56, 0, 14)
		foot(b, "Left", -0.34 - 0.2 * two, 0.04 * one, -0.56 + 0.42 * one, -46 * one, 10)
		local h = glide(u, { { 0, { 0.8, 2.3, -0.7 } }, { 0.1, { 0.78, 2.75, -0.92 } }, { 0.36, { 0.78, 2.8, -0.92 } }, { 0.46, { 0.82, 1.86, -0.42 } }, { 0.58, { 0.82, 1.86, -0.42 } }, { 0.69, { 0.6, 2.95, -0.95 } }, { 0.93, { 0.6, 3.0, -0.95 } }, { 1, { 0.8, 2.3, -0.7 } } })
		local t = track(u, { { 0, -30 }, { 0.1, -34 }, { 0.36, -34 }, { 0.46, -17 }, { 0.58, -17 }, { 0.69, -26 }, { 0.93, -26 }, { 1, -30 } })
		wield(b, h[1], h[2], h[3], way(t, 14 + 8 * see, 0))
		-- a outra mão: o sinal de dois dedos do lado do rosto, depois na cintura
		local l = glide(u, { { 0, { 0.9, 2.1, -0.3 } }, { 0.1, { 0.62, 3.2, -0.72 } }, { 0.36, { 0.62, 3.2, -0.72 } }, { 0.46, { 0.7, 2.3, -0.7 } }, { 0.58, { 0.7, 2.3, -0.7 } }, { 0.7, { 0.72, 1.86, -0.1 } }, { 0.93, { 0.72, 1.86, -0.1 } }, { 1, { 0.9, 2.1, -0.3 } } })
		touch(b, "Left", l[1], l[2] + 0.05 * click, l[3], { 1, -0.3, 0.4 }, { 0, 0, 20 * one })
	end,
	-- anda filmando ela mesma, aos pulinhos, e dando tchau para quem assiste
	Walk = {
		Loops = 2, Step = 1.25, Duty = 0.36, Lift = 0.3, Land = -18, Off = -44, Air = -14, Track = 0.5, High = 0.02, Bounce = 0.13, Lean = 5, Head = 6, Look = 12, Sway = 6, Twist = 8,
		Arms = function(b: Body, u: number, m: number)
			wear(b, 0.92, 2.7 + 0.04 * m, -0.9, way(-38, -26, 0))
			touch(b, "Left", 0.95 + 0.16 * math.sin(2 * TAU * u), 3.15, -0.5, { 1, -0.8, 0.2 }, { 0, 0, 26 * math.sin(2 * TAU * u) })
		end,
	},
	-- patinadora: passadas largas, cada uma para um lado, abaixada, e os braços cruzando
	Run = {
		Loops = 2, Step = 2.0, Duty = 0.18, Lift = 0.3, Land = 6, Off = -30, Air = -22, Out = 28, Track = 2.2, High = -0.32, Bounce = 0.05, Lean = -44, Head = 38, Look = 6, Sway = 20, Side = 0.62, Twist = 24,
		Arms = function(b: Body, _: number, m: number)
			-- m = 1: empurrando com a direita; o braço direito cruza na frente e o esquerdo voa para trás
			local r, l = 0.5 + 0.5 * m, 0.5 - 0.5 * m
			wear(b, 1.05 - 0.85 * r, 2.3 + 0.1 * r, 0.75 - 1.6 * r, way(60 - 40 * r, -70 + 100 * r, 0), { 1, -0.3, 0.4 })
			touch(b, "Left", 1.05 - 0.85 * l, 2.3 + 0.1 * l, 0.75 - 1.6 * l, { 1, -0.3, 0.4 })
		end,
	},
	Alert = { High = 0.62, Low = 0.18, Lean = -16, Weapon = function(b: Body, up: number, k: number)
		wear(b, 0.95, 2.4 + 0.7 * up, -0.55, way(-10 + 20 * k, -20 * k, 0))
	end },
	-- a raquetada com o celular
	SwingA = { Rows = {
		{ T = 0, Hand = { 1.05, 2.6, 0.4 }, Way = { -84, -145, -90 }, Waist = { 0, -44, 0 }, Neck = { 2, 38, 0 }, Root = { 0, -10, 6, 0.06, -0.12, 0.06 }, Left = { 0.8, 2.6, -0.7 }, Feet = { 0.4, -0.1, 0.42, -0.95 }, Up = { 0 } },
		{ T = 0.08, Hand = { 0.35, 2.7, -0.95 }, Way = { -88, 0, -90 }, Waist = { -10, 16, 0 }, Neck = { 6, -8, 0 }, Root = { 0, 8, 0, 0, -0.18, -0.14 }, Left = { 1.2, 2.3, 0.1 } },
		{ T = 0.14, Hand = { -0.25, 2.8, -0.9 }, Way = { -88, 74, -90 }, Waist = { -8, 48, 0 }, Neck = { 4, -34, 0 } },
		{ T = 0.21, Hand = { -0.5, 3.0, -0.45 }, Way = { -72, 128, -90 }, Waist = { -4, 60, 0 }, Neck = { 4, -44, 0 }, Root = { 0, 14, -6, 0, -0.08, -0.1 }, Left = { 1.2, 2.5, 0.4 } },
		{ T = 0.34, Hand = { 0.4, 2.6, -0.9 }, Way = { -60, 50, -50 }, Waist = { -6, 14, 0 }, Neck = { 2, -10, 0 }, Root = { 0, 0, 0, 0, -0.06, 0 } },
		{ T = 0.5, Hand = { 0.8, 2.3, -0.7 }, Way = { -30, 10, 0 }, Waist = { 0, 0, 0 }, Neck = { 2, 0, 0 }, Left = { 0.9, 2.1, -0.3 }, Feet = { 0.36, -0.6, 0.36, -0.6 } },
	} },
	-- pula e bate de cima: o celular na testa
	SwingB = { Rows = {
		{ T = 0, Hand = { 0.7, 3.6, 0.1 }, Way = { 60, 0, 0 }, Waist = { 14, 0, 0 }, Neck = { 0, 0, 0 }, Root = { 6, 0, 0, 0, -0.02, 0.06 }, Left = { 1.0, 3.3, -0.4 }, Feet = { 0.4, -0.3, 0.4, -0.8 }, Up = { 0.5 } },
		{ T = 0.08, Hand = { 0.3, 3.05, -0.95 }, Way = { -78, 0, 0 }, Waist = { -20, 6, 0 }, Neck = { 12, -4, 0 }, Root = { 0, 0, 0, 0, -0.06, -0.14 }, Up = { 0.42 } },
		{ T = 0.13, Hand = { 0.28, 2.2, -1.0 }, Way = { -104, 0, 0 }, Waist = { -34, 8, 0 }, Neck = { 18, -4, 0 }, Left = { 1.2, 2.2, 0.4 }, Up = { 0.2 } },
		{ T = 0.2, Hand = { 0.28, 1.75, -0.95 }, Way = { -118, 0, 0 }, Waist = { -38, 8, 0 }, Root = { 0, 0, 0, 0, -0.34, -0.1 }, Up = { 0 } },
		{ T = 0.28, Hand = { 0.3, 2.0, -0.95 }, Way = { -96, 0, 0 } },
		{ T = 0.5, Hand = { 0.8, 2.3, -0.7 }, Way = { -30, 10, 0 }, Waist = { 0, 0, 0 }, Neck = { 2, 0, 0 }, Root = { 0, 0, 0, 0, -0.06, 0 }, Left = { 0.9, 2.1, -0.3 }, Feet = { 0.36, -0.6, 0.36, -0.6 } },
	} },
	Hit = { Back = 16, Fold = 22, Turn = 1, Low = 0.2, Face = { 3.55, -0.98 }, Weapon = function(b: Body, k: number)
		wear(b, 0.85 + 0.25 * k, 2.3 + 0.3 * k, -0.65 + 0.3 * k, way(-30 + 50 * k, -50 * k, 0))
	end },
	Tired = { Fold = 42, Low = 0.22, Puff = 2, Knee = { 0.48, 1.0, -0.6 }, Brow = { 0.15, 3.85, -0.9 }, Weapon = function(b: Body, p: number)
		wield(b, 0.78, 1.62 + 0.02 * p, -0.72, way(-8, 0, 0), { 1, -0.2, 0.4 }) -- ainda filmando, de braço caído
	end },
	-- a selfie com quem caiu: agacha, junta o rosto e faz o sinal
	Gloat = function(b: Body, u: number)
		local k = during(u, 0, 1, 0.14)
		local click = during(u, 0.5, 0.6, 0.04) + during(u, 0.72, 0.82, 0.04)
		b.pose.Root = { 0, 20 * k, -6 * k, -0.1 * k, -0.06 - 0.26 * k + 0.08 * click, 0 }
		b.pose.Waist, b.pose.Neck = { -16 * k, 12 * k, -8 * k }, { 24 * k, -14 * k, -18 * k + 6 * click }
		stand(b, { 0.42, -0.6, 0, 16 }, { 0.46, -0.7, 0, 18 })
		wield(b, 0.8 - 0.1 * k, 2.3 + 0.35 * k, -0.7 - 0.2 * k, way(-30 - 6 * k, 12 - 44 * k, 0))
		touch(b, "Left", 0.9 - 0.24 * k, 2.1 + 1.05 * k, -0.3 - 0.42 * k, { 1, -0.4, 0.3 }, { 0, 0, 20 * k })
	end,
	Dust = { { 0, { 0.3, 2.3, -0.62 } }, { 0.5, { 0.35, 2.1, -0.62 } }, { 0.65, { 0.7, 1.5, 0.3 } }, { 1, { 0.7, 1.4, 0.35 } } },
	-- num pulo só
	Up = { { 0, 0 }, { 0.26, 0.3 }, { 0.6, 1 } },
	UpHop = 0.45,
}

---------------------------------------------------------------------
-- os clipes
---------------------------------------------------------------------

local GAITS = { Walk = true, Run = true }
EliteClips.Kinds = { Idle = true, Walk = true, Run = true, Alert = true, SwingA = true, SwingB = true, Hit = true, Fall = true, Up = true, Tired = true, Gloat = true } :: { [string]: boolean }

-- o tempo (s; nos andares, o de uma passada), quantos quadros (nos andares, os do beats), quem ganha, a entrada e a saída (s) e se é laço
local PLAN: { [string]: Rig.Plan } = {
	Idle = { Length = 5.2, Count = 104, Priority = IDLE, In = 0.35, Out = 0.25, Looped = true },
	Walk = { Length = 1, Count = 0, Priority = MOVE, In = 0.2, Out = 0.2, Looped = true },
	Run = { Length = 1, Count = 0, Priority = MOVE, In = 0.12, Out = 0.2, Looped = true },
	Alert = { Length = 0.55, Count = 16, Priority = ACT, In = 0.04, Out = 0.14 },
	SwingA = { Length = BLOW, Count = 0, Priority = ACT, In = 0.03, Out = 0.16 },
	SwingB = { Length = BLOW, Count = 0, Priority = ACT, In = 0.03, Out = 0.16 },
	Hit = { Length = 0.35, Count = 8, Priority = HURT, In = 0.03, Out = 0.12 },
	Up = { Length = 0.9, Count = 24, Priority = HURT, In = 0.08, Out = 0.2 },
	Tired = { Length = 1.3, Count = 22, Priority = ACT, In = 0.2, Out = 0.2, Looped = true },
	Gloat = { Length = 1.6, Count = 32, Priority = ACT, In = 0.12, Out = 0.25 },
}
local FALL, SPIN = EliteClips.FallTime, 1.6 -- a queda e uma volta da cabeça tonta (s)

function EliteClips.Name(id: string, kind: string): string
	return "Eli" .. id .. kind
end

function EliteClips.Register(clips: { [string]: any }, look: any)
	for _, person in look.People do
		local style = STYLES[person.Id]
		if not style then
			continue
		end
		local function new(): Body
			return Rig.New(person)
		end
		for kind, p in PLAN do
			local fn: Fn, times: V?, plan: any = style[kind], nil, p
			if GAITS[kind] then
				local g = style[kind]
				fn, times = gait(g), beats(g)
				plan = table.clone(p) :: any
				plan.Loops = g.Loops
			elseif kind == "SwingA" or kind == "SwingB" then
				fn, times = blow(style[kind]), BEATS
			elseif kind == "Alert" then
				fn = startle(style.Alert)
			elseif kind == "Hit" then
				fn = flinch(style.Hit)
			elseif kind == "Tired" then
				fn = puff(style.Tired)
			elseif kind == "Up" then
				fn = rise(style)
			end
			clips[EliteClips.Name(person.Id, kind)] = Rig.Lazy(new, plan, fn, times)
		end
		-- a queda e uma volta do tonto, onde ele espera
		local fall, times = Rig.tumble(style.Sit, SPIN), {}
		for k = 0, 12 do
			table.insert(times, FALL * k / 12 / (FALL + SPIN))
		end
		for k = 1, 14 do
			table.insert(times, (FALL + SPIN * k / 14) / (FALL + SPIN))
		end
		clips[EliteClips.Name(person.Id, "Fall")] = Rig.Lazy(new, { Length = FALL + SPIN, Count = 0, Priority = HURT, In = 0.05, Out = 0.2 }, function(b: Body, u: number)
			fall(b, u)
			style.Steady(b, u * (FALL + SPIN) / FALL, "Fall")
		end, times, { HoldFrom = FALL + SPIN * 2 / 14, HoldAt = FALL + SPIN })
	end
end

function EliteClips.Rate(person: any, kind: string, speed: number): number
	local style = STYLES[person.Id]
	local g = if style and GAITS[kind] then style[kind] else nil
	return if g then Rig.rate(g, person.Scale[1], speed) else 1
end

return EliteClips
