--[[
	RideMoves: as contas de andar nos VEÍCULOS DA CORRIDA (Config.Rides). Puro: só números, CFrame e Vector3 (o Lune testa com o @lune/roblox). Aqui fica o que é
	igual para todos: a velocidade, a curva, o pulo, a freada, a mola, subir nele, e a conta que dobra perna e braço até a sola e a palma chegarem no lugar de
	verdade (ArmIK), seja qual for o tamanho do boneco. O jeito de cada um (pedalar, remar, balançar...) mora no RideMovesA e no RideMovesB, um Act por veículo:
	o contrato está no topo do RideMovesKit. Quem usa: o RideFX (StarterPlayerScripts), a cada quadro, só na tela; e as fotos (tools/preview/veiculos).
	  • RideMoves.Has(id) -> boolean             existe o jeito de andar deste veículo?
	  • RideMoves.Wheels(id)                     as peças que rolam e o raio de cada uma
	  • RideMoves.New(id, semente?) -> Rider     a pessoa em cima dele
	  • RideMoves.Mount(rider)                   acabou de subir: o veículo vem de trás e a pessoa pula em cima
	  • RideMoves.Step(rider, input, dt, X)      anda dt segundos. input = { Speed (studs/s no chão), Turn (rad/s, + = esquerda), Rise (studs/s para cima),
	                                             Ground (pisando), Height? (até o chão), Gravity?, Still ("menos movimento") }; X = Config.FX.Rides.
	                                             Em rider.Events, o que aconteceu: Go (arrancou), Pop (pulou), Land (0 a 1,5), Brake (começou a frear) e os do jeito
	  • RideMoves.Rig(links, feet, sole) -> Rig  as medidas do corpo: links = os encaixes das juntas (BodyAnim.Links), feet = da raiz ao chão, sole = da
	                                             junta do tornozelo à sola
	  • RideMoves.Solve(rig, rider) -> Pose      { Joints = { [junta] = CFrame }, Moves = { [peça] = CFrame } e Base (as peças sem junta) = o quanto cada uma saiu do
	                                             lugar, visto da raiz (C0 novo = Moves[peça] * C0 de sempre), Feet = { Right, Left } = a sola, Hands = a palma,
	                                             Miss, HandMiss = o quanto faltou para o pé e a mão que têm de encostar }
	  • RideMoves.Leave(rig, u) -> Joints        desceu: o pulo batendo os calcanhares, enquanto o veículo se dobra (u = 0 a 1)
	  • RideMoves.Fold(u) -> (CFrame, tamanho)   o veículo se dobrando: pula girando e encolhe até caber no bolso (o CFrame é visto do chão onde ele estava)
	  • RideMoves.At(id, over) -> Rider          um instante montado à mão (as fotos e os testes): over = { Speed = 40, Lean = 0.3, Phase = 1... }
]]

local ArmIK = require(script.Parent.ArmIK)
local EscapeFxRules = require(script.Parent.EscapeFxRules)
local Kit = require(script.Parent.RideMovesKit)
local RideRules = require(script.Parent.RideRules)

local RideMoves = {}

export type Link = { C0: CFrame, C1: CFrame }
export type Rig = { Links: { [string]: Link }, Feet: number, Sole: number, Scale: number, Leg: number, Reach: number, Hips: Vector3 }
export type Pose = {
	Joints: { [string]: CFrame }, Moves: { [string]: CFrame }, Base: CFrame, Feet: { Right: CFrame, Left: CFrame }, Hands: { Right: Vector3?, Left: Vector3? },
	Miss: number, HandMiss: number,
}

local acts: { [string]: Kit.Act } = {}
for _, name in { "RideMovesA", "RideMovesB" } do
	local from = script.Parent:FindFirstChild(name)
	for id, act in (if from then require(from) else {}) :: any do
		acts[id] = act
	end
end

local ease, smooth, hump, mix, key = Kit.Ease, Kit.Smooth, Kit.Hump, Kit.Mix, Kit.Key
local SIDES = { Right = 1, Left = -1 }

function RideMoves.Has(id: string): boolean
	return acts[id] ~= nil and Kit.Shape(id) ~= nil
end

-- as peças que rolam no chão e o raio de cada uma
function RideMoves.Wheels(id: string): { [string]: number }
	return acts[id] and acts[id].Wheels or {}
end

function RideMoves.New(id: string, seed: number?): Kit.Rider
	local shape = Kit.Shape(id)
	assert(shape and acts[id], "RideMoves: falta o desenho ou o jeito de andar de " .. id)
	return {
		Id = id, Speed = 0, Fast = 0, Go = 0, Pull = 0, Lean = 0, Steer = 0, Phase = acts[id].Rest or 0, Air = 0, Far = 0, Fly = 0.6, Turns = 0,
		Squash = 0, Skid = 0, Brake = 0, Idle = 0, Up = 1, Clock = (seed or 0) % 97, Seed = (seed or 0) % 1, Still = false, Events = {}, own = {},
		Wheel = {}, moving = false, slow = 0, peak = 0, stop = 0, fall = 0, air = nil, brake = nil, spring = 0, plan = Kit.Plan(shape),
	}
end

function RideMoves.Mount(r: Kit.Rider)
	r.Up = 0
end

function RideMoves.At(id: string, over: { [string]: any }?): Kit.Rider
	local r = RideMoves.New(id) :: any
	r.Go = 1
	for name, value in over or {} do
		r[name] = value
	end
	return r
end

---------------------------------------------------------------------
-- O tempo passa
---------------------------------------------------------------------

function RideMoves.Step(r: Kit.Rider, input: Kit.Input, dt: number, X: any): Kit.Rider
	local act = acts[r.Id]
	local events = r.Events
	table.clear(events)
	dt = math.clamp(dt, 0, 0.3)
	local speed = if input.Speed == input.Speed then input.Speed else 0
	r.Still = input.Still == true
	if r.Still then -- "menos movimento": em cima dele, sem pedalar nem balançar
		r.Speed, r.slow, r.Fast, r.Go, r.Pull, r.Lean, r.Steer, r.Air, r.Far, r.Squash, r.Skid, r.Brake, r.Idle, r.Up = speed, speed, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1
		r.moving, r.air, r.brake, r.spring, r.Phase, r.Clock = speed > X.Move, nil, nil, 0, act.Rest or 0, 0
		return r
	end
	r.Clock += dt
	r.Speed = ease(r.Speed, speed, 10, dt)
	r.slow = ease(r.slow, r.Speed, 2.4, dt)
	r.peak = math.max(speed, r.peak - 40 * dt)
	r.Fast = math.clamp(r.Speed / X.Full, 0, 1)
	r.Pull = math.clamp((r.Speed - r.slow) / (X.Full * 0.5), -1, 1)
	if r.Up < 1 then
		r.Up = math.min(1, r.Up + dt / X.Mount)
	end

	-- parado ou andando; parou de repente: a freada
	if speed > X.Go and not r.moving then
		r.moving, r.brake, r.stop = true, nil, 0
		events.Go = input.Ground or nil
	elseif speed < X.Move and r.moving then
		r.stop += dt
		if r.stop > 0.04 then
			r.moving, r.Idle = false, 0
			if r.peak > X.BrakeFrom and input.Ground then
				r.brake, events.Brake = 0, true
			end
		end
	else
		r.stop = 0
	end
	r.Go = ease(r.Go, if r.moving then 1 else 0, if r.moving then 11 else 8, dt)
	r.Idle = if r.moving then 0 else r.Idle + dt
	if r.brake then
		r.brake += dt / X.BrakeTime
		r.Brake = math.min(1, r.brake)
		if r.brake >= 1 or r.air then
			r.brake = nil
		end
	end
	r.Skid = ease(r.Skid, if r.brake then hump(r.Brake, 0, 0.12, 0.5, 1) else 0, 22, dt)

	-- o pulo: quanto dele já foi, sabendo onde cai
	local gravity = input.Gravity or 196.2
	if not input.Ground then
		if not r.air then
			r.fall += dt
			if input.Rise > X.Jump or r.fall > 0.1 then
				local jumped = input.Rise > X.Jump
				r.air, r.Far = 0, 0
				r.Fly = if jumped then 2 * input.Rise / gravity else 0.6
				r.Turns = if jumped then math.clamp(math.floor(r.Fly / X.TrickTime), 1, 3) else 0
				if jumped then
					events.Pop = true
					r.spring -= X.Spring[4]
				end
			end
		else
			r.air += dt
			local left = r.Fly - r.air
			if input.Height and input.Rise < 0 then
				left = (input.Rise + math.sqrt(input.Rise * input.Rise + 2 * gravity * math.max(0, input.Height))) / gravity
			end
			r.Far = math.max(r.Far, if left <= 0 then 0.96 else math.min(0.96, r.air / (r.air + left)))
		end
	else
		r.fall = 0
		if r.air then
			events.Land = math.clamp(r.air / 0.5, 0.4, 1.5)
			r.spring += X.Spring[3] * events.Land
			r.air, r.Far = nil, 1
		end
	end
	r.Air = ease(r.Air, if r.air then 1 else 0, if r.air then 16 else 13, dt)

	-- a mola do pouso
	local bits = math.max(1, math.ceil(dt / 0.02))
	for _ = 1, bits do
		r.spring -= (X.Spring[1] * r.Squash + X.Spring[2] * r.spring) * dt / bits
		r.Squash = math.clamp(r.Squash + r.spring * dt / bits, -1, 1)
	end

	-- a curva
	local lean = if r.moving then EscapeFxRules.Lean(input.Turn, X) * (if r.air then 0.4 else 1) else 0
	r.Lean = ease(r.Lean, lean, X.Ease, dt)
	r.Steer = ease(r.Steer, lean / X.Lean, X.Ease * 1.5, dt)

	-- as pernas e as rodas: correr mais nunca vira um borrão
	local pace = act.Cadence or { 0.8, 1.6 }
	r.Phase += 2 * math.pi * mix(pace[1], pace[2], r.Fast) * r.Go * (1 - 0.8 * r.Air) * dt
	if act.Rest and r.Go < 0.7 then
		r.Phase += EscapeFxRules.YawTurn(r.Phase, act.Rest) * (1 - math.exp(-9 * (1 - r.Go) * dt))
	end
	for label, radius in act.Wheels or {} do
		r.Wheel[label] = ((r.Wheel[label] or 0) + math.min(r.Speed / radius, X.Spin) * (if r.brake then 0 else 1) * dt) % (2 * math.pi)
	end
	if act.Step then
		act.Step(r, input, dt)
	end
	return r
end

---------------------------------------------------------------------
-- Do instante às juntas
---------------------------------------------------------------------

RideMoves.Joints = {
	"Root", "Waist", "Neck", "RightShoulder", "RightElbow", "RightWrist", "LeftShoulder", "LeftElbow", "LeftWrist",
	"RightHip", "RightKnee", "RightAnkle", "LeftHip", "LeftKnee", "LeftAnkle",
}

function RideMoves.Rig(links: { [string]: Link }, feet: number, sole: number): Rig
	local right, left = links.RightHip.C0.Position, links.LeftHip.C0.Position
	local thigh = (links.RightHip.C1:Inverse() * links.RightKnee.C0.Position).Magnitude
	local shin = (links.RightKnee.C1:Inverse() * links.RightAnkle.C0.Position).Magnitude
	local scale = RideRules.Scale(feet)
	return { Links = links, Feet = feet, Sole = sole, Scale = scale, Leg = (thigh + shin + sole) / (Kit.LEG * scale), Reach = (thigh + shin) * 0.985, Hips = (right + left) / 2 }
end

-- subindo: o veículo vem de trás, a pessoa pula de perna aberta (pula-sela), ele passa por baixo e ela cai no lugar dela, com os braços para cima
local FROM: { [string]: CFrame } = { Right = CFrame.new(Kit.HIP, 0, 0), Left = CFrame.new(-Kit.HIP, 0, 0) }
local SLIDE = { { 0, 6 }, { 0.54, -0.3 }, { 0.72, 0.08 }, { 0.86, 0 } } -- quanto ele está para trás
local HOP = { { 0, 0.5 }, { 0.2, 0 }, { 0.34, 0.16 }, { 0.5, 0 } } -- chega quicando
local function mount(r: Kit.Rider, p: any): Vector3
	local u = r.Up
	local rise = smooth((u - 0.06) / 0.8)
	p.Hips = Kit.Over(CFrame.new(0, Kit.LEG - 0.5 * hump(u, 0, 0.07, 0.07, 0.2), 0), p.Hips, rise, Vector3.new(0, 1.35, 0))
	if p.Deck then
		p.Deck = CFrame.new():Lerp(p.Deck, rise)
	elseif p.Floor then
		p.Floor *= rise
	end
	local free = 1 - smooth((u - 0.56) / 0.36)
	local wave = hump(u, 0.03, 0.3, 0.5, 0.88)
	for side, sign in SIDES do
		local k = smooth((u - (if side == "Right" then 0.09 else 0.15)) / 0.72)
		p[side] = Kit.Over(FROM[side], p[side], k, Vector3.new(sign * 0.95, 1.5, 0))
		p[side .. "On"] = if k >= 1 then p[side .. "On"] else 0
		p[side .. "Grip"] *= 1 - free
		local arm = p[side .. "Arm"]
		arm[1], arm[2], arm[3], arm[4] = mix(arm[1], 128, wave), arm[2] * (1 - wave), mix(arm[3], 34, wave), mix(arm[4], 22, wave)
	end
	local settled = smooth((u - 0.4) / 0.6)
	p.Waist, p.Neck = CFrame.new():Lerp(p.Waist, settled), CFrame.new():Lerp(p.Neck, settled)
	return Vector3.new(0, key(HOP, u), key(SLIDE, u))
end

-- a perna: a sola vai ao lugar e o resto dobra; o joelho abre `out` graus para fora em volta da linha do quadril ao tornozelo. Devolve o quanto faltou
local function leg(rig: Rig, joints: { [string]: CFrame }, lower: CFrame, side: string, sole: CFrame, out: number): number
	local links, sign = rig.Links, SIDES[side]
	local ankle = sole * Vector3.new(0, rig.Sole, 0)
	local hip = lower * links[side .. "Hip"].C0
	local thigh = links[side .. "Hip"].C1:Inverse() * links[side .. "Knee"].C0.Position
	local shin = links[side .. "Knee"].C1:Inverse() * links[side .. "Ankle"].C0.Position
	local goal = hip:PointToObjectSpace(ankle)
	local a, b = ArmIK.Leg(thigh, shin, goal, sign)
	if out ~= 0 and goal.Magnitude > 0.05 then
		a = CFrame.fromAxisAngle(goal.Unit, math.rad(out) * sign) * a
	end
	joints[side .. "Hip"], joints[side .. "Knee"] = a, b
	joints[side .. "Ankle"] = (hip * a * b).Rotation:Inverse() * sole.Rotation
	return ((hip * a * CFrame.new(thigh) * b * CFrame.new(shin)).Position - ankle).Magnitude
end

function RideMoves.Solve(rig: Rig, r: Kit.Rider): Pose
	local act, p = acts[r.Id], r.plan
	local links, k = rig.Links, rig.Scale
	Kit.Clear(p)
	for label in act.Wheels or {} do
		p.Turn[label] = CFrame.Angles(-(r.Wheel[label] or 0), 0, 0)
	end
	act.Pose(r, p)
	local away = if r.Up < 1 then mount(r, p) else Vector3.new()

	-- do desenho para a pessoa: o chão embaixo dela, tudo do tamanho dela
	local home = CFrame.new(0, -rig.Feet, 0)
	local function real(cf: CFrame): CFrame
		return home * (cf.Rotation + cf.Position * k)
	end
	local moves: { [string]: CFrame } = {}
	local up = home * CFrame.new(away * k)
	local back = home:Inverse()
	for j, label in p.rig.names do
		local cf = p.rig.frames[j] * CFrame.new(-p.rig.at[j])
		moves[label] = up * (cf.Rotation + cf.Position * k) * back
	end
	local base = up * (p.Base.Rotation + p.Base.Position * k) * back

	-- o quadril: em pé, na altura da perna dela; se a perna não chega no pé que tem de encostar, é ele que desce
	local hips = p.Hips
	if p.Deck then
		hips += p.Deck.UpVector * (p.Deck:PointToObjectSpace(hips.Position).Y * (rig.Leg - 1))
	elseif p.Floor then
		hips += Vector3.new(0, (hips.Position.Y - p.Floor) * (rig.Leg - 1), 0)
	end
	local lower = real(hips) * CFrame.new(-rig.Hips)
	local feet = { Right = real(p.Right), Left = real(p.Left) }
	local down = 0
	for side in SIDES do
		local hip, ankle = lower * links[side .. "Hip"].C0.Position, (feet :: any)[side] * Vector3.new(0, rig.Sole, 0)
		local far = (hip.X - ankle.X) ^ 2 + (hip.Z - ankle.Z) ^ 2
		down = math.max(down, (hip.Y - ankle.Y - math.sqrt(math.max(0, rig.Reach * rig.Reach - far))) * p[side .. "On"])
	end
	lower = CFrame.new(0, -down, 0) * lower

	local joints: { [string]: CFrame } = {}
	joints.Root = links.Root.C0:Inverse() * lower * links.Root.C1
	joints.Waist, joints.Neck = p.Waist, p.Neck
	joints.RightWrist, joints.LeftWrist = CFrame.identity, CFrame.identity
	local upper = lower * links.Waist.C0 * joints.Waist * links.Waist.C1:Inverse()

	local miss, handMiss = 0, 0
	local hands: { [string]: Vector3? } = {}
	for side, sign in SIDES do
		local short = leg(rig, joints, lower, side, (feet :: any)[side], p[side .. "Knee"])
		if p[side .. "On"] > 0.99 then
			miss = math.max(miss, short)
		end

		-- o braço: solto, ou com a palma no guidão
		local f = p[side .. "Arm"]
		local s = CFrame.Angles(math.rad(f[1]), 0, 0) * CFrame.Angles(0, 0, math.rad(f[3]) * sign) * CFrame.Angles(0, math.rad(f[2]) * sign, 0)
		local e = CFrame.Angles(math.rad(f[4]), 0, 0)
		local palm = p[side .. "Hand"]
		local grip = if palm then math.clamp(p[side .. "Grip"], 0, 1) else 0
		if palm and grip > 0.001 then
			local shoulder = upper * links[side .. "Shoulder"].C0
			local top = links[side .. "Shoulder"].C1:Inverse() * links[side .. "Elbow"].C0.Position
			local low = links[side .. "Elbow"].C1:Inverse() * (links[side .. "Wrist"].C0 * links[side .. "Wrist"].C1:Inverse()).Position
			local target = home * (palm * k)
			local point = p[side .. "Elbow"]
			local sa, eb = ArmIK.Solve(top, low, shoulder:PointToObjectSpace(target), sign, if point then Vector3.new(point.X * sign, point.Y, point.Z) else nil)
			s, e = s:Lerp(sa, grip), e:Lerp(eb, grip)
			local at = (shoulder * s * CFrame.new(top) * e * CFrame.new(low)).Position
			hands[side] = at
			if grip > 0.99 then
				handMiss = math.max(handMiss, (at - target).Magnitude)
			end
		end
		joints[side .. "Shoulder"], joints[side .. "Elbow"] = s, e
	end
	return { Joints = joints, Moves = moves, Base = base, Feet = feet, Hands = hands :: any, Miss = miss, HandMiss = handMiss }
end

---------------------------------------------------------------------
-- Descer
---------------------------------------------------------------------

function RideMoves.Leave(rig: Rig, u: number): { [string]: CFrame }
	local links, k = rig.Links, rig.Scale
	local fly, click = hump(u, 0.1, 0.42, 0.5, 0.82), hump(u, 0.24, 0.42, 0.52, 0.7)
	local dip = hump(u, 0, 0.1, 0.1, 0.24) * 0.7 + hump(u, 0.74, 0.86, 0.86, 1)
	local joints: { [string]: CFrame } = {}
	-- o quadril: sobe, e agacha na saída e na chegada
	local rest = links.Root.C0 * links.Root.C1:Inverse()
	local lower = CFrame.new(rest * rig.Hips + Vector3.new(0, (1.55 * fly - 0.42 * dip) * k, 0)) * Kit.Turned(-9 * dip, 0, 7 * click) * CFrame.new(-rig.Hips)
	joints.Root = links.Root.C0:Inverse() * lower * links.Root.C1
	joints.Waist, joints.Neck = Kit.Turned(-12 * dip + 5 * fly, 0, -4 * click), Kit.Turned(10 * dip + 4 * fly, 0, -5 * click)
	for side, sign in SIDES do
		-- os pés: no chão; lá em cima os calcanhares batem embaixo dele, com os joelhos para fora
		local ground = CFrame.new(sign * Kit.HIP * k, -rig.Feet + 1.35 * fly * k, 0)
		local heels = CFrame.new(sign * 0.13 * k, -rig.Feet + (1.55 * fly + 0.78) * k, 0.12 * k) * Kit.Sole(0, 0, 0, -24, -58 * sign)
		leg(rig, joints, lower, side, ground:Lerp(heels, click), 58 * click)
		joints[side .. "Shoulder"] = CFrame.Angles(math.rad(8 + 26 * dip + 128 * fly), 0, 0) * CFrame.Angles(0, 0, math.rad(6 + 34 * fly) * sign)
		joints[side .. "Elbow"] = CFrame.Angles(math.rad(14 + 24 * dip), 0, 0)
		joints[side .. "Wrist"] = CFrame.identity
	end
	return joints
end

function RideMoves.Fold(u: number): (CFrame, number)
	local small = smooth((u - 0.2) / 0.8)
	return CFrame.new(0, 2.3 * hump(u, 0.02, 0.5, 0.56, 1.2), 0) * CFrame.Angles(0, 3 * math.pi * small * small, 0),
		(1 - 0.94 * small) * (1 + 0.14 * hump(u, 0, 0.12, 0.12, 0.3))
end

return RideMoves
