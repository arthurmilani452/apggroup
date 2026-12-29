--[[
	MintPanel (ModuleScript em StarterPlayer > StarterPlayerScripts)
	O visual da máquina de dinheiro: as 15 (Config.PlotLook.Mint). De um lado a escolhida, grande, em cima da esteira por onde a fita de notas sai, com o
	nome e o botão USAR; do outro, as que abrem pelo nível da base e, na prateleira de baixo, as que abrem com entregas, com a barra do que falta. A que
	ainda não abriu aparece em sombra, com o que ela pede. Só muda a cara: a renda é a do nível. Quem confere é o servidor (Buy "MintLook", as regras no
	PurchaseRules).
	  MintPanel.Open(snapshot)
	  MintPanel.Update(snapshot)
	  MintPanel.Picture(parent, stage, props): ImageLabel   a foto de uma máquina (uma parte da imagem toy_maquinas, 4 por 4)
	  MintPanel.Offset(stage): Vector2                      onde ela está na imagem
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local MintLook = require(Shared:WaitForChild("MintLook"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local Skin = require(script.Parent:WaitForChild("Skin"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local MintPanel = {}

local C = UI.Colors
local L = Config.UI.Mint
local STAGES = Config.PlotLook.Mint.Stages
local SHADE = Color3.fromHex("#11152F") -- a sombra das que ainda não abriram
local NOTE = { "#5BE08A", "#23A45B", "#0F6B38" } -- a nota: o papel (de cima para baixo) e o desenho dela

type Tile = { Stage: number, Button: TextButton, Picture: ImageLabel, Need: TextLabel, Lock: ImageLabel, Tag: Frame }

local latest: any = nil
local shell: PanelKit.PanelShell? = nil
local repaint: (() -> ())? = nil

local function color(stage: number): Color3
	local rgb = STAGES[stage].Color
	return Color3.fromRGB(rgb[1], rgb[2], rgb[3])
end

local function current(snap: any): number
	return MintLook.Stage(tonumber(snap.Farm) or 1, tonumber(snap.MintLook), tonumber(snap.Delivered))
end

local function open(snap: any, stage: number): boolean
	return MintLook.Unlocked(stage, tonumber(snap.Farm) or 1, tonumber(snap.Delivered))
end

function MintPanel.Offset(stage: number): Vector2
	return Vector2.new((stage - 1) % 4 * L.Cell, (stage - 1) // 4 * L.Cell)
end

function MintPanel.Picture(parent: Instance, stage: number, props: { [string]: any }): ImageLabel
	local label = Toy.Image(parent, "Picture", "toy_maquinas", props)
	label.ScaleType = Enum.ScaleType.Fit
	label.ImageRectSize = Vector2.new(L.Cell, L.Cell)
	label.ImageRectOffset = MintPanel.Offset(stage)
	return label
end

function MintPanel.Update(snapshot: any)
	if type(snapshot) == "table" then
		latest = snapshot
		if shell and repaint then
			repaint()
		end
	end
end

-- uma nota de dinheiro, desenhada com quadros: o papel verde, o fio de dentro e a bolinha com o cifrão
local function note(parent: Instance, center: UDim2, wide: number, tilt: number, z: number)
	local tall = math.floor(wide * 0.54)
	local paper = UI.create("Frame", { Name = "Note", AnchorPoint = Vector2.new(0.5, 0.5), Position = center, Size = UDim2.fromOffset(wide, tall), Rotation = tilt, BackgroundColor3 = C.White, Skin = false, ZIndex = z, Parent = parent }, {
		UI.corner(6), UI.border(C.Ink, 2.5), UI.create("UIGradient", { Color = ColorSequence.new(Color3.fromHex(NOTE[1]), Color3.fromHex(NOTE[2])), Rotation = 90 }),
	})
	local dark = Color3.fromHex(NOTE[3])
	UI.create("Frame", { Name = "Line", Position = UDim2.fromOffset(5, 5), Size = UDim2.new(1, -10, 1, -10), BackgroundTransparency = 1, Skin = false, ZIndex = z, Parent = paper }, { UI.corner(4), UI.border(dark, 1.5) })
	local coin = UI.create("Frame", { Name = "Coin", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromOffset(tall - 14, tall - 14), BackgroundColor3 = Color3.fromHex("#C9F7D6"), Skin = false, ZIndex = z, Parent = paper }, { UI.corner(99) })
	UI.label({ Name = "Mark", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(1, 0.94), Text = "$", Font = UI.TitleFont, TextColor3 = dark, StrokeThickness = 0, ZIndex = z + 1, Parent = coin })
end

-- a esteira escura com a fita de notas saindo da máquina: ela corre devagar (parada com "menos movimento" e nos gráficos leves)
local function belt(parent: Instance, wide: number): Frame
	local track = UI.create("Frame", { Name = "Belt", Size = UDim2.new(1, -16, 0, L.BeltH), BackgroundColor3 = Color3.fromHex("#0A0D1E"), ClipsDescendants = true, Skin = false, ZIndex = 5, Parent = parent }, { UI.corner(12), UI.border(C.Ink, 3) })
	local step = L.NoteW + 12
	local tape = UI.create("Frame", { Name = "Tape", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 5, Parent = track })
	for i = 0, math.ceil(wide / step) do
		note(tape, UDim2.new(0, (i - 0.5) * step, 0.5, 0), L.NoteW, 0, 5)
	end
	if not UI.lessMotion() and not Players.LocalPlayer:GetAttribute("LowGfx") then
		TweenService:Create(tape, TweenInfo.new(L.BeltTime, Enum.EasingStyle.Linear, Enum.EasingDirection.Out, -1), { Position = UDim2.fromOffset(step, 0) }):Play()
	end
	return track
end

function MintPanel.Open(snapshot: any)
	if type(snapshot) ~= "table" then
		return
	end
	latest = snapshot
	local panel = PanelKit.Shell({
		Name = "MintPanel", Width = L.W, Height = L.H, TallHeight = L.TallH, Title = Locale.T("MINT_TITLE"),
		OnClose = function()
			shell, repaint = nil, nil
		end,
	})
	shell = panel
	local picked = current(snapshot)
	-- as notas voando na faixa, do lado do X (na janela estreita o lugar é do título)
	local flying = UI.create("Frame", { Name = "Notes", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 4, Parent = panel.Band })
	for _, spot in { { -368, 34, -13 }, { -284, 26, 9 }, { -200, 34, -7 }, { -118, 26, 12 } } do
		note(flying, UDim2.new(1, spot[1], 0, spot[2]), L.NoteW, spot[3], 4)
	end

	-- a escolhida, grande, em cima da esteira
	local stage = Toy.Card(panel.Body, { Name = "Stage", Size = UDim2.fromOffset(L.StageW, L.H), ZIndex = 4 }, color(picked))
	UI.corner(14).Parent = Toy.Image(stage, "Glow", "kit_raios", { Size = UDim2.new(1, 0, 1, -6), ImageTransparency = 0.84, ScaleType = Enum.ScaleType.Crop, ZIndex = 4 })
	local title = Toy.Title(stage, "", { Name = "Title", Position = UDim2.fromOffset(12, 12), Size = UDim2.new(1, -24, 0, 36), ZIndex = 8 })
	local track = belt(stage, L.StageMost)
	local low = L.ButtonH + 65 -- do pé do cartão até a esteira: o botão e a linha do que ela rende
	track.AnchorPoint, track.Position = Vector2.new(0.5, 1), UDim2.new(0.5, 0, 1, -low)
	local big = MintPanel.Picture(stage, picked, { AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, 26 - low - L.BeltH), Size = UDim2.new(1, -8, 1, -low - L.BeltH - 24), ZIndex = 7 })
	local need = UI.label({ Name = "Need", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -L.ButtonH - 28), Size = UDim2.new(1, -20, 0, 27), Text = "", Font = UI.TitleFont, TextColor3 = C.White, StrokeThickness = 3, ZIndex = 8, Parent = stage })
	local action: TextButton, actionText: TextLabel
	local paint: () -> ()
	action, actionText = UI.button({
		Name = "Primary", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -16), Size = UDim2.new(1, -24, 0, L.ButtonH), BackgroundColor3 = C.Buy, ZIndex = 8, Parent = stage,
	}, "", function()
		local own = MintLook.Stage(tonumber(latest.Farm) or 1) -- a do nível da base: escolher essa é voltar ao de sempre (0)
		local want = if picked == own then 0 else picked
		if picked == current(latest) then
			return
		elseif PanelKit.Buy(action, "MintLook", tostring(want), latest) and stage.Parent then
			latest.MintLook = want -- o State confirma logo depois
			UI.pulse(big, 0.06)
			paint()
		end
	end)

	-- as outras: as do nível soltas e as das entregas na prateleira
	local list = UI.create("Frame", { Name = "Tiles", BackgroundTransparency = 1, ZIndex = 4, Parent = panel.Body })
	local shelf = UI.create("Frame", { Name = "Shelf", BackgroundColor3 = Color3.fromHex("#0F1330"), Skin = false, ZIndex = 1, Parent = list }, { UI.corner(16), UI.border(C.Ink, 3) })
	PanelKit.Sticker(shelf, "Bag", "malote", UDim2.fromOffset(30, 24), 58, 4, -8)
	-- a conta escrita de um lado e a barra do outro: a letra não tapa o que já encheu
	local count = UI.label({ Name = "Count", Position = UDim2.fromOffset(64, 9 + (L.CountH - 27) / 2), Size = UDim2.new(0.5, -56, 0, 27), Text = "", Font = UI.TitleFont, TextXAlignment = Enum.TextXAlignment.Left, StrokeThickness = 3, ZIndex = 3, Parent = shelf })
	local _, fill = Toy.Tube(shelf, { Name = "Bar", Position = UDim2.new(0.5, 18, 0, 9), Size = UDim2.new(0.5, -32, 0, L.CountH), ZIndex = 2 }, C.Action)
	local loose: { Tile }, shelved: { Tile } = {}, {} -- as do nível e as das entregas
	local tiles: { Tile }, cards = {}, {}
	for n in STAGES do
		local button = UI.button({ Name = "Look" .. n, BackgroundColor3 = color(n), Radius = 14, ZIndex = 5, Parent = list }, "", function()
			picked = n
			paint()
		end)
		local tile: any = { Stage = n, Button = button }
		tile.Picture = MintPanel.Picture(button, n, { AnchorPoint = Vector2.new(0.5, 0.5), ZIndex = 7 })
		tile.Need = UI.label({ Name = "Need", AnchorPoint = Vector2.new(0, 1), Position = UDim2.new(0, 6, 1, -11), Size = UDim2.new(1, -12, 0, 25), Text = "", Font = UI.TitleFont, TextColor3 = C.White, StrokeThickness = 3, ZIndex = 9, Parent = button })
		-- a trancada pelas entregas: o cadeado do lado do número
		tile.Lock = Toy.Image(button, "Lock", "kit_i_cadeado", { AnchorPoint = Vector2.new(1, 1), Position = UDim2.new(0.5, -2, 1, -7), Size = UDim2.fromOffset(32, 32), ScaleType = Enum.ScaleType.Fit, ZIndex = 9 })
		local far = MintLook.Need(n) == "Delivered"
		table.insert(if far then shelved else loose, tile)
		if far then
			tile.Need.Position, tile.Need.Size = UDim2.new(0.5, 2, 1, -11), UDim2.new(0.5, -6, 0, 25)
			tile.Need.TextXAlignment = Enum.TextXAlignment.Left
		end
		tile.Tag = Toy.Card(button, { Name = "Tag", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, 4), Size = UDim2.new(1, -4, 0, 34), Radius = 10, Edge = 3, ZIndex = 9 }, "Dinheiro")
		UI.label({ Name = "Text", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.46), Size = UDim2.new(1, -8, 0, 25), Text = Locale.T("MINT_USING"), Font = UI.TitleFont, StrokeThickness = 2.5, ZIndex = 10, Parent = tile.Tag })
		table.insert(tiles, tile)
		table.insert(cards, button)
	end

	function paint()
		local snap = latest
		local using = current(snap)
		local mine = open(snap, picked)
		local kind, n = MintLook.Need(picked)
		local have = tonumber(snap.Delivered) or 0
		title.Text = Locale.T("MINT_NAME_" .. picked)
		Skin.Tone(stage, if mine then color(picked) else "Noite")
		big.ImageRectOffset = MintPanel.Offset(picked)
		big.ImageColor3 = if mine then C.White else SHADE
		need.Text = UI.upper(if mine then Locale.T("MINT_NOTE") else Locale.T("MINT_OPEN_" .. kind, { n = n, have = have }))
		if picked == using then
			PanelKit.Style(action, actionText, "gray", Locale.T("MINT_USING"))
		else
			PanelKit.Style(action, actionText, if mine then "green" else "gray", if mine then Locale.T("MINT_USE") else Locale.T("MINT_SHUT"))
		end
		local goal = 0 -- as entregas da próxima que abre com elas (todas abertas: as da última)
		for _, tile in tiles do
			local mineToo = open(snap, tile.Stage)
			local what, much = MintLook.Need(tile.Stage)
			if what == "Delivered" and goal <= have then
				goal = much
			end
			local edge = tile.Button:FindFirstChildOfClass("UIStroke") :: UIStroke
			Skin.Tone(tile.Button, if mineToo then color(tile.Stage) else "Noite")
			edge.Color, edge.Thickness = if tile.Stage == picked then C.Action else C.Ink, if tile.Stage == picked then 5 else 4
			tile.Picture.ImageColor3 = if mineToo then C.White else SHADE
			-- a que já abriu enche o cartão; a trancada sobe um pouco, para o que ela pede
			local free = mineToo and tile.Stage ~= using
			tile.Picture.Position, tile.Picture.Size = UDim2.fromScale(0.5, if free then 0.48 else 0.41), UDim2.new(1, if free then 8 else -2, 1, if free then 8 else -2)
			tile.Need.Text = if mineToo then "" else Locale.T("MINT_NEED_" .. what, { n = much })
			tile.Lock.Visible = not mineToo and what == "Delivered"
			tile.Tag.Visible = tile.Stage == using
		end
		count.Text = UI.upper(Locale.T("MINT_OPEN_Delivered", { n = goal, have = math.min(have, goal) }))
		fill(have / goal)
	end

	local function place()
		local wide, high = panel.Room()
		local narrow = panel.Panel.Size.X.Offset < L.NarrowW
		flying.Visible = not narrow
		local x, y = 0, 0
		if narrow then
			stage.Position, stage.Size = UDim2.new(), UDim2.fromOffset(wide, L.StageTall)
			y = L.StageTall + L.Gap + 4
		else
			stage.Position, stage.Size = UDim2.new(), UDim2.fromOffset(L.StageW, high)
			x = L.StageW + L.Gap + 4
		end
		list.Position, list.Size = UDim2.fromOffset(x, y), UDim2.fromOffset(wide - x, high - y)
		-- as soltas em cima; embaixo, a prateleira com a barra e as das entregas
		local pad, head = 10, L.CountH + 22
		local above, below = math.ceil(#loose / L.Cols), math.ceil(#shelved / L.Cols)
		local h = (high - y - above * L.Gap - head - pad - (below - 1) * L.Gap) // (above + below)
		local top = above * (h + L.Gap)
		shelf.Position, shelf.Size = UDim2.fromOffset(0, top), UDim2.fromOffset(wide - x, high - y - top)
		local function grid(group: { Tile }, side: number, from: number)
			local w = (wide - x - 2 * side - (L.Cols - 1) * L.Gap) // L.Cols
			for i, tile in group do
				tile.Button.Position = UDim2.fromOffset(side + (i - 1) % L.Cols * (w + L.Gap), from + (i - 1) // L.Cols * (h + L.Gap))
				tile.Button.Size = UDim2.fromOffset(w, h)
			end
		end
		grid(loose, 0, 0)
		grid(shelved, pad, top + head)
	end
	place()
	panel.Fitted.Event:Connect(place)
	repaint = paint
	paint()
	UI.queue(cards, 0.08)
end

return MintPanel
