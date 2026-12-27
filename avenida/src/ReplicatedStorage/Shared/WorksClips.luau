--!strict
--[[
	WorksClips (ModuleScript em ReplicatedStorage > Shared): o jeito do Seu Pedro, o pedreiro do café (Config.WorksLook), de não trabalhar. Fica sentado no balde,
	embaixo do papel "Fui tomar café. Volto já!", no fim da avenida.
	Lógica pura (só números, testada no Lune), com as contas do ClipRig e do ClerkClips (Kit); a interface é a mesma do ClerkClips, e quem toca é o Clerks.
	  WorksClips.Register(clips, look)   cria em BodyClips.Clips os clipes Obr<Id><tipo>; as contas ficam para a fila da tela (ClipRig.Lazy)
	  WorksClips.Name(id, kind), WorksClips.Rate(person, kind, v) (sempre 1), WorksClips.Kinds
	Os tipos:
	  Idle    enche a caneca, assopra, dá um gole comprido de olho fechado, suspira e olha a hora: o relógio é no pulso da caneca, e o café cai todo no pé do chinelo.
	          Sacode o pé, olha a caneca vazia, dá de ombros e enche outra. Por isso ele nunca volta
	  Greet   chegou alguém: pula em pé, esconde a caneca nas costas, agarra a colher e "trabalha" no ar bem depressa, assobiando; olha de lado, e senta de novo
	  Scare, Hide, Peek, Rise   ali ninguém assalta, mas o Clerks conta com eles: pula para trás do balde, agacha, espia e volta a sentar
	As horas são as das Props e dos Beats da ficha (o worksclips_spec confere), e as poses POUR e SPILL são as do desenho (art/blender/Pedreiro.py): os dois fios de café
	só caem retos nelas. Os pontos são do corpo no tamanho do desenho (DRAWN): x para fora do lado da mão, y para cima do chão, -z para a frente; o balde fica em z 0,95.
	A pose é giro de junta e partes da altura: serve igual para ele menor, que é como a ficha o põe na rua.
]]

local Rig = require(script.Parent.ClipRig)
local Kit = require(script.Parent.ClerkClips).Kit

local WorksClips = {}

type V = { number }
type Body = Rig.Body
type Fn = Rig.Fn

local smooth, during, track = Rig.smooth, Rig.during, Rig.track
local foot, head = Rig.foot, Rig.head
local wave, hill, pass, mix, over, posed, spot = Kit.wave, Kit.hill, Kit.pass, Kit.mix, Kit.over, Kit.posed, Kit.spot

---------------------------------------------------------------------
-- o corpo dele
---------------------------------------------------------------------

local DRAWN = 1.1 -- a altura do desenho (art/blender/Pedreiro.py)
local LOW, BACK = -0.46, 0.66 -- quanto o quadril desce e vai para trás sentado no balde (partes da altura)
local BOOT, SLIP = { 1.12, -0.82, 24 }, { 0.8, -1.32, 8 } -- a ponta da bota e a do chinelo, com ele sentado: { x para fora, z, virado para fora }
local TOES = 15 -- a ponta do chinelo para cima (graus)
local POUR = { -6, 0, -98 } -- a garrafa derramando na caneca: { para trás, girada, para fora }
local SPILL = { 0, 12, -156 } -- a caneca de cabeça para baixo, com o relógio para cima
local CUP = { 0, 0.07, -0.62 } -- o meio do que ele segura, no quadro da mão (o mesmo nas duas)
local WING = { 1, -0.5, 0.3 }

-- a caneca (Left) ou a garrafa (Right) com o meio dela em (x para fora, y, z), caída `tilt`
local function set(b: Body, side: string, x: number, y: number, z: number, tilt: V, pole: V?)
	local k = if side == "Right" then 1 else -1
	local m = Rig.turn({ tilt[1], tilt[2] * k, -tilt[3] * k })
	local o = Rig.on(m, CUP)
	Rig.hold(b, side, x - o[1] * k, y - o[2], z - o[3], pole or WING, m, Kit.GRIP)
end

-- o mesmo num caminho: { { quando, x, y, z, para trás, girada, para fora }, ... }
local function carried(b: Body, side: string, t: number, points: { V }, pole: V?)
	local v = {}
	for i = 2, 7 do
		local list = {}
		for n, p in points do
			list[n] = { p[1], p[i] or 0 }
		end
		v[i - 1] = track(t, list)
	end
	set(b, side, v[1], v[2], v[3], { v[4], v[5], v[6] }, pole)
end

-- a caneca na boca: vai com a cabeça; back = quanto ela vira para trás (graus)
local function sip(b: Body, back: number)
	local x, y, z = spot(b, "Left", { 0.06, 4.02, -1.42 }, true)
	set(b, "Left", x, y, z, { back, 62, 0 }, { 1, -0.3, 0.1 })
end

-- sentado: lean = o tronco para a frente (graus), s = o peso (1 = no lado da bota)
local function seat(b: Body, lean: number, s: number)
	b.pose.Root = { 5, 0, 1.4 * s, 0.03 * s, LOW, BACK }
	b.pose.Waist, b.pose.Neck = { -5 - lean, 0, -1.6 * s }, { 0.5 * lean, 0, 0 }
end

-- o pé da bota plantado e o do chinelo de calcanhar no chão, com a ponta para cima; lift e twist = ele no ar, sacudindo
local function feet(b: Body, tap: number, lift: number?, twist: number?)
	foot(b, "Right", BOOT[1], 0, BOOT[2], 0, BOOT[3])
	foot(b, "Left", -SLIP[1], lift or 0, SLIP[2], TOES + tap, SLIP[3] + (twist or 0))
end

local REST = { { 1.42, 2.3, -1.0, 0, 0, 0 }, { 1.04, 2.1, -1.32, -4, 18, 0 } } -- a garrafa no joelho da bota e a caneca na frente da barriga

local function home(b: Body)
	seat(b, 4, 0)
	feet(b, 0)
	for i, side in { "Right", "Left" } do
		local p = REST[i]
		set(b, side, p[1], p[2], p[3], { p[4], p[5], p[6] })
	end
end

---------------------------------------------------------------------
-- as cenas
---------------------------------------------------------------------

local IDLE = 8
local function idle(b: Body, u: number)
	local t = u * IDLE
	local pour = during(t, 0.1, 1.6, 0.36)
	local blow = during(t, 1.4, 2.34, 0.3)
	local gulp, tip = during(t, 2.2, 3.62, 0.34), pass(t, 2.5, 3.4)
	local glug = wave(3 * (t - 2.6)) * during(t, 2.6, 3.44, 0.14)
	local sigh = during(t, 3.5, 4.3, 0.26)
	local clock = during(t, 4.16, 5.24, 0.24)
	local hot = pass(t, 5.0, 5.12) * (1 - pass(t, 5.95, 6.25)) -- percebeu: o pé pula e sacode
	local peer = during(t, 6.0, 6.86, 0.24)
	local shrug = during(t, 6.74, 7.72, 0.22)
	local s = track(t, { { 0, 0 }, { 0.6, -0.7 }, { 1.3, -0.6 }, { 1.9, 0.4 }, { 3.2, 0.3 }, { 3.9, -0.5 }, { 4.5, -0.8 }, { 5.0, -0.6 }, { 5.2, 1.2 }, { 5.9, 1 }, { 6.5, -0.3 }, { 7.2, 0 }, { 8, 0 } })
	seat(b, 4 + 8 * pour + 9 * blow - 9 * gulp * tip + 3 * gulp - 7 * sigh * hill(t, 3.5, 3.86) + 9 * sigh * hill(t, 3.8, 4.3) + 6 * clock - 12 * hot + 8 * peer - 4 * shrug, s)
	b.pose.Root[5] += 0.03 * hill(t, 5.0, 5.3) + 0.025 * shrug
	b.pose.Waist[2] = -9 * pour + 6 * clock + 6 * peer
	b.pose.Waist[3] += 10 * pour -- (o braço é curto para a barriga: o ombro da garrafa sobe, e o da caneca desce e vem para a frente)
	local neck = b.pose.Neck
	neck[1] += -14 * pour - 4 * blow + gulp * (-8 + 34 * tip) + 2.5 * glug + 10 * hill(t, 3.48, 3.84) - 12 * hill(t, 3.8, 4.3) - 15 * clock - 26 * hot - 12 * peer + 3 * shrug
	neck[2] = 20 * pour + 10 * blow + 12 * gulp + 11 * clock + 6 * hot + 12 * peer - 14 * hill(t, 6.9, 7.6)
	neck[3] = -6 * pour + 3 * gulp - 4 * clock + 9 * shrug
	feet(b, 5 * wave(1.5 * t) * (1 - clock) * (1 - hot), 0.7 * hot, 18 * wave(5 * (t - 5.1)) * hot)
	-- a garrafa: derrama e volta para o joelho; abre para o lado quando ele dá de ombros
	carried(b, "Right", t, {
		{ 0, table.unpack(REST[1]) }, { 0.2, 1.12, 2.86, -1.42, 0, 0, -14 }, { 0.44, 0.2, 3.16, -1.24, table.unpack(POUR) }, { 1.24, 0.2, 3.16, -1.24, table.unpack(POUR) }, { 1.54, 1.1, 2.8, -1.4, 0, 0, -16 },
		{ 1.84, table.unpack(REST[1]) }, { 5.0, table.unpack(REST[1]) }, { 5.16, 1.5, 2.7, -0.5, 0, 0, 24 }, { 5.9, 1.4, 2.5, -0.5, 0, 0, 16 }, { 6.3, table.unpack(REST[1]) },
		{ 6.76, table.unpack(REST[1]) }, { 7.0, 1.62, 2.85, -0.75, 4, 0, 24 }, { 7.5, 1.62, 2.85, -0.75, 4, 0, 24 }, { 8, table.unpack(REST[1]) },
	})
	-- a caneca
	carried(b, "Left", t, {
		{ 0, table.unpack(REST[2]) }, { 0.44, 0.68, 1.8, -1.36, 0, 44, 0 }, { 1.26, 0.68, 1.8, -1.36, 0, 44, 0 }, { 1.7, 0.3, 2.62, -1.5, 10, 40, 0 }, { 2.2, 0.3, 2.62, -1.5, 10, 40, 0 },
		{ 3.5, 0.3, 2.62, -1.5, 10, 40, 0 }, { 3.9, 1.0, 2.1, -1.36, 0, 24, 0 }, { 4.16, 1.0, 2.1, -1.36, 0, 24, 0 }, { 4.44, 0.78, 2.9, -1.3, table.unpack(SPILL) }, { 5.0, 0.78, 2.9, -1.3, table.unpack(SPILL) },
		{ 5.3, 1.3, 2.7, -0.9, 0, 20, -20 }, { 5.95, 1.2, 2.5, -1.0, 0, 20, -10 }, { 6.24, 0.4, 3.05, -1.4, 40, 40, 0 }, { 6.7, 0.4, 3.05, -1.4, 40, 40, 0 }, { 7.0, 1.44, 2.84, -0.86, 0, 10, 34 },
		{ 7.5, 1.44, 2.84, -0.86, 0, 10, 34 }, { 8, table.unpack(REST[2]) },
	})
	over(b, gulp, function(o: Body)
		sip(o, 22 + 44 * tip + 3 * glug)
	end)
end

local GREET = 2.2
local STROKE, WALL = 3.9, 58 -- passadas por segundo (os quadros do trecho caem na ponta de cada uma) e para onde fica a parede que não existe (graus, à esquerda)
local WALLWARD = Rig.turn({ 0, WALL, 0 })
-- em pé, virado `turn` graus para a esquerda dele
local function up(b: Body, turn: number)
	b.pose.Root = { 0, 0.4 * turn, 0, 0, -0.06, 0.05 }
	b.pose.Waist, b.pose.Neck = { -4, 0.6 * turn, 0 }, { 2, 0, 0 }
	foot(b, "Right", BOOT[1], 0, BOOT[2], 0, BOOT[3])
	foot(b, "Left", -1.05, 0, -0.84, 0, 22)
end

local function greet(b: Body, u: number)
	local t = u * GREET
	local rise, sit = pass(t, 0.04, 0.34), pass(t, 1.62, 1.98)
	local work = during(t, 0.6, 1.62, 0.12)
	local look = during(t, 1.1, 1.52, 0.12)
	local swing = wave(STROKE * (t - 0.6)) -- 1 = a colher lá na frente, -1 = para trás
	local start = posed(b, home)
	up(b, WALL - 18 * look)
	b.pose.Waist[1] -= 4 * swing * work
	b.pose.Neck = { 6 - 4 * look, 10 - 62 * look, 7 * wave(STROKE / 2 * (t - 0.6)) * work }
	b.pose = mix(start, b.pose, rise * (1 - sit))
	b.pose.Root[5] += 0.3 * hill(t, 0.02, 0.4) + 0.05 * hill(t, 1.6, 1.8)
	local air = hill(t, 0.06, 0.4)
	foot(b, "Right", BOOT[1], 0.32 * air, BOOT[2], -20 * air, BOOT[3])
	local k = rise * (1 - sit)
	foot(b, "Left", -(SLIP[1] + (1.05 - SLIP[1]) * k), 0.4 * air + 0.12 * hill(t, 1.62, 1.98), SLIP[2] + (-0.84 - SLIP[2]) * k, TOES * (1 - k) - 16 * air, SLIP[3] + (22 - SLIP[3]) * k)
	-- a caneca atrás das costas, com o vapor entregando
	over(b, during(t, 0.16, 1.98, 0.22), function(o: Body)
		local x, y, z = spot(o, "Left", { 1.75 - 1.05 * pass(t, 0.38, 0.54), 2.6, 1.2 })
		set(o, "Left", x, y, z, { 0, 150, 0 }, { 1, -0.2, 0.6 })
	end)
	over(b, during(t, 0.03, 0.5, 0.15) + during(t, 1.7, 2.18, 0.15), function(o: Body) -- (dá a volta por fora: por dentro tem a barriga)
		local w = pass(t, 0.1, 0.3) * (1 - pass(t, 1.86, 2.08))
		local x, y, z = spot(o, "Left", { 1.95 + 0.4 * w, 2.5 + 0.25 * w, -1.05 + w })
		set(o, "Left", x, y, z, { 0, -80 * w - WALL * k, 0 }, { 0.4, -0.6, 1 })
	end)
	-- a garrafa vai para trás do quadril e a mão volta com a colher
	over(b, during(t, 0.14, 0.64, 0.16) + during(t, 1.6, 2.1, 0.16), function(o: Body)
		Rig.hand(o, "Right", 1.72, 1.8, 0.55, { 1, 0, 0.6 })
	end)
	over(b, work, function(o: Body)
		local tool = Rig.mul(WALLWARD, Rig.mul(Rig.turn({ -56 - 40 * swing, 0, 0 }), Rig.turn({ 0, -48, 0 })))
		Rig.hold(o, "Right", -0.44 - 0.18 * swing, 2.86 - 0.34 * swing, -1.87 - 0.1 * swing, { 0.6, -1, 0.2 }, tool, Kit.GRIP)
	end)
end

-- atrás do balde: down = 1 agachado, 0 espiando
local FAR = 2.7
local function duck(b: Body, down: number, look: number, shake: number)
	b.pose.Root = { -12, 0, 1.4 * shake, 0.02 * shake, -0.5 - 0.42 * down, (FAR + 0.35) / b.tall }
	b.pose.Waist, b.pose.Neck = { -14 - 12 * down, 0, 0 }, { 8 - 14 * down, 30 * look + 3 * shake, 0 }
	foot(b, "Right", 1.0, 0, FAR - b.toe, 0, 26)
	foot(b, "Left", -1.0, 0, FAR - b.toe, 0, 26)
	head(b, "Right", 1.12, 5.2 + 0.03 * shake, -0.3, { 1, 0.1, -0.2 })
	head(b, "Left", 1.12, 5.2 - 0.03 * shake, -0.3, { 1, 0.1, -0.2 })
end

-- no ar, com a garrafa e a caneca bem longe da cara
local function spread(b: Body)
	for _, side in { "Right", "Left" } do
		local x, y, z = spot(b, side, { 1.95, 4.0, -0.75 })
		set(b, side, x, y, z, { 0, 0, 26 }, { 0.6, -1, 0.2 })
	end
end

local STYLES: { [string]: { [string]: any } } = {
	Pedreiro = {
		Idle = idle,
		Greet = greet,
		Scare = function(b: Body, u: number)
			local start, last = posed(b, home), posed(b, function(o: Body)
				duck(o, 1, 0, 0)
			end)
			local k, air = smooth((u - 0.1) / 0.8), hill(u, 0.04, 0.96)
			b.pose = mix(start, last, k)
			b.pose.Root[5] += 0.95 * air
			for side, i in { Right = 1, Left = -1 } do
				local from = if i == 1 then BOOT else SLIP
				foot(b, side, i * (from[1] + (1.0 - from[1]) * k), 1.5 * air, from[2] + (FAR - b.toe - from[2]) * k, (if i == 1 then 0 else TOES * (1 - k)) - 20 * air, from[3] + (26 - from[3]) * k)
			end
			over(b, during(u, 0.02, 0.96, 0.26), spread)
		end,
		Hide = function(b: Body, u: number)
			duck(b, 1, 0, wave(5 * u))
		end,
		Peek = function(b: Body, u: number)
			local t = u * 2.2
			duck(b, 1 - during(t, 0.05, 1.9, 0.4), track(t, { { 0.5, 0 }, { 0.8, 1 }, { 1.05, 1 }, { 1.35, -1 }, { 1.6, -1 }, { 1.8, 0 } }), 0)
		end,
		Rise = function(b: Body, u: number)
			local from, to = posed(b, function(o: Body)
				duck(o, 1, 0, 0)
			end), posed(b, home)
			local k, air = smooth((u - 0.08) / 0.72), hill(u, 0.08, 0.8)
			b.pose = mix(from, to, k)
			b.pose.Root[5] += 0.8 * air
			for side, i in { Right = 1, Left = -1 } do
				local goal = if i == 1 then BOOT else SLIP
				foot(b, side, i * (1.0 + (goal[1] - 1.0) * k), 1.4 * air, FAR - b.toe + (goal[2] - FAR + b.toe) * k, (if i == 1 then 0 else TOES * k) - 20 * air, 26 + (goal[3] - 26) * k)
			end
			over(b, during(u, 0.04, 0.96, 0.24), spread)
		end,
	},
}
WorksClips.Styles = STYLES

---------------------------------------------------------------------
-- os clipes
---------------------------------------------------------------------

-- o tempo (s), quem ganha, a entrada e a saída (s), se é laço e os quadros: { { até quando (s), quantos } }, juntos onde o gesto é rápido
type Row = { Length: number, Priority: number, In: number, Out: number, Looped: boolean?, Beats: { V } }
local PLAN: { [string]: Row } = {
	Idle = { Length = IDLE, Priority = Rig.Idle, In = 0.25, Out = 0.2, Looped = true, Beats = { { 1.3, 13 }, { 2.4, 9 }, { 3.6, 16 }, { 4.2, 6 }, { 5.0, 9 }, { 6.0, 18 }, { 8, 17 } } },
	Greet = { Length = GREET, Priority = Rig.Act, In = 0.06, Out = 0.2, Beats = { { 0.6, 8 }, { 1.625, 16 }, { 2.2, 6 } } },
	Scare = { Length = 0.5, Priority = Rig.Hurt, In = 0.03, Out = 0.08, Beats = { { 0.5, 14 } } },
	Hide = { Length = 1, Priority = Rig.Act, In = 0.08, Out = 0.12, Looped = true, Beats = { { 1, 24 } } },
	Peek = { Length = 2.2, Priority = Rig.Act, In = 0.08, Out = 0.1, Beats = { { 2.2, 26 } } },
	Rise = { Length = 0.9, Priority = Rig.Act, In = 0.08, Out = 0.2, Beats = { { 0.9, 18 } } },
}

WorksClips.Kinds = {} :: { [string]: boolean }
for kind in PLAN do
	WorksClips.Kinds[kind] = true
end

function WorksClips.Name(id: string, kind: string): string
	return "Obr" .. id .. kind
end

function WorksClips.Rate(_: any, _: string, _: number): number
	return 1
end

function WorksClips.Register(clips: { [string]: any }, look: any)
	for _, person in look.People do
		local style = STYLES[person.Id]
		if style then
			local drawn, k = table.clone(person), DRAWN / person.Scale[1]
			drawn.Scale = { person.Scale[1] * k, person.Scale[2] * k }
			local function new(): Body
				return Rig.New(drawn)
			end
			for kind, row in PLAN do
				local plan = { Length = row.Length, Count = 0, Priority = row.Priority, In = row.In, Out = row.Out, Looped = row.Looped }
				clips[WorksClips.Name(person.Id, kind)] = Rig.Lazy(new, plan, style[kind], Kit.beats(row.Beats, row.Length))
			end
		end
	end
end

return WorksClips
