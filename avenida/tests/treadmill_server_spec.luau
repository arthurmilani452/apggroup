-- A esteira no servidor (Game/Treadmill) com um mundo falso, do lado de fora do muro (24/12): Training (só quem corre na PRÓPRIA esteira,
-- agora) e o aviso de quem sobe na de outra pessoa (um por subida, nunca dois colados, com o nome do dono)
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local T = Config.Treadmill

	local Shared = setmetatable({}, { __index = function(_, name) return name end })
	local w: any = { clock = 100, under = nil, notices = {} }
	local plots: any, saves: any = {}, {}
	local Registry: any = {
		Data = { Get = function(player) return saves[player] end },
		Plots = { Of = function(player) return plots[player] end },
		Remotes = { NotifyPlayer = function(player, key, args, kind) table.insert(w.notices, { player = player, key = key, args = args, kind = kind }) end },
	}
	-- os mini-jogos têm o teste deles (treadmill_referee_spec): aqui ninguém está jogando
	local Referee: any = { Step = function() return 0 end, Drop = function() end, Forget = function() end, OnPress = function() end }
	local services: any = {
		Players = { GetPlayers = function() return {} end },
		ReplicatedStorage = { Shared = Shared },
		Workspace = { Raycast = function() return if w.under then { Instance = w.under } else nil end },
	}
	local Treadmill = luau.load(t.readFile("avenida/src/ServerScriptService/Game/Treadmill.luau"), {
		debugName = "Treadmill",
		environment = setmetatable({
			script = { Parent = { Registry = "Registry", PlotBuilder = "PlotBuilder", TreadmillReferee = "TreadmillReferee" } },
			game = { GetService = function(_, name) return services[name] end },
			require = function(name)
				return if name == "Registry" then Registry elseif name == "PlotBuilder" then { SkinTreadmill = function() end }
					elseif name == "TreadmillReferee" then Referee else t.require("ReplicatedStorage/Shared/" .. name)
			end,
			RaycastParams = { new = function() return {} end },
			Enum = { RaycastFilterType = { Include = 1 }, HumanoidRigType = { R6 = 1, R15 = 2 } },
			Vector3 = roblox.Vector3,
			os = { clock = function() return w.clock end },
			warn = function() end,
		}, { __index = getfenv() }) :: any,
	})()

	-- uma peça de mentira: o bastante para o Treadmill (filhos pelo nome, atributos, o pai)
	local function inst(class: string, children: any?): any
		local self: any = { Parent = "mapa", attrs = {}, Size = roblox.Vector3.new(2, 2, 1), Position = roblox.Vector3.new(0, 5, 0) }
		function self:IsA(name) return name == class or (class == "Part" and name == "BasePart") end
		function self:FindFirstChild(name) return children and children[name] end
		function self:FindFirstChildOfClass(name) return children and children[name] end
		function self:GetAttribute(name) return self.attrs[name] end
		function self:SetAttribute(name, value) self.attrs[name] = value end
		return self
	end
	local function person(name: string): (any, any)
		local belt = inst("Part")
		local built = inst("Model", { Treadmill = inst("Model", { Belt = belt }) })
		local humanoid = inst("Humanoid")
		humanoid.Health, humanoid.RigType, humanoid.HipHeight = 100, 2, 2
		local player: any = { Name = string.lower(name), DisplayName = name, Character = inst("Model", { Humanoid = humanoid, HumanoidRootPart = inst("Part") }) }
		plots[player] = inst("Folder", { Built = built })
		saves[player] = { Data = { Treadmill = { Tier = 1, Level = 0, Bar = 0 } } }
		Treadmill.OnPlot(player)
		return player, belt
	end
	local ana, anaBelt = person("Ana")
	local beto, betoBelt = person("Beto")
	local function step(player: any, belt: any?, runs: boolean)
		w.under = belt
		Treadmill.OnRun(player, runs)
		Treadmill.Step(player, 0.25)
	end

	---------------------------------------------------------------- Training
	t.check(not Treadmill.Training(ana) and not Treadmill.Training({}), "ninguém treina no começo")
	step(ana, anaBelt, true)
	t.check(Treadmill.Training(ana) and not Treadmill.Training(beto), "a Ana corre na dela: só ela está treinando")
	step(ana, anaBelt, false)
	t.check(not Treadmill.Training(ana), "parou de correr, em cima da lona: não está treinando")
	step(ana, betoBelt, true)
	t.check(not Treadmill.Training(ana) and not Treadmill.Training(beto), "correndo na esteira do Beto ninguém está treinando")
	step(ana, nil, true)
	t.check(not Treadmill.Training(ana), "correndo fora da lona não conta")
	step(ana, anaBelt, true)
	anaBelt.Parent = nil
	t.check(not Treadmill.Training(ana), "a base refeita (a lona velha saiu do mapa) não segura a proteção")
	anaBelt.Parent = "mapa"
	step(ana, anaBelt, true)
	t.check(Treadmill.Training(ana), "de volta na dela")
	Treadmill.OnPlayerRemoving(ana)
	t.check(not Treadmill.Training(ana), "saiu do jogo")

	---------------------------------------------------------------- o aviso de quem sobe na de outra pessoa
	Treadmill.OnPlot(ana)
	local bar = saves[ana].Data.Treadmill.Bar
	w.notices = {}
	w.clock += 1000
	step(beto, betoBelt, true)
	t.eq(#w.notices, 0, "na própria esteira: sem aviso")
	step(beto, anaBelt, true)
	t.eq(#w.notices, 1, "subiu na da Ana: um aviso")
	local n = w.notices[1]
	t.check(n and n.player == beto and n.key == "TREAD_OTHER" and n.args.name == "Ana" and n.kind == "info", "para ele, com o nome da dona")
	for _ = 1, 200 do
		w.clock += T.CheckEvery
		step(beto, anaBelt, true)
	end
	t.eq(#w.notices, 1, "ficou em cima: não repete")
	step(beto, nil, true)
	w.clock += 0.25
	step(beto, anaBelt, true)
	t.eq(#w.notices, 2, "desceu e subiu de novo muito depois do primeiro: outro aviso")
	for _ = 1, 20 do
		w.clock += 0.25
		step(beto, nil, true)
		step(beto, anaBelt, true)
	end
	t.eq(#w.notices, 2, "pulando em cima dela: nunca dois avisos colados")
	w.clock += T.GuestGap
	step(beto, nil, true)
	step(beto, anaBelt, false)
	t.eq(#w.notices, 3, "passado o GuestGap, sobe outra vez: avisa (parado também)")
	t.eq(saves[ana].Data.Treadmill.Bar, bar, "correr na dos outros não enche a barra da Ana")
	t.check(T.GuestGap >= 10, "GuestGap: sem encher a tela de aviso")

	for _, lang in { "pt", "en" } do
		local text = Strings[lang].TREAD_OTHER
		t.check(string.find(text, "{name}", 1, true) ~= nil and #text <= 90, lang .. ": o aviso diz de quem é e cabe na tela")
	end
end
