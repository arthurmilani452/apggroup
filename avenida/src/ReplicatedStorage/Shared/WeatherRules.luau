--[[
	WeatherRules: o mapa zona -> clima (Task 30), sem Roblox (o Lune testa). O Weather (StarterPlayerScripts) só liga os emissores.
	  • For(config, zone)           -> o efeito (Config.Weather.Zones[nome da zona]) da zona de número `zone` (a ordem do Config.Zones;
	                                   0 = praça), ou nil se a zona não tem clima (ou não existe). É pelo NOME da zona, então mudar a
	                                   ordem das zonas não troca o clima de lugar em silêncio.
	  • Texture(assetIds, kind)     -> a imagem das partículas do clima `kind`: a do AssetIds (clima_folha, clima_floco) ou, sem ela, a do Roblox.
	  • Rate(config, effect, low)   -> a taxa (partículas por segundo) do efeito; com "gráficos baixos" (low) vale Config.Weather.LowGfx
	                                   dela; sem efeito, 0.
]]

local WeatherRules = {}

-- a imagem de cada clima: a do Shared/AssetIds (arte própria, branca: o emissor pinta) e, sem ela (ID ainda não enviado), a do Roblox
local IMAGE_KEY: { [string]: string } = { Folhas = "clima_folha", Neve = "clima_floco" }
local BUILTIN: { [string]: string } = {
	Folhas = "rbxasset://textures/particles/sparkles_main.dds",
	Poeira = "rbxasset://textures/particles/smoke_main.dds",
	Neve = "rbxasset://textures/particles/sparkles_main.dds",
	Cinzas = "rbxasset://textures/particles/smoke_main.dds",
}

function WeatherRules.Texture(assetIds: { [string]: string }, kind: string): string
	local key = IMAGE_KEY[kind]
	return (key and assetIds[key]) or BUILTIN[kind] or BUILTIN.Neve
end

function WeatherRules.For(config: any, zone: number): any?
	local row = if zone >= 1 then config.Zones[zone] else nil
	if not row then
		return nil
	end
	return config.Weather.Zones[row.Name]
end

function WeatherRules.Rate(config: any, effect: any?, low: boolean): number
	if not effect then
		return 0
	end
	return if low then effect.Rate * config.Weather.LowGfx else effect.Rate
end

return WeatherRules
