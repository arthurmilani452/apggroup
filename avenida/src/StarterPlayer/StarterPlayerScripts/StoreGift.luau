--[[
	StoreGift (ModuleScript em StarterPlayer > StarterPlayerScripts): alguém deu um item da LOJA para esta pessoa (o aviso "StoreGift" do servidor; o presente já é dela).
	A cena é curta e no alto, sem tapar o jogo nem segurar o dedo: a caixa chega na coluna dos avisos com a foto e o nome de quem deu, dá dois pulinhos e abre; sai o
	desenho do que veio, com o nome, e papel picado. Tocar nela fecha. Espera a vez (ScreenTurn): nada por cima de uma fuga, uma cena, uma janela ou outro cartão grande.
	  StoreGift.Start({ Host = a coluna dos avisos, Order = o próximo lugar nela })
	  StoreGift.Show({ Id, Name, Key, Amount? })   põe na fila (Id e Name = quem deu; Key = o item do Config.Store; Amount = o dinheiro)
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local Bits = require(script.Parent:WaitForChild("PanelBits"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local ScreenTurn = require(script.Parent:WaitForChild("ScreenTurn"))
local StorePanel = require(script.Parent:WaitForChild("StorePanel"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local UISound = require(script.Parent:WaitForChild("UISound"))

local StoreGift = {}

local C = UI.Colors
local S = Config.Store
local W, H, ART = 470, 140, 124
local CLOSED, STAY, CHECK = 1, 5, 0.5 -- (s) a caixa fechada; aberta na tela; de quanto em quanto tempo olha se é a vez
local LEFT = Enum.TextXAlignment.Left

local host: GuiObject? = nil
local order: () -> number = function()
	return 0
end
local line: { any } = {}
local working = false

local function show(gift: any)
	local card = UI.create("TextButton", { Name = "StoreGift", LayoutOrder = order(), Text = "", AutoButtonColor = false, Selectable = false, Skin = false, BackgroundTransparency = 1, Size = UDim2.fromOffset(W, H), Parent = host })
	local plate = Toy.Card(card, { Name = "Plate", Size = UDim2.fromScale(1, 1), Radius = 22, Edge = 5, ZIndex = 1 }, Config.UI.Store.Tones[gift.Key] or "Evento")
	Toy.Rays(plate, 0.28)
	local x = ART + 22
	PanelKit.Face(card, gift.Id, UDim2.fromOffset(x, 16), 40, 4, 12)
	UI.label({ Name = "From", Position = UDim2.fromOffset(x + 50, 20), Size = UDim2.fromOffset(W - x - 66, 31), Text = Locale.T("GIFT_FROM", { name = gift.Name }), TextXAlignment = LEFT, StrokeThickness = 3, ZIndex = 4, Parent = card })
	Bits.Tag(card, "Tag", Locale.T("GIFT_TAG"), "Perigo", UDim2.fromOffset(74, 4), 36, 6, -5)
	local name = UI.label({ Name = "Item", Position = UDim2.fromOffset(x, 60), Size = UDim2.fromOffset(W - x - 16, 38), Text = Locale.T("STORE_" .. gift.Key), Font = UI.TitleFont, TextXAlignment = LEFT, StrokeThickness = 4, Visible = false, ZIndex = 4, Parent = card })
	local gives = UI.label({
		Name = "Gives", Position = UDim2.fromOffset(x, 98), Size = UDim2.fromOffset(W - x - 16, 27), TextXAlignment = LEFT, StrokeThickness = 3, Visible = false, ZIndex = 4, Parent = card, TextColor3 = C.Action,
		Text = if gift.Amount then "+" .. PanelKit.Money(gift.Amount) else StorePanel.Term(gift.Key),
	})
	local center = UDim2.new(0, ART / 2 + 8, 0.5, -5)
	local box = PanelKit.Sticker(card, "Box", "presente", center, ART, 5, -6)
	local gone = false
	card.Activated:Connect(function()
		gone = true
	end)
	UI.popIn(card)
	UISound.Play("UiOpen")
	local still = UI.lessMotion()
	if not still then -- dois pulinhos, e abre
		TweenService:Create(box, TweenInfo.new(CLOSED / 4, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, 1, true), { Rotation = 9, Position = center - UDim2.fromOffset(0, 7) }):Play()
		task.wait(CLOSED)
	end
	if gone or not card.Parent then
		card:Destroy()
		return
	end
	box:Destroy()
	local art = PanelKit.Sticker(card, "Art", StorePanel.Icon(gift.Key), center, ART, 5, -5)
	name.Visible, gives.Visible = true, true
	if not still then
		UI.queue({ art, name, gives }, 0)
	end
	UISound.Play("UiBuy")
	local gui = card:FindFirstAncestorOfClass("ScreenGui")
	if gui then
		Juice.Confetti(gui, 45)
	end
	local from = os.clock()
	while not gone and card.Parent and os.clock() - from < STAY do
		task.wait(0.1)
	end
	if card.Parent then
		UI.popOut(card, Config.UI.Motion.CloseTime)
		task.wait(Config.UI.Motion.CloseTime)
	end
end

local function work()
	while #line > 0 do
		if ScreenTurn.Free(host) then
			show(table.remove(line, 1))
		end
		task.wait(CHECK)
	end
end

function StoreGift.Show(gift: any)
	if not host or type(gift) ~= "table" or type(gift.Key) ~= "string" or not S.Items[gift.Key] or type(gift.Id) ~= "number" or type(gift.Name) ~= "string" then
		return
	end
	table.insert(line, gift)
	if not working then
		working = true
		task.spawn(function()
			local ok, err = pcall(work)
			working = false
			if not ok then
				table.clear(line)
				warn("[StoreGift] " .. tostring(err))
			end
		end)
	end
end

function StoreGift.Start(opts: { Host: GuiObject, Order: () -> number })
	host, order = opts.Host, opts.Order
	local events = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Event") :: RemoteEvent
	events.OnClientEvent:Connect(function(kind: any, data: any)
		if kind == "StoreGift" then
			StoreGift.Show(data)
		end
	end)
end

return StoreGift
