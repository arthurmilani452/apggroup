-- As malas em movimento: o Zé Gazua na bancada (Shared/MalaPose), as peças simples (MalaLook) e as quatro cenas de abrir (MalaActs), só com contas.
return function(t)
	local roblox = require("@lune/roblox")
	local serde = require("@lune/serde")
	t.env.CFrame, t.env.Vector3 = roblox.CFrame, roblox.Vector3
	local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
	local Acts = t.require("ReplicatedStorage/Shared/MalaActs")
	local Look = t.require("ReplicatedStorage/Shared/MalaLook")
	local Pose = t.require("ReplicatedStorage/Shared/MalaPose")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Layout = t.require("ReplicatedStorage/Shared/HomeLayout")
	local C = Config.Malas

	local function finite(cf)
		for _, v in { cf:GetComponents() } do
			if v ~= v or math.abs(v) > 1e4 then
				return false
			end
		end
		return true
	end

	-- o boneco R15 padrão, o mesmo das fotos
	local file = serde.decode("json", t.readFile("avenida/tools/preview/boneco_r15.json"))
	local joints = {}
	for name, j in file.joints do
		joints[name] = { C0 = CFrame.new(j[3][1], j[3][2], j[3][3]), C1 = CFrame.new(j[4][1], j[4][2], j[4][3]), From = j[1], To = j[2] }
	end
	local prize = Vector3.new(1.4, 1.4, 1)
	local RIG = { Stand = file.hip + 1, Scale = 1, Joints = joints, Item = prize }
	local HOME = CFrame.new(0.5, -Pose.Top, -4.5)

	-- as peças simples: todo modelo do contrato tem as suas, no tamanho combinado ----------------------------------------------
	for _, kind in C.Order do
		local size = Pose.Box(Look, nil, "Mala" .. kind)
		t.check(size.X <= 2.35 and size.Y <= 1.75 and size.Z <= 1.4, "mala " .. kind .. " cabe no lugar dela: " .. tostring(size))
		t.eq(#Pose.Locks[kind], C.Kinds[kind].Locks, kind .. ": um ponto por cadeado")
		local labels = {}
		for _, p in Look.Get("Mala" .. kind) do
			labels[p.Label] = true
		end
		for n = 1, C.Kinds[kind].Locks do
			t.check(labels["Cadeado" .. n], kind .. ": tem o Cadeado" .. n)
		end
		t.check(labels.Tampa and labels.Alca and labels.Brilho and labels.Corpo, kind .. ": corpo, tampa, alça e brilho")
	end
	for _, id in C.Finds do
		t.check(#(Look.Get("Achado" .. id.Id) or {}) > 0, "achado " .. id.Id .. " tem peças")
	end
	for _, name in { "ZeGazua", "MalaBancada", "GazuaFerro", "GazuaMartelo", "GazuaEstetoscopio", "MalaBolada" } do
		t.check(#(Look.Get(name) or {}) > 0, name .. " tem peças")
	end
	for _, name in Look.Names() do
		t.check(name == "MalaBolada" or Config.Models[name] ~= nil, name .. " está no Config.Models")
	end

	-- a bancada no salão: o chão que o modelo ocupa (medido nele) não encosta em móvel, pedestal, estante nem parede de nenhuma das quatro casas --------------
	do
		local M, R = Layout.Malas, Layout.Room
		local at = CFrame.new(M.X, 0, M.Z) * CFrame.Angles(0, math.rad(M.Yaw), 0)
		local floor = {}
		for i = 0, 40 do
			for k = 0, 20 do
				table.insert(floor, (at * CFrame.new(-4.05 + 8.1 * i / 40, 0, -0.26 + 3.5 * k / 20)).Position)
			end
		end
		local function gap(x0, x1, z0, z1)
			local best = math.huge
			for _, p in floor do
				local dx, dz = math.max(x0 - p.X, 0, p.X - x1), math.max(z0 - p.Z, 0, p.Z - z1)
				best = math.min(best, math.sqrt(dx * dx + dz * dz))
			end
			return best
		end
		for level, solids in Layout.Solids do
			for _, b in solids do
				t.check(gap(b[1], b[2], b[5], b[6]) >= 0.3, string.format("casa %d: a bancada longe do móvel em x %.1f, z %.1f", level, b[1], b[5]))
			end
		end
		for _, h in Layout.Heroes.At do
			t.check(gap(h[1] - 1.72, h[1] + 1.72, h[2] - 1.72, h[2] + 1.72) >= 0.3, "a bancada longe do pedestal")
		end
		t.check(gap(Layout.Shelf.X, Layout.Shelf.X + 1.5, Layout.Shelf.Z - 4.85, Layout.Shelf.Z + 4.85) >= 3, "a bancada longe da estante")
		t.check(gap(R.X0, R.X1, R.Z1, R.Z1 + 1) >= 0.3, "a bancada longe da parede da porta")
		t.check(gap(-4, 4, R.Z0, R.Z1) >= 3, "o caminho da porta até o cofre continua livre")
		-- na casa 3, o pé redondo do mastro da rede (CasaDentroB.py, função rede) não segura o corpo, por isso não está nos Solids
		t.check(gap(-14.64, -14.64, -2.05, -2.05) >= 1.2 + 0.3, "casa 3: a bancada não pisa no pé do mastro da rede")
	end

	-- a rotina do Zé: em qualquer hora, dentro da bancada, com todas as juntas no lugar ----------------------------------------
	local seen = {}
	for i = 0, 1200 do
		local clock = i * 0.413
		for _, case in { { { 1, 2, 3 }, {} }, { {}, { 3 } }, { { 1 }, { 3 } }, { {}, {} } } do
			local pose, tool = Pose.Idle(clock, case[1], case[2])
			t.check(math.abs(pose.X) < 3.75, "o Zé não sai de trás da bancada: x = " .. tostring(pose.X))
			local ze = Pose.Frames(pose, tool)
			t.check(finite(ze.At), "pose em ordem")
			for label, cf in ze.Moves do
				t.check(finite(cf), "junta em ordem: " .. label)
			end
		end
		seen[(Pose.Job(math.floor(clock / Pose.Cycle), { 1, 2, 3 }, {}))] = true
	end
	for _, name in { "Ouvir", "Gazua", "Martelo", "Cochilo" } do
		t.check(seen[name], "o Zé faz de tudo: " .. name)
	end
	t.eq((Pose.Job(3, {}, { 2 })), "Pronta", "mala pronta: ele mostra")
	-- o mesmo relógio dá a mesma pose para todo mundo
	local a, b = Pose.Idle(1234.5, { 1, 2 }, {}), Pose.Idle(1234.5, { 1, 2 }, {})
	for k, v in a do
		t.eq(b[k], v, "igual para todos: " .. k)
	end

	-- as quatro cenas ---------------------------------------------------------------------------------------------------------
	local before = 0
	for _, kind in C.Order do
		local len = Acts.Length[kind]
		t.eq(len, ({ Comum = 2.6, Rara = 3.4, Epica = 4.4, Lendaria = 5.8 })[kind], kind .. ": a duração combinada")
		t.check(len > before, kind .. ": quanto mais rara, mais comprida")
		before = len
		t.check(Acts.Grab[kind] < len, kind .. ": o prêmio chega na mão antes do fim")
		local bursts = 0
		for _, beat in Acts.Beats[kind] do
			t.check(beat[1] >= 0 and beat[1] <= len, kind .. ": batida dentro da cena")
			t.check(Acts.Sounds[beat[2]] ~= nil, kind .. ": som da batida " .. beat[2])
			if beat[2] == "Lock" or beat[2] == "Slow" then
				bursts += 1
			end
		end
		t.eq(bursts, C.Kinds[kind].Locks, kind .. ": um estouro por cadeado")
		-- o salão: a câmera nunca atravessa parede, chão nem teto
		local M = Layout.Malas
		local room = CFrame.new(M.X, 0, M.Z) * CFrame.Angles(0, math.rad(M.Yaw), 0) * Pose.Slot(2)
		for slot = 1, 3 do
			for _, aspect in { 16 / 9, 4 / 3, 2.1 } do
				for step = 0, 60 do
					local now = len * step / 60
					local s = Acts.At(kind, now, { Slot = slot, Rig = RIG, Home = HOME, Aspect = aspect, Prize = prize })
					t.check(finite(s.Camera) and finite(s.Case) and finite(s.Prize) and finite(s.Other), kind .. ": números em ordem em " .. now)
					t.check(s.Fov > 25 and s.Fov < 100, kind .. ": lente " .. s.Fov)
					local eye = (room * s.Camera).Position
					local R = Layout.Room
					t.check(eye.X > R.X0 + 0.6 and eye.X < R.X1 - 0.6 and eye.Z < R.Z1 - 0.6 and eye.Z > R.Z0 + 0.6 and eye.Y > 0.3 and eye.Y < R.H - 0.5,
						string.format("%s em %.2f: a câmera dentro do salão (%.1f, %.1f, %.1f)", kind, now, eye.X, eye.Y, eye.Z))
					t.check(s.Dim >= 0 and s.Dim <= 0.95 and s.Glare >= 0 and s.Glare <= 1, kind .. ": escuro e clarão de 0 a 1")
					local low = Acts.At(kind, now, { Slot = slot, Rig = RIG, Home = HOME, Aspect = aspect, Prize = prize, Low = true })
					t.check(#s.Draw.Parts <= 190 and #s.Draw.Shafts <= 60 and #s.Draw.Lamps <= 8, string.format("%s em %.2f: %d peças, %d feixes, %d luzes", kind, now, #s.Draw.Parts, #s.Draw.Shafts, #s.Draw.Lamps))
					t.check(#low.Draw.Parts <= #s.Draw.Parts, kind .. ": gráficos leves nunca desenham mais")
					for _, p in s.Draw.Parts do
						t.check(finite(p.At), kind .. ": peça em ordem")
					end
				end
			end
		end
		-- nem entra num móvel de nenhuma das quatro casas
		for step = 0, 60 do
			local eye = (room * Acts.At(kind, len * step / 60, { Slot = 2, Rig = RIG, Home = HOME, Aspect = 16 / 9, Prize = prize }).Camera).Position
			for level, solids in Layout.Solids do
				for _, b in solids do
					t.check(eye.X < b[1] - 0.3 or eye.X > b[2] + 0.3 or eye.Y < b[3] - 0.3 or eye.Y > b[4] + 0.3 or eye.Z < b[5] - 0.3 or eye.Z > b[6] + 0.3,
						string.format("%s: a câmera entrou num móvel da casa %d (%.1f, %.1f, %.1f)", kind, level, eye.X, eye.Y, eye.Z))
				end
			end
		end
		-- no começo está tudo trancado; no fim, os cadeados estão no chão, a tampa aberta e o prêmio na mão
		local first = Acts.At(kind, 0, { Slot = 2, Rig = RIG, Home = HOME, Prize = prize })
		local last = Acts.At(kind, len, { Slot = 2, Rig = RIG, Home = HOME, Prize = prize })
		for n = 1, C.Kinds[kind].Locks do
			t.eq(first.Moves["Cadeado" .. n], nil, kind .. ": cadeado no lugar no começo")
			local lock = last.Case * last.Moves["Cadeado" .. n] * Vector3.new(Pose.Locks[kind][n][1], Pose.Locks[kind][n][2], Pose.Locks[kind][n][3])
			t.check(lock.Y < -Pose.Top + 0.9, kind .. ": cadeado " .. n .. " caiu no chão: y = " .. lock.Y)
		end
		t.check(first.PrizeScale < 0.6 and math.abs(last.PrizeScale - 1) < 1e-3, kind .. ": o prêmio nasce pequeno dentro da mala e termina inteiro")
		t.check(first.Prize.Position.Magnitude < 1, kind .. ": o prêmio começa dentro da mala")
		t.check(last.Prize.Position.Y > -1 and last.Prize.Position.X > 0.4, kind .. ": o prêmio termina com a pessoa")
		-- parado (menos movimento): só a tampa e o prêmio, mais curto que qualquer cena e sem nada que pisque
		t.check(Acts.CalmLength < Acts.Length.Comum, "menos movimento: a cena curta")
		local risen = -1
		for step = 0, 28 do
			local calm = Acts.Calm(kind, Acts.CalmLength * step / 28)
			t.check(finite(calm.Prize) and finite(calm.Case), kind .. ": sem cinema, números em ordem")
			for _, name in { "Glare", "Tint", "Dim", "Draw", "Camera", "Fov", "Body", "Ze" } do
				t.eq(calm[name], nil, kind .. ": menos movimento não tem " .. name)
			end
			t.check(calm.Prize.Position.Y >= risen, kind .. ": o prêmio só sobe, não balança")
			risen = calm.Prize.Position.Y
		end
		local calm = Acts.Calm(kind, Acts.CalmLength)
		t.check(calm.PrizeScale > 0.99 and calm.Moves.Tampa ~= nil and calm.Moves.Brilho == nil, kind .. ": sem cinema, a tampa abre e o prêmio aparece")
		-- com a cena inteira, o clarão não pode virar pisca-pisca: até três em qualquer segundo (a regra das fotos sensíveis)
		local peaks, low, high, rising = {}, 0, 0, true
		for step = 0, math.floor(len * 120) do
			local now = step / 120
			local glare = Acts.At(kind, now, { Slot = 2, Rig = RIG, Home = HOME, Prize = prize }).Glare
			if rising then
				high = math.max(high, glare)
				if high - low >= 0.1 and high - glare >= 0.1 then
					table.insert(peaks, now)
					rising, low = false, glare
				elseif glare < low then
					low, high = glare, glare
				end
			else
				low = math.min(low, glare)
				if glare - low >= 0.1 then
					rising, high = true, glare
				end
			end
		end
		for i, at in peaks do
			local count = 0
			for j = i, #peaks do
				count += if peaks[j] - at <= 1 then 1 else 0
			end
			t.check(count <= 3, string.format("%s: %d clarões no segundo a partir de %.2f", kind, count, at))
		end
	end
	-- a escolhida pula para o meio, e a do meio pula para o lugar dela
	local s = Acts.At("Rara", 0.6, { Slot = 3, Rig = RIG, Home = HOME, Prize = prize })
	t.check(math.abs(s.Case.Position.X) < 0.2 and math.abs(s.Other.Position.X - Pose.Slots[3]) < 0.05, "a troca de lugar das malas")
	-- a pessoa trabalha junto, o Zé aparece e o último segundo é do prêmio -----------------------------------------------------
	local HOLD = { Comum = 1.7, Rara = 2.5, Epica = 3.6, Lendaria = 4.8 } -- daqui até o fim ele está erguido, parado e de frente
	local LOCK = { Comum = { 0.98, 1, "L", 1.0 }, Rara = { 1.33, 1, "L", 0.7 }, Lendaria = { 2.42, 2, "L", 0.7 } } -- { hora, cadeado, mão, a que distância dele }
	for _, kind in C.Order do
		local len = Acts.Length[kind]
		local opts = { Slot = 2, Rig = RIG, Home = HOME, Aspect = 16 / 9, Prize = prize }
		local function onScreen(s, p) -- de -1 a 1 na tela (y para cima)
			local q = s.Camera:PointToObjectSpace(p)
			local k = math.tan(math.rad(s.Fov / 2))
			return q.X / -q.Z / (k * 16 / 9), q.Y / -q.Z / k, -q.Z
		end
		local function head(s) -- o meio da cabeça da pessoa
			return (s.Body.Torso * CFrame.new(0, 1.45, 0)).Position
		end
		t.check(len - HOLD[kind] >= 0.8 and len - HOLD[kind] <= 1.01, kind .. ": a pose final dura o último segundo")
		t.check(Acts.Grab[kind] <= len - 1.0, kind .. ": a mão pega o prêmio pelo menos um segundo antes do fim")
		local first, zeSeen, steps = nil, 0, 0
		for step = 0, 80 do
			local now = len * step / 80
			local s = Acts.At(kind, now, opts)
			if now >= 0.4 then
				local x, y = onScreen(s, head(s))
				t.check(math.abs(x) < 0.99 and math.abs(y) < 1.1, string.format("%s em %.2f: a pessoa dentro do quadro (%.2f, %.2f)", kind, now, x, y))
				local ze = Pose.Frames(s.Ze, s.Tool)
				local face = Pose.Slot(2):Inverse() * ze.At * ze.Moves.Cabeca * Vector3.new(0, 5.6, -0.4)
				local u, v = onScreen(s, face)
				steps += 1
				if math.abs(u) < 0.95 and math.abs(v) < 0.95 then
					zeSeen += 1
				end
			end
			if now >= HOLD[kind] then
				local mid = s.Prize * CFrame.new(0, prize.Y / 2, 0)
				first = first or mid.Position
				t.check((mid.Position - first).Magnitude < 0.45, string.format("%s em %.2f: o prêmio fica parado", kind, now))
				local toEye = (s.Camera.Position - mid.Position).Unit
				t.check(math.deg(math.acos(math.clamp(mid.LookVector:Dot(toEye), -1, 1))) < 38, string.format("%s em %.2f: o prêmio de frente para a câmera", kind, now))
				local _, low = onScreen(s, s.Prize.Position)
				local _, high = onScreen(s, (s.Prize * CFrame.new(0, prize.Y, 0)).Position)
				t.check((high - low) / 2 > 0.17, string.format("%s em %.2f: o prêmio grande na tela (%.2f da altura)", kind, now, (high - low) / 2))
				t.check(low > -0.78 and high < 0.86, string.format("%s em %.2f: o prêmio entre as duas faixas (%.2f a %.2f)", kind, now, low, high))
				t.check(s.Glare < 0.08, kind .. ": sem clarão em cima do prêmio")
			end
		end
		t.check(zeSeen / steps > 0.9, string.format("%s: o Zé aparece do começo ao fim (%d%%)", kind, zeSeen / steps * 100))
		local lock = LOCK[kind]
		if lock then
			local s = Acts.At(kind, lock[1], opts)
			local p = Pose.Locks[kind][lock[2]]
			local gap = (s.Body.Palms[lock[3]].Position - s.Case * Vector3.new(p[1], p[2] - 0.35, p[3])).Magnitude
			t.check(gap < lock[4], string.format("%s: a mão no cadeado antes do estouro (%.2f)", kind, gap))
			local jump = 0
			for k = 1, 12 do
				jump = math.max(jump, (head(Acts.At(kind, lock[1] + 0.06 * k, opts)) - head(s)).Magnitude)
			end
			t.check(jump > 0.7, string.format("%s: o susto para trás (%.2f)", kind, jump))
		end
	end
	-- a Épica: o cabo de guerra afasta a pessoa da mala a cada elo
	local pull = 0
	for _, now in { 1.0, 1.34, 1.67 } do
		local x = Acts.At("Epica", now, { Slot = 2, Rig = RIG, Home = HOME, Prize = prize }).Body.Palms.L.Position.X
		t.check(x > pull + 0.1, "Épica: puxando a corrente: x = " .. x)
		pull = x
	end

	-- o Zé: a gazua na fechadura certa, as orelhas tapadas no estouro, a festa no fim -------------------------------------------
	local function ze(kind, now)
		local s = Acts.At(kind, now, { Slot = 2, Rig = RIG, Home = HOME, Prize = prize })
		local f = Pose.Frames(s.Ze, s.Tool)
		return Pose.Slot(2):Inverse(), f, s
	end
	for _, v in { { "Rara", 0.8, 2 }, { "Lendaria", 1.5, 3 } } do
		local frame, f = ze(v[1], v[2])
		local tip = frame * f.Tool * Vector3.new(0, 0.88, -0.2)
		local p = Pose.Locks[v[1]][v[3]]
		t.check((tip - Vector3.new(p[1], p[2] - 0.38, p[3] - 0.18)).Magnitude < 0.3, v[1] .. ": a ponta da gazua no buraco do cadeado: " .. tostring(tip))
	end
	for _, now in { 2.2, 2.6, 3.0 } do
		local _, f, s = ze("Lendaria", now)
		t.check(s.Ze.Lids == 1 and math.abs(s.Ze.EE) > 90 and s.Tool == nil, "Lendária: olho fechado e orelha dobrada no estouro")
		t.check(finite(f.Fists.D), "patas em ordem")
	end
	local top = 0
	for k = 0, 20 do
		top = math.max(top, (ze("Lendaria", 4.6 + 0.06 * k) and Acts.At("Lendaria", 4.6 + 0.06 * k, { Slot = 2, Rig = RIG, Home = HOME, Prize = prize }).Ze.Y) or 0)
	end
	t.check(top > 0.3, "Lendária: ele pula de alegria no fim: " .. top)

	-- escondido (casa invadida): só as orelhas acima do tampo
	local hidden = Pose.Frames(Pose.Hide(3.1))
	local eye = hidden.At * hidden.Moves.OlhoE * Vector3.new(table.unpack(Pose.Joints.OlhoE))
	local ear = hidden.At * hidden.Moves.OrelhaE * Vector3.new(Pose.Joints.OrelhaE[1], Pose.Joints.OrelhaE[2] + 0.55, Pose.Joints.OrelhaE[3])
	t.check(eye.Y < Pose.Top + 0.05, "escondido: os olhos embaixo do tampo: y = " .. eye.Y)
	t.check(ear.Y > Pose.Top + 0.05, "escondido: as orelhas de fora: y = " .. ear.Y)
	-- a mesma pose do outro lado
	local side = Pose.Frames(Pose.Mirror({ X = 0.3, Turn = 12, ADx = 40, ADy = 9 }), "GazuaMartelo")
	local other = Pose.Frames({ X = 0.3, Turn = 12, ADx = 40, ADy = 9 }, "GazuaMartelo")
	t.check(math.abs(side.Fists.E.X + other.Fists.D.X) < 1e-3 and math.abs(side.Fists.E.Y - other.Fists.D.Y) < 1e-3, "espelhado: a pata de cá faz o que a de lá fazia")

	-- as medidas batem com os modelos do Blender que já existem (art/blender/out/models.json) ------------------------------------
	local rows = {}
	for _, row in serde.decode("json", t.readFile("avenida/art/blender/out/models.json")) do
		rows[row.name] = row
	end
	local function same(name, label, point, slack)
		local spin = rows[name] and rows[name].spin_axes and rows[name].spin_axes[label]
		if rows[name] then
			t.check(spin ~= nil, name .. ": o modelo tem a junta " .. label)
			local q = Vector3.new(spin.point[1], spin.point[2], spin.point[3])
			t.check((q - point).Magnitude < slack, string.format("%s.%s: a junta do código (%s) é a do modelo (%s)", name, label, tostring(point), tostring(q)))
		end
	end
	for label, p in Pose.Joints do
		same("ZeGazua", label, Vector3.new(p[1], p[2], p[3]), 0.03)
	end
	for _, kind in C.Order do
		same("Mala" .. kind, "Tampa", Vector3.new(0, Pose.Hinge[kind][1], Pose.Hinge[kind][2]), 0.03)
		for n, p in Pose.Locks[kind] do
			same("Mala" .. kind, "Cadeado" .. n, Vector3.new(p[1], p[2], p[3]), 0.03)
		end
	end
end
