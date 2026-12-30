--[[
	Economy: carteira, cofre, farm e compras (GDD 5.3).
	- O cofre guarda dinheiro FRACIONADO (a renda é por segundo, sem arredondar). A tela e a placa mostram math.floor.
	- A farm soma FarmIncome no cofre a cada Config.Economy.FarmTick, até o VaultCap (cofre cheio para a farm).
	- Ao carregar o save, aplica a farm offline uma vez (antes de qualquer save mexer no LastSeen).
	- Buy (RemoteFunction): sempre devolve (ok, chaveDoMotivo). O servidor decide tudo.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local LevelRules = require(ReplicatedStorage.Shared.LevelRules)
local Formulas = require(ReplicatedStorage.Shared.Formulas)
local HomeGuardRules = require(ReplicatedStorage.Shared.HomeGuardRules)
local ArmRules = require(ReplicatedStorage.Shared.ArmRules)
local LookRules = require(ReplicatedStorage.Shared.LookRules)
local PurchaseRules = require(ReplicatedStorage.Shared.PurchaseRules)
local SpeedGate = require(ReplicatedStorage.Shared.SpeedGate)
local TreadmillRules = require(ReplicatedStorage.Shared.TreadmillRules)
local Pace = require(script.Parent.Pace)
local Indoors = require(script.Parent.Indoors)
local Registry = require(script.Parent.Registry)

local Economy = {}

local BASE_KINDS = { Level = true, House = true, Fence = true, Farm = true }
local PLOT_KINDS = { Level = true, House = true, Fence = true, Farm = true, Treadmill = true, Stamina = true, MintLook = true, Dog = true, Guard = true }
local SHOP_KINDS = { Piston = true, Decoder = true, Weapon = true, Star = true, Escape = true }

local loaded: { [Player]: boolean } = {}
local away: { [Player]: { Vault: number, Seen: number, Now: number, Given: number } } = {} -- o cofre que encheu com ele fora (TopUp)
local pushState: { [Player]: { last: number, pending: boolean } } = {}

local function dataOf(player: Player): any?
	local profile = Registry.Data and Registry.Data.Get(player)
	return if profile then profile.Data else nil
end

local function isNumber(x: any): boolean
	return type(x) == "number" and x == x and x ~= math.huge and x ~= -math.huge
end

local function rootOf(player: Player): BasePart?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") then
		return root
	end
	return nil
end

-- quantas vezes mais a máquina dele imprime (Game/Bonus)
local function farmBonus(player: Player): number
	return if Registry.Bonus then Registry.Bonus.Of(player, "Farm") else 1
end

-- os tesouros do mostruário da frente da base ($ por segundo, sem o bônus)
local function treasures(player: Player): number
	return if Registry.Treasures then Registry.Treasures.Income(player) else 0
end

-- o cofre é contado em minutos do que a base rende (a máquina e os tesouros): rende o dobro, cabe o dobro
local function capOf(player: Player, data: any): number
	local house = Config.House[data.House or 1] or Config.House[1]
	return math.floor((Formulas.VaultCap(data.House or 1, data.Farm or 1) + house.Minutes * 60 * treasures(player)) * farmBonus(player) + 0.5)
end

-- times = quantas vezes a máquina imprime (a coroa); os tesouros não mudam com ela
local function incomeOf(player: Player, data: any, times: number?): number
	return (Formulas.FarmIncome(data.Farm) * (times or 1) + treasures(player)) * farmBonus(player)
end

-- quanto a base dele rende por segundo, com os tesouros e os passes: é por isto que o cofre roubado se divide (LevelRules.Stolen)
function Economy.Flow(player: Player): number
	local data = dataOf(player)
	return if data then incomeOf(player, data) else 0
end

-- frente coroa: com as notas de ouro da coroa da avenida (Game/Crown), a máquina imprime mais. Só ela, e só na hora: o tamanho do cofre, o que ela rendeu
-- com o dono fora e os prêmios contados em minutos dela são os de sempre
local function golden(player: Player): number
	return if Registry.Crown then Registry.Crown.Times(player) else 1
end

-- o que a base rende agora: a coroa só mexe na máquina, não nos tesouros
local function nowOf(player: Player, data: any): number
	return incomeOf(player, data, golden(player))
end

---------------------------------------------------------------------
-- Estado enviado à tela
---------------------------------------------------------------------

local function copy(t: any): any
	local out = {}
	if type(t) == "table" then
		for k, v in t do
			out[k] = v
		end
	end
	return out
end

function Economy.Snapshot(player: Player): any
	local data = dataOf(player)
	if not data then
		return {}
	end
	local house = Config.House[data.House] or Config.House[1]
	local invasion = Registry.Invasion
	local shops = Registry.Shops
	local shield = 0
	if invasion and invasion.ShieldLeft then
		shield = tonumber(invasion.ShieldLeft(player)) or 0
	end
	local cooldowns = {}
	if shops and shops.Cooldowns then
		cooldowns = shops.Cooldowns(player) or {}
	end
	return {
		Wallet = data.Wallet,
		Vault = math.floor(data.Vault),
		VaultCap = capOf(player, data),
		Income = nowOf(player, data),
		Bonus = { Rob = if Registry.Bonus then Registry.Bonus.Of(player, "Rob") else 1, Farm = farmBonus(player) * golden(player) }, -- quantas vezes mais ele ganha
		House = data.House,
		Fence = data.Fence,
		Farm = data.Farm,
		MintLook = data.MintLook, -- o visual da máquina (0 = o do nível)
		Delivered = tonumber(data.Stats and data.Stats.Delivered) or 0, -- entregas: abrem os visuais extras
		Treadmill = copy(data.Treadmill), -- { Tier, Level, Bar } da esteira de velocidade
		Stamina = data.Stamina,
		Pistons = copy(data.Pistons),
		Decoders = copy(data.Decoders),
		Parts = data.Parts,
		Blueprints = copy(data.Blueprints),
		Weapons = copy(data.Weapons),
		Escape = if Registry.Escape and Registry.Escape.Owned then Registry.Escape.Owned(player) else copy(data.Escape), -- { Smoke, Banana, Skate }
		Security = Formulas.Security(data.Pistons or {}, house.Slots),
		ProtectedUntil = tonumber(data.ProtectedUntil) or 0,
		ShieldLeft = shield,
		Cooldowns = cooldowns,
		Tutorial = data.Tutorial,
		PlotIndex = if Registry.Plots then Registry.Plots.IndexOf(player) or 0 else 0,
		Store = if Registry.Store and Registry.Store.State then Registry.Store.State(player) else nil, -- { Vip, Skate, Style, Owed }
		Natal = if Registry.Natal and Registry.Natal.State then Registry.Natal.State(player) else nil, -- { Count, Ready, NextAt }: só com o evento
		Plaza = if Registry.PlazaMonth and Registry.PlazaMonth.State then Registry.PlazaMonth.State(player) else nil, -- { Theme, Count, Of, Ready, NextAt, Mine, Reach }: só com um tema valendo
		Trophies = if Registry.Trophies then Registry.Trophies.State(player) else nil, -- os troféus num texto (TrophyRules.Encode)
		Treasures = if Registry.Treasures then Registry.Treasures.State(player) else nil, -- { Text, Slots, Income, Next }: o mostruário da frente da base
		Floors = if Registry.Floors then Registry.Floors.State(player) else nil, -- { Worth, Zone }: quanto o monte cheio de cada andar dá a ele, e a zona que mede o que ele rouba
		Album = if Registry.Album then Registry.Album.State(player) else nil, -- { Took, Wait, Percent }: o álbum; Wait = os prêmios de página esperando (o selo do menu)
		Night = if Registry.NightVault then Registry.NightVault.State(player) else nil, -- { Money, Away }: só com o cofre da noite esperando
		Rebirth = if Registry.Rebirth then Registry.Rebirth.State(player) else nil, -- { Count }: só com a ficha limpa ligada
		Tunnel = if Registry.Tunnel then Registry.Tunnel.State(player) else nil, -- { Level, Digging, Saves, Wait? }: o túnel da casa
		Missions = if Registry.Missions then Registry.Missions.State(player) else nil, -- { Left, Kit, List }: as missões do dia, depois do tutorial
		Card = if Registry.Missions then Registry.Missions.Card(player) else nil, -- { Stamp, Income }: só quando pode carimbar hoje
		Malas = if Registry.Malas then Registry.Malas.State(player) else nil, -- { Worth }: quanto cada mala trancada pagaria agora
		Revenge = if Registry.Revenge then Registry.Revenge.State(player) else nil, -- { Count, List }: quem está marcado e desde quando paga
		Code = if Registry.DailyCode then Registry.DailyCode.State(player) else nil, -- a senha do dia (CodeRules.State): as cores, nunca a senha antes do fim
		Mark = if Registry.Cards then Registry.Cards.State(player) else nil, -- { Style, Own, Have, Zones }: o cartão do ladrão
		Guards = if Config.HomeGuards.On then HomeGuardRules.Clean(data.Guards) else nil, -- { Dog, Guard, Name, Out }: os guardas da casa
		Tomorrow = if Registry.Tomorrow then Registry.Tomorrow.State(player) else nil, -- { Days, Back, Gift, Night, Turn }: o que ele ganha voltando amanhã
		Gifts = if Registry.Gifts then Registry.Gifts.State(player) else nil, -- { Since, Got, Count, Turn, Income }: os presentes por tempo de jogo, depois do tutorial
		Looks = LookRules.Clean(data.Looks), -- { Cookies, Own, On }: os biscoitos de ouro e os visuais raros do cachorro
		Arms = ArmRules.Clean(data.Arms), -- { Own, On, Miss }: as armas raras
		Haul = if Registry.Haul then Registry.Haul.State(player) else nil, -- { Mark, Double }: a última entrega marcada, e se o próximo roubo de loja paga em dobro
		Friends = if Registry.Friends then Registry.Friends.State(player) else nil, -- { Ids }: os amigos dele que estão neste servidor
		Club = if Registry.Club then Registry.Club.State(player) else nil, -- { Member, Paid }: a comunidade, depois do tutorial
		Rides = if Registry.Rides then Registry.Rides.State(player) else nil, -- { Cups, Using, Next, Left, Share, List }: as taças e os veículos da corrida
		Tap = if Registry.Tap and Registry.Tap.State then Registry.Tap.State(player) else nil, -- { Ready, On?, Bite? }: a corda do gatinho, o gato dele e o que está na máquina dele
	}
end

local function sendNow(player: Player)
	if player.Parent == nil then
		return
	end
	local snapshot = Economy.Snapshot(player)
	if next(snapshot) == nil then
		return
	end
	Registry.Remotes.State:FireClient(player, snapshot)
end

-- ranking: dinheiro que a base rendeu conta no ganho da semana (um erro lá nunca segura a renda)
local function earned(player: Player, amount: number)
	if Registry.Ranking and amount > 0 then
		local ok, err = pcall(Registry.Ranking.Earned, player, amount)
		if not ok then
			warn("[Economy] Ranking.Earned falhou:", err)
		end
	end
end

-- no máximo PushRate por segundo por jogador; o que passar disso espera e sai junto
function Economy.Push(player: Player)
	if player.Parent == nil then
		return -- já saiu: não recria a entrada (o PlayerRemoving já limpou)
	end
	if Registry.Ranking then -- todo dinheiro que muda passa por aqui: a lista do canto acompanha
		local ok, err = pcall(Registry.Ranking.Changed, player)
		if not ok then
			warn("[Economy] Ranking.Changed falhou:", err)
		end
	end
	local state = pushState[player]
	if not state then
		state = { last = 0, pending = false }
		pushState[player] = state
	end
	if state.pending then
		return
	end
	local gap = 1 / math.max(1, Config.Economy.PushRate)
	local wait = state.last + gap - os.clock()
	if wait <= 0 then
		state.last = os.clock()
		sendNow(player)
		return
	end
	state.pending = true
	task.delay(wait, function()
		state.pending = false
		state.last = os.clock()
		local ok, err = pcall(sendNow, player)
		if not ok then
			warn("[Economy] State falhou:", err)
		end
	end)
end

---------------------------------------------------------------------
-- Dinheiro
---------------------------------------------------------------------

function Economy.AddWallet(player: Player, amount: number, reasonKey: string?)
	local data = dataOf(player)
	if not data or not isNumber(amount) then
		return
	end
	local whole = if amount >= 0 then math.floor(amount) else math.ceil(amount)
	if whole == 0 then
		return
	end
	data.Wallet = math.max(0, data.Wallet + whole)
	if reasonKey then
		Registry.Remotes.NotifyPlayer(player, reasonKey, { amount = math.abs(whole) }, if whole > 0 then "good" else "bad")
	end
	Economy.Push(player)
end

-- soma no cofre sem passar do tamanho; um cofre já acima do limite nunca diminui.
-- Devolve quanto entrou (o resto não coube: quem chama decide o que fazer com ele).
function Economy.AddVault(player: Player, amount: number): number
	local data = dataOf(player)
	if not data or not isNumber(amount) or amount <= 0 then
		return 0
	end
	local cap = capOf(player, data)
	if data.Vault >= cap then
		return 0
	end
	local before = data.Vault
	data.Vault = math.min(cap, data.Vault + amount)
	Economy.Push(player)
	return data.Vault - before
end

local function effectPosition(player: Player): Vector3?
	local plot = Registry.Plots and Registry.Plots.Of(player)
	local built = plot and plot:FindFirstChild("Built")
	local vault = built and built:FindFirstChild("Vault")
	if vault and vault:IsA("BasePart") then
		return vault.Position
	end
	local root = rootOf(player)
	return if root then root.Position else nil
end

local function cashRain(player: Player)
	local at = effectPosition(player)
	if at then
		Registry.Remotes.Effect:FireAllClients("CashRain", at)
	end
end

function Economy.Collect(player: Player)
	local data = dataOf(player)
	if not data or not loaded[player] then
		return
	end
	local plot = Registry.Plots and Registry.Plots.Of(player)
	if not plot then
		return
	end
	local invasion = Registry.Invasion
	if invasion and invasion.VaultLocked and invasion.VaultLocked(player) then
		Registry.Remotes.NotifyPlayer(player, "VAULT_LOCKED", {}, "bad")
		return
	end
	local amount = math.floor(data.Vault)
	if amount < 1 then
		return
	end
	data.Vault -= amount -- fica a fração
	data.Wallet += amount
	Registry.Remotes.NotifyPlayer(player, "COLLECTED", { amount = amount }, "good")
	cashRain(player)
	-- na tela dele a porta do cofre abre, com a luz e as notas saindo (a mesma cena de quem rouba: VaultCam)
	Registry.Remotes.Event:FireClient(player, "VaultOpened", { plot = Registry.Plots.IndexOf(player) })
	if Registry.Plots then
		Registry.Plots.SetSignAttributes(player)
	end
	Economy.Push(player)
end

---------------------------------------------------------------------
-- ProximityPrompts
---------------------------------------------------------------------

local function makePrompt(parent: Instance, forWho: string, plotIndex: number, actionKey: string, objectKey: string, actionText: string, objectText: string): ProximityPrompt
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "Prompt"
	prompt.ActionText = actionText
	prompt.ObjectText = objectText
	prompt.RequiresLineOfSight = false
	prompt:SetAttribute("For", forWho)
	prompt:SetAttribute("PlotIndex", plotIndex)
	prompt:SetAttribute("ActionKey", actionKey)
	prompt:SetAttribute("ObjectKey", objectKey)
	prompt.Parent = parent
	return prompt
end

-- (re)põe o prompt de recolher no cofre do terreno (o Built é recriado a cada Rebuild)
function Economy.AttachPrompts(player: Player)
	local plot = Registry.Plots and Registry.Plots.Of(player)
	local index = Registry.Plots and Registry.Plots.IndexOf(player)
	local built = plot and plot:FindFirstChild("Built")
	local vault = built and built:FindFirstChild("Vault")
	if not (index and vault and vault:IsA("BasePart")) then
		return
	end
	local old = vault:FindFirstChild("Prompt")
	if old then
		old:Destroy()
	end
	local prompt = makePrompt(vault, "Owner", index, "PROMPT_COLLECT", "PROMPT_VAULT", "Recolher", "Cofre")
	prompt.HoldDuration = Config.Economy.CollectHold
	prompt.MaxActivationDistance = Config.Economy.PromptDistance
	prompt.Triggered:Connect(function(who: Player)
		-- só o dono (o servidor confere mesmo que a tela esconda o prompt dos outros)
		if who ~= player or Registry.Plots.Of(who) ~= plot then
			return
		end
		if not Registry.RateLimit.Allow(who, "Collect", Config.Economy.CollectRate) then
			return
		end
		-- o Triggered pode vir de longe (cliente modificado): confere a distância até o cofre
		local root = rootOf(who)
		if not root or (root.Position - (vault :: BasePart).Position).Magnitude > prompt.MaxActivationDistance + Config.Economy.DistanceSlack then
			return
		end
		Economy.Collect(who)
	end)
end

local function junkShopPoint(): Attachment?
	local map = Workspace:FindFirstChild("Map")
	local shop = map and map:FindFirstChild("JunkShop")
	local point = shop and shop:FindFirstChild("PromptPoint", true)
	if point and point:IsA("Attachment") then
		return point
	end
	return nil
end

local function attachShopPrompt()
	local point = junkShopPoint()
	if not point then
		warn("[Economy] Map.JunkShop.PromptPoint não existe")
		return
	end
	if point:FindFirstChild("Prompt") then
		return
	end
	local prompt = makePrompt(point, "All", 0, "PROMPT_SHOP", "PROMPT_JUNKSHOP", "Comprar", "Ferro-Velho")
	prompt.HoldDuration = 0
	prompt.MaxActivationDistance = Config.Economy.ShopPromptDistance
	-- a tela abre o painel da loja ao ver este prompt; o servidor não faz nada aqui
end

---------------------------------------------------------------------
-- Carga do save e farm
---------------------------------------------------------------------

function Economy.OnLoaded(player: Player)
	if loaded[player] then
		return
	end
	local data = dataOf(player)
	if not data then
		return
	end
	local now = os.time()
	local lastSeen = tonumber(data.LastSeen) or 0
	local before = data.Vault
	if Registry.NightVault then -- o que passar do cofre cheio junta no cofre da noite: conta com o cofre como ele ficou
		local ok, err = pcall(Registry.NightVault.OnLoaded, player, incomeOf(player, data), capOf(player, data), lastSeen, now)
		if not ok then
			warn("[Economy] NightVault.OnLoaded falhou:", err)
		end
	end
	data.Vault = Formulas.OfflineVault(data.Vault, incomeOf(player, data), capOf(player, data), lastSeen, now)
	earned(player, data.Vault - before)
	away[player] = { Vault = before, Seen = lastSeen, Now = now, Given = data.Vault - before }
	data.LastSeen = now
	loaded[player] = true
	Economy.Push(player)
end

-- o Roblox confirmou um passe de dinheiro depois da entrada: refaz a conta do cofre de quem estava fora e põe só a diferença (a Store chama)
function Economy.TopUp(player: Player)
	local data, a = dataOf(player), away[player]
	if not data or not a then
		return
	end
	local full = Formulas.OfflineVault(a.Vault, incomeOf(player, data), capOf(player, data), a.Seen, a.Now) - a.Vault
	if full > a.Given then
		earned(player, Economy.AddVault(player, full - a.Given))
		a.Given = full
	end
end

local function farmTick()
	for player in loaded do
		-- um jogador com problema (save estranho, erro no Push) não tira a renda dos outros neste passo
		local ok, err = pcall(function()
			local data = dataOf(player)
			if data and type(data.Vault) == "number" then
				local cap = capOf(player, data)
				local printed = nowOf(player, data) * Config.Economy.FarmTick
				if Registry.Tap and Registry.Tap.Pull then -- frente coroa: tem um gato na máquina? A parte dele sai antes de cair no cofre (só do que ela imprime)
					local machine = nowOf(player, data) - treasures(player) * farmBonus(player)
					local fine, pulled = pcall(Registry.Tap.Pull, player, machine, Config.Economy.FarmTick)
					if fine then
						printed -= math.clamp(pulled, 0, printed)
					else
						warn("[Economy] Tap.Pull falhou:", pulled)
					end
				end
				if data.Vault < cap then
					local before = data.Vault
					data.Vault = math.min(cap, data.Vault + printed)
					earned(player, data.Vault - before)
					Economy.Push(player)
				end
			end
		end)
		if not ok then
			warn("[Economy] farm falhou para um jogador:", err)
		end
	end
end

---------------------------------------------------------------------
-- Compras
---------------------------------------------------------------------

-- põe no personagem o que vem do save: "Treadmill" = a velocidade do nível da esteira (a Treadmill chama a cada nível novo),
-- "Stamina" = o fôlego máximo
function Economy.applyMovement(player: Player, kind: string, data: any)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not character or not humanoid then
		return
	end
	if kind == "Treadmill" then
		-- o único lugar que escreve a velocidade: a da esteira (ou a do começo, para quem ainda não fez a primeira entrega: o Newcomer) mais a do
		-- skate (a fuga); com o malote, vezes o SpeedMult da Carry; correndo com a capivara, a que o Race diz
		local speed = SpeedGate.Legs(data)
		if Registry.Newcomer then
			speed = Registry.Newcomer.Speed(player, speed)
		end
		speed += if Registry.Escape then Registry.Escape.SpeedBonus(player) else 0
		-- o turbo da loja só vale sem o malote: a BaseWalkSpeed (a das contas do Carry e do antitrapaça) continua a de sempre
		local free = speed * (if Registry.Store and Registry.Store.SpeedTimes then Registry.Store.SpeedTimes(player) else 1)
		character:SetAttribute("BaseWalkSpeed", speed)
		character:SetAttribute("FreeWalkSpeed", free)
		character:SetAttribute("Legs", SpeedGate.Legs(data)) -- as pernas dela, sem skate nem turbo: a polícia corre conforme elas (SpeedGate.Chase)
		character:SetAttribute("SpeedLevel", TreadmillRules.LevelOf(data)) -- o efeito do pé que toda tela desenha (Stride)
		local race = if Registry.Race then Registry.Race.Speed(player) else nil -- na corrida só valem as pernas (e 0 até a vez dele de sair)
		local walk = (if (character:GetAttribute("Carrying") or 0) == 0 then free else speed * Config.Carry.SpeedMult) * Pace.Of(character)
		humanoid.WalkSpeed = race or Indoors.Cap(character, walk) -- dentro das lojas e da casa há um teto
	elseif kind == "Stamina" then
		local maxStamina = Formulas.MaxStamina(data.Stamina, LevelRules.Level(data))
		character:SetAttribute("MaxStamina", maxStamina)
		character:SetAttribute("Stamina", maxStamina)
	end
end

-- refaz a velocidade do personagem pelo save (o skate ligou ou desligou)
function Economy.RefreshSpeed(player: Player)
	local data = dataOf(player)
	if data then
		Economy.applyMovement(player, "Treadmill", data)
	end
end

-- (ok, motivo) conferindo onde o jogador está
local function checkLocation(player: Player, kind: string): (boolean, string?)
	if PLOT_KINDS[kind] then
		local Plots = Registry.Plots
		local plot = Plots and Plots.Of(player)
		-- dentro da base, ou do portão até a própria esteira, que fica do lado de fora do muro
		if not plot or not (Plots.IsInside(player, plot) or (Plots.NearTreadmill ~= nil and Plots.NearTreadmill(player, plot))) then
			return false, "GO_HOME"
		end
	elseif SHOP_KINDS[kind] then
		local point = junkShopPoint()
		local root = rootOf(player)
		if not point or not root or (root.Position - point.WorldPosition).Magnitude > Config.Economy.ShopRadius then
			return false, "GO_JUNKSHOP"
		end
	end
	return true, nil
end

local function onBought(player: Player, kind: string, id: string?, data: any, price: number?)
	if kind == "MintLook" then -- trocou só a cara da máquina: nada foi pago, nada mais muda
		Registry.Plots.SkinMint(player)
		Economy.Push(player)
		return
	end
	if BASE_KINDS[kind] or kind == "Piston" then
		Registry.Plots.Rebuild(player)
	elseif kind == "Dog" or kind == "Guard" then
		if Registry.HomeGuards then
			Registry.HomeGuards.OnBought(player, kind)
		end
	else
		Registry.Plots.SetSignAttributes(player)
	end
	if kind == "Treadmill" or kind == "Stamina" then
		Economy.applyMovement(player, kind, data)
	elseif kind == "Level" then
		Economy.applyMovement(player, "Treadmill", data) -- as pernas também ganham um tantinho
		Economy.applyMovement(player, "Stamina", data) -- e a vida: +10, e ela enche
		if Registry.Analytics and Registry.Analytics.Log then
			Registry.Analytics.Log(player, Config.Analytics.Level, LevelRules.Level(data), {})
		end
	end
	if (kind == "Weapon" or kind == "Star") and Registry.Combat and Registry.Combat.GiveWeapons then
		Registry.Combat.GiveWeapons(player)
	end

	if kind == "Escape" and id and Registry.Analytics and Registry.Analytics.Log then
		Registry.Analytics.Log(player, Config.Analytics.EscapeBuy, price or 0, { item = id })
	end

	cashRain(player)
	local event = Registry.Remotes.Event
	event:FireClient(player, "Bought", { kind = kind, id = id })
	if kind == "Weapon" and id then
		for shopId, shop in Config.Shops do
			if shop.Enabled and shop.Weapon == id then
				event:FireClient(player, "Unlocked", { shopId = shopId })
			end
		end
	end
	if Registry.Tutorial and Registry.Tutorial.OnEvent then
		Registry.Tutorial.OnEvent(player, "Bought", { kind = kind, id = id })
	end
	if Registry.Missions and PLOT_KINDS[kind] then
		Registry.Missions.Count(player, "Melhorar", 1)
	end
	Economy.Push(player)
end

-- um nível da base de presente (o Newcomer, na primeira entrega): o save muda agora, sem cobrar nada; a base, a festa e o aviso vêm `wait` segundos depois.
-- Devolve o nível novo (nil = não deu)
function Economy.Grant(player: Player, wait: number): number?
	local data = dataOf(player)
	if not data then
		return nil
	end
	local level = PurchaseRules.Grant(data)
	task.delay(wait, function()
		if player.Parent and dataOf(player) == data then
			local ok, err = pcall(onBought, player, "Level", nil, data)
			if not ok then
				warn("[Economy] o presente da base falhou:", err)
			end
		end
	end)
	return level
end

local function handleBuy(player: Player, kind: any, id: any): (boolean, string?)
	-- primeiro o RateLimit (todo pedido passa por ele, até os malformados), depois a validação
	if not Registry.RateLimit.Allow(player, "Buy", Config.Economy.BuyRate) then
		return false, "TOO_FAST"
	end
	if type(kind) ~= "string" or (id ~= nil and type(id) ~= "string") then
		return false, "NOT_FOR_SALE"
	end
	local data = dataOf(player)
	if not data or not loaded[player] or not (PLOT_KINDS[kind] or SHOP_KINDS[kind]) then
		return false, "NOT_FOR_SALE"
	end
	local inPlace, whyNot = checkLocation(player, kind)
	if not inPlace then
		return false, whyNot
	end
	local price = PurchaseRules.Price(data, kind, id) -- (antes de comprar: depois o próximo já é outro)
	local ok, reason = PurchaseRules.Apply(data, kind, id)
	if not ok then
		return false, reason or "NOT_FOR_SALE"
	end
	-- a compra já está feita: um erro nos efeitos não pode desfazer nem travar a resposta
	local effectsOk, err = pcall(onBought, player, kind, id, data, price)
	if not effectsOk then
		warn("[Economy] efeitos da compra falharam:", err)
	end
	return true, nil
end

---------------------------------------------------------------------

function Economy.Init()
	Registry.Remotes.Buy.OnServerInvoke = function(player: Player, kind: any, id: any): (boolean, string?)
		local ok, result, reason = pcall(handleBuy, player, kind, id)
		if not ok then
			warn("[Economy] Buy falhou:", result)
			return false, "NOT_FOR_SALE"
		end
		return result, reason
	end

	attachShopPrompt()

	task.spawn(function()
		while true do
			task.wait(Config.Economy.FarmTick)
			local ok, err = pcall(farmTick)
			if not ok then
				warn("[Economy] farm falhou:", err)
			end
		end
	end)

	Players.PlayerRemoving:Connect(function(player)
		loaded[player] = nil
		away[player] = nil
		pushState[player] = nil
	end)
end

return Economy
