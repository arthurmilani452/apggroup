--[[
	Rebirth (servidor): a FICHA LIMPA (Config.Rebirth; as contas no Shared/RebirthRules), o renascer.
	A tela pede duas vezes: "Start" quando a pessoa encosta o dedo no carimbo e "Stamp" quando ela segurou até o fim. O servidor confere o
	tempo entre os dois, onde ela está e tudo que a ficha pede, nas duas vezes; um pedido solto nunca zera ninguém.
	  Rebirth.Start(player)  - (ok, motivo?) começou a segurar
	  Rebirth.Stamp(player)  - (ok, motivo?, quantas?) segurou até o fim: troca o save de uma vez só e refaz a base, as armas e o placar
	  Rebirth.Times(player)  - quantas vezes rende o dinheiro dela (o Game/Bonus pergunta)
	  Rebirth.State(player)  - { Count } para o State, ou nil com a ficha limpa desligada
	  Rebirth.Make(deps)     - as mesmas regras com o relógio, o perfil e os envios de fora (o spec do Lune usa um falso)
	Todo mundo vê: o atributo Rebirths do jogador (as peças de ouro no corpo e o nome dourado na placa da base são da tela, GoldLook e WorldSigns).
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Rules = require(ReplicatedStorage.Shared.RebirthRules)
local Registry = require(script.Parent.Registry)

local Rebirth = { Warn = warn :: (...any) -> () } -- o teste troca o aviso para conferir que ele saiu

local C = Config.Rebirth

export type Deps = {
	Clock: () -> number, -- segundos, só para medir quanto tempo segurou
	Profile: (player: any) -> any?, -- o perfil carregado (Data.Get)
	Default: () -> any, -- o save de quem entra pela primeira vez (Data.Default)
	Allow: (player: any) -> boolean, -- a taxa de pedidos
	Block: (player: any) -> string?, -- o que impede agora (fora da base, com roubo na mão): a chave do aviso
	Done: (player: any, count: number) -> (), -- já está no save: gravar, refazer a base, avisar
}

function Rebirth.Make(deps: Deps)
	local system = {}
	local since: { [any]: number } = {} -- quem está segurando o carimbo, e desde quando

	-- o save que pode ser trocado agora, ou o motivo
	local function check(player: any): (any?, string?)
		local profile = deps.Profile(player)
		-- sem carregar, só-leitura ou já saindo: a troca se perderia (ou ficaria pela metade em outro servidor)
		if not (type(profile) == "table" and type(profile.Data) == "table" and profile.CanSave == true and profile.Final ~= true) then
			return nil, "REBIRTH_NOT_NOW"
		end
		local ok, why = Rules.Check(profile.Data)
		if not ok then
			return nil, why
		end
		why = deps.Block(player)
		if why then
			return nil, why
		end
		return profile.Data, nil
	end

	function system.Start(player: any): (boolean, string?)
		since[player] = nil
		if not deps.Allow(player) then
			return false, "REBIRTH_NOT_NOW"
		end
		local data, why = check(player)
		if not data then
			return false, why
		end
		since[player] = deps.Clock()
		return true, nil
	end

	function system.Stamp(player: any): (boolean, string?, number?)
		local start = since[player]
		since[player] = nil -- cada começo vale um carimbo só
		local held = if start then deps.Clock() - start else -1
		if held < C.Hold * C.Slack or held > C.Ask then
			return false, "REBIRTH_HOLD"
		end
		local data, why = check(player)
		if not data then
			return false, why
		end
		-- a troca inteira acontece aqui dentro, sem esperar por nada: um save no meio grava a ficha velha inteira ou a nova inteira
		local ok, reason = Rules.Apply(data, deps.Default())
		if not ok then
			return false, reason
		end
		local count = Rules.Count(data)
		local fine, err = pcall(deps.Done, player, count)
		if not fine then
			Rebirth.Warn("[Rebirth] o depois da ficha limpa falhou:", err)
		end
		return true, nil, count
	end

	function system.Times(player: any): number
		local profile = deps.Profile(player)
		return if type(profile) == "table" then Rules.Times(Rules.Count(profile.Data)) else 1
	end

	function system.State(player: any): { Count: number }?
		local profile = deps.Profile(player)
		if not C.Enabled or type(profile) ~= "table" then
			return nil
		end
		return { Count = Rules.Count(profile.Data) }
	end

	function system.OnPlayerRemoving(player: any)
		since[player] = nil
	end

	return system
end

---------------------------------------------------------------------
-- O servidor de verdade
---------------------------------------------------------------------

local function try(what: string, fn: (...any) -> ...any, ...: any)
	local ok, err = pcall(fn, ...)
	if not ok then
		Rebirth.Warn("[Rebirth] " .. what .. " falhou:", err)
	end
end

-- o que os outros veem: a tela de cada um põe o ouro pelo atributo
local function show(player: Player, count: number)
	player:SetAttribute("Rebirths", if C.Enabled and count > 0 then count else nil)
end

local system = Rebirth.Make({
	Clock = os.clock,
	Profile = function(player)
		return Registry.Data.Get(player)
	end,
	Default = function()
		return Registry.Data.Default()
	end,
	Allow = function(player)
		return Registry.RateLimit.Allow(player, "Rebirth", C.Rate)
	end,
	Block = function(player)
		local plot = Registry.Plots.Of(player)
		if not plot or not Registry.Plots.IsInside(player, plot) then
			return "GO_HOME"
		end
		local character = player.Character
		return if character and (tonumber(character:GetAttribute("Carrying")) or 0) > 0 then "REBIRTH_CARRY" else nil
	end,
	Done = function(player, count)
		task.spawn(Registry.Data.Save, player) -- espera a rede: numa thread à parte
		show(player, count)
		try("Plots.Rebuild", Registry.Plots.Rebuild, player)
		try("Plots.TeleportHome", Registry.Plots.TeleportHome, player) -- a casa nova é menor: ninguém fica preso na parede dela
		if Registry.Combat then
			try("Combat.GiveWeapons", Registry.Combat.GiveWeapons, player) -- tira da mochila as que não são mais dela
		end
		if Registry.Economy then
			try("Economy.Push", Registry.Economy.Push, player)
		end
		try("Remotes.NotifyAll", Registry.Remotes.NotifyAll, if count >= C.Max then "REBIRTH_NEWS_LAST" else "REBIRTH_NEWS", { name = player.DisplayName, n = count }, "good")
		if Registry.Analytics then
			try("Analytics", Registry.Analytics.Log, player, C.Event, count, {})
		end
	end,
})

Rebirth.Start = system.Start
Rebirth.Stamp = system.Stamp
Rebirth.Times = system.Times
Rebirth.State = system.State
Rebirth.OnPlayerRemoving = system.OnPlayerRemoving

-- entrou: quem já tem ouro aparece com ele
function Rebirth.OnLoaded(player: Player)
	local profile = Registry.Data.Get(player)
	show(player, if profile then Rules.Count(profile.Data) else 0)
end

function Rebirth.Init()
	Registry.Bonus.Add("Renascer", function(player)
		return Rebirth.Times(player)
	end)
	Registry.Remotes.Rebirth.OnServerInvoke = function(player: Player, step: any)
		if step == "Start" then
			return Rebirth.Start(player)
		elseif step == "Stamp" then
			return Rebirth.Stamp(player)
		end
		return false, "REBIRTH_NOT_NOW"
	end
end

return Rebirth
