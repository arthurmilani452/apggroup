--[[
	MuseumRules: o desafio dos símbolos do Museu do Sol. Puro: sem serviços do Roblox (o Lune testa; só o servidor decide com isto).
	  MuseumRules.SYMBOLS                                 quantos símbolos existem: 1 disco, 2 pirâmide, 3 bloco, 4 estrela
	  MuseumRules.New(rng, keys, now, seconds): Session   sorteia a ordem; nunca o mesmo símbolo duas vezes seguidas (a tela mostra um por
	                                                      vez: dois iguais pareceriam um toque que não valeu)
	  MuseumRules.Answer(s, step, key, now)               a resposta do jogador ao passo `step`:
	      "next"   acertou, tem mais        "won"    acertou o último
	      "wrong"  errou                    "late"   o tempo acabou
	      "stale"  passo que já foi (toque duplo) ou golpe já encerrado: não muda nada
	      "bad"    pedido inválido (cliente modificado): não muda nada
	  MuseumRules.Broken(s, now, distance, leave, knocked)  o que encerra o golpe sem resposta: "knocked", "late", "away" ou nil
	  MuseumRules.Alarms(reason): boolean                 este fim toca o alarme? (errar, demorar ou se afastar)
]]

local MuseumRules = {}

MuseumRules.SYMBOLS = 4

export type Session = { Keys: { number }, Step: number, Stop: number, Done: boolean }

function MuseumRules.New(rng: any, keys: number, now: number, seconds: number): Session
	local list: { number } = {}
	for i = 1, keys do
		local previous = list[i - 1]
		if previous then
			-- um dos outros três: anda de 1 a 3 casas na roda dos símbolos
			list[i] = (previous - 1 + rng:NextInt(1, MuseumRules.SYMBOLS - 1)) % MuseumRules.SYMBOLS + 1
		else
			list[i] = rng:NextInt(1, MuseumRules.SYMBOLS)
		end
	end
	return { Keys = list, Step = 1, Stop = now + seconds, Done = false }
end

local function whole(value: any, max: number): boolean
	return type(value) == "number" and value % 1 == 0 and value >= 1 and value <= max
end

function MuseumRules.Answer(s: Session, step: any, key: any, now: number): string
	if s.Done then
		return "stale"
	end
	if not whole(step, #s.Keys) or not whole(key, MuseumRules.SYMBOLS) or step > s.Step then
		return "bad"
	end
	if step < s.Step then
		return "stale"
	end
	if now >= s.Stop then
		s.Done = true
		return "late"
	end
	if key ~= s.Keys[s.Step] then
		s.Done = true
		return "wrong"
	end
	s.Step += 1
	if s.Step > #s.Keys then
		s.Done = true
		return "won"
	end
	return "next"
end

function MuseumRules.Broken(s: Session, now: number, distance: number?, leave: number, knocked: boolean): string?
	if knocked then
		return "knocked"
	end
	if now >= s.Stop then
		return "late"
	end
	if distance == nil or distance > leave then
		return "away"
	end
	return nil
end

function MuseumRules.Alarms(reason: string): boolean
	return reason == "wrong" or reason == "late" or reason == "away"
end

return MuseumRules
