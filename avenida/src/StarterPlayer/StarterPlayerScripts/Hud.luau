--[[
	Hud (ModuleScript em StarterPlayer > StarterPlayerScripts)
	A tela fixa do jogo, sem caixas (Toy): o malote com o dinheiro e a renda, o tênis com a velocidade e a barra do fôlego no canto de cima à esquerda, os desenhos grandes
	(Base, Golpes — o celular — e LOJA) e os pequenos (Ajustes, Opinião e DANÇA) logo abaixo, e na direita os contadores
	(decodificadores e Peças): o desenho e o número; o que ele não tem não aparece. O "!" na Base avisa que dá para melhorar alguma coisa.
	No computador e no tablet o canto de cima à direita é da lista de jogadores do Roblox (a leaderstats do ranking): lá os
	contadores ficam embaixo dos botões. No celular a lista começa escondida e eles continuam na direita.
	  Hud.Mount(screenGui)  - cria tudo (chamar uma vez; o ScreenGui deve ter IgnoreGuiInset = true)
	  Hud.Update(snapshot)  - recebe o State do servidor
	  Hud.OnBase            - função chamada ao tocar em Base (a Tarefa 14 liga o painel da base)
	  Hud.OnPhone           - função chamada ao tocar em Golpes (o celular com a lista)
	  Hud.OnStore           - função chamada ao tocar em LOJA (a de Robux; o botão só existe com alguma coisa à venda)
	  Hud.OnDance           - função chamada ao tocar em DANÇA (a roda de danças)
	  Hud.OnSettings        - função chamada ao tocar em Ajustes (painel de gráficos baixos)
	  Hud.OnFeedback        - função chamada ao tocar em Opinião (painel de estrelas e texto)
	  Hud.BaseRect()        - posição e tamanho do botão Base na tela (a seta do tutorial aponta para ele)
	  Hud.Stacked()         - os botões grandes estão um embaixo do outro (computador) ou lado a lado
	  Hud.CenterTop()       - onde começa o topo do meio (com o celular em pé, embaixo das colunas)
	  Hud.SetStockHidden(b) - com o malote na mão o relógio das lojas some
	O relógio das lojas (parte D, Task 2), pequeno no canto de cima à direita: "Lojas cheias em 4:32" (Workspace.Shops.RoundEndsAt
	contra o relógio do servidor) e, dentro de uma zona, o desenho da loja dela com as bolinhas do estoque (atributo Stock da loja;
	"FECHADA" quando acaba).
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
local PurchaseRules = require(Shared:WaitForChild("PurchaseRules"))
local HeistBook = require(Shared:WaitForChild("HeistBook"))
local MissionRules = require(Shared:WaitForChild("MissionRules"))
local ShopBook = require(Shared:WaitForChild("ShopBook"))
local StockRules = require(Shared:WaitForChild("StockRules"))
local RankingRules = require(Shared:WaitForChild("RankingRules"))
local StoreRules = require(Shared:WaitForChild("StoreRules"))
local TreadmillRules = require(Shared:WaitForChild("TreadmillRules"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local ZoneLight = require(script.Parent:WaitForChild("ZoneLight"))

local player = Players.LocalPlayer
local Hud = {}
Hud.OnBase = nil :: (() -> ())?
Hud.OnPhone = nil :: (() -> ())?
Hud.OnSettings = nil :: (() -> ())?
Hud.OnFeedback = nil :: (() -> ())?
Hud.OnStore = nil :: (() -> ())?
Hud.OnDance = nil :: (() -> ())?

local C = UI.Colors
local L = Config.UI.Hud
local BIG = if StoreRules.Open(Config.Store) then { "Base", "Phone", "Store" } else { "Base", "Phone" } -- a LOJA só existe com alguma coisa à venda
local SMALL = { "Settings", "Feedback", "Dance" }
local UPGRADES = { "House", "Fence", "Farm", "Treadmill", "Stamina" }
local COUNTERS = { "Comum", "Raro", "Epico", "Parts" } -- ordem dos contadores da direita
-- ícone de cada contador: nome do arquivo em avenida/art/icons (chave de AssetIds)
local COUNTER_ICON = { Comum = "decod_comum", Raro = "decod_raro", Epico = "decod_epico", Parts = "pecas" }

local walletLabel: TextLabel? = nil
local incomeLabel: TextLabel? = nil
local staminaFill: ((number, Color3?, number?) -> ())? = nil
local staminaLabel: TextLabel? = nil
local staminaHeart: GuiObject? = nil
local staminaLow = false
local speedLabel: TextLabel? = nil
local lastSpeed: number? = nil
local turboTag: TextLabel? = nil -- "TURBO", do lado do número: o do começo (até a primeira entrega) e o comprado, com o tempo que resta
local partyTag: TextLabel? = nil -- "2x 4:32", na malinha, enquanto dura a FESTA 2x
local SPEED = Color3.fromHex("#5FE1FF")
local counterLabels: { [string]: TextLabel } = {}
local counterColumn: Frame? = nil
local leftColumn: Frame? = nil
local menus: { [string]: TextButton } = {}
local badge: Frame? = nil
local phoneBadge: Frame? = nil
local lastWallet: number? = nil
local lastCounts: { [string]: number } = {}
local characterConns: { RBXScriptConnection } = {}
local stockChip: Frame? = nil
local stockStrip: ScreenGui? = nil
local stockTimer: TextLabel? = nil
type ShopRow = { Frame: Frame, Icon: ImageLabel, Dots: Frame, Shut: TextLabel }
local stockRows: { ShopRow } = {} -- 1 = a loja grande da zona, 2 = a lojinha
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

-- os botões grandes ficam em pé só onde não tem direcional de toque embaixo deles e sobra altura
function Hud.Stacked(): boolean
	local view = UI.viewport()
	return not UserInputService.TouchEnabled and view.X > view.Y and view.Y / UI.currentScale() >= L.TallView
end

local function leftHeight(): number
	return L.Top + (if Hud.Stacked() then #BIG * L.Step else L.Step) + L.Small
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
	if character:GetAttribute("Knocked") == true then
		fill(ratio, C.Off)
		text.Text = UI.upper(Locale.T("HUD_DIZZY"))
	else
		fill(ratio, if ratio < 0.25 then C.Red elseif ratio < 0.5 then C.Orange else C.Action)
		text.Text = tostring(math.floor(value))
	end
	-- acabando: o coração dá uma batida
	local low = ratio < 0.25
	if low and not staminaLow and staminaHeart then
		UI.pulse(staminaHeart, 0.35)
	end
	staminaLow = low
end

-- a velocidade de verdade do personagem (a da esteira e a do skate; o malote pesa à parte); antes de ele nascer, a do save
local function refreshSpeed(speed: number?)
	local label = speedLabel
	if not label or not speed then
		return
	end
	label.Text = Format.Number(speed, if speed % 1 == 0 then 0 else 1, "", if Locale.Language() == "pt" then "," else ".")
	if lastSpeed and speed > lastSpeed then
		UI.pulse(label, 0.25)
	end
	lastSpeed = speed
end

-- o turbo do começo (o atributo Turbo, do servidor) e o comprado (TurboLeft, os segundos que restam): o número fica dourado, com a palavra
-- do lado. Com o malote nas costas a velocidade é a normal e o relógio do turbo para: a palavra se apaga
local function refreshTurbo()
	local label, tag = speedLabel, turboTag
	if not (label and tag) then
		return
	end
	local left = tonumber(player:GetAttribute("TurboLeft"))
	local on = player:GetAttribute("Turbo") == true or left ~= nil
	local character = player.Character
	local paused = left ~= nil and character ~= nil and (tonumber(character:GetAttribute("Carrying")) or 0) > 0
	label.TextColor3 = if on and not paused then C.Gold else SPEED
	tag.Text = Locale.T("HUD_TURBO") .. (if left then " " .. Format.Time(left) else "")
	tag.TextColor3 = if paused then C.Off else C.Orange
	if on and not tag.Visible then
		tag.Visible = true
		UI.popIn(tag)
	elseif not on then
		tag.Visible = false
	end
end

-- a FESTA 2x: quanto falta, pelo relógio do servidor
local function refreshParty()
	local tag = partyTag
	if not tag then
		return
	end
	local ends = tonumber(workspace:GetAttribute("PartyUntil"))
	local left = if ends then ends - workspace:GetServerTimeNow() else 0
	if left > 0 then
		tag.Text = "2x " .. Format.Time(left)
		if not tag.Visible then
			tag.Visible = true
			UI.popIn(tag)
		end
	else
		tag.Visible = false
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
	local function speed()
		refreshSpeed(tonumber(character:GetAttribute("BaseWalkSpeed")))
	end
	table.insert(characterConns, character:GetAttributeChangedSignal("BaseWalkSpeed"):Connect(speed))
	speed()
	for _, name in { "Stamina", "MaxStamina", "Knocked" } do
		table.insert(characterConns, character:GetAttributeChangedSignal(name):Connect(refresh))
	end
	table.insert(characterConns, character:GetAttributeChangedSignal("Carrying"):Connect(refreshTurbo))
	refresh()
end

---------------------------------------------------------------------
-- Montagem
---------------------------------------------------------------------

-- onde cada botão fica nesta tela
local function placeLeft()
	local column = leftColumn
	if not column then
		return
	end
	local stacked = Hud.Stacked()
	for i, name in BIG do
		menus[name].Position = if stacked then UDim2.fromOffset(0, L.Top + (i - 1) * L.Step) else UDim2.fromOffset((i - 1) * L.Col, L.Top)
	end
	local y = L.Top + (if stacked then #BIG * L.Step else L.Step)
	for i, name in SMALL do
		if menus[name] then
			-- deitados, cada pequeno fica embaixo de um grande: no toque a área dele cresce e não pode pegar a do vizinho
			menus[name].Position = UDim2.fromOffset(if stacked then (i - 1) * L.SmallStep else (i - 1) * L.Col + (L.Col - L.Small) // 2, y)
		end
	end
	column.Size = UDim2.fromOffset(L.W, leftHeight())
end

local function menu(column: Frame, name: string, color: Color3, image: string, key: string, press: () -> ())
	local small = table.find(SMALL, name) ~= nil
	local side = if small then L.Small else L.Col
	local letters = Locale.T("HUD_ICON_" .. name)
	local button, text = UI.bare({ Name = name, Size = UDim2.fromOffset(side, if small then L.Small else L.Step - 4), Parent = column }, if small then "" else UI.upper(Locale.T(key)), press)
	UI.icon({
		Name = "Icon", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0), Size = if small then UDim2.fromScale(1, 1) else UDim2.fromOffset(L.Icon, L.Icon), TextColor3 = color, Parent = button,
	}, AssetIds[image] or AssetIds["kit_i_" .. image], letters)
	text.Position, text.Size, text.ZIndex, text.Visible = UDim2.new(0, -6, 1, -L.Name), UDim2.new(1, 12, 0, L.Name), 3, not small;
	(text:FindFirstChildOfClass("UIStroke") :: UIStroke).Thickness = 3.5
	menus[name] = button
end

-- a bolinha vermelha com "!", na quina de um botão
local function alert(name: string): Frame
	local ball = UI.create("Frame", { Name = "Badge", AnchorPoint = Vector2.new(1, 0), Position = UDim2.fromScale(1, 0), Size = UDim2.fromOffset(L.Badge, L.Badge), BackgroundColor3 = C.Red, Skin = false, Visible = false, ZIndex = 4, Parent = menus[name] }, {
		UI.corner(L.Badge), UI.border(C.Ink, 3),
	})
	UI.label({ Name = "Text", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.8, 0.8), Font = UI.TitleFont, Text = "!", StrokeThickness = 0, ZIndex = 5, Parent = ball })
	return ball
end

local function buildLeft(root: Instance)
	local column = UI.create("Frame", {
		Name = "Left", BackgroundTransparency = 1, Position = UDim2.fromOffset(L.Margin, UI.TOP_INSET + L.Margin), Size = UDim2.fromOffset(L.W, leftHeight()), Parent = root,
	})
	UI.autoScale(column)
	leftColumn = column

	-- o malote, o dinheiro e a renda
	local wallet = UI.create("Frame", { Name = "Wallet", Size = UDim2.fromOffset(L.W, L.MoneyH + L.IncomeH), BackgroundTransparency = 1, Parent = column })
	UI.icon({
		Name = "Icon", Size = UDim2.fromOffset(L.Bag, L.Bag), Position = UDim2.fromOffset(-2, -4), Rotation = -4, TextColor3 = C.Gold, ZIndex = 3, Parent = wallet,
	}, AssetIds.malote or AssetIds.kit_i_malote, Locale.T("HUD_ICON_Wallet"))
	partyTag = UI.label({
		Name = "Party", AnchorPoint = Vector2.new(0.5, 1), Size = UDim2.fromOffset(L.Bag + 14, 25), Position = UDim2.fromOffset(L.Bag / 2, L.Bag + 2), Rotation = -4, Font = UI.TitleFont, StrokeThickness = 3.5,
		Text = "", TextColor3 = C.Action, Visible = false, ZIndex = 4, Parent = wallet,
	})
	local x = L.Bag + 4
	walletLabel = UI.label({
		Name = "Amount", Size = UDim2.new(1, -x, 0, L.MoneyH), Position = UDim2.fromOffset(x, 0), Font = UI.TitleFont, StrokeThickness = 4, Text = money(0), TextColor3 = C.Gain,
		TextXAlignment = Enum.TextXAlignment.Left, Parent = wallet,
	})
	incomeLabel = UI.label({
		Name = "Income", Size = UDim2.new(1, -x, 0, L.IncomeH), Position = UDim2.fromOffset(x + 1, L.MoneyH - 2), Font = UI.TitleFont, Text = UI.upper(Locale.T("HUD_INCOME", { amount = 0 })), StrokeThickness = 3,
		TextXAlignment = Enum.TextXAlignment.Left, Parent = wallet,
	})

	-- o tênis e a velocidade de agora (treina na esteira)
	local y = L.MoneyH + L.IncomeH + 2
	local speed = UI.create("Frame", { Name = "Speed", Position = UDim2.fromOffset(0, y), Size = UDim2.fromOffset(L.W, L.SpeedH), BackgroundTransparency = 1, Parent = column })
	UI.icon({ Name = "Icon", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0, L.Bag / 2, 0.5, 0), Size = UDim2.fromOffset(L.Shoe, L.Shoe), Rotation = -6, ZIndex = 3, Parent = speed }, AssetIds.tenis or AssetIds.esteira, "")
	speedLabel = UI.label({
		Name = "Value", Size = UDim2.new(1, -x, 1, 0), Position = UDim2.fromOffset(x, 0), Font = UI.TitleFont, StrokeThickness = 3.5, Text = "", TextColor3 = SPEED, TextXAlignment = Enum.TextXAlignment.Left, Parent = speed,
	})
	turboTag = UI.label({
		Name = "Turbo", AnchorPoint = Vector2.new(0, 0.5), Size = UDim2.fromOffset(L.TurboW, L.SpeedH - 8), Position = UDim2.new(0, x + L.TurboX, 0.5, 0), Rotation = -5, Font = UI.TitleFont, StrokeThickness = 3,
		Text = Locale.T("HUD_TURBO"), TextColor3 = C.Orange, TextXAlignment = Enum.TextXAlignment.Left, Visible = false, ZIndex = 2, Parent = speed,
	})
	player:GetAttributeChangedSignal("Turbo"):Connect(refreshTurbo)
	player:GetAttributeChangedSignal("TurboLeft"):Connect(refreshTurbo)
	refreshTurbo()

	-- o fôlego: a barra de geleia com o coração na ponta
	local tube, fill = Toy.Bar(column, { Name = "Stamina", Position = UDim2.fromOffset(16, y + L.SpeedH + 4), Size = UDim2.fromOffset(L.W - 26, L.TubeH) }, C.Action, Color3.fromHex("#FF4F7B"))
	staminaFill = fill
	staminaLabel = UI.label({ Name = "Text", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.55, 0.5), Size = UDim2.new(1, -70, 0, 27), Font = UI.TitleFont, Text = "", StrokeThickness = 3.5, ZIndex = 6, Parent = tube })
	staminaHeart = UI.icon({
		Name = "Icon", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0, 10, 0.5, 0), Size = UDim2.fromOffset(L.Heart, L.Heart), Rotation = -8, ZIndex = 6, Parent = tube,
	}, AssetIds.folego, "")

	-- os desenhos que abrem as telas
	menu(column, "Base", C.Blue, "casa", "HUD_BASE", function()
		if Hud.OnBase then
			Hud.OnBase()
		end
	end)
	menu(column, "Phone", C.Orange, "celular", "HUD_PHONE", function()
		if Hud.OnPhone then
			Hud.OnPhone()
		end
	end)
	menu(column, "Settings", C.Gray, "ajustes", "HUD_SETTINGS", function()
		if Hud.OnSettings then
			Hud.OnSettings()
		end
	end)
	menu(column, "Feedback", C.Purple, "opiniao", "HUD_FEEDBACK", function()
		if Hud.OnFeedback then
			Hud.OnFeedback()
		end
	end)
	-- o "!" vermelho: dá para comprar alguma melhoria da Base agora; no celular, uma missão pronta espera o prêmio
	badge, phoneBadge = alert("Base"), alert("Phone")
	if table.find(BIG, "Store") then
		menu(column, "Store", C.Green, "loja", "HUD_STORE", function()
			if Hud.OnStore then
				Hud.OnStore()
			end
		end)
	end
	menu(column, "Dance", C.Pink, "danca", "HUD_DANCE", function()
		if Hud.OnDance then
			Hud.OnDance()
		end
	end)
	placeLeft()
end

-- os contadores: uma fileira de desenhos com o número no canto. O que está em zero não aparece
local function buildRight(root: Instance)
	local column = UI.create("Frame", {
		Name = "Right",
		AnchorPoint = Vector2.new(1, 0),
		BackgroundTransparency = 1,
		Position = UDim2.new(1, -L.Margin, 0, UI.TOP_INSET + L.Margin),
		Size = UDim2.fromOffset(L.W, L.CounterH),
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
	for i, name in COUNTERS do
		local token = UI.create("Frame", { Name = name, LayoutOrder = i, Size = UDim2.fromOffset(L.Token, L.CounterH), BackgroundTransparency = 1, Visible = false, Parent = column })
		UI.icon({
			Name = "Icon", AnchorPoint = Vector2.new(0.5, 0.5), Size = UDim2.fromOffset(L.CounterH, L.CounterH), Position = UDim2.new(0.5, -6, 0.5, 0), Rotation = -5,
			TextColor3 = if name == "Parts" then C.Teal else C.Purple, ZIndex = 2, Parent = token,
		}, AssetIds[COUNTER_ICON[name]], Locale.T("HUD_ICON_" .. name))
		counterLabels[name] = UI.label({
			Name = "Count", AnchorPoint = Vector2.new(1, 1), Size = UDim2.new(1, -4, 0, 26), Position = UDim2.new(1, -2, 1, 3), Font = UI.TitleFont, Text = "0", StrokeThickness = 3.5,
			TextXAlignment = Enum.TextXAlignment.Right, ZIndex = 3, Parent = token,
		})
	end
end

-- o relógio das lojas cabe na faixa do topo: na altura dela e entre os botões do Roblox e a beirada (celular em pé)
local function fitStock()
	local frame, strip = stockChip, stockStrip
	if not (frame and strip) then
		return
	end
	local S, area, scale = Config.UI.Stock, strip.AbsoluteSize, UI.currentScale()
	local high = if area.Y > 0 then math.min(area.Y, UI.TOP_INSET) else UI.TOP_INSET
	local wide = if area.X > 0 then area.X else UI.viewport().X
	local tall = (S.LineH + S.ShopH) * scale
	local fit = math.min(1, high / tall, (wide - S.Margin) / (S.W * scale))
	UI.autoScale(frame, fit)
	frame.Position = UDim2.new(1, -S.Margin, 0, math.max(0, math.floor((high - tall * fit) / 2)))
end

-- os contadores: no canto da direita ou, onde a lista de jogadores do Roblox aparece, embaixo dos botões da esquerda
function Hud.PlaceCounters()
	placeLeft()
	fitStock()
	local column = counterColumn
	if not column then
		return
	end
	local view, top = UI.viewport(), UI.TOP_INSET + L.Margin
	local listShown = RankingRules.ListShown(UserInputService.TouchEnabled, view.X, view.Y)
	if listShown then
		top += math.ceil((leftHeight() + L.Gap) * UI.currentScale())
	end
	column.Row.HorizontalAlignment = if listShown then Enum.HorizontalAlignment.Left else Enum.HorizontalAlignment.Right
	column.AnchorPoint = Vector2.new(if listShown then 0 else 1, 0)
	column.Position = if listShown then UDim2.fromOffset(L.Margin, top) else UDim2.new(1, -L.Margin, 0, top)
end

---------------------------------------------------------------------
-- O relógio das lojas (canto de cima à direita, na faixa dos botões do Roblox)
---------------------------------------------------------------------

-- uma loja na linha de baixo: o desenho dela e uma moeda por roubo que ainda cabe nesta rodada (ou FECHADA)
local function shopRow(line: Frame, name: string, order: number): ShopRow
	local S = Config.UI.Stock
	local row = UI.create("Frame", { Name = name, LayoutOrder = order, Size = UDim2.fromOffset(S.ShopH, S.ShopH), BackgroundTransparency = 1, Visible = false, Parent = line })
	local icon = UI.create("ImageLabel", { Name = "Icon", Size = UDim2.fromOffset(S.ShopH, S.ShopH), BackgroundTransparency = 1, ScaleType = Enum.ScaleType.Fit, Parent = row })
	local x = S.ShopH + S.IconGap
	local dots = UI.create("Frame", { Name = "Dots", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, x, 0.5, 0), Size = UDim2.new(1, -x, 0, S.Dot), BackgroundTransparency = 1, Parent = row }, {
		UI.create("UIListLayout", { Padding = UDim.new(0, S.DotGap), FillDirection = Enum.FillDirection.Horizontal, SortOrder = Enum.SortOrder.LayoutOrder }),
	})
	local shut = UI.label({
		Name = "Shut", Position = UDim2.fromOffset(x, 3), Size = UDim2.new(1, -x, 1, -5), Text = UI.upper(Locale.T("SHOP_FECHADA")), Font = UI.TitleFont, TextColor3 = C.Action, StrokeThickness = 3, Visible = false, Parent = row,
	})
	return { Frame = row, Icon = icon, Dots = dots, Shut = shut }
end

local function paintDots(host: Frame, left: number, per: number)
	local S = Config.UI.Stock
	for i = 1, per do
		local dot = host:FindFirstChild("Dot" .. i) or UI.create("Frame", { Name = "Dot" .. i, LayoutOrder = i, Size = UDim2.fromOffset(S.Dot, S.Dot), Skin = false, Parent = host }, { UI.corner(S.Dot), UI.border(C.Ink, 2.5) });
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
	-- TopbarSafeInsets: a tela já vem do tamanho do pedaço livre daquela faixa (sem os botões do Roblox e sem o recorte da câmera)
	local strip = UI.create("ScreenGui", { Name = "AvenidaClock", ScreenInsets = Enum.ScreenInsets.TopbarSafeInsets, ResetOnSpawn = false, ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Parent = root.Parent })
	local frame = UI.create("Frame", { Name = "Stock", AnchorPoint = Vector2.new(1, 0), Size = UDim2.fromOffset(S.W, S.LineH + S.ShopH), BackgroundTransparency = 1, Visible = false, Parent = strip })
	stockChip, stockStrip = frame, strip
	UI.label({
		Name = "Caption", Position = UDim2.fromOffset(0, (S.LineH - S.CaptionH) // 2 + 1), Size = UDim2.new(1, -(S.TimeW + 6), 0, S.CaptionH), Text = UI.upper(Locale.T("HUD_STOCK")), Font = UI.TitleFont, StrokeThickness = 3,
		TextXAlignment = Enum.TextXAlignment.Right, Parent = frame,
	})
	stockTimer = UI.label({
		Name = "Timer", AnchorPoint = Vector2.new(1, 0), Position = UDim2.fromScale(1, 0), Size = UDim2.fromOffset(S.TimeW, S.LineH), Text = "", Font = UI.TitleFont, TextColor3 = C.Action, StrokeThickness = 3,
		TextXAlignment = Enum.TextXAlignment.Right, Parent = frame,
	})
	local line = UI.create("Frame", { Name = "Shops", Position = UDim2.fromOffset(0, S.LineH), Size = UDim2.new(1, 0, 0, S.ShopH), BackgroundTransparency = 1, Parent = frame }, {
		UI.create("UIListLayout", { Padding = UDim.new(0, S.Gap), FillDirection = Enum.FillDirection.Horizontal, HorizontalAlignment = Enum.HorizontalAlignment.Right, SortOrder = Enum.SortOrder.LayoutOrder }),
	})
	stockRows = { shopRow(line, "Big", 1), shopRow(line, "Small", 2) }
	fitStock()
	strip:GetPropertyChangedSignal("AbsoluteSize"):Connect(fitStock)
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
	local shops = workspace:FindFirstChild("Shops")
	local endsAt = if shops and not stockHidden then tonumber(shops:GetAttribute("RoundEndsAt")) else nil
	frame.Visible = endsAt ~= nil
	if not endsAt then
		return
	end
	local S = Config.UI.Stock
	timer.Text = Locale.Time(math.max(0, endsAt - workspace:GetServerTimeNow()))
	local zone = ZoneLight.Current()
	-- a loja grande e a lojinha da zona; no tutorial só a grande: o primeiro alvo é um só
	local step = Players.LocalPlayer:GetAttribute("Tutorial")
	local learning = type(step) == "number" and step <= Config.Tutorial.Steps
	for i, shop in { currentShop(SHOP_OF_ZONE[zone]) or false, currentShop(if learning then nil else ShopBook.InZone(zone)) or false } :: { any } do
		local row = stockRows[i]
		row.Frame.Visible = shop ~= false
		if shop then
			local heist = HeistBook.Find(shop.Id)
			row.Icon.Image = heist and AssetIds[heist.Icon] or ""
			row.Dots.Visible, row.Shut.Visible = not shop.Shut, shop.Shut
			row.Frame.Size = UDim2.fromOffset(S.ShopH + S.IconGap + (if shop.Shut then S.ShutW else shop.Per * (S.Dot + S.DotGap) - S.DotGap), S.ShopH)
			paintDots(row.Dots, shop.Left, shop.Per)
		end
	end
end

-- onde começa o topo do meio: com o celular em pé, embaixo das duas colunas (não cabe entre elas)
function Hud.CenterTop(): number
	local view, top = UI.viewport(), UI.TOP_INSET + Config.UI.Toast.Margin
	if view.Y <= view.X then
		return top
	end
	-- 18: o desenho do golpe pula para fora da placa da rota
	return top + math.floor((leftHeight() + L.Gap + 18) * UI.currentScale())
end

function Hud.SetStockHidden(hidden: boolean)
	if stockHidden ~= hidden then
		stockHidden = hidden
		refreshStock()
	end
end

local function startStock()
	task.spawn(function()
		while true do
			local ok, err = pcall(refreshStock)
			if not ok then
				warn("[Hud] o relógio das lojas falhou:", err)
			end
			pcall(refreshParty)
			task.wait(0.25) -- o texto só muda de segundo em segundo, mas a zona e o estoque pedem resposta rápida
		end
	end)
end

-- (AbsolutePosition, AbsoluteSize) do botão Base, ou nil se o HUD ainda não existe / está escondido
function Hud.BaseRect(): (Vector2?, Vector2?)
	local button = menus.Base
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
		incomeLabel.Text = UI.upper(Locale.T("HUD_INCOME", { amount = Format.Number(income, 0, if Locale.Language() == "pt" then "." else ",") }))
	end
	local character = Players.LocalPlayer.Character
	if not (character and character:GetAttribute("BaseWalkSpeed")) and type(snapshot.Treadmill) == "table" then
		refreshSpeed(TreadmillRules.Speed(tonumber(snapshot.Treadmill.Level) or 0))
	end
	if badge then
		local can = false
		for _, kind in UPGRADES do
			local ok, valid = pcall(PurchaseRules.Validate, snapshot, kind, nil)
			can = can or (ok and valid == true)
		end
		badge.Visible = can
	end
	if phoneBadge then
		phoneBadge.Visible = MissionRules.Waiting(snapshot.Missions)
	end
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
