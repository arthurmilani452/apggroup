--[[
	BasePanel (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Painel "MINHA BASE": a janela é a casa, com telhas e chaminé no alto e o muro de tijolo na grama embaixo. Um cartão por melhoria (Casa, Cercado,
	Farm, Esteira, Fôlego): o desenho saindo da janela dele, o nível na bolinha e na barra, o que o próximo nível dá e o preço pendurado no pé (verde:
	dá para comprar). No muro, o cofre enchendo, a renda e a segurança. Com o celular em pé ficam dois por linha. A Esteira mostra o tier (1 a 5) e
	compra o próximo.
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
local Skin = require(script.Parent:WaitForChild("Skin"))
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

type RowUi = { Kind: string, Gain: string, Frame: Frame, Level: TextLabel, Fill: (number, Color3?, number?) -> (), Next: TextLabel, Button: TextButton, Price: TextLabel, Machine: ImageLabel? }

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

-- até onde a melhoria vai
local function most(kind: string, level: number): number
	while Formulas.UpgradeCost(kind, level + 1) do
		level += 1
	end
	return level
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
		card.Fill(level / math.max(1, most(card.Kind, level)), if top then C.Action else C.Gain)
		card.Next.Text = UI.upper(Locale.T("BASE_NEXT_" .. card.Gain, { n = gives(card.Kind, if top then level else level + 1) }))
		PanelKit.Style(card.Button, card.Price, if valid then "green" else "gray", if top then Locale.T("BASE_MAX") else PanelKit.Money(price or 0))
		if top then -- pronto: a plaquinha escura com a letra dourada, em vez de um botão desligado
			Skin.Tone(card.Button, "Noite")
		end
		card.Price.TextColor3 = if top then C.Action else C.White
	end
end

-- os botões que abrem um álbum, na soleira da janela de cada um
local ALBUMS: { [string]: { Name: string, Text: string, Open: () -> () } } = {
	House = { Name = "Shelf", Text = "SHELF_LOOK", Open = function() -- a coleção da estante de troféus
		ShelfPanel.Open(latest)
	end },
	Farm = { Name = "Look", Text = "MINT_LOOK", Open = function() -- trocar o visual da máquina
		MintPanel.Open(latest)
	end },
	Fence = if Config.HomeGuards.On then { Name = "Guards", Text = "GUARDS_LOOK", Open = function() -- quem toma conta: o cachorro do quintal e o segurança do salão
		GuardPanel.Open(latest)
	end } else nil :: any,
}

local function buildCard(list: Instance, order: number, def: any): RowUi
	local frame = UI.create("Frame", { Name = "Row" .. def.Kind, BackgroundTransparency = 1, ZIndex = 4, Parent = list })
	local paper = Toy.Card(frame, { Name = "Paper", Size = UDim2.new(1, 0, 1, -B.ButtonH // 2), ZIndex = 3 }, B.Tones[def.Kind])
	Toy.Dots(paper, 96)
	-- a janela da casa, com o desenho saindo dela
	Toy.Image(frame, "Window", "toy_janela_" .. order, { AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 10), Size = UDim2.fromOffset(B.Window, B.Window), ZIndex = 4 })
	local middle = UDim2.new(0.5, 0, 0, 10 + B.Window * 0.45)
	local machine: ImageLabel? = nil
	if def.Kind == "Farm" and AssetIds.toy_maquinas then
		machine = MintPanel.Picture(frame, 1, { AnchorPoint = Vector2.new(0.5, 0.5), Position = middle, Size = UDim2.fromOffset(B.Machine, B.Machine), ZIndex = 5 })
	elseif AssetIds[def.Icon] then
		PanelKit.Sticker(frame, "Icon", def.Icon, middle, B.Icon, 5)
	else
		UI.label({ Name = "Icon", Position = UDim2.fromOffset(20, 30), Size = UDim2.new(1, -40, 0, 60), Text = Locale.T("BASE_ICON_" .. def.Kind), ZIndex = 5, Parent = frame })
	end
	local badge = UI.create("Frame", {
		Name = "Badge", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(22, 26), Size = UDim2.fromOffset(46, 46), BackgroundColor3 = C.Action, Skin = false, ZIndex = 7, Parent = frame,
	}, { UI.corner(99), UI.border(C.Ink, 4) })
	local level = UI.label({ Name = "Level", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, -6, 0, 30), Text = "", Font = UI.TitleFont, StrokeThickness = 3, ZIndex = 8, Parent = badge })
	local top = B.Window + 20
	UI.label({ Name = "Title", Position = UDim2.fromOffset(8, top), Size = UDim2.new(1, -16, 0, 32), Text = UI.upper(Locale.T("BASE_ROW_" .. def.Kind)), Font = UI.TitleFont, StrokeThickness = 4, ZIndex = 5, Parent = frame })
	local _, fill = Toy.Tube(frame, { Name = "Track", Position = UDim2.fromOffset(16, top + 38), Size = UDim2.new(1, -32, 0, B.TubeH), ZIndex = 5 }, C.Gain)
	local nextLabel = UI.label({
		Name = "Next", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -B.ButtonH - 7), Size = UDim2.new(1, -24, 0, 36), BackgroundColor3 = C.Ink, BackgroundTransparency = 0.35, Text = "", Font = UI.TitleFont,
		TextScaled = false, TextSize = 26, TextColor3 = C.Gain, StrokeThickness = 0, ZIndex = 5, Parent = frame,
	})
	UI.corner(10).Parent = nextLabel
	local button: TextButton, price: TextLabel
	button, price = UI.button({
		Name = "Upgrade", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromScale(0.5, 1), Size = UDim2.new(1, -20, 0, B.ButtonH), BackgroundColor3 = C.Gray, ZIndex = 6, Parent = frame,
	}, "", function()
		if PanelKit.Buy(button, def.Kind, nil, latest) and frame.Parent then
			UI.pulse(badge, 0.4) -- subiu de nível
		end
	end)
	local album = ALBUMS[def.Kind]
	if album then
		UI.button({
			Name = album.Name, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0.5, 0, 0, B.Window - 18), Size = UDim2.fromOffset(B.LookW, B.LookH), Tone = "Noite", ZIndex = 7, Parent = frame,
		}, Locale.T(album.Text), album.Open)
		local hit = UI.create("TextButton", { -- o dedo também acerta no desenho
			Name = "Hit", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 10), Size = UDim2.fromOffset(B.Window, B.Window), BackgroundTransparency = 1, Text = "", AutoButtonColor = false, Selectable = false, ZIndex = 6, Parent = frame,
		})
		hit.Activated:Connect(album.Open)
	end
	return { Kind = def.Kind, Gain = def.Gain, Frame = frame, Level = level, Fill = fill, Next = nextLabel, Button = button, Price = price, Machine = machine }
end

-- a casa em volta: as telhas penduradas na faixa, a chaminé atrás dela e, no pé, o muro de tijolo na grama. O muro vem em duas metades, cada uma com a
-- ponta do seu lado: na tela estreita some o meio, e nada fica espremido
local function house(shell: PanelKit.PanelShell)
	local panel = shell.Panel
	local T, H, W = B.Tiles, B.Chimney, B.Lawn
	Toy.Image(panel, "Tiles", "toy_telhado", {
		Position = UDim2.fromOffset(-T.Over, T.Y), Size = UDim2.new(1, 2 * T.Over, 0, T.H), ImageRectOffset = Vector2.new(20, 206 - T.Cut), ImageRectSize = Vector2.new(980, T.Cut), ScaleType = Enum.ScaleType.Stretch, ZIndex = 4,
	})
	local stack = Toy.Image(panel, "Chimney", "toy_telhado", {
		AnchorPoint = Vector2.new(0.5, 0), ImageRectOffset = Vector2.new(H.Rect[1], H.Rect[2]), ImageRectSize = Vector2.new(H.Rect[3], H.Rect[4]), ScaleType = Enum.ScaleType.Stretch, ZIndex = 0,
	})
	local left = Toy.Image(panel, "LawnLeft", "toy_grama", { AnchorPoint = Vector2.new(0, 1), Position = UDim2.new(0, -W.Over, 1, W.Drop), Size = UDim2.new(0.5, W.Over, 0, W.H), ScaleType = Enum.ScaleType.Stretch, ZIndex = 3 })
	local right = Toy.Image(panel, "LawnRight", "toy_grama", { AnchorPoint = Vector2.new(1, 1), Position = UDim2.new(1, W.Over, 1, W.Drop), Size = UDim2.new(0.5, W.Over, 0, W.H), ScaleType = Enum.ScaleType.Stretch, ZIndex = 3 })
	return function(size: UDim2) -- o tamanho da janela
		-- da chaminé aparecem sempre o chapéu e um palmo de tijolo (Show); o que muda, com a folga até a beira da tela, é o tamanho dela
		local scale, kit = UI.currentScale(), Config.UI.Kit
		local top = -kit.Band.Rise - kit.Edge / scale -- a beirada da faixa (o contorno não encolhe junto com a janela)
		local free = (UI.viewport().Y / scale - size.Y.Offset) / 2 + B.Low + top - H.Clear / scale
		local k = math.clamp(free / H.Show, H.Min, H.Max)
		stack.Position, stack.Size = UDim2.new(H.X, 0, 0, top - H.Show * k), UDim2.fromOffset(H.Rect[3] * k, H.Rect[4] * k)
		local half = math.min(510, math.floor((size.X.Offset / 2 + W.Over) * 130 / W.H))
		left.ImageRectOffset, left.ImageRectSize = Vector2.new(0, 0), Vector2.new(half, 130)
		right.ImageRectOffset, right.ImageRectSize = Vector2.new(1020 - half, 0), Vector2.new(half, 130)
	end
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
		Low = B.Low,
		Title = Locale.T("BASE_TITLE"),
		Theme = "casa",
		OnClose = function()
			if state and state.Shell == shell then
				state.Alive = false
				state = nil
			end
		end,
	})

	local built = house(shell)
	-- cofre / renda / segurança, no muro de tijolo
	local stats = UI.create("Frame", { Name = "Stats", AnchorPoint = Vector2.new(0, 1), Position = UDim2.new(0, 0, 1, B.StatsH - B.Foot + 14), Size = UDim2.new(1, 0, 0, B.StatsH), BackgroundTransparency = 1, ZIndex = 5, Parent = shell.Body })
	local vault, vaultHost = stat(stats, "Vault", 0.01, 0.5, "cofre", C.White)
	local track, fill = Toy.Tube(vaultHost, { Name = "Track", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, B.StatsH + 2, 0.5, 0), Size = UDim2.new(1, -B.StatsH - 22, 0, 40), ZIndex = 5 }, C.Action)
	vault.Size, vault.TextXAlignment = UDim2.new(1, -B.StatsH - 34, 0, 24), Enum.TextXAlignment.Center
	local income = stat(stats, "Income", 0.52, 0.26, "malote", C.Gain)
	local security = stat(stats, "Security", 0.79, 0.2, "escudo", C.White)
	track:SetAttribute("Full", 0)

	local list = PanelKit.Scroller({ Name = "Rows", Position = UDim2.fromOffset(-6, B.Top - 6), ZIndex = 3, Parent = shell.Body }, {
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
		local w = if narrow then math.min(B.CardW, (wide - B.Gap) // 2) else (wide - (cols - 1) * B.Gap) // cols
		list.Size = UDim2.new(1, 12, 0, high - B.Top - B.Foot + 12)
		built(shell.Panel.Size)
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
	if type(latest) == "table" and latest.Rebirth then -- a ficha limpa ligada: o carimbo na faixa, ao lado do X
		local spot = UI.create("Frame", { Name = "Stamp", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(1, -B.Stamp.X, 0, B.Stamp.Y), Size = UDim2.fromOffset(0, 0), BackgroundTransparency = 1, ZIndex = 9, Parent = shell.Panel })
		local still = { Event = { Connect = function() end } } -- o lugar é o da faixa: ele não acompanha a janela
		RebirthPanel.Button({ Panel = spot, Fitted = still } :: any, function()
			return latest
		end)
		local stamp = spot:FindFirstChildWhichIsA("GuiButton")
		if stamp then
			stamp.Position = UDim2.fromScale(0, 0)
		end
	end
	local frames = {}
	for i, card in rows do
		frames[i] = card.Frame
	end
	UI.queue(frames, 0.05)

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
