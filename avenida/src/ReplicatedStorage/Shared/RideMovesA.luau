--[[
	RideMovesA: o jeito de andar da BICICLETA do pão, do PATINETE remendado e do HOVERBOARD arraia (Config.Rides). Um Act por veículo; o contrato está no topo do
	RideMovesKit, e quem toca é o RideMoves. O carrinho de rolimã, o carrinho a jato e a capivara estão no RideMovesB.
]]

local Kit = require(script.Parent.RideMovesKit)

local smooth, hump, mix, turned, about, sole, over = Kit.Smooth, Kit.Hump, Kit.Mix, Kit.Turned, Kit.About, Kit.Sole, Kit.Over
local rad, sin, cos, max, abs = math.rad, math.sin, math.cos, math.max, math.abs
local TAU = 2 * math.pi

local A = {} :: { [string]: Kit.Act }

-- um giro inteiro no pulo (0 a 1 de r.Far): sai devagar, gira por igual e chega devagar
local FLIP = 0.24 -- o pedaço de cada ponta em que ele ganha e perde velocidade
local function whole(far: number): number
	local k = math.clamp((far - 0.04) / 0.9, 0, 1)
	local v = 1 / (1 - FLIP)
	if k < FLIP then
		return v * k * k / (2 * FLIP)
	elseif k > 1 - FLIP then
		return 1 - v * (1 - k) ^ 2 / (2 * FLIP)
	end
	return v * (k - FLIP / 2)
end

-- o que a pessoa faz parada, de vez em quando: quanto já foi (0 a 1), ou nil
local function nowAndThen(r: Kit.Rider, wait: number, again: number, long: number): number?
	if r.Idle < wait then
		return nil
	end
	local t = (r.Idle - wait) % again
	return if t < long then t / long else nil
end

-- o quanto do pulo já foi; caiu antes da hora: termina o giro depressa, sem pular
local function flown(r: Kit.Rider, dt: number)
	local own = r.own
	if r.Events.Pop then
		own.side = if r.Steer > 0.12 then 1 else -1 -- para que lado vira
	end
	own.far = if r.air then r.Far else Kit.Ease(own.far or 1, 1, 16, dt)
end

---------------------------------------------------------------------
-- A bicicleta do pão: pedala sentado, em pé na arrancada; no pulo abre as pernas e a bicicleta voa; na freada a traseira levanta e o pombo quase cai.
-- Parado: um pé no chão, olhando em volta, e de vez em quando o fom-fom, que assusta o pombo.
---------------------------------------------------------------------

do
	local SEAT = Vector3.new(0, 2.64, 0.6) -- o meio do quadril de quem está sentado no selim
	local STEER = Vector3.new(0, 1, 0.28).Unit -- o eixo do guidão
	local FRONT, REAR = Vector3.new(0, 0, -1.92), Vector3.new(0, 0, 1.72) -- onde cada roda encosta no chão
	local CORE = Vector3.new(0, 1.2, 0)
	local HORN = Vector3.new(-0.62, 3.46, -1.2) -- o fole vermelho da buzina
	local REST = -0.9 -- parado: o pedal esquerdo no alto, pronto para sair
	local WAIT, AGAIN, HONK = 2.6, 7.5, 0.9 -- buzina depois de tanto tempo parado, de tanto em tanto, por tanto tempo (s)

	local bike: Kit.Act = { Wheels = { RodaF = 0.72, RodaT = 0.98 }, Cadence = { 0.75, 1.9 }, Rest = REST } :: any

	function bike.Step(r, _, dt)
		local own = r.own
		local h = nowAndThen(r, WAIT, AGAIN, HONK)
		if h and not own.honk then
			r.Events.Horn = true
		end
		own.honk = h ~= nil
		-- em pé no pedal: na arrancada; volta a sentar devagar
		own.stand = Kit.Ease(own.stand or 0, if r.Go > 0.3 and r.Air < 0.3 then math.clamp(r.Pull * 2.2 - 0.12, 0, 1) else 0, 7, dt)
	end

	function bike.Pose(r, p)
		local go, air, skid, fast, pull = r.Go, r.Air, r.Skid, r.Fast, r.Pull
		local a, t = r.Phase, r.Clock
		local s = sin(a)
		local stop = (1 - go) * (1 - skid)
		local stand = r.own.stand or 0
		local fly = sin(math.pi * r.Far) * air
		local kick = air * hump(r.Far, 0.04, 0.26, 0.6, 0.9) -- as pernas abertas no ar
		local h = nowAndThen(r, WAIT, AGAIN, HONK)
		local fom = if h then hump(h, 0, 0.16, 0.8, 1) else 0
		local squeeze = if h then max(0, sin(h * TAU * 2)) * fom else 0

		-- a bicicleta: tomba na curva, ginga em pé no pedal, empina na arrancada, levanta a traseira na freada e o nariz no pulo
		local lean = CFrame.Angles(0, 0, r.Lean - rad(5) * stop - rad(7) * s * stand)
		local wheelie = about(REAR, CFrame.Angles(rad(15) * smooth(pull * 1.7 - 0.35) * go * (1 - air), 0, 0))
		local stoppie = about(FRONT, CFrame.Angles(-rad(17) * skid, rad(7) * skid, 0))
		local nose = about(CORE, CFrame.Angles(rad(mix(24, -15, r.Far)) * air, 0, rad(5) * fly))
		p.Base = lean * wheelie * stoppie * nose * CFrame.new(0, -0.05 * max(0, r.Squash), 0)

		local steer = r.Steer * 0.26 + rad(-11) * stop + rad(3.5) * s * stand - rad(24) * kick + rad(1.6) * sin(t * 2.3) * stop
		p.Turn.Guidao = CFrame.fromAxisAngle(STEER, steer)
		p.Turn.Pedivela = CFrame.Angles(-a, 0, 0)
		local tipD, tipE = rad(-6 - 12 * cos(a - 0.6)), rad(-6 + 12 * cos(a - 0.6)) -- a ponta do pé desce quando o pedal sobe
		p.Turn.PedalD, p.Turn.PedalE = CFrame.Angles(a + tipD, 0, 0), CFrame.Angles(a + tipE, 0, 0)
		-- as fitas: penduradas quando parado, voando com o vento, para cima no pulo
		local wind = smooth(r.Speed / 26)
		for i, l in { "A", "B", "C" } do
			local wave = sin(t * (9 + i) + i * 2.1) * (9 * wind + 2) + sin(t * 1.7 + i) * 3
			p.Turn["Fita" .. l] = CFrame.Angles(rad(mix(74 - 7 * i, 5 + 5 * i, wind) + wave - 46 * fly + 30 * max(0, r.Squash)), 0, 0)
		end
		-- o pombo de carona: balança com o pedal, tomba para dentro da curva, pula do susto e escorrega na freada
		local peck = max(0, sin(t * 1.9 + 1)) ^ 6 * (1 - fast) -- belisca o pão
		p.Turn.Pombo = CFrame.new(0, 0.05 * abs(s) * go + 0.5 * fly + 0.34 * squeeze + 0.1 * max(0, -r.Squash), -0.34 * skid)
			* turned(-10 * peck + 16 * fly - 15 * skid + 9 * max(0, r.Squash) + 14 * squeeze, 9 * sin(t * 0.8) * stop, -math.deg(r.Lean) * 0.45 + 4 * s * go)
		p:Set()

		-- o corpo: sentado, em pé no pedal ou com um pé no chão
		local dip = 0.24 * max(0, r.Squash)
		local seat = CFrame.new(SEAT + Vector3.new(0.05 * s, -dip * 0.5 + 0.03 * abs(s) * fast + 0.16 * fly, 0)) * turned(-7 - 9 * fast, 0, 3 * s)
		local tall = CFrame.new(-0.09 * s, 3.0 - dip, 0.12) * turned(-22, 5 * s, -4 * s)
		local ride = p:Of(nil, seat:Lerp(tall, max(stand, 0.55 * skid)))
		local still = CFrame.new(0.13, 2.13 + 0.012 * sin(t * 2.2), -0.04) * turned(-2, 0, -2)
		p.Hips = ride:Lerp(still, stop)
		local look = sin(t * 0.55) * hump((t * 0.0875) % 1, 0, 0.12, 0.7, 1) -- parado, olha a rua dos dois lados
		p.Waist = turned(mix(-10 - 9 * fast - 6 * stand + 12 * skid - 14 * max(0, r.Squash) + 6 * kick, -5, stop), 5 * s * go - 8 * fom, -3 * s * go)
		p.Neck = turned(mix(13 + 17 * fast + 20 * stand - 8 * skid + 12 * max(0, r.Squash) + 6 * kick, 4 - 5 * squeeze, stop), 17 * r.Steer + 30 * look * stop + 16 * fom, -math.deg(r.Lean) * 0.35)

		-- os pés: no pedal; um no chão quando parado; abertos no pulo
		local right = p:Point("PeD", sole(0.13, 0, 0.12))
		local left = p:Point("PeE", sole(-0.13, 0, 0.12))
		right = over(right, sole(0.86, 0, 0.12, 0, -10), smooth(stop), Vector3.new(0.34, 0.2, 0))
		p.Right = over(right, p:Of(nil, sole(1.74, 1.42, -0.42, 24, -24, 14)), kick)
		p.Left = over(left, p:Of(nil, sole(-1.74, 1.42, -0.42, 24, 24, -14)), kick)
		p.RightOn, p.LeftOn = 1 - smooth(kick * 6), 1 - smooth(kick * 6)
		p.RightKnee = 5 + 22 * max(0, -r.Steer) + 8 * stop
		p.LeftKnee = 5 + 22 * max(0, r.Steer) + 16 * stop

		-- as mãos: nos punhos; a esquerda vai à buzina
		p.RightHand = p:Point("MaoD", CFrame.new(0, 0.06, 0)).Position
		local bar = p:Point("MaoE", CFrame.new(0, 0.06, 0))
		p.LeftHand = over(bar, p:Of("Guidao", CFrame.new(HORN + Vector3.new(0, -0.05 * squeeze, 0))), fom, Vector3.new(0, 0.3, 0.1)).Position
		p.RightElbow, p.LeftElbow = Vector3.new(0.62, -0.9, 0.35), Vector3.new(0.62, -0.9, 0.35)
	end

	A.Bicicleta = bike
end

---------------------------------------------------------------------
-- O patinete remendado: três remadas e desliza, mais duas e desliza. No pulo a tábua dá a volta inteira no cano, por baixo dos pés; na freada, o pé no chinelo da
-- roda de trás. Parado: um pé no chão batendo de impaciência e, de vez em quando, o guidão dá a volta sozinho, com patinho e tudo.
---------------------------------------------------------------------

do
	local STEER = Vector3.new(0, 1, 0.19).Unit -- o eixo do guidão
	local REAR = Vector3.new(0, 0, 1.7) -- onde a roda de trás encosta no chão
	local CORE = Vector3.new(0, 0.9, 0)
	local DECK = 0.5 -- a tábua
	local FIRST, GLIDE, MORE = 3, 4, 2 -- remadas para arrancar; depois desliza tantas batidas, rema tantas
	local WAIT, AGAIN, SPIN = 3.2, 8, 0.85 -- a volta do guidão (s)

	local scooter: Kit.Act = { Wheels = { RodaF = 0.44, RodaT = 0.33 } } :: any

	-- o pé que rema: em que altura, em que lugar e com que ponta, em cada instante da remada (0 a 1)
	local LIFT = { { 0, 0.34 }, { 0.12, 0 }, { 0.5, 0 }, { 0.7, 0.98 }, { 0.87, 0.6 }, { 1, 0.34 } }
	local SWEEP = { { 0, -0.42 }, { 0.12, -0.24 }, { 0.5, 1.2 }, { 0.7, 2.05 }, { 0.87, 0.7 }, { 1, -0.42 } }
	local TIP = { { 0, 14 }, { 0.12, 4 }, { 0.3, -4 }, { 0.5, -38 }, { 0.7, -66 }, { 0.87, -18 }, { 1, 14 } }

	function scooter.Step(r, _, dt)
		local own = r.own
		flown(r, dt)
		local was = own.beat or 0
		own.beat = if r.moving then was + dt * mix(1.55, 2.15, r.Fast) * (1 - 0.9 * r.Air) else 0
		local n = math.floor(own.beat)
		local kicking = r.moving and not r.air and (n < FIRST or (n - FIRST) % (GLIDE + MORE) >= GLIDE)
		own.leg = Kit.Ease(own.leg or 0, if kicking then 1 else 0, if kicking then 15 else 10, dt)
		if kicking and was % 1 < 0.12 and own.beat % 1 >= 0.12 then
			r.Events.Push = true
		end
		own.wind = ((own.wind or 0) + dt * math.min(1.2 + r.Speed * 0.5, 15)) % TAU
		local w = nowAndThen(r, WAIT, AGAIN, SPIN)
		if w and not own.spin then
			r.Events.Spin = true
		end
		own.spin = w ~= nil
	end

	function scooter.Pose(r, p)
		local own, t = r.own, r.Clock
		local go, air, skid, fast, pull = r.Go, r.Air, r.Skid, r.Fast, r.Pull
		local stop = (1 - go) * (1 - skid)
		local low = max(0, r.Squash)
		local leg = if r.Still then 0 else smooth(own.leg or 0) * (1 - air) * (1 - skid) * (1 - stop)
		local beat = (own.beat or 0) % 1
		local press = hump(beat, 0.02, 0.2, 0.42, 0.66) * leg -- o peso no pé que empurra
		local fly = sin(math.pi * r.Far) * air
		local tuck = air * hump(r.Far, 0.02, 0.2, 0.72, 0.95)
		local w = nowAndThen(r, WAIT, AGAIN, SPIN)
		local free = if w then hump(w, 0, 0.14, 0.8, 1) else 0

		-- o patinete: tomba na curva, a frente sobe na arrancada e na freada, o nariz sobe e desce no pulo
		local lean = CFrame.Angles(0, 0, r.Lean * 0.95 + rad(4.5) * press - rad(6) * stop * (1 - free))
		local wheelie = about(REAR, CFrame.Angles(rad(13 * smooth(pull * 1.6 - 0.3) * go * (1 - air) + 7 * skid + 9 * free), 0, 0))
		local nose = about(CORE, CFrame.Angles(rad(mix(20, -12, r.Far)) * air, 0, 0))
		p.Base = lean * wheelie * nose * CFrame.new(0, -0.05 * low + 0.22 * fly, 0)

		local steer = r.Steer * 0.3 + rad(9) * stop * (1 - free) - rad(4) * press + rad(2) * sin(t * 2.1) * stop
		p.Turn.Guidao = CFrame.fromAxisAngle(STEER, steer)
		local whip = if r.Still or r.Turns == 0 then 0 else (own.side or -1) * TAU * r.Turns * whole(own.far or 1)
		p.Turn.Tabua = CFrame.fromAxisAngle(STEER, whip)
		p.Turn.Freio = CFrame.Angles(rad(9) * skid - rad(3) * abs(sin(t * 21)) * fast * go * (1 - air), 0, 0)
		p.Turn.RodaT = CFrame.Angles(0, rad(5) * sin(t * 11) * go, rad(4) * sin(t * 11 + 1) * go) * p.Turn.RodaT -- a de patins dança
		p.Turn.Catavento = CFrame.Angles(0, 0, if r.Still then 0 else own.wind or 0)
		local wind = smooth(r.Speed / 26)
		p.Turn.Ponta = turned(mix(58, 4, wind) + (13 * wind + 2) * sin(t * 13) - 40 * fly, 8 * wind * sin(t * 9 + 1), 0)
		-- o patinho amarrado: balança com a remada, olha em volta quando está parado e leva o susto no pouso
		p.Turn.Pato = turned(6 * press - 10 * smooth(pull * 1.6 - 0.3) * go + 13 * fly - 16 * low + 12 * skid + 2.5 * sin(t * 6) * go, 16 * sin(t * 0.9) * stop - 14 * r.Steer, 5 * sin(t * 3.1) * go)
		p:Set()
		-- as mãos ficam onde o punho está; na volta do guidão elas o soltam e ele passa por baixo
		p.RightHand, p.LeftHand = p:Point("MaoD", CFrame.new(0, 0.05, 0)).Position, p:Point("MaoE", CFrame.new(0, 0.1, 0)).Position
		p.RightGrip, p.LeftGrip = 1 - free, 1 - free
		p.RightElbow, p.LeftElbow = Vector3.new(0.75, -0.8, 0.3), Vector3.new(0.75, -0.8, 0.3)
		for _, arm in { p.RightArm, p.LeftArm } do
			arm[1], arm[2], arm[3], arm[4] = 98, 0, 30, 34
		end
		if w then
			p.Turn.Guidao = CFrame.fromAxisAngle(STEER, steer + TAU * smooth((w - 0.08) / 0.8))
			p:Set()
		end

		-- o corpo: em pé na tábua, um pé atrás do outro; agacha para remar
		local crouch = 0.17 + 0.1 * fast + 0.32 * low + 0.12 * abs(r.Steer) + 0.2 * tuck
		local ride = CFrame.new(0.03, DECK + Kit.LEG - crouch, 0.46 - 0.06 * fast) * turned(-5 - 4 * fast, -13, 0)
		local row = CFrame.new(0.15, DECK + Kit.LEG - 0.6 - 0.1 * press, 0.36 + 0.2 * press) * turned(-14 - 6 * press, mix(9, -9, smooth(beat * 1.6)), -5 * press)
		local hips = p:Of(nil, ride:Lerp(row, leg))
		local still = CFrame.new(0.3, Kit.LEG - 0.05 + 0.014 * sin(t * 2.2), 0.3) * turned(-1, -6, -4)
		local braked = p:Of(nil, CFrame.new(0.05, DECK + Kit.LEG - 0.42, 0.46) * turned(-3, -10, 0))
		p.Hips = hips:Lerp(still, stop):Lerp(braked, skid)
		p.Floor = mix(DECK, 0, stop)
		local look = sin(t * 0.6) * hump((t * 0.09) % 1, 0, 0.12, 0.7, 1) * stop
		p.Waist = turned(mix(-5 - 6 * fast - 7 * leg - 12 * low - 8 * tuck + 6 * skid, -3, stop), 12 - 6 * leg, 3 * press)
		p.Neck = turned(mix(12 + 12 * fast + 26 * leg + 9 * low + 12 * tuck - 4 * skid, 3 + 6 * free, stop), 16 * r.Steer + 32 * look, -math.deg(r.Lean) * 0.35)

		-- os pés: o da frente mora na tábua; o de trás desliza junto, rema, freia ou espera no chão
		local left = p:Point("PeE", sole(0, 0, 0, 0, 7))
		local right = p:Point("PeD", sole(0, 0, 0, 0, -16))
		local kick = sole(0.86, Kit.Key(LIFT, beat), Kit.Key(SWEEP, beat), Kit.Key(TIP, beat), -6)
		local touch = hump(beat, 0.05, 0.13, 0.46, 0.56)
		right = over(right, kick, leg, Vector3.new(0.12, 0.16, 0))
		local tap = max(0, sin(t * 9)) * hump((t * 0.21) % 1, 0.1, 0.14, 0.5, 0.54) * stop -- bate o pé de impaciência
		right = over(right, sole(1.05, 0, 0.42, 15 * tap, -16), smooth(stop), Vector3.new(0.2, 0.25, 0))
		right = over(right, p:Point("PeFreio", sole(0, 0, 0, -13, -8)), smooth(skid), Vector3.new(0.1, 0.35, 0))
		p.Right = over(right, p:Of(nil, sole(0.6, 1.34, 0.7, -18, -16)), tuck)
		p.Left = over(left, p:Of(nil, sole(-0.6, 1.34, 0.02, -8, 16)), tuck)
		local off = smooth(tuck * 6)
		p.RightOn, p.LeftOn = (1 - off) * mix(1, touch, smooth(leg * 5)) * (1 - 4 * skid * (1 - skid)), 1 - off
		p.RightKnee, p.LeftKnee = 6 + 8 * stop + 14 * tuck, 6 + 10 * leg + 14 * tuck
	end

	A.Patinete = scooter
end

---------------------------------------------------------------------
-- O hoverboard arraia: de lado, com os pés presos nos dois chinelos. A arraia bate as asas, sobe e desce como na água e mergulha a asa de dentro na curva.
-- No pulo ela fecha as asas em volta da pessoa e os dois dão um parafuso (aparece a cara da barriga); na freada vira de lado, com as asas de paraquedas.
-- Parado: flutua, a pessoa olha a rua e, de vez em quando, a arraia dá uma voltinha.
---------------------------------------------------------------------

do
	local TOP = 1.155 -- a sola do chinelo, de onde se pisa
	local CORE = Vector3.new(0, 0.86, 0) -- o meio da arraia
	local HEART = Vector3.new(0, 2.5, 0) -- em volta de onde os dois dão o parafuso
	local FRONT, BACK = -66, -94 -- para onde aponta cada pé (graus)
	local WAIT, AGAIN, TWIRL = 4, 9, 1.2 -- a voltinha: depois de tanto tempo parado, de tanto em tanto, por tanto tempo (s)

	local ray: Kit.Act = {} :: any

	function ray.Step(r, _, dt)
		local own = r.own
		own.flap = (own.flap or 0) + dt * (2.3 + 6 * max(0, r.Pull) + 1.4 * r.Fast)
		flown(r, dt)
		local w = nowAndThen(r, WAIT, AGAIN, TWIRL)
		if w and not own.twirl then
			r.Events.Twirl = true
		end
		own.twirl = w ~= nil
	end

	function ray.Pose(r, p)
		local own, t = r.own, r.Clock
		local go, air, skid, fast, pull, steer = r.Go, r.Air, r.Skid, r.Fast, r.Pull, r.Steer
		local stop = (1 - go) * (1 - skid)
		local flap = sin(own.flap or 0)
		local low, curl = max(0, r.Squash), air * hump(r.Far, 0.02, 0.24, 0.74, 0.97)
		local spin = if r.Still or r.Turns == 0 then 0 else (own.side or -1) * TAU * r.Turns * whole(own.far or 1)
		local w = nowAndThen(r, WAIT, AGAIN, TWIRL)
		local pirouette = if w then hump(w, 0, 0.2, 0.75, 1) else 0
		local push = max(0, pull) * go * (1 - air)

		-- a prancha: sobe quando as asas descem, empina na arrancada, mergulha na curva, amassa no pouso, vira de lado na freada
		local bob = 0.1 * sin((own.flap or 0) - 1.2) - 0.36 * r.Squash
		local dive = about(Vector3.new(0, 0.45, 0), CFrame.Angles(0, 0, r.Lean * 1.15))
		local tilt = about(CORE, CFrame.Angles(rad(19 * smooth(push * 1.7 - 0.2) + mix(13, -13, r.Far) * air + 2 * sin(t * 1.1)), 0, rad(2 * sin(t * 1.5) * (1 - fast))))
		local side = about(CORE, CFrame.Angles(rad(21) * skid, 0, 0) * CFrame.Angles(0, rad(72) * skid + (if w then TAU * smooth(w) else 0), 0))
		p.Base = about(HEART, CFrame.Angles(0, 0, spin)) * dive * side * tilt * CFrame.new(0, bob, 0)

		local up = 3 + flap * (10 - 6 * fast + 16 * push) + 20 * skid + 66 * curl - 30 * low + 12 * pirouette
		p.Turn.AsaD = CFrame.Angles(0, 0, rad(up + 10 * steer))
		p.Turn.AsaE = CFrame.Angles(0, 0, -rad(up - 10 * steer))
		local swim = sin(t * 3.1)
		p.Turn.Rabo = turned(-6 - 14 * curl + 10 * low + 5 * flap, 9 * swim * (1 - 0.5 * fast) - 20 * steer - 26 * pirouette, 0)
		p.Turn.Ponta = turned(-22 * fast - 10 * push, 13 * sin(t * 3.1 - 1.1) - 16 * steer - 24 * pirouette, 0)
		p:Set()

		-- o corpo: de lado, joelho dobrado; agacha na curva, no pouso e no parafuso
		local crouch = 0.24 + 0.14 * fast + 0.26 * abs(steer) + 0.52 * curl + 0.46 * low + 0.16 * skid + 0.16 * pirouette - 0.13 * stop + 0.03 * sin(t * 2.1)
		local face = 1 - 0.9 * skid -- na freada quem vira é a prancha: a pessoa já olha para a frente
		local hips = CFrame.new(-0.30 * crouch - 0.20 * steer, TOP + Kit.LEG - crouch, 0.04 - 0.22 * push + 0.16 * skid) * turned(-8 - 20 * crouch, -74, 3 * sin(t * 1.3))
		p.Hips = p:Of(nil, hips)
		p.Deck = p:Of(nil, CFrame.new(0, TOP, 0))
		local look = sin(t * 0.5) * hump((t * 0.08) % 1, 0, 0.12, 0.7, 1) * stop
		p.Waist = turned(-6 - 14 * crouch - 8 * push + 16 * skid, 26 * face + 10 * steer + 8 * look, 5 * steer)
		p.Neck = turned(10 + 22 * crouch - 8 * skid, 42 * face + 12 * steer + 26 * look, -6 * steer - math.deg(r.Lean) * 0.35)

		p.Right, p.Left = p:Point("PeD", sole(0, 0, 0, 0, BACK)), p:Point("PeE", sole(0, 0, 0, 0, FRONT))
		p.RightKnee, p.LeftKnee = 10 + 8 * crouch, 12 + 8 * crouch

		-- os braços de surfista: o da frente aponta o caminho, o de trás equilibra; na curva para a direita a mão de trás quase raspa o chão
		local toe, heel = max(0, -steer), max(0, steer)
		local sway = sin(t * 1.7)
		local wide = 1 - 0.55 * stop
		p.LeftArm[1], p.LeftArm[2], p.LeftArm[3], p.LeftArm[4] =
			20 + 14 * fast + 26 * push - 12 * toe + 100 * curl + 30 * pirouette, 0, (58 + 8 * sway + 16 * toe - 10 * heel + 26 * low) * wide + 34 * pirouette, 20 + 8 * stop - 6 * curl
		p.RightArm[1], p.RightArm[2], p.RightArm[3], p.RightArm[4] =
			-18 - 16 * fast * (1 - toe) + 52 * toe + 24 * skid + 30 * pirouette, 0, (56 - 8 * sway - 30 * toe + 22 * heel + 26 * low) * wide + 34 * pirouette, 24 + 6 * stop
		-- no parafuso, a mão de trás segura a asa que fechou na frente do peito
		p.RightHand = p:Of("AsaD", CFrame.new(2.04, 1.02, 0.5)).Position
		p.RightGrip = air * hump(r.Far, 0.06, 0.42, 0.62, 0.92)
		p.RightElbow = Vector3.new(0.7, -0.6, 0.4)
	end

	A.Hoverboard = ray
end

return A
