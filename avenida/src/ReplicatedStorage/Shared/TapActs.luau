--[[
	TapActs: o que o gatinho do GATO DA MÁQUINA faz em cada instante (Config.TapLook). Puro: só números, CFrame e Vector3 (o Lune testa com o
	@lune/roblox, e as fotos de conferência perguntam aqui). Quem desenha é o StarterPlayerScripts/TapFX.
	Uma pose é uma lista de números, em graus e studs: HeadX/Y/Z (X = para cima), Jaw (negativo = abre), Blink (1 = olho fechado), Wide (1 = olho arregalado:
	some a pálpebra de quem está aprontando), BodyX/Y/Z, Up (o corpo sobe), FE FD TE TD (as patas: positivo = para a frente), TailX/Y (negativo = rabo em pé) e Key (a chave de corda). O gatinho olha para -Z.
	  • TapActs.Moves(pose) -> { [rótulo] = CFrame, ou false = não aparece }      no quadro do modelo, na ordem do MalaModel.Put
	  • TapActs.Hole(fora) -> CFrame                 o gatinho no quadro da caixinha, com a cabeça `fora` studs para fora do buraco
	  • TapActs.Peek(t, medo, puxão) -> (fora, pose)  na caixinha, a t segundos de ele chegar. medo = 0 a 1; puxão = quanto já puxaram o fio (0 a 1)
	  • TapActs.Bite(t, altura, olhar?) -> (CFrame, pose)   mordendo a máquina: onde ele fica, no quadro das presas (a frente do quadro é para onde ele olha),
	                                                 com as presas paradas no lugar. altura = a delas acima do chão; olhar = onde está a pessoa que chegou (graus,
	                                                 positivo = à esquerda dele): de vez em quando ele larga um instante e vira a cara para ela
	  • TapActs.Cord(onde, pose, máquina) -> { Vector3 }     o rabo dele vira o fio: das costas ao chão, e pelo chão até a parede do salão (a do Config.TapLook.Cord)
	  • TapActs.Enter(t) -> (k, alto, pose)?         sai da mão de quem o pôs e morde: k = 0 na mão, 1 no lugar. nil = já está mordendo
	  • TapActs.Quit(t) -> (atrás, alto, pose)?      larga a máquina. nil = já foi
	  • TapActs.Escape(t, caixa, olhar) -> Step?     o fio foi arrancado: a fuga. caixa = { x, altura } dela; olhar = para onde ele mia (graus, no terreno)
	  • TapActs.Slide                                quanto a tampa do bueiro escorrega para o lado (no tamanho do modelo)
	  • TapActs.Wire(t, tamanho, acaba) -> (de, até) o pedaço do fio que aparece; acaba = há quanto tempo o gato acabou (nil = ligado)
	  • TapActs.Note(t, n, quantas, tamanho) -> (s, tamanho dela)       a notinha n dentro do fio
	  • TapActs.Pop(t) -> number                     nasce de 0 a 1 passando um pouco do tamanho
]]
local Config = require(script.Parent.Config)

local TapActs = {}

export type Pose = { [string]: number }
-- X, Z e Yaw (graus; 0 = de costas para a praça) no terreno, High = acima do chão; Door = a porta da caixinha (graus); Lid = a tampa do bueiro (0 a 1),
-- Pit = o tamanho do bueiro; Scale = o dele. Beat = a parte da cena
export type Step = { X: number, Z: number, High: number, Yaw: number, Scale: number, Pose: Pose, Door: number, Lid: number, Pit: number, Beat: string }

local L = Config.TapLook
local E = L.Escape
local MIDDLE, LEG, HIPS = Vector3.new(0, 0.84, 0), 0.56, { FE = -1, FD = -1, TE = 1, TD = 1 } -- em volta de onde o corpo gira; o comprido da pata
local FANG = Vector3.new(0, 1.055, -1.265) -- a ponta das presas, no modelo

---------------------------------------------------------------------
-- As contas pequenas
---------------------------------------------------------------------

local function ramp(t: number, a: number, b: number): number
	return math.clamp((t - a) / math.max(1e-4, b - a), 0, 1)
end

local function smooth(t: number, a: number, b: number): number
	local u = ramp(t, a, b)
	return u * u * (3 - 2 * u)
end

-- sobe e volta entre a e b
local function hump(t: number, a: number, b: number): number
	return math.sin(math.pi * ramp(t, a, b))
end

-- chega rápido e passa um pouco do ponto
local function back(u: number): number
	return 1 + 2.7 * (u - 1) ^ 3 + 1.7 * (u - 1) ^ 2
end

local function mix(a: number, b: number, k: number): number
	return a + (b - a) * k
end

local function blend(a: Pose, b: Pose, k: number): Pose
	local out = {}
	for key, value in a do
		out[key] = mix(value, b[key] or 0, k)
	end
	for key, value in b do
		if out[key] == nil then
			out[key] = value * k
		end
	end
	return out
end
TapActs.Mix = blend

local function turn(x: number?, y: number?, z: number?): CFrame
	return CFrame.Angles(math.rad(x or 0), math.rad(y or 0), math.rad(z or 0))
end

function TapActs.Pop(t: number): number
	local u = ramp(t, 0, 0.4)
	return if u >= 1 then 1 else math.max(0.02, back(u))
end

---------------------------------------------------------------------
-- As juntas
---------------------------------------------------------------------

local KEYS: { [string]: (Pose) -> CFrame } = {
	Cabeca = function(p) return turn(p.HeadX, p.HeadY, p.HeadZ) end,
	Queixo = function(p) return turn(p.Jaw) end,
	Pisca = function() return CFrame.identity end,
	Astuto = function() return CFrame.identity end,
	PataFE = function(p) return turn(p.FE) end,
	PataFD = function(p) return turn(p.FD) end,
	PataTE = function(p) return turn(p.TE) end,
	PataTD = function(p) return turn(p.TD) end,
	Rabo = function(p) return turn(p.TailX, p.TailY) end,
	Chave = function(p) return turn(0, p.Key) end,
}

function TapActs.Moves(p: Pose): { [string]: any }
	local out: { [string]: any } = { Corpo = CFrame.new(MIDDLE + Vector3.new(0, p.Up or 0, 0)) * turn(p.BodyX, p.BodyY, p.BodyZ) * CFrame.new(-MIDDLE) }
	for _, joint in L.Cat :: { any } do
		if joint.Parent then
			local at = Vector3.new(joint.At[1], joint.At[2], joint.At[3])
			out[joint.Label] = out[joint.Parent] * CFrame.new(at) * KEYS[joint.Label](p) * CFrame.new(-at)
		end
	end
	if (p.Blink or 0) < 0.5 then
		out.Pisca = false
	end
	if (p.Wide or 0) > 0.5 then
		out.Astuto = false
	end
	return out
end

-- quanto uma pata abre para o quadril descer até `hip` sem o pé entrar no chão (sole = da canela até a ponta do pé que desce), em graus
local function bend(hip: number, sole: number): number
	local reach = math.sqrt(LEG * LEG + sole * sole)
	return math.deg(math.atan2(sole, LEG) + math.acos(math.clamp(hip / reach, -1, 1))) * ramp(LEG - hip, 0, 0.06)
end

-- as patas acham o chão: o corpo está torto ou abaixado, então cada uma abre o tanto que sobra (as da frente para a frente, as de trás para trás)
local function stand(p: Pose): Pose
	local body = CFrame.new(MIDDLE + Vector3.new(0, p.Up or 0, 0)) * turn(p.BodyX) * CFrame.new(-MIDDLE)
	for _, joint in L.Cat :: { any } do
		local key = string.match(joint.Label, "^Pata(%u%u)$")
		if key then
			local hip = (body * Vector3.new(0, joint.At[2], joint.At[3])).Y
			p[key] = -(p.BodyX or 0) - HIPS[key] * bend(hip, if HIPS[key] < 0 then 0.16 else 0.24)
		end
	end
	return p
end

---------------------------------------------------------------------
-- Na caixinha da parede
---------------------------------------------------------------------

function TapActs.Hole(out: number): CFrame
	local k = L.HeadScale
	return CFrame.new(0, L.HoleUp - 1.5 * k, 0.66 * k - 0.36 - out)
end

function TapActs.Peek(t: number, fear: number, pull: number): (number, Pose)
	local whole, long = L.Peek[1], L.Peek[2]
	local u = t % whole
	local up = back(ramp(u, 0.3, 0.62)) * (1 - smooth(u, long - 0.3, long))
	up = if u < 0.3 then 0 else up
	-- olha para um lado, para o outro, pisca com a boca aberta de quem está rindo e volta; escondido, só os olhos andam no escuro
	local look = 36 * (smooth(u, 0.75, 1.0) - 2 * smooth(u, 1.45, 1.75) + smooth(u, 2.25, 2.45))
	local laugh = hump(u, 2.4, 3.1)
	local calm = {
		HeadX = mix(-7, 6 + 8 * laugh, up), HeadY = look * up + (1 - up) * 15 * math.sin(t * 0.9), HeadZ = look * 0.16 * up, Jaw = -26 * laugh * (0.6 + 0.4 * math.cos(u * 30)),
		Blink = if (u > 2.55 and u < 2.72) or (u > 5.1 and u < 5.22) or (u > 6.8 and u < 6.92) then 1 else 0,
	}
	-- com medo: some no fundo e treme. Puxando o fio: a cara sai à força, gritando
	local shake = math.sin(t * 47)
	local afraid = { HeadX = -12 + 1.5 * math.sin(t * 31), HeadY = 0, HeadZ = 2.6 * shake, Jaw = -7 * math.abs(math.sin(t * 24)), Blink = 0 }
	local scream = { HeadX = 16 + 3 * math.sin(t * 39), HeadY = 7 * math.sin(t * 29), HeadZ = 6 * shake, Jaw = -38, Blink = 0 }
	local pose = blend(blend(calm, afraid, fear), scream, pull)
	local scared = math.max(fear, pull) > 0.5
	pose.Blink, pose.Wide = if scared then 0 else calm.Blink, if scared then 1 else 0
	return mix(mix(mix(0.08, 0.34, up), 0.02, fear), 0.36, pull), pose
end

---------------------------------------------------------------------
-- Na máquina de dinheiro
---------------------------------------------------------------------

-- a mordida, de um jeito que as presas ficam na altura pedida: quanto mais baixo o lugar, mais ele se abaixa na frente, com o traseiro para cima
local function gnaw(height: number, lean: number): Pose
	local h = height / L.Size
	local p: Pose = { BodyX = -math.clamp(13 + (1.16 - h) * 34, 6, 28) + lean, Jaw = -26 }
	local body = turn(p.BodyX)
	local hip = body * (Vector3.new(0, 0.56, 0.36) - MIDDLE)
	p.Up = math.min(0, 0.56 - (MIDDLE.Y + hip.Y)) -- as patas de trás ficam em pé
	local neck = body * (Vector3.new(0, 1.06, -0.5) - MIDDLE)
	local rise = (h - (MIDDLE.Y + (p.Up :: number) + neck.Y)) / 0.765
	p.HeadX = math.deg(math.asin(math.clamp(rise, -1, 1))) - p.BodyX
	return stand(p)
end

local function fangs(p: Pose): Vector3
	return TapActs.Moves(p).Cabeca * FANG
end

local function rooted(p: Pose): CFrame -- o lugar dele no quadro das presas: as presas não saem do lugar, o corpo é que vai e vem
	local tip = fangs(p) * L.Size
	return CFrame.new(-tip.X, 0, -tip.Z)
end

local WATCH = { 7.2, 5.1, 6.9 } -- de quanto em quanto tempo ele larga um instante e olha para quem chegou: a volta inteira, começa, acaba (s)

function TapActs.Bite(t: number, height: number, look: number?): (CFrame, Pose)
	local u = t % 1.7
	local v = t % WATCH[1]
	local watch = smooth(v, WATCH[2], WATCH[2] + 0.25) * (1 - smooth(v, WATCH[3] - 0.22, WATCH[3])) -- de olho em quem chegou, com cara de santo
	local work = 1 - watch
	local tug = (hump(u, 0.05, 0.3) + 0.8 * hump(u, 0.36, 0.6)) * work -- dois puxões, e um respiro mastigando
	local p = gnaw(height, 3.2 * tug)
	local root = rooted(p)
	p.HeadX = mix(p.HeadX, 6 - p.BodyX, watch)
	p.HeadY = math.clamp(look or 100, -112, 112) * watch
	p.HeadZ = (9 * math.sin(u * 21) * hump(u, 0.05, 0.62) + 2 * math.sin(t * 2.3)) * work + (if (look or 100) > 0 then 7 else -7) * watch
	p.Jaw = (-26 + 9 * math.abs(math.sin(t * 9)) * ramp(u, 0.65, 0.8)) * work
	p.BodyZ = 2.4 * math.sin(u * 21) * hump(u, 0.05, 0.62) * work
	p.Key = (t * 150) % 360
	p.TailX, p.TailY = -14 + 7 * math.sin(t * 3.1), 14 * math.sin(t * 2.2)
	p.Blink = if (u > 1.25 and u < 1.37 and work > 0.5) or (v > 5.9 and v < 6.04) then 1 else 0
	return if watch > 0 then root else rooted(p), p
end

-- uma curva que passa por todos os pontos
local function curve(points: { Vector3 }, share: number): { Vector3 }
	local out = { points[1] }
	for i = 1, #points - 1 do
		local a, b = points[i], points[i + 1]
		local before, after = points[i - 1] or a * 2 - b, points[i + 2] or b * 2 - a
		for n = 1, share do
			local u = n / share
			table.insert(out, (a * 2 + (b - before) * u + (before * 2 - a * 5 + b * 4 - after) * (u * u) + (a * 3 - before - b * 3 + after) * (u * u * u)) * 0.5)
		end
	end
	return out
end

function TapActs.Cord(at: CFrame, p: Pose, machine: CFrame): { Vector3 }
	local moves, r, wall = TapActs.Moves(p), L.Cord.Radius, L.Cord.At
	local function tail(key: string, y: number, z: number): Vector3
		return at * ((moves[key] * Vector3.new(0, y, z)) * L.Size)
	end
	local out = machine.RightVector -- a parede olha para o +X da máquina
	local hole = machine * Vector3.new(wall[1], wall[2], wall[3])
	local foot = hole + out * 0.9 - Vector3.new(0, wall[2] - r, 0)
	local high = tail("Rabo", 1.52, 1.36)
	local way = Vector3.new(foot.X - high.X, 0, foot.Z - high.Z)
	local rear = -at.LookVector
	local function lay(k: number, y: number, s: number): Vector3 -- a k do caminho até a parede, y acima do chão, s para trás dele
		return Vector3.new(high.X, foot.Y - r + y, high.Z) + way * k + rear * s
	end
	return curve({
		tail("Corpo", 0.84, 0.46), tail("Rabo", 0.93, 0.82), tail("Rabo", 1.32, 1.04), high, lay(0.05, 1.42, 0.62), lay(0.14, 0.72, 1.12), lay(0.25, r + 0.04, 1.3), lay(0.4, r, 1.1),
		lay(0.6, r, 0.5), lay(0.8, r, 0.12), foot, hole + out * 0.4 - Vector3.new(0, wall[2] * 0.42, 0), hole + out * 0.12, hole - out * 0.3,
	}, 4)
end

local JUMP = 0.52

function TapActs.Enter(t: number): (number?, number?, Pose?)
	if t >= JUMP then
		return nil, nil, nil
	end
	local u = math.max(t, 0) / JUMP
	local fly = hump(u, 0, 1)
	return smooth(u, 0, 1) * 0.35 + u * 0.65, 2.1 * fly, {
		BodyX = 24 * (1 - u) - 18 * u, HeadX = 12, Jaw = -40 * smooth(u, 0.2, 0.6), FE = 70 * fly + 20 * u, FD = 58 * fly + 20 * u, TE = -56 * fly, TD = -66 * fly, TailX = -34 * fly, Key = 720 * u, Blink = 0,
	}
end

function TapActs.Quit(t: number): (number?, number?, Pose?)
	if t >= 0.75 then
		return nil, nil, nil
	end
	local hop = hump(t, 0.12, 0.5)
	return 1.7 * smooth(t, 0.12, 0.5), 0.8 * hop, stand({
		Up = -0.16 * hump(t, 0.48, 0.66), HeadX = 24 * smooth(t, 0.1, 0.4), HeadY = -16 * smooth(t, 0.4, 0.6), Jaw = -42 * smooth(t, 0.35, 0.5), TailX = -26 * hop, Key = 0, Blink = 0, Wide = 1,
	})
end

---------------------------------------------------------------------
-- A fuga
---------------------------------------------------------------------

local OUT, DOWN, SIT, GO = 0.14, 0.62, 0.98, 1.62 -- pula da caixinha, cai, já está de pé, corre
local JUMPED = 0.46 -- quanto dura o mergulho no bueiro
local SHUT, CLOSED = 0.26, 0.5 -- depois dele: a tampa volta, e o bueiro some
TapActs.Slide = 2.35 -- quanto a tampa escorrega para o lado, no tamanho do modelo do bueiro
local COVER = 0.26 -- a altura dela aberta, em cima da beira
local JOIN, LEAVE = -30, 270 -- em que ponto da volta ele chega, e de onde mergulha (graus; 270 = do lado da casa: ele pula de cara para a praça)

-- o caminho da corrida: rente à casa, passa pela porta e dá uma volta no bueiro enquanto a tampa abre. Quem arranca o fio está com a caixinha na tela
-- (o botão só aparece assim), então tudo acontece entre a câmera e a casa
type Trail = { X: { number }, Z: { number }, S: { number }, Lean: { number } }
local trail: Trail = { X = {}, Z = {}, S = {}, Lean = {} }
do
	local function add(x: number, z: number, lean: number)
		local n = #trail.X
		local step = if n > 0 then math.sqrt((x - trail.X[n]) ^ 2 + (z - trail.Z[n]) ^ 2) else 0
		table.insert(trail.X, x)
		table.insert(trail.Z, z)
		table.insert(trail.S, (trail.S[n] or 0) + step)
		table.insert(trail.Lean, lean)
	end
	local cx, cz, r = E.Hole[1], E.Hole[2], E.Lap
	local a = math.rad(JOIN)
	local ex, ez = cx + r * math.cos(a), cz + r * math.sin(a)
	local ax, az, bx, bz = E.Land[1], E.Land[2], E.Land[1] + 2.8, E.Land[2] - 0.8
	local dx, dz = ex + r * math.sin(a), ez - r * math.cos(a)
	for i = 0, 24 do
		local u = i / 24
		local v = 1 - u
		add(v ^ 3 * ax + 3 * v * v * u * bx + 3 * v * u * u * dx + u ^ 3 * ex, v ^ 3 * az + 3 * v * v * u * bz + 3 * v * u * u * dz + u ^ 3 * ez, u)
	end
	for angle = JOIN + 6, LEAVE, 6 do
		local w = math.rad(angle)
		add(cx + r * math.cos(w), cz + r * math.sin(w), 1)
	end
end
local WAY = trail.S[#trail.S]
local WARM = 0.22 -- quanto ele leva para pegar a velocidade
local RACE = WAY / E.Run + WARM / 2
local DIVE = GO + RACE
TapActs.EscapeTime = DIVE + JUMPED + CLOSED
TapActs.EscapeBeats = { Leap = OUT, Land = DOWN, Meow = SIT, Run = GO, Dive = DIVE, Lid = DIVE + JUMPED + SHUT }

local function along(s: number): (number, number, number, number) -- x, z, para onde vai (graus) e quanto deita na curva (0 a 1)
	local i = 1
	while i < #trail.S - 1 and trail.S[i + 1] < s do
		i += 1
	end
	local k = math.clamp((s - trail.S[i]) / math.max(1e-6, trail.S[i + 1] - trail.S[i]), 0, 1)
	local dx, dz = trail.X[i + 1] - trail.X[i], trail.Z[i + 1] - trail.Z[i]
	return trail.X[i] + dx * k, trail.Z[i] + dz * k, math.deg(math.atan2(-dx, -dz)), mix(trail.Lean[i], trail.Lean[i + 1], k)
end

-- o galope, no lugar `s` do caminho: as da frente e as de trás abrem e fecham, o corpo voa quando elas estão abertas, e deita para dentro da curva
local function gallop(s: number, lean: number): Pose
	local a = s / E.Stride * 2 * math.pi
	local open, late = math.cos(a), math.cos(a - 0.5)
	return {
		Up = 0.05 + 0.2 * open * open, BodyX = -8 * math.sin(a), BodyZ = -13 * lean, FE = 6 + 56 * open, FD = 6 + 56 * late, TE = -4 - 52 * open, TD = -4 - 52 * late,
		HeadX = 10 + 8 * math.sin(a), HeadY = -10 * lean, HeadZ = 4 * math.sin(a / 2), Jaw = -24, TailX = -30 + 12 * math.sin(a + 1), TailY = 10 * math.sin(a / 2) + 12 * lean, Key = -(s * 90) % 360, Blink = 0,
	}
end

-- o caminho mais curto de um rumo ao outro
local function toward(a: number, b: number, k: number): number
	return a + ((b - a + 180) % 360 - 180) * k
end

function TapActs.Escape(t: number, box: { number }, look: number): Step?
	if t >= TapActs.EscapeTime then
		return nil
	end
	local swing = ramp(t, 0.02, 0.3)
	local step: Step = {
		X = box[1], Z = 0, High = 0, Yaw = 180, Scale = L.HeadScale, Pose = {}, Door = 122 * back(swing) * (if swing > 0 then 1 else 0), Lid = 0, Pit = 0, Beat = "box",
	}
	-- o bueiro nasce quando ele começa a correr, a tampa escorrega para o lado, e depois do mergulho tudo volta
	local after = t - DIVE - JUMPED
	step.Pit = if t < GO then 0 elseif after > SHUT then 1 - smooth(after, SHUT + 0.04, CLOSED) else TapActs.Pop(t - GO)
	step.Lid = smooth(t, GO + 0.35, GO + 0.7) * (1 - smooth(after, 0.02, SHUT))
	local hole = TapActs.Hole(0.3)
	local inside = -2 - hole.Z -- a parede fica em z = -2; a frente da caixinha é a praça
	local high = box[2] + hole.Y
	if t < OUT then
		step.Z, step.High = inside + 0.12 * hump(t, 0, OUT), high
		step.Pose = { HeadX = 18, Jaw = -38, HeadZ = 8 * math.sin(t * 60), Blink = 0 }
	elseif t < DOWN then
		-- o pulo: sai reto, sobe um pouco e cai
		step.Beat = "leap"
		local u = ramp(t, OUT, DOWN)
		step.X, step.Z = mix(box[1], E.Land[1], u), mix(inside, E.Land[2], u ^ 0.8)
		step.High = high * (1 - u * u) + 1.3 * hump(u, 0, 1)
		step.Pose = { BodyX = mix(16, -20, u), HeadX = 14, Jaw = -34, FE = 74 * hump(u, 0, 1.1), FD = 60 * hump(u, 0, 1.1), TE = -62 * hump(u, 0, 1.1), TD = -50 * hump(u, 0, 1.1), TailX = -44 * u, Key = 0, Blink = 0 }
	elseif t < GO then
		-- achata no chão, levanta, encara quem puxou e mia
		step.Beat = if t < SIT then "land" else "meow"
		step.X, step.Z = E.Land[1], E.Land[2]
		local flat = (1 - ramp(t, DOWN, SIT)) ^ 2 * math.cos((t - DOWN) * 17)
		local cry = smooth(t, SIT - 0.1, SIT + 0.1) * (1 - smooth(t, GO - 0.28, GO - 0.14))
		local ready = smooth(t, GO - 0.26, GO - 0.02)
		local _, _, away = along(0)
		step.Yaw = toward(toward(180, look, smooth(t, DOWN + 0.12, SIT)), away, ready)
		step.Pose = stand({
			Up = -0.26 * flat - 0.13 * ready + 0.03 * math.sin(t * 40) * cry, BodyX = 7 * ready, HeadX = 4 - 16 * flat + 20 * cry, HeadZ = 5 * math.sin(t * 26) * cry, Jaw = -10 - 32 * cry,
			TailX = -10 - 26 * cry, TailY = 22 * math.sin(t * 15) * cry, Key = 0, Blink = if flat > 0.45 then 1 else 0,
		})
		step.Scale = mix(L.HeadScale, 1, smooth(t, DOWN, SIT))
	elseif t < DIVE then
		step.Beat = "run"
		local dt = t - GO
		local s = if dt < WARM then E.Run * dt * dt / (2 * WARM) else E.Run * (dt - WARM / 2)
		local lean
		step.X, step.Z, step.Yaw, lean = along(s)
		step.Scale, step.Pose = 1, gallop(s, lean)
		-- a tampa aberta fica bem no caminho: ele sobe nela, e desce do outro lado
		local size = E.Hole[3]
		local far = math.sqrt((step.X - E.Hole[1] - TapActs.Slide * size * step.Lid) ^ 2 + (step.Z - E.Hole[2]) ^ 2)
		step.High = COVER * size * step.Lid * (1 - smooth(far, 1.25 * size, 1.25 * size + 0.9))
	elseif after < 0 then
		-- o mergulho: vira para o buraco, um pulinho, o focinho para baixo e some
		step.Beat = "dive"
		local u = ramp(t, DIVE, DIVE + JUMPED)
		local x, z, away = along(WAY)
		local k = ramp(u, 0.06, 0.66)
		step.X, step.Z = mix(x, E.Hole[1], k), mix(z, E.Hole[2], k)
		step.Yaw = toward(away, math.deg(math.atan2(x - E.Hole[1], z - E.Hole[2])), smooth(u, 0, 0.42))
		step.High = 1.25 * (1 - ((u - 0.35) / 0.35) ^ 2)
		step.Scale = mix(1, 0.8, smooth(u, 0.3, 0.8))
		step.Pose = blend(gallop(WAY, 1), {
			BodyX = -82, HeadX = -10, Jaw = -34, FE = 150, FD = 140, TE = -30, TD = -44, TailX = -20, Key = 0,
		}, smooth(u, 0.12, 0.62))
	else
		step.Beat = "gone"
		step.X, step.Z, step.High = E.Hole[1], E.Hole[2], -40
	end
	step.Pose.Wide = 1 -- a fuga inteira de olho arregalado
	return step
end

---------------------------------------------------------------------
-- O fio e as notinhas
---------------------------------------------------------------------

function TapActs.Wire(t: number, length: number, over: number?): (number, number)
	local grown = length * smooth(t, 0, L.Grow)
	if over then
		return math.min(grown, length * smooth(over, 0, L.Back)), grown
	end
	return 0, grown
end

function TapActs.Note(t: number, n: number, count: number, length: number): (number, number)
	local s = (t * L.Notes[2] + (n - 1) * length / count) % length
	return s, math.clamp(math.min(s - 1.5, length - 2 - s) / 3, 0, 1) -- nasce e some perto das pontas
end

return TapActs
