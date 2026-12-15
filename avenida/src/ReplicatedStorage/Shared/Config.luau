--[[
	Config (ModuleScript em ReplicatedStorage > Shared)
	TODOS os números do Avenida do Assalto ficam aqui. Pra ajustar o jogo, mexa só neste arquivo.
]]

local Config = {}

Config.GameName = "AVENIDA DO ASSALTO"
Config.DataStoreName = "AvenidaDoAssalto_v1" -- nunca mude depois de lançar (apaga o progresso de todo mundo)

---------------------------------------------------------------------
-- JOGADOR
---------------------------------------------------------------------
Config.Player = {
	WalkSpeed = 16,
	JumpPower = 50,
	MaxHealth = 100, -- o Humanoid nunca morre por dano do jogo (Violência Leve)
}

return Config
