--[[
	WeatherRules: o mapa zona -> clima (Task 30), sem Roblox (o Lune testa). O Weather (StarterPlayerScripts) só liga os emissores.
	  • For(config, zone, event?, night?) -> o efeito (Config.Weather.Zones[nome da zona]) da zona de número `zone` (a ordem do
	                                   Config.Zones; 0 = praça), ou nil se a zona não tem clima (ou não existe). É pelo NOME da zona, então
	                                   mudar a ordem das zonas não troca o clima de lugar em silêncio. De noite (`night`) vale o efeito do
	                                   Config.Weather.Night, se a zona tem um (os vagalumes do Bairro, no lugar das folhas). Com `event` (a
	                                   neve do Natal), neva em todas, no lugar disso tudo, e na praça; a neve da Montanha e as cinzas do
	                                   Vulcão ficam.
	  • Event(config, on)           -> a neve do evento (Config.Natal.Weather; o que faltar nela vem da neve da Montanha Nevada), sempre a
	                                   mesma tabela, ou nil com o evento desligado (on = atributo Natal do Workspace).
	  • Wipe(kind, effect)          -> as partículas de `kind` que já caem somem na hora ao trocar para `effect`? Não, se é o mesmo tipo.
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
	Vagalumes = "rbxasset://textures/particles/sparkles_main.dds",
	Cinzas = "rbxasset://textures/particles/smoke_main.dds",
}

function WeatherRules.Texture(assetIds: { [string]: string }, kind: string): string
	local key = IMAGE_KEY[kind]
	return (key and assetIds[key]) or BUILTIN[kind] or BUILTIN.Neve
end

-- o clima que a zona não troca pela neve do evento: ela já tem a neve dela, ou é o Vulcão
local KEEPS: { [string]: boolean } = { Neve = true, Cinzas = true }
local events: { [any]: any } = setmetatable({}, { __mode = "k" }) :: any -- a neve pronta de cada Config.Natal.Weather

function WeatherRules.For(config: any, zone: number, event: any?, night: boolean?): any?
	if zone == 0 then
		return event
	end
	local row = if zone >= 1 then config.Zones[zone] else nil
	if not row then
		return nil
	end
	local own = (if night then config.Weather.Night[row.Name] else nil) or config.Weather.Zones[row.Name]
	return if event and not (own and KEEPS[own.Kind]) then event else own
end

function WeatherRules.Event(config: any, on: boolean): any?
	local natal = config.Natal
	local spec = if type(natal) == "table" then natal.Weather else nil
	if not on or type(spec) ~= "table" then
		return nil
	end
	local fx = events[spec]
	if not fx then
		fx = table.clone(config.Weather.Zones["Montanha Nevada"])
		for key, value in spec do
			fx[key] = value
		end
		events[spec] = fx
	end
	return fx
end

function WeatherRules.Wipe(kind: string, effect: any?): boolean
	return not effect or effect.Kind ~= kind
end

function WeatherRules.Rate(config: any, effect: any?, low: boolean): number
	if not effect then
		return 0
	end
	return if low then effect.Rate * config.Weather.LowGfx else effect.Rate
end

return WeatherRules
