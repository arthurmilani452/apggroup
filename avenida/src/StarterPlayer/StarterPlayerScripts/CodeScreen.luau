--[[
	CodeScreen (ModuleScript em StarterPlayer > StarterPlayerScripts): só o desenho da tela da SENHA DO DIA. O porco é o de verdade, no 3D (CodePig), e
	fica no meio; em volta dele: as oito teclas de desenho e as quatro vagas embaixo, os palpites de hoje à esquerda, os cofres abertos à direita. No fim,
	o cartão do dia. Quem decide é o CodeGame (e o servidor).
	  • CodeScreen.Build(gui, acts) -> a tela. acts = { Key(n), Slot(i), Erase(), Try(), Skip(), Close(), Done() }: o que cada botão faz
	      Slots(slots)                 as vagas: slots[i] = o desenho, ou nil
	      Flip(i, sign, mark)          a vaga i vira como plaquinha, já com a cor
	      State(state)                 os palpites, o que já se sabe nas teclas, os cofres abertos e o próximo prêmio
	      Say(text, tone?, stay?)      o recado em cima das vagas: "good", "bad" ou nada; stay = fica até o próximo
	      Ready(on), Busy(on)          o TENTAR vale (as quatro vagas cheias); esperando o servidor
	      Shake()                      as vagas tremem (não valeu)
	      Stage(on)                    a cena: some tudo, menos o PULAR
	      Card(state, money, result?)  o cartão do dia; money = quanto ele espirrou agora (nil = já tinha jogado)
	      SetKeys(kind)                "keyboard" (os números nas teclas), "gamepad" ou "touch"
	      First() -> GuiObject         o primeiro botão, para o controle
	Tudo em unidades da referência de 1280 x 720 (um UIScale só, na raiz). No celular deitado cabem 1476 x 682; em pé as teclas viram duas fileiras.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local Rules = require(Shared:WaitForChild("CodeRules"))
local CodeSign = require(script.Parent:WaitForChild("CodeSign"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local CodeScreen = {}

local D = Config.DailyCode
local M = D.UI
local C = UI.Colors
local rgb = Color3.fromRGB
local NAVY, NAVY_DEEP, GOLD, CREAM, INK = rgb(31, 42, 86), rgb(22, 28, 62), rgb(255, 198, 52), rgb(255, 248, 230), rgb(38, 34, 62)
local BLUE, VELVET = rgb(47, 91, 208), rgb(217, 48, 74)
local GREEN = CodeSign.Tint(2)
local MIDDLE = Vector2.new(0.5, 0.5)

type Tile = { Box: Frame, Set: (sign: number?, mark: number?) -> () }

local function box(parent: Instance, name: string, x: number, y: number, w: number, h: number, color: Color3, round: number, z: number?): Frame
	return UI.create("Frame", {
		Name = name, Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(w, h), BackgroundColor3 = color, BorderSizePixel = 0, ZIndex = z or 1, Skin = false, Parent = parent,
	}, { UI.corner(round) })
end

-- a plaquinha: vazia é um buraco na louça; com desenho, o creme; com resposta, a cor dela
local function tile(parent: Instance, name: string, x: number, y: number, side: number, z: number, rim: number?): Tile
	local frame = box(parent, name, x, y, side, side, NAVY_DEEP, math.floor(side * 0.24), z)
	local edge = UI.border(GOLD, rim or 0)
	edge.Enabled = rim ~= nil
	edge.Parent = frame
	local sign: GuiObject? = nil
	local shown = "-"
	return { Box = frame, Set = function(what, mark)
		local key = tostring(what) .. ":" .. tostring(mark)
		if key == shown then
			return
		end
		shown = key
		if sign then
			sign:Destroy()
			sign = nil
		end
		frame.BackgroundColor3 = if what or mark then CodeSign.Tint(mark) else NAVY_DEEP
		edge.Color = if what then CREAM else GOLD
		if what then
			sign = CodeSign.Draw(frame, what, { ZIndex = z + 1 })
		end
	end }
end

local function words(parent: Instance, name: string, x: number, y: number, w: number, h: number, text: string, props: { [string]: any }?): TextLabel
	local all: { [string]: any } = { Name = name, Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(w, h), Text = text, Font = UI.TitleFont, StrokeThickness = 2.5, ZIndex = 4, Parent = parent }
	for key, value in props or {} do
		all[key] = value
	end
	return UI.label(all)
end

-- o botão com folga dos dois lados do texto (a letra é larga)
local function press(props: { [string]: any }, text: string, act: () -> ()): (TextButton, TextLabel)
	local button, label = UI.button(props, text, act)
	label.Size -= UDim2.fromOffset(26, 4)
	label.Position += UDim2.fromOffset(13, 2)
	return button, label
end

-- os cofres abertos e o próximo prêmio: a barra vai do marco que passou ao que vem
local function progress(state: Rules.State): (number, string)
	local goal = state.Next
	if not goal then
		return 1, Locale.T("CODE_LEFT_NONE")
	end
	local from = 0
	for _, mark in D.Marks do
		if mark.At < goal.At then
			from = mark.At
		end
	end
	local share, one = (state.Total - from) / (goal.At - from), goal.Left == 1
	if goal.Pig then
		return share, Locale.T(if one then "CODE_LEFT_ONE_FOR" else "CODE_LEFT_FOR", { n = goal.Left, what = Locale.T("CODE_PRIZE_" .. goal.Pig) })
	end
	return share, if one then Locale.T("CODE_LEFT_ONE") else Locale.T("CODE_LEFT", { n = goal.Left })
end

local function world(state: Rules.State): string?
	local n = state.World
	if not n or n <= 0 then
		return nil
	end
	return if n == 1 then Locale.T("CODE_WORLD_ONE") else Locale.T("CODE_WORLD", { n = SceneKit.Money(n) })
end

function CodeScreen.Build(gui: ScreenGui, acts: { [string]: (...any) -> () }): any
	local handle: any = {}
	local root = UI.create("Frame", { Name = "Code", BackgroundTransparency = 1, Skin = false, Parent = gui })
	local scale = UI.autoScale(root)
	local W, H, tall, free = 1280, 720, false, 0.36

	-- embaixo: as teclas, as vagas e os dois botões
	local bottom = UI.create("Frame", { Name = "Bottom", BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 1), Skin = false, ZIndex = 3, Parent = root })
	local keys: { TextButton } = {}
	local dims: { Frame } = {}
	local numbers: { TextLabel } = {}
	for n in D.Signs do
		local key = UI.button({ Name = "Key" .. n, Size = UDim2.fromOffset(M.Key, M.Key), BackgroundColor3 = CREAM, Radius = 24, ZIndex = 3, Parent = bottom }, "", function()
			acts.Key(n)
		end)
		CodeSign.Draw(key, n, { Position = UDim2.fromScale(0.5, 0.44), Size = UDim2.fromScale(0.74, 0.74), ZIndex = 4 })
		-- o que já se sabe dele: uma tarja da cor; quem não está na senha apaga
		local dim = UI.create("Frame", { Name = "Known", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 0.86, 0), Size = UDim2.fromScale(0.62, 0.11), BorderSizePixel = 0, Visible = false, ZIndex = 5, Skin = false, Parent = key }, { UI.create("UICorner", { CornerRadius = UDim.new(0.5, 0) }), UI.border(INK, 2.5) })
		local number = words(key, "Number", 6, 3, 26, 26, tostring(n), { ZIndex = 6, StrokeThickness = 2, Visible = false })
		keys[n], dims[n], numbers[n] = key, dim, number
	end
	local tray = box(bottom, "Tray", 0, 0, 4 * M.Slot + 3 * M.Gap + 32, M.Slot + 28, NAVY, 34, 2)
	UI.border(GOLD, 4).Parent = tray
	local slots: { Tile }, taps: { TextButton } = {}, {}
	for i = 1, D.Slots do
		slots[i] = tile(tray, "Slot" .. i, 16 + (i - 1) * (M.Slot + M.Gap), 14, M.Slot, 3, 3)
		slots[i].Box.AnchorPoint, slots[i].Box.Position = MIDDLE, slots[i].Box.Position + UDim2.fromOffset(M.Slot / 2, M.Slot / 2)
		taps[i] = UI.bare({ Name = "Tap" .. i, Position = UDim2.fromOffset(16 + (i - 1) * (M.Slot + M.Gap), 14), Size = UDim2.fromOffset(M.Slot, M.Slot), ZIndex = 6, Parent = tray }, "", function()
			acts.Slot(i)
		end)
	end
	local erase = press({ Name = "Erase", Size = UDim2.fromOffset(M.Erase, 80), BackgroundColor3 = VELVET, ZIndex = 3, Parent = bottom }, Locale.T("CODE_ERASE"), acts.Erase)
	local try, tryText = press({ Name = "Try", Size = UDim2.fromOffset(M.Try, 92), BackgroundColor3 = C.Buy, ZIndex = 3, Parent = bottom }, Locale.T("CODE_TRY"), acts.Try)

	-- o recado
	local note = UI.create("Frame", { Name = "Note", AnchorPoint = Vector2.new(0.5, 1), Size = UDim2.fromOffset(100, 46), BackgroundColor3 = NAVY_DEEP, BackgroundTransparency = 0.12, BorderSizePixel = 0, Visible = false, ZIndex = 5, Skin = false, Parent = bottom }, { UI.corner(23) })
	local noteText = UI.label({ Name = "Text", AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, -36, 0, 28), Text = "", Font = UI.TitleFont, StrokeThickness = 2, ZIndex = 6, Parent = note })
	local noteAt = 0

	-- à esquerda: os palpites de hoje
	local history = box(root, "History", 0, 0, 4 * M.Small + 3 * 6 + 32, 0, NAVY, 26, 2)
	history.BackgroundTransparency = 0.1
	UI.border(GOLD, 3).Parent = history
	local chances = words(history, "Chances", 10, 12, 4 * M.Small + 30, 26, "")
	local rows: { { Tile } } = {}
	for r = 1, D.Tries do
		rows[r] = {}
		for i = 1, D.Slots do
			rows[r][i] = tile(history, "Row" .. r .. "_" .. i, 16 + (i - 1) * (M.Small + 6), 48 + (r - 1) * (M.Small + 6), M.Small, 3)
		end
	end
	history.Size = UDim2.fromOffset(4 * M.Small + 3 * 6 + 32, 48 + D.Tries * (M.Small + 6) + 8)

	-- à direita: os cofres abertos, o próximo prêmio e o que cada cor quer dizer
	local status = UI.create("Frame", { Name = "Status", Size = UDim2.fromOffset(M.Side, 214), BackgroundTransparency = 1, ZIndex = 2, Skin = false, Parent = root })
	Toy.Plate(status, BLUE, 0.6)
	words(status, "Name", 20, 20, M.Side - 40, 24, Locale.T("CODE_TOTAL"), { TextColor3 = INK, StrokeThickness = 0 })
	local total = words(status, "Total", 20, 48, M.Side - 40, 62, "0", { TextColor3 = GOLD, StrokeThickness = 4 })
	local _, fill = Toy.Tube(status, { Name = "Bar", Position = UDim2.fromOffset(22, 116), Size = UDim2.fromOffset(M.Side - 44, 30), ZIndex = 4 }, C.Gain)
	local left = UI.label({ Name = "Left", Position = UDim2.fromOffset(18, 150), Size = UDim2.fromOffset(M.Side - 36, 48), Text = "", TextWrapped = true, Font = UI.NumberFont, TextColor3 = INK, StrokeThickness = 0, ZIndex = 4, Parent = status })
	local legend = box(root, "Legend", 0, 0, M.Side, 112, NAVY, 22, 2)
	legend.BackgroundTransparency = 0.1
	for i, key in { "CODE_LEGEND_GREEN", "CODE_LEGEND_YELLOW", "CODE_LEGEND_GRAY" } do
		tile(legend, "Dot" .. i, 14, 12 + (i - 1) * 31, 26, 3).Set(nil, 3 - i)
		UI.label({ Name = "Text" .. i, Position = UDim2.fromOffset(50, 12 + (i - 1) * 31), Size = UDim2.fromOffset(M.Side - 62, 26), Text = Locale.T(key), Font = UI.NumberFont, TextXAlignment = Enum.TextXAlignment.Left, StrokeThickness = 1.5, ZIndex = 4, Parent = legend })
	end
	local worldText = UI.label({ Name = "World", Size = UDim2.fromOffset(M.Side, 54), Text = "", TextWrapped = true, Font = UI.NumberFont, StrokeThickness = 2, Visible = false, ZIndex = 4, Parent = root })

	local exit = UI.bare({ Name = "Close", AnchorPoint = Vector2.new(1, 0), Size = UDim2.fromOffset(80, 80), ZIndex = 20, Parent = root }, if AssetIds.toy_xis then "" else "X", acts.Close)
	Toy.Image(exit, "X", "toy_xis", { Size = UDim2.fromScale(1, 1), ZIndex = 21 })
	local skip = press({ Name = "Skip", AnchorPoint = Vector2.new(1, 1), Size = UDim2.fromOffset(196, 80), BackgroundColor3 = C.Gray, Visible = false, ZIndex = 20, Parent = root }, Locale.T("TITLE_SKIP"), acts.Skip)
	local card: Frame? = nil
	local fitCard: (() -> ())? = nil
	local staged, carded = false, false

	local function show()
		local on = not staged and not carded
		history.Visible, status.Visible, legend.Visible, bottom.Visible = on, on, on, on
		worldText.Visible = on and worldText.Text ~= ""
		skip.Visible, exit.Visible = staged, not staged
	end

	local function layout()
		local size, k = UI.area(gui), tonumber(scale:GetAttribute("Base")) or 1
		W, H = size.X / k, size.Y / k
		tall = H > W
		root.Size = UDim2.fromOffset(W, H)
		local across = if tall then 4 else 8
		local step = M.Key + M.Gap
		local wide = across * step - M.Gap
		local deck = (8 // across) * step - M.Gap -- a altura das teclas
		local trayW, trayH = tray.Size.X.Offset, tray.Size.Y.Offset
		local span = if tall then math.max(wide, trayW) else math.max(wide, trayW + 2 * (M.Try + 22))
		local rowH = if tall then trayH + 14 + 92 else trayH
		bottom.Size = UDim2.fromOffset(span, deck + 14 + rowH)
		bottom.Position = UDim2.fromOffset(W / 2, H - M.Edge)
		for n, key in keys do
			key.Position = UDim2.fromOffset((span - wide) / 2 + ((n - 1) % across) * step, rowH + 14 + ((n - 1) // across) * step)
		end
		tray.Position = UDim2.fromOffset((span - trayW) / 2, 0)
		if tall then
			erase.Position, try.Position = UDim2.fromOffset((span - trayW) / 2, trayH + 20), UDim2.fromOffset((span + trayW) / 2 - M.Try, trayH + 14)
		else
			erase.Position, try.Position = UDim2.fromOffset((span - trayW) / 2 - 22 - M.Erase, (trayH - 80) / 2), UDim2.fromOffset((span + trayW) / 2 + 22, (trayH - 92) / 2)
		end
		note.Position = UDim2.fromOffset(span / 2, -12)
		local top = UI.TOP_INSET / k -- o botão do Roblox mora no alto, à esquerda
		history.Position = UDim2.fromOffset(M.Edge + 6, top + 6)
		exit.Position = UDim2.fromOffset(W - M.Edge, M.Edge)
		skip.Position = UDim2.fromOffset(W - M.Edge - 6, H - M.Edge - 6)
		local x, y = W - M.Side - M.Edge - 6, if tall then top + 6 else M.Edge + 86
		status.Position = UDim2.fromOffset(x, y)
		legend.Position = UDim2.fromOffset(x, y + 226)
		worldText.Position = UDim2.fromOffset(x, y + 346)
		if fitCard then
			fitCard()
		end
	end
	layout()
	gui:GetPropertyChangedSignal("AbsoluteSize"):Connect(layout)
	scale:GetAttributeChangedSignal("Base"):Connect(layout)

	---------------------------------------------------------------------

	function handle.Slots(list: { [number]: number })
		for i = 1, D.Slots do
			slots[i].Set(list[i], nil)
		end
	end

	function handle.Flip(i: number, sign: number, mark: number)
		local frame, half = slots[i].Box, D.Scene.Flip / 2
		if UI.lessMotion() then
			slots[i].Set(sign, mark)
			return
		end
		TweenService:Create(frame, TweenInfo.new(half, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Size = UDim2.fromOffset(M.Slot, 4) }):Play()
		task.delay(half, function()
			slots[i].Set(sign, mark)
			TweenService:Create(frame, TweenInfo.new(half, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Size = UDim2.fromOffset(M.Slot, M.Slot) }):Play()
		end)
	end

	function handle.State(state: Rules.State)
		for r, row in rows do
			local guess = state.Tries[r]
			for i, small in row do
				small.Set(if guess then tonumber(string.sub(guess.Guess, i, i)) else nil, if guess then guess.Marks[i] else nil)
			end
		end
		local n = D.Tries - #state.Tries
		chances.Text = if n == 1 then Locale.T("CODE_CHANCE") else Locale.T("CODE_CHANCES", { n = n })
		chances.TextColor3 = if n == 1 then GOLD else C.White
		local known = Rules.Known(state.Tries)
		for sign, key in keys do
			local mark = known[sign]
			dims[sign].Visible = mark ~= nil and mark > 0
			dims[sign].BackgroundColor3 = CodeSign.Tint(mark)
			key.BackgroundColor3 = if mark == 0 then rgb(120, 126, 152) else CREAM
		end
		total.Text = SceneKit.Money(state.Total)
		local share, text = progress(state)
		fill(share)
		left.Text = text
		worldText.Text = world(state) or ""
		show()
	end

	function handle.Say(text: string?, tone: string?, stay: boolean?)
		noteAt += 1
		local mine = noteAt
		note.Visible = text ~= nil and text ~= ""
		if not note.Visible then
			return
		end
		noteText.Text = text :: string
		noteText.TextColor3 = if tone == "bad" then rgb(255, 150, 140) elseif tone == "good" then rgb(150, 255, 160) else C.White
		local wide = game:GetService("TextService"):GetTextSize(text :: string, 28, UI.TitleFont, Vector2.new(4000, 100)).X
		note.Size = UDim2.fromOffset(math.min(W - 20, wide + 64), 46)
		UI.pulse(note, 0.1)
		if not stay then
			task.delay(M.Note, function()
				if noteAt == mine then
					note.Visible = false
				end
			end)
		end
	end

	function handle.Ready(on: boolean)
		try:SetAttribute("State", if on then nil else "gray")
		try.BackgroundColor3 = if on then C.Buy else C.Off
		if on then
			UI.pulse(try, 0.08)
		end
	end

	function handle.Busy(on: boolean)
		for _, button in { try, erase, table.unpack(keys) } do
			button:SetAttribute("Busy", if on then true else nil)
		end
		for _, tap in taps do
			tap:SetAttribute("Busy", if on then true else nil)
		end
		tryText.Text = if on then "..." else Locale.T("CODE_TRY")
	end

	function handle.Shake()
		UI.shake(tray)
	end

	function handle.Stage(on: boolean)
		staged = on
		show()
	end

	function handle.SetKeys(kind: string)
		for _, number in numbers do
			number.Visible = kind == "keyboard"
		end
	end

	-- a parte da largura da tela que sobra para o porco, à esquerda do cartão
	function handle.Free(): number
		return free
	end

	function handle.First(): GuiObject
		local done = card and card:FindFirstChild("Done", true)
		return if done and done:IsA("GuiObject") then done else keys[1]
	end

	---------------------------------------------------------------------
	-- O cartão do dia
	---------------------------------------------------------------------

	function handle.Card(state: Rules.State, money: number?, result: Rules.Result?)
		carded, staged = true, false
		show()
		if card then
			card:Destroy()
		end
		local cw, ch = M.Card[1], M.Card[2]
		local paper = UI.create("Frame", { Name = "Card", AnchorPoint = MIDDLE, Size = UDim2.fromOffset(cw, ch), BackgroundTransparency = 1, ZIndex = 8, Skin = false, Parent = root })
		card = paper
		Toy.Plate(paper, BLUE, 1)
		Toy.Sign(paper, Locale.T("CODE_TITLE"), BLUE, UDim2.fromOffset(cw / 2, 6), 74, cw - 80, 12)
		-- os quadradinhos, sem os desenhos: dá para mostrar para os amigos sem contar a senha
		local foot = ch - 206
		local head, room = 62, foot - 62 - 14
		local count = math.max(1, #state.Tries)
		local side = math.min(74, room / count - 8)
		local gx, gy = 44, head + (room - count * (side + 8) + 8) / 2
		for r, row in state.Tries do
			for i, mark in row.Marks do
				local small = tile(paper, "Square" .. r .. "_" .. i, gx + (i - 1) * (side + 8), gy + (r - 1) * (side + 8), side, 10)
				small.Set(nil, mark)
				UI.border(INK, 3).Parent = small.Box
			end
		end
		-- como foi: tudo numa coluna só, no meio da altura dos quadradinhos
		local x = gx + 4 * (side + 8) + 22
		local wide = cw - x - 40
		local story = UI.create("Frame", { Name = "Story", BackgroundTransparency = 1, ZIndex = 11, Skin = false, Parent = paper })
		local y = 0
		if state.Won then
			words(story, "How", 0, y, wide, 92, Locale.T("CODE_OPENED_IN", { n = #state.Tries }), { TextColor3 = GREEN, StrokeThickness = 5 })
			y += 94
		else
			words(story, "How", 0, y, wide, 56, Locale.T("CODE_FAILED"), { TextColor3 = VELVET, StrokeThickness = 4 })
			y += 58
		end
		words(story, "Joke", 0, y, wide, 30, Locale.T("CODE_SAY_" .. (if state.Won then #state.Tries else 0)), { TextColor3 = INK, StrokeThickness = 0 })
		y += 40
		if not state.Won then
			words(story, "Was", 0, y, wide, 26, Locale.T("CODE_WAS"), { TextColor3 = BLUE, StrokeThickness = 0 })
			local s = math.min(70, (wide - 24) / 4)
			for i = 1, D.Slots do
				local sign = tile(story, "Code" .. i, (wide - 4 * s - 24) / 2 + (i - 1) * (s + 8), y + 34, s, 1, 4)
				sign.Set(tonumber(string.sub(state.Code or "", i, i)), nil);
				(sign.Box:FindFirstChildOfClass("UIStroke") :: UIStroke).Color = BLUE
			end
			y += 48 + s
		end
		local gift = result and result.Mark
		if money and money > 0 then
			local cash = words(story, "Money", 0, y, wide, if gift then 56 else 68, "", { TextColor3 = GOLD, StrokeThickness = 4 })
			UI.countTo(cash, 0, money, 0.8, function(n: number)
				cash.Text = "+$" .. SceneKit.Money(n)
			end)
			y += if gift then 62 else 70
		end
		if gift and result then
			local ribbon = box(story, "Mark", 0, y, wide, 42, VELVET, 14, 1)
			UI.border(INK, 3).Parent = ribbon
			words(ribbon, "Text", 12, 7, wide - 24, 28, Locale.T("CODE_MARK", { n = gift }))
			y += 46
			if result.Pig then
				UI.label({ Name = "Pig", Position = UDim2.fromOffset(0, y + 4), Size = UDim2.fromOffset(wide, 52), Text = Locale.T("CODE_PIG_" .. result.Pig), Font = UI.NumberFont, TextWrapped = true, TextColor3 = INK, StrokeThickness = 0, ZIndex = 4, Parent = story })
				y += 56
			end
		end
		story.Position, story.Size = UDim2.fromOffset(x, head + math.max(0, (room - y) / 2)), UDim2.fromOffset(wide, y)
		-- embaixo: o que vem amanhã
		box(paper, "Line", 36, foot, cw - 72, 4, BLUE, 2, 10).BackgroundTransparency = 0.6
		words(paper, "Total", 40, foot + 14, 70, 58, SceneKit.Money(state.Total), { TextColor3 = GOLD, StrokeThickness = 4, ZIndex = 11 })
		UI.label({ Name = "TotalName", Position = UDim2.fromOffset(120, foot + 12), Size = UDim2.fromOffset(cw / 2 - 130, 24), Text = Locale.T("CODE_TOTAL"), Font = UI.NumberFont, TextXAlignment = Enum.TextXAlignment.Left, TextColor3 = INK, StrokeThickness = 0, ZIndex = 11, Parent = paper })
		local share, text = progress(state)
		local _, pour = Toy.Tube(paper, { Name = "Bar", Position = UDim2.fromOffset(118, foot + 38), Size = UDim2.fromOffset(cw / 2 - 130, 30), ZIndex = 11 }, C.Gain)
		pour(share)
		UI.label({ Name = "Left", Position = UDim2.fromOffset(118, foot + 72), Size = UDim2.fromOffset(cw / 2 - 130, 50), Text = text, TextWrapped = true, Font = UI.NumberFont, TextColor3 = BLUE, StrokeThickness = 0, ZIndex = 11, Parent = paper })
		local h, m = Rules.Clock(state.Left)
		words(paper, "Fresh", cw / 2 + 10, foot + 22, cw / 2 - 46, 36, Locale.T("CODE_NEW_IN", { h = h, m = m }), { TextColor3 = INK, StrokeThickness = 0, ZIndex = 11 })
		local many = world(state)
		if many then
			UI.label({ Name = "World", Position = UDim2.fromOffset(cw / 2 + 10, foot + 66), Size = UDim2.fromOffset(cw / 2 - 46, 26), Text = many, Font = UI.NumberFont, TextColor3 = INK, StrokeThickness = 0, ZIndex = 11, Parent = paper })
		end
		press({ Name = "Done", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, 26), Size = UDim2.fromOffset(390, if tall then 98 else 84), BackgroundColor3 = if money then C.Buy else C.Blue, ZIndex = 13, Parent = paper }, Locale.T(if money then "CODE_COINS" else "CODE_BYE"), acts.Done)
		fitCard = function()
			local k = math.min(1, (W - 24) / cw, (H - 90) / ch)
			local fit = paper:FindFirstChild("Fit") :: UIScale? or UI.create("UIScale", { Name = "Fit", Parent = paper })
			fit.Scale = k
			local middle = if tall then W / 2 else math.min(W * 0.675, W - cw * k / 2 - 20)
			paper.Position = UDim2.fromOffset(middle, if tall then H - M.Edge - 24 - ch * k / 2 else H / 2)
			free = (middle - cw * k / 2 - 10) / W
		end
		fitCard()
	end

	return handle
end

return CodeScreen
