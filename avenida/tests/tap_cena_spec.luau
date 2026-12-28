--[[
	O gatinho do GATO DA MÁQUINA em movimento (Shared/TapActs), só com contas: as juntas não soltam, as presas não saem da máquina, as patas não afundam no chão, a
	fuga não dá pulo de um quadro para o outro e acaba dentro do bueiro, e o fio cresce e recolhe inteiro.
]]
return function(t)
	local roblox = require("@lune/roblox")
	local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
	t.env.CFrame, t.env.Vector3 = CFrame, Vector3
	local Acts = t.require("ReplicatedStorage/Shared/TapActs")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local L, C = Config.TapLook, Config.Tap
	local STEP = 1 / 60

	local function near(a: number, b: number, far: number, label: string)
		t.check(math.abs(a - b) <= far, `{label}: esperado {b}, veio {a}`)
	end
	-- pontos do modelo: as solas (a ponta e o calcanhar de cada pata), a tomada do rabo, as orelhas, a chave e o focinho
	local SOLES = { PataFE = { -0.315, -0.31 }, PataFD = { 0.315, -0.31 }, PataTE = { -0.315, 0.36 }, PataTD = { 0.315, 0.36 } }
	local TIPS = { Rabo = { 0, 2.02, 1.565 }, Cabeca = { 0.62, 2.46, -0.62 }, Chave = { 0.4, 1.85, 0.085 }, Queixo = { 0, 1.1, -1.25 } }
	local function soles(pose): { number } -- a altura da mais baixa de cada pata
		local moves, out = Acts.Moves(pose), {}
		for label, at in SOLES do
			local low = math.huge
			for _, dz in { -0.24, 0.16 } do
				low = math.min(low, (moves[label] * Vector3.new(at[1], 0, at[2] + dz)).Y)
			end
			table.insert(out, low)
		end
		table.sort(out)
		return out
	end

	------------------------------------------------ as juntas: o ponto de giro de cada peça está no mesmo lugar da peça que a segura
	local odd = { HeadX = 20, HeadY = -30, HeadZ = 8, Jaw = -30, BodyX = -12, BodyZ = 5, Up = 0.3, FE = 60, FD = 40, TE = -50, TD = -30, TailX = -20, TailY = 12, Key = 70, Blink = 1 }
	local moves = Acts.Moves(odd)
	for _, joint in L.Cat do
		if joint.Parent then
			local at = Vector3.new(joint.At[1], joint.At[2], joint.At[3])
			t.check((moves[joint.Label] * at - moves[joint.Parent] * at).Magnitude < 1e-4, joint.Label .. ": não solta de " .. joint.Parent)
		end
	end
	t.eq(Acts.Moves({}).Pisca, false, "de olho aberto, a pálpebra não aparece")
	t.check(Acts.Moves({}).Astuto ~= false and Acts.Moves({ Wide = 1 }).Astuto == false, "meio olho de quem está aprontando; no susto, arregala")
	for _, low in soles({}) do
		near(low, 0, 1e-4, "parado, as quatro patas no chão")
	end

	------------------------------------------------ na caixinha: sem tranco, dentro do buraco, com e sem medo
	local seen = { out = 0, left = 0, right = 0, blink = 0 }
	for _, mood in { { 0, 0 }, { 1, 0 }, { 0, 1 }, { 1, 1 } } do
		local lastOut, last = Acts.Peek(0, mood[1], mood[2])
		for i = 1, 60 * 16 do
			local out, pose = Acts.Peek(i * STEP, mood[1], mood[2])
			t.check(out >= 0 and out <= 0.42, "a cabeça fica no buraco: " .. out)
			t.check(math.abs(out - lastOut) < 0.06 and math.abs(pose.HeadY - last.HeadY) < 8, "sem tranco")
			t.eq((pose.Wide or 0) > 0.5, mood[1] + mood[2] > 0, "com medo, o olho arregala")
			t.check(math.abs(pose.HeadY) <= 40 and math.abs(pose.HeadX) <= 26 and pose.Jaw <= 0.01 and pose.Jaw >= -45, "a cabeça vira só o que dá")
			lastOut, last = out, pose
			if mood[1] == 0 and mood[2] == 0 then
				seen.out += if out > 0.28 then STEP else 0
				seen.left, seen.right = math.min(seen.left, pose.HeadY), math.max(seen.right, pose.HeadY)
				seen.blink += pose.Blink
			end
		end
	end
	t.check(seen.out > 4 and seen.out < 8, "põe a cara para fora de vez em quando: " .. seen.out)
	t.check(seen.left < -25 and seen.right > 25 and seen.blink > 4, "olha para os dois lados e pisca")
	local brave, shy, pulled = Acts.Peek(1.2, 0, 0), Acts.Peek(1.2, 1, 0), Acts.Peek(6, 1, 1)
	t.check(shy < 0.05 and brave > 0.3 and pulled > 0.3, "com medo ele some no fundo; puxando o fio, a cara sai")

	------------------------------------------------ a mordida em cada máquina: as presas não saem do lugar e as patas ficam no chão
	t.eq(#L.Bite, #Config.PlotLook.Mint.Stages, "um lugar de morder para cada máquina")
	for n, row in L.Bite do
		local wide, watched, last = 0, 0, nil
		for i = 0, 60 * 9 do
			local at, pose = Acts.Bite(i * STEP, row[2], -70)
			t.check(last == nil or math.abs(pose.HeadY - last) < 9, "vira a cara sem tranco")
			last = pose.HeadY
			if pose.HeadY == 0 then
				local tip = at * (Acts.Moves(pose).Cabeca * Vector3.new(0, 1.055, -1.265) * L.Size)
				near(tip.X, 0, 0.001, "máquina " .. n .. ": as presas no lugar (x)")
				near(tip.Y, row[2], 0.13, "máquina " .. n .. ": as presas na altura")
				near(tip.Z, 0, 0.001, "máquina " .. n .. ": as presas no lugar (z)")
				wide = math.max(wide, math.abs(pose.HeadZ))
			else
				watched += STEP
			end
			local feet = soles(pose)
			t.check(feet[1] > -0.13 and feet[2] < 0.16, `máquina {n}: as patas no chão ({feet[1]}, {feet[2]})`)
		end
		t.check(wide > 5 and wide < 14, "sacode a cabeça feito quem não larga: " .. wide)
		t.check(watched > 1 and watched < 4, "e de vez em quando olha para quem chegou: " .. watched)
	end
	-- o rabo-fio: sai das costas, encosta no chão, não afunda e entra na parede do salão
	local machine = CFrame.new(18.2, 260, -5.5) * CFrame.Angles(0, math.pi, 0)
	for n, row in L.Bite do
		local root, pose = Acts.Bite(0.4, row[2])
		local at = machine * CFrame.new(row[1], 0, row[3]) * CFrame.Angles(0, math.pi + math.rad(row[4]), 0) * root
		local cord = Acts.Cord(at, pose, machine)
		local start, stop = at * (Vector3.new(0, 0.84, 0.5) * L.Size), machine * Vector3.new(L.Cord.At[1], L.Cord.At[2], L.Cord.At[3])
		t.check((cord[1] - start).Magnitude < 0.6 and (cord[#cord] - stop).Magnitude < 0.5, `máquina {n}: do rabo dele à parede`)
		local down = 0
		for i, point in cord do
			local high = point.Y - 260
			t.check(high > L.Cord.Radius - 0.07 and high < 2.6, `máquina {n}: o fio fica acima do chão ({high})`)
			down += if high < L.Cord.Radius + 0.08 then 1 else 0
			if i > 2 then
				local a, b = cord[i - 1] - cord[i - 2], point - cord[i - 1]
				t.check(a.Unit:Dot(b.Unit) > 0.5, `máquina {n}: sem quina no ponto {i} ({a.Unit:Dot(b.Unit)})`)
			end
		end
		t.check(down > 6 and #cord < 60, `máquina {n}: deitado no chão ({down} de {#cord})`)
	end

	------------------------------------------------ sai da mão, voa e morde; no fim, larga
	local k0, high0 = Acts.Enter(0)
	t.check(k0 == 0 and high0 == 0, "começa na mão")
	local lastK, top, s = 0, 0, 0
	while true do
		local k, high = Acts.Enter(s)
		if not k then
			break
		end
		t.check(k >= lastK and k <= 1.001, "vai sem voltar")
		lastK, top, s = k, math.max(top, high), s + STEP
	end
	t.check(lastK > 0.95 and top > 1.5 and s < 0.7, "chega em meio segundo, por cima")
	s = 0
	while Acts.Quit(s) do
		local away, high, pose = Acts.Quit(s)
		t.check(away >= 0 and high >= 0 and soles(pose)[1] > -0.2, "larga e pula para trás")
		s += STEP
	end
	t.check(s > 0.5 and s < 1, "e some logo")

	------------------------------------------------ a fuga, das quatro casas
	local beats = Acts.EscapeBeats
	local steps = tonumber(string.match(t.readFile("avenida/art/sons/disputa.py"), "GALOPE, CORRE = [%d%. /]+, ([%d%.]+)"))
	t.check(steps ~= nil and math.abs(beats.Dive - beats.Run - steps) < 0.05, "o som das patinhas dura a corrida: " .. beats.Dive - beats.Run)
	t.check(Acts.EscapeTime < 4.2, "a fuga é curta: " .. Acts.EscapeTime)
	for level, box in C.Box do
		for _, look in { 180, 120, 240 } do
			local label = `casa {level}, olhando para {look}`
			local last, order, i = nil, {}, 0
			local fastest, wet, crossed = 0, false, false
			while true do
				local now = i * STEP
				local step = Acts.Escape(now, box, look)
				if not step then
					break
				end
				if order[#order] ~= step.Beat then
					table.insert(order, step.Beat)
				end
				t.check(step.Beat == "gone" or step.Pose.Wide == 1, label .. ": foge de olho arregalado")
				if last and step.Beat ~= "gone" then
					local way = math.sqrt((step.X - last.X) ^ 2 + (step.Z - last.Z) ^ 2 + (step.High - last.High) ^ 2) / STEP
					fastest = math.max(fastest, way)
					t.check(way < 40, `{label}: sem pulo aos {now} s ({way} studs/s)`)
					local spun = math.abs((step.Yaw - last.Yaw + 180) % 360 - 180)
					t.check(spun < 20, `{label}: vira sem tranco aos {now} s ({spun} graus)`)
					if step.Beat == "run" and now > beats.Run + 0.15 then
						local dx, dz = step.X - last.X, step.Z - last.Z
						local yaw = math.rad(step.Yaw)
						t.check((-math.sin(yaw) * dx - math.cos(yaw) * dz) / math.sqrt(dx * dx + dz * dz) > 0.99, label .. ": corre de frente")
					end
				end
				if step.Beat == "land" or step.Beat == "meow" or step.Beat == "run" then
					local low = soles(step.Pose)[1] * step.Scale + step.High
					t.check(low > -0.12, `{label}: as patas não afundam aos {now} s ({low})`)
					t.check(math.abs(step.X) < 4 - 0.3 and step.Z > 2.4, label .. ": em cima da passarela")
				end
				if step.Beat == "run" and step.Lid > 0.98 then -- a tampa escorregou para o lado, bem no caminho dele: ele sobe nela
					local k = L.Escape.Hole[3]
					local far = math.sqrt((step.X - L.Escape.Hole[1] - Acts.Slide * k) ^ 2 + (step.Z - L.Escape.Hole[2]) ^ 2)
					if far < 1.2 * k then
						crossed = true
						local low = soles(step.Pose)[1] * step.Scale + step.High
						t.check(low > 0.2 * k, `{label}: as patas em cima da tampa, e não dentro ({low})`)
					end
				end
				if step.Beat == "dive" then
					wet = true
					t.check(step.Lid > 0.98 and step.Pit > 0.98, label .. ": o bueiro já está aberto")
				end
				t.check(step.Door >= 0 and step.Door < 140, label .. ": a porta")
				last, i = step, i + 1
			end
			t.eq(table.concat(order, " "), "box leap land meow run dive gone", label)
			t.check(crossed, label .. ": passa por cima da tampa")
			t.check(wet and fastest > Config.TapLook.Escape.Run * 0.98, label .. ": corre de verdade")
			t.check(last.Pit < 0.05 and last.Lid < 0.01, label .. ": o bueiro fecha e some")
			-- no fim do mergulho, nada dele ficou para fora do buraco
			local under = Acts.Escape(beats.Lid - 0.265, box, look)
			local place = Acts.Moves(under.Pose)
			t.eq(under.Beat, "dive", label)
			for name, at in TIPS do
				local y = (place[name] * Vector3.new(at[1], at[2], at[3])).Y * under.Scale + under.High
				t.check(y < 0.1, `{label}: {name} ficou para fora ({y})`)
			end
		end
	end

	------------------------------------------------ o fio: cresce, fica, recolhe para a casa do ladrão
	local before = 0
	for i = 0, 200 do
		local a, b = Acts.Wire(i * STEP, 300, nil)
		t.check(a == 0 and b >= before and b <= 300, "cresce")
		before = b
	end
	t.eq(before, 300, "chega lá")
	local from = 0
	for i = 0, 80 do
		local a, b = Acts.Wire(90, 300, i * STEP)
		t.check(a >= from and a <= b and b == 300, "recolhe para o ladrão")
		from = a
	end
	t.eq(from, 300, "e não sobra nada")
	for i = 0, 600 do
		local at, size = Acts.Note(i * STEP, 2, 7, 280)
		t.check(at >= 0 and at < 280 and size >= 0 and size <= 1 and (at > 1.5 or size == 0) and (at < 278 or size == 0), "a notinha some nas pontas")
	end
	local one, two = Acts.Note(1, 1, 7, 280), Acts.Note(1.1, 1, 7, 280)
	near(two - one, L.Notes[2] * 0.1, 1e-6, "e anda da vítima para o ladrão")
end
