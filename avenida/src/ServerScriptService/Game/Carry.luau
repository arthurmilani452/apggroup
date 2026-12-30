--[[
	Carry: o malote (GDD 8).
	- Um malote por jogador: nas costas, atributo Carrying, velocidade x SpeedMult, ferramentas vão para a mochila.
	- Cai (Drop) por nocaute, teleporte suspeito, tempo (3 min), saída do jogo ou personagem removido/morto.
	- Malote caído é um modelo "MaloteDrop" em Workspace.Drops com prompt de pegar; dura Config.Carry.DropTime.
	- Entrega ao entrar no próprio terreno, depois de conferir o tempo mínimo de corrida (MinDeliveryTime).
	- Registro do malote: { Kind = "shop" | "invasion" | "loot" | "treasure", Amount, ShopId?, VictimId?, Item?, Rarity?, Slot?, Round?
	  (o lugar e a rodada da vitrine: a polícia devolve o item), Shine? ("Ouro" ou "ArcoIris": o acabamento, que vai até a
	  entrega; o modelo das costas e do chão leva o atributo e a etiqueta Shine), Finish? (só no Kind = "treasure", o tesouro
	  tirado do mostruário de outra pessoa: Game/Treasures), Load? (0 a 1: o peso do saco quando não é o do
	  valor), PickedAt (os.clock), PickPos, Rival? (o Id do ladrão rival de quem este saco foi tomado: Game/Rivals), Neighbor? (true: a casa
	  era de um vizinho que está fora do jogo, o dinheiro é do jogo e não volta para ninguém: Game/Neighbors), Floor? (Kind = "invasion": o tesouro de um andar de
	  cima da casa, o número do minério, que dá a cor do saco; com Rate e Per, do Shared/FloorRules e do Game/Floors. O que volta, volta para o monte do andar) }.
	- A entrega premiada (Game/Haul): state.run = o degrau do fogo e o dobro do dia que ESTE saco leva, decididos quando ele vai para as costas; as telas leem os
	  atributos Hot (o degrau, 1 a 5) e Twice do personagem.
	- Carry.Add soma no malote das costas (o Banco Cofrão: cada pilha entra no mesmo saco, que cresce).
	- Nocaute dado pela polícia (Drop "police"): nada fica no chão. Assalto some; invasão volta para o cofre da vítima; item volta
	  para a vitrine se a rodada é a mesma (CarryRules.OnPolice; Loot.Restore).
	Tudo corre no mesmo thread sem yield entre conferir e mudar o estado, então não há corrida entre dois pedidos.
]]

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local BagRules = require(ReplicatedStorage.Shared.BagRules)
local Config = require(ReplicatedStorage.Shared.Config)
local CarryRules = require(ReplicatedStorage.Shared.CarryRules)
local CofraoRules = require(ReplicatedStorage.Shared.CofraoRules)
local Drops = require(ReplicatedStorage.Shared.Drops)
local Rng = require(ReplicatedStorage.Shared.Rng)
local LevelBook = require(ReplicatedStorage.Shared.LevelBook)
local LevelRules = require(ReplicatedStorage.Shared.LevelRules)
local ShineRules = require(ReplicatedStorage.Shared.ShineRules)
local ShopBook = require(ReplicatedStorage.Shared.ShopBook)
local Pace = require(script.Parent.Pace)
local Indoors = require(script.Parent.Indoors)
local Registry = require(script.Parent.Registry)

local Carry = {}

type Carrier = {
	m: any,
	track: { Strikes: number, LastPos: Vector3?, LastT: number? },
	bag: Instance?,
	character: Model,
	lastPos: Vector3,
	conns: { RBXScriptConnection },
	run: any, -- Game/Haul
}

local carriers: { [Player]: Carrier } = {}
local dropsFolder: Folder? = nil
local rng: any = nil

local GOLD = Color3.fromRGB(240, 190, 40)
local BROWN = Color3.fromRGB(120, 78, 44)

---------------------------------------------------------------------
-- Utilidades
---------------------------------------------------------------------

local function rootOf(character: Model?): BasePart?
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") then
		return root
	end
	return nil
end

local function humanoidOf(character: Model?): Humanoid?
	return character and character:FindFirstChildOfClass("Humanoid")
end

local function carrySpeed(character: Model, humanoid: Humanoid?): number
	local base = character:GetAttribute("BaseWalkSpeed")
	if type(base) ~= "number" then
		base = if humanoid then humanoid.WalkSpeed else Config.Treadmill.Base
	end
	return base * Config.Carry.SpeedMult
end

local function baseSpeed(character: Model): number?
	local base = character:GetAttribute("BaseWalkSpeed")
	return if type(base) == "number" then base else nil
end

local function notify(player: Player, key: string, args: { [string]: any }?, kind: string?)
	if player.Parent and Registry.Remotes then
		Registry.Remotes.NotifyPlayer(player, key, args, kind)
	end
end

local function dataOf(player: Player): any?
	local profile = Registry.Data and Registry.Data.Get(player)
	return if profile then profile.Data else nil
end

-- quanto o malote vale para quem o carrega, sem os bônus (LevelRules.Bag): o registro guarda o preço da rua, ou o dinheiro da vítima
local function worth(player: Player, m: any): number
	return LevelRules.Bag(m, LevelRules.Level(dataOf(player)))
end

-- o quanto o malote pesa, de 0 a 1: pelo valor, ou o que o golpe disser (Load: o do Banco Cofrão cresce a cada pilha)
local function weightOf(m: any): number
	if type(m) == "table" and type(m.Load) == "number" then
		return math.clamp(m.Load, 0, 1)
	end
	return BagRules.Weight(type(m) == "table" and m.Amount)
end

-- malote (modelo): peças marrons com tiras douradas. Devolve (modelo, corpo).
-- Item roubado (Kind "loot"): clone do modelo dele (ShopBook.ItemModel) com o lado mais comprido em Config.Carry.ItemBackSize.
-- Sem modelo (ou sem peça): nil e quem chama usa o malote.
local function makeItemModel(m: any): (Model?, BasePart?)
	if type(m) ~= "table" then
		return nil, nil
	end
	-- o item da vitrine, ou o modelo que o golpe grande pede (BackModel: a máscara do Museu do Sol)
	local name = if (m.Kind == "loot" or m.Kind == "treasure") and type(m.Item) == "string" then ShopBook.ItemModel(m.ShopId, m.Item) else m.BackModel
	if type(name) ~= "string" then
		return nil, nil
	end
	local folder = ReplicatedStorage:FindFirstChild("Models3D")
	local template = folder and folder:FindFirstChild(name)
	if not (template and template:IsA("Model")) then
		return nil, nil
	end
	local model = template:Clone()
	local body = model.PrimaryPart or model:FindFirstChildWhichIsA("BasePart", true)
	if not body then
		model:Destroy()
		return nil, nil
	end
	model.PrimaryPart = body
	local size = model:GetExtentsSize()
	local longest = math.max(size.X, size.Y, size.Z)
	if longest > 0 then
		model:ScaleTo(model:GetScale() * Config.Carry.ItemBackSize / longest * (if ShineRules.Of(m.Shine) then Config.Loot.Shine.Back else 1))
	end
	return model, body
end

-- O saco cresce com o valor (BagRules.Scale); torso = o tamanho do corpo de quem leva.
local function makeBag(anchored: boolean, m: any?, torso: Vector3?): (Model, BasePart)
	local model: Model
	local body: BasePart?
	local itemModel, itemBody = makeItemModel(m)
	if itemModel then
		model, body = itemModel, itemBody
	else
		local folder = ReplicatedStorage:FindFirstChild("Models3D")
		local template = folder and folder:FindFirstChild("Malote")
		if template and template:IsA("Model") then
			model = template:Clone()
			body = model.PrimaryPart or model:FindFirstChildWhichIsA("BasePart", true)
			model:ScaleTo(model:GetScale() * BagRules.Scale(weightOf(m), torso))
		end
	end
	if not model or not body then
		model = Instance.new("Model")
		local size = Config.Carry.BagSize
		local bodyPart = Instance.new("Part")
		bodyPart.Name = "Body"
		bodyPart.Size = Vector3.new(size[1], size[2], size[3])
		bodyPart.Color = BROWN
		bodyPart.Material = Enum.Material.Fabric
		bodyPart.Parent = model
		local strap = Instance.new("Part")
		strap.Name = "Strap"
		strap.Size = Vector3.new(size[1] + 0.1, size[2] * 0.18, size[3] + 0.1)
		strap.Color = GOLD
		strap.Material = Enum.Material.SmoothPlastic
		strap.CFrame = bodyPart.CFrame * CFrame.new(0, size[2] * 0.2, 0)
		strap.Parent = model
		local weld = Instance.new("WeldConstraint")
		weld.Part0 = bodyPart
		weld.Part1 = strap
		weld.Parent = strap
		model.PrimaryPart = bodyPart
		body = bodyPart
	end
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			d.Anchored = anchored
			d.CanCollide = false
			d.CanTouch = false
			d.CanQuery = anchored -- o malote caído precisa ser achado pelo prompt; o das costas não
			d.Massless = true
		end
	end
	local ore = if type(m) == "table" and m.Floor and not itemModel then LevelBook.Ores[m.Floor] else nil
	for _, d in if ore then model:GetDescendants() else {} do -- o tesouro de um andar: o pano na cor do minério, e a corda na escura
		local tone = if string.sub(d.Name, 1, 3) == "Bag" or d.Name == "Body" then ore.Tone[1] elseif string.sub(d.Name, 1, 4) == "Rope" or d.Name == "Strap" then ore.Tone[3] else nil
		if tone and d:IsA("BasePart") then
			d.Color = Color3.fromRGB(tone[1], tone[2], tone[3])
		end
	end
	model.Name = if anchored then "MaloteDrop" else "MaloteBack"
	model:SetAttribute("Load", if itemModel then "Item" else "Sack")
	local shine = if type(m) == "table" then ShineRules.Of(m.Shine) else nil
	if shine then -- item dourado ou arco-íris: a tela veste este aqui também (ShineFX)
		model:SetAttribute("Shine", shine)
		CollectionService:AddTag(model, "Shine")
	end
	return model, body :: BasePart
end

---------------------------------------------------------------------
-- Malote nas costas
---------------------------------------------------------------------

-- a caixa do modelo vista do lugar dele: o meio e o tamanho
local function boxOf(model: Model): (Vector3, Vector3)
	local at = model:GetPivot()
	local low, high = Vector3.one * math.huge, Vector3.one * -math.huge
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			local cf, half = at:ToObjectSpace(d.CFrame), d.Size / 2
			local x, y, z = cf.XVector * half.X, cf.YVector * half.Y, cf.ZVector * half.Z
			local reach = Vector3.new(math.abs(x.X) + math.abs(y.X) + math.abs(z.X), math.abs(x.Y) + math.abs(y.Y) + math.abs(z.Y), math.abs(x.Z) + math.abs(y.Z) + math.abs(z.Z))
			low, high = low:Min(cf.Position - reach), high:Max(cf.Position + reach)
		end
	end
	return (low + high) / 2, high - low
end

-- uma junta entre a e b que gira em volta de `at` (no mundo). Fica parada no servidor: quem mexe no Transform é cada tela (BagLife)
local function hinge(name: string, a: BasePart, b: BasePart, at: CFrame): Motor6D
	local joint = Instance.new("Motor6D")
	joint.Name = name
	joint.C0 = a.CFrame:ToObjectSpace(at)
	joint.C1 = b.CFrame:ToObjectSpace(at)
	joint.Part0, joint.Part1 = a, b
	joint.Parent = b
	return joint
end

-- O saco pende do ombro direito e o item vai no meio das costas, no lugar de descanso do BagRules. Uma junta só (BagJoint) prende tudo no
-- tronco, e as notas da boca do saco têm a delas (BagNotes): são as duas que o BagLife balança.
local function attachBack(character: Model, m: any?): Instance?
	local torso = character:FindFirstChild("UpperTorso") or character:FindFirstChild("Torso")
	if not (torso and torso:IsA("BasePart")) then
		return nil
	end
	local model, body = makeBag(false, m, torso.Size)
	local weight = weightOf(m)
	local seat: any
	if model:GetAttribute("Load") == "Item" then
		local mid, size = boxOf(model)
		seat = BagRules.Item(torso.Size, size, weight, mid)
	else
		seat = BagRules.Sack(torso.Size, weight)
	end
	model:SetAttribute("Weight", weight)
	model:SetAttribute("Reach", seat.Reach)
	local corner = torso.CFrame * seat.C0
	model:PivotTo(corner * seat.Model)
	local notes: BasePart? = nil
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") and d ~= body then
			local base = body
			if seat.Kind == "Sack" and string.sub(d.Name, 1, #BagRules.Parts.Notes) == BagRules.Parts.Notes then
				if notes then
					base = notes
				else
					notes = d
					hinge("BagNotes", body, d, corner * seat.Model * CFrame.new(0, BagRules.Mouth * seat.Size, 0))
					continue
				end
			end
			local weld = Instance.new("WeldConstraint")
			weld.Part0 = base
			weld.Part1 = d
			weld.Parent = d
		end
	end
	hinge("BagJoint", torso, body, corner)
	model.Parent = character
	return model
end

local function releaseVisuals(state: Carrier)
	for _, c in state.conns do
		c:Disconnect()
	end
	table.clear(state.conns)
	if state.bag then
		state.bag:Destroy()
		state.bag = nil
	end
	local character = state.character
	if character.Parent then
		character:SetAttribute("Carrying", 0)
		character:SetAttribute("Mala", nil)
		character:SetAttribute("Juros", nil)
		character:SetAttribute("Hot", nil)
		character:SetAttribute("Twice", nil)
		local humanoid = humanoidOf(character)
		local base = character:GetAttribute("FreeWalkSpeed") or baseSpeed(character) -- sem o malote o turbo da loja volta a valer (Economy)
		if humanoid and type(base) == "number" then
			humanoid.WalkSpeed = Indoors.Cap(character, base)
		end
	end
end

---------------------------------------------------------------------
-- Malote caído no chão
---------------------------------------------------------------------

local function groundPosition(at: Vector3): Vector3
	local c = Config.Carry
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	local ignore = { dropsFolder :: Instance? }
	for _, p in Players:GetPlayers() do
		table.insert(ignore, p.Character)
	end
	params.FilterDescendantsInstances = ignore
	params.RespectCanCollide = true -- o malote cai no chão de verdade, não em cima de enfeite ou gatilho sem colisão
	local result = Workspace:Raycast(at + Vector3.new(0, c.DropRayUp, 0), Vector3.new(0, -c.DropRayDown, 0), params)
	if result then
		return result.Position + Vector3.new(0, c.DropLift, 0)
	end
	return at - Vector3.new(0, c.DropFallback, 0)
end

type Dropped = { model: Model, m: any, done: boolean, blocked: { [number]: number } }

-- fim de um malote de invasão sem entrega (analytics): quem levava por último, se ainda estiver no servidor
local function logInvasionLost(m: any, result: string)
	local analytics = Registry.Analytics
	local carrier = if m.CarrierId then Players:GetPlayerByUserId(m.CarrierId) else nil
	if carrier and analytics and analytics.Log then
		analytics.Log(carrier, Config.Analytics.InvasionEnd, 0, { result = result })
	end
end

-- malote de invasão de volta para a vítima: o cofre nunca passa do tamanho, então o que não couber vai para a
-- carteira dela (com aviso), em vez de sumir
local function returnToVictim(victim: Player, amount: number)
	local economy = Registry.Economy
	if not economy then
		return
	end
	local added = tonumber(economy.AddVault(victim, amount)) or 0
	local overflow = math.floor(amount - added)
	if added >= 1 then
		notify(victim, "MALOTE_RETURNED", { amount = math.floor(added) }, "good")
	end
	if overflow >= 1 then
		economy.AddWallet(victim, overflow)
		notify(victim, "MALOTE_RETURNED_WALLET", { amount = overflow }, "good")
	end
end

-- o que volta de um malote de invasão: o tesouro de um andar, para o monte dele (Game/Floors); o dinheiro do cofre, para o cofre
local function restore(m: any, victim: Player, amount: number)
	if not m.Floor then
		returnToVictim(victim, amount)
	elseif Registry.Floors then
		Registry.Floors.Back(m, victim, amount)
	end
end

local function destroyDropped(d: Dropped)
	d.done = true
	d.model:Destroy()
end

-- o malote sumiu e ninguém ficou com a mala trancada dele: o Game/Malas devolve a vez a quem a ganhou
local function loseMala(m: any, owner: Player?)
	if m.Mala and Registry.Malas then
		local ok, err = pcall(Registry.Malas.Gone, m, owner)
		if not ok then
			warn("[Carry] Malas.Gone falhou:", err)
		end
	end
end

-- o tempo acabou: invasão volta para o cofre da vítima; assalto some
local function expireDropped(d: Dropped)
	if d.done then
		return
	end
	destroyDropped(d)
	loseMala(d.m)
	if CarryRules.OnExpire(d.m) == "return_to_vault" then
		-- se a vítima já saiu do servidor o dinheiro se perde (o save dela já foi gravado sem ele)
		local victim = if d.m.VictimId then Players:GetPlayerByUserId(d.m.VictimId) else nil
		if victim then
			restore(d.m, victim, d.m.Amount)
		end
		logInvasionLost(d.m, if victim then "returned" else "lost")
	elseif d.m.Neighbor then
		logInvasionLost(d.m, "lost")
	end
end

-- a dona pegou de volta o que um ladrão rival levava da casa dela: volta tudo, e mais um tanto
local function reward(player: Player, m: any)
	local extra = CarryRules.Extra(m)
	if extra >= 1 and Registry.Economy then
		Registry.Economy.AddWallet(player, extra)
		notify(player, "RIVAL_BACK", { amount = extra }, "good")
	end
end

local function onPickup(d: Dropped, player: Player)
	if d.done or not player.Parent then
		return
	end
	if Registry.RateLimit and not Registry.RateLimit.Allow(player, "PickBag", Config.Carry.PickRate) then
		return
	end
	-- o Triggered pode vir de longe (cliente modificado): confere a distância até o malote no chão
	local root = rootOf(player.Character)
	if not root or (root.Position - d.model:GetPivot().Position).Magnitude > Config.Carry.PromptDistance + Config.Carry.DistanceSlack then
		return
	end
	local blockedUntil = d.blocked[player.UserId]
	if blockedUntil and os.clock() < blockedUntil then
		return
	end
	-- o malote do Banco Cofrão pede no chão o mesmo que pede lá dentro: senão era só alguém derrubar um para a conta nova
	local may, missing = CofraoRules.MayPick(d.m, dataOf(player))
	if not may then
		if missing then
			notify(player, missing, nil, "bad")
		end
		return
	end
	local action = CarryRules.OnPickup(d.m, player.UserId)
	if action == "return_to_vault" then
		destroyDropped(d)
		restore(d.m, player, d.m.Amount)
		reward(player, d.m)
		logInvasionLost(d.m, "returned")
		return
	end
	-- "carry": só consome o malote do chão se o jogador realmente puder carregar
	local m = table.clone(d.m)
	m.PickedAt = os.clock()
	m.PickPos = d.model:GetPivot().Position
	local given, why = Carry.Give(player, m)
	if given then
		destroyDropped(d)
	elseif why then
		notify(player, why, nil, "bad") -- o motivo de verdade (já carregando, tonto)
	end
end

local function spawnDropped(m: any, at: Vector3, blockedUserId: number?)
	local folder = dropsFolder
	if not folder then
		return
	end
	local model, body = makeBag(true, m)
	model.Name = "MaloteDrop"
	-- o DropLift é do saco do tamanho 1: o maior sobe na mesma medida, para não entrar no chão
	local lift = if model:GetAttribute("Load") == "Sack" then Config.Carry.DropLift * (BagRules.Scale(weightOf(m)) - 1) else 0
	model:PivotTo(CFrame.new(groundPosition(at) + Vector3.new(0, lift, 0)))
	model:SetAttribute("Amount", m.Amount)
	model:SetAttribute("Kind", m.Kind)
	model:SetAttribute("Neighbor", m.Neighbor) -- não é de ninguém daqui: não fica trancado dentro da casa (Home)
	if m.Kind == "loot" then
		model:SetAttribute("Item", m.Item)
		model:SetAttribute("Rarity", m.Rarity)
	end
	model:SetAttribute("Mala", m.Mala) -- a mala trancada, deitada ao lado (MalaHand)

	local light = Instance.new("PointLight")
	light.Color = GOLD
	light.Range = Config.Carry.LightRange
	light.Brightness = Config.Carry.LightBrightness
	light.Parent = body

	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "Prompt"
	prompt.ActionText = "Pegar"
	prompt.ObjectText = "Malote"
	prompt.HoldDuration = Config.Carry.PickHold
	prompt.MaxActivationDistance = Config.Carry.PromptDistance
	prompt.RequiresLineOfSight = false
	prompt:SetAttribute("For", "All")
	prompt:SetAttribute("ActionKey", "PROMPT_PICKUP")
	prompt:SetAttribute("ObjectKey", "PROMPT_MALOTE")
	prompt.Parent = body

	local d: Dropped = { model = model, m = m, done = false, blocked = {} }
	if blockedUserId then
		d.blocked[blockedUserId] = os.clock() + Config.Carry.DropTime
	end
	prompt.Triggered:Connect(function(who: Player)
		onPickup(d, who)
	end)
	model.Parent = folder
	task.delay(Config.Carry.DropTime, expireDropped, d)
end

-- um saco que não estava nas costas de ninguém daqui (o que o ladrão rival largou), no chão em `at`
function Carry.Spill(m: any, at: Vector3)
	if type(m) == "table" and type(m.Amount) == "number" and m.Amount > 0 then
		spawnDropped(m, at)
	end
end

-- quem tem este UserId no servidor (a conferência ao vivo troca por um jogador falso)
function Carry.PlayerOf(userId: number): Player?
	return Players:GetPlayerByUserId(userId)
end

-- Devolve `amount` deste malote a quem era o dono: a vítima do cofre, ou o item para a vitrine (o dinheiro de loja some). Diz o destino
-- (CarryRules.OnPolice) e se voltou
local function giveBack(m: any, amount: number): (string, boolean)
	local action = CarryRules.OnPolice(m)
	local restored = false
	if action == "return_to_vault" then
		-- se a vítima já saiu do servidor o dinheiro se perde (o save dela já foi gravado sem ele)
		local victim = if m.VictimId then Carry.PlayerOf(m.VictimId) else nil
		if victim then
			restore(m, victim, amount)
			restored = true
		end
	elseif action == "return_to_showcase" then
		local loot = Registry.Loot
		if loot and type(loot.Restore) == "function" and type(m.ShopId) == "string" and type(m.Slot) == "number" and type(m.Round) == "number" then
			local ok, result = pcall(loot.Restore, m.ShopId, m.Slot, m.Round)
			if ok then
				restored = result == true
			else
				warn("[Carry] Loot.Restore falhou:", result)
			end
		end
	end
	return action, restored
end

-- A polícia nocauteou quem levava o malote: ele não vai para o chão, quem decide o destino é o CarryRules.OnPolice.
local function policeRecover(player: Player, m: any)
	local action, restored = giveBack(m, m.Amount)
	if action == "return_to_vault" or m.Neighbor then
		logInvasionLost(m, if restored then "returned" else "lost")
	end
	notify(player, if m.Kind == "loot" then "POLICE_RECOVERED_ITEM" else "POLICE_RECOVERED", nil, "bad")
	local analytics = Registry.Analytics
	if analytics and analytics.Log then
		local ok, err = pcall(analytics.Log, player, Config.Analytics.PoliceRecovered, math.floor(m.Amount), {
			kind = tostring(m.Kind),
			shop = tostring(m.ShopId or ""),
			back = tostring(restored or action == "return_to_vault"),
		})
		if not ok then
			warn("[Carry] Analytics.Log falhou:", err)
		end
	end
end

-- o malote apreendido na cadeia ficou mesmo com a polícia: o destino de sempre (leaving = a pessoa está saindo do jogo: a mala dela volta para
-- a vez dela)
function Carry.Recover(player: Player, m: any, leaving: boolean?)
	loseMala(m, if leaving and m.MalaFor == player.UserId then player else nil)
	policeRecover(player, m)
end

-- a parte do malote que volta para o dono quando quem levava fugiu da cadeia com o resto
function Carry.ReturnPart(m: any, amount: number)
	giveBack(m, amount)
end

---------------------------------------------------------------------
-- Dar, derrubar, entregar
---------------------------------------------------------------------

function Carry.IsCarrying(player: Player): boolean
	return carriers[player] ~= nil
end

function Carry.Get(player: Player): any?
	local state = carriers[player]
	return if state then state.m else nil
end

-- Derruba o malote onde o jogador está (ou onde estava, se o personagem já sumiu).
function Carry.Drop(player: Player, reason: string)
	local state = carriers[player]
	if not state or (reason == "upstairs" and state.m.Kind ~= "invasion") then
		return
	end
	carriers[player] = nil -- primeiro: um segundo Drop/Deliver no mesmo instante não encontra nada
	local root = rootOf(state.character)
	local at = if root and root.Parent then root.Position else state.lastPos
	releaseVisuals(state)
	if Registry.Haul then
		Registry.Haul.Lost(player, state.m, reason) -- perdeu o saco: a mão esfria
	end
	if state.m.Kind == "treasure" then -- nunca fica no chão nem com a polícia: volta para o mostruário do dono
		if Registry.Treasures then
			Registry.Treasures.Back(state.m, player, reason)
		end
		return
	end
	if reason == "upstairs" then -- a porta da casa fechou com ele num andar de cima (Game/Home): o que era da casa fica nela
		local _, restored = giveBack(state.m, state.m.Amount)
		logInvasionLost(state.m, if restored then "returned" else "lost")
		notify(player, "FLOOR_LATE", nil, "bad")
		return
	end
	if reason == "police" then
		if Registry.Jail and Registry.Jail.Seize(player, state.m) then
			return -- foi para a cadeia (Game/Jail): o malote fica apreendido lá, e é ela que chama o Recover ou o ReturnPart
		end
		loseMala(state.m)
		policeRecover(player, state.m)
		return
	end
	local blocked = if reason == "teleport" or reason == "timeout" then player.UserId else nil
	spawnDropped(state.m, at, blocked)
	if reason == "knocked" then
		notify(player, "MALOTE_LOST", nil, "bad")
	elseif reason == "timeout" then
		notify(player, "MALOTE_TIMEOUT", nil, "bad")
	elseif reason == "teleport" then
		notify(player, "MALOTE_TELEPORT", nil, "bad")
	end
end

-- Põe o malote nas costas. Devolve (true) ou (false, chave do aviso para o jogador ou nil se não há o que dizer).
function Carry.Give(player: Player, m: any): (boolean, string?)
	if not player.Parent then
		return false, nil
	end
	if carriers[player] then
		return false, "ALREADY_CARRYING"
	end
	if type(m) ~= "table" or type(m.Amount) ~= "number" or m.Amount ~= m.Amount or m.Amount <= 0 then
		return false, nil
	end
	local character = player.Character
	local root = rootOf(character)
	local humanoid = humanoidOf(character)
	if not (character and character.Parent and root and humanoid) then
		return false, nil
	end
	if character:GetAttribute("Knocked") == true then
		return false, "MALOTE_KNOCKED"
	end
	-- na tirolesa não se pega malote (Task 28): nenhum malote anda no cabo (quem carrega já não sobe nela)
	if Registry.Zipline and Registry.Zipline.IsRiding(player) then
		return false, "ZIPLINE_RIDING"
	end
	if Registry.Race and Registry.Race.IsRacing(player) then
		return false, nil -- na corrida (Game/Race) ninguém leva nada: todo roubo termina aqui, então isto fecha todos
	end
	if Registry.Wheel and Registry.Wheel.IsRiding(player) then
		return false, "WHEEL_RIDING" -- nem sentado na roda-gigante, nem no ar de guarda-sol
	end
	-- sem a velocidade base o -25% seria aplicado em cima da velocidade já reduzida a cada passo do laço
	if baseSpeed(character) == nil then
		character:SetAttribute("BaseWalkSpeed", humanoid.WalkSpeed)
	end

	local record = table.clone(m)
	record.PickedAt = record.PickedAt or os.clock()
	record.PickPos = record.PickPos or root.Position
	record.CarrierId = player.UserId -- quem leva agora (analytics do fim da invasão)
	if m.PickedAt == nil and Registry.Malas then -- roubo novo (o malote pego do chão já traz a hora): às vezes vem uma mala trancada junto
		local ok, err = pcall(Registry.Malas.Roll, player, record)
		if not ok then
			warn("[Carry] Malas.Roll falhou:", err)
		end
	end

	local state: Carrier = {
		m = record,
		track = { Strikes = 0 },
		bag = nil,
		character = character,
		lastPos = root.Position,
		conns = {},
		run = if Registry.Haul then Registry.Haul.Begin(player, record) else nil,
	}
	carriers[player] = state

	humanoid:UnequipTools() -- a arma vai para a mochila
	humanoid.WalkSpeed = Indoors.Cap(character, carrySpeed(character, humanoid))
	character:SetAttribute("Hot", if state.run and state.run.Step > 0 then state.run.Step else nil) -- antes do Carrying: a tela lê os três juntos
	character:SetAttribute("Twice", if state.run and state.run.Double then true else nil)
	character:SetAttribute("Carrying", worth(player, record)) -- quanto vale para ele: num nível alto da base, o mesmo roubo vale mais
	character:SetAttribute("MalaFrom", nil)
	character:SetAttribute("Mala", record.Mala) -- a mala vai na mão esquerda: cada tela a desenha (MalaHand)
	-- este malote é uma vingança dele? O número do carimbo: "COM JUROS!" bate no saco na tela de todos (RevengeFX)
	character:SetAttribute("Juros", if record.Revenge and record.Revenge.For == player.UserId then record.Revenge.Stamp else nil)
	state.bag = attachBack(character, record)

	-- enquanto carrega, ferramenta que aparecer no personagem volta para a mochila
	table.insert(
		state.conns,
		character.ChildAdded:Connect(function(child)
			if child:IsA("Tool") then
				task.defer(function()
					if carriers[player] == state and humanoid.Parent then
						humanoid:UnequipTools()
					end
				end)
			end
		end)
	)
	-- personagem removido (respawn) ou morto: o malote cai onde estava
	table.insert(
		state.conns,
		player.CharacterRemoving:Connect(function()
			local r = rootOf(state.character)
			if r then
				state.lastPos = r.Position
			end
			Carry.Drop(player, "left")
		end)
	)
	table.insert(
		state.conns,
		humanoid.Died:Connect(function()
			Carry.Drop(player, "knocked")
		end)
	)

	if Registry.Remotes then
		Registry.Remotes.Effect:FireAllClients("BagGlow", character)
	end
	return true, nil
end

-- Soma `amount` no malote que já está nas costas. load = o peso novo (0 a 1): o saco só é trocado quando ele muda. false = não tem malote
function Carry.Add(player: Player, amount: number, load: number?): boolean
	local state = carriers[player]
	if not state or type(amount) ~= "number" or not (amount > 0 and amount < math.huge) then
		return false
	end
	state.m.Amount += amount
	if load ~= nil and load ~= state.m.Load then
		state.m.Load = load
		if state.bag then
			state.bag:Destroy() -- antes do novo: a tela (BagLife) larga um e pega o outro
		end
		state.bag = attachBack(state.character, state.m)
	end
	state.character:SetAttribute("Carrying", worth(player, state.m)) -- por último: é ele que acende o brilho (FX) no saco novo
	return true
end

local function mergeDrops(data: any, out: any): boolean
	local pistonGained = false
	for id, n in out.Decoders do
		data.Decoders[id] = (data.Decoders[id] or 0) + n
	end
	for id, n in out.Pistons do
		data.Pistons[id] = (data.Pistons[id] or 0) + n
		if n > 0 then
			pistonGained = true
		end
	end
	data.Parts = (data.Parts or 0) + out.Parts
	for id in out.Blueprints do
		data.Blueprints[id] = true
	end
	return pistonGained
end

local function deliver(player: Player, state: Carrier)
	local data = dataOf(player)
	local root = rootOf(state.character)
	if not data then
		Carry.Drop(player, "teleport")
		return
	end
	carriers[player] = nil
	local m = state.m
	releaseVisuals(state)
	if m.Kind == "treasure" then -- tirado do mostruário de outra pessoa: não é dinheiro nem conta como roubo de loja (Game/Treasures)
		if Registry.Treasures then
			Registry.Treasures.Arrived(player, m)
		end
		return
	end

	local stats = data.Stats
	local first = (stats.Delivered or 0) == 0
	local drops = { Decoders = {}, Pistons = {}, Parts = 0, Blueprints = {} }
	local origin = "invasion"

	-- o que veio das lojas rende mais para quem tem bônus (Game/Bonus); o dinheiro do cofre de outro jogador, não
	local value = worth(player, m)
	local paid = if Registry.Bonus and m.Kind ~= "invasion" then Registry.Bonus.Pay(player, "Rob", value) else value
	-- as páginas fechadas do álbum pagam a mais no item de vitrine, por fora do bônus (nunca no caixa)
	paid += if m.Kind == "loot" and Registry.Album then Registry.Album.Extra(player, value) else 0
	-- por último a mão quente e o dobro do dia, cada um sobre o que o malote já pagaria: somam, nunca um em cima do outro (no pior caso, 2,5 vezes)
	local run = if Registry.Haul then Registry.Haul.Pay(player, m, state.run, paid) else nil
	paid += if run then run.Extra else 0
	if Registry.Economy then
		Registry.Economy.AddWallet(player, paid)
	end
	if Registry.Ranking then -- entrega é dinheiro ganho (a devolução ao dono, no returnToVictim, não é)
		local ranked, why = pcall(Registry.Ranking.Earned, player, paid)
		if not ranked then
			warn("[Carry] Ranking.Earned falhou:", why)
		end
		if Registry.Ranking.Heist then -- os ladrões da semana: cada roubo entregue vale um, do caixa da Pastelaria ao Banco
			ranked, why = pcall(Registry.Ranking.Heist, player)
			if not ranked then
				warn("[Carry] Ranking.Heist falhou:", why)
			end
		end
	end
	if m.Kind == "loot" then
		origin = m.ShopId or "loot"
	elseif m.Kind == "shop" and m.ShopId then
		origin = m.ShopId
		local ok, result = true, drops
		if not m.Plain then -- Plain: o dinheiro que sobrou de um item na fuga da cadeia, que não traz peça
			ok, result = pcall(Drops.Roll, m.ShopId, rng, { Weapons = data.Weapons, Blueprints = data.Blueprints })
		end
		if ok then
			drops = result
			if mergeDrops(data, drops) and Registry.Plots then
				Registry.Plots.Rebuild(player)
			end
		else
			warn("[Carry] Drops.Roll falhou:", result)
		end
	end
	local statKey = CarryRules.StatFor(m.Kind)
	if m.Kind == "shop" and not m.ShopId then
		statKey = "Invasions" -- registro de loja sem loja: contava como invasão antes
	end
	stats[statKey] = (stats[statKey] or 0) + 1
	stats.Delivered = (stats.Delivered or 0) + 1
	if first and Registry.Newcomer and Registry.Newcomer.Rest then -- as notas do caminho que ele não pegou: com elas dá para a primeira arma
		local fine, why = pcall(Registry.Newcomer.Rest, player)
		if not fine then
			warn("[Carry] Newcomer.Rest falhou:", why)
		end
	end

	local amount = math.floor(paid)
	if Registry.Remotes then
		local payload: { [string]: any } = { amount = amount, base = math.floor(value), drops = drops, origin = origin, rival = m.Rival } -- base = sem o bônus; rival = de quem foi tomado
		local near = if Registry.Friends and m.Kind ~= "invasion" then Registry.Friends.State(player) else nil -- nil também com o Config.Friends desligado
		payload.friends = near and near.Ids -- o cartão conta de onde veio o a mais
		payload.run = run
		if m.Kind == "loot" then
			payload.item, payload.rarity, payload.shine = m.Item, m.Rarity, ShineRules.Of(m.Shine)
			payload.trophy = if Registry.Trophies then Registry.Trophies.OnDelivered(player, m.Item, m.Shine) else nil -- a primeira vez vai para a estante
			payload.album = if Registry.Album then Registry.Album.OnDelivered(player, payload.trophy) else nil -- e a figurinha dela para o álbum
		end
		if Registry.Treasures then -- o item vai para o mostruário da frente da base e passa a render
			payload.treasure = Registry.Treasures.OnDelivered(player, m)
		end
		if Registry.Malas then -- a mala trancada vai para a bancada do Zé Gazua
			local kept, got = pcall(Registry.Malas.OnDelivered, player, m)
			if kept then
				payload.mala = got
			else
				warn("[Carry] Malas.OnDelivered falhou:", got)
			end
		end
		if Registry.RareArms then -- a arma rara daquele lugar: saiu, ou quanto falta
			local kept, got = pcall(Registry.RareArms.OnDelivered, player, m)
			if kept then
				payload.arm = got
			else
				warn("[Carry] RareArms.OnDelivered falhou:", got)
			end
		end
		if Registry.Haul then -- a entrega marcada: saiu o prêmio dela, ou quantas faltam. Uma arma rara aparece como as outras
			payload.mark = Registry.Haul.Delivered(player)
			local won = payload.mark and payload.mark.Won
			if won and won.kind == "Arm" and not (payload.arm and payload.arm.Won) then
				payload.arm = { Id = won.id, Won = true, Have = 1, Need = 1, Buy = payload.mark.Buy }
			end
		end
		if Registry.Tomorrow then -- a terceira entrega da vida dá a mala do amanhã, uma vez (depois da mala deste malote, que pega o lugar primeiro)
			local kept, got = pcall(Registry.Tomorrow.OnDelivered, player)
			if kept then
				payload.tomorrow = got
			else
				warn("[Carry] Tomorrow.OnDelivered falhou:", got)
			end
		end
		if Registry.Revenge then -- invadiu quem tinha roubado a casa dele: o extra da vingança cai agora, uma vez só
			local fine, got = pcall(Registry.Revenge.OnDelivered, player, m)
			if fine then
				payload.revenge = got
			else
				warn("[Carry] Revenge.OnDelivered falhou:", got)
			end
		end
		if Registry.Crown and Registry.Crown.OnDelivered then -- frente coroa: o saco veio da base da coroa: ela é de quem o entregou
			local fine, got = pcall(Registry.Crown.OnDelivered, player, m)
			if fine then
				payload.crown = got
			else
				warn("[Carry] Crown.OnDelivered falhou:", got)
			end
		end
		if Registry.Club then -- o convite da comunidade ou o lembrete de curtir: antes da nota rápida, porque quem pergunta primeiro fica com a visita
			payload.club = Registry.Club.Ask(player, amount)
		end
		if Registry.Feedback and Registry.Feedback.Ask then -- a nota rápida: esta entrega é a hora de perguntar? (quase sempre não)
			local fine, got = pcall(Registry.Feedback.Ask, player, amount)
			payload.rate = if fine then got else nil
		end
		Registry.Remotes.Event:FireClient(player, "Delivered", payload)
		if first then
			local given, level = pcall(function(): number? -- a base sobe um nível de presente
				return if Registry.Newcomer then Registry.Newcomer.Gift(player) else nil
			end)
			if not given then
				warn("[Carry] Newcomer.Gift falhou:", level)
			end
			Registry.Remotes.Event:FireClient(player, "FirstDelivery", { gift = if given then level else nil })
		end
		if root then
			Registry.Remotes.Effect:FireAllClients("CashRain", root.Position)
		end
	end
	-- ganchos de outros sistemas: um erro neles não pode pular o Push (a tela ficaria sem o dinheiro novo)
	local ok, err = pcall(function()
		if Registry.Tutorial and Registry.Tutorial.OnEvent then
			Registry.Tutorial.OnEvent(player, "Delivered", { amount = amount, origin = origin })
		end
	end)
	if not ok then
		warn("[Carry] Tutorial.OnEvent falhou:", err)
	end
	ok, err = pcall(function()
		if Registry.Analytics and Registry.Analytics.Log then
			if m.Rival then
				Registry.Analytics.Log(player, Config.Rivals.Event, amount, { shop = origin, rival = tostring(m.Rival) })
			elseif m.Kind == "loot" then
				Registry.Analytics.Log(player, Config.Analytics.Loot, amount, { shop = origin, rarity = tostring(m.Rarity), item = tostring(m.Item) })
			elseif m.Kind == "shop" then
				local shop = ShopBook.Any(origin)
				Registry.Analytics.Log(player, Config.Analytics.Heist, amount, { shop = origin, zone = tostring(shop and shop.Zone or 0) })
			else
				Registry.Analytics.Log(player, Config.Analytics.InvasionEnd, 1, { result = "home" })
			end
		end
	end)
	if not ok then
		warn("[Carry] Analytics.Log falhou:", err)
	end
	if Registry.Missions then -- sem o bônus: a missão pede o mesmo tanto de viagens a todo mundo
		Registry.Missions.Delivered(player, m, math.floor(m.Amount))
	end
	if Registry.Cards then -- de noite, a que veio de uma loja conta para o desenho Gato
		Registry.Cards.Delivered(player, m)
	end
	if Registry.Gangs then -- os pontos da quadrilha: o que foi roubado, nunca quanto valeu
		Registry.Gangs.Delivered(player, m)
	end
	if Registry.Neighbors then -- a vingança num vizinho que está fora do jogo pagou? (medição)
		Registry.Neighbors.Avenged(player, m)
	end
	if Registry.Economy then
		Registry.Economy.Push(player)
	end
end

---------------------------------------------------------------------
-- Laço de checagem
---------------------------------------------------------------------

local function step(player: Player, state: Carrier, now: number)
	local character = state.character
	local humanoid = humanoidOf(character)
	local root = rootOf(character)
	if not (character.Parent and humanoid and root) then
		Carry.Drop(player, "left") -- personagem sumiu: cai na última posição conhecida
		return
	end
	if character:GetAttribute("Knocked") == true then
		Carry.Drop(player, "knocked")
		return
	end
	local speed = carrySpeed(character, humanoid)
	if CarryRules.Check(state.track, root.Position, now, speed) == "drop" then
		Carry.Drop(player, "teleport")
		return
	end
	state.lastPos = root.Position
	if CarryRules.Expired(state.m.PickedAt, now) then
		Carry.Drop(player, "timeout")
		return
	end
	-- o tropeço ou o arranque da perseguição e o teto de dentro das lojas (as conferências daqui seguem na velocidade de sempre)
	local pace = Indoors.Cap(character, speed * Pace.Of(character))
	if math.abs(humanoid.WalkSpeed - pace) > 0.001 then
		humanoid.WalkSpeed = pace -- mantém o -25% mesmo se a velocidade base mudar
	end
	local plots = Registry.Plots
	local plot = plots and plots.Of(player)
	if plot and plots.IsInside(player, plot) then
		local distance = (root.Position - state.m.PickPos).Magnitude
		if now - state.m.PickedAt >= CarryRules.MinDeliveryTime(distance, speed) then
			deliver(player, state)
		else
			Carry.Drop(player, "teleport") -- chegou rápido demais para ser verdade
		end
	end
end

-- o jogo levou o jogador de um lugar a outro (esconderijo, bueiro): a checagem de teleporte recomeça dali e a distância da
-- entrega não conta esse pulo
function Carry.Shift(player: Player, delta: Vector3)
	local state = carriers[player]
	if not state then
		return
	end
	state.track.LastPos, state.track.LastT = nil, nil
	state.m.PickPos += delta
	state.lastPos += delta
end

function Carry.OnPlayerRemoving(player: Player)
	local m = Carry.Get(player)
	if m and m.MalaFor == player.UserId then
		loseMala(m, player) -- saiu do jogo com a própria mala na mão: ela não fica no chão, e na volta ele ainda a ganha
	end
	Carry.Drop(player, "left")
end

function Carry.Init()
	local folder = Workspace:FindFirstChild("Drops")
	if not folder then
		folder = Instance.new("Folder")
		folder.Name = "Drops"
		folder.Parent = Workspace
	end
	dropsFolder = folder
	rng = Rng.new(math.floor(os.clock() * 1e6) + os.time())

	task.spawn(function()
		while true do
			task.wait(Config.Carry.CheckEvery)
			local now = os.clock()
			local list = {}
			for player, state in carriers do
				table.insert(list, { player, state })
			end
			for _, entry in list do
				local player, state = entry[1], entry[2]
				if carriers[player] == state then
					local ok, err = pcall(step, player, state, now)
					if not ok then
						warn("[Carry] erro no laço:", err)
					end
				end
			end
		end
	end)
end

return Carry
