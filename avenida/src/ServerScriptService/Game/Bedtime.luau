--[[
	Bedtime (servidor): o BOA NOITE, LADRÃO (Shared/BedtimeBook; as contas no Shared/BedtimeRules). Aqui se guarda como o dia da pessoa começou e se diz a verdade do cartão:
	o que ela fez hoje e o que fica pronto com ela fora. Não paga nada e não protege ninguém: a cena é só na tela dela.
	  Bedtime.OnLoaded(player)     - o save chegou (o Main chama antes da Economy, que põe no cofre o que a máquina fez com ela fora): é outro dia? A conta recomeça
	  Bedtime.Open(player)         - o cartão: { Runs, Money, From, To, Size, Lines, Hours }, ou nil (sem save que valha, lição pela metade)
	  Bedtime.Ask(player) -> bool  - o convite do canto pode aparecer agora? true = pode, e é o de hoje
	  Bedtime.Make(deps)           - as mesmas regras com o relógio, o perfil e o resto de fora (o spec do Lune usa falsos)
	A tela chama pelo RemoteFunction Bedtime: ("Open") ou ("Ask").
	Analytics: boa_noite, campo passo = viu (uma vez por dia; valor: os roubos de hoje) ou voltou (quem deu boa noite entrou noutro dia; valor: quantos dias depois).
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Book = require(ReplicatedStorage.Shared.BedtimeBook)
local Config = require(ReplicatedStorage.Shared.Config)
local Formulas = require(ReplicatedStorage.Shared.Formulas)
local MalaRules = require(ReplicatedStorage.Shared.MalaRules)
local MissionRules = require(ReplicatedStorage.Shared.MissionRules)
local Rules = require(ReplicatedStorage.Shared.BedtimeRules)
local TomorrowRules = require(ReplicatedStorage.Shared.TomorrowRules)
local Registry = require(script.Parent.Registry)

local Bedtime = {}

export type Deps = {
	Profile: (player: any) -> any?, -- o perfil carregado (Data.Get)
	Now: () -> number, -- segundos Unix
	Allow: (player: any) -> boolean, -- a taxa de pedidos
	Pay: (player: any, amount: number) -> number, -- com o bônus de dinheiro que ele tem agora (Game/Bonus, "Farm")
	Base: (player: any, data: any) -> (number, number), -- o limite do cofre e quanto a base rende por segundo
	Played: (player: any) -> number, -- segundos jogados hoje
	Code: () -> boolean, -- a senha do dia está ligada?
	Home: () -> boolean, -- a casa por dentro (e a bancada das malas) está ligada?
	Log: (player: any, event: string, value: number, fields: { [string]: string }) -> (),
}

-- sem carregar, só-leitura ou já saindo: o que se anotasse agora se perderia
local function open(profile: any): boolean
	return type(profile) == "table" and type(profile.Data) == "table" and profile.CanSave == true and profile.Final ~= true
end

function Bedtime.Make(deps: Deps)
	local system = {}

	local function dataOf(player: any): any
		local profile: any = deps.Profile(player)
		return if open(profile) then profile.Data else nil
	end

	-- o Today de agora; virou o dia (também com a pessoa jogando), a conta recomeça
	function system.Turn(player: any): (any, any)
		local data = dataOf(player)
		if not data then
			return nil, nil
		end
		local old = data.Today
		local today, turned = Rules.Turn(old, data, deps.Now())
		data.Today = today
		return today, if turned then old else nil
	end

	function system.OnLoaded(player: any)
		local today, old = system.Turn(player)
		if today and type(old) == "table" and old.Slept == true and type(old.Day) == "number" then
			deps.Log(player, Book.Event, today.Day - old.Day, { passo = "voltou" })
		end
	end

	function system.Open(player: any): any?
		local today = system.Turn(player)
		local data = dataOf(player)
		if not Book.On or not today or (tonumber(data.Tutorial) or 0) <= Config.Tutorial.Steps or not deps.Allow(player) then
			return nil
		end
		local now = deps.Now()
		local cap, income = deps.Base(player, data)
		local machine = Formulas.FarmIncome(data.Farm)
		local sum = Rules.Sum(today, data)
		if today.Slept ~= true then
			today.Slept = true
			deps.Log(player, Book.Event, sum.Runs, { passo = "viu" })
		end
		local turn = MissionRules.NextAt(Config.Missions, now)
		return {
			Runs = sum.Runs, Money = sum.Money, From = sum.From, To = sum.To, Size = Rules.Size(sum.Money, income), Hours = Book.Hours,
			Lines = Rules.Lines({
				Mala = if deps.Home() then Rules.Mala(MalaRules.Clean(data.Malas).List, now) else nil,
				Night = deps.Pay(player, Rules.Night(Config.NightVault, data, cap, income, machine, now)),
				Double = Book.Double, Code = deps.Code(), Gift = TomorrowRules.Gift(Config, data, now, machine), Turn = turn,
			}),
		}
	end

	function system.Ask(player: any): boolean
		local today = system.Turn(player)
		if not today or not deps.Allow(player) or not Rules.May(today, deps.Played(player), dataOf(player).Tutorial) then
			return false
		end
		today.Asked = true
		deps.Log(player, Book.EventAsk, 1, {})
		return true
	end

	return system
end

---------------------------------------------------------------------
-- O servidor de verdade
---------------------------------------------------------------------

local system = Bedtime.Make({
	Profile = function(player)
		return Registry.Data.Get(player)
	end,
	Now = os.time,
	Allow = function(player)
		return Registry.RateLimit.Allow(player, "Bedtime", Book.Rate)
	end,
	Pay = function(player, amount)
		return if Registry.Bonus then Registry.Bonus.Pay(player, "Farm", amount) else amount
	end,
	Base = function(player, _data)
		return tonumber(Registry.Economy.Snapshot(player).VaultCap) or 0, Registry.Economy.Flow(player)
	end,
	Played = function(player)
		local gifts = if Registry.Gifts then Registry.Gifts.State(player) else nil
		return if gifts then os.time() - gifts.Since else 0
	end,
	Code = function()
		return Registry.DailyCode ~= nil
	end,
	Home = function()
		return Config.Home.On == true and Registry.Malas ~= nil
	end,
	Log = function(player, event, value, fields)
		if Registry.Analytics then
			Registry.Analytics.Log(player, event, value, fields)
		end
	end,
})

Bedtime.OnLoaded = system.OnLoaded
Bedtime.Open = system.Open
Bedtime.Ask = system.Ask

function Bedtime.Init()
	Registry.Remotes.Bedtime.OnServerInvoke = function(player: Player, what: any)
		if what == "Open" then
			return system.Open(player)
		end
		return what == "Ask" and system.Ask(player)
	end
	local Players = game:GetService("Players")
	task.spawn(function() -- quem atravessa a meia-noite jogando
		while true do
			task.wait(Book.Turn)
			for _, player in Players:GetPlayers() do
				local ok, err = pcall(system.Turn, player)
				if not ok then
					warn("[Bedtime] a virada do dia falhou:", err)
				end
			end
		end
	end)
end

return Bedtime
