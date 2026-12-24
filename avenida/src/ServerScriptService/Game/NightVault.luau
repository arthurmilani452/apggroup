--[[
	NightVault (servidor): o cofre da noite (Config.NightVault; as contas no Shared/NightRules).
	Com a pessoa fora, o cofre da base enche até o limite da casa e para; o tempo que sobra junta aqui, devagar, por até 8 horas.
	  NightVault.OnLoaded(player, renda, limite, vistoEm, agora) - o Economy.OnLoaded chama UMA vez por entrada, antes de encher o cofre da
	                          base (as contas usam o cofre como ele ficou) e antes de mexer no LastSeen
	  NightVault.State(player) - { Money, Away } para o State, ou nil (nada esperando, ou perfil que não salva): a tela abre o cartão
	  NightVault.Claim(player) - (ok, quanto?) o que o RemoteFunction NightVault chama. Zera e paga no mesmo instante: de dois pedidos juntos,
	                          só o primeiro acha dinheiro
	  NightVault.Make(deps)    - as mesmas regras com o relógio, o perfil e os envios de fora (o spec do Lune usa um falso)
	O dinheiro espera em Data.Night, fora do Data.Vault: quem invade a casa não o alcança. Quem não pegar acha na próxima entrada.
	Espera SEM o bônus de dinheiro, que entra no State e na hora de pegar: o Roblox só confirma o passe de dinheiro 2x depois da entrada.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Formulas = require(ReplicatedStorage.Shared.Formulas)
local Rules = require(ReplicatedStorage.Shared.NightRules)
local Registry = require(script.Parent.Registry)

local NightVault = {}

local C = Config.NightVault

export type Deps = {
	Profile: (player: any) -> any?, -- o perfil carregado (Data.Get)
	Allow: (player: any) -> boolean, -- a taxa de pedidos
	Pay: (player: any, amount: number) -> number, -- com o bônus de dinheiro que ele tem agora (Game/Bonus, "Farm")
	Done: (player: any, amount: number, away: number) -> (), -- já está no save: gravar, placar e State
}

-- sem carregar, só-leitura ou já saindo: o que se pagasse agora se perderia
local function open(profile: any): boolean
	return type(profile) == "table" and type(profile.Data) == "table" and profile.CanSave == true and profile.Final ~= true
end

function NightVault.Make(deps: Deps)
	local system = {}

	function system.OnLoaded(player: any, income: number, cap: number, lastSeen: number, now: number)
		local profile = deps.Profile(player)
		if not profile then
			return
		end
		local data = profile.Data
		data.Night = Rules.Add(C, data.Night, Rules.Seconds(C, data.Vault, cap, income, lastSeen, now), Formulas.FarmIncome(data.Farm))
	end

	function system.State(player: any): Rules.Night?
		local profile = deps.Profile(player)
		if not open(profile) then
			return nil
		end
		local night = (profile :: any).Data.Night
		local amount = Rules.Take(night)
		return if amount > 0 then { Money = deps.Pay(player, amount), Away = Rules.Add(C, night, 0, 0).Away } else nil
	end

	function system.Claim(player: any): (boolean, number?)
		if not deps.Allow(player) then
			return false, nil
		end
		local profile = deps.Profile(player)
		if not open(profile) then
			return false, nil
		end
		local data = (profile :: any).Data
		local amount = Rules.Take(data.Night)
		if amount <= 0 then
			return false, nil
		end
		amount = deps.Pay(player, amount)
		-- daqui até a carteira nada espera: um save no meio nunca grava um lado sem o outro
		local away = Rules.Add(C, data.Night, 0, 0).Away
		data.Night = { Money = 0, Away = 0 }
		data.Wallet += amount
		local ok, err = pcall(deps.Done, player, amount, away)
		if not ok then
			warn("[NightVault] o depois do cofre da noite falhou:", err)
		end
		return true, amount
	end

	return system
end

---------------------------------------------------------------------
-- O servidor de verdade
---------------------------------------------------------------------

local function try(what: string, fn: (...any) -> ...any, ...: any)
	local ok, err = pcall(fn, ...)
	if not ok then
		warn("[NightVault] " .. what .. " falhou:", err)
	end
end

local system = NightVault.Make({
	Profile = function(player)
		return Registry.Data.Get(player)
	end,
	Allow = function(player)
		return Registry.RateLimit.Allow(player, "NightVault", C.Rate)
	end,
	Pay = function(player, amount)
		return if Registry.Bonus then Registry.Bonus.Pay(player, "Farm", amount) else amount
	end,
	Done = function(player, amount, away)
		task.spawn(Registry.Data.Save, player) -- espera a rede: numa thread à parte
		if Registry.Ranking then -- como a renda da base: dinheiro ganho conta na semana
			try("Ranking.Earned", Registry.Ranking.Earned, player, amount)
		end
		if Registry.Economy then
			try("Economy.Push", Registry.Economy.Push, player)
		end
		if Registry.Analytics then
			Registry.Analytics.Log(player, C.Event, amount, { horas = tostring(math.floor(away / 3600)) })
		end
	end,
})

NightVault.OnLoaded = system.OnLoaded
NightVault.State = system.State
NightVault.Claim = system.Claim

function NightVault.Init()
	Registry.Remotes.NightVault.OnServerInvoke = function(player: Player)
		return NightVault.Claim(player)
	end
end

return NightVault
