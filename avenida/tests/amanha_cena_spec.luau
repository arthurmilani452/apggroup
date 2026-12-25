-- A MALA DO AMANHÃ de perto (Config.Tomorrow): as peças simples (MalaLook), o lugar dela na bancada e na cabeça do Zé (MalaPose) e a cena de abrir
-- (MalaActs): a lua que dorme na tranca acorda e vai embora. As mesmas provas das quatro do sorteio (malas_cena_spec).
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
	local K, C = "Amanha", Config.Malas

	local function finite(cf)
		for _, v in { cf:GetComponents() } do
			if v ~= v or math.abs(v) > 1e4 then
				return false
			end
		end
		return true
	end
	local file = serde.decode("json", t.readFile("avenida/tools/preview/boneco_r15.json"))
	local joints = {}
	for name, j in file.joints do
		joints[name] = { C0 = CFrame.new(j[3][1], j[3][2], j[3][3]), C1 = CFrame.new(j[4][1], j[4][2], j[4][3]), From = j[1], To = j[2] }
	end
	local prize = Vector3.new(1.4, 1.4, 1)
	local RIG = { Stand = file.hip + 1, Scale = 1, Joints = joints, Item = prize }
	local HOME = CFrame.new(0.5, -Pose.Top, -4.5)
	local function at(now, over)
		local opts = { Slot = 2, Rig = RIG, Home = HOME, Aspect = 16 / 9, Prize = prize }
		for k, v in over or {} do
			opts[k] = v
		end
		return Acts.At(K, now, opts)
	end

	-- as peças: cabe no lugar das outras, e tem a janela, a lua e as duas caras dela ---------------------------------------------
	local size = Pose.Box(Look, nil, "MalaAmanha")
	t.check(size.X <= 2.35 and size.Y <= 1.75 and size.Z <= 1.4, "cabe no lugar das outras: " .. tostring(size))
	local labels = {}
	for _, p in Look.Get("MalaAmanha") do
		labels[p.Label] = true
	end
	for _, name in { "Corpo", "Tampa", "Alca", "Brilho", "Cadeado1", "Janela", "Sono", "Acordada" } do
		t.check(labels[name], "tem o rótulo " .. name)
	end
	t.eq(#Pose.Locks[K], 1, "uma tranca só")
	t.check(Config.Models.MalaAmanha > 0 and Config.Models.MalaEtiqueta > 0, "os dois modelos já subiram (os rótulos deles são estes mesmos: test_amanha_modelo)")
	t.check(#(Look.Get("MalaEtiqueta") or {}) > 0, "a plaquinha do nome tem peças")
	-- a janela fica na tampa, inteira, e o vulto cabe nela
	local w = Pose.Window
	local ring = 0
	for _, p in Look.Get("MalaAmanha") do
		if p.Label == "Janela" then
			ring = math.max(ring, p.Size[2])
			t.check(math.abs(p.At[1] - w[1]) < 0.01 and math.abs(p.At[2] - w[2]) < 0.01, "a janela é redonda e tem um meio só")
		end
	end
	t.check(ring >= 0.7, "a janela é grande: " .. ring)
	t.check(w[4] < ring and w[4] > ring * 0.5, "o vulto cabe na janela, e enche ela")

	for _, id in C.Finds do -- o vulto de cada um dos oito: no meio da janela, inteiro e sem espetar para a frente
		local box, mid = Pose.Box(Look, nil, "Achado" .. id.Id)
		local spot, k = Pose.Shade(box, mid)
		local middle = spot * CFrame.new(mid * k)
		t.check(math.abs(middle.X - w[1]) < 1e-3 and math.abs(middle.Y - w[2]) < 1e-3, id.Id .. ": no meio da janela")
		t.check(math.max(box.X, box.Y) * k <= ring - 0.15, id.Id .. ": dentro do aro")
		t.check(box.Z * k / 2 < 0.36, id.Id .. ": sem espetar para a frente: " .. box.Z * k / 2)
	end
	t.eq(Pose.Still(K, false).Acordada, false, "trancada: a lua dorme")
	t.eq(Pose.Still(K, true).Sono, false, "destrancada: a lua acorda")
	t.eq(Pose.Still("Rara", true), nil, "as outras: nada muda")
	t.eq(Pose.Still("Rara", false).Brilho, false, "as outras: a luz só depois de destrancada")

	-- com a bancada cheia, ela espera na cabeça do Zé: embaixo do letreiro e acima dos olhos dele
	local held = Pose.Held
	t.check(held[2] > 6.1 and held[2] + size.Y * held[4] < 9.8, "na cabeça dele, embaixo do letreiro")
	t.check(size.X * held[4] < 1.6, "menor que na bancada")
	for i = 0, 200 do
		local ze = Pose.Frames(Pose.Idle(i * 0.77, { 1, 2, 3 }, {}))
		local base = ze.At * Pose.Crown(ze.Moves)
		t.check(finite(base) and base.Position.Y > 5 and base.Position.Y < 8, "ela acompanha a cabeça: y = " .. base.Position.Y)
	end

	-- a cena --------------------------------------------------------------------------------------------------------------------
	local len = Acts.Length[K]
	t.eq(len, 3, "três segundos: um tiquinho a mais que a comum")
	t.check(Acts.Grab[K] < len and Acts.Big[K] >= 1.4 and Acts.Light[K] ~= nil, "as contas do prêmio dela")
	local bursts = 0
	for _, beat in Acts.Beats[K] do
		t.check(beat[1] >= 0 and beat[1] <= len and Acts.Sounds[beat[2]] ~= nil, "batida com som: " .. beat[2])
		bursts += if beat[2] == "Lock" or beat[2] == "Wake" then 1 else 0
	end
	t.eq(bursts, 1, "a lua acorda uma vez")
	local M, R = Layout.Malas, Layout.Room
	local room = CFrame.new(M.X, 0, M.Z) * CFrame.Angles(0, math.rad(M.Yaw), 0) * Pose.Slot(2)
	for slot = 1, 3 do
		for _, aspect in { 16 / 9, 4 / 3, 2.1, 375 / 812 } do
			for step = 0, 60 do
				local now = len * step / 60
				local s = at(now, { Slot = slot, Aspect = aspect })
				t.check(finite(s.Camera) and finite(s.Case) and finite(s.Prize) and finite(s.Other), "números em ordem em " .. now)
				local eye = (room * s.Camera).Position
				t.check(eye.X > R.X0 + 0.6 and eye.X < R.X1 - 0.6 and eye.Z < R.Z1 - 0.6 and eye.Z > R.Z0 + 0.6 and eye.Y > 0.3 and eye.Y < R.H - 0.5, "a câmera dentro do salão em " .. now)
				t.check(s.Dim >= 0 and s.Dim <= 0.95 and s.Glare >= 0 and s.Glare <= 1, "escuro e clarão de 0 a 1")
				t.check(#s.Draw.Parts <= 190 and #s.Draw.Shafts <= 60 and #s.Draw.Lamps <= 8, string.format("em %.2f: %d peças, %d feixes, %d luzes", now, #s.Draw.Parts, #s.Draw.Shafts, #s.Draw.Lamps))
				t.check(#at(now, { Slot = slot, Aspect = aspect, Low = true }).Draw.Parts <= #s.Draw.Parts, "gráficos leves nunca desenham mais")
				for _, p in s.Draw.Parts do
					t.check(finite(p.At), "peça em ordem")
				end
				if slot == 2 and aspect == 16 / 9 then
					for level, solids in Layout.Solids do
						for _, b in solids do
							t.check(eye.X < b[1] - 0.3 or eye.X > b[2] + 0.3 or eye.Y < b[3] - 0.3 or eye.Y > b[4] + 0.3 or eye.Z < b[5] - 0.3 or eye.Z > b[6] + 0.3, "a câmera não entra em móvel da casa " .. level)
						end
					end
				end
			end
		end
	end
	-- a lua: dorme até a martelada; aí abre o olho, sobe e some lá em cima
	local first, last = at(0), at(len)
	t.eq(first.Moves.Cadeado1, nil, "no começo ela está na tranca")
	t.check(first.Moves.Acordada == false and first.Moves.Sono == nil, "dormindo")
	local woke = at(1.1)
	t.check(woke.Moves.Sono == false and woke.Moves.Acordada ~= false, "a martelada acorda ela")
	local p = Vector3.new(Pose.Locks[K][1][1], Pose.Locks[K][1][2], Pose.Locks[K][1][3])
	local y = -1
	for step = 0, 10 do
		local s = at(1.02 + 0.09 * step)
		local moon = s.Case * s.Moves.Cadeado1 * p
		t.check(moon.Y > y, "ela só sobe: " .. moon.Y)
		t.eq(s.Moves.Acordada, s.Moves.Cadeado1, "a cara vai junto")
		y = moon.Y
	end
	t.check(y > 2.5, "e sai por cima: y = " .. y)
	t.check(last.Moves.Cadeado1 == false and last.Moves.Acordada == false and last.Moves.Sono == false, "no fim ela já foi embora")
	t.check(first.Dim > 0.2 or at(0.6).Dim > 0.2, "é noite enquanto ela dorme")
	t.check(last.Dim < 0.05, "e amanhece quando a mala abre")
	t.eq(at(1.5).Moves.Janela, at(1.5).Moves.Tampa, "a janela é da tampa: abre com ela")
	t.check(last.Moves.Tampa ~= nil and math.abs(last.PrizeScale - 1) < 1e-3 and first.PrizeScale < 0.6, "a tampa abre e o prêmio sai inteiro")
	-- o último segundo é do prêmio: parado, de frente e grande, com o Zé na tela
	local spot, seen, steps = nil, 0, 0
	local function onScreen(s, q)
		local v = s.Camera:PointToObjectSpace(q)
		local k = math.tan(math.rad(s.Fov / 2))
		return v.X / -v.Z / (k * 16 / 9), v.Y / -v.Z / k
	end
	for step = 0, 80 do
		local now = len * step / 80
		local s = at(now)
		if now >= 0.4 then
			local ze = Pose.Frames(s.Ze, s.Tool)
			local u, v = onScreen(s, Pose.Slot(2):Inverse() * ze.At * ze.Moves.Cabeca * Vector3.new(0, 5.6, -0.4))
			steps += 1
			seen += if math.abs(u) < 0.95 and math.abs(v) < 0.95 then 1 else 0
		end
		if now >= 2 then
			local mid = s.Prize * CFrame.new(0, prize.Y / 2, 0)
			spot = spot or mid.Position
			t.check((mid.Position - spot).Magnitude < 0.45, "o prêmio fica parado em " .. now)
			t.check(math.deg(math.acos(math.clamp(mid.LookVector:Dot((s.Camera.Position - mid.Position).Unit), -1, 1))) < 38, "o prêmio de frente em " .. now)
			local _, low = onScreen(s, s.Prize.Position)
			local _, high = onScreen(s, (s.Prize * CFrame.new(0, prize.Y, 0)).Position)
			t.check((high - low) / 2 > 0.17 and low > -0.78 and high < 0.86, string.format("o prêmio grande e entre as faixas em %.2f (%.2f a %.2f)", now, low, high))
			t.check(s.Glare < 0.08, "sem clarão em cima do prêmio")
		end
	end
	t.check(seen / steps > 0.9, "o Zé aparece do começo ao fim")
	-- até três clarões em qualquer segundo
	local peaks, low, high, rising = 0, 0, 0, true
	for step = 0, math.floor(len * 120) do
		local glare = at(step / 120).Glare
		if rising then
			high = math.max(high, glare)
			if high - low >= 0.1 and high - glare >= 0.1 then
				peaks, rising, low = peaks + 1, false, glare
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
	t.check(peaks <= 3, "sem pisca-pisca: " .. peaks)
	-- menos movimento: a lua some, a tampa abre com a janela e o prêmio aparece
	local calm = Acts.Calm(K, Acts.CalmLength)
	t.check(calm.Moves.Cadeado1 == false and calm.Moves.Sono == false and calm.Moves.Acordada == false, "menos movimento: sem a lua na tranca")
	t.check(calm.Moves.Janela == calm.Moves.Tampa and calm.Moves.Tampa ~= nil and calm.PrizeScale > 0.99, "menos movimento: a tampa abre com a janela")
	t.eq(Acts.Calm("Comum", 1).Moves.Janela, nil, "as outras não têm janela")

	-- as quatro do sorteio não mudaram ------------------------------------------------------------------------------------------
	for kind, want in { Comum = 2.6, Rara = 3.4, Epica = 4.4, Lendaria = 5.8 } do
		t.eq(Acts.Length[kind], want, kind .. ": a duração de sempre")
		t.eq(Acts.At(kind, 1, { Slot = 2, Rig = RIG, Home = HOME, Prize = prize }).Moves.Sono, nil, kind .. ": sem lua")
	end
	local lock = Acts.At("Comum", 1.3, { Slot = 2, Rig = RIG, Home = HOME, Prize = prize }).Moves.Cadeado1
	t.check(lock ~= nil and lock ~= false, "o cadeado da comum continua voando")

	-- o modelo do Blender, quando existir, tem as mesmas juntas
	for _, row in serde.decode("json", t.readFile("avenida/art/blender/out/models.json")) do
		if row.name == "MalaAmanha" then
			for label, q in { Tampa = { 0, Pose.Hinge[K][1], Pose.Hinge[K][2] }, Cadeado1 = Pose.Locks[K][1] } do
				local spin = row.spin_axes[label]
				t.check(spin ~= nil and (Vector3.new(spin.point[1], spin.point[2], spin.point[3]) - Vector3.new(q[1], q[2], q[3])).Magnitude < 0.03, "a junta do modelo é a do código: " .. label)
			end
		end
	end
end
