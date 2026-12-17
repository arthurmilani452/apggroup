--[[
	DayCycle (ModuleScript em ReplicatedStorage > Shared): o ciclo de dia e noite (Task 22), contas puras sem Roblox (o Lune testa).
	O ciclo roda no relógio do servidor (workspace:GetServerTimeNow()), então todo jogador vê a mesma hora. Em cfg.Length s
	(Config.DayCycle): os primeiros cfg.Day s são o dia (do nascer, cfg.Sunrise, ao pôr do sol, cfg.Sunset) e o resto é a noite
	(do pôr do sol ao nascer do outro dia): 12 h do jogo em 480 s de dia e 12 h em 240 s de noite, e a hora é contínua na
	emenda do ciclo.
	  • DayCycle.ClockAt(t, cfg)       -> hora do dia, de 0 a 24 (exclusive), no instante t (s) do relógio do servidor
	  • DayCycle.IsNight(clock, cfg)   -> verdadeiro da hora do pôr do sol até a do nascer do sol
	  • DayCycle.LampsOn(night, cfg)   -> se as luzes dos postes ficam ligadas: à noite; sem o ciclo (cfg.NightLights = false) sempre,
	                                      para as luzes que o gerador deixa apagadas não ficarem mortas
	  • DayCycle.SkyPhase(clock, cfg)  -> "dia", "tarde" ou "noite": qual das três imagens do céu de desenho (art/ceu) vale na hora; a
	                                      tarde cobre cfg.SkyDusk h em volta do nascer e do pôr do sol (a Cidade Neon, hora fixa 18,5, fica nela)
	  • DayCycle.Mix(a, b, w)          -> hora entre a e b (w de 0 a 1) pelo caminho curto do relógio de 24 h (a transição
	                                      para a hora fixa de uma zona, a Cidade Neon)
]]

local DayCycle = {}

function DayCycle.ClockAt(t: number, cfg: any): number
	local length, day = cfg.Length, cfg.Day
	local p = t % length
	local clock
	if p < day then
		clock = cfg.Sunrise + (cfg.Sunset - cfg.Sunrise) * p / day
	else
		clock = cfg.Sunset + (24 - cfg.Sunset + cfg.Sunrise) * (p - day) / (length - day)
	end
	return clock % 24
end

function DayCycle.IsNight(clock: number, cfg: any): boolean
	return clock >= cfg.Sunset or clock < cfg.Sunrise
end

function DayCycle.SkyPhase(clock: number, cfg: any): string
	local d = cfg.SkyDusk
	if (clock >= cfg.Sunrise - d and clock < cfg.Sunrise + d) or (clock >= cfg.Sunset - d and clock < cfg.Sunset + d) then
		return "tarde"
	end
	if clock >= cfg.Sunrise and clock < cfg.Sunset then
		return "dia"
	end
	return "noite"
end

function DayCycle.LampsOn(night: boolean, cfg: any): boolean
	return night or not cfg.NightLights
end

function DayCycle.Mix(a: number, b: number, w: number): number
	local diff = (b - a + 12) % 24 - 12 -- o caminho curto, de -12 a 12
	return (a + diff * w) % 24
end

return DayCycle
