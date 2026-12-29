--[[
	Loot: os itens das vitrines das lojas, roubáveis por raridade (parte D, Task 4; as contas no Shared/LootRules).
	- Cada LootItem (Workspace.Shops.<Loja>.LootItems, um por lugar do Shared/LootSpots, e o mesmo em Workspace.SmallShops, com o
	  Shared/SmallLootSpots) ganha um ProximityPrompt (na peça
	  fantasma Anchor) com HoldDuration = Config.Loot.Hold[raridade]; a ItemLight ganha a cor de Config.Loot.Glow[raridade].
	- Cada item sai uma vez por rodada, com estoque próprio (não gasta os roubos de caixa da loja, nem tem "Reabre" por jogador).
	  Pegar esconde o item (as peças e a luz) e marca Taken = true; na virada da rodada (ShopStock.OnRound) tudo volta, o
	  Lendário de cada loja é sorteado de novo (Config.Loot.LegendaryChance) e, se saiu, todo mundo é avisado.
	- O Lendário que não saiu fica escondido (Absent = true) e o servidor recusa pegar: o prompt na tela de alguém não vale.
	- O Lendário das lojas grandes não se segura: o prompt dele é o HACKEAR, um toque que abre o desafio das travas (Game/Hacker); quem
	  vence recebe o item por Loot.Vaults()[n].Deliver, a mesma entrega dos outros.
	- Segurar E liga o alarme da loja (Shops.StartAlarm) e o servidor confere de novo no Triggered, com a rodada daquele instante.
	  Quem pega leva o item como malote (Carry.Give, Kind = "loot"; valor = LootRules.Value(o Money da loja, raridade)).
	  O registro leva Slot e Round: a polícia que nocauteia quem leva o item o devolve (Loot.Restore), só na rodada dele.
	- Dourado e arco-íris (Config.Loot.Shine): na virada, cada item pode nascer com acabamento especial. O LootItem ganha o atributo Shine
	  ("Ouro" ou "ArcoIris") e a etiqueta Shine, que a tela veste (ShineFX) e mostra na rua (ShineStreet); vale mais, o malote leva o Shine
	  junto (até a entrega) e o arco-íris avisa o servidor inteiro. Devolvido pela polícia, ele volta como era.
	Atributos (o servidor escreve, a tela lê): em cada LootItem, Taken e Absent (a tela esconde o prompt: PromptFilter) e HeldBy
	(Task 8: o UserId de quem segura E, 0 = ninguém, como o do Register no Shops; a tela anima quem segura: RobberyFX). O HeldBy
	entra no começo do segurar e sai ao soltar o botão, no Triggered, ao sair do jogo ou, se o soltar se perder, Hold +
	Config.Robbery.HoldMargin s depois. Dois jogadores no mesmo item: o mais recente; quando ele solta, passa para outro que ainda
	segura.
]]

local CollectionService = game:GetService("CollectionService")
local Workspace = game:GetService("Workspace")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local LootRules = require(ReplicatedStorage.Shared.LootRules)
local LootSpots = require(ReplicatedStorage.Shared.LootSpots)
local ShineRules = require(ReplicatedStorage.Shared.ShineRules)
local ShopBook = require(ReplicatedStorage.Shared.ShopBook)
local SmallLootSpots = require(ReplicatedStorage.Shared.SmallLootSpots)
local StockRules = require(ReplicatedStorage.Shared.StockRules)
local Registry = require(script.Parent.Registry)

local Loot = {}

local SEED = Random.new():NextInteger(1, 2 ^ 31 - 1) -- o sorteio dos dourados muda de servidor para servidor: não dá para saber antes
local SPOTS = table.clone(LootSpots) -- os lugares das lojas e das lojinhas, juntos
table.move(SmallLootSpots, 1, #SmallLootSpots, #SPOTS + 1, SPOTS)

type Item = {
	model: Model,
	shopId: string,
	slot: number,
	rarity: string,
	name: string,
	host: BasePart,
	prompt: ProximityPrompt,
	hidden: boolean,
	originals: { [Instance]: number },
	vault: any, -- só o Lendário das lojas grandes: o que o Game/Hacker usa
}

local items: { Item } = {}
local state: LootRules.State? = nil
local held: { [Player]: { item: Item, beganAt: number, token: number, hold: number, released: boolean? } } = {} -- hold = quanto esta pessoa precisa segurar (s)
local nextToken = 0 -- muda a cada segurar: a guarda velha não solta o segurar novo

local function notify(player: Player, key: string, args: { [string]: any }?, kind: string?)
	if player.Parent and Registry.Remotes then
		Registry.Remotes.NotifyPlayer(player, key, args, kind)
	end
end

local function rootOf(player: Player): BasePart?
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") then
		return root
	end
	return nil
end

local function isKnocked(player: Player): boolean
	return player.Character ~= nil and player.Character:GetAttribute("Knocked") == true
end

---------------------------------------------------------------------
-- Esconder / mostrar o item (as peças, as luzes e o prompt)
---------------------------------------------------------------------

local function hidePart(item: Item, d: Instance)
	if d:IsA("BasePart") then
		if d ~= item.host and item.originals[d] == nil then
			item.originals[d] = d.Transparency
			d.Transparency = 1
		end
	elseif d:IsA("Light") then
		d.Enabled = false
	end
end

local function setHidden(item: Item, hide: boolean)
	item.hidden = hide
	item.prompt.Enabled = not hide
	if hide then
		for _, d in item.model:GetDescendants() do
			hidePart(item, d)
		end
	else
		for part, transparency in item.originals do
			if part.Parent then
				part.Transparency = transparency
			end
		end
		table.clear(item.originals)
		for _, d in item.model:GetDescendants() do
			if d:IsA("Light") then
				d.Enabled = true
			end
		end
	end
end

-- o acabamento especial: o atributo diz qual e a etiqueta acorda a tela (só os poucos que brilham, não os 40 itens do mapa)
local function dress(model: Model, shine: string?)
	model:SetAttribute("Shine", shine)
	if shine then
		CollectionService:AddTag(model, "Shine")
	else
		CollectionService:RemoveTag(model, "Shine")
	end
end

local function apply(item: Item, s: LootRules.State)
	local live = LootRules.IsLive(s, item.shopId, item.slot)
	dress(item.model, LootRules.Shine(s, item.shopId, item.slot))
	item.model:SetAttribute("Taken", s.Taken[item.shopId .. ":" .. item.slot] == true)
	item.model:SetAttribute("Absent", item.rarity == "Lendario" and s.Legendary[item.shopId] ~= true)
	setHidden(item, not live)
end

---------------------------------------------------------------------
-- A rodada
---------------------------------------------------------------------

local function stockIndex(): number
	local stock = Registry.ShopStock
	if stock then
		local ok, index = pcall(stock.Round)
		if ok and type(index) == "number" then
			return index
		end
	end
	return (StockRules.RoundAt(Workspace:GetServerTimeNow(), Config.ShopStock.Round))
end

-- Põe a rodada `index` na vitrine (se já está nela, nada muda). announce: avisa as lojas cujo Lendário saiu.
local function setRound(index: number, announce: boolean)
	if state and state.Index == index then
		return
	end
	local s = LootRules.New(index, SPOTS, SEED)
	state = s
	for _, item in items do
		apply(item, s)
	end
	if announce and Registry.Remotes then
		local shops = {}
		for shopId, rolled in s.Legendary do
			if rolled then
				table.insert(shops, shopId)
			end
		end
		table.sort(shops)
		for _, shopId in shops do
			Registry.Remotes.NotifyAll("LOOT_LEGENDARY", { shop = shopId }, "good")
		end
		for _, item in items do
			if LootRules.Shine(s, item.shopId, item.slot) == "ArcoIris" then
				Registry.Remotes.NotifyAll("LOOT_RAINBOW", { shop = item.shopId }, "good")
			end
		end
	end
end

-- o estado da rodada do instante: quem pega na virada, antes do ouvinte do ShopStock rodar, já vê a vitrine nova
local function current(): LootRules.State
	setRound(stockIndex(), true)
	return state :: LootRules.State
end

---------------------------------------------------------------------
-- Quem segura (HeldBy)
---------------------------------------------------------------------

-- o HeldBy do item deixa de ser `player`: passa para outro jogador que ainda segura este item ou volta a 0
local function unclaim(item: Item, player: Player)
	if item.model:GetAttribute("HeldBy") ~= player.UserId then
		return
	end
	local other: Player? = nil
	for p, h in held do
		if p ~= player and h.item == item and not h.released and p.Parent then
			other = p
			break
		end
	end
	local next = if other then held[other] else nil
	item.model:SetAttribute("HeldFor", if next then next.hold else nil)
	item.model:SetAttribute("HeldBy", if other then other.UserId else 0)
end

-- `player` começa a segurar E no item: guarda o começo (from = desde quando o dedo está no botão, ao alcance) e põe o UserId no HeldBy
local function claim(item: Item, player: Player, from: number)
	local old = held[player]
	if old and old.item ~= item then
		unclaim(old.item, player) -- o soltar do item anterior se perdeu
	end
	nextToken += 1
	local token = nextToken
	local hold = LootRules.Hold(item.rarity) * (if Registry.Shops then Registry.Shops.Times(player, item.shopId) else 1)
	held[player] = { item = item, beganAt = from, token = token, hold = hold }
	item.model:SetAttribute("HeldFor", hold)
	item.model:SetAttribute("HeldBy", player.UserId)
	-- guarda: se o soltar se perder, o HeldBy não fica preso (um Triggered depois disso já não vale: passou do Hold + HoldMargin)
	task.delay(hold + Config.Robbery.HoldMargin, function()
		local h = held[player]
		if h and h.token == token then
			held[player] = nil
			unclaim(item, player)
		end
	end)
end

---------------------------------------------------------------------
-- Prompts
---------------------------------------------------------------------

local function inReach(item: Item, player: Player): boolean
	local root = rootOf(player)
	return root ~= nil
		and (root.Position - item.host.Position).Magnitude <= item.prompt.MaxActivationDistance + Config.Robbery.DistanceSlack
end

-- por que esta pessoa não pode pegar este item agora: a chave do aviso, "" = longe (sem aviso) ou nil = pode
local function refuse(item: Item, player: Player): string?
	if not inReach(item, player) or (Registry.Race and Registry.Race.IsRacing(player)) then
		return "" -- longe demais, ou no meio da corrida
	elseif not LootRules.CanTake(current(), item.shopId, item.slot) then
		return "LOOT_TAKEN"
	elseif Registry.Carry and Registry.Carry.IsCarrying(player) then
		return "ROB_CARRYING"
	end
	return if isKnocked(player) then "ROB_KNOCKED" else nil
end

-- O item vira malote na mão da pessoa, uma vez só: o único caminho de entrega (o E segurado e o desafio do Lendário). Devolve se saiu
local function deliver(item: Item, player: Player): boolean
	local s = current() -- a rodada deste instante: o item da rodada que acabou não vale
	if not LootRules.CanTake(s, item.shopId, item.slot) then
		notify(player, "LOOT_TAKEN", nil, "bad")
		return false
	end
	-- Give e Take no mesmo thread, sem yield: dois jogadores no mesmo item, só o primeiro leva. O item só sai da vitrine se o
	-- malote saiu.
	local shine = LootRules.Shine(s, item.shopId, item.slot)
	local value = LootRules.Value(ShopBook.Find(item.shopId).Money, item.rarity, shine)
	local ok, key = Registry.Carry.Give(player, { Kind = "loot", Amount = value, ShopId = item.shopId, Item = item.name, Rarity = item.rarity, Shine = shine, Slot = item.slot, Round = s.Index })
	if not ok then
		if key then
			notify(player, key, nil, "bad")
		end
		return false
	end
	LootRules.Take(s, item.shopId, item.slot)
	if Registry.Shops then
		-- um erro aqui não pode impedir o resto do saque
		local okRobbed, errRobbed = pcall(Registry.Shops.Robbed, player, item.shopId, item.host)
		if not okRobbed then
			warn("[Loot] Shops.Robbed falhou:", errRobbed)
		end
	end
	apply(item, s)
	return true
end

-- o dedo de cada um, desde que desceu até subir (como no Shops). from = desde quando ele está ao alcance
type Press = { item: Item, at: number, from: number? }
local pressing: { [Player]: Press } = {}

-- true = começou; nil = não pode; false = recusado por um instante só (o servidor ainda vê a pessoa longe, ou ela apertou rápido demais): o botão
-- enche do mesmo jeito na tela, então quem chamou confere de novo enquanto o dedo não sobe
local function try(item: Item, player: Player, press: Press): boolean?
	if not inReach(item, player) then
		return false
	end
	press.from = press.from or os.clock()
	if Registry.RateLimit and not Registry.RateLimit.Allow(player, "LootBegin", Config.Robbery.RateLimit) then
		return false
	end
	local why = refuse(item, player)
	if why then
		if why ~= "" then
			notify(player, why, nil, "bad")
		end
		return nil
	end
	if Registry.Shops and Registry.Shops.Slow(player, item.shopId) then
		return nil
	end
	claim(item, player, press.from :: number)
	if Registry.Escape then
		Registry.Escape.Reveal(player) -- roubar acaba com o sumiço da fumaça
	end
	if Registry.Shops then
		Registry.Shops.StartAlarm(item.shopId)
	end
	return true
end

local function insist(player: Player, press: Press)
	task.delay(Config.RobHands.Again, function()
		if pressing[player] == press and os.clock() - press.at <= Config.RobHands.For and try(press.item, player, press) == false then
			insist(player, press)
		end
	end)
end

local function onHoldBegan(item: Item, player: Player)
	local press: Press = { item = item, at = os.clock(), from = nil }
	pressing[player] = press
	if try(item, player, press) == false then
		insist(player, press)
	end
end

local function lift(item: Item, player: Player)
	local press = pressing[player]
	if press and press.item == item then
		pressing[player] = nil
	end
end

local function onHoldEnded(item: Item, player: Player)
	lift(item, player)
	local h = held[player]
	if h and h.item == item then
		-- soltou antes do fim: não vale; no fim do tempo o Triggered pode chegar logo depois (o segurar fica, solto)
		if os.clock() - h.beganAt < h.hold * Config.Robbery.HoldTolerance then
			held[player] = nil
		else
			h.released = true
		end
	end
	unclaim(item, player)
end

local function onTriggered(item: Item, player: Player)
	lift(item, player)
	local h = held[player]
	if not h or h.item ~= item then
		-- quem corre pouco tem um botão de tocar (Shops): o toque só diz quanto falta
		if not h and Registry.Shops and Registry.RateLimit and Registry.RateLimit.Allow(player, "LootBegin", Config.Robbery.RateLimit) then
			Registry.Shops.Slow(player, item.shopId)
		end
		return
	end
	held[player] = nil
	unclaim(item, player)
	if Registry.RateLimit and not Registry.RateLimit.Allow(player, "Loot", Config.Robbery.RateLimit) then
		return
	end
	local elapsed = os.clock() - h.beganAt
	local carry = Registry.Carry
	if
		carry == nil
		or elapsed < h.hold * Config.Robbery.HoldTolerance
		or elapsed > h.hold + Config.Robbery.HoldMargin
		or not inReach(item, player)
		or carry.IsCarrying(player)
		or isKnocked(player)
	then
		return
	end
	deliver(item, player)
end

local function setup(model: Model)
	local shopId, slot, rarity, name = model:GetAttribute("ShopId"), model:GetAttribute("Slot"), model:GetAttribute("Rarity"), model:GetAttribute("Item")
	if type(shopId) ~= "string" or type(slot) ~= "number" or type(rarity) ~= "string" or type(name) ~= "string" then
		warn("[Loot] LootItem sem atributos: " .. model:GetFullName())
		return
	end
	local host = model:FindFirstChild("Anchor") or model:FindFirstChildWhichIsA("BasePart", true)
	if not (host and host:IsA("BasePart")) then
		warn("[Loot] LootItem sem peça para o prompt: " .. model:GetFullName())
		return
	end
	local glow = Config.Loot.Glow[rarity]
	local light = model:FindFirstChild("ItemLight", true) -- a peça fantasma das lojas grandes, ou o Attachment na âncora das lojinhas
	if glow and light then
		for _, d in light:GetDescendants() do
			if d:IsA("Light") then
				d.Color = Color3.fromRGB(glow[1], glow[2], glow[3])
			end
		end
	end

	local hacked = rarity == "Lendario" and Config.Hacker.Shops[shopId] ~= nil -- tem travas: um toque abre o desafio
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "GrabPrompt"
	prompt.HoldDuration = if hacked then 0 else LootRules.Hold(rarity)
	prompt.MaxActivationDistance = ShopBook.PromptDistance(shopId)
	prompt.RequiresLineOfSight = false
	prompt.ActionText = if hacked then "Hackear" else "Pegar"
	prompt.ObjectText = name
	prompt:SetAttribute("For", "All")
	prompt:SetAttribute("ActionKey", if hacked then "PROMPT_HACK" else "PROMPT_GRAB")
	prompt:SetAttribute("ObjectKey", "ITEM_" .. name)
	prompt:SetAttribute("Gate", shopId) -- como no caixa (Shops)
	prompt:SetAttribute("Hold", if hacked then nil else LootRules.Hold(rarity))
	local item: Item = {
		model = model,
		shopId = shopId,
		slot = slot,
		rarity = rarity,
		name = name,
		host = host,
		prompt = prompt,
		hidden = false,
		originals = {},
		vault = nil,
	}
	table.insert(items, item)
	if hacked then
		-- sem o segurar: quem confere e entrega é o Game/Hacker, com estas funções
		item.vault = {
			ShopId = shopId,
			Model = model,
			Refuse = function(player: Player): string?
				return refuse(item, player)
			end,
			Round = function(): number
				return current().Index
			end,
			Live = function(): boolean
				return LootRules.IsLive(current(), shopId, slot)
			end,
			Deliver = function(player: Player): boolean
				return deliver(item, player)
			end,
		}
		prompt.Triggered:Connect(function(player: Player)
			if Registry.Hacker and not (Registry.Shops and Registry.Shops.Slow(player, shopId)) then
				Registry.Hacker.Begin(player, item.vault)
			end
		end)
	else
		prompt.PromptButtonHoldBegan:Connect(function(player: Player)
			onHoldBegan(item, player)
		end)
		prompt.PromptButtonHoldEnded:Connect(function(player: Player)
			onHoldEnded(item, player)
		end)
		prompt.Triggered:Connect(function(player: Player)
			onTriggered(item, player)
		end)
	end
	prompt.Parent = host
	-- o modelo 3D pode chegar depois do Init (Swaps): peça nova num item escondido nasce escondida
	model.DescendantAdded:Connect(function(d)
		if item.hidden then
			-- a troca (Swaps) já escondeu a versão em blocos: ao reaparecer, ela volta escondida e não aparece dentro do 3D
			if d.Name == "Model3D" and d:IsA("Model") then
				for part in item.originals do
					if not part:IsDescendantOf(d) then
						item.originals[part] = part.Transparency
					end
				end
			end
			hidePart(item, d)
		end
	end)
	model:SetAttribute("Taken", false)
	model:SetAttribute("HeldBy", 0)
end

function Loot.Init()
	local folder = Workspace:WaitForChild("Shops", 10)
	if not folder then
		warn("[Loot] Workspace.Shops não existe")
		return
	end
	for _, place in { folder, Workspace:FindFirstChild("SmallShops") } :: { Instance? } do
		for _, shop in if place then place:GetChildren() else {} do
			local lootItems = shop:FindFirstChild("LootItems")
			if lootItems then
				for _, child in lootItems:GetChildren() do
					if child:IsA("Model") then
						setup(child)
					end
				end
			end
		end
	end
	setRound(stockIndex(), false) -- a rodada de agora (o OnRound só avisa na virada)
	if Registry.ShopStock then
		Registry.ShopStock.OnRound(function(index: number)
			setRound(index, true)
		end)
	end
end

-- as vitrines com travas (o Lendário de cada loja grande), para o Game/Hacker
function Loot.Vaults(): { any }
	local out = {}
	for _, item in items do
		if item.vault then
			table.insert(out, item.vault)
		end
	end
	return out
end

-- A polícia recuperou o item (Carry.Drop "police"): ele volta para a vitrine (Taken = false, peças, luz e prompt), mas só se ainda
-- é a rodada dele e ele continua pego (LootRules.Restore). Devolve true se voltou; false (e o item só some) se a rodada virou,
-- o item não é desta vitrine ou o Lendário ficou ausente.
function Loot.Restore(shopId: string, slot: number, round: number): boolean
	local s = current() -- a rodada deste instante: se já virou, o item da rodada velha não volta
	if not LootRules.Restore(s, shopId, slot, round) then
		return false
	end
	for _, item in items do
		if item.shopId == shopId and item.slot == slot then
			apply(item, s)
			return true
		end
	end
	-- sem a vitrine na tela (item que não existe no mundo): desfaz, para o estado não dizer "livre" sem o item aparecer
	s.Taken[shopId .. ":" .. slot] = true
	return false
end

-- Tira o item da vitrine como o roubo faz, sem o segurar E (a conferência ao vivo pega assim). Devolve a rodada, ou nil.
function Loot.Take(shopId: string, slot: number): number?
	local s = current()
	if not LootRules.Take(s, shopId, slot) then
		return nil
	end
	for _, item in items do
		if item.shopId == shopId and item.slot == slot then
			apply(item, s)
		end
	end
	return s.Index
end

-- Põe (ou tira, com nil) o acabamento especial num item da rodada de agora, sem sorteio: a conferência ao vivo usa. Devolve se deu.
function Loot.Shine(shopId: string, slot: number, shine: string?): boolean
	local s = current()
	for _, item in items do
		if item.shopId == shopId and item.slot == slot and LootRules.IsLive(s, shopId, slot) then
			s.Shine[shopId .. ":" .. slot] = ShineRules.Of(shine) :: any
			apply(item, s)
			return true
		end
	end
	return false
end

-- solta o item que o jogador estiver segurando (a fuga, F-4; o alarme continua). Devolve se soltou algum
function Loot.Release(player: Player): boolean
	local h = held[player]
	held[player] = nil
	if h then
		unclaim(h.item, player)
	end
	return h ~= nil and not h.released
end

function Loot.OnPlayerRemoving(player: Player)
	Loot.Release(player)
	pressing[player] = nil
end

return Loot
