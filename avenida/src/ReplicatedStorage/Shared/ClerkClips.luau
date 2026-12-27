--!strict
--[[
	ClerkClips (ModuleScript em ReplicatedStorage > Shared): o jeito de cada atendente das lojas pequenas se mexer atrás do balcão (Config.ClerkLook.People, pelo Id).
	Lógica pura (só números, testada no Lune), no formato do PoliceClips e com as contas do ClipRig: escreve os clipes no BodyClips, e quem toca é o Clerks, pelo
	BodyAnim. Um ID em Config.Animations com o mesmo nome ganha.
	  ClerkClips.Register(clips, look)   cria em BodyClips.Clips os clipes de todo mundo: Atd<Id><tipo>. As contas ficam para depois (ClipRig.Lazy): quem as faz é a
	                                     fila da tela (ClipCook)
	  ClerkClips.Name(id, kind)          o nome do clipe
	  ClerkClips.Rate(person, kind, v)   sempre 1: aqui ninguém anda
	  ClerkClips.Kinds                   os tipos: { Idle = true, ... }
	Os tipos: Idle (a mania inteira de cada um, em laço), Greet (o cumprimento de quem chega), Scare (o susto do assalto), Hide (encolhido atrás do balcão, em laço), Peek
	(espia por cima e volta) e Rise (levanta e se ajeita). O pé não sai do lugar: o Scare acaba na pose do Hide, o Peek sai dela e volta, o Rise sai dela e chega na
	primeira pose do Idle, de onde o Greet sai e para onde volta.
	As horas dos momentos do Idle (o pão no ar, a bola de chiclete, o cuco...) são as mesmas das Props e dos Beats da ficha: mudou aqui, muda lá (o clerkclips_spec
	confere). Uma pose é { [junta] = { rx, ry, rz, x, y, z } } em graus e studs; os pontos são do corpo já no tamanho dele: x para fora do lado da mão, y para cima, -z
	para a frente. O balcão (3,1 de altura) fica a 1,6 na frente do pé.
]]

local Rig = require(script.Parent.ClipRig)

local ClerkClips = {}

type V = { number }
type Body = Rig.Body
type Fn = Rig.Fn
type Pose = Rig.Pose
type Style = { [string]: any }

local TAU = 2 * math.pi
local smooth, during, track = Rig.smooth, Rig.during, Rig.track
local foot, stand, arm, hand, touch, head = Rig.foot, Rig.stand, Rig.arm, Rig.hand, Rig.touch, Rig.head
local float, get = Rig.float, Rig.get

---------------------------------------------------------------------
-- contas (as mesmas do PoliceClips)
---------------------------------------------------------------------

local function wave(turns: number): number
	return math.sin(TAU * turns)
end

-- 0 fora de a..b, um morro no meio
local function hill(u: number, a: number, b: number): number
	return math.sin(math.pi * math.clamp((u - a) / (b - a), 0, 1))
end

-- de a para b, no trecho
local function pass(u: number, a: number, b: number): number
	return smooth((u - a) / (b - a))
end

-- o mesmo giro escrito do jeito mais perto de outro: no caminho entre os dois, nenhum braço dá a volta
local function near(to: V, v: V): V
	local function close(a: number, b: number): number
		return a + 360 * math.round((b - a) / 360)
	end
	local a = { close(v[1], to[1]), close(v[2], to[2]), close(v[3], to[3]), v[4], v[5], v[6] }
	local c = { close(v[1] + 180, to[1]), close(180 - v[2], to[2]), close(v[3] + 180, to[3]), v[4], v[5], v[6] }
	local function far(q: V): number
		return math.abs(q[1] - to[1]) + math.abs(q[2] - to[2]) + math.abs(q[3] - to[3])
	end
	return if far(c) < far(a) - 1e-6 then c else a
end

local function mix(from: Pose, to: Pose, k: number): Pose
	local out: Pose = {}
	for joint, v in from do
		local q = if to[joint] then near(v, to[joint]) else v
		local o = {}
		for i = 1, math.max(#v, #q) do
			o[i] = (v[i] or 0) + ((q[i] or 0) - (v[i] or 0)) * k
		end
		out[joint] = o
	end
	return out
end

-- um gesto por cima da pose que já está: k = 0 (nada) a 1 (inteiro)
local function over(b: Body, k: number, fn: (b: Body) -> ())
	if k < 0.002 then
		return
	end
	local was = b.pose
	b.pose = table.clone(was)
	fn(b)
	if k < 0.998 then
		b.pose = mix(was, b.pose, k)
	end
end

-- a pose de outra função, sem mexer nesta
local function posed(b: Body, fn: (b: Body) -> ()): Pose
	local was = b.pose
	b.pose = {}
	fn(b)
	local out = b.pose
	b.pose = was
	return out
end

-- a mão num caminho de pontos do corpo: { { quando, x, y, z }, ... }, macia em cada um; at = touch (vai com o tronco), head (vai com a cabeça) ou hand (do mundo)
local function along(b: Body, side: string, t: number, points: { V }, at: any, pole: V?, wrist: V?)
	local last = points[1]
	for _, p in points do
		if t <= p[1] then
			local k = smooth((t - last[1]) / math.max(1e-6, p[1] - last[1]))
			at(b, side, last[2] + (p[2] - last[2]) * k, last[3] + (p[3] - last[3]) * k, last[4] + (p[4] - last[4]) * k, pole, wrist)
			return
		end
		last = p
	end
	at(b, side, last[2], last[3], last[4], pole, wrist)
end

---------------------------------------------------------------------
-- o corpo
---------------------------------------------------------------------

-- em pé atrás do balcão: s = 1 com o peso na direita, -1 na esquerda; x = o pé longe do meio; out = para fora
local function rest(b: Body, s: number, x: number, out: number)
	b.pose.Root = { 0, 0, 2.6 * s, 0.06 * s, -0.045 - 0.012 * math.abs(s), 0 }
	b.pose.Waist, b.pose.Neck = { -2, 0, -3.2 * s }, { 2, 0, s }
	stand(b, { x, -b.toe, 0, out })
end

-- os pés de novo no lugar deles, depois que o quadril mexeu; heel = quanto o calcanhar levanta (graus). Muito dobrada, a perna de verdade desce um tiquinho a mais
-- que a das contas: o pé sobe esse tanto
local function planted(b: Body, x: number, out: number, heel: number?)
	local h = heel or 0
	foot(b, "Right", x, 0.0018 * h, -b.toe, -h, out)
	foot(b, "Left", -x, 0.0018 * h, -b.toe, -h, out)
end

-- o susto: sai de `from`, pula com Up(b, k) e cai na pose `low`
local function scare(from: (b: Body) -> (), low: (b: Body, u: number) -> (), jump: any): Fn
	return function(b: Body, u: number)
		local start, last = posed(b, from), posed(b, function(o: Body)
			low(o, 0)
		end)
		local up, down = smooth(u / 0.24), pass(u, 0.46, 1)
		b.pose = start
		over(b, up, function(o: Body)
			o.pose = posed(o, function(q: Body)
				q.pose.Root, q.pose.Waist, q.pose.Neck = { 4, 0, 0, 0, -0.04, 0.05 }, { 9, 0, 0 }, { 8, 0, 0 }
				jump.Pose(q, u)
			end)
		end)
		local air = hill(u, 0.06, 0.62)
		b.pose.Root[5] = (b.pose.Root[5] or 0) + jump.High * air
		if down > 0 then
			b.pose = mix(b.pose, last, down)
		end
		planted(b, jump.X, jump.Out, 0)
		if air > 0 then -- no ar, os pés vão com o corpo
			for side, k in { Right = 1, Left = -1 } do
				foot(b, side, (jump.X + 0.12 * air) * k, jump.High * air * b.tall, -b.toe, -24 * air - 26 * down, jump.Out)
			end
		else
			planted(b, jump.X, jump.Out, 26 * down)
		end
	end
end

local STYLES: { [string]: Style } = {}
ClerkClips.Styles = STYLES

---------------------------------------------------------------------
-- cada um do seu jeito
---------------------------------------------------------------------

-- SEU MANUEL (Padaria): bate a farinha das mãos, joga o pãozinho para cima e pega com a boina. Ombro a 4,0 e pescoço a 4,35; a barriga vai até 1,6 na frente
do
	local X, OUT = 0.6, 14
	local APART, CLOSE = { 0.8, 4.05, -1.2 }, { 0.17, 4.2, -1.42 }
	local WING = { 1, -0.35, 0.25 }

	local function wiped(b: Body) -- as mãos no avental: é daí que vieram as duas marcas
		touch(b, "Right", 0.62, 3.62, -1.5, WING)
		touch(b, "Left", 0.62, 3.62, -1.5, WING)
	end
	local function home(b: Body)
		rest(b, 0, X, OUT)
		b.pose.Waist, b.pose.Neck = { 3, 0, 0 }, { 0, 0, 0 }
		wiped(b)
	end
	-- encolhido: a barriga não deixa dobrar, então ele senta e puxa a boina para baixo; up = quanto levanta para espiar
	local function crouch(b: Body, up: number, look: number, shake: number, slow: number)
		b.pose.Root = { -20 + 12 * up + slow, 0, 1.4 * shake, 0.02 * shake, -1.3 + 0.52 * up, 1.12 - 0.62 * up }
		b.pose.Waist = { -28 + 12 * up, 0, -1.2 * shake }
		b.pose.Neck = { -20 + 32 * up + 2 * slow, 3 * shake + 34 * look, 0 }
		planted(b, X, OUT + 10, 30 - 6 * up)
		for _, side in { "Right", "Left" } do
			head(b, side, 1.0, 5.85 + (if side == "Right" then 0.03 else -0.03) * shake, -0.45, { 1, 0.1, -0.2 })
		end
	end
	local function low(b: Body, u: number)
		crouch(b, 0, 0, wave(5 * u), wave(u))
	end
	local CLAPS = { 0.42, 0.72, 1.02 } -- quando as mãos se encontram (s)

	STYLES.Padaria = {
		Idle = function(b: Body, u: number)
			local t = u * 7.2
			local clap, shut = during(t, 0.12, 1.42, 0.2), 0
			for _, at in CLAPS do
				shut = math.max(shut, 1 - smooth(math.abs(t - at) / 0.15))
			end
			local reach = during(t, 1.42, 2.02, 0.26) + during(t, 5.95, 6.6, 0.28) -- procura embaixo do balcão
			local show = during(t, 2.0, 2.95, 0.24)
			local dip = track(t, { { 2.85, 0 }, { 3.08, 1 }, { 3.22, -0.75 }, { 3.5, 0 } }) -- junta força e joga
			local watch = during(t, 3.14, 3.86, 0.12)
			local land = track(t, { { 3.78, 0 }, { 3.86, 1 }, { 4.02, -0.35 }, { 4.2, 0.12 }, { 4.36, 0 } }) -- o pão bate na boina
			local ta = during(t, 4.06, 5.24, 0.2)
			local pick = during(t, 5.14, 5.72, 0.2)
			local s = track(t, { { 1.3, 0 }, { 1.7, 1 }, { 2.4, 0.6 }, { 3, 0 }, { 4.1, 0 }, { 4.5, -1 }, { 4.8, 1 }, { 5.1, 0 }, { 6, 0 }, { 6.3, 1 }, { 6.8, 0 } })
			b.pose.Root = { 0, 0, 2 * s, 0.05 * s, -0.05 - 0.13 * reach - 0.12 * math.max(0, dip) + 0.03 * math.max(0, -dip) - 0.13 * land - 0.02 * shut, 0 }
			b.pose.Waist = { 3 - 4 * clap + 3 * shut - 16 * reach + 5 * show - 8 * math.max(0, dip) + 9 * math.max(0, -dip) + 9 * ta, -14 * reach + 6 * show, -3 * s }
			b.pose.Neck = {
				-6 * clap + 12 * shut - 12 * reach + 2 * show + 26 * watch + 8 * math.max(0, -dip) - 8 * land + 4 * ta - 6 * pick,
				10 * track(t, { { 0.2, 0 }, { 0.6, 0.7 }, { 1.1, -0.7 }, { 1.5, 0 } }) + 12 * reach + 22 * track(t, { { 2.1, 0 }, { 2.35, -1 }, { 2.6, -1 }, { 2.85, 0 } }) * show, 5 * show - 2.4 * s * ta,
			}
			planted(b, X, OUT)
			wiped(b)
			over(b, clap, function(o: Body)
				local q = {}
				for i = 1, 3 do
					q[i] = APART[i] + (CLOSE[i] - APART[i]) * shut
				end
				touch(o, "Right", q[1], q[2], q[3], WING)
				touch(o, "Left", q[1], q[2], q[3], WING)
			end)
			-- a direita: some embaixo do balcão, volta com o pão, joga e fica no ar, de palma para cima
			over(b, during(t, 1.4, 6.62, 0.22), function(o: Body)
				along(o, "Right", t, {
					{ 1.42, 1.0, 3.5, -1.3 }, { 1.72, 1.36, 2.3, -0.9 }, { 1.84, 1.36, 2.3, -0.9 }, { 2.2, 1.18, 4.5, -1.3 }, { 2.8, 1.18, 4.6, -1.3 }, { 3.08, 1.5, 3.55, -1.05 }, { 3.22, 1.5, 4.7, -1.15 },
					{ 3.5, 1.7, 4.4, -1.0 }, { 3.8, 1.75, 4.2, -0.95 },
				}, touch, { 1, -0.6, 0.3 })
			end)
			-- a esquerda ajuda a equilibrar
			over(b, during(t, 2.95, 4.2, 0.2), function(o: Body)
				touch(o, "Left", 1.75, 4.2 + 0.3 * math.max(0, -dip), -0.95, { 1, -0.6, 0.3 })
			end)
			-- "tcharam": os braços abertos e a barriga para a frente
			over(b, ta, function(o: Body)
				local w = 0.12 * wave(1.6 * (t - 4.2))
				hand(o, "Right", 2.35, 5.0 + w, -0.7, { 0.6, -1, 0.3 }, { 24, 0, 0 })
				hand(o, "Left", 2.35, 5.0 - w, -0.7, { 0.6, -1, 0.3 }, { 24, 0, 0 })
			end)
			-- tira o pão da boina e guarda
			over(b, pick, function(o: Body)
				head(o, "Right", 0.75, 7.0, -0.2, { 1, 0, -0.1 })
			end)
			over(b, during(t, 5.62, 6.6, 0.24), function(o: Body)
				along(o, "Right", t, { { 5.7, 1.3, 4.9, -1.2 }, { 6.1, 1.36, 2.3, -0.9 }, { 6.3, 1.36, 2.3, -0.9 }, { 6.6, 1.0, 3.6, -1.35 } }, touch, { 1, -0.6, 0.3 })
			end)
		end,
		-- uma palma, e os braços abertos: "entre, que saiu agora"
		Greet = function(b: Body, u: number)
			local t = u * 1.4
			home(b)
			local shut = 1 - smooth(math.abs(t - 0.3) / 0.13)
			local open = during(t, 0.36, 1.36, 0.24)
			b.pose.Root[5] -= 0.03 * shut - 0.02 * open
			b.pose.Waist = { 3 + 7 * open, 0, 3 * wave(1.6 * (t - 0.4)) * open }
			b.pose.Neck = { 8 * shut + track(t, { { 0.5, 0 }, { 0.66, -16 }, { 0.84, 6 }, { 1.1, 4 }, { 1.35, 0 } }), 0, 6 * open }
			planted(b, X, OUT)
			over(b, during(t, 0.02, 0.6, 0.14), function(o: Body)
				local k = shut
				touch(o, "Right", APART[1] + (CLOSE[1] - APART[1]) * k, APART[2] + (CLOSE[2] - APART[2]) * k, APART[3] + (CLOSE[3] - APART[3]) * k, WING)
				touch(o, "Left", APART[1] + (CLOSE[1] - APART[1]) * k, APART[2] + (CLOSE[2] - APART[2]) * k, APART[3] + (CLOSE[3] - APART[3]) * k, WING)
			end)
			over(b, open, function(o: Body)
				hand(o, "Right", 2.3, 4.7, -0.85, { 0.6, -1, 0.3 }, { 24, 0, 0 })
				hand(o, "Left", 2.3, 4.7, -0.85, { 0.6, -1, 0.3 }, { 24, 0, 0 })
			end)
		end,
		Scare = scare(home, low, {
			High = 0.42, X = X, Out = OUT,
			Pose = function(b: Body, u: number)
				hand(b, "Right", 1.55, 6.1, -0.5 + 0.1 * wave(3 * u), { 1, 0, 0.3 }, { 14, 0, 0 })
				hand(b, "Left", 1.55, 6.1, -0.5 - 0.1 * wave(3 * u), { 1, 0, 0.3 }, { 14, 0, 0 })
			end,
		}),
		Hide = low,
		Peek = function(b: Body, u: number)
			local t = u * 2.2
			crouch(b, track(t, { { 0.05, 0 }, { 0.5, 1 }, { 1.62, 1 }, { 1.86, 0 } }), track(t, { { 0.5, 0 }, { 0.72, 1 }, { 1.0, 1 }, { 1.26, -1 }, { 1.56, -1 }, { 1.7, 0 } }), 0, 0)
		end,
		Rise = function(b: Body, u: number)
			local t = u * 0.9
			local up, fix = pass(t, 0.02, 0.42), during(t, 0.3, 0.74, 0.12)
			b.pose = mix(posed(b, function(o: Body)
				low(o, 0)
			end), posed(b, home), up)
			b.pose.Root[5] += 0.05 * hill(t, 0.36, 0.56)
			b.pose.Waist[1] += 8 * fix
			b.pose.Neck[1] += 4 * fix
			b.pose.Neck[3] = 7 * wave(3 * (t - 0.34)) * fix
			planted(b, X, OUT + 10 * (1 - up), 30 * (1 - up))
			-- a boina no lugar, com as duas mãos
			over(b, fix, function(o: Body)
				head(o, "Right", 1.0, 6.1, -0.45, { 1, 0.1, 0 })
				head(o, "Left", 1.0, 6.1, -0.45, { 1, 0.1, 0 })
			end)
		end,
	}
end

---------------------------------------------------------------------
-- os clipes
---------------------------------------------------------------------

-- o tempo (s), quantos quadros, quem ganha, a entrada e a saída (s) e se é laço
type Row = { Length: number, Count: number, Priority: number, In: number, Out: number, Looped: boolean? }
local PLAN: { [string]: Row } = {
	Idle = { Length = 7.2, Count = 88, Priority = Rig.Idle, In = 0.25, Out = 0.2, Looped = true },
	Greet = { Length = 1.4, Count = 28, Priority = Rig.Act, In = 0.15, Out = 0.2 },
	Scare = { Length = 0.5, Count = 18, Priority = Rig.Hurt, In = 0.03, Out = 0.08 },
	Hide = { Length = 1, Count = 30, Priority = Rig.Act, In = 0.08, Out = 0.12, Looped = true },
	Peek = { Length = 2.2, Count = 30, Priority = Rig.Act, In = 0.08, Out = 0.1 },
	Rise = { Length = 0.9, Count = 24, Priority = Rig.Act, In = 0.08, Out = 0.2 },
}

ClerkClips.Kinds = {} :: { [string]: boolean }
for kind in PLAN do
	ClerkClips.Kinds[kind] = true
end

function ClerkClips.Name(id: string, kind: string): string
	return "Atd" .. id .. kind
end

function ClerkClips.Rate(_: any, _: string, _: number): number
	return 1
end

-- os quadros de um clipe, juntos onde o gesto é rápido: { { até quando (s), quantos } }
local function beats(parts: { V }, length: number): V
	local out, from = { 0 }, 0
	for _, p in parts do
		for k = 1, p[2] do
			table.insert(out, (from + (p[1] - from) * k / p[2]) / length)
		end
		from = p[1]
	end
	out[#out] = 1
	return out
end

function ClerkClips.Register(clips: { [string]: any }, look: any)
	for _, person in look.People do
		local style = STYLES[person.Id]
		if not style then
			continue
		end
		local function new(): Body
			return Rig.New(person)
		end
		for kind, row in PLAN do
			local plan, own = table.clone(row) :: any, (style.Plan or {})[kind] or {}
			plan.Length = own.Length or plan.Length
			clips[ClerkClips.Name(person.Id, kind)] = Rig.Lazy(new, plan, style[kind], if own.Beats then beats(own.Beats, plan.Length) else nil)
		end
	end
end

return ClerkClips
