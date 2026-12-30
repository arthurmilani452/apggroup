-- O minuto depois da primeira entrega (Config.Analytics.Later, Analytics.Later): só gente nova, só na visita em que ela aconteceu, cada passo uma vez. E as notas que
-- ficaram no chão (Newcomer.Rest): a primeira entrega paga uma vez por save, e com elas dá sempre para a primeira arma.
local luau = require("@lune/luau")

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local L = Config.Analytics.Later
	local sent, now = {}, 100
	local function signal()
		return { Connect = function() end }
	end
	local data = {}
	local wallet = {}
	local Registry = {
		Data = { Get = function(player) return data[player] and { Data = data[player] } end, PlayTimeNow = function() return 5 end },
		RateLimit = { Allow = function() return true end }, Remotes = { FirstRob = { OnServerEvent = signal() } },
		Economy = { AddWallet = function(player, money) wallet[player] = (wallet[player] or 0) + money end },
	}
	local services: any = {
		AnalyticsService = {
			LogCustomEvent = function(_, player, name, value, fields) table.insert(sent, { player = player, name = name, value = value, step = fields.CustomField01 }) end,
			LogOnboardingFunnelStepEvent = function() end,
		},
		Players = { GetPlayers = function() return {} end, PlayerAdded = signal() }, RunService = { IsStudio = function() return false end },
		ReplicatedStorage = { Shared = { Config = "Config", FunnelRules = "FunnelRules", StartRules = "StartRules" } },
	}
	local keys = setmetatable({}, { __index = function(_, k) return { Name = k } end })
	local function load(name)
		return luau.load(luau.compile(t.readFile("avenida/src/ServerScriptService/Game/" .. name .. ".luau")), { debugName = name, environment = setmetatable({
			game = { GetService = function(_, service) return services[service] end }, script = { Parent = { Registry = "Registry" } }, Enum = { AnalyticsCustomFieldKeys = keys },
			os = { clock = function() return now end }, warn = function(...) error(table.concat({ ... }, " ")) end, task = { spawn = function() end },
			require = function(module) return if module == "Registry" then Registry else t.require("ReplicatedStorage/Shared/" .. module) end,
		}, { __index = getfenv() }) })()
	end
	local Analytics, Newcomer = load("Analytics"), load("Newcomer")
	local function person(funnel, lesson, delivered)
		local bag = { 0 }
		local player = { Parent = true, Bag = bag, Character = { GetAttribute = function() return bag[1] end } }
		data[player] = { Tutorial = lesson, Weapons = { Soco = 1 }, Stats = { Funnel = funnel, Delivered = delivered } }
		return player
	end
	local function heard(player)
		local out = {}
		for _, one in sent do
			if one.player == player and one.name == L.Event then
				table.insert(out, one.step:gsub("passo=", "") .. " " .. one.value)
			end
		end
		return table.concat(out, ", ")
	end

	local new = person(3, 2, 0)
	Analytics.Follow(new)
	Analytics.FirstRob(new, "Done")
	now += 20
	new.Bag[1] = 60
	Analytics.Follow(new)
	t.eq(heard(new), "", "ainda com o primeiro malote: nada")
	new.Bag[1], data[new].Stats.Delivered, data[new].Tutorial = 0, 1, 5
	Analytics.Follow(new)
	t.eq(heard(new), "1 chegou em casa 20", "quanto levou do roubo até em casa")
	now += 15
	data[new].Weapons.Chinelo = 1
	Analytics.Follow(new)
	Analytics.Follow(new)
	t.eq(heard(new), "1 chegou em casa 20, 2 comprou a arma 15", "uma vez só, contando da entrega")
	now += 30
	new.Bag[1] = 60
	Analytics.Follow(new)
	now += 10
	new.Bag[1], data[new].Stats.Delivered = 0, 2
	Analytics.Follow(new)
	Analytics.Follow(new)
	t.eq(heard(new), "1 chegou em casa 20, 2 comprou a arma 15, 3 roubou de novo 45, 4 entregou de novo 55")

	-- entregou de novo entre uma volta do laço e outra, sem arma: o roubo conta junto, e a quinta entrega não vira "comprou"
	local quick = person(3, 3, 0)
	Analytics.Follow(quick)
	data[quick].Stats.Delivered = 5
	Analytics.Follow(quick)
	t.eq(heard(quick), "1 chegou em casa 0, 3 roubou de novo 0, 4 entregou de novo 0")

	-- quem já tinha entregado em outra visita, e quem jogava antes do funil: nada
	local back, old = person(5, 5, 1), person(nil, 5, 0)
	for _, player in { back, old } do
		Analytics.Follow(player)
		data[player].Stats.Delivered += 1
		Analytics.Follow(player)
		t.eq(heard(player), "")
	end
	-- saiu e voltou: a conta é da visita
	Analytics.OnPlayerRemoving(new)
	Analytics.Follow(new)
	data[new].Stats.Delivered = 3
	Analytics.Follow(new)
	t.eq(#heard(new):split(","), 4, "nada a mais na visita seguinte")
	for _, name in L.Steps do
		t.check(#name <= 40 and not name:find("[^%w %.]"), name .. ": cabe no painel, sem acento")
	end

	-- as notas que ficaram no chão
	local S = t.require("ReplicatedStorage/Shared/StartRules")
	local walker = person(3, 4, 1)
	data[walker].Trail = S.Add(S.Add(0, 2), 3)
	t.eq(Newcomer.Rest(walker), (Config.Start.Notes - 2) * Config.Start.Value)
	t.eq(wallet[walker], (Config.Start.Notes - 2) * Config.Start.Value)
	t.eq(Newcomer.Rest(walker), 0, "uma vez por save")
	t.eq(wallet[walker], (Config.Start.Notes - 2) * Config.Start.Value)
	t.eq(Newcomer.Rest({}), 0, "sem save, nada")
	local carry = t.readFile("avenida/src/ServerScriptService/Game/Carry.luau")
	t.check(carry:find("if first and Registry.Newcomer and Registry.Newcomer.Rest then", 1, true) ~= nil, "a entrega chama, só na primeira")
end
