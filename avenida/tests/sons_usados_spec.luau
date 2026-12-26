--[[
	Todo som que uma tela pede pelo nome existe no Config.Sounds ("" = mudo de propósito): um nome errado não dá erro no jogo, só silêncio, e ninguém
	percebe. Lê os scripts da pessoa e procura UISound.Play("X"), FX.Sound("X") e FX.Loop("X").
]]
local fs = require("@lune/fs")

local HERE = "avenida/src/StarterPlayer/StarterPlayerScripts"

return function(t)
	local Sounds = t.require("ReplicatedStorage/Shared/Config").Sounds
	local seen = 0
	for _, entry in fs.readDir(HERE) do
		if string.sub(entry, -5) == ".luau" then
			local text = fs.readFile(HERE .. "/" .. entry)
			for _, call in { "UISound%.Play", "FX%.Sound", "FX%.Loop" } do
				for name in string.gmatch(text, call .. '%("([%w_]+)"') do
					seen += 1
					t.check(type(Sounds[name]) == "string", entry .. ": o som " .. name .. " não existe no Config.Sounds")
				end
			end
		end
	end
	t.check(seen > 60, "achou os pedidos de som (" .. seen .. ")")
end
