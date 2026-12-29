--[[
	BasePanel (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Painel "MINHA BASE": a janela é a casa, com telhas e chaminé no alto e o muro de tijolo na grama embaixo. Um botão só, MELHORAR, sobe tudo junto (a casa, o
	prédio, o muro, a máquina, a esteira e o que se ganha roubando: Shared/LevelRules). No cartão grande, a base de hoje e, maior, a do próximo nível, com as
	novidades dela (Shared/LevelNews) e o preço: enquanto falta dinheiro, o botão enche com o que a pessoa já tem. Embaixo, a escada dos 30 níveis, com a cor de
	cada minério: a casinha marca onde ela está, e o cadeado o que ainda não abriu (LevelBook.Open). Na coluna da direita, o fôlego e os três álbuns. No muro, o cofre
	enchendo, a renda e a segurança. Com o celular em pé, tudo em fila e a escada em dois lances.
	  BasePanel.Open(snapshot)   - só abre com o personagem dentro do próprio terreno ou perto da própria esteira; senão avisa GO_HOME
	  BasePanel.Update(snapshot) - chamado a cada State: recalcula textos, preços e botões
	  BasePanel.Close()
	  BasePanel.Offset(nível): Vector2                    onde o retrato do nível está na folha toy_niveis (Config.UI.Panel.Base.Levels)
	  BasePanel.Picture(pai, nome, props) -> (nível) -> () o retrato da base; devolve quem troca o nível. Sem a folha, a casinha de sempre
	Daqui também se abrem os álbuns: o visual da máquina (MintPanel), a estante (ShelfPanel) e os guardas da casa (GuardPanel).
	Fecha sozinho se o jogador sair de lá. O servidor confere tudo de novo (Buy).
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local Format = require(Shared:WaitForChild("Format"))
local Formulas = require(Shared:WaitForChild("Formulas"))
local LevelBook = require(Shared:WaitForChild("LevelBook"))
local LevelNews = require(Shared:WaitForChild("LevelNews"))
local LevelRules = require(Shared:WaitForChild("LevelRules"))
local Locale = require(Shared:WaitForChild("Locale"))
local MintLook = require(Shared:WaitForChild("MintLook"))
local PurchaseRules = require(Shared:WaitForChild("PurchaseRules"))
local TreadmillRules = require(Shared:WaitForChild("TreadmillRules"))

local UI = require(script.Parent:WaitForChild("UIKit"))
local GuardPanel = require(script.Parent:WaitForChild("GuardPanel"))
local MintPanel = require(script.Parent:WaitForChild("MintPanel"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local PrizeWords = require(script.Parent:WaitForChild("PrizeWords"))
local RebirthPanel = require(script.Parent:WaitForChild("RebirthPanel"))
local ShelfPanel = require(script.Parent:WaitForChild("ShelfPanel"))
local Skin = require(script.Parent:WaitForChild("Skin"))
local Toy = require(script.Parent:WaitForChild("Toy"))

local C = UI.Colors
local P = Config.UI.Panel
local B = P.Base
local LAST = Config.Farm.MaxLevel
local MIDDLE = Vector2.new(0.5, 0.5)
local NIGHT = Color3.fromHex("#1A2048") -- o que a cor de um degrau ainda não alcançado puxa

local BasePanel = {}

type Stand = { Frame: Frame, Show: (number) -> () }
type Chip = { Frame: Frame, Icon: ImageLabel, Machine: ImageLabel, Text: TextLabel }
type Side = { Button: TextButton, Text: TextLabel }
type State = {
	Shell: PanelKit.PanelShell, Alive: boolean, Paint: () -> (), Vault: TextLabel, Fill: (number, Color3?) -> (), Income: TextLabel, Security: TextLabel,
}

local latest: any = nil
local state: State? = nil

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

local function rgb(tone: { number }): Color3
	return Color3.fromRGB(tone[1], tone[2], tone[3])
end

---------------------------------------------------------------------
-- O retrato da base em cada nível
---------------------------------------------------------------------

function BasePanel.Offset(level: number): Vector2
	local L = B.Levels
	local at = math.clamp(math.floor(level), 1, LAST) - 1
	return Vector2.new(at % L.Cols * L.Cell, at // L.Cols * L.Cell)
end

function BasePanel.Picture(parent: Instance, name: string, props: { [string]: any }): (number) -> ()
	local drawn = (AssetIds.toy_niveis or "") ~= ""
	local label = Toy.Image(parent, name, if drawn then "toy_niveis" else "casa", props)
	label.ScaleType = Enum.ScaleType.Fit
	if drawn then
		label.ImageRectSize = Vector2.new(B.Levels.Cell, B.Levels.Cell)
	end
	return function(level: number)
		if drawn then
			label.ImageRectOffset = BasePanel.Offset(level)
		end
	end
end

---------------------------------------------------------------------
-- O cartão grande: a base de hoje, a do próximo nível, as novidades e o preço
---------------------------------------------------------------------

-- uma base em cima da placa dela, na cor do minério. `lines` = a placa em duas linhas (o nível e o minério); senão, tudo numa só
local function stand(card: Instance, name: string, lines: boolean): Stand
	local frame = UI.create("Frame", { Name = name, BackgroundTransparency = 1, ZIndex = 4, Parent = card })
	local paint = BasePanel.Picture(frame, "Picture", { AnchorPoint = Vector2.new(0.5, 1), ZIndex = 5 })
	local plate = Toy.Card(frame, { Name = "Plate", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromScale(0.5, 1), Radius = 12, ZIndex = 6 }, C.Action)
	local level = UI.label({ Name = "Level", AnchorPoint = MIDDLE, Text = "", Font = UI.TitleFont, StrokeThickness = 3, ZIndex = 7, Parent = plate })
	local ore = UI.label({ Name = "Ore", AnchorPoint = MIDDLE, Text = "", Font = UI.TitleFont, StrokeThickness = 2.5, Visible = lines, ZIndex = 7, Parent = plate })
	level.Position, level.Size = UDim2.new(0.5, 0, if lines then 0.32 else 0.46, 0), UDim2.new(1, -14, if lines then 0.52 else 0.64, 0)
	ore.Position, ore.Size = UDim2.new(0.5, 0, 0.7, 0), UDim2.new(1, -14, 0, 23)
	return { Frame = frame, Show = function(n: number)
		local kind = LevelRules.Ore(n)
		local word = Locale.T("ORE_" .. kind.Id)
		paint(n)
		Skin.Tone(plate, rgb(kind.Tone[1]))
		level.Text = if lines then Locale.T("BASE_LEVEL", { n = n }) else Locale.T("BASE_LEVEL_ORE", { n = n, ore = word })
		ore.Text = word
	end }
end

-- quem está em pé: `size` = o lugar dele (B.Now ou B.Next), `at` = o meio e o chão, `grow` = quanto cresce
local function place(one: Stand, size: any, at: Vector2, grow: number)
	local frame = one.Frame :: any
	local w, pic, plate = math.floor(size.W * grow), math.floor(size.Pic * grow), size.PlateH
	frame.AnchorPoint, frame.Position = Vector2.new(0.5, 1), UDim2.fromOffset(at.X, at.Y)
	frame.Size = UDim2.fromOffset(w, pic + plate - 6)
	frame.Plate.Size = UDim2.fromOffset(w, plate)
	frame.Picture.Size, frame.Picture.Position = UDim2.fromOffset(pic, pic), UDim2.new(0.5, 0, 1, 8 - plate)
end

-- o desenho de cada novidade
local ICONS: { [string]: string } = {
	Shed = "mi_base", Storey = "mi_base", Balcony = "mi_base", Back = "mi_base", Roof = "mi_estrela", Wall = "cercado", Belt = "esteira", Income = "farm", Loot = "mi_golpes",
}

local function chip(card: Instance, i: number): Chip
	local frame = UI.create("Frame", { Name = "News" .. i, BackgroundColor3 = C.Ink, BackgroundTransparency = 0.4, Skin = false, ZIndex = 4, Parent = card }, { UI.corner(14) })
	local at = UDim2.new(0, 28, 0.5, 0)
	local icon = PanelKit.Sticker(frame, "Icon", "mi_base", at, B.ChipH - 6, 5)
	local machine = MintPanel.Picture(frame, 1, { AnchorPoint = MIDDLE, Position = at, Size = UDim2.fromOffset(B.ChipH, B.ChipH), ZIndex = 5 })
	local text = UI.label({
		Name = "Text", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, 58, 0.5, -2), Size = UDim2.new(1, -62, 1, -4), Text = "", Font = UI.TitleFont, TextScaled = false, TextSize = 24, TextWrapped = true, StrokeThickness = 2.5,
		TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 6, Parent = frame,
	})
	return { Frame = frame, Icon = icon, Machine = machine, Text = text }
end

local function number(n: number): string -- 5,5 / 5.5: um número pequeno com a casa decimal; o grande, curto
	return if n < 10 and n % 1 >= 0.05 then Format.Number(n, 1, "", if Locale.Language() == "pt" then "," else ".") else Format.Short(n)
end

-- o bônus da máquina dele (Game/Bonus, no State)
local function bonus(): number
	local b = if type(latest) == "table" then latest.Bonus else nil
	return if type(b) == "table" then tonumber(b.Farm) or 1 else 1
end

-- escreve as novidades e as arruma: duas por linha; com uma ou duas, cada uma na sua. Devolve a altura que elas tomaram
local function tell(chips: { Chip }, news: { LevelNews.News }, level: number, x: number, y: number, wide: number): number
	local cols, gap = if #news > 2 then 2 else 1, 8
	for i, one in chips do
		local item = news[i]
		one.Frame.Visible = item ~= nil
		if item then
			local id = item.Id
			local machine = id == "Income" and AssetIds.toy_maquinas ~= nil -- a máquina que esse nível traz
			one.Icon.Visible, one.Machine.Visible = not machine, machine
			one.Icon.Image = AssetIds[ICONS[id]] or ""
			one.Machine.ImageRectOffset = MintPanel.Offset(MintLook.Stage(level))
			one.Text.Text = Locale.T("BASE_NEWS_" .. id, { n = if id == "Income" then PanelKit.Money((item.N or 0) * bonus()) else number(item.N or 0) })
			one.Text.TextColor3 = if id == "Income" then C.Gain elseif id == "Loot" then C.Action else C.White
			local alone = cols == 1 or (i == #news and #news % 2 == 1)
			local w = if alone then wide else (wide - gap) // 2
			one.Frame.Position = UDim2.fromOffset(x + (if cols == 2 and i % 2 == 0 then w + gap else 0), y + (i - 1) // cols * (B.ChipH + gap))
			one.Frame.Size = UDim2.fromOffset(w, B.ChipH)
			one.Text.TextSize = if alone then 32 else 22 -- (com 22, duas linhas cabem na altura dela: "NEW FLOOR" quebra)
		end
	end
	return math.ceil(#news / cols) * (B.ChipH + gap) - gap
end

type Hero = { Frame: Frame, Button: TextButton, Paint: () -> (), Place: (number, number, boolean) -> () }

local function hero(body: Instance): Hero
	local card = Toy.Card(body, { Name = "Hero", ZIndex = 3 }, "Raro")
	-- os raios saem de trás da base do próximo nível: um pedaço da imagem com o meio dela ali
	local rays = Toy.Image(card, "Rays", "kit_raios", { Size = UDim2.new(1, 0, 1, -6), ImageTransparency = 0.82, ScaleType = Enum.ScaleType.Stretch, ZIndex = 1 })
	UI.corner(Config.UI.Kit.Card.Radius).Parent = rays
	local next = stand(card, "Next", false)
	local now = stand(card, "Now", true)
	local arrow = PanelKit.Sticker(card, "Arrow", "mi_seta", UDim2.new(), B.Arrow, 6)
	local chips = {}
	for i = 1, 4 do
		chips[i] = chip(card, i)
	end
	-- o preço: o botão enche com o que a pessoa já tem na carteira
	local button: TextButton, word: TextLabel
	button, word = UI.button({ Name = "Upgrade", Size = UDim2.fromOffset(B.Side, B.ButtonH), BackgroundColor3 = C.Gray, ZIndex = 5, Parent = card }, "", function()
		if PanelKit.Buy(button, "Level", nil, latest) and card.Parent then
			UI.pulse(next.Frame, 0.06)
		end
	end)
	local room = UI.create("Frame", { Name = "Saved", Position = UDim2.fromOffset(5, 5), Size = UDim2.new(1, -10, 1, -16), BackgroundTransparency = 1, ZIndex = 1, Parent = button })
	local saved = UI.create("Frame", { Name = "Fill", BackgroundColor3 = C.White, BorderSizePixel = 0, Skin = false, ZIndex = 1, Parent = room }, { UI.corner(10), UI.create("UIGradient", { Rotation = 90, Color = ColorSequence.new(Skin.Pair(C.Buy)) }) })
	word.AnchorPoint, word.Position, word.Size, word.TextXAlignment = Vector2.new(0, 0.5), UDim2.new(0, 14, 0.46, 0), UDim2.new(0.58, -34, 0, 38), Enum.TextXAlignment.Center
	local tag = UI.create("Frame", { Name = "Tag", AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, -12, 0.46, 0), Size = UDim2.new(0.42, -4, 0, 54), BackgroundColor3 = C.Ink, BackgroundTransparency = 0.25, Skin = false, ZIndex = 5, Parent = button }, { UI.corner(14) })
	local price = UI.label({ Name = "Price", AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, -16, 0, 40), Text = "", Font = UI.TitleFont, TextColor3 = C.Action, StrokeThickness = 3, ZIndex = 6, Parent = tag })
	-- no último nível que está aberto, no lugar do botão
	local top = Toy.Card(card, { Name = "Top", ZIndex = 5 }, "Noite")
	local topText = UI.label({ Name = "Text", AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.34), Size = UDim2.new(1, -24, 0, 34), Text = Locale.T("BASE_TOP"), Font = UI.TitleFont, TextColor3 = C.Action, StrokeThickness = 3, ZIndex = 6, Parent = top })
	local soon = UI.label({ Name = "Soon", AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.7), Size = UDim2.new(1, -24, 0, 25), Text = Locale.T("BASE_SOON"), StrokeThickness = 2, ZIndex = 6, Parent = top })

	local shape = { W = 0, H = 0, Tall = false }
	local function arrange() -- (depende também de haver próximo nível: com um só, ele fica no meio)
		local w, h, tall = shape.W, shape.H, shape.Tall
		local level = LevelRules.Level(latest)
		local up = LevelRules.Next(level)
		local grow, side = if tall then B.Grow else 1, if tall then w - 28 else B.Side
		local wide = B.Now.W * grow + B.Next.W * grow + 20 -- as duas bases e a seta entre elas
		local left = if tall then (w - wide) // 2 else math.max(14, (w - side - 14 - wide) // 2)
		local ground = if tall then math.floor(B.Next.Pic * grow) + B.Next.PlateH + 12 else h - 18
		place(next, B.Next, Vector2.new(left + wide - B.Next.W * grow / 2, ground), grow)
		if up then
			place(now, B.Now, Vector2.new(left + B.Now.W * grow / 2, ground), grow)
		else
			place(now, { W = B.Next.W, Pic = B.Next.Pic - 14, PlateH = B.Now.PlateH }, Vector2.new(left + wide / 2, ground), grow)
		end
		local cx, cy = if up then left + wide - B.Next.W * grow / 2 else left + wide / 2, ground - B.Next.PlateH - B.Next.Pic * grow / 2
		local zoom = math.max(cx, w - cx, cy, h - cy) / 256 -- a imagem tem 512 de lado
		rays.ImageRectOffset, rays.ImageRectSize = Vector2.new(256 - cx / zoom, 256 - cy / zoom), Vector2.new(w / zoom, h / zoom)
		next.Frame.Visible, arrow.Visible = up ~= nil, up ~= nil
		arrow.Position = UDim2.fromOffset(left + B.Now.W * grow + 6 * grow, ground - B.Now.PlateH - B.Now.Pic * grow * 0.5)
		local x, y = if tall then 14 else w - side - 14, if tall then ground + 16 else 14
		local news = if up then LevelNews.Of(up, TreadmillRules.TierOf(latest)) else LevelNews.Has(level)
		local took = tell(chips, news, up or level, x, y, side)
		local low = if tall then y + 2 * B.ChipH + 8 + 14 else h - 18 - B.ButtonH -- o botão não anda com o número de novidades
		if took < 2 * B.ChipH then -- uma linha só: no meio do lugar das duas
			tell(chips, news, up or level, x, y + (B.ChipH + 8) // 2, side)
		end
		button.Position, button.Size = UDim2.fromOffset(x, low), UDim2.fromOffset(side, B.ButtonH)
		top.Position, top.Size = UDim2.fromOffset(x, low), UDim2.fromOffset(side, B.ButtonH)
	end
	return {
		Frame = card, Button = button,
		Place = function(w: number, h: number, tall: boolean)
			shape = { W = w, H = h, Tall = tall }
			arrange()
		end,
		Paint = function()
			local snap = latest
			local level = LevelRules.Level(snap)
			local up, cost = LevelRules.Next(level)
			now.Show(level)
			button.Visible, top.Visible = up ~= nil, up == nil
			soon.Visible = level < LAST
			topText.Position = UDim2.fromScale(0.5, if level < LAST then 0.34 else 0.48)
			if up then
				next.Show(up)
				local valid = PurchaseRules.Validate(snap, "Level", nil) == true
				PanelKit.Style(button, word, if valid then "green" else "gray", Locale.T("BASE_UP"))
				price.Text = PanelKit.Money(cost or 0)
				local part = if valid or not cost or cost <= 0 then 0 else math.clamp((tonumber(snap.Wallet) or 0) / cost, 0, 1)
				saved.Visible = part > 0.02
				saved.Size = UDim2.fromScale(math.max(0.06, part), 1)
			end
			arrange()
		end,
	}
end

---------------------------------------------------------------------
-- A escada dos 30 níveis
---------------------------------------------------------------------

type Stairs = { Frame: Frame, Paint: () -> (), Place: (number, number, number) -> () }

local function stairs(body: Instance): Stairs
	local frame = UI.create("Frame", { Name = "Stairs", BackgroundTransparency = 1, ZIndex = 3, Parent = body })
	local steps: { { Frame: Frame, Shade: UIGradient, Edge: UIStroke, Ore: any, Index: number } } = {}
	for n = 1, LAST do
		local ore, index = LevelRules.Ore(n)
		local shade = UI.create("UIGradient", { Rotation = 90 })
		local edge = UI.border(C.Ink, 2)
		local step = UI.create("Frame", { Name = "Step" .. n, AnchorPoint = Vector2.new(0, 1), BackgroundColor3 = C.White, Skin = false, ZIndex = 4, Parent = frame }, { UI.corner(5), edge, shade })
		steps[n] = { Frame = step, Shade = shade, Edge = edge, Ore = ore, Index = index }
	end
	local locks: { ImageLabel } = {} -- um cadeado por minério, no meio dos degraus que ainda não abriram
	for i in LevelBook.Ores do
		locks[i] = Toy.Image(frame, "Lock" .. i, "mi_cadeado", { AnchorPoint = MIDDLE, Size = UDim2.fromOffset(B.Lock, B.Lock), ScaleType = Enum.ScaleType.Fit, Visible = false, ZIndex = 7 })
	end
	local marker = Toy.Image(frame, "Here", "mi_base", { AnchorPoint = Vector2.new(0.5, 1), Size = UDim2.fromOffset(B.Marker, B.Marker), ScaleType = Enum.ScaleType.Fit, ZIndex = 8 })
	local goal = UI.label({ Name = "Goal", AnchorPoint = Vector2.new(0.5, 1), Text = "", Font = UI.TitleFont, StrokeThickness = 3, ZIndex = 7, Parent = frame })
	local spots: { { X: number, Y: number, W: number, H: number } } = {} -- cada degrau: o lado esquerdo, o chão, a largura e a altura

	local function mark() -- a casinha, os cadeados e o nome do próximo minério, por cima dos degraus
		local level = LevelRules.Level(latest)
		local here = spots[level]
		if not here then
			return
		end
		marker.Position = UDim2.fromOffset(here.X + here.W / 2, here.Y - here.H + 5)
		local first: { [number]: number }, last: { [number]: number } = {}, {}
		for n = math.max(LevelBook.Open, level) + 1, LAST do
			local index = steps[n].Index
			first[index], last[index] = first[index] or n, n
		end
		for i, lock in locks do
			local a, z = spots[first[i] or 0], spots[last[i] or 0]
			lock.Visible = a ~= nil
			if a and z then
				lock.Position = UDim2.fromOffset((a.X + z.X + z.W) / 2, a.Y - (a.H + z.H) / 4)
			end
		end
		local ore, index = LevelNews.NextOre(level)
		goal.Visible = ore ~= nil
		if ore and index then
			local a, z = spots[ore.From], spots[ore.From + LevelRules.Steps(index) - 1]
			goal.Text = Locale.T("ORE_" .. ore.Id)
			goal.TextColor3 = rgb(ore.Tone[2]):Lerp(C.White, 0.3)
			local wide = z.X + z.W - a.X + 12 -- começa no primeiro degrau dele: a casinha pode estar logo antes
			goal.Position, goal.Size = UDim2.fromOffset(a.X + wide / 2, z.Y - z.H - 1), UDim2.fromOffset(wide, 24)
		end
	end

	return {
		Frame = frame, Paint = function()
			local level = LevelRules.Level(latest)
			for n, step in steps do
				local far = if n <= level then 0 elseif n <= LevelBook.Open then 0.2 else 0.36
				step.Shade.Color = ColorSequence.new(rgb(step.Ore.Tone[2]):Lerp(NIGHT, far), rgb(step.Ore.Tone[1]):Lerp(NIGHT, far))
				step.Edge.Color = if n == level + 1 and n <= LevelBook.Open then C.White else C.Ink -- o próximo, contornado
				step.Frame.ZIndex = if n == level + 1 then 5 else 4
			end
			mark()
		end,
		-- lines = em quantos lances: na tela larga, um; em pé, dois (cada um começa num minério)
		Place = function(w: number, h: number, lines: number)
			local pad, tall = 14, h / lines
			local from = 1
			for line = 1, lines do
				local till = LAST
				if line < lines then -- o minério que cruza a metade fica inteiro no lance de cima
					local ore, index = LevelRules.Ore(LAST * line // lines - 1)
					till = ore.From + LevelRules.Steps(index) - 1
				end
				local count = till - from + 1
				local breaks = steps[till].Index - steps[from].Index
				local each = (w - 2 * pad - breaks * B.Split) / count
				for n = from, till do
					local x = pad + (n - from) * each + (steps[n].Index - steps[from].Index) * B.Split
					local high = B.Step[1] + (B.Step[2] - B.Step[1]) * (n - from) / math.max(1, count - 1) * (if lines > 1 then 0.82 else 1) -- em dois lances, a casinha do de baixo não encosta no de cima
					spots[n] = { X = x, Y = math.floor(line * tall) - 4, W = each - 3, H = high }
					steps[n].Frame.Position, steps[n].Frame.Size = UDim2.fromOffset(math.floor(x + 0.5), spots[n].Y), UDim2.fromOffset(math.floor(each - 2.5), math.floor(high))
				end
				from = till + 1
			end
			mark()
		end,
	}
end

---------------------------------------------------------------------
-- A coluna da direita: o fôlego e os álbuns
---------------------------------------------------------------------

-- um botão do lado: o desenho saindo por cima e a palavra (ou o preço) no pé
local function side(body: Instance, name: string, icon: string, text: string, onClick: () -> ()): Side
	local button, label = UI.button({ Name = name, Tone = "Noite", ZIndex = 4, Parent = body }, text, onClick)
	PanelKit.Sticker(button, "Icon", icon, UDim2.new(0.5, 0, 0.36, 0), 62, 5)
	label.AnchorPoint, label.Position, label.Size, label.ZIndex = Vector2.new(0.5, 1), UDim2.new(0.5, 0, 1, -7), UDim2.new(1, -8, 0, 26), 6
	return { Button = button, Text = label }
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

local function refresh()
	local s, snap = state, latest
	if not s or type(snap) ~= "table" then
		return
	end
	local vault, cap = tonumber(snap.Vault) or 0, tonumber(snap.VaultCap) or 0
	s.Vault.Text = PrizeWords.Money(vault) .. " / " .. PanelKit.Money(cap)
	local full = if cap > 0 then math.clamp(vault / cap, 0, 1) else 0
	s.Fill(full, if full >= 1 then C.Danger else C.Action) -- cheio: hora de esvaziar
	s.Income.Text = "+" .. PanelKit.Money(tonumber(snap.Income) or 0) .. "/s"
	s.Security.Text = PanelKit.Full(snap.Security or 0)
	s.Paint()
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
	local vault, vaultHost = stat(stats, "Vault", 0.01, 0.48, "cofre", C.White)
	local _, fill = Toy.Tube(vaultHost, { Name = "Track", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, B.StatsH + 2, 0.5, 0), Size = UDim2.new(1, -B.StatsH - 22, 0, 40), ZIndex = 5 }, C.Action)
	vault.Size, vault.TextXAlignment = UDim2.new(1, -B.StatsH - 34, 0, 24), Enum.TextXAlignment.Center
	local income = stat(stats, "Income", 0.5, 0.31, "malote", C.Gain)
	local security = stat(stats, "Security", 0.82, 0.17, "escudo", C.White)

	-- o miolo rola se um dia não couber (a tela mais baixa que as de hoje)
	local list = PanelKit.Scroller({ Name = "Rows", Position = UDim2.fromOffset(-6, B.Top - 8), ZIndex = 3, Parent = shell.Body }, {
		UI.create("UIPadding", { PaddingLeft = UDim.new(0, 6), PaddingTop = UDim.new(0, 8), PaddingRight = UDim.new(0, 6), PaddingBottom = UDim.new(0, 4) }),
	})
	local big = hero(list)
	local climb = stairs(list)
	local breath: Side
	breath = side(list, "Stamina", "folego", "", function()
		PanelKit.Buy(breath.Button, "Stamina", nil, latest)
	end)
	local rail = { breath }
	table.insert(rail, side(list, "Shelf", "mi_album", Locale.T("SHELF_LOOK"), function() -- a coleção da estante de troféus
		ShelfPanel.Open(latest)
	end))
	table.insert(rail, side(list, "Look", "mi_dinheiro", Locale.T("MINT_LOOK"), function() -- trocar o visual da máquina
		MintPanel.Open(latest)
	end))
	if Config.HomeGuards.On then
		table.insert(rail, side(list, "Guards", "mi_guardas", Locale.T("GUARDS_LOOK"), function() -- quem toma conta: o cachorro do quintal e o segurança do salão
			GuardPanel.Open(latest)
		end))
	end

	local function arrange()
		local wide, high = shell.Room()
		local tall = shell.Panel.Size.X.Offset < B.NarrowW
		local gap = B.Gap
		high -= B.Top + B.Foot
		list.Size = UDim2.new(1, 12, 0, high + 12)
		built(shell.Panel.Size)
		if tall then -- em fila: o cartão, a escada em dois lances e os botões do lado um do outro
			local card = high - 2 * B.StairsH - B.RailTall - 2 * gap
			big.Frame.Size = UDim2.fromOffset(wide, card)
			big.Place(wide, card, true)
			climb.Frame.Position, climb.Frame.Size = UDim2.fromOffset(0, card + gap), UDim2.fromOffset(wide, 2 * B.StairsH)
			climb.Place(wide, 2 * B.StairsH, 2)
			local w = (wide - (#rail - 1) * gap) / #rail
			for i, one in rail do
				one.Button.Position, one.Button.Size = UDim2.fromOffset(math.floor((i - 1) * (w + gap)), high - B.RailTall), UDim2.fromOffset(math.floor(w), B.RailTall)
			end
		else
			local w, card = wide - B.Rail - gap, high - B.StairsH - gap
			big.Frame.Size = UDim2.fromOffset(w, card)
			big.Place(w, card, false)
			climb.Frame.Position, climb.Frame.Size = UDim2.fromOffset(0, card + gap), UDim2.fromOffset(w, B.StairsH)
			climb.Place(w, B.StairsH, 1)
			local h = (high - (#rail - 1) * 10) / #rail
			for i, one in rail do
				one.Button.Position, one.Button.Size = UDim2.fromOffset(w + gap, math.floor((i - 1) * (h + 10))), UDim2.fromOffset(B.Rail, math.floor(h))
			end
		end
	end
	arrange()
	shell.Fitted.Event:Connect(arrange)
	if latest.Rebirth then -- a ficha limpa ligada: o carimbo na faixa, ao lado do X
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
	local queue: { GuiObject } = { big.Frame, climb.Frame }
	for _, one in rail do
		table.insert(queue, one.Button)
	end
	UI.queue(queue, 0.05)

	state = {
		Shell = shell, Vault = vault, Fill = fill, Income = income, Security = security, Alive = true,
		Paint = function()
			big.Paint()
			climb.Paint()
			local valid = PurchaseRules.Validate(latest, "Stamina", nil) == true
			local cost = Formulas.UpgradeCost("Stamina", (tonumber(latest.Stamina) or 0) + 1)
			PanelKit.Style(breath.Button, breath.Text, if valid then "green" else "gray", if cost then PanelKit.Money(cost) else Locale.T("BASE_MAX"))
			Skin.Tone(breath.Button, "Noite")
			breath.Text.TextColor3 = if valid then C.Gain elseif cost then C.Mute else C.Action
		end,
	}
	refresh()

	-- fecha sozinho se o jogador sair do terreno e de perto da esteira
	local mine = state :: State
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
