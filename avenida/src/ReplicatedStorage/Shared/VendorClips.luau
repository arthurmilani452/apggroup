--!strict
--[[
	VendorClips (ModuleScript em ReplicatedStorage > Shared): o jeito de cada atendente das lojas grandes se mexer (Config.VendorLook.People, pelo Id). Lógica pura
	(só números, testada no Lune), feita como o EliteClips: escreve os clipes no BodyClips, e quem toca é o BodyAnim. Um ID em Config.Animations com o mesmo nome
	ganha.
	  VendorClips.Register(clips, look)     cria em BodyClips.Clips os clipes de todo mundo: Ven<Id><tipo>. Só fazem as contas quando tocam (ClipRig.Lazy)
	  VendorClips.Name(id, kind)            o nome do clipe
	  VendorClips.Rate(person, kind, speed) sempre 1: ninguém anda
	  VendorClips.Kinds                     os tipos: { Idle = true, ... }
	  VendorClips.Things                    o que cada um tem nas mãos: { { Side, Grip, Mid }, ... }
	Os tipos: Idle (a mania dele, em laço), Greet (cumprimenta quem chega), Scare (o susto do assalto), Hide (encolhido atrás do balcão, em laço), Peek (sai do
	Hide, espia e volta para ele) e Rise (levanta e emenda no Idle). O pé não sai do lugar em nenhum.
	As contas são do ClipRig, tudo no tamanho de cada um (Scale): x para a direita dele, y para cima, -z para a frente (a rua), studs. O balcão está em -z.
]]

local Rig = require(script.Parent.ClipRig)

local VendorClips = {}

type V = { number }
type Body = Rig.Body
type Fn = Rig.Fn
-- o que vai na mão: de que lado, o giro no boneco em pé e o meio da coisa a partir da palma (os do Mao, no AtendentesBarraca.py)
type Thing = { Side: string, Grip: V, Mid: V }

local TAU = 2 * math.pi
local smooth, during, track, turn, mul, on = Rig.smooth, Rig.during, Rig.track, Rig.turn, Rig.mul, Rig.on
local foot, stand, hold = Rig.foot, Rig.stand, Rig.hold

---------------------------------------------------------------------
-- as contas que servem para todos
---------------------------------------------------------------------

-- entre dois pontos (ou dois giros em graus)
local function mix(a: V, c: V, k: number): V
	local out = {}
	for i, v in a do
		out[i] = v + (c[i] - v) * k
	end
	return out
end

-- o caminho macio entre pontos: { { quando, { x, y, z } }, ... }
local function glide(u: number, points: { { any } }): V
	local last = points[1]
	for _, p in points do
		if u <= p[1] then
			return mix(last[2], p[2], smooth((u - last[1]) / math.max(1e-6, p[1] - last[1])))
		end
		last = p
	end
	return last[2]
end

-- a coisa no ponto `at` (o meio dela, no mundo), com o giro m; pole = para onde o cotovelo aponta (x para fora)
local function give(b: Body, thing: Thing, at: V, m: V, pole: V)
	local k = if thing.Side == "Right" then 1 else -1
	local p = on(m, thing.Mid)
	hold(b, thing.Side, (at[1] - p[1]) * k, at[2] - p[2], at[3] - p[3], pole, m, thing.Grip)
end

-- o giro de uma coisa em pé: tomba `tilt` graus para trás (- = para a frente), `roll` para a esquerda dele, e gira `spin` em volta do eixo dela
local function lean(tilt: number, roll: number, spin: number): V
	return mul(turn({ tilt, 0, 0 }), mul(turn({ 0, 0, roll }), turn({ 0, spin, 0 })))
end

-- o tronco e a cabeça: { quanto sobe, para o lado, para trás, quadril y, z, cintura x, y, z, pescoço x, y, z } (os três primeiros em studs do boneco padrão)
local function body(b: Body, v: V)
	b.pose.Root, b.pose.Waist, b.pose.Neck = { 0, v[4], v[5], v[2], v[1], v[3] }, { v[6], v[7], v[8] }, { v[9], v[10], v[11] }
end

-- soma `more` na linha (o que falta em `more` fica como está)
local function plus(v: V, more: { [number]: number }): V
	local out = table.clone(v)
	for i, d in more do
		out[i] += d
	end
	return out
end

-- os quadros de um laço comprido: juntos onde ele treme e longe um do outro no resto. fast = { { de, até, passo }, ... }, em segundos
local function clock(length: number, slow: number, fast: { V }): V
	local out, at = { 0 }, 0
	local function run(to: number, step: number)
		local n = if to > at + 1e-6 then math.max(1, math.round((to - at) / step)) else 0
		for i = 1, n do
			table.insert(out, (at + (to - at) * i / n) / length)
		end
		at = math.max(at, to)
	end
	for _, f in fast do
		run(f[1], slow)
		run(f[2], f[3])
	end
	run(length, slow)
	return out
end

-- o giro de uma coisa chata: o cabo sobe para `up` e a cara dela vira para `face`
local function facing(up: V, face: V): V
	local y = Rig.unit(up)
	local d = Rig.dot(y, face)
	local z = Rig.unit({ face[1] - y[1] * d, face[2] - y[2] * d, face[3] - y[3] * d })
	local x = Rig.cross(y, z)
	return { x[1], y[1], z[1], x[2], y[2], z[2], x[3], y[3], z[3] }
end

---------------------------------------------------------------------
-- Dona Nalva, do Quiosque
---------------------------------------------------------------------

local COCO: Thing = { Side = "Right", Grip = { -90, 0, 30 }, Mid = { -0.66, 0.38, 0 } }
local ABANO: Thing = { Side = "Left", Grip = { -135, 60, 0 }, Mid = { 0, 0, 0 } }

-- o coco: { x, y, z do meio dele, tomba, rola, gira, e para onde vai o cotovelo (x, y, z) }: em cada lugar, o giro em que o punho quase não dobra
local function coco(b: Body, v: V)
	give(b, COCO, v, lean(v[4], v[5], v[6]), { v[7], v[8], v[9] })
end
-- o abano: { x, y, z da palma, para onde a folha sobe (x, y, z), para onde ela vira a cara (x, y, z) e o cotovelo (x, y, z) }
local function abano(b: Body, v: V, wave: number)
	give(b, ABANO, v, mul(facing({ v[4], v[5], v[6] }, { v[7], v[8], v[9] }), turn({ wave, 0, 0 })), { v[10], v[11], v[12] })
end
local nalva: { [string]: Fn } = {}
local NALVA = {
	Body = { -0.05, 0, 0, 0, 0, -1, 0, 0, 2, 0, 0 },
	Coco = { 1.7, 3.85, -1.1, 0, 0, -30, 0.29, -0.95, 0.1 },
	Ear = { 1.72, 5.0, -0.9, -8, -20, -22, 0.96, 0.19, 0.19 },
	Side = { 2.0, 4.8, -0.95, 0, -90, -30, 0.96, 0.19, 0.19 },
	Over = { 1.65, 4.95, -1.45, 20, -195, -42, 0.94, -0.19, 0.28 },
	-- agachada com a cabeça de pé, e um pouco mais alta, para espiar
	Low = { -1.24, 0, 1.04, 0, 0, -78, 0, 0, 50, 0, 0 }, LowCoco = { 1.62, 3.12, -1.05, 18, -14, -16, 0.67, -0.45, 0.59 },
	LowAbano = { -1.62, 2.62, -0.55, -0.2, 0.93, 0.12, 0.3, 0, 1, 0.5, -0.8, 0.3 },
	Spy = { -0.82, 0, 0.64, 0, 0, -58, 0, 0, 52, 0, 0 }, SpyCoco = { 1.88, 3.46, -0.95, 18, -10, -18, 0.67, -0.45, 0.59 },
	SpyAbano = { -1.98, 3.2, -0.6, -0.46, 0.86, 0.05, 0.45, 0, 1, 0.7, -0.7, -0.2 },
	Abano = { -1.8, 4.0, -1.0, -0.3, 0.93, -0.15, 0.7, 0.05, 1, 0.3, -1, 0.2 },
}

-- sacode o coco no ouvido (tem!), toma de canudinho, sacode de novo, vira de cabeça para baixo: acabou. Ri de si mesma e se abana
function nalva.Idle(b: Body, u: number)
	local t = 8 * u
	local shake = math.sin(TAU * 4 * (t - 1.1)) * during(t, 1.05, 2.15, 0.12) + math.sin(TAU * 4 * (t - 4.35)) * during(t, 4.3, 4.9, 0.1)
	local gulp = math.max(0, math.sin(TAU * 2 * (t - 2.65))) * during(t, 2.6, 3.95, 0.1)
	local laugh = during(t, 6.35, 7.7, 0.2)
	local ha = math.abs(math.sin(TAU * 2.2 * (t - 6.35))) * laugh
	local sway = math.sin(TAU * t / 2)
	local v = glide(t, {
		{ 0, NALVA.Body }, { 0.6, NALVA.Body },
		{ 1.05, { -0.09, 0.05, 0, -6, -2, 2, -6, -4, 4, -8, -13 } }, { 2.1, { -0.09, 0.05, 0, -6, -2, 2, -6, -4, 4, -8, -13 } }, -- escuta
		{ 2.6, { -0.04, 0, 0, 0, 0, 5, 0, 0, -8, 0, 0 } }, { 3.9, { -0.02, 0, 0, 0, 0, 11, 0, 0, -6, 0, 0 } }, -- toma
		{ 4.3, { -0.09, 0.05, 0, -6, -2, 2, -6, -4, 4, -8, -14 } }, { 4.85, { -0.09, 0.05, 0, -6, -2, 2, -6, -4, 4, -8, -14 } },
		{ 5.3, { -0.1, 0.03, 0, -8, 0, -4, -10, 0, -4, -16, -8 } }, { 6.1, { -0.12, 0.03, 0, -8, 0, -7, -10, 0, -8, -18, 8 } }, -- olha
		{ 6.5, { -0.02, 0, 0, 0, 0, 10, 0, 0, 12, 0, 0 } }, { 7.5, { -0.02, 0, 0, 0, 0, 9, 0, 0, 12, 0, 0 } }, -- ri
		{ 8, NALVA.Body },
	})
	b.pose.Root = { 0, v[4], v[5] + 2.2 * sway, v[2] + 0.035 * sway, v[1] - 0.05 * math.abs(shake) - 0.07 * ha + 0.03 * gulp, v[3] }
	b.pose.Waist = { v[6] + 3 * gulp - 7 * ha, v[7], v[8] - 1.4 * sway }
	b.pose.Neck = { v[9] - 7 * gulp + 7 * ha, v[10], v[11] - 1.2 * sway + 4 * shake }
	stand(b, { 0.42 * b.wide, -b.toe, 0, 8 })
	local c = glide(t, {
		{ 0, NALVA.Coco }, { 0.55, NALVA.Coco }, { 1.05, NALVA.Ear }, { 2.1, NALVA.Ear },
		{ 2.6, { 0.05, 4.02, -1.68, 4, 0, 15, 0.45, -1, 0.35 } }, { 3.9, { 0.05, 4.0, -1.66, 10, 0, 15, 0.45, -1, 0.35 } },
		{ 4.3, NALVA.Ear }, { 4.85, NALVA.Ear }, { 5.1, NALVA.Side }, { 5.35, NALVA.Over }, { 6.1, NALVA.Over }, { 6.35, NALVA.Side },
		{ 6.65, NALVA.Coco }, { 8, NALVA.Coco },
	})
	local drip = math.sin(TAU * 4 * (t - 5.45)) * during(t, 5.4, 5.98, 0.1)
	coco(b, { c[1], c[2] + 0.22 * shake + 0.13 * drip, c[3], c[4] + 7 * shake, c[5], c[6], c[7], c[8], c[9] })
	local f = glide(t, {
		{ 0, NALVA.Abano }, { 6.3, NALVA.Abano },
		{ 6.7, { -1.72, 4.2, -1.1, -0.05, 0.97, -0.1, 0.8, 0.15, 0.9, 0.3, -1, 0.2 } }, { 7.55, { -1.72, 4.2, -1.1, -0.05, 0.97, -0.1, 0.8, 0.15, 0.9, 0.3, -1, 0.2 } },
		{ 8, NALVA.Abano },
	})
	abano(b, f, 13 * math.sin(TAU * t) * (1 - laugh) + 24 * math.sin(TAU * 3 * (t - 6.35)) * laugh)
end

-- os dois braços para o alto, que nem quem chama barco: o coco de um lado e o abano do outro
function nalva.Greet(b: Body, u: number)
	local t = 1.4 * u
	local up = during(t, 0, 1.4, 0.3)
	local w = math.sin(TAU * 2.2 * (t - 0.28)) * during(t, 0.24, 1.2, 0.12)
	b.pose.Root = { 0, 0, 3.5 * w, 0.06 * w, -0.05 - 0.06 * math.abs(w), 0 }
	b.pose.Waist, b.pose.Neck = { -1 + 9 * up, 0, 5 * w }, { 2 + 7 * up, 0, 7 * w }
	stand(b, { 0.42 * b.wide, -b.toe, 0, 8 })
	coco(b, mix(NALVA.Coco, { 2.32 + 0.16 * w, 5.72 + 0.24 * w, -1.0, 8, -38 - 12 * w, -25, 0.96, 0.19, 0.19 }, up))
	abano(b, mix(NALVA.Abano, { -2.35 + 0.2 * w, 5.25 - 0.25 * w, -0.85, -0.55 + 0.25 * w, 0.85, -0.1, 0.25, 0, 1, 1, -0.7, 0.2 }, up), 10 * w)
end

-- o susto: pula, o coco quase cai da mão
function nalva.Scare(b: Body, u: number)
	local up = math.sin(math.pi * math.clamp((u - 0.06) / 0.6, 0, 1))
	local k, low = smooth(u / 0.22), smooth((u - 0.66) / 0.34)
	local slip = math.sin(math.pi * math.clamp((u - 0.12) / 0.7, 0, 1))
	b.pose.Root = { 0, 0, 0, 0, -0.05 - 0.1 * during(u, 0, 0.14, 0.07) + 0.42 * up - 0.3 * low, 0.1 * low }
	b.pose.Waist, b.pose.Neck = { -1 + 14 * up - 12 * low, 0, 0 }, { 2 + 12 * up - 4 * low, 0, 0 }
	local lift = 0.36 * up * b.tall
	foot(b, "Right", (0.42 + 0.12 * up) * b.wide, lift, -b.toe, -36 * up, 8 + 14 * up)
	foot(b, "Left", -(0.42 + 0.12 * up) * b.wide, lift, -b.toe, -36 * up, 8 + 14 * up)
	local y = 0.42 * up * b.tall
	coco(b, mix(NALVA.Coco, { 2.35, 5.55 + y, -0.95, 8, -36 - 44 * slip, -20 + 30 * slip, 0.9, -0.1, 0.3 }, k))
	abano(b, mix(NALVA.Abano, { -2.4, 5.1 + y, -0.8, -0.7, 0.75, -0.1, 0.3, 0, 1, 1, -0.6, 0.2 }, k), 26 * math.sin(TAU * 3 * u))
end

-- escondida: do outro lado do balcão só se vê a fruteira do chapéu, o coco e o abano, tremendo. k = o quanto ela já subiu para espiar
local function bowl(b: Body, k: number, look: number, tremble: number, t: number)
	local a, c = math.sin(TAU * 7 * t) * tremble, math.sin(TAU * 7 * t + 1.9) * tremble
	body(b, plus(mix(NALVA.Low, NALVA.Spy, k), { [1] = 0.012 * c, [2] = 0.03 * a + 0.1 * look, [7] = 6 * look, [10] = 34 * look, [11] = 2.5 * a - 3 * look }))
	stand(b, { 0.46 * b.wide, -b.toe, 0, 16 })
	coco(b, plus(mix(NALVA.LowCoco, NALVA.SpyCoco, k), { [1] = 0.05 * a, [2] = 0.03 * c, [5] = 4 * a }))
	abano(b, plus(mix(NALVA.LowAbano, NALVA.SpyAbano, k), { [1] = -0.05 * c }), 5 * c)
end
function nalva.Hide(b: Body, u: number)
	bowl(b, 0, 0, 1, u)
end
function nalva.Peek(b: Body, u: number)
	local t = 2.2 * u
	local k = track(t, { { 0, 0 }, { 0.12, -0.06 }, { 0.5, 1 }, { 1.72, 1 }, { 1.95, -0.05 }, { 2.2, 0 } })
	bowl(b, k, track(t, { { 0.5, 0 }, { 0.72, 1 }, { 1.05, 1 }, { 1.3, -1 }, { 1.62, -1 }, { 1.8, 0 } }), 1 - 0.75 * math.clamp(k, 0, 1), t)
end

-- levanta, ajeita a fruteira com a ponta do abano e já volta a sorrir
function nalva.Rise(b: Body, u: number)
	local k = track(u, { { 0, 0 }, { 0.5, 1.05 }, { 0.68, 1 } })
	local fix = during(u, 0.42, 1, 0.22)
	local v = mix(NALVA.Low, NALVA.Body, k)
	body(b, plus(v, { [6] = 6 * fix, [9] = 4 * fix, [11] = 9 * fix * math.sin(TAU * 2.4 * (u - 0.42)) }))
	stand(b, { (0.46 - 0.04 * math.clamp(k, 0, 1)) * b.wide, -b.toe, 0, 16 - 8 * k })
	coco(b, mix(NALVA.LowCoco, NALVA.Coco, k))
	abano(b, mix(mix(NALVA.LowAbano, NALVA.Abano, k), { -2.05, 5.0, -0.7, 0.05, 0.99, 0, 0.6, 0, 1, 0.5, -1, 0.2 }, fix), 9 * math.sin(TAU * 3 * u) * fix)
end

---------------------------------------------------------------------
-- para fora
---------------------------------------------------------------------

local STYLES: { [string]: { [string]: Fn } } = { Quiosque = nalva }
-- os quadros do Idle de cada um (até uns 90): mais juntos onde a mania treme
local TIMES: { [string]: V } = {
	Quiosque = clock(8, 0.125, { { 1.0375, 2.1625, 0.0625 }, { 4.2875, 4.9125, 0.0625 }, { 5.45, 5.95, 0.0625 }, { 6.35, 7.6, 0.0834 } }),
}

local PLAN: { [string]: Rig.Plan } = {
	Idle = { Length = 8, Count = 88, Priority = Rig.Idle, In = 0.3, Out = 0.25, Looped = true },
	Greet = { Length = 1.4, Count = 20, Priority = Rig.Act, In = 0.15, Out = 0.25 },
	Scare = { Length = 0.5, Count = 12, Priority = Rig.Hurt, In = 0.05, Out = 0.15 },
	Hide = { Length = 1, Count = 28, Priority = Rig.Act, In = 0.18, Out = 0.12, Looped = true },
	Peek = { Length = 2.2, Count = 30, Priority = Rig.Act, In = 0.12, Out = 0.12 },
	Rise = { Length = 0.9, Count = 18, Priority = Rig.Act, In = 0.12, Out = 0.25 },
}
-- o que cada um segura, na ordem do que o teste confere (o giro e o lugar têm de ser os do desenho)
VendorClips.Things = { Quiosque = { COCO, ABANO } } :: { [string]: { Thing } }

VendorClips.Kinds = {} :: { [string]: boolean }
for kind in PLAN do
	VendorClips.Kinds[kind] = true
end

function VendorClips.Name(id: string, kind: string): string
	return "Ven" .. id .. kind
end

function VendorClips.Register(clips: { [string]: any }, look: any)
	for _, person in look.People do
		local style = STYLES[person.Id]
		if not style then
			continue
		end
		local function new(): Body
			return Rig.New(person)
		end
		for kind, plan in PLAN do
			if style[kind] then
				clips[VendorClips.Name(person.Id, kind)] = Rig.Lazy(new, plan, style[kind], if kind == "Idle" then TIMES[person.Id] else nil)
			end
		end
	end
end

function VendorClips.Rate(_person: any, _kind: string, _speed: number): number
	return 1
end

return VendorClips
