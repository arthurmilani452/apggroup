-- DogMoves e DogLook: as poses dos cinco cachorros da casa e dos cinco visuais raros (sem Roblox; o CFrame é o do @lune/roblox)
local roblox = require("@lune/roblox")

return function(t)
	t.env.CFrame, t.env.Vector3 = roblox.CFrame, roblox.Vector3
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local DogLook = t.require("ReplicatedStorage/Shared/DogLook")
	local DogMoves = t.require("ReplicatedStorage/Shared/DogMoves")
	local levels = Config.HomeGuards.Dog.Levels
	local rare = { "Cristal", "Anjo", "Dragao", "Carneiro", "Galaxia" }
	t.eq(#DogLook.Rigs, #levels + #rare, "um desenho por nível, e os raros depois deles")
	t.eq(#DogLook.Looks, #rare, "os raros")
	for i, level in DogLook.Looks do
		t.eq(level, #levels + i, "os raros vêm na ordem do catálogo")
	end

	local STATES = { "home", "sleep", "warn", "chase", "hold", "look", "bark", "back", "down", "slip", "pet", "box" }
	for level, rig in DogLook.Rigs do
		local def = rig
		t.eq(rig.Kind, if levels[level] then levels[level].Kind else rare[level - #levels], "o desenho " .. level)
		t.check(DogLook.Get("Cao" .. def.Kind) ~= nil, def.Kind .. ": sem as peças simples")
		t.check(type(rig.Tint) == "number" and rig.Flat <= -50, def.Kind .. ": a cor do clarão e o rabo na grama")
		for _, side in { "OrelhaE", "OrelhaD" } do
			t.check(#rig.Ears[side] == 4, def.Kind .. ": a orelha " .. side)
		end
		for _, state in STATES do
			for i = 0, 40 do
				local at = i / 10
				local extra = { Clock = 100 + at, Phase = at * 9, Left = 4 - at }
				local pose = DogMoves.Pose(level, state, at, extra)
				for key in DogMoves.Keys do
					local v = pose[key]
					t.check(type(v) == "number" and v == v and math.abs(v) < 1e4, `{def.Kind} {state} {at}: {key} = {v}`)
				end
				t.check(pose.Jaw >= -0.001 and pose.Jaw <= 1.01, `{def.Kind} {state} {at}: a boca {pose.Jaw}`)
				t.check(pose.Lids >= -0.001 and pose.Lids <= 1.001, `{def.Kind} {state} {at}: os olhos {pose.Lids}`)
				t.check(pose.Wing >= -0.001 and pose.Wing <= 1.001, `{def.Kind} {state} {at}: as asas {pose.Wing}`)
				local frames = DogMoves.Frames(level, pose)
				for label in rig.Joints do
					t.check(frames[label] ~= nil, `{def.Kind} {state}: sem o rótulo {label}`)
				end
			end
		end
		-- parado, nada sai do lugar: o que o Blender desenhou é o que aparece (menos as pálpebras, desenhadas fechadas)
		local still = DogMoves.Frames(level, DogMoves.Mix(DogMoves.Keys, DogMoves.Keys, 0.5))
		for label, frame in still do
			if not (string.find(label, "^Olho") or string.find(label, "^Cabeca[ED]$") or string.find(label, "^Boca[ED]$")) then
				t.check(frame.Position.Magnitude < 1e-3, `{def.Kind}: {label} saiu do lugar parado`)
			end
		end
		-- a boca fica embaixo da cabeça quando abre; a cabeça sobe quando ele olha para cima
		local open = table.clone(DogMoves.Keys)
		open.Jaw = 1
		local jaw = rig.Joints.Boca
		local tip = roblox.Vector3.new(jaw[1], jaw[2], jaw[3] - 0.5)
		t.check((DogMoves.Frames(level, open).Boca * tip).Y < tip.Y - 0.15, def.Kind .. ": a boca abre para baixo")
		local up = table.clone(DogMoves.Keys)
		up.HeadX = 30
		t.check(DogMoves.Mouth(level, DogMoves.Frames(level, up)).Position.Y > rig.Teeth[2] + 0.1, def.Kind .. ": olha para cima")
		-- a pata vai para a frente (-Z) com o ângulo positivo, e deitado o corpo desce
		local step = table.clone(DogMoves.Keys)
		step.FE = 40
		local paw = rig.Joints.PataFE
		t.check((DogMoves.Frames(level, step).PataFE * roblox.Vector3.new(paw[1], 0, paw[3])).Z < paw[3] - 0.2, def.Kind .. ": a pata vai para a frente")
		if not (rig.Aro and rig.Aro.Spin) then -- (o Galáxia não deita no chão: flutua)
			t.check(DogMoves.Frames(level, DogMoves.Pose(level, "home", 1, { Clock = 1 })).Corpo.Position.Y < -0.2, def.Kind .. ": deitado, o corpo desce")
		end
		-- tonto, ele termina de barriga para cima; no fim desvira
		local top = roblox.Vector3.new(0, rig.Joints.Corpo[2] + 1, 0)
		t.check((DogMoves.Frames(level, DogMoves.Pose(level, "down", 3, { Clock = 3, Left = 20 })).Corpo * top).Y < rig.Joints.Corpo[2] + rig.Flip, def.Kind .. ": tonto, de barriga para cima")
		t.check((DogMoves.Frames(level, DogMoves.Pose(level, "down", 28, { Clock = 3, Left = 0 })).Corpo * top).Y > rig.Joints.Corpo[2] + 0.8, def.Kind .. ": e no fim em pé")
		t.check((DogMoves.Frames(level, DogMoves.Pose(level, "pet", 2.8, { Clock = 3, Left = 0 })).Corpo * top).Y > rig.Joints.Corpo[2] + 0.8, def.Kind .. ": depois do carinho, em pé")
	end

	-- as asas: dobradas em casa e dormindo, abertas no latido, espelhadas, e no chão (de barriga para cima) sem entrar na grama
	for _, level in { 7, 8 } do
		local rig = DogLook.Rigs[level]
		t.check(rig.Joints.AsaE and rig.Joints.AsaD and rig.Wing ~= nil, rig.Kind .. ": tem asa")
		t.check(DogMoves.Pose(level, "sleep", 9, { Clock = 9 }).Wing < 0.1, rig.Kind .. ": dorme de asa dobrada")
		local most, least = 0, 1
		for i = 0, 60 do
			local w = DogMoves.Pose(level, "chase", i / 30, { Clock = i / 30, Phase = i / 3 }).Wing
			most, least = math.max(most, w), math.min(least, w)
		end
		t.check(most > 0.9 and least < 0.3, `{rig.Kind}: bate as asas quando corre ({least} a {most})`)
		t.check(DogMoves.Pose(level, "bark", 0.16, { Clock = 1 }).Wing > 0.9, rig.Kind .. ": abre a asa em cada latido")
		local open = table.clone(DogMoves.Keys)
		open.Wing = 1
		local frames = DogMoves.Frames(level, open)
		local tip = rig.Joints.AsaD
		local right, left = frames.AsaD * roblox.Vector3.new(tip[1] + 0.4, tip[2], tip[3] + 1.6), frames.AsaE * roblox.Vector3.new(-tip[1] - 0.4, tip[2], tip[3] + 1.6)
		t.check((right - roblox.Vector3.new(-left.X, left.Y, left.Z)).Magnitude < 1e-3, rig.Kind .. ": uma asa é o espelho da outra")
		t.check(right.X > tip[1] + 1 and right.Y > tip[2], `{rig.Kind}: aberta, a ponta vai para o lado e para cima ({right})`)
	end
	for level in levels do
		t.check(DogLook.Rigs[level].Wing == nil and DogLook.Rigs[level].Aro == nil, "os cinco de sempre não têm asa nem anel")
		t.eq(DogMoves.Pose(level, "home", 1, { Clock = 9 }).Aro, 0, "nem giro")
	end

	-- a auréola fica em cima da cabeça, balança, e não entra no chão com ele de barriga para cima; o anel gira sempre para o mesmo lado e só dá a volta
	local function ringAt(level: number, state: string, clock: number): any
		local rig = DogLook.Rigs[level]
		local frames = DogMoves.Frames(level, DogMoves.Pose(level, state, 3, { Clock = clock, Left = 20 }))
		return frames.Aro * roblox.Vector3.new(rig.Joints.Aro[1], rig.Joints.Aro[2], rig.Joints.Aro[3]), frames
	end
	t.check(ringAt(7, "home", 5).Y > 2.4, "a auréola em cima da cabeça")
	local floor, frames = ringAt(7, "down", 5)
	t.check(floor.Y > 1.8 and floor.Y > (frames.Cabeca * roblox.Vector3.new(0, 1.5, -1.8)).Y + 0.5, `de barriga para cima, no ar ({floor})`)
	local spun = 0
	for i = 1, 200 do
		local a, b = DogMoves.Pose(10, "home", i / 10, { Clock = 1.7e9 + i / 10 }).Aro, DogMoves.Pose(10, "home", i / 10, { Clock = 1.7e9 + (i + 1) / 10 }).Aro
		local step = (b - a) % 360
		t.check(step > 1 and step < 10, `o anel gira devagar ({step})`)
		spun += step
	end
	t.check(spun > 700, "e não para")
	local one, two = table.clone(DogMoves.Keys), table.clone(DogMoves.Keys)
	one.Aro, two.Aro = 350, 10
	t.check(math.abs(DogMoves.Mix(one, two, 0.5).Aro - 360) < 1e-6, "misturado, o anel vai pelo lado mais curto")
	t.check(DogMoves.Frames(10, DogMoves.Pose(10, "home", 1, { Clock = 1 })).Corpo.Position.Y > -0.4, "o Galáxia flutua: o anel não deixa ele deitar no chão")

	-- as três cabeças têm as peças delas
	t.check(DogLook.Rigs[5].Joints.CabecaE and DogLook.Rigs[5].Joints.OlhosD, "o Três-Cabeças tem as cabeças do lado")
	t.check(not DogLook.Rigs[1].Joints.CabecaE, "o Caramelo, não")

	-- os latidos só aumentam, e nunca dois no mesmo instante
	local last = 0
	for i = 0, 300 do
		local n = DogMoves.Barks(i / 50)
		t.check(n >= last and n <= last + 1, "um latido de cada vez")
		last = n
	end
	t.check(last >= 10 and last <= 16, "uns dois latidos por segundo: " .. last)
	t.eq(DogMoves.Barks(-1), 0, "antes de começar, nenhum")

	-- a perna acompanha o chão, mas nunca passa de umas cinco voltas por segundo
	for level, def in levels do
		local turns = DogMoves.Stride(level, "chase", def.Speed, def.Speed) / (2 * math.pi)
		t.check(turns >= 2.5 and turns <= 4.7, `{def.Kind}: {turns} voltas por segundo`)
	end

	-- misturar é ficar no meio
	local a, b = DogMoves.Pose(1, "home", 1, { Clock = 1 }), DogMoves.Pose(1, "chase", 1, { Clock = 1, Phase = 2 })
	local mid = DogMoves.Mix(a, b, 0.5)
	t.check(math.abs(mid.Y - (a.Y + b.Y) / 2) < 1e-6, "a mistura")
end
