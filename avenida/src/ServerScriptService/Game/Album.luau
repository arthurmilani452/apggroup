--[[
	Album (servidor): o álbum de figurinhas (Config.Album; as contas no Shared/AlbumRules). Quem cola a figurinha é a estante (Game/Trophies, o save
	dos troféus); aqui fica o que o álbum paga: o a mais em cada item de vitrine e o prêmio de cada página, uma vez na vida.
	  Album.Extra(player, valor)        - os dólares a mais na entrega de um item de vitrine que vale `valor`. O Carry pergunta ANTES de a estante
	                                      guardar o item: a entrega que fecha a página ainda paga o de antes. Por fora do bônus (Game/Bonus)
	  Album.OnDelivered(player, troféu) - o Carry chama com o recado da estante (ou nil). Devolve o da tela (AlbumFX) { shop, item, finish, better,
	                                      have, all, gold, total, of, percent, up, closed, golden, prize? } ou nil (figurinha repetida)
	  Album.Take(player, loja)          - o pedido da tela (Remotes.Album): (true, { prize }) ou (false, motivo?). Marca e dá no mesmo instante
	  Album.State(player)               - { Took, Wait, Percent } para o State: as lojas que já deram o prêmio, quantos esperam (o selo do MENU) e
	                                      quantos por cento o álbum paga a mais
	  Album.Make(deps)                  - as mesmas regras com o perfil e os envios de fora (o spec do Lune usa um falso)
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Rules = require(ReplicatedStorage.Shared.AlbumRules)
local TrophyRules = require(ReplicatedStorage.Shared.TrophyRules)
local Registry = require(script.Parent.Registry)

local Album = { Warn = warn :: (...any) -> () } -- o teste troca o aviso para conferir que ele saiu

local C = Config.Album

export type News = {
	shop: string, item: string, finish: number, better: boolean, have: number, all: number, gold: number, total: number, of: number,
	percent: number, up: number, closed: boolean, golden: boolean, prize: string?,
}
export type Deps = {
	Profile: (player: any) -> any?, -- o perfil carregado (Data.Get)
	Allow: (player: any) -> boolean, -- a taxa de pedidos
	Closed: (player: any, news: News) -> (), -- uma página fechou ou ficou toda dourada
	Done: (player: any, page: Rules.Page, prize: string) -> (), -- o prêmio já está no save: gravar, State
}

function Album.Make(deps: Deps)
	local system = {}

	-- sem carregar, só-leitura ou já saindo: a estante não guarda e o prêmio de "uma vez na vida" sumiria
	local function dataOf(player: any): any
		local profile: any = deps.Profile(player)
		return if type(profile) == "table" and type(profile.Data) == "table" and profile.CanSave == true and profile.Final ~= true then profile.Data else nil
	end

	local function itemsOf(data: any): any
		return if type(data.Trophies) == "table" then data.Trophies.Items else nil
	end

	local function try(what: string, fn: (...any) -> ...any, ...: any)
		local ok, err = pcall(fn, ...)
		if not ok then
			Album.Warn("[Album] " .. what .. " falhou:", err)
		end
	end

	function system.Extra(player: any, value: any): number
		local data = dataOf(player)
		return if data then Rules.Extra(value, itemsOf(data)) else 0
	end

	function system.OnDelivered(player: any, trophy: any): News?
		local data = dataOf(player)
		local page = if type(trophy) == "table" then Rules.Of(trophy.item) else nil
		if not (data and page) then
			return nil
		end
		local items = itemsOf(data)
		-- o álbum de antes desta figurinha: o que mudou é o que a tela festeja
		local before = table.clone(items)
		before[trophy.item] = if trophy.was > 0 then trophy.was else nil
		local old, now, cover = Rules.Look(page, before), Rules.Look(page, items), Rules.Cover(items)
		local news: News = {
			shop = page.ShopId, item = trophy.item, finish = trophy.finish, better = trophy.better, have = now.Have, all = now.All, gold = now.Gold,
			total = cover.Have, of = cover.All, percent = cover.Percent, up = cover.Percent - Rules.Bonus(before),
			closed = now.Full and not old.Full, golden = now.Golden and not old.Golden, prize = nil,
		}
		if now.Full and not Rules.Took(data.Album)[page.ShopId] then
			news.prize = Rules.Prize(page)
		end
		if news.closed or news.golden then
			try("o depois da página", deps.Closed, player, news)
		end
		return news
	end

	function system.Take(player: any, shopId: any): (boolean, any)
		if not deps.Allow(player) then
			return false, nil
		end
		local data, page = dataOf(player), Rules.Page(shopId)
		if not (data and page) then
			return false, nil
		elseif Rules.Took(data.Album)[page.ShopId] then
			return false, "ALBUM_TOOK"
		elseif not Rules.Look(page, itemsOf(data)).Full then
			return false, "ALBUM_NOT_FULL"
		end
		local prize = Rules.Prize(page)
		-- marcar e dar no mesmo instante: um save no meio nunca grava um lado sem o outro
		if type(data.Album) ~= "table" or type(data.Album.Took) ~= "table" then
			data.Album = { Took = {} }
		end
		if type(data.Decoders) ~= "table" then
			data.Decoders = {}
		end
		data.Album.Took[page.ShopId] = true
		data.Decoders[prize] = (tonumber(data.Decoders[prize]) or 0) + 1
		try("o depois do prêmio", deps.Done, player, page, prize)
		return true, { prize = prize }
	end

	function system.State(player: any): any
		local profile: any = deps.Profile(player)
		if type(profile) ~= "table" or type(profile.Data) ~= "table" then
			return nil
		end
		local took, items = Rules.Took(profile.Data.Album), itemsOf(profile.Data)
		return { Took = took, Wait = #Rules.Waiting(items, took), Percent = Rules.Bonus(items) }
	end

	return system
end

---------------------------------------------------------------------
-- O servidor de verdade
---------------------------------------------------------------------

local system = Album.Make({
	Profile = function(player)
		return Registry.Data.Get(player)
	end,
	Allow = function(player)
		return Registry.RateLimit.Allow(player, "Album", C.Rate)
	end,
	Closed = function(player, news)
		if Registry.Analytics then
			local full = Rules.Cover(TrophyRules.Decode(Registry.Trophies.State(player))).Full
			Registry.Analytics.Log(player, C.Event, full, { loja = news.shop, dourada = if news.golden then "sim" else "nao" })
		end
	end,
	Done = function(player, page, prize)
		task.spawn(Registry.Data.Save, player) -- uma vez na vida: grava já (espera a rede: numa thread à parte)
		if Registry.Economy then
			Registry.Economy.Push(player)
		end
		if Registry.Analytics then
			Registry.Analytics.Log(player, C.EventPrize, page.Index, { loja = page.ShopId, premio = prize })
		end
	end,
})

-- as duas que o Carry chama nunca derrubam a entrega
function Album.Extra(player: Player, value: any): number
	local ok, extra = pcall(system.Extra, player, value)
	if not ok then
		warn("[Album] Extra falhou:", extra)
	end
	return if ok then extra else 0
end

function Album.OnDelivered(player: Player, trophy: any): News?
	local ok, news = pcall(system.OnDelivered, player, trophy)
	if not ok then
		warn("[Album] OnDelivered falhou:", news)
	end
	return if ok then news else nil
end

Album.Take = system.Take
Album.State = system.State

function Album.Init()
	Registry.Remotes.Album.OnServerInvoke = function(player: Player, shopId: any)
		return Album.Take(player, shopId)
	end
end

return Album
