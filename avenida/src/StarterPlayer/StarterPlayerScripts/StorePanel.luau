--[[
	StorePanel (ModuleScript em StarterPlayer > StarterPlayerScripts)
	A LOJA de Robux (Config.Store): quatro cartões — VIP, Skate de estilo, Festa na Avenida e Servidor privado — e, no do skate, a escolha
	do estilo com a prancha girando em 3D. Só mostra e pede: quem abre a compra, confere e entrega é o servidor (Game/Store), e quem cobra é
	o Roblox. O preço escrito é o que o Roblox responde para este jogador; enquanto não responde, o do Config.
	  StorePanel.Toggle()          - abre ou fecha
	  StorePanel.Update(snapshot)  - recebe o State (Store: { Vip, Skate, Style, Owed }; Escape.Skate: tem o skate do jogo?)
	  StorePanel.Pose()            - pede a pose do VIP (o botão POSE do canto usa também)
]]

local MarketplaceService = game:GetService("MarketplaceService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds"))
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local StoreRules = require(Shared:WaitForChild("StoreRules"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local StorePanel = {}

local C = UI.Colors
local L = Config.UI.Store
local S = Config.Store
local P = Config.UI.Panel
local STYLES = S.Skates
local ROBUX = utf8.char(0xE002) -- o símbolo do Robux nas letras do Roblox
local ICONS = { Vip = "vip", Skate = "estilo", Party = "festa", Private = "amigos" }
local TERMS = { Vip = "STORE_ONCE", Skate = "STORE_ONCE", Party = "STORE_EACH", Private = "STORE_MONTH" }

type Card = { Key: string, Frame: Frame, Button: TextButton, Text: TextLabel, Term: TextLabel }
type Tile = { Id: string, Button: TextButton, Rim: UIStroke, Tag: Frame }

local latest: any = nil
local shell: PanelKit.PanelShell? = nil
local prices: { [string]: number } = {}
local asking = false
local remote: any = nil

local function own(): any
	return if type(latest) == "table" and type(latest.Store) == "table" then latest.Store else { Style = STYLES.Order[1] }
end

local function hasBoard(): boolean
	return type(latest) == "table" and type(latest.Escape) == "table" and latest.Escape.Skate == true
end

---------------------------------------------------------------------
-- O servidor
---------------------------------------------------------------------

-- um pedido por vez; a recusa vira aviso. Devolve se deu certo
local function ask(button: GuiObject?, action: string, id: string?): boolean
	if asking then
		return false
	end
	asking = true
	local called, ok, reason = pcall(function()
		remote = remote or ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Store", 20) :: any
		return remote:InvokeServer(action, id)
	end)
	asking = false
	if called and ok == true then
		return true
	end
	if button and button.Parent then
		UI.shake(button)
	end
	local key = if not called then "STORE_FAILED" else reason
	if type(key) == "string" then
		PanelKit.Toast(key, if key == "STORE_OWNED" or key == "VIP_POSE_WAIT" then "info" else "bad")
	end
	return false
end

function StorePanel.Pose()
	ask(nil, "Pose")
end

-- o preço de verdade (muda por região e em promoção), uma pergunta por item
local function askPrices(done: () -> ())
	for key, item in S.Items do
		if item.Kind ~= "Page" and prices[key] == nil and StoreRules.ForSale(S, key) then
			task.spawn(function()
				local kind = if item.Kind == "Pass" then Enum.InfoType.GamePass else Enum.InfoType.Product
				local ok, info = pcall(MarketplaceService.GetProductInfo, MarketplaceService, item.Id, kind)
				local price = if ok and type(info) == "table" then tonumber(info.PriceInRobux) else nil
				if price then
					prices[key] = price
					done()
				end
			end)
		end
	end
end

local function priceText(key: string): string
	return ROBUX .. " " .. PanelKit.Full(prices[key] or S.Items[key].Price)
end

---------------------------------------------------------------------
-- O skate no quadro
---------------------------------------------------------------------
local function paint(model: Instance, style: string)
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			local label, plain = string.match(d.Name, "^(.-)_(%x%x%x%x%x%x)")
			if label and plain then
				d.Color = Color3.fromHex(StoreRules.SkateColor(S, style, label) or plain)
			end
		end
	end
end

-- o modelo do Blender girando em `area`; devolve a função que troca o estilo (nil = o modelo ainda não chegou: entra a imagem)
local function stage(area: GuiObject, style: string): ((string) -> ())?
	local models = ReplicatedStorage:FindFirstChild("Models3D")
	local from = models and models:FindFirstChild("Skate")
	if not from or not from:IsA("Model") or not from:FindFirstChildWhichIsA("BasePart", true) then
		return nil
	end
	local model = from:Clone()
	for _, d in model:GetDescendants() do
		if string.match(d.Name, "^Pivot") then
			d:Destroy() -- o ponto de apoio do modelo não é parte do desenho
		end
	end
	paint(model, style)
	PanelKit.Stage(area, model, L.Spin)
	return function(id: string)
		if model.Parent then
			paint(model, id)
		end
	end
end

local function trailColors(style: string): ColorSequence
	local keys, colors = {}, STYLES.Styles[style].Trail.Colors
	for i, hex in colors do
		table.insert(keys, ColorSequenceKeypoint.new((i - 1) / (#colors - 1), Color3.fromHex(hex)))
	end
	return ColorSequence.new(keys)
end

local function plate(parent: Instance, name: string, color: Color3, props: { [string]: any }): Frame
	props.Name, props.BackgroundColor3, props.ClipsDescendants, props.Parent = name, color, true, parent
	local frame = UI.create("Frame", props, { UI.corner(16), UI.border(C.Ink, 3), UI.shine() })
	if AssetIds.kit_raios then -- os raios de gibi atrás da peça; os cantos deles são redondos como os do quadro (o corte da moldura é reto)
		UI.create("ImageLabel", {
			Name = "Rays", Position = UDim2.fromOffset(1, 1), Size = UDim2.new(1, -2, 1, -2), BackgroundTransparency = 1, Image = AssetIds.kit_raios,
			ImageTransparency = 0.72, ScaleType = Enum.ScaleType.Crop, ZIndex = props.ZIndex, Parent = frame,
		}, { UI.corner(16) })
	end
	return frame
end

local function gold(label: TextLabel)
	local shine = Instance.new("UIGradient")
	shine.Rotation = 90
	shine.Color = ColorSequence.new(Color3.fromHex(S.Vip.Light), Color3.fromHex(S.Vip.Gold))
	shine.Parent = label
end

---------------------------------------------------------------------
-- Os cartões
---------------------------------------------------------------------
local openStyles: (open: PanelKit.PanelShell) -> ()

local function buildCard(list: Instance, key: string, open: PanelKit.PanelShell): Card
	local item = S.Items[key]
	local color = Color3.fromHex(L.Plates[key])
	local frame = UI.create("Frame", { Name = key, BackgroundColor3 = C.NightRow, Skin = {}, ZIndex = 4, Parent = list }, { UI.corner(20), UI.border(C.Ink, 3) })
	local pic = plate(frame, "Picture", color, { Position = UDim2.fromOffset(10, 10), Size = UDim2.new(1, -20, 0, L.PicH), ZIndex = 5 })
	local swap = if key == "Skate" then stage(pic, STYLES.Order[2]) else nil
	if not swap then
		UI.create("ImageLabel", {
			Name = "Image", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, if key == "Vip" then 0.4 else 0.5), Size = UDim2.fromScale(0.92, if key == "Vip" then 0.72 else 0.9),
			BackgroundTransparency = 1, Image = AssetIds[ICONS[key]] or "", ScaleType = Enum.ScaleType.Fit, ZIndex = 6, Parent = pic,
		})
	end
	if key == "Vip" then -- o nome de quem está olhando, já dourado
		gold(UI.label({
			Name = "MyName", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -8), Size = UDim2.new(1, -20, 0, 40), Text = Players.LocalPlayer.DisplayName or "VIP",
			StrokeThickness = 3, ZIndex = 7, Parent = pic,
		}))
	elseif key == "Skate" then
		if swap then
			local at = 2
			task.spawn(function()
				while frame.Parent and shell == open do
					task.wait(L.SwapEvery)
					if UI.lessMotion() then
						continue
					end
					at = if at >= #STYLES.Order then 2 else at + 1 -- os cinco do passe, sem o de graça
					swap(STYLES.Order[at])
				end
			end)
		end
		local look = UI.button({
			Name = "Look", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -8), Size = UDim2.new(0.74, 0, 0, 42), BackgroundColor3 = C.Purple, ZIndex = 8, Parent = pic,
		}, Locale.T("STORE_LOOK"), function()
			openStyles(open)
		end)
		look.Active = true
	end
	local function label(name: string, y: number, h: number, props: { [string]: any }): TextLabel
		props.Name, props.Position, props.Size, props.ZIndex, props.Parent = name, UDim2.fromOffset(14, y), UDim2.new(1, -28, 0, h), 5, frame
		return UI.label(props)
	end
	label("Title", L.PicH + 18, 42, { Text = Locale.T("STORE_" .. key), Font = UI.TitleFont, TextColor3 = C.White, StrokeThickness = 3 })
	label("What", L.PicH + 64, 76, {
		Text = Locale.T("STORE_" .. key .. "_WHAT"), TextWrapped = true, TextScaled = false, TextSize = 23, Font = UI.NumberFont, TextColor3 = C.TextSoft, StrokeThickness = 0,
		TextYAlignment = Enum.TextYAlignment.Top,
	})
	local term = label("Term", L.CardH - L.ButtonH - 46, 26, { Text = Locale.T(TERMS[key]), Font = UI.NumberFont, TextColor3 = C.Mute, StrokeThickness = 0 })
	local card: any = { Key = key, Frame = frame, Term = term }
	card.Button, card.Text = UI.button({
		Name = if key == "Vip" then "Primary" else "Action", Position = UDim2.new(0, 12, 1, -L.ButtonH - 12), Size = UDim2.new(1, -24, 0, L.ButtonH), BackgroundColor3 = C.Buy, ZIndex = 5, Parent = frame,
	}, "", function()
		if not StoreRules.ForSale(S, key) then
			PanelKit.Toast("STORE_SOON", "info")
		elseif item.Kind == "Page" then
			PanelKit.Toast("STORE_WHERE", "info")
		elseif key == "Vip" and own().Vip then
			open.Close() -- a pose é para ver: a loja sai da frente
			StorePanel.Pose()
		elseif key == "Skate" and own().Skate then
			openStyles(open)
		else
			ask(card.Button, "Buy", key)
		end
	end)
	return card
end

local function refreshCard(card: Card)
	local key = card.Key
	local mine = own()[key] == true
	local text, look = priceText(key), "green"
	if not StoreRules.ForSale(S, key) then
		text, look = Locale.T("STORE_SOON"), "gray"
	elseif mine then
		text = Locale.T(if key == "Vip" then "STORE_POSE" else "STORE_PICK")
	end
	PanelKit.Style(card.Button, card.Text, look, text)
	if mine then
		card.Term.Text, card.Term.TextColor3 = Locale.T("STORE_YOURS"), C.Gain
	elseif key == "Private" and look == "green" then -- o Roblox só vende na página do jogo: o preço fica escrito e o botão ensina o caminho
		card.Term.Text = priceText(key) .. " " .. Locale.T("STORE_MONTH")
		card.Button.BackgroundColor3 = C.Action
		card.Text.Text = Locale.T("STORE_HOW")
	end
end

-- a página que está aberta sabe se repintar; o State e os preços que chegam chamam isto
local repaint: (() -> ())? = nil

local function openCards(open: PanelKit.PanelShell)
	open.Body:ClearAllChildren()
	local list = PanelKit.Scroller({ Name = "Cards", Position = UDim2.fromOffset(-4, -4), Size = UDim2.new(1, 8, 1, -L.NoteH), ZIndex = 3, Parent = open.Body }, {
		UI.create("UIPadding", { PaddingLeft = UDim.new(0, 4), PaddingTop = UDim.new(0, 4), PaddingRight = UDim.new(0, 4), PaddingBottom = UDim.new(0, 6) }),
	})
	UI.label({
		Name = "Note", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, 6), Size = UDim2.new(1, 0, 0, L.NoteH - 6), Text = Locale.T("STORE_NOTE"),
		Font = UI.NumberFont, TextColor3 = C.Action, StrokeThickness = 0, ZIndex = 4, Parent = open.Body,
	})
	local cards: { Card } = {}
	for _, key in S.Order do
		table.insert(cards, buildCard(list, key, open))
	end
	local function place()
		local wide = open.Panel.Size.X.Offset
		local cols = if wide < L.NarrowW then 2 else #cards
		local w = (wide - 2 * P.Pad - (cols - 1) * L.Gap) // cols
		for i, card in cards do
			card.Frame.Position = UDim2.fromOffset(((i - 1) % cols) * (w + L.Gap), (i - 1) // cols * (L.CardH + L.Gap))
			card.Frame.Size = UDim2.fromOffset(w, L.CardH)
		end
	end
	place()
	local sized = open.Panel:GetPropertyChangedSignal("Size"):Connect(place)
	list.Destroying:Once(function()
		sized:Disconnect()
	end)
	local function paintAll()
		for _, card in cards do
			refreshCard(card)
		end
	end
	repaint = paintAll
	paintAll()
	if not UI.lessMotion() then
		for i, card in cards do
			card.Frame.Visible = false
			task.delay((i - 1) * L.CardStep, function()
				card.Frame.Visible = true
				UI.popIn(card.Frame)
			end)
		end
	end
end

---------------------------------------------------------------------
-- A escolha do skate
---------------------------------------------------------------------
function openStyles(open: PanelKit.PanelShell)
	open.Body:ClearAllChildren()
	local mine = own()
	local picked: string = if mine.Skate then mine.Style else STYLES.Order[2]

	local left = plate(open.Body, "Stage", Color3.fromHex(L.Plates.Skate), { ZIndex = 4 })
	local swap = stage(left, picked)
	if not swap then
		UI.create("ImageLabel", { Name = "Image", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Image = AssetIds.estilo or "", ScaleType = Enum.ScaleType.Fit, ZIndex = 5, Parent = left })
	end
	local title = UI.label({
		Name = "StyleName", Position = UDim2.fromOffset(18, 12), Size = UDim2.new(1, -36, 0, 54), Text = "", Font = UI.TitleFont, StrokeThickness = 4, TextXAlignment = Enum.TextXAlignment.Left,
		ZIndex = 8, Parent = left,
	})
	-- o rastro do estilo, com as cores na ordem em que saem do pé
	local trail = UI.create("Frame", {
		Name = "Trail", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -20), Size = UDim2.new(1, -40, 0, 22), BackgroundColor3 = C.White, ZIndex = 8, Parent = left,
	}, { UI.corner(11), UI.border(C.Ink, 3) })
	local trailShine = UI.create("UIGradient", { Parent = trail })

	local right = UI.create("Frame", { Name = "Side", BackgroundTransparency = 1, ZIndex = 4, Parent = open.Body })
	local tiles: { Tile } = {}
	local action: TextButton, actionText: TextLabel
	local need = UI.label({
		Name = "Need", AnchorPoint = Vector2.new(0, 1), Position = UDim2.new(0, 0, 1, -L.ButtonH - 12), Size = UDim2.new(1, 0, 0, 28), Text = "", Font = UI.NumberFont, TextColor3 = C.Orange,
		StrokeThickness = 0, ZIndex = 5, Parent = right,
	})

	local function refresh()
		local now = own()
		title.Text = Locale.T("STYLE_" .. picked)
		trailShine.Color = trailColors(picked)
		for _, tile in tiles do
			tile.Rim.Color = if tile.Id == picked then C.Action else C.Ink
			tile.Button.BackgroundColor3 = if tile.Id == picked then C.Picked else C.NightRow
			tile.Tag.Visible = tile.Id == now.Style
		end
		if picked == now.Style then
			PanelKit.Style(action, actionText, "gray", Locale.T("STYLE_USING"))
		elseif now.Skate or picked == STYLES.Order[1] then
			PanelKit.Style(action, actionText, "green", Locale.T("STYLE_USE"))
		elseif StoreRules.ForSale(S, "Skate") then
			PanelKit.Style(action, actionText, "green", priceText("Skate"))
		else
			PanelKit.Style(action, actionText, "gray", Locale.T("STORE_SOON"))
		end
		-- quem não tem o skate do jogo fica sabendo ANTES de gastar Robux
		need.Text = if hasBoard() then "" else Locale.T("STORE_NEED_SKATE", { price = PanelKit.Money(Config.Escape.Skate.Price) })
	end

	action, actionText = UI.button({
		Name = "Primary", AnchorPoint = Vector2.new(1, 1), Position = UDim2.fromScale(1, 1), Size = UDim2.new(0.62, -6, 0, L.ButtonH), BackgroundColor3 = C.Buy, ZIndex = 5, Parent = right,
	}, "", function()
		local now = own()
		if picked == now.Style then
			return
		elseif now.Skate then
			if ask(action, "Style", picked) and type(latest) == "table" and type(latest.Store) == "table" then
				latest.Store.Style = picked -- o State confirma logo depois
				refresh()
			end
		elseif StoreRules.ForSale(S, "Skate") then
			ask(action, "Buy", "Skate")
		else
			PanelKit.Toast("STORE_SOON", "info")
		end
	end)
	UI.button({
		Name = "Back", AnchorPoint = Vector2.new(0, 1), Position = UDim2.fromScale(0, 1), Size = UDim2.new(0.38, -6, 0, L.ButtonH), BackgroundColor3 = C.Gray, ZIndex = 5, Parent = right,
	}, Locale.T("STORE_BACK"), function()
		openCards(open)
	end)

	for i, id in STYLES.Order do
		local tile: any = { Id = id }
		local button, name = UI.button({ Name = id, BackgroundColor3 = C.NightRow, Skin = "card", Radius = 16, ZIndex = 5, Parent = right }, Locale.T("STYLE_" .. id), function()
			picked = id
			if swap then
				swap(id)
			end
			refresh()
		end)
		button.Lid:Destroy()
		name.Position, name.Size = UDim2.fromOffset(12, 14), UDim2.new(1, -24, 0, 32)
		UI.create("Frame", { Name = "Trail", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -16), Size = UDim2.new(1, -28, 0, 20), BackgroundColor3 = C.White, ZIndex = 6, Parent = button },
			{ UI.corner(10), UI.border(C.Ink, 2), UI.create("UIGradient", { Color = trailColors(id) }) })
		tile.Button, tile.Rim = button, button:FindFirstChildOfClass("UIStroke")
		tile.Tag = UI.create("Frame", { Name = "Tag", AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, 6, 0, -8), Size = UDim2.fromOffset(84, 28), BackgroundColor3 = C.Gain, ZIndex = 7, Parent = button },
			{ UI.corner(10), UI.border(C.Ink, 2) })
		UI.label({ Name = "Text", Position = UDim2.fromOffset(6, 3), Size = UDim2.new(1, -12, 1, -6), Text = Locale.T("STYLE_USING"), Font = UI.NumberFont, TextColor3 = C.Ink, StrokeThickness = 0, ZIndex = 8, Parent = tile.Tag })
		tile.Order = i
		table.insert(tiles, tile)
	end

	local function place()
		local wide, high = open.Panel.Size.X.Offset, open.Panel.Size.Y.Offset
		local narrow = wide < L.NarrowW
		local inside = wide - 2 * P.Pad
		if narrow then
			left.Position, left.Size = UDim2.fromOffset(0, 0), UDim2.new(1, 0, 0, L.StageTall)
			right.Position, right.Size = UDim2.fromOffset(0, L.StageTall + L.Gap), UDim2.new(1, 0, 1, -L.StageTall - L.Gap)
		else
			left.Position, left.Size = UDim2.fromOffset(0, 0), UDim2.new(0, L.StageW, 1, 0)
			right.Position, right.Size = UDim2.fromOffset(L.StageW + L.Gap, 0), UDim2.new(1, -L.StageW - L.Gap, 1, 0)
			inside -= L.StageW + L.Gap
		end
		-- os seis, dois por linha, no espaço que sobra acima dos botões
		local room = high - P.HeaderH - 2 * P.Pad - (if narrow then L.StageTall + L.Gap else 0) - L.ButtonH - 48
		local w, h = (inside - L.Gap) // 2, math.min(L.TileH, (room - 2 * L.Gap) // 3)
		for i, tile in tiles do
			tile.Button.Position = UDim2.fromOffset(((i - 1) % 2) * (w + L.Gap), (i - 1) // 2 * (h + L.Gap))
			tile.Button.Size = UDim2.fromOffset(w, h)
		end
	end
	place()
	local sized = open.Panel:GetPropertyChangedSignal("Size"):Connect(place)
	right.Destroying:Once(function()
		sized:Disconnect()
	end)
	repaint = refresh
	refresh()
end

---------------------------------------------------------------------
-- Entrada
---------------------------------------------------------------------
local function paintNow()
	if shell and repaint then
		repaint()
	end
end

function StorePanel.Update(snapshot: any)
	if type(snapshot) == "table" then
		latest = snapshot
		paintNow()
	end
end

function StorePanel.Toggle()
	if shell then
		shell.Close()
		return
	end
	local open = PanelKit.Shell({
		Name = "Store", Width = L.W, Height = L.H, TallHeight = L.TallH, Title = Locale.T("STORE_TITLE"), HeaderColor = C.Pink,
		OnClose = function()
			shell, repaint = nil, nil
		end,
	})
	shell = open
	openCards(open)
	askPrices(paintNow)
end

return StorePanel
