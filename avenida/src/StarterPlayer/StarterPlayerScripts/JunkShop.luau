--[[
	JunkShop (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Painel "FERRO-VELHO" (Figma, Tela 4): carteira e Peças no cabeçalho e três abas (UIPageLayout):
	Armas (comprar / subir estrela), Pistões e Decodificadores.
	  JunkShop.Start()           - liga o ProximityPrompt do balcão (o servidor não faz nada no Triggered: a tela abre o painel)
	  JunkShop.Open(snapshot)    - abre; fecha sozinho se o jogador passar de Config.Economy.ShopRadius do balcão
	  JunkShop.Update(snapshot)  - chamado a cada State: recalcula preços e botões
	  JunkShop.Close()
	Os botões usam as mesmas regras do servidor (PurchaseRules) e chamam Buy:InvokeServer(tipo, id).
]]

local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds"))
local Config = require(Shared:WaitForChild("Config"))
local Formulas = require(Shared:WaitForChild("Formulas"))
local Locale = require(Shared:WaitForChild("Locale"))
local PurchaseRules = require(Shared:WaitForChild("PurchaseRules"))

local UI = require(script.Parent:WaitForChild("UIKit"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))

local C = UI.Colors
local P = Config.UI.Panel
local S = P.Shop

local JunkShop = {}

-- nomes dos arquivos de avenida/art/icons (chaves de AssetIds)
local WEAPON_ICON = {
	Soco = "soco",
	Chinelo = "chinelo",
	TacoMadeira = "taco_madeira",
	PeDeCabra = "pe_de_cabra",
	Estilingue = "estilingue",
	TacoAluminio = "taco_aluminio",
	Pistola = "pistola",
}
local PISTON_ICON = { Ferro = "pistao_ferro", Aco = "pistao_aco", Blindado = "pistao_blindado" }
local DECODER_ICON = { Comum = "decod_comum", Raro = "decod_raro", Epico = "decod_epico" }

type Card = {
	Id: string,
	Kind: string, -- "Weapon" | "Piston" | "Decoder"
	Stars: TextLabel?,
	Info: TextLabel,
	Have: TextLabel?,
	Button: TextButton?,
	ButtonText: TextLabel?,
}

local latest: any = nil
local state: { Shell: PanelKit.PanelShell, Cards: { Card }, Wallet: TextLabel, Parts: TextLabel, Alive: boolean }? = nil

local function hex(name: string): string
	return Config.UI.Colors[name]
end

local function sortedIds(table_: { [string]: any }, key: string): { string }
	local ids = {}
	for id, def in table_ do
		if def.Enabled then
			table.insert(ids, id)
		end
	end
	table.sort(ids, function(a, b)
		return table_[a][key] < table_[b][key]
	end)
	return ids
end

-- ponto do balcão: guardado do prompt que abriu o painel; senão busca recursiva (o Attachment fica dentro do balcão)
local cachedPoint: Attachment? = nil
local warned = false

local function shopPoint(): Attachment?
	if cachedPoint and cachedPoint.Parent then
		return cachedPoint
	end
	local map = workspace:FindFirstChild("Map")
	local shop = map and map:FindFirstChild("JunkShop")
	local point = shop and shop:FindFirstChild("PromptPoint", true)
	if point and point:IsA("Attachment") then
		cachedPoint = point
		return point
	end
	return nil
end

-- sem o ponto do balcão não dá para medir a distância: não fecha sozinho (avisa uma vez)
local function nearShop(): boolean
	local point = shopPoint()
	local root = PanelKit.RootPart()
	if not point then
		if not warned then
			warned = true
			warn("[JunkShop] PromptPoint não encontrado: o painel não fecha por distância")
		end
		return true
	end
	if not root then
		return false
	end
	return (root.Position - point.WorldPosition).Magnitude <= Config.Economy.ShopRadius
end

local function oneDecimal(n: number): string
	return tostring(math.floor(n * 10 + 0.5) / 10)
end

---------------------------------------------------------------------
-- Cards
---------------------------------------------------------------------
-- spec: Kind, Id, Name, Icon, IconText, Color, WithStars, WithDetail, WithHave, Selling
local function buildCard(page: Instance, order: number, spec: any): Card
	local card = UI.create("Frame", {
		Name = "Card" .. spec.Id,
		LayoutOrder = order,
		BackgroundColor3 = C.Row,
		ZIndex = 3,
		Parent = page,
	}, { UI.corner(14), UI.border(C.Dark, 3) })

	local box = UI.create("Frame", {
		Name = "IconBox",
		Position = UDim2.fromOffset(10, 10),
		Size = UDim2.fromOffset(S.IconSize, S.IconSize),
		BackgroundColor3 = spec.Color,
		ZIndex = 4,
		Parent = card,
	}, { UI.corner(12), UI.border(C.Dark, 2), UI.shine() })
	UI.icon({
		Name = "Icon",
		Position = UDim2.fromOffset(4, 4),
		Size = UDim2.new(1, -8, 1, -8),
		StrokeThickness = 2,
		ZIndex = 5,
		Parent = box,
	}, AssetIds[spec.Icon], spec.IconText)

	local left = S.IconSize + 20
	UI.label({
		Name = "Name",
		Position = UDim2.fromOffset(left, 10),
		Size = UDim2.new(1, -(left + 10), 0, 32),
		Text = spec.Name,
		TextXAlignment = Enum.TextXAlignment.Left,
		ZIndex = 4,
		Parent = card,
	})
	local stars: TextLabel? = nil
	if spec.WithStars then
		stars = UI.label({
			Name = "Stars",
			Position = UDim2.fromOffset(left, 46),
			Size = UDim2.new(1, -(left + 10), 0, 26),
			RichText = true,
			TextXAlignment = Enum.TextXAlignment.Left,
			ZIndex = 4,
			Parent = card,
		})
	end
	local info = UI.label({
		Name = "Info",
		Position = UDim2.fromOffset(10, S.IconSize + 18),
		Size = UDim2.new(1, -20, 0, 22),
		TextColor3 = C.TextSoft,
		TextXAlignment = Enum.TextXAlignment.Left,
		StrokeThickness = 1.5,
		ZIndex = 4,
		Parent = card,
	})
	if spec.Detail then
		UI.label({
			Name = "Detail",
			Position = UDim2.fromOffset(10, S.IconSize + 44),
			Size = UDim2.new(1, -20, 0, S.CardH - (S.IconSize + 44) - S.ButtonH - 16),
			Text = spec.Detail,
			TextColor3 = C.White,
			TextWrapped = true,
			TextXAlignment = Enum.TextXAlignment.Left,
			TextYAlignment = Enum.TextYAlignment.Top,
			StrokeThickness = 1.2,
			ZIndex = 4,
			Parent = card,
		})
	end
	local have: TextLabel? = nil
	if spec.WithHave then
		have = UI.label({
			Name = "Have",
			Position = UDim2.fromOffset(10, S.IconSize + 44),
			Size = UDim2.new(1, -20, 0, 26),
			TextColor3 = C.White,
			TextXAlignment = Enum.TextXAlignment.Left,
			StrokeThickness = 1.5,
			ZIndex = 4,
			Parent = card,
		})
	end

	local result: Card = { Id = spec.Id, Kind = spec.Kind, Stars = stars, Info = info, Have = have }
	local buttonPos = UDim2.new(0, 10, 1, -(S.ButtonH + 10))
	if spec.Selling == false then
		-- não está à venda: só mostra "Só no assalto"
		local tag = UI.create("Frame", {
			Name = "NotForSale",
			Position = buttonPos,
			Size = UDim2.new(1, -20, 0, S.ButtonH),
			BackgroundColor3 = C.Gray,
			ZIndex = 4,
			Parent = card,
		}, { UI.corner(), UI.border(C.Dark, 3) })
		UI.label({
			Size = UDim2.new(1, -12, 1, -12),
			Position = UDim2.fromOffset(6, 6),
			Text = Locale.T("SHOP_ONLY_HEIST"),
			ZIndex = 5,
			Parent = tag,
		})
		return result
	end
	local button: TextButton, buttonText: TextLabel
	button, buttonText = UI.button({
		Name = "Buy",
		Position = buttonPos,
		Size = UDim2.new(1, -20, 0, S.ButtonH),
		BackgroundColor3 = C.Gray,
		ZIndex = 4,
		Parent = card,
	}, "", function()
		local snap = latest
		local kind = spec.Kind
		if kind == "Weapon" and type(snap) == "table" and snap.Weapons and snap.Weapons[spec.Id] then
			kind = "Star" -- já tem a arma: o botão sobe a estrela
		end
		PanelKit.Buy(button, kind, spec.Id, snap)
	end)
	result.Button = button
	result.ButtonText = buttonText
	return result
end

local function refreshWeapon(card: Card, snap: any)
	local id = card.Id
	local def = Config.Weapons[id]
	local star = if snap.Weapons then snap.Weapons[id] else nil
	local button, text = card.Button, card.ButtonText
	if not (button and text) then
		return
	end
	local maxStars = Config.Stars.MaxTest
	local owned = type(star) == "number" and star > 0
	if card.Stars then
		local filled = if owned then math.min(star :: number, maxStars) else 0
		card.Stars.Text = string.format(
			'<font color="%s">%s</font><font color="%s">%s</font>',
			hex("Dinheiro"),
			string.rep("★", filled),
			hex("Cinza"),
			string.rep("★", maxStars - filled)
		)
	end
	card.Info.Text = Locale.T("SHOP_DAMAGE_RANGE", {
		damage = oneDecimal(Formulas.WeaponDamage(id, if owned then star :: number else 1)),
		range = def.Range,
	})
	if owned then
		local valid, _, reason = PurchaseRules.Validate(snap, "Star", id)
		if reason == "MAX_LEVEL" then
			PanelKit.Style(button, text, "gray", Locale.T("SHOP_STAR_MAX"))
			return
		end
		local money, parts = Formulas.StarCost(id, (star :: number) + 1)
		local line = Locale.T("SHOP_STAR_UP", { n = (star :: number) + 1 })
			.. "\n"
			.. Locale.T("SHOP_AND_PARTS", { price = PanelKit.Money(money), parts = parts })
		PanelKit.Style(button, text, if valid then "green" else "gray", line)
	else
		local valid, _, reason = PurchaseRules.Validate(snap, "Weapon", id)
		local price = PanelKit.Money(def.Price)
		if reason == "NEED_BLUEPRINT" then
			PanelKit.Style(button, text, "gray", Locale.T("SHOP_AND_BLUEPRINT", { price = price }))
		else
			PanelKit.Style(button, text, if valid then "green" else "gray", price)
		end
	end
end

local function refreshItem(card: Card, snap: any, defs: any, owned: any, pointsKey: string)
	local def = defs[card.Id]
	card.Info.Text = Locale.T(pointsKey, { n = def.Points })
	if card.Have then
		card.Have.Text = Locale.T("SHOP_HAVE", { n = if owned then owned[card.Id] or 0 else 0 })
	end
	if card.Button and card.ButtonText then
		local valid = PurchaseRules.Validate(snap, card.Kind, card.Id)
		PanelKit.Style(card.Button, card.ButtonText, if valid then "green" else "gray", PanelKit.Money(def.Price or 0))
	end
end

local function refresh()
	local s = state
	local snap = latest
	if not s or type(snap) ~= "table" then
		return
	end
	s.Wallet.Text = "$" .. PanelKit.Full(snap.Wallet or 0)
	s.Parts.Text = PanelKit.Full(snap.Parts or 0)
	for _, card in s.Cards do
		if card.Kind == "Weapon" then
			refreshWeapon(card, snap)
		elseif card.Kind == "Piston" then
			refreshItem(card, snap, Config.Pistons, snap.Pistons, "SHOP_POINTS")
		else
			refreshItem(card, snap, Config.Decoders, snap.Decoders, "SHOP_DEC_POINTS")
		end
	end
end

---------------------------------------------------------------------
-- Painel
---------------------------------------------------------------------
local function buildPage(container: Instance, name: string, order: number): ScrollingFrame
	return PanelKit.Scroller({
		Name = name,
		LayoutOrder = order,
		Size = UDim2.fromScale(1, 1),
		ZIndex = 3,
		Parent = container,
	}, {
		UI.create("UIGridLayout", {
			CellSize = UDim2.fromOffset(S.CardW, S.CardH),
			CellPadding = UDim2.fromOffset(S.CardGap, S.CardGap),
			HorizontalAlignment = Enum.HorizontalAlignment.Center,
			SortOrder = Enum.SortOrder.LayoutOrder,
		}),
		UI.create("UIPadding", { PaddingTop = UDim.new(0, 4), PaddingBottom = UDim.new(0, 8) }),
	})
end

function JunkShop.Close()
	if state then
		state.Shell.Close()
	end
end

function JunkShop.Update(snapshot: any)
	latest = snapshot
	if state then
		refresh()
	end
end

function JunkShop.Open(snapshot: any)
	if type(snapshot) ~= "table" then
		return
	end
	latest = snapshot

	local shell: PanelKit.PanelShell
	shell = PanelKit.Shell({
		Name = "JunkShop",
		Width = S.W,
		Height = S.H,
		Title = Locale.T("SHOP_TITLE"),
		TitleWidth = 240,
		HeaderColor = C.Gold,
		OnClose = function()
			if state and state.Shell == shell then
				state.Alive = false
				state = nil
			end
		end,
	})

	-- carteira e Peças no cabeçalho
	local chipY = (P.HeaderH - S.ChipH) / 2
	local wallet = PanelKit.Chip(shell.Header, {
		Name = "WalletChip",
		Position = UDim2.fromOffset(280, chipY),
		Size = UDim2.fromOffset(S.ChipW + 40, S.ChipH),
		ZIndex = 4,
	}, nil, AssetIds.Wallet, Locale.T("SHOP_ICON_Wallet"))
	wallet.TextColor3 = C.Gold
	local parts = PanelKit.Chip(shell.Header, {
		Name = "PartsChip",
		Position = UDim2.fromOffset(280 + S.ChipW + 40 + 10, chipY),
		Size = UDim2.fromOffset(S.ChipW, S.ChipH),
		ZIndex = 4,
	}, nil, AssetIds.pecas, Locale.T("SHOP_ICON_Parts"))
	parts.TextColor3 = C.Teal

	-- abas (botões) e páginas (UIPageLayout: as páginas são filhos diretos do recipiente que tem o layout)
	local tabs = UI.create("Frame", {
		Name = "Tabs",
		Size = UDim2.new(1, 0, 0, S.TabH),
		BackgroundTransparency = 1,
		ZIndex = 3,
		Parent = shell.Body,
	}, {
		UI.create("UIListLayout", {
			FillDirection = Enum.FillDirection.Horizontal,
			SortOrder = Enum.SortOrder.LayoutOrder,
			Padding = UDim.new(0, S.TabGap),
		}),
	})
	local pagesHost = UI.create("Frame", {
		Name = "Pages",
		Position = UDim2.fromOffset(0, S.TabH + 10),
		Size = UDim2.new(1, 0, 1, -(S.TabH + 10)),
		BackgroundTransparency = 1,
		ClipsDescendants = true,
		ZIndex = 3,
		Parent = shell.Body,
	})
	local layout = UI.create("UIPageLayout", {
		FillDirection = Enum.FillDirection.Horizontal,
		SortOrder = Enum.SortOrder.LayoutOrder,
		Animated = true,
		TweenTime = P.TabTween,
		EasingStyle = Enum.EasingStyle.Quad,
		EasingDirection = Enum.EasingDirection.Out,
		Circular = false,
		ScrollWheelInputEnabled = false,
		TouchInputEnabled = false,
		GamepadInputEnabled = false,
		Padding = UDim.new(0, 0),
		Parent = pagesHost,
	})

	local weaponsPage = buildPage(pagesHost, "Weapons", 1)
	local pistonsPage = buildPage(pagesHost, "Pistons", 2)
	local decodersPage = buildPage(pagesHost, "Decoders", 3)

	local tabDefs = {
		{ Key = "TAB_WEAPONS", Page = weaponsPage },
		{ Key = "TAB_PISTONS", Page = pistonsPage },
		{ Key = "TAB_DECODERS", Page = decodersPage },
	}
	local tabButtons: { TextButton } = {}
	local function selectTab(index: number)
		for i, b in tabButtons do
			b.BackgroundColor3 = if i == index then C.Gold else C.Gray
		end
		layout:JumpTo(tabDefs[index].Page)
	end
	for i, def in tabDefs do
		local b = UI.button({
			Name = "Tab" .. i,
			LayoutOrder = i,
			Size = UDim2.new(1 / #tabDefs, -(S.TabGap * (#tabDefs - 1)) / #tabDefs, 1, 0),
			BackgroundColor3 = C.Gray,
			ZIndex = 4,
			Parent = tabs,
		}, Locale.T(def.Key), function()
			selectTab(i)
		end)
		table.insert(tabButtons, b)
	end

	-- cards
	local cards: { Card } = {}
	for i, id in sortedIds(Config.Weapons, "Index") do
		local name = Locale.T("WEAPON_" .. id)
		local w = Config.Weapons[id]
		table.insert(
			cards,
			buildCard(weaponsPage, i, {
				Kind = "Weapon",
				Id = id,
				Name = name,
				Icon = WEAPON_ICON[id],
				IconText = string.upper(string.sub(name, 1, 2)),
				Color = C.Orange,
				WithStars = true,
				Detail = Locale.T("WDETAIL_" .. id, { mult = w.GateMult, mag = w.Magazine, reload = w.Reload }),
			})
		)
	end
	for i, id in sortedIds(Config.Pistons, "Points") do
		table.insert(
			cards,
			buildCard(pistonsPage, i, {
				Kind = "Piston",
				Id = id,
				Name = Locale.T("HUD_PIS_" .. id),
				Icon = PISTON_ICON[id],
				IconText = Locale.T("SHOP_ICON_Piston"),
				Color = C.Blue,
				WithHave = true,
			})
		)
	end
	for i, id in sortedIds(Config.Decoders, "Points") do
		table.insert(
			cards,
			buildCard(decodersPage, i, {
				Kind = "Decoder",
				Id = id,
				Name = Locale.T("HUD_DEC_" .. id),
				Icon = DECODER_ICON[id],
				IconText = Locale.T("SHOP_ICON_Decoder"),
				Color = C.Purple,
				WithHave = true,
				Selling = Config.Decoders[id].Price ~= nil,
			})
		)
	end

	state = { Shell = shell, Cards = cards, Wallet = wallet, Parts = parts, Alive = true }
	selectTab(1)
	refresh()

	-- longe do balcão o painel fecha sozinho
	local mine = state
	task.spawn(function()
		while mine.Alive do
			task.wait(P.CheckEvery)
			if mine.Alive and not nearShop() then
				shell.Close()
			end
		end
	end)
end

-- O servidor não faz nada no Triggered do balcão: a tela abre o painel
-- onTriggered (opcional): quem decide abrir (o ClientMain cuida do State que ainda não chegou)
function JunkShop.Start(onTriggered: (() -> ())?)
	local me = Players.LocalPlayer
	ProximityPromptService.PromptTriggered:Connect(function(prompt: ProximityPrompt, who: Player)
		if who ~= me or prompt:GetAttribute("ObjectKey") ~= "PROMPT_JUNKSHOP" then
			return
		end
		local parent = prompt.Parent
		if parent and parent:IsA("Attachment") then
			cachedPoint = parent
		end
		if onTriggered then
			onTriggered()
		else
			JunkShop.Open(latest)
		end
	end)
end

return JunkShop
