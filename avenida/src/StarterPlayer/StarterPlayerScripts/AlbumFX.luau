--[[
	AlbumFX (ModuleScript em StarterPlayer > StarterPlayerScripts): a figurinha colando no álbum e a festa da página fechada.
	  • a cada item novo entregue (o `album` do evento "Delivered", do Game/Album), uma folha do álbum entra pela beirada da tela, a figurinha cai, cola,
	    e a conta da página sobe. Em Config.UI.Album.Paste.Time s está colada; a folha fica um instante e sai. Não segura nada: não é botão, o dedo passa
	    por ela, a câmera não muda, e com fuga, alarme ou cena na tela ela some
	  • a página fechou (ou ficou toda dourada): quando a pessoa está livre (ScreenTurn), o cartão da festa entra na coluna dos avisos, com o PEGAR do
	    prêmio. Sem tocar nele, ele sai sozinho e o prêmio continua esperando no álbum
	"Menos movimento": a folha e o cartão aparecem prontos. Gráficos baixos: sem o clarão.
	  AlbumFX.Start({ Host = a coluna dos avisos, Order = a ordem de um aviso novo })
	  AlbumFX.On(kind, data)   os eventos do servidor
	  AlbumFX.Paste(news)      a cena do canto; news = o recado do Game/Album
	  AlbumFX.Party(news)      o cartão da festa
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AlbumRules = require(Shared:WaitForChild("AlbumRules"))
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local HudLayout = require(Shared:WaitForChild("HudLayout"))
local Locale = require(Shared:WaitForChild("Locale"))
local TrophyRules = require(Shared:WaitForChild("TrophyRules"))
local Hud = require(script.Parent:WaitForChild("Hud"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))
local ScreenTurn = require(script.Parent:WaitForChild("ScreenTurn"))
local ShelfPanel = require(script.Parent:WaitForChild("ShelfPanel"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local UISound = require(script.Parent:WaitForChild("UISound"))

local AlbumFX = {}

local C = UI.Colors
local A = Config.UI.Album
local P = A.Paste
local F = TrophyRules.Finish
local INK, WHITE = Color3.fromHex(Config.UI.Kit.Ink), Color3.new(1, 1, 1)
local MIDDLE = Vector2.new(0.5, 0.5)
local LEFT = Enum.TextXAlignment.Left
local CHECK = 0.25 -- de quanto em quanto tempo olha se a tela está livre (s)
local NAME = "AvenidaAlbum"
local player = Players.LocalPlayer

local host: GuiObject? = nil
local order: () -> number = function()
	return 0
end
local parties: { any } = {} -- as festas que esperam a vez
local waiting = false
local serial = 0 -- a entrega mais nova: a cena de antes dela desiste

local function trophyOf(page: AlbumRules.Page, item: string): TrophyRules.Trophy
	for _, trophy in page.Items do
		if trophy.Item == item then
			return trophy
		end
	end
	return page.Items[1]
end

local function text(parent: Instance, name: string, words: string, props: { [string]: any }): TextLabel
	props.Name, props.Text, props.Parent, props.Font = name, words, parent, props.Font or UI.TitleFont
	props.StrokeThickness, props.ZIndex = props.StrokeThickness or 3, props.ZIndex or 5
	return UI.label(props)
end

local function star(): string
	return if (AssetIds.mi_estrela or "") ~= "" then "mi_estrela" else "kit_i_estrela"
end

local function play(object: Instance, seconds: number, style: Enum.EasingStyle, way: Enum.EasingDirection, goal: { [string]: any })
	TweenService:Create(object, TweenInfo.new(seconds, style, way), goal):Play()
end

---------------------------------------------------------------------
-- A figurinha colando
---------------------------------------------------------------------

-- a quina de cima à direita da folha, em px, e de que lado ela entra (1 = da direita, -1 = da esquerda). No celular deitado, o alto da tela, na beirada
-- (embaixo dali moram o ATACAR e o pulo); no celular em pé, a beirada esquerda, embaixo do cartão da entrega (a direita é da fuga e do ATACAR); nas outras
-- telas, embaixo à direita, em cima dos botões daquele canto (no computador, o alto é do placar do Roblox)
local function spot(): (Vector2, number)
	local s = Hud.Screen()
	if s.Touch and math.min(s.W, s.H) <= Config.UI.Escape.SmallScreen then
		if s.W > s.H then
			return Vector2.new(s.W - P.Edge, P.Edge), 1
		end
		local D = Config.UI.Delivery
		local card = D.HeadH + D.Drop + D.Tile + D.NameH + D.PlankH + D.Pad
		return Vector2.new(P.Edge + P.W * s.Scale, HudLayout.Of(s).CenterTop + (card + P.Gap) * s.Scale), -1
	end
	local foot = math.min(HudLayout.EscapeRect(s, 3).Y, if s.Touch then HudLayout.Attack(s).Y else HudLayout.Race(s).Y)
	return Vector2.new(s.W - P.Margin * s.Scale, foot - (P.Gap + P.H) * s.Scale), 1
end

function AlbumFX.Paste(news: any): ScreenGui?
	local page = AlbumRules.Page(news.shop)
	if not page then
		return nil
	end
	local gui = player:WaitForChild("PlayerGui")
	local old = gui:FindFirstChild(NAME)
	if old then
		old:Destroy()
	end
	local screen = UI.create("ScreenGui", { Name = NAME, DisplayOrder = P.DisplayOrder, IgnoreGuiInset = true, ResetOnSpawn = false, ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Parent = gui })
	local trophy, still = trophyOf(page, news.item), UI.lessMotion()

	-- a folha presa na capa roxa, com as argolas
	local home, side = spot()
	local at, away = UDim2.fromOffset(home.X, home.Y), UDim2.fromOffset(home.X + side * (P.W + 60) * UI.currentScale(), home.Y)
	local book = Toy.Card(screen, { Name = "Book", AnchorPoint = Vector2.new(1, 0), Position = if still then at else away, Size = UDim2.fromOffset(P.W, P.H) }, Color3.fromHex(A.Cover))
	UI.autoScale(book)
	local paper = UI.create("Frame", { Name = "Paper", Position = UDim2.fromOffset(15, 7), Size = UDim2.new(1, -23, 1, -19), BackgroundColor3 = WHITE, Skin = false, ZIndex = 2, Parent = book }, {
		UI.corner(9), UI.border(INK, 3), UI.create("UIGradient", { Color = ColorSequence.new(Color3.fromHex(A.Paper[1]), Color3.fromHex(A.Paper[2])), Rotation = 90 }),
	})
	for i = 0, 2 do
		UI.create("Frame", { Name = "Ring", AnchorPoint = MIDDLE, Position = UDim2.new(0, 0, 0.2 + 0.3 * i, 0), Size = UDim2.fromOffset(20, 9), BackgroundColor3 = WHITE, Skin = false, ZIndex = 4, Parent = paper }, { UI.corner(99), UI.border(INK, 2.5) })
	end

	-- o lugar dela na folha: vazio, ou com a que ela tinha
	local w, h = P.Card[1], P.Card[2]
	local slot = UDim2.new(0, 17 + w / 2, 0.5, 0)
	if news.better then
		ShelfPanel.Sticker(paper, trophy, 1, { AnchorPoint = MIDDLE, Position = slot, Size = UDim2.fromOffset(w, h), Rotation = 3, ZIndex = 3, Plain = true })
	else
		ShelfPanel.Hole(paper, trophy, { AnchorPoint = MIDDLE, Position = slot, Size = UDim2.fromOffset(w, h), ZIndex = 3, Plain = true })
	end

	-- a conta da página: a figurinha que ficou dourada conta as douradas
	local all = math.max(1, news.all)
	local now, before = if news.better then news.gold else news.have, if news.better then news.gold - (if news.finish == F.Ouro then 1 else 0) else news.have - 1
	local done = news.closed or news.golden
	local x = 17 + w + 9
	local long = P.W - 23 - x - 6
	local shop = UI.upper(Locale.T("SHOP_" .. page.ShopId))
	local lines = if string.find(shop, " ", 1, true) then 2 else 1 -- o nome comprido ("ICE CREAM SHOP") desce para a segunda linha
	local title = text(paper, "ShopName", shop, { Position = UDim2.fromOffset(x, if lines == 2 then 6 else 18), Size = UDim2.fromOffset(long, if lines == 2 then 52 else 32), TextWrapped = lines == 2, TextXAlignment = LEFT })
	local _, fill, count = Toy.Tube(paper, { Name = "Progress", Position = UDim2.fromOffset(x + 2, 62), Size = UDim2.fromOffset(long - 6, 36), ZIndex = 3 }, if news.better then C.Gold else C.Action, before .. "/" .. all)
	fill(before / all)
	if news.better then
		Toy.Image(paper, "Star", star(), { AnchorPoint = MIDDLE, Position = UDim2.fromOffset(x + 6, 80), Size = UDim2.fromOffset(40, 40), ScaleType = Enum.ScaleType.Fit, ZIndex = 7 })
	end

	local card: Frame? = nil
	local rest = ((trophy.Index * 31) % 5 - 2) * 1.4 -- o quanto ela fica torta
	local function land()
		if not card then
			return
		end
		(count :: TextLabel).Text = now .. "/" .. all
		fill(now / all, if done and not news.better then C.Buy else nil, 0.18)
		if done then
			title.Text, title.TextColor3 = Locale.T(if news.golden then "ALBUM_SHINY" else "ALBUM_DONE"), C.Action
		end
		if still then
			return
		end
		UISound.Play(if done then "UiEquip" else "UiTab")
		UI.pulse(book, 0.06)
		UI.pulse(count :: TextLabel, 0.3)
		if player:GetAttribute("LowGfx") ~= true then -- o clarão que sai de trás dela
			local flash = UI.create("Frame", { Name = "Flash", AnchorPoint = MIDDLE, Position = slot, Size = UDim2.fromOffset(w, h), Rotation = rest, BackgroundColor3 = WHITE, BackgroundTransparency = 0.05, Skin = false, ZIndex = 5, Parent = paper }, { UI.corner(16) })
			play(flash, 0.26, Enum.EasingStyle.Quad, Enum.EasingDirection.Out, { Size = UDim2.fromOffset(w + 56, h + 56), BackgroundTransparency = 1 })
		end
	end
	-- ela vem de perto da pessoa, torta, e assenta no lugar
	local function drop(seconds: number)
		local sticker = ShelfPanel.Sticker(paper, trophy, news.finish, { AnchorPoint = MIDDLE, Position = slot, Size = UDim2.fromOffset(w, h), Rotation = rest, ZIndex = 6, Plain = true })
		card = sticker
		if seconds > 0 then
			local grow = UI.create("UIScale", { Scale = 2, Parent = sticker })
			sticker.Position, sticker.Rotation = slot + UDim2.fromOffset(-26, 34), rest - 32
			play(sticker, seconds, Enum.EasingStyle.Quad, Enum.EasingDirection.In, { Position = slot, Rotation = rest })
			play(grow, seconds, Enum.EasingStyle.Quad, Enum.EasingDirection.In, { Scale = 1 })
		end
	end
	local function later(seconds: number, fn: () -> ())
		task.delay(seconds, function()
			if screen.Parent then
				fn()
			end
		end)
	end
	if still then
		drop(0)
		land()
	else
		local T = P.Time
		play(book, T * 0.42, Enum.EasingStyle.Back, Enum.EasingDirection.Out, { Position = at })
		later(T * 0.25, function()
			drop(T * 0.45)
		end)
		later(T * 0.7, land)
		later(T + P.Hold, function()
			play(book, P.Out, Enum.EasingStyle.Quad, Enum.EasingDirection.In, { Position = away })
		end)
	end
	later(P.Time + P.Hold + (if still then 0 else P.Out), function()
		screen:Destroy()
	end)
	return screen
end

-- espera a tela ficar livre de cena, fuga e alarme, mostra, e some se um deles começar no meio
local function paste(news: any)
	serial += 1
	local mine, late = serial, os.clock() + P.Late
	task.wait(P.Wait)
	while SceneKit.Busy() do
		if serial ~= mine or os.clock() > late then
			return
		end
		task.wait(CHECK)
	end
	if serial ~= mine then
		return
	end
	local screen = AlbumFX.Paste(news)
	while screen and screen.Parent do
		if SceneKit.Busy() then
			screen:Destroy()
		end
		task.wait(CHECK)
	end
end

---------------------------------------------------------------------
-- A festa da página fechada
---------------------------------------------------------------------

function AlbumFX.Party(news: any): TextButton?
	local page = AlbumRules.Page(news.shop)
	if not (page and host) then
		return nil
	end
	local W = A.Party
	local items, took = ShelfPanel.State()
	local prize: string? = if news.prize and not took[page.ShopId] then news.prize else nil
	local shiny = news.golden == true
	local card = UI.create("TextButton", { Name = "AlbumCall", LayoutOrder = order(), Text = "", AutoButtonColor = false, Selectable = false, Skin = false, BackgroundTransparency = 1, Size = UDim2.fromOffset(W.W, W.H), Parent = host })
	local face = Toy.Card(card, { Name = "Face", Size = UDim2.fromScale(1, 1), ZIndex = 1 }, Color3.fromHex(A.Cover))
	UI.create("Frame", { Name = "Line", Position = UDim2.fromOffset(9, 9), Size = UDim2.new(1, -18, 1, -23), BackgroundTransparency = 1, Skin = false, ZIndex = 1, Parent = face }, { UI.corner(9), UI.border(Color3.fromHex(A.CoverLine), 3) })
	Toy.Title(face, Locale.T(if shiny then "ALBUM_GOLDEN" else "ALBUM_CLOSED"), { Name = "Title", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 14), Size = UDim2.new(1, -60, 0, 46), ZIndex = 5 })

	-- as figurinhas dela em fila, uma por cima da beirada da outra
	local n, w, h = #page.Items, W.Card[1], W.Card[2]
	local room = W.W - 236
	local step = math.min(w + 8, (room - w - 16) / math.max(1, n - 1))
	local from = 26 + (room - (w + step * (n - 1))) / 2
	local row: { GuiObject } = {}
	for i, trophy in page.Items do
		local finish = math.max(items[trophy.Item] or 1, if trophy.Item == news.item then news.finish else 1, if shiny then F.Ouro else 1)
		table.insert(row, ShelfPanel.Sticker(face, trophy, finish, {
			AnchorPoint = MIDDLE, Position = UDim2.fromOffset(from + w / 2 + step * (i - 1), 119 + (if i % 2 == 0 then 3 else -3)), Size = UDim2.fromOffset(w, h), Rotation = if i % 2 == 0 then 4 else -4, ZIndex = 2 + i, Plain = true,
		}))
	end
	-- o que ela rende dali em diante; com o álbum no teto, o total
	text(face, "Percent", "+" .. (if news.up > 0 then news.up else news.percent) .. "%", { AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.fromOffset(24, W.H - 41), Size = UDim2.fromOffset(104, 50), TextColor3 = C.Action, StrokeThickness = 4 })
	text(face, "PercentNote", Locale.T("ALBUM_FOREVER"), { AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.fromOffset(136, W.H - 40), Size = UDim2.fromOffset(room - 118, 32), Font = UI.NumberFont, TextXAlignment = LEFT })

	-- o prêmio, com o PEGAR; sem prêmio (a página que ficou dourada depois), a estrela
	local side = UDim2.fromOffset(W.W - 116, if prize then 106 else 134)
	Toy.Image(face, "Rays", "kit_raios", { AnchorPoint = MIDDLE, Position = side, Size = UDim2.fromOffset(170, 130), ImageTransparency = 0.55, ScaleType = Enum.ScaleType.Fit, ZIndex = 2 })
	local size = if prize then 102 else 128
	local picture = Toy.Image(face, "Prize", if prize then (ShelfPanel.Decoder(prize)) else star(), { AnchorPoint = MIDDLE, Position = side, Size = UDim2.fromOffset(size, size), Rotation = if prize then 6 else 0, ScaleType = Enum.ScaleType.Fit, ZIndex = 4 })
	table.insert(row, picture)

	local gone, asked = false, false
	local function close()
		if not gone then
			gone = true
			UI.popOut(card, Config.UI.Motion.CloseTime)
		end
	end
	if prize then
		local button: TextButton
		button = UI.button({ Name = "Primary", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromOffset(W.W - 116, W.H - 21), Size = UDim2.fromOffset(188, 66), BackgroundColor3 = C.Buy, ZIndex = 6, Parent = face }, Locale.T("ALBUM_TAKE"), function()
			if gone or asked then
				return
			end
			asked = true
			ShelfPanel.Take(page.ShopId, button, function(won)
				asked = false
				if won and card.Parent then
					button.Visible = false
					UI.pulse(picture, 0.3)
					task.delay(0.7, close)
				end
			end)
		end)
	end
	card.Activated:Connect(function() -- fora do PEGAR: abre o álbum naquela página
		if not gone then
			ShelfPanel.Page(nil, page.ShopId)
			close()
		end
	end)
	UI.popIn(card)
	-- as figurinhas e o prêmio pulam em fila. Antes da vez dela, a figurinha fica escondida: com tamanho zero o contorno ainda seria um pontinho
	local still = UI.lessMotion()
	for i, one in row do
		local wait = 0.12 + (i - 1) * Config.UI.Kit.Open.Step
		one.Visible = still
		UI.popIn(one, wait)
		task.delay(wait, function()
			one.Visible = true
		end)
	end
	UISound.Play("LevelUp")
	local gui = card:FindFirstAncestorOfClass("ScreenGui")
	if gui then
		Juice.Confetti(gui, W.Confetti)
	end
	task.delay(W.Life, function()
		while asked do -- o pedido está no servidor
			task.wait(CHECK)
		end
		close()
	end)
	return card
end

-- uma espera só, e só enquanto houver festa na fila. A que demora demais fica para o álbum: o selo do MENU continua chamando
local function pump()
	if waiting or not host then
		return
	end
	waiting = true
	task.spawn(function()
		while #parties > 0 do
			if os.clock() > parties[1].Until then
				table.remove(parties, 1)
			elseif ScreenTurn.Free(host) then
				local news = table.remove(parties, 1).News
				local _, took = ShelfPanel.State()
				if not (news.closed and took[news.shop]) then -- já pegou pelo álbum: a festa foi lá
					local ok, err = pcall(AlbumFX.Party, news)
					if not ok then
						warn("[AlbumFX] a festa falhou:", err)
					end
				end
			end
			task.wait(CHECK)
		end
		waiting = false
	end)
end

function AlbumFX.On(kind: any, data: any)
	local news = if kind == "Delivered" and type(data) == "table" then data.album else nil
	if type(news) ~= "table" or not AlbumRules.Page(news.shop) then
		return
	end
	task.spawn(function()
		local ok, err = pcall(paste, news)
		if not ok then
			warn("[AlbumFX] a figurinha falhou:", err)
		end
	end)
	if news.closed or news.golden then
		table.insert(parties, { News = news, Until = os.clock() + A.Party.Late })
		task.delay(P.Wait + P.Time, pump) -- primeiro ela cola
	end
end

function AlbumFX.Start(deps: { Host: GuiObject, Order: () -> number })
	host, order = deps.Host, deps.Order
	ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Event").OnClientEvent:Connect(AlbumFX.On)
end

return AlbumFX
