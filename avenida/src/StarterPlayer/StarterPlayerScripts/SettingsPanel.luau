--[[
	SettingsPanel (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Painel pequeno de Ajustes (abre pelo botão do HUD), no mesmo molde dos outros painéis (PanelKit.Shell). Três linhas, cada uma liga
	e desliga uma coisa só na tela do jogador, lembrada na sessão por um atributo do jogador:
	  - "Gráficos baixos" (atributo LowGfx; o FX, os Highlights e o ZoneLight leem esse atributo, e o ModelCull tira da tela os
	    modelos 3D longe da câmera), desligado no começo;
	  - "Som de fundo" (atributo AmbienceOff; o Ambience lê: o som de cada lugar some e volta em Config.Ambience.Fade s), ligado no
	    começo. Os efeitos (FX.Sound, o Boing do trampolim) não mudam.
	  - "Menos movimento" segue o sistema até a escolha do jogador.
	  • SettingsPanel.Open()
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local SettingsPanel = {}

local C = UI.Colors
local S = Config.UI.Settings
local player = Players.LocalPlayer

-- uma linha: título, explicação e o botão LIGADO/DESLIGADO (verde quando isOn()); o clique chama toggle e repinta
local function addRow(body: Instance, index: number, titleKey: string, descKey: string, isOn: () -> boolean, toggle: () -> ())
	local row = UI.create("Frame", {
		Name = titleKey,
		Position = UDim2.fromOffset(0, (index - 1) * (S.RowH + S.RowGap)),
		Size = UDim2.new(1, 0, 0, S.RowH),
		BackgroundColor3 = C.Row,
		ZIndex = 3,
		Parent = body,
	}, { UI.corner(12), UI.border(C.Dark, 2) })
	UI.label({
		Position = UDim2.fromOffset(12, 6),
		Size = UDim2.new(1, -(S.ButtonW + 36), 0, 30),
		Text = Locale.T(titleKey),
		TextXAlignment = Enum.TextXAlignment.Left,
		ZIndex = 4,
		Parent = row,
	})
	UI.label({
		Position = UDim2.fromOffset(12, 38),
		Size = UDim2.new(1, -(S.ButtonW + 36), 0, S.RowH - 46),
		Text = Locale.T(descKey),
		TextWrapped = true,
		TextScaled = false,
		TextSize = 23,
		TextColor3 = C.TextSoft,
		TextXAlignment = Enum.TextXAlignment.Left,
		StrokeThickness = 1,
		ZIndex = 4,
		Parent = row,
	})
	local button: TextButton
	local text: TextLabel
	local function paint()
		local on = isOn()
		button.BackgroundColor3 = if on then C.Green else C.Gray
		text.Text = Locale.T(if on then "SETTINGS_ON" else "SETTINGS_OFF")
	end
	button, text = UI.button({
		AnchorPoint = Vector2.new(1, 0.5),
		Position = UDim2.new(1, -12, 0.5, 0),
		Size = UDim2.fromOffset(S.ButtonW, S.ButtonH),
		ZIndex = 4,
		Parent = row,
	}, "", function()
		toggle()
		paint()
	end)
	paint()
	if titleKey == "SETTINGS_MOTION" then
		local changed = player:GetAttributeChangedSignal("LessMotion"):Connect(paint)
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
	addRow(body, 1, "SETTINGS_LOWGFX", "SETTINGS_LOWGFX_DESC", function()
		return player:GetAttribute("LowGfx") == true
	end, function()
		player:SetAttribute("LowGfx", player:GetAttribute("LowGfx") ~= true)
	end)
	-- som de fundo: ligado é o padrão (sem o atributo); o botão grava AmbienceOff
	addRow(body, 2, "SETTINGS_AMBIENCE", "SETTINGS_AMBIENCE_DESC", function()
		return player:GetAttribute("AmbienceOff") ~= true
	end, function()
		player:SetAttribute("AmbienceOff", player:GetAttribute("AmbienceOff") ~= true)
	end)
	addRow(body, 3, "SETTINGS_MOTION", "SETTINGS_MOTION_DESC", UI.lessMotion, function()
		player:SetAttribute("LessMotionManual", true)
		player:SetAttribute("LessMotion", not UI.lessMotion())
	end)
end

return SettingsPanel
