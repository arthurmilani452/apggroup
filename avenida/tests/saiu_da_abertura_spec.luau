-- Quem é novo nasce no começo do filme da abertura, escondido atrás dele, e a lição anda no mesmo instante. O funil e os tempos só contam que a pessoa está jogando
-- quando a tela diz que saiu da abertura ("Over"): quem fecha o jogo no meio do filme conta como quem saiu nele. E os modelos que faltam só chegam depois do filme.
local luau = require("@lune/luau")

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local steps, sent, now, handler = {}, {}, 100, nil
	local function signal()
		return { Connect = function(_, f) return f end }
	end
	local data = {}
	local people = {}
	local Registry: any = {
		Data = { Get = function(player) return data[player] and { Data = data[player] } end, PlayTimeNow = function() return 5 end },
		RateLimit = { Allow = function() return true end }, Joined = {},
		Remotes = { FirstRob = { OnServerEvent = { Connect = function(_, f) handler = f end } } },
	}
	local services: any = {
		AnalyticsService = {
			LogCustomEvent = function(_, player, name, value, fields) table.insert(sent, `{name} {value} {fields.CustomField01}`) end,
			LogOnboardingFunnelStepEvent = function(_, player, step) steps[player] = step end,
		},
		Players = { GetPlayers = function() return people end, PlayerAdded = signal() }, RunService = { IsStudio = function() return false end },
		ReplicatedStorage = { Shared = { Config = "Config", FunnelRules = "FunnelRules", StartRules = "StartRules" } },
	}
	local keys = setmetatable({}, { __index = function(_, k) return { Name = k } end })
	local Analytics = luau.load(luau.compile(t.readFile("avenida/src/ServerScriptService/Game/Analytics.luau")), { debugName = "Analytics", environment = setmetatable({
		game = { GetService = function(_, service) return services[service] end }, script = { Parent = { Registry = "Registry" } }, Enum = { AnalyticsCustomFieldKeys = keys },
		os = { clock = function() return now end }, warn = function(...) error(table.concat({ ... }, " ")) end, task = { spawn = function() end },
		require = function(module) return if module == "Registry" then Registry else t.require("ReplicatedStorage/Shared/" .. module) end,
	}, { __index = getfenv() }) })()
	local function person(lesson)
		local player: any = { Parent = true, CharacterAdded = { Connect = function(self, f) self.Fire = f end } }
		data[player] = { Tutorial = lesson, Weapons = { Soco = 1 }, Stats = { Delivered = 0, ShopsRobbed = {} } }
		table.insert(people, player)
		return player
	end

	-- a primeira pessoa de um servidor novo entrou 8 s antes de os sistemas ligarem: a espera dela conta inteira
	local ana, bia, lost, old = person(0), person(0), person(0), person(6)
	Registry.Joined[ana] = 92
	Analytics.Init()
	t.check(handler ~= nil, "escuta a tela depois de anotar quem já estava")
	handler(ana, "Loaded")
	t.eq(sent[1], "tempo_de_entrada 8 passo=1 o jogo carregou", "desde que ela entrou, não desde que a contagem ligou")

	-- o filme começa, o boneco nasce atrás dele e a lição vai para o 2: ainda é o filme
	for _, who in { ana, bia } do
		Analytics.Follow(who)
		handler(who, "Film")
		who.CharacterAdded.Fire()
		data[who].Tutorial = 2
	end
	now += 4
	Analytics.Follow(ana)
	Analytics.Follow(bia)
	t.check(steps[ana] == 1 and steps[bia] == 1, "no meio do filme ninguém saiu da abertura")
	Analytics.OnPlayerRemoving(bia) -- fechou no filme
	t.eq(steps[bia], 1, "quem fecha no meio do filme fica no passo 1")
	now += 5
	handler(ana, "Over")
	Analytics.Follow(ana)
	t.eq(steps[ana], 3, "acabou o filme: saiu da abertura e está na Pastelaria")
	t.eq(sent[#sent], "tempo_de_entrada 17 passo=6 acabou o filme")
	-- e o primeiro roubo conta desde que ela pôde jogar
	now += 3
	Analytics.OnRegisterStarted(ana, "Pastelaria")
	t.eq(sent[#sent], `{Config.Analytics.FirstHeist} 3 shop=Pastelaria`, "os 5 s de filme com o boneco já nascido não entram")

	-- o aviso que se perdeu não prende ninguém: quem roubou o caixa está jogando
	Analytics.Follow(lost)
	lost.CharacterAdded.Fire()
	data[lost].Tutorial = 2
	Analytics.Follow(lost)
	t.eq(steps[lost], 1)
	data[lost].Tutorial = 3
	Analytics.Follow(lost)
	t.eq(steps[lost], 4, "roubou: os passos de trás também contam")

	-- quem volta sai do título quando quer: não entra na conta da espera
	local before = #sent
	handler(old, "Over")
	t.eq(#sent, before, "quem já jogava não conta")
	t.eq(Registry.Joined[bia], nil)

	-- a tela diz mesmo: ao sair do título, por qualquer caminho, e quando o título falha
	local scenes = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/Cutscenes.luau")
	local leave = string.match(scenes, "local function leave%(landed: boolean%).-\n\tend\n") or ""
	t.check(string.find(leave, 'pcall(Cutscenes.Entry, "Over")', 1, true) ~= nil, "o leave avisa")
	t.check(string.find(t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/ClientMain.client.luau"), 'Cutscenes.Entry("Over")', 1, true) ~= nil, "e o título que falhou também")
	t.check(Config.Analytics.Entry.Rate >= 4, "pular logo no começo manda três avisos juntos: nenhum pode se perder")
end
