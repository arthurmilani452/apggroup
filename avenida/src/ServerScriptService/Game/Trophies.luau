--[[
	Trophies (servidor): a estante de troféus (Config.Trophies; as contas no Shared/TrophyRules).
	Todo item de vitrine entregue passa por aqui. O que a pessoa ainda não tinha (ou tinha com acabamento mais simples) entra na estante da base
	dela, que os outros veem; a prateleira que junta tudo o que a zona pede (TrophyRules.Asked) paga o prêmio dela, uma vez na vida.
	  Trophies.OnDelivered(player, item, acabamento?) - o Carry chama na entrega, depois do dinheiro do item. Devolve o recado da tela
	                          { item, finish, was, better, zone, have, all, total, prize, done, full } (was = o que havia: 0 a 3) ou nil (repetido, ou perfil que não salva)
	  Trophies.State(player)  - os troféus num texto, para o State (TrophyRules.Encode)
	  Trophies.Make(deps)     - as mesmas regras com o perfil e os envios de fora (o spec do Lune usa um falso)
	O prêmio não passa pelo bônus de dinheiro (Game/Bonus) e não conta como roubo.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local LevelRules = require(ReplicatedStorage.Shared.LevelRules)
local Rules = require(ReplicatedStorage.Shared.TrophyRules)
local Registry = require(script.Parent.Registry)

local Trophies = { Warn = warn :: (...any) -> () } -- o teste troca o aviso para conferir que ele saiu

local C = Config.Trophies

export type News = { item: string, finish: number, was: number, better: boolean, zone: number, have: number, all: number, total: number, prize: number, done: boolean, full: boolean }
export type Deps = {
	Profile: (player: any) -> any?, -- o perfil carregado (Data.Get)
	Done: (player: any, news: News) -> (), -- já está no save: gravar, refazer a estante, placar
}

function Trophies.Make(deps: Deps)
	local system = {}

	function system.OnDelivered(player: any, item: any, shine: any): News?
		local profile = deps.Profile(player)
		-- sem carregar, só-leitura ou já saindo: o troféu sumiria, e o prêmio de "uma vez na vida" também
		if not (type(profile) == "table" and type(profile.Data) == "table" and profile.CanSave == true and profile.Final ~= true) then
			return nil
		end
		local data = profile.Data
		local box = data.Trophies
		local was = Rules.Held(box.Items, item)
		local what = Rules.Add(box.Items, item, shine)
		local trophy = Rules.Of(item)
		if not (what and trophy) then
			return nil
		end
		local zone = trophy.Zone
		local news: News = {
			item = trophy.Item, finish = box.Items[trophy.Item], was = was, better = what == "melhor", zone = zone,
			have = Rules.Count(box.Items, zone), all = #Rules.Zone(zone), total = Rules.Count(box.Items), prize = 0, done = false, full = false,
		}
		local key = tostring(zone) -- no DataStore, número solto na chave vira lista furada
		if Rules.Left(box.Items, zone) == 0 and box.Paid[key] ~= true then
			-- marcar e pagar no mesmo instante: um save no meio nunca grava um lado sem o outro
			box.Paid[key] = true
			news.prize, news.done = math.floor((C.Prize[zone] or 0) * LevelRules.Loot(LevelRules.Level(data)) + 0.5), true
			news.full = C.Tops[zone] ~= nil and Rules.Closed(box.Items, box.Paid) -- a última das cinco: a estante vira de ouro
			data.Wallet += news.prize
		end
		local ok, err = pcall(deps.Done, player, news)
		if not ok then
			Trophies.Warn("[Trophies] o depois do troféu falhou:", err)
		end
		return news
	end

	function system.State(player: any): string?
		local profile = deps.Profile(player)
		local box = profile and profile.Data.Trophies
		return if profile then Rules.Encode(box and box.Items, box and box.Paid) else nil
	end

	return system
end

---------------------------------------------------------------------
-- O servidor de verdade
---------------------------------------------------------------------

local function try(what: string, fn: (...any) -> ...any, ...: any)
	local ok, err = pcall(fn, ...)
	if not ok then
		warn("[Trophies] " .. what .. " falhou:", err)
	end
end

local system = Trophies.Make({
	Profile = function(player)
		return Registry.Data.Get(player)
	end,
	Done = function(player, news)
		if news.done then
			task.spawn(Registry.Data.Save, player) -- o prêmio é uma vez na vida: grava já (espera a rede: numa thread à parte)
			if Registry.Ranking and news.prize > 0 then
				try("Ranking.Earned", Registry.Ranking.Earned, player, news.prize)
			end
		end
		if Registry.Plots then
			try("Plots", if news.done then Registry.Plots.SkinShelf else Registry.Plots.SetSignAttributes, player)
		end
		if Registry.Analytics then
			try("Analytics", Registry.Analytics.Log, player, C.Event, news.total, { item = news.item, zone = tostring(news.zone) })
			if news.done then
				try("Analytics", Registry.Analytics.Log, player, C.EventZone, news.prize, { zone = tostring(news.zone) })
			end
		end
	end,
})

-- nunca derruba a entrega
function Trophies.OnDelivered(player: Player, item: any, shine: any): News?
	local ok, news = pcall(system.OnDelivered, player, item, shine)
	if not ok then
		warn("[Trophies] OnDelivered falhou:", news)
	end
	return if ok then news else nil
end

Trophies.State = system.State

function Trophies.Init() end

return Trophies
