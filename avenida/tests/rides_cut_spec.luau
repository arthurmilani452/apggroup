--[[
	A cena de quem abriu um veículo (Shared/RideCut, com os números do Config.FX.Rides.Scene): a caixa cai, pousa e abre sem pular de um quadro para o outro nem
	furar o chão, o veículo acaba de onde o RideMoves.Mount sai, e a câmera mostra quem importa em qualquer tela. Usa o CFrame do @lune/roblox.
]]
local roblox = require("@lune/roblox")

return function(t)
	t.env.CFrame, t.env.Vector3 = roblox.CFrame, roblox.Vector3
	local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Cut = t.require("ReplicatedStorage/Shared/RideCut")
	local Kit = t.require("ReplicatedStorage/Shared/RideMovesKit")
	local Moves = t.require("ReplicatedStorage/Shared/RideMoves")
	local Opening = t.require("ReplicatedStorage/Shared/OpeningRules")
	local S, SCENE = Config.FX.Rides.Scene, Config.Rides.Scene
	local DT = 1 / 60

	-- a ordem das coisas, dentro dos três segundos
	local order = { 0, S.Open, S.Land, S.Knock[1], S.Knock[2], S.Burst, S.Burst + S.Fall, S.Out, SCENE.Mount, SCENE.Mount + Config.FX.Rides.Mount, SCENE.Time }
	for i = 2, #order do
		t.check(order[i] > order[i - 1], "a cena fora de ordem no passo " .. i)
	end
	t.check(SCENE.Time <= 3, "a cena tem até três segundos")
	t.eq(Moves.Has("Caixa"), false, "ninguém anda na caixa")
	for _, label in { "Fundo", "ParedeF", "ParedeT", "ParedeE", "ParedeD", "Tampa", "Sol", "Mico" } do
		local found = false
		for _, j in Kit.Shape("Caixa").Joints do
			found = found or j.Label == label
		end
		t.check(found, "a caixa perdeu a junta " .. label)
	end

	-------------------------------------------------------------------
	-- a caixa
	-------------------------------------------------------------------
	local function spot(c: any, label: string, at: any): any
		return c.At * ((c.Moves[label] or CFrame.new()) * at)
	end
	local CORNERS = { Vector3.new(2.2, 0, 2.2), Vector3.new(-2.2, 0, 2.2), Vector3.new(2.2, 0, -2.2), Vector3.new(-2.2, 0, -2.2) }
	local TIPS = { ParedeF = Vector3.new(0, 3.7, -2.1), ParedeT = Vector3.new(0, 3.7, 2.1), ParedeE = Vector3.new(-2.1, 3.7, 0), ParedeD = Vector3.new(2.1, 3.7, 0) }
	local WATCH = { Fundo = Vector3.new(2.2, 0, 2.2), ParedeF = TIPS.ParedeF, ParedeT = TIPS.ParedeT, ParedeE = TIPS.ParedeE, ParedeD = TIPS.ParedeD, Tampa = Vector3.new(2.2, 4, 0), Sol = Cut.Top, Mico = Vector3.new(0.9, 6.6, -0.95) }
	local last = {} :: any
	local lowest, fastest, where = math.huge, 0, ""
	for i = 0, math.floor(SCENE.Time / DT) do
		local at = i * DT
		local c = Cut.Crate(at, S)
		for _, corner in CORNERS do
			lowest = math.min(lowest, spot(c, "Fundo", corner).Y)
		end
		for label, tip in TIPS do
			t.check(spot(c, label, tip).Y > -0.12, "a parede " .. label .. " entrou no chão aos " .. at)
		end
		for label, point in WATCH do
			local now = spot(c, label, point)
			if last[label] then
				local jump = (now - last[label]).Magnitude
				if jump > fastest and not (at > S.Burst and (label == "Mico" or label == "Sol" or label == "Tampa")) then
					fastest, where = jump, label .. " aos " .. string.format("%.2f", at)
				end
				t.check(jump < 2.6, label .. " pulou " .. jump .. " aos " .. at)
			end
			last[label] = now
		end
		t.check(c.Fat > 0.85 and c.Fat < 1.15 and c.Tall > 0.78 and c.Tall < 1.12, "amassada demais aos " .. at)
		t.check(c.Sun > 0.1 and c.Sun < 1.35, "o guarda-sol aos " .. at .. ": " .. c.Sun)
	end
	print(string.format("     a caixa: o mais baixo %.3f, o maior passo num quadro %.2f (%s)", lowest, fastest, where))
	t.check(lowest > -0.05, "a caixa furou o chão: " .. lowest)
	local first, landed, opened = Cut.Crate(0, S), Cut.Crate(S.Land + 0.001, S), Cut.Crate(S.Burst + S.Fall + 0.35, S)
	t.check(first.At.Y > 25 and first.Sun < 0.3, "ela vem de fora da tela, com o guarda-sol fechado")
	t.check(math.abs(landed.At.Y) < 0.05 and math.abs(landed.At.Z - S.Back) < 0.3 and landed.At.UpVector.Y > 0.999, "pousa em pé, atrás da pessoa")
	t.check(math.abs(Cut.Crate(S.Open + 0.25, S).Sun - 1) < 0.35, "o guarda-sol abriu")
	for label, tip in TIPS do
		local now = spot(opened, label, tip)
		t.check(now.Y < 0.4, "a parede " .. label .. " não deitou: " .. now.Y)
		t.check((now - Vector3.new(0, 0, S.Back)).Magnitude > 4.5, "a parede " .. label .. " caiu para dentro")
	end
	t.check(spot(Cut.Crate(S.Burst + 0.8, S), "Tampa", Vector3.new(0, 4, 0)).Y > 22, "a tampa vai embora para o alto")
	t.eq(Cut.Crate(S.Burst + 0.5, S).Up, true); t.eq(Cut.Crate(SCENE.Time, S).Up, false)

	-------------------------------------------------------------------
	-- o veículo
	-------------------------------------------------------------------
	t.eq((Cut.Ride(S.Burst - 0.01, S)), nil, "antes de abrir, ele está lá dentro")
	local before: any = nil
	for i = 0, math.floor((SCENE.Mount - S.Burst) / DT) do
		local at = S.Burst + i * DT
		local cf, size = Cut.Ride(at, S)
		t.check(cf.Y >= 0 and size > 0.25 and size < 1.25, "o veículo aos " .. at .. ": altura " .. cf.Y .. ", tamanho " .. size)
		if before then
			t.check((cf.Position - before.Position).Magnitude < 1.3, "o veículo pulou aos " .. at)
			t.check(math.acos(math.clamp(cf.LookVector:Dot(before.LookVector), -1, 1)) < math.rad(40), "o veículo rodou de uma vez aos " .. at)
		end
		before = cf
	end
	local start, small = Cut.Ride(S.Burst, S)
	t.check(math.abs(start.Z - S.Back) < 0.01 and small < 0.5, "sai de dentro da caixa, pequeno")
	local final, whole = Cut.Ride(SCENE.Mount, S)
	local rider = Moves.New("Bicicleta", 0.3)
	Moves.Mount(rider)
	Moves.Step(rider, { Speed = 0, Turn = 0, Rise = 0, Ground = true, Height = 0, Gravity = 196.2 }, 1e-3, Config.FX.Rides)
	-- o corpo não importa: só de onde o veículo sai
	local prova = require("@lune/luau").load(t.readFile("avenida/tests/veiculo_prova.luau"), { debugName = "veiculo_prova" })()
	local _, rigOf = prova(t, {})
	local base = Moves.Solve(rigOf(1, 1), rider).Base
	t.check(math.abs(whole - 1) < 0.01 and (final.Position - base.Position - Vector3.new(0, final.Y - base.Y, 0)).Magnitude < 0.4 and math.abs(final.Y - base.Y) < 0.6,
		"o de verdade sai de outro lugar: " .. tostring(final.Position) .. " e " .. tostring(base.Position))
	t.check(final.LookVector.Z < -0.99, "e já virado para a frente")

	-------------------------------------------------------------------
	-- a pessoa: o susto e a festa, com o pé no chão fora dos dois pulos, e de pé na hora de subir
	-------------------------------------------------------------------
	local Clips = t.require("ReplicatedStorage/Shared/BodyClips")
	local clip = Cut.Clip(S, SCENE.Mount)
	local rig, build = rigOf(1, 1)
	local JUMPS = { { S.Land, S.Land + 0.24 }, { S.Burst + 0.3, S.Out + 0.16 } }
	local deep, float, when = 0, 0, ""
	local still = {} :: any
	for i = 0, math.floor(SCENE.Mount / DT) do
		local at = i * DT
		local pose = Clips.Sample(clip, at, {})
		local joints = {}
		for _, name in Moves.Joints do
			local v = pose[name] or { 0, 0, 0 }
			joints[name] = CFrame.Angles(v[1], v[2], v[3])
		end
		local v = pose.Root
		joints.Root = CFrame.new(v[4], v[5], v[6]) * CFrame.Angles(v[1], v[2], v[3])
		local parts = build(joints)
		local low = math.huge
		for _, name in { "RightFoot", "LeftFoot" } do
			low = math.min(low, (parts[name] * Vector3.new(0, -0.156, 0)).Y + rig.Feet)
		end
		local air = false
		for _, w in JUMPS do
			air = air or (at > w[1] and at < w[2])
		end
		deep = math.min(deep, low)
		if not air and low > float then
			float, when = low, string.format("%.2f", at)
		end
		for name, joint in joints do
			if still[name] then
				local _, turn = (still[name]:Inverse() * joint):ToAxisAngle()
				t.check(math.abs(turn) < math.rad(38), name .. " rodou de uma vez aos " .. at)
			end
			still[name] = joint
		end
	end
	print(string.format("     a pessoa: o pé mais fundo %.2f, o mais solto fora dos pulos %.2f (aos %s)", deep, float, when))
	t.check(deep > -0.14 and float < 0.14, "o pé da pessoa: " .. deep .. " a " .. float)
	for name, joint in still do
		local _, turn = joint:ToAxisAngle()
		t.check(string.find(name, "Shoulder") ~= nil or string.find(name, "Elbow") ~= nil or math.abs(turn) < math.rad(6), "na hora de subir ela está de pé: " .. name)
	end

	-------------------------------------------------------------------
	-- a câmera
	-------------------------------------------------------------------
	-- onde um ponto cai na tela: -1 a 1; as faixas pretas comem o alto e o pé
	local BAR = 1 - 2 * Config.Cutscenes.BarFrac
	local function on(at: number, point: any, aspect: number): (number, number)
		local eye, look, lens = Cut.Eye(at, S)
		local cam = CFrame.lookAt(eye, look)
		local p = cam:PointToObjectSpace(point)
		local half = math.tan(math.rad(Opening.Fov(lens, aspect)) / 2)
		return p.X / (-p.Z * half * aspect), p.Y / (-p.Z * half)
	end
	local HEAD, KNEE = Vector3.new(0, 4.9, 0), Vector3.new(0, 1.4, 0)
	local SEE = {
		{ S.Open + 0.1, Vector3.new(0, 8, S.Back), "a caixa caindo" }, { S.Land, Vector3.new(0, 3, S.Back), "a caixa no chão" }, { S.Land, HEAD, "a cabeça no pouso" }, { S.Burst, HEAD, "a cabeça no estouro" },
		{ S.Burst, Vector3.new(0, 4, S.Back), "a caixa estourando" }, { S.Out, Vector3.new(0, 2, S.Slide), "o veículo no chão" }, { S.Out, HEAD, "a cabeça" }, { SCENE.Mount + 0.3, Vector3.new(0, 7, 0), "o salto" },
		{ SCENE.Time, Vector3.new(0, 6.2, 0), "a cabeça de quem já está em cima" }, { SCENE.Time, KNEE, "as rodas" }, { SCENE.Time, Vector3.new(0, 1.5, 2.6), "a traseira" }, { SCENE.Time, Vector3.new(0, 1.5, -2.6), "a dianteira" },
	}
	for name, aspect in { computador = 16 / 9, celular = 812 / 375, em_pe = 375 / 812 } do
		for _, see in SEE do
			local x, y = on(see[1], see[2], aspect)
			t.check(math.abs(x) < 0.94 and y < BAR and y > -BAR, string.format("%s fora da tela (%s) aos %.2f: %.2f, %.2f", see[3], name, see[1], x, y))
		end
	end
	-- a pessoa (com os braços na cabeça ou para cima) não fica na frente da estrela: a caixa no chão quase inteira de fora, e o veículo novo inteiro, do estouro
	-- até a hora de subir
	local WIDE = 2.1
	local function apart(at: number, z: number, half: number, side: number): number -- quanto de uma coisa atrás dela aparece (0 a 1): o meio, o comprimento e a largura
		local eye, look, lens = Cut.Eye(at, S)
		local cam = CFrame.lookAt(eye, look)
		local her = cam:PointToObjectSpace(Vector3.new(0, 3.4, 0))
		local edge = (her.X - WIDE) / -her.Z
		local a, b = math.huge, -math.huge
		for _, p in { { -side, z - half }, { side, z - half }, { -side, z + half }, { side, z + half } } do
			local q = cam:PointToObjectSpace(Vector3.new(p[1], 2, p[2]))
			a, b = math.min(a, q.X / -q.Z), math.max(b, q.X / -q.Z)
		end
		return math.clamp((edge - a) / (b - a), 0, 1)
	end
	local tightest, when = 1, 0
	for i = math.floor((S.Land - 0.1) / DT), math.floor((SCENE.Mount - 0.05) / DT) do
		local at = i * DT
		local seen = if at < S.Burst then apart(at, S.Back, 2.2, 2.2) else 1
		if at > S.Burst + 0.2 then
			local ride = Cut.Ride(at, S)
			seen = if ride then apart(at, ride.Position.Z, 2.2, 0.9) else 1
		end
		if seen < tightest then
			tightest, when = seen, at
		end
		t.check(seen > 0.95, string.format("a pessoa tapa a estrela da cena aos %.2f: só se vê %.0f%%", at, seen * 100))
	end
	print(string.format("     o que mais se tapa da caixa e do veículo: aparece %.0f%% (aos %.2f)", tightest * 100, when))
	local eyeWas: any = nil
	for i = 0, math.floor(SCENE.Time / DT) do
		local at = i * DT
		local eye = Cut.Eye(at, S)
		t.check(eye.Y > 1.4 and eye.Y < 4.5, "a câmera na altura da pessoa, aos " .. at)
		t.check(eye.Magnitude > 7 and (eye - Vector3.new(0, 0, S.Back)).Magnitude > 9, "a câmera perto demais aos " .. at)
		if eyeWas then
			t.check((eye - eyeWas).Magnitude < 0.32, "a câmera pulou aos " .. at)
		end
		eyeWas = eye
	end
end
