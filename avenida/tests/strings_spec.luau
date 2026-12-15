return function(t)
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	for key in Strings.pt do t.check(Strings.en[key] ~= nil, "falta en." .. key) end
	for key in Strings.en do t.check(Strings.pt[key] ~= nil, "falta pt." .. key) end
	t.eq(Strings.pt.GAME_NAME, "AVENIDA DO ASSALTO", "nome pt")
	t.eq(Strings.en.GAME_NAME, "HEIST AVENUE", "nome en")
end
