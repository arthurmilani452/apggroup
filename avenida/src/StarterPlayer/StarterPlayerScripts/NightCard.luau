--[[
	NightCard (ModuleScript em StarterPlayer > StarterPlayerScripts): o cartão do cofre da noite, "enquanto você roncava...". Quem vigiou foi o
	Caramelo, o vira-lata da rua, dormindo em serviço em cima do cofre. A faixa da janela também é noite: uma nuvem e umas estrelas.
	  NightCard.Extra                  função que diz se há uma linha a mais (a mala que o Zé destrancou: Malas.NightNote) e a desenha
	  NightCard.SetSnapshot(snapshot)  o ClientMain entrega cada State. Com Night = { Money, Away } o cartão espera a vez dele (ScreenTurn: nunca
	                                   por cima do título, do tutorial, de um roubo ou de outro cartão) e abre uma vez por entrada
	A noite passa em Config.NightVault.Show segundos: a lua atravessa o céu, a máquina da pessoa cospe notas que pulam para o cofre, o tempo
	enche o tubo, o dinheiro conta e amanhece. Aí vem o botão PEGAR. Tudo é função de um número só (0 = anoiteceu, 1 = amanheceu): com menos
	movimento o cartão nasce no fim. Fechar no X também pega. Quem paga é o servidor (Game/NightVault): a tela só pede.
]]

local ContextActionService = game:GetService("ContextActionService")
local GuiService = game:GetService("GuiService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config")) :: any
local Locale = require(Shared:WaitForChild("Locale"))
local MintLook = require(Shared:WaitForChild("MintLook"))
local Rules = require(Shared:WaitForChild("NightRules"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local MintPanel = require(script.Parent:WaitForChild("MintPanel"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local ScreenTurn = require(script.Parent:WaitForChild("ScreenTurn"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local UISound = require(script.Parent:WaitForChild("UISound"))

local NightCard = {}

NightCard.Extra = nil :: (() -> ((Instance, number, number) -> ())?)?
NightCard.Gate = nil :: any -- a vez dele quando a pessoa volta num dia novo (Tomorrow); sem isto, abre assim que a tela estiver livre

local C = UI.Colors
local V = Config.NightVault

-- em pixels da tela de referência (1280 x 720): cabe no celular deitado e em pé
local K = {
	W = 620,
	Sky = 292, Gap = 12, Tube = 42, Note = 50,
	Button = { W = 330, H = 72 }, Coins = 9, -- as moedas que saem do cofre quando a pessoa pega
	Ground = 58, -- a altura do gramado
	Machine = 156, Safe = 146,
	Dog = 150, Nap = 0.62, -- o Caramelo, e a que altura do cofre (em partes dele) ficam as patas
	Moon = 74, Sun = 150,
	Notes = 14, Flight = 0.17, -- as notas que pulam da máquina para o cofre, e quanto da noite cada pulo dura
	Dawn = 0.74, -- a noite passa até aqui; depois amanhece
	Confetti = 46, Bye = 0.75, -- s: a festa do PEGAR antes de fechar
}
local function rgb(text: string): Color3
	return Color3.fromHex(text)
end
local RIM = rgb("#5B49E6")
local INK, CREAM, GOLD = C.Ink, rgb("#FFF4CF"), rgb("#FFD23D")
local NIGHT = { rgb("#141A55"), rgb("#33288A"), rgb("#6A46B5") }
local DAWN = { rgb("#4F8BFF"), rgb("#FF9EC0"), rgb("#FFD98A") }
local LAWN = { rgb("#1D5B57"), rgb("#5CCB62") }
local HOUSE = { rgb("#1E1850"), rgb("#8A5AA8") }
local LIT, DARK = rgb("#FFD75E"), rgb("#3B3178")
local BILL, BILL_IN = rgb("#46C76B"), rgb("#D8F7C8")
local FILL = rgb("#FFB72B")
local TANK, TANK_LID = rgb("#3E8BFF"), rgb("#2A63C9")
-- { onde (0 a 1), largura, altura, janelas por andar, o que tem na laje }: as casas do bairro ao fundo, com a caixa-d'água azul e a antena
local TOWN = {
	{ 0.075, 58, 74, 2, "Tank" }, { 0.2, 70, 112, 2, "Aerial" }, { 0.335, 50, 62, 1 }, { 0.44, 64, 92, 2, "Tank" }, { 0.565, 54, 70, 2, "Aerial" }, { 0.68, 74, 104, 3 }, { 0.8, 52, 66, 1 }, { 0.93, 58, 98, 2, "Tank" },
}
local STARS = { { 0.05, 0.12, 5 }, { 0.14, 0.3, 4 }, { 0.22, 0.08, 6 }, { 0.31, 0.42, 4 }, { 0.42, 0.05, 4 }, { 0.6, 0.07, 6 }, { 0.71, 0.36, 4 }, { 0.79, 0.1, 5 }, { 0.88, 0.27, 6 }, { 0.95, 0.09, 4 }, { 0.52, 0.45, 4 } }

-- na faixa, contado da ponta direita: { x, y, tamanho } das estrelas e das bolas da nuvem (a folhinha do dia, quando vem, fica na frente das últimas)
local DUSK = { { 268, 17, 4 }, { 158, 45, 4 }, { 140, 17, 6 }, { 112, 39, 5 }, { 88, 20, 4 } }
local CLOUD, CLOUD_IN = { { 224, 38, 22 }, { 203, 31, 34 }, { 182, 38, 24 } }, rgb("#8E80FF")

local WAIT = 0.25 -- s entre as espiadas de quem espera a vez

local latest: any = nil
local shown = false

local function money(n: number): string
	return if n < 1e6 then "$" .. PanelKit.Full(n) else PanelKit.Money(n)
end

local function between(a: number, b: number, u: number): number
	return a + (b - a) * u
end

local function span(u: number, from: number, to: number): number
	return math.clamp((u - from) / (to - from), 0, 1)
end

local function round(parent: Instance, name: string, center: UDim2, size: number, color: Color3, z: number): Frame
	return UI.create("Frame", {
		Name = name, AnchorPoint = Vector2.new(0.5, 0.5), Position = center, Size = UDim2.fromOffset(size, size), BackgroundColor3 = color, BorderSizePixel = 0, Skin = false, ZIndex = z, Parent = parent,
	}, { UI.create("UICorner", { CornerRadius = UDim.new(0.5, 0) }) })
end

local function sky(parent: Instance, name: string, colors: { Color3 }, z: number): Frame
	return UI.create("Frame", { Name = name, Size = UDim2.fromScale(1, 1), BackgroundColor3 = C.White, BorderSizePixel = 0, Skin = false, ZIndex = z, Parent = parent }, {
		UI.corner(18),
		UI.create("UIGradient", {
			Rotation = 90,
			Color = ColorSequence.new({ ColorSequenceKeypoint.new(0, colors[1]), ColorSequenceKeypoint.new(0.55, colors[2]), ColorSequenceKeypoint.new(1, colors[3]) }),
		}),
	})
end

-- o quadro da noite. Devolve quem o pinta no instante u (0 a 1)
local function scene(stage: Frame, machine: number): (number) -> ()
	sky(stage, "Night", NIGHT, 1)
	local dawn = sky(stage, "Dawn", DAWN, 2)

	local stars = {}
	for i, s in STARS do
		stars[i] = round(stage, "Star", UDim2.fromScale(s[1], s[2]), s[3], CREAM, 3)
	end

	-- o sol nasce atrás das casas, com os raios do kit
	local sun = UI.create("Frame", { Name = "Sun", AnchorPoint = Vector2.new(0.5, 0.5), Size = UDim2.fromOffset(K.Sun, K.Sun), BackgroundTransparency = 1, ZIndex = 3, Parent = stage })
	local halo = round(sun, "Halo", UDim2.fromScale(0.5, 0.5), K.Sun * 1.5, rgb("#FFF0B0"), 3)
	halo.BackgroundTransparency = 0.62
	round(sun, "Disc", UDim2.fromScale(0.5, 0.5), K.Sun, rgb("#FFE27A"), 4)

	local moon = UI.create("Frame", { Name = "Moon", AnchorPoint = Vector2.new(0.5, 0.5), Size = UDim2.fromOffset(K.Moon, K.Moon), BackgroundTransparency = 1, ZIndex = 4, Parent = stage })
	round(moon, "Halo", UDim2.fromScale(0.5, 0.5), K.Moon * 1.45, CREAM, 4).BackgroundTransparency = 0.82
	local disc = round(moon, "Disc", UDim2.fromScale(0.5, 0.5), K.Moon, CREAM, 4)
	UI.border(INK, 3).Parent = disc
	for _, c in { { 0.34, 0.34, 0.24 }, { 0.66, 0.52, 0.3 }, { 0.38, 0.72, 0.18 } } do
		round(moon, "Crater", UDim2.fromScale(c[1], c[2]), K.Moon * c[3], rgb("#EBD79A"), 5)
	end

	local floor = 1 - K.Ground / K.Sky
	local homes, windows, aerials = {}, {}, {}
	local function bit(parent: Instance, name: string, at: UDim2, size: UDim2, color: Color3, radius: number): Frame
		return UI.create("Frame", { Name = name, AnchorPoint = Vector2.new(0.5, 1), Position = at, Size = size, BackgroundColor3 = color, BorderSizePixel = 0, Skin = false, ZIndex = 5, Parent = parent }, { UI.corner(radius) })
	end
	for i, h in TOWN do
		homes[i] = UI.create("Frame", {
			Name = "Home", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(h[1], 0, floor, 12), Size = UDim2.fromOffset(h[2], h[3]), BorderSizePixel = 0, Skin = false, ZIndex = 6, Parent = stage,
		}, { UI.corner(12) })
		if h[5] == "Tank" then
			bit(homes[i], "Tank", UDim2.new(0.5, 6, 0, 3), UDim2.fromOffset(30, 20), TANK, 6)
			bit(homes[i], "Lid", UDim2.new(0.5, 6, 0, -14), UDim2.fromOffset(35, 7), TANK_LID, 3)
		elseif h[5] == "Aerial" then
			for _, a in { { 0, 3, 34 }, { -26, 26, 3 }, { -19, 18, 3 }, { -12, 11, 3 } } do
				table.insert(aerials, bit(homes[i], "Aerial", UDim2.new(0.5, -8, 0, a[1]), UDim2.fromOffset(a[2], a[3]), HOUSE[1], 1))
			end
		end
		for row = 0, (h[3] - 34) // 24 do
			for col = 1, h[4] do
				table.insert(windows, UI.create("Frame", {
					Name = "Window", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new((col - 0.5) / h[4], 0, 0, 12 + row * 24), Size = UDim2.fromOffset(11, 13), BorderSizePixel = 0, Skin = false, ZIndex = 7, Parent = homes[i],
				}, { UI.corner(4) }))
			end
		end
	end

	local lawn = UI.create("Frame", {
		Name = "Lawn", AnchorPoint = Vector2.new(0, 1), Position = UDim2.fromScale(0, 1), Size = UDim2.new(1, 0, 0, K.Ground), BorderSizePixel = 0, Skin = false, ZIndex = 8, Parent = stage,
	}, { UI.corner(18) })
	local edge = UI.create("Frame", { Name = "Edge", Size = UDim2.new(1, 0, 0, 20), BorderSizePixel = 0, Skin = false, ZIndex = 8, Parent = lawn }) -- o alto do gramado é reto

	-- a máquina de dinheiro que a pessoa tem, e o cofre
	local from, to = UDim2.new(0.22, 0, 1, -14), UDim2.new(0.78, 0, 1, -12)
	for _, s in { { from, K.Machine }, { to, K.Safe * 1.15 } } do
		local at: any, size: any = s[1], s[2]
		Toy.Image(stage, "Shade", "toy_sombra", { AnchorPoint = Vector2.new(0.5, 0.5), Position = at - UDim2.fromOffset(0, 8), Size = UDim2.fromOffset(size, size * 0.3), ImageTransparency = 0.35, ZIndex = 8 })
	end
	local press = MintPanel.Picture(stage, machine, { AnchorPoint = Vector2.new(0.5, 1), Position = from, Size = UDim2.fromOffset(K.Machine, K.Machine), ZIndex = 9 })
	press.Name = "Machine"
	local safe = PanelKit.Sticker(stage, "Safe", "cofre", to, K.Safe, 9)
	safe.AnchorPoint = Vector2.new(0.5, 1)
	-- o vigia em cima do cofre, roncando
	local dog = PanelKit.Sticker(stage, "Dog", "vigia", to, K.Dog, 11)
	dog.AnchorPoint = Vector2.new(0.5, 1)
	local snores = {}
	for i = 1, if dog.Image ~= "" then 3 else 0 do
		snores[i] = UI.label({ Name = "Snore", AnchorPoint = Vector2.new(0.5, 0.5), Size = UDim2.fromOffset(40, 26 + 6 * i), Text = "Z", Font = UI.TitleFont, StrokeThickness = 3, ZIndex = 11, Parent = stage })
	end

	local notes = {}
	for i = 1, K.Notes do
		local note = UI.create("Frame", {
			Name = "Note", AnchorPoint = Vector2.new(0.5, 0.5), Size = UDim2.fromOffset(44, 25), BackgroundColor3 = BILL, BorderSizePixel = 0, Skin = false, Visible = false, ZIndex = 10, Parent = stage,
		}, { UI.corner(6), UI.border(INK, 2.5) })
		round(note, "Coin", UDim2.fromScale(0.5, 0.5), 13, BILL_IN, 10)
		notes[i] = note
	end

	return function(u: number)
		local night = span(u, 0, K.Dawn)
		local day = span(u, K.Dawn, 1)
		dawn.BackgroundTransparency = 1 - day
		for i, star in stars do
			star.BackgroundTransparency = math.max(day, 0.15 + 0.5 * math.abs(math.sin(u * 16 + i * 1.7)))
		end
		moon.Position = UDim2.new(between(0.07, 0.93, night), 0, between(0.7, 0.2, math.sin(math.pi * night)), day * 60)
		moon.Visible = day < 1
		sun.Position = UDim2.new(0.5, 0, floor, between(K.Sun * 0.7, -K.Sun * 0.5, day))
		sun.Visible = day > 0
		local wall = HOUSE[1]:Lerp(HOUSE[2], day)
		for _, list in { homes, aerials } do
			for _, piece in list do
				piece.BackgroundColor3 = wall
			end
		end
		for i, window in windows do
			-- as luzes apagam uma a uma: o bairro foi dormir
			window.BackgroundColor3 = if u < (i * 7 % #windows) / #windows * K.Dawn then LIT else DARK:Lerp(DAWN[3], day)
		end
		lawn.BackgroundColor3 = LAWN[1]:Lerp(LAWN[2], day)
		edge.BackgroundColor3 = lawn.BackgroundColor3
		-- a máquina bate, a nota pula e o cofre engole
		local beat, gulp = 0, 0
		for i, note in notes do
			local start = (i - 1) / K.Notes * (K.Dawn + 0.08)
			local f = (u - start) / K.Flight
			note.Visible = f > 0 and f < 1
			if note.Visible then
				note.Position = UDim2.new(between(from.X.Scale, to.X.Scale, f), 0, 1, between(-K.Machine * 0.72, -K.Safe * 0.9, f) - math.sin(math.pi * f) * 74)
				note.Rotation = between(-24, 300, f)
			end
			beat = math.max(beat, 1 - math.abs(f) * 5)
			gulp = math.max(gulp, if f >= 1 then 1 - (f - 1) * 3.2 else 0)
		end
		press.Size = UDim2.fromOffset(K.Machine * (1 - 0.05 * beat), K.Machine * (1 + 0.07 * beat))
		safe.Size = UDim2.fromOffset(K.Safe * (1 + 0.08 * gulp), K.Safe * (1 - 0.05 * gulp))
		-- ele respira, pula junto com o cofre e nem assim acorda
		local breath = math.sin(u * 22)
		dog.Size = UDim2.fromOffset(K.Dog * (1 - 0.02 * breath), K.Dog * (1 + 0.035 * breath))
		dog.Position = to - UDim2.fromOffset(-6, K.Safe * K.Nap - 6 * gulp)
		for i, z in snores do
			local rise = (u * 4 + i / 3) % 1
			z.Position = to + UDim2.fromOffset(-20 - 34 * rise + 6 * math.sin(rise * 9), -K.Safe * K.Nap - K.Dog * 0.62 - 62 * rise)
			z.Rotation, z.TextTransparency = 16 * math.sin(rise * 7), math.clamp(rise * 3 - 2, 0, 1)
			local rim = z:FindFirstChildOfClass("UIStroke")
			if rim then
				rim.Transparency = z.TextTransparency
			end
		end
	end
end

local function dusk(band: GuiObject)
	for _, s in DUSK do
		round(band, "Star", UDim2.new(1, -s[1], 0, s[2]), s[3], CREAM, 4)
	end
	for _, c in CLOUD do
		round(band, "Cloud", UDim2.new(1, -c[1], 0, c[2]), c[3], CLOUD_IN, 4)
	end
	UI.create("Frame", { Name = "Cloud", Position = UDim2.new(1, -235, 0, 36), Size = UDim2.fromOffset(65, 14), BackgroundColor3 = CLOUD_IN, BorderSizePixel = 0, Skin = false, ZIndex = 4, Parent = band }, { UI.corner(7) })
end

local function claim(): (boolean, number?)
	local remote = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("NightVault", 20) :: any
	local ok, paid, amount = pcall(function()
		return remote:InvokeServer()
	end)
	return ok and paid == true, tonumber(amount)
end

local function draw(snapshot: any)
	local night = snapshot.Night
	local total, away = tonumber(night.Money) or 0, tonumber(night.Away) or 0
	local open, asked, action = true, false, "AvenidaNightTake"
	local note = if NightCard.Extra then NightCard.Extra() else nil
	local more = if note then K.Note + K.Gap else 0
	local gate, frame = NightCard.Gate, Config.UI.Kit
	local shell = PanelKit.Shell({
		Name = "NightCard", Width = K.W, Height = frame.Up + K.Sky + K.Tube + more + K.Button.H + 2 * K.Gap + 4 + frame.Down, Title = Locale.T(if gate and gate.First() then "BACK_TITLE" else "NIGHT_TITLE"), HeaderColor = RIM,
		OnClose = function()
			open = false
			ContextActionService:UnbindAction(action)
			if not asked then
				asked = true
				task.spawn(function() -- fechou no X: o dinheiro vai do mesmo jeito, e um aviso diz quanto
					local paid, amount = claim()
					if paid then
						PanelKit.Toast("NIGHT_TOLD", "good", { amount = money(amount or total) })
					end
				end)
			end
		end,
	})
	dusk(shell.Band)
	if gate then
		gate.Open(shell.Panel)
	end
	local function alive(): boolean
		return open and shell.Panel.Parent ~= nil
	end

	local stage = UI.create("Frame", {
		Name = "Stage", Size = UDim2.new(1, 0, 0, K.Sky), BackgroundColor3 = NIGHT[1], ClipsDescendants = true, Skin = false, ZIndex = 3, Parent = shell.Body,
	}, { UI.corner(18), UI.border(INK, 5) })
	local farm = tonumber(snapshot.Farm) or 1
	local paintScene = scene(stage, MintLook.Stage(farm, tonumber(snapshot.MintLook), tonumber(snapshot.Delivered)))
	UI.label({ Name = "Away", Position = UDim2.fromOffset(16, 12), Size = UDim2.new(1, -32, 0, 32), Text = Locale.T("NIGHT_AWAY"), Font = UI.NumberFont, StrokeThickness = 3, ZIndex = 12, Parent = stage })
	local amount = UI.label({ Name = "Amount", Position = UDim2.fromOffset(16, 46), Size = UDim2.new(0.6, 0, 0, 72), Text = "", Font = UI.TitleFont, TextColor3 = GOLD, StrokeThickness = 5, ZIndex = 12, Parent = stage })

	-- as horas, de 0 a 8
	local tube, fill = Toy.Tube(shell.Body, { Name = "Hours", Position = UDim2.fromOffset(0, K.Sky + K.Gap), Size = UDim2.new(1, 0, 0, K.Tube), ZIndex = 4 }, FILL)
	local share = math.clamp(away / (V.Hours * 3600), 0, 1)
	local clock = UI.label({ Name = "Time", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, -40, 0, 27), Text = "", Font = UI.NumberFont, StrokeThickness = 3, ZIndex = 8, Parent = tube })

	if note then
		note(shell.Body, K.Sky + K.Tube + 2 * K.Gap, K.Note)
	end
	local spot = K.Sky + K.Tube + 2 * K.Gap + more
	local hush = UI.label({ Name = "Hush", Position = UDim2.fromOffset(0, spot + 16), Size = UDim2.new(1, 0, 0, 30), Text = Locale.T("NIGHT_WAIT"), Font = UI.NumberFont, TextColor3 = C.Paper, StrokeThickness = 0, ZIndex = 4, Parent = shell.Body })

	local button: TextButton? = nil
	local function take()
		if asked or not button then
			return
		end
		asked = true
		button:SetAttribute("Busy", true)
		task.spawn(function()
			local paid, got = claim()
			if not alive() then
				return
			elseif not paid then
				-- não deu agora: o dinheiro continua guardado, e o botão volta
				asked = false
				button:SetAttribute("Busy", nil)
				UI.shake(button)
				return
			end
			UISound.Play("UiBuy")
			amount.Text = "+" .. money(got or total) -- o que entrou de verdade (o passe de dinheiro pode ter valido com o cartão aberto)
			UI.pulse(amount, 0.25)
			Toy.Coins(stage:FindFirstChild("Safe") :: GuiObject, K.Coins)
			Juice.Confetti(shell.Panel.Parent.Parent, K.Confetti, { BILL, GOLD, BILL_IN, C.White })
			UI.popOut(button, 0.2)
			task.wait(if UI.lessMotion() then 0.2 else K.Bye)
			shell.Close()
		end)
	end

	local function paint(u: number)
		paintScene(u)
		local passed = span(u, 0, K.Dawn + 0.12) -- o dinheiro e as horas chegam ao fim quando a última nota cai no cofre
		amount.Text = "+" .. money(math.floor(total * passed + 0.5))
		clock.Text = if passed >= 1 and share >= 1 then Locale.T("NIGHT_FULL", { max = V.Hours }) else Locale.T("NIGHT_TIME", { time = Rules.Clock(away * passed) })
		fill(share * passed)
	end

	local function finish()
		paint(1)
		hush:Destroy()
		local made = UI.button({
			Name = "Primary", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, spot), Size = UDim2.fromOffset(K.Button.W, K.Button.H), BackgroundColor3 = C.Buy, ZIndex = 5, Parent = shell.Body,
		}, Locale.T("NIGHT_TAKE"), take)
		button = made
		made:SetAttribute("PressSound", "") -- o som é o do dinheiro
		if not UI.lessMotion() then
			UI.popIn(made)
			UI.pulse(amount, 0.2)
		end
		ContextActionService:BindActionAtPriority(action, function(_, state)
			if state == Enum.UserInputState.Begin then
				take()
			end
			return Enum.ContextActionResult.Sink
		end, false, Enum.ContextActionPriority.High.Value, Enum.KeyCode.Return, Enum.KeyCode.KeypadEnter)
		if UserInputService.PreferredInput == Enum.PreferredInput.Gamepad or GuiService:IsTenFootInterface() then
			GuiService.SelectedObject = made
		end
	end

	if UI.lessMotion() then
		finish()
		return
	end
	paint(0)
	local time = UI.create("NumberValue", { Name = "Night", Parent = stage })
	time.Changed:Connect(paint)
	local tween = TweenService:Create(time, TweenInfo.new(V.Show, Enum.EasingStyle.Linear), { Value = 1 })
	tween.Completed:Connect(function(state)
		if state == Enum.PlaybackState.Completed and alive() then
			UISound.Play("UiEquip")
			finish()
		end
	end)
	task.delay(0.3, function() -- a janela termina de pular antes de a noite começar
		if alive() then
			tween:Play()
		end
	end)
end

function NightCard.SetSnapshot(snapshot: any)
	if type(snapshot) ~= "table" then
		return
	end
	latest = snapshot
	local night = snapshot.Night
	if shown or type(night) ~= "table" or Rules.Take(night) <= 0 then
		return
	end
	shown = true
	ScreenTurn.Start()
	task.spawn(function()
		-- a vez é a mesma das outras telas que se abrem sozinhas. Entre a última espiada e o desenho não há espera: nunca abrem duas
		local calm = 0
		while calm < V.Breath do
			task.wait(WAIT)
			calm = if ScreenTurn.Free() and (NightCard.Gate == nil or NightCard.Gate.May()) then calm + WAIT else 0
		end
		if type(latest.Night) ~= "table" then
			return -- o dinheiro continua guardado no servidor
		end
		local ok, err = pcall(draw, latest)
		if not ok then
			warn("[NightCard] o cartão falhou:", err)
			pcall(PanelKit.CloseCurrent) -- fechar também pega
		end
	end)
end

return NightCard
