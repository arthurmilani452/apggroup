--[[
	Haul (servidor): a ENTREGA PREMIADA (os números no Shared/HaulBook, as contas no Shared/HaulRules): a mão quente, a entrega marcada e o primeiro roubo do dia em
	dobro. Quem chama é o Carry; aqui se decide e se guarda no save. O que a pessoa vê quando pega o saco é o que vale quando ele chega em casa.
	  Haul.OnLoaded(player)            - o save chegou: as marcas que já ficaram para trás não pagam mais
	  Haul.Begin(player, m)            - o malote foi para as costas: { Step = o degrau do fogo, Double = é o dobro do dia? }, ou nil (este não entra na conta)
	  Haul.Lost(player, m, motivo)     - ele caiu ou a polícia levou: a mão esfria. O que não é de loja só esfria com a prisão
	  Haul.Pay(player, m, run, normal) - chegou em casa: normal = o que ele já pagaria, com os bônus dela. { Extra, Hot?, Twice? } ou nil; Hot = { Step, Percent, Extra,
	                                     Rest = o fogo vai descansar }, Twice = o dinheiro do dobro. Quem soma na carteira é o Carry
	  Haul.Delivered(player)           - a entrega já conta no save: { At, Left, Items = os prêmios da próxima, Won? = o que saiu agora, Number? = o número desta }
	  Haul.State(player)               - { Mark, Double }: a última marca, e se o próximo roubo de loja paga em dobro
	  Haul.Make(deps)                  - as mesmas regras com o perfil, o relógio e os envios de fora (o spec do Lune usa falsos)
	A sequência mora só aqui, na memória: sair do servidor zera. O descanso do fogo mora no save: sair e voltar não o acende de novo.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArmRules = require(ReplicatedStorage.Shared.ArmRules)
local Book = require(ReplicatedStorage.Shared.HaulBook)
local Config = require(ReplicatedStorage.Shared.Config)
local MissionRules = require(ReplicatedStorage.Shared.MissionRules)
local Rules = require(ReplicatedStorage.Shared.HaulRules)
local Registry = require(script.Parent.Registry)

local Haul = {}

export type Run = { Step: number, Double: boolean }
export type Paid = { Extra: number, Hot: { Step: number, Percent: number, Extra: number, Rest: boolean }?, Twice: number? }
export type News = { At: number, Left: number, Items: { Rules.Prize }, Won: Rules.Prize?, Number: number?, Buy: string? }
export type Deps = {
	Profile: (player: any) -> any?, -- o perfil carregado (Data.Get)
	Ready: (player: any) -> boolean, -- já terminou a lição? (no meio dela o fogo não acende)
	Now: () -> number, -- segundos Unix
	Clock: () -> number, -- segundos do servidor
	Played: (player: any) -> number, -- o tempo de jogo da vida (s)
	Dress: (player: any) -> (), -- as ferramentas da mochila de novo (uma arma rara)
	Log: (player: any, event: string, value: number) -> (),
	Warn: ((...any) -> ())?, -- quem escuta um erro; nil: o Output
}

function Haul.Make(deps: Deps)
	local system = {}
	local tell = deps.Warn or warn
	-- um erro num envio só avisa: nunca desfaz o prêmio
	local function try(what: string, fn: (...any) -> ...any, ...: any)
		local ok, err = pcall(fn, ...)
		if not ok then
			tell("[Haul] " .. what .. " falhou:", err)
		end
	end
	local runs: { [any]: { Count: number, Last: number } } = {} -- as entregas seguidas de cada um, nesta visita

	-- sem carregar, só-leitura ou já saindo: o que se desse agora se perderia
	local function dataOf(player: any): any
		local profile: any = deps.Profile(player)
		return if profile and profile.CanSave == true and profile.Final ~= true then profile.Data else nil
	end

	local function today(): number
		return MissionRules.Day(Config.Missions, deps.Now())
	end

	local function streak(player: any): number
		local run = runs[player]
		return if run then Rules.Streak(run.Count, run.Last, deps.Clock()) else 0
	end

	local function double(data: any, save: Rules.Save): boolean
		local days = if type(data.Tomorrow) == "table" then data.Tomorrow else {}
		return Rules.Double(save, today(), days.Days, days.Last)
	end

	function system.OnLoaded(player: any)
		local data = dataOf(player)
		if data then
			data.Haul = Rules.Seal(Rules.Clean(data.Haul), data.Stats.Delivered)
		end
	end

	function system.Begin(player: any, m: any): Run?
		local data = dataOf(player)
		if not data or not Rules.Counts(m) then
			return nil
		end
		local save = Rules.Lit(Rules.Clean(data.Haul), today(), deps.Played(player))
		data.Haul = save
		return { Step = if deps.Ready(player) then Rules.Step(save, streak(player)) else 0, Double = double(data, save) }
	end

	function system.Lost(player: any, m: any, reason: string)
		if reason == "police" or Rules.Counts(m) then
			runs[player] = nil
		end
	end

	function system.Pay(player: any, m: any, run: Run?, normal: number): Paid?
		local data = dataOf(player)
		if not data or not run or not Rules.Counts(m) then
			return nil
		end
		runs[player] = { Count = streak(player) + 1, Last = deps.Clock() }
		local save = Rules.Clean(data.Haul)
		local twice = run.Double and double(data, save) -- (dois sacos nunca dobram no mesmo dia)
		local hot, more = Rules.Extra(normal, run.Step, twice)
		if hot > 0 then
			save.Used += 1
		end
		if twice then
			save.Twice = today()
		end
		data.Haul = save
		if hot > 0 then
			try("o registro", deps.Log, player, Book.Event.Hot, run.Step)
		end
		if twice then
			try("o registro", deps.Log, player, Book.Event.Twice, 1)
		end
		if hot + more <= 0 then
			return nil
		end
		return {
			Extra = hot + more,
			Hot = if hot > 0 then { Step = run.Step, Percent = Rules.Percent(run.Step), Extra = hot, Rest = save.Used >= Book.Hot.Fuel } else nil,
			Twice = if twice then more else nil,
		}
	end

	function system.Delivered(player: any): News?
		local data = dataOf(player)
		if not data or not Book.Marks.On then
			return nil
		end
		local save, count = Rules.Clean(data.Haul), data.Stats.Delivered
		local at, row = Rules.Due(save.Mark, count)
		local won: Rules.Prize? = nil
		if at and row then
			-- a marca e o prêmio juntos: um save no meio nunca grava um sem o outro
			local prize = Rules.Prize(row, data.Arms, data.Weapons)
			Rules.Give(data, prize)
			save.Mark, won = at, prize
			data.Haul = save
			if prize.kind == "Arm" then
				try("a arma na mão", deps.Dress, player)
			end
			try("o registro", deps.Log, player, Book.Event.Mark, at)
		end
		local nextAt, nextRow = Rules.Next(save.Mark)
		local def = if won and won.kind == "Arm" then ArmRules.Def(won.id) else nil
		return {
			At = nextAt, Left = nextAt - count, Items = { Rules.Prize(nextRow, data.Arms, data.Weapons) }, Won = won, Number = if won then at else nil,
			Buy = if def and type(data.Weapons[def.Weapon]) ~= "number" then def.Weapon else nil, -- a arma que ela ainda precisa comprar para usar esse visual
		}
	end

	function system.State(player: any): any
		local data = dataOf(player)
		if not data then
			return nil
		end
		local save = Rules.Clean(data.Haul)
		return { Mark = save.Mark, Double = double(data, save) }
	end

	function system.OnPlayerRemoving(player: any)
		runs[player] = nil
	end

	return system
end

---------------------------------------------------------------------
-- No Roblox
---------------------------------------------------------------------

local system = Haul.Make({
	Profile = function(player)
		return Registry.Data.Get(player)
	end,
	Ready = function(player)
		return Registry.Tutorial == nil or Registry.Tutorial.Step(player) > Config.Tutorial.Steps
	end,
	Now = os.time,
	Clock = os.clock,
	Played = function(player)
		return Registry.Data.PlayTimeNow(player)
	end,
	Dress = function(player)
		Registry.Combat.GiveWeapons(player)
	end,
	Log = function(player, event, value)
		if Registry.Analytics then
			Registry.Analytics.Log(player, event, value, {})
		end
	end,
})

-- um erro daqui nunca para a entrega, a entrada nem o State
local function safe(name: string): (...any) -> any
	return function(...)
		local ok, got = pcall((system :: any)[name], ...)
		if not ok then
			warn("[Haul] " .. name .. " falhou:", got)
			return nil
		end
		return got
	end
end

Haul.OnLoaded = safe("OnLoaded")
Haul.Begin = safe("Begin")
Haul.Lost = safe("Lost")
Haul.Pay = safe("Pay")
Haul.Delivered = safe("Delivered")
Haul.State = safe("State")
Haul.OnPlayerRemoving = safe("OnPlayerRemoving")

function Haul.Init() end -- quem o chama é o Main (na entrada) e o Carry (no roubo e na entrega)

return Haul
