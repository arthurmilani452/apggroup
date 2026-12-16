--[[
	SettingsPanel (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Painel pequeno de Ajustes (abre pelo botão do HUD), no mesmo molde dos outros painéis (PanelKit.Shell).
	Por enquanto só "Gráficos baixos": liga e desliga, só na tela do jogador, lembrado na sessão pelo atributo
	LowGfx do jogador (o FX, os Highlights e o ZoneLight leem esse atributo).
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

function SettingsPanel.Open()
	local shell = PanelKit.Shell({
		Name = "Settings",
		Width = S.W,
		Height = S.H,
		Title = Locale.T("SETTINGS_TITLE"),
		HeaderColor = C.Blue,
	})
	local body = shell.Body
	local row = UI.create("Frame", {
		Size = UDim2.new(1, 0, 0, S.RowH),
		BackgroundColor3 = C.Row,
		ZIndex = 3,
		Parent = body,
	}, { UI.corner(12), UI.border(C.Dark, 2) })
	UI.label({
		Position = UDim2.fromOffset(12, 6),
		Size = UDim2.new(1, -(S.ButtonW + 36), 0, 30),
		Text = Locale.T("SETTINGS_LOWGFX"),
		TextXAlignment = Enum.TextXAlignment.Left,
		ZIndex = 4,
		Parent = row,
	})
	UI.label({
		Position = UDim2.fromOffset(12, 38),
		Size = UDim2.new(1, -(S.ButtonW + 36), 0, S.RowH - 46),
		Text = Locale.T("SETTINGS_LOWGFX_DESC"),
		TextColor3 = C.TextSoft,
		TextXAlignment = Enum.TextXAlignment.Left,
		StrokeThickness = 1,
		ZIndex = 4,
		Parent = row,
	})
	local button: TextButton
	local text: TextLabel
	local function paint()
		local on = player:GetAttribute("LowGfx") == true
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
		player:SetAttribute("LowGfx", player:GetAttribute("LowGfx") ~= true)
		paint()
	end)
	paint()
end

return SettingsPanel
