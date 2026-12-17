--[[
	Hud (ModuleScript em StarterPlayer > StarterPlayerScripts)
	A tela fixa do jogo (layout do Figma): carteira com renda e barra de fôlego no canto de cima à esquerda,
	botão Base logo abaixo, e na direita os contadores (decodificadores e Peças).
	  Hud.Mount(screenGui)  - cria tudo (chamar uma vez; o ScreenGui deve ter IgnoreGuiInset = true)
	  Hud.Update(snapshot)  - recebe o State do servidor
	  Hud.OnBase            - função chamada ao tocar em Base (a Tarefa 14 liga o painel da base)
	  Hud.OnSettings        - função chamada ao tocar em Ajustes (painel de gráficos baixos)
	  Hud.OnFeedback        - função chamada ao tocar em Opinião (painel de estrelas e texto)
	  Hud.BaseRect()        - posição e tamanho do botão Base na tela (a seta do tutorial aponta para ele)
	O fôlego lê os atributos Stamina/MaxStamina do personagem ao vivo (não passa pelo State).
	Textos pelo Locale; ícones por AssetIds[nome] (sem ID, mostra um rótulo curto de texto).
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds"))
local Config = require(Shared:WaitForChild("Config"))
local Format = require(Shared:WaitForChild("Format"))
local Locale = require(Shared:WaitForChild("Locale"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local Hud = {}
Hud.OnBase = nil :: (() -> ())?
Hud.OnSettings = nil :: (() -> ())?
Hud.OnFeedback = nil :: (() -> ())?

local C = UI.Colors
local L = Config.UI.Hud
local COUNTERS = { "Comum", "Raro", "Epico", "Parts" } -- ordem dos contadores da direita
-- ícone de cada contador: nome do arquivo em avenida/art/icons (chave de AssetIds)
local COUNTER_ICON = { Comum = "decod_comum", Raro = "decod_raro", Epico = "decod_epico", Parts = "pecas" }

local walletLabel: TextLabel? = nil
local incomeLabel: TextLabel? = nil
local staminaFill: Frame? = nil
local staminaLabel: TextLabel? = nil
local counterLabels: { [string]: TextLabel } = {}
local baseButton: GuiObject? = nil
local lastWallet: number? = nil
local characterConns: { RBXScriptConnection } = {}

local function money(n: number): string
	local sep = if Locale.Language() == "pt" then "." else ","
	return "$" .. Format.Number(n, 0, sep)
end

local function chip(props: { [string]: any }): Frame
	props.BackgroundColor3 = props.BackgroundColor3 or C.Panel
	return UI.create("Frame", props, { UI.corner(10), UI.border(C.Dark, 3) })
end

---------------------------------------------------------------------
-- Fôlego (ao vivo, pelos atributos do personagem)
---------------------------------------------------------------------

local function refreshStamina(character: Model)
	local fill, text = staminaFill, staminaLabel
	if not fill or not text then
		return
	end
	local max = tonumber(character:GetAttribute("MaxStamina")) or 0
	local value = tonumber(character:GetAttribute("Stamina")) or 0
	local ratio = if max > 0 then math.clamp(value / max, 0, 1) else 0
	fill.Size = UDim2.fromScale(ratio, 1)
	if character:GetAttribute("Knocked") == true then
		fill.BackgroundColor3 = C.Gray
		text.Text = Locale.T("HUD_DIZZY")
	else
		fill.BackgroundColor3 = if ratio < 0.25 then C.Red elseif ratio < 0.5 then C.Orange else C.Green
		text.Text = Locale.T("HUD_STAMINA") .. " " .. math.floor(value) .. "/" .. math.floor(max)
	end
end

local function bindCharacter(character: Model)
	for _, c in characterConns do
		c:Disconnect()
	end
	table.clear(characterConns)
	local function refresh()
		refreshStamina(character)
	end
	for _, name in { "Stamina", "MaxStamina", "Knocked" } do
		table.insert(characterConns, character:GetAttributeChangedSignal(name):Connect(refresh))
	end
	refresh()
end

---------------------------------------------------------------------
-- Montagem
---------------------------------------------------------------------

local function buildLeft(root: Instance)
	local column = UI.create("Frame", {
		Name = "Left",
		BackgroundTransparency = 1,
		Position = UDim2.fromOffset(L.Margin, UI.TOP_INSET + L.Margin),
		Size = UDim2.fromOffset(L.ChipW, L.WalletH + L.IncomeH + L.StaminaH + L.BaseH + L.FeedbackH + L.Gap * 4),
		Parent = root,
	})
	UI.autoScale(column)

	-- carteira + renda
	local wallet = chip({
		Name = "Wallet",
		Size = UDim2.fromOffset(L.ChipW, L.WalletH + L.IncomeH),
		Parent = column,
	})
	UI.icon({
		Name = "Icon",
		Size = UDim2.fromOffset(L.IconSize, L.IconSize),
		Position = UDim2.fromOffset(10, 8),
		TextColor3 = C.Gold,
		Parent = wallet,
	}, AssetIds.Wallet, Locale.T("HUD_ICON_Wallet"))
	walletLabel = UI.label({
		Name = "Amount",
		Size = UDim2.new(1, -(L.IconSize + 28), 0, L.WalletH - 14),
		Position = UDim2.fromOffset(L.IconSize + 18, 6),
		Text = money(0),
		TextColor3 = C.Gold,
		TextXAlignment = Enum.TextXAlignment.Left,
		Parent = wallet,
	})
	incomeLabel = UI.label({
		Name = "Income",
		Size = UDim2.new(1, -20, 0, L.IncomeH - 4),
		Position = UDim2.fromOffset(12, L.WalletH - 6),
		Text = Locale.T("HUD_INCOME", { amount = 0 }),
		TextColor3 = C.TextSoft,
		StrokeThickness = 1.5,
		TextXAlignment = Enum.TextXAlignment.Left,
		Parent = wallet,
	})

	-- fôlego: o CanvasGroup com UICorner corta a barra de dentro nas pontas redondas
	local back = UI.create("Frame", {
		Name = "Stamina",
		Position = UDim2.fromOffset(0, L.WalletH + L.IncomeH + L.Gap),
		Size = UDim2.fromOffset(L.ChipW, L.StaminaH),
		BackgroundColor3 = C.Shadow,
		Parent = column,
	}, { UI.corner(L.StaminaH // 2), UI.border(C.Dark, 3) })
	local group = UI.create("CanvasGroup", {
		Name = "Clip",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Parent = back,
	}, { UI.corner(L.StaminaH // 2) })
	staminaFill = UI.create("Frame", {
		Name = "Fill",
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = C.Green,
		BorderSizePixel = 0,
		Parent = group,
	})
	staminaLabel = UI.label({
		Name = "Text",
		Size = UDim2.new(1, -16, 1, -6),
		Position = UDim2.fromOffset(8, 3),
		Text = Locale.T("HUD_STAMINA"),
		StrokeThickness = 1.5,
		ZIndex = 2,
		Parent = back,
	})

	-- botão Base (a Tarefa 14 abre o painel)
	baseButton = UI.iconButton({
		Name = "Base",
		Position = UDim2.fromOffset(0, L.WalletH + L.IncomeH + L.StaminaH + L.Gap * 2),
		Size = UDim2.fromOffset(L.BaseW, L.BaseH),
		BackgroundColor3 = C.Blue,
		Parent = column,
	}, AssetIds.Base, Locale.T("HUD_ICON_Base"), Locale.T("HUD_BASE"), function()
		if Hud.OnBase then
			Hud.OnBase()
		end
	end)

	-- botão Ajustes, ao lado do Base (gráficos baixos)
	UI.iconButton({
		Name = "Settings",
		Position = UDim2.fromOffset(L.BaseW + L.Gap, L.WalletH + L.IncomeH + L.StaminaH + L.Gap * 2),
		Size = UDim2.fromOffset(L.ChipW - L.BaseW - L.Gap, L.BaseH),
		BackgroundColor3 = C.Gray,
		Parent = column,
	}, AssetIds.Settings, Locale.T("HUD_ICON_Settings"), Locale.T("HUD_SETTINGS"), function()
		if Hud.OnSettings then
			Hud.OnSettings()
		end
	end)

	-- botão Opinião, uma faixa embaixo (estrelas e texto para o time)
	UI.button({
		Name = "Feedback",
		Position = UDim2.fromOffset(0, L.WalletH + L.IncomeH + L.StaminaH + L.BaseH + L.Gap * 3),
		Size = UDim2.fromOffset(L.ChipW, L.FeedbackH),
		BackgroundColor3 = C.Purple,
		Parent = column,
	}, Locale.T("HUD_FEEDBACK"), function()
		if Hud.OnFeedback then
			Hud.OnFeedback()
		end
	end)
end

local function buildRight(root: Instance)
	local height = #COUNTERS * (L.CounterH + L.Gap) - L.Gap
	local column = UI.create("Frame", {
		Name = "Right",
		AnchorPoint = Vector2.new(1, 0),
		BackgroundTransparency = 1,
		Position = UDim2.new(1, -L.Margin, 0, UI.TOP_INSET + L.Margin),
		Size = UDim2.fromOffset(L.CounterW, height),
		Parent = root,
	})
	UI.autoScale(column)
	UI.create("UIListLayout", {
		Padding = UDim.new(0, L.Gap),
		SortOrder = Enum.SortOrder.LayoutOrder,
		Parent = column,
	})
	for i, name in COUNTERS do
		local row = chip({
			Name = name,
			LayoutOrder = i,
			Size = UDim2.fromOffset(L.CounterW, L.CounterH),
			Parent = column,
		})
		local isParts = name == "Parts"
		local icon = UI.icon({
			Name = "Icon",
			Size = UDim2.fromOffset(L.IconSize, L.IconSize),
			Position = UDim2.fromOffset(6, (L.CounterH - L.IconSize) // 2),
			TextColor3 = if isParts then C.Teal else C.Purple,
			Parent = row,
		}, AssetIds[COUNTER_ICON[name]], Locale.T("HUD_ICON_" .. name))
		UI.create("UIAspectRatioConstraint", { AspectRatio = 1, Parent = icon })
		UI.label({
			Name = "Name",
			Size = UDim2.new(1, -(L.IconSize + 80), 1, -16),
			Position = UDim2.fromOffset(L.IconSize + 12, 8),
			Text = Locale.T(if isParts then "HUD_PARTS" else "HUD_DEC_" .. name),
			StrokeThickness = 1.5,
			TextXAlignment = Enum.TextXAlignment.Left,
			Parent = row,
		})
		counterLabels[name] = UI.label({
			Name = "Count",
			AnchorPoint = Vector2.new(1, 0),
			Size = UDim2.new(0, 64, 1, -12),
			Position = UDim2.new(1, -8, 0, 6),
			Text = "0",
			TextColor3 = C.Gold,
			TextXAlignment = Enum.TextXAlignment.Right,
			Parent = row,
		})
	end
end

-- (AbsolutePosition, AbsoluteSize) do botão Base, ou nil se o HUD ainda não existe / está escondido
function Hud.BaseRect(): (Vector2?, Vector2?)
	local button = baseButton
	if button and button.Parent and button.Visible then
		return button.AbsolutePosition, button.AbsoluteSize
	end
	return nil, nil
end

function Hud.Mount(screenGui: ScreenGui)
	buildLeft(screenGui)
	buildRight(screenGui)

	local player = Players.LocalPlayer
	if player.Character then
		bindCharacter(player.Character)
	end
	player.CharacterAdded:Connect(bindCharacter)
end

---------------------------------------------------------------------
-- Atualização pelo State
---------------------------------------------------------------------

function Hud.Update(snapshot: { [string]: any })
	if type(snapshot) ~= "table" then
		return
	end
	local wallet = tonumber(snapshot.Wallet)
	if wallet and walletLabel then
		walletLabel.Text = money(wallet)
		if lastWallet and wallet > lastWallet then
			UI.pulse(walletLabel, 0.1)
		end
		lastWallet = wallet
	end
	local income = tonumber(snapshot.Income)
	if income and incomeLabel then
		incomeLabel.Text = Locale.T("HUD_INCOME", { amount = Format.Number(income, 0, if Locale.Language() == "pt" then "." else ",") })
	end
	local decoders = snapshot.Decoders
	for _, name in COUNTERS do
		local label = counterLabels[name]
		if label then
			local count = if name == "Parts" then snapshot.Parts elseif type(decoders) == "table" then decoders[name] else nil
			label.Text = Format.Short(tonumber(count) or 0)
		end
	end
end

return Hud
