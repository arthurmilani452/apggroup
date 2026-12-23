--[[
	AmbienceRules: o mapa zona -> som de fundo (Task 23), sem Roblox (o Lune testa). O Ambience (StarterPlayerScripts) só toca.
	  • Key(config, zone, natal?)       -> a chave do som da zona no Shared/AssetIds (Config.Ambience.Zones[zone], "som_<nome>"; o número é
	                                       o do ZoneLight.Current(): 0 = praça, depois a ordem do Config.Zones), ou nil (zona sem som:
	                                       as que ainda estão em obra, ou número que não existe). Com o Natal ligado (natal = o
	                                       atributo Natal do Workspace), a praça toca o Config.Natal.PlazaSound: a árvore está no
	                                       lugar do chafariz.
	  • SoundId(config, assetIds, zone, natal?) -> o "rbxassetid://..." do som da zona, ou "" (zona sem som, ou ID ainda não enviado = silêncio).
	  • Volume(config, off)             -> o volume que o som de fundo busca: Config.Ambience.Volume, ou 0 com o botão "Som de fundo"
	                                       dos Ajustes desligado (off = atributo AmbienceOff do jogador).
]]

local AmbienceRules = {}

function AmbienceRules.Key(config: any, zone: number, natal: boolean?): string?
	if type(zone) ~= "number" or zone < 0 then
		return nil
	end
	if natal and zone == 0 then
		return config.Natal.PlazaSound
	end
	return config.Ambience.Zones[zone]
end

function AmbienceRules.SoundId(config: any, assetIds: { [string]: string }, zone: number, natal: boolean?): string
	local key = AmbienceRules.Key(config, zone, natal)
	local id = key and assetIds[key]
	return if type(id) == "string" then id else ""
end

function AmbienceRules.Volume(config: any, off: boolean): number
	return if off then 0 else config.Ambience.Volume
end

return AmbienceRules
