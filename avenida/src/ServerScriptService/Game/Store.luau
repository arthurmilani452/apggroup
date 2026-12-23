--[[
	Store (servidor): a loja de Robux. Quem cobra é o Roblox; daqui sai só o que foi comprado, e só visual.
	  • passes (VIP e Skate de estilo): o servidor pergunta ao Roblox na entrada e logo depois da compra. O aviso de compra sozinho não
	    vale nada, e a posse nunca vai para o save: reembolso e compra pelo site funcionam sem mexer aqui;
	  • produto (Festa na Avenida): o recibo e a festa a dar entram JUNTOS no save, e a compra só é confirmada depois de gravada. O
	    Roblox pergunta de novo até ouvir o sim: o mesmo recibo nunca dá duas festas, e uma festa paga que não aconteceu (o servidor
	    caiu, a pessoa saiu com ela na fila) acontece na próxima entrada. Uma festa por vez no servidor;
	  • servidor privado: compra-se na página do jogo (a tela só mostra onde);
	  • o estilo do skate (vai para o save) e a pose do VIP, pedidos pela tela no remoto Store.
	Com os IDs em 0 (Config.Store.Items) nada é vendido nem perguntado.
	  Store.Make(deps)            - a conta toda, com o mundo de fora em deps (o store_spec testa com um mundo falso)
	  Store.State(player)         - { Vip, Skate, Style, Owed } para o State
	  Store.Has(player, key)      - tem o passe? ("Vip" | "Skate")
	  Store.StyleOf(player)       - o estilo do skate que aparece agora
	  Store.OnLoaded(player) / Store.OnReady(player) (já nasceu) / Store.OnPlayerRemoving(player)
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Rules = require(ReplicatedStorage.Shared.StoreRules)
local Registry = require(script.Parent.Registry)

local Store = { Warn = warn :: (...any) -> () } -- o teste troca o aviso para conferir que ele saiu

export type Deps = {
	Cfg: any,
	Now: () -> number,
	PlayerById: (id: number) -> any?,
	Profile: (player: any) -> any?, -- o perfil carregado (Data.Get)
	Save: (player: any) -> boolean, -- grava agora e espera; true só se gravou
	Owns: (player: any, passId: number) -> boolean, -- pergunta ao Roblox (pode dar erro)
	Prompt: (player: any, kind: string, id: number) -> (), -- abre a janela de compra do Roblox
	Allow: (player: any) -> boolean, -- a taxa de pedidos
	Changed: (player: any) -> (), -- manda o State
	Granted: (player: any, key: string, bought: boolean) -> (), -- o passe passou a valer (bought = acabou de comprar)
	Party: (player: any, seconds: number) -> (), -- a festa na tela de todo mundo
	Notify: (player: any, key: string) -> (),
	Pose: (player: any) -> boolean, -- faz a pose para todos; false = agora não dá
	Restyle: (player: any, style: string) -> (), -- troca o skate que já está nos pés
	Later: (seconds: number, fn: () -> ()) -> (),
}
type Seat = { owned: { [string]: boolean }, posedAt: number?, gone: boolean }

-- um erro num aviso ou num enfeite nunca desfaz uma compra
local function try(what: string, fn: (...any) -> ...any, ...: any): (boolean, any)
	local ok, result = pcall(fn, ...)
	if not ok then
		Store.Warn("[Store] " .. what .. " falhou:", result)
	end
	return ok, result
end

function Store.Make(deps: Deps)
	local system = {}
	local cfg = deps.Cfg
	local seats: { [any]: Seat } = {}
	local unsaved: { [string]: boolean } = {} -- recibos que estão na memória mas ainda não foram gravados
	local queue: { any } = {}
	local running = false

	local function seatOf(player: any): Seat
		local seat = seats[player]
		if not seat then
			seat = { owned = {}, gone = false }
			seats[player] = seat
		end
		return seat
	end

	-- o perfil, se dá para gravar nele agora
	local function writable(player: any): any?
		local profile = deps.Profile(player)
		return if profile and profile.CanSave == true and profile.Final ~= true then profile else nil
	end

	---------------------------------------------------------------------
	-- Os passes
	---------------------------------------------------------------------
	function system.Has(player: any, key: string): boolean
		local seat = seats[player]
		return seat ~= nil and seat.owned[key] == true
	end

	function system.StyleOf(player: any): string
		local profile = deps.Profile(player)
		local store = profile and profile.Data.Store
		return Rules.Style(cfg, system.Has(player, "Skate"), if type(store) == "table" then store.Style else nil)
	end

	local function grant(player: any, key: string, bought: boolean)
		local seat = seatOf(player)
		if seat.owned[key] then
			return
		end
		seat.owned[key] = true
		try("o passe " .. key, deps.Granted, player, key, bought)
		try("o State", deps.Changed, player)
	end

	-- pergunta ao Roblox. Com erro (ou, logo depois da compra, ainda sem o passe), tenta de novo algumas vezes
	local function check(player: any, seat: Seat, key: string, bought: boolean, attempt: number)
		if seat.gone or seat.owned[key] then
			return
		end
		local ok, owns = pcall(deps.Owns, player, cfg.Items[key].Id)
		if seat.gone then
			return -- saiu enquanto o Roblox respondia
		end
		if ok and owns == true then
			grant(player, key, bought)
		elseif (not ok or bought) and attempt < cfg.CheckTries then
			deps.Later(cfg.CheckWait, function()
				check(player, seat, key, bought, attempt + 1)
			end)
		end
	end

	-- a janela de compra de um passe fechou
	function system.OnPass(player: any, passId: any, bought: any)
		local key = Rules.ById(cfg, "Pass", passId)
		if key and bought == true and deps.Profile(player) then
			check(player, seatOf(player), key, true, 1)
		end
	end

	---------------------------------------------------------------------
	-- A festa
	---------------------------------------------------------------------
	local function nextParty()
		running = false
		while #queue > 0 do
			local player = table.remove(queue, 1)
			local profile = writable(player)
			if profile and Rules.TakeParty(profile.Data) then
				running = true
				try("a festa", deps.Party, player, cfg.Items.Party.Seconds)
				deps.Later(cfg.Items.Party.Seconds + cfg.Items.Party.Gap, nextParty)
				return
			end
		end
	end

	local function enqueue(player: any)
		table.insert(queue, player)
		if running then
			try("o aviso da fila", deps.Notify, player, "PARTY_WAIT")
		else
			nextParty()
		end
	end

	-- o recibo de um produto: true = entregue (o Roblox fica com o Robux e não pergunta mais); false = pergunte de novo depois
	function system.Receipt(info: any): boolean
		local purchase = type(info) == "table" and info.PurchaseId
		if type(purchase) ~= "string" or purchase == "" or Rules.ById(cfg, "Product", info.ProductId) ~= "Party" then
			return false
		end
		local player = deps.PlayerById(info.PlayerId)
		local profile = player and writable(player)
		if not profile then
			return false
		end
		if Rules.HasReceipt(profile.Data, purchase) then
			if not unsaved[purchase] then
				return true -- já estava gravado: só faltava o Roblox ouvir
			end
		else
			unsaved[purchase] = true
			Rules.AddParty(cfg, profile.Data, purchase)
		end
		if not deps.Save(player) then
			return false -- fica no save da memória; a próxima pergunta grava e confirma
		end
		if unsaved[purchase] then -- duas perguntas juntas: só uma põe a festa na fila
			unsaved[purchase] = nil
			enqueue(player)
		end
		return true
	end

	---------------------------------------------------------------------
	-- Os pedidos da tela
	---------------------------------------------------------------------
	local function buy(player: any, key: any): (boolean, string?)
		if not Rules.ForSale(cfg, key) or cfg.Items[key].Kind == "Page" then
			return false, "STORE_SOON"
		end
		local it = cfg.Items[key]
		if it.Kind == "Pass" then
			local ok, owns = pcall(deps.Owns, player, it.Id)
			if system.Has(player, key) or (ok and owns == true) then
				grant(player, key, true) -- comprou pelo site: vale sem cobrar de novo
				return false, "STORE_OWNED"
			end
		elseif not writable(player) then
			return false, "STORE_FAILED" -- sem poder gravar o recibo, nem começa a venda
		end
		deps.Prompt(player, it.Kind, it.Id)
		return true, nil
	end

	local function style(player: any, id: any): (boolean, string?)
		if not system.Has(player, "Skate") then
			return false, "STORE_NOT_YOURS"
		end
		local profile = deps.Profile(player)
		if not profile or type(id) ~= "string" or not cfg.Skates.Styles[id] then
			return false, "STORE_FAILED"
		end
		if type(profile.Data.Store) ~= "table" then
			profile.Data.Store = {}
		end
		profile.Data.Store.Style = id
		try("o skate", deps.Restyle, player, id)
		try("o State", deps.Changed, player)
		return true, nil
	end

	local function pose(player: any): (boolean, string?)
		if not system.Has(player, "Vip") then
			return false, "STORE_NOT_YOURS"
		end
		local seat = seatOf(player)
		if seat.posedAt and deps.Now() - seat.posedAt < cfg.Vip.PoseEvery then
			return false, "VIP_POSE_WAIT"
		end
		if not deps.Pose(player) then
			return false, "VIP_POSE_NOT_NOW"
		end
		seat.posedAt = deps.Now()
		return true, nil
	end

	local actions: { [string]: (any, any) -> (boolean, string?) } = { Buy = buy, Style = style, Pose = pose }

	function system.Request(player: any, action: any, id: any): (boolean, string?)
		local run = if type(action) == "string" then actions[action] else nil
		if not run or not deps.Allow(player) then
			return false, nil
		end
		return run(player, id)
	end

	---------------------------------------------------------------------
	-- Entrada e saída
	---------------------------------------------------------------------
	function system.State(player: any): any
		local profile = deps.Profile(player)
		return if profile then Rules.State(cfg, seatOf(player).owned, profile.Data) else nil
	end

	function system.OnLoaded(player: any)
		for key, it in cfg.Items do
			if it.Kind == "Pass" and Rules.ForSale(cfg, key) then
				check(player, seatOf(player), key, false, 1)
			end
		end
	end

	-- já nasceu (fora da tela de título): as festas pagas que não chegaram a acontecer
	function system.OnReady(player: any)
		local profile = writable(player)
		for _ = 1, if profile then Rules.Owed(profile.Data) else 0 do
			enqueue(player)
		end
	end

	function system.Remove(player: any)
		seatOf(player).gone = true
		seats[player] = nil
		for i = #queue, 1, -1 do
			if queue[i] == player then
				table.remove(queue, i) -- a festa dele continua no save (Owed)
			end
		end
	end

	return system
end

---------------------------------------------------------------------
-- O servidor de verdade
---------------------------------------------------------------------

local system: any = nil
local C = Config.Store

function Store.State(player: Player): any
	return if system then system.State(player) else nil
end

function Store.Has(player: Player, key: string): boolean
	return system ~= nil and system.Has(player, key)
end

function Store.StyleOf(player: Player): string
	return if system then system.StyleOf(player) else C.Skates.Order[1]
end

local function gold(): Color3
	return Color3.fromHex(C.Vip.Gold)
end

-- o nome dourado em cima da cabeça: a etiqueta comum do Roblox sai (a cor dela não muda) e entra esta, no mesmo lugar. Quem se
-- esconde some com ela junto (o Escape desliga toda BillboardGui do corpo)
local function nameTag(player: Player, character: Model)
	local humanoid = character:FindFirstChildOfClass("Humanoid") or character:WaitForChild("Humanoid", 10)
	local head = character:WaitForChild("Head", 10)
	if not humanoid or not humanoid:IsA("Humanoid") or not head or not head:IsA("BasePart") or character:FindFirstChild("VipName") then
		return
	end
	local gui = Instance.new("BillboardGui")
	gui.Name = "VipName"
	gui.Adornee = head
	gui.Size = UDim2.fromOffset(220, 46)
	gui.StudsOffsetWorldSpace = Vector3.new(0, 1.9, 0)
	gui.MaxDistance = humanoid.NameDisplayDistance
	gui.LightInfluence = 0
	gui.ResetOnSpawn = false
	local function text(name: string, y: number, h: number, words: string, color: Color3, font: Enum.Font)
		local label = Instance.new("TextLabel")
		label.Name = name
		label.BackgroundTransparency = 1
		label.Position, label.Size = UDim2.fromScale(0, y), UDim2.fromScale(1, h)
		label.Font, label.TextScaled, label.Text, label.TextColor3 = font, true, words, color
		local stroke = Instance.new("UIStroke")
		stroke.Thickness, stroke.Color, stroke.LineJoinMode = 2.5, Color3.fromHex(Config.UI.Colors.Tinta), Enum.LineJoinMode.Round
		stroke.Parent = label
		label.Parent = gui
		return label
	end
	text("Tag", 0, 0.4, "VIP", Color3.new(1, 1, 1), Enum.Font.Bangers)
	local shine = Instance.new("UIGradient") -- o dourado do alto para baixo, como nos títulos do jogo
	shine.Rotation = 90
	shine.Color = ColorSequence.new(Color3.fromHex(C.Vip.Light), gold())
	shine.Parent = text("Name", 0.38, 0.62, player.DisplayName, Color3.new(1, 1, 1), Enum.Font.FredokaOne)
	humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
	gui.Parent = character
end

local function granted(player: Player, key: string, bought: boolean)
	if key == "Vip" then
		player:SetAttribute("Vip", true) -- as telas: o nome dourado no bate-papo e na placa da base, e o botão da pose
		if player.Character then
			task.spawn(nameTag, player, player.Character)
		end
	elseif Registry.Escape and Registry.Escape.Restyle then
		Registry.Escape.Restyle(player, Store.StyleOf(player))
	end
	if bought then
		Registry.Remotes.NotifyPlayer(player, "STORE_THANKS", nil, "good")
	end
end

-- de pé, livre e com o corpo à vista: só assim a pose (o corpo inteiro) faz sentido
local function pose(player: Player): boolean
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not character or not humanoid or humanoid.Health <= 0 or not root or not root:IsA("BasePart") then
		return false
	end
	if character:GetAttribute("Knocked") == true or (tonumber(character:GetAttribute("Carrying")) or 0) > 0 or character:GetAttribute("Skate") == true then
		return false
	end
	if root.Anchored or humanoid.FloorMaterial == Enum.Material.Air then
		return false -- escondido, numa cena ou no ar
	end
	Registry.Remotes.Event:FireAllClients("VipPose", { UserId = player.UserId, Model = character })
	return true
end

function Store.OnLoaded(player: Player)
	if system then
		system.OnLoaded(player)
	end
end

function Store.OnReady(player: Player)
	if system then
		system.OnReady(player)
	end
end

function Store.OnPlayerRemoving(player: Player)
	if system then
		system.Remove(player)
	end
end

function Store.Init()
	local Players = game:GetService("Players")
	local Market = game:GetService("MarketplaceService")

	local made = Store.Make({
		Cfg = C,
		Now = os.clock,
		PlayerById = function(id)
			return Players:GetPlayerByUserId(id)
		end,
		Profile = Registry.Data.Get,
		Save = Registry.Data.Save,
		Owns = function(player, passId)
			return Market:UserOwnsGamePassAsync(player.UserId, passId)
		end,
		Prompt = function(player, kind, id)
			if kind == "Pass" then
				Market:PromptGamePassPurchase(player, id)
			else
				Market:PromptProductPurchase(player, id)
			end
		end,
		Allow = function(player)
			return Registry.RateLimit.Allow(player, "Store", C.UseRate)
		end,
		Changed = function(player)
			Registry.Economy.Push(player)
		end,
		Granted = granted,
		Party = function(player, seconds)
			Registry.Remotes.Event:FireAllClients("Party", { UserId = player.UserId, Name = player.DisplayName, Seconds = seconds })
		end,
		Notify = function(player, key)
			Registry.Remotes.NotifyPlayer(player, key, nil, "good")
		end,
		Pose = pose,
		Restyle = function(player, id)
			if Registry.Escape and Registry.Escape.Restyle then
				Registry.Escape.Restyle(player, id)
			end
		end,
		Later = task.delay,
	})
	system = made

	Registry.Remotes.Store.OnServerInvoke = function(player: Player, action: any, id: any): (boolean, string?)
		return made.Request(player, action, id)
	end
	local function watch(player: Player)
		player.CharacterAdded:Connect(function(character)
			if made.Has(player, "Vip") then
				nameTag(player, character)
			end
		end)
	end
	Players.PlayerAdded:Connect(watch)
	for _, player in Players:GetPlayers() do
		watch(player)
	end
	if not Rules.Open(C) then
		return -- nada à venda: nem fala com o Roblox
	end
	Market.PromptGamePassPurchaseFinished:Connect(made.OnPass)
	Market.ProcessReceipt = function(info: any): Enum.ProductPurchaseDecision
		local ok, done = pcall(made.Receipt, info)
		if not ok then
			warn("[Store] recibo falhou:", done)
		end
		return if ok and done == true then Enum.ProductPurchaseDecision.PurchaseGranted else Enum.ProductPurchaseDecision.NotProcessedYet
	end
end

return Store
