-- uma âncora dentro de outra (o vendedor dentro do Ferro-Velho): quando o modelo da de fora chega, o Swaps não mexe nas peças da de dentro.
-- Roda a função `inner` do Game/Swaps de verdade, com as instâncias do @lune/roblox
return function(t)
	local luau = require("@lune/luau")
	local roblox = require("@lune/roblox")
	local text = t.readFile("avenida/src/ServerScriptService/Game/Swaps.luau")
	local body = string.match(text, "\n(local function inner%(.-\nend)\n")
	t.check(body ~= nil, "a função inner continua no Swaps")
	local inner = luau.load(body .. "\nreturn inner", { debugName = "Swaps.inner" })()

	local function new(class: string, name: string, parent: any): any
		local it = roblox.Instance.new(class :: any)
		it.Name, it.Parent = name, parent
		return it
	end
	local shop = new("Model", "JunkShop", nil)
	shop:SetAttribute("Model3D", "OnibusSucata")
	local wall, folder = new("Part", "BusBack", shop), new("Folder", "Coisas", shop)
	local deep = new("Part", "Fundo", folder)
	local vendor = new("Model", "Vendor", shop)
	vendor:SetAttribute("Model3D", "GambaSucata")
	local head, clone = new("Part", "VendorHead", vendor), new("Model", "Model3D", vendor)
	local mesh = new("MeshPart", "Cabeca_FFF3E2", clone)

	t.eq(inner(shop, wall), false, "a parede do ônibus é dele")
	t.eq(inner(shop, deep), false, "numa pasta dentro dele também")
	t.eq(inner(shop, head), true, "a cabeça em blocos do vendedor não é do ônibus")
	t.eq(inner(shop, mesh), true, "nem o modelo do vendedor que já chegou")
	t.eq(inner(vendor, head), false, "na troca do vendedor, a cabeça é dele")
	-- as duas limpezas da troca (o SurfaceGui e as peças em blocos) perguntam antes
	local apply = string.match(text, "\nfunction Swaps%.Apply.-\nend\n") or ""
	local _, asks = string.gsub(apply, "not inner%(anchor, d%)", "")
	t.eq(asks, 2, "as duas limpezas da troca pulam o que é da outra âncora")
end
