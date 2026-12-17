--[[
	WeatherRules: o mapa zona -> clima (Task 30), sem Roblox (o Lune testa). O Weather (StarterPlayerScripts) só liga os emissores.
	  • For(config, zone)           -> o efeito (Config.Weather.Zones[nome da zona]) da zona de número `zone` (a ordem do Config.Zones;
	                                   0 = praça), ou nil se a zona não tem clima (ou não existe). É pelo NOME da zona, então mudar a
	                                   ordem das zonas não troca o clima de lugar em silêncio.
	  • Rate(config, effect, low)   -> a taxa (partículas por segundo) do efeito; com "gráficos baixos" (low) vale Config.Weather.LowGfx
	                                   dela; sem efeito, 0.
]]

local WeatherRules = {}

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
