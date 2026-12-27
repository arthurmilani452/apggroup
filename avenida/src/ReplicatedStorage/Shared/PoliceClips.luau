--!strict
local ClipRig = require(script.Parent.ClipRig)
local PoliceClips = {}
PoliceClips.Kinds = { Idle = true }
function PoliceClips.Name(id: string, kind: string): string
	return "Pol" .. id .. kind
end
function PoliceClips.Register(clips: any, look: any)
	for _, person in look.People do
		clips[PoliceClips.Name(person.Id, "Idle")] = ClipRig.Lazy(function() return ClipRig.New(person) end, { Length = 1, Count = 2, Priority = 0.5, In = 0.1, Out = 0.1, Looped = true }, function(b)
			ClipRig.upright(b)
			if person.Id == "Magrela" then
				b.pose.Neck = { 0, 0, 0, 0, 0.42, 0 }
			end
			ClipRig.arm(b, "Left", { 20, 12, 100 })
			ClipRig.arm(b, "Right", { 14, 14, 40 })
		end)
	end
end
return PoliceClips
