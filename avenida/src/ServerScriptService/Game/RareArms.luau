--[[
	RareArms (servidor): as ARMAS RARAS (Config.RareArms; as contas no Shared/ArmRules). O Carry pergunta a cada malote entregue: aqui se sorteia, se guarda no
	save na mesma hora e se conta para a tela (vai no aviso da entrega). Só a cara da arma muda: o dano é sempre o do Config.Weapons.
	  RareArms.OnDelivered(player, m)     - { Id, Won, Have, Need, Buy } (saiu ou não, e quantas entregas faltam para a certeza; Buy = a arma que ela ainda
	                                        precisa comprar para usar esse visual) ou nil
	  RareArms.Wear(player, arma, id)     - o pedido da tela (Remotes.Arms): veste um que já é dele; "" = a cara de sempre -> valeu?
	  RareArms.Worn(player, arma)         - a linha do Config do visual que ela usa agora (o Combat monta a ferramenta com ele), ou nil
	  RareArms.Make(deps)                 - tudo isto com o save e os envios de fora (o spec do Lune usa uns falsos)
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArmRules = require(ReplicatedStorage.Shared.ArmRules)
local Config = require(ReplicatedStorage.Shared.Config)
local Formulas = require(ReplicatedStorage.Shared.Formulas)
local Registry = require(script.Parent.Registry)

local RareArms = {}

local C = Config.RareArms

export type Deps = {
	Ready: (player: any) -> boolean, -- já terminou a lição? (no meio dela, nada sai nem conta)
	Save: (player: any, new: ArmRules.Save?) -> any?, -- a tabela Arms do save dele, ou nil (sem save que grave); com `new`, guarda essa no lugar
	Owns: (player: any, weapon: string) -> boolean, -- ela já tem essa arma?
	Random: () -> number, -- 0 a 1
	Allow: (player: any) -> boolean, -- a taxa de pedidos
	Dress: (player: any) -> (), -- as ferramentas da mochila de novo
	Push: (player: any) -> (), -- o State de novo
	Log: (player: any, event: string, value: number, fields: { [string]: string }?) -> (),
}

-- um erro num envio só avisa: nunca desfaz o que já é da pessoa
local function try(what: string, fn: (...any) -> ...any, ...: any)
	local ok, err = pcall(fn, ...)
	if not ok then
		warn("[RareArms] " .. what .. " falhou:", err)
	end
end

function RareArms.Make(deps: Deps)
	local system = {}

	function system.OnDelivered(player: any, m: any): ArmRules.News?
		local raw = if ArmRules.Counts(m) and deps.Ready(player) then deps.Save(player) else nil
		if not raw then
			return nil
		end
		local save = ArmRules.Clean(raw)
		local news = ArmRules.Roll(save, m.ShopId, deps.Random())
		if not news then
			return nil
		end
		deps.Save(player, save)
		if news.Won then
			local def = ArmRules.Def(news.Id)
			if def and not deps.Owns(player, def.Weapon) then
				news.Buy = def.Weapon
			end
			try("a arma na mão", deps.Dress, player)
			try("o registro", deps.Log, player, C.Event, news.Have, { arma = news.Id })
		end
		return news
	end

	function system.Wear(player: any, weapon: any, id: any): boolean
		local raw = if deps.Allow(player) then deps.Save(player) else nil
		if not raw then
			return false
		end
		local save = ArmRules.Clean(raw)
		if not ArmRules.Wear(save, weapon, id) then
			return false
		end
		deps.Save(player, save)
		try("a arma na mão", deps.Dress, player)
		try("o State", deps.Push, player)
		return true
	end

	function system.Worn(player: any, weapon: string): any?
		return ArmRules.Worn(deps.Save(player), weapon)
	end

	return system
end

---------------------------------------------------------------------
-- No Roblox
---------------------------------------------------------------------

local system = RareArms.Make({
	Ready = function(player)
		return Registry.Tutorial ~= nil and Registry.Tutorial.Step(player) > Config.Tutorial.Steps
	end,
	Save = function(player, new)
		local profile = Registry.Data.Get(player)
		if not profile or profile.CanSave ~= true or profile.Final == true then
			return nil
		end
		if new then
			profile.Data.Arms = new
		end
		return profile.Data.Arms or {}
	end,
	Owns = function(player, weapon)
		local profile = Registry.Data.Get(player)
		return profile ~= nil and type(profile.Data.Weapons) == "table" and type(profile.Data.Weapons[weapon]) == "number"
	end,
	Random = function()
		return math.random()
	end,
	Allow = function(player)
		return Registry.RateLimit.Allow(player, "Arms", C.Rate)
	end,
	Dress = function(player)
		Registry.Combat.GiveWeapons(player)
	end,
	Push = function(player)
		Registry.Economy.Push(player)
	end,
	Log = function(player, event, value, fields)
		Registry.Analytics.Log(player, event, value, fields)
	end,
})

RareArms.OnDelivered = system.OnDelivered
RareArms.Wear = system.Wear
RareArms.Worn = system.Worn

function RareArms.Init()
	Registry.Remotes.Arms.OnServerInvoke = function(player, weapon, id)
		if type(id) == "number" then -- a loja quer mostrar o degrau `id` desta arma: o modelo dele vai para as telas
			local known = type(weapon) == "string" and Config.Weapons[weapon] ~= nil and id % 1 == 0 and id >= 1 and id <= Formulas.Stars()
			if known and not Registry.RateLimit.Allow(player, "Arms", C.Rate) then
				return nil -- depressa demais: a tela pede de novo depois
			end
			if not known or not Registry.Models then
				return false
			end
			return Registry.Models.Show("Arma" .. weapon .. id) -- (nil também quando ele ainda não chegou)
		end
		return system.Wear(player, weapon, id)
	end
end

return RareArms
