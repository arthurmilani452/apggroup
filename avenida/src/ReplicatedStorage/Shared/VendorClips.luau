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

-- de uma mão para a outra por um arco (way = para onde o caminho se curva): por fora do corpo, sem parar no meio
local function arc(a: V, way: V, c: V, k: number): V
	return mix(mix(a, way, k), mix(way, c, k), k)
end

-- a coisa no ponto `at` (o meio dela, no mundo), com o giro m; pole = para onde o cotovelo aponta (x para fora)
local function give(b: Body, thing: Thing, at: V, m: V, pole: V)
	local k = if thing.Side == "Right" then 1 else -1
	local p = on(m, thing.Mid)
	hold(b, thing.Side, (at[1] - p[1]) * k, at[2] - p[2], at[3] - p[3], pole, m, thing.Grip)
end

-- a mão sem nada: { a palma (x para fora, y, z), para onde vão os dedos (x, y, z), para onde a palma olha (x, y, z) e o cotovelo (x, y, z) }
local FREE = { 0, 0, 0 }
local function lay(b: Body, side: string, v: V)
	local k = if side == "Right" then 1 else -1
	local y = Rig.unit({ -v[4] * k, -v[5], -v[6] })
	local d = v[7] * k * y[1] + v[8] * y[2] + v[9] * y[3]
	local x = Rig.unit({ -(v[7] * k - y[1] * d) * k, -(v[8] - y[2] * d) * k, -(v[9] - y[3] * d) * k })
	local z = Rig.cross(x, y)
	hold(b, side, v[1], v[2], v[3], { v[10], v[11], v[12] }, { x[1], y[1], z[1], x[2], y[2], z[2], x[3], y[3], z[3] }, FREE)
end

-- a mesma linha, dada a partir do meio da cabeça e indo com ela (a mão no boné, o telefone na orelha): devolve onde ela está agora, do jeito que o lay quer
local function onHead(b: Body, side: string, v: V): V
	local k = if side == "Right" then 1 else -1
	local r, o = Rig.chest(b)
	local m = mul(r, turn(b.pose.Neck))
	local p, n = on(m, { v[1] * k, v[2] + 0.8 * b.head, v[3] }), on(r, { 0, 3.4 * b.tall, 0 })
	local f, h, e = on(m, { v[4] * k, v[5], v[6] }), on(m, { v[7] * k, v[8], v[9] }), on(m, { v[10] * k, v[11], v[12] })
	return { (p[1] + n[1] + o[1]) * k, p[2] + n[2] + o[2], p[3] + n[3] + o[3], f[1] * k, f[2], f[3], h[1] * k, h[2], h[3], e[1] * k, e[2], e[3] }
end

-- o giro de uma coisa em pé: tomba `tilt` graus para trás (- = para a frente), `roll` para a esquerda dele, e gira `spin` em volta do eixo dela
local function lean(tilt: number, roll: number, spin: number): V
	return mul(turn({ tilt, 0, 0 }), mul(turn({ 0, 0, roll }), turn({ 0, spin, 0 })))
end

-- o tronco e a cabeça: { quanto sobe, para o lado, para trás, quadril y, z, cintura x, y, z, pescoço x, y, z } (os três primeiros em studs do boneco padrão)
local function body(b: Body, v: V)
	b.pose.Root, b.pose.Waist, b.pose.Neck = { 0, v[4], v[5], v[2], v[1], v[3] }, { v[6], v[7], v[8] }, { v[9], v[10], v[11] }
end

-- vira a pessoa inteira no lugar, do pé à cabeça (graus, + = para a esquerda dela): só o quadril muda, o resto vai com ele
local function swivel(b: Body, yaw: number)
	local r, m = b.pose.Root, turn({ 0, yaw, 0 })
	local a, p = Rig.angles(mul(m, turn(r))), on(m, { r[4], r[5], r[6] })
	b.pose.Root = { a[1], a[2], a[3], p[1], p[2], p[3] }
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
-- Rosinha, do Posto
---------------------------------------------------------------------

-- o volante de verdade, o do BalcaoPosto: o meio dele (altura do chão da loja; quanto fica atrás da beirada do balcão), o raio e o aro deitado. Ele não gira: as mãos
-- é que correm por ele
local WHEEL = { High = 7.35, Deep = 0.72, Radius = 1.18, Up = { 0.883, -0.469 }, Face = { 0.469, 0.883 } }
-- em cada ponto do aro (graus para cima, a partir do lado dela): quanto a mão vem de fora e para onde vai o cotovelo, para o punho não dobrar
local GRIP = { { -60, { 0, 0.67, -0.45, 0.59 } }, { -30, { 30, 0.6, -0.72, 0.35 } }, { 0, { 30, 0.94, -0.19, 0.28 } }, { 25, { 30, 0.9, 0.3, 0.1 } }, { 45, { 20, 0.89, 0.45, 0 } }, { 60, { 0, 0.89, 0.45, 0 } }, { 90, { -20, 0.89, 0.45, 0 } } }

-- a mão no aro: o lugar e a pega, do jeito que o lay quer
local function rim(b: Body, q: number, own: V?): V
	local g = own or glide(q, GRIP)
	local a, h = math.rad(q), math.rad(g[1])
	local c, s, ch, sh = math.cos(a), math.sin(a), math.cos(h), math.sin(h)
	local out = { c, WHEEL.Up[1] * s, WHEEL.Up[2] * s }
	local far = WHEEL.Radius + 0.05
	return {
		out[1] * far, WHEEL.High - b.spot.Up + out[2] * far + 0.05 * WHEEL.Face[1], WHEEL.Deep - b.spot.Back + out[3] * far + 0.05 * WHEEL.Face[2],
		-out[1] * sh, -WHEEL.Face[1] * ch - out[2] * sh, -WHEEL.Face[2] * ch - out[3] * sh, -out[1], -out[2], -out[3], g[2], g[3], g[4],
	}
end

local rosinha: { [string]: Fn } = {}
local ROSINHA = {
	Body = { -0.06, 0, 0, 0, 0, -6, 0, 0, 4, 0, 0 },
	-- o punho fechado para fora da janela; e a cordinha da buzina de ar, solta e puxada
	Fist = { 2.35, 5.75, -0.85, 0.1, 1, -0.15, -0.85, 0, -0.5, 0.6, -1, 0.1 },
	Cord = { 1.95, 6.45, -0.85, 0.35, 0.87, -0.35, -0.7, 0, -0.7, -0.1, -0.8, -0.3 }, Tug = { 1.95, 5.2, -1.0, 0.2, 0.97, -0.18, -0.7, 0, -0.7, 0, -0.8, -0.6 },
	-- deitada de lado no banco, com a trança para cima e as mãos na cabeça; e sentada no chão, com o olho por dentro do volante
	Low = { -1.24, 0, 0.3, 0, 0, -16, 0, 74, 6, 0, -8 }, Spy = { -1.24, 0.06, 0.2, 0, 0, -10, 0, 4, 8, 0, -4 },
	CapRight = { 1.32, 0.13, -0.22, -0.18, 0.75, -0.64, -0.98, -0.09, 0.17, -0.29, -0.72, 0.63 }, CapLeft = { 1.32, 0.13, -0.22, -0.17, 0.82, -0.55, -0.98, -0.09, 0.17, 0.78, 0.37, 0.51 },
	Hang = { 20, 0.8, 0.5, 0.7 }, -- a pega no volante de quem está mais baixo que ele
}

-- dirige o balcão: curva para a esquerda, curva fechada para a direita com o corpo inteiro, freia, buzina duas vezes com o queixo, xinga com o punho e segue viagem
function rosinha.Idle(b: Body, u: number)
	local t = 8 * u
	local bump = math.sin(TAU * 2 * t) * (1 - during(t, 0.7, 7.3, 0.2)) -- o motor chacoalhando na reta
	local turned = track(t, { { 0, 0 }, { 0.8, 0 }, { 1.4, 50 }, { 2.05, 54 }, { 2.9, -64 }, { 3.7, -68 }, { 4.2, 0 }, { 8, 0 } })
	local bank = track(t, { { 0, 0 }, { 0.85, 0 }, { 1.5, 0.8 }, { 2.1, 0.9 }, { 3.0, -1.25 }, { 3.75, -1.3 }, { 4.2, 0.1 }, { 4.4, 0 }, { 8, 0 } })
	local brake = track(t, { { 4.02, 0 }, { 4.2, 1 }, { 4.44, -0.45 }, { 4.68, 0 } }) -- vai com a cara no volante e volta para trás
	local horn = during(t, 4.78, 5.12, 0.13) + during(t, 5.2, 5.54, 0.13)
	local rage = during(t, 5.75, 7.15, 0.3)
	local shake = math.sin(TAU * 2.4 * (t - 5.95)) * during(t, 5.95, 7.0, 0.12)
	local small = 7 * math.sin(TAU * t / 1.6) * during(t, 7.2, 8.7, 0.3) + 7 * math.sin(TAU * t / 1.6) * during(t, -0.7, 0.8, 0.3)
	b.pose.Root = { 0, 5 * bank, 7 * bank, -0.17 * bank - 0.1 * rage, -0.06 + 0.03 * bump - 0.05 * math.abs(bank) - 0.3 * horn + 0.03 * brake, 0.04 + 0.05 * horn - 0.09 * brake }
	b.pose.Waist = { -6 - 20 * horn - 19 * brake + 3 * rage, 9 * bank + 10 * rage, 15 * bank + 9 * rage }
	b.pose.Neck = { 4 + 9 * horn + 5 * brake + 4 * shake - 1.5 * bump, 10 * bank + 8 * rage, -4 * bank + 4 * rage + 2 * math.sin(TAU * t / 4) }
	stand(b, { 0.44 * b.wide, -b.toe, 0, 10 })
	lay(b, "Right", rim(b, 25 + turned + small))
	local left = rim(b, 25 - turned - small)
	lay(b, "Left", mix(left, plus(ROSINHA.Fist, { [2] = 0.32 * shake, [3] = -0.15 * shake }), rage))
end

-- a caminhoneira puxa a cordinha da buzina de ar: fom, fom
function rosinha.Greet(b: Body, u: number)
	local t = 1.4 * u
	local up = during(t, 0, 1.4, 0.3)
	local pull = during(t, 0.3, 0.62, 0.13) + during(t, 0.68, 1.02, 0.13)
	local free = up - pull
	body(b, plus(ROSINHA.Body, { [1] = 0.03 * free - 0.07 * pull, [6] = 7 * free - 2 * pull, [7] = 7 * up, [8] = -7 * free + 9 * pull, [9] = 5 * free - 4 * pull, [11] = 7 * free - 12 * pull }))
	stand(b, { 0.44 * b.wide, -b.toe, 0, 10 })
	lay(b, "Left", mix(rim(b, 25), mix(ROSINHA.Cord, ROSINHA.Tug, pull), up))
	lay(b, "Right", rim(b, 25))
end

-- larga o volante e pula do banco
function rosinha.Scare(b: Body, u: number)
	local up = math.sin(math.pi * math.clamp((u - 0.06) / 0.6, 0, 1))
	local k, low = smooth(u / 0.2), smooth((u - 0.66) / 0.34)
	b.pose.Root = { 0, 0, 0, 0, -0.06 - 0.1 * during(u, 0, 0.14, 0.07) + 0.36 * up - 0.3 * low, 0.1 * low }
	b.pose.Waist, b.pose.Neck = { -6 + 18 * up - 8 * low, 0, 0 }, { 4 + 12 * up - 4 * low, 0, 0 }
	local lift = 0.3 * up * b.tall
	foot(b, "Right", (0.44 + 0.1 * up) * b.wide, lift, -b.toe, -36 * up, 10 + 12 * up)
	foot(b, "Left", -(0.44 + 0.1 * up) * b.wide, lift, -b.toe, -36 * up, 10 + 12 * up)
	local y = 0.4 * up * b.tall
	local w = math.sin(TAU * 3 * u)
	for _, side in { "Right", "Left" } do
		lay(b, side, mix(rim(b, 25), { 2.2, 5.95 + y + 0.12 * w, -0.7, 0.25, 1, -0.1, 0, 0.1, -1, 1, -0.5, 0.2 }, k))
	end
end

-- deitada de lado atrás do painel, com as mãos na cabeça: do outro lado só se vê a trança com o laço, em pé, tremendo que nem uma antena. k = o quanto ela já
-- voltou para o volante e held = as luvas, que vão na frente
local function duck(b: Body, k: number, held: number, look: number, tremble: number, t: number)
	local a, c = math.sin(TAU * 7 * t) * tremble, math.sin(TAU * 7 * t + 1.9) * tremble
	body(b, plus(mix(ROSINHA.Low, ROSINHA.Spy, k), { [1] = 0.012 * c, [2] = 0.02 * a - 0.06 * look, [7] = 5 * look, [8] = 1.5 * c, [10] = 30 * look, [11] = 2.5 * a - 3 * look }))
	stand(b, { 0.46 * b.wide, -b.toe, 0, 16 })
	for _, side in { "Right", "Left" } do
		lay(b, side, mix(onHead(b, side, ROSINHA["Cap" .. side]), rim(b, -15, ROSINHA.Hang), held))
	end
end
function rosinha.Hide(b: Body, u: number)
	duck(b, 0, 0, 0, 1, u)
end
-- volta para o volante, sem subir: o olho espia por dentro dele, para os dois lados, e ela se joga no banco de novo
function rosinha.Peek(b: Body, u: number)
	local t = 2.2 * u
	local k = track(t, { { 0.06, 0 }, { 0.5, 1.04 }, { 0.64, 1 }, { 1.7, 1 }, { 2.0, -0.04 }, { 2.2, 0 } })
	local look = track(t, { { 0.56, 0 }, { 0.78, 1 }, { 1.05, 1 }, { 1.32, -1 }, { 1.6, -1 }, { 1.78, 0 } })
	duck(b, k, track(t, { { 0, 0 }, { 0.46, 1 }, { 1.72, 1 }, { 2.04, 0 } }), look, 1 - 0.8 * math.clamp(k, 0, 1), t)
end

-- levanta, bate as mãos no volante e já está dirigindo de novo
function rosinha.Rise(b: Body, u: number)
	local k = track(u, { { 0, 0 }, { 0.5, 1.06 }, { 0.68, 1 } })
	local tap = during(u, 0.66, 0.98, 0.14)
	body(b, plus(mix(ROSINHA.Low, ROSINHA.Body, k), { [6] = 5 * tap, [9] = 5 * tap }))
	stand(b, { (0.46 - 0.02 * math.clamp(k, 0, 1)) * b.wide, -b.toe, 0, 16 - 6 * k })
	for _, side in { "Right", "Left" } do
		lay(b, side, plus(mix(onHead(b, side, ROSINHA["Cap" .. side]), rim(b, 25), smooth((u - 0.08) / 0.5)), { [2] = 0.3 * tap, [3] = 0.25 * tap }))
	end
end

---------------------------------------------------------------------
-- Wellington, dos Eletrônicos
---------------------------------------------------------------------

-- os celulares das mãos: o pé para o pulso, as costas na palma, a tela para onde a palma olha
local CELULAR_D: Thing = { Side = "Right", Grip = { 180, 90, 0 }, Mid = { 0, 0.36, -0.33 } }
local CELULAR_E: Thing = { Side = "Left", Grip = { 180, -90, 0 }, Mid = { 0, 0.36, -0.33 } }

-- o celular em `at` (o meio dele, x para fora), com a ponta para `top` e a tela para `face`, e o cotovelo para `pole`: do jeito que o lay quer
local function tel(at: V, top: V, face: V, pole: V): V
	local y = Rig.unit(top)
	local d = Rig.dot(y, face)
	local n = Rig.unit({ face[1] - y[1] * d, face[2] - y[2] * d, face[3] - y[3] * d })
	local up, away = CELULAR_D.Mid[2], CELULAR_D.Mid[3]
	return { at[1] - up * y[1] + away * n[1], at[2] - up * y[2] + away * n[2], at[3] - up * y[3] + away * n[3], y[1], y[2], y[3], n[1], n[2], n[3], pole[1], pole[2], pole[3] }
end

local wellington: { [string]: Fn } = {}
local WELL = {
	Body = { -0.05, 0, 0, 0, 0, -3, 0, -4, 3, 0, 9 },
	Ear = tel({ 1.56, -0.3, -0.36 }, { 0.12, 0.96, 0.25 }, { -0.9, 0, 0.35 }, { 0, -0.82, -0.57 }), -- na orelha: a partir do meio da cabeça
	Mouth = tel({ 0.95, 5.35, -1.45 }, { -0.1, 0.9, -0.42 }, { -0.6, 0.1, 0.8 }, { 0, -0.6, -0.8 }), -- na frente da boca, no viva-voz
	Wait = tel({ 2.05, 5.75, -1.2 }, { 0.34, 0.94, 0 }, { -0.15, 0, -1 }, { 0, -0.7, -0.7 }), -- "um minutinho": a carinha do cliente virada para a rua
	Puppet = tel({ 0.58, 4.75, -1.62 }, { -0.02, 0.88, -0.47 }, { -0.55, 0, -0.83 }, { -0.3, -0.8, 0 }), -- um virado para o outro, que nem fantoche
	Gun = tel({ 1.42, 5.35, -1.95 }, { 0.02, 0.66, -0.75 }, { -0.7, 0.2, 0.7 }, { 0.3, -0.9, 0 }), Kick = tel({ 1.75, 6.05, -1.05 }, { 0.2, 0.97, 0.05 }, { -0.9, 0, 0.35 }, { -0.1, -0.9, 0 }),
	Up = tel({ 2.15, 6.15, -1.35 }, { 0.42, 0.9, -0.1 }, { -0.2, 0, -1 }, { 0.35, -0.9, 0 }), Selfie = tel({ 1.72, 5.92, -1.25 }, { 0.1, 0.92, -0.34 }, { -0.55, -0.05, 0.8 }, { 0, -1, 0 }),
	-- escondido, dobrado de lado: a cabeça com o topete some, a mão direita filma por cima do balcão e a outra tapa o ouvido; e com o olho de fora, para espiar
	Low = { -1.02, 0, 1.0, 0, 0, -60, 0, 42, -24, 0, 36 }, Film = tel({ 0.3, 4.32, -1.2 }, { 0.15, 0.93, -0.3 }, { 0, 0.3, 1 }, { 0.1, 0.5, -0.8 }),
	Spy = { -1.06, 0, 0.9, 0, 0, -40, 0, 0, 20, 0, 4 }, Pan = tel({ 1.5, 4.15, -1.1 }, { 0.2, 0.9, -0.3 }, { 0, 0.3, 1 }, { -0.4, 0.2, -0.8 }),
	Plug = { 1.7, 0.32, -0.29, -0.22, 0.95, -0.25, -0.97, -0.17, 0.17, 0.75, 0.5, -0.4 }, Listen = { 1.7, 0.32, -0.29, -0.2, 0.96, -0.18, -0.97, -0.17, 0.17, 0.68, -0.3, -0.65 },
}

-- fala nos dois ao mesmo tempo, pede um minutinho, troca, troca, troca cada vez mais depressa e se perde: qual é qual? Põe um cliente para conversar com o outro,
-- fica todo contente, e o do ombro toca
function wellington.Idle(b: Body, u: number)
	local t = 8 * u
	-- r = o da direita na orelha (1) ou no "um minutinho" (0); l = o da esquerda na boca (1) ou esperando (0)
	local r = track(t, { { 1.1, 1 }, { 1.42, 0 }, { 2.1, 0 }, { 2.4, 1 }, { 2.8, 1 }, { 3.02, 0 }, { 3.2, 0 }, { 3.4, 1 }, { 3.52, 1 }, { 3.7, 0 }, { 7.35, 0 }, { 7.8, 1 } })
	local l = track(t, { { 2.1, 1 }, { 2.4, 0 }, { 2.8, 0 }, { 3.02, 1 }, { 3.2, 1 }, { 3.4, 0 }, { 3.52, 0 }, { 3.7, 1 }, { 3.82, 1 }, { 4.02, 0 }, { 7.35, 0 }, { 7.8, 1 } })
	local lost = during(t, 3.95, 5.2, 0.22)
	local show = during(t, 5.1, 7.62, 0.3) -- os fantoches
	local ring = during(t, 6.85, 7.4, 0.07)
	local talk = math.sin(TAU * 2 * t) * (1 - during(t, 1.0, 7.75, 0.25))
	local look = track(t, { { 1.1, 0 }, { 1.45, -1 }, { 2.1, -1 }, { 2.4, 1 }, { 2.8, 1 }, { 3.02, -1 }, { 3.2, -1 }, { 3.4, 1 }, { 3.52, 1 }, { 3.7, -1 }, { 3.82, -1 }, { 4.02, 0 }, { 4.2, 0 }, { 4.4, -1.5 }, { 4.65, -1.5 }, { 4.85, 1.5 }, { 5.1, 1.5 }, { 5.35, 0 }, { 8, 0 } })
	local wag = math.sin(TAU * 2.4 * (t - 1.45)) * during(t, 1.4, 2.15, 0.12)
	local a, c = math.max(0, math.sin(TAU * 2.4 * (t - 5.5))) * during(t, 5.45, 6.35, 0.06), math.max(0, math.sin(TAU * 2.4 * (t - 5.5) + math.pi)) * during(t, 5.6, 6.8, 0.06)
	local buzz = math.sin(TAU * 6 * (t - 6.85)) * ring
	body(b, plus(WELL.Body, {
		[1] = -0.03 * math.abs(talk) - 0.05 * show + 0.09 * ring, [2] = -0.05 * look, [4] = 5 * look, [6] = 3 * show + 5 * ring, [7] = 5 * look, [8] = 4 * look + 3 * show * math.sin(TAU * 0.6 * (t - 5.5)),
		[9] = 4 * talk - 14 * show + 8 * lost + 12 * ring, [10] = 15 * look + 12 * (a - c) + 14 * ring, [11] = 2 * look - 6 * show - 5 * lost + 4 * buzz - 6 * ring,
	}))
	stand(b, { 0.44 * b.wide, -b.toe, 0, 10 })
	local right = mix(WELL.Wait, onHead(b, "Right", WELL.Ear), r)
	local left = mix(WELL.Wait, WELL.Mouth, l)
	right = plus(right, { [2] = 0.12 * wag + 0.16 * lost, [1] = -0.12 * wag + 0.1 * lost, [4] = -0.3 * wag })
	left = plus(left, { [2] = 0.05 * talk + 0.16 * lost, [1] = 0.1 * lost })
	lay(b, "Right", mix(right, plus(WELL.Puppet, { [2] = 0.3 * a, [6] = 0.5 * a }), show))
	lay(b, "Left", mix(left, plus(WELL.Puppet, { [2] = 0.3 * c, [6] = 0.5 * c }), show))
end

-- as pistolinhas: pá, pá, pá
function wellington.Greet(b: Body, u: number)
	local t = 1.4 * u
	local up = during(t, 0, 1.4, 0.26)
	local r, l = during(t, 0.36, 0.62, 0.12) + during(t, 0.88, 1.14, 0.12), during(t, 0.62, 0.88, 0.12) + during(t, 0.88, 1.14, 0.12)
	local side = track(t, { { 0.1, 0 }, { 0.42, 1 }, { 0.6, 1 }, { 0.76, -1 }, { 0.9, -0.6 }, { 1.04, 0 } })
	body(b, plus(WELL.Body, { [1] = -0.05 * up - 0.06 * math.abs(side), [2] = 0.07 * side, [3] = 0.06 * up, [4] = -9 * side * up, [5] = -5 * side, [6] = 9 * up, [7] = -4 * side, [8] = -6 * side, [9] = -4 * up, [10] = 10 * side, [11] = 12 * side - 4 * up }))
	stand(b, { 0.44 * b.wide, -b.toe, 0, 10 })
	lay(b, "Right", mix(onHead(b, "Right", WELL.Ear), mix(WELL.Gun, WELL.Kick, r), up))
	lay(b, "Left", mix(WELL.Mouth, mix(WELL.Gun, WELL.Kick, l), up))
end

-- o susto: os dois celulares quase voam
function wellington.Scare(b: Body, u: number)
	local up = math.sin(math.pi * math.clamp((u - 0.06) / 0.6, 0, 1))
	local k, low = smooth(u / 0.22), smooth((u - 0.66) / 0.34)
	local slip = math.sin(TAU * 2.5 * u) * during(u, 0.1, 1, 0.15)
	b.pose.Root = { 0, 0, 0, 0, -0.05 - 0.1 * during(u, 0, 0.14, 0.07) + 0.4 * up - 0.3 * low, 0.1 * low }
	b.pose.Waist, b.pose.Neck = { -3 + 16 * up - 10 * low, 0, -4 }, { 3 + 12 * up - 4 * low, 0, 9 - 12 * up }
	local lift = 0.34 * up * b.tall
	foot(b, "Right", (0.44 + 0.1 * up) * b.wide, lift, -b.toe, -36 * up, 10 + 12 * up)
	foot(b, "Left", -(0.44 + 0.1 * up) * b.wide, lift, -b.toe, -36 * up, 10 + 12 * up)
	local y = 0.4 * up * b.tall
	lay(b, "Right", mix(onHead(b, "Right", WELL.Ear), plus(WELL.Up, { [2] = y, [4] = 0.45 * slip, [6] = 0.3 * slip }), k))
	lay(b, "Left", mix(WELL.Mouth, plus(WELL.Up, { [2] = y, [4] = -0.45 * slip, [6] = -0.3 * slip }), k))
end

-- escondido e filmando: do outro lado do balcão só se vê o celular, com a câmera virada para o ladrão. k = o quanto ele já subiu para espiar
local function record(b: Body, k: number, look: number, tremble: number, t: number)
	local a, c = math.sin(TAU * 7 * t) * tremble, math.sin(TAU * 7 * t + 1.9) * tremble
	body(b, plus(mix(WELL.Low, WELL.Spy, k), { [1] = 0.012 * c, [2] = 0.02 * a - 0.06 * look, [7] = 6 * look, [10] = 30 * look, [11] = 2.5 * a - 3 * look }))
	stand(b, { 0.46 * b.wide, -b.toe, 0, 16 })
	local film = mix(WELL.Film, WELL.Pan, k)
	lay(b, "Right", plus(film, { [1] = 0.04 * a, [2] = 0.03 * c, [4] = 0.05 * c, [7] = -0.5 * look }))
	lay(b, "Left", onHead(b, "Left", mix(WELL.Plug, WELL.Listen, k)))
end
function wellington.Hide(b: Body, u: number)
	record(b, 0, 0.35 * math.sin(TAU * u), 1, u)
end
-- põe o olho para fora ao lado do celular e vai com ele, de um lado para o outro
function wellington.Peek(b: Body, u: number)
	local t = 2.2 * u
	local k = track(t, { { 0.06, 0 }, { 0.48, 1.04 }, { 0.62, 1 }, { 1.7, 1 }, { 2.0, -0.04 }, { 2.2, 0 } })
	record(b, k, track(t, { { 0.5, 0 }, { 0.76, -1 }, { 1.05, -1 }, { 1.32, 1 }, { 1.62, 1 }, { 1.84, 0 } }), 1 - 0.8 * math.clamp(k, 0, 1), t)
end

-- levanta, faz pose para uma foto de si mesmo e já volta para o telefone
function wellington.Rise(b: Body, u: number)
	local k = track(u, { { 0, 0 }, { 0.46, 1.05 }, { 0.6, 1 } })
	local pose = during(u, 0.36, 0.98, 0.2)
	body(b, plus(mix(WELL.Low, WELL.Body, k), { [3] = 0.05 * pose, [6] = 5 * pose, [9] = -3 * pose, [10] = -20 * pose, [11] = 5 * pose }))
	stand(b, { (0.46 - 0.02 * math.clamp(k, 0, 1)) * b.wide, -b.toe, 0, 16 - 6 * k })
	lay(b, "Right", mix(mix(WELL.Film, onHead(b, "Right", WELL.Ear), smooth(u / 0.5)), WELL.Selfie, pose))
	lay(b, "Left", mix(onHead(b, "Left", mix(WELL.Plug, WELL.Listen, math.clamp(k, 0, 1))), WELL.Mouth, smooth((u - 0.12) / 0.55)))
end

---------------------------------------------------------------------
-- Monsieur Quilate, da Joalheria
---------------------------------------------------------------------

-- a bandeja, com a palma embaixo do meio dela; e a mesma, emborcada em cima da cabeça, pega pela beirada
local BANDEJA: Thing = { Side = "Left", Grip = { 0, 0, -90 }, Mid = { 0.25, 0.3, 0 } }
local TAMPA: Thing = { Side = "Left", Grip = { 180, 0, 0 }, Mid = { 1.35, 0.26, 0 } }

-- a mão que deixa a coisa em `at` (o meio dela, no mundo) com o giro m, do jeito que o lay quer: assim ela passa de um jeito de pegar para o outro sem pular
local function grasp(thing: Thing, at: V, m: V, pole: V): V
	local k = if thing.Side == "Right" then 1 else -1
	local p, h = on(m, thing.Mid), mul(m, Rig.back(turn(thing.Grip)))
	return { (at[1] - p[1]) * k, at[2] - p[2], at[3] - p[3], -k * h[2], -h[5], -h[8], -h[1], -k * h[4], -k * h[7], pole[1], pole[2], pole[3] }
end
-- a bandeja: { x, y, z do meio dela, tomba, rola, gira, e o cotovelo (x para fora, y, z) }
local function tray(v: V): V
	return grasp(BANDEJA, v, lean(v[4], v[5], v[6]), { v[7], v[8], v[9] })
end
-- a bandeja de chapéu, tombada para o lado da mão que a segura: { tomba para a frente, tomba para a esquerda, em que ponto da beirada está a mão (0 = o mais
-- baixo, + = para a frente), quanto escorrega para o lado baixo, quanto está levantada da cabeça, e o cotovelo (x para fora, y, z) }
local function lid(b: Body, v: V): V
	local r, o = Rig.chest(b)
	local m = mul(r, turn(b.pose.Neck))
	local top, up = on(r, { 0, 3.4 * b.tall, 0 }), on(m, { 0, 0.8 * b.head, 0 })
	local a, f, w = math.rad(v[1]), math.rad(v[2]), math.rad(v[3])
	local n = { -math.sin(f) * math.cos(a), math.cos(f) * math.cos(a), -math.sin(a) } -- o alto dela
	local low = { -math.cos(f), -math.sin(f), 0 }
	local ahead = Rig.cross(low, n)
	local own = on(Rig.back(m), n)
	local far = b.head * math.sqrt((0.77 * own[1]) ^ 2 + (0.85 * own[2]) ^ 2 + (0.73 * own[3]) ^ 2) + 0.05 + v[5] -- encosta no cabelo, de qualquer lado
	local x, at = {}, {}
	for i = 1, 3 do
		x[i] = -(low[i] * math.cos(w) + ahead[i] * math.sin(w))
		at[i] = top[i] + up[i] + o[i] + n[i] * far + low[i] * v[4]
	end
	local z = Rig.cross(x, n)
	return grasp(TAMPA, at, { x[1], n[1], z[1], x[2], n[2], z[2], x[3], n[3], z[3] }, { v[6], v[7], v[8] })
end

local quilate: { [string]: Fn } = {}
local QUILATE = {
	Body = { -0.04, 0, 0, 0, 0, 3, 0, 0, 7, 0, 0 },
	-- a bandeja: no descanso, junto do peito para o bafo e a flanela, no alto contra a luz, aberta na reverência e virada na boca
	Tray = tray({ -1.43, 4.0, -1.6, 0, 0, 85, 0.44, -0.74, 0.51 }), Near = tray({ -0.85, 3.35, -1.7, 0, 0, 90, -0.44, -0.74, 0.51 }), High = tray({ -1.8, 4.7, -1.6, 0, 0, 90, 0.85, -0.34, 0.3 }),
	Aside = tray({ -2.03, 4.9, -1.22, 0, 0, 120, 0.81, 0.16, 0.57 }), Drink = tray({ -0.42, 4.88, -1.58, 48, 0, 70, 0.8, -0.5, -0.2 }), Spit = tray({ -0.75, 4.35, -1.8, 0, 0, 80, 0.8, -0.5, -0.2 }),
	-- a flanela: na cintura, nas costas, pronta ao lado do diamante enquanto ele bafora, em cima dele e na frente, no peito, varrendo e aberta
	Hip = { 1.4, 3.15, -0.4, 0, -0.6, -0.8, -1, 0, 0, 0.8, 0.1, 0.6 }, Back = { 0.75, 3.1, 0.95, -0.7, -0.5, 0.5, 0, 0.3, -1, 0.9, 0, 0.45 },
	Ready = { 0.62, 4.3, -1.7, -0.42, -0.58, -0.7, -0.8, -0.1, 0.6, 0.97, 0.15, 0.1 },
	Top = { -0.2, 4.98, -1.58, -0.84, 0.22, -0.5, -0.25, -0.97, 0, 0.78, -0.31, 0.54 }, Front = { 0.02, 4.72, -1.9, -0.5, 0.46, -0.73, -0.77, -0.6, 0.15, 0.2, -0.95, 0.2 },
	Heart = { 0.25, 4.0, -1.35, -0.98, -0.17, 0.05, 0, 0.3, 1, 0.98, 0.2, 0 }, Sweep = { 1.2, 3.1, -1.9, 0, -0.45, -0.9, -1, 0, 0.1, 0.9, 0.3, 0 }, Open = { 1.7, 2.5, -1.4, 0.37, -0.92, -0.11, 0.2, 0.2, -1, 0.49, 0.66, -0.57 },
	-- a mão livre: na ponta do bigode, no monóculo e tapando a boca (a partir do meio da cabeça), e para o alto
	Curl = { 1.42, -0.12, -0.95, -0.5, 0.8, -0.3, -0.8, -0.4, 0.3, 0.5, -0.8, 0.2 }, Lens = { 1.3, -0.05, -1.2, -0.45, 0.85, -0.25, -0.85, -0.35, 0.3, 0.6, -0.8, 0.1 },
	-- por onde ela passa, por fora do corpo: da cintura para as costas, das costas para o bigode e da boca para as costas
	Round = { 2.66, 3.35, -1.22, 0.47, -0.66, -0.4, -0.78, 0.6, 0.83, 0.13, -0.85, -0.56 }, Twirl = { 2.91, 3.42, -1.33, 0.75, -0.9, -0.92, 0.17, 0.62, 0.34, 0.88, 0.73, 0.41 },
	Fling = { 2.37, 2.35, -0.39, 0.82, -0.46, -0.98, -0.7, 0.48, -0.81, 0.07, -0.21, 0.69 },
	Panic = { 1.75, 5.95, -0.6, 0.25, 0.95, -0.1, -0.2, 0, -1, 0.5, -0.8, 0.2 }, Hush = { 0.4, -0.66, -1.25, -0.78, 0.6, -0.15, -0.2, 0, 1, 0.44, -0.74, 0.51 },
	-- de cócoras, com a bandeja de telhado; e meio levantado, com ela no ar
	Low = { -1.2, 0, 0.2, 0, 0, -28, 0, 0, 22, 0, 6 }, Lid = { 12, 14, -15, 0, 0, 0.45, -0.89, 0 },
	Spy = { -0.62, 0, 0.12, 0, 0, 0, 0, 0, 8, 0, 8 }, Lift = { 10, 30, 0, 0, 0.45, 0.53, -0.42, 0.74 },
}

-- o bafo, o esfrega-esfrega, o brilho; e aí ele se acha no diamante, enrola o bigode e fica se olhando
function quilate.Idle(b: Body, u: number)
	local t = 8 * u
	local near = during(t, 0.45, 3.8, 0.4)
	local puff = track(t, { { 0.7, 0 }, { 1.12, -1 }, { 1.36, 1 }, { 1.6, 1 }, { 1.8, 0 } }) -- enche o peito e solta em cima da pedra
	local rub = during(t, 1.75, 3.65, 0.16)
	local high = during(t, 3.7, 7.2, 0.45)
	local flash = track(t, { { 4.2, 0 }, { 4.3, 1 }, { 4.45, 0.85 }, { 4.8, 0 } })
	local curl = during(t, 4.75, 6.75, 0.4)
	local proud = during(t, 6.5, 7.6, 0.35)
	local spin = TAU * (2.1 + 0.28 * (t - 1.75)) * (t - 1.75) -- cada vez mais depressa
	local ring, lap = math.sin(spin) * rub, math.cos(spin) * rub
	local side = math.sin(TAU * (t - 4.9) / 1.2) * during(t, 4.9, 6.6, 0.3) -- o perfil de um lado e do outro
	body(b, plus(QUILATE.Body, {
		[1] = 0.012 * math.sin(TAU * t / 2) - 0.05 * near - 0.07 * math.min(0, puff) + 0.05 * high - 0.03 * math.abs(ring), [2] = 0.03 * ring, [3] = 0.05 * near, [4] = 3 * ring, [5] = -3 * ring,
		[6] = -8 * near - 5 * puff + 3 * high + 4 * flash + 4 * proud, [7] = 10 * near + 3 * ring + 8 * high - 4 * flash, [8] = -4 * ring,
		[9] = -13 * near - 10 * puff + 8 * flash + 7 * proud - 2 * high, [10] = 6 * near + 11 * high - 12 * flash - 8 * side - 8 * proud, [11] = 5 * ring + 5 * high + 6 * side - 6 * proud,
	}))
	stand(b, { 0.4 * b.wide, -b.toe, 0, 14 })
	lay(b, "Left", plus(mix(mix(QUILATE.Tray, QUILATE.Near, near), QUILATE.High, high), { [2] = 0.05 * ring + 0.1 * flash, [3] = -0.17 * math.min(0, puff), [7] = 0.07 * ring + 0.1 * side, [9] = 0.06 * lap }))
	-- espera ao lado da pedra e aí esfrega (volta por onde foi: o giro do ombro também desfaz)
	local cloth = glide(t, { { 1.55, QUILATE.Ready }, { 1.8, QUILATE.Top }, { 2.3, QUILATE.Top }, { 2.52, QUILATE.Front }, { 3.06, QUILATE.Front }, { 3.28, QUILATE.Top } })
	local across = Rig.cross({ cloth[4], cloth[5], cloth[6] }, { cloth[7], cloth[8], cloth[9] })
	cloth = plus(cloth, { [1] = 0.2 * (ring * cloth[4] + lap * across[1]), [2] = 0.2 * (ring * cloth[5] + lap * across[2]), [3] = 0.2 * (ring * cloth[6] + lap * across[3]) })
	local hand = mix(QUILATE.Hip, cloth, during(t, 0.98, 3.78, 0.28))
	hand = arc(hand, QUILATE.Round, QUILATE.Back, during(t, 3.68, 7.78, 0.36))
	local own = onHead(b, "Right", plus(QUILATE.Curl, { [1] = 0.07 * math.sin(TAU * 1.6 * t), [2] = 0.07 * math.cos(TAU * 1.6 * t), [4] = 0.25 * math.sin(TAU * 1.6 * t) }))
	lay(b, "Right", arc(hand, QUILATE.Twirl, own, curl))
end

-- a reverência de mosqueteiro, com a flanela no lugar do chapéu
function quilate.Greet(b: Body, u: number)
	local t = 1.4 * u
	local tall, bow = during(t, 0, 0.5, 0.24), during(t, 0.34, 1.36, 0.3)
	local nod = math.sin(TAU * 1.6 * (t - 0.7)) * during(t, 0.66, 1.08, 0.12)
	body(b, plus(QUILATE.Body, { [1] = 0.05 * tall - 0.16 * bow - 0.03 * nod, [3] = 0.14 * bow, [5] = -4 * bow, [6] = 5 * tall - 33 * bow - 2 * nod, [7] = -6 * bow, [9] = 6 * tall + 14 * bow + 5 * nod, [10] = 4 * bow, [11] = -5 * bow }))
	stand(b, { 0.4 * b.wide, -b.toe, 0, 14 })
	lay(b, "Left", mix(QUILATE.Tray, QUILATE.Aside, bow))
	lay(b, "Right", glide(t, { { 0, QUILATE.Hip }, { 0.3, QUILATE.Heart }, { 0.5, QUILATE.Sweep }, { 0.72, QUILATE.Open }, { 1.02, plus(QUILATE.Open, { [2] = 0.12 }) }, { 1.4, QUILATE.Hip } }))
end

-- vira a bandeja na boca, engole a prova do crime e já sai com ela de telhado
function quilate.Scare(b: Body, u: number)
	local drink = during(u, 0, 0.56, 0.18)
	local up = math.sin(math.pi * math.clamp((u - 0.4) / 0.5, 0, 1))
	local over, low = smooth((u - 0.4) / 0.3), smooth((u - 0.76) / 0.24) -- (a bandeja vai em pé para o lado da cabeça e só dali tomba para cima dela: não corta o rosto)
	body(b, plus(QUILATE.Body, { [1] = -0.12 * drink + 0.34 * up - 0.3 * low, [3] = 0.1 * drink, [6] = 7 * drink + 5 * up - 12 * low, [9] = 16 * drink - 6 * up, [11] = 5 * over }))
	local lift = 0.3 * up * b.tall
	foot(b, "Right", (0.4 + 0.1 * up) * b.wide, lift, -b.toe, -34 * up, 14 + 12 * low)
	foot(b, "Left", -(0.4 + 0.1 * up) * b.wide, lift, -b.toe, -34 * up, 14 + 12 * low)
	lay(b, "Left", mix(mix(QUILATE.Tray, QUILATE.Drink, smooth(u / 0.3)), lid(b, QUILATE.Lift), over))
	lay(b, "Right", mix(QUILATE.Hip, plus(QUILATE.Panic, { [2] = 0.34 * up * b.tall }), smooth(u / 0.4)))
end

-- a ostra: k = o quanto ele já abriu (0 = de cócoras, com a bandeja na cabeça; 1 = meio levantado, com ela no ar); look = para onde olha (1 = a esquerda dele)
local function shut(b: Body, k: number, look: number, tremble: number, t: number)
	local a, c = math.sin(TAU * 7 * t) * tremble, math.sin(TAU * 7 * t + 1.9) * tremble
	body(b, plus(mix(QUILATE.Low, QUILATE.Spy, k), { [1] = 0.014 * c, [2] = 0.02 * a, [7] = 24 * look, [8] = 1.2 * a, [10] = 14 * look, [11] = 2.5 * a - 3 * look }))
	stand(b, { 0.4 * b.wide, -b.toe, 0, 34 - 12 * k })
	lay(b, "Left", lid(b, plus(mix(QUILATE.Lid, QUILATE.Lift, k), { [1] = 2 * a, [2] = 2.5 * c })))
	lay(b, "Right", onHead(b, "Right", mix(plus(QUILATE.Hush, { [1] = 0.02 * a, [2] = 0.02 * c }), QUILATE.Lens, k)))
end
function quilate.Hide(b: Body, u: number)
	shut(b, 0, 0.3 * math.sin(TAU * u), 1, u)
end
function quilate.Peek(b: Body, u: number)
	local t = 2.2 * u
	local k = track(t, { { 0.05, 0 }, { 0.48, 1.04 }, { 0.62, 1 }, { 1.62, 1 }, { 2.04, -0.02 }, { 2.2, 0 } })
	shut(b, k, track(t, { { 0.46, 0 }, { 0.74, 1 }, { 1.05, 1 }, { 1.34, -1 }, { 1.62, -1 }, { 1.84, 0 } }), 1 - 0.8 * math.clamp(k, 0, 1), t * 15 / 15.4) -- (o tremor sai do Hide e volta para ele no mesmo ponto)
end

-- levanta, cospe o diamante na bandeja e faz de conta que não foi nada
function quilate.Rise(b: Body, u: number)
	local k = track(u, { { 0, 0 }, { 0.4, 1.05 }, { 0.54, 1 } })
	local wind, spit = during(u, 0.3, 0.56, 0.12), during(u, 0.52, 0.84, 0.1)
	body(b, plus(mix(QUILATE.Low, QUILATE.Body, k), { [6] = 4 * wind - 7 * spit, [9] = 12 * wind - 16 * spit, [10] = 8 * spit, [3] = 0.06 * spit }))
	stand(b, { 0.4 * b.wide, -b.toe, 0, 34 - 20 * k })
	local swing = during(u, 0.31, 0.55, 0.12) -- (a bandeja desce pela frente da gola)
	lay(b, "Left", plus(glide(u, { { 0.3, lid(b, mix(QUILATE.Lid, QUILATE.Lift, smooth(u / 0.28))) }, { 0.54, QUILATE.Spit }, { 0.7, QUILATE.Spit }, { 1, QUILATE.Tray } }), { [1] = 0.3 * swing, [3] = -0.55 * swing }))
	local gone = arc(onHead(b, "Right", QUILATE.Hush), QUILATE.Fling, QUILATE.Back, smooth(u / 0.46))
	lay(b, "Right", arc(gone, QUILATE.Round, QUILATE.Hip, smooth((u - 0.6) / 0.4)))
end

---------------------------------------------------------------------
-- para fora
---------------------------------------------------------------------

local STYLES: { [string]: { [string]: Fn } } = { Quiosque = nalva, Posto = rosinha, Eletronicos = wellington, Joalheria = quilate }
-- os quadros do Idle de cada um (até uns 90): mais juntos onde a mania treme
local TIMES: { [string]: V } = {
	Quiosque = clock(8, 0.125, { { 1.0375, 2.1625, 0.0625 }, { 4.2875, 4.9125, 0.0625 }, { 5.45, 5.95, 0.0625 }, { 6.35, 7.6, 0.0834 } }),
	Posto = clock(8, 0.125, { { 0, 0.75, 0.0834 }, { 4.0, 5.55, 0.0705 }, { 5.7, 7.2, 0.075 }, { 7.25, 8, 0.0834 } }),
	Eletronicos = clock(8, 0.12, { { 0, 1.1, 0.11 }, { 1.4, 2.1, 0.1 }, { 2.1, 4.1, 0.077 }, { 5.4, 6.8, 0.085 }, { 6.8, 7.4, 0.05 } }),
	Joalheria = clock(8, 0.13, { { 0.98, 1.3, 0.08 }, { 1.5, 1.8, 0.075 }, { 1.8, 3.5, 0.055 }, { 3.5, 3.8, 0.05 } }),
}

-- para onde a pessoa fica virada, quando não é direto para a rua (graus, + = para a esquerda dela): o Monsieur Quilate, ao lado do balcão, recebe quem vem pelo
-- tapete do meio da loja; de frente para a rua, o diamante ficaria entre a cara dele e o freguês
local FACES: { [string]: number } = { Joalheria = 24 }

local PLAN: { [string]: Rig.Plan } = {
	Idle = { Length = 8, Count = 88, Priority = Rig.Idle, In = 0.3, Out = 0.25, Looped = true },
	Greet = { Length = 1.4, Count = 20, Priority = Rig.Act, In = 0.15, Out = 0.25 },
	Scare = { Length = 0.5, Count = 12, Priority = Rig.Hurt, In = 0.05, Out = 0.15 },
	Hide = { Length = 1, Count = 28, Priority = Rig.Act, In = 0.18, Out = 0.12, Looped = true },
	Peek = { Length = 2.2, Count = 30, Priority = Rig.Act, In = 0.12, Out = 0.12 },
	Rise = { Length = 0.9, Count = 24, Priority = Rig.Act, In = 0.12, Out = 0.25 },
}
-- o que cada um segura, na ordem do que o teste confere (o giro e o lugar têm de ser os do desenho)
VendorClips.Things = { Quiosque = { COCO, ABANO }, Posto = {}, Eletronicos = { CELULAR_D, CELULAR_E }, Joalheria = { BANDEJA, TAMPA } } :: { [string]: { Thing } }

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
			local b = Rig.New(person)
			b.spot, b.head = person.Spot, person.Head
			return b
		end
		for kind, plan in PLAN do
			local act, yaw = style[kind], FACES[person.Id]
			if act then
				local function turned(b: Body, u: number)
					act(b, u)
					swivel(b, yaw)
				end
				clips[VendorClips.Name(person.Id, kind)] = Rig.Lazy(new, plan, if yaw then turned else act, if kind == "Idle" then TIMES[person.Id] else nil)
			end
		end
	end
end

function VendorClips.Rate(_person: any, _kind: string, _speed: number): number
	return 1
end

return VendorClips
