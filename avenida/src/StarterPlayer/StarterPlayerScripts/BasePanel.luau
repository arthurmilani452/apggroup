--[[
	BasePanel (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Painel "MINHA BASE" (Figma, Tela 3): cofre/renda/segurança em cima e 5 linhas de melhoria
	(Casa, Cercado, Farm, Esteira, Fôlego), cada uma com nível, o que o próximo nível dá, preço e botão.
	A linha Esteira (parte D, no lugar da antiga Velocidade) mostra o tier da esteira (1 a 5) e compra o próximo.
	  BasePanel.Open(snapshot)   - só abre com o personagem dentro do próprio terreno; senão avisa GO_HOME
	  BasePanel.Update(snapshot) - chamado a cada State: recalcula textos, preços e botões
	  BasePanel.Close()
	Fecha sozinho se o jogador sair do terreno. O servidor confere tudo de novo (Buy).
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds"))
local Config = require(Shared:WaitForChild("Config"))
local Format = require(Shared:WaitForChild("Format"))
local Formulas = require(Shared:WaitForChild("Formulas"))
local Locale = require(Shared:WaitForChild("Locale"))
local PurchaseRules = require(Shared:WaitForChild("PurchaseRules"))
local TreadmillRules = require(Shared:WaitForChild("TreadmillRules"))

local UI = require(script.Parent:WaitForChild("UIKit"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))

local C = UI.Colors
local P = Config.UI.Panel
local B = P.Base

local BasePanel = {}

-- as 5 linhas, na ordem da tela. Icon = nome do arquivo em avenida/art/icons (AssetIds)
local ROWS = {
	{ Kind = "House", Icon = "casa", Color = C.Orange },
	{ Kind = "Fence", Icon = "cercado", Color = C.Teal },
	{ Kind = "Farm", Icon = "farm", Color = C.Green },
	{ Kind = "Treadmill", Icon = "esteira", Color = C.Blue },
	{ Kind = "Stamina", Icon = "folego", Color = C.Pink },
}

type RowUi = {
	Kind: string,
	Level: TextLabel,
	Next: TextLabel,
	Price: TextLabel,
	Button: TextButton,
	ButtonText: TextLabel,
}

local latest: any = nil
local state: { Shell: PanelKit.PanelShell, Rows: { RowUi }, Vault: TextLabel, Income: TextLabel, Security: TextLabel, Alive: boolean }? = nil

local function insideOwnPlot(snapshot: any): boolean
	local index = if type(snapshot) == "table" then snapshot.PlotIndex else nil
	local plots = workspace:FindFirstChild("Plots")
	local plot = if type(index) == "number" and index > 0 and plots then plots:FindFirstChild("Plot" .. index) else nil
	local box = plot and plot:FindFirstChild("Bounds")
	local root = PanelKit.RootPart()
	if not (box and box:IsA("BasePart") and root) then
		return false
	end
	return PanelKit.Inside(box, root.Position)
end

-- o nível que a linha mostra: o da tabela do save; na Esteira, o tier ({ Tier, Level, Bar })
local function levelOf(snap: any, kind: string): number
	if kind == "Treadmill" then
		return TreadmillRules.TierOf(snap)
	end
	return snap[kind] or 0
end

-- 1,5 / 1.5 (vírgula no português); inteiro sem casa decimal
local function rateText(rate: number): string
	if rate % 1 == 0 then
		return tostring(rate)
	end
	return Format.Number(rate, 1, "", if Locale.Language() == "pt" then "," else ".")
end

-- o que o próximo nível dá (nil = nível máximo)
local function nextText(kind: string, level: number): string?
	local cost = Formulas.UpgradeCost(kind, level + 1)
	if cost == nil then
		return nil
	end
	local n = level + 1
	local what: string
	if kind == "House" then
		local row = Config.House[n]
		what = Locale.T("BASE_NEXT_House", { name = Locale.T("HOUSE_" .. n), slots = row.Slots, minutes = row.Minutes })
	elseif kind == "Fence" then
		local row = Config.Fence[n]
		what = Locale.T("BASE_NEXT_Fence", { name = Locale.T("FENCE_" .. n), gate = row.Gate })
	elseif kind == "Farm" then
		what = Locale.T("BASE_NEXT_Farm", { income = PanelKit.Full(Formulas.FarmIncome(n)) })
	elseif kind == "Treadmill" then
		what = Locale.T("BASE_NEXT_Treadmill", { tier = n, rate = rateText(TreadmillRules.Rate(n)) })
	else
		what = Locale.T("BASE_NEXT_Stamina", { value = Formulas.MaxStamina(n) })
	end
	return Locale.T("BASE_NEXT", { what = what })
end

local function refresh()
	local s = state
	local snap = latest
	if not s or type(snap) ~= "table" then
		return
	end
	s.Vault.Text = "$" .. PanelKit.Full(snap.Vault or 0) .. " / " .. PanelKit.Money(snap.VaultCap or 0)
	s.Income.Text = "+$" .. PanelKit.Full(snap.Income or 0) .. "/s"
	s.Security.Text = Locale.T("BASE_POINTS", { n = snap.Security or 0 })
	for _, row in s.Rows do
		local level = levelOf(snap, row.Kind)
		row.Level.Text = Locale.T("BASE_ROW_" .. row.Kind) .. " · " .. Locale.T("BASE_LEVEL", { n = level })
		local upcoming = nextText(row.Kind, level)
		row.Next.Text = upcoming or Locale.T("MAX_LEVEL")
		local valid, cost, reason = PurchaseRules.Validate(snap, row.Kind, nil)
		local price = Formulas.UpgradeCost(row.Kind, level + 1)
		if valid then
			-- verde: preço em cima, MELHORAR embaixo
			row.Price.Visible = true
			row.Price.Text = PanelKit.Money(if cost then cost.Money else price or 0)
			row.Button.Position = UDim2.fromOffset(0, 35)
			row.Button.Size = UDim2.new(1, 0, 0, B.ButtonH)
			PanelKit.Style(row.Button, row.ButtonText, "green", Locale.T("BASE_UPGRADE"))
		else
			row.Price.Visible = false
			row.Button.Position = UDim2.fromOffset(0, 16)
			row.Button.Size = UDim2.new(1, 0, 0, B.RowH - 32)
			if reason == "MAX_LEVEL" or price == nil then
				PanelKit.Style(row.Button, row.ButtonText, "gray", Locale.T("BASE_MAX"))
			else
				PanelKit.Style(row.Button, row.ButtonText, "gray", PanelKit.Money(price))
			end
		end
	end
end

local function buildRow(list: Instance, def: any, order: number): RowUi
	local row = UI.create("Frame", {
		Name = "Row" .. def.Kind,
		LayoutOrder = order,
		Size = UDim2.new(1, -(P.ScrollBar + 6), 0, B.RowH),
		BackgroundColor3 = C.Row,
		ZIndex = 3,
		Parent = list,
	}, { UI.corner(14), UI.border(C.Dark, 3) })

	local iconBox = UI.create("Frame", {
		Name = "IconBox",
		Position = UDim2.fromOffset(12, (B.RowH - B.IconSize) / 2),
		Size = UDim2.fromOffset(B.IconSize, B.IconSize),
		BackgroundColor3 = def.Color,
		ZIndex = 4,
		Parent = row,
	}, { UI.corner(12), UI.border(C.Dark, 2), UI.shine() })
	UI.icon({
		Name = "Icon",
		Size = UDim2.new(1, -4, 1, -4),
		Position = UDim2.fromOffset(2, 2),
		StrokeThickness = 2,
		ZIndex = 5,
		Parent = iconBox,
	}, AssetIds[def.Icon], Locale.T("BASE_ICON_" .. def.Kind))

	local textLeft = 12 + B.IconSize + 12
	local column = UI.create("Frame", {
		Name = "Text",
		Position = UDim2.fromOffset(textLeft, 0),
		Size = UDim2.new(1, -(textLeft + B.ActionW + 24), 1, 0),
		BackgroundTransparency = 1,
		ZIndex = 4,
		Parent = row,
	})
	local level = UI.label({
		Name = "Level",
		Position = UDim2.fromOffset(0, 4),
		Size = UDim2.new(1, 0, 0, 28),
		TextXAlignment = Enum.TextXAlignment.Left,
		ZIndex = 5,
		Parent = column,
	})
	local nextLabel = UI.label({
		Name = "Next",
		Position = UDim2.fromOffset(0, 32),
		Size = UDim2.new(1, 0, 0, 46),
		TextScaled = false, -- as cinco linhas com a mesma letra; a comprida quebra em duas
		TextSize = 22,
		TextColor3 = C.TextSoft,
		TextWrapped = true,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextYAlignment = Enum.TextYAlignment.Top,
		StrokeThickness = 1.5,
		ZIndex = 5,
		Parent = column,
	})

	local action = UI.create("Frame", {
		Name = "Action",
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.new(1, -12, 0, 0),
		Size = UDim2.new(0, B.ActionW, 1, 0),
		BackgroundTransparency = 1,
		ZIndex = 4,
		Parent = row,
	})
	local price = UI.label({
		Name = "Price",
		Position = UDim2.fromOffset(0, 6),
		Size = UDim2.new(1, 0, 0, 26),
		TextColor3 = C.Gold,
		ZIndex = 5,
		Parent = action,
	})
	local button: TextButton, buttonText: TextLabel
	button, buttonText = UI.button({
		Name = "Upgrade",
		Position = UDim2.fromOffset(0, 35),
		Size = UDim2.new(1, 0, 0, B.ButtonH),
		BackgroundColor3 = C.Gray,
		ZIndex = 5,
		Parent = action,
	}, "", function()
		PanelKit.Buy(button, def.Kind, nil, latest)
	end)
	return { Kind = def.Kind, Level = level, Next = nextLabel, Price = price, Button = button, ButtonText = buttonText }
end

function BasePanel.Close()
	if state then
		state.Shell.Close()
	end
end

function BasePanel.Update(snapshot: any)
	latest = snapshot
	if state then
		refresh()
	end
end

function BasePanel.Open(snapshot: any)
	if type(snapshot) ~= "table" then
		return
	end
	latest = snapshot
	if not insideOwnPlot(snapshot) then
		PanelKit.Toast("GO_HOME", "bad")
		return
	end

	local shell: PanelKit.PanelShell
	shell = PanelKit.Shell({
		Name = "BasePanel",
		Width = B.W,
		Height = B.H,
		Title = Locale.T("BASE_TITLE"),
		HeaderColor = C.Blue,
		OnClose = function()
			if state and state.Shell == shell then
				state.Alive = false
				state = nil
			end
		end,
	})

	-- cofre / renda / segurança
	local stats = UI.create("Frame", {
		Name = "Stats",
		Size = UDim2.new(1, 0, 0, B.StatsH),
		BackgroundTransparency = 1,
		ZIndex = 3,
		Parent = shell.Body,
	}, {
		UI.create("UIListLayout", {
			FillDirection = Enum.FillDirection.Horizontal,
			SortOrder = Enum.SortOrder.LayoutOrder,
			Padding = UDim.new(0, 10),
		}),
	})
	local function chip(order: number, widthScale: number, caption: string, color: Color3): TextLabel
		local value = PanelKit.Chip(stats, {
			Name = "Chip" .. order,
			LayoutOrder = order,
			Size = UDim2.new(widthScale, -7, 1, 0),
			ZIndex = 4,
		}, caption)
		value.TextColor3 = color
		return value
	end
	local vault = chip(1, 0.42, Locale.T("BASE_STAT_VAULT"), C.Gold)
	local income = chip(2, 0.30, Locale.T("BASE_STAT_INCOME"), C.Green)
	local security = chip(3, 0.28, Locale.T("BASE_STAT_SECURITY"), C.Teal)

	local list = PanelKit.Scroller({
		Name = "Rows",
		Position = UDim2.fromOffset(0, B.StatsH + 10),
		Size = UDim2.new(1, 0, 1, -(B.StatsH + 10)),
		ZIndex = 3,
		Parent = shell.Body,
	}, {
		UI.create("UIListLayout", {
			SortOrder = Enum.SortOrder.LayoutOrder,
			Padding = UDim.new(0, B.RowGap),
		}),
	})

	local rows: { RowUi } = {}
	for i, def in ROWS do
		table.insert(rows, buildRow(list, def, i))
	end

	state = { Shell = shell, Rows = rows, Vault = vault, Income = income, Security = security, Alive = true }
	refresh()

	-- fecha sozinho se o jogador sair do terreno
	local mine = state
	task.spawn(function()
		while mine.Alive do
			task.wait(P.CheckEvery)
			if mine.Alive and not insideOwnPlot(latest) then
				shell.Close()
			end
		end
	end)
end

return BasePanel
