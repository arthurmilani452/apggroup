--[[
	NatalRules (ModuleScript em ReplicatedStorage > Shared)
	O Natal: as contas, sem serviços do Roblox (o Lune testa: natal_spec). cfg = Config.Natal; now = segundos Unix (os.time()).
	  NatalRules.Active(cfg, now)                 -> o evento está ligado? cfg.Test == true, ou From <= now < Until
	  NatalRules.Day(cfg, now)                    -> o número do dia no fuso do cfg.UtcOffset (vira à meia-noite de Brasília)
	  NatalRules.CanClaim(cfg, state, now)        -> (pode, motivo?): NATAL_OVER fora do período; NATAL_TODAY se o dia de agora não
	                                                 é MAIOR que o salvo (o relógio que volta nunca dá outro presente)
	  NatalRules.Gift(cfg, count, income)         -> { Number, Money, Smoke, Banana, Parts, Decoder? } do próximo presente de quem
	                                                 já pegou count (a roda do cfg.Gifts recomeça; o número segue). O dinheiro é
	                                                 cfg.FarmSeconds de renda da farm do jogador vezes o Money da linha
	  NatalRules.Apply(cfg, config, data, now, income) -> o presente dado, ou nil: marca o dia e soma TUDO no save de uma vez, sem
	                                                 esperar nada no meio (dois pedidos juntos: só o primeiro paga). A ferramenta
	                                                 que não cabe na mochila (config.Escape.<X>.Max) vira dinheiro pelo preço dela
	  NatalRules.Items(gift)                      -> a lista da tela: { { kind = "Money"|"Smoke"|"Banana"|"Parts"|"Decoder",
	                                                 amount, id? } ... } (id: qual decodificador)
	  NatalRules.NextAt(cfg, now)                 -> a próxima meia-noite (segundos Unix), ou nil se o evento acaba antes
	  NatalRules.State(cfg, state, now)           -> { Count, Ready, NextAt? } do State, ou nil fora do período
	  NatalRules.SnowColor(modelo, rótulo, hex)   -> a cor com neve ("RRGGBB"), ou nil: só o que está na lista SNOW, aqui embaixo
	state = data.Natal = { Day = dia do último presente, Count = quantos já pegou }; ausente ou estragado conta como nunca.
]]

local LevelRules = require(script.Parent.LevelRules)
local PurchaseRules = require(script.Parent.PurchaseRules)

local NatalRules = {}

export type Gift = { Number: number, Money: number, Smoke: number, Banana: number, Parts: number, Decoder: string? }
export type Item = { kind: string, amount: number, id: string? }

local DAY = 86400
local TOOLS = { "Smoke", "Banana" }

local function finite(n: any): boolean
	return type(n) == "number" and n == n and math.abs(n) ~= math.huge
end

local function field(state: any, key: string): number
	local value = type(state) == "table" and state[key]
	return if finite(value) then value :: number else 0
end

---------------------------------------------------------------------
-- O período e o dia
---------------------------------------------------------------------

function NatalRules.Active(cfg: any, now: number): boolean
	if type(cfg) ~= "table" then
		return false
	end
	return cfg.Test == true or (now >= cfg.From and now < cfg.Until)
end

function NatalRules.Day(cfg: any, now: number): number
	return (now + cfg.UtcOffset * 3600) // DAY
end

function NatalRules.NextAt(cfg: any, now: number): number?
	local at = (NatalRules.Day(cfg, now) + 1) * DAY - cfg.UtcOffset * 3600
	return if NatalRules.Active(cfg, at) then at else nil
end

function NatalRules.CanClaim(cfg: any, state: any, now: number): (boolean, string?)
	if not NatalRules.Active(cfg, now) then
		return false, "NATAL_OVER"
	end
	if NatalRules.Day(cfg, now) <= field(state, "Day") then
		return false, "NATAL_TODAY"
	end
	return true, nil
end

function NatalRules.State(cfg: any, state: any, now: number): { Count: number, Ready: boolean, NextAt: number? }?
	if not NatalRules.Active(cfg, now) then
		return nil
	end
	return { Count = field(state, "Count"), Ready = (NatalRules.CanClaim(cfg, state, now)), NextAt = NatalRules.NextAt(cfg, now) }
end

---------------------------------------------------------------------
-- O presente
---------------------------------------------------------------------

function NatalRules.Gift(cfg: any, count: number, income: number): Gift
	local row = cfg.Gifts[count % #cfg.Gifts + 1]
	local farm = if finite(income) then cfg.FarmSeconds * income else 0
	return {
		Number = count + 1,
		Money = math.floor((row.Money or 0) * farm + 0.5),
		Smoke = row.Smoke or 0,
		Banana = row.Banana or 0,
		Parts = row.Parts or 0,
		Decoder = row.Decoder,
	}
end

function NatalRules.Apply(cfg: any, config: any, data: any, now: number, income: number): Gift?
	if not NatalRules.CanClaim(cfg, data.Natal, now) then
		return nil
	end
	local gift: any = NatalRules.Gift(cfg, field(data.Natal, "Count"), income)
	-- primeiro as contas; o save só muda depois, de uma vez
	local tools = {}
	for _, id in TOOLS do
		local have = PurchaseRules.EscapeCount(data, id)
		local fits = math.clamp(gift[id], 0, math.max(0, config.Escape[id].Max - have))
		gift.Money += (gift[id] - fits) * LevelRules.Price(config.Escape[id].Price, LevelRules.Level(data))
		gift[id] = fits
		tools[id] = have + fits
	end
	data.Natal = { Day = NatalRules.Day(cfg, now), Count = gift.Number }
	data.Wallet = math.max(0, field(data, "Wallet") + gift.Money)
	data.Parts = field(data, "Parts") + gift.Parts
	if type(data.Escape) ~= "table" then
		data.Escape = { Smoke = 0, Banana = 0, Skate = false }
	end
	for id, count in tools do
		data.Escape[id] = count
	end
	if gift.Decoder then
		if type(data.Decoders) ~= "table" then
			data.Decoders = {}
		end
		data.Decoders[gift.Decoder] = field(data.Decoders, gift.Decoder) + 1
	end
	return gift
end

function NatalRules.Items(gift: Gift): { Item }
	local list: { Item } = {}
	for _, kind in { "Money", "Smoke", "Banana", "Parts" } do
		local amount = (gift :: any)[kind]
		if amount > 0 then
			table.insert(list, { kind = kind, amount = amount })
		end
	end
	if gift.Decoder then
		table.insert(list, { kind = "Decoder", amount = 1, id = gift.Decoder })
	end
	return list
end

---------------------------------------------------------------------
-- A neve
---------------------------------------------------------------------

local WHITE = { 0xF2, 0xF7, 0xFF }

-- Quanto de neve cada cor de um modelo recebe (0 = nada, 1 = toda branca), por modelo e rótulo (o começo do nome da peça no
-- art/blender/out/models.json). Só o que está ao ar livre e onde a neve para de verdade: a folha de cima (clara) quase branca, a de
-- baixo (escura) quase verde; telhado e chaminé. Rótulo com uma tabela: a neve muda pela cor (a árvore com um rótulo só).
-- O que não está aqui fica como é: tronco, parede, vaso, flor, porta e vidro; os itens, as armas, os móveis e os interiores; os
-- bichos e as fardas; o que é da Praia e do Deserto (palmeira, cacto, palha, laje de barro; o plano, N3) e os prédios de neon.
local LEAF = { FolhaClara = 0.82, Folha = 0.5, FolhaEscura = 0.16 }
local LOW = { FolhaClara = 0.7, Folha = 0.4, FolhaEscura = 0.12 } -- planta baixa, no meio das flores
local HOUSE = { Telhado = 0.86, Chamine = 0, ChamineTopo = 0.9, Arbusto = 0.5 }
local PLAYER_HOUSE = { Telhado = 0.86, Telha = 0.74, Onda = 0.74, Ridge = 0.92, Arbusto = 0.5 } -- Onda: o zinco do barraco

local SNOW: { [string]: { [string]: any } } = {
	ArvoreRedonda = { Leaves = { ["76CA4E"] = 0.82, ["54B644"] = 0.5, ["328E3A"] = 0.16 } },
	Pinheiro = { Pine = { ["5CBA62"] = 0.85, ["329656"] = 0.5, ["1E764C"] = 0.14 } },
	ArvoreAlta = LEAF,
	ArvoreFlorida = { CopaClara = 0.75, Copa = 0.4, CopaEscura = 0.12, Folha = 0.5, FolhaEscura = 0.16 },
	Arbusto1 = LEAF, Arbusto2 = LEAF, Arbusto3 = LEAF, ArbustoEsconde = LEAF,
	CercaViva = LEAF, ArcoCercaViva = LEAF, TopiariaBola = LEAF, TopiariaTorre = LEAF,
	SebeReta = LEAF, SebeLonga = LEAF, SebeFalsa = LEAF, SebeQuina = LEAF, SebeArco = LEAF, PodaPombo = LEAF, PodaGato = LEAF, PodaCapivara = LEAF, CanteiroNobre = LOW,
	Canteiro = LOW, CanteiroPraca = LOW, Flores = LOW, TufoFlores = LOW, Vaso = LOW,
	CasinhaBairro1 = HOUSE, CasinhaBairro2 = HOUSE, CasinhaBairro3 = HOUSE,
	Mansao = { Telhado = 0.86 },
	Casa1 = PLAYER_HOUSE, Casa2 = PLAYER_HOUSE, Casa3 = PLAYER_HOUSE, Casa4 = PLAYER_HOUSE,
	TorreRelogio = { Telhado = 0.86 },
	PredioFinanceiro1 = { Telhado = 0.86 }, PredioFinanceiro2 = { Telhado = 0.86 },
	Morro = { GrassHigh = 0.8, Grass = 0.62, GrassLow = 0.34, Bush = 0.5 },
	FachadaPastelaria = { Telhado = 0.86, Arbusto = 0.5 }, FachadaJoalheria = { Telhado = 0.86, Topiario = 0.5 },
}

NatalRules.Snow = SNOW -- só para os testes conferirem com o models.json

function NatalRules.SnowColor(modelName: string, label: string, hex: string): string?
	local model = SNOW[modelName]
	local much = model and model[label]
	local key = if type(hex) == "string" then string.upper(hex) else ""
	if type(much) == "table" then
		much = much[key]
	end
	local base = if string.match(key, "^%x%x%x%x%x%x$") then tonumber(key, 16) else nil
	if type(much) ~= "number" or much <= 0 or not base then
		return nil
	end
	local rgb = { base // 65536, base // 256 % 256, base % 256 }
	for i, value in rgb do
		rgb[i] = math.floor(value + (WHITE[i] - value) * much + 0.5)
	end
	return string.format("%02X%02X%02X", rgb[1], rgb[2], rgb[3])
end

return NatalRules
