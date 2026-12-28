--[[
	O TÊNIS DE OURO (Shared/ShoeActs e Config.ShoeLook), só as contas: parado ele mal se mexe e de vez em quando bate as asas; voa de uma esteira à outra sem dar
	pulo, de bico para onde vai, e assenta certo; as asas batem na junta, uma de cada lado; as pegadas saem uma de cada pé, viradas para onde a pessoa anda.
]]
local roblox = require("@lune/roblox")

return function(t)
	local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
	t.env.CFrame, t.env.Vector3 = CFrame, Vector3
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Acts = t.require("ReplicatedStorage/Shared/ShoeActs")
	local L = Config.ShoeLook
	local STEP = 1 / 60
	local function near(a: number, b: number, far: number, label: string)
		t.check(math.abs(a - b) <= far, `{label}: esperado {b}, veio {a}`)
	end
	local function turned(a: number, b: number): number
		return math.abs((a - b + 180) % 360 - 180)
	end

	------------------------------------------------ onde ele paira: um lugar para cada esteira que existe
	for _, kind in { "EsteiraGuarda", "EsteiraNova", "Esteira" } do
		for n = 1, #Config.Treadmill.Stages do
			local x, y = Acts.Perch(kind .. n)
			t.eq(x, L.Perch[kind][n][1], kind .. n)
			t.check(y > 8 and y < 20 and x < -3, `{kind}{n}: em cima do corpo dela`)
		end
	end
	for _, odd in { "Esteira", "", "EsteiraNova99", 7 } :: { any } do
		local x, y = Acts.Perch(odd)
		t.eq(x, L.Plain[1], "sem o modelo: em cima da tela dela")
		t.eq(y, L.Plain[2], "sem o modelo: em cima da tela dela")
	end
	local _, plain = Acts.Perch(nil)
	t.eq(plain, L.Plain[2], "sem nada")

	------------------------------------------------ parado: calmo, e de vez em quando bate as asas
	local last = Acts.Rest(0)
	local calm, lively, high = 0, 0, 0
	for i = 1, 60 * 30 do
		local now = Acts.Rest(i * STEP)
		t.check(math.abs(now.Up - last.Up) < 0.12 and math.abs(now.Wing - last.Wing) < 20 and turned(now.Yaw, last.Yaw) < 1, "sem tranco")
		t.check(now.Wing > -14 and now.Wing < 60 and now.Up > -0.2 and now.Up < 1.1, `dentro do jeito dele: {now.Wing} e {now.Up}`)
		if now.Wing > 16 then
			lively += STEP
		else
			calm += STEP
		end
		high = math.max(high, now.Up)
		last = now
	end
	t.check(lively > 0.8 and lively < calm / 5, `quase o tempo todo quieto: batendo {lively} s, quieto {calm} s`)
	t.check(high > 0.5, "quando bate, sobe um pouco")

	------------------------------------------------ as asas: na junta, uma de cada lado, e abrem para fora
	for _, degrees in { 0, 20, 50 } do
		local moves = Acts.Wings(degrees)
		for label, at in L.Wing do
			local joint = Vector3.new(at[1], at[2], at[3])
			t.check((moves[label] * joint - joint).Magnitude < 1e-4, label .. ": gira na junta")
		end
		local left, right = moves.AsaE * Vector3.new(-0.9, 3.4, 1.8), moves.AsaD * Vector3.new(0.9, 3.4, 1.8)
		near(left.X, -right.X, 1e-4, "iguais dos dois lados")
		near(left.Y, right.Y, 1e-4, "iguais dos dois lados")
		if degrees > 0 then
			t.check(right.X > 0.9 + 0.3, "abre para fora")
		end
	end

	------------------------------------------------ o voo
	local a, b = { 60, 15, 90, 30 }, { -100, 12, -20, 200 }
	local first, before = Acts.Fly(0, a, b), nil
	near(first.X, 60, 1e-6, "sai de onde estava")
	near(first.Y, 15, 1e-6, "sai de onde estava")
	near(first.Z, 90, 1e-6, "sai de onde estava")
	near(turned(first.Yaw, 30), 0, 1e-6, "virado como estava")
	local top, spread, landed = 0, 0, false
	for i = 0, math.ceil(L.Fly / STEP) + 3 do
		local time = i * STEP
		local now = Acts.Fly(time, a, b)
		if before then
			local way = math.sqrt((now.X - before.X) ^ 2 + (now.Y - before.Y) ^ 2 + (now.Z - before.Z) ^ 2)
			t.check(way < 5.5, `sem pulo aos {time} s: {way} studs num quadro`)
			t.check(turned(now.Yaw, before.Yaw) < 12, `vira sem tranco aos {time} s: {turned(now.Yaw, before.Yaw)}`)
			t.check(math.abs(now.Pitch - before.Pitch) < 5 and math.abs(now.Wing - before.Wing) < 26, `sem tranco aos {time} s`)
			if time > L.Fly * 0.3 and time < L.Fly * 0.6 then -- no meio, de bico para onde vai
				local yaw = math.rad(now.Yaw)
				t.check((-math.sin(yaw) * (now.X - before.X) - math.cos(yaw) * (now.Z - before.Z)) / math.sqrt((now.X - before.X) ^ 2 + (now.Z - before.Z) ^ 2) > 0.98, "de bico para onde vai")
			end
		end
		top, spread, landed = math.max(top, now.Y), math.max(spread, now.Wing), now.Done
		before = now
	end
	t.check(landed, "acaba")
	near(before.X, -100, 1e-3, "chega na esteira nova")
	near(before.Y, 12, 1e-3, "chega na esteira nova")
	near(before.Z, -20, 1e-3, "chega na esteira nova")
	near(turned(before.Yaw, 200), 0, 1e-3, "virado para o lado dela")
	near(before.Pitch, 0, 1e-3, "de pé")
	t.check(top > 24, "voa por cima da praça: " .. top)
	t.check(spread > 30, "batendo as asas")

	------------------------------------------------ as pegadas
	local P = L.Print
	local walk, made = Acts.Walk(), {}
	local x, z = 0, 0
	for i = 1, 200 do -- anda para o +X, depois para o +Z
		if i <= 100 then
			x += 0.5
		else
			z += 0.5
		end
		local print = walk(x, z, true)
		if print then
			table.insert(made, print)
		end
	end
	t.check(#made <= 100 / P.Every and #made >= 100 / (P.Every + 0.5) - 1, "uma a cada passo: " .. #made)
	for i = 2, #made do
		t.eq(made[i].Side, -made[i - 1].Side, "um pé, depois o outro")
	end
	local one = made[4]
	near(turned(one.Yaw, -90), 0, 1, "de bico para o +X")
	near(math.abs(one.Z), P.Side, 0.01, "do lado do meio")
	near(turned(made[#made].Yaw, 180), 0, 1, "de bico para o +Z")
	t.eq(walk(x, z + 40, true), nil, "o teleporte não é passo")
	t.eq(walk(x, z + 40 + P.Every * 1.2, false), nil, "no ar não deixa pegada")
	t.check(walk(x, z + 40 + P.Every * 2.6, true) ~= nil, "voltou ao chão, volta a pisar")
	for i = 1, 100 do
		t.eq(walk(x, z + 40 + P.Every * 2.6, true), nil, "parado (ou na esteira) não pisa " .. i)
	end
	near(Acts.Fade(0), 0, 1e-6, "nasce inteira")
	near(Acts.Fade(P.Stay - P.Fade), 0, 1e-6, "fica inteira")
	near(Acts.Fade(P.Stay), 1, 1e-6, "e some")
end
