--[[
	Hud (ModuleScript em StarterPlayer > StarterPlayerScripts)
	A tela fixa do jogo (layout do Figma): carteira com renda e barra de fôlego no canto de cima à esquerda,
	os botões Base, Golpes (o celular), Ajustes e Opinião logo abaixo, e na direita os contadores (decodificadores e Peças).
	No computador e no tablet o canto de cima à direita é da lista de jogadores do Roblox (a leaderstats do ranking): lá os
	contadores ficam embaixo dos botões. No celular a lista começa escondida e eles continuam na direita.
	  Hud.Mount(screenGui)  - cria tudo (chamar uma vez; o ScreenGui deve ter IgnoreGuiInset = true)
	  Hud.Update(snapshot)  - recebe o State do servidor
	  Hud.OnBase            - função chamada ao tocar em Base (a Tarefa 14 liga o painel da base)
	  Hud.OnPhone           - função chamada ao tocar em Golpes (o celular com a lista)
	  Hud.OnStore           - função chamada ao tocar em LOJA (a de Robux; o botão só existe com alguma coisa à venda)
	  Hud.OnPose            - função chamada ao tocar em POSE (o botão só aparece para quem tem o VIP)
	  Hud.OnSettings        - função chamada ao tocar em Ajustes (painel de gráficos baixos)
	  Hud.OnFeedback        - função chamada ao tocar em Opinião (painel de estrelas e texto)
	  Hud.BaseRect()        - posição e tamanho do botão Base na tela (a seta do tutorial aponta para ele)
	  Hud.CenterTop()       - onde começa o topo do meio (com o celular em pé, embaixo das colunas)
	  Hud.SetStockTop(y)    - onde fica o chip do relógio (topo do meio, o ClientMain o põe abaixo do alarme e do tutorial)
	  Hud.SetStockHidden(b) - com o malote na mão o chip dá lugar ao cartão da rota
	  Hud.StockHeight()     - a altura do chip na tela agora
	  Hud.OnStockHeight     - função chamada com a altura do chip na tela (0 = escondido) quando ela muda (os avisos descem)
	O chip do topo (parte D, Task 2): "Lojas reabastecem em 4:32" (Workspace.Shops.RoundEndsAt contra o relógio do servidor)
	e, dentro de uma zona, o nome da loja dela com as bolinhas do estoque (atributo Stock da loja; "FECHADA" quando acaba).
	O fôlego lê os atributos Stamina/MaxStamina do personagem ao vivo (não passa pelo State).
	Textos pelo Locale; ícones por AssetIds[nome] (sem ID, mostra um rótulo curto de texto).
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds"))
local Config = require(Shared:WaitForChild("Config"))
local Format = require(Shared:WaitForChild("Format"))
local Locale = require(Shared:WaitForChild("Locale"))
local ShopBook = require(Shared:WaitForChild("ShopBook"))
local StockRules = require(Shared:WaitForChild("StockRules"))
local RankingRules = require(Shared:WaitForChild("RankingRules"))
local StoreRules = require(Shared:WaitForChild("StoreRules"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local ZoneLight = require(script.Parent:WaitForChild("ZoneLight"))

local Hud = {}
Hud.OnBase = nil :: (() -> ())?
Hud.OnPhone = nil :: (() -> ())?
Hud.OnSettings = nil :: (() -> ())?
Hud.OnFeedback = nil :: (() -> ())?
Hud.OnStockHeight = nil :: ((number) -> ())?
Hud.OnStore = nil :: (() -> ())?
Hud.OnPose = nil :: (() -> ())?

local C = UI.Colors
local L = Config.UI.Hud
-- a coluna da esquerda: a linha da LOJA só existe com alguma coisa à venda
local SMALL_ROWS = if StoreRules.Open(Config.Store) then 2 else 1
local LEFT_H = L.WalletH + L.IncomeH + L.StaminaH + L.BaseH + L.SmallH * SMALL_ROWS + L.Gap * (3 + SMALL_ROWS)
local COUNTERS = { "Comum", "Raro", "Epico", "Parts" } -- ordem dos contadores da direita
-- ícone de cada contador: nome do arquivo em avenida/art/icons (chave de AssetIds)
local COUNTER_ICON = { Comum = "decod_comum", Raro = "decod_raro", Epico = "decod_epico", Parts = "pecas" }

local walletLabel: TextLabel? = nil
local incomeLabel: TextLabel? = nil
local staminaFill: Frame? = nil
local staminaLabel: TextLabel? = nil
local counterLabels: { [string]: TextLabel } = {}
local counterColumn: Frame? = nil
local baseButton: GuiObject? = nil
local storeButton: GuiObject? = nil
local poseButton: GuiObject? = nil
local lastWallet: number? = nil
local characterConns: { RBXScriptConnection } = {}
local stockChip: Frame? = nil
local stockTimer: TextLabel? = nil
local stockShopName: TextLabel? = nil
local stockShopDots: TextLabel? = nil
local stockTop = UI.TOP_INSET + Config.UI.Toast.Margin
local stockHeightSent: number? = nil
local stockHidden = false
local SHOP_OF_ZONE: { [number]: string } = {} -- número da zona -> id da loja (Config.Shops[id].Zone)
do
	local ids = {}
	for id in Config.Shops do
		table.insert(ids, id)
	end
	table.sort(ids) -- ordem fixa: se duas lojas dividirem a zona, vale a primeira por id (e avisa)
	for _, id in ids do
		local shop = Config.Shops[id]
		if shop.Enabled ~= false and shop.Zone ~= nil then
			if SHOP_OF_ZONE[shop.Zone] then
				warn("[Hud] zona " .. tostring(shop.Zone) .. " com duas lojas; o chip mostra " .. SHOP_OF_ZONE[shop.Zone])
			else
				SHOP_OF_ZONE[shop.Zone] = id
			end
		end
	end
end

local function money(n: number): string
	local sep = if Locale.Language() == "pt" then "." else ","
	return "$" .. Format.Number(n, 0, sep)
end

local function chip(props: { [string]: any }): Frame
	props.BackgroundColor3 = props.BackgroundColor3 or C.Night
	return UI.create("Frame", props, { UI.corner(10), UI.border(C.Dark, 3) })
end

---------------------------------------------------------------------
-- Fôlego (ao vivo, pelos atributos do personagem)
---------------------------------------------------------------------

local function refreshStamina(character: Model)
	local fill, text = staminaFill, staminaLabel
	if not fill or not text then
		return
	end
	local max = tonumber(character:GetAttribute("MaxStamina")) or 0
	local value = tonumber(character:GetAttribute("Stamina")) or 0
	local ratio = if max > 0 then math.clamp(value / max, 0, 1) else 0
	fill.Size = UDim2.fromScale(ratio, 1)
	if character:GetAttribute("Knocked") == true then
		fill.BackgroundColor3 = C.Gray
		text.Text = Locale.T("HUD_DIZZY")
	else
		fill.BackgroundColor3 = if ratio < 0.25 then C.Red elseif ratio < 0.5 then C.Orange else C.Green
		text.Text = Locale.T("HUD_STAMINA") .. " " .. math.floor(value) .. "/" .. math.floor(max)
	end
end

local function bindCharacter(character: Model)
	for _, c in characterConns do
		c:Disconnect()
	end
	table.clear(characterConns)
	local function refresh()
		refreshStamina(character)
	end
	for _, name in { "Stamina", "MaxStamina", "Knocked" } do
		table.insert(characterConns, character:GetAttributeChangedSignal(name):Connect(refresh))
	end
	refresh()
end

---------------------------------------------------------------------
-- Montagem
---------------------------------------------------------------------

-- a POSE é de quem tem o VIP: sem ela, a LOJA ocupa a linha inteira
local function showPose(on: boolean)
	if storeButton and poseButton then
		poseButton.Visible = on
		storeButton.Size = UDim2.fromOffset(if on then (L.ChipW - L.Gap) // 2 else L.ChipW, L.SmallH)
	end
end

local function buildLeft(root: Instance)
	local column = UI.create("Frame", {
		Name = "Left",
		BackgroundTransparency = 1,
		Position = UDim2.fromOffset(L.Margin, UI.TOP_INSET + L.Margin),
		Size = UDim2.fromOffset(L.ChipW, LEFT_H),
		Parent = root,
	})
	UI.autoScale(column)

	-- carteira + renda
	local wallet = chip({
		Name = "Wallet",
		Size = UDim2.fromOffset(L.ChipW, L.WalletH + L.IncomeH),
		Parent = column,
	})
	UI.icon({
		Name = "Icon",
		Size = UDim2.fromOffset(L.IconSize + 12, L.IconSize + 12),
		Position = UDim2.fromOffset(6, 5),
		TextColor3 = C.Gold,
		Parent = wallet,
	}, AssetIds.kit_i_malote or AssetIds.malote, Locale.T("HUD_ICON_Wallet"))
	walletLabel = UI.label({
		Name = "Amount",
		Size = UDim2.new(1, -(L.IconSize + 36), 0, L.WalletH - 14),
		Position = UDim2.fromOffset(L.IconSize + 26, 6),
		Text = money(0),
		TextColor3 = C.Gold,
		TextXAlignment = Enum.TextXAlignment.Left,
		Parent = wallet,
	})
	incomeLabel = UI.label({
		Name = "Income",
		Size = UDim2.new(1, -20, 0, L.IncomeH - 4),
		Position = UDim2.fromOffset(12, L.WalletH - 6),
		Text = Locale.T("HUD_INCOME", { amount = 0 }),
		TextColor3 = C.TextSoft,
		StrokeThickness = 1.5,
		TextXAlignment = Enum.TextXAlignment.Left,
		Parent = wallet,
	})

	-- fôlego: o CanvasGroup com UICorner corta a barra de dentro nas pontas redondas
	local back = UI.create("Frame", {
		Name = "Stamina",
		Position = UDim2.fromOffset(0, L.WalletH + L.IncomeH + L.Gap),
		Size = UDim2.fromOffset(L.ChipW, L.StaminaH),
		BackgroundColor3 = C.Track,
		Skin = { Top = 2 }, -- o contorno por cima da barra que enche
		Parent = column,
	}, { UI.corner(L.StaminaH // 2 - 3), UI.border(C.Dark, 3) })
	local group = UI.create("CanvasGroup", {
		Name = "Clip",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Parent = back,
	}, { UI.corner(L.StaminaH // 2 - 3) })
	staminaFill = UI.create("Frame", {
		Name = "Fill",
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = C.Green,
		BorderSizePixel = 0,
		Parent = group,
	})
	staminaLabel = UI.label({
		Name = "Text",
		Size = UDim2.new(1, -16, 1, -6),
		Position = UDim2.fromOffset(8, 3),
		Text = Locale.T("HUD_STAMINA"),
		StrokeThickness = 1.5,
		ZIndex = 3,
		Parent = back,
	})

	-- dois botões grandes (Base e Golpes) com o desenho em cima, e os menores com o desenho do lado: Ajustes e Opinião e, embaixo, a
	-- LOJA (a linha inteira) e a POSE de quem é VIP (aí dividem a linha)
	local half = (L.ChipW - L.Gap) // 2
	local top = L.WalletH + L.IncomeH + L.StaminaH + L.Gap * 2
	local function menu(name: string, col: number, row: number, color: Color3, image: string, letters: string, key: string, press: () -> ())
		local small = row > 0
		local h = if small then L.SmallH else L.BaseH
		local button, text = UI.button({
			Name = name,
			Position = UDim2.fromOffset(col * (half + L.Gap), if small then top + L.BaseH + L.Gap + (row - 1) * (L.SmallH + L.Gap) else top),
			Size = UDim2.fromOffset(half, h),
			BackgroundColor3 = color,
			Parent = column,
		}, Locale.T(key), press)
		local size = if small then h - 12 else 44
		UI.icon({
			Name = "Icon",
			Position = if small then UDim2.fromOffset(5, 4) else UDim2.new(0.5, -size // 2, 0, 2),
			Size = UDim2.fromOffset(size, size),
			Parent = button,
		}, AssetIds["kit_i_" .. image] or AssetIds[image], letters)
		if small then
			text.Position, text.Size = UDim2.fromOffset(size + 8, 8), UDim2.new(1, -size - 14, 0, h - 21)
		else
			text.Position, text.Size = UDim2.fromOffset(4, 43), UDim2.new(1, -8, 0, 24)
		end
		return button
	end
	baseButton = menu("Base", 0, 0, C.Blue, "casa", Locale.T("HUD_ICON_Base"), "HUD_BASE", function()
		if Hud.OnBase then
			Hud.OnBase()
		end
	end)
	menu("Phone", 1, 0, C.Orange, "celular", Locale.T("HUD_ICON_Phone"), "HUD_PHONE", function()
		if Hud.OnPhone then
			Hud.OnPhone()
		end
	end)
	menu("Settings", 0, 1, C.Gray, "ajustes", Locale.T("HUD_ICON_Settings"), "HUD_SETTINGS", function()
		if Hud.OnSettings then
			Hud.OnSettings()
		end
	end)
	menu("Feedback", 1, 1, C.Purple, "opiniao", Locale.T("HUD_ICON_Feedback"), "HUD_FEEDBACK", function()
		if Hud.OnFeedback then
			Hud.OnFeedback()
		end
	end)
	if SMALL_ROWS < 2 then
		return
	end
	storeButton = menu("Store", 0, 2, C.Pink, "loja", Locale.T("HUD_ICON_Store"), "HUD_STORE", function()
		if Hud.OnStore then
			Hud.OnStore()
		end
	end)
	poseButton = menu("Pose", 1, 2, C.Orange, "vip", Locale.T("HUD_ICON_Pose"), "HUD_POSE", function()
		if Hud.OnPose then
			Hud.OnPose()
		end
	end)
	showPose(false)
end

local function buildRight(root: Instance)
	local height = #COUNTERS * (L.CounterH + L.Gap) - L.Gap
	local column = UI.create("Frame", {
		Name = "Right",
		AnchorPoint = Vector2.new(1, 0),
		BackgroundTransparency = 1,
		Position = UDim2.new(1, -L.Margin, 0, UI.TOP_INSET + L.Margin),
		Size = UDim2.fromOffset(L.CounterW, height),
		Parent = root,
	})
	UI.autoScale(column)
	counterColumn = column
	UI.create("UIListLayout", {
		Padding = UDim.new(0, L.Gap),
		SortOrder = Enum.SortOrder.LayoutOrder,
		Parent = column,
	})
	for i, name in COUNTERS do
		local row = chip({
			Name = name,
			LayoutOrder = i,
			Size = UDim2.fromOffset(L.CounterW, L.CounterH),
			Parent = column,
		})
		local isParts = name == "Parts"
		local icon = UI.icon({
			Name = "Icon",
			Size = UDim2.fromOffset(L.IconSize, L.IconSize),
			Position = UDim2.fromOffset(6, (L.CounterH - L.IconSize) // 2),
			TextColor3 = if isParts then C.Teal else C.Purple,
			Parent = row,
		}, AssetIds[COUNTER_ICON[name]], Locale.T("HUD_ICON_" .. name))
		UI.create("UIAspectRatioConstraint", { AspectRatio = 1, Parent = icon })
		UI.label({
			Name = "Name",
			Size = UDim2.new(1, -(L.IconSize + 72), 1, -16),
			Position = UDim2.fromOffset(L.IconSize + 12, 8),
			Text = Locale.T(if isParts then "HUD_PARTS" else "HUD_DEC_" .. name),
			StrokeThickness = 1.5,
			TextXAlignment = Enum.TextXAlignment.Left,
			Parent = row,
		})
		counterLabels[name] = UI.label({
			Name = "Count",
			AnchorPoint = Vector2.new(1, 0),
			Size = UDim2.new(0, 52, 1, -12),
			Position = UDim2.new(1, -8, 0, 6),
			Text = "0",
			TextColor3 = C.Gold,
			TextXAlignment = Enum.TextXAlignment.Right,
			Parent = row,
		})
	end
end

-- os contadores: no canto da direita ou, onde a lista de jogadores do Roblox aparece, embaixo dos botões da esquerda
function Hud.PlaceCounters()
	local column = counterColumn
	if not column then
		return
	end
	local view, top = UI.viewport(), UI.TOP_INSET + L.Margin
	local listShown = RankingRules.ListShown(UserInputService.TouchEnabled, view.X, view.Y)
	if listShown then
		top += math.ceil((LEFT_H + L.Gap) * UI.currentScale())
	end
	column.AnchorPoint = Vector2.new(if listShown then 0 else 1, 0)
	column.Position = if listShown then UDim2.fromOffset(L.Margin, top) else UDim2.new(1, -L.Margin, 0, top)
end

---------------------------------------------------------------------
-- Chip do relógio e do estoque (topo do meio)
---------------------------------------------------------------------

local function buildStock(root: Instance)
	local S = Config.UI.Stock
	local frame = chip({
		Name = "Stock",
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.new(0.5, 0, 0, stockTop),
		Size = UDim2.fromOffset(S.W, S.TimerH + S.Pad * 2),
		Visible = false,
		Parent = root,
	})
	UI.autoScale(frame)
	stockChip = frame
	stockTimer = UI.label({
		Name = "Timer",
		Size = UDim2.new(1, -16, 0, S.TimerH - 4),
		Position = UDim2.fromOffset(8, S.Pad),
		Text = "",
		TextColor3 = C.TextSoft,
		StrokeThickness = 1.5,
		Parent = frame,
	})
	stockShopName = UI.label({
		Name = "ShopName",
		Size = UDim2.new(0.55, -10, 0, S.ShopH - 4),
		Position = UDim2.fromOffset(10, S.Pad + S.TimerH),
		Text = "",
		StrokeThickness = 1.5,
		TextXAlignment = Enum.TextXAlignment.Left,
		Visible = false,
		Parent = frame,
	})
	stockShopDots = UI.label({
		Name = "ShopDots",
		AnchorPoint = Vector2.new(1, 0),
		Size = UDim2.new(0.45, -10, 0, S.ShopH - 4),
		Position = UDim2.new(1, -10, 0, S.Pad + S.TimerH),
		Text = "",
		TextColor3 = C.Gold,
		StrokeThickness = 1.5,
		TextXAlignment = Enum.TextXAlignment.Right,
		Visible = false,
		Parent = frame,
	})
end

-- uma loja da zona do jogador, a grande ou a lojinha: (nome, bolinhas ou FECHADA, fechada?) ou nil na praça
local function currentShop(id: string?): (string?, string?, boolean)
	if not id then
		return nil, nil, false
	end
	local shops = workspace:FindFirstChild(ShopBook.Folder(id))
	local model = shops and shops:FindFirstChild(id)
	local per = ShopBook.PerRound(id)
	local left = if model then tonumber(model:GetAttribute("Stock")) else nil
	-- o tutorial na Pastelaria nunca fica sem loja (o servidor não limita): a linha mostra aberta e cheia
	local step = Players.LocalPlayer:GetAttribute("Tutorial")
	local exempt = id == Config.Tutorial.TargetShop and type(step) == "number" and step <= Config.Tutorial.Steps
	local closed = model ~= nil and model:GetAttribute("Closed") == true
	local text, shut = StockRules.Line(left, closed, per, exempt)
	return Locale.T("SHOP_" .. id), if shut then Locale.T("SHOP_FECHADA") else text, shut
end

-- a linha da lojinha da zona, embaixo da linha da loja grande (que não muda de lugar); devolve a altura dela. No tutorial ela não
-- aparece: o primeiro alvo é um só
local function refreshSmall(frame: Frame, zone: number): number
	local S, row = Config.UI.Stock, Config.SmallShop.HudRow
	local step = Players.LocalPlayer:GetAttribute("Tutorial")
	local learning = type(step) == "number" and step <= Config.Tutorial.Steps
	local name, stock, closed = currentShop(if learning then nil else ShopBook.InZone(zone))
	local nameLabel, dotsLabel = frame:FindFirstChild("SmallName") :: TextLabel?, frame:FindFirstChild("SmallDots") :: TextLabel?
	if name and not (nameLabel and dotsLabel) then
		local y = S.Pad + S.TimerH + S.ShopH
		nameLabel = UI.label({
			Name = "SmallName",
			Size = UDim2.new(0.55, -10, 0, row - 4),
			Position = UDim2.fromOffset(10, y),
			TextColor3 = C.TextSoft,
			StrokeThickness = 1.5,
			TextXAlignment = Enum.TextXAlignment.Left,
			Parent = frame,
		})
		dotsLabel = UI.label({
			Name = "SmallDots",
			AnchorPoint = Vector2.new(1, 0),
			Size = UDim2.new(0.45, -10, 0, row - 4),
			Position = UDim2.new(1, -10, 0, y),
			StrokeThickness = 1.5,
			TextXAlignment = Enum.TextXAlignment.Right,
			Parent = frame,
		})
	end
	if nameLabel and dotsLabel then
		nameLabel.Visible, dotsLabel.Visible = name ~= nil, name ~= nil
		if name and stock then
			nameLabel.Text, dotsLabel.Text = name, stock
			dotsLabel.TextColor3 = if closed then C.Red else C.Gold
		end
	end
	return if name then row else 0
end

local function refreshStock()
	local frame, timer, nameLabel, dotsLabel = stockChip, stockTimer, stockShopName, stockShopDots
	if not (frame and timer and nameLabel and dotsLabel) then
		return
	end
	local S = Config.UI.Stock
	local shops = workspace:FindFirstChild("Shops")
	local endsAt = if shops then tonumber(shops:GetAttribute("RoundEndsAt")) else nil
	local height = 0
	if stockHidden then
		endsAt = nil
	end
	if endsAt then
		timer.Text = Locale.T("HUD_STOCK_TIMER", { time = Locale.Time(math.max(0, endsAt - workspace:GetServerTimeNow())) })
		local zone = ZoneLight.Current()
		local shopName, shopStock, closed = currentShop(SHOP_OF_ZONE[zone])
		nameLabel.Visible = shopName ~= nil
		dotsLabel.Visible = shopName ~= nil
		if shopName and shopStock then
			nameLabel.Text = shopName
			dotsLabel.Text = shopStock
			dotsLabel.TextColor3 = if closed then C.Red else C.Gold
		end
		local h = S.TimerH + S.Pad * 2 + (if shopName then S.ShopH else 0) + refreshSmall(frame, zone)
		frame.Size = UDim2.fromOffset(S.W, h)
		height = h
	end
	frame.Visible = endsAt ~= nil
	local scaled = math.floor(height * UI.currentScale() + 0.5)
	if scaled ~= stockHeightSent then
		stockHeightSent = scaled
		if Hud.OnStockHeight then
			Hud.OnStockHeight(scaled)
		end
	end
end

-- a altura do chip na tela agora (0 = escondido)
function Hud.StockHeight(): number
	return stockHeightSent or 0
end

-- onde começa o topo do meio: com o celular em pé, embaixo das duas colunas (não cabe entre elas)
function Hud.CenterTop(): number
	local view, top = UI.viewport(), UI.TOP_INSET + Config.UI.Toast.Margin
	if view.Y <= view.X then
		return top
	end
	return top + math.floor((LEFT_H + L.Gap) * UI.currentScale())
end

function Hud.SetStockHidden(hidden: boolean)
	if stockHidden ~= hidden then
		stockHidden = hidden
		refreshStock()
	end
end

function Hud.SetStockTop(y: number)
	stockTop = y
	if stockChip then
		stockChip.Position = UDim2.new(0.5, 0, 0, y)
	end
end

local function startStock()
	task.spawn(function()
		while true do
			local ok, err = pcall(refreshStock)
			if not ok then
				warn("[Hud] chip do estoque falhou:", err)
			end
			task.wait(0.25) -- o texto só muda de segundo em segundo, mas a zona e o estoque pedem resposta rápida
		end
	end)
end

-- (AbsolutePosition, AbsoluteSize) do botão Base, ou nil se o HUD ainda não existe / está escondido
function Hud.BaseRect(): (Vector2?, Vector2?)
	local button = baseButton
	if button and button.Parent and button.Visible then
		return button.AbsolutePosition, button.AbsoluteSize
	end
	return nil, nil
end

function Hud.Mount(screenGui: ScreenGui)
	buildLeft(screenGui)
	buildRight(screenGui)
	Hud.PlaceCounters()
	local camera = workspace.CurrentCamera
	if camera then
		camera:GetPropertyChangedSignal("ViewportSize"):Connect(Hud.PlaceCounters)
	end
	buildStock(screenGui)
	startStock()

	local player = Players.LocalPlayer
	if player.Character then
		bindCharacter(player.Character)
	end
	player.CharacterAdded:Connect(bindCharacter)
end

---------------------------------------------------------------------
-- Atualização pelo State
---------------------------------------------------------------------

function Hud.Update(snapshot: { [string]: any })
	if type(snapshot) ~= "table" then
		return
	end
	local wallet = tonumber(snapshot.Wallet)
	if wallet and walletLabel then
		walletLabel.Text = money(wallet)
		if lastWallet and wallet > lastWallet then
			UI.pulse(walletLabel, 0.1)
		end
		lastWallet = wallet
	end
	local income = tonumber(snapshot.Income)
	if income and incomeLabel then
		incomeLabel.Text = Locale.T("HUD_INCOME", { amount = Format.Number(income, 0, if Locale.Language() == "pt" then "." else ",") })
	end
	showPose(type(snapshot.Store) == "table" and snapshot.Store.Vip == true)
	local decoders = snapshot.Decoders
	for _, name in COUNTERS do
		local label = counterLabels[name]
		if label then
			local count = if name == "Parts" then snapshot.Parts elseif type(decoders) == "table" then decoders[name] else nil
			label.Text = Format.Short(tonumber(count) or 0)
		end
	end
end

return Hud
