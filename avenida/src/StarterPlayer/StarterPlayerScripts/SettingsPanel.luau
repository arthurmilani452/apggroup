--[[
	SettingsPanel (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Painel pequeno de Ajustes (abre pelo botão do HUD), no mesmo molde dos outros painéis (PanelKit.Shell). Cinco linhas com uma chave que desliza: ligada,
	a linha acende na cor dela; desligada, apaga; e a engrenagem da faixa gira um dente. Cada uma liga e desliga uma coisa só na tela do jogador,
	lembrada na sessão por um atributo do jogador:
	  - "Gráficos leves" (atributo LowGfx; o FX, os Highlights e o ZoneLight leem esse atributo, e o ModelCull tira da tela os
	    modelos 3D longe da câmera), desligado no começo. Num aparelho que engasga o AutoGfx o liga sozinho; a chave daqui manda mais, e a
	    escolha fica guardada para a próxima visita;
	  - "Som de fundo" (atributo AmbienceOff; o Ambience lê: o som de cada lugar some e volta em Config.Ambience.Fade s), ligado no
	    começo. Os efeitos (FX.Sound, o Boing do trampolim) não mudam.
	  - "Setas do caminho" (atributo RouteOff; o RouteGuide lê: o cartão da rota e o marco continuam), ligado no começo;
	  - "Menos movimento" segue o sistema até a escolha do jogador;
	  - "Convites de bando" (SettingsPanel.Invites, do GangPanel): quem guarda essa é o servidor, junto com o save. Sem a quadrilha a linha não aparece.
	Embaixo das chaves, o botão que abre o painel de Opinião (SettingsPanel.OnFeedback).
	  • SettingsPanel.Open()
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local Skin = require(script.Parent:WaitForChild("Skin"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local SettingsPanel = {}
SettingsPanel.OnFeedback = nil :: (() -> ())?
SettingsPanel.Invites = nil :: { IsOn: () -> boolean, Toggle: () -> () }?

local C = UI.Colors
local S = Config.UI.Settings
local player = Players.LocalPlayer

local SLIDE = TweenInfo.new(Config.UI.Motion.ReleaseTime, Enum.EasingStyle.Back, Enum.EasingDirection.Out)

local OUT = Color3.fromRGB(150, 158, 196) -- o desenho da linha apagada
local gear: GuiObject? = nil -- a engrenagem da faixa
local angle = 0

local function turn(on: boolean)
	if gear and gear.Parent and not UI.lessMotion() then
		angle += if on then S.Turn else -S.Turn
		TweenService:Create(gear, TweenInfo.new(0.4, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Rotation = angle }):Play()
	end
end

-- uma linha: o desenho, o título, a explicação e a chave (acesa e na direita quando isOn()); o clique chama toggle e repinta.
-- watch = o atributo do jogador que também muda por fora (o sistema, o AutoGfx): a chave acompanha
local function addRow(body: Instance, index: number, image: string, color: Color3, titleKey: string, descKey: string, isOn: () -> boolean, toggle: () -> (), watch: string?): Frame
	local row = Toy.Card(body, { Name = titleKey, LayoutOrder = index, Size = UDim2.new(1, 0, 0, S.RowH), ZIndex = 3 }, color)
	Toy.Dots(row, S.RowH - 12, 0.1)
	local icon = PanelKit.Sticker(row, "Icon", image, UDim2.new(0, 20 + S.Icon / 2, 0.5, -3), S.Icon, 5, -6)
	local left = S.Icon + 42
	local function text(y: number, h: UDim, props: { [string]: any }): TextLabel
		props.Position, props.Size = UDim2.fromOffset(left, y), UDim2.new(UDim.new(1, -(left + S.SwitchW + 34)), h)
		props.TextXAlignment, props.ZIndex, props.Parent = Enum.TextXAlignment.Left, 4, row
		return UI.label(props)
	end
	text(9, UDim.new(0, 34), { Text = UI.upper(Locale.T(titleKey)), Font = UI.TitleFont, StrokeThickness = 4 })
	text(45, UDim.new(1, -52), { Text = Locale.T(descKey), TextScaled = false, TextSize = 23, TextWrapped = true, Font = UI.NumberFont, TextColor3 = C.Paper, StrokeThickness = 2.5, TextYAlignment = Enum.TextYAlignment.Top })
	local button, state
	local knob: Frame
	local function paint(slide: boolean)
		local on = isOn()
		local edge = S.SwitchH / 2
		local place = UDim2.new(if on then 1 else 0, if on then -edge else edge, 0.5, 0)
		Skin.Tone(row, if on then color else "Noite")
		icon.ImageColor3 = if on then C.White else OUT
		button.BackgroundColor3 = if on then C.Buy else C.Ink
		state.Text = Locale.T(if on then "SETTINGS_ON" else "SETTINGS_OFF")
		state.TextColor3 = if on then C.White else OUT
		state.Position = UDim2.new(0, if on then 12 else S.SwitchH - 2, 0.5, 0)
		if slide and not UI.lessMotion() then
			TweenService:Create(knob, SLIDE, { Position = place }):Play()
		else
			knob.Position = place
		end
	end
	button, state = UI.button({
		Name = "Switch",
		AnchorPoint = Vector2.new(1, 0.5),
		Position = UDim2.new(1, -16, 0.5, -3),
		Size = UDim2.fromOffset(S.SwitchW, S.SwitchH),
		Skin = false,
		Radius = 99,
		ZIndex = 4,
		Parent = row,
	}, "", function()
		toggle()
		turn(isOn())
		paint(true)
	end)
	button.Lid:Destroy()
	button.AutoButtonColor = false
	-- o trilho é fundo: a sombra em cima
	UI.create("UIGradient", { Rotation = 90, Color = ColorSequence.new({ ColorSequenceKeypoint.new(0, Color3.fromRGB(170, 170, 170)), ColorSequenceKeypoint.new(0.35, C.White), ColorSequenceKeypoint.new(1, C.White) }), Parent = button })
	state.AnchorPoint, state.Size = Vector2.new(0, 0.5), UDim2.fromOffset(S.SwitchW - S.SwitchH - 10, 30)
	knob = UI.create("Frame", {
		Name = "Knob", AnchorPoint = Vector2.new(0.5, 0.5), Size = UDim2.fromOffset(S.SwitchH - 8, S.SwitchH - 8), BackgroundColor3 = C.White, Skin = false, ZIndex = 5, Parent = button,
	}, { UI.corner(99), UI.border(C.Ink, 4), UI.create("UIGradient", { Rotation = 90, Color = ColorSequence.new(Color3.fromHex("#FFFBEE"), Color3.fromHex("#E9D9B4")) }) })
	for i = -1, 1 do -- as ranhuras do dedo
		UI.create("Frame", { Name = "Grip", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0.5, i * 8, 0.5, 0), Size = UDim2.fromOffset(4, 18), BackgroundColor3 = Color3.fromHex("#BFA878"), Skin = false, ZIndex = 6, Parent = knob }, { UI.corner(99) })
	end
	paint(false)
	if watch then
		local changed = player:GetAttributeChangedSignal(watch):Connect(function()
			paint(false)
		end)
		row.Destroying:Once(function()
			changed:Disconnect()
		end)
	end
	return row
end

function SettingsPanel.Open()
	local invites = SettingsPanel.Invites
	local count = if invites then 5 else 4
	local shell = PanelKit.Shell({
		Name = "Settings",
		Width = S.W,
		Height = S.H - (5 - count) * (S.RowH + S.RowGap),
		TallHeight = S.H + count * (S.RowTall - S.RowH) - (5 - count) * (S.RowH + S.RowGap),
		Title = Locale.T("SETTINGS_TITLE"),
		HeaderColor = C.Blue,
	})
	local body = shell.Body
	gear, angle = shell.Panel:FindFirstChild("Icon") :: GuiObject?, Config.UI.Kit.Icon.Tilt
	local lines: { GuiObject } = {}
	lines[1] = addRow(body, 1, "imagem", C.Teal, "SETTINGS_LOWGFX", "SETTINGS_LOWGFX_DESC", function()
		return player:GetAttribute("LowGfx") == true
	end, function()
		player:SetAttribute("LowGfx", player:GetAttribute("LowGfx") ~= true)
	end, "LowGfx")
	-- som de fundo: ligado é o padrão (sem o atributo); o botão grava AmbienceOff
	lines[2] = addRow(body, 2, "som", C.Purple, "SETTINGS_AMBIENCE", "SETTINGS_AMBIENCE_DESC", function()
		return player:GetAttribute("AmbienceOff") ~= true
	end, function()
		player:SetAttribute("AmbienceOff", player:GetAttribute("AmbienceOff") ~= true)
	end)
	lines[3] = addRow(body, 3, "setas", C.Orange, "SETTINGS_ROUTE", "SETTINGS_ROUTE_DESC", function()
		return player:GetAttribute("RouteOff") ~= true
	end, function()
		player:SetAttribute("RouteOff", player:GetAttribute("RouteOff") ~= true)
	end)
	lines[4] = addRow(body, 4, "calma", C.Blue, "SETTINGS_MOTION", "SETTINGS_MOTION_DESC", UI.lessMotion, function()
		player:SetAttribute("LessMotionManual", true)
		player:SetAttribute("LessMotion", not UI.lessMotion())
	end, "LessMotion")
	if invites then
		lines[5] = addRow(body, 5, "amigos", C.Red, "SETTINGS_GANG", "SETTINGS_GANG_DESC", invites.IsOn, invites.Toggle)
	end
	local ask, words = UI.button({
		Name = "Feedback", AnchorPoint = Vector2.new(0, 1), Position = UDim2.fromScale(0, 1), Size = UDim2.new(1, 0, 0, S.ButtonH), BackgroundColor3 = C.Purple, ZIndex = 3, Parent = body,
	}, UI.upper(Locale.T("HUD_FEEDBACK")), function()
		if SettingsPanel.OnFeedback then
			SettingsPanel.OnFeedback()
		end
	end)
	words.ZIndex = 4
	PanelKit.Sticker(ask, "Icon", "opiniao", UDim2.new(0, 56, 0.5, -6), S.ButtonH + 22, 5, -6)
	local function place()
		local high = if shell.Panel.Size.X.Offset < S.NarrowW then S.RowTall else S.RowH
		for i, row in lines do
			row.Position, row.Size = UDim2.fromOffset(0, (i - 1) * (high + S.RowGap)), UDim2.new(1, 0, 0, high)
		end
	end
	place()
	shell.Fitted.Event:Connect(place)
	local cards = table.clone(lines)
	table.insert(cards, ask)
	UI.queue(cards)
end

return SettingsPanel
