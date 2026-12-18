--[[
	HeistRules: o momento do assalto (parte D, Task 7). Puro: sem serviços do Roblox (o Lune testa; o servidor e a tela usam).
	  HeistRules.FirstTime(robbed, shopId): boolean   é a primeira vez deste jogador nesta loja? (robbed = Stats.ShopsRobbed)
	  HeistRules.CutsceneAllowed(state): boolean      a volta de câmera só roda na primeira vez e com o jogador em paz:
	                                                  state = { chased, knocked, invasionAlarm, first }
]]

local HeistRules = {}

function HeistRules.FirstTime(robbed: { [string]: boolean }?, shopId: string): boolean
	return type(robbed) ~= "table" or robbed[shopId] ~= true
end

function HeistRules.CutsceneAllowed(state: { chased: boolean?, knocked: boolean?, invasionAlarm: boolean?, first: boolean? }): boolean
	return state.first == true and state.chased ~= true and state.knocked ~= true and state.invasionAlarm ~= true
end

return HeistRules
