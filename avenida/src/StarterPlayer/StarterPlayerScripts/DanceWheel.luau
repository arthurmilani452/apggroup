--[[
	DanceWheel (ModuleScript em StarterPlayer > StarterPlayerScripts)
	A roda de danças: o boneco da própria pessoa dançando em cada plaquinha (Doll). Todo mundo tem o VENTILADOR e o VARAL; as outras aparecem
	quando estão à venda, com o preço na quina, e tocar nelas é provar (StoreOffer.Try). No meio, a do VIP. Quem tem o VIP ganha também a pose.
	Abre no botão DANÇA do canto ou na tecla H; toca numa e a roda sai da frente. Só pede: quem confere e avisa os outros é o servidor.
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
local COLORS = { "#2FA8FF", "#FF7A1F", "#E0457B", "#13A7A0", "#8A4BFF", "#1FA85A", "#FF4F7B" }
local POSE = "VipPose" -- não é uma dança: é a pose com o brilho dourado, de quem tem o VIP

type Slot = { Id: string, Name: string, Clip: string, Mine: boolean, Color: string }

local gui: ScreenGui? = nil
local scrim: TextButton? = nil

function DanceWheel.Close()
	local old = scrim
	if old then
		scrim = nil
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

local function plate(parent: Instance, slot: Slot, at: Vector2, w: number, h: number, tilt: number)
	local color = Color3.fromHex(slot.Color)
	local button, name = UI.button({
		Name = slot.Id, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0.5, at.X, 0.5, at.Y), Size = UDim2.fromOffset(w, h), Rotation = tilt, BackgroundColor3 = color, Skin = false, Radius = 18, ZIndex = 3, Parent = parent,
	}, slot.Name, function()
		pick(slot)
	end)
	Skin.When(function()
		if button.Parent then
			button.BackgroundTransparency = 1;
			(button:FindFirstChildOfClass("UIStroke") :: UIStroke).Enabled = false
			Toy.Shadow(button, 0.6, 7)
			Toy.Slice(button, "Art", "cartela", { ZIndex = 3 }, 0.46, color)
		end
	end)
	name.AnchorPoint, name.Position, name.Size, name.ZIndex = Vector2.new(0.5, 1), UDim2.new(0.5, 0, 1, -8), UDim2.new(1, -18, 0, 27), 8
	-- o boneco passa um pouco da beirada de cima
	local area = UI.create("Frame", { Name = "Area", Position = UDim2.fromOffset(4, -14), Size = UDim2.new(1, -8, 1, -18), BackgroundTransparency = 1, ZIndex = 4, Parent = button })
	local doll = Doll.New(area, { Clip = slot.Clip, Costume = StorePanel.Own().Outfit, Fill = L.Doll, ZIndex = 5 })
	if doll then
		doll.View.Active = false -- o toque é do botão
	else
		UI.create("ImageLabel", { Name = "Icon", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.7, 0.7), BackgroundTransparency = 1, Image = AssetIds.festa or "", ScaleType = Enum.ScaleType.Fit, ZIndex = 5, Parent = area })
	end
	if not slot.Mine then
		local sold = OfferRules.For(S, slot.Id)
		local tag = UI.create("Frame", { Name = "Price", AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, 8, 0, -6), Size = UDim2.fromOffset(82, 32), BackgroundColor3 = C.Action, Skin = false, Rotation = 6, ZIndex = 8, Parent = button }, { UI.corner(11), UI.border(C.Ink, 3) })
		local price = UI.label({ Name = "Text", Position = UDim2.fromOffset(6, 3), Size = UDim2.new(1, -12, 1, -6), Text = "", Font = UI.TitleFont, TextColor3 = C.Ink, StrokeThickness = 0, ZIndex = 9, Parent = tag })
		price.Text = StorePanel.Price(sold, function()
			if price.Parent then
				price.Text = StorePanel.Price(sold)
			end
		end)
	end
	return button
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
	shade.Activated:Connect(DanceWheel.Close)
	local ring, middle = slots()
	local wheel = UI.create("Frame", { Name = "Ring", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.52), Size = UDim2.fromOffset(L.Size, L.Size), BackgroundTransparency = 1, Parent = shade })
	UI.autoScale(wheel)
	local first = if #ring == 2 then 180 else -90 -- duas: uma de cada lado
	-- com sete ou oito, a roda abre um pouco e as plaquinhas encolhem: nenhuma pega na outra
	local k = if #ring > 6 then 0.86 else 1
	local buttons: { TextButton } = {}
	for i, slot in ring do
		local turn = math.rad(first + (i - 1) * 360 / #ring)
		local out = L.Radius * (if #ring > 6 then 1.06 else 1)
		table.insert(buttons, plate(wheel, slot, Vector2.new(math.cos(turn), math.sin(turn)) * out, L.W * k, L.H * k, if i % 2 == 0 then 1.6 else -1.6))
	end
	if middle then
		table.insert(buttons, plate(wheel, middle, Vector2.zero, L.Mid, L.Mid, 0))
	end
	if not UI.lessMotion() then
		for i, button in buttons do
			button.Visible = false
			task.delay((i - 1) * 0.03, function()
				if button.Parent then
					button.Visible = true
					UI.popIn(button)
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
