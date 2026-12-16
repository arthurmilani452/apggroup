--[[ ModelNames: nomes das MeshParts dos modelos do Blender e tamanho que cada um ganha no jogo ]]
return function(t)
	local MN = t.require("ReplicatedStorage/Shared/ModelNames")
	local Config = t.require("ReplicatedStorage/Shared/Config")

	local hex, material = MN.Parse("Body_3D8BFF")
	t.eq(hex, "3D8BFF", "cor do nome")
	t.eq(material, nil, "sem material")
	hex, material = MN.Parse("Light_2ee6d6_Neon")
	t.eq(hex, "2EE6D6", "hex em maiúsculas")
	t.eq(material, "Neon", "material do nome")
	t.eq(MN.Parse("Handle"), nil, "nome sem cor")
	t.eq(MN.Parse("Wheel_Front"), nil, "rótulo comum não é cor")
	t.eq(MN.Parse("Body_3D8BF"), nil, "5 dígitos não é cor")
	t.eq(MN.Parse("Body_3D8BFFF"), nil, "7 dígitos não é cor")

	t.eq(MN.FitScale(2, 4), 2)
	t.eq(MN.FitScale(0, 4), 1, "modelo vazio não muda")
	t.eq(MN.FitScale(0 / 0, 4), 1, "NaN não muda")

	local sizes = MN.FitSizes(Config)
	t.eq(sizes.Cofre, 3.2, "cofre do tamanho do Vault")
	t.eq(sizes.Malote, 1.7, "malote do tamanho do BagSize")
	for id in Config.Pistons do
		-- a trava da porta (Task 22): a haste de 4,6 studs que atravessa a porta
		t.eq(sizes["Pistao" .. id], 4.6, "pistão " .. id)
	end

	-- todo nome que ganha tamanho tem lugar no Config.Models (para poder ser enviado)
	for name in sizes do
		if string.sub(name, 1, 6) ~= "Pistao" or Config.Pistons[string.sub(name, 7)].Enabled then
			t.check(Config.Models[name] ~= nil, name .. " em Config.Models")
		end
	end
	for name, id in Config.Models do
		t.check(type(id) == "number" and id >= 0 and id % 1 == 0, "ID inteiro em Config.Models." .. name)
	end
end
