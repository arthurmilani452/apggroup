--[[
	HackScreen (ModuleScript em StarterPlayer > StarterPlayerScripts): só o desenho do aparelho de abrir a vitrine do Lendário, a gambiarra do ladrão: uma
	calculadora velha com fita isolante, etiqueta de fita crepe e uma antena com palha de aço na ponta. Quem decide quando abrir, o que mostrar e o
	que mandar ao servidor é o HackGame.
	  • HackScreen.Build(parent, onKey, onClose)  monta o aparelho; onKey(n) a cada toque num botão (Dial: 1; Lights: a luz; Wires: o encaixe).
	    Devolve:
	      Root                             a janela
	      SetRound(view)                   uma rodada nova: o desafio e a dica (view = o HackRules.View do servidor)
	      Say(text, tone?)                 o visor: "" normal, "good" ou "bad"
	      SetLocks(count, popped)          as lâmpadas das travas: quantas são e quantas já estouraram (verdes)
	      SetTime(share)                   a pilha, de 1 a 0
	      SetPointer(x), Hit(n)            Dial: o ponteiro (0 a 1); a faixa n foi acertada
	      Flash(pad?), SetPads(on)         Lights: acende uma (nil = nenhuma); os botões valem ou não
	      Pick(n?), Link(n, to)            Wires: o fio da vez; ligou o fio n no encaixe `to`
	      Press(n), Fail(), Win()          o botão apertado; errou; a vitrine abriu
	      Warn(on)                         segurança chegando: o bilhete e a beirada ficam vermelhos, e ele diz como largar tudo
	      SetKeys(kind)                    "keyboard", "gamepad" ou "touch" (sem legenda)
	Cada cor vem com um desenho: dá para jogar sem ver as cores. Com a tela em pé ele sobe, para cima do botão de pulo e do direcional. Tamanhos em Config.Hacker.UI, na referência de 1280 x 720.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds"))
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local MuseumScreen = require(script.Parent:WaitForChild("MuseumScreen"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local HackScreen = {}

local H = Config.Hacker
local M = H.UI
local C = UI.Colors
local rgb = Color3.fromRGB

local BODY, BODY_DARK = rgb(238, 222, 184), rgb(203, 180, 134) -- o plástico amarelado de calculadora velha
local LCD, LCD_INK = rgb(203, 206, 176), rgb(46, 48, 40)
local TAPE, TAPE_SHINE = rgb(38, 38, 46), rgb(82, 82, 96)
local CREPE, WOOL = rgb(247, 230, 170), rgb(150, 156, 170)
local HAND = Enum.Font.PermanentMarker -- a letra de canetão das etiquetas
local GREEN, YELLOW, RED = rgb(74, 208, 92), rgb(255, 200, 44), rgb(240, 66, 58)
local CROSS = rgb(122, 128, 255)
local KINDS = { MuseumScreen.SymbolColors[1], MuseumScreen.SymbolColors[2], MuseumScreen.SymbolColors[3], MuseumScreen.SymbolColors[4], CROSS }
local AREA = { X = 24, Y = 98, W = M.W - 48, H = M.H - 118 } -- onde fica o desafio
local PADS = { Enum.KeyCode.ButtonX, Enum.KeyCode.ButtonY, Enum.KeyCode.ButtonB, Enum.KeyCode.ButtonA, Enum.KeyCode.ButtonR1 }
local PAD_TEXT = { "X", "Y", "B", "A", "R1" }

HackScreen.Colors = KINDS

---------------------------------------------------------------------
-- Peças
---------------------------------------------------------------------

local function box(parent: Instance, name: string, x: number, y: number, w: number, h: number, color: Color3, round: number, z: number?, turn: number?): Frame
	return UI.create("Frame", {
		Name = name, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(w, h), BackgroundColor3 = color,
		BorderSizePixel = 0, Rotation = turn or 0, ZIndex = z or 1, Skin = false, Parent = parent,
	}, { UI.corner(round) })
end

-- o desenho de cada tipo: os quatro do museu e a cruz
local function symbol(parent: Instance, kind: number, side: number, z: number, dark: Color3): Frame
	local at = { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromOffset(side, side), ZIndex = z }
	local holder: Frame
	if kind <= 4 then
		holder = MuseumScreen.Symbol(parent, kind, at, dark)
	else
		holder = UI.create("Frame", { Name = "Symbol", BackgroundTransparency = 1, Parent = parent })
		for key, value in at :: any do
			(holder :: any)[key] = value
		end
		for turn = 0, 1 do
			box(holder, "Bar", side / 2, side / 2, side * 0.34, side * 0.96, CROSS, 5, z, turn * 90)
		end
	end
	for _, d in holder:GetDescendants() do
		if d:IsA("GuiObject") then
			d.ZIndex = z
		end
	end
	return holder
end

-- um fio: pedacinhos redondos numa curva de A até B (com contorno por baixo)
local function cable(parent: Instance, name: string, a: Vector2, b: Vector2, color: Color3, sag: number, wide: number, z: number): Frame
	local holder = UI.create("Frame", { Name = name, Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = z, Skin = false, Parent = parent })
	local n = 9
	local before = a
	for i = 1, n do
		local t = i / n
		local p = a:Lerp(b, t * t * (3 - 2 * t)) -- sai e chega em pé
		p = Vector2.new(p.X, a.Y + (b.Y - a.Y) * t + sag * math.sin(math.pi * t))
		local d = p - before
		local mid = (p + before) / 2
		for k, extra in { 7, 0 } do
			box(holder, if k == 1 then "Edge" else "Wire", mid.X, mid.Y, wide + extra, d.Magnitude + wide + extra * 0.4, if k == 1 then C.Ink else color, 99, z + k - 1, math.deg(math.atan2(d.Y, d.X)) + 90)
		end
		before = p
	end
	return holder
end

---------------------------------------------------------------------
-- O aparelho
---------------------------------------------------------------------

function HackScreen.Build(parent: Instance, onKey: (number) -> (), onClose: () -> ()): any
	local handle: any = {}
	local calm = UI.lessMotion()
	local keys: { GuiButton } = {} -- os botões do desafio de agora
	local hints: { Instance } = {}
	local inputKind = "touch"

	local root = UI.create("Frame", {
		Name = "Hacker", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -M.Bottom), Size = UDim2.fromOffset(M.W, M.H),
		BackgroundTransparency = 1, Active = true, Skin = false, Parent = parent, -- Active: o toque no aparelho não vira toque no mundo
	})
	UI.autoScale(root)
	handle.Root = root
	-- em pé, o aparelho ocupa a largura toda: fica acima do botão de pulo e do direcional do Roblox (que crescem na tela grande)
	local function sit()
		local gui = parent :: ScreenGui
		local size = if gui.AbsoluteSize.X > 0 then gui.AbsoluteSize else UI.viewport()
		local lift = if size.Y <= size.X then M.Bottom elseif math.min(size.X, size.Y) <= 500 then M.Lift else M.LiftBig
		root.Position = UDim2.new(0.5, 0, 1, -lift)
	end
	sit();
	(parent :: ScreenGui):GetPropertyChangedSignal("AbsoluteSize"):Connect(sit)

	-- a antena, por trás: a vareta e a bola de palha de aço (rabiscos cinza)
	local mast = box(root, "Mast", M.W - 74, -44, 12, 130, WOOL, 6, 0, 13)
	UI.border(C.Ink, 3).Parent = mast
	local wool = UI.create("Frame", { Name = "Wool", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(M.W - 58, -108), Size = UDim2.fromOffset(64, 58), BackgroundTransparency = 1, ZIndex = 1, Skin = false, Parent = root })
	UI.border(C.Ink, 3).Parent = box(wool, "Ball", 32, 29, 52, 48, rgb(134, 140, 156), 99, 1)
	for i, look in { { 0, 26 }, { 34, 20 }, { 68, 28 }, { 101, 18 }, { 128, 27 }, { 158, 14 } } do
		local curl = box(wool, "Curl" .. i, 32 + (i % 3 - 1) * 3, 29 + (i % 2) * 4 - 2, 54, look[2], WOOL, 99, 1, look[1])
		curl.BackgroundTransparency = 1
		UI.border(if i % 2 == 0 then rgb(222, 226, 236) else rgb(92, 97, 114), 3).Parent = curl
	end

	-- o corpo: a beirada escura, o plástico e o brilho de cima
	Toy.Shadow(root, 0.55, 8)
	local shell = box(root, "Shell", M.W / 2, M.H / 2 + 5, M.W, M.H, C.Ink, 40, 1)
	box(root, "Lip", M.W / 2, M.H / 2 + 1, M.W - 10, M.H - 8, BODY_DARK, 36, 1)
	box(root, "Body", M.W / 2, M.H / 2 - 5, M.W - 10, M.H - 20, BODY, 36, 1)
	box(root, "Shine", M.W / 2, 13, M.W - 90, 6, rgb(255, 246, 222), 3, 1)

	-- o visor
	local lcd = box(root, "Lcd", 294, 53, 540, 62, LCD, 14, 2)
	UI.border(C.Ink, 4).Parent = lcd
	box(lcd, "Glare", 270, 7, 516, 5, rgb(226, 229, 206), 3, 2)
	local title = UI.label({
		Name = "Say", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, 16, 0.5, 1), Size = UDim2.fromOffset(306, 36), Text = "", Font = UI.TitleFont,
		TextColor3 = LCD_INK, StrokeThickness = 0, TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 3, Parent = lcd,
	})
	local locks = UI.create("Frame", { Name = "Locks", AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, -108, 0.5, 0), Size = UDim2.fromOffset(100, 46), BackgroundTransparency = 1, ZIndex = 3, Skin = false, Parent = lcd })
	-- a pilha: o tempo
	local cell = box(lcd, "Battery", 482, 31, 78, 34, LCD, 8, 3)
	UI.border(LCD_INK, 4).Parent = cell
	box(lcd, "Tip", 527, 31, 8, 16, LCD_INK, 3, 3)
	local charge = UI.create("Frame", { Name = "Charge", Position = UDim2.fromOffset(5, 5), Size = UDim2.fromOffset(68, 24), BackgroundColor3 = LCD_INK, BorderSizePixel = 0, ZIndex = 4, Skin = false, Parent = cell }, { UI.corner(4) })

	-- fechar
	local close = UI.bare({ Name = "Close", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(M.W - 14, 18), Size = UDim2.fromOffset(54, 54), ZIndex = 8, Selectable = false, Parent = root }, "", onClose)
	Toy.Image(close, "Mark", "toy_xis", { Size = UDim2.fromScale(1, 1), ZIndex = 8 })

	-- as fitas isolantes e a etiqueta de fita crepe
	for i, t in { { 22, M.H - 18, 132, 34, -40, 1 }, { M.W - 92, 6, 96, 30, 11, 5 } } do
		local tape = box(root, "Tape" .. i, t[1], t[2], t[3], t[4], TAPE, 4, t[6], t[5]) -- a do canto passa por baixo dos botões
		box(tape, "Shine", t[3] / 2, 8, t[3] - 14, 4, TAPE_SHINE, 2, t[6])
	end
	local tag = box(root, "Tag", 104, 3, 170, 34, CREPE, 3, 5, -4)
	UI.label({
		Name = "Owner", Position = UDim2.fromOffset(8, 3), Size = UDim2.new(1, -16, 1, -6), Text = Locale.T("HACK_LABEL"), Font = HAND, TextColor3 = rgb(40, 44, 120), StrokeThickness = 0, ZIndex = 6, Parent = tag,
	})

	-- a dica da primeira vez: um bilhete preso em cima
	local note = box(root, "Note", 262, -40, 500, 46, rgb(255, 250, 226), 8, 3, -1)
	UI.border(C.Ink, 3).Parent = note
	local tip = UI.label({ Name = "Tip", Position = UDim2.fromOffset(14, 8), Size = UDim2.new(1, -28, 1, -16), Text = "", TextColor3 = C.Ink, StrokeThickness = 0, ZIndex = 4, Parent = note })
	note.Visible = false
	local first, guarded = false, false -- o bilhete tem a dica; e o segurança está chegando

	local area = UI.create("Frame", { Name = "Game", Position = UDim2.fromOffset(AREA.X, AREA.Y), Size = UDim2.fromOffset(AREA.W, AREA.H), BackgroundTransparency = 1, ZIndex = 2, Skin = false, Parent = root })

	-------------------------------------------------------------
	-- As três telas
	-------------------------------------------------------------
	local function key(n: number, props: { [string]: any }, text: string): (TextButton, TextLabel)
		props.Name, props.Selectable, props.Parent, props.ZIndex = "Key" .. n, false, area, 3
		local button, label = UI.button(props, text, function() end)
		-- vale quando o dedo encosta, não quando solta: no ponteiro, meio décimo de segundo já é outra faixa
		local function down(input: InputObject)
			if button.Active and (input.UserInputType == Enum.UserInputType.Touch or input.UserInputType == Enum.UserInputType.MouseButton1) then
				onKey(n)
			end
		end
		button.InputBegan:Connect(down)
		local touch = button:FindFirstChild("TouchArea")
		if touch then
			(touch :: GuiObject).InputBegan:Connect(down)
		end
		keys[n] = button
		return button, label
	end

	local build: { [string]: (any) -> () } = {}

	-- o ponteiro: os tracinhos num arco, os verdes são a faixa da vez
	function build.Dial(view: any)
		local cx, cy, radius = 176, 158, 138
		local half = H.Dial.Band[view.level] / 2
		local plate = box(area, "Gauge", cx, 90, 336, 176, rgb(255, 250, 236), 26, 2)
		UI.border(C.Ink, 4).Parent = plate
		local ticks: { Frame } = {}
		local count = 25
		for i = 0, count - 1 do
			local x = i / (count - 1)
			local a = math.rad(-66 + 132 * x)
			ticks[i + 1] = box(area, "Tick" .. i, cx + radius * math.sin(a), cy - radius * math.cos(a), 9, 24, C.Mute, 5, 3, math.deg(a))
		end
		-- a lâmpada da gambiarra no meio: o bulbo amarelo e a rosca
		box(area, "BulbCap", cx, cy - 28, 18, 16, C.Mute, 4, 3)
		local bulb = box(area, "Bulb", cx, cy - 50, 36, 38, YELLOW, 99, 3)
		UI.border(C.Ink, 3).Parent = bulb
		box(area, "BulbShine", cx - 7, cy - 57, 9, 12, rgb(255, 246, 206), 99, 4, 20)
		-- o ponteiro gira pelo meio: metade dele é vazia
		local needle = UI.create("Frame", { Name = "Needle", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(cx, cy), Size = UDim2.fromOffset(12, 2 * (radius - 8)), BackgroundTransparency = 1, Rotation = -66, ZIndex = 5, Skin = false, Parent = area })
		local hand = box(needle, "Hand", 6, 42, 11, 84, C.Ink, 6, 5)
		box(hand, "Red", 5.5, 40, 5, 70, RED, 3, 6)
		local lamps: { Frame } = {}
		for i = 1, view.total do
			lamps[i] = box(area, "Hit" .. i, cx + (i - (view.total + 1) / 2) * 34, cy + 4, 22, 22, C.Mute, 99, 6)
			UI.border(C.Ink, 3).Parent = lamps[i]
		end
		local _, label = key(1, { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(464, 90), Size = UDim2.fromOffset(196, 150), BackgroundColor3 = C.Danger, Radius = 40 }, Locale.T("HACK_HIT"))
		label.Size, label.Position = UDim2.new(1, -40, 0, 62), UDim2.new(0, 20, 0.5, -36)
		function handle.SetPointer(x: number)
			needle.Rotation = -66 + 132 * x
		end
		local function band(n: number)
			local c = view.bands[n]
			for i, tick in ticks do
				local on = c ~= nil and math.abs((i - 1) / (count - 1) - c) <= half
				tick.BackgroundColor3 = if on then GREEN else C.Mute
				tick.Size = if on then UDim2.fromOffset(15, 38) else UDim2.fromOffset(9, 24)
			end
		end
		function handle.Hit(n: number)
			local lamp = lamps[n]
			if lamp then
				lamp.BackgroundColor3 = GREEN
				if not calm then
					UI.pulse(lamp, 0.4)
				end
			end
			band(n + 1)
		end
		band(1)
	end

	-- o pisca-pisca: quatro lâmpadas penduradas num fio, cada uma com o seu desenho
	function build.Lights(_)
		local side, gap = 118, 24
		local left = (AREA.W - 4 * side - 3 * gap) / 2 + side / 2
		local before = Vector2.new(-6, 6)
		for i = 1, 5 do
			local to = if i <= 4 then Vector2.new(left + (i - 1) * (side + gap), 20) else Vector2.new(AREA.W + 6, 6)
			cable(area, "Cord" .. i, before, to, rgb(40, 120, 70), 12, 7, 1)
			before = to
		end
		local bulbs: { any } = {}
		for n = 1, 4 do
			local x = left + (n - 1) * (side + gap)
			box(area, "Cap" .. n, x, 24, 48, 34, C.Ink, 9, 2)
			local color = KINDS[n]
			local dim = color:Lerp(rgb(70, 60, 92), 0.52)
			local button = key(n, { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(x, 100), Size = UDim2.fromOffset(side, 128), BackgroundColor3 = dim, Radius = 56, Skin = false, AutoButtonColor = false }, "")
			local glow = box(area, "Glow" .. n, x, 100, side + 30, 158, color, 74, 2)
			glow.BackgroundTransparency = 1
			symbol(button, n, 56, 5, C.Ink)
			bulbs[n] = { button = button, glow = glow, color = color, dim = dim }
		end
		function handle.Flash(pad: number?)
			for n, bulb in bulbs do
				local on = n == pad
				bulb.button.BackgroundColor3 = if on then bulb.color:Lerp(C.White, 0.45) else bulb.dim
				bulb.glow.BackgroundTransparency = if on then 0.45 else 1
				if on and not calm then
					UI.pulse(bulb.button, 0.1)
				end
			end
		end
		function handle.SetPads(on: boolean)
			for _, bulb in bulbs do
				bulb.button.Active = on
			end
		end
	end

	-- os fios: em cima as pontas, embaixo as tomadas; o fio da vez balança e a pessoa toca na tomada com o mesmo desenho
	function build.Wires(view: any)
		local n = #view.top
		local side = 92
		local gap = math.min(40, (AREA.W - n * side) / n)
		local left = (AREA.W - n * side - (n - 1) * gap) / 2 + side / 2
		local function at(i: number): number
			return left + (i - 1) * (side + gap)
		end
		local plugs: { Frame } = {}
		for i, kind in view.top do
			box(area, "Lead" .. i, at(i), -4, 16, 26, C.Ink, 4, 2)
			local plug = box(area, "Plug" .. i, at(i), 28, 70, 56, KINDS[kind]:Lerp(C.White, 0.15), 16, 4)
			UI.border(C.Ink, 4).Parent = plug
			symbol(box(plug, "Hole", 35, 28, 44, 44, C.Ink, 99, 4), kind, 28, 5, C.Ink)
			plugs[i] = plug
		end
		for i, kind in view.bottom do
			local button = key(i, { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(at(i), 131), Size = UDim2.fromOffset(side, 88), BackgroundColor3 = rgb(250, 247, 240), Radius = 22 }, "")
			local hole = box(button, "Hole", side / 2, 38, 58, 58, C.Ink, 99, 4)
			symbol(hole, kind, 36, 5, C.Ink)
		end
		local arrow = box(area, "Now", at(1), 28, 90, 74, YELLOW, 24, 3) -- a moldura amarela do fio da vez
		UI.border(C.Ink, 3).Parent = arrow
		arrow.Visible = false
		function handle.Pick(i: number?)
			arrow.Visible = i ~= nil
			if i then
				arrow.Position = UDim2.fromOffset(at(i), 28)
				if not calm then
					UI.pulse(arrow, 0.14)
				end
			end
		end
		function handle.Link(i: number, to: number)
			cable(area, "Cable" .. i, Vector2.new(at(i), 54), Vector2.new(at(to), 116), KINDS[view.top[i]], 0, 11, 6)
			keys[to].Active = false
		end
	end

	-------------------------------------------------------------
	-- O que o HackGame chama
	-------------------------------------------------------------
	local kindNow: string? = nil

	function handle.Say(text: string, tone: string?)
		title.Text = UI.upper(text)
		title.TextColor3 = if tone == "bad" then rgb(170, 28, 24) elseif tone == "good" then rgb(18, 104, 44) else LCD_INK
		lcd.BackgroundColor3 = if tone == "bad" then rgb(246, 190, 176) elseif tone == "good" then rgb(188, 236, 176) else LCD
	end

	-- uma lampadinha por trava, igual às da vitrine: vermelha fechada, verde estourada, a da vez maior
	function handle.SetLocks(count: number, popped: number)
		locks:ClearAllChildren()
		for i = 1, count do
			local x = 100 - (count - i) * 26 - 12
			box(locks, "Cap" .. i, x, 37, 10, 10, LCD_INK, 3, 3)
			local lamp = box(locks, "Lock" .. i, x, 21, if i == popped + 1 then 22 else 17, if i == popped + 1 then 28 else 22, if i <= popped then GREEN else RED, 99, 4)
			UI.border(LCD_INK, 3).Parent = lamp
			if i == popped and not calm then
				UI.pulse(lamp, 0.35)
			end
		end
	end

	function handle.SetTime(share: number)
		share = math.clamp(share, 0, 1)
		charge.Size = UDim2.fromOffset(math.floor(68 * share + 0.5), 24)
		charge.BackgroundColor3 = if share > 0.35 then LCD_INK else rgb(190, 34, 28)
	end

	local function paper()
		note.Visible = first or guarded
		note.BackgroundColor3 = if guarded then RED else rgb(255, 250, 226)
		tip.Text = if guarded then Locale.T("HACK_RUN") elseif kindNow then Locale.T("HACK_TIP_" .. kindNow) else ""
		tip.TextColor3 = if guarded then C.White else C.Ink
		shell.BackgroundColor3 = if guarded then RED else C.Ink
	end

	function handle.Warn(on: boolean)
		if on == guarded then
			return
		end
		guarded = on
		paper()
		if on and not calm then
			UI.pulse(note, 0.12)
		end
	end

	function handle.SetRound(view: any)
		area:ClearAllChildren()
		table.clear(keys)
		handle.SetPointer, handle.Hit, handle.Flash, handle.SetPads, handle.Pick, handle.Link = nil, nil, nil, nil, nil, nil
		kindNow = view.kind
		build[view.kind](view)
		first = view.first == true
		paper()
		handle.SetKeys(inputKind)
		handle.SetTime(1)
	end

	function handle.SetKeys(kind: string)
		inputKind = kind
		for _, hint in hints do
			hint:Destroy()
		end
		table.clear(hints)
		if kind == "touch" then
			return
		end
		for n, button in keys do
			local pad = if kindNow == "Dial" then 4 else n
			local image = ""
			if kind == "gamepad" then
				local ok, id = pcall(UserInputService.GetImageForKeyCode, UserInputService, PADS[pad])
				image = if ok and type(id) == "string" then id else ""
			end
			local chip = box(button, "KeyHint", 18, 18, 32, 32, C.Ink, 10, 7)
			if image ~= "" then
				UI.create("ImageLabel", { Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Image = image, ZIndex = 8, Parent = chip })
			else
				UI.label({ Position = UDim2.fromOffset(3, 4), Size = UDim2.new(1, -6, 1, -8), Text = if kind == "gamepad" then PAD_TEXT[pad] elseif kindNow == "Dial" then "E" else tostring(n), StrokeThickness = 0, ZIndex = 8, Parent = chip })
			end
			table.insert(hints, chip)
		end
	end

	function handle.Press(n: number)
		local button = keys[n]
		if button and not calm then
			UI.pulse(button, -0.08)
		end
	end

	-- escurece o desafio e trava os botões
	function handle.Rest(on: boolean)
		for _, button in keys do
			button.Active = not on
		end
	end

	function handle.Fail()
		handle.Rest(true)
		shell.BackgroundColor3 = RED
		task.delay(0.6, function()
			paper()
		end)
		if not calm then
			UI.shake(root)
		end
	end

	function handle.Win()
		handle.Rest(true)
		if not calm then
			UI.pulse(lcd, 0.06)
		end
	end

	if AssetIds.toy_xis == nil then
		close.Text = "X"
	end
	if not calm then
		UI.popIn(root)
	end
	return handle
end

return HackScreen
