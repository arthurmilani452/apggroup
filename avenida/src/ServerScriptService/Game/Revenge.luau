--[[
	Revenge (servidor): a VINGANÇA (Config.Revenge; as contas no Shared/RevengeRules). Quem marca, quanto paga e quando é decidido aqui: a tela não
	pede nada, só mostra.
	- Levaram dinheiro do cofre da pessoa (Invasion.tryVaultSteal): o ladrão fica marcado no save da VÍTIMA por 24 horas, mesmo se sair do servidor.
	  Da mesma quadrilha não marca. Se ele já pagou uma vingança dela hoje, a marca fica guardada mas não se promete nada na tela.
	- Ela invade um marcado: o Invasion pergunta o extra e o põe no registro do malote (m.Revenge), à parte do valor. Caiu, vai junto; com a polícia,
	  com o tempo no chão ou nas costas de outra pessoa, não vale nada, e a marca continua.
	- O malote chegou em casa (Carry): o extra cai na carteira uma vez só, a marca sai, a conta de vinganças anda e o carimbo dela fica no portão do
	  ladrão (o atributo Juros do terreno: "carimbo|até quando", que toda tela desenha).
	  Revenge.Extra(player, dono, valor)   - { For, Id, Name, Extra, Stamp } para o registro do malote, ou nil: não há o que vingar agora
	  Revenge.Stolen(player, dono, valor)  - o malote saiu: marca o ladrão no save do dono, mostra o cartaz a ele e avisa quem roubou
	  Revenge.OnDelivered(player, m)       - { Extra, Count, Stamp, New, Name } ou nil: vai no aviso da entrega. Depois, m.Revenge.Done = true
	  Revenge.State(player)                - { Count, List = { { Id, Name, Took, Until, From, Away? } } } para o State. From = desde quando ele paga
	  Revenge.Make(deps)                   - as mesmas regras com o relógio, os perfis e os envios de fora (o spec do Lune usa falsos)
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Formulas = require(ReplicatedStorage.Shared.Formulas)
local Rules = require(ReplicatedStorage.Shared.RevengeRules)
local Registry = require(script.Parent.Registry)

local Revenge = {}

local C = Config.Revenge

Revenge.Warn = warn -- o spec troca

export type Deps = {
	Profile: (player: any) -> any?, -- o perfil carregado (Data.Get)
	Now: () -> number, -- segundos Unix
	Same: (a: any, b: any) -> boolean, -- os dois são da mesma quadrilha?
	Marked: (victim: any, thief: any, mark: Rules.Mark, state: Rules.State) -> (), -- já está no save, e paga: mostrar
	Paid: (player: any, paid: Rules.Paid, m: any) -> (), -- já está na carteira: o carimbo no portão e o placar
}

-- sem carregar, só-leitura ou já saindo: o que se desse agora se perderia
local function open(profile: any): boolean
	return type(profile) == "table" and type(profile.Data) == "table" and profile.CanSave == true and profile.Final ~= true
end

function Revenge.Make(deps: Deps)
	local system = {}

	local function dataOf(player: any): any
		local profile: any = deps.Profile(player)
		return if open(profile) then profile.Data else nil
	end

	local function after(fn: (...any) -> (), ...: any)
		local ok, err = pcall(fn, ...)
		if not ok then
			Revenge.Warn("[Revenge] o depois falhou:", err)
		end
	end

	function system.Extra(player: any, owner: any, amount: number): any?
		local data = dataOf(player)
		if not data or deps.Same(player, owner) then
			return nil
		end
		local now = deps.Now()
		local state = Rules.Clean(data.Revenge, now)
		local extra = Rules.Extra(state, owner.UserId, amount, Formulas.FarmIncome(data.Farm), now)
		return if extra > 0
			then { For = player.UserId, Id = owner.UserId, Name = owner.DisplayName, Extra = extra, Stamp = Rules.Stamp(state.Count + 1) }
			else nil
	end

	function system.Stolen(player: any, owner: any, amount: number)
		local data = dataOf(owner)
		if not data or deps.Same(player, owner) then
			return
		end
		local now = deps.Now()
		local state = Rules.Clean(data.Revenge, now)
		local mark = Rules.Mark(state, player.UserId, player.DisplayName, amount, now)
		data.Revenge = state
		if mark and Rules.From(state, mark.Id, now) <= now then -- senão, nada de cartaz: ele não paga hoje
			after(deps.Marked, owner, player, mark, state)
		end
	end

	function system.OnDelivered(player: any, m: any): any?
		local bonus = if type(m) == "table" then m.Revenge else nil
		if type(bonus) ~= "table" or bonus.For ~= player.UserId or bonus.Done then
			return nil -- malote comum, já pago, ou que outra pessoa pegou do chão
		end
		local data = dataOf(player)
		if not data then
			return nil
		end
		local now = deps.Now()
		local state = Rules.Clean(data.Revenge, now)
		local paid = Rules.Pay(state, bonus.Id, bonus.Extra, Formulas.FarmIncome(data.Farm), now)
		if not paid then
			return nil
		end
		-- a conta e o dinheiro na mesma hora, sem esperar por nada: um save no meio nunca grava um lado sem o outro
		bonus.Done = true
		data.Revenge = state
		data.Wallet += paid.Extra
		after(deps.Paid, player, paid, m)
		return { Extra = paid.Extra, Count = paid.Count, Stamp = paid.Stamp, New = paid.New, Name = bonus.Name }
	end

	function system.State(player: any): any?
		local data = dataOf(player)
		if not data then
			return nil
		end
		local now = deps.Now()
		local state = Rules.Clean(data.Revenge, now)
		local list = {}
		for _, one in state.List do
			table.insert(list, { Id = one.Id, Name = one.Name, Took = math.floor(one.Took), Until = one.Until, From = Rules.From(state, one.Id, now), Away = one.Away })
		end
		return { Count = state.Count, List = list }
	end

	return system
end

---------------------------------------------------------------------
-- O servidor de verdade
---------------------------------------------------------------------

-- o carimbo de quem se vingou no portão do ladrão, para todo mundo ver
local function stampGate(userId: number, stamp: number)
	local marked = Registry.Carry.PlayerOf(userId)
	local plot = if marked then Registry.Plots.Of(marked) else nil
	if not plot and Registry.Neighbors then -- está fora do jogo, mas a casa dele está na praça (Game/Neighbors)
		local index = Registry.Neighbors.PlotOf(userId)
		plot = if index then Registry.Plots.Models()[index] else nil
	end
	if not plot then
		return -- ele já saiu do servidor
	end
	local text = Rules.Seal(stamp, workspace:GetServerTimeNow() + C.GateStay)
	plot:SetAttribute("Juros", text)
	task.delay(C.GateStay, function()
		if plot:GetAttribute("Juros") == text then
			plot:SetAttribute("Juros", nil)
		end
	end)
end

local system = Revenge.Make({
	Profile = function(player)
		return Registry.Data.Get(player)
	end,
	Now = os.time,
	Same = function(a, b)
		local gangs = Registry.Gangs -- a quadrilha: da mesma, ninguém se vinga
		local ok, same = pcall(function()
			return gangs ~= nil and gangs.Same(a, b) == true
		end)
		return ok and same
	end,
	Marked = function(victim, thief, mark, state)
		Registry.Economy.Push(victim) -- a marca nova vai no State: é por ele que o cartaz do portão e a foto do mural aparecem
		Registry.Remotes.Event:FireClient(victim, "Wanted", { id = mark.Id, name = mark.Name, took = Rules.Lost(mark), count = state.Count })
		task.delay(C.Warn, function()
			if thief.Parent and victim.Parent then -- dá tempo de ele correr para defender a base
				Registry.Remotes.NotifyPlayer(thief, "REVENGE_WARN", { name = victim.DisplayName }, "bad")
			end
		end)
	end,
	Paid = function(player, paid, m)
		stampGate(m.Revenge.Id, paid.Stamp)
		if Registry.Ranking then -- dinheiro ganho conta na semana, como o da entrega
			Registry.Ranking.Earned(player, paid.Extra)
		end
		if Registry.Analytics then
			Registry.Analytics.Log(player, C.Event, paid.Extra, { carimbo = C.Stamps[paid.Stamp].Id })
		end
	end,
})
Revenge.Extra = system.Extra
Revenge.Stolen = system.Stolen
Revenge.OnDelivered = system.OnDelivered
Revenge.State = system.State

-- quem sai leva a base embora: o carimbo do portão não fica para o próximo dono
function Revenge.OnPlayerRemoving(player: Player)
	local plot = Registry.Plots.Of(player)
	if plot then
		plot:SetAttribute("Juros", nil)
	end
end

function Revenge.Init() end

return Revenge
