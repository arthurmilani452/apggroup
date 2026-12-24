--[[
	SkateRules: as contas de andar de skate (Task 112). Puro: só números, CFrame e Vector3 (o Lune testa com o @lune/roblox). Os movimentos (parado, remada,
	deslize, curva, pulo, pouso, freada, subir) foram animados no Blender com os controles do boneco: onde pisa cada pé, para onde vai o quadril, o que a
	prancha faz (art/blender/Manobras.py -> Shared/SkateMoves). Aqui eles se misturam pela velocidade, pela curva e pelo pulo de verdade da pessoa, e só
	no fim as pernas dobram para o pé chegar no lugar (ArmIK): por isso o pé nunca fura nem flutua na prancha, seja qual for o tamanho do boneco.
	Quem usa: o SkateFX (StarterPlayerScripts), a cada quadro, só na tela; e as fotos de estudo (tools/preview/skate).

	Tudo é no quadro da PRANCHA PARADA: a origem no chão, embaixo do meio dela; -Z para onde ela anda, +X a direita, Y para cima.
	  • SkateRules.New(semente?) -> Rider                a pessoa em cima do skate
	  • SkateRules.Mount(rider)                          acabou de subir: joga a prancha no chão e pula em cima
	  • SkateRules.Step(rider, input, dt, style, X)      anda dt segundos. input = { Speed (studs/s no chão), Turn (rad/s, + = esquerda), Rise (studs/s para
	                                                     cima), Ground (pisando), Height? (até o chão), Gravity, Carry (com o malote), Still ("menos
	                                                     movimento") }; X = Config.FX.Escape.Skate. Em rider.Events, o que aconteceu neste quadro:
	                                                     Push (o pé empurrou o chão), Pop (bateu o rabo), Land (0 a 1,5: a força do pouso), Brake (freando)
	  • SkateRules.Rig(links, board, sole) -> Rig        as medidas do corpo e da prancha: links = os encaixes das juntas (BodyAnim.Links), board =
	                                                     SkateRules.Board(...), sole = da junta do tornozelo à sola
	  • SkateRules.Board(at, size, top) -> Board         a prancha vista da raiz: o ponto do chão embaixo do meio dela, o tamanho da peça Prancha e a
	                                                     altura de cima dela (só vale na de reserva: a do Blender tem as medidas do Fuga.py)
	  • SkateRules.Top(board, z) -> number               a altura da lixa naquele ponto do comprimento (as pontas sobem)
	  • SkateRules.Solve(rig, rider) -> Pose             { Joints = { [junta] = CFrame }, Wheels, Deck = o quanto cada parte da prancha saiu do lugar, visto da
	                                                     raiz (C0 novo = Deck * C0 de sempre), Feet = { Right, Left } = a sola, Miss = o quanto o pé plantado não alcançou }
	  • SkateRules.Pose(name, t) -> Rider                um movimento sozinho, naquele segundo (as fotos e os testes)
]]

local ArmIK = require(script.Parent.ArmIK)
local EscapeFxRules = require(script.Parent.EscapeFxRules)
local SkateMoves = require(script.Parent.SkateMoves)

local SkateRules = {}

export type Link = { C0: CFrame, C1: CFrame }
export type Board = { At: Vector3, Top: number, Flat: number, Half: number, Rise: number }
export type Rig = { Links: { [string]: Link }, Board: Board, Sole: number, Leg: number, Reach: number, Hips: Vector3 }
export type Input = { Speed: number, Turn: number, Rise: number, Ground: boolean, Height: number?, Gravity: number?, Carry: boolean?, Still: boolean? }
export type Events = { Push: boolean?, Pop: boolean?, Land: number?, Brake: boolean? }
export type Rider = {
	v: { number }, -- os controles deste instante, já misturados (com o braço do malote)
	raw: { number }, -- os mesmos, sem o malote
	from: { number }, -- os de quando o movimento trocou: o novo entra por cima deles
	mode: string,
	since: number,
	Lean: number, -- o corpo tombado (rad, + = esquerda)
	Flip: number, -- a manobra: a prancha rodando no eixo comprido (rad) e em pé (Spin), e o corpo inteiro com ela (Whirl)
	Spin: number,
	Whirl: number,
	Grab: number, -- a mão na prancha (0 a 1)
	Events: Events,
	speed: number,
	peak: number,
	moving: boolean,
	idle: number,
	glide: number,
	push: number?,
	kick: number?,
	kicks: number,
	wait: number,
	air: number?,
	fly: number,
	turns: number,
	far: number, -- o quanto do pulo já foi (0 a 1)
	land: number?,
	hard: number,
	brake: number?,
	on: number?,
	carry: number,
	stop: number,
	fall: number,
}
export type Pose = { Joints: { [string]: CFrame }, Wheels: CFrame, Deck: CFrame, Feet: { Right: CFrame, Left: CFrame }, Hand: Vector3, Miss: number }

-- a prancha do art/blender/Fuga.py: a lixa a Top do chão, reta até Flat do meio, e as pontas (Half) sobem Rise
local BLENDER = { Top = 0.74, Flat = 1.45, Half = 2.3, Rise = 0.42, Long = 4 }
local POWER = 1.6
local TRUCK = 0.5 -- a altura do eixo em volta do qual a prancha tomba sem tirar as rodas do chão
local CORE = 0.62 -- o meio da prancha: ela roda em volta dele na manobra
local LEG = 2.1924 -- da junta do quadril à sola, no boneco padrão
local EDGE = Vector3.new(0.6, -0.04, 0.05) -- onde a mão segura a prancha (da lixa)

SkateRules.Joints = {
	"Root", "Waist", "Neck", "RightShoulder", "RightElbow", "RightWrist", "LeftShoulder", "LeftElbow", "LeftWrist",
	"RightHip", "RightKnee", "RightAnkle", "LeftHip", "LeftKnee", "LeftAnkle",
}

-- a manobra de cada estilo (Config.Store.Skates) com um pulo comum; com mais tempo no ar, mais voltas
SkateRules.Tricks = {
	Classico = { Flip = 1 }, -- a prancha dá uma volta no eixo comprido
	Neon = { Spin = 1 }, -- a prancha gira deitada, feito hélice
	Fogo = { Flip = 1, Spin = 1 }, -- as duas ao mesmo tempo
	Gelo = { Grab = true }, -- a mão agarra a borda, com os joelhos no peito
	Ouro = { Whirl = 1 }, -- o corpo inteiro gira junto
	ArcoIris = { Flip = 2 }, -- duas voltas num pulo só
} :: { [string]: { Flip: number?, Spin: number?, Whirl: number?, Grab: boolean? } }

---------------------------------------------------------------------
-- Os movimentos: uma lista só de números por instante
---------------------------------------------------------------------

-- canal e quantos números: B giro da prancha (nariz para cima, volta, tombo; graus), Bp o lugar dela, Bv em volta de que ponto (z), Dk o tombo da lixa sem as
-- rodas, H giro do quadril (curva-se, volta, tomba), P o lugar dele, W cintura, N pescoço, RF/LF onde pisa cada pé e Ro/Lo se é na prancha (1) ou no chão (0),
-- Rt/Lt ponta do pé e volta, RS/LS ombro (para a frente, giro do braço nele mesmo, abre) e RE/LE cotovelo
local CHANNELS: { { any } } = {
	{ "B", 3 }, { "Bp", 3 }, { "Bv", 1 }, { "Dk", 1 }, { "H", 3 }, { "P", 3 }, { "W", 3 }, { "N", 3 }, { "RF", 3 }, { "LF", 3 }, { "Ro", 1 }, { "Lo", 1 },
	{ "Rt", 2 }, { "Lt", 2 }, { "RS", 3 }, { "RE", 1 }, { "LS", 3 }, { "LE", 1 },
}
SkateRules.Channels = CHANNELS
local AT: { [string]: number } = {}
local COUNT = 0
for _, c in CHANNELS do
	AT[c[1]] = COUNT + 1
	COUNT += c[2]
end
SkateRules.At, SkateRules.Count = AT, COUNT

type Track = { first: number, size: number, times: { number }, values: { number } }
type Move = { Length: number, Looped: boolean?, tracks: { Track } }
local moves: { [string]: Move } = {}

local function moveOf(name: string): Move
	local known = moves[name]
	if known then
		return known
	end
	local data = (SkateMoves :: any)[name]
	assert(data, "SkateMoves sem " .. name)
	local tracks: { Track } = {}
	for _, c in CHANNELS do
		local track: Track = { first = AT[c[1]], size = c[2], times = {}, values = {} }
		for row in string.gmatch(data[c[1]], "[^|]+") do
			local at = 0
			for word in string.gmatch(row, "%S+") do
				local n = tonumber(word) :: number
				if at == 0 then
					table.insert(track.times, n / 1000)
				else
					table.insert(track.values, n)
				end
				at += 1
			end
			assert(at == c[2] + 1, name .. "." .. c[1] .. ": faltam números")
		end
		table.insert(tracks, track)
	end
	local move: Move = { Length = data.Length, Looped = data.Looped, tracks = tracks }
	moves[name] = move
	return move
end

function SkateRules.Length(name: string): number
	return moveOf(name).Length
end

-- os controles do movimento no segundo t
local function sample(name: string, t: number, out: { number }): { number }
	local move = moveOf(name)
	t = if move.Looped then t % move.Length else math.clamp(t, 0, move.Length)
	for _, track in move.tracks do
		local times, values, size = track.times, track.values, track.size
		local n = #times
		local i = 1
		while i < n and times[i + 1] <= t do
			i += 1
		end
		local a = (i - 1) * size
		if i >= n then
			for k = 1, size do
				out[track.first + k - 1] = values[a + k]
			end
		else
			local u = math.clamp((t - times[i]) / (times[i + 1] - times[i]), 0, 1)
			for k = 1, size do
				local from = values[a + k]
				out[track.first + k - 1] = from + (values[a + size + k] - from) * u
			end
		end
	end
	return out
end
SkateRules.Sample = sample

local function blend(v: { number }, over: { number }, w: number)
	if w > 0 then
		for i = 1, COUNT do
			v[i] += (over[i] - v[i]) * w
		end
	end
end

local function smooth(u: number): number
	u = math.clamp(u, 0, 1)
	return u * u * (3 - 2 * u)
end

local ease = EscapeFxRules.Ease

---------------------------------------------------------------------
-- A pessoa em cima do skate
---------------------------------------------------------------------

function SkateRules.New(seed: number?): Rider
	local s = seed or 0
	return {
		v = table.create(COUNT, 0), raw = table.create(COUNT, 0), from = table.create(COUNT, 0), mode = "", since = 0,
		Lean = 0, Flip = 0, Spin = 0, Whirl = 0, Grab = 0, Events = {}, speed = 0, peak = 0, moving = false, idle = s % moveOf("Idle").Length, glide = 0, push = nil, kick = nil, kicks = 0, wait = 0,
		air = nil, fly = 0, turns = 1, far = 0, land = nil, hard = 1, brake = nil, on = nil, carry = 0, stop = 0, fall = 0,
	}
end

function SkateRules.Mount(r: Rider)
	r.on, r.brake, r.push, r.kick, r.kicks, r.land, r.air = 0, nil, nil, nil, 0, nil, nil
end

local over = table.create(COUNT, 0)
local ENTER = { Idle = 0.24, Glide = 0.18, Push = 0.12, Kick = 0.1, Air = 0.05, Land = 0.05, Brake = 0.1, On = 0 } -- em quanto tempo cada um entra (s)

-- com o malote: a mão direita segura a boca do saco, no ombro, e o corpo sente o peso
local function hold(r: Rider): Rider
	if r.carry > 0.01 then
		local v = r.v
		sample("Carry", 0, over)
		for i = AT.RS, AT.RE do
			v[i] += (over[i] - v[i]) * r.carry
		end
		v[AT.W] -= 4 * r.carry
		v[AT.N] += 3 * r.carry
		v[AT.P + 1] -= 0.06 * r.carry
	end
	return r
end

-- depois da última remada da arrancada, o pé volta para a prancha pelo fim da remada comum
local function toGlide(r: Rider)
	r.kick, r.kicks, r.push = nil, 0, (SkateMoves :: any).Push.Off
end

function SkateRules.Step(r: Rider, input: Input, dt: number, style: string?, X: any): Rider
	local events = r.Events
	table.clear(events :: any)
	dt = math.clamp(dt, 0, 0.3)
	local v, raw = r.v, r.raw
	local speed = if input.Speed == input.Speed then input.Speed else 0
	if input.Still then -- "menos movimento": em cima do skate, sem remar nem balançar
		sample("Glide", 0, v)
		v[AT.B + 1], v[AT.Bp], v[AT.Dk] = 0, 0, 0
		r.Lean, r.Flip, r.Spin, r.Whirl, r.Grab = 0, 0, 0, 0, 0
		r.push, r.kick, r.air, r.land, r.brake, r.on, r.moving, r.mode = nil, nil, nil, nil, nil, nil, speed > X.Move, ""
		r.carry = if input.Carry then 1 else 0
		return hold(r)
	end
	r.speed = ease(r.speed, speed, 10, dt)
	r.peak = math.max(speed, r.peak - 40 * dt)
	r.carry = ease(r.carry, if input.Carry then 1 else 0, 8, dt)
	local rate = math.clamp(r.speed / X.Pace, X.Rate[1], X.Rate[2])

	-- subindo no skate: nada mais acontece enquanto isso
	if r.on then
		r.on += dt * (if speed > X.Move then 1.35 else 1)
		if r.on >= moveOf("On").Length then
			r.on, r.moving, r.idle = nil, speed > X.Move, 0
			if r.moving then
				r.kicks, r.kick = X.Kicks, 0
			end
		end
	end

	-- parado ou andando
	if speed > X.Go and not r.moving and not r.on then
		r.moving, r.brake = true, nil
		if input.Ground then
			r.kicks, r.kick, r.push = X.Kicks, 0, nil
		end
	elseif speed < X.Move and r.moving then
		r.stop += dt
		if r.stop > 0.04 then
			r.moving, r.push, r.kick, r.kicks = false, nil, nil, 0
			if r.peak > X.BrakeFrom and input.Ground and not r.on then
				r.brake = 0
			else
				r.idle = 0
			end
		end
	else
		r.stop = 0
	end

	-- o pulo
	local gravity = input.Gravity or 196.2
	if not input.Ground then
		if not r.air then
			r.fall += dt
			if input.Rise > X.Jump or r.fall > 0.1 then
				r.air, r.far = 0, 0
				r.fly = if input.Rise > X.Jump then 2 * input.Rise / gravity else 0.6
				r.turns = math.clamp(math.floor(r.fly / X.TrickTime), if input.Rise > X.Jump then 1 else 0, 3)
				r.push, r.kick, r.kicks, r.land, r.brake = nil, nil, 0, nil, nil
				events.Pop = input.Rise > X.Jump
			end
		else
			r.air += dt
			local left = r.fly - r.air
			if input.Height and input.Rise < 0 then -- já sabe onde cai
				left = (input.Rise + math.sqrt(input.Rise * input.Rise + 2 * gravity * math.max(0, input.Height))) / gravity
			end
			local goal = if left <= 0 then 0.96 else math.min(0.96, r.air / (r.air + left))
			r.far = math.max(r.far, goal)
		end
	else
		r.fall = 0
		if r.air then
			r.hard = math.clamp(r.air / 0.5, 0.4, 1.5)
			events.Land = r.hard
			r.air, r.land, r.wait = nil, 0, math.max(r.wait, 0.5)
			r.glide = 0
		end
	end

	-- as remadas
	if r.kick then
		local length = moveOf("Kick").Length
		local was = r.kick
		local now = was + dt * rate
		local hit = (SkateMoves :: any).Kick.Hit
		if was < hit and now >= hit then
			events.Push = true
		end
		if r.kicks <= 1 and now >= (SkateMoves :: any).Kick.Off then
			toGlide(r)
		elseif now >= length then
			r.kicks -= 1
			r.kick = now - length
			events.Push = now - length >= hit or nil
		else
			r.kick = now
		end
	elseif r.push then
		local was = r.push
		local now = was + dt * rate
		local hit = (SkateMoves :: any).Push.Hit
		if was < hit and now >= hit then
			events.Push = true
		end
		r.push = now
		if now >= moveOf("Push").Length then
			r.push, r.wait, r.glide = nil, X.Rest / rate, 0
		end
	elseif r.moving and input.Ground and not r.on and not r.land then
		r.wait -= dt
		if r.wait <= 0 and math.abs(r.Lean) < X.Lean * 0.45 then
			r.push = 0
		end
	end

	-- o tombo na curva, alisado
	local lean = 0
	if r.moving then
		lean = EscapeFxRules.Lean(input.Turn, X) * (if r.air then 0.4 else 1)
	end
	r.Lean = ease(r.Lean, lean, X.Ease, dt)

	-- a freada acaba com o pé no chão
	if r.brake then
		r.brake += dt
		events.Brake = r.brake < (SkateMoves :: any).Brake.Off or nil
		if r.brake >= moveOf("Brake").Length then
			r.brake, r.idle = nil, 0
		end
	end
	if r.land then
		r.land += dt
		if r.land >= moveOf("Land").Length then
			r.land = nil
		end
	end
	r.idle += dt
	r.glide += dt * math.clamp(rate, 0.8, 1.15)

	-- o movimento de agora, por cima da pose em que o outro parou
	local mode = if r.on then "On" elseif r.air then "Air" elseif r.land then "Land" elseif r.brake then "Brake" elseif r.kick then "Kick" elseif r.push then "Push"
		elseif r.moving then "Glide" else "Idle"
	if mode ~= r.mode then
		table.move(raw, 1, COUNT, 1, r.from)
		r.since = if r.mode == "" then 1 else 0
		r.mode = mode
	end
	r.since += dt
	local trick = SkateRules.Tricks[style or ""] or SkateRules.Tricks.Classico
	local grab = trick.Grab == true and r.carry < 0.5
	if mode == "Air" then
		sample(if grab then "Hold" else "Air", r.far, raw)
	else
		sample(mode, r.on or r.land or r.brake or r.kick or r.push or (if r.moving then r.glide else r.idle), raw)
	end
	local bend = math.abs(r.Lean) / X.Lean
	if bend > 0.02 and not (r.on or r.air) then
		blend(raw, sample(if r.Lean > 0 then "TurnL" else "TurnR", r.glide, over), smooth(bend) * (if r.kick or r.push then 0.25 else 1))
	end
	if r.land then -- caiu de mais alto, amassa mais
		raw[AT.P + 1] -= 0.22 * (r.hard - 1) * smooth(r.land / 0.07) * smooth((moveOf("Land").Length - r.land) / 0.2)
	end
	blend(raw, r.from, 1 - smooth(r.since / math.max(ENTER[mode], 0.001)))

	r.Flip, r.Spin, r.Whirl, r.Grab = 0, 0, 0, 0
	if r.air then
		local u = r.far
		local turn = smooth((u - 0.1) / 0.6) * 2 * math.pi * r.turns
		r.Flip, r.Spin, r.Whirl = turn * (trick.Flip or 0), turn * (trick.Spin or 0), turn * (trick.Whirl or 0)
		if grab and r.turns > 0 then
			r.Grab = smooth((u - 0.14) / 0.14) * smooth((0.78 - u) / 0.14)
		end
	end
	table.move(raw, 1, COUNT, 1, v)
	return hold(r)
end

-- um movimento sozinho
function SkateRules.Pose(name: string, t: number, lean: number?): Rider
	local r = SkateRules.New()
	sample(name, t, r.v)
	r.Lean = lean or 0
	return r
end

---------------------------------------------------------------------
-- Do controle às juntas
---------------------------------------------------------------------

function SkateRules.Board(at: Vector3, size: Vector3, top: number): Board
	if size.Z > BLENDER.Long then
		return { At = at, Top = BLENDER.Top, Flat = BLENDER.Flat, Half = BLENDER.Half, Rise = BLENDER.Rise }
	end
	return { At = at, Top = top, Flat = size.Z / 2, Half = size.Z / 2, Rise = 0 } -- o de reserva: uma tábua reta com quatro bolinhas embaixo
end

function SkateRules.Top(board: Board, z: number): number
	if math.abs(z) <= board.Flat or board.Rise == 0 then
		return board.Top
	end
	return board.Top + board.Rise * math.min(1, (math.abs(z) - board.Flat) / (board.Half - board.Flat)) ^ POWER
end

function SkateRules.Rig(links: { [string]: Link }, board: Board, sole: number): Rig
	local right, left = links.RightHip.C0.Position, links.LeftHip.C0.Position
	local thigh = (links.RightHip.C1:Inverse() * links.RightKnee.C0.Position).Magnitude
	local shin = (links.RightKnee.C1:Inverse() * links.RightAnkle.C0.Position).Magnitude
	return { Links = links, Board = board, Sole = sole, Leg = (thigh + shin + sole) / LEG, Reach = (thigh + shin) * 0.985, Hips = (right + left) / 2 }
end

local rad = math.rad

-- volta, curva-se e tomba, nesta ordem: o "para a frente" é sempre o do próprio corpo
local function turned(x: number, y: number, z: number): CFrame
	return CFrame.Angles(0, rad(y), 0) * CFrame.Angles(rad(x), 0, 0) * CFrame.Angles(0, 0, rad(z))
end

local function arm(x: number, twist: number, z: number): CFrame
	return CFrame.Angles(rad(x), 0, 0) * CFrame.Angles(0, 0, rad(z)) * CFrame.Angles(0, rad(twist), 0)
end

-- a sola: o calcanhar sobe pela ponta do pé e a ponta sobe pelo calcanhar (o lado que fica não sai do lugar)
local function step(x: number, y: number, z: number, tip: number, yaw: number): CFrame
	local hinge = CFrame.new(0, 0, if tip < 0 then -0.32 else 0.4)
	return CFrame.new(x, y, z) * CFrame.Angles(0, rad(yaw), 0) * hinge * CFrame.Angles(rad(tip), 0, 0) * hinge:Inverse()
end

function SkateRules.Solve(rig: Rig, r: Rider): Pose
	local v, links, board = r.v, rig.Links, rig.Board
	local function n(channel: string, k: number?): number
		return v[AT[channel] + (k or 0)]
	end
	local home = CFrame.new(board.At)
	local whirl = CFrame.Angles(0, r.Whirl, 0)
	-- a prancha: as rodas e, por cima delas, a lixa que tomba
	local pivot = CFrame.new(0, 0, n("Bv"))
	local wheels = whirl * CFrame.new(n("Bp"), n("Bp", 1), n("Bp", 2)) * pivot * turned(n("B"), n("B", 1), n("B", 2)) * pivot:Inverse()
	if r.Flip ~= 0 or r.Spin ~= 0 then
		wheels *= CFrame.new(0, CORE, 0) * CFrame.Angles(0, r.Spin, 0) * CFrame.Angles(0, 0, r.Flip) * CFrame.new(0, -CORE, 0)
	end
	local truck = CFrame.new(0, TRUCK, 0)
	local deck = wheels * truck * CFrame.Angles(0, 0, rad(n("Dk")) + math.clamp(r.Lean * 0.45, -0.16, 0.16)) * truck:Inverse()

	-- onde fica cada sola (fora da prancha, o passo é do tamanho da perna) e o quanto ela está plantada
	local feet: { [string]: CFrame } = {}
	local planted: { [string]: number } = {}
	for side, letter in { Right = "R", Left = "L" } do
		local x, y, z = n(letter .. "F"), n(letter .. "F", 1), n(letter .. "F", 2)
		local tip, yaw = n(letter .. "t"), n(letter .. "t", 1)
		local on = math.clamp(n(letter .. "o"), 0, 1)
		local free = whirl * step(x, y * rig.Leg, z * rig.Leg, tip, yaw)
		local held = deck * step(x, SkateRules.Top(board, z) + y, z, tip, yaw)
		feet[side] = home * (if on >= 0.999 then held elseif on <= 0.001 then free else CFrame.new(0, 1.6 * on * (1 - on), 0) * free:Lerp(held, on)) -- passa por cima da borda
		planted[side] = 1 - smooth(y / 0.35)
	end

	-- o corpo: tomba pelo chão, debaixo da prancha; se a perna não chega no pé plantado, é o quadril que desce
	local lean = CFrame.Angles(0, 0, r.Lean)
	local tall = board.Top + (n("P", 1) - board.Top) * rig.Leg
	local body = whirl * lean * CFrame.new(n("P"), tall, n("P", 2)) * turned(n("H"), n("H", 1), n("H", 2))
	local lower = home * body * CFrame.new(-rig.Hips)
	local drop = 0
	for side, sole in feet do
		local hip, ankle = lower * links[side .. "Hip"].C0.Position, sole * Vector3.new(0, rig.Sole, 0)
		local far = (hip.X - ankle.X) ^ 2 + (hip.Z - ankle.Z) ^ 2
		drop = math.max(drop, (hip.Y - ankle.Y - math.sqrt(math.max(0, rig.Reach * rig.Reach - far))) * planted[side])
	end
	lower = CFrame.new(0, -drop, 0) * lower
	local joints: { [string]: CFrame } = {}
	joints.Root = links.Root.C0:Inverse() * lower * links.Root.C1
	joints.Waist = turned(n("W"), n("W", 1), n("W", 2))
	joints.Neck = turned(n("N"), n("N", 1), n("N", 2))
	joints.RightShoulder, joints.RightElbow = arm(n("RS"), n("RS", 1), n("RS", 2)), CFrame.Angles(rad(n("RE")), 0, 0)
	joints.LeftShoulder, joints.LeftElbow = arm(n("LS"), n("LS", 1), n("LS", 2)), CFrame.Angles(rad(n("LE")), 0, 0)
	joints.RightWrist, joints.LeftWrist = CFrame.identity, CFrame.identity

	-- a mão na prancha
	local edge = home * deck * Vector3.new(EDGE.X, board.Top + EDGE.Y, EDGE.Z)
	local hand = edge
	if r.Grab > 0.01 then
		local upper = lower * links.Waist.C0 * joints.Waist * links.Waist.C1:Inverse()
		local shoulder = upper * links.RightShoulder.C0
		local up = links.RightShoulder.C1:Inverse() * links.RightElbow.C0.Position
		local low = links.RightElbow.C1:Inverse() * (links.RightWrist.C0 * links.RightWrist.C1:Inverse()).Position
		local a, b = ArmIK.Solve(up, low, shoulder:PointToObjectSpace(edge), 1)
		joints.RightShoulder, joints.RightElbow = joints.RightShoulder:Lerp(a, r.Grab), joints.RightElbow:Lerp(b, r.Grab)
		hand = (shoulder * joints.RightShoulder * CFrame.new(up) * joints.RightElbow * CFrame.new(low)).Position
	end

	-- as pernas: a sola vai ao lugar e o resto dobra
	local miss = 0
	for side, sole in feet do
		local sign = if side == "Right" then 1 else -1
		local ankle = sole * Vector3.new(0, rig.Sole, 0)
		local hip = lower * links[side .. "Hip"].C0
		local thigh = links[side .. "Hip"].C1:Inverse() * links[side .. "Knee"].C0.Position
		local shin = links[side .. "Knee"].C1:Inverse() * links[side .. "Ankle"].C0.Position
		local a, b = ArmIK.Leg(thigh, shin, hip:PointToObjectSpace(ankle), sign)
		joints[side .. "Hip"], joints[side .. "Knee"] = a, b
		joints[side .. "Ankle"] = (hip * a * b).Rotation:Inverse() * sole.Rotation
		if planted[side] > 0.99 then
			miss = math.max(miss, ((hip * a * CFrame.new(thigh) * b * CFrame.new(shin)).Position - ankle).Magnitude)
		end
	end
	return { Joints = joints, Wheels = home * wheels * home:Inverse(), Deck = home * deck * home:Inverse(), Feet = feet :: any, Hand = hand, Miss = miss }
end

return SkateRules
