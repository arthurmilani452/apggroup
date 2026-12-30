--[[
	LevelNews (ModuleScript em ReplicatedStorage > Shared): o que cada nível da base traz de novo, para a tela contar (o painel MINHA BASE). Sem Roblox: o Lune testa.
	As contas são do Shared/LevelRules; aqui só se escolhe o que dizer, nunca mais que quatro coisas.
	  LevelNews.Of(nível, esteira?) -> { { Id, N? } }, na ordem da tela: a obra (Shed = o puxadinho, Storey = andar novo, Balcony = sacada, Back = a base cresce para trás,
	                             Roof = o prêmio do telhado); Wall = o muro do minério novo ou Belt = a esteira nova (N = qual; esteira = a que a pessoa já tem: quem comprou uma boa antes dos níveis não a ganha de novo); Income = quanto a máquina passa a
	                             render por segundo; Loot = quantas vezes passa a valer o que se rouba (só quando muda)
	  LevelNews.Has(nível)    -> o que a base já dá hoje (Income e, se passar de 1, Loot): para quem está no último nível
	  LevelNews.NextOre(nível) -> o próximo minério e o índice dele, ou nil: já é o último
]]

local Book = require(script.Parent.LevelBook)
local Config = require(script.Parent.Config)
local LevelRules = require(script.Parent.LevelRules)

local LevelNews = {}

export type News = { Id: string, N: number? }

-- a obra de cada passo do minério (o PlotBuilder e as peças P2_ a P4_ dos modelos): a madeira e a pedra têm três passos, os outros quatro
local WORKS = { { "", "Shed", "Storey" }, { "Storey", "Back", "Roof" } }
local USUAL = { "Storey", "Balcony", "Back", "Roof" }
local ROOM = 4 -- o painel mostra até quatro novidades: a vida (+10 em todo nível) entra por último, onde couber

local function income(level: number): News
	return { Id = "Income", N = Config.Farm.Income[level] }
end

function LevelNews.Of(level: number, tier: number?): { News }
	local out: { News } = {}
	local _, index, step = LevelRules.Ore(level)
	local work = (WORKS[index] or USUAL)[step]
	if work and work ~= "" then
		table.insert(out, { Id = work })
	end
	local gives, before = LevelRules.Gives(level), LevelRules.Gives(level - 1)
	if level > 1 and gives.Fence ~= before.Fence then
		table.insert(out, { Id = "Wall" })
	elseif level > 1 and gives.Tier ~= before.Tier and (tier or 0) < gives.Tier then
		table.insert(out, { Id = "Belt", N = gives.Tier })
	end
	table.insert(out, income(level))
	local loot = LevelRules.Loot(level)
	if loot ~= LevelRules.Loot(level - 1) then
		table.insert(out, { Id = "Loot", N = loot })
	end
	if level > 1 and #out < ROOM then
		table.insert(out, { Id = "Life", N = Config.Upgrades.Stamina.Level })
	end
	return out
end

function LevelNews.Has(level: number): { News }
	local out, loot = { income(level) }, LevelRules.Loot(level)
	if loot > 1 then
		table.insert(out, { Id = "Loot", N = loot } :: News)
	end
	return out
end

function LevelNews.NextOre(level: number): (LevelRules.Ore?, number?)
	local _, index = LevelRules.Ore(level)
	local ore = (Book.Ores :: { LevelRules.Ore })[index + 1]
	return ore, if ore then index + 1 else nil
end

return LevelNews
