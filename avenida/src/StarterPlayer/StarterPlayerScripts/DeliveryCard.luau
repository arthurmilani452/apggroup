--[[
	DeliveryCard (ModuleScript em StarterPlayer > StarterPlayerScripts)
	A entrega num cartão só: o ENTREGUE! no estouro de gibi, o item levado, o dinheiro contando e os prêmios em quadros na cor de cada um,
	pulando um a um. Some sozinho em Config.UI.Delivery.Life s, ou no toque. Fica na coluna dos avisos (abaixo do objetivo e do relógio das lojas), sem cobrir a tela.
	  DeliveryCard.Show(coluna, ordem, dados, escreverDinheiro) - dados = o "Delivered" do servidor { amount, drops, item?, rarity?, trophy? }
	                                                              trophy = o item que foi para a estante (Game/Trophies): a tábua embaixo do cartão
	  DeliveryCard.HoldForOrbit()                               - primeira entrega: o cartão espera a volta de câmera acabar
	Uma entrega nova troca o cartão da anterior (nunca empilha). A espera pela câmera veio do lote do Codex, testada por ele no Studio.
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds"))
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local ShineRules = require(Shared:WaitForChild("ShineRules"))

local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local ShineFX = require(script.Parent:WaitForChild("ShineFX"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local UISound = require(script.Parent:WaitForChild("UISound"))

local C = UI.Colors
local D = Config.UI.Delivery
local CARD = Config.UI.Panel.Shop.CardColors -- a cor de cada peça, a mesma do Ferro-Velho

local DECODER_ICON = { Comum = "decod_comum", Raro = "decod_raro", Epico = "decod_epico" }
local PISTON_ICON = { Ferro = "pistao_ferro", Aco = "pistao_aco", Blindado = "pistao_blindado" }

local DeliveryCard = {}

local serial = 0
local current: TextButton? = nil
local holdUntil = 0

type Prize = { Text: string, Icon: string, Count: number, Color: string }

-- os prêmios em ordem fixa: decodificadores, pistões, Peças e Plantas
local function prizes(drops: any): { Prize }
	local list: { Prize } = {}
	if type(drops) ~= "table" then
		return list
	end
	local function group(items: any, write: (string, any) -> Prize)
		local ids = {}
		for id in items or {} do
			table.insert(ids, id)
		end
		table.sort(ids)
		for _, id in ids do
			table.insert(list, write(id, items[id]))
		end
	end
	group(drops.Decoders, function(id, count)
		return { Text = Locale.T("HUD_DEC_" .. id), Count = count, Icon = DECODER_ICON[id], Color = CARD[id] }
	end)
	group(drops.Pistons, function(id, count)
		return { Text = Locale.T("HUD_PIS_" .. id), Count = count, Icon = PISTON_ICON[id], Color = CARD[id] }
	end)
	if type(drops.Parts) == "number" and drops.Parts > 0 then
		table.insert(list, { Text = Locale.T("HUD_PARTS"), Count = drops.Parts, Icon = "pecas", Color = D.PartsColor })
	end
	group(drops.Blueprints, function(id)
		return { Text = Locale.T("WEAPON_" .. id), Count = 1, Icon = "planta", Color = CARD[id] }
	end)
	return list
end

local function dismiss()
	if current then
		current:Destroy()
		current = nil
	end
end

local function text(parent: Instance, name: string, position: UDim2, size: UDim2, props: { [string]: any }): TextLabel
	local all: { [string]: any } = {
		Name = name,
		Position = position,
		Size = size,
		Font = UI.NumberFont,
		TextColor3 = C.White,
		TextScaled = true,
		BackgroundTransparency = 1,
		Parent = parent,
	}
	for key, value in props do
		all[key] = value
	end
	return UI.create("TextLabel", all)
end

-- um prêmio: o quadro na cor da peça, o desenho, quantos vieram e o nome embaixo
local function addPrize(card: Instance, i: number, total: number, prize: Prize)
	local gap = D.Gap
	local side = math.min(D.Tile, (D.W - D.Pad * 2 - (total - 1) * gap) // total) -- com muitos prêmios os quadros encolhem para caber na linha
	local left = (D.W - total * side - (total - 1) * gap) / 2 + (i - 1) * (side + gap)
	local tile = UI.create("Frame", {
		Name = "Prize" .. i, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(left + side / 2, D.HeadH + (side + D.NameH) / 2), Size = UDim2.fromOffset(side, side + D.NameH),
		BackgroundTransparency = 1, Parent = card,
	})
	PanelKit.Plate(tile, "Plate", Color3.fromHex(prize.Color or D.PartsColor), { Size = UDim2.fromOffset(side, side), Radius = 14 })
	PanelKit.Sticker(tile, "Icon", prize.Icon, UDim2.fromOffset(side / 2, side / 2 - 4), side + 4, 3)
	UI.label({
		Name = "Count", AnchorPoint = Vector2.new(1, 1), Position = UDim2.fromOffset(side + 4, side + 4), Size = UDim2.fromOffset(side, 34), Text = "x" .. prize.Count,
		Font = UI.TitleFont, StrokeThickness = 3, TextXAlignment = Enum.TextXAlignment.Right, ZIndex = 4, Parent = tile,
	})
	local name = text(tile, "Text", UDim2.fromOffset(-gap / 2, side + 4), UDim2.fromOffset(side + gap, D.NameH - 4), { Text = prize.Text, TextColor3 = C.Ink })
	UI.create("UITextSizeConstraint", { MaxTextSize = 23, Parent = name })
	if UI.lessMotion() then
		return
	end
	tile.Visible = false
	task.delay(D.Count + (i - 1) * D.Step, function()
		if current ~= card then
			return
		end
		tile.Visible = true
		UI.popIn(tile)
		UISound.Play("UiTab")
	end)
end

-- o item foi para a estante: a tábua pregada no pé do cartão, com o recado escrito à mão
local function addPlank(card: GuiObject, news: any)
	local plank = UI.create("Frame", {
		Name = "Shelf", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -D.Pad - 2), Size = UDim2.new(1, -D.Pad * 2 - 16, 0, D.PlankH - 6), Rotation = -0.8, BackgroundColor3 = Color3.fromHex(if news.done then "#FFC53D" else "#E0A766"),
		Skin = false, ZIndex = 4, Parent = card,
	}, { UI.corner(8), UI.border(C.Ink, 3) })
	for i = 0, 1 do
		UI.create("Frame", { Name = "Nail" .. i, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(i, 16 - 32 * i, 0.5, 0), Size = UDim2.fromOffset(9, 9), BackgroundColor3 = Color3.fromHex("#8D94A8"), Skin = false, ZIndex = 5, Parent = plank }, { UI.corner(5), UI.border(C.Ink, 1.5) })
	end
	local key = if news.full then "SHELF_FULL" elseif news.done then "SHELF_DONE" elseif news.better then "SHELF_BETTER" else "SHELF_NEW"
	text(plank, "Text", UDim2.fromOffset(30, 3), UDim2.new(1, -60, 1, -6), {
		Text = Locale.T(key, { have = news.have, all = news.all, prize = PanelKit.Money(tonumber(news.prize) or 0) }), Font = Enum.Font.PermanentMarker, TextColor3 = C.Ink, ZIndex = 5,
	})
	if UI.lessMotion() then
		return
	end
	plank.Visible = false
	task.delay(D.Count, function()
		if current == card then
			plank.Visible = true
			UI.popIn(plank)
			UISound.Play(if news.done then "UiBuy" else "UiTab")
		end
	end)
end

local function draw(host: GuiObject, order: number, data: any, money: (number) -> string)
	local list = prizes(data.drops)
	local amount = tonumber(data.amount) or 0
	local news = if type(data.trophy) == "table" then data.trophy else nil
	local card = UI.create("TextButton", {
		Name = "Delivery",
		LayoutOrder = order,
		Text = "",
		AutoButtonColor = false,
		Selectable = false, -- no controle, não rouba a seleção de quem está jogando; some sozinho
		Skin = false,
		Size = UDim2.fromOffset(D.W, (if #list > 0 then D.HeadH + D.Tile + D.NameH + D.Pad else D.HeadH) + (if news then D.PlankH else 0)),
		Parent = host,
	})
	Toy.Plate(card, C.Buy, 0.72)
	current = card
	if AssetIds.kit_pontos then -- a retícula sobe do chão, como nos painéis
		UI.create("ImageLabel", {
			Name = "Halftone", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -13), Size = UDim2.new(1, -26, 0, 100), BackgroundTransparency = 1, Image = AssetIds.kit_pontos,
			ImageColor3 = Color3.fromHex("#D9F5DF"), ImageTransparency = 0.2, ScaleType = Enum.ScaleType.Tile, TileSize = UDim2.fromOffset(40, 110), Parent = card,
		}, { UI.corner(20) })
	end

	-- o estouro passa da beirada do cartão, com a palavra torta em cima
	local shout = UI.create("Frame", {
		Name = "Badge", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(D.BurstW / 2 - 34, D.HeadH / 2 - 8), Size = UDim2.fromOffset(D.BurstW, D.BurstW * 0.55), BackgroundTransparency = 1, ZIndex = 3, Parent = card,
	})
	if AssetIds.kit_estouro then
		UI.create("ImageLabel", {
			Name = "Burst", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(1, 1), Rotation = 3, BackgroundTransparency = 1,
			Image = AssetIds.kit_estouro, ScaleType = Enum.ScaleType.Fit, ZIndex = 3, Parent = shout,
		})
	end
	UI.label({
		Name = "Title", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.66, 0.36), Rotation = -5, Text = Locale.T("DELIVERY_TITLE"),
		Font = UI.TitleFont, StrokeThickness = 4, ZIndex = 4, Parent = shout,
	})

	-- o item da vitrine numa etiqueta da cor da raridade (a do dourado e a do arco-íris têm a faixa de cores deles); o malote não tem linha de item
	local item = type(data.item) == "string"
	local left = D.BurstW - 44
	if item then
		local glow = Config.Loot.Glow[data.rarity] or { 255, 255, 255 }
		local shine = ShineRules.Of(data.shine)
		local color = if shine then C.White else Color3.fromRGB(glow[1], glow[2], glow[3])
		local tag = UI.create("Frame", {
			Name = "Tag", Position = UDim2.fromOffset(left + 14, 16), Size = UDim2.fromOffset(D.W - left - 14 - D.Pad, 40), Rotation = 1.2, BackgroundColor3 = color, Skin = if shine then false else { Button = true }, ZIndex = 2, Parent = card,
		}, { UI.corner(12), UI.border(C.Ink, 3) })
		local dark = color.R * 0.299 + color.G * 0.587 + color.B * 0.114 < 0.6
		text(tag, "Item", UDim2.fromOffset(12, 4), UDim2.new(1, -24, 1, -13), { Text = ShineRules.Name(Locale.T, data.item, shine), TextColor3 = if dark then C.White else C.Ink, ZIndex = 3 })
		if shine then
			ShineFX.Band(tag, shine)
		end
	end
	local value = UI.label({
		Name = "Amount", Position = UDim2.fromOffset(left, if item then 60 else 34), Size = UDim2.fromOffset(D.W - left - D.Pad, if item then 70 else 78), Text = "",
		Font = UI.TitleFont, TextColor3 = C.Gain, StrokeThickness = 4, ZIndex = 3, Parent = card,
	})
	UI.countTo(value, 0, amount, D.Count, function(n)
		value.Text = "+$" .. money(n)
	end)
	if amount > 0 then
		task.delay(D.Count, UI.pulse, value, 0.14)
	end
	for i, prize in list do
		addPrize(card, i, #list, prize)
	end
	if news then
		addPlank(card, news)
	end
	UI.popIn(card)
	UI.popIn(shout)
	UISound.Play("UiOpen")

	local function close()
		if current == card then
			current = nil
			UI.popOut(card, Config.UI.Motion.CloseTime)
		end
	end
	card.Activated:Connect(close)
	task.delay(D.Life, close)
end

function DeliveryCard.HoldForOrbit()
	holdUntil = os.clock() + D.OrbitGrace
end

function DeliveryCard.Show(host: GuiObject, order: number, data: any, money: (number) -> string)
	serial += 1
	local ticket = serial
	dismiss()
	-- o aviso de primeira entrega chega logo depois deste; e a volta de câmera pode levar até OrbitGrace s para começar
	local gui = Players.LocalPlayer:WaitForChild("PlayerGui")
	task.wait(D.Settle)
	while ticket == serial and (os.clock() < holdUntil or gui:FindFirstChild("AvenidaCinema")) do
		task.wait()
	end
	if ticket ~= serial then
		return
	end
	local ok, err = pcall(draw, host, order, data, money)
	if not ok then
		dismiss()
		error(err)
	end
end

return DeliveryCard
