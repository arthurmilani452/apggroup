--!strict
--[[
	KeeperClips (ModuleScript em ReplicatedStorage > Shared): o jeito de cada um dos cinco seguranças da casa se mexer (Config.KeeperLook.People, pelo Id). As contas
	do corpo são as do ClipRig; aqui fica só o que é de cada um. Lógica pura (só números), testada no Lune (tests/keeperclips_spec).
	  KeeperClips.Kinds                    os tipos: { Idle = true, ... }
	  KeeperClips.Name(id, kind)           o nome do clipe no BodyClips ("CasZeIdle")
	  KeeperClips.Rate(person, kind, v)    a velocidade do Walk e do Run para o pé acompanhar o chão a v studs/s (1 nos outros)
	  KeeperClips.Register(clips, look)    põe os clipes na tabela do BodyClips. As contas de cada um ficam para a primeira vez em que ele toca (ClipRig.Lazy)
	  KeeperClips.Hat(id, kind, u)         o pulo do chapéu na cabeça, na parte u do clipe (0 a 1): quanto sobe (studs) e quanto inclina (graus)
	  KeeperClips.Eyes(id, kind, u)        quanto o olho está aberto (1 = aberto, 0,12 = fechado), na parte u do clipe: o Zé dorme de olho fechado
	Os tipos: Idle (no posto, a mania dele: o mesmo gesto, a mesma volta e os mesmos instantes do KeeperActs, de onde o HomeKeeper solta o Z do sono, o chinelo na mão
	e a armadura que range), Walk e Run (laços), Alert (viu o ladrão), SwingA e SwingB (os golpes), Hit (levou uma), Fall (cai e fica sentado, tonto), Up (levanta e se
	limpa), Tired (bufando), Gloat (por cima de quem caiu, olhando para o chão), Arrive (entra pela porta da rua) e Dust (na porta, depois de jogar alguém para fora).
	Tudo no tamanho de cada um (Scale): x para a direita dele, y para cima, -z para a frente, studs e graus.
]]

local Rig = require(script.Parent.ClipRig)

type V = { number }
type Body = Rig.Body
type Fn = Rig.Fn
type Style = { [string]: any }

local TAU = 2 * math.pi
local IDLE, MOVE, ACT, HURT = Rig.Idle, Rig.Move, Rig.Act, Rig.Hurt -- quem ganha quando dois tocam juntos
local smooth, during, track, turn, mul, back, on = Rig.smooth, Rig.during, Rig.track, Rig.turn, Rig.mul, Rig.back, Rig.on
local foot, stand, arm, hand, touch, head, hold, chest, blend = Rig.foot, Rig.stand, Rig.arm, Rig.hand, Rig.touch, Rig.head, Rig.hold, Rig.chest, Rig.blend

local KeeperClips = {}

---------------------------------------------------------------------
-- ajudas desta turma
---------------------------------------------------------------------

local function mix(a: number, b: number, k: number): number
	return a + (b - a) * k
end

-- sobe de a até b, fica, e desce de c até d (em segundos): os instantes do KeeperActs são escritos assim
local function hill(t: number, a: number, b: number, c: number, d: number): number
	return smooth((t - a) / (b - a)) * (1 - smooth((t - c) / (d - c)))
end

-- um pulinho de altura 1 no meio `at`, com `half` de cada lado
local function hop(u: number, at: number, half: number): number
	local d = math.abs(u - at)
	return if d < half then math.cos(math.pi / 2 * d / half) else 0
end

-- vários números andando juntos entre quadros marcados: { { quando, a, b, c... }, ... }, macio em cada um
local function keys(u: number, rows: { V }): ...number
	local last = rows[1]
	for _, row in rows do
		if u <= row[1] then
			local k = smooth((u - last[1]) / math.max(1e-6, row[1] - last[1]))
			local out = {}
			for i = 2, #row do
				out[i - 1] = last[i] + (row[i] - last[i]) * k
			end
			return table.unpack(out)
		end
		last = row
	end
	return table.unpack(last, 2)
end

-- para onde a ponta da arma vai: tilt (0 = para cima, -90 = para a frente, 180 = para baixo), side (+ = para a esquerda dele) e spin (o giro dela em volta dela)
local function way(tilt: number, side: number?, spin: number?): V
	local m = turn({ tilt, 0, 0 })
	if spin then
		m = mul(m, turn({ 0, spin, 0 }))
	end
	return if side then mul(turn({ 0, side, 0 }), m) else m
end

-- a mesma arma caída para o lado de fora (graus)
local function away(out: number, m: V): V
	return mul(turn({ 0, 0, -out }), m)
end

local DOWN = { 0.7, -0.8, 0.35 } -- para onde o cotovelo aponta

-- a mão da arma num ponto do mundo. Na arma redonda (Round: a lanterna), que é igual de todo lado, o giro dela em volta dela mesma é o que deixa o punho mais reto:
-- a mão roda no cabo, como a de gente
local function wield(b: Body, x: number, y: number, z: number, m: V, pole: V?)
	hold(b, "Right", x, y, z, pole or DOWN, m, b.tool)
	for _ = 1, if b.round then 2 else 0 do
		local arm_ = mul(chest(b), mul(turn(b.pose.RightShoulder), turn(b.pose.RightElbow)))
		local c = mul(back(turn(b.tool)), mul(back(arm_), m))
		hold(b, "Right", x, y, z, pole or DOWN, mul(m, turn({ 0, math.deg(math.atan2(c[7] - c[3], c[1] + c[9])), 0 })), b.tool)
	end
end

-- a mão da arma indo com o tronco: o ponto e o giro são do boneco em pé
local function wear(b: Body, x: number, y: number, z: number, m: V, pole: V?)
	local r, o = chest(b)
	local p = on(r, { x, y, z })
	wield(b, p[1] + o[1], p[2] + o[2], p[3] + o[3], mul(r, m), pole)
end

-- a mão vai com o tronco, mas a arma fica virada para o mesmo lado do mundo, por mais que ele se dobre
local function bear(b: Body, x: number, y: number, z: number, m: V, pole: V?)
	local r, o = chest(b)
	local p = on(r, { x, y, z })
	wield(b, p[1] + o[1], p[2] + o[2], p[3] + o[3], m, pole)
end

-- a outra mão aberta de palma para cima (para receber o chinelo), num ponto do mundo; os dedos apontam para a direita dele, `side` graus para a frente
local function plate(b: Body, x: number, y: number, z: number, side: number, pole: V)
	hold(b, "Left", x, y, z, pole, turn({ 0, side, 90 }), { 0, 0, 0 })
end

-- a mão aberta num ponto do mundo: para onde os dedos apontam (fingers) e para onde a palma olha (face), tudo com x para fora do lado dela. Com `worn`, o ponto e os
-- rumos são do boneco em pé e vão com o tronco
local function lay(b: Body, side: string, x: number, y: number, z: number, fingers: V, face: V, pole: V?, worn: boolean?)
	local k = if side == "Right" then 1 else -1
	local f, p = Rig.unit({ k * fingers[1], fingers[2], fingers[3] }), { k * face[1], face[2], face[3] }
	local along = Rig.dot(p, f)
	p = Rig.unit({ p[1] - along * f[1], p[2] - along * f[2], p[3] - along * f[3] })
	local c = Rig.cross(f, p)
	local m = { -k * p[1], -f[1], -k * c[1], -k * p[2], -f[2], -k * c[2], -k * p[3], -f[3], -k * c[3] }
	if worn then
		local r, o = chest(b)
		local q = on(r, { k * x, y, z })
		m, x, y, z = mul(r, m), k * (q[1] + o[1]), q[2] + o[2], q[3] + o[3]
	end
	hold(b, side, x, y, z, pole or DOWN, m, { 0, 0, 0 })
end

---------------------------------------------------------------------
-- o que os cinco fazem do mesmo modo, cada um com os seus números
---------------------------------------------------------------------

--[[ O golpe: Rows = o que muda em cada instante (T, em segundos; o que falta fica como estava antes):
	Hand = a mão da arma (mundo); Way = para onde a arma aponta (tilt, side, spin); Pole = para onde o cotovelo aponta; Waist, Neck, Root = como na pose; Left = a outra
	mão (vai com o tronco) ou, com Both, as duas na arma (a tantos studs uma da outra); Feet = { x e z do pé direito, x e z do esquerdo }; Up = quanto os pés saem do chão.
	Com Open ele bate de mão vazia: as duas ficam no mundo (Hand e Left), com o rumo dos dedos e da palma de cada uma (Fingers e Palm, LFingers e LPalm).
	Com Air ele bate voando: cada pé tem o seu lugar (RFoot e LFoot = { x para fora, altura, z da ponta, inclinação }) em vez de Feet e Up.
	Com Shield o outro braço vai pelos ângulos (Arm = para a frente, para fora, o cotovelo, para dentro), que são os que mandam para onde o escudo olha.
	A primeira linha já é a arma lá atrás e a segunda é ela na pessoa. ]]
local FIELDS = { "Hand", "Way", "Pole", "Waist", "Neck", "Root", "Left", "Feet", "Up", "Fingers", "Palm", "LFingers", "LPalm", "RFoot", "LFoot", "Arm" }
local BLOW = 0.5
local function blow(g: any): Fn
	local rows, last = {}, {} :: any
	for i, row in g.Rows do
		local full: any = { T = row.T }
		for _, name in FIELDS do
			full[name] = row[name] or last[name] or DOWN -- (o cotovelo e o que não é do jeito dele podem faltar)
		end
		rows[i], last = full, full
	end
	return function(b: Body, u: number)
		local function now(name: string): V
			local points = {}
			for i, row in rows do
				points[i] = { row.T, table.unpack(row[name]) }
			end
			return { keys(u * BLOW, points) }
		end
		local h, w = now("Hand"), now("Way")
		b.pose.Root, b.pose.Waist, b.pose.Neck = now("Root"), now("Waist"), now("Neck")
		if g.Air then
			for side, k in { Right = 1, Left = -1 } do
				local f = now(if k == 1 then "RFoot" else "LFoot")
				foot(b, side, k * f[1], f[2], f[3], f[4], 10)
			end
		else
			local f, up = now("Feet"), now("Up")[1]
			b.pose.Root[5] += up / b.tall
			foot(b, "Right", f[1], up, f[2], -34 * math.min(1, up * 3), 10)
			foot(b, "Left", -f[3], up, f[4], -34 * math.min(1, up * 3), 10)
		end
		if g.Open then
			local l = now("Left")
			lay(b, "Right", h[1], h[2], h[3], now("Fingers"), now("Palm"), now("Pole"))
			lay(b, "Left", l[1], l[2], l[3], now("LFingers"), now("LPalm"), now("Pole"))
			return
		end
		local m = way(w[1], w[2], w[3])
		wield(b, h[1], h[2], h[3], m, now("Pole"))
		if g.Shield then
			arm(b, "Left", now("Arm"))
		elseif g.Both then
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
		head(b, "Left", (g.Side or 0.75) - 0.5 * k, g.Face[1] - 1.2 * (1 - k), g.Face[2] - 0.12, { 1, -0.6, 0 }, { 0, 0, 16 })
		g.Weapon(b, k)
	end
end

-- levanta e se limpa: Up = o ritmo dele; UpTime = a parte do clipe em que ele levanta; Clean(b, q) = o que faz em pé (q de 0 a 1), por cima do corpo parado
local function rise(style: Style): Fn
	local up, long = Rig.getUp(style.Sit, style.Up, style.UpHop), style.UpTime or 0.6
	return function(b: Body, u: number)
		up(b, math.min(1, u / long))
		local k = during(u, long - 0.06, 1.02, 0.12) * (1 - smooth((u - 0.94) / 0.06))
		if k > 0 then
			local free = b.pose
			b.pose = table.clone(free)
			style.Clean(b, math.clamp((u - long) / (1 - long), 0, 1))
			local clean = b.pose
			b.pose = free
			blend(b, clean, k)
		end
		style.Steady(b, u, "Up")
	end
end

-- entra pela porta da rua: a tela leva o corpo DEEP studs para dentro em INSIDE s, freando, e os pés dão os três passos sem patinar. Depois ficam no chão, lado a lado
local DEEP, INSIDE, ARRIVE = 3.7, 0.42, 0.9
local STEPS = { -- { o pé, e de onde a onde ele vai: quando sai, quando pisa, de onde, até onde (studs desde a porta) }
	{ "Right", { 0, 0.1, -0.7, 2.25 }, { 0.24, 0.42, 2.25, 3.7 } },
	{ "Left", { 0.1, 0.25, 0.75, 3.7 } },
}
local function enter(b: Body, t: number, out: number, lift: number)
	local left = math.max(0, 1 - t / INSIDE)
	local gone = DEEP * (1 - left * left)
	for _, row in STEPS do
		local side, at, y, k = row[1] :: any, (row[2] :: any)[3], 0, 0
		for i = 2, #row do
			local s = row[i] :: any
			local q = math.clamp((t - s[1]) / (s[2] - s[1]), 0, 1)
			if q > 0 then
				at, y, k = mix(s[3], s[4], smooth(q)), lift * math.sin(math.pi * q), q
			end
		end
		local ahead = at - gone
		foot(b, side, (if side == "Right" then 1 else -1) * 0.42 * b.wide, y, -b.toe - ahead, math.clamp(34 * ahead, -34, 14) - 16 * math.sin(math.pi * k), out)
	end
end

---------------------------------------------------------------------
-- cada um do seu jeito
---------------------------------------------------------------------

local STYLES: { [string]: Style } = {}
KeeperClips.Styles = STYLES

-- SEU ZÉ: baixinho, de pança, e com sono. Ombro a 2,75 e o meio da cabeça a 3,84 do chão; a pança chega a 1 na frente dele; a lanterna tem 1,1 da mão até a boca
STYLES.Ze = {
	Round = true,
	Times = { Idle = 4.8 },
	Counts = { Idle = 84 },
	Sit = {
		Root = { 10, 0, 0, 0, -1.48, 0.3 }, Waist = { 4, 0, 0 }, R = { 0.66, 0.06, -1.55, 34, 20 }, L = { 0.74, 0.06, -1.46, 40, 26 }, Hands = { 1.3, 0.42, 0.42 },
		Hold = function(b: Body, a: number, c: number) -- a lanterna de pé no chão, do lado dele; a outra mão procura o quepe
			wield(b, 1.42, 0.86, -0.5, away(16 + 4 * a, way(-10, 0, 0)), { 1, 0.3, 0.6 })
			head(b, "Left", 0.42, 4.62 + 0.04 * c, -0.12, { 1, 0.3, -0.2 }, { 0, 0, 34 })
		end,
	},
	Steady = function() end,
	-- dorme em pé, o queixo no peito e a mão na pança que sobe e desce a cada ronco; vai tombando, tombando... quase cai, se segura, olha em volta e dorme de novo
	Idle = function(b: Body, u: number)
		local t = 4.8 * u
		local snore = hill(t, 0.7, 1.05, 1.12, 1.5) + hill(t, 1.5, 1.85, 1.92, 2.3) + hill(t, 2.3, 2.65, 2.72, 3.1)
		local tip = track(t, { { 0, 0 }, { 0.5, 0 }, { 2.7, 0.35 }, { 3.5, 1 }, { 3.66, -0.3 }, { 3.9, 0 }, { 4.8, 0 } })
		local woke = hill(t, 3.5, 3.66, 3.9, 4.45)
		local look = track(t, { { 3.6, 0 }, { 3.72, 30 }, { 3.86, 30 }, { 4, -22 }, { 4.12, -22 }, { 4.4, 0 } })
		local sway = math.sin(TAU * u) * (1 - math.abs(tip))
		b.pose.Root = { -3 - 3 * tip + 3 * woke, 0, 2.6 * sway + 11 * tip, -0.06 * tip, -0.04 - 0.03 * math.abs(tip) + 0.03 * woke, 0 }
		b.pose.Waist = { -9 - 4 * tip + 5 * snore + 12 * woke, 0, 1.6 * sway + 5 * tip }
		b.pose.Neck = { -30 + 5 * snore - 4 * tip + 38 * woke, 5 * sway + look, 7 * sway + 12 * tip }
		-- o pé que o segura
		local save = hill(t, 3.5, 3.62, 4.2, 4.5)
		local lift = 0.2 * (hop(t, 3.56, 0.07) + hop(t, 4.35, 0.12))
		foot(b, "Right", 0.42 * b.wide, 0, -b.toe + 0.04, -5 * tip, 12)
		foot(b, "Left", -0.42 * b.wide - 0.3 * save, lift, -b.toe - 0.12 * save, -60 * lift, 12 + 8 * save)
		-- a lanterna vai caindo para o chão; no susto, aponta para a porta
		local x, y, z, tilt = mix(1.06, 1.28, woke), mix(1.52, 2.3, woke), mix(-0.34, -0.62, woke), mix(-116 - 16 * tip, -82, woke)
		bear(b, x, y - 0.05 * tip, z, way(tilt, 4 * sway - 26 * (look / 30) * woke, 0), { 1, -0.6, 0.5 })
		local rest = 1 - woke
		touch(b, "Left", mix(1.5, 0.3, rest), mix(2.7, 2.04 + 0.06 * snore, rest), mix(-0.3, -1.12 - 0.05 * snore, rest), { 1, -0.35, 0.35 }, { 0, 0, 30 * rest })
	end,
	-- o passeio de quem ainda não acordou: arrasta o sapato, a pança na frente, e a lanterna varre o chão
	Walk = {
		Loops = 2, Step = 1.12, Duty = 0.46, Lift = 0.13, Land = 9, Off = -24, Air = -10, Out = 18, Track = 1.08, High = -0.05, Bounce = 0.045, Lean = 5, Head = -13, Nod = 5, Look = 24, Sway = 7, Side = 0.07, Twist = 8,
		Arms = function(b: Body, _: number, m: number, c: number, look: number)
			bear(b, 1.24, 1.6 + 0.04 * m, -0.34 - 0.1 * c, way(-108 - 4 * m, 34 * look, 0), { 1, -0.3, 0.8 })
			arm(b, "Left", { 4 + 24 * c, 26, 22 }, { 0, 0, -14 })
		end,
	},
	-- corre segurando a calça, que o cinto não segura: passinho curto, a pança pula e a lanterna vai na frente
	Run = {
		Loops = 4, Step = 1.46, Duty = 0.22, Lift = 0.52, Land = 8, Off = -40, Air = -40, Out = 14, Track = 1.1, High = -0.08, Bounce = 0.13, Lean = 5, Head = 3, Nod = 7, Look = 10, Sway = 10, Side = 0.1, Twist = 9, Pump = -7,
		Arms = function(b: Body, _: number, m: number, c: number)
			bear(b, 1.26 + 0.08 * c, 1.9 + 0.12 * m, -0.78 - 0.16 * c, way(-82 - 9 * m, 8 * c, 0), { 1, -0.4, 0.8 })
			touch(b, "Left", 1.0, 1.86, 0.2, { 1, 0.1, 0.9 }, { 0, 0, 24 })
		end,
	},
	-- estava no meio de um sonho: pula de braço e perna abertos, a lanterna no céu, cai agachado e joga a luz na cara do ladrão
	Alert = function(b: Body, u: number)
		local up, down = hop(u, 0.26, 0.24), hop(u, 0.52, 0.1)
		local aimed = smooth((u - 0.5) / 0.2)
		local wild = math.sin(7 * TAU * u) * up
		local from = 1 - smooth(u / 0.16) -- ainda com o queixo no peito
		b.pose.Root = { 6 * up, 0, 6 * wild, 0, 0.6 * up - 0.14 * down - 0.08 * aimed - 0.03, 0 }
		b.pose.Waist = { -10 * from + 18 * up - 14 * aimed, -10 * aimed, 0 }
		b.pose.Neck = { -30 * from + 16 * up + 10 * aimed, 12 * wild + 10 * aimed, 8 * wild }
		foot(b, "Right", mix(0.44, 0.95, up) * b.wide, 0.62 * up * b.tall, -b.toe + 0.1 * up + 0.24 * aimed, -30 * up, 14 + 16 * up)
		foot(b, "Left", -mix(0.44, 0.95, up) * b.wide, 0.62 * up * b.tall, -b.toe - 0.1 * up - 0.2 * aimed, -30 * up, 14 + 16 * up)
		local x, y, z, tilt, out = keys(u, { { 0, 1.1, 1.6, -0.4, -112, 0 }, { 0.24, 1.72, 3.5, -0.2, -8, 46 }, { 0.44, 1.5, 2.9, -0.6, -40, 24 }, { 0.68, 1.12, 2.24, -1.04, -78, 0 }, { 1, 1.12, 2.2, -1.02, -78, 0 } })
		bear(b, x, y, z, away(out, way(tilt, 0, 0)), { 1, -0.5, 0.4 })
		local lx, ly, lz = keys(u, { { 0, 0.5, 2.1, -1.1 }, { 0.24, 1.7, 3.4, -0.2 }, { 0.46, 1.6, 2.9, -0.4 }, { 0.7, 1.3, 2.0, -0.5 }, { 1, 1.3, 2.0, -0.5 } })
		touch(b, "Left", lx, ly, lz, { 1, -0.4, 0.4 })
	end,
	-- a porretada de lanterna: do alto da cabeça até o joelho
	SwingA = { Rows = {
		{ T = 0, Hand = { 1.62, 3.6, 0.2 }, Way = { 34, -30, 0 }, Waist = { 14, -14, 0 }, Neck = { -4, 10, 0 }, Root = { 4, -6, 0, 0, 0.02, 0.08 }, Left = { 1.3, 2.6, -0.6 }, Feet = { 0.5, -0.4, 0.48, -1.1 }, Up = { 0.1 } },
		{ T = 0.08, Hand = { 0.5, 2.8, -1.75 }, Way = { -62, 6, 0 }, Waist = { -14, 10, 0 }, Neck = { 4, -6, 0 }, Root = { -4, 6, 0, 0, -0.1, -0.16 }, Left = { 1.4, 2.2, 0.1 }, Up = { 0 } },
		{ T = 0.14, Hand = { 0.4, 1.8, -1.85 }, Way = { -88, 10, 0 }, Waist = { -30, 16, 0 }, Neck = { 12, -10, 0 }, Root = { -6, 8, 0, 0, -0.2, -0.18 } },
		{ T = 0.22, Hand = { 0.36, 1.2, -1.72 }, Way = { -100, 12, 0 }, Waist = { -36, 18, 0 }, Neck = { 16, -12, 0 }, Root = { -6, 8, 0, 0, -0.24, -0.16 } },
		{ T = 0.36, Hand = { 0.9, 1.4, -1.15 }, Way = { -90, 4, 0 }, Pole = { 0.8, -0.6, 0.6 }, Waist = { -14, 4, 0 }, Neck = { 6, -2, 0 }, Root = { 0, 0, 0, 0, -0.1, 0 } },
		{ T = 0.5, Hand = { 1.24, 1.6, -0.5 }, Way = { -88, 0, 0 }, Pole = { 1, -0.3, 0.8 }, Waist = { -4, 0, 0 }, Neck = { 0, 0, 0 }, Root = { 0, 0, 0, 0, -0.04, 0 }, Left = { 1.15, 1.8, -0.3 }, Feet = { 0.48, -0.74, 0.48, -0.8 } },
	} },
	-- a de lado: roda a pança junto, e quase vai embora com ela
	SwingB = { Rows = {
		{ T = 0, Hand = { 1.8, 2.7, 0.3 }, Way = { -50, -110, 0 }, Pole = { -0.2, -0.6, 0.8 }, Waist = { 0, -44, 0 }, Neck = { 0, 36, 0 }, Root = { 0, -14, 0, 0.04, -0.06, 0.06 }, Left = { 0.9, 2.7, -0.95 }, Feet = { 0.52, -0.3, 0.5, -1.0 }, Up = { 0 } },
		{ T = 0.08, Hand = { 0.8, 2.5, -1.68 }, Way = { -78, 16, 0 }, Pole = { 0.6, -0.7, 0.4 }, Waist = { -8, 14, 0 }, Neck = { 0, -10, 0 }, Root = { -2, 10, 0, 0, -0.1, -0.12 }, Left = { 1.3, 2.7, -0.2 } },
		{ T = 0.14, Hand = { -0.3, 2.5, -1.78 }, Way = { -80, 60, 0 }, Pole = { 0.7, -0.5, 0.2 }, Waist = { -8, 46, 4 }, Neck = { 0, -30, 0 }, Root = { -2, 22, 4, 0, -0.1, -0.1 } },
		{ T = 0.23, Hand = { -1.2, 2.7, -1.2 }, Way = { -70, 96, 0 }, Waist = { -4, 56, 8 }, Neck = { 0, -44, -4 }, Root = { 0, 30, 7, -0.05, -0.06, 0 }, Left = { 1.5, 2.9, 0.4 }, Feet = { 0.4, -0.75, 0.5, -0.84 } },
		{ T = 0.36, Hand = { 0.6, 1.7, -1.3 }, Way = { -86, 26, 0 }, Pole = { 1, -0.4, 0.5 }, Waist = { -4, 22, 0 }, Neck = { 0, -16, 0 }, Root = { 0, 10, 0, 0, -0.06, 0 } },
		{ T = 0.5, Hand = { 1.24, 1.6, -0.5 }, Way = { -88, 0, 0 }, Pole = { 1, -0.3, 0.8 }, Waist = { -4, 0, 0 }, Neck = { 0, 0, 0 }, Root = { 0, 0, 0, 0, -0.04, 0 }, Left = { 1.15, 1.8, -0.3 }, Feet = { 0.48, -0.74, 0.48, -0.8 } },
	} },
	Hit = { Back = 12, Fold = 22, Turn = 1, Low = 0.14, Side = 0.85, Face = { 3.7, -1.0 }, Weapon = function(b: Body, k: number)
		wear(b, 1.24 + 0.4 * k, 1.8 + 1.0 * k, -0.6 + 0.1 * k, away(30 * k, way(-88 + 64 * k, -20 * k, 0)))
	end },
	-- balança na pança: uma, duas, e na terceira vai
	Up = { { 0, 0 }, { 0.14, 0.12 }, { 0.27, 0 }, { 0.44, 0.22 }, { 0.54, 0.09 }, { 0.88, 1 } },
	UpHop = 0.06, UpTime = 0.68,
	-- puxa a calça para cima
	Clean = function(b: Body, q: number)
		local pull = hop(q, 0.3, 0.26) + hop(q, 0.78, 0.22)
		b.pose.Root = { 0, 0, 0, 0, -0.03 + 0.05 * pull, 0 }
		b.pose.Waist, b.pose.Neck = { 6 * pull, 0, 0 }, { -10 + 8 * pull, 0, 0 }
		touch(b, "Left", 0.98, 1.72 + 0.26 * pull, -0.46, { 1, 0.2, 0.5 }, { 0, 0, 20 })
	end,
	-- a idade: uma mão nas costas, a lanterna de bengala na coxa, e a língua de fora
	Tired = function(b: Body, u: number)
		local p, w = math.sin(2 * TAU * u), math.sin(TAU * u)
		b.pose.Root = { 0, 0, 2 * w, 0, -0.12 - 0.02 * p, 0.12 }
		b.pose.Waist = { -26 + 7 * p, 0, 3 * w }
		b.pose.Neck = { 12 - 11 * p, 6 * w, 6 * w }
		stand(b, { 0.54 * b.wide, -b.toe * 0.9, 0, 20 })
		wield(b, 1.12, 1.24 + 0.02 * p, -0.74, way(-124, -10, 0), { 0.6, -0.2, 0.8 })
		touch(b, "Left", 0.5, 2.0, 0.94, { 1, 0.3, 0.5 }, { 0, 0, 30 })
	end,
	-- agora acordou: dobra por cima da pança, joga a luz na cara de quem caiu e faz "tsc, tsc" com ela
	Gloat = function(b: Body, u: number)
		local k = during(u, 0, 1.02, 0.14)
		local tsc = math.sin(5 * TAU * u) * during(u, 0.3, 0.86, 0.08)
		b.pose.Root = { -3 * k, 0, 0, 0, -0.05 - 0.05 * k, 0.1 * k }
		b.pose.Waist = { -6 - 20 * k + 1.5 * tsc, 6 * k, 0 }
		b.pose.Neck = { -4 - 26 * k, -4 * k + 7 * tsc, 6 * k + 4 * tsc }
		stand(b, { 0.5 * b.wide, -b.toe + 0.1 * k, 0, 16 }, { 0.5 * b.wide, -b.toe - 0.16 * k, 0, 16 })
		wield(b, mix(1.24, 1.08, k) + 0.1 * tsc, mix(1.6, 1.42, k), mix(-0.5, -1.0, k), way(-88 - 26 * k, 8 * k + 9 * tsc, 0), { 1, -0.3, 0.8 })
		touch(b, "Left", mix(1.15, 0.92, k), mix(1.8, 1.96, k), mix(-0.3, 0.3, k), { 1, 0.05, 0.8 * k + 0.2 }, { 0, 0, 30 * k })
	end,
	-- entra varrendo tudo com a luz; para, puxa a calça e enche o peito
	Arrive = function(b: Body, u: number)
		local t = ARRIVE * u
		local walk = 1 - smooth((t - 0.32) / 0.14)
		local look = track(u, { { 0, -24 }, { 0.2, -30 }, { 0.42, 26 }, { 0.6, 0 }, { 1, 0 } })
		local pull = hop(u, 0.66, 0.15) + 0.7 * hop(u, 0.86, 0.13)
		b.pose.Root = { -8 * walk, 0, 5 * math.sin(TAU * t / 0.24) * walk, 0, -0.04 - 0.08 * walk + 0.05 * pull, 0 }
		b.pose.Waist = { -10 * walk + 9 * pull, 0.4 * look, 0 }
		b.pose.Neck = { -4 * walk + 5 * pull - 3 * (1 - walk), 0.8 * look, 0 }
		enter(b, t, 14, 0.24)
		bear(b, 1.24, 1.76 + 0.2 * walk, -0.56 - 0.3 * walk, way(-86 - 8 * walk, 0.9 * look, 0), { 1, -0.3, 0.8 })
		local x, y, z = keys(u, { { 0, 1.35, 2.2, 0.1 }, { 0.36, 1.35, 2.2, -0.5 }, { 0.54, 0.98, 1.72, -0.46 }, { 1, 0.98, 1.72, -0.46 } })
		touch(b, "Left", x, y + 0.24 * pull, z, { 1, 0, 0.5 }, { 0, 0, 20 * (1 - walk) })
	end,
	-- limpa a mão na pança, dá tchau com ela e apaga o assunto: a lanterna no ombro e a mão no cinto
	Dust = function(b: Body, u: number)
		local t = 1.7 * u
		local rub, bye, done = hill(t, 0, 0.12, 0.44, 0.58), hill(t, 0.46, 0.64, 1.16, 1.36), smooth((t - 1.22) / 0.3)
		local s, flap = math.sin(TAU * 4 * t) * rub, math.sin(TAU * 3.4 * t) * bye
		b.pose.Root = { 0, 0, 2 * flap, 0, -0.03, 0 }
		b.pose.Waist = { -4 - 8 * rub + 6 * done, 0, 0 }
		b.pose.Neck = { -4 - 14 * rub + 8 * bye, 0, 7 * bye - 3 * flap }
		stand(b, { 0.48 * b.wide, -b.toe, 0, 16 })
		local x, y, z, tilt = keys(t, { { 0, 1.24, 1.76, -0.56, -86 }, { 1.2, 1.24, 1.76, -0.56, -86 }, { 1.54, 1.16, 2.5, -0.62, 24 }, { 1.7, 1.16, 2.5, -0.62, 24 } })
		wear(b, x, y, z, away(16 * done, way(tilt, 0, 0)), { 1, -0.8, 0.3 })
		local lx, ly, lz = keys(t, { { 0, 0.9, 1.9, -0.6 }, { 0.12, 0.42, 2.2, -1.14 }, { 0.44, 0.42, 2.2, -1.14 }, { 0.64, 1.45, 3.6, -0.5 }, { 1.16, 1.45, 3.6, -0.5 }, { 1.5, 1.0, 1.84, -0.44 }, { 1.7, 1.0, 1.84, -0.44 } })
		touch(b, "Left", lx + 0.24 * s + 0.2 * flap, ly - 0.14 * s, lz, { 1, -0.5, 0.4 }, { 0, 0, 20 * rub - 22 * flap })
	end,
	-- o quepe pula na cabeça
	-- dorme de olho fechado, arregala no tranco, e o olho vai pesando de novo
	Eyes = {
		Idle = function(u: number): number
			return mix(0.12, 1, hill(4.8 * u, 3.5, 3.58, 4.1, 4.5))
		end,
	},
	Hat = {
		Alert = function(u: number): (number, number)
			local up = hop(u, 0.38, 0.26)
			return 0.55 * up, 14 * up
		end,
		Run = function(u: number): (number, number)
			local up = math.abs(math.sin(4 * TAU * u))
			return 0.07 * up, 0
		end,
		Arrive = function(u: number): (number, number)
			local up = hop(u, 0.3, 0.2)
			return 0.12 * up, -6 * up
		end,
	},
}

-- DONA NEIDE: a menorzinha, de saia dura e braço curto. Ombro a 2,5 e o meio da cabeça a 3,57 do chão; o braço alcança 1,2 do ombro. O chinelo tem 1,6 da mão até a
-- ponta e é chato: em pé (way(0)) a sola olha para a frente; deitado para a frente (way(-90)), para o chão
--
-- o tapa na palma: slap de 0 (o chinelo em pé, do lado) a 1 (na palma). Ele deita antes de virar para o lado, para não passar na frente da cara
local function slipper(b: Body, slap: number, up: V, down: V, wag: number)
	local lie = 1 - (1 - slap) ^ 3.2
	wield(b, mix(up[1], down[1], slap), mix(up[2], down[2], slap), mix(up[3], down[3], lie), way(mix(8, -88, lie), mix(26, 82, slap) + wag, 0), { 1, -0.7 + 0.4 * slap, 0.2 })
end
STYLES.Neide = {
	Times = { Idle = 2.4 },
	Counts = { Idle = 60 },
	Sit = {
		Root = { 52, 0, 0, 0, -1.24, 0.26 }, Waist = { -44, 0, 0 }, R = { 0.52, 0.12, -1.34, 40, 16 }, L = { 0.6, 0.12, -1.24, 46, 22 }, Hands = { 1.12, 0.4, 0.4 },
		Hold = function(b: Body, a: number, c: number) -- tonta, e ainda se abana
			bear(b, 1.22, 2.24, -0.66, way(-6 + 10 * a, 54 + 16 * c, 0), { 1, -0.6, 0.2 })
		end,
	},
	Steady = function() end,
	-- o chinelo no alto e, de repente, na outra mão: pá, pá, pá. No fim da volta, "não, não e não" com a cabeça, com o chinelo e com o pé
	Idle = function(b: Body, u: number)
		local t = 2.4 * u
		local slap, sting = 0, 0
		for _, beat in { 0.42, 1.02, 1.62 } do
			slap = math.max(slap, hill(t, beat - 0.1, beat, beat + 0.06, beat + 0.32))
			sting = math.max(sting, hill(t, beat - 0.02, beat + 0.03, beat + 0.06, beat + 0.22))
		end
		local no = hill(t, 1.8, 1.9, 2.1, 2.3)
		local shake = math.sin(TAU * 6 * u) * no
		b.pose.Root = { 0, 0, 1.5 * shake, 0, -0.02 - 0.04 * sting, 0 }
		b.pose.Waist = { -5 - 3 * slap, 5 * slap, 0 }
		b.pose.Neck = { -4 - 4 * slap + 3 * no, 15 * shake, 5 * slap }
		foot(b, "Right", 0.4 * b.wide, 0, -b.toe, 24 * hop(t, 1.95, 0.09) + 24 * hop(t, 2.17, 0.09), 14)
		foot(b, "Left", -0.4 * b.wide, 0, -b.toe - 0.06, 0, 14)
		slipper(b, slap, { 1.26, 2.3, -0.74 }, { 0.62, 2.08 - 0.05 * sting, -1.02 }, 22 * shake)
		plate(b, 0.36, 1.8 - 0.07 * sting, -1.04, 40, { 0.8, -0.8, 0.5 })
	end,
	-- a vovó boazinha: passinho miúdo, sorriso, as duas mãos para trás... e o chinelo escondido nas costas
	Walk = {
		Loops = 2, Step = 0.98, Duty = 0.4, Lift = 0.15, Land = 6, Off = -26, Air = -14, Out = 14, Track = 0.85, High = -0.02, Bounce = 0.05, Lean = -7, Head = 4, Nod = 3, Look = 28, Sway = 9, Side = 0.05, Twist = 4,
		Arms = function(b: Body, _: number, m: number)
			wear(b, 0.62, 1.96 + 0.03 * m, 0.92, way(-4 + 4 * m, 180, 0), { 1, 0.1, 0.5 })
			touch(b, "Left", 0.28, 1.92 + 0.03 * m, 0.98, { 1, 0.1, 0.5 }, { 0, 0, 0 })
		end,
	},
	-- o pique da vovó: o corpo na frente, o pezinho que não se vê, e o chinelo sacudindo lá em cima
	Run = {
		Loops = 4, Step = 1.12, Duty = 0.16, Lift = 0.36, Land = -6, Off = -40, Air = -34, Out = 10, Track = 0.8, High = -0.02, Bounce = 0.11, Lean = -20, Head = 15, Nod = 6, Look = 8, Sway = 9, Side = 0.06, Twist = 10,
		Arms = function(b: Body, _: number, m: number, c: number)
			wear(b, 1.44, 3.0 + 0.1 * m, -0.36, way(2 - 24 * m, -10 + 6 * c, 0), { 1, -0.5, 0.4 })
			arm(b, "Left", { 10 + 58 * c, 16, 88 }, { 0, 0, 0 })
		end,
	},
	-- "ai, meu Deus!": a mão no peito e o olho arregalado; aí a cara fecha, o pé bate no chão e o chinelo sobe
	Alert = function(b: Body, u: number)
		local gasp, stomp = during(u, -0.2, 0.42, 0.1), smooth((u - 0.44) / 0.18)
		local up, thud = hop(u, 0.2, 0.17), hop(u, 0.66, 0.12)
		b.pose.Root = { 4 * gasp, 0, 0, 0, 0.24 * up - 0.12 * thud - 0.03, 0.1 * gasp - 0.12 * stomp }
		b.pose.Waist = { 10 * gasp - 14 * stomp, -16 * stomp, 0 }
		b.pose.Neck = { 8 * gasp + 4 * stomp, 14 * stomp, -4 * gasp }
		foot(b, "Right", 0.42 * b.wide, 0.24 * up * b.tall, -b.toe + 0.1 + 0.2 * stomp, -30 * up, 14)
		local step = hop(u, 0.52, 0.12)
		foot(b, "Left", -0.42 * b.wide, 0.24 * up * b.tall + 0.34 * step, -b.toe + 0.1 - 0.5 * stomp, -30 * up + 14 * step, 14)
		local x, y, z, tilt, side = keys(u, { { 0, 1.2, 2.2, -0.7, 8, 26 }, { 0.2, 1.5, 2.5, -0.4, -18, -30 }, { 0.44, 1.5, 2.4, -0.4, -18, -30 }, { 0.68, 1.36, 3.3, 0.12, 36, -6 }, { 1, 1.36, 3.3, 0.12, 36, -6 } })
		bear(b, x, y, z, way(tilt, side, 0), { 1, -0.4, 0.3 })
		local lx, ly, lz = keys(u, { { 0, 0.5, 2.0, -0.95 }, { 0.16, 0.12, 2.36, -0.86 }, { 0.44, 0.12, 2.36, -0.86 }, { 0.68, 0.62, 2.5, -1.15 }, { 1, 0.62, 2.5, -1.15 } })
		touch(b, "Left", lx, ly, lz, { 1, -0.4, 0.2 })
	end,
	-- a chinelada de cima: vem de trás da cabeça, no pulinho de quem não alcança
	SwingA = { Rows = {
		{ T = 0, Hand = { 1.2, 3.3, 0.36 }, Way = { 60, -10, 0 }, Pole = { 0.3, -1, -0.2 }, Waist = { 14, -16, 0 }, Neck = { 0, 12, 0 }, Root = { 6, -4, 0, 0, 0.06, 0.06 }, Left = { 0.8, 2.6, -0.9 }, Feet = { 0.36, -0.34, 0.36, -0.9 }, Up = { 0.3 } },
		{ T = 0.08, Hand = { 0.6, 2.76, -1.62 }, Way = { -46, 6, 0 }, Pole = { 0.3, -1, 0.2 }, Waist = { -16, 12, 0 }, Neck = { 6, -8, 0 }, Root = { -6, 6, 0, 0, 0.02, -0.18 }, Left = { 1.2, 2.2, 0.2 }, Up = { 0.16 } },
		{ T = 0.14, Hand = { 0.56, 1.8, -1.6 }, Way = { -76, 8, 0 }, Waist = { -28, 16, 0 }, Neck = { 14, -10, 0 }, Root = { -8, 8, 0, 0, -0.12, -0.2 }, Up = { 0 } },
		{ T = 0.22, Hand = { 0.6, 1.34, -1.26 }, Way = { -94, 8, 0 }, Waist = { -32, 16, 0 }, Neck = { 18, -10, 0 }, Root = { -8, 8, 0, 0, -0.18, -0.18 } },
		{ T = 0.36, Hand = { 0.9, 2.1, -1.0 }, Way = { -50, 10, 0 }, Waist = { -14, 4, 0 }, Neck = { 6, -2, 0 }, Root = { 0, 0, 0, 0, -0.06, 0 } },
		{ T = 0.5, Hand = { 1.2, 2.3, -0.74 }, Way = { 4, 26, 0 }, Waist = { -5, 0, 0 }, Neck = { -4, 0, 0 }, Root = { 0, 0, 0, 0, -0.02, 0 }, Left = { 0.9, 2.0, -0.7 }, Feet = { 0.4, -0.63, 0.4, -0.69 } },
	} },
	-- uma de ida e outra de volta: pá... e pá!
	SwingB = { Rows = {
		{ T = 0, Hand = { 1.72, 2.6, 0.2 }, Way = { -30, -90, 70 }, Pole = { 0, -1, 0.4 }, Waist = { 0, -40, 0 }, Neck = { 0, 34, 0 }, Root = { 0, -12, 0, 0.04, -0.04, 0.06 }, Left = { 0.7, 2.5, -0.95 }, Feet = { 0.42, -0.3, 0.42, -0.9 }, Up = { 0 } },
		{ T = 0.08, Hand = { 0.7, 2.24, -1.5 }, Way = { -66, 14, 74 }, Pole = { 0.8, -0.8, 0.2 }, Waist = { -8, 14, 0 }, Neck = { 2, -10, 0 }, Root = { -2, 8, 0, 0, -0.08, -0.12 }, Left = { 1.1, 2.4, 0 } },
		{ T = 0.14, Hand = { -0.2, 2.24, -1.44 }, Way = { -66, 58, 74 }, Pole = { 0.8, -0.6, 0.1 }, Waist = { -6, 42, 4 }, Neck = { 2, -30, 0 }, Root = { -2, 18, 4, 0, -0.06, -0.1 }, Left = { 1.2, 2.5, 0.3 } },
		{ T = 0.19, Hand = { -0.3, 2.3, -1.34 }, Way = { -62, 74, 74 }, Waist = { -4, 46, 5 }, Neck = { 2, -32, 0 } },
		{ T = 0.27, Hand = { 0.75, 2.24, -1.54 }, Way = { -66, -8, 74 }, Waist = { -8, 0, 0 }, Neck = { 2, 0, 0 }, Root = { -2, 0, 0, 0, -0.08, -0.12 } },
		{ T = 0.34, Hand = { 1.5, 2.6, -0.86 }, Way = { -40, -50, 60 }, Pole = { 0.6, -0.8, 0.5 }, Waist = { -4, -26, -3 }, Neck = { 0, 22, 0 }, Root = { 0, -8, -3, 0, -0.04, 0 }, Left = { 0.9, 2.3, -0.7 } },
		{ T = 0.5, Hand = { 1.2, 2.3, -0.74 }, Way = { 4, 26, 0 }, Pole = { 1, -0.7, 0.2 }, Waist = { -5, 0, 0 }, Neck = { -4, 0, 0 }, Root = { 0, 0, 0, 0, -0.02, 0 }, Left = { 0.9, 2.0, -0.7 }, Feet = { 0.4, -0.63, 0.4, -0.69 } },
	} },
	Hit = { Back = 14, Fold = 16, Turn = -1, Low = 0.1, Side = 0.7, Face = { 3.5, -0.98 }, Weapon = function(b: Body, k: number)
		wear(b, 1.2 + 0.24 * k, 2.3 + 0.5 * k, -0.7 + 0.2 * k, away(26 * k, way(4 + 20 * k, 26 - 40 * k, 0)))
	end },
	-- levanta na bengala do orgulho: devagar, e de um tranco
	Up = { { 0, 0 }, { 0.3, 0.1 }, { 0.44, 0.02 }, { 0.92, 1 } },
	UpHop = 0.1, UpTime = 0.6,
	-- acha os óculos no nariz e bate o pó da saia
	Clean = function(b: Body, q: number)
		local low = smooth((q - 0.42) / 0.16)
		local pat = hop(q, 0.66, 0.09) + hop(q, 0.86, 0.09)
		b.pose.Root = { 0, 0, 0, 0, -0.02, 0 }
		b.pose.Waist, b.pose.Neck = { -4 - 8 * low, 8 * low, 0 }, { -4 - 14 * low, 14 * low, 0 }
		wear(b, 1.2, 2.3, -0.74, way(8, 26, 0), { 1, -0.7, 0.2 })
		local out, up, near = mix(0.56, 1.28, low), mix(3.36, 1.6, low), mix(-0.96, -0.5, low)
		local place = { 1, -0.4, 0.3 }
		if low < 0.5 then
			head(b, "Left", out, up, near, place, { 0, 0, 20 })
		else
			touch(b, "Left", out + 0.16 * pat, up, near, place, { 0, 0, 20 })
		end
	end,
	-- a pressão: se abana com o chinelo, a outra mão segura as costas
	Tired = function(b: Body, u: number)
		local p, fan = math.sin(2 * TAU * u), math.sin(5 * TAU * u)
		b.pose.Root = { 0, 0, 0, 0, -0.1 - 0.02 * p, 0.06 }
		b.pose.Waist = { -20 + 5 * p, -6, 0 }
		b.pose.Neck = { 16 - 8 * p, 10, 8 }
		stand(b, { 0.46 * b.wide, -b.toe * 0.94, 0, 18 })
		bear(b, 1.22, 2.36, -0.74, way(6, 44 + 26 * fan, 0), { 1, -0.8, 0.2 })
		touch(b, "Left", 0.52, 1.92, 0.86, { 1, 0.3, 0.5 }, { 0, 0, 30 })
	end,
	-- por cima de quem caiu, batendo o chinelo na mão: "quer mais?"
	Gloat = function(b: Body, u: number)
		local k = during(u, 0, 1.02, 0.12)
		local slap = 0
		for _, beat in { 0.28, 0.46, 0.64, 0.82 } do
			slap = math.max(slap, hill(u, beat - 0.06, beat, beat + 0.03, beat + 0.12))
		end
		slap *= k
		b.pose.Root = { 0, 0, 0, 0, -0.02 - 0.03 * slap, 0 }
		b.pose.Waist = { -5 - 13 * k - 2 * slap, 4 * slap, 0 }
		b.pose.Neck = { -4 - 25 * k, 0, 7 * k }
		stand(b, { 0.42 * b.wide, -b.toe + 0.08 * k, 0, 16 }, { 0.42 * b.wide, -b.toe - 0.16 * k, 0, 16 })
		slipper(b, slap, { 1.34, 2.16, -0.86 }, { 0.62, 1.98, -1.12 }, 0)
		plate(b, 0.36, 1.72 - 0.05 * slap, -1.14, 40, { 0.8, -0.8, 0.5 })
	end,
	-- entra no passinho, o chinelo no ombro; para, empurra os óculos no nariz e confere a sala
	Arrive = function(b: Body, u: number)
		local t = ARRIVE * u
		local walk = 1 - smooth((t - 0.3) / 0.14)
		local look = track(u, { { 0, 0 }, { 0.44, 0 }, { 0.6, 26 }, { 0.72, 26 }, { 0.9, -20 }, { 1, 0 } })
		b.pose.Root = { -6 * walk, 0, 6 * math.sin(TAU * t / 0.24) * walk, 0, -0.03 - 0.05 * walk, 0 }
		b.pose.Waist = { -10 * walk - 4 * (1 - walk), 0.3 * look, 0 }
		b.pose.Neck = { 6 * walk - 12 * (1 - walk), look, 0 }
		enter(b, t, 12, 0.2)
		local x, y, z, tilt, side = keys(u, { { 0, 1.16, 2.4, -0.62, 38, -16 }, { 0.36, 1.16, 2.4, -0.62, 38, -16 }, { 0.6, 1.2, 2.3, -0.74, 8, 26 }, { 1, 1.2, 2.3, -0.74, 8, 26 } })
		wear(b, x, y, z, way(tilt, side, 0), { 1, -0.6, 0.3 })
		local fix = during(u, 0.46, 0.8, 0.12)
		head(b, "Left", mix(1.2, 0.56, fix), mix(2.0, 3.36, fix), mix(-0.4, -0.96, fix), { 1, -0.6, 0.1 }, { 0, 0, 20 * fix })
	end,
	-- passa a mão na sola, dá tchau e guarda o assunto: o chinelo no ombro e a mão na cintura
	Dust = function(b: Body, u: number)
		local t = 1.7 * u
		local rub, bye, done = hill(t, 0, 0.12, 0.44, 0.58), hill(t, 0.46, 0.64, 1.16, 1.36), smooth((t - 1.22) / 0.3)
		local s, flap = math.sin(TAU * 4 * t) * rub, math.sin(TAU * 3.4 * t) * bye
		b.pose.Root = { 0, 0, 1.5 * flap, 0, -0.02, 0 }
		b.pose.Waist = { -4 - 6 * rub + 4 * done, 0, 0 }
		b.pose.Neck = { -2 - 14 * rub + 6 * bye - 4 * done, 0, 8 * bye - 3 * flap }
		stand(b, { 0.42 * b.wide, -b.toe, 0, 16 })
		local x, y, z, tilt, side = keys(t, { { 0, 0.9, 2.1, -0.94, -80, 70 }, { 0.46, 0.9, 2.1, -0.94, -80, 70 }, { 0.68, 1.3, 1.9, -0.6, -60, 10 }, { 1.2, 1.3, 1.9, -0.6, -60, 10 }, { 1.52, 1.12, 2.36, -0.62, 34, -16 }, { 1.7, 1.12, 2.36, -0.62, 34, -16 } })
		wear(b, x, y, z, way(tilt, side, 0), { 1, -0.6, 0.3 })
		local lx, ly, lz = keys(t, { { 0, 0.3, 1.84, -1.0 }, { 0.44, 0.3, 1.84, -1.0 }, { 0.64, 1.16, 3.24, -0.56 }, { 1.16, 1.16, 3.24, -0.56 }, { 1.5, 0.98, 1.8, -0.36 }, { 1.7, 0.98, 1.8, -0.36 } })
		touch(b, "Left", lx - 0.26 * s + 0.16 * flap, ly, lz, { 1, -0.4, 0.4 }, { 0, 90 * rub, -24 * flap + 20 * done })
	end,
	-- o coque balança
	Hat = {
		Alert = function(u: number): (number, number)
			local up = hop(u, 0.24, 0.2)
			return 0.3 * up, -8 * up
		end,
		Run = function(u: number): (number, number)
			return 0.04 * math.abs(math.sin(4 * TAU * u)), 3 * math.sin(4 * TAU * u)
		end,
	},
}

-- TONHÃO: o armário de perna fina. Ombro a 3,8 e o meio da cabeça a 4,9 do chão; o braço alcança 1,8 e não fecha: a mão mal chega na outra na frente do peito. O
-- peito vai até 1 na frente dele, e a mão aberta tem 0,55 do meio até a ponta dos dedos
--
-- a pose dele: mão sobre mão na frente do paletó
local function crossed(b: Body, up: number?)
	local y = up or 0
	lay(b, "Left", 0.36, 2.44 + y, -0.88, { -0.9, -0.44, -0.1 }, { 0, 0, 1 }, { 1, -0.45, 0.35 }, true)
	lay(b, "Right", 0.34, 2.56 + y, -1.18, { -0.9, -0.44, 0.05 }, { 0, 0, 1 }, { 1, -0.45, 0.35 }, true)
end
-- a mesma pose no mundo, para o fim dos golpes (com o corpo reto as duas são iguais)
local CROSS = { Hand = { 0.34, 2.54, -1.2 }, Fingers = { -0.9, -0.44, 0.05 }, Palm = { 0, 0, 1 }, Left = { 0.36, 2.42, -0.9 }, LFingers = { -0.9, -0.44, -0.1 }, LPalm = { 0, 0, 1 } }
STYLES.Tonhao = {
	Times = { Idle = 6 },
	Counts = { Idle = 88 },
	Sit = {
		Root = { 12, 0, 0, 0, -1.5, 0.3 }, Waist = { 0, 0, 0 }, R = { 0.98, 0.08, -1.94, 38, 24 }, L = { 1.08, 0.08, -1.78, 48, 34 }, Hands = { 1.5, 0.46, 0.1 },
		Hold = function(b: Body, a: number, c: number) -- as mãozonas no chão, como um urso de pelúcia
			lay(b, "Right", 1.5, 0.42 + 0.06 * a, -0.1, { 0.3, -0.35, -1 }, { 0, -1, 0 }, { 1, 0.2, 0.9 })
			lay(b, "Left", 1.5, 0.42 - 0.06 * a, -0.1 + 0.05 * c, { 0.3, -0.35, -1 }, { 0, -1, 0 }, { 1, 0.2, 0.9 })
		end,
	},
	Steady = function() end,
	-- mão sobre mão; olha para um lado e o peito desse lado dança, olha para o outro e dança também; aí estala o pescoço: crec, crec
	Idle = function(b: Body, u: number)
		local t = 6 * u
		local breath = math.sin(2 * TAU * u)
		local look = hill(t, 0.6, 1, 1.9, 2.3) - hill(t, 2.5, 2.9, 3.7, 4.1)
		local crack = hill(t, 4.6, 4.75, 5, 5.15) - hill(t, 5.15, 5.3, 5.5, 5.75)
		local left = hop(t, 1.22, 0.1) + hop(t, 1.45, 0.1) + hop(t, 1.68, 0.1)
		local right = hop(t, 3.02, 0.1) + hop(t, 3.25, 0.1) + hop(t, 3.48, 0.1)
		local shrug = math.abs(crack)
		b.pose.Root = { 0, 0, 2 * (right - left), 0, -0.02 + 0.012 * breath + 0.03 * (left + right), 0 }
		b.pose.Waist = { 2 + 1.6 * breath + 3 * (left + right) + 2 * shrug, 6 * look + 5 * (left - right), 5 * (left - right) - 4 * crack }
		b.pose.Neck = { -1 + 5 * (left + right), 34 * look, 22 * crack }
		stand(b, { 0.6 * b.wide, -b.toe, 0, 20 })
		crossed(b, 0.02 * breath + 0.05 * (left + right) + 0.05 * shrug)
	end,
	-- o passeio de gorila: o peito na frente, os ombros balançam e os braços não encostam no corpo
	Walk = {
		Loops = 2, Step = 0.98, Duty = 0.42, Lift = 0.17, Land = 12, Off = -24, Air = -8, Out = 22, Track = 1.35, High = -0.02, Bounce = 0.05, Lean = 7, Head = -6, Nod = 3, Look = 24, Sway = 9, Side = 0.1, Twist = 13,
		Arms = function(b: Body, _: number, m: number, c: number)
			arm(b, "Right", { 4 - 24 * c, 27 + 3 * m, 30 }, { 8, 0, -8 })
			arm(b, "Left", { 4 + 24 * c, 27 - 3 * m, 30 }, { 8, 0, -8 })
		end,
	},
	-- em cima, um armário que não se mexe; embaixo, duas perninhas que não se veem
	Run = {
		Loops = 4, Step = 0.94, Duty = 0.17, Lift = 0.5, Land = 2, Off = -40, Air = -44, Out = 8, Track = 0.9, High = -0.06, Bounce = 0.07, Lean = 5, Head = -4, Nod = 3, Look = 6, Sway = 7, Side = 0.06, Twist = 7,
		Arms = function(b: Body, _: number, m: number, c: number)
			arm(b, "Right", { 4 - 20 * c, 50 + 4 * m, 46 - 10 * c, -6 }, { 12, 0, -14 })
			arm(b, "Left", { 4 + 20 * c, 50 - 4 * m, 46 + 10 * c, -6 }, { 12, 0, -14 })
		end,
	},
	-- os óculos pulam no nariz; aí a cara fecha, o pé bate no chão e uma mãozona estala na outra
	Alert = function(b: Body, u: number)
		local gasp, clap = hill(u, -0.1, 0.12, 0.34, 0.5), smooth((u - 0.4) / 0.14)
		local up, thud = hop(u, 0.2, 0.18), hop(u, 0.58, 0.1)
		local grind = math.sin(3 * TAU * u) * smooth((u - 0.62) / 0.1)
		b.pose.Root = { 3 * gasp, 0, 0, 0, 0.16 * up - 0.09 * thud - 0.03 - 0.04 * clap, 0.08 * gasp - 0.1 * clap }
		b.pose.Waist = { 12 * gasp - 9 * clap, 0, 3 * grind }
		b.pose.Neck = { 10 * gasp + 4 * clap, 0, 8 * grind }
		foot(b, "Right", mix(0.6, 0.7, clap) * b.wide, 0.16 * up * b.tall, -b.toe + 0.12 * clap, -26 * up, 20)
		local step = hop(u, 0.46, 0.12)
		foot(b, "Left", -mix(0.6, 0.7, clap) * b.wide, 0.16 * up * b.tall + 0.3 * step, -b.toe - 0.3 * clap, -26 * up + 16 * step, 20)
		-- do cruzado, abrem no susto e se encontram na frente do peito
		local x, y, z, fx, fy, fz, px, py, pz = keys(u, {
			{ 0, 0.34, 2.54, -1.1, -0.9, -0.44, 0, 0, 0, 1 }, { 0.22, 1.9, 3.3, -0.7, 0.5, 0.7, -0.5, 0, -0.2, -1 }, { 0.38, 1.7, 3.3, -0.95, 0.1, 0.6, -0.8, -0.8, -0.2, -0.5 },
			{ 0.52, 0.25, 3.12, -1.6, -0.1, 0.5, -0.85, -1, 0, 0 }, { 1, 0.25, 3.12, -1.6, -0.1, 0.5, -0.85, -1, 0, 0 },
		})
		for side, k in { Right = 1, Left = -1 } do
			lay(b, side, x, y + 0.07 * grind * k, z + (if k == 1 then -0.08 else 0.08) * clap, { fx, fy + 0.3 * grind * k, fz }, { px, py, pz }, { 1, -0.7, 0.3 })
		end
	end,
	-- o tapa de mão aberta: vem lá de trás e leva ele junto
	SwingA = { Open = true, Rows = {
		{ T = 0, Hand = { 2.3, 3.9, 0.7 }, Fingers = { 0.7, 0.6, 0.3 }, Palm = { 0.2, 0, -1 }, Pole = { 0.6, -1, 0.3 }, Left = { 1.0, 3.2, -1.3 }, LFingers = { 0.2, 0.9, -0.5 }, LPalm = { 0, 0, -1 }, Waist = { 6, -38, 0 }, Neck = { 0, 32, 0 },
			Root = { 2, -14, 0, 0.03, -0.05, 0.08 }, Feet = { 0.72, -0.4, 0.66, -1.1 }, Up = { 0 } },
		{ T = 0.08, Hand = { 0.5, 3.7, -2.24 }, Fingers = { -0.25, 0.35, -1 }, Palm = { -1, 0, 0.1 }, Left = { 1.7, 3.0, -0.5 }, LFingers = { 0.6, -0.2, -0.8 }, LPalm = { 0, -1, 0 }, Waist = { -10, 20, 0 }, Neck = { 2, -14, 0 },
			Root = { -4, 12, 0, 0, -0.1, -0.2 } },
		{ T = 0.14, Hand = { -0.7, 3.6, -2.0 }, Fingers = { -0.9, 0.25, -0.5 }, Palm = { -0.5, 0, 0.9 }, Left = { 1.9, 3.0, 0.1 }, Waist = { -10, 44, 4 }, Neck = { 2, -34, 0 }, Root = { -4, 22, 4, 0, -0.1, -0.18 } },
		{ T = 0.23, Hand = { -1.35, 3.6, -1.2 }, Fingers = { -1, 0.2, 0.1 }, Palm = { 0, 0, 1 }, Left = { 1.9, 3.1, 0.5 }, LFingers = { 0.9, -0.3, -0.3 }, Waist = { -6, 52, 7 }, Neck = { 0, -44, -4 }, Root = { 0, 28, 6, -0.03, -0.06, -0.08 } },
		{ T = 0.37, Hand = { 0.5, 2.9, -1.5 }, Fingers = { -0.9, -0.1, -0.3 }, Palm = { 0, 0, 1 }, Left = { 1.2, 2.7, -0.9 }, LFingers = { -0.3, -0.5, -0.7 }, LPalm = { -0.6, 0, 0.6 }, Waist = { -2, 16, 0 }, Neck = { 0, -12, 0 }, Root = { 0, 8, 0, 0, -0.05, 0 } },
		{ T = 0.5, Hand = CROSS.Hand, Fingers = CROSS.Fingers, Palm = CROSS.Palm, Left = CROSS.Left, LFingers = CROSS.LFingers, LPalm = CROSS.LPalm, Pole = { 1, -0.45, 0.35 }, Waist = { 2, 0, 0 }, Neck = { 0, 0, 0 }, Root = { 0, 0, 0, 0, -0.02, 0 },
			Feet = { 0.66, -0.74, 0.66, -0.74 } },
	} },
	-- a barrigada: abre os braços, pula e vai com o peito
	SwingB = { Open = true, Rows = {
		{ T = 0, Hand = { 1.9, 3.0, 0.7 }, Fingers = { 0.5, -0.6, 0.6 }, Palm = { -0.5, 0, -0.8 }, Pole = { 0.4, -0.3, 1 }, Left = { 1.9, 3.0, 0.7 }, LFingers = { 0.5, -0.6, 0.6 }, LPalm = { -0.5, 0, -0.8 }, Waist = { -16, 0, 0 }, Neck = { 10, 0, 0 },
			Root = { -6, 0, 0, 0, -0.16, 0.16 }, Feet = { 0.6, -0.6, 0.6, -0.8 }, Up = { 0 } },
		{ T = 0.08, Hand = { 2.3, 3.7, -0.4 }, Fingers = { 0.9, 0.4, 0.4 }, Palm = { 0, -0.3, -1 }, Left = { 2.3, 3.7, -0.4 }, LFingers = { 0.9, 0.4, 0.4 }, LPalm = { 0, -0.3, -1 }, Waist = { 12, 0, 0 }, Neck = { -14, 0, 0 },
			Root = { 12, 0, 0, 0, 0.12, -1.24 }, Feet = { 0.7, -1.5, 0.7, -1.7 }, Up = { 0.34 } },
		{ T = 0.15, Hand = { 2.2, 4.1, -0.7 }, Left = { 2.2, 4.1, -0.7 }, Waist = { 16, 0, 0 }, Neck = { -20, 0, 0 }, Root = { 14, 0, 0, 0, 0.08, -1.3 }, Feet = { 0.7, -1.7, 0.7, -1.8 }, Up = { 0.24 } },
		{ T = 0.24, Hand = { 2.2, 3.0, -1.0 }, Left = { 2.2, 3.0, -1.0 }, Fingers = { 0.7, -0.3, -0.5 }, LFingers = { 0.7, -0.3, -0.5 }, Palm = { 0, -1, 0 }, LPalm = { 0, -1, 0 }, Pole = { 0.8, -0.3, 0.7 }, Waist = { 0, 0, 0 }, Neck = { -6, 0, 0 },
			Root = { 4, 0, 0, 0, -0.14, -1.02 }, Feet = { 0.7, -1.8, 0.7, -1.9 }, Up = { 0 } },
		{ T = 0.38, Hand = { 1.3, 2.7, -1.0 }, Left = { 1.3, 2.7, -1.0 }, Fingers = { -0.4, -0.4, -0.7 }, LFingers = { -0.4, -0.4, -0.7 }, Palm = { -0.6, 0, 0.7 }, LPalm = { -0.6, 0, 0.7 }, Waist = { -4, 0, 0 }, Neck = { 0, 0, 0 },
			Root = { -4, 0, 0, 0, -0.02, -0.3 }, Feet = { 0.66, -0.9, 0.66, -1.0 }, Up = { 0.16 } },
		{ T = 0.5, Hand = CROSS.Hand, Fingers = CROSS.Fingers, Palm = CROSS.Palm, Left = CROSS.Left, LFingers = CROSS.LFingers, LPalm = CROSS.LPalm, Pole = { 1, -0.45, 0.35 }, Waist = { 2, 0, 0 }, Neck = { 0, 0, 0 }, Root = { 0, 0, 0, 0, -0.02, 0 },
			Feet = { 0.66, -0.74, 0.66, -0.74 }, Up = { 0 } },
	} },
	Hit = { Back = 6, Fold = 8, Turn = 1, Low = 0.06, Side = 0.95, Face = { 4.62, -0.9 }, Weapon = function(b: Body, k: number)
		arm(b, "Right", { 14 + 10 * k, 24 + 34 * k, 40 }, { 0, 0, 0 })
	end },
	-- a perna não aguenta o resto: sobe, desce, sobe um pouco mais... e vai
	Up = { { 0, 0 }, { 0.15, 0.16 }, { 0.26, 0 }, { 0.44, 0.34 }, { 0.54, 0.14 }, { 0.9, 1 } },
	UpHop = 0.04, UpTime = 0.66,
	-- puxa o paletó para baixo, duas vezes
	Clean = function(b: Body, q: number)
		local pull = hop(q, 0.42, 0.2) + hop(q, 0.8, 0.18)
		b.pose.Root = { 0, 0, 0, 0, -0.03 + 0.03 * pull, 0 }
		b.pose.Waist, b.pose.Neck = { 2 + 7 * pull, 0, 0 }, { -10 + 12 * pull, 0, 0 }
		stand(b, { 0.6 * b.wide, -b.toe, 0, 20 })
		for _, side in { "Right", "Left" } do
			lay(b, side, 0.62, 2.96 - 0.24 * pull, -1.08, { -0.5, -0.75, 0 }, { 0, 0, 1 }, { 1, -0.3, 0.4 }, true)
		end
	end,
	-- as mãos no joelho, o peito enche como um fole e a perninha treme
	Tired = function(b: Body, u: number)
		local p, shiver = math.sin(2 * TAU * u), math.sin(9 * TAU * u)
		b.pose.Root = { 0, 0, 0.7 * shiver, 0.012 * shiver, -0.17 - 0.015 * p, 0.12 }
		b.pose.Waist = { -34 + 6 * p, 0, 0 }
		b.pose.Neck = { 22 - 10 * p, 0, 5 * math.sin(TAU * u) }
		stand(b, { 0.66 * b.wide, -b.toe * 0.9, 0, 24 })
		for _, side in { "Right", "Left" } do
			lay(b, side, 0.86, 1.66, -0.66, { -0.35, -0.8, -0.3 }, { -0.4, -0.2, 0.8 }, { 1, 0.1, 0.5 })
		end
	end,
	-- por cima de quem caiu: crec para um lado, crec para o outro, e o peito dança para ele ver
	Gloat = function(b: Body, u: number)
		local k = during(u, 0, 1.02, 0.12)
		local crack = hill(u, 0.12, 0.2, 0.26, 0.34) - hill(u, 0.34, 0.42, 0.48, 0.56)
		local left, right = hop(u, 0.62, 0.05) + hop(u, 0.82, 0.05), hop(u, 0.72, 0.05) + hop(u, 0.92, 0.05)
		b.pose.Root = { 0, 0, 2 * (right - left), 0, -0.02 + 0.03 * (left + right), 0.05 * k }
		b.pose.Waist = { 2 - 12 * k + 3 * (left + right), 6 * (left - right), 5 * (left - right) - 5 * crack }
		b.pose.Neck = { -1 - 27 * k, 0, 24 * crack }
		stand(b, { 0.6 * b.wide + 0.06 * k, -b.toe + 0.06 * k, 0, 20 }, { 0.6 * b.wide + 0.06 * k, -b.toe - 0.12 * k, 0, 20 })
		crossed(b, 0.05 * (left + right) + 0.05 * math.abs(crack))
	end,
	-- não passa na porta de frente: entra de lado, espremido; lá dentro vira, solta o peito e puxa o paletó
	Arrive = function(b: Body, u: number)
		local t = ARRIVE * u
		local side = 1 - smooth((t - 0.26) / 0.18)
		local pop, pull = hop(u, 0.6, 0.12), hop(u, 0.84, 0.13)
		local open = during(u, 0.44, 0.7, 0.1)
		b.pose.Root = { 0, -58 * side, 0, 0, -0.05 - 0.05 * side + 0.05 * pop, 0 }
		b.pose.Waist = { -6 * side + 13 * pop + 5 * pull, -12 * side, 0 }
		b.pose.Neck = { -4 + 8 * pop, 62 * side, 0 }
		enter(b, t, 16, 0.24)
		for _, name in { "Right", "Left" } do
			local tug = smooth((u - 0.66) / 0.1)
			local x, y, z = mix(mix(0.44, 1.75, open), 0.62, tug), mix(mix(3.1, 2.9, open), 2.96 - 0.24 * pull, tug), mix(mix(-1.0, -0.3, open), -1.08, tug)
			lay(b, name, x, y, z, { mix(-0.6, 0.3, open), mix(0.75, -0.9, math.max(open, tug)), 0 }, { -0.4 * open, 0, 1 }, { 1, -0.6, 0.4 }, true)
		end
	end,
	-- bate uma mãozona na outra, dá um tchauzinho de dedinho e volta para a pose
	Dust = function(b: Body, u: number)
		local t = 1.7 * u
		local rub, bye = hill(t, 0, 0.12, 0.44, 0.58), hill(t, 0.46, 0.64, 1.16, 1.36)
		local s, flap = math.sin(TAU * 4 * t) * rub, math.sin(TAU * 3.4 * t) * bye
		b.pose.Root = { 0, 0, 1.5 * flap, 0, -0.02, 0 }
		b.pose.Waist = { 2 - 7 * rub, 0, 0 }
		b.pose.Neck = { -2 - 12 * rub + 4 * bye, 0, 9 * bye - 3 * flap }
		stand(b, { 0.6 * b.wide, -b.toe, 0, 20 })
		local x, y, z, fx, fy, fz, px, pz = keys(t, {
			{ 0, 0.3, 2.9, -1.4, -0.2, 0.3, -0.9, -1, 0.2 }, { 0.44, 0.3, 2.9, -1.4, -0.2, 0.3, -0.9, -1, 0.2 }, { 0.66, 1.75, 4.3, -0.8, 0.25, 1, 0, 0, -1 }, { 1.16, 1.75, 4.3, -0.8, 0.25, 1, 0, 0, -1 },
			{ 1.34, 1.1, 3.2, -1.2, -0.6, 0.3, -0.5, -0.6, 0.7 }, { 1.52, 0.34, 2.56, -1.18, -0.9, -0.44, 0.05, 0, 1 }, { 1.7, 0.34, 2.56, -1.18, -0.9, -0.44, 0.05, 0, 1 },
		})
		lay(b, "Right", x + 0.1 * flap, y - 0.16 * s, z, { fx + 0.5 * flap, fy, fz }, { px, 0, pz }, { 1, -0.7, 0.4 }, true)
		local lx, ly, lz, gx, gy, gz, qx, qz = keys(t, {
			{ 0, 0.3, 2.9, -1.4, -0.2, 0.3, -0.9, -1, 0.2 }, { 0.44, 0.3, 2.9, -1.4, -0.2, 0.3, -0.9, -1, 0.2 }, { 0.7, 0.36, 2.44, -0.88, -0.9, -0.44, -0.1, 0, 1 }, { 1.7, 0.36, 2.44, -0.88, -0.9, -0.44, -0.1, 0, 1 },
		})
		lay(b, "Left", lx, ly + 0.16 * s, lz, { gx, gy, gz }, { qx, 0, qz }, { 1, -0.5, 0.4 }, true)
	end,
	-- os óculos pulam na ponta do nariz
	Hat = {
		Alert = function(u: number): (number, number)
			local up = hop(u, 0.22, 0.18)
			return 0.2 * up, 5 * up
		end,
		Run = function(u: number): (number, number)
			return 0.03 * math.abs(math.sin(4 * TAU * u)), 0
		end,
	},
}

-- EL TROVÃO: largo e de capa. Ombro a 3,24 do chão e a 0,99 do meio, a boca a 3,9 (a guarda fica abaixo dela) e o braço alcança 1,53. A gola vai até 1,15 para cada lado:
-- braço para cima, só aberto. A capa pede o tronco em pé ou para a frente: deitado para trás, só no ar
local GUARD = { Hand = { 0.5, 3.2, -1.36 }, Fingers = { -0.2, 0.95, -0.35 }, Palm = { -0.8, 0, 0.6 }, Left = { 0.52, 3.28, -1.44 }, LFingers = { -0.2, 0.95, -0.35 }, LPalm = { -0.8, 0, 0.6 } }
local ELBOWS = { 0.9, -1, 0.15 }

-- os dois punhos na frente do peito, indo com o tronco; right e left = quanto cada um sobe
local function guarded(b: Body, right: number, left: number)
	lay(b, "Right", 0.5, 3.3 + right, -1.12, GUARD.Fingers, GUARD.Palm, ELBOWS, true)
	lay(b, "Left", 0.52, 3.38 + left, -1.2, GUARD.LFingers, GUARD.LPalm, ELBOWS, true)
end

-- um braço entre o punho no cinturão (k = 0) e o muque à mostra (k = 1: o cotovelo na altura do ombro e o punho do lado da cabeça)
local function muscle(b: Body, side: string, k: number, up: number)
	lay(b, side, mix(1.16, 1.74, k), mix(2.36, 4.12 + up, k), mix(-0.4, -0.34, k) - 0.3 * k * (1 - k), { mix(-0.9, -0.4, k), mix(-0.4, 1, k), -0.05 }, { mix(0.1, -1, k), mix(-0.6, 0, k), mix(0.8, 0.3, k) }, { 1, mix(0, -0.25, k), mix(0.9, 0.2, k) }, true)
end

STYLES.Trovao = {
	Times = { Idle = 1.6 },
	Counts = { Idle = 40 },
	Sit = {
		Root = { -6, 0, 0, 0, -1.5, 0.3 }, Waist = { -13, 0, 0 }, R = { 1.3, 0.08, -1.46, 42, 34 }, L = { 1.4, 0.08, -1.28, 50, 42 }, Hands = { 0.4, 0.42, -0.8 },
		Hold = function(b: Body, a: number, c: number) -- os punhos no chão, entre as pernas: quer levantar e o mundo não deixa
			lay(b, "Right", 0.44, 0.4 + 0.05 * a, -0.78, { 0.1, -1, -0.15 }, { -0.4, 0, 1 }, { 1, 0.2, 0.5 })
			lay(b, "Left", 0.44, 0.4 - 0.05 * a, -0.78 + 0.05 * c, { 0.1, -1, -0.15 }, { -0.4, 0, 1 }, { 1, 0.2, 0.5 })
		end,
	},
	Steady = function() end,
	-- guarda fechada, pulinho de um pé para o outro, e um soco no ar por volta
	Idle = function(b: Body, u: number)
		local t = 1.6 * u
		local side, mid = math.sin(TAU * u), math.abs(math.cos(TAU * u))
		local jab = hill(t, 0.9, 1.09, 1.12, 1.36)
		b.pose.Root = { -4, 9 * side + 6 * jab, -2 * side, 0.12 * side, -0.15 + 0.13 * mid, -0.12 * jab }
		b.pose.Waist = { -8, -12 - 6 * side + 42 * jab, 3 * side }
		b.pose.Neck = { 9, 10 - 3 * side - 38 * jab, 4 * side }
		foot(b, "Right", 0.62 + 0.03 * side, 0.2 * math.max(0, -side), -b.toe + 0.36, -13 * mid - 16 * math.max(0, -side), 24)
		foot(b, "Left", -0.6 + 0.03 * side, 0.2 * math.max(0, side), -b.toe - 0.24, -10 * mid - 16 * math.max(0, side), 8)
		guarded(b, 0.05 * math.sin(2 * TAU * u), 0.05 * math.cos(2 * TAU * u))
		if jab > 0 then -- o soco: o punho gira e o braço estica todo
			local free = b.pose
			b.pose = table.clone(free)
			lay(b, "Right", 0.2, 3.66, -2.24, { -0.05, 0.12, -1 }, { -0.1, -1, 0 }, { 0.8, -1, 0 })
			local out = b.pose
			b.pose = free
			for _, joint in { "RightShoulder", "RightElbow", "RightWrist" } do
				local a, c = b.pose[joint], out[joint]
				b.pose[joint] = { mix(a[1], c[1], jab), mix(a[2], c[2], jab), mix(a[3], c[3], jab) }
			end
		end
	end,
	-- a passarela: olha para um lado e mostra o muque desse braço, olha para o outro e mostra o outro
	Walk = {
		Loops = 2, Step = 1.14, Duty = 0.42, Lift = 0.2, Land = 16, Off = -28, Air = -6, Out = 14, Track = 0.74, High = -0.02, Bounce = 0.06, Lean = 5, Head = -5, Nod = 4, Look = 38, Sway = 6, Side = 0.06, Twist = 7,
		Arms = function(b: Body, _: number, m: number, _: number, look: number)
			muscle(b, "Left", 0.5 + 0.5 * look, 0.05 * m)
			muscle(b, "Right", 0.5 - 0.5 * look, -0.05 * m)
		end,
	},
	-- corre de super-herói: um punho lá na frente, o outro no cinturão, e cada passo é um salto
	Run = {
		Loops = 1, Step = 2.3, Duty = 0.12, Lift = 0.6, Land = 4, Off = -46, Air = -62, Out = 4, Track = 0.66, High = 0.1, Bounce = 0.32, Lean = -24, Head = 18, Nod = -6, Look = 0, Sway = 4, Side = 0.05, Twist = 5, Pump = 5,
		Arms = function(b: Body, _: number, m: number, c: number)
			b.pose.Waist[2] += 16
			b.pose.Neck[2] -= 14
			lay(b, "Right", 0.42, 3.64 + 0.05 * m, -2.02 - 0.04 * c, { -0.05, 0.16, -1 }, { -0.1, -1, 0 }, { 0.8, -1, 0 })
			lay(b, "Left", 1.14, 2.3 + 0.03 * m, 0.12, { -0.7, -0.7, -0.1 }, { 0, -0.2, 1 }, { 0.9, 0.1, 1 })
		end,
	},
	-- pula de braço aberto, cai de perna aberta e junta os punhos na frente da barriga, tremendo de força
	Alert = function(b: Body, u: number)
		local up, thud = hop(u, 0.24, 0.22), hop(u, 0.53, 0.1)
		local crab = smooth((u - 0.38) / 0.16)
		local shake = math.sin(10 * TAU * u) * smooth((u - 0.6) / 0.08)
		b.pose.Root = { 4 * up - 5 * crab, 0, 0, 0, 0.44 * up - 0.18 * crab - 0.08 * thud - 0.03, 0.12 * up - 0.06 * crab }
		b.pose.Waist = { 14 * up - 15 * crab, 2.5 * shake, 0 }
		b.pose.Neck = { 10 * up + 15 * crab, -2 * shake, 1.5 * shake }
		local x = mix(0.62, 0.92, math.max(up, crab))
		foot(b, "Right", x, 0.44 * up * b.tall, -b.toe + 0.3 - 0.16 * crab, -32 * up, 14 + 12 * crab)
		foot(b, "Left", -x, 0.44 * up * b.tall, -b.toe - 0.2, -32 * up, 14 + 12 * crab)
		local fx, fy, fz, kx, ky, kz, px, py, pz, elbow = keys(u, {
			{ 0, 0.5, 3.3, -1.12, -0.2, 0.95, -0.35, -0.8, 0, 0.6, -1 }, { 0.22, 1.82, 4.2, -0.1, 0.5, 0.9, -0.1, -0.2, 0, -1, -0.8 }, { 0.38, 1.9, 3.7, -0.5, 0.2, 0.8, -0.5, -0.5, 0, -0.8, -0.5 },
			{ 0.55, 0.36, 2.76, -1.24, -1, -0.35, -0.1, 0, -0.5, 1, 0.45 }, { 1, 0.36, 2.76, -1.24, -1, -0.35, -0.1, 0, -0.5, 1, 0.45 },
		})
		for _, side in { "Right", "Left" } do
			lay(b, side, fx, fy + 0.03 * shake, fz, { kx, ky, kz }, { px, py, pz }, { 1, elbow, 0.2 }, true)
		end
	end,
	-- a cotovelada voadora: o corpo sai do chão de lado e o cotovelo chega primeiro
	SwingA = { Open = true, Air = true, Rows = {
		{ T = 0, Hand = { 1.3, 3.5, 0.1 }, Fingers = { -0.6, 0.6, -0.3 }, Palm = { -0.4, 0, 1 }, Pole = { 0.7, 0.1, 1 }, Left = { 0.9, 3.5, -1.3 }, LFingers = { 0, 0.3, -1 }, LPalm = { -1, 0, 0 }, Waist = { -6, -38, 0 }, Neck = { 4, 40, 0 },
			Root = { -4, -18, 0, 0.02, -0.12, 0.05 }, RFoot = { 0.55, 0, -0.5, -10 }, LFoot = { 0.55, 0, -1.1, 0 } },
		{ T = 0.08, Hand = { -0.42, 3.72, -2.1 }, Fingers = { -0.9, 0.35, 0.3 }, Palm = { 0, -1, 0.2 }, Pole = { 0.1, 0.05, -1 }, Left = { 1.3, 3.2, 0.2 }, LFingers = { 0.7, -0.4, 0.6 }, LPalm = { 0, -1, 0 }, Waist = { -8, 38, 4 }, Neck = { 6, -58, -4 },
			Root = { -30, 34, 0, 0, 0.4, -0.86 }, RFoot = { 0.3, 0.96, -0.62, -70 }, LFoot = { 0.36, 1.3, -0.1, -80 } },
		{ T = 0.15, Hand = { -0.5, 3.6, -2.14 }, Waist = { -10, 44, 4 }, Neck = { 8, -64, -4 }, Root = { -30, 40, 0, 0, 0.32, -1.06 }, RFoot = { 0.3, 0.8, -0.86, -66 }, LFoot = { 0.36, 1.2, -0.3, -80 } },
		{ T = 0.25, Hand = { 0.1, 3.0, -2.3 }, Fingers = { -0.8, 0.2, -0.5 }, Pole = { 0.7, -0.5, -0.4 }, Left = { 1.4, 2.9, -0.5 }, LFingers = { 0.5, -0.5, -0.6 }, Waist = { -10, 24, 2 }, Neck = { 8, -38, 0 },
			Root = { -8, 22, 3, 0, -0.18, -1.02 }, RFoot = { 0.6, 0, -2.0, 0 }, LFoot = { 0.6, 0, -1.2, -24 } },
		{ T = 0.38, Hand = { 0.5, 3.1, -1.8 }, Fingers = { -0.4, 0.7, -0.6 }, Palm = { -0.6, -0.4, 0.5 }, Pole = ELBOWS, Left = { 0.7, 3.1, -1.5 }, LFingers = { -0.1, 0.6, -0.8 }, LPalm = { -0.9, 0, 0.2 }, Waist = { -8, 0, 0 }, Neck = { 6, 0, 0 },
			Root = { -4, 4, 0, 0, 0.04, -0.4 }, RFoot = { 0.6, 0.16, -0.9, -22 }, LFoot = { 0.6, 0.16, -1.4, -22 } },
		{ T = 0.5, Hand = GUARD.Hand, Fingers = GUARD.Fingers, Palm = GUARD.Palm, Left = GUARD.Left, LFingers = GUARD.LFingers, LPalm = GUARD.LPalm, Waist = { -8, -10, 0 }, Neck = { 9, 9, 0 }, Root = { -4, 0, 0, 0, -0.1, 0 },
			RFoot = { 0.6, 0, -0.5, 0 }, LFoot = { 0.6, 0, -1.06, 0 } },
	} },
	-- a tesoura: deita no ar e as duas botas vão na frente, uma por cima e a outra por baixo
	SwingB = { Open = true, Air = true, Rows = {
		{ T = 0, Hand = { 1.5, 2.6, 0.5 }, Fingers = { 0.3, -0.7, 0.6 }, Palm = { -0.8, 0, 0.3 }, Pole = { 0.7, 0, 1 }, Left = { 1.5, 2.6, 0.5 }, LFingers = { 0.3, -0.7, 0.6 }, LPalm = { -0.8, 0, 0.3 }, Waist = { -12, 0, 0 }, Neck = { 8, 0, 0 },
			Root = { 4, 0, 0, 0, -0.26, -0.1 }, RFoot = { 0.5, 0.2, -1.1, -10 }, LFoot = { 0.5, 0, -0.9, -14 } },
		{ T = 0.08, Hand = { 1.8, 2.7, 0.3 }, Fingers = { 0.9, -0.2, 0.4 }, Palm = { 0, -1, 0 }, Left = { 1.8, 2.7, 0.3 }, LFingers = { 0.9, -0.2, 0.4 }, LPalm = { 0, -1, 0 }, Waist = { -14, 0, 0 }, Neck = { -16, 0, 0 },
			Root = { 54, 0, 0, 0, 0.42, -0.8 }, RFoot = { 0.3, 2.5, -2.66, 62 }, LFoot = { 0.3, 1.5, -2.86, 62 } },
		{ T = 0.16, Root = { 54, 0, 14, 0, 0.4, -0.95 }, Neck = { -18, 0, -8 }, RFoot = { 0.2, 1.7, -3.0, 62 }, LFoot = { 0.2, 2.5, -2.8, 62 } },
		{ T = 0.27, Hand = { 1.5, 2.0, -0.2 }, Fingers = { 0.5, -0.8, 0.1 }, Palm = { -0.7, -0.2, 0.3 }, Left = { 1.5, 2.0, -0.2 }, LFingers = { 0.5, -0.8, 0.1 }, LPalm = { -0.7, -0.2, 0.3 }, Waist = { -20, 0, 0 }, Neck = { 6, 0, 0 },
			Root = { 4, 0, 2, 0, -0.5, -0.9 }, RFoot = { 0.6, 0, -2.3, 6 }, LFoot = { 0.6, 0, -2.0, 0 } },
		{ T = 0.39, Hand = { 0.8, 2.9, -1.5 }, Fingers = { -0.1, 0.4, -0.9 }, Palm = { -0.9, 0, 0.1 }, Pole = ELBOWS, Left = { 0.8, 2.9, -1.5 }, LFingers = { -0.1, 0.4, -0.9 }, LPalm = { -0.9, 0, 0.1 }, Waist = { -14, 0, 0 }, Neck = { 9, 0, 0 },
			Root = { -4, 0, 0, 0, -0.02, -0.36 }, RFoot = { 0.6, 0.16, -1.0, -22 }, LFoot = { 0.6, 0.16, -1.4, -22 } },
		{ T = 0.5, Hand = GUARD.Hand, Fingers = GUARD.Fingers, Palm = GUARD.Palm, Left = GUARD.Left, LFingers = GUARD.LFingers, LPalm = GUARD.LPalm, Waist = { -8, -10, 0 }, Neck = { 9, 9, 0 }, Root = { -4, 0, 0, 0, -0.1, 0 },
			RFoot = { 0.6, 0, -0.5, 0 }, LFoot = { 0.6, 0, -1.06, 0 } },
	} },
	-- apanhar também é espetáculo: o braço voa longe
	Hit = { Back = 13, Fold = 8, Turn = 1, Low = 0.08, Side = 0.98, Face = { 3.98, -0.98 }, Weapon = function(b: Body, k: number)
		lay(b, "Right", mix(0.9, 1.95, k), mix(3.0, 3.5, k), mix(-1.1, -0.1, k), { mix(0, 1, k), mix(0.6, 0.3, k), mix(-0.6, 0.1, k) }, { -0.5, 0, -0.9 }, { 0.6, -0.9, 0.5 }, true)
	end },
	-- encolhe duas vezes e sai do chão num pulo só
	Up = { { 0, 0 }, { 0.16, 0.12 }, { 0.3, 0 }, { 0.7, 1 } },
	UpHop = 0.26, UpTime = 0.6,
	-- bate no peito: tum, tum, tum
	Clean = function(b: Body, q: number)
		local right, left = hop(q, 0.28, 0.17) + hop(q, 0.86, 0.17), hop(q, 0.57, 0.17)
		b.pose.Root = { 0, 0, 0, 0, -0.06, 0 }
		b.pose.Waist, b.pose.Neck = { 5, 9 * (right - left), 0 }, { 6, -7 * (right - left), 0 }
		stand(b, { 0.78, -b.toe, 0, 18 })
		for side, k in { Right = right, Left = left } do
			lay(b, side, mix(0.98, 0.42, k), mix(3.4, 3.02, k), mix(-1.24, -0.98, k), { -0.75, 0.5, 0.1 }, { -0.1, 0, 1 }, { 1, -0.2, 0.1 }, true)
		end
	end,
	-- acabou o fôlego no último assalto: entorta para o lado, o punho na costela, a boca procurando ar
	Tired = function(b: Body, u: number)
		local p, sway = math.sin(2 * TAU * u), math.sin(TAU * u)
		b.pose.Root = { 0, 0, -5 + 2 * sway, 0.04 * sway, -0.12 - 0.02 * p, 0 }
		b.pose.Waist = { -9 + 7 * p, -8, -13 + 2 * sway }
		b.pose.Neck = { 14 + 9 * p, 8 + 8 * sway, 13 - 3 * sway }
		stand(b, { 0.8, -b.toe + 0.1, 0, 26 }, { 0.8, -b.toe - 0.14, 0, 16 })
		lay(b, "Right", 1.12, 2.56 + 0.03 * p, -0.36, { -0.85, -0.4, -0.2 }, { 0, -0.4, 1 }, { 1, 0, 0.8 }, true)
		arm(b, "Left", { 12 + 7 * p, 26 + 5 * sway, 16 }, { 0, 0, -8 })
	end,
	-- conta até três por cima de quem caiu, como o juiz; aí mostra o muque, ainda olhando para ele
	Gloat = function(b: Body, u: number)
		local t = 1.6 * u
		local k, show = during(u, 0, 1.02, 0.12), hill(t, 0.84, 1.02, 1.5, 1.75)
		local count = hop(t, 0.34, 0.1) + hop(t, 0.54, 0.1) + hop(t, 0.74, 0.1)
		local shake = math.sin(TAU * 6 * t) * hill(t, 1, 1.05, 1.5, 1.6)
		b.pose.Root = { -4, 0, 0, 0, -0.12 - 0.05 * count + 0.08 * show, 0 }
		b.pose.Waist = { -8 - 8 * k * (1 - show) - 7 * count, 9 * count * (1 - show), 0 }
		b.pose.Neck = { 8 - 32 * k + 5 * count - 4 * show, -7 * count, 0 }
		stand(b, { 0.72, -b.toe + 0.22, 0, 22 }, { 0.72, -b.toe - 0.24, 0, 14 })
		local free = b.pose
		b.pose = table.clone(free)
		muscle(b, "Right", 1, 0.03 * shake)
		muscle(b, "Left", 1, -0.03 * shake)
		local big = b.pose
		b.pose = free
		lay(b, "Right", mix(0.86, 0.5, count), mix(3.5, 2.7, count), mix(-1.3, -1.62, count), { -0.1, mix(0.7, -0.45, count), mix(-0.6, -0.9, count) }, { -0.8, 0, 0.5 }, ELBOWS, true)
		muscle(b, "Left", 0, 0)
		blend(b, big, show)
	end,
	-- a entrada do campeão: para na porta de dentro, abre os braços para a torcida e puxa o cinturão
	Arrive = function(b: Body, u: number)
		local t = ARRIVE * u
		local open, tug = hill(u, 0.36, 0.5, 0.62, 0.76), hop(u, 0.84, 0.12)
		local pop = hop(u, 0.54, 0.12)
		b.pose.Root = { -6 * (1 - smooth((u - 0.3) / 0.2)), 0, 0, 0, -0.06 + 0.06 * pop + 0.04 * tug, 0 }
		b.pose.Waist = { -8 + 20 * open + 10 * smooth((u - 0.6) / 0.2) + 4 * tug, 0, 0 }
		b.pose.Neck = { 6 + 6 * open - 6 * tug, 12 * math.sin(TAU * (u - 0.4)) * open, 0 }
		enter(b, t, 14, 0.3)
		local x, y, z, kx, ky, kz, px, py, pz, elbow = keys(u, {
			{ 0, 0.5, 3.3, -1.12, -0.2, 0.95, -0.35, -0.8, 0, 0.6, -0.8 }, { 0.34, 0.5, 3.2, -1.16, -0.2, 0.95, -0.35, -0.8, 0, 0.6, -0.8 }, { 0.5, 1.96, 3.96, -0.1, 0.7, 0.75, -0.1, -0.2, 0, -1, -0.6 },
			{ 0.62, 1.96, 3.96, -0.1, 0.7, 0.75, -0.1, -0.2, 0, -1, -0.6 }, { 0.78, 0.86, 2.28, -0.86, -0.75, -0.6, -0.1, 0, -0.3, 1, -0.05 }, { 1, 0.86, 2.28, -0.86, -0.75, -0.6, -0.1, 0, -0.3, 1, -0.05 },
		})
		for _, side in { "Right", "Left" } do
			lay(b, side, x, y + 0.12 * tug, z, { kx, ky, kz }, { px, py, pz }, { 1, elbow, 0.45 }, true)
		end
	end,
	-- um punho no outro, o tchau de campeão e as mãos no cinturão, com o peito para fora
	Dust = function(b: Body, u: number)
		local t = 1.7 * u
		local rub, bye, proud = hill(t, 0, 0.12, 0.44, 0.58), hill(t, 0.46, 0.64, 1.16, 1.36), smooth((t - 1.24) / 0.28)
		local s, flap = math.sin(TAU * 4 * t) * rub, math.sin(TAU * 3.4 * t) * bye
		b.pose.Root = { 0, 0, 1.5 * flap, 0, -0.05 + 0.03 * proud, 0 }
		b.pose.Waist = { -7 * rub + 7 * proud, 0, 0 }
		b.pose.Neck = { 2 - 6 * rub + 3 * bye, 0, 8 * bye - 3 * flap }
		stand(b, { 0.76, -b.toe, 0, 18 })
		local x, y, z, kx, ky, kz, px, py, pz, elbow = keys(t, {
			{ 0, 0.5, 3.1, -1.3, -1, 0.1, -0.1, 0, -0.2, 1, -0.3 }, { 0.44, 0.5, 3.1, -1.3, -1, 0.1, -0.1, 0, -0.2, 1, -0.3 }, { 0.66, 1.84, 4.2, -0.5, 0.05, 1, 0, -0.1, 0, -1, -0.5 },
			{ 1.16, 1.84, 4.2, -0.5, 0.05, 1, 0, -0.1, 0, -1, -0.5 }, { 1.36, 1.5, 3.0, -0.6, -0.5, 0.2, -0.3, -0.4, -0.4, 0.4, -0.2 }, { 1.52, 1.16, 2.36, -0.4, -0.9, -0.4, -0.05, 0.1, -0.6, 0.8, 0 }, { 1.7, 1.16, 2.36, -0.4, -0.9, -0.4, -0.05, 0.1, -0.6, 0.8, 0 },
		})
		lay(b, "Right", x + 0.17 * s + 0.16 * flap, y, z, { kx + 0.5 * flap, ky, kz }, { px, py, pz }, { 1, elbow, mix(0.2, 0.9, proud) }, true)
		local lx, ly, lz, gx, gy, qy, qz = keys(t, {
			{ 0, 0.5, 3.1, -1.3, -1, 0.1, -0.2, 1 }, { 0.44, 0.5, 3.1, -1.3, -1, 0.1, -0.2, 1 }, { 0.7, 1.16, 2.36, -0.4, -0.9, -0.4, -0.6, 0.8 }, { 1.7, 1.16, 2.36, -0.4, -0.9, -0.4, -0.6, 0.8 },
		})
		lay(b, "Left", lx + 0.17 * s, ly, lz, { gx, gy, -0.05 }, { 0.1, qy, qz }, { 1, -0.2, 0.7 }, true)
	end,
}

-- CAVALEIRO DOURADO: a armadura pesa, e ele acha lindo. Ombro a 3,74 do chão e a 0,93 do meio, o meio do elmo a 4,88 (o penacho passa de 6,5); o peito chega a 1,1 na
-- frente dele e o braço alcança 1,76. O martelão tem 1,5 da mão até o meio do barril, que tem 0,78 para cada lado: em pé (way(0)) a cara de pinos olha para a frente;
-- deitado para a frente (way(-90)), para o chão
local SHIELD = { 33, 0, 49, 44 } -- o braço do escudo na frente do peito: para a frente, para fora, o cotovelo, para dentro
local REST = { 1.24, 2.02, -0.44, -136 } -- o martelão descansando no chão, na frente: a mão, e para onde ele aponta
STYLES.Cavaleiro = {
	Times = { Idle = 7.2 },
	Counts = { Idle = 90 },
	Sit = {
		Root = { 12, 0, 0, 0, -1.48, 0.3 }, Waist = { 0, 0, 0 }, R = { 0.84, 0.06, -1.98, 34, 18 }, L = { 0.94, 0.06, -1.84, 44, 26 }, Hands = { 1.5, 0.46, 0.1 },
		Hold = function(b: Body, a: number, c: number) -- o martelão no chão, em pé na cara de pinos, vira braço de cadeira; o escudo encosta do outro lado
			wield(b, 1.56, 0.84 + 0.02 * a, -0.5, way(-90, -12, 0), { 1, 0.3, 0.7 })
			arm(b, "Left", { 24 + 3 * a, 26 + 3 * c, 40, 20 })
		end,
	},
	Steady = function() end,
	-- de guarda, o escudo na frente e o martelão descansando no chão: vigia um lado, vigia o outro; aí o martelão vai para o ombro, o punho bate no peito, e a armadura range
	Idle = function(b: Body, u: number)
		local t = 7.2 * u
		local breath, sway = math.sin(2 * TAU * u), math.sin(TAU * u)
		local salute, clank = hill(t, 4, 4.7, 5.2, 6), hop(t, 5.18, 0.12)
		local look = track(t, { { 0, 0 }, { 0.6, 0 }, { 1.2, 22 }, { 2, 22 }, { 2.7, -20 }, { 3.4, -20 }, { 4, 0 }, { 7.2, 0 } })
		b.pose.Root = { 0, 0, 1.2 * sway, 0.03 * sway, -0.06 + 0.012 * breath - 0.03 * clank, 0 }
		b.pose.Waist = { 2 + breath - 3 * salute - 2 * clank, 8 * salute, 0 }
		b.pose.Neck = { 2 - breath - 10 * salute, look - 8 * salute, 0 }
		stand(b, { 0.66, -b.toe + 0.14, 0, 14 }, { 0.66, -b.toe - 0.18, 0, 10 })
		local x, y, z, tilt, side, out = keys(t, {
			{ 0, REST[1], REST[2], REST[3], REST[4], 4, 0 }, { 3.96, REST[1], REST[2], REST[3], REST[4], 4, 0 }, { 4.34, 1.44, 2.66, -0.98, -70, 0, 24 }, { 4.68, 0.62, 3.1, -1.52, 4, -16, 52 },
			{ 4.9, 0.66, 3.14, -1.66, 0, -16, 52 }, { 5.1, 0.44, 3.08, -1.34, 6, -16, 54 }, { 5.24, 0.46, 3.08, -1.36, 6, -16, 54 }, { 5.62, 1.44, 2.6, -0.98, -76, 0, 22 },
			{ 6.02, REST[1], REST[2], REST[3], REST[4], 4, 0 }, { 7.2, REST[1], REST[2], REST[3], REST[4], 4, 0 },
		})
		wear(b, x, y + 0.012 * breath, z, away(out, way(tilt, side, 0)), { 1, -0.6, 0.5 })
		arm(b, "Left", { SHIELD[1] + breath, SHIELD[2] + 10 * salute, SHIELD[3], SHIELD[4] - 14 * salute })
	end,
	-- a marcha: peito para fora, joelho alto, o martelão em pé do lado, como num desfile
	Walk = {
		Loops = 2, Step = 1.5, Duty = 0.38, Lift = 0.4, Land = 8, Off = -22, Air = 6, Out = 8, Track = 1.05, High = 0, Bounce = 0.07, Lean = -2, Head = 3, Nod = 2, Look = 14, Sway = 5, Side = 0.07, Twist = 5,
		Arms = function(b: Body, _: number, m: number, c: number)
			wear(b, 1.42, 2.7 + 0.08 * m, -0.92, away(16 + 3 * c, way(-4 + 5 * m, 0, 0)), { 1, -0.8, 0.4 })
			arm(b, "Left", { SHIELD[1] + 4 * c, SHIELD[2], SHIELD[3] + 3 * m, SHIELD[4] })
		end,
	},
	-- a investida: a cabeça baixa, o escudo na frente como um aríete e o martelão já lá no alto
	Run = {
		Loops = 2, Step = 2.2, Duty = 0.16, Lift = 0.56, Land = 8, Off = -44, Air = -50, Out = 8, Track = 1.0, High = 0, Bounce = 0.24, Lean = -25, Head = 15, Nod = -6, Look = 0, Sway = 8, Side = 0.08, Twist = 9, Pump = 7,
		Arms = function(b: Body, _: number, m: number, c: number)
			wear(b, 1.5 + 0.05 * c, 4.4 + 0.12 * m, 0.02, away(8, way(68 + 9 * m, 0, 0)), { 1, -0.2, 0.2 })
			arm(b, "Left", { 46 + 5 * c, -2, 42 + 4 * m, 58 })
		end,
	},
	-- o elmo pula com ele; abre os braços e fecha: CLANG, o martelão no escudo
	Alert = function(b: Body, u: number)
		local up, open, clang = hop(u, 0.2, 0.2), hill(u, 0, 0.3, 0.36, 0.6), hop(u, 0.68, 0.12)
		local set = smooth((u - 0.4) / 0.3)
		local shake = math.sin(12 * TAU * u) * hill(u, 0.6, 0.66, 0.74, 0.96)
		b.pose.Root = { 5 * open - 3 * set, 0, 0, 0, 0.3 * up - 0.1 * set - 0.06 * clang - 0.03, 0 }
		b.pose.Waist = { 14 * open - 10 * set - 4 * clang, 6 * set + 3 * shake, 0 }
		b.pose.Neck = { 8 * open + 6 * set, -6 * set + 5 * shake, 2 * shake }
		local x = mix(0.66, 0.84, math.max(up, set))
		foot(b, "Right", x, 0.3 * up * b.tall, -b.toe + 0.14 + 0.2 * set, -28 * up, 14 + 6 * set)
		foot(b, "Left", -x, 0.3 * up * b.tall, -b.toe - 0.18 - 0.1 * set, -28 * up, 12 + 6 * set)
		local hx, hy, hz, tilt, side, spin, out = keys(u, {
			{ 0, REST[1], REST[2], REST[3], REST[4], 4, 0, 0 }, { 0.32, 1.8, 3.0, -0.95, -12, -25, 0, 20 }, { 0.62, 1.15, 2.35, -1.3, -40, 48, 0, 0 }, { 0.72, 1.2, 2.4, -1.28, -36, 42, 0, 2 },
			{ 1, 1.4, 2.6, -1.0, -20, 4, 0, 14 },
		})
		wear(b, hx, hy, hz, away(out, way(tilt, side, spin)), { 1, -0.7, 0.4 })
		local a, c, d, e = keys(u, { { 0, SHIELD[1], SHIELD[2], SHIELD[3], SHIELD[4] }, { 0.32, 14, 44, 44, 0 }, { 0.62, 44, -4, 44, 58 }, { 0.72, 42, -2, 44, 56 }, { 1, 36, 0, 48, 48 } })
		arm(b, "Left", { a, c, d + 4 * shake, e })
	end,
	-- a martelada: de lá de cima até o chão tremer
	SwingA = { Shield = true, Rows = {
		{ T = 0, Hand = { 1.3, 4.76, 0.6 }, Way = { 74, -8, 0 }, Pole = { 1, -0.2, -0.5 }, Waist = { 13, -12, 0 }, Neck = { -6, 9, 0 }, Root = { 5, -6, 0, 0, 0.04, 0.08 }, Arm = { 40, 6, 50, 40 }, Feet = { 0.62, -0.56, 0.62, -1.36 }, Up = { 0.12 } },
		{ T = 0.08, Hand = { 0.56, 3.36, -2.2 }, Way = { -52, 4, 0 }, Pole = { 0.5, -1, 0.1 }, Waist = { -11, 10, 0 }, Neck = { 5, -6, 0 }, Root = { -4, 6, 0, 0, -0.07, -0.14 }, Arm = { 10, 30, 50, 10 }, Up = { 0 } },
		{ T = 0.14, Hand = { 0.5, 2.14, -2.3 }, Way = { -86, 6, 0 }, Waist = { -27, 14, 0 }, Neck = { 14, -9, 0 }, Root = { -5, 8, 0, 0, -0.18, -0.16 }, Arm = { -8, 34, 44, 0 } },
		{ T = 0.2, Hand = { 0.46, 1.4, -1.98 }, Way = { -108, 8, 0 }, Waist = { -36, 16, 0 }, Neck = { 20, -11, 0 }, Root = { -6, 8, 0, 0, -0.26, -0.14 } },
		{ T = 0.25, Hand = { 0.5, 1.68, -1.96 }, Way = { -99, 8, 0 }, Waist = { -31, 14, 0 }, Neck = { 17, -10, 0 }, Root = { -5, 7, 0, 0, -0.2, -0.12 } },
		{ T = 0.38, Hand = { 0.96, 1.96, -1.0 }, Way = { -124, 6, 0 }, Pole = { 1, -0.6, 0.5 }, Waist = { -14, 4, 0 }, Neck = { 8, -3, 0 }, Root = { 0, 2, 0, 0, -0.12, 0 }, Arm = { 24, 10, 48, 30 } },
		{ T = 0.5, Hand = { REST[1], REST[2], REST[3] - 0.1 }, Way = { REST[4], 4, 0 }, Waist = { 0, 0, 0 }, Neck = { 2, 0, 0 }, Root = { 0, 0, 0, 0, -0.07, 0 }, Arm = SHIELD, Feet = { 0.66, -0.7, 0.66, -0.94 } },
	} },
	-- a de lado: o escudo abre a porta e o martelão passa varrendo
	SwingB = { Shield = true, Rows = {
		{ T = 0, Hand = { 1.86, 3.16, 0.3 }, Way = { -66, -96, 90 }, Pole = { 0.7, -0.6, 1 }, Waist = { 4, -44, 0 }, Neck = { 0, 36, 0 }, Root = { 2, -18, 0, 0, -0.04, 0.06 }, Arm = { 44, 0, 50, 44 }, Feet = { 0.6, -0.3, 0.66, -1.34 }, Up = { 0.08 } },
		{ T = 0.08, Hand = { 0.24, 3.2, -2.28 }, Way = { -58, -28, 70 }, Pole = { 0.4, -1, 0.1 }, Waist = { -7, 22, 0 }, Neck = { 4, -18, 0 }, Root = { -4, 14, 0, 0, -0.1, -0.14 }, Arm = { 0, 48, 50, -10 }, Up = { 0 } },
		{ T = 0.15, Hand = { -0.7, 3.0, -2.24 }, Way = { -72, 6, 80 }, Waist = { -9, 44, 3 }, Neck = { 4, -36, 0 }, Root = { -4, 22, 0, 0, -0.14, -0.14 }, Arm = { -16, 56, 46, -20 } },
		{ T = 0.24, Hand = { -1.1, 2.76, -1.9 }, Way = { -86, 44, 90 }, Waist = { -10, 52, 4 }, Neck = { 6, -42, 0 }, Root = { -4, 26, 0, 0, -0.16, -0.12 } },
		{ T = 0.38, Hand = { 0.7, 2.3, -1.56 }, Way = { -104, 16, 30 }, Pole = { 1, -0.6, 0.5 }, Waist = { -6, 14, 0 }, Neck = { 4, -10, 0 }, Root = { 0, 6, 0, 0, -0.1, 0 }, Arm = { 10, 26, 48, 14 } },
		{ T = 0.5, Hand = { REST[1], REST[2], REST[3] - 0.1 }, Way = { REST[4], 4, 0 }, Waist = { 0, 0, 0 }, Neck = { 2, 0, 0 }, Root = { 0, 0, 0, 0, -0.07, 0 }, Arm = SHIELD, Feet = { 0.66, -0.7, 0.66, -0.94 } },
	} },
	-- levou uma: a armadura vira sino, e ele se esconde atrás do escudo
	Hit = { Back = 9, Fold = 9, Turn = -1, Low = 0.1, Face = { 4.2, -1.3 }, Weapon = function(b: Body, k: number)
		wear(b, mix(1.24, 1.6, k), mix(2.1, 2.3, k), mix(-0.5, -0.3, k), away(26 * k, way(mix(-130, -84, k), 0, 0)), { 1, -0.5, 0.6 })
		arm(b, "Left", { SHIELD[1] + 26 * k, -6 * k, SHIELD[3] + 18 * k, SHIELD[4] + 4 * k })
	end },
	-- tenta uma vez e o peso o senta de novo; na segunda vai
	Up = { { 0, 0 }, { 0.2, 0.4 }, { 0.34, 0.1 }, { 0.72, 1 } },
	UpHop = 0.06, UpTime = 0.66,
	-- chacoalha a armadura inteira, feito cachorro molhado
	Clean = function(b: Body, q: number)
		local shake = math.sin(TAU * 3.5 * q) * (1 - q)
		b.pose.Root = { 0, 6 * shake, 0, 0, -0.08, 0 }
		b.pose.Waist, b.pose.Neck = { -2, 16 * shake, 0 }, { 0, -26 * shake, 0 }
		stand(b, { 0.72, -b.toe, 0, 18 })
		wear(b, 1.4, 2.1, -0.5, away(10 + 12 * shake, way(-124, 0, 0)), { 1, -0.4, 0.6 })
		arm(b, "Left", { 18, 22 + 14 * shake, 44, 20 })
	end,
	-- a armadura pesa: o martelão no chão, o corpo dobrado em cima dele, e bufa pela grade
	Tired = function(b: Body, u: number)
		local p, sway = math.sin(2 * TAU * u), math.sin(TAU * u)
		b.pose.Root = { -3, 0, 2 * sway, 0.03 * sway, -0.12 - 0.02 * p, 0.06 }
		b.pose.Waist = { -20 + 7 * p, 6, 2 * sway }
		b.pose.Neck = { 7 + 9 * p, -4 + 7 * sway, -3 * sway }
		stand(b, { 0.76, -b.toe + 0.16, 0, 22 }, { 0.76, -b.toe - 0.12, 0, 16 })
		wield(b, 1.0, 1.82 + 0.02 * p, -1.24, way(-125, 8, 0), { 1, -0.5, 0.5 })
		arm(b, "Left", { 20 - 6 * p, 12 + 3 * sway, 22, 10 })
	end,
	-- arma cavaleiro quem caiu: o martelão num ombro, por cima, no outro ombro... e levanta-te, ladrão de galinha
	Gloat = function(b: Body, u: number)
		local t = 1.6 * u
		local k = during(u, 0, 1.02, 0.12)
		local tap = hop(t, 0.42, 0.1) + hop(t, 0.84, 0.1)
		local side = keys(t, { { 0, 0 }, { 0.36, 1 }, { 0.5, 1 }, { 0.78, -1 }, { 0.92, -1 }, { 1.2, 0 }, { 1.6, 0 } })
		b.pose.Root = { -2, 0, 0, 0, -0.09 - 0.03 * tap, 0 }
		b.pose.Waist = { 2 - 10 * k - 3 * tap, 7 * side, 0 }
		b.pose.Neck = { 2 - 22 * k, 5 * side, 5 * side }
		stand(b, { 0.7, -b.toe + 0.2, 0, 16 }, { 0.7, -b.toe - 0.26, 0, 10 })
		local x, y, z, tilt, turned, out = keys(t, {
			{ 0, REST[1], REST[2], REST[3], REST[4], 4, 0 }, { 0.3, 0.66, 3.0, -1.66, -76, 34, 0 }, { 0.42, 0.5, 2.6, -1.72, -106, 36, 0 }, { 0.62, 0.84, 3.24, -1.66, -58, 6, 0 }, { 0.84, 1.16, 2.6, -1.66, -106, -18, 0 },
			{ 1.0, 1.1, 2.9, -1.5, -80, -8, 4 }, { 1.24, 1.42, 2.7, -0.96, -6, 0, 18 }, { 1.6, 1.42, 2.66, -0.94, -4, 0, 18 },
		})
		bear(b, x, y, z, away(out, way(tilt, turned, 0)), { 0.8, -1, 0.2 })
		arm(b, "Left", { SHIELD[1], SHIELD[2] + 6 * k, SHIELD[3], SHIELD[4] - 6 * k })
	end,
	-- abaixa o penacho para passar na porta, endireita, joga a cabeça para o elmo voltar ao lugar e planta o martelão: chegou
	Arrive = function(b: Body, u: number)
		local t = ARRIVE * u
		local duck, tall, jerk, plant = 1 - smooth((u - 0.3) / 0.16), smooth((u - 0.4) / 0.2), hop(u, 0.66, 0.1), hop(u, 0.88, 0.09)
		b.pose.Root = { -5 * duck, 0, 0, 0, -0.07 - 0.1 * duck + 0.03 * tall - 0.05 * plant, 0 }
		b.pose.Waist = { -16 * duck + 6 * tall - 4 * plant, 0, 0 }
		b.pose.Neck = { -16 * duck + 2 * tall + 13 * jerk, 0, -4 * jerk }
		enter(b, t, 12, 0.34)
		local x, y, z, tilt, out = keys(u, { { 0, 1.3, 2.3, -0.9, -92, 0 }, { 0.36, 1.3, 2.3, -0.9, -92, 0 }, { 0.62, 1.42, 2.8, -0.96, -20, 16 }, { 0.72, 1.42, 2.84, -0.96, -16, 16 }, { 0.88, REST[1], REST[2], REST[3], REST[4], 0 }, { 1, REST[1], REST[2], REST[3], REST[4], 0 } })
		wear(b, x, y, z, away(out, way(tilt, 2, 0)), { 1, -0.7, 0.4 })
		arm(b, "Left", { SHIELD[1] + 6 * duck, SHIELD[2], SHIELD[3] + 6 * duck, SHIELD[4] })
	end,
	-- CLANG, CLANG: comemora batendo o martelão no escudo, acena com ele lá no alto e volta para a guarda
	Dust = function(b: Body, u: number)
		local t = 1.7 * u
		local bye = hill(t, 0.48, 0.66, 1.14, 1.32)
		local clang, flap = hop(t, 0.19, 0.08) + hop(t, 0.42, 0.08), math.sin(TAU * 3 * t) * bye
		b.pose.Root = { 0, 0, 1.5 * flap, 0, -0.06 - 0.05 * clang, 0 }
		b.pose.Waist = { 4 - 7 * clang + 2 * bye, 9 * clang, 0 }
		b.pose.Neck = { 5 - 4 * clang + 2 * bye, -4 * clang, 5 * bye - 2 * flap }
		stand(b, { 0.7, -b.toe + 0.06, 0, 16 }, { 0.7, -b.toe - 0.08, 0, 12 })
		local x, y, z, tilt, side, out = keys(t, {
			{ 0, REST[1], REST[2], REST[3], REST[4], 4, 0 }, { 0.08, 1.6, 2.6, -0.9, -46, 0, 10 }, { 0.17, 1.12, 2.5, -1.3, -40, 48, 0 }, { 0.2, 1.12, 2.5, -1.3, -40, 48, 0 }, { 0.3, 1.66, 2.8, -1.0, -34, 0, 14 },
			{ 0.4, 1.12, 2.5, -1.3, -40, 48, 0 }, { 0.43, 1.12, 2.5, -1.3, -40, 48, 0 }, { 0.68, 1.6, 4.36, -0.6, -4, 0, 12 }, { 1.14, 1.6, 4.36, -0.6, -4, 0, 12 },
			{ 1.36, 1.44, 2.7, -0.9, -80, 0, 8 }, { 1.56, REST[1], REST[2], REST[3], REST[4], 4, 0 }, { 1.7, REST[1], REST[2], REST[3], REST[4], 4, 0 },
		})
		wear(b, x + 0.14 * flap, y, z, away(out + 20 * flap, way(tilt, side, 0)), { 1, mix(-0.7, -0.1, bye), 0.5 })
		local front, open, elbow, inward = keys(t, {
			{ 0, SHIELD[1], SHIELD[2], SHIELD[3], SHIELD[4] }, { 0.08, 30, 16, 48, 30 }, { 0.17, 44, -4, 44, 58 }, { 0.2, 44, -4, 44, 58 }, { 0.3, 30, 18, 48, 28 }, { 0.4, 44, -4, 44, 58 }, { 0.43, 44, -4, 44, 58 },
			{ 0.66, SHIELD[1], SHIELD[2], SHIELD[3], SHIELD[4] }, { 1.7, SHIELD[1], SHIELD[2], SHIELD[3], SHIELD[4] },
		})
		arm(b, "Left", { front, open, elbow, inward })
	end,
	-- o elmo é um número maior
	Hat = {
		Idle = function(u: number): (number, number)
			local up = hop(7.2 * u, 5.2, 0.16)
			return 0.06 * up, -2 * up
		end,
		Alert = function(u: number): (number, number)
			local up = hop(u, 0.3, 0.24) + 0.08 * hop(u, 0.74, 0.1) -- pula tanto que aparece quem está lá dentro
			return 0.88 * up, -5 * up
		end,
		Run = function(u: number): (number, number)
			local up = math.abs(math.sin(2 * TAU * u))
			return 0.06 * up, 1.5 * up
		end,
		Hit = function(u: number): (number, number)
			local up = hop(u, 0.4, 0.38)
			return 0.16 * up, 4 * up
		end,
		Arrive = function(u: number): (number, number)
			local up = 0.4 * hop(u, 0.2, 0.18) + hop(u, 0.68, 0.12)
			return 0.16 * up, -3 * up
		end,
		Dust = function(u: number): (number, number)
			local up = hop(1.7 * u, 0.22, 0.08) + hop(1.7 * u, 0.45, 0.08)
			return 0.07 * up, -1.5 * up
		end,
	},
}

---------------------------------------------------------------------
-- os clipes
---------------------------------------------------------------------

local GAITS = { Walk = true, Run = true }
-- o tempo (s; nos andares, o de uma passada), quantos quadros (nos andares, os do beats), quem ganha, a entrada e a saída (s) e se é laço. O tempo e os quadros de um
-- clipe podem ser só da pessoa (Times e Counts): o Idle dura uma volta do KeeperActs.Loop
local PLAN: { [string]: { Length: number, Count: number, Priority: number, In: number, Out: number, Looped: boolean? } } = {
	Idle = { Length = 5, Count = 80, Priority = IDLE, In = 0.3, Out = 0.25, Looped = true },
	Walk = { Length = 1, Count = 0, Priority = MOVE, In = 0.2, Out = 0.2, Looped = true },
	Run = { Length = 1, Count = 0, Priority = MOVE, In = 0.12, Out = 0.2, Looped = true },
	Alert = { Length = 0.6, Count = 18, Priority = ACT, In = 0.04, Out = 0.15 },
	SwingA = { Length = BLOW, Count = 0, Priority = ACT, In = 0.03, Out = 0.16 },
	SwingB = { Length = BLOW, Count = 0, Priority = ACT, In = 0.03, Out = 0.16 },
	Hit = { Length = 0.35, Count = 8, Priority = HURT, In = 0.03, Out = 0.12 },
	Up = { Length = 0.9, Count = 22, Priority = HURT, In = 0.08, Out = 0.2 },
	Tired = { Length = 1.2, Count = 22, Priority = ACT, In = 0.2, Out = 0.2, Looped = true },
	Gloat = { Length = 1.6, Count = 30, Priority = ACT, In = 0.12, Out = 0.25 },
	Arrive = { Length = ARRIVE, Count = 28, Priority = ACT, In = 0.03, Out = 0.12 },
	Dust = { Length = 1.7, Count = 32, Priority = ACT, In = 0.1, Out = 0.2 },
}
local FALL, SPIN = Rig.FallTime, 1.6 -- a queda e uma volta da cabeça tonta (s)
KeeperClips.FallTime = FALL
KeeperClips.Kinds = { Fall = true } :: { [string]: boolean }
for kind in PLAN do
	KeeperClips.Kinds[kind] = true
end

-- os quadros de um andar: em cada passo, cinco com o pé no chão e três no ar, o último bem na hora de pisar (com menos, o pé que desce depressa passa do chão)
local function beats(g: Style): V
	local out = {}
	for k = 0, 2 * g.Loops - 1 do
		local free = 0.5 - g.Duty
		for _, at in { 0, g.Duty / 4, g.Duty / 2, 0.75 * g.Duty, g.Duty, g.Duty + 0.3 * free, g.Duty + 0.6 * free, g.Duty + 0.87 * free } do
			table.insert(out, (k * 0.5 + at) / g.Loops)
		end
	end
	table.insert(out, 1)
	return out
end

function KeeperClips.Name(id: string, kind: string): string
	return "Cas" .. id .. kind
end

function KeeperClips.Register(clips: { [string]: any }, look: any)
	for _, person in look.People do
		local style = STYLES[person.Id]
		if not style then
			continue
		end
		local function new(): Body
			local b = Rig.New(person)
			b.round = style.Round
			return b
		end
		for kind, p in PLAN do
			local fn: Fn, times: V?, plan: any = style[kind], nil, table.clone(p)
			plan.Length = if style.Times then style.Times[kind] or p.Length else p.Length
			plan.Count = if style.Counts then style.Counts[kind] or p.Count else p.Count
			if GAITS[kind] then
				local g = style[kind]
				fn, times = Rig.gait(g), beats(g)
				plan.Loops = g.Loops
			elseif kind == "SwingA" or kind == "SwingB" then
				fn, times = if type(style[kind]) == "table" then blow(style[kind]) else style[kind], BEATS
			elseif kind == "Hit" then
				fn = flinch(style.Hit)
			elseif kind == "Up" then
				fn = rise(style)
			end
			clips[KeeperClips.Name(person.Id, kind)] = Rig.Lazy(new, plan, fn, times)
		end
		-- a queda e uma volta do tonto, onde ele espera
		local fall, times = Rig.tumble(style.Sit, SPIN), {}
		for k = 0, 12 do
			table.insert(times, FALL * k / 12 / (FALL + SPIN))
		end
		for k = 1, 14 do
			table.insert(times, (FALL + SPIN * k / 14) / (FALL + SPIN))
		end
		clips[KeeperClips.Name(person.Id, "Fall")] = Rig.Lazy(new, { Length = FALL + SPIN, Count = 0, Priority = HURT, In = 0.05, Out = 0.2 }, function(b: Body, u: number)
			fall(b, u)
			style.Steady(b, u * (FALL + SPIN) / FALL, "Fall")
		end, times, { HoldFrom = FALL + SPIN * 2 / 14, HoldAt = FALL + SPIN })
	end
end

function KeeperClips.Rate(person: any, kind: string, speed: number): number
	local style = STYLES[person.Id]
	local g = if style and GAITS[kind] then style[kind] else nil
	return if g then Rig.rate(g, person.Scale[1], speed) else 1
end

function KeeperClips.Hat(id: string, kind: string, u: number): (number, number)
	local style = STYLES[id]
	local jump = if style and style.Hat then style.Hat[kind] else nil
	if jump then
		return jump(u)
	end
	return 0, 0
end

function KeeperClips.Eyes(id: string, kind: string, u: number): number
	local style = STYLES[id]
	local open = if style and style.Eyes then style.Eyes[kind] else nil
	return if open then open(u) else 1
end

return KeeperClips
