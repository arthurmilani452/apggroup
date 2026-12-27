--[[
	SettingsPanel (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Painel pequeno de Ajustes (abre pelo botão do HUD), no mesmo molde dos outros painéis (PanelKit.Shell). Cinco linhas com uma chave
	que desliza, cada uma liga e desliga uma coisa só na tela do jogador, lembrada na sessão por um atributo do jogador:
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
local UI = require(script.Parent:WaitForChild("UIKit"))

local SettingsPanel = {}
SettingsPanel.OnFeedback = nil :: (() -> ())?
SettingsPanel.Invites = nil :: { IsOn: () -> boolean, Toggle: () -> () }?

local C = UI.Colors
local S = Config.UI.Settings
local player = Players.LocalPlayer

local SLIDE = TweenInfo.new(Config.UI.Motion.ReleaseTime, Enum.EasingStyle.Back, Enum.EasingDirection.Out)

-- uma linha: o desenho no quadro colorido, título, explicação e a chave (verde e na direita quando isOn()); o clique chama toggle e repinta.
-- watch = o atributo do jogador que também muda por fora (o sistema, o AutoGfx): a chave acompanha
local function addRow(body: Instance, index: number, image: string, color: Color3, titleKey: string, descKey: string, isOn: () -> boolean, toggle: () -> (), watch: string?)
	local row = UI.create("Frame", {
		Name = titleKey,
		Position = UDim2.fromOffset(0, (index - 1) * (S.RowH + S.RowGap)),
		Size = UDim2.new(1, 0, 0, S.RowH),
		BackgroundColor3 = C.Paper,
		ZIndex = 3,
		Parent = body,
	}, { UI.corner(16), UI.border(C.Ink, 3) })
	PanelKit.Plate(row, "Plate", color, { Position = UDim2.fromOffset(12, (S.RowH - S.Icon) / 2), Size = UDim2.fromOffset(S.Icon, S.Icon), Radius = 14, ZIndex = 4 })
	PanelKit.Sticker(row, "Icon", image, UDim2.fromOffset(12 + S.Icon / 2, S.RowH / 2 - 2), S.Icon + 6, 5, -4)
	local left = S.Icon + 28
	local function text(y: number, h: number, props: { [string]: any })
		props.Position, props.Size = UDim2.fromOffset(left, y), UDim2.new(1, -(left + S.SwitchW + 32), 0, h)
		props.TextXAlignment, props.ZIndex, props.Parent = Enum.TextXAlignment.Left, 4, row
		UI.label(props)
	end
	text(8, 30, { Text = UI.upper(Locale.T(titleKey)), Font = UI.TitleFont, TextColor3 = C.Ink, StrokeThickness = 0 })
	text(41, S.RowH - 43, {
		Text = Locale.T(descKey), TextWrapped = true, TextScaled = false, TextSize = 22, Font = UI.NumberFont, TextColor3 = Color3.fromHex("#6A6190"),
		TextYAlignment = Enum.TextYAlignment.Top, StrokeThickness = 0,
	})
	local button, state
	local knob: Frame
	local function paint(slide: boolean)
		local on = isOn()
		local edge = S.SwitchH / 2
		local place = UDim2.new(if on then 1 else 0, if on then -edge else edge, 0.5, 0)
		button.BackgroundColor3 = if on then C.Buy else C.Gray
		state.Text = Locale.T(if on then "SETTINGS_ON" else "SETTINGS_OFF")
		state.TextColor3 = C.White
		state.Position = UDim2.new(0, if on then 10 else S.SwitchH, 0, 11)
		if slide and not UI.lessMotion() then
			TweenService:Create(knob, SLIDE, { Position = place }):Play()
		else
			knob.Position = place
		end
	end
	button, state = UI.button({
		Name = "Switch",
		AnchorPoint = Vector2.new(1, 0.5),
		Position = UDim2.new(1, -16, 0.5, 0),
		Size = UDim2.fromOffset(S.SwitchW, S.SwitchH),
		Skin = "card",
		Radius = 18,
		ZIndex = 4,
		Parent = row,
	}, "", function()
		toggle()
		paint(true)
	end)
	button.Lid:Destroy()
	state.Size = UDim2.fromOffset(S.SwitchW - S.SwitchH - 10, S.SwitchH - 22)
	knob = UI.create("Frame", {
		Name = "Knob", AnchorPoint = Vector2.new(0.5, 0.5), Size = UDim2.fromOffset(S.SwitchH - 10, S.SwitchH - 10), BackgroundColor3 = C.Paper, ZIndex = 5, Parent = button,
	}, { UI.corner(13), UI.border(C.Ink, 2) })
	paint(false)
	if watch then
		local changed = player:GetAttributeChangedSignal(watch):Connect(function()
			paint(false)
		end)
		row.Destroying:Once(function()
			changed:Disconnect()
		end)
	end
end

function SettingsPanel.Open()
	local shell = PanelKit.Shell({
		Name = "Settings",
		Width = S.W,
		Height = S.H,
		Title = Locale.T("SETTINGS_TITLE"),
		HeaderColor = C.Blue,
	})
	local body = shell.Body
	addRow(body, 1, "imagem", C.Teal, "SETTINGS_LOWGFX", "SETTINGS_LOWGFX_DESC", function()
		return player:GetAttribute("LowGfx") == true
	end, function()
		player:SetAttribute("LowGfx", player:GetAttribute("LowGfx") ~= true)
	end, "LowGfx")
	-- som de fundo: ligado é o padrão (sem o atributo); o botão grava AmbienceOff
	addRow(body, 2, "som", C.Purple, "SETTINGS_AMBIENCE", "SETTINGS_AMBIENCE_DESC", function()
		return player:GetAttribute("AmbienceOff") ~= true
	end, function()
		player:SetAttribute("AmbienceOff", player:GetAttribute("AmbienceOff") ~= true)
	end)
	addRow(body, 3, "setas", C.Orange, "SETTINGS_ROUTE", "SETTINGS_ROUTE_DESC", function()
		return player:GetAttribute("RouteOff") ~= true
	end, function()
		player:SetAttribute("RouteOff", player:GetAttribute("RouteOff") ~= true)
	end)
	addRow(body, 4, "calma", C.Blue, "SETTINGS_MOTION", "SETTINGS_MOTION_DESC", UI.lessMotion, function()
		player:SetAttribute("LessMotionManual", true)
		player:SetAttribute("LessMotion", not UI.lessMotion())
	end, "LessMotion")
	local rows = 4
	local invites = SettingsPanel.Invites
	if invites then
		rows += 1
		addRow(body, rows, "amigos", C.Red, "SETTINGS_GANG", "SETTINGS_GANG_DESC", invites.IsOn, invites.Toggle)
	end
	local ask, words = UI.button({
		Name = "Feedback", Position = UDim2.fromOffset(0, rows * (S.RowH + S.RowGap)), Size = UDim2.new(1, 0, 0, S.ButtonH), BackgroundColor3 = C.Purple, ZIndex = 3, Parent = body,
	}, UI.upper(Locale.T("HUD_FEEDBACK")), function()
		if SettingsPanel.OnFeedback then
			SettingsPanel.OnFeedback()
		end
	end)
	words.ZIndex = 4
	PanelKit.Sticker(ask, "Icon", "opiniao", UDim2.new(0, 46, 0.5, -4), S.ButtonH + 10, 5, -6)
end

return SettingsPanel
