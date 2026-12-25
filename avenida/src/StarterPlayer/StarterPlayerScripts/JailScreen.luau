--[[
	JailScreen (ModuleScript em StarterPlayer > StarterPlayerScripts): o que vai por cima da cela (Config.Jail). Poucas peças e grandes: o tempo e o quanto
	falta no alto, o que ela leva se fugir, a ferramenta num botão redondo no canto do polegar e, no serrote, o medidor de barulho do lado. O botão
	é a tela inteira: o redondo só mostra a hora (verde = agora; vermelho = agora não).
	  • JailScreen.New(pasta, dados, apertar(sim), desistir()) -> Screen      dados = { Kind, Easy, Escapes, Seconds, Prize }
	      Screen.Gui;  Screen.Show(estado do JailRules, t, rodada)            um quadro
	      Screen.Keys("touch" | "keyboard" | "gamepad");  Screen.Leave()       some encolhendo;  Screen.Drop()
	  • JailScreen.Title(pasta, chave, dinheiro?, fugas?) -> apagar(s)         o letreiro da fuga, o "+$" e o que falta para a próxima colher
	  • JailScreen.Sign(peça, fugas)                                          a lousa da cela: quantas fugas faltam para a próxima colher
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local JailActs = require(Shared:WaitForChild("JailActs"))
local JailLook = require(Shared:WaitForChild("JailLook"))
local JailRules = require(Shared:WaitForChild("JailRules"))
local Locale = require(Shared:WaitForChild("Locale"))
local MalaModel = require(script.Parent:WaitForChild("MalaModel"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local JailScreen = {}

local C = UI.Colors
local TONES = { 0xF2A65A, 0xC9D6EE, 0xFFC634, 0x7BE3FF } -- a cor de cada colher: pau, ferro, ouro e diamante
local HELP = { Dig = "JAIL_HELP_DIG", Saw = "JAIL_HELP_SAW", Key = "JAIL_HELP_KEY" }
local HURRY = 5 -- s finais em que o relógio pulsa
-- o desenho do botão: o serrote de lado e a chave que está no pescoço do Sargento (a colher é a da pessoa)
local BUTTON: { [string]: any } = {
	Saw = { "Serrote", CFrame.Angles(0, math.rad(68), 0) * CFrame.Angles(math.rad(-12), 0, 0) * CFrame.Angles(0, 0, math.rad(-38)) },
	Key = { "ChaveDelegacia", CFrame.Angles(0, math.rad(-18), 0) * CFrame.Angles(math.rad(-8), 0, 0) * CFrame.Angles(0, 0, math.rad(-32)) },
}
local at2, off, frac = Vector2.new, UDim2.fromOffset, UDim2.fromScale

export type Screen = {
	Gui: ScreenGui, Show: (play: any, t: number, round: any) -> (), Keys: (kind: string) -> (), Leave: () -> (), Drop: () -> (),
}

local function spoonName(one: any): string
	return Locale.T("JAIL_SIGN_SPOON", { name = Locale.T(one.Name) })
end

-- as duas linhas do que falta: "FALTAM 2 PARA A" / "COLHER DE FERRO"
local function goal(escapes: number): (string, string)
	local _, spoon, left, next = JailRules.Spoon(escapes)
	if not left then
		return spoonName(spoon), Locale.T("JAIL_SIGN_BEST")
	end
	return if left == 1 then Locale.T("JAIL_SIGN_ONE") else Locale.T("JAIL_SIGN_LEFT", { n = left }), spoonName(next)
end

function JailScreen.New(parent: Instance, info: any, press: (boolean) -> (), quit: () -> ()): Screen
	local kind: string = info.Kind
	local tone = MalaModel.Color(TONES[(JailRules.Spoon(info.Escapes))])
	local gui: ScreenGui = UI.create("ScreenGui", {
		Name = "AvenidaCadeia", DisplayOrder = Config.Cutscenes.DisplayOrder + 1, IgnoreGuiInset = true, ResetOnSpawn = false, ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Parent = parent,
	})
	-- a tela inteira é o botão
	local area = UI.create("TextButton", { Name = "Area", Size = frac(1, 1), BackgroundTransparency = 1, Text = "", AutoButtonColor = false, Selectable = false, Parent = gui })
	local function finger(input: InputObject): boolean
		return input.UserInputType == Enum.UserInputType.Touch or input.UserInputType == Enum.UserInputType.MouseButton1
	end
	area.InputBegan:Connect(function(input)
		if finger(input) then
			press(true)
		end
	end)
	area.InputEnded:Connect(function(input)
		if finger(input) then
			press(false)
		end
	end)

	-- no alto: o relógio, o quanto falta e o que ela leva
	local top = UI.create("Frame", { Name = "Top", AnchorPoint = at2(0.5, 0), Position = UDim2.new(0.5, 0, 0, 12), Size = off(600, 138), BackgroundTransparency = 1, ZIndex = 2, Parent = gui })
	UI.autoScale(top)
	local pill = UI.create("Frame", { Name = "Pill", Size = off(600, 88), BackgroundColor3 = C.Dark, BackgroundTransparency = 0.18, Skin = false, Parent = top }, { UI.corner(44) })
	local face = UI.create("Frame", { Name = "Clock", Position = off(6, 6), Size = off(76, 76), BackgroundColor3 = C.White, Skin = false, Parent = pill }, { UI.corner(38), UI.border(C.Dark, 4) })
	local digits = UI.label({ Name = "Left", AnchorPoint = at2(0.5, 0.5), Position = frac(0.5, 0.5), Size = off(64, 46), Font = UI.TitleFont, Text = "", TextColor3 = C.Dark, StrokeThickness = 0, Parent = face })
	local bar = UI.create("Frame", { Name = "Bar", Position = off(98, 12), Size = off(476, 32), BackgroundTransparency = 1, Parent = pill })
	local pieces = if kind == "Dig" then Config.Jail.Dig.Hits elseif kind == "Saw" then Config.Jail.Saw.Bars else 1
	local fills: { Frame } = {}
	local wide = (476 - 8 * (pieces - 1)) / pieces
	for i = 1, pieces do
		local slot = UI.create("Frame", { Name = "Slot", Position = off((i - 1) * (wide + 8), 0), Size = off(wide, 32), BackgroundColor3 = C.White, BackgroundTransparency = 0.78, Skin = false, ClipsDescendants = true, Parent = bar }, { UI.corner(12) })
		fills[i] = UI.create("Frame", { Name = "Fill", Size = frac(0, 1), BackgroundColor3 = tone, BorderSizePixel = 0, Skin = false, Parent = slot }, { UI.corner(12) })
	end
	UI.label({
		Name = "Prize", Position = off(98, 48), Size = off(476, 32), Font = UI.TitleFont, TextColor3 = C.Gold, StrokeThickness = 2.5, TextXAlignment = Enum.TextXAlignment.Left,
		Text = Locale.T("JAIL_PRIZE", { money = "$" .. SceneKit.Money(info.Prize) }), Parent = pill,
	})
	local help = UI.label({ Name = "Help", AnchorPoint = at2(0.5, 0), Position = UDim2.new(0.5, 0, 0, 94), Size = off(820, 40), Font = UI.TitleFont, StrokeThickness = 3.5, Text = Locale.T(HELP[kind]), Parent = top })

	-- no canto do polegar: a ferramenta
	local corner = UI.create("Frame", { Name = "Corner", AnchorPoint = at2(1, 1), Position = UDim2.new(1, -26, 1, -22), Size = off(300, 220), BackgroundTransparency = 1, ZIndex = 2, Parent = gui })
	UI.autoScale(corner)
	UI.create("Frame", { Name = "Halo", AnchorPoint = at2(0.5, 0.5), Position = off(190, 110), Size = off(220, 220), BackgroundColor3 = C.Dark, BackgroundTransparency = 0.18, Skin = false, Parent = corner }, { UI.corner(110) })
	local tool = UI.create("Frame", { Name = "Tool", AnchorPoint = at2(0.5, 0.5), Position = off(190, 110), Size = off(190, 190), BackgroundColor3 = C.Blue, Skin = false, ZIndex = 2, Parent = corner }, { UI.corner(95), UI.border(C.White, 7) })
	local name = if kind == "Dig" then JailActs.Tool.Dig[(JailRules.Spoon(info.Escapes))] else BUTTON[kind][1]
	MalaModel.Picture(tool, name, { AnchorPoint = at2(0.5, 0.5), Position = frac(0.5, 0.5), Size = frac(0.84, 0.84), ZIndex = 3 }, nil, JailLook, if BUTTON[kind] then BUTTON[kind][2] else nil)
	local key = UI.create("Frame", { Name = "Key", AnchorPoint = at2(0.5, 1), Position = UDim2.new(0.5, 0, 1, 8), Size = off(132, 44), BackgroundColor3 = C.White, Skin = false, ZIndex = 4, Visible = false, Parent = tool }, { UI.corner(12), UI.border(C.Dark, 4) })
	local letter = UI.label({ Name = "Letter", AnchorPoint = at2(0.5, 0.5), Position = frac(0.5, 0.5), Size = UDim2.new(1, -16, 0, 30), Font = UI.TitleFont, TextColor3 = C.Dark, StrokeThickness = 0, Text = "", ZIndex = 5, Parent = key })

	-- o medidor de barulho: verde embaixo, vermelho em cima, e o ponteiro que sobe a cada serrada
	local needle: Frame? = nil
	if kind == "Saw" then
		local green = info.Green or Config.Jail.Saw.Green
		local gauge = UI.create("Frame", { Name = "Noise", Position = off(14, 6), Size = off(44, 208), BackgroundColor3 = C.Red, Skin = false, Parent = corner }, { UI.corner(16), UI.border(C.Dark, 5) })
		UI.create("Frame", { Name = "Green", AnchorPoint = at2(0, 1), Position = frac(0, 1), Size = frac(1, green), BackgroundColor3 = C.Green, BorderSizePixel = 0, Skin = false, Parent = gauge }, { UI.corner(16) })
		needle = UI.create("Frame", { Name = "Needle", AnchorPoint = at2(0.5, 0.5), Position = frac(0.5, 1), Size = off(66, 16), BackgroundColor3 = C.White, Skin = false, ZIndex = 3, Parent = gauge }, { UI.corner(8), UI.border(C.Dark, 4) })
	end

	local leave = UI.button({
		Name = "Quit", AnchorPoint = at2(1, 0), Position = UDim2.new(1, -18, 0, 14), Size = off(176, 56), BackgroundColor3 = C.Gray, Radius = 18, ZIndex = 3, Parent = gui,
	}, Locale.T("JAIL_QUIT"), quit)
	UI.autoScale(leave)
	UI.popIn(top)
	UI.popIn(corner)

	local screen = { Gui = gui } :: any
	local gone = false
	local shown, count, second = "", 0, -1

	function screen.Show(play: any, t: number, round: any)
		if gone then
			return
		end
		local set = round.Set
		-- a hora do toque, na cor do botão
		local mood = "idle"
		if play.Won then
			mood = "good"
		elseif t < play.Stuck then
			mood = "bad"
		elseif kind == "Dig" then
			mood = if play.Ring and math.abs(t - play.Ring.To) <= set.Window then "good" else "idle"
		elseif kind == "Saw" then
			mood = if play.Noise >= set.Green then "bad" else "idle"
		else
			mood = if play.Eye ~= "Shut" then "bad" elseif play.Holding then "good" else "idle"
		end
		if mood ~= shown then
			shown = mood
			tool.BackgroundColor3 = if mood == "good" then C.Green elseif mood == "bad" then C.Red else C.Blue
		end
		for i, fill in fills do
			fill.Size = frac(math.clamp(play.Part * pieces - (i - 1), 0, 1), 1)
		end
		if play.Count > count then
			UI.pulse(tool, 0.1)
		end
		count = play.Count
		if needle then
			needle.Position = frac(0.5, 1 - 0.97 * math.clamp(play.Noise, 0, 1))
		end
		local left = math.max(0, math.ceil(round.Seconds - math.max(0, t)))
		if left ~= second then
			second = left
			digits.Text = tostring(left)
			if left <= HURRY then
				digits.TextColor3 = C.Red
				UI.pulse(face, 0.16)
			end
		end
		if not info.Easy and t > 4 and help.Visible then
			help.Visible = false
		end
	end

	function screen.Keys(input: string)
		key.Visible = input ~= "touch"
		letter.Text = if input == "gamepad" then "A" else Locale.T("JAIL_KEY")
	end

	function screen.Drop()
		gone = true
		gui:Destroy()
	end

	function screen.Leave()
		if gone then
			return
		end
		gone = true
		area.Visible = false
		for _, one in { top, corner, leave } do
			UI.popOut(one, 0.18)
		end
		task.delay(0.3, gui.Destroy, gui)
	end
	return screen
end

---------------------------------------------------------------------
-- O letreiro da fuga
---------------------------------------------------------------------

function JailScreen.Title(parent: Instance, key: string, money: number?, escapes: number?): ((number) -> (), ScreenGui)
	local gui = UI.create("ScreenGui", {
		Name = "SceneFuga", DisplayOrder = Config.Cutscenes.DisplayOrder + 2, IgnoreGuiInset = true, ResetOnSpawn = false, ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Parent = parent,
	})
	local _, fade = UI.burst(gui, "Word", Locale.T(key), 92, 0.24)
	local lines: { TextLabel } = {}
	local function line(name: string, text: string, y: number, high: number, color: Color3)
		local label = UI.label({ Name = name, AnchorPoint = at2(0.5, 0.5), Position = frac(0.5, y), Size = off(760, high), Font = UI.TitleFont, TextColor3 = color, StrokeThickness = 4, Text = text, Parent = gui })
		UI.autoScale(label)
		UI.popIn(label)
		table.insert(lines, label)
	end
	if money and money > 0 then
		line("Money", "+$" .. SceneKit.Money(money), 0.4, 70, C.Gold)
	end
	if escapes then -- o próximo prêmio, sempre à vista
		local first, second = goal(escapes)
		line("Next", first .. " " .. second, 0.51, 38, C.White)
	end
	return function(seconds: number)
		fade(seconds)
		local info = TweenInfo.new(seconds, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
		for _, label in lines do
			TweenService:Create(label, info, { TextTransparency = 1 }):Play()
			local stroke = label:FindFirstChildOfClass("UIStroke")
			if stroke then
				TweenService:Create(stroke, info, { Transparency = 1 }):Play()
			end
		end
		task.delay(seconds + 0.05, gui.Destroy, gui)
	end, gui
end

---------------------------------------------------------------------
-- A lousa da cela
---------------------------------------------------------------------

function JailScreen.Sign(part: BasePart, escapes: number): SurfaceGui
	local gui = UI.create("SurfaceGui", {
		Name = "Lousa", Face = Enum.NormalId.Left, SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud, PixelsPerStud = 90, LightInfluence = 0.35, ClipsDescendants = true, Parent = part,
	})
	local first, second = goal(escapes)
	local n = JailRules.Spoon(escapes)
	UI.label({ Name = "First", AnchorPoint = at2(0.5, 0), Position = frac(0.5, 0.1), Size = frac(0.9, 0.36), Text = first, StrokeThickness = 0, TextColor3 = Color3.fromRGB(244, 246, 236), Parent = gui })
	UI.label({ Name = "Second", AnchorPoint = at2(0.5, 1), Position = frac(0.5, 0.92), Size = frac(0.92, 0.44), Text = second, StrokeThickness = 0, TextColor3 = MalaModel.Color(TONES[math.min(#TONES, n + 1)]), Parent = gui })
	return gui
end

return JailScreen
