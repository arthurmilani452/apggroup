--[[
	BasePanel (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Painel "MINHA BASE": o cofre enchendo, a renda e a segurança em cima, e embaixo cinco cartões de melhoria (Casa, Cercado, Farm,
	Esteira, Fôlego), cada um com o desenho grande, o nível, o que muda de agora para o próximo nível e o botão com o preço (ou quanto
	falta). Com o celular em pé ficam dois por linha e a lista rola. O cartão Esteira (parte D, no lugar da antiga Velocidade) mostra o tier da esteira (1 a 5) e compra o próximo.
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

-- os 5 cartões, na ordem da tela. Icon = nome do arquivo em avenida/art/icons (AssetIds)
local ROWS = {
	{ Kind = "House", Icon = "casa", Color = C.Orange },
	{ Kind = "Fence", Icon = "cercado", Color = C.Teal },
	{ Kind = "Farm", Icon = "farm", Color = C.Green },
	{ Kind = "Treadmill", Icon = "esteira", Color = C.Blue },
	{ Kind = "Stamina", Icon = "folego", Color = C.Pink },
}

type RowUi = {
	Kind: string,
	Frame: Frame,
	Level: TextLabel,
	Next: TextLabel,
	Gains: { { Row: Frame, What: TextLabel, Before: TextLabel, After: TextLabel, Arrow: TextLabel } },
	Button: TextButton,
	Price: TextLabel,
	Verb: TextLabel,
}

local latest: any = nil
local state: { Shell: PanelKit.PanelShell, Rows: { RowUi }, Vault: TextLabel, Fill: Frame, Income: TextLabel, Security: TextLabel, Alive: boolean }? = nil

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

type Gain = { What: string, Before: string, After: string? }

-- o que muda de `level` para o próximo (After = nil no nível máximo) e o nome do próximo, quando ele tem um
local function gains(kind: string, level: number): ({ Gain }, string?)
	local top = Formulas.UpgradeCost(kind, level + 1) == nil
	local n = level + 1
	local function gain(what: string, write: (number) -> string): Gain
		return { What = Locale.T("BASE_GAIN_" .. what), Before = write(level), After = if top then nil else write(n) }
	end
	if kind == "House" then
		return { gain("Slots", function(l)
			return tostring(Config.House[l].Slots)
		end), gain("Vault", function(l)
			return Config.House[l].Minutes .. " min"
		end) }, Locale.T("HOUSE_" .. (if top then level else n))
	elseif kind == "Fence" then
		return { gain("Gate", function(l)
			return tostring(Config.Fence[l].Gate)
		end) }, Locale.T("FENCE_" .. (if top then level else n))
	elseif kind == "Farm" then
		return { gain("Income", function(l)
			return "$" .. PanelKit.Full(Formulas.FarmIncome(l)) .. "/s"
		end) }
	elseif kind == "Treadmill" then
		return { gain("Rate", function(l)
			return if l > 0 then rateText(TreadmillRules.Rate(l)) .. "×" else "0"
		end) }
	end
	return { gain("Stamina", function(l)
		return tostring(Formulas.MaxStamina(l))
	end) }
end

local function refresh()
	local s = state
	local snap = latest
	if not s or type(snap) ~= "table" then
		return
	end
	local vault, cap = snap.Vault or 0, snap.VaultCap or 0
	s.Vault.Text = "$" .. PanelKit.Full(vault) .. " / " .. PanelKit.Money(cap)
	local full = if cap > 0 then math.clamp(vault / cap, 0, 1) else 0
	s.Fill.Size = UDim2.fromScale(full, 1)
	s.Fill.BackgroundColor3 = if full >= 1 then C.Danger else C.Action -- cheio: hora de esvaziar
	s.Income.Text = "+$" .. PanelKit.Full(snap.Income or 0) .. "/s"
	s.Security.Text = Locale.T("BASE_POINTS", { n = snap.Security or 0 })
	for _, card in s.Rows do
		local level = levelOf(snap, card.Kind)
		card.Level.Text = Locale.T("BASE_LEVEL", { n = level })
		local list, name = gains(card.Kind, level)
		card.Next.Text = name or ""
		for i, line in card.Gains do
			local gain = list[i]
			line.Row.Visible = gain ~= nil
			if gain then
				local more = gain.After ~= nil
				line.What.Text = gain.What
				line.Before.Text, line.After.Text = gain.Before, gain.After or gain.Before
				line.Before.Visible, line.Arrow.Visible = more, more
				line.After.TextColor3 = if more then C.Gain else C.White
			end
		end
		local valid, cost, reason = PurchaseRules.Validate(snap, card.Kind, nil)
		local price = if cost then cost.Money else Formulas.UpgradeCost(card.Kind, level + 1)
		local top = reason == "MAX_LEVEL" or price == nil
		if valid then
			card.Verb.Text = Locale.T("BASE_UPGRADE")
			PanelKit.Style(card.Button, card.Price, "green", PanelKit.Money(price or 0))
		elseif top then
			card.Verb.Text = ""
			PanelKit.Style(card.Button, card.Price, "gray", Locale.T("BASE_MAX"))
			card.Button.BackgroundColor3 = C.Before
		else -- o preço não: quanto ainda falta para ele
			local missing = (price or 0) - (tonumber(snap.Wallet) or 0)
			card.Verb.Text = Locale.T(if missing > 0 then "BASE_MISSING" else "BASE_UPGRADE")
			PanelKit.Style(card.Button, card.Price, "gray", PanelKit.Money(if missing > 0 then missing else price or 0))
		end
		card.Verb.Visible = not top
		card.Price.Position, card.Price.Size = UDim2.fromOffset(8, if top then 12 else 25), UDim2.new(1, -16, 0, if top then 40 else 34)
	end
end

local function buildCard(list: Instance, def: any): RowUi
	local frame = UI.create("Frame", { Name = "Row" .. def.Kind, BackgroundColor3 = C.NightRow, Skin = {}, ZIndex = 4, Parent = list }, { UI.corner(18), UI.border(C.Ink, 3) })
	PanelKit.Plate(frame, "Picture", def.Color, { Position = UDim2.fromOffset(9, 9), Size = UDim2.new(1, -18, 0, B.PicH), Radius = 14, ZIndex = 5 })
	-- o desenho fica por cima do quadro, maior que ele
	if AssetIds[def.Icon] then
		PanelKit.Sticker(frame, "Icon", def.Icon, UDim2.new(0.5, 0, 0, B.PicH / 2 + 5), B.PicH + 14, 6)
	else
		UI.label({ Name = "Icon", Position = UDim2.fromOffset(20, 30), Size = UDim2.new(1, -40, 0, B.PicH - 44), Text = Locale.T("BASE_ICON_" .. def.Kind), ZIndex = 6, Parent = frame })
	end
	local badge = UI.create("Frame", {
		Name = "Badge", Position = UDim2.fromOffset(-4, -4), Size = UDim2.fromOffset(78, 38), Rotation = -4, BackgroundColor3 = C.Action, Skin = { Button = true }, ZIndex = 7, Parent = frame,
	}, { UI.corner(11), UI.border(C.Ink, 3) })
	local level = UI.create("TextLabel", {
		Name = "Level", Position = UDim2.fromOffset(6, 5), Size = UDim2.new(1, -12, 1, -14), BackgroundTransparency = 1, Font = UI.TitleFont, TextScaled = true, TextColor3 = C.Ink, ZIndex = 8, Parent = badge,
	})
	local function label(name: string, y: number, h: number, props: { [string]: any }): TextLabel
		props.Name, props.Position, props.Size, props.ZIndex, props.Parent = name, UDim2.fromOffset(12, y), UDim2.new(1, -24, 0, h), 5, frame
		return UI.label(props)
	end
	label("Title", B.PicH + 14, 38, { Text = Locale.T("BASE_ROW_" .. def.Kind), Font = UI.TitleFont, StrokeThickness = 3 })
	local nextLabel = label("Next", B.PicH + 52, 24, { Text = "", Font = UI.NumberFont, TextColor3 = C.Mute, StrokeThickness = 0 })
	-- agora → depois, em tiras escuras (a Casa tem duas)
	local lines = {}
	for i = 1, 2 do
		local row = UI.create("Frame", {
			Name = "Gain" .. i, Position = UDim2.fromOffset(12, B.PicH + 82 + (i - 1) * (B.GainH + 6)), Size = UDim2.new(1, -24, 0, B.GainH), BackgroundColor3 = C.Night, ZIndex = 5, Parent = frame,
		}, { UI.corner(10) })
		local function piece(name: string, at: UDim2, size: UDim2, color: Color3, align: Enum.TextXAlignment): TextLabel
			return UI.label({ Name = name, Position = at, Size = size, Text = "", Font = UI.NumberFont, TextColor3 = color, TextXAlignment = align, StrokeThickness = 0, ZIndex = 6, Parent = row })
		end
		local what = piece("What", UDim2.fromOffset(8, 5), UDim2.new(1, -16, 0, 22), C.TextSoft, Enum.TextXAlignment.Center)
		local after = piece("After", UDim2.new(0.52, 0, 0, 28), UDim2.new(0.48, -8, 0, 30), C.Gain, Enum.TextXAlignment.Left)
		local before = piece("Before", UDim2.fromOffset(8, 30), UDim2.new(0.4, -10, 0, 26), C.White, Enum.TextXAlignment.Right)
		local arrow = piece("Arrow", UDim2.new(0.4, 0, 0, 28), UDim2.new(0.12, 0, 0, 30), C.Mute, Enum.TextXAlignment.Center)
		arrow.Text = "→"
		lines[i] = { Row = row, What = what, Before = before, After = after, Arrow = arrow }
	end
	local button: TextButton, price: TextLabel
	button, price = UI.button({
		Name = "Upgrade", Position = UDim2.new(0, 10, 1, -B.ButtonH - 10), Size = UDim2.new(1, -20, 0, B.ButtonH), BackgroundColor3 = C.Gray, ZIndex = 5, Parent = frame,
	}, "", function()
		if PanelKit.Buy(button, def.Kind, nil, latest) and frame.Parent then
			UI.pulse(badge, 0.3) -- subiu de nível
		end
	end)
	local verb = UI.label({
		Name = "Verb", Position = UDim2.fromOffset(8, 5), Size = UDim2.new(1, -16, 0, 22), Text = "", Font = UI.NumberFont, StrokeThickness = 1.5, ZIndex = 5, Parent = button,
	})
	return { Kind = def.Kind, Frame = frame, Level = level, Next = nextLabel, Gains = lines, Button = button, Price = price, Verb = verb }
end

-- os três números de cima: o desenho saindo do cartão, o nome pequeno e o valor
local function stat(parent: Instance, name: string, order: number, wide: number, image: string, value: Color3): (TextLabel, Frame)
	local frame = UI.create("Frame", {
		Name = name, LayoutOrder = order, Size = UDim2.new(wide, -8, 1, 0), BackgroundColor3 = C.NightRow, Skin = {}, ZIndex = 4, Parent = parent,
	}, { UI.corner(16), UI.border(C.Ink, 3) })
	PanelKit.Sticker(frame, "Icon", image, UDim2.new(0, B.StatsH / 2 + 2, 0.5, -4), B.StatsH + 8, 6, -5)
	local left = B.StatsH + 12
	UI.label({
		Name = "Caption", Position = UDim2.fromOffset(left, 7), Size = UDim2.new(1, -left - 10, 0, 23), Text = Locale.T("BASE_STAT_" .. string.upper(name)), Font = UI.NumberFont, TextColor3 = C.Mute,
		TextXAlignment = Enum.TextXAlignment.Left, StrokeThickness = 0, ZIndex = 5, Parent = frame,
	})
	return UI.label({
		Name = "Value", Position = UDim2.fromOffset(left, 29), Size = UDim2.new(1, -left - 10, 0, 36), Text = "", TextColor3 = value, TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 5, Parent = frame,
	}), frame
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
		TallHeight = B.TallH,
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
	local vault, vaultCard = stat(stats, "Vault", 1, 0.42, "cofre", C.Gold)
	local income = stat(stats, "Income", 2, 0.29, "farm", C.Gain)
	local security = stat(stats, "Security", 3, 0.29, "escudo", C.Teal)
	-- a barra do cofre enchendo
	local track = UI.create("Frame", {
		Name = "Track", Position = UDim2.new(0, B.StatsH + 12, 1, -20), Size = UDim2.new(1, -B.StatsH - 26, 0, 11), BackgroundColor3 = C.Track, ZIndex = 5, Parent = vaultCard,
	}, { UI.corner(6) })
	local fill = UI.create("Frame", { Name = "Fill", Size = UDim2.fromScale(0, 1), BackgroundColor3 = C.Action, ZIndex = 6, Parent = track }, { UI.corner(6) })

	local list = PanelKit.Scroller({
		Name = "Rows",
		Position = UDim2.fromOffset(-6, B.StatsH + 6),
		Size = UDim2.new(1, 12, 1, -(B.StatsH + 2)),
		ZIndex = 3,
		Parent = shell.Body,
	}, {
		UI.create("UIPadding", { PaddingLeft = UDim.new(0, 6), PaddingTop = UDim.new(0, 8), PaddingRight = UDim.new(0, 6), PaddingBottom = UDim.new(0, 6) }),
	})

	local rows: { RowUi } = {}
	for _, def in ROWS do
		table.insert(rows, buildCard(list, def))
	end
	local function place() -- cinco lado a lado; com o celular em pé, dois por linha
		local wide = shell.Panel.Size.X.Offset
		local cols = if wide < B.NarrowW then 2 else #rows
		local w = (wide - 2 * P.Pad - (cols - 1) * B.Gap) // cols
		for i, card in rows do
			card.Frame.Position = UDim2.fromOffset(((i - 1) % cols) * (w + B.Gap), (i - 1) // cols * (B.CardH + B.Gap))
			card.Frame.Size = UDim2.fromOffset(w, B.CardH)
		end
	end
	place()
	shell.Panel:GetPropertyChangedSignal("Size"):Connect(place)
	if not UI.lessMotion() then
		for i, card in rows do
			card.Frame.Visible = false
			task.delay((i - 1) * B.CardStep, function()
				card.Frame.Visible = true
				UI.popIn(card.Frame)
			end)
		end
	end

	state = { Shell = shell, Rows = rows, Vault = vault, Fill = fill, Income = income, Security = security, Alive = true }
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
