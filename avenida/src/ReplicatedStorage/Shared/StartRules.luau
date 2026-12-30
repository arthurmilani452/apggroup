--[[
	StartRules (ModuleScript em ReplicatedStorage > Shared): o começo de quem é novo (Config.Start), sem serviços do Roblox (testado no Lune).
	O servidor (Game/Newcomer) e a tela (StarterPlayerScripts/StartTrail) usam as mesmas contas: as notas ficam no mesmo lugar para os dois.
	`data` é o save; `mask` é o data.Trail, um bit por nota que ele já pegou; pontos são { X, Z } no chão.
	  StartRules.Fresh(data)                 - ainda não fez a primeira entrega?
	  StartRules.Speed(base, data)           - a velocidade: a do começo, se for maior que a dele
	  StartRules.Born()                      - onde ele nasce, dentro da loja do tutorial: { X, Z } e para que lado do Z ele olha (1 ou -1)
	  StartRules.Gift(data)                  - a primeira entrega dá um nível da base de presente a este save?
	  StartRules.Homeward(data)              - roubou o caixa e ainda não chegou em casa? (é quando as notas aparecem)
	  StartRules.Notes(data)                 - ainda há notas no chão para ele?
	  StartRules.Trail(de, até)              - onde fica cada nota, da loja até a casa: em cobra em volta do caminho das setas do tutorial (RouteRules)
	  StartRules.Sweep(notas, mask, a, b, r) - as que faltam a até r studs do trecho de a até b (os índices)
	  StartRules.Near(notas, mask, p)        - a distância até a mais perto das que faltam (nil = nenhuma)
	  StartRules.Has / Add(mask, i)          - já pegou a i? / a marca com a i
	  StartRules.Left(mask) / Full()         - quantas faltam / a marca de quem pegou todas
	  StartRules.Rest(mask)                  - quanto valem as que faltam: a primeira entrega paga também essas
	  StartRules.Grow(i, t)                  - o tamanho da nota i, t segundos depois de a trilha acender (0 a 1, com um pulinho)
	  StartRules.Pitch(n)                    - o tom do som da n-ésima nota
	  StartRules.FirstRob(passo, ação, loja) - é o caixa do primeiro roubo da vida dela? (o passo é o atributo Tutorial; a ação, o ActionKey do botão). Nele um
	                                           toque basta: o botão enche sozinho enquanto ela estiver perto (StarterPlayerScripts/PromptUI)
	  StartRules.Armed(data)                 - já tem alguma arma além do soco? (o último passo do tutorial)
	O guia (a pílula e as setas do TutorialUI). Só aponta: os passos e o que cada um pede são do Game/Tutorial.
	  StartRules.Guide(x, memória)           - para onde ir agora: { Goal, Text, Icon, Button? }, ou nil fora do tutorial. Goal = a loja, "Base",
	                                           "JunkShop", "Vault" (o cofre da casa) ou "Loot" (a vitrine da loja); Button = a seta é a do botão da
	                                           Base. x = { Step, Carrying, Wallet, Vault, Home = em casa, Away = na avenida, Delivered, Item = há
	                                           item na vitrine }; memória = uma tabela vazia que quem chama guarda
	  StartRules.Item(itens)                 - o lugar do item da vitrine que vale mais, dos que se pega sem tranca. itens = { { Slot, Rarity } }
	  StartRules.Tell(s, passo, naRua)       - s segundos depois da primeira entrega: é hora do aviso de que o turbo acabou? (só na rua)
]]
local Config = require(script.Parent.Config)
local Formulas = require(script.Parent.Formulas)
local LevelRules = require(script.Parent.LevelRules)
local RouteRules = require(script.Parent.RouteRules)

export type Point = RouteRules.Point

local StartRules = {}

local C, T = Config.Start, Config.Tutorial
local doors = RouteRules.AllDoors()
local FULL = 2 ^ C.Notes - 1

function StartRules.Fresh(data: any): boolean
	if type(data) ~= "table" then
		return false
	end
	local delivered = if type(data.Stats) == "table" then tonumber(data.Stats.Delivered) or 0 else 0
	return delivered <= 0 and (tonumber(data.Tutorial) or 0) <= C.Steps
end

-- (sem o passo ainda, não: o save não chegou)
function StartRules.FirstRob(step: any, action: any, shop: any): boolean
	return type(step) == "number" and step < C.NoteStep and action == "PROMPT_ROB" and shop == T.TargetShop
end

-- o último passo (comprar o Chinelo): qualquer arma serve, e da entrega Config.Tutorial.Enough em diante ele se dá por feito. Quem pulava o Chinelo
-- ficava no tutorial para sempre: sem a polícia atrás, e sem as missões, o carro-forte e a corrida
function StartRules.Armed(data: any): boolean
	if type(data) ~= "table" then
		return false
	end
	if type(data.Weapons) == "table" then
		for id in data.Weapons do
			local def = Config.Weapons[id]
			if def and def.Price > 0 then
				return true
			end
		end
	end
	return type(data.Stats) == "table" and (tonumber(data.Stats.Delivered) or 0) >= Config.Tutorial.Enough
end

-- o turbo é para fugir com o malote. Antes do primeiro roubo ele anda no passo de sempre: nasce ao lado do caixa, e a 147 km/h um esbarrão no analógico
-- já o levava para longe do botão
function StartRules.Speed(base: number, data: any): number
	return if StartRules.Homeward(data) then math.max(base, C.Speed) else base
end

-- só na rua: é andando nela que se sente a falta do turbo, e em casa há sempre outra ordem na tela (a máquina, o cofre, a cena da porta).
-- Quem foi para a rua sem comprar a máquina espera até EndWait
function StartRules.Tell(since: number, step: number, street: boolean): boolean
	return street and since >= (if step >= T.Steps then C.EndDelay else C.EndWait)
end

---------------------------------------------------------------------
-- O guia
---------------------------------------------------------------------

export type Guide = { Goal: string, Text: string, Icon: string, Button: boolean?, Step: number? } -- Step: quem chama anota de que passo ela é

local ICONS = { [T.TargetShop] = "pastelaria", Base = "casa", JunkShop = "chinelo", Vault = "cofre", Loot = "vitrine" }
local PRICE = { [4] = Formulas.FarmCost(T.FarmLevel), [5] = Config.Weapons[T.WeaponId].Price } -- o que cada passo de compra pede

local function lead(goal: string, text: string, button: boolean?): Guide
	return { Goal = goal, Text = text, Icon = ICONS[goal], Button = button }
end

function StartRules.Guide(x: any, memory: { Full: boolean? }): Guide?
	local step, shop = x.Step, T.TargetShop
	if step < 1 or step > T.Steps then
		return nil
	elseif x.Carrying then
		return lead("Base", "TUT_3")
	elseif step <= 3 then
		return lead(shop, if step == 1 then "TUT_1" else "TUT_2") -- no 3 sem o malote: ele se perdeu no caminho
	end
	-- o cofre da casa enche sozinho. Quem chega em casa e o acha valendo um roubo vai a ele primeiro; esvaziou, só depois de outra volta na rua
	local worth = Config.Shops[shop].Money
	if not x.Home then
		memory.Full = true
	elseif x.Vault < worth then
		memory.Full = false
	end
	local need = PRICE[step]
	if x.Wallet >= need then
		return if step == 4 then lead("Base", "TUT_4", x.Home) else lead("JunkShop", "TUT_5")
	elseif (x.Wallet + x.Vault >= need and not x.Away) or (step == 5 and x.Home and x.Vault >= worth and memory.Full ~= false) then
		return lead("Vault", "TUT_VAULT")
	end
	-- a segunda volta não repete a primeira: vai à vitrine
	return if x.Item and x.Delivered <= 1 then lead("Loot", "TUT_LOOT") else lead(shop, "TUT_ROB")
end

function StartRules.Item(items: { { Slot: number, Rarity: string } }): number?
	local best: number?, most = nil, 0
	for _, item in items do
		local value = if item.Rarity == "Lendario" then 0 else Config.Loot.Value[item.Rarity] or 0
		if value > most or (value == most and best and item.Slot < best) then
			best, most = item.Slot, value
		end
	end
	return best
end

---------------------------------------------------------------------
-- As notas
---------------------------------------------------------------------

function StartRules.Full(): number
	return FULL
end

local function clean(mask: any): number
	local n = math.floor(tonumber(mask) or 0)
	return if n >= 0 and n <= FULL then n else 0
end

function StartRules.Has(mask: any, i: number): boolean
	return bit32.btest(clean(mask), 2 ^ (i - 1))
end

function StartRules.Add(mask: any, i: number): number
	return if i >= 1 and i <= C.Notes then bit32.bor(clean(mask), 2 ^ (i - 1)) else clean(mask)
end

function StartRules.Left(mask: any): number
	local left = 0
	for i = 1, C.Notes do
		if not StartRules.Has(mask, i) then
			left += 1
		end
	end
	return left
end

-- passar longe de uma nota não pode custar a primeira arma: chegou em casa, as que ficaram no chão são dele
function StartRules.Rest(mask: any): number
	return StartRules.Left(mask) * C.Value
end

function StartRules.Homeward(data: any): boolean
	return StartRules.Fresh(data) and (tonumber(data.Tutorial) or 0) == C.NoteStep
end

function StartRules.Notes(data: any): boolean
	return StartRules.Homeward(data) and clean(data.Trail) ~= FULL
end

function StartRules.Born(): (Point, number)
	local shop, R = Config.Shops[T.TargetShop], Config.Route
	return { X = shop.Start + R.ShopX, Z = shop.Side * (R.ShopZ - C.Born.Back) }, shop.Side
end

-- só quem ainda está no primeiro nível: quem já comprou o segundo não perde nada, e ninguém ganha duas vezes
function StartRules.Gift(data: any): boolean
	return type(data) == "table" and LevelRules.Level(data) < T.FarmLevel
end

function StartRules.Trail(from: Point, to: Point): { Point }
	local path = RouteRules.Path(from, to, doors)
	local gap = (RouteRules.Length(path) - C.First - C.Last) / (C.Notes - 1)
	local out = {}
	for i = 1, C.Notes do
		local d = C.First + (i - 1) * gap
		local x, z, ux, uz = RouteRules.At(path, d)
		if not (x and z and ux and uz) then
			out[i] = { X = to.X, Z = to.Z }
			continue
		end
		-- à direita, no meio, à esquerda, no meio... só onde o caminho é reto: nas curvas e na porta da loja, pelo meio
		local side = if i < C.Notes - 1 then C.Sway * math.sin(i * math.pi / 2) else 0
		for _, near in { d - gap / 2, d + gap / 2 } do
			local _, _, vx, vz = RouteRules.At(path, near)
			if not (vx and vz) or ux * vx + uz * vz < 0.985 then -- mais de 10 graus: é curva (a boca da avenida tem 11)
				side = 0
			end
		end
		out[i] = { X = x - uz * side, Z = z + ux * side }
	end
	return out
end

-- a distância de p até o trecho a-b, no chão
local function apart(p: Point, a: Point, b: Point): number
	local dx, dz = b.X - a.X, b.Z - a.Z
	local long = dx * dx + dz * dz
	local k = if long > 0 then math.clamp(((p.X - a.X) * dx + (p.Z - a.Z) * dz) / long, 0, 1) else 0
	return math.sqrt((p.X - a.X - dx * k) ^ 2 + (p.Z - a.Z - dz * k) ^ 2)
end

function StartRules.Sweep(trail: { Point }, mask: any, a: Point, b: Point, reach: number): { number }
	local out = {}
	for i, p in trail do
		if not StartRules.Has(mask, i) and apart(p, a, b) <= reach then
			table.insert(out, i)
		end
	end
	return out
end

function StartRules.Near(trail: { Point }, mask: any, at: Point): number?
	local best: number? = nil
	for i, p in trail do
		if not StartRules.Has(mask, i) then
			local d = apart(p, at, at)
			best = if best then math.min(best, d) else d
		end
	end
	return best
end

---------------------------------------------------------------------
-- A cara
---------------------------------------------------------------------

function StartRules.Grow(i: number, t: number): number
	local k = math.clamp((t - (i - 1) * C.Look.Wave) / C.Look.Pop, 0, 1)
	-- passa um pouco do tamanho e volta (a mola "Back" do Roblox)
	local back = k - 1
	return if k <= 0 then 0 else 1 + 2.7 * back ^ 3 + 1.7 * back ^ 2
end

function StartRules.Pitch(n: number): number
	local k = if C.Notes > 1 then math.clamp((n - 1) / (C.Notes - 1), 0, 1) else 0
	return C.Pitch.From + (C.Pitch.To - C.Pitch.From) * k
end

return StartRules
