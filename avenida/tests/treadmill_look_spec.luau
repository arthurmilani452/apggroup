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
			T.eq(table.concat(Look.Models(i, {}), " "), "Esteira" .. i .. " Esteira")
		end
	end)

	T.test("treadmill look: a esteira refeita entra só depois de enviada, e com o corpo dela", function()
		for i in S do
			local new = "EsteiraNova" .. i
			T.eq(table.concat(Look.Models(i, { [new] = 0 }), " "), "Esteira" .. i .. " Esteira")
			T.eq(table.concat(Look.Models(i, { [new] = 77 }), " "), new .. " Esteira" .. i .. " Esteira")
			T.eq(Look.Model(i, { [new] = 77 }), new)
			local id = Config.Models[new]
			local guard = Config.Models["EsteiraGuarda" .. i]
			T.eq(Look.Model(i), if guard and guard > 0 then "EsteiraGuarda" .. i elseif id and id > 0 then new else "Esteira" .. i)
			T.ok(Look.IsNew(new) and not Look.IsNew("Esteira" .. i) and not Look.IsNew("Esteira") and not Look.IsNew(nil), "só a refeita é nova")
			local bodies = Config.PlotLook.Treadmill
			T.eq(Look.Bodies("Esteira" .. i, i), bodies.Bodies[i])
			T.eq(Look.Bodies("Esteira", i), bodies.Bodies[i])
			T.eq(Look.Bodies(new, i), bodies.NewBodies[i] or bodies.Bodies[i])
			-- quem tem o modelo tem o corpo e o jeito de mexer
			T.eq(id ~= nil, bodies.NewBodies[i] ~= nil)
			T.eq(id ~= nil, FX.New[i] ~= nil)
		end
	end)

	T.test("treadmill look: cada peça da esteira refeita mexe parada, e mais com alguém correndo", function()
		for n, new in FX.New do
			T.ok(string.match(new.Effect, "^Esteira_%a+$") ~= nil, "o nome do efeito do dono da " .. n)
			local alive = 0
			for label, row in new.Movers do
				local name = n .. " " .. label
				T.near(row.Axis[1] ^ 2 + row.Axis[2] ^ 2 + row.Axis[3] ^ 2, 1, 1e-6)
				T.ok((row.Spin or row.Swing or row.Slide or row.Hop) ~= nil, name .. " não faz nada")
				local most, turned = { 0, 0 }, { 0, 0 }
				for k, live in { 0, 1 } do
					local a0, s0 = Look.Pose(row, 0, live)
					for step = 0, 600 do
						local angle, slide = Look.Pose(row, step / 60, live)
						if row.Spin then
							turned[k] = math.max(turned[k], math.abs(angle - a0))
						else
							turned[k] = math.max(turned[k], math.abs(angle - a0))
							T.ok(math.abs(angle) <= math.rad(row.Swing or 0) + 1e-6, name .. " gira demais")
						end
						most[k] = math.max(most[k], math.abs(slide - s0))
						T.ok(math.abs(slide) <= (row.Slide or 0) + math.abs(row.Hop or 0) + 1e-6, name .. " anda demais")
					end
				end
				T.ok(turned[1] > 0.01 or most[1] > 0.01, name .. " parada")
				T.ok(turned[2] >= turned[1] - 1e-6 and most[2] >= most[1] - 1e-6, name .. " mexe menos correndo")
				alive += 1
			end
			T.ok(alive >= 3, "a esteira " .. n .. " tem " .. alive .. " peças vivas")
			for _, puff in new.Puffs do
				T.ok(FX.Kinds[puff[1]] ~= nil and #puff[2] == 3, "partícula sem jeito na " .. n)
				T.ok(puff[3] >= 0 and puff[4] > puff[3] and puff[4] <= 20, "mais partículas correndo, e nunca muitas (celular)")
			end
			local loose = 0
			for _, row in new.Loose do
				loose += row.N
				T.ok(row.Calm >= 0 and row.Calm <= row.N, "peças soltas da " .. n)
				for i = 1, row.N do
					for step = 0, 200 do
						local x, y, z, gone = Look.Loose(row, i, step * 0.037)
						T.ok(gone >= 0 and gone <= 1, "transparência")
						-- perto da esteira e fora de quem corre (a lona, até a altura de uma pessoa), menos o que já sumiu
						T.ok(math.abs(x) < 14 and y > -6 and y < 18 and math.abs(z) < 11, "peça solta longe: " .. n .. " " .. x .. " " .. y .. " " .. z)
					end
				end
			end
			T.ok(loose <= 16, "no máximo 16 peças soltas por esteira")
		end
	end)

	T.test("treadmill look: o nome e as cores são os do modelo que entrou de verdade: com o guardião, os dele; sem ele, os da esteira de antes", function()
		local Strings = t.require("ReplicatedStorage/Shared/Strings")
		T.eq(Look.NameKey(7, { EsteiraNova7 = 77 }), "TREAD_OLD_7")
		T.eq(Look.NameKey(7, { EsteiraGuarda7 = 78, EsteiraNova7 = 77 }), "TREAD_NAME_7")
		for i, row in S do
			local guard, new, base = "EsteiraGuarda" .. i, "EsteiraNova" .. i, "Esteira" .. i
			-- o que o guardião precisa, nas quinze: a linha do modelo, o corpo e o jeito de mexer. E os dois nomes, nas duas línguas
			T.ok(Config.Models[guard] ~= nil and Config.PlotLook.Treadmill.GuardBodies[i] ~= nil and FX.Guard[i] ~= nil, "falta alguma coisa do guardião " .. i)
			for lang, text in { pt = Strings.pt, en = Strings.en } do
				local name, old = text["TREAD_NAME_" .. i], text["TREAD_OLD_" .. i]
				T.ok(name ~= nil and old ~= nil, lang .. ": os dois nomes da " .. i)
				T.eq(name ~= old, i > 2) -- a velha e a da academia continuam com o nome delas; as outras treze mudam de nome com o guardião
			end
			local old = row.Old or row
			T.ok(#old.Color == 3 and #old.Belt == 3, "as cores de antes da " .. i)
			-- pelo número do Config.Models: sem número (ou zero), o nome de antes; com número, o do guardião
			for _, ids in { {}, { [new] = 77 }, { [guard] = 0, [new] = 77 } } do
				T.eq(Look.NameKey(i, ids), "TREAD_OLD_" .. i)
				T.eq(Look.Tones(i, ids), old)
			end
			local sent = { [guard] = 78, [new] = 77 }
			T.eq(Look.NameKey(i, sent), "TREAD_NAME_" .. i)
			T.eq(Look.Tones(i, sent), row)
			-- pelo modelo que o servidor pôs, que manda mais que o número: o guardião enviado que falhou (ou ainda vem) não dá nome a ninguém
			for _, used in { "", new, base, "Esteira" } do
				T.eq(Look.NameKey(i, sent, used), "TREAD_OLD_" .. i)
				T.eq(Look.Tones(i, sent, used), old)
			end
			T.eq(Look.NameKey(i, {}, guard), "TREAD_NAME_" .. i)
			T.eq(Look.Tones(i, {}, guard), row)
			-- a da vez não veio de jeito nenhum e a de antes ficou no lugar: o nome é o da que está lá
			if i > 1 then
				T.eq(Look.NameKey(i, sent, "EsteiraGuarda" .. i - 1), "TREAD_NAME_" .. i - 1)
				T.eq(Look.NameKey(i, sent, "EsteiraNova" .. i - 1), "TREAD_OLD_" .. i - 1)
				T.eq(Look.Tones(i, sent, "EsteiraGuarda" .. i - 1), S[i - 1])
			end
		end
	end)

	T.test("treadmill look: a esteira do guardião entra na frente das outras duas, só depois de enviada, e com o corpo e o jeito dela", function()
		local look = Config.PlotLook.Treadmill
		for i in S do
			local guard, new = "EsteiraGuarda" .. i, "EsteiraNova" .. i
			T.eq(table.concat(Look.Models(i, { [guard] = 0, [new] = 77 }), " "), new .. " Esteira" .. i .. " Esteira")
			T.eq(table.concat(Look.Models(i, { [guard] = 78, [new] = 77 }), " "), guard .. " " .. new .. " Esteira" .. i .. " Esteira")
			T.eq(table.concat(Look.Models(i, { [guard] = 78 }), " "), guard .. " Esteira" .. i .. " Esteira")
			T.ok(Look.IsGuard(guard) and not Look.IsGuard(new) and not Look.IsGuard("Esteira" .. i) and not Look.IsGuard("EsteiraGuarda") and not Look.IsGuard(nil), "só a do guardião")
			T.ok(not Look.IsNew(guard), "a do guardião não é a refeita")
			T.eq(Look.Life(guard, i), FX.Guard[i])
			T.eq(Look.Life(new, i), FX.New[i])
			T.eq(Look.Life("Esteira" .. i, i), nil)
			T.eq(Look.Life(nil, i), nil)
			T.eq(Look.Bodies(guard, i), look.GuardBodies[i] or look.Bodies[i])
			-- quem tem o modelo tem o corpo e o jeito de mexer
			T.eq(Config.Models[guard] ~= nil, look.GuardBodies[i] ~= nil)
			T.eq(Config.Models[guard] ~= nil, FX.Guard[i] ~= nil)
			for _, b in look.GuardBodies[i] or {} do
				T.ok(b[1] < b[2] and b[2] <= look.Console.X0 and b[3] > 0 and b[4] > 0, "o corpo da guardiã " .. i .. " fica fora da lona")
			end
		end
	end)

	T.test("treadmill look: o guardião mexe parado, e mais com alguém correndo, sempre com calma e sem som", function()
		local seen = {}
		for n, life in FX.Guard do
			T.ok(string.match(life.Effect, "^Esteira_%a+$") ~= nil and not seen[life.Effect], "o nome do efeito do dono da " .. n)
			seen[life.Effect] = true
			for key in life do
				T.ok(table.find({ "Effect", "Movers", "Puffs", "Loose" }, key) ~= nil, "nada além de mexer e soltar partícula (nenhuma esteira tem som): " .. key)
			end
			for label, row in life.Movers do
				local name = n .. " " .. label
				if row.Blink or row.Pulse then
					T.ok(row.At == nil and row.Axis == nil, name .. " só aparece e some")
					continue
				end
				T.eq(#row.At, 3)
				T.near(row.Axis[1] ^ 2 + row.Axis[2] ^ 2 + row.Axis[3] ^ 2, 1, 1e-5)
				T.ok((row.Spin or row.Swing or row.Slide or row.Hop) ~= nil, name .. " não faz nada")
				T.ok((row.Swing or 0) <= 22 and (row.Slide or 0) <= 0.3 and (row.Rate or 1) <= 2 and row.Snap == nil and row.Flicker == nil, name .. " mexe demais: nada treme nem pisca sem parar")
				local most, turned = { 0, 0 }, { 0, 0 }
				for k, live in { 0, 1 } do
					local a0, s0 = Look.Pose(row, 0, live)
					for step = 0, 600 do
						local angle, slide, gone = Look.Pose(row, step / 60, live)
						turned[k] = math.max(turned[k], math.abs(angle - a0))
						most[k] = math.max(most[k], math.abs(slide - s0))
						T.eq(gone, 0)
					end
				end
				T.ok(turned[1] > 0.01 or most[1] > 0.01, name .. " parada")
				T.ok(turned[2] >= turned[1] - 1e-6 and most[2] >= most[1] - 1e-6, name .. " mexe menos correndo")
			end
			local all = 0
			for _, puff in life.Puffs do
				T.ok(FX.Kinds[puff[1]] ~= nil and #puff[2] == 3, "partícula sem jeito na " .. n)
				T.ok(puff[3] >= 0 and puff[4] > puff[3], "mais partículas correndo na " .. n)
				all += puff[4]
			end
			T.ok(#life.Puffs <= 3 and all <= 25, "poucas partículas na " .. n .. ": " .. all .. " por segundo")
			local loose = 0
			for _, row in life.Loose do
				loose += row.N
				T.ok(row.Calm >= 0 and row.Calm <= row.N, "peças soltas da " .. n)
				for i = 1, row.N do
					for step = 0, 200 do
						local x, y, z, gone = Look.Loose(row, i, step * 0.037)
						T.ok(gone >= 0 and gone <= 1, "transparência")
						T.ok(math.abs(x) < 14 and y > 6 and y < 20 and math.abs(z) < 5.5, "peça solta longe do guardião, ou no caminho: " .. n .. " " .. x .. " " .. y .. " " .. z)
					end
				end
			end
			T.ok(loose <= 8, "quase nada solto no ar na " .. n)
		end
	end)

	T.test("treadmill look: a pálpebra do guardião fecha por um instante e abre; a ponta acesa respira sem apagar", function()
		local eyes, tips = 0, 0
		for n, life in FX.Guard do
			local lid = life.Movers.Palpebra
			if lid then
				eyes += 1
				T.ok(lid.Blink >= 2.5 and lid.Blink <= 6, "pisca como gente, na " .. n)
				local shut, times, was = 0, 0, false
				local steps = 60 * 120
				for step = 1, steps do
					local angle, slide, gone = Look.Pose(lid, step / 60, 0)
					T.ok(angle == 0 and slide == 0 and (gone == 0 or gone == 1), "a pálpebra só aparece e some")
					local now = gone == 0
					shut += if now then 1 else 0
					times += if now and not was then 1 else 0
					was = now
				end
				T.ok(shut / steps > 0.02 and shut / steps < 0.12, "de olho aberto quase o tempo todo: fechado " .. shut / steps)
				T.ok(times >= 120 / lid.Blink - 1 and times <= 120 / lid.Blink * 1.8, "às vezes duas piscadas seguidas: " .. times)
			end
			for label, row in life.Movers do
				if row.Pulse then
					tips += 1
					T.ok(row.Pulse > 0.2 and row.Pulse < 0.8 and row.Rate <= 0.5, "respira devagar e nunca apaga: " .. n .. " " .. label)
					local lo, hi = 1, 0
					for step = 0, 600 do
						local _, _, gone = Look.Pose(row, step / 60, 0)
						lo, hi = math.min(lo, gone), math.max(hi, gone)
					end
					T.near(lo, 0, 0.02)
					T.near(hi, row.Pulse, 0.02)
				end
			end
		end
		T.ok(eyes >= 6 and tips >= 1, "quase todo guardião pisca, e o cervo tem a galhada que respira")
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

	T.test("treadmill look: a lona e as pernas correm mais a cada nível, sem virar um borrão", function()
		local Rules = t.require("ReplicatedStorage/Shared/TreadmillRules")
		local last = 0
		for level = 0, Config.Treadmill.MaxLevel do
			local roll = Look.Roll(Rules.Speed(level))
			T.ok(roll > last, "o nível " .. level .. " rola mais que o anterior")
			last = roll
		end
		T.eq(Look.Roll(Config.Treadmill.Base), Config.Treadmill.Base) -- sem treino, a lona anda como a pessoa
		T.ok(last / Config.Treadmill.Base <= 2.1, "no nível mais alto as pernas não passam de 2,1 vezes: " .. last / Config.Treadmill.Base)
		-- de um quadro para o outro (60 por segundo) a seta anda menos de 40% do vão até a próxima: senão o olho a vê rolar para o outro lado
		local gap = (belt.X1 - belt.X0 - 2 * FX.ArrowEdge) / FX.Arrows
		T.ok(last / 60 < gap * 0.4, "seta anda " .. last / 60 .. " por quadro, o vão é " .. gap)
		T.eq(Look.Roll(500), Look.Roll(1e6)) -- com o turbo pago e o que mais vier, há um teto
		T.ok(Look.Roll(500) / 60 < gap * 0.45, "nem no teto")
		T.eq(Look.Roll(0), 0)
		T.eq(Look.Roll(-3), 0)
		T.eq(Look.Roll(0 / 0), 0)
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
		T.eq(Look.HopSide(0, 0), 1) -- no meio: longe da placa, que fica no -Z (o lado do caminho do portão)
		T.ok(FX.Sign.Z < 0, "a placa fica no -Z")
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
