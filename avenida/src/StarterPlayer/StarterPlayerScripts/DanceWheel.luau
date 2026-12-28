--[[
	DanceWheel (ModuleScript em StarterPlayer > StarterPlayerScripts)
	A roda de danças: um guarda-sol visto de cima, com o boneco da própria pessoa dançando em cada rodinha (Doll). Todo mundo tem o VENTILADOR e o VARAL;
	as outras aparecem quando estão à venda, com o preço na quina, e tocar nelas é provar (StoreOffer.Try). No meio, no palco dourado, a do VIP. Quem tem o
	VIP ganha também a pose.
	Abre no ladrilho DANÇAS do MENU ou na tecla H; toca numa e a roda sai da frente. Fecha no X, no Esc, no B do controle, tocando fora e quando outra janela
	abre (PanelKit.Adopt). Só pede: quem confere e avisa os outros é o servidor.
	  DanceWheel.Toggle() / Open() / Close()
	  DanceWheel.Start(playerGui)
	  DanceWheel.Button()  - a tecla (Config.Store.Wheel.Button)
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local OfferRules = require(Shared:WaitForChild("OfferRules"))
local StoreRules = require(Shared:WaitForChild("StoreRules"))
local Doll = require(script.Parent:WaitForChild("Doll"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local Skin = require(script.Parent:WaitForChild("Skin"))
local StoreOffer = require(script.Parent:WaitForChild("StoreOffer"))
local StorePanel = require(script.Parent:WaitForChild("StorePanel"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local UISound = require(script.Parent:WaitForChild("UISound"))

local DanceWheel = {}

local C = UI.Colors
local L = Config.UI.Dance
local S = Config.Store
local COLORS = { "#2FA8FF", "#FF7A1F", "#FFC02E", "#13A7A0", "#4E5BF2", "#1FA85A", "#FF5A4D" } -- nenhuma rosa: rosa é o guarda-sol
local POSE = "VipPose" -- não é uma dança: é a pose com o brilho dourado, de quem tem o VIP

type Slot = { Id: string, Name: string, Clip: string, Mine: boolean, Color: string }

local gui: ScreenGui? = nil
local scrim: TextButton? = nil
local letGo: (() -> ())? = nil -- solta o Esc, o B e a escolha do controle

function DanceWheel.Close()
	local old = scrim
	if old then
		scrim = nil
		if letGo then
			letGo()
			letGo = nil
		end
		UISound.Play("UiClose")
		old:Destroy()
	end
end

local function pick(slot: Slot)
	DanceWheel.Close()
	if slot.Id == POSE then
		StorePanel.Ask(nil, "Pose")
	elseif slot.Mine then
		StorePanel.Ask(nil, "Dance", slot.Id)
	else
		StoreOffer.Try(slot.Id)
	end
end

-- um disco: a cor de baixo aparecendo embaixo (o que dá o volume), o degradê, os raios e o fio claro por dentro. `target` já é redondo
local function dress(target: GuiObject, color: Color3)
	local top, bottom = Skin.Pair(color)
	target.BackgroundColor3 = Skin.Deep(bottom)
	UI.create("Frame", { Name = "Fill", Size = UDim2.new(1, 0, 1, -L.Lip), BackgroundColor3 = C.White, BorderSizePixel = 0, Skin = false, ZIndex = 1, Parent = target }, { UI.corner(999), UI.create("UIGradient", { Color = ColorSequence.new(top, bottom), Rotation = 90 }) })
	UI.corner(999).Parent = Toy.Image(target, "Rays", "kit_raios", { Size = UDim2.new(1, 0, 1, -L.Lip), ImageTransparency = 0.82, ScaleType = Enum.ScaleType.Crop, ZIndex = 2 })
	UI.create("Frame", { Name = "Line", Position = UDim2.fromOffset(7, 7), Size = UDim2.new(1, -14, 1, -14 - L.Lip), BackgroundTransparency = 1, Skin = false, ZIndex = 2, Parent = target }, { UI.corner(999), UI.border(top:Lerp(C.White, 0.45), 2.5) })
end

-- o boneco dançando, que passa da beirada de cima; sem corpo ainda, um desenho no lugar
local function dancer(button: Instance, slot: Slot, side: number)
	local area = UI.create("Frame", { Name = "Area", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -L.NameH * 0.7), Size = UDim2.fromOffset(side * 1.04, side * 0.98), BackgroundTransparency = 1, ZIndex = 4, Parent = button })
	local doll = Doll.New(area, { Clip = slot.Clip, Costume = StorePanel.Own().Outfit, Fill = L.Doll, ZIndex = 5 })
	if doll then
		doll.View.Active = false -- o toque é do botão
	else
		PanelKit.Sticker(area, "Icon", "danca", UDim2.fromScale(0.5, 0.52), side * 0.86, 5)
	end
end

-- a rodinha de uma dança. `room`: a largura do nome (não pode pegar no da vizinha)
local function plate(parent: Instance, slot: Slot, at: UDim2, side: number, room: number, middle: boolean?)
	local button, name = UI.button({
		Name = slot.Id, AnchorPoint = Vector2.new(0.5, 0.5), Position = at, Size = UDim2.fromOffset(side, side), BackgroundColor3 = Color3.fromHex(slot.Color), Skin = false, Radius = 999, ZIndex = 10, Parent = parent, -- na frente da faixa: a cabeça dos bonecos do alto sai por cima dela
	}, slot.Name, function()
		pick(slot)
	end)
	dress(button, Color3.fromHex(slot.Color))
	name.AnchorPoint, name.Position, name.Size, name.ZIndex = Vector2.new(0.5, 1), UDim2.new(0.5, 0, 1, if middle then 2 else 8), UDim2.fromOffset(room, if middle then L.NameH + 6 else L.NameH), 8
	dancer(button, slot, side)
	if not slot.Mine then
		local sold = OfferRules.For(S, slot.Id) -- a plaquinha fica do lado das pernas: o rosto, os braços e o objeto contam qual é a dança
		local tag = Toy.Card(button, { Name = "Price", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0.5, -side * 0.38, 0.5, side * 0.19), Size = UDim2.fromOffset(88, 38), Rotation = -6, Radius = 12, Edge = 3, ZIndex = 8 }, C.Action)
		local price = UI.label({ Name = "Text", Position = UDim2.fromOffset(6, 3), Size = UDim2.new(1, -12, 1, -10), Text = "", Font = UI.TitleFont, TextColor3 = C.Ink, StrokeThickness = 0, ZIndex = 9, Parent = tag })
		price.Text = StorePanel.Price(sold, function()
			if price.Parent then
				price.Text = StorePanel.Price(sold)
			end
		end)
	end
	return button
end

-- o guarda-sol: a borda creme com as lampadinhas (apagadas: só enfeite) e o pano rosa listrado
local function parasol(parent: Instance)
	local size = L.Size - L.HeadH + L.Tuck
	local disc = UI.create("Frame", { Name = "Disc", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromScale(0.5, 1), Size = UDim2.fromOffset(size, size), BackgroundColor3 = Color3.fromHex("#FFF1D2"), Skin = false, ZIndex = 1, Parent = parent }, { UI.corner(999), UI.border(C.Ink, 5) })
	for i = 1, L.Bulbs do
		local turn = i * 2 * math.pi / L.Bulbs
		UI.create("Frame", {
			Name = "Bulb", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0.5, math.cos(turn) * (size - L.Rim) / 2, 0.5, math.sin(turn) * (size - L.Rim) / 2), Size = UDim2.fromOffset(11, 11),
			BackgroundColor3 = if i % 2 == 0 then C.Action else Color3.fromHex(L.Color), Skin = false, ZIndex = 1, Parent = disc,
		}, { UI.corner(99) })
	end
	local top, bottom = Skin.Pair(Color3.fromHex(L.Color))
	local cloth = UI.create("Frame", { Name = "Cloth", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, -2 * L.Rim, 1, -2 * L.Rim), BackgroundColor3 = C.White, Skin = false, ZIndex = 2, Parent = disc }, { UI.corner(999), UI.border(C.Ink, 3), UI.create("UIGradient", { Color = ColorSequence.new(top, bottom), Rotation = 90 }) })
	UI.corner(999).Parent = Toy.Image(cloth, "Rays", "kit_raios", { Size = UDim2.fromScale(1, 1), ImageTransparency = 0.8, ScaleType = Enum.ScaleType.Crop, ZIndex = 1 })
end

-- o cabeçalho pequeno: a mesma faixa das janelas, com o desenho saindo dela, o título e o X
local function head(parent: Instance)
	local B, size = Config.UI.Kit.Band, Config.UI.Kit.Icon.Size
	local top = UI.create("Frame", { Name = "Head", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0), Size = UDim2.fromOffset(L.HeadW, L.HeadH), BackgroundTransparency = 1, ZIndex = 9, Parent = parent })
	Toy.Band(top, { Name = "Band", Size = UDim2.fromScale(1, 1), ZIndex = 1 }, Color3.fromHex(L.Color))
	local middle = (L.HeadH - B.Foot) / 2
	Toy.Title(top, Locale.T("STORE_Dances"), { Name = "Title", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.fromOffset(74, middle), Size = UDim2.new(1, -154, 0, 40), ZIndex = 3 })
	PanelKit.Sticker(top, "Icon", if (AssetIds.mi_dancas or "") ~= "" then "mi_dancas" else "danca", UDim2.fromOffset(24, middle), size, 4, -6)
	UI.cross({ AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(1, -Config.UI.Panel.CloseSize / 2 - 10, 0, middle), ZIndex = 5, Parent = top }, DanceWheel.Close)
end

local function slots(): ({ Slot }, Slot?)
	local own = StorePanel.Own().Own
	local ring: { Slot } = {}
	for i, it in StoreRules.Dances(S, own) do
		table.insert(ring, { Id = it.Id, Name = Locale.T("STORE_" .. it.Id), Clip = "Dance_" .. it.Id, Mine = it.Mine, Color = COLORS[(i - 1) % #COLORS + 1] })
	end
	local vip = S.Wheel.Vip
	local mine = StoreRules.Owns(S, own, vip)
	if mine then
		table.insert(ring, { Id = POSE, Name = Locale.T("DANCE_POSE"), Clip = POSE, Mine = true, Color = S.Vip.Gold })
	end
	local middle: Slot? = nil
	if mine or StoreRules.ForSale(S, OfferRules.For(S, vip)) then
		middle = { Id = vip, Name = Locale.T("STORE_" .. vip), Clip = "Dance_" .. vip, Mine = mine, Color = if mine then S.Vip.Gold else Config.UI.Store.Plates.Vip }
	end
	return ring, middle
end

function DanceWheel.Open()
	local screen = gui
	if not screen or scrim then
		return
	end
	PanelKit.CloseCurrent()
	StoreOffer.Close()
	UISound.Play("UiOpen")
	local shade = UI.create("TextButton", {
		Name = "Wheel", Size = UDim2.fromScale(1, 1), BackgroundColor3 = C.Shadow, BackgroundTransparency = 0.45, AutoButtonColor = false, Text = "", Selectable = false, Parent = screen,
	})
	scrim = shade
	letGo = PanelKit.Adopt("Dance", shade, DanceWheel.Close)
	shade.Activated:Connect(DanceWheel.Close)
	local ring, middle = slots()
	local wheel = UI.create("Frame", { Name = "Ring", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0.5, 0, 0.5, math.floor(Config.UI.Panel.Low * UI.currentScale())), Size = UDim2.fromOffset(L.Size, L.Size), BackgroundTransparency = 1, SelectionGroup = true, Parent = shade })
	UI.autoScale(wheel)
	parasol(wheel)
	head(wheel)
	-- o meio do guarda-sol. A volta começa entre duas danças: em cima fica o cabeçalho, e com duas é uma de cada lado
	local middleY = L.Size - (L.Size - L.HeadH + L.Tuck) / 2
	local crowd = #ring > 6 -- com sete ou oito, as rodinhas encolhem e a volta abre: nenhuma pega na outra
	local side, out = if crowd then L.Small else L.Side, if crowd then L.Wide else L.Radius
	local room = math.min(L.NameW, 2 * out * math.sin(math.pi / math.max(2, #ring)) - (if crowd then 8 else 16))
	local buttons: { TextButton } = {}
	for i, slot in ring do
		local turn = math.rad(-90 + (i - 0.5) * 360 / #ring)
		table.insert(buttons, plate(wheel, slot, UDim2.new(0.5, math.cos(turn) * out, 0, middleY + math.sin(turn) * out + (if crowd then 3 else -8)), side, room))
	end
	-- o palco do meio, com o aro dourado
	local at = UDim2.new(0.5, 0, 0, middleY - 4)
	local gold, amber = Skin.Pair(Color3.fromHex(S.Vip.Gold))
	UI.create("Frame", { Name = "Stage", AnchorPoint = Vector2.new(0.5, 0.5), Position = at, Size = UDim2.fromOffset(L.Mid + 28, L.Mid + 28), BackgroundColor3 = C.White, Skin = false, ZIndex = 3, Parent = wheel }, { UI.corner(999), UI.border(C.Ink, 4), UI.create("UIGradient", { Color = ColorSequence.new(gold, amber), Rotation = 90 }) })
	if middle then
		local stage = plate(wheel, middle, at, L.Mid, L.NameW, true)
		PanelKit.Sticker(stage, "Crown", "vip", UDim2.new(0.5, -L.Mid * 0.36, 0.5, -L.Mid * 0.37), 66, 8, -16)
		table.insert(buttons, stage)
	else -- sem a do VIP à venda: o ladrão dançando, só de enfeite
		PanelKit.Sticker(wheel, "Dancer", "danca", at, L.Mid * 1.15, 4)
	end
	-- no controle, a escolha começa numa dança que a pessoa já tem: um A a mais não abre venda nenhuma
	local first = buttons[1]
	for i, slot in ring do
		if slot.Mine then
			first = buttons[i]
			break
		end
	end
	if UI.lessMotion() then
		if first then
			PanelKit.Choose(first)
		end
	else
		for i, button in buttons do
			button.Visible = false
			task.delay((i - 1) * 0.03, function()
				if button.Parent then
					button.Visible = true
					UI.popIn(button)
					if button == first then
						PanelKit.Choose(button)
					end
				end
			end)
		end
	end
end

function DanceWheel.Toggle()
	if scrim then
		DanceWheel.Close()
	else
		DanceWheel.Open()
	end
end

function DanceWheel.Button(): Enum.KeyCode
	return (Enum.KeyCode :: any)[S.Wheel.Button]
end

function DanceWheel.Start(playerGui: Instance)
	gui = UI.create("ScreenGui", { Name = "AvenidaDance", ResetOnSpawn = false, IgnoreGuiInset = true, DisplayOrder = Config.UI.Panel.DisplayOrder, ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Parent = playerGui })
end

return DanceWheel
