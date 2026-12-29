--[[
	StorePanel (ModuleScript em StarterPlayer > StarterPlayerScripts)
	A LOJA de Robux (Config.Store): a barraca com o toldo listrado pendurado na faixa. Só entra o que está à venda (StoreRules.Pages): até quatro
	ficam lado a lado; com mais, viram abas: MELHORIAS e ESTILO, com uma cartela grande atravessada e as outras embaixo, e DINHEIRO, com as quatro malas do
	mesmo tamanho e quanto cada uma dá para esta pessoa. Cada cartela tem a figura, o nome, o que ela dá e o preço pendurado no pé. O 2x e o 4x são uma cartela
	só (StoreRules.Step). FANTASIAS, DANCINHAS, RASTROS e SKATE abrem a escolha, com o boneco da própria pessoa usando (Doll) e o botão PROVAR.
	Embaixo do preço, o DAR DE PRESENTE (as páginas dele são do StoreGive); o presente pago que não chegou em ninguém fica numa faixa no alto.
	Só mostra e pede: quem abre a compra, confere e entrega é o servidor (Game/Store), e quem cobra é o Roblox. O preço escrito é o que o Roblox
	responde para este jogador; enquanto não responde, o do Config.
	  StorePanel.Toggle()          - abre ou fecha
	  StorePanel.Open(chave?)      - abre, já na página ou na escolha dessa chave (a oferta e a roda usam)
	  StorePanel.Update(snapshot)  - recebe o State (Store: o StoreRules.State)
	  StorePanel.Ask(botão?, ação, id?, para quem?, nome?) -> deu certo?, o que veio   um pedido ao servidor; a recusa vira aviso (com o nome da pessoa)
	  StorePanel.Price(chave, chegou?)  -> "R$ 199" com o símbolo do Robux; `chegou` é chamada quando o preço de verdade chega
	  StorePanel.Own()             - o que ele tem agora (nunca nil)
	  StorePanel.Icon(chave)       - o nome do desenho desse item (AssetIds)
	  StorePanel.OnTry             - função(chave): provar no próprio boneco (o StoreOffer liga)
]]

local MarketplaceService = game:GetService("MarketplaceService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextService = game:GetService("TextService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local StoreRules = require(Shared:WaitForChild("StoreRules"))
local Doll = require(script.Parent:WaitForChild("Doll"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local Skin = require(script.Parent:WaitForChild("Skin"))
local StoreGive = require(script.Parent:WaitForChild("StoreGive"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local StorePanel = {}
StorePanel.OnTry = nil :: ((string) -> ())?

local C = UI.Colors
local L = Config.UI.Store
local S = Config.Store
local STYLES = S.Skates
local ROBUX = utf8.char(0xE002) -- o símbolo do Robux nas letras do Roblox
-- o desenho de cada uma; com dois, o segundo vale enquanto o primeiro não é enviado
local ICONS: { [string]: { string } } = {
	Vip = { "vip" }, Skate = { "estilo" }, Party = { "festa" }, Private = { "amigos" }, Money = { "malote" }, Train = { "esteira" }, Turbo = { "tenis" }, Kit = { "presente" }, Outfits = { "cara_2" }, Dances = { "festa" }, Trails = { "tenis" },
	Money4 = { "malote" }, Train4 = { "esteira" }, Cash1 = { "dinheiro_maco", "mi_dinheiro" }, Cash2 = { "dinheiro_mala", "mi_mala" }, Cash3 = { "cofre" }, Cash4 = { "dinheiro_caminhao", "caminhao" },
	Outfit = { "cara_2" }, Dance = { "festa" }, Trail = { "tenis" },
}

-- Gift = o DAR DE PRESENTE dela, se tem; Low = quanto o pé dela sobe para ele caber (a fila toda sobe junto)
type Card = { Key: string, Frame: Frame, Button: TextButton, Text: TextLabel, Term: TextLabel, Picture: Frame, Big: boolean, Size: Vector2, Gift: TextButton?, Low: number, Place: (number, number) -> () }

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

-- um pedido por vez; a recusa vira aviso. Devolve se deu certo e, no "Who", a lista das pessoas
function StorePanel.Ask(button: GuiObject?, action: string, id: string?, to: number?, name: string?): (boolean, any)
	if asking then
		return false, "Wait" -- outro pedido ainda está no ar
	end
	asking = true
	local called, ok, reason, got = pcall(function()
		remote = remote or ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Store", 20) :: any
		return remote:InvokeServer(action, id, to)
	end)
	asking = false
	if called and ok == true then
		return true, got
	end
	if button and button.Parent then
		UI.shake(button)
	end
	local key = if not called then "STORE_FAILED" else reason
	if type(key) == "string" then
		PanelKit.Toast(key, if key == "STORE_OWNED" or key == "VIP_POSE_WAIT" or key == "TURBO_FULL" then "info" else "bad", { name = name or "" })
	end
	return false, nil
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
	elseif item and item.Minutes then
		return Locale.T("STORE_NOW")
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

function StorePanel.Icon(key: string): string
	local item = S.Items[key]
	local names = ICONS[key] or ICONS[item and item.Type or "Kit"]
	return if (AssetIds[names[1]] or "") == "" and names[2] then names[2] else names[1]
end

local function image(area: GuiObject, key: string, size: number, z: number): ImageLabel
	return UI.create("ImageLabel", {
		Name = "Image", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(size, size), BackgroundTransparency = 1, Image = AssetIds[StorePanel.Icon(key)] or "",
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
local function picture(area: Frame, key: string, open: PanelKit.PanelShell)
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
	elseif S.Items[key].Type then -- uma só: o presente
		if Doll.New(area, lookOf(key)) then
			return
		end
	end
	image(area, key, if S.Items[key] and S.Items[key].Minutes then 0.94 else 1.16, 6)
end

-- a plaquinha da escadinha, por cima da figura do 4x: "2x", a seta e "4x"
local function stepTag(parent: Instance): Frame
	local figure = parent:FindFirstChild("Image")
	if figure and figure:IsA("ImageLabel") then
		figure.Position = UDim2.fromScale(0.27, 0.5) -- abre lugar do lado
	end
	local tag = Toy.Card(parent, { Name = "Step", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(1, -70, 0.42, 0), Size = UDim2.fromOffset(132, 44), Rotation = 4, ZIndex = 9, Radius = 12 }, "Lendario")
	for i, words in { "2x", "4x" } do
		UI.label({ Name = "Text" .. i, Position = UDim2.new((i - 1) * 0.62, 6, 0, 4), Size = UDim2.new(0.38, -12, 1, -13), Text = words, Font = UI.TitleFont, StrokeThickness = 3, ZIndex = 10, Parent = tag })
	end
	PanelKit.Sticker(tag, "Arrow", "mi_seta", UDim2.new(0.5, 0, 0.5, -3), 30, 10)
	return tag
end

---------------------------------------------------------------------
-- As cartelas penduradas na vitrine
---------------------------------------------------------------------
local openPick: (open: PanelKit.PanelShell, key: string) -> ()
local openCards: (open: PanelKit.PanelShell) -> ()
local PICKS = { Skate = true, Outfits = true, Dances = true, Trails = true }

-- o toldo listrado, pendurado na faixa e na frente da janela, com a sombra dele embaixo: o detalhe que só a LOJA tem
local function awning(open: PanelKit.PanelShell)
	local A = L.Awning
	UI.create("Frame", { Name = "Shade", Position = UDim2.new(0, 0, 0, A.Y + A.H - 18), Size = UDim2.new(1, 0, 0, A.Shade), BackgroundColor3 = C.Ink, BorderSizePixel = 0, Skin = false, ZIndex = 3, Parent = open.Panel }, {
		UI.create("UIGradient", { Rotation = 90, Transparency = NumberSequence.new(0.35, 1) }),
	})
	Toy.Image(open.Panel, "Awning", "toy_toldo", {
		Position = UDim2.fromOffset(-A.Over, A.Y), Size = UDim2.new(1, 2 * A.Over, 0, A.H), ImageRectOffset = Vector2.new(0, 176 - A.Cut), ImageRectSize = Vector2.new(1020, A.Cut), ScaleType = Enum.ScaleType.Stretch, ZIndex = 4,
	})
end

-- o aviso do Robux, no pé da barraca
local function baseNote(open: PanelKit.PanelShell)
	UI.label({
		Name = "Note", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, L.NoteLow), Size = UDim2.new(1, 0, 0, L.NoteH), Text = Locale.T("STORE_NOTE"), TextColor3 = C.Paper, TextTransparency = 0.15, StrokeThickness = 0, Parent = open.Body,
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
	local mine, sum, large = false, false, false -- já é da pessoa; embaixo da figura vai um preço, não o tempo; e em letra grande
	if not StoreRules.ForSale(S, key) then
		text, look = Locale.T("STORE_SOON"), "gray"
	elseif S.Groups[key] then
		text, under, sum = Locale.T("STORE_LOOK"), Locale.T("STORE_EACH", { price = priceText(S.Groups[key][1]) }), true
	elseif key == "Skate" and not card.Big and not done(key) then
		text, under, sum = Locale.T("STORE_LOOK"), priceText(key), true
	elseif key == "Private" then -- o Roblox só vende na página do jogo: o preço fica escrito e o botão ensina o caminho
		text, under, sum = Locale.T("STORE_HOW"), priceText(key) .. " " .. under, true
	elseif done(key) then
		under, mine = Locale.T("STORE_YOURS"), true
		local word = if key == "Vip" then "STORE_POSE" elseif key == "Skate" then "STORE_PICK" elseif key == "Kit" then "STORE_LOOK" else "STORE_ON"
		text = Locale.T(word)
		look = if word == "STORE_ON" then "gray" else "green"
	else
		text = priceText(key)
		if S.Items[key].Minutes then -- quanto essa mala dá para esta pessoa, contado pelo servidor
			local cash = own().Cash
			under, sum, large = PanelKit.Money(if type(cash) == "table" then tonumber(cash[key]) or 0 else 0), true, true
		end
	end
	local tag = card.Picture:FindFirstChild("Step")
	if tag and mine then -- comprou o 4x com a loja aberta: a plaquinha sai, e a figura volta para o meio
		tag:Destroy()
		local figure = card.Picture:FindFirstChild("Image")
		if figure and figure:IsA("ImageLabel") then
			figure.Position = UDim2.fromScale(0.5, 0.5)
		end
	end
	PanelKit.Style(card.Button, card.Text, look, text)
	if text == Locale.T("STORE_LOOK") or key == "Private" then
		card.Button.BackgroundColor3 = C.Blue
	end
	-- a plaquinha embaixo da figura: por quanto tempo (amarelo), quanto custa cada uma (verde) ou o carimbo de que já é da pessoa
	local pill = card.Term
	pill.Text = UI.upper(under)
	pill.TextColor3 = if mine then C.White elseif sum then C.Gain else C.Action
	pill.BackgroundColor3, pill.BackgroundTransparency, pill.Rotation, pill.TextSize = if mine then C.Buy else C.Ink, if mine then 0 else 0.3, if mine then -6 else 0, if large then 32 elseif mine then 28 else 22;
	(pill:FindFirstChild("Edge") :: UIStroke).Transparency = if mine then 0 else 1
	card.Place(card.Size.X, card.Size.Y)
end

-- o botão pequeno de dar esse item a outra pessoa; nil se ele não se dá (sem o produto criado, a festa e o servidor privado)
local function giftButton(parent: Instance, open: PanelKit.PanelShell, z: number, item: () -> string, back: () -> ()): TextButton?
	if not StoreRules.GiftKey(S, item()) then
		return nil
	end
	local button, words = UI.button({ Name = "Gift", Tone = "Noite", Radius = 11, ZIndex = z, Parent = parent }, Locale.T("GIFT_BUTTON"), function()
		StoreGive.Open(open, item(), false, back)
	end)
	words.Position, words.Size = UDim2.fromOffset(34, 3), UDim2.new(1, -42, 1, -11)
	PanelKit.Sticker(button, "Icon", "mi_presentes", UDim2.new(0, 19, 0.5, -3), 32, z + 1, -6)
	return button
end

-- uma cartela da barraca. Em pé: o nome em cima, a figura no meio com os raios atrás, o que ela dá e o botão pendurado no pé. Deitada (a grande, que
-- atravessa a janela): a figura de um lado, as palavras no meio e o preço na outra ponta
local function buildCard(list: Instance, key: string, open: PanelKit.PanelShell, big: boolean): Card
	local frame = UI.create("Frame", { Name = key, BackgroundTransparency = 1, ZIndex = 4, Parent = list })
	local paper = Toy.Card(frame, { Name = "Paper", Size = UDim2.fromScale(1, 1), ZIndex = 4 }, L.Tones[key])
	local rays = Toy.Rays(paper, 0.24)
	Toy.Dots(paper, 84)
	local pic = UI.create("Frame", { Name = "Picture", BackgroundTransparency = 1, ZIndex = 5, Parent = frame })
	picture(pic, key, open)
	local under: GuiObject? = nil -- o que fica no pé da figura
	if key == "Vip" and big then -- o nome de quem está olhando, já dourado
		local name = UI.label({
			Name = "MyName", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -2), Size = UDim2.new(1, -8, 0, 32), Text = Players.LocalPlayer.DisplayName or "VIP", StrokeThickness = 3, ZIndex = 9, Parent = pic,
		})
		gold(name)
		under = name
	end
	local card: any = { Key = key, Frame = frame, Picture = pic, Big = big, Size = Vector2.new(0, 0), Low = 0 }
	if S.Items[key] and S.Items[key].Over and not done(key) then
		stepTag(pic)
	end
	local apart: Frame? = nil
	if key == "Kit" and big then -- quanto daria comprando um por um: o número é a soma de verdade
		local x = 14
		local tag = Toy.Card(pic, { Name = "Apart", AnchorPoint = Vector2.new(0.5, 0.5), Size = UDim2.fromOffset(10, 44), Rotation = 3, ZIndex = 9, Radius = 12 }, "Perigo")
		for i, words in { UI.upper(Locale.T("STORE_APART")), robux(StoreRules.Apart(S, key)) } do
			local wide = TextService:GetTextSize(words, 24, UI.TitleFont, Vector2.new(1000, 100)).X + 4
			UI.label({ Name = if i == 1 then "Say" else "Text", Position = UDim2.fromOffset(x, 5), Size = UDim2.new(0, wide, 1, -14), Text = words, TextScaled = false, TextSize = 24, Font = UI.TitleFont, StrokeThickness = 3, ZIndex = 10, Parent = tag })
			x += wide + 8
		end
		tag.Size = UDim2.fromOffset(x + 6, 44)
		apart = tag
	end
	if key == "Skate" and not done(key) or not big and PICKS[key] then -- tocar em qualquer lugar da cartela também abre a escolha
		local look = UI.create("TextButton", { Name = "Look", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Text = "", AutoButtonColor = false, Selectable = false, ZIndex = 7, Parent = frame })
		look.Activated:Connect(function()
			openPick(open, key)
		end)
		if big then
			local pill = UI.button({
				Name = "LookPill", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, 6), Size = UDim2.new(0.8, 0, 0, 38), BackgroundColor3 = C.Blue, ZIndex = 9, Parent = pic,
			}, Locale.T("STORE_LOOK"), function()
				openPick(open, key)
			end)
			pill.Active = true
			under = pill
		end
	end
	local title = UI.label({ Name = "Title", Text = Locale.T("STORE_" .. key), Font = UI.TitleFont, StrokeThickness = 4, ZIndex = 6, Parent = frame })
	local tells = UI.label({ Name = "What", Text = what(key), TextColor3 = C.Paper, TextWrapped = true, StrokeThickness = 3, ZIndex = 6, Parent = frame })
	local most = UI.create("UITextSizeConstraint", { MaxTextSize = 24, Parent = tells })
	card.Term = UI.label({ Name = "Term", Text = "", Font = UI.TitleFont, TextScaled = false, TextSize = 22, StrokeThickness = 0, ZIndex = 8, Parent = frame })
	UI.corner(10).Parent = card.Term
	UI.create("UIStroke", { Name = "Edge", Color = C.Ink, Thickness = 3, ApplyStrokeMode = Enum.ApplyStrokeMode.Border, Parent = card.Term })
	if big or not PICKS[key] then -- (as que abrem a escolha têm o botão lá dentro)
		card.Gift = giftButton(frame, open, 7, function() -- embaixo do preço no dedo também: o toque na beirada entre os dois é do preço
			return key
		end, function()
			openCards(open)
		end)
	end
	card.Button, card.Text = UI.button({ Name = if big then "Primary" else "Action", BackgroundColor3 = C.Buy, ZIndex = 8, Parent = frame }, "", function()
		press(card, open)
	end)
	local B = L.Banner
	card.Place = function(w: number, h: number)
		if w <= 0 then
			return
		end
		card.Size = Vector2.new(w, h)
		frame.Size = UDim2.fromOffset(w, h)
		local size = math.max(1, UI.currentScale()) -- o limite da letra é na tela, não no desenho
		local pillW = TextService:GetTextSize(card.Term.Text, card.Term.TextSize, UI.TitleFont, Vector2.new(1000, 100)).X + 26
		local pillH = if card.Term.TextSize > 22 then L.Pill + 10 else L.Pill
		local banner = big and w > h * 1.6
		if under then
			under.Position = UDim2.new(0.5, 0, 1, if banner then -2 else -L.Pill // 2 - 6)
		end
		if banner then
			local tall = w < L.NarrowW
			local picW = if tall then B.PicTall else B.Pic
			local buyW, buyH = if tall then w - picW - 34 else B.BuyW, if tall then B.BuyTall else B.BuyH
			local wide = if tall then w - picW - 30 else w - picW - buyW - 56
			paper.Size, rays.Size = UDim2.fromScale(1, 1), UDim2.new(0, picW + 90, 1, -6)
			pic.Position, pic.Size = UDim2.fromOffset(14, 4), UDim2.fromOffset(picW - 14, h - 14)
			local x, left = picW + 8, Enum.TextXAlignment.Left
			title.TextXAlignment, tells.TextXAlignment, tells.TextYAlignment, most.MaxTextSize = left, left, Enum.TextYAlignment.Top, math.ceil((if card.Gift then 26 else 28) * size)
			title.Position, title.Size = UDim2.fromOffset(x, 8), UDim2.fromOffset(wide, B.Title)
			tells.Position, tells.Size = UDim2.fromOffset(x, 6 + B.Title), UDim2.fromOffset(wide, if tall then 84 elseif card.Gift then h - B.Title - L.GiftH - 20 else 58)
			card.Term.AnchorPoint, card.Term.Position, card.Term.Size = Vector2.new(0, 1), if tall then UDim2.fromOffset(x, h - buyH - 32) else UDim2.fromOffset(x, h - 12), UDim2.fromOffset(pillW, pillH)
			card.Button.AnchorPoint, card.Button.Position, card.Button.Size = Vector2.new(1, 1), UDim2.new(1, -20, 1, -17), UDim2.fromOffset(buyW, buyH)
			if card.Gift then -- do lado de por quanto tempo; em pé, embaixo da figura
				card.Gift.AnchorPoint = Vector2.new(0, 1)
				card.Gift.Position = if tall then UDim2.fromOffset(14, h - 16) else UDim2.fromOffset(x + pillW + 14, h - 10)
				card.Gift.Size = UDim2.fromOffset(if tall then picW - 14 else math.min(230, wide - pillW - 12), L.GiftH)
			end
			if apart then
				-- em pé o DAR DE PRESENTE mora embaixo da figura: a etiqueta fica logo acima dele
				apart.Position = if tall then UDim2.fromOffset(picW / 2 - 8, h - 40 - (if card.Gift then L.GiftH + 4 else 0)) else UDim2.fromOffset(w - 14 - 20 - buyW / 2, 31)
			end
			return
		end
		if card.Gift then
			card.Gift.AnchorPoint, card.Gift.Position, card.Gift.Size = Vector2.new(0.5, 1), UDim2.fromScale(0.5, 1), UDim2.new(1, -20, 0, L.GiftH);
			(card.Gift:FindFirstChildOfClass("TextLabel") :: TextLabel).Text = Locale.T(if w < L.ThinW then "GIFT_BUTTON_SHORT" else "GIFT_BUTTON")
		end
		h -= card.Low
		local hang, words = L.ButtonH // 2, if w < L.ThinW then L.WordsThin else L.Words
		local foot = h - L.ButtonH - 11 -- até onde vão as palavras
		local head = if w > 300 then 46 else 36
		paper.Size = UDim2.new(1, 0, 0, h - hang)
		most.MaxTextSize = math.ceil(24 * size)
		title.Position, title.Size = UDim2.fromOffset(10, 9), UDim2.new(1, -20, 0, head)
		tells.Position, tells.Size = UDim2.fromOffset(10, foot - words), UDim2.new(1, -20, 0, words)
		card.Term.AnchorPoint, card.Term.Position, card.Term.Size = Vector2.new(0.5, 1), UDim2.new(0.5, 0, 0, foot - words - 4), UDim2.fromOffset(math.min(pillW, w - 12), pillH)
		card.Button.AnchorPoint, card.Button.Position, card.Button.Size = Vector2.new(0.5, 1), UDim2.new(0.5, 0, 0, h), UDim2.new(1, -28, 0, L.ButtonH)
		pic.Position, pic.Size = UDim2.fromOffset(6, head + 8), UDim2.new(1, -12, 0, foot - words - head - 8 - L.Pill // 2)
		if apart then
			apart.Position = UDim2.new(1, -90, 0, 22)
		end
	end
	return card
end

-- a página que está aberta sabe se repintar; o State e os preços que chegam chamam isto
local repaint: (() -> ())? = nil

-- os presentes pagos que esperam a pessoa escolher para quem vão (os que estão a caminho não aparecem)
local function waiting(): { any }
	local list = {}
	for _, gift in if type(own().Bag) == "table" then own().Bag else {} do
		if gift.Moving ~= true and S.Items[gift.Key] then
			table.insert(list, gift)
		end
	end
	return list
end

-- a faixa deles, no pé da barraca, no lugar do aviso do Robux
local function bagStrip(open: PanelKit.PanelShell, bag: { any }): Frame
	local key = bag[1].Key
	local strip = Toy.Card(open.Body, { Name = "Bag", AnchorPoint = Vector2.new(0, 1), Position = UDim2.new(0, 0, 1, L.NoteLow), Size = UDim2.new(1, 0, 0, L.BagH), Radius = 14, ZIndex = 5 }, "Evento")
	PanelKit.Sticker(strip, "Icon", "presente", UDim2.new(0, 36, 0.5, -5), L.BagH + 10, 7, -7)
	UI.label({
		Name = "What", Position = UDim2.fromOffset(72, 9), Size = UDim2.new(1, -72 - 214, 1, -24), Text = Locale.T("GIFT_BAG") .. (if #bag > 1 then " (" .. #bag .. "): " else ": ") .. Locale.T("STORE_" .. key), Font = UI.TitleFont,
		TextXAlignment = Enum.TextXAlignment.Left, StrokeThickness = 3, ZIndex = 6, Parent = strip,
	})
	UI.button({ Name = "Hand", AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, -8, 0.5, -3), Size = UDim2.fromOffset(196, L.BagH - 16), BackgroundColor3 = C.Buy, ZIndex = 6, Parent = strip }, Locale.T("GIFT_HAND"), function()
		StoreGive.Open(open, key, true, function()
			openCards(open)
		end)
	end)
	return strip
end

function openCards(open: PanelKit.PanelShell)
	open.Body:ClearAllChildren()
	local bag = waiting()
	local foot = L.NoteH -- o aviso do Robux ou, com um presente guardado, a faixa dele
	if #bag > 0 then
		bagStrip(open, bag)
		foot = L.BagH + 6
	else
		baseNote(open)
	end
	local pages = StoreRules.Pages(S)
	page = math.clamp(page, 1, #pages)
	local tabs: { TextButton } = {}
	if #pages > 1 then
		for i, it in pages do
			local tab = UI.button({
				Name = "Tab" .. it.Id, BackgroundColor3 = if i == page then C.Action else C.Night, ZIndex = 5, Parent = open.Body,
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
	local hero = #pages > 1 and not pages[page].Even
	local shown: { string } = {} -- o degrau da escadinha que cada cartela mostra
	local list = PanelKit.Scroller({ Name = "Cards", ZIndex = 3, Parent = open.Body }, {
		UI.create("UIPadding", { PaddingLeft = UDim.new(0, 8), PaddingTop = UDim.new(0, 8), PaddingRight = UDim.new(0, 8), PaddingBottom = UDim.new(0, 6) }),
	})
	local cards: { Card } = {}
	for i, key in items do
		shown[i] = StoreRules.Step(S, own().Own, key)
		table.insert(cards, buildCard(list, shown[i], open, #pages == 1 or hero and i == 1))
	end
	local function place()
		local wide, high = open.Room()
		local narrow = open.Panel.Size.X.Offset < L.NarrowW
		local top = L.Top
		if narrow and #tabs > 0 then
			local w = (wide - 14 * (#tabs - 1)) // #tabs
			for i, tab in tabs do
				tab.Position, tab.Size = UDim2.fromOffset((i - 1) * (w + 14), top), UDim2.fromOffset(w, L.TabTall)
			end
			top += L.TabTall + 12
		else -- na faixa, do lado do X
			for i, tab in tabs do
				tab.Position, tab.Size = UDim2.fromOffset(wide - L.TabX - (#tabs - i + 1) * (L.TabW + 8) + 8, Toy.BandY() - L.TabH // 2), UDim2.fromOffset(L.TabW, L.TabH)
			end
		end
		list.Position, list.Size = UDim2.fromOffset(-8, top - 8), UDim2.new(1, 16, 1, 8 - top - foot + L.NoteLow)
		high -= top + foot - L.NoteLow + 6
		local function put(card: Card, x: number, y: number, w: number, h: number)
			card.Frame.Position = UDim2.fromOffset(x, y)
			card.Place(math.floor(w), math.floor(h))
		end
		-- a grande em cima, atravessada; as outras embaixo, na mesma linha (em pé, duas por linha). Sem abas, todas lado a lado
		local first = if hero then 1 else 0
		local down = 0
		if hero then
			local h = if narrow then L.Banner.Tall else L.Banner.H - (if cards[1].Gift then 8 else 0) -- (o que o DAR DE PRESENTE ocupa volta para as figuras de baixo)
			put(cards[1], 0, 0, wide, h)
			down = h + L.Gap
		end
		local rest = #cards - first
		local cols = if narrow then math.min(2, rest) else rest
		local lines = math.max(1, math.ceil(rest / math.max(1, cols)))
		local low = 0
		for i = 1, rest do
			low = if cards[first + i].Gift then L.GiftH + L.GiftGap else low
		end
		for i = 1, rest do
			cards[first + i].Low = low -- os preços da fila ficam na mesma altura
		end
		local least = (if not hero then L.CardH elseif narrow then L.SmallTallH else L.SmallH) + low - (foot - L.NoteH) -- (com a faixa do guardado, a figura encolhe um pouco)
		local h = math.max(least, (high - down - (lines - 1) * L.Gap) // lines)
		for i = 1, rest do
			local line = (i - 1) // cols
			local here = if line == lines - 1 then rest - line * cols else cols -- a última linha com uma só: ela ocupa a largura toda
			local w = (wide - (here - 1) * L.Gap) / here
			put(cards[first + i], ((i - 1) % cols) * (w + L.Gap), down + line * (h + L.Gap), w, h)
		end
	end
	place()
	local fitted = open.Fitted.Event:Connect(place)
	list.Destroying:Once(function()
		fitted:Disconnect()
	end)
	local function paintAll()
		for i, key in items do
			if StoreRules.Step(S, own().Own, key) ~= shown[i] or #waiting() ~= #bag then
				openCards(open) -- comprou o 2x (a cartela vira a do 4x), ou o guardado chegou em alguém
				return
			end
		end
		for _, card in cards do
			refreshCard(card)
		end
	end
	repaint = paintAll
	paintAll()
	local frames = {}
	for i, card in cards do
		frames[i] = card.Frame
	end
	UI.queue(frames, 0.05)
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

	local left = Toy.Card(open.Body, { Name = "Stage", ZIndex = 4 }, L.Tones[key])
	Toy.Rays(left, 0.28)
	Toy.Dots(left, 130)
	local area = UI.create("Frame", { Name = "Area", BackgroundTransparency = 1, ZIndex = 5, Parent = left })
	local swap = if skate then stage(area, picked.Id) else nil
	local function lookNow(entry: Entry): Doll.Look -- "as quatro": o boneco começa pela primeira que ele não tem
		return lookOf(if entry.Pack then S.Items.DancePack.Gives[1] else entry.Id)
	end
	local doll = if skate then nil else Doll.New(area, lookNow(picked))
	if not swap and not doll then
		image(area, key, 0.8, 5)
	end
	local title = UI.label({ Name = "PickName", Position = UDim2.fromOffset(12, 10), Size = UDim2.new(1, -24, 0, 42), Text = "", Font = UI.TitleFont, StrokeThickness = 4, ZIndex = 8, Parent = left })
	-- embaixo: o que é; no skate, o rastro do estilo com as cores na ordem em que saem do pé
	local tells = UI.label({ Name = "What", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -10), Size = UDim2.new(1, -28, 0, 72), Text = "", TextWrapped = true, StrokeThickness = 3, Visible = not skate, ZIndex = 8, Parent = left })
	UI.create("UITextSizeConstraint", { MaxTextSize = math.ceil(24 * math.max(1, UI.currentScale())), Parent = tells })
	local trailShine = UI.create("UIGradient", {})
	if skate then
		UI.create("Frame", { Name = "Trail", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, if StoreRules.GiftKey(S, key) then -28 - L.GiftH else -16), Size = UDim2.new(1, -40, 0, 18), BackgroundColor3 = C.White, ZIndex = 8, Parent = left }, { UI.corner(9), UI.border(C.Ink, 3), trailShine })
	end

	local gift = giftButton(left, open, 9, function() -- dar a que está escolhida
		return if skate then key else picked.Id
	end, function()
		openPick(open, key)
	end)
	if gift then
		gift.AnchorPoint, gift.Position, gift.Size = Vector2.new(0.5, 1), UDim2.new(0.5, 0, 1, -16), UDim2.new(1, -60, 0, L.GiftH + 4)
		tells.Position -= UDim2.fromOffset(0, L.GiftH + 12)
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

	-- a etiqueta tem a largura da palavra: em inglês "É SEU!" é bem mais comprido
	local function tagWide(words: string): number
		return math.max(L.TagW, TextService:GetTextSize(words, 23, UI.TitleFont, Vector2.new(1000, 100)).X + 24)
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
			Skin.Tone(tile.Button, if entry == picked then "Lendario" else "Noite")
			local mine, on = has(entry), using(entry)
			tile.Tag.Visible = on or not entry.Style
			Skin.Tone(tile.Tag, if on then "Raro" elseif mine then "Comum" else "Dinheiro") -- em uso, já é da pessoa, ou o preço
			tile.TagText.Text = if on then Locale.T("STYLE_USING") elseif mine then Locale.T("STORE_YOURS") else priceText(sold(entry))
			tile.Tag.Size = UDim2.fromOffset(tagWide(tile.TagText.Text), L.TagH)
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
		if gift then
			gift.Visible = StoreRules.GiftKey(S, if skate then key else picked.Id) ~= nil -- (o prêmio do Carnaval ninguém compra nem dá)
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
		local button, name = UI.button({ Name = entry.Id, Tone = "Noite", ZIndex = 5, Parent = right }, entry.Name, function()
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
		tile.Tag = Toy.Card(button, { Name = "Tag", AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, 5, 0, -9), Size = UDim2.fromOffset(L.TagW, L.TagH), Rotation = if i % 2 == 0 then -3 else 4, ZIndex = 8, Radius = 10, Edge = 3 }, "Dinheiro")
		tile.TagText = UI.label({ Name = "Text", Position = UDim2.fromOffset(6, 4), Size = UDim2.new(1, -12, 1, -12), Text = "", Font = UI.TitleFont, StrokeThickness = 3, ZIndex = 9, Parent = tile.Tag })
		table.insert(tiles, tile)
	end

	local function place()
		local wide, high = open.Room()
		local head, foot = L.Top, L.NoteH - L.NoteLow + 6 -- embaixo do toldo e em cima do aviso
		high -= head + foot
		-- até três, uma por linha; mais que isso, duas. A última sozinha ocupa a linha toda
		local cols = if #tiles > 3 then 2 else 1
		local lines = math.ceil(#tiles / cols)
		if open.Panel.Size.X.Offset < L.NarrowW then
			-- em pé, o palco fica com o que sobra da lista
			local tall = math.max(L.StageTall, high - L.Gap - 8 - L.ButtonH - lines * (L.TileH + L.Gap))
			left.Position, left.Size = UDim2.fromOffset(0, head), UDim2.new(1, 0, 0, tall)
			head += tall + L.Gap
			high -= tall + L.Gap
			right.Position, right.Size = UDim2.fromOffset(0, head), UDim2.new(1, 0, 0, high)
		else
			left.Position, left.Size = UDim2.fromOffset(0, head), UDim2.fromOffset(L.StageW, high)
			right.Position, right.Size = UDim2.fromOffset(L.StageW + L.Gap, head), UDim2.new(1, -L.StageW - L.Gap, 0, high)
			wide -= L.StageW + L.Gap
		end
		area.Position, area.Size = UDim2.fromOffset(4, if skate then 30 else 40), UDim2.new(1, -8, 1, (if skate then -50 else -112) - (if gift then L.GiftH + 12 else 0))
		local top = 8 -- a plaquinha do preço passa um pouco da quina de cima
		local h = math.min(if cols == 1 then L.RowH else L.TileH, (high - top - L.ButtonH - lines * (L.Gap + 2)) // lines)
		local tagW = math.max(tagWide(Locale.T("STYLE_USING")), tagWide(Locale.T("STORE_YOURS")))
		for i, tile in tiles do
			local alone = i == #tiles and #tiles % cols == 1
			local w = if cols == 1 or alone then wide - 6 else (wide - 6 - L.Gap) // 2
			tile.Button.Position = UDim2.fromOffset(((i - 1) % cols) * (w + L.Gap), top + (i - 1) // cols * (h + L.Gap + 2))
			tile.Button.Size = UDim2.fromOffset(w, h)
			if not skate then
				local one = cols == 1 or alone
				tile.Name.Position, tile.Name.Size = if one then UDim2.new(0, 16, 0.2, 0) else UDim2.new(0, 14, 0.1, 0), if one then UDim2.new(1, -tagW - 44, 0.5, 0) else UDim2.new(1, -26, 0, math.min(36, h * 0.44))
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
	local item = if key then S.Items[key] else nil
	local root = if item and item.Over then item.Over else key -- o 4x mora na cartela do 2x
	for i, it in pages do
		if root and table.find(it.Items, root) then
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
	awning(open)
	if key and PICKS[key] and StoreRules.ForSale(S, key) then
		openPick(open, key)
	else
		openCards(open)
	end
	for name, it in S.Items do
		if not it.GiftOf then -- (o preço do presente é perguntado quando a pessoa vai dar: StoreGive)
			askPrice(name, paintNow)
		end
	end
end

-- as páginas do presente usam as peças daqui
StoreGive.Kit = {
	Picture = picture, Note = baseNote, Ask = ask, Price = priceText, What = what, Own = own,
	Clear = function(open: PanelKit.PanelShell)
		open.Body:ClearAllChildren()
		repaint = nil
	end,
	Paint = function(fn: () -> ())
		repaint = fn
	end,
}

function StorePanel.Toggle()
	if shell then
		shell.Close()
	else
		StorePanel.Open()
	end
end

return StorePanel
