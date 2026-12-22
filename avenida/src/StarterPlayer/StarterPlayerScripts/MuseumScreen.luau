--[[
	MuseumScreen (ModuleScript em StarterPlayer > StarterPlayerScripts): só o desenho da tela do desafio do Museu do Sol. Quem decide
	quando abrir, o que mostrar e o que mandar ao servidor é o MuseumGame.
	  • MuseumScreen.Symbol(parent, id, props)  um símbolo desenhado com peças da interface (sem imagem): 1 disco, 2 pirâmide de degraus,
	                                            3 bloco, 4 estrela. As quatro silhuetas são diferentes: dá para jogar sem ver as cores
	  • MuseumScreen.Build(parent, onKey)       monta a tela; onKey(1 a 4) a cada botão tocado. Devolve:
	      Root, Buttons                          a janela e os quatro botões
	      SetStep(step, total, key)              o símbolo da vez e as marcas dos que já foram
	      SetTime(left, seconds)                 a barra e os segundos que faltam
	      SetKeys(kind)                          "keyboard" (1 a 4), "gamepad" (X Y B A) ou "touch" (sem legenda)
	      Press(key), Win(), Fail()              o botão apertado; o fim, certo ou errado
	Tamanhos em Config.MuseumUI, na tela de referência (1280 x 720): o UIKit.autoScale ajusta ao celular.
]]

local GuiService = game:GetService("GuiService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local MuseumScreen = {}

local M = Config.MuseumUI
local C = UI.Colors
local PAD_KEYS = { Enum.KeyCode.ButtonX, Enum.KeyCode.ButtonY, Enum.KeyCode.ButtonB, Enum.KeyCode.ButtonA }
local PAD_TEXT = { "X", "Y", "B", "A" }

MuseumScreen.SymbolColors = { C.Gold, C.Orange, C.Teal, C.Pink }

---------------------------------------------------------------------
-- Os símbolos
---------------------------------------------------------------------

-- uma peça do símbolo: centro (x, y) e tamanho (w, h) de 0 a 1 do quadrado do símbolo; round = o canto, de 0 a 0,5
local function piece(parent: Instance, x: number, y: number, w: number, h: number, color: Color3, round: number, rotation: number?)
	return UI.create("Frame", {
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(x, y),
		Size = UDim2.fromScale(w, h),
		BackgroundColor3 = color,
		BorderSizePixel = 0,
		Rotation = rotation or 0,
		Parent = parent,
	}, { UI.create("UICorner", { CornerRadius = UDim.new(round, 0) }) })
end

local DRAW: { (Instance, Color3, Color3) -> () } = {
	function(at, color, dark) -- disco: anel com o miolo
		piece(at, 0.5, 0.5, 0.92, 0.92, color, 0.5)
		piece(at, 0.5, 0.5, 0.6, 0.6, dark, 0.5)
		piece(at, 0.5, 0.5, 0.34, 0.34, color, 0.5)
	end,
	function(at, color) -- pirâmide de degraus
		for i, w in { 0.26, 0.5, 0.74, 0.98 } do
			piece(at, 0.5, 0.17 + (i - 1) * 0.22, w, 0.2, color, 0.2)
		end
	end,
	function(at, color, dark) -- bloco: quadrado cheio com um quadrado dentro
		piece(at, 0.5, 0.5, 0.82, 0.82, color, 0.12)
		piece(at, 0.5, 0.5, 0.46, 0.46, dark, 0.12)
		piece(at, 0.5, 0.5, 0.22, 0.22, color, 0.12)
	end,
	function(at, color, dark) -- estrela de oito pontas
		piece(at, 0.5, 0.5, 0.7, 0.7, color, 0.04)
		piece(at, 0.5, 0.5, 0.7, 0.7, color, 0.04, 45)
		piece(at, 0.5, 0.5, 0.26, 0.26, dark, 0.5)
	end,
}

function MuseumScreen.Symbol(parent: Instance, id: number, props: { [string]: any }?, dark: Color3?): Frame
	local holder = UI.create("Frame", { Name = "Symbol", BackgroundTransparency = 1, Parent = parent }, { UI.aspect(1) })
	for key, value in props or {} do
		holder[key] = value
	end
	holder:SetAttribute("Symbol", id)
	DRAW[id](holder, MuseumScreen.SymbolColors[id], dark or C.Panel)
	return holder
end

---------------------------------------------------------------------
-- A tela
---------------------------------------------------------------------

local function calmMotion(): boolean
	local ok, value = pcall(function()
		return GuiService.ReducedMotionEnabled
	end)
	return ok and value == true
end

function MuseumScreen.Build(parent: Instance, onKey: (number) -> ()): any
	local handle: any = { Buttons = {} }
	local root = UI.create("Frame", {
		Name = "Museum",
		AnchorPoint = Vector2.new(0.5, 1),
		Position = UDim2.new(0.5, 0, 1, -M.Bottom),
		Size = UDim2.fromOffset(M.W, M.H),
		BackgroundColor3 = C.Panel,
		BorderSizePixel = 0,
		Active = true, -- o toque na janela não vira toque no mundo
		Parent = parent,
	}, { UI.corner(20) })
	local border = UI.border(C.Gold, 4)
	border.Parent = root
	UI.autoScale(root)
	handle.Root = root

	UI.label({
		Name = "Title",
		Position = UDim2.fromOffset(20, 10),
		Size = UDim2.new(1, -40, 0, 32),
		Text = Locale.T("MUSEUM_TITLE"),
		TextColor3 = C.Gold,
		Parent = root,
	})

	-- as marcas dos símbolos já acertados
	local marks = UI.create("Frame", {
		Name = "Marks",
		AnchorPoint = Vector2.new(0, 0.5),
		Position = UDim2.fromOffset(22, 102),
		Size = UDim2.fromOffset(176, 40),
		BackgroundTransparency = 1,
		Parent = root,
	}, {
		UI.create("UIListLayout", {
			FillDirection = Enum.FillDirection.Horizontal,
			HorizontalAlignment = Enum.HorizontalAlignment.Center,
			VerticalAlignment = Enum.VerticalAlignment.Center,
			SortOrder = Enum.SortOrder.LayoutOrder,
			Padding = UDim.new(0, 5),
		}),
	})

	-- o símbolo da vez, grande, no meio
	local target = UI.create("Frame", {
		Name = "Target",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.new(0.5, 0, 0, 102),
		Size = UDim2.fromOffset(M.TargetSize, M.TargetSize),
		BackgroundColor3 = C.Dark,
		BorderSizePixel = 0,
		Parent = root,
	}, { UI.corner(18) })
	local targetBorder = UI.border(C.Gold, 3)
	targetBorder.Parent = target

	local seconds = UI.label({
		Name = "Seconds",
		AnchorPoint = Vector2.new(1, 0.5),
		Position = UDim2.new(1, -22, 0, 102),
		Size = UDim2.fromOffset(176, 50),
		Text = "",
		Parent = root,
	})

	local track = UI.create("Frame", {
		Name = "Time",
		Position = UDim2.fromOffset(24, 162),
		Size = UDim2.new(1, -48, 0, 14),
		BackgroundColor3 = C.Dark,
		BorderSizePixel = 0,
		Parent = root,
	}, { UI.corner(7) })
	local fill = UI.create("Frame", {
		Name = "Fill",
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = C.Green,
		BorderSizePixel = 0,
		Parent = track,
	}, { UI.corner(7) })

	-- os quatro botões, sempre na mesma ordem
	local side = M.ButtonSize
	local count = #MuseumScreen.SymbolColors
	local left = (M.W - count * side - (count - 1) * M.Gap) / 2
	local hints: { Instance } = {}
	for key = 1, count do
		local button, text = UI.button({
			Name = "Key" .. key,
			Position = UDim2.fromOffset(left + (key - 1) * (side + M.Gap), 190),
			Size = UDim2.fromOffset(side, side),
			BackgroundColor3 = C.Row,
			Selectable = false, -- no controle a resposta é pelos botões X Y B A, não pelo cursor
			Parent = root,
		}, Locale.T("MUSEUM_SYMBOL_" .. key), function()
			onKey(key)
		end)
		text.AnchorPoint = Vector2.new(0, 1)
		text.Position = UDim2.new(0, 6, 1, -5)
		text.Size = UDim2.new(1, -12, 0, 22)
		MuseumScreen.Symbol(button, key, {
			AnchorPoint = Vector2.new(0.5, 0),
			Position = UDim2.new(0.5, 0, 0, 12),
			Size = UDim2.fromOffset(side - 46, side - 46),
		}, C.Dark)
		handle.Buttons[key] = button
	end

	UI.label({
		Name = "Hint",
		AnchorPoint = Vector2.new(0, 1),
		Position = UDim2.new(0, 20, 1, -8),
		Size = UDim2.new(1, -40, 0, 20),
		Text = Locale.T("MUSEUM_HINT"),
		TextColor3 = C.TextSoft,
		StrokeThickness = 1.5,
		Parent = root,
	})

	local shown: { [number]: number } = {} -- o símbolo de cada passo que já apareceu
	local calm = calmMotion()
	if not calm then
		UI.popIn(root)
	end

	function handle.SetStep(step: number, total: number, key: number)
		for _, child in marks:GetChildren() do
			if child:IsA("Frame") then
				child:Destroy()
			end
		end
		shown[step] = key
		for i = 1, total do
			local mark = UI.create("Frame", {
				Name = "Mark" .. i,
				LayoutOrder = i,
				Size = UDim2.fromOffset(38, 38),
				BackgroundColor3 = if i < step then C.Green elseif i == step then C.Row else C.Dark,
				BorderSizePixel = 0,
				Parent = marks,
			}, { UI.corner(10), UI.border(if i == step then C.Gold else C.Dark, 2) })
			if i < step and shown[i] then
				MuseumScreen.Symbol(mark, shown[i], { Position = UDim2.fromOffset(7, 7), Size = UDim2.new(1, -14, 1, -14) }, C.Dark)
			end
		end
		local old = target:FindFirstChild("Symbol")
		if old then
			old:Destroy()
		end
		MuseumScreen.Symbol(target, key, {
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.fromScale(0.5, 0.5),
			Size = UDim2.new(1, -24, 1, -24),
		}, C.Dark)
		if not calm then
			UI.pulse(target, 0.2)
		end
	end

	function handle.SetTime(secondsLeft: number, total: number)
		local alpha = math.clamp(secondsLeft / math.max(total, 0.01), 0, 1)
		fill.Size = UDim2.fromScale(alpha, 1)
		local color = if alpha > 0.5 then C.Green elseif alpha > 0.25 then C.Gold else C.Red
		fill.BackgroundColor3 = color
		seconds.Text = tostring(math.max(0, math.ceil(secondsLeft))) .. " s"
		seconds.TextColor3 = if alpha > 0.25 then C.White else C.Red
	end

	function handle.SetKeys(kind: string)
		for _, hint in hints do
			hint:Destroy()
		end
		table.clear(hints)
		if kind == "touch" then
			return
		end
		for key, button in handle.Buttons do
			local image = ""
			if kind == "gamepad" then
				local ok, id = pcall(UserInputService.GetImageForKeyCode, UserInputService, PAD_KEYS[key])
				image = if ok and type(id) == "string" then id else ""
			end
			local chip = UI.create("Frame", {
				Name = "KeyHint",
				Position = UDim2.fromOffset(5, 5),
				Size = UDim2.fromOffset(26, 26),
				BackgroundColor3 = C.Dark,
				BorderSizePixel = 0,
				ZIndex = 3,
				Parent = button,
			}, { UI.corner(8) })
			if image ~= "" then
				UI.create("ImageLabel", {
					Size = UDim2.fromScale(1, 1),
					BackgroundTransparency = 1,
					Image = image,
					ZIndex = 4,
					Parent = chip,
				})
			else
				UI.label({
					Position = UDim2.fromOffset(3, 3),
					Size = UDim2.new(1, -6, 1, -6),
					Text = if kind == "gamepad" then PAD_TEXT[key] else tostring(key),
					StrokeThickness = 1,
					ZIndex = 4,
					Parent = chip,
				})
			end
			table.insert(hints, chip)
		end
	end

	function handle.Press(key: number)
		local button = handle.Buttons[key]
		if button and not calm then
			UI.pulse(button, -0.1)
		end
	end

	function handle.Win()
		border.Color = C.Green
		targetBorder.Color = C.Green
	end

	function handle.Fail()
		border.Color = C.Red
		targetBorder.Color = C.Red
		target.BackgroundColor3 = C.Red
		if not calm then
			UI.shake(root)
		end
	end

	return handle
end

return MuseumScreen
