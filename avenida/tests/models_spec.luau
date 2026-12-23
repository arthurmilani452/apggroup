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

	-- o LoadAsset que falha tenta de novo (revisão final, M3), dentro do prazo do Models.Init
	local L = Config.ModelsLoad
	t.check(L.Retries >= 2 and L.Retries <= 3, "2 ou 3 tentativas a mais")
	local total = 0
	for k = 1, L.Retries do
		total += L.RetryDelay * 2 ^ (k - 1)
	end
	t.check(total < L.Wait, "as esperas cabem no prazo do Models.Init")
	local function run(failures, retries)
		local tries, slept = 0, {}
		local ok, result = MN.Retry(function()
			tries += 1
			if tries <= failures then
				return false, "erro " .. tries
			end
			return true, "modelo"
		end, { Retries = retries, RetryDelay = 1 }, function(s)
			table.insert(slept, s)
		end)
		return ok, result, tries, slept
	end
	local ok, result, tries, slept = run(0, 2)
	t.check(ok and result == "modelo" and tries == 1 and #slept == 0, "deu certo de primeira: sem esperar")
	ok, result, tries, slept = run(2, 2)
	t.check(ok and result == "modelo" and tries == 3, "falha duas vezes e dá certo na terceira")
	t.check(slept[1] == 1 and slept[2] == 2 and #slept == 2, "espera 1 s e depois 2 s")
	ok, result, tries, slept = run(9, 2)
	t.check(not ok and result == "erro 3" and tries == 3 and #slept == 2, "falha sempre: 3 tentativas e o último erro")
	ok, result, tries = run(9, 0)
	t.check(not ok and tries == 1, "sem Retries, uma tentativa só")
	local src = t.readFile("avenida/src/ServerScriptService/Game/Models.luau")
	-- as esteiras dos níveis ficam só no servidor: cada tela recebe as das bases, e não as 15
	for i in t.require("ReplicatedStorage/Shared/Config").Treadmill.Stages do
		t.eq(MN.ServerOnly("Esteira" .. i), true, "Esteira" .. i)
	end
	for i in t.require("ReplicatedStorage/Shared/Config").PlotLook.Mint.Stages do
		t.eq(MN.ServerOnly("Maquina" .. i), true, "Maquina" .. i)
	end
	for _, name in { "Esteira", "Casa1", "Cofre", "Esteira1x", "Maquina", "MaquinaGarra", "Farm" } do
		t.eq(MN.ServerOnly(name), false, name)
	end
	t.check(src:find("ModelNames.ServerOnly(name)", 1, true) ~= nil, "o Models separa pelo ModelNames.ServerOnly")
	t.check(src:find("ModelNames.Retry(function()", 1, true) ~= nil and src:find("Config.ModelsLoad, task.wait)", 1, true) ~= nil,
		"o Models carrega pelo ModelNames.Retry")
end
