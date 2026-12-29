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

	-- todo nome que ganha tamanho tem lugar no Config.Models (para poder ser enviado)
	for name in sizes do
		t.check(Config.Models[name] ~= nil, name .. " em Config.Models")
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
	do -- Models.Show: o degrau que a tela pediu antes de ele chegar do Roblox não é "não existe": é "peça de novo"
		local luau, roblox = require("@lune/luau"), require("@lune/roblox")
		local stores = { ReplicatedStorage = roblox.Instance.new("Folder"), ServerStorage = roblox.Instance.new("Folder") }
		local shared = setmetatable({}, { __index = function(_, name) return name end })
		local places: any = { InsertService = {} }
		for name, store in stores do
			local list = roblox.Instance.new("Folder")
			list.Name, list.Parent = "Models3D", store
			places[name] = { Shared = shared, FindFirstChild = function(_, key) return store:FindFirstChild(key) end }
		end
		local Models = luau.load(luau.compile(src), { debugName = "Models", environment = setmetatable({
			game = { GetService = function(_, name) return places[name] end },
			require = function(name) return if name == "Costume" then { Pieces = {} } else t.require("ReplicatedStorage/Shared/" .. name) end,
		}, { __index = getfenv() }) })()
		t.eq(Models.Show("ArmaTacoMadeira5"), nil, "tem ID e ainda não chegou")
		t.eq(Models.Show("ArmaQueNaoExiste5"), false, "sem ID: não existe")
		local late = roblox.Instance.new("Model")
		late.Name = "ArmaTacoMadeira5"
		late.Parent = stores.ServerStorage:FindFirstChild("Models3D")
		t.eq(Models.Show("ArmaTacoMadeira5"), true, "chegou")
		t.check(stores.ReplicatedStorage:FindFirstChild("Models3D"):FindFirstChild("ArmaTacoMadeira5") ~= nil, "e foi para as telas")
		t.check(string.find(t.readFile("avenida/src/ServerScriptService/Game/RareArms.luau"), 'return Registry.Models.Show("Arma" .. weapon .. id)', 1, true) ~= nil, "a resposta chega inteira à tela (nil = de novo)")
	end
	-- as esteiras dos níveis ficam só no servidor: cada tela recebe as das bases, e não as 15
	for i in t.require("ReplicatedStorage/Shared/Config").Treadmill.Stages do
		t.eq(MN.ServerOnly("Esteira" .. i), true, "Esteira" .. i)
		t.eq(MN.ServerOnly("EsteiraNova" .. i), true, "EsteiraNova" .. i)
		t.eq(MN.ServerOnly("EsteiraTema" .. i), true, "EsteiraTema" .. i)
	end
	for i in t.require("ReplicatedStorage/Shared/Config").PlotLook.Mint.Stages do
		t.eq(MN.ServerOnly("Maquina" .. i), true, "Maquina" .. i)
	end
	for _, name in { "Esteira", "Casa1", "Cofre", "Esteira1x", "EsteiraNova", "EsteiraNova1x", "EsteiraTema", "EsteiraTema1x", "Maquina", "MaquinaGarra", "Farm" } do
		t.eq(MN.ServerOnly(name), false, name)
	end
	-- os degraus das armas: a tela recebe os que estão na mão de alguém e os que olhou na loja; a luva do punho vai para todos (é a tela que a prende na mão)
	for _, id in { "Chinelo", "TacoMadeira", "BazucaGrana" } do
		t.eq(MN.ServerOnly("Arma" .. id .. "8"), true, id)
	end
	for _, name in { "ArmaSoco1", "ArmaSoco8", "RedeVoando", "RedePreso", "BolaEspuma", "MacoGrana", "RaraPastel", "Armario1" } do
		t.eq(MN.ServerOnly(name), false, name)
	end
	-- o Banco Cofrão: o miolo não pesa no celular de quem está longe; o que se vê da rua (o saguão, a parede, a porta e o tubo) vai para todos
	local street = { CofraoSaguao = true, CofraoParede = true, CofraoPorta = true, CofraoTubo = true }
	local inner = 0
	for name in t.require("ReplicatedStorage/Shared/Config").Models do
		if string.sub(name, 1, 6) == "Cofrao" and (street[name] or string.match(name, "^CofraoRobo") or string.match(name, "^CofraoPilha") or
			table.find({ "CofraoSala", "CofraoMontanha", "CofraoRelogio", "CofraoFuradeira" }, name)) then
			t.eq(MN.ServerOnly(name), street[name] ~= true, name)
			inner += if street[name] then 0 else 1
		end
	end
	t.eq(inner, 13, "as peças do miolo do Banco no Config.Models")
	for _, name in { "CofraoPredio", "CofraoPraca", "CofraoPorco", "CofraoNome", "CofraoRobo", "CofraoPilha", "CofraoSalao" } do
		t.eq(MN.ServerOnly(name), false, name)
	end
	t.check(src:find("ModelNames.ServerOnly(name)", 1, true) ~= nil, "o Models separa pelo ModelNames.ServerOnly")
	-- o povo da rua foi refeito com outro nome: o de antes não é carregado, e o corpo que os dois usam é
	local models, old = t.require("ReplicatedStorage/Shared/Config").Models, 0
	for name in models do
		old += if MN.Redone(models, name) then 1 else 0
	end
	t.eq(old, 12 + 8 + 1 + 1 + 3, "as doze pessoas de antes, as sete luminárias e o quintal de antes do vidro, a praça com a vaga no lugar de antes, o quintal com os pedestais encostados no muro, e o que saiu do mapa")
	t.eq(MN.Redone(models, "PedVo"), true)
	for _, name in { "PedCorpo", "PovVo", "PedestalTrofeu", "Pombo", "PosteRuaVidro", "Quintal4", "PisoPraca2", "BonecoNeve" } do
		t.eq(MN.Redone(models, name), false, name)
	end
	for _, name in { "PosteRua", "PosteJardim", "PisoPraca", "Quintal3", "Quintal2", "Quintal", "BengalaDoce", "VaralNatal" } do
		t.eq(MN.Redone(models, name), true, name)
	end
	-- o novo ainda sem ID (ou que não carregou) dá lugar ao de antes, com o nome do novo: nunca os blocos
	local ids = MN.Ids({ PosteRuaVidro = 0, PosteRua = 7, Pombo = 5, Quintal3 = 9, Quintal2 = 8, Vazio = 0 } :: any, "PosteRuaVidro")
	t.eq(#ids, 1)
	t.eq(ids[1], 7, "sem o de vidro, o poste de antes")
	ids = MN.Ids({ Quintal3 = 9, Quintal2 = 8 }, "Quintal3")
	t.eq(#ids, 2)
	t.eq(ids[1], 9, "primeiro o novo")
	t.eq(ids[2], 8, "e o de antes, se ele falhar")
	t.eq(MN.Ids({ Pombo = 5 }, "Pombo")[1], 5)
	t.eq(#MN.Ids({ Vazio = 0 }, "Vazio"), 0)
	for name in models do -- quem tem um de antes o tem na lista, com ID
		if string.find(name, "Vidro$") and string.find(name, "^Poste") or name == "Quintal4" or name == "PisoPraca2" then
			t.check(#MN.Ids(models, name) >= 1, name .. " tem alguém para pôr no lugar")
		end
	end
	t.check(src:find("local ids = ModelNames.Ids(Config.Models, name)", 1, true) ~= nil and src:find("pcall(load, target, name, id)", 1, true) ~= nil, "o Models tenta os dois, com o nome do novo")
	t.check(src:find("if ModelNames.Redone(Config.Models, name) then\n\t\t\tcontinue", 1, true) ~= nil, "o Models não carrega quem foi refeito")
	t.check(src:find("ModelNames.Retry(function()", 1, true) ~= nil and src:find("Config.ModelsLoad, task.wait)", 1, true) ~= nil,
		"o Models carrega pelo ModelNames.Retry")
end
