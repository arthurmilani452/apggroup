--[[
	MalaPanel (ModuleScript em StarterPlayer > StarterPlayerScripts): a oficina do Zé Gazua (Config.Malas). A janela é a bancada dele: as malas em pé na
	tábua, cada uma num nicho da cor dela, com o que ela pode trazer (o dinheiro certo e a chance do achado); na frente da tábua, o tempo que falta ou o
	ABRIR!. Embaixo, a coleção dos oito achados: tocar num deles conta o que é. A mala do amanhã (Config.Tomorrow) não tem chance: mostra o vulto e o nome
	do achado que vem nela. Só mostra: as malas e os achados vêm do atributo Malas do terreno, o dinheiro vem do State (Malas.Worth).
	  MalaPanel.Open(snapshot, abrir)    abrir(lugar): a pessoa apertou ABRIR!
	  MalaPanel.Update(snapshot)
	  MalaPanel.Shown() -> boolean / MalaPanel.Close()
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local MalaRules = require(Shared:WaitForChild("MalaRules"))
local Bits = require(script.Parent:WaitForChild("PanelBits"))
local MalaModel = require(script.Parent:WaitForChild("MalaModel"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local MalaPanel = {}

local C = UI.Colors
local M = Config.Malas
local MIDDLE = Vector2.new(0.5, 0.5)
local LEFT, CENTER = Enum.TextXAlignment.Left, Enum.TextXAlignment.Center
local MISSING, VACANT = 0.7, 0.45 -- o vulto dos achados que faltam e o da mala no lugar vago: quanto escurecem o cartão
local TINT: { [string]: Color3 } = {
	Comum = Color3.fromHex("#D08A45"), Rara = Color3.fromHex("#2F9BFF"), Epica = Color3.fromHex("#A24BFF"), Lendaria = Color3.fromHex("#FFB82E"),
	Amanha = Color3.fromHex("#7C8CFF"),
}
MalaPanel.Tint = TINT

-- em pixels da tela de referência (1280 x 720)
local K = {
	W = 1000, H = 622, TallH = 1200, NarrowW = 760, Gap = 14, Side = 32, -- Side: quanto a tábua passa do miolo para cada lado (sai um pouco da janela)
	Board = 76, Row = 156, Name = 34, Line = 36, Button = 54, -- Board: a tábua; Row: o que se vê de cada nicho com o celular em pé
	Tile = 100, TileTall = 118, Say = 54, SayTall = 90, -- os achados e a faixa que conta o que é
	Foot = 0.84, Tall = 0.68, -- no desenho da mala: onde ela pisa e a altura dela
}

local player = Players.LocalPlayer
local latest: any = nil
local shell: PanelKit.PanelShell? = nil
local repaint: (() -> ())? = nil

type Card = { Frame: Frame, Back: any, Halo: Frame, Parts: { Instance }, Kind: string, Text: TextLabel?, Fill: ((number, Color3?, number?) -> ())?, Ready: number }

-- as malas e os achados de quem está jogando
local function mine(): MalaRules.State
	local plots = Workspace:FindFirstChild("Plots")
	for _, plot in if plots then plots:GetChildren() else {} do
		if plot:GetAttribute("Owner") == player.UserId then
			return MalaRules.Decode(plot:GetAttribute("Malas"))
		end
	end
	return MalaRules.Decode(nil)
end

-- a tábua da bancada: o tampo claro em cima, a frente com os veios e um prego em cada ponta
local function plank(parent: Instance, name: string, x: number, y: number, w: number, h: number): Frame
	local function piece(host: Instance, title: string, at: UDim2, size: UDim2, color: string, radius: number): Frame
		return UI.create("Frame", { Name = title, Position = at, Size = size, BackgroundColor3 = Color3.fromHex(color), BorderSizePixel = 0, Skin = false, ZIndex = 1, Parent = host }, { UI.corner(radius) })
	end
	local board = piece(parent, name, UDim2.fromOffset(x, y), UDim2.fromOffset(w, h), "#B87437", 12)
	board.ZIndex = 6
	UI.border(C.Ink, 5).Parent = board
	piece(board, "Front", UDim2.new(0, 0, 1, -16), UDim2.new(1, 0, 0, 16), "#8F5424", 12)
	piece(board, "Skirt", UDim2.new(0, 0, 1, -20), UDim2.new(1, 0, 0, 10), "#B87437", 0)
	piece(board, "Top", UDim2.new(), UDim2.new(1, 0, 0, 16), "#E3A860", 10)
	piece(board, "Lip", UDim2.fromOffset(0, 15), UDim2.new(1, 0, 0, 4), "#7A4519", 0)
	for i, grain in { { 0.06, 0.4, 0.2 }, { 0.36, 0.72, 0.16 }, { 0.68, 0.42, 0.24 }, { 0.3, 0.34, 0.1 }, { 0.86, 0.76, 0.1 } } do -- onde começa, a altura e o comprimento de cada veio
		piece(board, "Grain" .. i, UDim2.fromScale(grain[1], grain[2]), UDim2.new(grain[3], 0, 0, 3), "#9A5B29", 2)
	end
	for i, at in { UDim2.new(0, 11, 0.6, -6), UDim2.new(1, -23, 0.6, -6) } do
		UI.border(C.Ink, 2.5).Parent = piece(board, "Nail" .. i, at, UDim2.fromOffset(12, 12), "#D5DEEE", 6)
	end
	return board
end

-- o que sai dela, numa linha: o desenho, o número e o que ele é
local function chip(parent: Instance, name: string, icon: string, value: string, caption: string, x: number, y: number, w: number): Frame
	local box = UI.create("Frame", { Name = name, Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(w, K.Line), BackgroundColor3 = C.Ink, BackgroundTransparency = 0.5, BorderSizePixel = 0, Skin = false, ZIndex = 4, Parent = parent }, { UI.corner(12) })
	PanelKit.Sticker(box, "Icon", icon, UDim2.new(0, 22, 0.5, 0), 42, 5, -8)
	local long = if value == "" then -8 else math.min(Bits.Wide(value, 27) + 6, w * 0.4) -- (a do achado prometido só tem o nome)
	if value ~= "" then
		Bits.Text(box, "Value", value, 27, { 46, 0, long, K.Line }, { TextColor3 = if name == "Cash" then C.Gain else C.Action, ZIndex = 5 })
	end
	Bits.Text(box, "What", caption, 24, { 54 + long, 0, w - long - 62, K.Line }, { Font = UI.NumberFont, StrokeThickness = 2.5, ZIndex = 5 })
	return box
end

function MalaPanel.Update(snapshot: any)
	if type(snapshot) == "table" then
		latest = snapshot
		if shell and repaint then
			repaint()
		end
	end
end

function MalaPanel.Shown(): boolean
	return shell ~= nil
end

function MalaPanel.Close()
	if shell then
		shell.Close()
	end
end

function MalaPanel.Open(snapshot: any, open: (number) -> ())
	latest = snapshot or latest
	local picked: string? = nil -- o achado escolhido
	local ticking = true
	local panel = PanelKit.Shell({
		Name = "MalaPanel", Width = K.W, Height = K.H, TallHeight = K.TallH, Title = Locale.T("MALA_TITLE"), Theme = "estante",
		OnClose = function()
			shell, repaint, ticking = nil, nil, false
		end,
	})
	shell = panel
	local body = panel.Body
	local cards: { Card } = {}
	for slot = 1, M.Slots do
		local back = Toy.Card(body, { Name = "Back" .. slot, ZIndex = 5 }, "Noite")
		Toy.Rays(back, 0.22)
		local halo = UI.create("Frame", { Name = "Halo", Position = UDim2.fromOffset(-7, -7), Size = UDim2.new(1, 14, 1, 14), BackgroundTransparency = 1, Skin = false, Visible = false, ZIndex = 2, Parent = back }, { UI.corner(21), UI.border(C.Action, 6) })
		cards[slot] = {
			Frame = UI.create("Frame", { Name = "Place" .. slot, BackgroundTransparency = 1, ZIndex = 7, Parent = body }), Back = back, Halo = halo, Parts = {}, Kind = "?", Text = nil, Fill = nil, Ready = 0,
		}
	end
	local boards: { Instance } = {}
	local strip = UI.create("Frame", { Name = "Strip", BackgroundColor3 = C.Ink, BackgroundTransparency = 0.45, BorderSizePixel = 0, Skin = false, ZIndex = 5, Parent = body }, { UI.corner(14) })
	local star = PanelKit.Sticker(body, "Star", "kit_i_estrela", UDim2.new(), 46, 6, -8)
	local head = Bits.Text(body, "Finds", "", 29, { 0, 0, 10, 29 }, { ZIndex = 6 })
	local foot = UI.create("Frame", { Name = "About", BackgroundTransparency = 1, ZIndex = 6, Parent = body })
	local footName = Bits.Text(foot, "FindName", "", 28, { 0, 0, 10, 28 }, { TextColor3 = C.Action, ZIndex = 6 })
	local footText = Bits.Text(foot, "FindText", "", 25, { 0, 0, 10, 28 }, { Font = UI.NumberFont, StrokeThickness = 2.5, ZIndex = 6 })
	local tiles: { [string]: any } = {}
	local tight = false -- com o celular em pé
	local show: () -> ()

	-- um lugar da bancada: a mala com o que ela pode trazer, ou o lugar vago. `top` é a altura do tampo no quadro
	local function fill(slot: number, one: MalaRules.Mala?, state: MalaRules.State, w: number, top: number, narrow: boolean, hint: boolean)
		local card = cards[slot]
		for _, old in card.Parts do
			old:Destroy()
		end
		table.clear(card.Parts)
		card.Text, card.Fill, card.Ready = nil, nil, 0
		local host = card.Frame
		local function put(object: any): any
			table.insert(card.Parts, object)
			return object
		end
		-- a mala fica em pé no tampo: deitado, no meio do nicho, embaixo do nome e das duas linhas; em pé, à esquerda, com tudo do lado
		local lines = 14 + K.Name + 6 + 2 * (K.Line + 6)
		local tall = math.floor(math.min(if narrow then top - 18 else top - lines + 4, 190) / K.Tall)
		local x, wide = if narrow then tall + 14 else 14, if narrow then w - tall - 30 else w - 28
		local function stand(name: string, shape: number?): any
			local middle = if narrow then math.floor(tall / 2) + 6 else math.floor(w / 2)
			put(UI.create("Frame", { Name = "Shadow", AnchorPoint = MIDDLE, Position = UDim2.fromOffset(middle, top + 8), Size = UDim2.fromOffset(math.floor(tall * 0.86), 12), BackgroundColor3 = C.Ink, BackgroundTransparency = 0.6, BorderSizePixel = 0, Skin = false, ZIndex = 2, Parent = host }, { UI.corner(6) }))
			return put(MalaModel.Picture(host, name, {
				AnchorPoint = MIDDLE, Position = UDim2.fromOffset(middle, math.floor(top + 9 - (K.Foot - 0.5) * tall)), Size = UDim2.fromOffset(tall, tall), ZIndex = 3,
			}, shape))
		end
		local way = if narrow then LEFT else CENTER
		card.Halo.Visible = false
		if not one then
			card.Back.BackgroundColor3 = Color3.fromHex(Config.UI.Kit.Tones.Noite[1])
			stand("MalaComum", VACANT)
			put(Bits.Text(host, "Vacant", Locale.T("MALA_SPOT"), K.Name, { x, 14, wide, K.Name }, { TextXAlignment = way, StrokeThickness = 4, TextColor3 = C.Mute, ZIndex = 4 }))
			if hint then
				put(Bits.Text(host, "How", Locale.T("MALA_HOW"), 27, { x, 14 + K.Name + 8, wide, 58 }, { Lines = 2, Font = UI.NumberFont, TextXAlignment = way, ZIndex = 4 }))
			end
			return
		end
		local tint = TINT[one.Kind]
		card.Back.BackgroundColor3 = tint
		local picture = stand("Mala" .. one.Kind)
		put(Bits.Text(host, "KindName", Locale.T("MALA_NAME_" .. one.Kind), K.Name, { x, 14, wide, K.Name }, { TextXAlignment = way, StrokeThickness = 4, ZIndex = 4 }))

		-- o que tem dentro: o dinheiro é certo; o achado tem uma chance
		local worth = latest and latest.Malas and latest.Malas.Worth and latest.Malas.Worth[one.Kind]
		local y = 14 + K.Name + 6
		put(chip(host, "Cash", "malote", if type(worth) == "number" then PanelKit.Money(worth) else "$", Locale.T("MALA_CASH_SURE"), x, y, wide))
		local rich = #MalaRules.Best(state.Found, one.Kind, MalaRules.Promised(state)) == 0 -- já tem todos os que ela traria
		local find = put(chip(host, "Find", if one.Find then "" else "kit_i_estrela", if one.Find then "" else Locale.T("MALA_FIND_CHANCE", { n = math.floor(M.Kinds[one.Kind].Find * 100 + 0.5) }),
			if one.Find then Locale.T("ACHADO_" .. one.Find) elseif rich then Locale.T("MALA_FIND_MORE", { n = math.floor(M.Twice * 100 + 0.5) }) else Locale.T("MALA_FIND_WHAT"), x, y + K.Line + 6, wide))
		if one.Find then -- o achado prometido: só o vulto dele, para a surpresa ficar para a hora de abrir
			MalaModel.Picture(find, "Achado" .. one.Find, { AnchorPoint = MIDDLE, Position = UDim2.new(0, 22, 0.5, 0), Size = UDim2.fromOffset(40, 40), ZIndex = 5 }, 0.95)
		end

		-- na frente da tábua: o ABRIR!, ou o cadeado e o tempo por cima da barra
		local long = math.min(w - 44, 330)
		local bx, by = (w - long) / 2, top + 19 + (K.Board - 19 - K.Button) / 2 + 1
		if one.Ready + 1 <= Workspace:GetServerTimeNow() then
			card.Halo.Visible = true
			put(UI.button({ Name = if body:FindFirstChild("Primary", true) then "Open" else "Primary", Position = UDim2.fromOffset(bx, by), Size = UDim2.fromOffset(long, K.Button), BackgroundColor3 = C.Buy, Radius = 14, ZIndex = 8, Parent = host }, Locale.T("MALA_OPEN"), function()
				PanelKit.CloseCurrent()
				open(slot)
			end))
			if not UI.lessMotion() then -- um tranco só: ela está doida para abrir
				picture.Rotation = -9
				TweenService:Create(picture, TweenInfo.new(1.1, Enum.EasingStyle.Elastic, Enum.EasingDirection.Out, 0, false, 0.35), { Rotation = 0 }):Play()
			end
		else
			local tube, level = Toy.Tube(host, { Name = "Clock", Position = UDim2.fromOffset(bx, by + 4), Size = UDim2.fromOffset(long, K.Button - 8), ZIndex = 8 }, tint)
			put(tube)
			put(PanelKit.Sticker(host, "Lock", "kit_i_cadeado", UDim2.fromOffset(bx + 22, by + K.Button / 2 - 2), 56, 12, -8))
			card.Text = put(Bits.Text(host, "Left", "", 32, { bx + 50, by, long - 66, K.Button }, { TextXAlignment = CENTER, StrokeThickness = 4, ZIndex = 11 }))
			card.Fill, card.Ready = level, one.Ready
		end
	end

	-- o tempo que falta; devolve true quando uma mala acabou de destrancar
	local function clock(): boolean
		local now, turned = Workspace:GetServerTimeNow(), false
		for _, card in cards do
			if card.Text then
				local left = card.Ready - now
				card.Text.Text = MalaRules.Clock(left)
				if card.Fill then
					card.Fill(math.clamp(1 - left / M.Kinds[card.Kind].Time, 0, 1)) -- (a do amanhã pode esperar mais que o tempo dela: até o dia virar)
				end
				turned = turned or left <= -1
			end
		end
		return turned
	end

	-- o nome e a frase dividem a faixa: do lado do nome, na tela deitada; embaixo dele, em pé
	local function tell(name: string, text: string, color: Color3)
		name = UI.upper(name)
		footName.Text, footText.Text, footName.TextColor3 = name, text, color
		local wide, high = foot.Size.X.Offset, foot.Size.Y.Offset
		local x, y, room, line = 0, 0, wide, high
		if tight then
			x, y, room, line = 20 - foot.Position.X.Offset, 38, wide + foot.Position.X.Offset - 40, high - 42
			footName.Position, footName.Size, footName.TextXAlignment = UDim2.fromOffset(0, 9), UDim2.fromOffset(wide, 28), Enum.TextXAlignment.Right
		else
			local long = math.min(Bits.Wide(name, 28) + 8, wide * 0.4)
			footName.Position, footName.Size = UDim2.fromOffset(0, (high - 28) / 2), UDim2.fromOffset(long, 28)
			x, room = long + 14, wide - long - 14
		end
		local tall = 25 * (if Bits.Wide(text, 25, UI.NumberFont) > room then 2 else 1) -- a frase comprida em duas linhas
		footText.Position, footText.Size = UDim2.fromOffset(x, y + (line - tall) / 2), UDim2.fromOffset(room, tall)
	end

	local function about(state: MalaRules.State)
		local id, held = picked, MalaRules.At(state, 0)
		for key, tile in tiles do
			tile.Halo.Visible = key == id
		end
		if not id then
			if held then -- a que espera com o Zé, enquanto a pessoa não escolhe um achado
				tell(Locale.T("MALA_NAME_" .. held.Kind), Locale.T("MALA_HELD"), TINT[held.Kind])
			end
			return
		end
		local kind = M.Finds[MalaRules.Hook[id]].Kind
		if state.Found[id] then
			tell(Locale.T("ACHADO_" .. id), Locale.T("ACHADO_SAY_" .. id), C.Action)
		else
			tell(Locale.T("MALA_FIND_MISSING"), Locale.T("MALA_FIND_FROM", { name = Locale.T("MALA_NAME_" .. kind) }), C.Mute)
		end
	end

	local drawn, fits = "", ""
	function show()
		local state = mine()
		local wide, high = panel.Room()
		local narrow = panel.Panel.Size.X.Offset < K.NarrowW
		local gap = K.Gap
		local cols = if narrow then 4 else 8
		local tile = math.floor(math.min(if narrow then K.TileTall else K.Tile, (wide - (cols - 1) * 12) / cols))
		local rows = #M.Finds / cols
		local sayH = if narrow then K.SayTall else K.Say
		local below = rows * tile + (rows - 1) * 12 + 10 + sayH -- a faixa e os achados, no pé
		-- deitado, os três nichos numa bancada só; em pé, uma tábua para cada
		local floors = if narrow then M.Slots else 1
		local cardW = if narrow then wide else (wide - (M.Slots - 1) * gap) / M.Slots
		local top = math.floor(math.min(if narrow then K.Row else 300, (high - below - 14) / floors - K.Board - (if narrow then 16 else 0)))
		local step = top + K.Board + 16
		local place = table.concat({ wide, high, MalaRules.Encode(state), tostring(latest and latest.Malas and latest.Malas.Worth and latest.Malas.Worth.Comum) }, "|")
		local ready = {}
		for slot = 1, M.Slots do
			local one = MalaRules.At(state, slot)
			ready[slot] = if one and one.Ready + 1 <= Workspace:GetServerTimeNow() then "1" else "0"
		end
		local key = place .. table.concat(ready)
		tight = narrow
		if key ~= drawn then
			drawn = key
			for _, old in boards do
				old:Destroy()
			end
			table.clear(boards)
			for i = 1, floors do
				boards[i] = plank(body, "Board" .. i, -K.Side, (i - 1) * step + top, wide + 2 * K.Side, K.Board)
			end
			local hinted = false
			for slot, card in cards do
				local one = MalaRules.At(state, slot)
				card.Kind = if one then one.Kind else ""
				local at = if narrow then UDim2.fromOffset(0, (slot - 1) * step) else UDim2.fromOffset((slot - 1) * (cardW + gap), 0)
				card.Frame.Position, card.Frame.Size = at, UDim2.fromOffset(cardW, top + K.Board)
				card.Back.Position, card.Back.Size = at, UDim2.fromOffset(cardW, top + 24) -- (o pé do nicho some atrás da tábua)
				fill(slot, one, state, cardW, top, narrow, not one and not hinted)
				hinted = hinted or not one
			end
		end

		-- a coleção: cada achado no cartão da cor dele; o que falta é um vulto no escuro
		local held = MalaRules.At(state, 0) ~= nil
		local finds = wide .. "|" .. high .. "|" .. tostring(held) .. MalaRules.Encode({ List = {}, Dry = 0, Given = 0, Found = state.Found })
		if finds ~= fits then
			fits = finds
			local y = high - below
			strip.Position, strip.Size = UDim2.fromOffset(0, y), UDim2.fromOffset(wide, sayH)
			head.Text = Locale.T("MALA_FINDS", { have = MalaRules.Count(state.Found), all = #M.Finds })
			local long, line = Bits.Wide(head.Text, 29) + 8, if narrow then 22 else sayH / 2
			star.Position = UDim2.fromOffset(26, y + line - 2)
			head.Position, head.Size = UDim2.fromOffset(52, y + line - 15), UDim2.fromOffset(long, 29)
			foot.Position, foot.Size = UDim2.fromOffset(52 + long + 22, y), UDim2.fromOffset(wide - long - 90, sayH)
			for _, old in tiles do
				old.Button:Destroy()
			end
			table.clear(tiles)
			local apart = (wide - tile) / (cols - 1) -- de ponta a ponta da faixa
			for i, find in M.Finds do
				local have = state.Found[find.Id] == true
				local button = Toy.Card(body, {
					Name = find.Id, Position = UDim2.fromOffset(math.floor((i - 1) % cols * apart), math.floor(y + sayH + 10 + (i - 1) // cols * (tile + 12))), Size = UDim2.fromOffset(tile, tile), ZIndex = 6,
				}, if have then TINT[find.Kind] else "Noite", function()
					picked = find.Id
					about(mine())
				end)
				button:SetAttribute("PressSound", "UiTab")
				if have then
					Toy.Rays(button, 0.24)
				end
				MalaModel.Picture(button, "Achado" .. find.Id, { AnchorPoint = MIDDLE, Position = UDim2.new(0.5, 0, 0.5, -3), Size = UDim2.new(1, -14, 1, -14), ZIndex = 3 }, if have then nil else MISSING)
				tiles[find.Id] = {
					Button = button,
					Halo = UI.create("Frame", { Name = "Halo", Position = UDim2.fromOffset(-6, -6), Size = UDim2.new(1, 12, 1, 12), BackgroundTransparency = 1, Skin = false, Visible = false, ZIndex = 2, Parent = button }, { UI.corner(20), UI.border(C.Action, 5) }),
				}
			end
			if not picked and not held then -- começa no último que ganhou (ou no primeiro que falta)
				for _, find in M.Finds do
					if state.Found[find.Id] or not picked then
						picked = find.Id
					end
				end
			end
			about(state)
		end
		clock()
	end
	show()
	panel.Fitted.Event:Connect(show)
	repaint = show
	task.spawn(function()
		while ticking do
			task.wait(0.5)
			if ticking and clock() then
				show()
			end
		end
	end)
end

return MalaPanel
