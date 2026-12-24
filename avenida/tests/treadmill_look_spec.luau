--[[
	A cara da esteira por nível e a corrida na tela (Shared/TreadmillLook, Config.Treadmill.Stages e Config.FX.Treadmill): uma esteira
	nova a cada 5 ou 6 níveis, uma luz a cada nível, as setas que rolam e para que lado conta como correr.
]]
return function(t: any)
	local T = { test = function(_, run)
		run()
	end, eq = t.eq, ok = t.check, near = function(a, b, eps)
		t.check(math.abs(a - b) <= eps, a .. " perto de " .. b)
	end }
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Look = t.require("ReplicatedStorage/Shared/TreadmillLook")
	local S = Config.Treadmill.Stages
	local FX = Config.FX.Treadmill
	local belt = Config.PlotLook.Treadmill.Belt

	T.test("treadmill look: 15 esteiras, a primeira no nível 0 e a última no máximo", function()
		T.eq(#S, 15)
		T.eq(S[1].Level, 0)
		T.eq(S[#S].Level, Config.Treadmill.MaxLevel)
		for i = 2, #S do
			local gap = S[i].Level - S[i - 1].Level
			T.ok(gap >= 5 and gap <= FX.Lamps, "uma esteira nova a cada 5 ou 6 níveis, e luz para cada nível entre elas")
		end
		for i, row in S do
			T.eq(#row.Color, 3)
			T.eq(#row.Belt, 3)
			T.eq(Look.Model(i), "Esteira" .. i)
		end
	end)

	T.test("treadmill look: cada nível muda alguma coisa (a esteira ou mais uma luz)", function()
		for level = 1, Config.Treadmill.MaxLevel do
			local stage, before = Look.Stage(level), Look.Stage(level - 1)
			if stage == before then
				T.eq(Look.Lit(level), Look.Lit(level - 1) + 1)
			else
				T.eq(stage, before + 1)
				T.eq(level, S[stage].Level)
			end
		end
		T.eq(Look.Stage(-3), 1)
		T.eq(Look.Stage(0 / 0), 1)
		T.eq(Look.Stage(999), #S)
		T.eq(Look.Lit(Config.Treadmill.MaxLevel), FX.Lamps)
		T.eq(Look.Lit(0), 0)
	end)

	T.test("treadmill look: a próxima esteira é a meta que aparece na tela", function()
		local stage, level = Look.Next(0)
		T.eq(stage, 2)
		T.eq(level, S[2].Level)
		stage, level = Look.Next(S[2].Level)
		T.eq(stage, 3)
		T.eq(level, S[3].Level)
		T.eq((Look.Next(Config.Treadmill.MaxLevel)), nil)
	end)

	T.test("treadmill look: as luzes ficam em cima dos trilhos, fora de onde se pisa no meio", function()
		local lamps = Look.Lamps()
		T.eq(#lamps, FX.Lamps * 2)
		for _, lamp in lamps do
			T.ok(lamp.x > belt.X0 and lamp.x < belt.X1, "dentro da lona no comprimento")
			T.ok(math.abs(lamp.z) > belt.Half - 0.5 and math.abs(lamp.z) < belt.Half, "na beirada da lona, em todas as esteiras")
			T.ok(lamp.y > belt.Top, "por cima")
		end
		T.ok(lamps[1].x > lamps[#lamps].x, "acende de trás para o painel")
	end)

	T.test("treadmill look: as setas rolam para trás, não saem da lona e somem nas pontas", function()
		local a, b = Look.Arrows(0), Look.Arrows(0.5)
		T.eq(#a, FX.Arrows)
		T.near(b[2].x - a[2].x, 0.5, 1e-6)
		for shift = 0, 40, 0.37 do
			for _, arrow in Look.Arrows(shift) do
				T.ok(arrow.x >= belt.X0 and arrow.x <= belt.X1, "seta fora da lona")
				T.ok(arrow.alpha >= FX.ArrowAlpha and arrow.alpha <= 1, "transparência " .. arrow.alpha)
			end
		end
		T.near(Look.Arrows(0)[1].alpha, 1, 1e-6)
	end)

	T.test("treadmill look: solto ou para o painel, corre; para o lado e para trás, sai andando", function()
		T.eq(Look.Wish(0, 0), "Rest")
		T.eq(Look.Wish(FX.Rest - 0.01, -1), "Rest") -- o dedo encostado no direcional sem empurrar
		T.eq(Look.Wish(0 / 0, 0), "Rest")
		T.eq(Look.Wish(1, 1), "Run")
		T.eq(Look.Wish(1, 0.7), "Run") -- o direcional do celular torto (45 graus)
		T.eq(Look.Wish(0.4, 0.4), "Run") -- empurrando de leve
		T.eq(Look.Wish(1, 0), "Leave")
		T.eq(Look.Wish(1, -1), "Leave")
		T.eq(Look.Wish(0.3, -0.3), "Leave")
	end)

	-- uma pessoa em cima da lona, quadro a quadro
	local function walk(list)
		local held, out = false, false
		for _, q in list do
			held, out = Look.Grip(held, out, q.on ~= false, q.feet ~= false, q.wish or "Rest", q.jump == true)
		end
		return held, out
	end

	T.test("treadmill look: subiu na esteira, já corre sozinho, sem segurar nada", function()
		T.eq(walk({ { on = false }, {} }), true)
		T.eq(walk({ { on = false, wish = "Run" }, { wish = "Run" }, {} }), true) -- veio andando para a frente e soltou
		T.eq(walk({ {}, {}, { feet = false }, {} }), true) -- um solavanco no ar não solta quem corria
		T.eq(walk({ { on = false }, { feet = false } }), false) -- no ar, por cima dela, ninguém é agarrado
		T.eq(walk({ { on = false }, { feet = false }, {} }), true) -- caiu em cima: corre
	end)

	T.test("treadmill look: quem só atravessa a lona de lado não fica preso; quem anda para fora sai", function()
		T.eq(walk({ { on = false }, { wish = "Leave" }, { wish = "Leave" } }), false)
		T.eq(walk({ {}, { wish = "Leave" } }), false)
		T.eq(walk({ {}, { wish = "Leave" }, { on = false } }), false)
		T.eq(walk({ {}, { wish = "Leave" }, {} }), true) -- soltou ainda em cima: volta a correr
	end)

	T.test("treadmill look: pular sai da esteira, e ela só pega de novo quem volta ou empurra para a frente", function()
		local held, out = walk({ {}, { jump = true } })
		T.eq(held, false)
		T.eq(out, true)
		T.eq(walk({ {}, { jump = true }, { feet = false }, {}, {} }), false) -- caiu ainda em cima: parado
		T.eq(walk({ {}, { jump = true }, { feet = false, wish = "Run" } }), false) -- no ar do próprio pulo, segurando para a frente
		T.eq(walk({ {}, { jump = true }, {}, { wish = "Run" }, {} }), true)
		T.eq(walk({ {}, { jump = true }, { on = false }, {} }), true)
		T.eq(walk({ {}, { jump = true }, { wish = "Leave" }, {} }), false)
		T.eq(walk({ { wish = "Leave", jump = true }, {} }), true) -- o pulo de quem não corria não conta
	end)

	T.test("treadmill look: o pulo cai do lado que ele pede, ou do lado em que ele está", function()
		T.eq(Look.HopSide(0, 1), 1)
		T.eq(Look.HopSide(1.5, -0.7), -1)
		T.eq(Look.HopSide(1.5, 0), 1)
		T.eq(Look.HopSide(-1.5, 0), -1)
		T.eq(Look.HopSide(0, 0), -1) -- no meio: longe da placa, que fica no +Z
		T.ok(FX.Sign.Z > 0, "a placa fica no +Z")
		local far = FX.Hop.Speed * FX.Hop.Time
		T.ok(far > belt.Half + 1.5 and far < 8, "cai fora da lona, sem ir longe: " .. far)
	end)

	T.test("treadmill look: vira para o painel macio e para de girar quando já está de frente", function()
		T.eq(Look.Turn(0, 1 / 60), 0)
		T.eq(Look.Turn(math.rad(FX.Turn.Dead) / 2, 1 / 60), 0)
		T.eq(Look.Turn(0 / 0, 1 / 60), 0)
		local left = math.pi
		for _ = 1, 30 do
			local share = Look.Turn(left, 1 / 60)
			T.ok(share >= 0 and share < 0.5, "sem tranco")
			left *= 1 - share
		end
		T.ok(left < math.rad(2), "de costas até de frente em meio segundo: falta " .. math.deg(left))
	end)

	T.test("treadmill look: a lona puxa de volta para o meio, sem tranco", function()
		T.eq(Look.Center(0), 0)
		T.ok(Look.Center(1) < 0 and Look.Center(-1) > 0, "contra o desvio")
		T.eq(Look.Center(100), -FX.PullMax)
	end)

	T.test("treadmill look: o número que pula a cada passo é redondo em todo treino e soma o que a barra pede", function()
		for _, tier in Config.Treadmill.Tiers do
			T.eq(Look.StepPoints(tier.Rate), 10 * tier.Rate)
		end
		T.eq(Look.Points(30), 30 * FX.Step.Points)
		T.eq(Look.Points(-1), 0)
		T.eq(Look.Points(0 / 0), 0)
	end)

	T.test("treadmill look: toda esteira tem o corpo que não atravessa, na frente da lona, e as que giram têm o eixo nele", function()
		local bodies = Config.PlotLook.Treadmill.Bodies
		T.eq(#bodies, #S)
		for i, list in bodies do
			T.ok(#list >= 1, "corpo da esteira " .. i)
			for _, b in list do
				T.ok(b[1] < b[2] and b[2] <= Config.PlotLook.Treadmill.Console.X0, "corpo " .. i .. " fora da lona")
				T.ok(b[3] > 0 and b[4] > 0, "tamanho")
			end
		end
		for stage in FX.Move.Axis do
			T.ok(S[stage] ~= nil, "eixo de esteira que existe")
		end
	end)
end
