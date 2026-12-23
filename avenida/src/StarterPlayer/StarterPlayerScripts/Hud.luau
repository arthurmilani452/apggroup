--[[
	Hud (ModuleScript em StarterPlayer > StarterPlayerScripts)
	A tela fixa do jogo (layout do Figma): carteira com renda e barra de fôlego no canto de cima à esquerda,
	os botões grandes (Base, Golpes — o celular — e LOJA) e os pequenos só com o desenho (Ajustes, Opinião e a POSE do VIP) logo abaixo,
	e na direita os contadores (decodificadores e Peças): fichas com o desenho e o número; o que ele não tem não aparece.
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
local HeistBook = require(Shared:WaitForChild("HeistBook"))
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
-- os botões em colunas: três com a LOJA (que só existe com alguma coisa à venda), duas sem ela
local COLS = if StoreRules.Open(Config.Store) then 3 else 2
local BUTTON_W = (L.ChipW - (COLS - 1) * L.Gap) // COLS
local LEFT_H = L.WalletH + L.IncomeH + L.StaminaH + L.BaseH + L.SmallH + L.Gap * 3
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
local poseButton: GuiObject? = nil
local lastWallet: number? = nil
local lastCounts: { [string]: number } = {}
local characterConns: { RBXScriptConnection } = {}
local stockChip: Frame? = nil
local stockTimer: TextLabel? = nil
type ShopRow = { Frame: Frame, Icon: ImageLabel, Name: TextLabel, Dots: Frame, Shut: TextLabel }
local stockRows: { ShopRow } = {} -- 1 = a loja grande da zona, 2 = a lojinha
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
		text.Text = math.floor(value) .. " / " .. math.floor(max)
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

-- a POSE é de quem tem o VIP
local function showPose(on: boolean)
	if poseButton then
		poseButton.Visible = on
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
	UI.icon({ -- o malote passa da beirada do cartão
		Name = "Icon",
		Size = UDim2.fromOffset(L.BagSize, L.BagSize),
		Position = UDim2.fromOffset(-4, (L.WalletH + L.IncomeH - L.BagSize) // 2 - 4),
		Rotation = -7,
		TextColor3 = C.Gold,
		ZIndex = 3,
		Parent = wallet,
	}, AssetIds.malote or AssetIds.kit_i_malote, Locale.T("HUD_ICON_Wallet"))
	walletLabel = UI.label({
		Name = "Amount",
		Size = UDim2.new(1, -(L.BagSize + 8), 0, L.WalletH - 12),
		Position = UDim2.fromOffset(L.BagSize - 2, 6),
		StrokeThickness = 3,
		Text = money(0),
		TextColor3 = C.Gold,
		TextXAlignment = Enum.TextXAlignment.Left,
		Parent = wallet,
	})
	incomeLabel = UI.label({
		Name = "Income",
		Size = UDim2.new(1, -(L.BagSize + 8), 0, L.IncomeH - 4),
		Position = UDim2.fromOffset(L.BagSize - 2, L.WalletH - 6),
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
		Size = UDim2.new(1, -52, 1, -4),
		Position = UDim2.fromOffset(38, 2),
		Text = "",
		StrokeThickness = 2,
		ZIndex = 3,
		Parent = back,
	})
	UI.icon({ -- o coração com o raio na ponta da barra
		Name = "Icon", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0, 16, 0.5, 0), Size = UDim2.fromOffset(L.StaminaH + 16, L.StaminaH + 16), Rotation = -8, ZIndex = 4, Parent = back,
	}, AssetIds.folego, "")

	-- a linha de cima: os botões grandes, com o desenho saindo por cima do botão e o nome embaixo; a de baixo: os pequenos, só o desenho
	local top = L.WalletH + L.IncomeH + L.StaminaH + L.Gap * 2
	local function menu(name: string, col: number, small: boolean, color: Color3, image: string, letters: string, key: string, press: () -> ())
		local h = if small then L.SmallH else L.BaseH
		local button, text = UI.button({
			Name = name,
			Position = UDim2.fromOffset(col * (BUTTON_W + L.Gap), if small then top + L.BaseH + L.Gap else top),
			Size = UDim2.fromOffset(BUTTON_W, h),
			BackgroundColor3 = color,
			Parent = column,
		}, if small and COLS > 2 then "" else Locale.T(key), press)
		local named = small and COLS == 2 -- com só duas colunas o nome ainda cabe do lado
		local size = if named then h - 10 elseif small then h - 4 else L.BigIcon
		UI.icon({
			Name = "Icon",
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = if named then UDim2.fromOffset(size // 2 + 6, h // 2 - 2) elseif small then UDim2.new(0.5, 0, 0, h // 2 - 2) else UDim2.new(0.5, 0, 0, size // 2 - 5),
			Size = UDim2.fromOffset(size, size),
			ZIndex = 2,
			Parent = button,
		}, AssetIds[image] or AssetIds["kit_i_" .. image], letters)
		if named then
			text.Position, text.Size = UDim2.fromOffset(size + 8, 8), UDim2.new(1, -size - 14, 0, h - 21)
		elseif not small then
			text.Position, text.Size, text.ZIndex = UDim2.new(0, 2, 1, -36), UDim2.new(1, -4, 0, 27), 3
		end
		return button
	end
	baseButton = menu("Base", 0, false, C.Blue, "casa", Locale.T("HUD_ICON_Base"), "HUD_BASE", function()
		if Hud.OnBase then
			Hud.OnBase()
		end
	end)
	menu("Phone", 1, false, C.Orange, "celular", Locale.T("HUD_ICON_Phone"), "HUD_PHONE", function()
		if Hud.OnPhone then
			Hud.OnPhone()
		end
	end)
	menu("Settings", 0, true, C.Gray, "ajustes", Locale.T("HUD_ICON_Settings"), "HUD_SETTINGS", function()
		if Hud.OnSettings then
			Hud.OnSettings()
		end
	end)
	menu("Feedback", 1, true, C.Purple, "opiniao", Locale.T("HUD_ICON_Feedback"), "HUD_FEEDBACK", function()
		if Hud.OnFeedback then
			Hud.OnFeedback()
		end
	end)
	if COLS < 3 then
		return
	end
	menu("Store", 2, false, C.Green, "loja", Locale.T("HUD_ICON_Store"), "HUD_STORE", function()
		if Hud.OnStore then
			Hud.OnStore()
		end
	end)
	poseButton = menu("Pose", 2, true, C.Pink, "vip", Locale.T("HUD_ICON_Pose"), "HUD_POSE", function()
		if Hud.OnPose then
			Hud.OnPose()
		end
	end)
	showPose(false)
end

-- os contadores: uma fileira de fichas, cada uma com o desenho e o número no canto. O que está em zero não aparece
local function buildRight(root: Instance)
	local column = UI.create("Frame", {
		Name = "Right",
		AnchorPoint = Vector2.new(1, 0),
		BackgroundTransparency = 1,
		Position = UDim2.new(1, -L.Margin, 0, UI.TOP_INSET + L.Margin),
		Size = UDim2.fromOffset(L.ChipW, L.CounterH),
		Parent = root,
	})
	UI.autoScale(column)
	counterColumn = column
	UI.create("UIListLayout", {
		Name = "Row",
		Padding = UDim.new(0, L.Gap),
		FillDirection = Enum.FillDirection.Horizontal,
		HorizontalAlignment = Enum.HorizontalAlignment.Right,
		SortOrder = Enum.SortOrder.LayoutOrder,
		Parent = column,
	})
	local w = (L.ChipW - (#COUNTERS - 1) * L.Gap) // #COUNTERS
	for i, name in COUNTERS do
		local token = chip({
			Name = name,
			LayoutOrder = i,
			Size = UDim2.fromOffset(w, L.CounterH),
			Visible = false,
			Parent = column,
		})
		UI.icon({
			Name = "Icon",
			AnchorPoint = Vector2.new(0.5, 0.5),
			Size = UDim2.fromOffset(L.CounterH, L.CounterH),
			Position = UDim2.new(0.5, -6, 0.5, -3),
			Rotation = -5,
			TextColor3 = if name == "Parts" then C.Teal else C.Purple,
			ZIndex = 2,
			Parent = token,
		}, AssetIds[COUNTER_ICON[name]], Locale.T("HUD_ICON_" .. name))
		counterLabels[name] = UI.label({
			Name = "Count",
			AnchorPoint = Vector2.new(1, 1),
			Size = UDim2.new(1, -4, 0, 27),
			Position = UDim2.new(1, -3, 1, 1),
			Text = "0",
			StrokeThickness = 3,
			TextXAlignment = Enum.TextXAlignment.Right,
			ZIndex = 3,
			Parent = token,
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
	column.Row.HorizontalAlignment = if listShown then Enum.HorizontalAlignment.Left else Enum.HorizontalAlignment.Right
	column.AnchorPoint = Vector2.new(if listShown then 0 else 1, 0)
	column.Position = if listShown then UDim2.fromOffset(L.Margin, top) else UDim2.new(1, -L.Margin, 0, top)
end

---------------------------------------------------------------------
-- Chip do relógio e do estoque (topo do meio)
---------------------------------------------------------------------

-- uma loja no chip: o desenho dela, o nome e uma moeda por roubo que ainda cabe nesta rodada (ou FECHADA)
local function shopRow(frame: Frame, name: string): ShopRow
	local S = Config.UI.Stock
	local row = UI.create("Frame", { Name = name, Size = UDim2.new(1, -20, 0, S.ShopH), BackgroundTransparency = 1, Visible = false, Parent = frame })
	local icon = UI.create("ImageLabel", {
		Name = "Icon", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, -2, 0.5, -1), Size = UDim2.fromOffset(S.ShopH + 4, S.ShopH + 4), BackgroundTransparency = 1, ScaleType = Enum.ScaleType.Fit, Parent = row,
	})
	local text = UI.label({
		Name = "ShopName", Position = UDim2.fromOffset(S.ShopH + 8, 2), Size = UDim2.new(1, -(S.ShopH + 18 + S.DotsW), 1, -5), StrokeThickness = 1.5, TextXAlignment = Enum.TextXAlignment.Left, Parent = row,
	})
	local dots = UI.create("Frame", { Name = "Dots", AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.fromScale(1, 0.5), Size = UDim2.fromOffset(S.DotsW, S.Dot), BackgroundTransparency = 1, Parent = row }, {
		UI.create("UIListLayout", { Padding = UDim.new(0, 5), FillDirection = Enum.FillDirection.Horizontal, HorizontalAlignment = Enum.HorizontalAlignment.Right, SortOrder = Enum.SortOrder.LayoutOrder }),
	})
	local shut = UI.label({
		Name = "Shut", AnchorPoint = Vector2.new(1, 0), Position = UDim2.fromScale(1, 0), Size = UDim2.new(0, S.DotsW, 1, -3), Text = Locale.T("SHOP_FECHADA"), Font = UI.TitleFont, TextColor3 = C.Red, StrokeThickness = 2,
		TextXAlignment = Enum.TextXAlignment.Right, Visible = false, Parent = row,
	})
	return { Frame = row, Icon = icon, Name = text, Dots = dots, Shut = shut }
end

local function paintDots(host: Frame, left: number, per: number)
	local S = Config.UI.Stock
	for i = 1, per do
		local dot = host:FindFirstChild("Dot" .. i) or UI.create("Frame", { Name = "Dot" .. i, LayoutOrder = i, Size = UDim2.fromOffset(S.Dot, S.Dot), Parent = host }, { UI.corner(S.Dot), UI.border(C.Ink, 2.5) });
		(dot :: Frame).BackgroundColor3 = if i <= left then C.Action else C.Before
	end
	for _, dot in host:GetChildren() do
		if dot:IsA("Frame") then
			dot.Visible = dot.LayoutOrder <= per
		end
	end
	host:SetAttribute("Left", left)
end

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
	-- o caminhão da reposição e quanto falta para ele chegar
	UI.icon({
		Name = "Truck", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(28, S.Pad + S.TimerH // 2 - 2), Size = UDim2.fromOffset(S.TimerH + 20, S.TimerH + 20), Rotation = -4, ZIndex = 3, Parent = frame,
	}, AssetIds.caminhao, "")
	UI.label({
		Name = "Caption", Position = UDim2.fromOffset(62, S.Pad + 4), Size = UDim2.new(1, -62 - 92, 0, S.TimerH - 9), Text = Locale.T("HUD_STOCK"), TextColor3 = C.TextSoft, StrokeThickness = 1.5,
		TextXAlignment = Enum.TextXAlignment.Left, Parent = frame,
	})
	stockTimer = UI.label({
		Name = "Timer", AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, -10, 0, S.Pad), Size = UDim2.fromOffset(78, S.TimerH), Text = "", TextColor3 = C.Gold, StrokeThickness = 2,
		TextXAlignment = Enum.TextXAlignment.Right, Parent = frame,
	})
	stockRows = { shopRow(frame, "Big"), shopRow(frame, "Small") }
end

type Shop = { Id: string, Left: number, Per: number, Shut: boolean }

-- uma loja da zona do jogador, a grande ou a lojinha, ou nil na praça
local function currentShop(id: string?): Shop?
	if not id then
		return nil
	end
	local shops = workspace:FindFirstChild(ShopBook.Folder(id))
	local model = shops and shops:FindFirstChild(id)
	local per = ShopBook.PerRound(id)
	local left = if model then tonumber(model:GetAttribute("Stock")) else nil
	-- o tutorial na Pastelaria nunca fica sem loja (o servidor não limita): a linha mostra aberta e cheia
	local step = Players.LocalPlayer:GetAttribute("Tutorial")
	local exempt = id == Config.Tutorial.TargetShop and type(step) == "number" and step <= Config.Tutorial.Steps
	local closed = model ~= nil and model:GetAttribute("Closed") == true
	local _, shut = StockRules.Line(left, closed, per, exempt)
	return { Id = id, Left = if exempt then per elseif shut then 0 else math.min(left or per, per), Per = per, Shut = shut }
end

local function refreshStock()
	local frame, timer = stockChip, stockTimer
	if not (frame and timer) then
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
		timer.Text = Locale.Time(math.max(0, endsAt - workspace:GetServerTimeNow()))
		local zone = ZoneLight.Current()
		-- a loja grande em cima, a lojinha embaixo; no tutorial só a grande: o primeiro alvo é um só
		local step = Players.LocalPlayer:GetAttribute("Tutorial")
		local learning = type(step) == "number" and step <= Config.Tutorial.Steps
		local y = S.Pad + S.TimerH + 2
		for i, shop in { currentShop(SHOP_OF_ZONE[zone]) or false, currentShop(if learning then nil else ShopBook.InZone(zone)) or false } :: { any } do
			local row = stockRows[i]
			row.Frame.Visible = shop ~= false
			if shop then
				row.Frame.Position = UDim2.fromOffset(10, y)
				local heist = HeistBook.Find(shop.Id)
				row.Icon.Image = heist and AssetIds[heist.Icon] or ""
				row.Name.Text = Locale.T("SHOP_" .. shop.Id)
				row.Dots.Visible, row.Shut.Visible = not shop.Shut, shop.Shut
				paintDots(row.Dots, shop.Left, shop.Per)
				y += S.ShopH
			end
		end
		height = y + S.Pad
		frame.Size = UDim2.fromOffset(S.W, height)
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
			local now = tonumber(count) or 0
			local token = label.Parent :: Frame
			local more = lastCounts[name] ~= nil and now > lastCounts[name]
			lastCounts[name] = now
			label.Text = Format.Short(now)
			token.Visible = now > 0
			if more then
				UI.pulse(token, 0.25) -- ganhou mais um: a ficha pula
			end
		end
	end
end

return Hud
