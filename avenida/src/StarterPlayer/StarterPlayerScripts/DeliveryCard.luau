--[[
	DeliveryCard (ModuleScript em StarterPlayer > StarterPlayerScripts)
	A entrega num cartão só: ENTREGUE!, o item levado, o dinheiro contando e os prêmios virando um a um. Some sozinho em
	Config.UI.Delivery.Life s, ou no toque. Fica na coluna dos avisos (abaixo do objetivo e do relógio das lojas), sem cobrir a tela.
	  DeliveryCard.Show(coluna, ordem, dados, escreverDinheiro) - dados = o "Delivered" do servidor { amount, drops, item?, rarity? }
	  DeliveryCard.HoldForOrbit()                               - primeira entrega: o cartão espera a volta de câmera acabar
	Uma entrega nova troca o cartão da anterior (nunca empilha). A espera pela câmera veio do lote do Codex, testada por ele no Studio.
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds"))
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))

local UI = require(script.Parent:WaitForChild("UIKit"))
local UISound = require(script.Parent:WaitForChild("UISound"))

local C = UI.Colors
local D = Config.UI.Delivery
local LEFT, RIGHT = Enum.TextXAlignment.Left, Enum.TextXAlignment.Right

local DECODER_ICON = { Comum = "decod_comum", Raro = "decod_raro", Epico = "decod_epico" }
local PISTON_ICON = { Ferro = "pistao_ferro", Aco = "pistao_aco", Blindado = "pistao_blindado" }

local DeliveryCard = {}

local serial = 0
local current: TextButton? = nil
local holdUntil = 0

type Prize = { Text: string, Icon: string }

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
		return { Text = Locale.T("DROP_Decoder", { name = Locale.T("HUD_DEC_" .. id), count = count }), Icon = DECODER_ICON[id] }
	end)
	group(drops.Pistons, function(id, count)
		return { Text = Locale.T("DROP_Piston", { name = Locale.T("HUD_PIS_" .. id), count = count }), Icon = PISTON_ICON[id] }
	end)
	if type(drops.Parts) == "number" and drops.Parts > 0 then
		table.insert(list, { Text = Locale.T("DROP_Parts", { count = drops.Parts }), Icon = "pecas" })
	end
	group(drops.Blueprints, function(id)
		return { Text = Locale.T("DROP_Blueprint", { name = Locale.T("WEAPON_" .. id) }), Icon = "planta" }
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

local function addPrize(card: Instance, i: number, total: number, prize: Prize)
	local column = (i - 1) % 2
	local alone = i == total and column == 0 -- o último sem par ocupa a linha inteira
	local y = D.HeadH + math.floor((i - 1) / 2) * (D.RowH + D.Gap)
	local wide = (D.W - D.Pad * 2 - D.Gap) / 2
	local size = UDim2.fromOffset(if alone then D.W - D.Pad * 2 else wide, D.RowH)
	local row = UI.create("Frame", {
		Name = "Prize" .. i,
		-- vira a partir do meio da linha
		AnchorPoint = Vector2.new(0, 0.5),
		Position = UDim2.fromOffset(D.Pad + column * (wide + D.Gap), y + D.RowH / 2),
		Size = size,
		BackgroundColor3 = C.NightRow,
		ClipsDescendants = true,
		Parent = card,
	}, { UI.corner(10) })
	UI.icon({
		Name = "Icon",
		Position = UDim2.fromOffset(6, 5),
		Size = UDim2.fromOffset(D.RowH - 10, D.RowH - 10),
		Parent = row,
	}, AssetIds[prize.Icon], "+")
	local left = D.RowH + 4
	local label = text(row, "Text", UDim2.fromOffset(left, (D.RowH - 28) / 2), UDim2.new(1, -left - 8, 0, 28), { Text = prize.Text, TextXAlignment = LEFT })
	UI.create("UITextSizeConstraint", { MaxTextSize = 24, Parent = label })
	if UI.lessMotion() then
		return
	end
	row.Visible = false
	task.delay(D.Count + (i - 1) * D.Step, function()
		if current ~= card then
			return
		end
		row.Visible = true
		row.Size = UDim2.new(size.X, UDim.new(0, 2))
		TweenService:Create(row, TweenInfo.new(D.Step, Enum.EasingStyle.Back), { Size = size }):Play()
		UISound.Play("UiTab")
	end)
end

local function draw(host: GuiObject, order: number, data: any, money: (number) -> string)
	local list = prizes(data.drops)
	local amount = tonumber(data.amount) or 0
	local lines = math.ceil(#list / 2)
	local height = D.HeadH + (if lines > 0 then lines * (D.RowH + D.Gap) - D.Gap + D.Pad else 0)
	local card = UI.create("TextButton", {
		Name = "Delivery",
		LayoutOrder = order,
		Text = "",
		AutoButtonColor = false,
		Selectable = false, -- no controle, não rouba a seleção de quem está jogando; some sozinho
		BackgroundColor3 = C.Night,
		Size = UDim2.fromOffset(D.W, height),
		Parent = host,
	}, { UI.corner(18), UI.border(C.Ink, 5) })
	current = card

	local badge = UI.create("Frame", {
		Name = "Badge",
		Position = UDim2.fromOffset(D.Pad, 16),
		Size = UDim2.fromOffset(228, 60),
		Rotation = -3,
		BackgroundColor3 = C.Action,
		Skin = { Button = true },
		Parent = card,
	}, { UI.corner(12), UI.border(C.Ink, 3) })
	text(badge, "Title", UDim2.fromOffset(10, 5), UDim2.new(1, -20, 1, -10), { Text = Locale.T("DELIVERY_TITLE"), Font = UI.TitleFont, TextColor3 = C.Ink })

	-- o item da vitrine, na cor da raridade; o malote não tem linha de item
	local item = type(data.item) == "string"
	if item then
		local glow = Config.Loot.Glow[data.rarity]
		text(card, "Item", UDim2.fromOffset(256, 12), UDim2.fromOffset(D.W - 256 - D.Pad - 4, 26), {
			Text = Locale.T("ITEM_" .. data.item),
			TextColor3 = if glow then Color3.fromRGB(glow[1], glow[2], glow[3]):Lerp(C.White, 0.35) else C.White,
			TextXAlignment = RIGHT,
		})
	end
	local value = text(card, "Amount", UDim2.fromOffset(256, if item then 38 else 20), UDim2.fromOffset(D.W - 256 - D.Pad - 4, if item then 46 else 54), {
		TextColor3 = C.Gain,
		TextXAlignment = RIGHT,
	})
	UI.countTo(value, 0, amount, D.Count, function(n)
		value.Text = "+$" .. money(n)
	end)
	for i, prize in list do
		addPrize(card, i, #list, prize)
	end
	UI.popIn(card)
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
