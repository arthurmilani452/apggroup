-- Os três ladrões rivais estão DESLIGADOS (Config.Rivals.On = false, pedido do dono): nada nasce no servidor nem na tela, ninguém fala deles, e o que os outros
-- sistemas perguntam a eles responde "ninguém". O código, a ordem e os Ids ficam (o rival_spec, o rival_server_spec e o rival_tela_spec os ligam só para conferir).
local luau = require("@lune/luau")

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Rules = t.require("ReplicatedStorage/Shared/RivalRules")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local C = Config.Rivals

	t.eq(C.On, false, "desligados")
	for n = 0, 8 do
		t.eq(Rules.Count(n), 0, "com " .. n .. " pessoas não cabe nenhum")
	end
	-- a ordem e os Ids são para sempre
	local ids = {}
	for i, who in C.People do
		ids[i] = who.Id .. who.User
	end
	t.eq(table.concat(ids, " "), "MaoLeve-101 Fumaca-102 Pantufa-103", "a ordem e os Ids não mudam")

	-- no servidor: o Init não cria pasta, laço nem sorte; e quem pergunta a ele ouve "ninguém"
	local function never(what)
		return setmetatable({}, {
			__index = function(_, k) error(what .. "." .. tostring(k) .. " não devia ser usado", 0) end,
			__newindex = function(_, k) error(what .. "." .. tostring(k) .. " não devia ser escrito", 0) end,
		})
	end
	local Shared = setmetatable({}, { __index = function(_, name) return name end })
	local Rivals = luau.load(t.readFile("avenida/src/ServerScriptService/Game/Rivals.luau"), {
		debugName = "Rivals (desligados)",
		environment = setmetatable({
			script = { Parent = { Registry = "Registry" } },
			game = { GetService = function() return { Shared = Shared } end },
			require = function(name) return if name == "Registry" then never("Registry") else t.require("ReplicatedStorage/Shared/" .. name) end,
			Instance = never("Instance"), Random = never("Random"), task = never("task"), workspace = never("workspace"),
		}, { __index = getfenv() }) :: any,
	})()
	local ok, err = pcall(Rivals.Init)
	t.check(ok, "o Init não faz nada: " .. tostring(err))
	t.eq(Rivals.System(), nil, "nenhum sistema")
	t.eq(Rivals.Yield(), nil, "nenhum terreno guardado por eles: a praça inteira é das pessoas")
	t.eq(#Rivals.Bodies() + #Rivals.Yard(1), 0, "nenhum corpo, nem no quintal de ninguém")
	t.eq(Rivals.Bitten(-101), false, "o cachorro não morde ninguém deles")
	t.check(not Rivals.Hurt({ GetAttribute = function() return 1 end }, 10, nil) and not Rivals.Slip({ GetAttribute = function() return 1 end }, 1), "nem golpe, nem casca de banana")
	Rivals.OnPlayerRemoving({ UserId = 1 })

	-- na tela: o Start sai antes de esperar os corpos, e ninguém tem corpo deles
	local function loose(): any
		return setmetatable({}, { __index = function() return loose() end, __call = function() return loose() end })
	end
	local waited = 0
	local Screen = luau.load(t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/Rivals.luau"), {
		debugName = "Rivals (tela, desligados)",
		environment = setmetatable({
			script = { Parent = { WaitForChild = function(_, name) return "tela:" .. name end } },
			game = { GetService = function(_, name)
				return if name ~= "ReplicatedStorage" then loose() else {
					WaitForChild = function(_, what)
						waited += if what == "RivalBodies" then 1 else 0
						return if what == "Shared" then { WaitForChild = function(_, name) return name end } else loose()
					end,
				}
			end },
			require = function(name) return if string.sub(name, 1, 5) == "tela:" then loose() else t.require("ReplicatedStorage/Shared/" .. name) end,
			Color3 = loose(), Vector3 = loose(), CFrame = loose(), Enum = loose(), Instance = loose(), workspace = loose(), RaycastParams = loose(), UDim2 = loose(), Vector2 = loose(),
			TweenInfo = loose(), NumberSequence = loose(), ColorSequence = loose(), NumberSequenceKeypoint = loose(), NumberRange = loose(),
		}, { __index = getfenv() }) :: any,
	})()
	Screen.Start()
	t.eq(waited, 0, "a tela nem espera os corpos deles")
	t.eq(#Screen.Bodies(), 0, "nenhum corpo na tela")
	t.eq(Screen.Body(-101), nil, "nem para o cachorro correr atrás")
	-- e o servidor nem monta os corpos
	local bodies = t.readFile("avenida/src/ServerScriptService/Game/PedestrianBodies.luau")
	t.check(string.find(bodies, 'if Config.Rivals.On then\n\t\t\tpublish("RivalBodies"', 1, true), "os corpos deles só são montados com eles ligados")

	-- ninguém mais fala deles: os textos deles são só os RIVAL_, que só o Game/Rivals (e o saco deles) manda
	for _, lang in { "pt", "en" } do
		local names = {}
		for _, who in C.People do
			table.insert(names, string.lower(Strings[lang]["RIVAL_" .. who.Id]))
		end
		for key, text in Strings[lang] do
			if type(text) == "string" and string.sub(key, 1, 6) ~= "RIVAL_" then
				local low = string.lower(text)
				t.check(not string.find(low, "rival", 1, true), lang .. "." .. key .. " fala de rival")
				for _, name in names do
					t.check(not string.find(low, name, 1, true), lang .. "." .. key .. " fala de " .. name)
				end
			end
		end
	end
end
