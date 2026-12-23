--[[ roubo_espelho_spec: RobPose.Mirror(act) é a mesma cena com o x trocado, em todo instante, para todas as cenas (caixas e vitrines) ]]
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")
return function(t)
	t.env.CFrame, t.env.Vector3 = roblox.CFrame, roblox.Vector3
	local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
	local SHARED = "ReplicatedStorage/Shared/"
	local RobPose, RobMoney = t.require(SHARED .. "RobPose"), t.require(SHARED .. "RobMoney")
	local RobActs, RobItems = t.require(SHARED .. "RobActs"), t.require(SHARED .. "RobItems")
	local rows = serde.decode("json", t.readFile("avenida/tools/preview/boneco_r15.json")) :: any
	local joints = {}
	for name, j in rows.joints do
		joints[name] = { C0 = CFrame.new(j[3][1], j[3][2], j[3][3]), C1 = CFrame.new(j[4][1], j[4][2], j[4][3]) }
	end
	local rig = { Stand = rows.hip + 1, Scale = 1, Joints = joints, Item = Vector3.new(2.6, 3, 2) }
	local home, other = CFrame.new(0.7, -4, -4.3) * CFrame.Angles(0, math.rad(172), 0), CFrame.new(-0.7, -4, -4.3) * CFrame.Angles(0, math.rad(-172), 0)
	local function far(a: any, b: any): number
		return math.abs(a.X + b.X) + math.abs(a.Y - b.Y) + math.abs(a.Z - b.Z)
	end
	local n = 0
	for _, list in { RobActs.Acts, RobItems.Acts } do
		for name, act in list do
			local back = RobPose.Mirror(act)
			t.check(RobPose.Mirror(back) == act, name .. ": espelhar duas vezes volta")
			local hold = 3
			local worst, where = 0, ""
			local b1, b2 = RobMoney.Plan(act, rig, hold, home), RobMoney.Plan(back, rig, hold, other)
			for now = 0, hold + RobPose.Length(act), 0.05 do
				local after = if now >= hold then now - hold else nil
				local phase, at = RobPose.At(act, now, hold, after)
				local p = RobPose.Progress(act, now, hold, after)
				local a = RobPose.Solve(act, rig, phase, at, home, { Progress = p })
				local b = RobPose.Solve(back, rig, phase, at, other, { Progress = p })
				local pairs_ = { { a.Torso.Position, b.Torso.Position }, { a.Palms.R.Position, b.Palms.L.Position }, { a.Palms.L.Position, b.Palms.R.Position }, { a.Torso.LookVector, b.Torso.LookVector }, { a.BagAt.Position, b.BagAt.Position } }
				if a.Item then
					table.insert(pairs_, { a.Item.Position, b.Item.Position })
					table.insert(pairs_, { a.Item.LookVector, b.Item.LookVector })
				end
				if a.Prop then
					table.insert(pairs_, { a.Prop.Position, b.Prop.Position })
					table.insert(pairs_, { a.Prop.UpVector, b.Prop.UpVector })
				end
				if a.Tip then
					table.insert(pairs_, { a.Tip, b.Tip })
				end
				for i, l in a.Lines do
					table.insert(pairs_, { l[1], b.Lines[i][1] })
					table.insert(pairs_, { l[2], b.Lines[i][2] })
				end
				local c1 = RobPose.Camera(act, phase, at, hold, 16 / 9, nil, now)
				local c2 = RobPose.Camera(back, phase, at, hold, 16 / 9, nil, now)
				table.insert(pairs_, { c1.Position, c2.Position })
				table.insert(pairs_, { c1.LookVector, c2.LookVector })
				for i, p2 in pairs_ do
					local d = far(p2[1], p2[2])
					if d > worst then
						worst, where = d, ("%s %.2f #%d"):format(phase, at, i)
					end
				end
			end
			t.check(worst < 0.02, ("%s: espelhada igual (diferença %.3f em %s)"):format(name, worst, where))
			t.check(#b1 == #b2, name .. ": as mesmas batidas")
			n += 1
		end
	end
	t.check(n >= 12, "conferi " .. n .. " cenas")
end
