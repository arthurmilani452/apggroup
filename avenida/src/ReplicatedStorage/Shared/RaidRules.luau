--!strict
--[[
	RaidRules (ModuleScript em ReplicatedStorage > Shared): o LEMBRETE de que dá para roubar a base dos outros (dono, 29/12: "a gente pode também lembrar o
	pessoal que eles podem roubar um ao outro sempre que quiserem"; números em Config.RaidTip). Sem serviços do Roblox (o Lune testa: raid_spec). Só conta
	com o que toda tela já vê nas placas das bases; quem decide se um roubo vale é sempre o servidor (Game/Invasion).
	  RaidRules.Prize(base, nível)        quanto o cofre desta base dá a quem tem a base neste nível (a conta da invasão: LevelRules.Stolen), ou 0: está
	                                      protegida, com o dono fora do jogo, ou o cofre está vazio
	  RaidRules.Best(bases, nível, renda) a base que mais vale a pena agora: { Base, Amount }, ou nil: nenhuma dá Minutes minutos da máquina da pessoa
	  RaidRules.Due(memória, agora, calmo) está na hora de lembrar? (calmo = nada acontecendo na tela). memória = uma tabela só dela, que começa {}
	Base = { Index, Owner, Name, Vault, Level, Until (até quando está protegida), Away, Friend, Flow (quanto ela rende por segundo) }
]]

local Config = require(script.Parent.Config)
local Formulas = require(script.Parent.Formulas)
local LevelRules = require(script.Parent.LevelRules)

local RaidRules = {}

export type Base = { Index: number, Owner: number, Name: string, Vault: number, Level: number, Until: number, Away: boolean, Friend: boolean, Flow: number? }
export type Memory = { From: number?, Last: number?, Who: number? }

local R = Config.RaidTip

function RaidRules.Prize(base: Base, level: number, now: number): number
	if base.Owner == 0 or base.Away or base.Friend or base.Until > now then
		return 0
	end
	return LevelRules.Stolen(Formulas.StealAmount(base.Vault), base.Level, level, base.Flow)
end

function RaidRules.Best(bases: { Base }, level: number, income: number, now: number, memory: Memory?): { Base: Base, Amount: number }?
	local best: { Base: Base, Amount: number }? = nil
	for _, base in bases do
		local amount = RaidRules.Prize(base, level, now)
		-- a mesma pessoa não é apontada duas vezes seguidas, a não ser que só ela valha a pena
		local score = amount * (if memory and memory.Who == base.Owner then R.Again else 1)
		if amount >= income * R.Minutes * 60 and amount > 0 then
			local top = if best then best.Amount * (if memory and memory.Who == best.Base.Owner then R.Again else 1) else -1
			if score > top then
				best = { Base = base, Amount = amount }
			end
		end
	end
	return best
end

function RaidRules.Due(memory: Memory, now: number, calm: boolean): boolean
	memory.From = memory.From or now
	local since = if memory.Last then now - (memory.Last :: number) else now - (memory.From :: number)
	return calm and since >= (if memory.Last then R.Every else R.First)
end

return RaidRules
