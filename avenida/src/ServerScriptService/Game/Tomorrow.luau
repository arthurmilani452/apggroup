--[[
	Tomorrow (servidor): por que voltar amanhã (Config.Tomorrow; as contas no Shared/TomorrowRules). Aqui se decide a mala do amanhã (na terceira
	entrega da vida, uma vez por pessoa, com a hora e o achado já escritos no save) e se contam os dias de quem volta. O resto do bilhete é o que o
	jogo já promete: o presente do Noel ou o carimbo do dia seguinte, a noite do cofre e a virada de Brasília.
	  Tomorrow.OnLoaded(player)      - o save chegou (o Main chama antes da Economy, que mexe no LastSeen): conta o dia e lembra se ele voltou
	  Tomorrow.OnDelivered(player)   - a entrega já conta no save (o Carry chama depois das Malas, que guardam a do próprio malote primeiro):
	                                   { Kind, Slot, Ready, Find? } se esta é a da mala do amanhã; nil nas outras
	  Tomorrow.State(player)         - { Days, Back, Gift, Night, Turn, Raid? } para o State: os dias dele, se é a primeira entrada de um dia novo, o
	                                   presente de amanhã, quanto junta uma noite inteira e a hora da virada. Raid = quem invadiu a casa dele
	                                   enquanto ele estava fora: { { Id, Name } }, o mais novo primeiro (Game/Neighbors)
	  Tomorrow.Make(deps)            - as mesmas regras com o relógio, o perfil e os envios de fora (o spec do Lune usa falsos)
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Formulas = require(ReplicatedStorage.Shared.Formulas)
local MalaRules = require(ReplicatedStorage.Shared.MalaRules)
local MissionRules = require(ReplicatedStorage.Shared.MissionRules)
local NightRules = require(ReplicatedStorage.Shared.NightRules)
local Rules = require(ReplicatedStorage.Shared.TomorrowRules)
local Registry = require(script.Parent.Registry)

local Tomorrow = {}

local C = Config.Tomorrow

Tomorrow.Warn = warn -- o spec troca

export type Deps = {
	Profile: (player: any) -> any?, -- o perfil carregado (Data.Get)
	Now: () -> number, -- segundos Unix
	Home: () -> boolean, -- a casa por dentro está ligada? Sem ela não há bancada onde abrir
	Pay: (player: any, amount: number) -> number, -- com o bônus de dinheiro que ele tem agora (Game/Bonus, "Farm")
	Kept: (player: any, got: MalaRules.Got) -> (), -- a mala já está no save: mostrar na bancada
}

-- sem carregar, só-leitura ou já saindo: o que se desse agora se perderia
local function open(profile: any): boolean
	return type(profile) == "table" and type(profile.Data) == "table" and profile.CanSave == true and profile.Final ~= true
end

function Tomorrow.Make(deps: Deps)
	local system = {}
	local back: { [any]: boolean } = {} -- quem entrou pela primeira vez num dia novo (só nesta entrada)

	local function dataOf(player: any): any
		local profile: any = deps.Profile(player)
		return if open(profile) then profile.Data else nil
	end

	function system.OnLoaded(player: any)
		local data = dataOf(player)
		if data then
			local state, again = Rules.Visit(data.Tomorrow, data.LastSeen, deps.Now())
			data.Tomorrow = state
			back[player] = again
		end
	end

	function system.OnDelivered(player: any): MalaRules.Got?
		local data = dataOf(player)
		if not data then
			return nil
		end
		local now = deps.Now()
		data.Tomorrow = Rules.Visit(data.Tomorrow, 0, now) -- atravessou a meia-noite jogando: o dia novo também conta
		if not Rules.Due(data, deps.Home()) then
			return nil
		end
		local state = MalaRules.Clean(data.Malas)
		local got = MalaRules.Give(state, C.Kind, Rules.Ready(now), Rules.Find(state.Found, MalaRules.Promised(state)))
		-- os dois juntos: um save no meio nunca grava a mala sem a marca de que ele já a ganhou
		data.Malas = state
		data.Tomorrow.Mala = true
		local ok, err = pcall(deps.Kept, player, got)
		if not ok then
			Tomorrow.Warn("[Tomorrow] o depois da mala falhou:", err)
		end
		return got
	end

	function system.State(player: any): any?
		local data = dataOf(player)
		if not data then
			return nil
		end
		local now, income = deps.Now(), Formulas.FarmIncome(data.Farm)
		local days = if type(data.Tomorrow) == "table" then tonumber(data.Tomorrow.Days) or 0 else 0
		return {
			Days = days,
			Back = back[player] == true,
			Gift = Rules.Gift(Config, data, now, Formulas.FarmIncome(data.Farm or 1)), -- o Noel e o carimbo pagam sem o bônus: o número é o que vai cair
			Night = deps.Pay(player, NightRules.Full(Config.NightVault, income)),
			Turn = MissionRules.NextAt(Config.Missions, now),
		}
	end

	function system.OnPlayerRemoving(player: any)
		back[player] = nil
	end

	return system
end

---------------------------------------------------------------------
-- O servidor de verdade
---------------------------------------------------------------------

local function log(player: Player, event: string, value: number, fields: { [string]: string })
	if Registry.Analytics then
		Registry.Analytics.Log(player, event, value, fields)
	end
end

local system = Tomorrow.Make({
	Profile = function(player)
		return Registry.Data.Get(player)
	end,
	Now = os.time,
	Home = function()
		return Config.Home.On == true and Registry.Malas ~= nil
	end,
	Pay = function(player, amount)
		return if Registry.Bonus then Registry.Bonus.Pay(player, "Farm", amount) else amount
	end,
	Kept = function(player, got)
		Registry.Plots.SetSignAttributes(player) -- a bancada de quem está vendo a casa
		task.spawn(Registry.Data.Save, player) -- espera a rede: numa thread à parte
		log(player, C.Event, 1, { achado = tostring(got.Find or "nenhum"), lugar = tostring(got.Slot) })
	end,
})

function Tomorrow.OnLoaded(player: Player)
	system.OnLoaded(player)
	local state = system.State(player)
	if state and state.Back then
		log(player, C.EventBack, state.Days, {})
	end
end

Tomorrow.OnDelivered = system.OnDelivered
Tomorrow.State = function(player: Player): any?
	local state = system.State(player)
	if state and Registry.Neighbors then
		state.Raid = Registry.Neighbors.Back(player) -- a linha do cartão da volta (NeighborNote, na tela)
	end
	return state
end
Tomorrow.OnPlayerRemoving = system.OnPlayerRemoving

function Tomorrow.Init() end -- quem o chama é o Main (na entrada) e o Carry (na entrega)

return Tomorrow
