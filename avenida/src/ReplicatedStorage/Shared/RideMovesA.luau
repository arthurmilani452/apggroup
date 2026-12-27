--[[
	RideMovesA: o jeito de andar da BICICLETA do pão, do PATINETE remendado e do HOVERBOARD arraia (Config.Rides). Um Act por veículo; o contrato está no topo do
	RideMovesKit, e quem toca é o RideMoves. O carrinho de rolimã, o carrinho a jato e a capivara estão no RideMovesB.
]]

local Kit = require(script.Parent.RideMovesKit)

local smooth, hump, mix, turned, about, sole, over = Kit.Smooth, Kit.Hump, Kit.Mix, Kit.Turned, Kit.About, Kit.Sole, Kit.Over
local rad, sin, cos, max, abs = math.rad, math.sin, math.cos, math.max, math.abs
local TAU = 2 * math.pi

local A = {} :: { [string]: Kit.Act }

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

	-- quanto da buzinada já foi (0 a 1), ou nil
	local function honk(r: Kit.Rider): number?
		if r.Idle < WAIT then
			return nil
		end
		local t = (r.Idle - WAIT) % AGAIN
		return if t < HONK then t / HONK else nil
	end

	function bike.Step(r, _, dt)
		local own = r.own
		local h = honk(r)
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
		local h = honk(r)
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
	local FLIP = 0.24 -- o parafuso ganha e perde velocidade neste pedaço do pulo; no meio, a conta é reta

	local ray: Kit.Act = {} :: any

	local function twirl(r: Kit.Rider): number?
		if r.Idle < WAIT then
			return nil
		end
		local t = (r.Idle - WAIT) % AGAIN
		return if t < TWIRL then t / TWIRL else nil
	end

	-- 0 a 1: sai devagar, gira por igual e chega devagar
	local function roll(k: number): number
		k = math.clamp((k - 0.04) / 0.9, 0, 1)
		local v = 1 / (1 - FLIP)
		if k < FLIP then
			return v * k * k / (2 * FLIP)
		elseif k > 1 - FLIP then
			return 1 - v * (1 - k) ^ 2 / (2 * FLIP)
		end
		return v * (k - FLIP / 2)
	end

	function ray.Step(r, _, dt)
		local own = r.own
		own.flap = (own.flap or 0) + dt * (2.3 + 6 * max(0, r.Pull) + 1.4 * r.Fast)
		if r.Events.Pop then
			own.side = if r.Steer > 0.12 then 1 else -1 -- para que lado vira
		end
		own.far = if r.air then r.Far else Kit.Ease(own.far or 1, 1, 16, dt) -- caiu antes da hora: termina o giro depressa, sem pular
		local w = twirl(r)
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
		local spin = if r.Still or r.Turns == 0 then 0 else (own.side or -1) * TAU * r.Turns * roll(own.far or 1)
		local w = twirl(r)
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
