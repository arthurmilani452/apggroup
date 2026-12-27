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

return A
