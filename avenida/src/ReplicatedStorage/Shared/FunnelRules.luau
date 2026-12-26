--!strict
--[[
	FunnelRules (ModuleScript em ReplicatedStorage > Shared): o funil do começo (Config.Analytics.Funnel): em que ponto cada pessoa NOVA desiste. Puro, testado no Lune;
	quem manda os passos para o painel do Roblox é o Game/Analytics.
	  FunnelRules.New(save, segundos)     dá para começar a contar esta pessoa? Só quem nunca fez nada: quem já jogava antes do funil fica de fora
	  FunnelRules.Facts(save, segundos, nasceu)   o que ela já fez: { Spawned, Lesson, Shops, Seconds }
	  FunnelRules.Reach(último, fatos)    até que passo ela chegou. Nunca pula um: no painel, um passo da frente conta os de trás como feitos
]]

local Config = require(script.Parent.Config)

local FunnelRules = {}

export type Facts = { Spawned: boolean, Lesson: number, Shops: number, Seconds: number }

local F = Config.Analytics.Funnel

local function count(set: any): number
	local n = 0
	for _, value in if type(set) == "table" then set else {} do
		n += if value then 1 else 0
	end
	return n
end

-- a lição (Game/Tutorial): 0 = novo, 1..5 = o passo de agora, 6 = terminou
local MET: { [string]: (Facts) -> boolean } = {
	Entrou = function(_)
		return true
	end,
	Jogou = function(f)
		return f.Spawned
	end,
	Chegou = function(f)
		return f.Lesson >= 2
	end,
	Roubou = function(f)
		return f.Lesson >= 3
	end,
	Entregou = function(f)
		return f.Lesson >= 4
	end,
	Melhorou = function(f)
		return f.Lesson >= 5
	end,
	Aprendeu = function(f)
		return f.Lesson >= 6
	end,
	Outra = function(f)
		return f.Shops >= 2
	end,
	Ficou = function(f)
		return f.Seconds >= F.Stay
	end,
}

function FunnelRules.New(data: any, seconds: number): boolean
	local stats = data.Stats
	return type(stats) == "table" and stats.Funnel == nil and (tonumber(data.Tutorial) or 0) <= 0 and (tonumber(stats.Delivered) or 0) <= 0 and seconds < F.Fresh
end

function FunnelRules.Facts(data: any, seconds: number, spawned: boolean): Facts
	local stats = if type(data.Stats) == "table" then data.Stats else {}
	return { Spawned = spawned, Lesson = tonumber(data.Tutorial) or 0, Shops = count(stats.ShopsRobbed), Seconds = seconds }
end

function FunnelRules.Reach(last: number, facts: Facts): number
	while F.Steps[last + 1] and MET[F.Steps[last + 1].Id](facts) do
		last += 1
	end
	return last
end

return FunnelRules
