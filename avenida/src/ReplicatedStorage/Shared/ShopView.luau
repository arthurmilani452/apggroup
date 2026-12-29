--[[
	ShopView (ModuleScript em ReplicatedStorage > Shared)
	O que o Ferro-Velho escreve na tela, sem serviços do Roblox (testado no Lune). As regras de compra são as do PurchaseRules: aqui só
	se escolhe o texto. `snap` é o State que o servidor manda (Economy.Snapshot).
	  ShopView.Button(snap, tipo, id)       - o botão principal: { Ok, Kind, Key, Args, Money, Parts, Note }
	                                          Kind = o que pedir ao servidor (a arma que o jogador já tem vira "Star")
	                                          Note = a segunda coisa que falta ("SHOP_NOTE_BLUEPRINT"), quando o botão já fala de outra
	                                          Ore = o texto do minério de que o botão fala ("ORE_Pedra"), quando fala de um degrau
	  ShopView.Ladder(snap, id)             - os oito degraus da arma: { { Star, Ore, State } }. State: "own" (já subiu), "next" (o próximo, à venda), "later" (à venda
	                                          depois dele) e "shut" (o minério que o jogo ainda não abriu)
	  ShopView.Tone(degrau)                 - a cor do minério: o corpo, a clara e a escura (hexadecimal)
	  ShopView.Compare(snap, emUso, id)     - dano, alcance e espera: a arma em uso contra esta (com a estrela que a compra dá)
	  ShopView.Best(snap)                   - a melhor arma que o jogador tem (a "em uso" quando não há nenhuma na mão)
	  ShopView.First(snap)                  - a arma em que a loja abre: a primeira que ele ainda não tem
	  ShopView.Weapons()                    - os ids à venda, em ordem
	  ShopView.WeaponIcons                  - o desenho de cada arma (nome do arquivo de avenida/art/icons, chave do AssetIds)
]]
local Config = require(script.Parent.Config)
local Formulas = require(script.Parent.Formulas)
local PurchaseRules = require(script.Parent.PurchaseRules)

local ShopView = {}

ShopView.WeaponIcons = {
	Soco = "soco",
	Chinelo = "chinelo",
	TacoMadeira = "taco_madeira",
	PeDeCabra = "pe_de_cabra",
	Estilingue = "estilingue",
	TacoAluminio = "taco_aluminio",
	Pistola = "pistola",
	LancaRede = "lanca_rede",
	EscopetaEspuma = "escopeta_espuma",
	BazucaGrana = "bazuca_grana",
}

export type Button = { Ok: boolean, Kind: string, Key: string, Args: { [string]: any }, Money: number, Parts: number, Note: string?, Ore: string? }
export type Step = { Star: number, Ore: string, State: string }
export type Row = { Key: string, Now: number, New: number, FillNow: number, FillNew: number, Better: number }

local function starOf(snap: any, id: string): number
	local star = snap.Weapons and snap.Weapons[id]
	return if type(star) == "number" then star else 0
end

function ShopView.Weapons(): { string }
	local ids = {}
	for id, def in Config.Weapons do
		if def.Enabled then
			table.insert(ids, id)
		end
	end
	table.sort(ids, function(a, b)
		return Config.Weapons[a].Index < Config.Weapons[b].Index
	end)
	return ids
end

function ShopView.Button(snap: any, kind: string, id: string): Button
	if kind == "Weapon" and starOf(snap, id) > 0 then
		kind = "Star"
	end
	local ok, _, reason = PurchaseRules.Validate(snap, kind, id)
	local view: Button = { Ok = ok, Kind = kind, Key = "", Args = {}, Money = 0, Parts = 0, Note = nil }
	local star = if kind == "Star" then starOf(snap, id) + 1 else 0
	if star > 0 and star <= Formulas.Stars() then
		view.Ore = "ORE_" .. Formulas.StarOre(star).Id
	end
	if reason == "MAX_LEVEL" and view.Ore then
		view.Key = "SHOP_BTN_ORE" -- há mais um degrau, mas o minério dele ainda não abriu
		return view
	elseif reason == "MAX_LEVEL" or reason == "ESCAPE_MAX" then
		view.Key = "SHOP_BTN_MAX"
		return view
	elseif reason == "ESCAPE_OWNED" then
		view.Key = "SHOP_YOURS"
		return view
	elseif reason == "NOT_FOR_SALE" or reason == "DISABLED" then
		view.Key = "SHOP_ONLY_HEIST"
		return view
	end
	if kind == "Star" then
		view.Money, view.Parts = Formulas.StarCost(id, star)
	else
		local def = if kind == "Weapon" then Config.Weapons[id] elseif kind == "Piston" then Config.Pistons[id] elseif kind == "Escape" then Config.Escape[id] else Config.Decoders[id]
		view.Money = def.Price
	end
	if ok then
		view.Key = if kind == "Star" then "SHOP_BTN_STAR" else "SHOP_BTN_BUY"
		return view
	end
	local money = view.Money - (snap.Wallet or 0)
	local parts = view.Parts - (snap.Parts or 0)
	if money > 0 then
		view.Key, view.Args = "SHOP_BTN_MONEY", { amount = money }
	elseif parts > 0 then
		view.Key, view.Args = if parts == 1 then "SHOP_BTN_PART" else "SHOP_BTN_PARTS", { n = parts }
	else
		view.Key = "SHOP_BTN_BLUEPRINT"
	end
	-- o Validate avisa da Planta antes do dinheiro; se faltam as duas, o botão fala do dinheiro e a linha ao lado fala da Planta
	if reason == "NEED_BLUEPRINT" and view.Key ~= "SHOP_BTN_BLUEPRINT" then
		view.Note = "SHOP_NOTE_BLUEPRINT"
	end
	return view
end

-- o maior de cada número entre as armas à venda, para o tamanho das barras
local top = { Damage = 0, Range = 0, Cooldown = 0 }
for id, def in Config.Weapons do
	if def.Enabled then
		top.Damage = math.max(top.Damage, Formulas.WeaponDamage(id, Formulas.Stars()))
		top.Range = math.max(top.Range, def.Range)
		top.Cooldown = math.max(top.Cooldown, def.Cooldown)
	end
end

-- raiz: as armas fracas (dano 5, alcance 5) ainda aparecem ao lado das fortes (52 e 100)
local function fill(value: number, max: number): number
	return math.sqrt(value / max)
end

local function row(key: string, now: number, new: number, max: number, lessIsBetter: boolean?): Row
	local better = if new == now then 0 elseif (new > now) ~= (lessIsBetter == true) then 1 else -1
	return { Key = key, Now = now, New = new, FillNow = fill(now, max), FillNew = fill(new, max), Better = better }
end

-- devolve as linhas e a estrela mostrada
function ShopView.Compare(snap: any, using: string, id: string): ({ Row }, number)
	local a, b = Config.Weapons[using], Config.Weapons[id]
	local star = starOf(snap, id)
	local shown = math.max(star, math.min(star + 1, Formulas.TopStar()))
	return {
		row("SHOP_ROW_DAMAGE", Formulas.WeaponDamage(using, math.max(starOf(snap, using), 1)), Formulas.WeaponDamage(id, shown), top.Damage),
		row("SHOP_ROW_RANGE", a.Range, b.Range, top.Range),
		row("SHOP_ROW_WAIT", Formulas.WeaponWait(using, math.max(starOf(snap, using), 1)), Formulas.WeaponWait(id, shown), top.Cooldown, true),
	}, shown
end

function ShopView.Ladder(snap: any, id: string): { Step }
	local star, sale = starOf(snap, id), Formulas.TopStar()
	local list: { Step } = {}
	for i = 1, Formulas.Stars() do
		list[i] = { Star = i, Ore = "ORE_" .. Formulas.StarOre(i).Id, State = if i <= star then "own" elseif i > sale then "shut" elseif i == star + 1 then "next" else "later" }
	end
	return list
end

function ShopView.Tone(star: number): { string }
	local out = {}
	for i, c in Formulas.StarOre(star).Tone do
		out[i] = string.format("#%02X%02X%02X", c[1], c[2], c[3])
	end
	return out
end

function ShopView.Best(snap: any): string
	local best = "Soco"
	for _, id in ShopView.Weapons() do
		if starOf(snap, id) > 0 then
			best = id
		end
	end
	return best
end

function ShopView.First(snap: any): string
	for _, id in ShopView.Weapons() do
		if starOf(snap, id) == 0 then
			return id
		end
	end
	return ShopView.Best(snap)
end

return ShopView
