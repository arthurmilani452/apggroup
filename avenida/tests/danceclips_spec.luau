-- As danças da roda (Shared/DanceClips): uma para cada lugar da roda, laços sem tranco, juntas que existem e pé no chão
return function(t)
	local B = t.require("ReplicatedStorage/Shared/BodyClips")
	local Dances = t.require("ReplicatedStorage/Shared/DanceClips")
	local S = t.require("ReplicatedStorage/Shared/Config").Store

	local want = { ["Dance_" .. S.Wheel.Vip] = true }
	for _, id in S.Wheel.Order do
		want["Dance_" .. id] = true
	end
	t.eq(#S.Wheel.Order, 6)
	local count = 0
	for name in Dances do
		count += 1
		t.check(want[name] == true, "dança sem lugar na roda: " .. name)
		t.check(B.Clips[name] == nil, "o nome já é de outra animação: " .. name)
	end
	t.eq(count, 7)
	local free = 0
	for _, id in S.Wheel.Order do
		free += if S.Items[id].Kind == "Free" then 1 else 0
	end
	t.eq(free, 2) -- duas grátis para todo mundo

	-- os pés, pelas medidas do R15 padrão (as mesmas do tools/preview/boneco_r15.json)
	local function turn(m: { number }, a: { number }): { number }
		local cx, sx, cy, sy, cz, sz = math.cos(math.rad(a[1])), math.sin(math.rad(a[1])), math.cos(math.rad(a[2])), math.sin(math.rad(a[2])), math.cos(math.rad(a[3])), math.sin(math.rad(a[3]))
		local r = { cy * cz, -cy * sz, sy, cx * sz + sx * sy * cz, cx * cz - sx * sy * sz, -sx * cy, sx * sz - cx * sy * cz, sx * cz + cx * sy * sz, cx * cy }
		local o = {}
		for i = 0, 2 do
			for j = 1, 3 do
				o[i * 3 + j] = m[i * 3 + 1] * r[j] + m[i * 3 + 2] * r[3 + j] + m[i * 3 + 3] * r[6 + j]
			end
		end
		return o
	end
	local BONES = { { -0.2, "Hip", 0.4714 }, { -0.4493, "Knee", 0.4132 }, { -0.5965, "Ankle", 0.106 } }
	local FLOOR = -3.1924
	local function feet(pose: any): number -- a que altura do chão está a sola mais baixa
		local low = math.huge
		local hips = turn({ 1, 0, 0, 0, 1, 0, 0, 0, 1 }, pose.Root)
		for side, name in { [-1] = "Left", [1] = "Right" } do
			local m = hips
			local y = -1 + (pose.Root[5] or 0) + m[5] * 0.2002 + m[4] * side * 0.4979
			for _, bone in BONES do
				y += m[5] * bone[1]
				m = turn(m, pose[name .. bone[2]] or { 0, 0, 0 })
				y -= m[5] * bone[3]
			end
			low = math.min(low, y - (math.abs(m[4]) + math.abs(m[6])) * 0.5 - math.abs(m[5]) * 0.156)
		end
		return low - FLOOR
	end
	t.check(math.abs(feet({ Root = { 0, 0, 0, 0, 0, 0 } })) < 0.05, "parado, a sola fica no chão")

	for name, clip in Dances do
		t.check(clip.Looped == true, name .. ": dança é laço")
		t.eq(clip.Keys[1].T, 0)
		t.eq(clip.Keys[#clip.Keys].T, clip.Length)
		t.check(clip.Length >= 2 and clip.Length <= 6, name .. ": comprida ou curta demais")
		local last = -1
		for i, key in clip.Keys do
			t.check(key.T > last, name .. ": quadros fora de ordem")
			last = key.T
			t.check(i == 1 or key.Ease == "Spline" or B.Eases[key.Ease or "InOut"] ~= nil, name .. ": Ease desconhecido no quadro " .. i)
			for joint, pose in key.Pose do
				t.check(clip.Keys[1].Pose[joint] ~= nil, name .. ": " .. joint .. " precisa estar no primeiro quadro")
				if string.find(joint, "Knee") then
					t.check(pose[1] <= 0.01 and pose[1] >= -145, name .. ": joelho " .. pose[1])
				elseif string.find(joint, "Elbow") then
					t.check(pose[1] >= -0.01 and pose[1] <= 145, name .. ": cotovelo " .. pose[1])
				end
			end
		end
		-- o fim é o começo (contando voltas inteiras: o ventilador gira)
		for joint, pose in clip.Keys[1].Pose do
			local tail = clip.Keys[#clip.Keys].Pose[joint]
			for i, value in pose do
				local gap = math.abs((tail[i] or 0) - value)
				gap = if i <= 3 then math.min(gap % 360, 360 - gap % 360) else gap
				t.check(gap < 0.01, name .. ": o laço dá um tranco em " .. joint)
			end
		end
		-- em vinte e quatro instantes do laço, o pé mais baixo encosta no chão: nem afunda, nem a pessoa voa
		for i = 0, 23 do
			local pose = B.Sample(clip, clip.Length * i / 24)
			local gap = feet(pose)
			t.check(gap > -0.2 and gap < 0.75, string.format("%s: pé a %.2f do chão em %.2f s", name, gap, clip.Length * i / 24))
		end
	end
end
