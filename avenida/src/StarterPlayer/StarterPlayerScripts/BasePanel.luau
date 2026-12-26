--[[
	BasePanel (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Painel "MINHA BASE": uma casa de brinquedo (Toy), com uma janela por melhoria (Casa, Cercado, Farm, Esteira, Fôlego): o desenho, o nível na
	bolinha, o que o próximo nível dá e o botão com o preço (verde: dá para comprar). No rodapé de tijolo, o cofre enchendo, a renda e a
	segurança. Com o celular em pé ficam duas janelas por linha. A Esteira mostra o tier (1 a 5) e compra o próximo.
	  BasePanel.Open(snapshot)   - só abre com o personagem dentro do próprio terreno ou perto da própria esteira; senão avisa GO_HOME
	  BasePanel.Update(snapshot) - chamado a cada State: recalcula textos, preços e botões
	  BasePanel.Close()
	Daqui também se abrem os álbuns: o visual da máquina (MintPanel), a estante (ShelfPanel) e os guardas da casa (GuardPanel).
	Fecha sozinho se o jogador sair de lá. O servidor confere tudo de novo (Buy).
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds"))
local Config = require(Shared:WaitForChild("Config"))
local Format = require(Shared:WaitForChild("Format"))
local Formulas = require(Shared:WaitForChild("Formulas"))
local Locale = require(Shared:WaitForChild("Locale"))
local MintLook = require(Shared:WaitForChild("MintLook"))
local PurchaseRules = require(Shared:WaitForChild("PurchaseRules"))
local TreadmillRules = require(Shared:WaitForChild("TreadmillRules"))

local UI = require(script.Parent:WaitForChild("UIKit"))
local GuardPanel = require(script.Parent:WaitForChild("GuardPanel"))
local MintPanel = require(script.Parent:WaitForChild("MintPanel"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local RebirthPanel = require(script.Parent:WaitForChild("RebirthPanel"))
local ShelfPanel = require(script.Parent:WaitForChild("ShelfPanel"))
local Toy = require(script.Parent:WaitForChild("Toy"))

local C = UI.Colors
local P = Config.UI.Panel
local B = P.Base

local BasePanel = {}

-- as 5 janelas, na ordem da tela. Icon = nome do arquivo em avenida/art/icons (AssetIds); Gain = o que o próximo nível dá (BASE_NEXT_...)
local ROWS = {
	{ Kind = "House", Icon = "casa", Gain = "Slots" },
	{ Kind = "Fence", Icon = "cercado", Gain = "Gate" },
	{ Kind = "Farm", Icon = "farm", Gain = "Income" },
	{ Kind = "Treadmill", Icon = "esteira", Gain = "Rate" },
	{ Kind = "Stamina", Icon = "folego", Gain = "Stamina" },
}

type RowUi = { Kind: string, Gain: string, Frame: Frame, Level: TextLabel, Next: TextLabel, Button: TextButton, Price: TextLabel, Machine: ImageLabel? }

local latest: any = nil
local state: { Shell: PanelKit.PanelShell, Rows: { RowUi }, Vault: TextLabel, Fill: (number, Color3?) -> (), Income: TextLabel, Security: TextLabel, Alive: boolean }? = nil

-- em casa: no salão, dentro do muro ou perto da esteira, que fica do lado de fora (a mesma conta do servidor)
local function insideOwnPlot(snapshot: any): boolean
	local index = if type(snapshot) == "table" then snapshot.PlotIndex else nil
	if index ~= nil and Players.LocalPlayer:GetAttribute("HomeIn") == index then
		return true -- dentro da casa dele (o salão fica fora da caixa do terreno)
	end
	local plots = workspace:FindFirstChild("Plots")
	local plot = if type(index) == "number" and index > 0 and plots then plots:FindFirstChild("Plot" .. index) else nil
	local box = plot and plot:FindFirstChild("Bounds")
	local root = PanelKit.RootPart()
	if not (box and box:IsA("BasePart") and root) then
		return false
	end
	if PanelKit.Inside(box, root.Position) then
		return true
	end
	local built = plot:FindFirstChild("Built")
	local treadmill = built and built:FindFirstChild("Treadmill")
	local belt = treadmill and treadmill:FindFirstChild("Belt")
	if not (belt and belt:IsA("BasePart")) then
		return false
	end
	local at = belt.CFrame:PointToObjectSpace(root.Position)
	return TreadmillRules.Near(at.X, at.Y, at.Z)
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

-- o que o nível `level` de cada melhoria dá, já escrito
local function gives(kind: string, level: number): string
	if kind == "House" then
		return tostring(Config.House[level].Slots)
	elseif kind == "Fence" then
		return tostring(Config.Fence[level].Gate)
	elseif kind == "Farm" then
		local bonus = if type(latest) == "table" and type(latest.Bonus) == "table" then tonumber(latest.Bonus.Farm) or 1 else 1 -- o bônus dele (Game/Bonus)
		return "$" .. PanelKit.Money(Formulas.FarmIncome(level) * bonus):sub(2) .. "/s"
	elseif kind == "Treadmill" then
		return if level > 0 then rateText(TreadmillRules.Rate(level)) .. "×" else "0"
	end
	return tostring(Formulas.MaxStamina(level))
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
	s.Fill(full, if full >= 1 then C.Danger else C.Action) -- cheio: hora de esvaziar
	s.Income.Text = "+$" .. PanelKit.Full(snap.Income or 0) .. "/s"
	s.Security.Text = PanelKit.Full(snap.Security or 0)
	for _, card in s.Rows do
		local level = levelOf(snap, card.Kind)
		card.Level.Text = tostring(level)
		local valid, cost, reason = PurchaseRules.Validate(snap, card.Kind, nil)
		local price = if cost then cost.Money else Formulas.UpgradeCost(card.Kind, level + 1)
		local top = reason == "MAX_LEVEL" or price == nil
		if card.Machine then -- a janela mostra a máquina que está na base
			card.Machine.ImageRectOffset = MintPanel.Offset(MintLook.Stage(snap.Farm or 1, tonumber(snap.MintLook), tonumber(snap.Delivered)))
		end
		card.Next.Text = UI.upper(Locale.T("BASE_NEXT_" .. card.Gain, { n = gives(card.Kind, if top then level else level + 1) }))
		PanelKit.Style(card.Button, card.Price, if valid then "green" else "gray", if top then Locale.T("BASE_MAX") else PanelKit.Money(price or 0))
	end
end

local function buildCard(list: Instance, order: number, def: any): RowUi
	local frame = UI.create("Frame", { Name = "Row" .. def.Kind, BackgroundTransparency = 1, ZIndex = 4, Parent = list })
	-- a janela, com o desenho saindo dela
	Toy.Image(frame, "Window", "toy_janela_" .. order, { AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 0), Size = UDim2.fromOffset(B.Window, B.Window), ZIndex = 4 })
	-- a sombra fica atrás da janela: filha dela, sairia por cima da imagem
	Toy.Shadow(UI.create("Frame", { Name = "Under", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0), Size = UDim2.fromOffset(B.Window, B.Window), BackgroundTransparency = 1, ZIndex = 3, Parent = frame }), 0.62, 6, 6)
	local machine: ImageLabel? = nil
	if def.Kind == "Farm" and AssetIds.toy_maquinas then
		machine = MintPanel.Picture(frame, 1, { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0.5, 0, 0, B.Window * 0.47), Size = UDim2.fromOffset(B.Machine, B.Machine), ZIndex = 5 })
	elseif AssetIds[def.Icon] then
		PanelKit.Sticker(frame, "Icon", def.Icon, UDim2.new(0.5, 0, 0, B.Window * 0.47), B.Icon, 5)
	else
		UI.label({ Name = "Icon", Position = UDim2.fromOffset(20, 30), Size = UDim2.new(1, -40, 0, 60), Text = Locale.T("BASE_ICON_" .. def.Kind), ZIndex = 5, Parent = frame })
	end
	local badge = UI.create("Frame", {
		Name = "Badge", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0.5, -B.Window * 0.4, 0, B.Window * 0.12), Size = UDim2.fromOffset(38, 38), BackgroundColor3 = C.Action, ZIndex = 6, Parent = frame,
	}, { UI.corner(19), UI.border(C.Ink, 3) })
	local level = UI.label({ Name = "Level", Position = UDim2.fromOffset(4, 5), Size = UDim2.new(1, -8, 1, -10), Text = "", Font = UI.TitleFont, StrokeThickness = 2.5, ZIndex = 7, Parent = badge })
	local function label(name: string, y: number, h: number, props: { [string]: any }): TextLabel
		props.Name, props.Position, props.Size, props.Font, props.ZIndex, props.Parent = name, UDim2.fromOffset(0, y), UDim2.new(1, 0, 0, h), UI.TitleFont, 5, frame
		return UI.label(props)
	end
	label("Title", B.Window - 3, 26, { Text = UI.upper(Locale.T("BASE_ROW_" .. def.Kind)), StrokeThickness = 3 })
	local nextLabel = label("Next", B.Window + 23, 23, { Text = "", TextColor3 = C.Gain, StrokeThickness = 3 })
	local button: TextButton, price: TextLabel
	button, price = UI.button({
		Name = "Upgrade", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, 0), Size = UDim2.new(1, -10, 0, B.ButtonH), BackgroundColor3 = C.Gray, Radius = 16, ZIndex = 5, Parent = frame,
	}, "", function()
		if PanelKit.Buy(button, def.Kind, nil, latest) and frame.Parent then
			UI.pulse(badge, 0.4) -- subiu de nível
		end
	end)
	if def.Kind == "Farm" then -- trocar o visual: abre o álbum das máquinas (acima do nome, para não tapar o acento dele)
		UI.button({
			Name = "Look", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 0, B.Window - 17), Size = UDim2.fromOffset(B.LookW, B.LookH), BackgroundColor3 = C.Purple, Radius = 14, ZIndex = 7, Parent = frame,
		}, Locale.T("MINT_LOOK"), function()
			MintPanel.Open(latest)
		end)
	end
	if def.Kind == "House" then -- a coleção da estante de troféus
		UI.button({
			Name = "Shelf", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 0, B.Window - 17), Size = UDim2.fromOffset(B.LookW + 14, B.LookH), BackgroundColor3 = C.Purple, Radius = 14, ZIndex = 7, Parent = frame,
		}, Locale.T("SHELF_LOOK"), function()
			ShelfPanel.Open(latest)
		end)
	end
	if def.Kind == "Fence" and Config.HomeGuards.On then -- quem toma conta: o cachorro do quintal e o segurança do salão
		UI.button({
			Name = "Guards", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 0, B.Window - 17), Size = UDim2.fromOffset(B.LookW + 14, B.LookH), BackgroundColor3 = C.Purple, Radius = 14, ZIndex = 7, Parent = frame,
		}, Locale.T("GUARDS_LOOK"), function()
			GuardPanel.Open(latest)
		end)
	end
	return { Kind = def.Kind, Gain = def.Gain, Frame = frame, Level = level, Next = nextLabel, Button = button, Price = price, Machine = machine }
end

-- um número do rodapé: o desenho e o valor
local function stat(parent: Instance, name: string, x: number, wide: number, image: string, value: Color3): (TextLabel, Frame)
	local frame = UI.create("Frame", { Name = name, Position = UDim2.fromScale(x, 0), Size = UDim2.new(wide, 0, 1, 0), BackgroundTransparency = 1, ZIndex = 4, Parent = parent })
	PanelKit.Sticker(frame, "Icon", image, UDim2.new(0, B.StatsH / 2, 0.5, 0), B.StatsH + 6, 6)
	return UI.label({
		Name = "Value", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, B.StatsH + 8, 0.5, 0), Size = UDim2.new(1, -B.StatsH - 12, 0, 30), Text = "", Font = UI.TitleFont, TextColor3 = value, StrokeThickness = 3, TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 8, Parent = frame,
	}), frame
end

function BasePanel.Close()
	if state then
		state.Shell.Close()
	end
end

function BasePanel.Update(snapshot: any)
	latest = snapshot
	GuardPanel.Update(snapshot)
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
		Theme = "casa",
		OnClose = function()
			if state and state.Shell == shell then
				state.Alive = false
				state = nil
			end
		end,
	})

	-- cofre / renda / segurança, no rodapé de tijolo
	local stats = UI.create("Frame", { Name = "Stats", AnchorPoint = Vector2.new(0, 1), Position = UDim2.fromScale(0, 1), Size = UDim2.new(1, 0, 0, B.StatsH), BackgroundTransparency = 1, ZIndex = 5, Parent = shell.Body })
	local vault, vaultHost = stat(stats, "Vault", 0.01, 0.5, "cofre", C.White)
	local track, fill = Toy.Tube(vaultHost, { Name = "Track", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, B.StatsH + 2, 0.5, 0), Size = UDim2.new(1, -B.StatsH - 22, 0, 40), ZIndex = 5 }, C.Action)
	vault.Size, vault.TextXAlignment = UDim2.new(1, -B.StatsH - 34, 0, 24), Enum.TextXAlignment.Center
	local income = stat(stats, "Income", 0.52, 0.26, "malote", C.Gain)
	local security = stat(stats, "Security", 0.79, 0.2, "escudo", C.White)
	track:SetAttribute("Full", 0)

	local list = PanelKit.Scroller({ Name = "Rows", Position = UDim2.fromOffset(-6, -6), ZIndex = 3, Parent = shell.Body }, {
		UI.create("UIPadding", { PaddingLeft = UDim.new(0, 6), PaddingTop = UDim.new(0, 6), PaddingRight = UDim.new(0, 6) }),
	})
	local rows: { RowUi } = {}
	for i, def in ROWS do
		table.insert(rows, buildCard(list, i, def))
	end
	local function place() -- cinco lado a lado; com o celular em pé, duas por linha (a última no meio)
		local wide, high = shell.Room()
		local narrow = shell.Panel.Size.X.Offset < B.NarrowW
		local cols = if narrow then 2 else #rows
		local w = if narrow then 200 else (wide - (cols - 1) * B.Gap) // cols
		list.Size = UDim2.new(1, 12, 0, high - B.StatsH + 2)
		for i, card in rows do
			local col, line = (i - 1) % cols, (i - 1) // cols
			local alone = narrow and i == #rows
			local slot = wide / cols
			card.Frame.Position = UDim2.fromOffset(if alone then (wide - w) // 2 elseif narrow then math.floor(slot * col + (slot - w) / 2) else col * (w + B.Gap), line * (B.CardH + B.RowGap))
			card.Frame.Size = UDim2.fromOffset(w, B.CardH)
		end
	end
	place()
	shell.Fitted.Event:Connect(place)
	if type(latest) == "table" and latest.Rebirth then -- a ficha limpa ligada: o carimbo no telhado
		RebirthPanel.Button(shell, function()
			return latest
		end)
	end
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

	-- fecha sozinho se o jogador sair do terreno e de perto da esteira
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
