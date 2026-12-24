-- Os clipes das cenas curtas: a moeda do CoinFlip sai e volta na mão, e o Panic não mexe nas pernas de quem corre.
return function(t)
	local B = t.require("ReplicatedStorage/Shared/BodyClips")
	for _, joint in { "Root", "LeftHip", "RightHip", "LeftKnee", "RightKnee" } do
		t.check(B.Sample(B.Get("Panic"), 0.2)[joint] == nil, "Panic mexe em " .. joint)
	end
	for _, name in { "CountCash", "CoinFlip", "LookAround", "TipToe", "Winded", "RollLand" } do
		t.check(B.Get(name).Priority < B.Get("Carry").Priority, name .. ": o boneco parado manda mais que o malote")
	end
end
