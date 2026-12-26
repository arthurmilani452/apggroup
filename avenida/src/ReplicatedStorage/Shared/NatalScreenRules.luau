--[[
	NatalScreenRules: as contas do Natal na tela do jogador, sem Roblox (o Lune testa). Quem dá o presente e decide o dia é o servidor
	(Game/Natal e Shared/NatalRules); aqui só o que a tela mostra. Usam: StarterPlayerScripts/Natal e Critters (o gorro).
	  • Group(nome)              -> 1, 2 ou 3: o grupo da lâmpada pelo nome da peça (Luz1_FFC83D_Neon), ou nil
	  • Lit(t, menosMovimento)   -> o grupo aceso no segundo t (1, 2, 3, trocando a cada Step s), ou 0 = todos acesos
	  • Bright(aceso, grupo)     -> a lâmpada do grupo está acesa?
	  • Sign(natal, agora, fim)  -> a placa do Ladrão Noel: "ready" (tem presente), "wait" e os segundos que faltam, "last" (não há mais
	                                presente até o evento acabar) ou nil (sem placa). natal = o campo Natal do State; fim = Config.Natal.Until
	  • Left(segundos)           -> "5h 12min"; na última hora, "42:10"
	  • Items(lista)             -> o que veio no presente { Kind, Amount, Id?, Icon }, na ordem do servidor; o que a tela não conhece sai
	  • Free(motivos)            -> true se nenhum motivo de Blocks está ligado: o cartão e o aviso podem aparecer (quem olha a tela e
	                                junta os motivos é o StarterPlayerScripts/ScreenTurn)
	  • Rested(saiu, agora, tanto, nome?) -> os cartõezinhos do canto: já faz `tanto` que o último saiu? saiu = { [nome] = quando }; com nome,
	                                sem contar os dele mesmo
	  • Hats                     -> o gorro de cada bichinho: Scale (o GorroNatal tem 1 stud de largura na barra), At (o centro da barra, com
	                                o pé do bicho na origem e a frente em -Z) e Tilt (graus para trás, para não tapar os olhos)
]]

local NatalScreenRules = {}

NatalScreenRules.Step = 0.6 -- s: cada grupo de lâmpadas
NatalScreenRules.LightRange = 220 -- studs: mais longe que isto da árvore, as luzes param
NatalScreenRules.MusicRange = 70 -- studs: a caixinha de música some aqui

-- Medido nas cabeças do art/blender/Bichinhos.py (o test_natal_tela.py confere): a barra dá a volta na cabeça, no alto. No caranguejo
-- fica no casco, atrás dos olhos; no gato, entre as orelhas
NatalScreenRules.Hats = {
	Pombo = { Scale = 0.52, At = { 0, 1.385, -0.32 }, Tilt = 18 },
	Caranguejo = { Scale = 0.6, At = { 0, 0.65, 0.125 }, Tilt = 8 },
	Cachorro = { Scale = 0.74, At = { 0, 1.855, -0.395 }, Tilt = 14 },
	Gato = { Scale = 0.5, At = { 0, 1.44, -0.42 }, Tilt = 12 },
}

-- o que faz o cartão e o aviso esperarem: as telas cheias, o tutorial, um roubo ou fuga acontecendo, segurar um botão, morrer e a corrida
NatalScreenRules.Blocks = {
	"Title", "Cinema", "Comic", "Museum", "Tutorial", "Chased", "Knocked", "Alarm", "Carrying", "Hidden", "Holding", "Dead", "Racing",
}

local ICON: { [string]: string } = { Money = "malote", Smoke = "fumaca", Banana = "casca_banana", Parts = "pecas", Cookie = "biscoito_ouro" }
local DECODER: { [string]: string } = { Comum = "decod_comum", Raro = "decod_raro", Epico = "decod_epico" }

export type Item = { Kind: string, Amount: number, Id: string?, Icon: string }

function NatalScreenRules.Group(name: string): number?
	return tonumber(string.match(name, "^Luz([123])_"))
end

function NatalScreenRules.Lit(t: number, less: boolean): number
	return if less then 0 else math.floor(t / NatalScreenRules.Step) % 3 + 1
end

function NatalScreenRules.Bright(lit: number, group: number): boolean
	return lit == 0 or lit == group
end

function NatalScreenRules.Sign(natal: any, now: number, over: number?): (string?, number?)
	if type(natal) ~= "table" or (over and now >= over) then
		return nil, nil
	end
	if natal.Ready == true then
		return "ready", nil
	end
	local nextAt = natal.NextAt
	if type(nextAt) ~= "number" or (over and nextAt >= over) then
		return "last", nil
	end
	if now >= nextAt then
		return "ready", nil -- virou o dia; o State novo do servidor confirma logo depois
	end
	return "wait", nextAt - now
end

function NatalScreenRules.Left(seconds: number): string
	local s = math.max(0, math.ceil(seconds))
	if s >= 3600 then
		return string.format("%dh %02dmin", s // 3600, s % 3600 // 60)
	end
	return string.format("%d:%02d", s // 60, s % 60)
end

function NatalScreenRules.Items(list: any): { Item }
	local out: { Item } = {}
	if type(list) ~= "table" then
		return out
	end
	for _, row in list do
		if type(row) == "table" and type(row.amount) == "number" and row.amount > 0 then
			local icon = if row.kind == "Decoder" then DECODER[row.id] else ICON[row.kind]
			if icon then
				table.insert(out, { Kind = row.kind, Amount = row.amount, Id = row.id, Icon = icon })
			end
		end
	end
	return out
end

function NatalScreenRules.Free(busy: { [string]: boolean }): boolean
	for _, key in NatalScreenRules.Blocks do
		if busy[key] then
			return false
		end
	end
	return true
end

function NatalScreenRules.Rested(left: { [string]: number }, now: number, apart: number, mine: string?): boolean
	for name, at in left do
		if name ~= mine and now - at < apart then
			return false
		end
	end
	return true
end

return NatalScreenRules
