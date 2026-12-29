--[[
	DeliveryCard (ModuleScript em StarterPlayer > StarterPlayerScripts)
	A entrega é uma cédula: a nota verde de moldura fina com o ENTREGUE! carimbado no estouro de gibi, o item levado e o dinheiro contando. Embaixo dela, uma
	bandeja escura com os prêmios, cada um na cor dele, pulando um a um; no fim da conta as moedas voam para o dinheiro da pessoa. Some sozinho em
	Config.UI.Delivery.Life s, ou no toque. Fica na coluna dos avisos (abaixo do objetivo e do relógio das lojas), sem cobrir a tela.
	  DeliveryCard.Show(coluna, ordem, dados, escreverDinheiro) - dados = o "Delivered" do servidor { amount, drops, item?, rarity?, trophy? }
	                                                              trophy = o item que foi para a estante (Game/Trophies): a tábua embaixo do cartão
	                                                              revenge = a vingança paga (Game/Revenge): a tábua com o extra e o próximo carimbo
	                                                              rival = o ladrão rival de quem o saco foi tomado (Game/Rivals)
	                                                              arm = a arma rara daquele lugar (Game/RareArms): saiu, ou quantas entregas faltam
	                                                              run, mark = a entrega premiada (Game/Haul): as linhas do HaulTag
	                                                              friends = os UserId dos amigos que estão juntos (Game/Friends): o a mais que veio deles
	  DeliveryCard.HoldForOrbit(segundos?)                      - primeira entrega: o cartão espera a câmera acabar (ela pode demorar tantos segundos para começar)
	Uma entrega nova troca o cartão da anterior (nunca empilha). A espera pela câmera veio do lote do Codex, testada por ele no Studio.
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local ArmRules = require(Shared:WaitForChild("ArmRules"))
local AssetIds = require(Shared:WaitForChild("AssetIds"))
local Config = require(Shared:WaitForChild("Config"))
local FriendRules = require(Shared:WaitForChild("FriendRules"))
local Locale = require(Shared:WaitForChild("Locale"))
local RevengeRules = require(Shared:WaitForChild("RevengeRules"))
local RivalRules = require(Shared:WaitForChild("RivalRules"))
local ShineRules = require(Shared:WaitForChild("ShineRules"))

local HaulTag = require(script.Parent:WaitForChild("HaulTag"))
local FriendPanel = require(script.Parent:WaitForChild("FriendPanel"))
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
		Name = "Prize" .. i, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(left + side / 2, D.HeadH + D.Drop + (side + D.NameH) / 2), Size = UDim2.fromOffset(side, side + D.NameH),
		BackgroundTransparency = 1, ZIndex = 3, Parent = card,
	})
	Toy.Rays(Toy.Card(tile, { Name = "Plate", Size = UDim2.fromOffset(side, side) }, Color3.fromHex(prize.Color or D.PartsColor)), 0.28)
	PanelKit.Sticker(tile, "Icon", prize.Icon, UDim2.fromOffset(side / 2, side / 2 - 5), side + 2, 3)
	UI.label({
		Name = "Count", AnchorPoint = Vector2.new(1, 1), Position = UDim2.fromOffset(side + 4, side + 4), Size = UDim2.fromOffset(side, 34), Text = "x" .. prize.Count,
		Font = UI.TitleFont, StrokeThickness = 3.5, TextXAlignment = Enum.TextXAlignment.Right, ZIndex = 4, Parent = tile,
	})
	local name = text(tile, "Text", UDim2.fromOffset(-gap / 2, side + 4), UDim2.fromOffset(side + gap, D.NameH - 4), { Text = prize.Text, TextColor3 = C.Paper })
	UI.create("UITextSizeConstraint", { MaxTextSize = math.ceil(23 * math.max(1, UI.currentScale())), Parent = name }) -- (o limite é na tela, não no desenho)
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

-- a tábua pregada na bandeja, torta, com um prego em cada ponta; lift = o que já tem embaixo dela
local function board(card: GuiObject, name: string, lift: number, height: number, tilt: number, color: Color3): Frame
	local plank = Toy.Card(card, {
		Name = name, AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, 2 - D.Pad - lift), Size = UDim2.new(1, -D.Pad * 2 - 28, 0, height), Rotation = tilt, Radius = 10, Edge = 3, ZIndex = 4,
	}, color)
	for i = 0, 1 do
		UI.create("Frame", { Name = "Nail" .. i, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(i, 16 - 32 * i, 0.5, -2), Size = UDim2.fromOffset(10, 10), BackgroundColor3 = Color3.fromHex("#8D94A8"), Skin = false, ZIndex = 5, Parent = plank }, { UI.corner(5), UI.border(C.Ink, 1.5) })
	end
	return plank
end

-- o item foi para a estante: o recado escrito à mão
local function addPlank(card: GuiObject, news: any, lift: number)
	local plank = board(card, "Shelf", lift, D.PlankH - 6, -0.8, Color3.fromHex(if news.done then "#FFC53D" else "#E0A766"))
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

-- a vingança paga: a tábua de madeira com o extra, o anel do carimbo e quantas faltam para o próximo; lift = o que já tem embaixo dela
local function addRevenge(card: GuiObject, back: any, lift: number, money: (number) -> string)
	local stamps, count = Config.Revenge.Stamps, tonumber(back.Count) or 1
	local stamp = stamps[RevengeRules.Stamp(count)] or stamps[1]
	local plank = board(card, "Revenge", lift, D.RevengeH - 8, 0.7, Color3.fromHex("#E0A766"))
	local ink = Color3.fromRGB(stamp.Color[1], stamp.Color[2], stamp.Color[3])
	UI.create("Frame", { Name = "Ring", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0, 66, 0.5, 0), Size = UDim2.fromOffset(52, 52), Rotation = -14, BackgroundColor3 = Color3.fromHex("#F6E6C0"), Skin = false, ZIndex = 5, Parent = plank }, {
		UI.corner(26), UI.border(ink, 8), UI.label({ Name = "Tier", Position = UDim2.fromScale(0.12, 0.2), Size = UDim2.fromScale(0.76, 0.6), Text = tostring(count), Font = UI.TitleFont, TextColor3 = C.Ink, StrokeThickness = 0, ZIndex = 6 }),
	})
	text(plank, "Paid", UDim2.fromOffset(106, 5), UDim2.new(1, -140, 0, 42), { Text = Locale.T("REVENGE_PAID", { amount = money(tonumber(back.Extra) or 0) }), Font = UI.TitleFont, TextColor3 = C.Ink, ZIndex = 5 })
	local near = RevengeRules.Next(count)
	local after = if back.New
		then Locale.T("REVENGE_NEW", { stamp = Locale.T("REVENGE_STAMP_" .. stamp.Id) })
		elseif near then Locale.T(if near.Left == 1 then "REVENGE_NEXT_1" else "REVENGE_NEXT", { n = near.Left, stamp = Locale.T("REVENGE_STAMP_" .. near.Id) })
		else ""
	text(plank, "Next", UDim2.fromOffset(106, 47), UDim2.new(1, -140, 0, 28), { Text = after, Font = Enum.Font.PermanentMarker, TextColor3 = C.Ink, ZIndex = 5 })
	if UI.lessMotion() then
		return
	end
	plank.Visible = false
	task.delay(D.Count + 0.3, function()
		if current == card then
			plank.Visible = true
			UI.popIn(plank)
			UISound.Play("UiBuy")
		end
	end)
end

-- a altura da tábua da arma rara: com a arma de base ainda por comprar, uma linha a mais
local function armHeight(news: any): number
	return D.ArmH + (if news.Won and type(news.Buy) == "string" then D.ArmBuyH else 0)
end

-- a arma rara daquele lugar: saiu (o nome dela, na cor da raridade, e o que falta comprar para usá-la) ou o vulto dela e quanto falta para a certeza
local function addArm(card: GuiObject, news: any, def: any)
	local glow = Config.Loot.Glow[def.Rarity]
	local color = Color3.fromRGB(glow[1], glow[2], glow[3])
	local plate = Toy.Card(card, {
		Name = "Arm", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, 2 - D.Pad), Size = UDim2.new(1, -D.Pad * 2 - 28, 0, armHeight(news) - 8), Rotation = 0.6, Edge = 3, ZIndex = 4,
	}, if news.Won then color else Color3.fromHex("#3F3389"))
	local picture = PanelKit.Sticker(plate, "Icon", if news.Won then "rara_" .. ArmRules.Number(def.Id) :: number else "rara_sombra", UDim2.new(0, 34, 0.5, -3), 74, 6, -8)
	local dark = color.R * 0.299 + color.G * 0.587 + color.B * 0.114 < 0.6
	if news.Won then
		text(plate, "Text", UDim2.fromOffset(76, 4), UDim2.new(1, -92, 0, D.ArmH - 16), { Text = Locale.T("ARM_NEW") .. " " .. Locale.T("ARM_" .. def.Id), Font = UI.TitleFont, TextColor3 = if dark then C.White else C.Ink, ZIndex = 5 })
		if type(news.Buy) == "string" then
			text(plate, "Buy", UDim2.fromOffset(76, D.ArmH - 14), UDim2.new(1, -92, 0, D.ArmBuyH), { Text = Locale.T("ARM_BUY", { weapon = Locale.T("WEAPON_" .. news.Buy) }), TextColor3 = if dark then C.White else C.Ink, ZIndex = 5 })
		end
	else
		text(plate, "Text", UDim2.fromOffset(72, 8), UDim2.new(0.5, -72, 1, -20), { Text = Locale.T("ARM_CHANCE"), Font = UI.TitleFont, TextColor3 = color:Lerp(C.White, 0.35), TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 5 })
		local _, fill = Toy.Tube(plate, { Name = "Track", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0.52, 0, 0.5, -2), Size = UDim2.new(0.31, 0, 0, 26), ZIndex = 5 }, color)
		fill((news.Have - 1) / news.Need, color)
		task.delay(D.Count, function()
			if current == card then
				fill(news.Have / news.Need, color, 0.4)
			end
		end)
		text(plate, "Count", UDim2.new(0.85, 0, 0, 7), UDim2.new(0.15, -12, 1, -18), { Text = news.Have .. "/" .. news.Need, Font = UI.TitleFont, ZIndex = 5 })
	end
	if not UI.lessMotion() then
		UI.pulse(picture, 0.2)
	end
end

local function draw(host: GuiObject, order: number, data: any, money: (number) -> string)
	local list = prizes(data.drops)
	local amount = tonumber(data.amount) or 0
	local news = if type(data.trophy) == "table" then data.trophy else nil
	local back = if type(data.revenge) == "table" then data.revenge else nil
	-- a arma rara: saiu, sempre se conta; quanto falta, só quando não há outra tábua no pé do cartão
	local arm = if type(data.arm) == "table" then ArmRules.Def(data.arm.Id) else nil
	if arm and not data.arm.Won and (news or back) then
		arm = nil
	end
	local armH = if arm then armHeight(data.arm) else 0
	local lift = (if news then D.PlankH else 0) + armH
	local rows = HaulTag.Rows(data) -- o dobro do dia, a mão quente e a entrega marcada
	local tiles = if #list > 0 then D.Tile + D.NameH else 0
	local more = tiles + HaulTag.Height(rows) + lift + (if back then D.RevengeH else 0) -- o que vai na bandeja
	local card = UI.create("TextButton", {
		Name = "Delivery",
		LayoutOrder = order,
		Text = "",
		AutoButtonColor = false,
		Selectable = false, -- no controle, não rouba a seleção de quem está jogando; some sozinho
		Skin = false,
		BackgroundTransparency = 1,
		Size = UDim2.fromOffset(D.W, D.HeadH + (if more > 0 then D.Drop + more + D.Pad else 0)),
		Parent = host,
	})
	current = card
	if more > 0 then -- a bandeja: o que veio junto sai de baixo da nota
		Toy.Card(card, { Name = "Tray", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, D.HeadH - 40), Size = UDim2.new(1, -28, 1, 40 - D.HeadH), Radius = 18, ZIndex = 1 }, "Noite")
	end
	local note = Toy.Card(card, { Name = "Note", Size = UDim2.new(1, 0, 0, D.HeadH - 6), Radius = 18, Edge = 5, ZIndex = 2 }, "Dinheiro")
	Toy.Rays(note, 0.16)
	-- a moldura fina e a roseta, como numa cédula
	local pale = Color3.fromHex("#D6FFE0")
	UI.create("Frame", { Name = "Line", Position = UDim2.fromOffset(10, 9), Size = UDim2.new(1, -20, 1, -24), BackgroundTransparency = 1, Skin = false, ZIndex = 2, Parent = note }, { UI.corner(11), UI.create("UIStroke", { Color = pale, Thickness = 2.5, Transparency = 0.45 }) })
	for _, side in { 0.62, 0.84 } do
		UI.create("Frame", {
			Name = "Rose", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(1, -D.HeadH * 0.62, 0.5, -3), Size = UDim2.fromOffset(D.HeadH * side, D.HeadH * side), BackgroundTransparency = 1, Skin = false, ZIndex = 1, Parent = note,
		}, { UI.corner(99), UI.create("UIStroke", { Color = pale, Thickness = 3, Transparency = 0.68 }) })
	end

	-- o estouro passa da beirada do cartão, com a palavra torta em cima
	local shout = UI.create("Frame", {
		Name = "Badge", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(D.BurstW / 2 - 34, D.HeadH / 2 - 8), Size = UDim2.fromOffset(D.BurstW, D.BurstW * 0.55), BackgroundTransparency = 1, ZIndex = 5, Parent = card,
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

	-- o item da vitrine numa etiqueta da cor da raridade (a do dourado e a do arco-íris têm a faixa de cores deles); o saco tomado de um ladrão rival diz de quem
	-- era, na cor dele, com a cara dele; o malote não tem linha de item
	local rival = RivalRules.Find(data.rival)
	local item = type(data.item) == "string" or rival ~= nil
	local left = D.BurstW - 44
	if item then
		local glow = if rival then rival.Color else Config.Loot.Glow[data.rarity] or { 255, 255, 255 }
		local shine = if rival then nil else ShineRules.Of(data.shine)
		local color = if shine then C.White else Color3.fromRGB(glow[1], glow[2], glow[3])
		local long = if rival then 38 else 0 -- "TOMADO DE..." é comprido: a etiqueta entra um pouco por baixo do estouro
		local tag = UI.create("Frame", {
			Name = "Tag", Position = UDim2.fromOffset(left + 10 - long, 14), Size = UDim2.fromOffset(D.W - left - 24 - D.Pad + long, 40), Rotation = 1.2, BackgroundColor3 = color, Skin = if shine then false else { Button = true }, ZIndex = 4, Parent = card,
		}, { UI.corner(12), UI.border(C.Ink, 3) })
		local dark = color.R * 0.299 + color.G * 0.587 + color.B * 0.114 < 0.6
		text(tag, "Item", UDim2.fromOffset(12, 4), UDim2.new(1, -24 - (if rival then D.Face / 2 else 0), 1, -13), { Text = if rival then Locale.T("RIVAL_CARD", { rival = Locale.T("RIVAL_" .. rival.Id) }) else ShineRules.Name(Locale.T, data.item, shine), TextColor3 = if dark then C.White else C.Ink, ZIndex = 3 })
		if shine then
			ShineFX.Band(tag, shine)
		end
		local face = rival and AssetIds["rival_" .. table.find(Config.Rivals.People, rival) :: number]
		if face then
			UI.create("ImageLabel", {
				Name = "Face", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(1, -8, 0, 4), Size = UDim2.fromOffset(D.Face, D.Face), Rotation = 8, BackgroundTransparency = 1, Image = face,
				ScaleType = Enum.ScaleType.Fit, ZIndex = 4, Parent = tag,
			})
		end
	end
	-- com amigo junto: a foto do último que chegou e o a mais que veio disso, na ponta do cartão. O dinheiro cede o lugar
	local friends = if type(data.friends) == "table" then data.friends else {}
	local edge = if #friends > 0 then D.Friend else 0
	if #friends > 0 then
		local x, y = D.W - D.Friend / 2 - 10, if item then 86 else 58
		FriendPanel.Wheel(card, "Friend", UDim2.fromOffset(x, y), D.Friend, 4, friends[#friends])
		UI.label({
			Name = "Bonus", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(x - 4, y + D.Friend / 2 + 4), Size = UDim2.fromOffset(D.Friend + 16, D.FriendH), Text = "+" .. FriendRules.Percent(#friends) .. "%",
			Font = UI.TitleFont, TextColor3 = C.Gain, StrokeThickness = 3.5, ZIndex = 7, Parent = card,
		})
	end
	local value = Toy.Title(card, "", {
		Name = "Amount", Position = UDim2.fromOffset(left, if item then 56 else 26), Size = UDim2.fromOffset(D.W - left - D.Pad - edge - 6, if item then 66 else 76), StrokeThickness = 5, ZIndex = 4,
	})
	UI.countTo(value, 0, amount, D.Count, function(n)
		value.Text = "+$" .. money(n)
	end)
	if amount > 0 then
		task.delay(D.Count, function()
			if current == card then
				UI.pulse(value, 0.14)
				Toy.Coins(value, D.Coins)
			end
		end)
	end
	for i, prize in list do
		addPrize(card, i, #list, prize)
	end
	HaulTag.Draw(card, D.HeadH + D.Drop + tiles, rows, function()
		return current == card
	end)
	if arm then
		addArm(card, data.arm, arm)
	end
	if news then
		addPlank(card, news, armH)
	end
	if back then
		addRevenge(card, back, lift, money)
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

function DeliveryCard.HoldForOrbit(seconds: number?)
	holdUntil = os.clock() + (seconds or D.OrbitGrace)
end

function DeliveryCard.Show(host: GuiObject, order: number, data: any, money: (number) -> string)
	serial += 1
	local ticket = serial
	dismiss()
	host:SetAttribute("Coming", true) -- a vez já é deste: a missão pronta e o baú do bando chegam no mesmo instante e esperam (ScreenTurn)
	-- o aviso de primeira entrega chega logo depois deste; e a volta de câmera pode levar até OrbitGrace s para começar
	local gui = Players.LocalPlayer:WaitForChild("PlayerGui")
	task.wait(D.Settle)
	while ticket == serial and (os.clock() < holdUntil or gui:FindFirstChild("AvenidaCinema")) do
		task.wait()
	end
	if ticket ~= serial then
		return -- chegou outra entrega: a vez agora é dela
	end
	local ok, err = pcall(draw, host, order, data, money)
	host:SetAttribute("Coming", nil)
	if not ok then
		dismiss()
		error(err)
	end
end

return DeliveryCard
