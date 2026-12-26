--[[ KeeperActs: o jeito de cada segurança da casa no posto, o susto e a limpada de mãos: ninguém dobra ao contrário nem dá pulo de um quadro para o outro ]]
return function(t)
	local Acts = t.require("ReplicatedStorage/Shared/KeeperActs")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local LIMITS = { -- quanto cada junta pode girar no x (graus)
		Waist = { -40, 30 }, Neck = { -50, 40 }, RightShoulder = { -60, 190 }, LeftShoulder = { -60, 190 }, RightElbow = { -5, 150 }, LeftElbow = { -5, 150 },
		RightWrist = { -50, 50 }, LeftWrist = { -50, 50 }, RightHip = { -40, 110 }, LeftHip = { -40, 110 }, RightKnee = { -130, 5 }, LeftKnee = { -130, 5 }, Root = { -40, 40 },
	}
	local function check(name: string, pose: any, before: any, most: number)
		for joint, v in pose do
			local limit = LIMITS[joint]
			t.check(limit ~= nil, `{name}: a junta {joint} existe`)
			t.check(v[1] >= limit[1] and v[1] <= limit[2], `{name}: {joint} em {v[1]}`)
			for i = 1, #v do
				t.check(v[i] == v[i], name .. ": sem NaN")
				if before and before[joint] then
					local far = math.abs(v[i] - before[joint][i])
					t.check(far <= (if i > 3 then 0.22 else most), `{name}: {joint}[{i}] pulou {far}`)
				end
			end
		end
	end
	for _, level in Config.HomeGuards.Guard.Levels do
		local kind = level.Kind
		local loop = Acts.Loop[kind]
		t.check(loop ~= nil and Acts.Beats[kind] ~= nil, kind .. " tem o seu jeito")
		local before = nil
		for i = 0, math.ceil(loop * 60) + 30 do -- passa da volta: a emenda também não pula
			local pose = Acts.Idle(kind, i / 60)
			check(kind, pose, before, 18)
			before = pose
		end
		local last = 0
		for _, beat in Acts.Beats[kind] do
			t.check(beat[1] > last and beat[1] < loop, kind .. ": as batidas em ordem, dentro da volta")
			last = beat[1]
		end
		-- o susto: sai da pose do posto e termina solto (quem anima daí em diante é o Roblox)
		before = Acts.Idle(kind, 0)
		local old = 1
		for i = 0, math.ceil(Acts.WakeTime * 60) do
			local pose, weight = Acts.Wake(kind, i / 60)
			check(kind .. " acordando", pose, before, 40)
			t.check(weight <= old + 1e-6 and weight >= 0, "o peso só cai")
			before, old = pose, weight
		end
		t.check(old == 0, kind .. ": terminou solto")
		-- por cima de quem derrubou: entra depois do golpe, e dura até a pessoa sair voando
		before, old = nil, 0
		for i = 0, math.ceil(Config.Guards[kind].Gloat * 60) do
			local pose, weight = Acts.Loom(kind, i / 60)
			check(kind .. " por cima", pose, before, 18)
			t.check(weight >= old and weight <= 1 and (i > 12 or weight == 0), "o golpe acaba antes")
			before, old = pose, weight
		end
		t.check(old == 1 and Config.Guards[kind].Gloat >= Config.HomeGuards.Toss.At, kind .. ": está olhando quando ela é jogada")
	end
	local before = nil
	for i = 0, math.ceil(Acts.DustTime * 60) + 60 do
		local pose = Acts.Dust(i / 60)
		check("limpando as mãos", pose, before, 26)
		before = pose
	end
end
