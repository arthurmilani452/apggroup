--[[
	StorePanel (ModuleScript em StarterPlayer > StarterPlayerScripts)
	A LOJA de Robux (Config.Store): uma vitrine com toldo e as cartelas penduradas. Só entra o que está à venda (StoreRules.Pages): até quatro
	ficam lado a lado; com mais, viram duas abas, GANHAR MAIS e ESTILO, com uma cartela grande e as outras do lado. FANTASIAS, DANCINHAS,
	RASTROS e SKATE abrem a escolha, com o boneco da própria pessoa usando (Doll) e o botão PROVAR.
	Só mostra e pede: quem abre a compra, confere e entrega é o servidor (Game/Store), e quem cobra é o Roblox. O preço escrito é o que o Roblox
	responde para este jogador; enquanto não responde, o do Config.
	  StorePanel.Toggle()          - abre ou fecha
	  StorePanel.Open(chave?)      - abre, já na página ou na escolha dessa chave (a oferta e a roda usam)
	  StorePanel.Update(snapshot)  - recebe o State (Store: o StoreRules.State)
	  StorePanel.Ask(botão?, ação, id?) -> deu certo?   um pedido ao servidor; a recusa vira aviso
	  StorePanel.Price(chave, chegou?)  -> "R$ 199" com o símbolo do Robux; `chegou` é chamada quando o preço de verdade chega
	  StorePanel.Own()             - o que ele tem agora (nunca nil)
	  StorePanel.OnTry             - função(chave): provar no próprio boneco (o StoreOffer liga)
]]

local MarketplaceService = game:GetService("MarketplaceService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local StoreRules = require(Shared:WaitForChild("StoreRules"))
local Doll = require(script.Parent:WaitForChild("Doll"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local Skin = require(script.Parent:WaitForChild("Skin"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local StorePanel = {}
StorePanel.OnTry = nil :: ((string) -> ())?

local C = UI.Colors
local L = Config.UI.Store
local S = Config.Store
local STYLES = S.Skates
local ROBUX = utf8.char(0xE002) -- o símbolo do Robux nas letras do Roblox
local ICONS = { Vip = "vip", Skate = "estilo", Party = "festa", Private = "amigos", Money = "malote", Train = "esteira", Turbo = "tenis", Kit = "presente", Outfits = "cara_2", Dances = "festa", Trails = "tenis" }

type Card = { Key: string, Frame: Frame, Button: TextButton, Text: TextLabel, Term: TextLabel, Picture: Frame, Big: boolean, Place: (number, number) -> () }

local latest: any = nil
local shell: PanelKit.PanelShell? = nil
local page = 1
local prices: { [string]: number } = {}
local asked: { [string]: boolean } = {}
local asking = false
local remote: any = nil

function StorePanel.Own(): any
	local store = if type(latest) == "table" then latest.Store else nil
	return if type(store) == "table" and type(store.Own) == "table" then store else { Style = STYLES.Order[1], Own = {} }
end
local own = StorePanel.Own

---------------------------------------------------------------------
-- O servidor
---------------------------------------------------------------------

-- um pedido por vez; a recusa vira aviso. Devolve se deu certo
function StorePanel.Ask(button: GuiObject?, action: string, id: string?): boolean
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
local ask = StorePanel.Ask

-- o preço de verdade (muda por região e em promoção), uma pergunta por item
local function askPrice(key: string, done: () -> ())
	local item = S.Items[key]
	if not item or item.Kind == "Page" or asked[key] or not StoreRules.ForSale(S, key) then
		return
	end
	asked[key] = true
	task.spawn(function()
		local kind = if item.Kind == "Pass" then Enum.InfoType.GamePass else Enum.InfoType.Product
		local ok, info = pcall(MarketplaceService.GetProductInfo, MarketplaceService, item.Id, kind)
		local price = if ok and type(info) == "table" then tonumber(info.PriceInRobux) else nil
		if price then
			prices[key] = price
			done()
		else
			asked[key] = nil -- não respondeu: pergunta de novo na próxima vez
		end
	end)
end

local function robux(n: number): string
	return ROBUX .. " " .. PanelKit.Full(n)
end

function StorePanel.Price(key: string, done: (() -> ())?): string
	if done then
		askPrice(key, done)
	end
	return robux(prices[key] or S.Items[key].Price)
end
local priceText = StorePanel.Price

local function what(key: string): string
	return Locale.T("STORE_" .. key .. "_WHAT")
end

-- por quanto tempo: o turbo e a festa acabam, o passe não
local function term(key: string): string
	local item = S.Items[key]
	if item and item.Seconds then
		return Locale.T("STORE_MIN", { n = item.Seconds // 60 })
	end
	local word = if key == "Private" then "STORE_MONTH" else "STORE_ONCE"
	return Locale.T(word)
end
StorePanel.Term = term

---------------------------------------------------------------------
-- O que aparece em cada quadro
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

-- o skate do Blender girando em `area`; devolve a função que troca o estilo (nil = o modelo ainda não chegou: entra a imagem)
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

-- o que o boneco faz para mostrar um item; a roupa que ele já usa continua no corpo quando o item é dança ou rastro
local function lookOf(key: string): Doll.Look
	local item = S.Items[key]
	if item.Type == "Outfit" then
		return { Costume = key }
	elseif item.Type == "Trail" then
		return { Trail = key, Costume = own().Outfit }
	end
	return { Clip = "Dance_" .. key, Costume = own().Outfit }
end
StorePanel.LookOf = lookOf

local function image(area: GuiObject, key: string, size: number, z: number): ImageLabel
	return UI.create("ImageLabel", {
		Name = "Image", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(size, size), BackgroundTransparency = 1, Image = AssetIds[ICONS[key]] or "",
		ScaleType = Enum.ScaleType.Fit, ZIndex = z, Parent = area,
	})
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

-- o desenho de uma cartela: o boneco, o skate ou o ícone. Os que trocam sozinhos param quando a cartela some
local function picture(area: Frame, key: string, open: PanelKit.PanelShell, big: boolean)
	local function every(seconds: number, step: () -> ())
		task.spawn(function()
			while true do
				task.wait(seconds)
				if not area.Parent or shell ~= open then
					return
				elseif not UI.lessMotion() then
					step()
				end
			end
		end)
	end
	if key == "Skate" then
		local swap = stage(area, STYLES.Order[2])
		if swap then
			local at = 2
			every(L.SwapEvery, function()
				at = if at >= #STYLES.Order then 2 else at + 1 -- os cinco do passe, sem o de graça
				swap(STYLES.Order[at])
			end)
			return
		end
	elseif key == "Vip" or key == "Kit" then
		local gives = S.Items[key].Gives
		if Doll.New(area, if key == "Vip" then lookOf(gives[1]) else { Costume = gives[1], Clip = "Dance_" .. gives[3] }) then
			return
		end
	elseif S.Groups[key] then
		local list = {}
		for _, id in S.Groups[key] do
			if StoreRules.ForSale(S, id) or own().Own[id] then
				table.insert(list, id)
			end
		end
		local doll = Doll.New(area, lookOf(list[1]))
		if doll then
			local at = 1
			every(L.LookEvery, function()
				at = at % #list + 1
				doll.Show(lookOf(list[at]))
			end)
			return
		end
	end
	image(area, key, if big then 1.02 else 1.12, 6)
end

---------------------------------------------------------------------
-- As cartelas penduradas na vitrine
---------------------------------------------------------------------
local openPick: (open: PanelKit.PanelShell, key: string) -> ()
local PICKS = { Skate = true, Outfits = true, Dances = true, Trails = true }

-- o aviso fica na base cor-de-rosa da vitrine, embaixo do balcão
local function baseNote(open: PanelKit.PanelShell)
	UI.label({
		Name = "Note", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0.5, 0, 1, L.NoteY), Size = UDim2.new(1, 50, 0, 26), Text = UI.upper(Locale.T("STORE_NOTE")), Font = UI.TitleFont, TextColor3 = C.White, StrokeThickness = 3, ZIndex = 6, Parent = open.Body,
	})
end

-- já tem, ou já tem tudo o que vem nele: não há o que vender
local function done(key: string): boolean
	if S.Groups[key] then
		return false
	end
	return S.Items[key].Kind ~= "Product" and StoreRules.Useless(S, own().Own, key)
end

local function press(card: Card, open: PanelKit.PanelShell)
	local key = card.Key
	if not StoreRules.ForSale(S, key) then
		PanelKit.Toast("STORE_SOON", "info")
	elseif key == "Private" then
		PanelKit.Toast("STORE_WHERE", "info")
	elseif S.Groups[key] or key == "Skate" and (done(key) or not card.Big) then
		openPick(open, key)
	elseif key == "Kit" and done(key) then
		openPick(open, "Outfits")
	elseif key == "Vip" and done(key) then
		open.Close() -- a pose é para ver: a loja sai da frente
		ask(nil, "Pose")
	elseif done(key) then
		PanelKit.Toast("STORE_OWNED", "info")
	else
		ask(card.Button, "Buy", key)
	end
end

local function refreshCard(card: Card)
	local key = card.Key
	local text, look, under = "", "green", term(key)
	if not StoreRules.ForSale(S, key) then
		text, look = Locale.T("STORE_SOON"), "gray"
	elseif S.Groups[key] then
		text, under = Locale.T("STORE_LOOK"), Locale.T("STORE_EACH", { price = priceText(S.Groups[key][1]) })
	elseif key == "Skate" and not card.Big and not done(key) then
		text, under = Locale.T("STORE_LOOK"), priceText(key)
	elseif key == "Private" then -- o Roblox só vende na página do jogo: o preço fica escrito e o botão ensina o caminho
		text, under = Locale.T("STORE_HOW"), priceText(key) .. " " .. under
	elseif done(key) then
		under = Locale.T("STORE_YOURS")
		local word = if key == "Vip" then "STORE_POSE" elseif key == "Skate" then "STORE_PICK" elseif key == "Kit" then "STORE_LOOK" else "STORE_ON"
		text = Locale.T(word)
		look = if key == "Money" or key == "Train" then "gray" else "green"
	else
		text = priceText(key)
	end
	PanelKit.Style(card.Button, card.Text, look, text)
	if text == Locale.T("STORE_LOOK") or key == "Private" then
		card.Button.BackgroundColor3 = C.Action
	end
	card.Term.Text = UI.upper(under)
end

local function buildCard(list: Instance, key: string, open: PanelKit.PanelShell, big: boolean, tilt: number): Card
	local color = Color3.fromHex(L.Plates[key])
	local hang, art = if big then L.Hang else L.SmallHang, if big then L.CardArt else L.SmallArt
	local frame = UI.create("Frame", { Name = key, BackgroundTransparency = 1, Rotation = tilt, ZIndex = 4, Parent = list }) -- penduradas à mão: nenhuma fica bem reta
	-- a cartela de papelão; sem a imagem, uma cor lisa
	local paper = UI.create("Frame", { Name = "Paper", Size = UDim2.new(1, 0, 1, -hang), BackgroundColor3 = color, ZIndex = 4, Parent = frame }, { UI.corner(18), UI.border(C.Ink, 3) })
	Skin.When(function()
		if paper.Parent then
			paper.BackgroundTransparency = 1;
			(paper:FindFirstChildOfClass("UIStroke") :: UIStroke).Enabled = false
			Toy.Shadow(paper, 0.6, 7)
			Toy.Slice(paper, "Art", "cartela", { ZIndex = 4 }, art, color)
		end
	end)
	local pic = UI.create("Frame", { Name = "Picture", BackgroundColor3 = C.White, BackgroundTransparency = if big then 0.62 else 1, ZIndex = 5, Parent = frame }, { UI.corner(16) })
	if big and key ~= "Kit" then
		UI.create("Frame", { Name = "Hole", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 9), Size = UDim2.fromOffset(44, 13), BackgroundColor3 = Color3.fromHex("#6B2A55"), Skin = false, ZIndex = 5, Parent = frame }, { UI.corner(7), UI.border(C.Ink, 3) })
	end
	picture(pic, key, open, big)
	if key == "Vip" and big then -- o nome de quem está olhando, já dourado
		gold(UI.label({
			Name = "MyName", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -2), Size = UDim2.new(1, -8, 0, 32), Text = Players.LocalPlayer.DisplayName or "VIP", StrokeThickness = 3, ZIndex = 9, Parent = pic,
		}))
	elseif key == "Kit" and big then -- quanto daria comprando um por um: o número é a soma de verdade. Do lado do boneco, sem tapar
		local tag = UI.create("Frame", { Name = "Apart", AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, 12, 0, -8), Size = UDim2.fromOffset(116, 62), BackgroundColor3 = C.Action, Skin = false, Rotation = 5, ZIndex = 9, Parent = pic }, { UI.corner(12), UI.border(C.Ink, 3) })
		for i, words in { UI.upper(Locale.T("STORE_APART")), robux(StoreRules.Apart(S, key)) } do
			UI.label({ Name = if i == 1 then "Say" else "Text", Position = UDim2.fromOffset(5, 5 + (i - 1) * 26), Size = UDim2.new(1, -10, 0, 26), Text = words, Font = UI.TitleFont, TextColor3 = C.Ink, StrokeThickness = 0, ZIndex = 10, Parent = tag })
		end
	end
	local card: any = { Key = key, Frame = frame, Picture = pic, Big = big }
	if key == "Skate" and not done(key) or not big and PICKS[key] then -- tocar no desenho também abre a escolha
		local look = UI.create("TextButton", { Name = "Look", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Text = "", AutoButtonColor = false, Selectable = false, ZIndex = 9, Parent = pic })
		look.Activated:Connect(function()
			openPick(open, key)
		end)
		if big then
			local pill = UI.button({
				Name = "LookPill", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, 6), Size = UDim2.new(0.8, 0, 0, 38), BackgroundColor3 = C.Purple, ZIndex = 9, Parent = pic,
			}, Locale.T("STORE_LOOK"), function()
				openPick(open, key)
			end)
			pill.Active = true
		end
	end
	local function label(name: string, text: string, props: { [string]: any }): TextLabel
		props.Name, props.Text, props.Font, props.StrokeThickness, props.ZIndex, props.Parent = name, text, props.Font or UI.TitleFont, 3, 7, frame
		return UI.label(props)
	end
	local left = if big then nil else Enum.TextXAlignment.Left
	local title = label("Title", Locale.T("STORE_" .. key), { TextXAlignment = left })
	local tells = label("What", what(key), { Font = UI.Font, TextColor3 = C.Paper, TextWrapped = true, TextXAlignment = left })
	UI.create("UITextSizeConstraint", { MaxTextSize = math.ceil(24 * math.max(1, UI.currentScale())), Parent = tells })
	card.Term = label("Term", "", { TextColor3 = C.Action, TextXAlignment = left })
	card.Button, card.Text = UI.button({ Name = if tilt == 0 then "Primary" else "Action", AnchorPoint = Vector2.new(1, 1), BackgroundColor3 = C.Buy, ZIndex = 8, Parent = frame }, "", function()
		press(card, open)
	end)
	card.Place = function(w: number, h: number)
		frame.Size = UDim2.fromOffset(w, h)
		if big then
			local foot = L.ButtonH + 6
			card.Button.Position, card.Button.Size = UDim2.new(1, -8, 1, 0), UDim2.new(1, -16, 0, L.ButtonH)
			card.Term.Position, card.Term.Size = UDim2.new(0, 8, 1, -foot - 25), UDim2.new(1, -16, 0, 25)
			local lines = if w > 280 then 58 else 70
			tells.Position, tells.Size = UDim2.new(0, 14, 1, -foot - 28 - lines), UDim2.new(1, -28, 0, lines)
			title.Position, title.Size = UDim2.new(0, 8, 1, -foot - 28 - lines - 35), UDim2.new(1, -16, 0, 35)
			pic.Position, pic.Size = UDim2.fromOffset(14, L.PicY), UDim2.new(1, -28, 1, -L.PicY - foot - 28 - lines - 38)
		else
			-- o nome e o que dá na largura toda; embaixo, o desenho na quina e, do lado dele, por quanto tempo e o botão
			local side = math.floor(w * L.SmallPic)
			local words = math.min(L.SmallWords, h - 42 - L.SmallButtonH - 28)
			title.Position, title.Size = UDim2.fromOffset(13, 8), UDim2.new(1, -26, 0, 32)
			tells.Position, tells.Size = UDim2.fromOffset(13, 41), UDim2.new(1, -26, 0, words)
			card.Term.Position, card.Term.Size = UDim2.new(0, side, 1, -L.SmallButtonH - 28), UDim2.new(1, -side - 10, 0, 27)
			card.Button.Position, card.Button.Size = UDim2.new(1, -8, 1, 0), UDim2.new(1, -side - 8, 0, L.SmallButtonH)
			pic.Position, pic.Size = UDim2.fromOffset(-8, 41 + words - 4), UDim2.fromOffset(side + 6, h - 41 - words + 6)
		end
	end
	return card
end

-- a página que está aberta sabe se repintar; o State e os preços que chegam chamam isto
local repaint: (() -> ())? = nil

local function openCards(open: PanelKit.PanelShell)
	open.Body:ClearAllChildren()
	baseNote(open)
	local pages = StoreRules.Pages(S)
	page = math.clamp(page, 1, #pages)
	local tabs: { TextButton } = {}
	if #pages > 1 then
		for i, it in pages do
			local tab = UI.button({
				Name = "Tab" .. it.Id, Skin = "aba", BackgroundColor3 = if i == page then C.Action else C.Blue, ZIndex = 5, Parent = open.Body,
			}, Locale.T("STORE_PAGE_" .. it.Id), function()
				if page ~= i then
					page = i
					openCards(open)
				end
			end)
			tab:SetAttribute("PressSound", "UiTab")
			tabs[i] = tab
		end
	end
	local items = pages[page].Items
	local hero = #pages > 1
	local list = PanelKit.Scroller({ Name = "Cards", ZIndex = 3, Parent = open.Body }, {
		UI.create("UIPadding", { PaddingLeft = UDim.new(0, 8), PaddingTop = UDim.new(0, 12), PaddingRight = UDim.new(0, 8), PaddingBottom = UDim.new(0, 6) }),
	})
	local cards: { Card } = {}
	for i, key in items do
		local big = not hero or i == 1
		table.insert(cards, buildCard(list, key, open, big, if hero and big then 0 elseif i % 2 == 0 then 1.1 else -1.1))
	end
	local function place()
		local wide, high = open.Room()
		local narrow = open.Panel.Size.X.Offset < L.NarrowW
		local top = 0
		if #tabs > 0 then
			local w = math.min(L.TabW, (wide - 10) // #tabs)
			for i, tab in tabs do
				tab.Position, tab.Size = UDim2.fromOffset((wide - #tabs * w - (#tabs - 1) * 10) // 2 + (i - 1) * (w + 10), -4), UDim2.fromOffset(w, L.TabH)
			end
			top = L.TabH + 2
		end
		list.Position, list.Size = UDim2.fromOffset(-8, top - 12), UDim2.new(1, 16, 1, 18 - top)
		high -= top
		local function put(card: Card, x: number, y: number, w: number, h: number)
			card.Frame.Position = UDim2.fromOffset(x, y)
			card.Place(math.floor(w), math.floor(h))
		end
		if not hero then
			local cols = if narrow then math.min(2, #cards) else #cards
			local lines = math.ceil(#cards / cols)
			local h = math.max(L.CardH, (high - (lines - 1) * L.Gap) // lines)
			for i, card in cards do
				local line = (i - 1) // cols
				local here = if line == lines - 1 then #cards - line * cols else cols -- a última linha com uma só: ela ocupa a largura toda
				local w = (wide - (here - 1) * L.Gap) // here
				put(card, ((i - 1) % cols) * (w + L.Gap), line * (h + L.Gap), w, h)
			end
			return
		end
		local rest = #cards - 1
		local lines = math.max(1, math.ceil(rest / 2))
		if narrow then
			put(cards[1], 0, 0, wide, L.HeroTall)
			local w, h = (wide - L.Gap) // 2, math.max(L.SmallTallH, (high - L.HeroTall - lines * L.Gap) // lines)
			for i = 1, rest do
				local w2 = if i == rest and rest % 2 == 1 then wide else w
				put(cards[i + 1], ((i - 1) % 2) * (w + L.Gap), L.HeroTall + L.Gap + (i - 1) // 2 * (h + L.Gap), w2, h)
			end
		else
			local first = math.floor(wide * L.Hero)
			put(cards[1], 0, 0, first, math.max(high, lines * (L.SmallH + L.Gap) - L.Gap))
			local w, h = (wide - first - 2 * L.Gap) // 2, math.max(L.SmallH, (high - (lines - 1) * L.Gap) // lines)
			for i = 1, rest do
				local w2 = if i == rest and rest % 2 == 1 then 2 * w + L.Gap else w
				put(cards[i + 1], first + L.Gap + ((i - 1) % 2) * (w + L.Gap), (i - 1) // 2 * (h + L.Gap), w2, h)
			end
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
-- A escolha: o palco com o boneco (ou o skate) e a lista do lado
---------------------------------------------------------------------
type Entry = { Id: string, Name: string, Style: boolean?, Pack: boolean? }

local function entriesOf(key: string): { Entry }
	local list: { Entry } = {}
	if key == "Skate" then
		for _, id in STYLES.Order do
			table.insert(list, { Id = id, Name = Locale.T("STYLE_" .. id), Style = true })
		end
		return list
	end
	for _, id in S.Groups[key] do
		if StoreRules.ForSale(S, id) or own().Own[id] then
			table.insert(list, { Id = id, Name = Locale.T("STORE_" .. id) })
		end
	end
	if key == "Dances" and StoreRules.ForSale(S, "DancePack") and not done("DancePack") then
		table.insert(list, { Id = "DancePack", Name = Locale.T("STORE_DancePack"), Pack = true })
	end
	return list
end

function openPick(open: PanelKit.PanelShell, key: string)
	open.Body:ClearAllChildren()
	baseNote(open)
	local entries = entriesOf(key)
	local skate = key == "Skate"
	local kind = if key == "Outfits" then "Outfit" elseif key == "Trails" then "Trail" else nil
	local use = if key == "Dances" then "STORE_DANCE" elseif key == "Outfits" then "STORE_WEAR" else "STYLE_USE"
	local picked = entries[1]
	for i, entry in entries do
		local now = own()
		if skate and (if now.Skate then entry.Id == now.Style else i == 2) or kind and entry.Id == now[kind] then
			picked = entry
		end
	end

	local left = UI.create("Frame", { Name = "Stage", BackgroundColor3 = Color3.fromHex(L.Plates[key]), ZIndex = 4, Parent = open.Body }, { UI.corner(18), UI.border(C.Ink, 3) })
	Toy.Image(left, "Glow", "kit_raios", { Size = UDim2.fromScale(1, 1), ImageTransparency = 0.75, ScaleType = Enum.ScaleType.Crop, ZIndex = 4 })
	local area = UI.create("Frame", { Name = "Area", BackgroundTransparency = 1, ZIndex = 5, Parent = left })
	local swap = if skate then stage(area, picked.Id) else nil
	local function lookNow(entry: Entry): Doll.Look -- "as quatro": o boneco começa pela primeira que ele não tem
		return lookOf(if entry.Pack then S.Items.DancePack.Gives[1] else entry.Id)
	end
	local doll = if skate then nil else Doll.New(area, lookNow(picked))
	if not swap and not doll then
		image(area, key, 0.8, 5)
	end
	local title = UI.label({ Name = "PickName", Position = UDim2.fromOffset(12, 10), Size = UDim2.new(1, -24, 0, 38), Text = "", Font = UI.TitleFont, StrokeThickness = 4, ZIndex = 8, Parent = left })
	-- embaixo: o que é; no skate, o rastro do estilo com as cores na ordem em que saem do pé
	local tells = UI.label({ Name = "What", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -10), Size = UDim2.new(1, -28, 0, 72), Text = "", TextWrapped = true, StrokeThickness = 3, Visible = not skate, ZIndex = 8, Parent = left })
	UI.create("UITextSizeConstraint", { MaxTextSize = math.ceil(24 * math.max(1, UI.currentScale())), Parent = tells })
	local trailShine = UI.create("UIGradient", {})
	if skate then
		UI.create("Frame", { Name = "Trail", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -16), Size = UDim2.new(1, -40, 0, 18), BackgroundColor3 = C.White, ZIndex = 8, Parent = left }, { UI.corner(9), UI.border(C.Ink, 3), trailShine })
	end

	local right = UI.create("Frame", { Name = "Side", BackgroundTransparency = 1, ZIndex = 4, Parent = open.Body })
	local tiles: { any } = {}
	local action: TextButton, actionText: TextLabel
	local try: TextButton? = nil

	-- a chave que se compra para ter esta: no skate, o passe
	local function sold(entry: Entry): string
		return if entry.Style then "Skate" else entry.Id
	end
	local function has(entry: Entry): boolean
		return if entry.Style then own().Skate == true or entry.Id == STYLES.Order[1] else done(entry.Id)
	end
	local function using(entry: Entry): boolean
		return if entry.Style then entry.Id == own().Style else kind ~= nil and own()[kind] == entry.Id
	end

	local function refresh()
		title.Text = picked.Name
		if skate then
			trailShine.Color = trailColors(picked.Id)
		else
			tells.Text = what(picked.Id)
		end
		for _, tile in tiles do
			local entry: Entry = tile.Entry
			tile.Button.BackgroundColor3 = if entry == picked then C.Action else C.Purple
			local mine, on = has(entry), using(entry)
			tile.Tag.Visible = on or not entry.Style
			tile.Tag.BackgroundColor3 = if on then C.Gain elseif mine then C.Paper else C.White
			tile.TagText.Text = if on then Locale.T("STYLE_USING") elseif mine then Locale.T("STORE_YOURS") else priceText(sold(entry))
		end
		local mine = has(picked)
		if not mine and not StoreRules.ForSale(S, sold(picked)) then
			PanelKit.Style(action, actionText, "gray", Locale.T("STORE_SOON"))
		elseif not mine then
			PanelKit.Style(action, actionText, "green", priceText(sold(picked)) .. " " .. UI.upper(Locale.T("STORE_ONCE")))
		elseif using(picked) then
			PanelKit.Style(action, actionText, "gray", Locale.T(if skate then "STYLE_USING" else "STORE_TAKEOFF"))
		else
			PanelKit.Style(action, actionText, "green", Locale.T(use))
		end
		if try then
			try.Visible = not mine and not picked.Pack
		end
	end

	action, actionText = UI.button({ Name = "Primary", BackgroundColor3 = C.Buy, ZIndex = 5, Parent = right }, "", function()
		local now = own()
		if not has(picked) then
			if StoreRules.ForSale(S, sold(picked)) then
				ask(action, "Buy", sold(picked))
			else
				PanelKit.Toast("STORE_SOON", "info")
			end
		elseif skate then
			if picked.Id ~= now.Style and ask(action, "Style", picked.Id) then
				now.Style = picked.Id -- o State confirma logo depois
				refresh()
			end
		elseif kind then
			if ask(action, "Wear", picked.Id) then
				now[kind] = if now[kind] == picked.Id then nil else picked.Id
				refresh()
			end
		else
			open.Close() -- a dança é para ver: a loja sai da frente
			ask(nil, "Dance", picked.Id)
		end
	end)
	local back = UI.button({ Name = "Back", BackgroundColor3 = C.Gray, ZIndex = 5, Parent = right }, Locale.T("STORE_BACK"), function()
		openCards(open)
	end)
	if not skate then
		try = UI.button({ Name = "Try", BackgroundColor3 = C.Blue, ZIndex = 5, Parent = right }, Locale.T("STORE_TRY"), function()
			local id = picked.Id
			open.Close()
			if StorePanel.OnTry then
				StorePanel.OnTry(id)
			end
		end)
	end

	for i, entry in entries do
		local tile: any = { Entry = entry }
		local button, name = UI.button({ Name = entry.Id, BackgroundColor3 = C.Purple, ZIndex = 5, Parent = right }, entry.Name, function()
			picked = entry
			if swap then
				swap(entry.Id)
			elseif doll then
				doll.Show(lookNow(entry))
			end
			refresh()
		end)
		tile.Button = button
		if skate then
			name.Position, name.Size = UDim2.new(0, 10, 0.12, 0), UDim2.new(1, -20, 0.46, 0)
			UI.create("Frame", { Name = "Trail", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.72), Size = UDim2.new(1, -36, 0, 13), BackgroundColor3 = C.White, ZIndex = 7, Parent = button },
				{ UI.corner(7), UI.border(C.Ink, 2), UI.create("UIGradient", { Color = trailColors(entry.Id) }) })
		else
			name.TextXAlignment = Enum.TextXAlignment.Left
		end
		tile.Name = name
		tile.Tag = UI.create("Frame", { Name = "Tag", AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, 5, 0, -9), Size = UDim2.fromOffset(L.TagW, L.TagH), BackgroundColor3 = C.Gain, Rotation = if i % 2 == 0 then -3 else 4, Skin = false, ZIndex = 8, Parent = button },
			{ UI.corner(10), UI.border(C.Ink, 2.5) })
		tile.TagText = UI.label({ Name = "Text", Position = UDim2.fromOffset(5, 3), Size = UDim2.new(1, -10, 1, -6), Text = "", Font = UI.TitleFont, TextColor3 = C.Ink, StrokeThickness = 0, ZIndex = 9, Parent = tile.Tag })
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
		area.Position, area.Size = UDim2.fromOffset(4, if skate then 30 else 40), UDim2.new(1, -8, 1, if skate then -50 else -112)
		-- até três, uma por linha; mais que isso, duas. A última sozinha ocupa a linha toda
		local cols = if #tiles > 3 then 2 else 1
		local lines = math.ceil(#tiles / cols)
		local top = 8 -- a plaquinha do preço passa um pouco da quina de cima
		local h = math.min(if cols == 1 then L.RowH else L.TileH, (high - top - L.ButtonH - lines * (L.Gap + 2)) // lines)
		for i, tile in tiles do
			local alone = i == #tiles and #tiles % cols == 1
			local w = if cols == 1 or alone then wide - 6 else (wide - 6 - L.Gap) // 2
			tile.Button.Position = UDim2.fromOffset(((i - 1) % cols) * (w + L.Gap), top + (i - 1) // cols * (h + L.Gap + 2))
			tile.Button.Size = UDim2.fromOffset(w, h)
			if not skate then
				local one = cols == 1 or alone
				tile.Name.Position, tile.Name.Size = if one then UDim2.new(0, 16, 0.2, 0) else UDim2.new(0, 14, 0.1, 0), if one then UDim2.new(1, -L.TagW - 44, 0.5, 0) else UDim2.new(1, -26, 0, math.min(36, h * 0.44))
				tile.Tag.AnchorPoint = Vector2.new(1, if one then 0.5 else 1)
				tile.Tag.Position = if one then UDim2.new(1, -14, 0.44, 0) else UDim2.new(1, -8, 1, -5)
			end
		end
		local third = if try then 0.27 else 0.36
		back.AnchorPoint, back.Position, back.Size = Vector2.new(0, 1), UDim2.fromScale(0, 1), UDim2.new(third, -8, 0, L.ButtonH)
		if try then
			try.AnchorPoint, try.Position, try.Size = Vector2.new(0, 1), UDim2.fromScale(third, 1), UDim2.new(0.25, -8, 0, L.ButtonH)
		end
		action.AnchorPoint, action.Position, action.Size = Vector2.new(1, 1), UDim2.fromScale(1, 1), UDim2.new(1 - third - (if try then 0.25 else 0), 0, 0, L.ButtonH)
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

function StorePanel.Open(key: string?)
	local pages = StoreRules.Pages(S)
	if #pages == 0 then
		return
	end
	for i, it in pages do
		if key and table.find(it.Items, key) then
			page = i
		end
	end
	local big = #pages > 1
	local open = PanelKit.Shell({
		Name = "Store", Width = if big then L.BigW else L.W, Height = if big then L.BigH else L.H, TallHeight = if big then L.BigTallH else L.TallH, Title = Locale.T("STORE_TITLE"), Theme = "vitrine",
		OnClose = function()
			shell, repaint = nil, nil
		end,
	})
	shell = open
	if key and PICKS[key] and StoreRules.ForSale(S, key) then
		openPick(open, key)
	else
		openCards(open)
	end
	for item in S.Items do
		askPrice(item, paintNow)
	end
end

function StorePanel.Toggle()
	if shell then
		shell.Close()
	else
		StorePanel.Open()
	end
end

return StorePanel
