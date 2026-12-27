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

-- segurando com as duas mãos: se um ombro ficou longe demais da mão, o corpo todo é puxado para ela
local function hang(p: Kit.Plan)
	for _ = 1, 4 do
		for name, s in SIDES do
			local way = (p :: any)[name .. "Hand"] - shoulder(p, s)
			if way.Magnitude > ARM then
				p.Hips += way.Unit * (way.Magnitude - ARM)
			end
		end
	end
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

---------------------------------------------------------------------
-- O carrinho de supermercado a jato: sai empurrando na corrida, pula no estribo e o extintor dispara. Vai em pé, balançando de um lado para o outro; de tanto em
-- tanto (e em todo pulo) o jato dá um arranco e a pessoa voa esticada atrás dele, batendo as pernas. Na curva põe a perna de dentro para fora; freia com o
-- calcanhar no chão. Parado, embala o carrinho e sobe no estribo para empinar. A melancia e a panela dela sofrem com tudo.
---------------------------------------------------------------------

do
	local LEG = Kit.LEG
	local DECK = 0.86 -- a altura do estribo
	local FRONT, REAR = Vector3.new(0, 0, -2.3), Vector3.new(0, 0, 0.02) -- onde as rodas encostam no chão
	local SIDE = 1.16 -- do meio a cada roda de trás
	local CORE = Vector3.new(0, 1.6, -0.6)
	local LAUNCH = 0.75 -- a corrida empurrando (s)
	local EVERY, LONG = 4.6, 1.5 -- na reta: de tanto em tanto tempo ele voa atrás do carrinho, por tanto tempo (s)
	local WAIT, AGAIN, PLAY = 2.4, 6.2, 2.2 -- parado: sobe no estribo e empina depois de tanto tempo, de tanto em tanto, por tanto tempo (s)

	local jet: Kit.Act = { Wheels = { RodaT = 0.36, RodaD = 0.3, RodaE = 0.3 }, Cadence = { 1.9, 2.5 }, Rest = 0.9 } :: any

	function jet.Step(r, _, dt)
		local own = r.own
		if r.Events.Go then
			own.time = 0
		end
		own.time = (own.time or 0) + dt
		local on = r.moving and (own.time > LAUNCH or r.air ~= nil)
		if on and not own.lit then
			r.Events.Jet = true -- o extintor dispara: o estouro sai do ponto Jato
		end
		own.lit = on
		own.on = Kit.Ease(own.on or 0, if on then 1 else 0, if on then 8 else 9, dt)
		own.jet = Kit.Ease(own.jet or 0, if on then 1 else 0, if on then 9 else 4, dt) -- a força da fumaça (0 a 1), para quem desenha a tela
		local straight = on and own.time > LAUNCH + 0.6 and r.Fast > 0.45 and abs(r.Steer) < 0.2
		local burst = (own.time - LAUNCH + (r.Seed - 0.5) * 1.2) % EVERY > EVERY - LONG
		local lifted = if r.air then r.Far < 0.54 else straight and burst
		own.flag = Kit.Ease(own.flag or 0, if lifted then 1 else 0, if lifted and r.air then 9 elseif r.air then 7 else 5.5, dt)
		own.wob = ((own.wob or 0) + (3 + 30 * r.Fast) * dt) % TAU -- a rodinha bamba
		local step = half(r.Phase)
		if own.on < 0.4 and r.Go > 0.5 and step ~= own.step then
			r.Events.Step = true
		end
		own.step = step
	end

	function jet.Pose(r, p)
		local go, air, skid, fast, pull = r.Go, r.Air, r.Skid, r.Fast, r.Pull
		local own, t, a = r.own, r.Clock, r.Phase
		local on = if r.Still or own.on == nil then go else smooth(own.on)
		local flag = if r.Still then 0 else smooth(own.flag or 0)
		local stop = (1 - go) * (1 - skid)
		local steer, wide = r.Steer * go, abs(r.Steer) * go
		local squash = max(0, r.Squash)
		local arc = sin(math.pi * r.Far) * air
		local shake = go * (0.3 + 0.7 * fast) * (1 - air) * (sin(t * 43) + sin(t * 57 + 1.3)) / 2
		local tip = 0 -- parado: sobe e empina
		if r.Idle > WAIT and not r.Still then
			local h = (r.Idle - WAIT) % AGAIN / PLAY
			tip = if h < 1 then hump(h, 0, 0.28, 0.62, 1) else 0
		end
		local up = max(on, smooth(tip * 1.6)) -- em cima do estribo
		local run = go * (1 - on)
		local weave = if r.Still then 0 else sin(a / 2) * on * go * max(0, 1 - 1.3 * wide) * (1 - air) * (1 - 0.7 * flag)
		local pump = if r.Still then 0 else (0.5 - 0.5 * cos(a)) * on * go * (1 - air) * (1 - flag)
		local rock = sin(t * 1.7) * stop * (1 - tip) -- parado: embala o carrinho

		-- o carrinho: levanta as rodas de dentro da curva e derrapa; empina no arranco do jato, parado e no pulo; levanta a traseira na freada
		local roll = about(Vector3.new(if steer > 0 then SIDE else -SIDE, 0, 0), CFrame.Angles(0, 0, -rad(9) * steer * (1 - air)))
		local slide = about(FRONT, CFrame.Angles(0, rad(13 * steer - 3 * weave), 0))
		local wheelie = about(REAR, CFrame.Angles(rad(15 * tip + (11 * smooth(pull * 1.7 - 0.35) * on + 5 * flag * (1 - air)) * (1 - air)), 0, 0))
		local dive = about(FRONT, CFrame.Angles(-rad(9) * skid, 0, 0))
		local nose = about(CORE, CFrame.Angles(rad(mix(24, -17, r.Far)) * air, rad(16) * arc * (if r.Seed > 0.5 then 1 else -1), 0))
		p.Base = slide * roll * wheelie * dive * nose * CFrame.new(0.04 * weave, 0.02 * shake - 0.06 * squash, 0.16 * rock - 0.1 * abs(sin(a)) * run) * CFrame.Angles(0, 0, rad(2.2 * weave + 0.7 * shake))

		-- as rodinhas da frente giram no pino: a esquerda obedece, a direita é bamba e às vezes dá a volta inteira
		local w = own.wob or 0
		local spin = if go > 0.5 and not r.Still then TAU * smooth(((t + r.Seed * 5) % 5) / 0.5) else 0
		p.Turn.GarfoE = CFrame.Angles(0, rad(26 * steer + 5 * weave + 3 * shake), 0)
		p.Turn.GarfoD = CFrame.Angles(0, rad(26 * steer + 34 * sin(w) * go + 12 * sin(t * 1.1) * stop) + spin, 0) * CFrame.Angles(0, 0, rad(9) * sin(w + 1) * go)
		p.Turn.Extintor = CFrame.new(0, 0, 0.05 * abs(sin(t * 31)) * (own.jet or 0)) * turned(1.4 * shake, 2 * sin(t * 37) * (own.jet or 0) * go, 5 * sin(t * 29) * (own.jet or 0) * go)
		-- a melancia olha para onde vai, deita para dentro da curva e pula do lugar; a panela voa mais alto e, na freada, cai nos olhos
		local calm = stop * sin(t * 0.7)
		p.Turn.Melancia = CFrame.new(0, 0.6 * arc + 0.05 * abs(shake) + 0.12 * max(0, -r.Squash), -0.12 * skid)
			* turned(9 * pull - 17 * skid + 6 * arc + 7 * tip - 5 * squash + 1.6 * shake, 13 * steer + 20 * calm + 7 * weave, 15 * steer + 5 * weave + 2 * shake)
		p.Turn.Panela = CFrame.new(0, 0.95 * arc + 0.05 * abs(sin(t * 26)) * go * fast * (1 - air) + 0.06 * tip, -0.12 * skid) * turned(-24 * skid + 20 * arc + 5 * pull + 3 * shake, 60 * arc, 6 * steer - 9 * weave + 12 * arc)
		p.Turn.Compras = CFrame.new(0, 0.32 * arc + 0.04 * abs(shake), 0) * turned(7 * pull - 9 * skid + 3 * shake + 4 * rock, 0, 7 * steer + 4 * weave + 2 * shake)
		p:Set()

		-- o corpo: correndo atrás, em pé no estribo ou esticado no vento
		local bounce = abs(sin(a)) * run
		local ground = CFrame.new(0.1 * sin(t * 0.85) * stop, LEG - 0.07 * stop - 0.2 * run + 0.13 * bounce - 0.55 * skid, 1.72 + 0.4 * run + 0.42 * skid + 0.1 * rock)
			* turned(-3 * stop - 15 * run + 3 * skid, 7 * sin(a) * run, 3 * sin(t * 0.85) * stop + 3 * cos(a) * run)
		local low = 0.22 + 0.2 * fast + 0.2 * pump + 0.42 * squash + 0.25 * wide -- o quanto agacha
		local riding = p:Of(nil, CFrame.new(-0.42 * steer - 0.17 * weave, DECK + LEG - low, 1.02 + 0.45 * low + 0.35 * tip) * turned(-9 + 14 * tip - 8 * fast, -6 * steer, 15 * steer + 7 * weave))
		local wave = sin(t * 9)
		local flown = p:Of(nil, CFrame.new(-0.1 * steer + 0.12 * sin(t * 4.3), 3.42 + 0.12 * wave + 0.75 * arc, 3.62) * turned(-84 - 5 * wave + 26 * arc, 0, 7 * sin(t * 4.3)))
		p.Hips = over(over(ground, riding, up, Vector3.new(0, 0.3, 0)), flown, flag)
		local back = -17 * stop * (1 - tip) - 30 * run + (-16 - 10 * fast + 5 * pump) * on * go + 12 * tip - 12 * skid - 12 * squash
		p.Waist = turned(mix(back, 9 + 7 * sin(t * 9 - 0.8), flag) + 0.8 * shake, mix(9 * steer - 9 * sin(a) * run + 6 * weave, 0, flag), mix(17 * steer + 9 * weave, 0, flag))
		local look = sin(t * 0.55) * hump((t * 0.0875) % 1, 0, 0.12, 0.7, 1) * stop * (1 - tip)
		p.Neck = turned(mix(-0.7 * back + 6 * run + 5 * fast * on - 4 * tip, 56, flag), 12 * steer + 30 * look - 5 * weave, mix(-15 * steer - 9 * weave, 0, flag))

		-- as mãos nunca largam o punho: o corpo vai aonde elas deixam
		p.RightHand, p.LeftHand = p:Point("MaoD").Position, p:Point("MaoE").Position
		hang(p)
		p.Floor = mix(mix(0, DECK, up), p.Hips.Position.Y, flag)

		-- os pés: no chão, no estribo, para fora na curva, ou batendo no ar
		for name, s in SIDES do
			local f = a + (if s > 0 then 0 else math.pi)
			local stride = sole(s * (0.52 + 0.14 * stop), 0.5 * max(0, -sin(f)) * run, 1.78 + 0.3 * run - 0.74 * cos(f) * run - 0.16 * s * stop, 26 * cos(f) * run, -5 * s * stop)
			local heel = sole(s * 0.72, 0, 1.36, 34, -8 * s)
			local floor = over(stride, heel, skid)
			local deck = p:Of(nil, sole(s * 0.58, DECK, 0.68, 0, -7 * s))
			local out = smooth((-s * steer - 0.2) / 0.7) * (1 - air) * (1 - flag) * on
			local side = p:Of("Chao", sole(s * 1.8, 0.3, 0.75, 16, -24 * s, 10 * s))
			local kick = p.Hips * about(Vector3.new(Kit.HIP * s, 0, 0), CFrame.Angles(rad(-4 + 20 * flag * sin(t * 15 + (if s > 0 then 0 else math.pi))), 0, 0)) * CFrame.new((Kit.HIP + 0.08) * s, -LEG + 0.12, 0)
			p[name] = over(over(over(floor, deck, up, Vector3.new(0, 0.35, 0.1)), side, out, Vector3.new(0, 0.25, 0)), kick, flag)
			p[name .. "On"] = (1 - smooth(flag * 6)) * (1 - smooth(out * 6)) * mix(1, smooth(0.5 + 2.5 * sin(f)), run)
			p[name .. "Knee"] = 6 + 10 * pump + 8 * tip + 14 * wide
			p[name .. "Elbow"] = Vector3.new(0.9, -0.5 + 0.7 * flag, 0.3)
		end
	end

	B.Carrinho = jet
end

---------------------------------------------------------------------
-- A capivara, o prêmio dos sonhos. Galopa de verdade: as patas de trás empurram, ela voa esticada, cai nas da frente e se encolhe, e o lombo sobe e desce; a
-- pessoa vai de jóquei, em pé no estribo, e de tanto em tanto levanta o braço, de rodeio. Os óculos dela descem para os olhos na arrancada e voltam para a testa
-- quando ela para. No pulo ela estica tudo; freia sentando. Parada, ganha carinho na cabeça e bate a pata de trás, contente. A tangerina quase cai, e nunca cai.
---------------------------------------------------------------------

do
	local SEAT = Vector3.new(0, 3.62, 0.34) -- o meio dos quadris de quem está na sela
	local CORE, REAR = Vector3.new(0, 1.9, 0.2), Vector3.new(0, 0.2, 1.5) -- em volta do que ela galopa, e do que ela empina
	local LENS = 58 -- o quanto os óculos descem da testa para os olhos (graus)
	local DUTY = 0.3 -- a parte do galope em que cada pata fica no chão
	local WAIT, AGAIN, PLAY = 2, 6.4, 2.8 -- parado: o carinho começa depois de tanto tempo, de tanto em tanto, por tanto tempo (s)
	local YEE, WAVE = 6, 1.9 -- na reta: de tanto em tanto, o braço de rodeio, por tanto tempo (s)
	-- cada pata: para que lado o joelho dobra (1 = para trás), quando ela toca o chão no galope (0 a 1), até onde ela vai para a frente e para trás, quanto sobe na
	-- volta e quanto sobra para trás depois do empurrão
	local PAWS = {
		{ Name = "TE", Bend = 1, At = 0, Reach = 0.95, Push = 0.9, High = 0.62, Kick = 0.5 },
		{ Name = "TD", Bend = 1, At = 0.09, Reach = 0.95, Push = 0.9, High = 0.62, Kick = 0.5 },
		{ Name = "FE", Bend = -1, At = 0.46, Reach = 1, Push = 0.7, High = 0.85, Kick = 0 },
		{ Name = "FD", Bend = -1, At = 0.6, Reach = 1, Push = 0.7, High = 0.85, Kick = 0 },
	}

	local capy: Kit.Act = { Cadence = { 1.7, 2.9 } } :: any

	-- o ângulo de um osso que pende: 0 = reto para baixo, + = para trás
	local function swing(v: Vector3): number
		return math.atan2(v.Z, -v.Y)
	end

	-- os ossos de cada pata, tirados do desenho
	local bones: { [string]: any } = {}
	local function bone(p, name: string): any
		local b = bones[name]
		if not b then
			local hip = p.rig.at[table.find(p.rig.names, "Perna" .. name)]
			local knee = p.rig.at[table.find(p.rig.names, "Pata" .. name)]
			local front = string.sub(name, 1, 1) == "F"
			local bent = if front then 0.06 else -0.1 -- parada, o joelho já fica um dedo para o lado em que ele dobra
			local foot = Vector3.new(hip.X, 0, knee.Z + bent)
			local up, down = Vector3.new(0, knee.Y - hip.Y, knee.Z - hip.Z), Vector3.new(0, -knee.Y, bent)
			-- Toe e Heel: do meio da sola até a ponta dos dedos e até o calcanhar
			b = { Hip = hip, Sole = foot, Long = up.Magnitude, Short = down.Magnitude, Top = swing(up), Low = swing(down), Toe = 0.68, Heel = if front then 0.24 else 0.4 }
			bones[name] = b
		end
		return b
	end

	-- dobra uma pata para a sola chegar em `goal` (visto do chão). floor: 1 = tem chão embaixo, e a sola inclinada rola no calcanhar ou nos dedos, sem furar;
	-- plant: 1 = parada, a perna fica como no desenho e o corpo respira por cima dela (a coxa entra um fio de cabelo no lombo)
	local function reach(p, name: string, bend: number, goal: Vector3, floor: number, plant: number)
		local b = bone(p, name)
		local tilt = math.asin(math.clamp(p.Base.LookVector.Y, -1, 1))
		local top, low, lift = 0, 0, 0
		for _ = 1, 6 do
			local at = p.Base:PointToObjectSpace(goal + Vector3.new(0, lift, 0)) - b.Hip
			at = Vector3.new(0, at.Y, at.Z)
			local far = math.clamp(at.Magnitude, abs(b.Long - b.Short) + 0.15, b.Long + b.Short - 0.01)
			local open = math.acos(math.clamp((b.Long ^ 2 + far ^ 2 - b.Short ^ 2) / (2 * b.Long * far), -1, 1))
			top = swing(at) + bend * open
			low = swing(at.Unit * far - Vector3.new(0, -cos(top), sin(top)) * b.Long)
			local up = sin(b.Low - low + tilt) -- + = os dedos no alto
			lift += 0.7 * (floor * max(0, (if up > 0 then b.Heel * up else -b.Toe * up) - goal.Y) - lift)
		end
		local thigh, shin = CFrame.Angles(b.Top - top, 0, 0), CFrame.Angles(b.Low - low - b.Top + top, 0, 0)
		if plant > 0 then
			local hip = CFrame.new(b.Hip)
			thigh, shin = thigh:Lerp((p.Base * hip):Inverse() * hip, plant), shin:Lerp(CFrame.new(), plant)
		end
		p.Turn["Perna" .. name], p.Turn["Pata" .. name] = thigh, shin
	end

	-- onde está a sola de uma pata no galope: para trás (+) e altura
	local function stride(paw: any, k: number): (number, number)
		local u = (k - paw.At) % 1
		if u < DUTY then
			return mix(-paw.Reach, paw.Push, u / DUTY), 0
		end
		local v = (u - DUTY) / (1 - DUTY)
		return mix(paw.Push, -paw.Reach, smooth(v)) + paw.Kick * hump(v, 0, 0.18, 0.2, 0.6), paw.High * sin(math.pi * v)
	end

	function capy.Step(r, _, dt)
		local own = r.own
		if r.Events.Go then
			own.time = 0
		end
		own.time = (own.time or 9) + dt
		own.lens = Kit.Ease(own.lens or 0, if r.moving or r.air then 1 else 0, if r.moving then 7 else 5, dt)
		local yee = r.air ~= nil or r.Fast > 0.4 and abs(r.Steer) < 0.25 and (r.Clock + r.Seed * YEE) % YEE < WAVE
		own.yee = Kit.Ease(own.yee or 0, if yee and not r.brake then 1 else 0, 6.5, dt)
		-- cada batida do galope levanta poeira: as patas de trás, depois as da frente
		local beat = math.floor(r.Phase / math.pi + 1)
		if beat ~= own.beat and r.Go > 0.5 and not r.air then
			r.Events.Step = true
		end
		own.beat = beat
	end

	function capy.Pose(r, p)
		local go, air, skid, fast, pull = r.Go, r.Air, r.Skid, r.Fast, r.Pull
		local own, t = r.own, r.Clock
		local k = if r.Still then 0.36 else r.Phase / TAU % 1
		local stop = (1 - go) * (1 - skid)
		local steer = r.Steer * go
		local squash = max(0, r.Squash)
		local fly = sin(math.pi * r.Far) * air
		local gal = go * (1 - air) * (1 - 0.9 * skid) * (0.6 + 0.4 * fast) -- a força do galope
		local rear = if r.Still then 0 else hump(own.time or 9, 0, 0.2, 0.26, 0.62) * (1 - air) -- empina na arrancada, com as patas da frente no ar
		local wave = sin(TAU * (k - 0.05)) * gal * (1 - rear) -- + = a frente no alto (empurrando), - = a garupa no alto
		local bob = cos(2 * TAU * (k - 0.42)) * gal
		local calm = if r.Still then 0 else stop
		local yee = if r.Still then 0 else smooth(own.yee or 0)
		local lens = if r.Still or own.lens == nil then go else smooth(own.lens)
		local pat, tap = 0, 0 -- o carinho, e a pata de trás batendo de contente
		if r.Idle > WAIT and not r.Still then
			local h = (r.Idle - WAIT) % AGAIN / PLAY
			if h < 1 then
				pat, tap = hump(h, 0, 0.2, 0.82, 1), hump(h, 0.3, 0.38, 0.78, 0.84)
			end
		end
		local breath = sin(t * 2.3) * calm

		-- montar: ela chega abaixada, passa por baixo da pessoa de cabeça baixa e levanta com ela em cima
		local low = 1 - smooth((r.Up - 0.62) / 0.38)
		local late = if r.Up < 1 then 2.3 * hump(r.Up, 0.05, 0.36, 0.44, 0.8) else 0

		-- o corpo
		local pitch = 10 * wave + mix(20, -17, r.Far) * air + 0.5 * breath
		local slide = about(Vector3.new(0, 0, -1.2), CFrame.Angles(0, rad(9 * steer + 9 * skid), 0))
		p.Base = CFrame.new(0, 0, late) * slide * CFrame.Angles(0, 0, rad(12 * steer + 1.1 * sin(t * 0.9) * calm))
			* CFrame.new(0, 0.2 * bob - 0.24 * gal - 0.3 * squash - 0.46 * skid - 1.02 * low + 0.02 * breath, -0.14 * sin(TAU * (k - 0.3)) * gal)
			* about(REAR, CFrame.Angles(rad(30 * rear + 19 * skid), 0, 0))
			* about(CORE, CFrame.Angles(rad(pitch), 0, 0))

		-- as patas: no galope, no chão, esticadas no pulo e plantadas para a frente na freada
		local plant = calm * max(0, 1 - 8 * low)
		for _, paw in PAWS do
			local b = bone(p, paw.Name)
			local front, left = paw.Bend < 0, b.Hip.X < 0
			local z, y = stride(paw, k)
			z, y = z * go, y * go
			local beat = if front or left then 0 else tap -- a pata que bate
			y += 0.34 * beat * abs(sin(t * 15))
			local goal = b.Sole + Vector3.new(0, y, z)
			goal = goal:Lerp(b.Sole + Vector3.new(0, 0, if front then -0.95 else -1.05), skid)
			local loose = p.Base * (if front then Vector3.new(b.Hip.X, mix(1.35, 0.5, smooth(r.Far)), -2.6) else Vector3.new(b.Hip.X, mix(0.6, 1.25, smooth(r.Far * 2)), mix(3.15, 2.5, smooth(r.Far * 2 - 1))))
			goal = goal:Lerp(loose, air)
			if front then -- empinada: uma pata mais alta que a outra, dando tchau
				goal = goal:Lerp(p.Base * Vector3.new(b.Hip.X, 1.05 + 0.3 * sin(t * 17 + (if left then 0 else math.pi)), -2.15), rear)
			end
			reach(p, paw.Name, paw.Bend, goal, 1 - air, plant * (1 - beat))
		end

		-- a cabeça fica quase parada enquanto o corpo galopa; olha para dentro da curva, abaixa na corrida e sobe na freada
		local look = sin(t * 0.55) * hump((t * 0.0875) % 1, 0, 0.12, 0.7, 1) * calm * (1 - pat)
		local chew = sin(t * 9) * hump((t * 0.21) % 1, 0, 0.1, 0.5, 0.6) * calm
		p.Turn.Cabeca = turned(-0.62 * pitch - 20 * rear + 6 * sin(TAU * (k - 0.32)) * gal - 7 * fast * go + 14 * skid - 12 * squash - 30 * low + 1.5 * chew + 8 * pat,
			13 * steer + 17 * look - 8 * skid, -7 * steer + 2.5 * chew + 7 * pat * sin(t * 3))
		local wind = smooth(r.Speed / 26)
		p.Turn.Orelhas = CFrame.Angles(rad(20 * wind + 15 * sin(2 * TAU * (k - 0.1)) * gal - 34 * fly + 20 * squash - 16 * skid + 16 * pat + 22 * hump((t * 0.31) % 1, 0.6, 0.62, 0.63, 0.68) * calm), 0, 0)
		p.Turn.Oculos = CFrame.new(0, 0.02 * wave, 0) * CFrame.Angles(rad(-LENS * lens), 0, 0)
		p.Turn.Tangerina = CFrame.new(0, 0.2 * gal * max(0, sin(2 * TAU * (k - 0.36))) + 0.85 * fly + 0.2 * max(0, -r.Squash), 0.05 * wave)
			* turned(7 * sin(2 * TAU * (k - 0.2)) * gal - 14 * skid + 5 * pull, 150 * smooth(r.Far) * air, 9 * steer + 5 * sin(TAU * k) * gal + 3 * sin(t * 1.4) * calm)
		p.Turn.Fita = CFrame.Angles(0, rad(15 * sin(t * 12) * wind + 13 * sin(t * 7) * tap + 5 * sin(t * 1.6) * calm), 0)
			* CFrame.Angles(rad(mix(70, 6, wind) + 12 * sin(t * 12 + 1.4) * wind - 34 * fly + 26 * max(0, wave)), 0, rad(20 * sin(t * 9) * wind))
		p:Set()

		-- a pessoa: de jóquei no galope (o quadril quase não sai do lugar, quem sobe e desce é a capivara), sentada quando para
		local seat = CFrame.new(0, 0, -late)
		local lift = 0.17 * gal - 0.15 * bob + 0.13 * max(0, sin(TAU * (k - 0.36))) * gal + 0.24 * fly - 0.12 * squash + 0.1 * rear
		local pelvis = -0.55 * (pitch * (1 - air) + 30 * rear) - 14 * fast * go - 8 * skid + 9 * fly - 6 * pat
		p.Hips = seat * p:Of(nil, CFrame.new(SEAT + Vector3.new(-0.14 * steer, lift, 0.06 * gal * sin(TAU * k) - 0.16 * rear - 0.1 * skid - 0.12 * pat)) * turned(pelvis, 0, 4 * steer))
		local back = (-8 - 17 * fast) * go + 5 * sin(TAU * (k - 0.25)) * gal - 9 * rear + 13 * skid - 11 * squash - 3 * calm - 17 * pat + 7 * fly + 1.2 * breath
		p.Waist = turned(back, 7 * steer - 13 * yee - 8 * pat, 10 * steer + 3 * sin(TAU * k) * gal)
		p.Neck = turned(-0.72 * (pelvis + back) + 3 * sin(TAU * (k - 0.4)) * gal + 8 * fly + 4 * calm, 12 * steer + 28 * look + 9 * yee, -11 * steer - 4 * sin(TAU * k) * gal - 5 * pat)

		for name, s in SIDES do
			local d = if s > 0 then "D" else "E"
			p[name] = seat * p:Point("Pe" .. d, turned(11 + 10 * skid - 6 * fly, -14 * s, 0))
			p[name .. "Knee"] = 30 + 7 * sin(TAU * (k - 0.2)) * gal + 14 * max(0, s * -steer)
			p[name .. "Elbow"] = Vector3.new(0.8, -0.75, 0.35)
		end

		-- a rédea: o laço vira no freio, na boca dela, e a ponta vai para o colo da pessoa; as mãos acompanham a cabeça
		local rein = table.find(p.rig.names, "Redeas") :: number
		local hook = p.rig.frames[rein]
		local rest = p.shape.Points.MaoD.At
		local from = Vector3.new(0, rest[2], rest[3]) - p.rig.at[rein]
		local goal = Vector3.new(-0.12 * steer, 4.06 + lift + 0.1 * sin(TAU * (k - 0.1)) * gal + 0.3 * skid + 0.15 * rear, -0.5 - 0.35 * fast * go + 0.6 * skid - 0.3 * pat)
		local way = hook:PointToObjectSpace(p:Of(nil, CFrame.new(goal)).Position)
		local axis = from:Cross(way)
		p.Turn.Redeas = if axis.Magnitude < 1e-4 then CFrame.new() else CFrame.fromAxisAngle(axis.Unit, math.acos(math.clamp(from.Unit:Dot(way.Unit), -1, 1)))
		p:Set()
		local rub = seat * p:Of("Cabeca", CFrame.new(0.36 + 0.1 * sin(t * 8), 4.72 + 0.06 * cos(t * 16), -1.42 + 0.12 * cos(t * 8))).Position
		p.LeftHand = seat * p:Point("MaoE").Position
		p.RightHand = (seat * p:Point("MaoD").Position):Lerp(rub, pat)
		hang(p)
		p.RightGrip = 1 - smooth(yee * 1.6)
		p.RightArm[1], p.RightArm[2], p.RightArm[3], p.RightArm[4] = mix(30, 152 + 15 * sin(t * 10), yee), 0, mix(10, 24 + 15 * cos(t * 10), yee), mix(40, 34 + 14 * sin(t * 10 + 0.8), yee)
	end

	B.Capivara = capy
end

return B
