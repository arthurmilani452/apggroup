-- DogMoves e DogLook: as poses dos cinco cachorros da casa (sem Roblox; o CFrame é o do @lune/roblox)
local roblox = require("@lune/roblox")

return function(t)
	t.env.CFrame, t.env.Vector3 = roblox.CFrame, roblox.Vector3
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local DogLook = t.require("ReplicatedStorage/Shared/DogLook")
	local DogMoves = t.require("ReplicatedStorage/Shared/DogMoves")
	local levels = Config.HomeGuards.Dog.Levels
	t.eq(#DogLook.Rigs, #levels, "um desenho por nível")

	local STATES = { "home", "sleep", "warn", "chase", "hold", "look", "bark", "back", "down", "slip", "pet", "box" }
	for level, def in levels do
		local rig = DogLook.Rigs[level]
		t.eq(rig.Kind, def.Kind, "o desenho do nível " .. level)
		t.check(DogLook.Get("Cao" .. def.Kind) ~= nil, def.Kind .. ": sem as peças simples")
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
		t.check(DogMoves.Frames(level, DogMoves.Pose(level, "home", 1, { Clock = 1 })).Corpo.Position.Y < -0.2, def.Kind .. ": deitado, o corpo desce")
		-- tonto, ele termina de barriga para cima; no fim desvira
		local top = roblox.Vector3.new(0, rig.Joints.Corpo[2] + 1, 0)
		t.check((DogMoves.Frames(level, DogMoves.Pose(level, "down", 3, { Clock = 3, Left = 20 })).Corpo * top).Y < rig.Joints.Corpo[2] + rig.Flip, def.Kind .. ": tonto, de barriga para cima")
		t.check((DogMoves.Frames(level, DogMoves.Pose(level, "down", 28, { Clock = 3, Left = 0 })).Corpo * top).Y > rig.Joints.Corpo[2] + 0.8, def.Kind .. ": e no fim em pé")
		t.check((DogMoves.Frames(level, DogMoves.Pose(level, "pet", 2.8, { Clock = 3, Left = 0 })).Corpo * top).Y > rig.Joints.Corpo[2] + 0.8, def.Kind .. ": depois do carinho, em pé")
	end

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
