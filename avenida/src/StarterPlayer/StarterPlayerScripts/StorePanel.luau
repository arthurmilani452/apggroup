--[[
	StorePanel (ModuleScript em StarterPlayer > StarterPlayerScripts)
	A LOJA de Robux (Config.Store): uma vitrine com toldo e quatro cartelas penduradas (VIP, Skates, Festa e Só amigos) e, na do skate, a escolha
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
local Skin = require(script.Parent:WaitForChild("Skin"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local StorePanel = {}

local C = UI.Colors
local L = Config.UI.Store
local S = Config.Store
local STYLES = S.Skates
local ROBUX = utf8.char(0xE002) -- o símbolo do Robux nas letras do Roblox
local ICONS = { Vip = "vip", Skate = "estilo", Party = "festa", Private = "amigos" }
local TERMS = { Vip = "STORE_ONCE", Skate = "STORE_ONCE", Party = "STORE_EACH", Private = "STORE_MONTH" }

type Card = { Key: string, Frame: Frame, Picture: Frame, Button: TextButton, Text: TextLabel, Term: TextLabel }
type Tile = { Id: string, Order: number, Button: TextButton, Tag: Frame }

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

local function gold(label: TextLabel)
	local shine = Instance.new("UIGradient")
	shine.Rotation = 90
	shine.Color = ColorSequence.new(Color3.fromHex(S.Vip.Light), Color3.fromHex(S.Vip.Gold))
	shine.Parent = label
end

---------------------------------------------------------------------
-- As cartelas penduradas na vitrine
---------------------------------------------------------------------
local openStyles: (open: PanelKit.PanelShell) -> ()

-- o aviso fica na base cor-de-rosa da vitrine, embaixo do balcão
local function baseNote(open: PanelKit.PanelShell, name: string, text: string, color: Color3): TextLabel
	return UI.label({
		Name = name, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0.5, 0, 1, L.NoteY), Size = UDim2.new(1, 0, 0, 25), Text = text, Font = UI.TitleFont, TextColor3 = color, StrokeThickness = 3, ZIndex = 6, Parent = open.Body,
	})
end

local function buildCard(list: Instance, key: string, open: PanelKit.PanelShell): Card
	local item = S.Items[key]
	local color = Color3.fromHex(L.Plates[key])
	local frame = UI.create("Frame", { Name = key, BackgroundTransparency = 1, ZIndex = 4, Parent = list })
	-- a cartela de papelão com o furo de pendurar; sem a imagem, uma cor lisa
	local paper = UI.create("Frame", { Name = "Paper", Size = UDim2.new(1, 0, 1, -L.Hang), BackgroundColor3 = color, ZIndex = 4, Parent = frame }, { UI.corner(18), UI.border(C.Ink, 3) })
	frame.Rotation = if #list:GetChildren() % 2 == 0 then 1.2 else -1.2 -- penduradas à mão: nenhuma fica bem reta
	UI.create("Frame", { Name = "Hole", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 10), Size = UDim2.fromOffset(44, 13), BackgroundColor3 = Color3.fromHex("#6B2A55"), Skin = false, ZIndex = 5, Parent = frame }, { UI.corner(7), UI.border(C.Ink, 3) })
	Skin.When(function()
		if paper.Parent then
			paper.BackgroundTransparency = 1;
			(paper:FindFirstChildOfClass("UIStroke") :: UIStroke).Enabled = false
			Toy.Shadow(paper, 0.6, 7)
			Toy.Slice(paper, "Art", "cartela", { ZIndex = 4 }, L.CardArt, color)
		end
	end)
	local pic = UI.create("Frame", { Name = "Picture", BackgroundColor3 = C.White, BackgroundTransparency = 0.62, ZIndex = 5, Parent = frame }, { UI.corner(16) })
	local swap = if key == "Skate" then stage(pic, STYLES.Order[2]) else nil
	if not swap then
		UI.create("ImageLabel", {
			Name = "Image", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, if key == "Vip" then 0.38 else 0.5), Size = UDim2.fromScale(1, if key == "Vip" then 0.86 else 1.08),
			BackgroundTransparency = 1, Image = AssetIds[ICONS[key]] or "", ScaleType = Enum.ScaleType.Fit, ZIndex = 6, Parent = pic,
		})
	end
	if key == "Vip" then -- o nome de quem está olhando, já dourado
		gold(UI.label({
			Name = "MyName", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -2), Size = UDim2.new(1, -8, 0, 32), Text = Players.LocalPlayer.DisplayName or "VIP",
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
			Name = "Look", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, 6), Size = UDim2.new(0.8, 0, 0, 38), BackgroundColor3 = C.Purple, ZIndex = 8, Parent = pic,
		}, Locale.T("STORE_LOOK"), function()
			openStyles(open)
		end)
		look.Active = true
	end
	local function label(name: string, up: number, h: number, props: { [string]: any }): TextLabel -- `up`: quanto acima do pé da cartela
		props.Name, props.Position, props.Size, props.Font, props.StrokeThickness, props.ZIndex, props.Parent = name, UDim2.new(0, 8, 1, -up), UDim2.new(1, -16, 0, h), UI.TitleFont, 3, 5, frame
		return UI.label(props)
	end
	local foot = L.ButtonH + 6
	label("Title", foot + 80, 32, { Text = Locale.T("STORE_" .. key) })
	label("What", foot + 48, 24, { Text = UI.upper(Locale.T("STORE_" .. key .. "_WHAT")), TextColor3 = C.Paper })
	local term = label("Term", foot + 24, 24, { Text = UI.upper(Locale.T(TERMS[key])), TextColor3 = C.Action })
	local card: any = { Key = key, Frame = frame, Picture = pic, Term = term }
	card.Button, card.Text = UI.button({
		Name = if key == "Vip" then "Primary" else "Action", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromScale(0.5, 1), Size = UDim2.new(1, -14, 0, L.ButtonH), BackgroundColor3 = C.Buy, ZIndex = 6, Parent = frame,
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
		card.Term.Text = Locale.T("STORE_YOURS")
	elseif key == "Private" and look == "green" then -- o Roblox só vende na página do jogo: o preço fica escrito e o botão ensina o caminho
		card.Term.Text = priceText(key) .. " " .. UI.upper(Locale.T("STORE_MONTH"))
		card.Button.BackgroundColor3 = C.Action
		card.Text.Text = Locale.T("STORE_HOW")
	end
end

-- a página que está aberta sabe se repintar; o State e os preços que chegam chamam isto
local repaint: (() -> ())? = nil

local function openCards(open: PanelKit.PanelShell)
	open.Body:ClearAllChildren()
	local list = PanelKit.Scroller({ Name = "Cards", Position = UDim2.fromOffset(-6, -6), Size = UDim2.new(1, 12, 1, 12), ZIndex = 3, Parent = open.Body }, {
		UI.create("UIPadding", { PaddingLeft = UDim.new(0, 6), PaddingTop = UDim.new(0, 6), PaddingRight = UDim.new(0, 6), PaddingBottom = UDim.new(0, 6) }),
	})
	baseNote(open, "Note", UI.upper(Locale.T("STORE_NOTE")), C.White)
	local cards: { Card } = {}
	for _, key in S.Order do
		table.insert(cards, buildCard(list, key, open))
	end
	local function place()
		local wide, high = open.Room()
		local cols = if open.Panel.Size.X.Offset < L.NarrowW then 2 else #cards
		local lines = math.ceil(#cards / cols)
		local w = (wide - (cols - 1) * L.Gap) // cols
		local h = math.max(L.CardH, (high - (lines - 1) * L.Gap) // lines)
		for i, card in cards do
			card.Frame.Position = UDim2.fromOffset(((i - 1) % cols) * (w + L.Gap), (i - 1) // cols * (h + L.Gap))
			card.Frame.Size = UDim2.fromOffset(w, h)
			card.Picture.Position, card.Picture.Size = UDim2.fromOffset(14, L.PicY), UDim2.new(1, -28, 1, -L.PicY - L.ButtonH - 94)
		end
	end
	place()
	local fitted = open.Fitted.Event:Connect(place)
	list.Destroying:Once(function()
		fitted:Disconnect()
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

	local left = UI.create("Frame", { Name = "Stage", BackgroundColor3 = Color3.fromHex(L.Plates.Skate), ZIndex = 4, Parent = open.Body }, { UI.corner(18), UI.border(C.Ink, 3) })
	local swap = stage(left, picked)
	if not swap then
		UI.create("ImageLabel", { Name = "Image", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Image = AssetIds.estilo or "", ScaleType = Enum.ScaleType.Fit, ZIndex = 5, Parent = left })
	end
	Toy.Image(left, "Glow", "kit_raios", { Image = AssetIds.kit_raios or "", Size = UDim2.fromScale(1, 1), ImageTransparency = 0.75, ScaleType = Enum.ScaleType.Crop, ZIndex = 4 })
	local title = UI.label({
		Name = "StyleName", Position = UDim2.fromOffset(12, 10), Size = UDim2.new(1, -24, 0, 42), Text = "", Font = UI.TitleFont, StrokeThickness = 4, ZIndex = 8, Parent = left,
	})
	-- o rastro do estilo, com as cores na ordem em que saem do pé
	local trail = UI.create("Frame", {
		Name = "Trail", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -16), Size = UDim2.new(1, -40, 0, 18), BackgroundColor3 = C.White, ZIndex = 8, Parent = left,
	}, { UI.corner(9), UI.border(C.Ink, 3) })
	local trailShine = UI.create("UIGradient", { Parent = trail })

	local right = UI.create("Frame", { Name = "Side", BackgroundTransparency = 1, ZIndex = 4, Parent = open.Body })
	local tiles: { Tile } = {}
	local action: TextButton, actionText: TextLabel
	local need = baseNote(open, "Need", "", C.Action)

	local function refresh()
		local now = own()
		title.Text = Locale.T("STYLE_" .. picked)
		trailShine.Color = trailColors(picked)
		for _, tile in tiles do
			tile.Button.BackgroundColor3 = if tile.Id == picked then C.Action else C.Purple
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
		need.Text = if hasBoard() then "" else UI.upper(Locale.T("STORE_NEED_SKATE", { price = PanelKit.Money(Config.Escape.Skate.Price) }))
	end

	action, actionText = UI.button({
		Name = "Primary", AnchorPoint = Vector2.new(1, 1), Position = UDim2.fromScale(1, 1), Size = UDim2.new(0.58, -5, 0, L.ButtonH), BackgroundColor3 = C.Buy, ZIndex = 5, Parent = right,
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
		Name = "Back", AnchorPoint = Vector2.new(0, 1), Position = UDim2.fromScale(0, 1), Size = UDim2.new(0.42, -5, 0, L.ButtonH), BackgroundColor3 = C.Gray, ZIndex = 5, Parent = right,
	}, Locale.T("STORE_BACK"), function()
		openCards(open)
	end)

	for i, id in STYLES.Order do
		local tile: any = { Id = id, Order = i }
		local button, name = UI.button({ Name = id, BackgroundColor3 = C.Purple, ZIndex = 5, Parent = right }, Locale.T("STYLE_" .. id), function()
			picked = id
			if swap then
				swap(id)
			end
			refresh()
		end)
		name.Position, name.Size = UDim2.new(0, 10, 0.12, 0), UDim2.new(1, -20, 0.46, 0)
		UI.create("Frame", { Name = "Trail", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.72), Size = UDim2.new(1, -36, 0, 13), BackgroundColor3 = C.White, ZIndex = 7, Parent = button },
			{ UI.corner(7), UI.border(C.Ink, 2), UI.create("UIGradient", { Color = trailColors(id) }) })
		tile.Button = button
		tile.Tag = UI.create("Frame", { Name = "Tag", AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, 4, 0, -8), Size = UDim2.fromOffset(78, 27), BackgroundColor3 = C.Gain, Rotation = 4, ZIndex = 8, Parent = button },
			{ UI.corner(10), UI.border(C.Ink, 2.5) })
		UI.label({ Name = "Text", Position = UDim2.fromOffset(5, 2), Size = UDim2.new(1, -10, 1, -4), Text = Locale.T("STYLE_USING"), Font = UI.TitleFont, TextColor3 = C.Ink, StrokeThickness = 0, ZIndex = 9, Parent = tile.Tag })
		table.insert(tiles, tile)
	end

	local function place()
		local wide, high = open.Room()
		if open.Panel.Size.X.Offset < L.NarrowW then
			left.Position, left.Size = UDim2.new(), UDim2.new(1, 0, 0, L.StageTall)
			right.Position, right.Size = UDim2.fromOffset(0, L.StageTall + L.Gap), UDim2.new(1, 0, 1, -L.StageTall - L.Gap)
			high -= L.StageTall + L.Gap
		else
			left.Position, left.Size = UDim2.new(), UDim2.new(0, L.StageW, 1, 0)
			right.Position, right.Size = UDim2.fromOffset(L.StageW + L.Gap, 0), UDim2.new(1, -L.StageW - L.Gap, 1, 0)
			wide -= L.StageW + L.Gap
		end
		-- os seis, dois por linha, no espaço que sobra acima dos botões
		local w, h = (wide - L.Gap) // 2, math.min(L.TileH, (high - L.ButtonH - 3 * L.Gap) // 3)
		for i, tile in tiles do
			tile.Button.Position = UDim2.fromOffset(((i - 1) % 2) * (w + L.Gap), (i - 1) // 2 * (h + L.Gap))
			tile.Button.Size = UDim2.fromOffset(w, h)
		end
	end
	place()
	local fitted = open.Fitted.Event:Connect(place)
	right.Destroying:Once(function()
		fitted:Disconnect()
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
		Name = "Store", Width = L.W, Height = L.H, TallHeight = L.TallH, Title = Locale.T("STORE_TITLE"), Theme = "vitrine",
		OnClose = function()
			shell, repaint = nil, nil
		end,
	})
	shell = open
	openCards(open)
	askPrices(paintNow)
end

return StorePanel
