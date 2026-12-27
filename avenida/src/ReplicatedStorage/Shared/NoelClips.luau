--!strict
--[[
	NoelClips (ModuleScript em ReplicatedStorage > Shared): o jeito do Ladrão Noel (Config.NoelLook), o primeiro boneco que a pessoa vê: o ladrão do jogo disfarçado de
	Papai Noel, no pé da árvore da praça, dando o presente do dia.
	Lógica pura (só números, testada no Lune), com as contas do ClipRig e do ClerkClips (Kit); a interface é a mesma do ClerkClips, e quem toca é o Clerks.
	  NoelClips.Register(clips, look)   cria em BodyClips.Clips os clipes Noe<Id><tipo>; as contas ficam para a fila da tela (ClipRig.Lazy)
	  NoelClips.Name(id, kind), NoelClips.Rate(person, kind, v) (sempre 1), NoelClips.Kinds
	Os tipos (ali ninguém assalta: não tem susto nem esconderijo):
	  Idle    começa e acaba na pose da estátua, porque ele entra no lugar dela na frente de todo mundo. Sacode o presente no ouvido e ri de barriga; de tanto rir, a barba
	          de mentira cai no elástico: ele arregala os olhos, olha para os dois lados (alguém viu?) e a puxa de volta. Aí o saco pula sozinho nas costas: tem alguém lá
	          dentro. Ele olha por cima do ombro e dá duas cotoveladas: "quieto!"
	  Greet   chegou alguém: acena com a mão do saco, bem grande; o saco escorrega e ele o segura com o quadril, rindo
	  Give    o presente do dia: a mão vai no saco, remexe, volta com um presente e o estende com uma reverência. Em Hand (a ficha) ele está na mão da pessoa
	As horas são as das Props e dos Beats da ficha (o noelclips_spec confere). O saco anda com o quadril e o casaco com o tronco: girar um contra o outro (hop) faz o saco
	pular sem o corpo. Os pontos são do corpo no tamanho dele: x para fora do lado da mão, y para cima do chão, -z para a frente.
]]

local Rig = require(script.Parent.ClipRig)
local Kit = require(script.Parent.ClerkClips).Kit

local NoelClips = {}

type V = { number }
type Body = Rig.Body
type Fn = Rig.Fn

local during, track = Rig.during, Rig.track
local wave, hill, over = Kit.wave, Kit.hill, Kit.over

---------------------------------------------------------------------
-- o corpo dele
---------------------------------------------------------------------

local TOE = 0.56 -- do tornozelo à ponta da bota (art/blender/LadraoNoel.py)
local APART, OUT = 0.42, 9 -- cada tornozelo, do meio; e a bota, virada para fora (graus)
local LOW = -0.015 -- o joelho quase reto (partes da altura): dobrado, a perna sairia pela frente da bota
local GIFT = { 1.14, 1.74, -0.86 } -- a mão do presente na pose da estátua
local ROPE = { 1.04, 2.5, -0.6 } -- a outra, na corda do saco
local SHOULDER, REACH = { -0.93, 2.08, 0 }, 0.92 -- o ombro da mão da corda, em pé, e até onde o braço vai
local SHOW, GRAB = { 0.5, -1, 0.4 }, { 1, -0.6, 0.2 } -- para onde vai o cotovelo de cada uma

-- em pé, com o peso no meio
local function still(b: Body)
	b.pose.Root, b.pose.Waist, b.pose.Neck = { 0, 0, 0, 0, LOW, 0 }, { 0, 0, 0 }, { 0, 0, 0 }
end

-- os dois pés no chão. tip = na ponta deles (graus), com o corpo subindo junto; way = virados para a esquerda dele, em volta do meio; heel = o calcanhar que sobe
-- com o quadril, quando ele cai para um lado (+ o do lado do saco, - o do presente)
local function plant(b: Body, tip: number, way: number?, heel: number?)
	b.pose.Root[5] += TOE * math.sin(math.rad(tip)) / b.tall
	local turned = way or 0
	local a = math.rad(turned)
	for side, k in { Right = 1, Left = -1 } do
		local w = math.rad(turned - k * OUT)
		Rig.foot(b, side, k * APART * math.cos(a) - TOE * math.sin(w), 0, -k * APART * math.sin(a) - TOE * math.cos(w), -tip - math.max(0, -k * (heel or 0)), OUT - k * turned)
	end
end

-- a mão do presente em (x para fora, y, z), com ele em pé, caído `tilt` { para trás, girado, para fora }
local function gift(b: Body, x: number, y: number, z: number, tilt: V?, pole: V?)
	local v = tilt or { 0, 0, 0 }
	Rig.hold(b, "Right", x, y, z, pole or SHOW, Rig.turn({ v[1], v[2], -v[3] }), Kit.GRIP)
end

-- num caminho: { { quando, x, y, z, para trás, girado, para fora }, ... }
local function at(t: number, points: { V }): V
	local v = {}
	for i = 2, 7 do
		local list = {}
		for n, p in points do
			list[n] = { p[1], p[i] or 0 }
		end
		v[i - 1] = track(t, list)
	end
	return v
end

-- a mão do presente nesse caminho, `lift` mais alta
local function carried(b: Body, t: number, points: { V }, pole: V?, lift: number?)
	local v = at(t, points)
	gift(b, v[1], v[2] + (lift or 0), v[3], { v[4], v[5], v[6] }, pole)
end

-- a mão do saco, na corda, que vai com ele
local function rope(b: Body)
	local m, o = Rig.pelvis(b)
	local p = Rig.on(m, { -ROPE[1], ROPE[2], ROPE[3] })
	Rig.hand(b, "Left", -(p[1] + o[1]), p[2] + o[2], p[3] + o[3], GRAB)
end

-- a mesma mão solta, num caminho (x para fora)
local function free(b: Body, t: number, points: { V }, pole: V?)
	local v = at(t, points)
	Rig.hand(b, "Left", v[1], v[2], v[3], pole or GRAB, { v[4], v[5], v[6] })
end

-- o saco pula `up` graus e o corpo fica
local function hop(b: Body, up: number)
	b.pose.Root[1] -= up
	b.pose.Waist[1] += up
end

---------------------------------------------------------------------
-- as cenas
---------------------------------------------------------------------

-- os três "ho" da risada, de a até a + 3 * HO: 0 em cada começo e 1 no meio de cada um
local HO = 0.35
local function ho(t: number, a: number): number
	return hill(t, a, a + HO) + hill(t, a + HO, a + 2 * HO) + hill(t, a + 2 * HO, a + 3 * HO)
end

local IDLE = 10.4
local LAUGH, FALLS, BACK, KICK = 2.05, 3.1, 4.84, 6.5 -- ri; a barba cai; a barba volta; o saco pula
local function idle(b: Body, u: number)
	local t = u * IDLE
	still(b)
	local root, waist, neck = b.pose.Root, b.pose.Waist, b.pose.Neck
	-- respira, e passa o peso de um pé para o outro
	local air, s = wave(t / 2.6), wave(t / IDLE)
	waist[1] += 1.1 * air
	neck[1] -= 0.8 * air
	root[4] += 0.03 * s
	root[3] -= 0.8 * s
	-- 1. o presente no ouvido, e a risada: a pança e os ombros pulam, e o saco pula atrás
	local listen, shake = during(t, 0.5, 2.0, 0.4), wave(4.5 * (t - 0.95)) * during(t, 0.95, 1.8, 0.15)
	local laugh, bump = during(t, LAUGH - 0.12, FALLS + 0.1, 0.16), ho(t, LAUGH)
	root[5] -= 0.04 * laugh
	root[6] -= 0.36 * laugh + 0.14 * bump -- (a pança vai para a frente e a cabeça fica onde estava: atrás do gorro há uma lâmpada da árvore)
	root[1] += laugh + 2 * bump
	waist[1] += 4 * laugh + 5 * bump
	neck[1] += 3 * listen + 3 * laugh - 11 * bump
	neck[2] += 10 * listen
	neck[3] -= 10 * listen + 2 * shake
	hop(b, 6 * ho(t - 0.09, LAUGH))
	-- 2. a barba caiu: pára tudo, olha para um lado e para o outro
	local caught = during(t, FALLS, BACK, 0.12)
	local look = track(t, { { 3.42, 0 }, { 3.64, 1 }, { 4.0, 1 }, { 4.26, -1 }, { 4.6, -1 }, { 4.8, 0 } })
	root[2] += 9 * look
	neck[1] += -4 * caught + 5 * hill(t, BACK - 0.1, BACK + 0.35)
	root[6] -= 0.16 * hill(t, BACK - 0.1, BACK + 0.35)
	neck[2] += 30 * look
	-- 3. o saco pula, e ele: "quieto!"
	local kick = hill(t, KICK, KICK + 0.3) + 0.6 * hill(t, KICK + 0.32, KICK + 0.56)
	local turned = during(t, KICK + 0.35, 8.05, 0.26)
	local jab = hill(t, 7.08, 7.34) + hill(t, 7.36, 7.64)
	hop(b, 17 * kick + 5 * hill(t, 7.2, 7.4) + 5 * hill(t, 7.49, 7.7))
	waist[1] -= 10 * hill(t, KICK, KICK + 0.5)
	root[6] -= 0.08 * hill(t, KICK, KICK + 0.5)
	root[2] += 2 * turned + 10 * jab
	root[3] += 5 * jab
	neck[1] += 9 * hill(t, KICK, KICK + 0.5) - 4 * turned
	neck[2] += 46 * turned - 8 * jab
	neck[3] += 6 * turned
	plant(b, 13 * bump + 9 * hill(t, FALLS, FALLS + 0.24) + 8 * hill(t, KICK, KICK + 0.4), 0, -5 * jab)
	-- a mão do presente
	carried(b, t, {
		{ 0, table.unpack(GIFT) }, { 0.45, table.unpack(GIFT) }, { 0.9, 1.46, 2.48, -0.06 }, { 1.85, 1.46, 2.48, -0.06 }, { 2.18, 1.24, 1.84, -0.78 }, { FALLS, 1.24, 1.84, -0.78 },
		{ FALLS + 0.18, 1.5, 1.74, -0.6, 0, 0, 10 }, { 4.7, 1.5, 1.74, -0.6, 0, 0, 10 }, { 5.3, table.unpack(GIFT) }, { IDLE, table.unpack(GIFT) },
	}, nil, 0.16 * bump + 0.05 * shake)
	-- a mão da corda: larga quando a barba cai, e é ela que a puxa de volta; depois, dá as cotoveladas
	rope(b)
	over(b, during(t, FALLS, 5.7, 0.2), function(o: Body)
		free(o, t, {
			{ FALLS, 1.5, 2.35, -0.5 }, { 4.44, 1.5, 2.3, -0.5 }, { 4.7, 0.82, 2.24, -0.84 }, { 4.94, 0.9, 3.0, -0.72 }, { 5.2, 0.88, 2.94, -0.72 }, { 5.5, 1.1, 2.6, -0.66 },
		})
	end)
	over(b, during(t, KICK + 0.1, 8.3, 0.22), function(o: Body)
		free(o, t, {
			{ KICK + 0.1, 1.3, 2.2, -0.6 }, { 7.06, 0.7, 2.2, -0.96 }, { 7.21, 1.0, 2.06, -0.26 }, { 7.35, 0.74, 2.18, -0.92 }, { 7.5, 1.0, 2.06, -0.26 }, { 7.76, 0.8, 2.2, -0.88 }, { 8.2, 1.05, 2.42, -0.7 },
		}, { 1, 0, 0.5 })
	end)
end

local GREET = 2
local function greet(b: Body, u: number)
	local t = u * GREET
	still(b)
	local root, waist, neck = b.pose.Root, b.pose.Waist, b.pose.Neck
	local up = during(t, 0, 1.88, 0.24)
	local slip, bump = track(t, { { 0.26, 0 }, { 0.62, 1 }, { 0.78, 0 } }), hill(t, 0.62, 0.98) -- o saco escorrega; a quadrilada que o joga de volta
	local laugh, belly = during(t, 0.86, 1.82, 0.16), ho(t, 0.9)
	-- o corpo cai para o lado do presente, e o braço do saco sobe mais
	root[3] -= 7 * up - 9 * slip + 8 * bump
	root[4] += 0.05 * up - 0.14 * bump
	root[5] -= 0.04 * laugh
	root[6] -= 0.1 * up + 0.34 * laugh + 0.12 * belly
	root[1] += laugh + 2 * belly
	waist[3] -= 4 * up + 3 * slip - 6 * bump
	waist[1] += 3 * laugh + 5 * belly
	neck[1] += 2 * up + 3 * laugh - 11 * belly
	neck[3] += 7 * up - 4 * slip
	hop(b, -10 * slip + 15 * bump + 5 * ho(t - 0.09, 0.9))
	plant(b, 12 * belly, 0, 6 * up + 20 * bump + 5 * laugh) -- o peso vai para o outro pé, e a perna do saco dá o empurrão
	gift(b, GIFT[1] + 0.16 * up, GIFT[2] + 0.16 * belly, GIFT[3] - 0.14 * laugh)
	rope(b)
	over(b, up, function(o: Body)
		-- o braço esticado, abanando em volta do ombro
		local m, from = Rig.chest(o)
		local p, open = Rig.on(m, SHOULDER), math.rad(46 - 24 * wave(2.4 * (t - 0.2)))
		Rig.hand(o, "Left", -(p[1] + from[1]) + REACH * math.cos(open), p[2] + from[2] + REACH * math.sin(open), p[3] + from[3] - 0.2, { 1, -0.4, 0.1 })
	end)
end

local GIVE = 1.7
local function give(b: Body, u: number)
	local t = u * GIVE
	still(b)
	local root, waist, neck = b.pose.Root, b.pose.Waist, b.pose.Neck
	-- o quadril traz o saco para o lado e o tronco cai para trás, para a mão entrar nele à vista de quem espera; remexe; volta de uma vez
	local dig = track(t, { { 0.05, 0 }, { 0.29, 1 }, { 0.64, 1 }, { 0.86, 0 } })
	local fuss = wave(5.5 * (t - 0.26)) * during(t, 0.26, 0.66, 0.08)
	local bow, nod = track(t, { { 0.8, 0 }, { 1.04, 1 }, { 1.24, 1 }, { 1.54, 0 } }), hill(t, 0.98, 1.44)
	root[2] += 66 * dig
	root[3] -= 4 * dig
	waist[1] += 18 * dig
	waist[2] -= 20 * dig
	neck[1] -= 24 * dig - 20 * bow + 18 * nod
	neck[2] -= 42 * dig
	neck[3] -= 6 * dig + 4 * fuss
	root[1] -= 13 * bow
	root[5] -= 0.05 * bow
	root[6] -= 0.12 * bow
	waist[1] -= 14 * bow
	hop(b, 9 * math.abs(fuss))
	plant(b, 0, 30 * dig, 7 * dig + 6 * math.abs(fuss))
	if bow > 0 then -- a reverência: um pé atrás
		Rig.foot(b, "Left", -APART - TOE * math.sin(math.rad(OUT)), 0, 0.3 * bow - TOE * math.cos(math.rad(OUT)), -16 * bow, OUT)
	end
	-- o presente entra no saco (e sai dele) à frente da mão; depois da entrega, a mão vazia passa por trás do quadril, com o cotovelo para fora, e volta com o de sempre
	local out = during(t, 1.2, 1.64, 0.14)
	carried(b, t, {
		{ 0, table.unpack(GIFT) }, { 0.12, 1.62, 1.72, -0.34, 35, 10 }, { 0.21, 1.6, 1.74, 0.3, 85, 20 }, { 0.3, 1.2, 1.78, 0.5, 90, 20 }, { 0.64, 1.2, 1.78, 0.5, 90, 20 }, { 0.8, 1.55, 1.8, -0.36, 0, 20 }, { 1.0, 1.0, 1.62, -1.5, -12 },
		{ 1.2, 1.0, 1.54, -1.5 }, { 1.42, 1.32, 1.5, 0.12 }, { GIVE, table.unpack(GIFT) },
	}, { SHOW[1] + 0.7 * out, SHOW[2] + 1.2 * out, SHOW[3] + 0.6 * out }, 0.12 * fuss)
	rope(b)
end

local STYLES: { [string]: { [string]: Fn } } = { Noel = { Idle = idle, Greet = greet, Give = give } }
NoelClips.Styles = STYLES

---------------------------------------------------------------------
-- os clipes
---------------------------------------------------------------------

-- o tempo (s), quem ganha, a entrada e a saída (s), se é laço e os quadros: { { até quando (s), quantos } }, juntos onde o gesto é rápido
type Row = { Length: number, Priority: number, In: number, Out: number, Looped: boolean?, Beats: { V } }
local PLAN: { [string]: Row } = {
	Idle = { Length = IDLE, Priority = Rig.Idle, In = 0.25, Out = 0.2, Looped = true, Beats = { { 0.95, 5 }, { 1.85, 16 }, { 3.1, 16 }, { 5.0, 18 }, { 6.5, 6 }, { 7.8, 22 }, { 10.4, 10 } } },
	Greet = { Length = GREET, Priority = Rig.Act, In = 0.08, Out = 0.2, Beats = { { 2, 36 } } },
	Give = { Length = GIVE, Priority = Rig.Act, In = 0.08, Out = 0.2, Beats = { { 1.7, 34 } } },
}

NoelClips.Kinds = {} :: { [string]: boolean }
for kind in PLAN do
	NoelClips.Kinds[kind] = true
end

function NoelClips.Name(id: string, kind: string): string
	return "Noe" .. id .. kind
end

function NoelClips.Rate(_: any, _: string, _: number): number
	return 1
end

function NoelClips.Register(clips: { [string]: any }, look: any)
	for _, person in look.People do
		local style = STYLES[person.Id]
		if style then
			local function new(): Body
				local b = Rig.New(person)
				b.toe = TOE
				return b
			end
			for kind, row in PLAN do
				local plan = { Length = row.Length, Count = 0, Priority = row.Priority, In = row.In, Out = row.Out, Looped = row.Looped }
				clips[NoelClips.Name(person.Id, kind)] = Rig.Lazy(new, plan, style[kind], Kit.beats(row.Beats, row.Length))
			end
		end
	end
end

return NoelClips
