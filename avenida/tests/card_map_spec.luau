--[[
	card_map_spec: as 12 plaquinhas do lugar gerado (Workspace.Map.CardSpots, builder/cartao.py) estão no mesmo ponto e com o mesmo giro que o
	Shared/CardRules calcula: o servidor decide a hora do arremesso por essa conta, e a tela gruda o cartão pela peça do mapa.
	Só no Lune: lê o .rbxlx inteiro, que não cabe na corrida do Open Cloud.
]]
local fs = require("@lune/fs")

local PLACE = "avenida/place/AvenidaDoAssalto.rbxlx"

return function(t)
	local R = t.require("ReplicatedStorage/Shared/CardRules")
	local place = fs.readFile(PLACE)
	local from = string.find(place, '<string name="Name">CardSpots</string>', 1, true)
	t.check(from ~= nil, "a pasta CardSpots no lugar gerado (rode o build.py)")
	local text = string.sub(place, from or 1, (from or 1) + 40000)
	for _, door in R.Doors() do
		local at = string.find(text, `<string name="Name">{door.Id}</string>`, 1, true)
		t.check(at ~= nil, door.Id .. " no lugar gerado")
		local x, y, z, r00, r02 = string.match(text, '<CoordinateFrame name="CFrame"><X>(.-)</X><Y>(.-)</Y><Z>(.-)</Z><R00>(.-)</R00><R01>.-</R01><R02>(.-)</R02>', at)
		local function near(a: string?, b: number, what: string)
			t.check(math.abs((tonumber(a) or 1e9) - b) < 0.01, `{door.Id}: {what} no mapa {a}, nas regras {b}`)
		end
		near(x, door.X, "x")
		near(y, door.Y, "y")
		near(z, door.Z, "z")
		near(r00, math.cos(math.rad(door.Turn)), "giro")
		near(r02, math.sin(math.rad(door.Turn)), "giro")
	end
end
