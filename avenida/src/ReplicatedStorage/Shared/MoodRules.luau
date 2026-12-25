--[[
	MoodRules: as contas do desenhinho em cima da cabeça de quem é da cidade (StarterPlayerScripts/Mood, Config.Mood). Sem serviços do Roblox: o
	Lune testa (mood_spec).
	  • Can(s, cfg) -> boolean        pode aparecer um agora? Um de cada vez, com o respiro entre dois, só de perto, nunca no meio de uma cena; durante
	                                  a fuga, só o de quem persegue (Chase). Sure = passa na frente do que está na tela e do respiro
	  • Pixels(scale, cfg) -> number  o lado do desenho na tela de cada um: Size na referência, sem passar de Most nem ficar menor que Least
	  • Look(t, cfg, still) -> (number, number, number)   no segundo t: o tamanho (fração), quanto subiu (0 a 1) e a transparência
]]

local MoodRules = {}

export type Ask = { Now: number, Quiet: number, Showing: boolean, Dist: number, Busy: boolean, Chased: boolean, Chase: boolean?, Sure: boolean? }

function MoodRules.Can(s: Ask, cfg: any): boolean
	if s.Busy or (s.Sure ~= true and (s.Showing or s.Now < s.Quiet)) then
		return false
	end
	if s.Chased and s.Chase ~= true then
		return false
	end
	return s.Dist <= cfg.Far
end

function MoodRules.Pixels(scale: number, cfg: any): number
	return math.floor(math.clamp(cfg.Size * scale, cfg.Least, cfg.Most) + 0.5)
end

-- entra com um pulinho que passa do ponto, fica e some no fim
function MoodRules.Look(t: number, cfg: any, still: boolean): (number, number, number)
	local fade = math.clamp((cfg.Time - t) / cfg.Fade, 0, 1)
	if still then
		return 1, 1, 1 - fade
	end
	local k = math.clamp(t / cfg.In, 0, 1)
	local back = 1 + 2.7 * (k - 1) ^ 3 + 1.7 * (k - 1) ^ 2 -- (a curva Back de saída)
	return math.max(0, back), 1 - (1 - math.clamp(t / cfg.Time, 0, 1)) ^ 3, 1 - fade
end

return MoodRules
