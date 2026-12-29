-- A esteira no servidor (Game/Treadmill) com um mundo falso, do lado de fora do muro (24/12): Training (só quem corre na PRÓPRIA esteira,
-- agora) e o aviso de quem sobe na de outra pessoa (um por subida, nunca dois colados, com o nome do dono)
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local T = Config.Treadmill

	local Shared = setmetatable({}, { __index = function(_, name) return name end })
	local w: any = { clock = 100, under = nil, notices = {}, sent = {}, came = nil, ready = {}, warned = {} } -- came = o modelo que entra na troca; ready = os das próximas
	local plots: any, saves: any = {}, {}
	local picks: any, allow = {}, true -- o que o juiz recebeu do quadro
	local Registry: any = {
		RateLimit = { Allow = function(_, what) return what ~= "TreadmillPick" or allow end },
		Data = { Get = function(player) return saves[player] end },
		Plots = { Of = function(player) return plots[player] end },
		Remotes = {
			NotifyPlayer = function(player, key, args, kind) table.insert(w.notices, { player = player, key = key, args = args, kind = kind }) end,
			Event = { FireClient = function(_, player, kind, data) table.insert(w.sent, { player = player, kind = kind, data = data }) end },
		},
	}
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
				return if name == "Registry" then Registry
					elseif name == "PlotBuilder" then { -- como o de verdade: a troca diz no modelo quem entrou
						SkinTreadmill = function(built) built:FindFirstChild("Treadmill"):SetAttribute("Skin", w.came) return w.came ~= nil end,
						TreadmillModel = function(stage) return w.ready[stage] or "" end,
					}
					elseif name == "TreadmillReferee" then { -- sem mini-jogo: só anota
						Drop = function() end, Forget = function() end,
						Step = function(player) table.insert(picks, { step = player }) return 0 end,
						Pick = function(player, kind) table.insert(picks, { player = player, kind = kind }) return kind == "Hop" end,
					}
					else t.require("ReplicatedStorage/Shared/" .. name)
			end,
			RaycastParams = { new = function() return {} end },
			Enum = { RaycastFilterType = { Include = 1 }, HumanoidRigType = { R6 = 1, R15 = 2 } },
			Vector3 = roblox.Vector3,
			os = { clock = function() return w.clock end },
			warn = function(...) table.insert(w.warned, table.concat({ ... }, " ")) end,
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
		local model = inst("Model", { Belt = belt })
		local built = inst("Model", { Treadmill = model })
		model.Parent = built -- a troca de nível procura a base pelo pai do modelo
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

	---------------------------------------------------------------- o quadro dos jogos
	-- o botão: só o dono, de pé e perto da esteira dele; aceito, um passo na hora (quem já está na lona começa sem esperar o laço)
	Treadmill.OnPlot(ana)
	Treadmill.OnPlot(beto)
	local root = ana.Character:FindFirstChild("HumanoidRootPart")
	local humanoid = ana.Character:FindFirstChild("Humanoid")
	local function pick(player: any, kind: any): number
		picks = {}
		Treadmill.OnPick(player, kind)
		return #picks
	end
	t.eq(pick(ana, "Hop"), 2, "escolheu: o juiz e um passo")
	t.check(picks[1].player == ana and picks[1].kind == "Hop" and picks[2].step == ana, "na esteira dela")
	t.eq(pick(ana, "Dance"), 1, "jogo que não existe: o juiz recusa e não tem passo")
	root.Position = anaBelt.Position + roblox.Vector3.new(0, 0, Config.TreadmillPlay.Pick.Near + 1)
	t.eq(pick(ana, "Hop"), 0, "de longe não vale")
	root.Position = anaBelt.Position + roblox.Vector3.new(0, 0, Config.TreadmillPlay.Pick.Near - 1)
	t.eq(pick(ana, "Hop"), 2, "do lado vale")
	humanoid.Health = 0
	t.eq(pick(ana, "Hop"), 0, "caído não vale")
	humanoid.Health = 100
	allow = false
	t.eq(pick(ana, "Hop"), 0, "pedindo demais não vale")
	allow = true
	t.eq(pick({ Name = "sem base" }, "Hop"), 0, "quem não tem esteira")
	anaBelt.Parent = nil
	t.eq(pick(ana, "Hop"), 0, "a base sendo refeita")
	anaBelt.Parent = "mapa"
	-- as medalhas dela ficam no modelo da esteira: o quadro de todo mundo lê dali
	local tread = plots[ana]:FindFirstChild("Built"):FindFirstChild("Treadmill")
	saves[ana].Data.Toys = { Best = { Hop = 5 }, Gold = { Safe = 1 } }
	step(ana, anaBelt, true)
	t.eq(tread.attrs.Toys, "5;0;0;5;0;0;0", "os recordes no modelo")
	saves[ana].Data.Toys = nil
	step(ana, anaBelt, true)
	t.eq(tread.attrs.Toys, "0;0;0;0;0;0;0", "save sem o campo")

	---------------------------------------------------------------- o nome segue o modelo que entrou de verdade
	local Look, Rules = t.require("ReplicatedStorage/Shared/TreadmillLook"), t.require("ReplicatedStorage/Shared/TreadmillRules")
	local function rise(stage: number, came: string?): any -- a Ana chega na esteira `stage`, e o modelo que entra é o `came`; devolve o aviso dela
		local before = T.Stages[stage].Level - 1
		w.came, w.sent = came, {}
		saves[ana].Data.Treadmill = { Tier = 1, Level = before, Bar = Rules.Need(before) - 1e-3 }
		step(ana, anaBelt, true)
		t.check(#w.sent == 1 and w.sent[1].kind == "TreadmillLevel" and w.sent[1].player == ana and w.sent[1].data.stage == stage, "chegou na esteira " .. stage .. ": um aviso só, para ela")
		return w.sent[1].data
	end
	w.ready = { [8] = "EsteiraNova8" }
	local said = rise(7, "EsteiraNova7")
	t.eq(said.skin, "EsteiraNova7", "o aviso leva o modelo que entrou")
	t.eq(Look.NameKey(said.stage, nil, said.skin), "TREAD_OLD_7", "a do tema não veio: o letreiro diz o nome da que entrou")
	t.eq(tread.attrs.NextSkin, "EsteiraNova8", "e a barra promete a próxima com o modelo que ela terá")
	said = rise(7, "EsteiraTema7")
	t.eq(Look.NameKey(said.stage, nil, said.skin), "TREAD_NAME_7", "a do tema entrou: o nome dela")
	w.ready[8] = "EsteiraTema8" -- a do tema da próxima chegou enquanto ela corria
	step(ana, anaBelt, true)
	t.eq(tread.attrs.NextSkin, "EsteiraTema8", "a promessa muda sem refazer a base")
	said = rise(7, nil)
	t.eq(Look.NameKey(said.stage, nil, said.skin), "TREAD_OLD_7", "base em blocos: o nome de antes, nunca o do tema")
	rise(#T.Stages, "EsteiraTema" .. #T.Stages)
	t.eq(tread.attrs.NextSkin, nil, "na última não tem próxima")
	t.eq(#w.warned, 0, "nenhum aviso de erro: " .. table.concat(w.warned, " | "))

	---------------------------------------------------------------- o save: o campo dos mini-jogos
	-- as funções de verdade do Data.luau (o módulo inteiro usa serviços do Roblox)
	local source = t.readFile("avenida/src/ServerScriptService/Game/Data.luau")
	local function piece(name: string): string
		local from = string.find(source, "local function " .. name .. "(", 1, true) :: number
		local _, to = string.find(source, "\nend\n", from, true)
		return string.sub(source, from, to)
	end
	local reconcile = luau.load(piece("defaultData") .. piece("fill") .. piece("reconcile") .. "return reconcile", {
		environment = setmetatable({
			TreadmillRules = t.require("ReplicatedStorage/Shared/TreadmillRules"), TreadmillPlay = t.require("ReplicatedStorage/Shared/TreadmillPlay"),
			LevelRules = t.require("ReplicatedStorage/Shared/LevelRules"),
		}, { __index = getfenv() }) :: any,
	})()
	local old = reconcile({ Wallet = 5 })
	t.check(old.Wallet == 5 and next(old.Toys.Best) == nil and next(old.Toys.Gold) == nil, "save de antes dos seis jogos: ganha o campo vazio")
	local mine = reconcile({ Toys = { Best = { Hop = 9, Dance = 3, Safe = 1e9 }, Gold = { Hop = 1 } } })
	t.check(mine.Toys.Best.Hop == 9 and mine.Toys.Best.Dance == nil and mine.Toys.Best.Safe == Config.TreadmillPlay.Safe.Locks and mine.Toys.Gold.Hop == 1, "o dele fica, saneado")
	t.check(type(reconcile({ Toys = "lixo" }).Toys.Best) == "table", "estragado: volta ao vazio")
	-- a ficha limpa não devolve o prêmio de uma vez na vida
	t.check(not table.find(t.require("ReplicatedStorage/Shared/RebirthRules").Reset, "Toys"), "a ficha limpa não mexe nas medalhas")

	for _, lang in { "pt", "en" } do
		local text = Strings[lang].TREAD_OTHER
		t.check(string.find(text, "{name}", 1, true) ~= nil and #text <= 90, lang .. ": o aviso diz de quem é e cabe na tela")
	end
end
