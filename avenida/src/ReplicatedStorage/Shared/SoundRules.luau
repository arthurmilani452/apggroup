--[[
	SoundRules: quando os sons de efeito da parte D tocam (Task 10b). Puro: sem serviços do Roblox (o Lune testa; a tela usa).
	  SoundRules.SirenLoop(active, event): "start" | "extend" | "stop" | "none"
	                                      a sirene é UM laço por alarme: o alarme novo começa, o que recomeça estica (nunca uma
	                                      segunda cópia) e o fim para; event = "alarm" | "end"
	  SoundRules.ShopClosed(was, closed, sinceRound): boolean
	                                      FECHADA só quando a loja FECHA no meio da rodada: was = o Closed visto antes (nil = ainda
	                                      não vi, a entrada no jogo), closed = o de agora, sinceRound = segundos desde a virada da
	                                      rodada vista (nil = nenhuma); junto da virada (menos de RoundGrace) não toca
	  SoundRules.Grab(rarity): string?    o som do item pego, pela raridade ("Grab_" .. raridade); raridade ruim, nil
	  SoundRules.BeltRunning(speed, distance, range): boolean
	                                      o laço da esteira: a lona andando (speed em studs/s) e perto (distance <= range)
]]

local SoundRules = {}

SoundRules.RoundGrace = 1.5 -- s: a loja que muda junto da virada da rodada é a rodada nova, não um roubo
SoundRules.BeltMinSpeed = 0.5 -- studs/s: abaixo disso a lona está parada

local RARITIES = { Comum = true, Raro = true, Epico = true, Lendario = true }

function SoundRules.SirenLoop(active: boolean, event: string): string
	if event == "alarm" then
		return if active then "extend" else "start"
	elseif event == "end" and active then
		return "stop"
	end
	return "none"
end

function SoundRules.ShopClosed(was: boolean?, closed: boolean, sinceRound: number?): boolean
	if was ~= false or closed ~= true then
		return false
	end
	return sinceRound == nil or sinceRound >= SoundRules.RoundGrace
end

function SoundRules.Grab(rarity: any): string?
	if type(rarity) == "string" and RARITIES[rarity] then
		return "Grab_" .. rarity
	end
	return nil
end

function SoundRules.BeltRunning(speed: number, distance: number, range: number): boolean
	return speed == speed and speed >= SoundRules.BeltMinSpeed and distance <= range
end

return SoundRules
