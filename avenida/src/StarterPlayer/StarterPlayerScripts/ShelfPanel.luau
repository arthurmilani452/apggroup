--[[
	ShelfPanel (ModuleScript em StarterPlayer > StarterPlayerScripts)
	O ÁLBUM DE FIGURINHAS, que é a coleção da estante de troféus. A capa mostra as três melhores da pessoa, quantas ela tem, quanto o álbum rende e as
	páginas, uma por loja. Na página, a figurinha colada tem o nome; a que falta é uma sombra, com o que a vitrine tem agora: tocar nela diz onde achar, e
	o botão traça a rota (RouteGuide). Página fechada: o botão PEGAR pede o prêmio dela. Só mostra: quem guarda, paga e confere é o servidor
	(Game/Trophies e Game/Album); tudo vem no State (Trophies e Album). As páginas e as contas são do AlbumRules: loja nova aparece aqui sozinha.
	  ShelfPanel.Open(snapshot, zona?)   abre na capa; com a zona, na primeira página dela em que falta figurinha
	  ShelfPanel.Page(snapshot?, loja)   abre na página de uma loja (sem snapshot, o último State)
	  ShelfPanel.Update(snapshot)
	  ShelfPanel.State()                 as figurinhas da pessoa e as lojas que já deram o prêmio, do último State
	  ShelfPanel.Take(loja, botão?, depois?)   pede o prêmio de uma página ao servidor; depois(deu certo?). A festa (AlbumFX) também usa
	  ShelfPanel.Picture(parent, troféu, props): ImageLabel   o desenho de um item: o quadro dele na toy_trofeus, ou a imagem só dele (Icon)
	  ShelfPanel.Sticker(parent, troféu, acabamento, props): Frame   a figurinha: a borda de papel, o fundo da raridade, o desenho e o nome
	  ShelfPanel.Hole(parent, troféu, props): Frame                  o lugar vazio dela: a sombra
	  ShelfPanel.Decoder(raridade): (string, string)   o desenho e o nome do prêmio
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AlbumRules = require(Shared:WaitForChild("AlbumRules"))
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local HeistBook = require(Shared:WaitForChild("HeistBook"))
local Locale = require(Shared:WaitForChild("Locale"))
local ShopBook = require(Shared:WaitForChild("ShopBook"))
local SpeedGate = require(Shared:WaitForChild("SpeedGate"))
local TrophyRules = require(Shared:WaitForChild("TrophyRules"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local RouteGuide = require(script.Parent:WaitForChild("RouteGuide"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local UISound = require(script.Parent:WaitForChild("UISound"))

local ShelfPanel = {}

local C = UI.Colors
local A = Config.UI.Album
local K = Config.UI.Kit
local S = A.Sticker
local F = TrophyRules.Finish
local INK, CARD, HOLE, SHADE, WHITE = Color3.fromHex(K.Ink), Color3.fromHex(A.Card), Color3.fromHex(A.Hole), Color3.fromHex(A.Shade), Color3.new(1, 1, 1)
local GOLD = Color3.fromRGB(255, 214, 92)
local FAINT = Color3.fromRGB(120, 128, 170) -- a foto da loja em que a pessoa não tem nada
local MIDDLE = Vector2.new(0.5, 0.5)
local LEFT = Enum.TextXAlignment.Left
local CONFETTI = 40
local RAINBOW = ColorSequence.new({
	ColorSequenceKeypoint.new(0, Color3.fromHex("#FF9C9C")), ColorSequenceKeypoint.new(0.25, Color3.fromHex("#FFE58A")), ColorSequenceKeypoint.new(0.5, Color3.fromHex("#9DF5B0")),
	ColorSequenceKeypoint.new(0.75, Color3.fromHex("#9BC8FF")), ColorSequenceKeypoint.new(1, Color3.fromHex("#F0A6FF")),
})

local latest: any = nil
local shell: PanelKit.PanelShell? = nil
local repaint: (() -> ())? = nil
local asking = false -- um pedido de prêmio esperando o servidor

local function itemsOf(snap: any): TrophyRules.Items
	return TrophyRules.Decode(snap.Trophies)
end

local function drawn(image: string): boolean
	return (AssetIds[image] or "") ~= ""
end

local function either(new: string, old: string): string
	return if drawn(new) then new else old
end

---------------------------------------------------------------- a figurinha
function ShelfPanel.Picture(parent: Instance, trophy: TrophyRules.Trophy, props: { [string]: any }): ImageLabel
	local label = Toy.Image(parent, "Picture", trophy.Icon or "toy_trofeus", props)
	label.ScaleType = Enum.ScaleType.Fit
	if not trophy.Icon then
		local L = Config.UI.Shelf
		label.ImageRectSize = Vector2.new(L.Cell, L.Cell)
		label.ImageRectOffset = Vector2.new((trophy.Index - 1) % L.Cols * L.Cell, (trophy.Index - 1) // L.Cols * L.Cell)
	end
	return label
end

local function pair(tone: { string }): UIGradient
	return UI.create("UIGradient", { Color = ColorSequence.new(Color3.fromHex(tone[1]), Color3.fromHex(tone[2])), Rotation = 90 })
end

local function text(parent: Instance, name: string, words: string, props: { [string]: any }): TextLabel
	props.Name, props.Text, props.Parent, props.Font = name, words, parent, props.Font or UI.TitleFont
	props.StrokeThickness, props.ZIndex = props.StrokeThickness or 3, props.ZIndex or 3
	return UI.label(props)
end

-- o nome no pé da figurinha (ou o "cadê?" do lugar vazio), sem contorno
local function caption(card: Instance, words: string, w: number, h: number, color: Color3)
	UI.create("TextLabel", {
		Name = "ItemName", AnchorPoint = MIDDLE, Position = UDim2.fromOffset(w / 2, h - S.NameH / 2 - S.Edge * 0.4), Size = UDim2.fromOffset(w - 2 * S.Edge - 4, S.Letter), BackgroundTransparency = 1, Font = UI.NumberFont, Text = words, TextColor3 = color, TextScaled = true, ZIndex = 3, Parent = card,
	})
end

-- sem a imagem do item (internet ruim, desenho que ainda não chegou): uma bola com um "?"
local function dot(parent: Instance, trophy: TrophyRules.Trophy, center: UDim2, size: number, color: Color3)
	if not drawn(trophy.Icon or "toy_trofeus") then
		local ball = UI.create("Frame", { Name = "Dot", AnchorPoint = MIDDLE, Position = center, Size = UDim2.fromOffset(size * 0.6, size * 0.6), BackgroundColor3 = color, Skin = false, ZIndex = 4, Parent = parent }, { UI.corner(99), UI.border(INK, 3) })
		text(ball, "Mark", "?", { AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.8, 0.7), ZIndex = 5 })
	end
end

function ShelfPanel.Sticker(parent: Instance, trophy: TrophyRules.Trophy, finish: number, props: { [string]: any }): Frame
	local w, h = props.Size.X.Offset, props.Size.Y.Offset
	local edge = math.max(4, math.floor(S.Edge * math.min(1, h / 190)))
	local name = if h >= S.NameFrom and not props.Plain then S.NameH else 0
	props.Name, props.BackgroundColor3, props.Skin, props.Parent, props.Plain = trophy.Item, CARD, false, parent, nil
	props.Rotation = props.Rotation or ((trophy.Index * 31) % 5 - 2) * S.Tilt
	local card = UI.create("Frame", props, { UI.corner(12), UI.border(INK, 4) })
	local tall = h - 2 * edge - name
	local shiny = finish >= F.Ouro
	local back = UI.create("Frame", { Name = "Back", Position = UDim2.fromOffset(edge, edge), Size = UDim2.fromOffset(w - 2 * edge, tall), BackgroundColor3 = WHITE, BorderSizePixel = 0, Skin = false, ZIndex = 1, Parent = card }, { UI.corner(8) })
	if finish == F.ArcoIris then
		UI.create("UIGradient", { Color = RAINBOW, Rotation = 35, Parent = back })
	else
		pair(if shiny then K.Tones.Lendario else K.Tones[trophy.Rarity]).Parent = back
	end
	if shiny or trophy.Rarity == "Lendario" then -- os raios de gibi atrás do que é raro
		UI.corner(8).Parent = Toy.Image(back, "Rays", "kit_raios", { Size = UDim2.fromScale(1, 1), ImageTransparency = 0.6, ScaleType = Enum.ScaleType.Crop, ZIndex = 1 })
	end
	local size = math.min(w - edge, tall * 1.06)
	local center = UDim2.fromOffset(w / 2, edge + tall / 2)
	local picture = ShelfPanel.Picture(card, trophy, { AnchorPoint = MIDDLE, Position = center, Size = UDim2.fromOffset(size, size), ZIndex = 3 })
	picture.ImageColor3 = if finish == F.Ouro then GOLD else WHITE
	if finish == F.ArcoIris then
		UI.create("UIGradient", { Color = RAINBOW, Rotation = 35, Parent = picture })
	end
	dot(card, trophy, center, tall, Color3.fromHex(K.Tones[trophy.Rarity][2]))
	if name > 0 then
		caption(card, Locale.T("ITEM_" .. trophy.Item), w, h, INK)
	end
	if shiny then
		local star = math.clamp(h * 0.24, 26, 50)
		Toy.Image(card, "Star", either("mi_estrela", "kit_i_estrela"), { AnchorPoint = MIDDLE, Position = UDim2.new(1, -star * 0.3, 0, star * 0.3), Size = UDim2.fromOffset(star, star), ScaleType = Enum.ScaleType.Fit, ZIndex = 5 })
	end
	return card
end

-- o lugar vazio: a sombra do que falta. Com `press`, é um botão
function ShelfPanel.Hole(parent: Instance, trophy: TrophyRules.Trophy, props: { [string]: any }, press: (() -> ())?): any
	local w, h = props.Size.X.Offset, props.Size.Y.Offset
	local name = if h >= S.NameFrom and not props.Plain then S.NameH else 0
	props.Name, props.Rotation, props.Plain = trophy.Item, props.Rotation or 0, nil
	local card = Toy.Card(parent, props, HOLE, press)
	local tall = h - 2 * S.Edge - name
	local size = math.min(w - 2 * S.Edge, tall * 0.98)
	local center = UDim2.fromOffset(w / 2, S.Edge + tall / 2)
	ShelfPanel.Picture(card, trophy, { AnchorPoint = MIDDLE, Position = center, Size = UDim2.fromOffset(size, size), ImageColor3 = SHADE, ImageTransparency = 0.06, ZIndex = 2 })
	dot(card, trophy, center, tall, SHADE)
	if name > 0 then
		caption(card, Locale.T("SHELF_MISSING"), w, h - S.Edge * 0.6, C.Mute)
	end
	return card
end

---------------------------------------------------------------- o prêmio da página
function ShelfPanel.Decoder(prize: string): (string, string)
	return either("mi_decod_" .. string.lower(prize), "decod_" .. string.lower(prize)), Locale.T("SHOP_DECODER", { name = Locale.T("HUD_DEC_" .. prize) })
end

function ShelfPanel.Take(shopId: string, button: GuiButton?, done: ((boolean) -> ())?)
	if asking then
		return
	end
	asking = true
	if button then
		button:SetAttribute("Busy", true)
	end
	task.spawn(function()
		local remote = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Album", 20) :: any
		local called, ok, got = pcall(function()
			return remote:InvokeServer(shopId)
		end)
		asking = false
		if button and button.Parent then
			button:SetAttribute("Busy", nil)
		end
		local won = called and ok == true and type(got) == "table"
		if won then
			UISound.Play("UiBuy")
			PanelKit.Toast("MISSION_GOT", "good", { what = select(2, ShelfPanel.Decoder(got.prize)) })
		else
			PanelKit.Toast(if called and type(got) == "string" then got else "MISSION_LATER", "bad")
		end
		if done then
			done(won)
		end
	end)
end

---------------------------------------------------------------- a vitrine da loja
-- o que ela tem agora, pelo nome do item: "now" (está lá), "maybe" (o lendário, que pode sair na rodada que vem) ou "back" (já levaram: volta na
-- rodada que vem). Os atributos são os que o Game/Loot escreve
local function window(shopId: string): { [string]: string }
	local folder = Workspace:FindFirstChild(ShopBook.Folder(shopId) or "")
	local shop = folder and folder:FindFirstChild(shopId)
	local loot = shop and shop:FindFirstChild("LootItems")
	local out = {}
	for _, item in if loot then loot:GetChildren() else {} do
		local name = item:GetAttribute("Item")
		if type(name) == "string" then
			out[name] = if item:GetAttribute("Absent") == true then "maybe" elseif item:GetAttribute("Taken") == true then "back" else "now"
		end
	end
	return out
end

-- quanto falta para a rodada virar (s)
local function roundLeft(): number
	local shops = Workspace:FindFirstChild("Shops")
	local ends = shops and tonumber(shops:GetAttribute("RoundEndsAt"))
	return if ends then math.max(0, ends - Workspace:GetServerTimeNow()) else 0
end

---------------------------------------------------------------- as peças das duas telas
-- a foto da loja, cortada no quadro; sem ela, o desenho da loja inteiro (ou o de uma loja qualquer)
local function photo(parent: Instance, shopId: string, props: { [string]: any }, radius: number): ImageLabel
	local name = Toy.Photo(shopId)
	local taken = drawn(name) and string.find(name, "^toy_foto_") ~= nil
	local image = Toy.Image(parent, "Photo", if taken then name else either("loja_" .. string.lower(shopId), "loja"), props)
	image.ScaleType = if taken then Enum.ScaleType.Crop else Enum.ScaleType.Fit
	image.BackgroundTransparency, image.BackgroundColor3 = 0, Color3.fromHex(A.Hole)
	UI.corner(radius).Parent = image
	return image
end

-- a folha da página: papel escuro com as ondas do calçadão, presa pelas argolas na coluna do lado (em pé, na de cima)
local function sheet(parent: Instance, box: { number }, narrow: boolean): Frame
	local paper = UI.create("Frame", {
		Name = "Sheet", Position = UDim2.fromOffset(box[1], box[2]), Size = UDim2.fromOffset(box[3], box[4]), BackgroundColor3 = WHITE, Skin = false, ZIndex = 3, Parent = parent,
	}, { UI.corner(16), UI.border(INK, 4), pair(A.Paper) })
	if drawn("mi_ondas") then
		UI.corner(16).Parent = Toy.Image(paper, "Waves", "mi_ondas", { Size = UDim2.fromScale(1, 1), ScaleType = Enum.ScaleType.Tile, TileSize = UDim2.fromOffset(150, 150), ImageTransparency = 0.95, ZIndex = 1 })
	end
	local long = if narrow then box[3] else box[4]
	local out, into = A.Spine + 9, 9 -- até onde a argola entra em cada lado
	local function spot(across: number, along: number): UDim2
		return if narrow then UDim2.fromOffset(along, across) else UDim2.fromOffset(across, along)
	end
	for i = 1, A.Rings do
		local at = long * (i - 0.5) / A.Rings
		for _, across in { -out, into } do
			UI.create("Frame", { Name = "Eye", AnchorPoint = MIDDLE, Position = spot(across, at), Size = UDim2.fromOffset(17, 17), BackgroundColor3 = INK, Skin = false, ZIndex = 5, Parent = paper }, { UI.corner(99) })
		end
		UI.create("Frame", { Name = "Ring", AnchorPoint = MIDDLE, Position = spot((into - out) / 2, at), Size = spot(out + into, 11), BackgroundColor3 = WHITE, Skin = false, ZIndex = 6, Parent = paper }, {
			UI.corner(99), UI.border(INK, 3), UI.create("UIGradient", { Color = ColorSequence.new(WHITE, Color3.fromHex("#93A0C8")), Rotation = if narrow then 0 else 90 }),
		})
	end
	return paper
end

-- uma grade com a última fila no meio: o centro do lugar i de n
local function grid(i: number, n: number, cols: number, w: number, h: number): (number, number)
	local rows = math.ceil(n / cols)
	local row, at = (i - 1) // cols, (i - 1) % cols
	local short = if row == rows - 1 then (rows * cols - n) * w / 2 else 0
	return short + (at + 0.5) * w, (row + 0.5) * h
end

-- a prateleira da zona (sem zona, a estante toda) já fechou? Quem ganhou o prêmio dela antes de uma loja nova chegar continua com ela fechada
local function shelfClosed(snap: any, zone: number?): boolean
	local Rules = TrophyRules :: any
	return if Rules.Closed then Rules.Closed(itemsOf(snap), Rules.Paid(snap.Trophies), zone) else TrophyRules.Done(itemsOf(snap), zone)
end

-- o que o álbum rende com tudo dourado (o "até" de quem ainda não fechou nenhuma página)
local function most(): number
	local all = {}
	for _, trophy in TrophyRules.List do
		all[trophy.Item] = F.Ouro
	end
	return AlbumRules.Cover(all).Percent
end

function ShelfPanel.Update(snapshot: any)
	if type(snapshot) == "table" then
		latest = snapshot
		if shell and repaint then
			repaint()
		end
	end
end

local function show(snapshot: any, first: string?)
	if type(snapshot) ~= "table" then
		return
	end
	latest = snapshot
	local opened: string? = first -- a página aberta (a loja); nil = a capa
	local picked: string? = nil -- a figurinha que falta em que a pessoa tocou
	local tick: (() -> ())? = nil -- o que anda com o relógio na página aberta
	local panel = PanelKit.Shell({
		Name = "ShelfPanel", Width = A.W, Height = A.H, TallHeight = A.TallH, Title = Locale.T("ALBUM_TITLE"),
		OnClose = function()
			shell, repaint = nil, nil
		end,
	})
	shell = panel
	local stage: Frame? = nil
	local key = "" -- o que está desenhado: um State igual não refaz nada
	local draw: () -> ()

	local function turn(shopId: string?)
		opened, picked = shopId, nil
		draw()
	end

	-- o prêmio entrou: confete por cima do álbum
	local function take(shopId: string, button: GuiButton?)
		ShelfPanel.Take(shopId, button, function(won)
			local gui = won and shell == panel and panel.Panel:FindFirstAncestorOfClass("ScreenGui")
			if gui then
				Juice.Confetti(gui, CONFETTI)
			end
		end)
	end

	---------------------------------------------------------------- a capa
	local function cover(parent: Frame, wide: number, high: number, narrow: boolean): { GuiObject }
		local items, took = itemsOf(latest), AlbumRules.Took(latest.Album)
		local sum = AlbumRules.Cover(items)
		local w, h = if narrow then wide else A.Side, if narrow then A.SideTall else high
		local front = Toy.Card(parent, { Name = "Cover", Size = UDim2.fromOffset(w, h), ZIndex = 2 }, Color3.fromHex(A.Cover))
		UI.create("Frame", { Name = "Line", Position = UDim2.fromOffset(9, 9), Size = UDim2.new(1, -18, 1, -23), BackgroundTransparency = 1, Skin = false, ZIndex = 1, Parent = front }, { UI.corner(9), UI.border(Color3.fromHex(A.CoverLine), 3) })
		-- as três melhores da pessoa, em leque; sem ter três, as sombras das primeiras que faltam
		local fan: { { Trophy: TrophyRules.Trophy, Finish: number } } = {}
		for _, best in TrophyRules.Top(items, 3) do
			table.insert(fan, { Trophy = best.Trophy, Finish = best.Finish })
		end
		for _, trophy in TrophyRules.List do
			if #fan < 3 and not items[trophy.Item] then
				table.insert(fan, { Trophy = trophy, Finish = 0 })
			end
		end
		local mid = if narrow then w * 0.25 else w / 2
		for i = #fan, 1, -1 do
			local grow = if i == 1 then 1.1 else 0.9
			local props = {
				AnchorPoint = MIDDLE, Position = UDim2.fromOffset(mid + (if i == 1 then 0 elseif i == 2 then -72 else 72), if i == 1 then 112 else 110), Size = UDim2.fromOffset(A.Fan[1] * grow, A.Fan[2] * grow),
				Rotation = if i == 1 then -3 elseif i == 2 then -15 else 13, ZIndex = if i == 1 then 4 else 3, Plain = true,
			}
			if fan[i].Finish > 0 then
				ShelfPanel.Sticker(front, fan[i].Trophy, fan[i].Finish, props)
			else
				ShelfPanel.Hole(front, fan[i].Trophy, props)
			end
		end
		local x, y, long = if narrow then w * 0.5 else 22, if narrow then 20 else 214, if narrow then w * 0.5 - 22 else w - 44
		text(front, "Pages", if sum.Full >= sum.Of then Locale.T("ALBUM_ALL") else Locale.T("ALBUM_PAGES", { n = sum.Full, all = sum.Of }), { Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(long, 31) })
		local _, fill = Toy.Tube(front, { Name = "Progress", Position = UDim2.fromOffset(x, y + 38), Size = UDim2.fromOffset(long, A.Tube), ZIndex = 3 }, C.Buy, sum.Have .. "/" .. sum.All)
		fill(sum.Have / sum.All)
		local tall = if narrow then 46 elseif sum.Percent > 0 then 68 else 52
		local half = if narrow then long * 0.5 else long -- em pé, o "+3%" e o "em todo item" ficam na mesma linha
		text(front, "Bonus", if sum.Percent > 0 then "+" .. sum.Percent .. "%" else Locale.T("ALBUM_UPTO", { n = most() }), { Position = UDim2.fromOffset(x, y + 86), Size = UDim2.fromOffset(half, tall), TextColor3 = C.Action, StrokeThickness = 4 })
		text(front, "BonusNote", Locale.T("ALBUM_BONUS"), { Position = if narrow then UDim2.fromOffset(x + half + 4, y + 97) else UDim2.fromOffset(x, y + 88 + tall), Size = UDim2.fromOffset(if narrow then half - 4 else long, 28), Font = UI.NumberFont })

		-- o próximo passo: o prêmio esperando ou a página em que falta menos
		local waiting = AlbumRules.Waiting(items, took)
		local call = AlbumRules.Pages[AlbumRules.First(items, took)]
		local left = #call.Items - AlbumRules.Look(call, items).Have
		if #waiting > 0 or left > 0 then
			local go = UI.button({ Name = "Primary", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromOffset(x + long / 2, h - (if narrow then 24 else 28)), Size = UDim2.fromOffset(long, if narrow then 58 else 76), BackgroundColor3 = if #waiting > 0 then C.Buy else C.Blue, ZIndex = 4, Parent = front }, "", function()
				turn(call.ShopId)
				if #waiting > 0 then
					take(call.ShopId)
				end
			end)
			local words = if #waiting > 0 then Locale.T("ALBUM_TAKE") elseif left == 1 then Locale.T("ALBUM_LEFT_1") else Locale.T("ALBUM_LEFT", { n = left })
			text(go, "Call", words, { AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, if narrow then 0.32 else 0.34), Size = UDim2.new(1, -20, 0, if narrow then 28 else 33), ZIndex = 5 })
			text(go, "Where", Locale.T("SHOP_" .. call.ShopId), { AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, if narrow then 0.74 else 0.72), Size = UDim2.new(1, -20, 0, if narrow then 22 else 25), Font = UI.NumberFont, ZIndex = 5 })
			if #waiting > 0 then
				local _, mark = Toy.Badge(go, nil, if #waiting > 9 then 38 else nil) -- dois algarismos pedem uma bola maior
				mark(#waiting)
			end
		end

		-- as páginas
		local box = if narrow then { 0, h + A.Spine, wide, high - h - A.Spine } else { w + A.Spine, 0, wide - w - A.Spine, high }
		local paper = sheet(parent, box, narrow)
		local n = #AlbumRules.Pages
		local cols = if narrow then A.ColsTall elseif n > 4 * A.Cols then A.Cols + 1 else A.Cols
		local padX, padY = if narrow then 14 else 26, if narrow then 26 else 14 -- longe das argolas
		local cw, ch = (box[3] - 2 * padX + A.Between) / cols, (box[4] - 2 * padY + A.Between) / math.ceil(n / cols)
		local tw, th = cw - A.Between, ch - A.Between
		local tiles: { GuiObject } = {}
		for i, page in AlbumRules.Pages do
			local look = AlbumRules.Look(page, items)
			local waits = look.Full and not took[page.ShopId]
			local cx, cy = grid(i, n, cols, cw, ch)
			local tile
			tile = Toy.Card(paper, { Name = "Page" .. i, Position = UDim2.fromOffset(padX + cx - cw / 2, padY + cy - ch / 2), Size = UDim2.fromOffset(tw, th), ZIndex = 3 }, if look.Golden then "Lendario" elseif look.Full then "Dinheiro" elseif look.Have > 0 then "Raro" else "Noite", function()
				turn(page.ShopId)
				if waits then
					take(page.ShopId)
				end
			end)
			tile:SetAttribute("PressSound", "UiTab")
			local shot = photo(tile, page.ShopId, { Position = UDim2.fromOffset(7, 7), Size = UDim2.new(1, -14, 1, -20), ZIndex = 1 }, 9)
			shot.ImageColor3 = if look.Have > 0 then WHITE else FAINT
			UI.create("Frame", { Name = "Dark", Size = UDim2.fromScale(1, 1), BackgroundColor3 = INK, BorderSizePixel = 0, Skin = false, ZIndex = 1, Parent = shot }, {
				UI.corner(9), UI.create("UIGradient", { Rotation = 90, Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.45, 0.95), NumberSequenceKeypoint.new(1, 0.15) }) }),
			})
			local shop = UI.upper(Locale.T("SHOP_" .. page.ShopId))
			local nameH = if string.find(shop, " ", 1, true) then 50 else 26 -- o nome comprido ("ICE CREAM SHOP") sobe para duas linhas
			text(tile, "ShopName", shop, { AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -17), Size = UDim2.new(1, -18, 0, nameH), TextWrapped = true, TextYAlignment = Enum.TextYAlignment.Bottom })
			if waits then
				Toy.Sign(tile, Locale.T("ALBUM_TAKE"), C.Buy, UDim2.new(0.5, 0, 0, 34), A.Tag + 6, tw - 10, 5)
				local _, mark = Toy.Badge(tile, UDim2.new(1, -6, 0, 6), 32)
				mark("!")
			elseif look.Full and (look.Golden or drawn("mi_certo")) then
				Toy.Image(tile, "Done", if look.Golden then either("mi_estrela", "kit_i_estrela") else "mi_certo", { AnchorPoint = MIDDLE, Position = UDim2.new(1, -26, 0, 26), Size = UDim2.fromOffset(46, 46), ScaleType = Enum.ScaleType.Fit, ZIndex = 5 })
			else
				local count = UI.create("Frame", { Name = "Count", AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, -12, 0, 12), Size = UDim2.fromOffset(58, 34), BackgroundColor3 = if look.Full then C.Buy else INK, BackgroundTransparency = 0.15, Skin = false, ZIndex = 5, Parent = tile }, { UI.corner(10) })
				text(count, "Text", look.Have .. "/" .. look.All, { AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, -8, 0, 26), ZIndex = 6 })
			end
			table.insert(tiles, tile)
		end
		return tiles
	end

	---------------------------------------------------------------- a página de uma loja
	-- a coluna: a foto da loja, o nome, quantas tem e UM objetivo por vez (fechar a página, pegar o prêmio dela, deixar tudo dourado)
	local function side(parent: Frame, page: AlbumRules.Page, look: AlbumRules.Look, waits: boolean, w: number, h: number, narrow: boolean)
		local card = Toy.Card(parent, { Name = "Shop", Size = UDim2.fromOffset(w, h), ZIndex = 2 }, Color3.fromHex(A.Zones[page.Zone] or A.Zones[#A.Zones]))
		local half = if narrow then w / 2 else w
		local photoH = if waits and not narrow then math.clamp(h - A.WaitH, A.PhotoMin, A.Photo) else A.Photo -- na janela baixa do celular, a foto dá o lugar para o PEGAR
		UI.border(INK, 3).Parent = photo(card, page.ShopId, { Position = UDim2.fromOffset(12, 12), Size = UDim2.fromOffset(half - 24, photoH), ZIndex = 1 }, 10)
		Toy.Title(card, UI.upper(Locale.T("SHOP_" .. page.ShopId)), { Name = "ShopName", AnchorPoint = MIDDLE, Position = UDim2.fromOffset(half / 2, 10 + photoH), Size = UDim2.fromOffset(half - 52, 40), ZIndex = 4 })
		local tubeY = photoH + 38
		local _, fill = Toy.Tube(card, { Name = "Progress", Position = UDim2.fromOffset(12, tubeY), Size = UDim2.fromOffset(half - 24, A.Tube), ZIndex = 3 }, if look.Full then C.Buy else C.Action, look.Have .. "/" .. look.All)
		fill(look.Have / look.All)

		local x, y = if narrow then half + 4 else 12, if narrow then 12 else tubeY + A.Tube + 10
		local long, tall = half - (if narrow then 16 else 24), h - y - 20
		local goal = UI.create("Frame", { Name = "Goal", Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(long, tall), BackgroundColor3 = INK, BackgroundTransparency = 0.35, Skin = false, ZIndex = 2, Parent = card }, { UI.corner(12) })
		local settled = look.Full and not waits
		text(goal, "Title", Locale.T(if waits then "ALBUM_CLOSED" elseif look.Golden then "ALBUM_GOLDEN" elseif settled then "ALBUM_GILD" else "ALBUM_GOAL"), { Position = UDim2.fromOffset(8, 9), Size = UDim2.new(1, -16, 0, 28), TextColor3 = if waits or look.Golden then C.Action else C.White })
		local room = tall - 40 - (if waits then A.Take + 20 else 6) -- a altura que sobra para o "+2%" e o prêmio
		local big = math.min(room - 32, 74)
		local top = 40 + math.max(0, (room - big - 28) / 2)
		local percent = if settled then (if look.Golden then look.Percent else Config.Album.Gold) elseif page.Big then Config.Album.Page.Big else Config.Album.Page.Small
		text(goal, "Percent", "+" .. percent .. "%", { Position = UDim2.fromOffset(6, top), Size = UDim2.new(0.5, -6, 0, big), TextColor3 = C.Action, StrokeThickness = 4 })
		text(goal, "PercentNote", Locale.T("ALBUM_BONUS"), { Position = UDim2.fromOffset(6, top + big + 2), Size = UDim2.new(0.5, -4, 0, 25), Font = UI.NumberFont })
		local prize = AlbumRules.Prize(page)
		local image, note = if settled then either("mi_estrela", "kit_i_estrela") else (ShelfPanel.Decoder(prize)), if settled then look.Gold .. "/" .. look.All else Locale.T("HUD_DEC_" .. prize)
		Toy.Image(goal, "Prize", image, { AnchorPoint = MIDDLE, Position = UDim2.new(0.75, 0, 0, top + big / 2 - 2), Size = UDim2.fromOffset(big + 14, big + 14), Rotation = if settled then 0 else 6, ScaleType = Enum.ScaleType.Fit, ZIndex = 3 })
		text(goal, "PrizeName", note, { Position = UDim2.new(0.5, 0, 0, top + big + 2), Size = UDim2.new(0.5, -4, 0, 25), Font = UI.NumberFont })
		if waits then
			local button: TextButton
			button = UI.button({ Name = "Primary", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -12), Size = UDim2.new(1, -20, 0, A.Take), BackgroundColor3 = C.Buy, ZIndex = 4, Parent = goal }, Locale.T("ALBUM_TAKE"), function()
				take(page.ShopId, button)
			end)
		end
	end

	local function pageOf(parent: Frame, page: AlbumRules.Page, wide: number, high: number, narrow: boolean): { GuiObject }
		local items, took = itemsOf(latest), AlbumRules.Took(latest.Album)
		local look = AlbumRules.Look(page, items)
		local w, h = if narrow then wide else A.Side, if narrow then A.SideTall else high - A.Nav - A.Gap
		side(parent, page, look, look.Full and not took[page.ShopId], w, h, narrow)

		-- virar a página e voltar para a capa
		local small = (w - 2 * A.Gap) * 0.28
		for i, move in { -1, 0, 1 } do
			local button = UI.button({
				Name = if move == 0 then "ToCover" elseif move < 0 then "Back" else "Next", Position = UDim2.fromOffset(if i == 1 then 0 elseif i == 2 then small + A.Gap else w - small, h + A.Gap),
				Size = UDim2.fromOffset(if move == 0 then w - 2 * (small + A.Gap) else small, A.Nav), Tone = "Noite", ZIndex = 2, Parent = parent,
			}, if move == 0 then Locale.T("ALBUM_COVER") elseif move < 0 then "<" else ">", function()
				turn(if move == 0 then nil else AlbumRules.Pages[(page.Index - 1 + move) % #AlbumRules.Pages + 1].ShopId)
			end)
			button:SetAttribute("PressSound", "UiTab")
		end
		local down = h + A.Gap + A.Nav

		-- as figurinhas
		local after = AlbumRules.Pages[AlbumRules.First(items, took)] -- a página que chama, para o botão da que já fechou
		local more = after.ShopId ~= page.ShopId and not (AlbumRules.Look(after, items).Full and took[after.ShopId])
		local footH = if narrow and (more or not look.Full) then A.FootTall else A.Foot
		local box = if narrow then { 0, down + A.Spine, wide, high - down - A.Spine - footH - A.Gap } else { w + A.Spine, 0, wide - w - A.Spine, high - footH - A.Gap }
		local paper = sheet(parent, box, narrow)
		local n = #page.Items
		local cols = if narrow then (if n <= 6 then 2 else 3) elseif n <= 4 then n elseif n <= 6 then 3 else 4
		local padX, padY = if narrow then 14 else 24, if narrow then 26 else 14
		local cw, ch = (box[3] - 2 * padX) / cols, (box[4] - 2 * padY) / math.ceil(n / cols)
		local size = UDim2.fromOffset(math.min(S.Max[1], cw - A.Between), math.min(S.Max[2], ch - A.Between))
		local cards: { GuiObject } = {}
		local holes: { [string]: any } = {} -- os lugares vazios, e o "TEM AGORA" em cima de cada um
		local tags: { [string]: GuiObject } = {}
		for i, trophy in page.Items do
			local cx, cy = grid(i, n, cols, cw, ch)
			local props = { AnchorPoint = MIDDLE, Position = UDim2.fromOffset(padX + cx, padY + cy), Size = size, ZIndex = 3 }
			local finish = items[trophy.Item]
			local card: GuiObject
			if finish then
				card = ShelfPanel.Sticker(paper, trophy, finish, props)
			else
				card = ShelfPanel.Hole(paper, trophy, props, function()
					picked = trophy.Item
					if tick then
						tick()
					end
				end)
				holes[trophy.Item] = card
				tags[trophy.Item] = Toy.Sign(card, Locale.T("ALBUM_NOW"), C.Buy, UDim2.new(0.5, 0, 0, 12), A.Tag, size.X.Offset, 6)
			end
			table.insert(cards, card)
		end

		-- o pé: onde achar a que falta, com o botão da rota; na página fechada, o que falta na prateleira da estante de casa
		local bar = Toy.Card(parent, { Name = "Foot", AnchorPoint = Vector2.new(0, 1), Position = UDim2.fromOffset(box[1], high), Size = UDim2.fromOffset(box[3], footH), ZIndex = 2 }, "Noite")
		local whole = box[3] - 32
		local function lines(room: number): (TextLabel, TextLabel)
			return text(bar, "Title", "", { Position = UDim2.fromOffset(16, 8), Size = UDim2.fromOffset(room, 32), TextXAlignment = LEFT }), text(bar, "Text", "", { Position = UDim2.fromOffset(16, 42), Size = UDim2.fromOffset(room, 28), TextXAlignment = LEFT, Font = UI.NumberFont })
		end
		local spot, much = if narrow then UDim2.fromOffset(16, 76) else UDim2.new(1, -A.GoW - 12, 0, 10), if narrow then UDim2.new(1, -32, 0, 56) else UDim2.new(0, A.GoW, 1, -24)
		if look.Full then
			local head, note = lines(if more and not narrow then whole - A.GoW - 12 else whole)
			local deco = Locale.T("SHELF_DECO_" .. page.Zone)
			head.Text = Locale.T("ALBUM_SHELF", { have = TrophyRules.Count(items, page.Zone), all = #TrophyRules.Zone(page.Zone) })
			note.Text = if shelfClosed(latest) then Locale.T("SHELF_ALL") elseif shelfClosed(latest, page.Zone) then Locale.T("SHELF_GOT", { what = deco }) else Locale.T("SHELF_GOAL", { prize = PanelKit.Money(Config.Trophies.Prize[page.Zone] or 0), what = deco })
			if more then
				UI.button({ Name = "NextPage", Position = spot, Size = much, BackgroundColor3 = C.Blue, ZIndex = 4, Parent = bar }, Locale.T("ALBUM_NEXT"), function()
					turn(after.ShopId)
				end)
			end
			return cards
		end
		local heist = HeistBook.Find(page.ShopId)
		local head, note = lines(if narrow or not heist then whole else whole - A.GoW - 12)
		head.Text = Locale.T("ALBUM_WHERE", { zone = Locale.T("ZONE_" .. page.Zone) })
		local go: TextButton?, word: TextLabel? = nil, nil
		if heist then
			go, word = UI.button({ Name = "Primary", Position = spot, Size = much, BackgroundColor3 = C.Blue, ZIndex = 4, Parent = bar }, Locale.T("PHONE_GO"), function()
				if RouteGuide.Marked() == page.ShopId then
					RouteGuide.Mark(nil)
					if tick then
						tick()
					end
					return
				elseif not RouteGuide.Playing() then
					PanelKit.Toast("PHONE_TUTORIAL", "info")
					return
				end
				local state, left = RouteGuide.StateOf(heist)
				if state ~= "open" then
					PanelKit.Toast(if state == "busy" then "PHONE_BUSY_TOAST" else "PHONE_CLOSED_TOAST", "bad", { shop = Locale.T("SHOP_" .. page.ShopId), time = Locale.Time(left or 0) })
					return
				elseif not SpeedGate.May(page.ShopId, SpeedGate.Kmh(latest)) then
					PanelKit.Toast("ROB_SLOW", "bad", { now = SpeedGate.Kmh(latest), need = SpeedGate.Need(page.ShopId) })
					return
				end
				local from = go :: TextButton
				RouteGuide.Fly(RouteGuide.Icon(page.ShopId), from.AbsolutePosition, from.AbsoluteSize)
				RouteGuide.Mark(page.ShopId)
				panel.Close()
			end)
		end
		function tick()
			local now = window(page.ShopId)
			local target = picked
			for _, want in { "now", "back", "maybe" } do -- sem tocar em nenhuma, a primeira que dá para buscar
				for _, trophy in page.Items do
					target = target or (if holes[trophy.Item] and (now[trophy.Item] or "back") == want then trophy.Item else nil)
				end
			end
			for item, tag in tags do
				tag.Visible = now[item] == "now"
				local slot, on = holes[item], item == target
				slot.ZIndex = if on then 4 else 3;
				(slot:FindFirstChildOfClass("UIStroke") :: UIStroke).Color = if on then C.Action else INK
			end
			local state = now[target or ""] or "back"
			note.Text = Locale.T(if state == "now" then "ALBUM_IS_NOW" elseif state == "maybe" then "ALBUM_IS_MAYBE" else "ALBUM_IS_BACK", { time = Locale.Time(roundLeft()) })
			note.TextColor3 = if state == "now" then C.Gain else C.Paper
			if go and word then
				local going = RouteGuide.Marked() == page.ShopId
				word.Text = Locale.T(if going then "PHONE_STOP" else "PHONE_GO")
				go.BackgroundColor3 = if going then C.Buy else C.Blue
			end
		end
		tick()
		return cards
	end

	function draw()
		local wide, high = panel.Room()
		local took = {}
		for shop in AlbumRules.Took(latest.Album) do
			table.insert(took, shop)
		end
		table.sort(took)
		local now = table.concat({ opened or "", wide, high, tostring(latest.Trophies), table.concat(took, ",") }, "|")
		if now == key then
			return
		end
		local turned = string.match(key, "^[^|]*") ~= (opened or "") or key == ""
		key, tick = now, nil
		if stage then
			stage:Destroy()
		end
		local frame = UI.create("Frame", { Name = "Stage", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 1, Parent = panel.Body })
		stage = frame
		local page = AlbumRules.Page(opened)
		local narrow = panel.Panel.Size.X.Offset < A.NarrowW
		local cards = if page then pageOf(frame, page, wide, high, narrow) else cover(frame, wide, high, narrow)
		if turned then
			UI.queue(cards, 0.06)
		end
	end
	draw()
	panel.Fitted.Event:Connect(draw)
	repaint = draw
	task.spawn(function() -- a vitrine muda e o relógio anda com a página aberta
		while shell == panel do
			task.wait(A.Tick)
			if shell == panel and tick then
				tick()
			end
		end
	end)
end

function ShelfPanel.Page(snapshot: any, shopId: string)
	show(snapshot or latest, if AlbumRules.Page(shopId) then shopId else nil)
end

function ShelfPanel.State(): (TrophyRules.Items, { [string]: boolean })
	local state = latest or {}
	return itemsOf(state), AlbumRules.Took(state.Album)
end

function ShelfPanel.Open(snapshot: any, zone: number?)
	local first: string? = nil
	if zone and type(snapshot) == "table" then
		local items = itemsOf(snapshot)
		for _, page in AlbumRules.Pages do
			if page.Zone == zone and not AlbumRules.Look(page, items).Full then
				first = page.ShopId
				break
			elseif page.Zone == zone then
				first = first or page.ShopId
			end
		end
	end
	show(snapshot, first)
end

return ShelfPanel
