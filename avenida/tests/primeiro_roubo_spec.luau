-- A conta do primeiro roubo por dentro (Config.Analytics.FirstRob, Analytics.FirstRob): onde quem é novo para na frente do caixa. Só gente nova, cada passo uma vez por
-- visita, sem mexer no funil do começo; e a tela só diz com que aparelho o botão apareceu.
local luau = require("@lune/luau")

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local F = Config.Analytics.FirstRob
	local sent, now = {}, 100
	local function signal()
		return { Connect = function() end }
	end
	local data = {}
	local allowed = true
	local Registry = {
		Data = { Get = function(player) return data[player] and { Data = data[player] } end, PlayTimeNow = function() return 5 end },
		RateLimit = { Allow = function() return allowed end }, Remotes = { FirstRob = { OnServerEvent = signal() } },
	}
	local services: any = {
		AnalyticsService = { LogCustomEvent = function(_, player, name, value, fields) table.insert(sent, { player = player, name = name, value = value, fields = fields }) end },
		Players = { GetPlayers = function() return {} end, PlayerAdded = signal() }, RunService = { IsStudio = function() return false end },
		ReplicatedStorage = { Shared = { Config = "Config", FunnelRules = "FunnelRules", StartRules = "StartRules" } },
	}
	local keys = setmetatable({}, { __index = function(_, k) return { Name = k } end })
	local Analytics = luau.load(luau.compile(t.readFile("avenida/src/ServerScriptService/Game/Analytics.luau")), { debugName = "Analytics", environment = setmetatable({
		game = { GetService = function(_, name) return services[name] end }, script = { Parent = { Registry = "Registry" } }, Enum = { AnalyticsCustomFieldKeys = keys },
		os = { clock = function() return now end }, warn = function(...) error(table.concat({ ... }, " ")) end, task = { spawn = function() end },
		require = function(name) return if name == "Registry" then Registry else t.require("ReplicatedStorage/Shared/" .. name) end,
	}, { __index = getfenv() }) })()
	local function person(funnel, lesson)
		local player = { Parent = true }
		data[player] = { Tutorial = lesson, Stats = { Funnel = funnel, Delivered = 0 } }
		return player
	end
	local function last()
		local one = sent[#sent]
		local out = {}
		for i = 1, 3 do
			table.insert(out, one.fields["CustomField0" .. i])
		end
		return one.name .. ": " .. table.concat(out, ", ")
	end

	local new = person(3, 2)
	Analytics.OnSeen(new, "Touch")
	t.eq(last(), F.Event .. ": aparelho=toque, passo=1 viu o botao", "o botão apareceu")
	Analytics.OnSeen(new, "Touch")
	Analytics.OnSeen(new, "Gamepad")
	t.eq(#sent, 1, "uma vez só")
	Analytics.FirstRob(new, "Began")
	Analytics.FirstRob(new, "Began")
	t.eq(last(), F.Event .. ": aparelho=toque, passo=2 apertou", "apertou")
	Analytics.FirstRob(new, "Quit", 0.2)
	t.eq(last(), F.Event .. ": aparelho=toque, passo=3 soltou antes, segurou=ate 0.5 s", "soltou antes, e quanto segurou")
	Analytics.FirstRob(new, "Quit", 2)
	Analytics.FirstRob(new, "Done")
	t.eq(last(), F.Event .. ": aparelho=toque, passo=4 roubou", "roubou")
	t.eq(#sent, 4, "cada passo uma vez")
	t.eq(data[new].Stats.Funnel, 3, "o funil não se mexe")

	-- quem não conta
	sent = {}
	for name, who in { ["já jogava antes do funil"] = person(nil, 1), ["já roubou"] = person(4, 3), ["sem save"] = {} } do
		Analytics.OnSeen(who, "Touch")
		Analytics.FirstRob(who, "Began")
		t.eq(#sent, 0, name .. ": não conta")
	end
	-- lixo da tela
	local other = person(3, 1)
	for _, junk in { 5, "Telepatia", {}, true } :: { any } do
		Analytics.OnSeen(other, junk)
	end
	Analytics.OnSeen(other, nil)
	allowed = false
	Analytics.OnSeen(other, "Touch")
	t.eq(#sent, 0, "lixo e pedidos demais: nada")
	Analytics.FirstRob(other, "Pulou")
	t.eq(#sent, 0, "um passo que não existe: nada")
	Analytics.FirstRob(other, "Began")
	t.eq(last(), F.Event .. ": aparelho=?, passo=2 apertou", "a tela não avisou: conta mesmo assim")
	Analytics.OnPlayerRemoving(other)
	Analytics.FirstRob(other, "Began")
	t.eq(sent[#sent].name, F.Event, "outra visita: conta de novo")

	-- o funil do começo é para sempre: os nomes e a ordem não mudam
	local names = {}
	for _, step in Config.Analytics.Funnel.Steps do
		table.insert(names, step.Id)
	end
	t.eq(table.concat(names, " "), "Entrou Jogou Chegou Roubou Entregou Melhorou Aprendeu Outra Ficou", "o funil do começo")
	t.check(F.Event ~= Config.Analytics.FirstHeist, "um evento novo, e não o do primeiro assalto")
end
