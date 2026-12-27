--[[
	RideMovesB: o jeito de andar do CARRINHO DE ROLIMÃ, do CARRINHO A JATO e da CAPIVARA (Config.Rides). Um Act por veículo; o contrato está no topo do
	RideMovesKit, e quem toca é o RideMoves. A bicicleta, o patinete e o hoverboard estão no RideMovesA.
]]

local Kit = require(script.Parent.RideMovesKit)

local smooth, hump, mix, turned, about, sole, over = Kit.Smooth, Kit.Hump, Kit.Mix, Kit.Turned, Kit.About, Kit.Sole, Kit.Over
local rad, sin, cos, max, abs = math.rad, math.sin, math.cos, math.max, math.abs
local TAU = 2 * math.pi

local B = {} :: { [string]: Kit.Act }

local SIDES = { Right = 1, Left = -1 }
local ARM = 1.69 -- até onde a palma vai, do ombro (o boneco padrão)

-- o ombro deste lado, com o quadril e a cintura como estão agora
local function shoulder(p: Kit.Plan, s: number): Vector3
	return (p.Hips * CFrame.new(0, 0.4005, 0) * p.Waist * CFrame.new(0.9716 * s, 1.4465, 0)).Position
end

-- em que meia volta do ciclo das pernas ele está: mudou, é um passo novo
local function half(phase: number): number
	return math.floor(phase / math.pi) % 2
end

---------------------------------------------------------------------
-- O carrinho de rolimã: sentado no chão. Sai correndo com os pés no asfalto, põe os pés no eixo e vai deitado para trás, tremendo todo; na curva as rodas de
-- dentro saem do chão e ele se joga para o outro lado; no pulo voa do banco; freia no chinelo. Parado, finge que dirige.
---------------------------------------------------------------------

do
	local SEAT = Vector3.new(0, 1.2, 0.1) -- o meio dos quadris de quem está na almofada
	local FRONT, REAR = Vector3.new(0, 0, -1.8), Vector3.new(0, 0, 1.2) -- onde as rodas encostam no chão
	local SIDE = 1.4 -- do meio a cada roda
	local CORE = Vector3.new(0, 1, 0)
	local STEER = 17 -- o quanto o eixo vira (graus)
	local LEVER = 65 -- o quanto a alavanca do freio anda (graus)
	local LAUNCH = 0.72 -- a corridinha da saída (s)
	local WAIT, AGAIN, PLAY = 2.2, 6.5, 1.9 -- parado: finge que dirige depois de tanto tempo, de tanto em tanto, por tanto tempo (s)
	local CHEER, SHOUT = 7, 1.3 -- andando: de tanto em tanto, um braço para cima (s)
	local PEG = CFrame.Angles(rad(70), 0, 0) -- a sola em pé no apoio do eixo

	local cart: Kit.Act = { Wheels = { RodaF = 0.4, RodaT = 0.52 }, Cadence = { 1.7, 2.5 }, Rest = 0.9 } :: any

	function cart.Step(r, _, dt)
		local own = r.own
		if r.Events.Go then
			own.time = 0
		end
		own.time = (own.time or 0) + dt
		local up = if r.moving then own.time > LAUNCH or r.air ~= nil else r.brake ~= nil and (own.up or 0) > 0.3
		own.up = Kit.Ease(own.up or 0, if up then 1 else 0, if up then 9 else 7, dt)
		own.spin = ((own.spin or 0) + (0.9 + 13 * smooth(r.Speed / 34)) * dt) % TAU -- o cata-vento
		-- um braço para cima: em todo pulo e, na reta, de tanto em tanto
		local cheer = r.air ~= nil or r.Fast > 0.35 and up and abs(r.Steer) < 0.25 and (r.Clock + r.Seed * CHEER) % CHEER < SHOUT
		own.cheer = Kit.Ease(own.cheer or 0, if cheer and not r.brake then 1 else 0, 9, dt)
		local step = half(r.Phase)
		if own.up < 0.5 and r.Go > 0.5 and step ~= own.step then
			r.Events.Step = true -- cada empurrão do pé levanta poeira
		end
		own.step = step
	end

	-- vira a corda para o pegador ficar o mais perto que ela e o braço deixam de `goal` (visto do carrinho), sem esticar nenhum dos dois; devolve onde ele ficou.
	-- held: 1 = a mão está nele, 0 = largou
	local function rope(p, side: string, goal: Vector3, held: number): Vector3
		local label = "Corda" .. side
		local j = table.find(p.rig.names, label) :: number
		local hook = p.rig.frames[j]
		local at = p.shape.Points["Mao" .. side].At
		local from = Vector3.new(at[1], at[2], at[3]) - p.rig.at[j]
		local long, start = from.Magnitude, hook.Position
		local to = start + (p:Of(nil, CFrame.new(goal)).Position - start).Unit * long
		local arm = shoulder(p, if side == "D" then 1 else -1)
		local far = arm - start
		if held > 0 and (to - arm).Magnitude > ARM then -- o lugar mais perto dali na roda em que a ponta da corda e a ponta do braço se encontram
			local axis = far.Unit
			local along = math.min(long, (far.Magnitude ^ 2 + long * long - ARM * ARM) / (2 * far.Magnitude))
			local off = to - start
			off -= axis * off:Dot(axis)
			local both = axis * along + (if off.Magnitude > 1e-3 then off.Unit * math.sqrt(long * long - along * along) else Vector3.zero)
			to = start + (to - start):Lerp(both, held).Unit * long
		end
		local way = hook:PointToObjectSpace(to)
		local axis = from:Cross(way)
		p.Turn[label] = if axis.Magnitude < 1e-4 then CFrame.new() else CFrame.fromAxisAngle(axis.Unit, math.acos(math.clamp(from.Unit:Dot(way.Unit), -1, 1)))
		return to
	end

	function cart.Pose(r, p)
		local go, air, skid, fast, pull = r.Go, r.Air, r.Skid, r.Fast, r.Pull
		local own, t, a = r.own, r.Clock, r.Phase
		local up = if r.Still or own.up == nil then go else smooth(own.up)
		local stop = (1 - go) * (1 - skid)
		local run = go * (1 - up) -- a corridinha com os pés no chão
		local steer, wide = r.Steer * go, abs(r.Steer) * go
		local fly = sin(math.pi * r.Far) * air
		local kick = air * hump(r.Far, 0.05, 0.3, 0.6, 0.92) -- as pernas para o alto
		local shake = go * (0.35 + 0.65 * fast) * (1 - air) * (sin(t * 47) + sin(t * 61 + 1.3)) / 2 -- rolimã no asfalto treme tudo
		local play, wheel = 0, 0
		if r.Idle > WAIT and not r.Still then
			local h = (r.Idle - WAIT) % AGAIN / PLAY
			if h < 1 then
				play = hump(h, 0, 0.15, 0.8, 1)
				wheel = sin(h * TAU * 2.5) * play
			end
		end
		local shout = if r.Still then 0 else own.cheer or 0
		-- na reta ele nunca fica quieto: vai corrigindo a direção, um pé e uma mão de cada vez, e o corpo todo vai junto
		local weave = if r.Still then 0 else sin(a / 2) * up * go * max(0, 1 - 1.3 * wide) * (1 - air) * (1 - skid)

		-- o carrinho: as rodas de dentro da curva levantam e a traseira escorrega; empina na arrancada; na freada, cavalo de pau
		local roll = about(Vector3.new(if steer > 0 then SIDE else -SIDE, 0, 0), CFrame.Angles(0, 0, -rad(11) * steer * (1 - air)))
			* CFrame.new(0.05 * weave, 0, 0)
		local slide = about(FRONT, CFrame.Angles(0, rad(10 * steer + 24 * skid - 2.5 * weave), 0))
		local wheelie = about(REAR, CFrame.Angles(rad(8) * smooth(pull * 1.7 - 0.35) * go * (1 - air), 0, 0))
		local dive = about(FRONT, CFrame.Angles(-rad(5) * skid, 0, 0))
		local nose = about(CORE, CFrame.Angles(rad(mix(20, -15, r.Far)) * air, if r.Turns > 1 then TAU * smooth((r.Far - 0.08) / 0.8) else 0, rad(6) * fly))
		p.Base = slide * roll * wheelie * dive * nose * CFrame.new(0, 0.02 * shake - 0.05 * max(0, r.Squash), -0.12 * abs(sin(a)) * run)

		p.Turn.Eixo = CFrame.Angles(0, rad(STEER * steer * (1 - 0.5 * air) + 14 * wheel + 9 * weave + 4 * sin(a) * run - 9 * skid + 0.8 * shake), 0)
		p.Turn.Freio = CFrame.Angles(rad(LEVER * skid), 0, 0)
		-- a haste fica para trás de tudo o que o carrinho faz; a bandeirinha pende parada e bate no vento; o cata-vento gira com a velocidade
		local wind = smooth(r.Speed / 24)
		p.Turn.Haste = CFrame.Angles(rad(13 * pull + 1.6 * sin(t * 1.9) - 9 * r.Squash + 1.5 * shake), 0, rad(1.8 * sin(t * 1.3 + 1) - 11 * steer - 5 * wheel - 4 * weave))
		p.Turn.Bandeira = CFrame.Angles(0, rad(sin(t * 12) * 13 * wind + sin(t * 1.7) * 6), 0) * CFrame.Angles(rad(mix(64, 7, wind) - 34 * fly), 0, 0)
		p.Turn.BandeiraP = CFrame.Angles(0, rad(sin(t * 12 - 1.5) * 24 * wind + sin(t * 1.7 - 1) * 9), 0) * CFrame.Angles(rad(mix(14, 3, wind)), 0, 0)
		p.Turn.CataVento = CFrame.Angles(0, 0, own.spin or 0)
		-- o porquinho: treme, tomba na curva, sai voando no pulo e mergulha na freada
		p.Turn.Porco = CFrame.new(0, 0.03 * abs(shake) + 0.42 * fly + 0.1 * max(0, -r.Squash), -0.1 * skid)
			* turned(10 * fly - 16 * skid - 8 * max(0, r.Squash) + 2 * shake + 4 * pull, 7 * sin(t * 0.8) * stop + 12 * wheel + 8 * weave, 11 * steer + 3 * shake)
		p:Set()

		-- o corpo: em pé de guerra na saída, deitado para trás depois; sempre para o lado de dentro da curva
		local pelvis = mix(3, 17 + 7 * fast, up) - 2 * run
		p.Hips = p:Of(nil, CFrame.new(SEAT + Vector3.new(-0.16 * steer - 0.07 * weave, 0.46 * fly + 0.012 * shake + 0.06 * abs(sin(a)) * run - 0.07 * max(0, r.Squash) + 0.07 * abs(wheel), 0.1 * run - 0.1 * skid))
			* turned(pelvis, 0, 4 * steer + 4 * wheel + 3 * weave))
		local back = (12 + 13 * fast - 15 * wide) * up - 23 * run + 8 * skid - 16 * max(0, r.Squash) - 14 * kick - 3 * stop - 7 * play + 1.4 * sin(t * 2.1) * stop
		p.Waist = turned(back + 1.2 * shake, 15 * steer + 11 * sin(a) * run - 12 * skid + 9 * weave, 19 * steer + 9 * wheel - 5 * sin(a) * run + 7 * weave)
		local look = sin(t * 0.55) * hump((t * 0.0875) % 1, 0, 0.12, 0.7, 1) * stop * (1 - play)
		p.Neck = turned(-0.82 * (pelvis + back) + 3 + 11 * run + 12 * kick + 7 * abs(wheel) - 2 * shake, 14 * steer + 28 * look - 10 * skid - 8 * sin(a) * run - 7 * weave, -15 * steer - 6 * wheel - 9 * weave)

		-- os pés: no chão (parado e na corridinha), depois no eixo; para o alto no pulo
		for name, s in SIDES do
			local d = if s > 0 then "D" else "E"
			local f = a + (if s > 0 then 0 else math.pi)
			local tap = if s > 0 then max(0, sin(t * 6)) * hump((t * 0.13) % 1, 0.1, 0.2, 0.55, 0.65) * stop else 0
			local ground = sole(s * 0.82, 0.36 * max(0, -sin(f)) * run, -0.88 - 0.4 * cos(f) * run, 24 * cos(f) * run + 13 * tap, -6 * s)
			local peg = p:Point("Pe" .. d, PEG)
			local foot = over(ground, peg, up, Vector3.new(0.12 * s, 0.3, 0.1))
			p[name] = over(foot, p:Of(nil, sole(s * 1.25, 2.3, -1.2, 62, -16 * s, 8 * s)), kick)
			p[name .. "On"] = 1 - smooth(kick * 6)
			p[name .. "Knee"] = 7 + 6 * stop + 15 * max(0, -steer * s)
			p[name .. "Elbow"] = Vector3.new(0.75, -0.75, 0.3)
		end

		-- as mãos: nos pegadores da corda, que puxam junto com o eixo; a direita larga a corda e puxa a alavanca na freada; às vezes a esquerda comemora
		for _, s in SIDES do
			local d = if s > 0 then "D" else "E"
			local rest = p.shape.Points["Mao" .. d].At
			local goal = Vector3.new(rest[1], rest[2], rest[3])
				+ Vector3.new(0, 0.28 * run + 0.5 * kick + 0.12 * stop, -s * (0.35 * steer + 0.36 * wheel + 0.24 * weave - 0.2 * sin(a) * run) + 0.2 * run + 0.15 * stop)
			local free = if s > 0 then smooth(skid * 1.4) else shout
			local grip = rope(p, d, goal:Lerp(Vector3.new(s * 1.2, 1.35, -0.3), free), 1 - free)
			if s > 0 then
				p.RightHand = grip:Lerp(p:Point("Alavanca").Position, free)
			else
				p.LeftHand = grip
				p.LeftGrip = 1 - smooth(shout * 1.6)
				p.LeftArm[1], p.LeftArm[2], p.LeftArm[3], p.LeftArm[4] = mix(30, 158 + 8 * sin(t * 15), shout), 0, mix(10, 22, shout), mix(40, 24 + 20 * sin(t * 15 + 0.8), shout)
			end
		end
		p:Set()
	end

	B.Rolima = cart
end

return B
