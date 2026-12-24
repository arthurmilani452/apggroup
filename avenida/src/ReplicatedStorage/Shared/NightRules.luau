--[[
	NightRules: as contas do cofre da noite (Config.NightVault), sem Roblox (o Lune testa). Quem decide e paga é o servidor (Game/NightVault).
	Com a pessoa fora, o cofre da base enche até o limite da casa (Formulas.OfflineVault) e para. O tempo que sobra DEPOIS disso junta num
	cofre à parte, bem mais devagar (Share da renda da máquina), por até Hours horas: uma noite inteira = Hours × 60 × Share minutos da
	máquina que a pessoa tem.
	  NightRules.Full(spec, renda)                                      - quanto vale uma noite inteira
	  NightRules.Seconds(spec, cofre, limite, renda, vistoEm, agora)    - os segundos que contam (0 = não valeu a pena, ou relógio estranho)
	  NightRules.Add(spec, noite, segundos, renda)                      - soma a ausência no que já esperava ({ Money, Away })
	  NightRules.Take(noite)                                            - quanto dá para pegar agora (dólares inteiros)
	  NightRules.Clock(segundos)                                        - "7h 40min" para a tela
	Nada aqui tira dinheiro: o que já esperava nunca diminui, e a soma nunca passa de uma noite inteira.
]]

local NightRules = {}

export type Night = { Money: number, Away: number }
export type Spec = { Hours: number, Share: number, MinMinutes: number }

-- um número de verdade e positivo; o resto (nil, texto, NaN, infinito, negativo) vale 0
local function clean(value: any): number
	return if type(value) == "number" and value == value and value > 0 and value < math.huge then value else 0
end

function NightRules.Full(spec: Spec, income: any): number
	return math.floor(clean(income) * spec.Share * spec.Hours * 3600)
end

-- vault = o cofre como ficou quando a pessoa saiu (antes de encher na volta)
function NightRules.Seconds(spec: Spec, vault: any, cap: any, income: any, lastSeen: any, now: any): number
	local rate, seen, clock = clean(income), clean(lastSeen), clean(now)
	if rate == 0 or seen == 0 or clock <= seen then
		return 0 -- nunca saiu, sem máquina, ou o relógio andou para trás
	end
	local fill = math.max(0, clean(cap) - clean(vault)) / rate -- este tempo já foi pago no cofre da base
	local left = math.min(spec.Hours * 3600, clock - seen - fill)
	return if left >= spec.MinMinutes * 60 then left else 0
end

function NightRules.Add(spec: Spec, night: any, seconds: number, income: any): Night
	local old = if type(night) == "table" then night else {}
	local money, away = clean(old.Money), clean(old.Away)
	local more = clean(seconds)
	if more == 0 then
		return { Money = money, Away = math.min(away, spec.Hours * 3600) }
	end
	local full = NightRules.Full(spec, income)
	return {
		Money = math.max(money, math.min(full, money + math.floor(clean(income) * spec.Share * more))),
		Away = math.min(spec.Hours * 3600, away + more),
	}
end

function NightRules.Take(night: any): number
	return if type(night) == "table" then math.floor(clean(night.Money)) else 0
end

function NightRules.Clock(seconds: any): string
	local minutes = math.floor(clean(seconds) / 60 + 0.5)
	local hours = minutes // 60
	if hours == 0 then
		return minutes .. "min"
	end
	return if minutes % 60 == 0 then hours .. "h" else string.format("%dh %02dmin", hours, minutes % 60)
end

return NightRules
