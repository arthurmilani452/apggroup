--[[
	PromptUI (ModuleScript em StarterPlayer > StarterPlayerScripts)
	O botão dos lugares (Assaltar, Pegar, Esconder, o cofre, as portas...) no estilo de brinquedo, no lugar da caixa cinza do Roblox: redondo e
	solto, com a tecla (ou a mão, no toque), o verbo e o nome do lugar. Segurando, a volta amarela enche e o verbo também (no celular o dedo
	tampa o botão, mas não o verbo).
	Só o desenho e o toque são daqui: o tempo, a distância e a conferência continuam no ProximityPrompt e no servidor.
	  PromptUI.Start(setStyle)  liga a tela e pede o Style Custom (setStyle = PromptFilter.SetStyle). Um erro, agora ou depois, devolve o
	                            botão do Roblox: nunca fica sem botão
	  PromptUI.Dock(on)         para as cenas que mexem a câmera: leva o botão que está sendo segurado para um lugar fixo no meio de baixo da
	                            tela (acima da faixa preta) e devolve depois, sem soltar o dedo. No fim do segurar ele volta sozinho
	  PromptUI.Holding()        o prompt que este jogador está segurando agora e desde quando (os.clock()), venha do teclado, do controle, do
	                            mouse ou do toque; nil se nenhum
	  PromptUI.Ready()          o nosso botão está valendo? (com o do Roblox, que mora no mundo, mexer a câmera o tira de baixo do dedo)
	  PromptUI.Pressed(prompt)  a pessoa ainda está com o dedo, ou a tecla, no botão deste prompt? (para saber se foi ela que soltou)
	Teclado e controle: o Roblox cuida do segurar. Toque e mouse: InputHoldBegin no dedo que desceu no botão, InputHoldEnd só quando AQUELE dedo
	sobe, em qualquer lugar da tela (o botão pode andar à vontade). Se o prompt some ou desliga, ou a pessoa é nocauteada, solta também.
	Quem já estava com o dedo (ou a tecla) apertado quando o botão aparece, ou volta: o segurar começa sozinho, do zero (resume). O mesmo aperto
	não vale para dois botões, e o de apertar (HoldDuration 0) nunca dispara assim.
	O PRIMEIRO ROUBO da vida (StartRules.FirstRob): no toque e no clique, um toque basta. O dedo sobe e o botão continua enchendo (loose) enquanto a pessoa estiver
	perto; o tempo, a distância e o pagamento são os de sempre, do servidor. Segurar até o fim também vale, e outro toque no meio não recomeça. No celular esse
	botão é maior, fica ao alcance do dedão (à direita do boneco, fora do analógico e do pulo), diz SEGURE! e uma mão mostra como se faz. Nos outros lugares nada muda: quem só dá um toque lê SEGURE! no botão.
	  PromptUI.Seen             função que o ClientMain põe: o botão do primeiro roubo apareceu na tela (o nome do ProximityPromptInputType)
]]

local ContentProvider = game:GetService("ContentProvider")
local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TextService = game:GetService("TextService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local StartRules = require(Shared:WaitForChild("StartRules"))

local Skin = require(script.Parent:WaitForChild("Skin"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local UISound = require(script.Parent:WaitForChild("UISound"))

local PromptUI = {}
PromptUI.Seen = nil :: ((string) -> ())?

local player = Players.LocalPlayer
local P = Config.UI.Prompt
local C = UI.Colors
local STEP = "AvenidaPrompts"
local TAP = "rbxasset://textures/ui/Controls/TouchTapIcon.png" -- a mão que já vem no Roblox, enquanto a nossa (toy_mao) não tem ID
local OUT = 0.14 -- some da tela neste tempo (s)
-- as medidas do desenho (art/telas3d/pecas.py), em partes do botão: a imagem passa da beirada, e a volta fica entre os dois raios
local ART, RING_IN, RING_OUT = 92 / 80, 25.4 / 80, 34.2 / 80
local HALF = NumberSequence.new({
	NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(0.499, 0), NumberSequenceKeypoint.new(0.501, 1), NumberSequenceKeypoint.new(1, 1),
})

type Half = { clip: Frame, shade: UIGradient }
type Finger = { prompt: ProximityPrompt, input: InputObject, at: number, spent: boolean? } -- at = quando desceu; spent = já estourou um botão: não vale para outro
type View = {
	prompt: ProximityPrompt, root: TextButton, cap: Frame, grow: UIScale, tip: Frame, right: Half, left: Half, words: Frame, verb: TextLabel, place: TextLabel,
	fill: UIGradient, color: Color3, touch: boolean, mul: number, wide: number, w: number, full: boolean, far: number, ring: number, down: number,
	first: boolean, hand: ImageLabel?, born: number, teach: boolean, hint: number, -- o primeiro roubo, a mão que ensina, e até quando o SEGURE! de quem só deu um toque fica
	world: Vector2?, at: Vector2?, from: Vector2?, shift: Vector2, low: boolean, pull: number, speed: number, conns: { RBXScriptConnection },
}

local gui: ScreenGui? = nil
local shown: { [ProximityPrompt]: Enum.ProximityPromptInputType } = {} -- o que o Roblox mandou mostrar
local views: { [ProximityPrompt]: View } = {}
local again: { [ProximityPrompt]: number } = {} -- acabou de estourar: quando volta, se ainda valer
local held: ProximityPrompt? = nil
local since = 0
local finger: Finger? = nil
local lost: Finger? = nil -- o dedo que ficou no lugar do botão que sumiu
local keys: { [string]: boolean } = {} -- as teclas apertadas que ainda não estouraram um botão (sem as que um minijogo ou o chat pegou)
local key: ProximityPrompt? = nil -- o botão que a tecla segura por nossa conta
local loose: ProximityPrompt? = nil -- o do primeiro roubo, que enche sem o dedo
local looseAt = 0
local docked, dockAt, frontUntil = false, 0, 0

---------------------------------------------------------------------
-- O segurar
---------------------------------------------------------------------
local function letGo()
	local f = finger
	if f then
		finger = nil
		f.prompt:InputHoldEnd()
	end
end

local function letLoose()
	local prompt = loose
	if prompt then
		loose = nil
		prompt:InputHoldEnd()
	end
end

local function press(prompt: ProximityPrompt, input: InputObject)
	if finger then
		return -- já tem um dedo segurando: o outro não conta
	end
	local going = loose == prompt -- já enchia sozinho: o dedo só pega de volta, sem recomeçar
	if not going then
		letLoose()
	end
	finger, lost, loose = { prompt = prompt, input = input, at = os.clock() }, nil, nil
	UISound.Play("UiPress")
	if not going then
		prompt:InputHoldBegin()
	end
end

-- é o caixa do primeiro roubo da vida desta pessoa?
local function first(prompt: ProximityPrompt): boolean
	local holder = prompt.Parent
	return StartRules.FirstRob(player:GetAttribute("Tutorial"), prompt:GetAttribute("ActionKey"), holder and holder:GetAttribute("ShopId"))
end

-- o dedo subiu
local function raise()
	local f = finger
	if not f then
		return
	end
	local prompt = f.prompt
	if not f.spent and shown[prompt] and prompt.Enabled and first(prompt) then
		finger, loose, looseAt = nil, prompt, os.clock()
		return
	end
	local view = views[prompt]
	if view and not f.spent and prompt.HoldDuration > P.Tap and os.clock() - f.at < P.Tap then
		view.hint = os.clock() + P.Hint -- só deu um toque: o botão diz como é
	end
	letGo()
end

-- o botão sumiu (ou desligou) debaixo do dedo: solta, mas lembra dele
local function slip()
	local f = finger
	lost = if f and not f.spent then f else nil
	letGo()
end

local function letKey()
	local prompt = key
	if prompt then
		key = nil
		prompt:InputHoldEnd()
	end
end

local function lifted(input: InputObject): boolean
	return input.UserInputState == Enum.UserInputState.End or input.UserInputState == Enum.UserInputState.Cancel
end

-- a tecla (ou o botão do controle) deste prompt que está apertada agora
local function pushed(prompt: ProximityPrompt): string?
	if UserInputService:IsKeyDown(prompt.KeyboardKeyCode) then
		return prompt.KeyboardKeyCode.Name
	end
	return if UserInputService:IsGamepadButtonDown(Enum.UserInputType.Gamepad1, prompt.GamepadKeyCode) then prompt.GamepadKeyCode.Name else nil
end

local function forget()
	lost = nil
	table.clear(keys)
end

local function over(prompt: ProximityPrompt)
	if held == prompt then
		held, docked = nil, false
	end
end

local function knocked(): boolean
	local body = player.Character
	return body ~= nil and body:GetAttribute("Knocked") == true
end

-- o Roblox só começa a segurar quando a tecla (ou o dedo) desce com o botão já na tela: quem chegava correndo com ela apertada, ou saía do alcance
-- um instante, segurava à toa. Se ele começou sozinho, held já diz
local function resume(prompt: ProximityPrompt)
	if held or finger or key or loose or not shown[prompt] or not prompt.Enabled or prompt.HoldDuration <= 0 or knocked() then
		return
	end
	local old, code = lost, pushed(prompt)
	if old and old.prompt == prompt and not lifted(old.input) then
		press(prompt, old.input)
	elseif code and keys[code] then
		key = prompt
		prompt:InputHoldBegin()
	end
end

-- a cada quadro: o dedo que subiu sem avisar, o prompt desligado e o nocaute
local function checkHold()
	local f = finger
	if f then
		if lifted(f.input) then
			raise()
		elseif not f.prompt.Enabled then
			slip()
		end
	end
	if key and not (key.Enabled and pushed(key)) then
		letKey()
	end
	-- (o Roblox pode ter parado sozinho: sem isto o próximo toque acharia que ainda enche)
	if loose and (not loose.Enabled or (held ~= loose and os.clock() - looseAt > 0.3)) then
		letLoose()
	end
	if knocked() then
		letKey()
		letLoose()
		forget()
	end
	if (finger or held) and knocked() then
		local prompt = held
		if finger then
			prompt = nil
			letGo()
		end
		if prompt then
			prompt:InputHoldEnd() -- a tecla continua apertada, mas não vale mais
		end
		held, docked = nil, false
	end
end

---------------------------------------------------------------------
-- O desenho
---------------------------------------------------------------------
local function circle(parent: Instance, name: string, size: number, z: number, color: Color3, stroke: number?): Frame
	local children: { Instance } = { UI.create("UICorner", { CornerRadius = UDim.new(1, 0) }) }
	if stroke then
		table.insert(children, UI.border(C.Ink, stroke))
	end
	return UI.create("Frame", {
		Name = name, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(size, size), BackgroundColor3 = color, BorderSizePixel = 0, ZIndex = z, Skin = false,
		Parent = parent,
	}, children)
end

-- a imagem só entra depois de baixada: antes disso (ou sem ela) o botão é desenhado com quadros, e nunca fica vazio
local function ready(name: string): boolean
	local id = AssetIds[name]
	return id ~= nil and ContentProvider:GetAssetFetchStatus(id) == Enum.AssetFetchStatus.Success
end

local function picture(parent: Instance, name: string, image: string, z: number, tint: Color3?): ImageLabel
	return Toy.Image(parent, name, image, {
		AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(ART, ART), ZIndex = z, ImageColor3 = if tint then Skin.Tint(tint) else C.White,
	})
end

-- meia volta: a volta inteira recortada no meio, com um degradê que a esconde e gira junto com o tempo. A da esquerda passa um pouco do
-- meio: sem isso fica um risco onde as duas se encontram
local function half(round: Frame, isRight: boolean, art: boolean, px: number): Half
	local wide = if isRight then 0.6 else 0.62
	local clip = UI.create("Frame", {
		Name = if isRight then "Right" else "Left", Position = UDim2.fromScale(if isRight then 0.5 else -0.1, -0.1), Size = UDim2.fromScale(wide, 1.2), BackgroundTransparency = 1, ClipsDescendants = true, ZIndex = 2,
		Parent = round,
	})
	local target: Instance
	local size = if art then ART else RING_IN * 2
	if art then
		target = picture(clip, "Ring", "toy_anel", 2, C.Action)
	else
		target = UI.create("UIStroke", { Color = C.Action, Thickness = (RING_OUT - RING_IN) * px, ApplyStrokeMode = Enum.ApplyStrokeMode.Border })
		local ring = circle(clip, "Ring", 1, 2, C.Action)
		ring.BackgroundTransparency, target.Parent = 1, ring
	end
	local ring = clip:FindFirstChild("Ring") :: GuiObject
	ring.Position, ring.Size = UDim2.fromScale(if isRight then 0 else 0.6 / wide, 0.5), UDim2.fromScale(size / wide, size / 1.2)
	return { clip = clip, shade = UI.create("UIGradient", { Transparency = HALF, Parent = target }) }
end

-- a tecla, o botão do controle ou a mão
local function glyph(prompt: ProximityPrompt, input: Enum.ProximityPromptInputType, cap: Frame)
	local image, text = "", ""
	if input == Enum.ProximityPromptInputType.Touch then
		image = if ready("toy_mao") then AssetIds.toy_mao else TAP
	elseif input == Enum.ProximityPromptInputType.Gamepad then
		local ok, id = pcall(UserInputService.GetImageForKeyCode, UserInputService, prompt.GamepadKeyCode)
		image = if ok and type(id) == "string" then id else ""
		text = string.gsub(prompt.GamepadKeyCode.Name, "^Button", "")
	else
		text = UserInputService:GetStringForKeyCode(prompt.KeyboardKeyCode)
		text = if text ~= "" then text else prompt.KeyboardKeyCode.Name
	end
	local size = if image ~= "" then 0.46 else 0.54
	UI.icon({
		Name = "Key", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.48), Size = UDim2.fromScale(size, size), ZIndex = 4, Font = if image == "" then UI.TitleFont else nil,
		StrokeThickness = 2.2, Parent = cap,
	}, image, text)
end

-- a mão que ensina, a `t` segundos do começo: o quanto ela está longe do botão (1 = fora, 0 = encostada), se aperta, e a volta que mostra
local function lesson(t: number): (number, boolean, number)
	local F = P.First
	t = t % F.Every
	if t < F.Down then
		return (1 - t / F.Down) ^ 2, false, 0
	elseif t < F.Up then
		return 0, true, (t - F.Down) / (F.Up - F.Down)
	end
	return math.min(1, (t - F.Up) / F.Off), false, 0
end

local function turn(view: View)
	local part = math.clamp(view.ring, 0, 1)
	local angle = part * 360
	view.right.clip.Visible, view.left.clip.Visible = part > 0, part > 0.5
	view.right.shade.Rotation, view.left.shade.Rotation = math.min(angle, 180), math.max(angle, 180)
	local hold = view.prompt.HoldDuration > 0
	view.fill.Offset = Vector2.new((if hold then part else 0) - 0.5, 0)
	view.tip.Visible = hold and part > 0.01 and part < 0.995
	local r, a = (RING_IN + RING_OUT) / 2, math.rad(angle)
	view.tip.Position = UDim2.fromScale(0.5 + r * math.sin(a), 0.5 - r * math.cos(a))
end

local function widen(view: View)
	view.w = P.Size + (if view.full then P.Gap + view.wide else 0)
	view.root.Size = UDim2.fromOffset(view.w, P.Size)
	view.root.AnchorPoint = Vector2.new(P.Size / 2 / view.w, 0.5) -- o meio do botão redondo é o lugar do prompt
	view.words.Visible = view.full
end

local function write(view: View)
	local function fit(label: TextLabel, text: string, size: number): number
		local wide = TextService:GetTextSize(text, size, UI.TitleFont, Vector2.new(4000, 200)).X
		if wide > P.MaxText then
			size = math.max(P.Place, math.floor(size * P.MaxText / wide))
			wide = TextService:GetTextSize(text, size, UI.TitleFont, Vector2.new(4000, 200)).X
		end
		label.Text, label.TextSize, label.Size = text, size, UDim2.fromOffset(wide, label.Size.Y.Offset)
		return wide
	end
	local verb, place = UI.upper(view.prompt.ActionText), UI.upper(view.prompt.ObjectText)
	if view.teach then
		verb, place = UI.upper(Locale.T("PROMPT_HOLD")), verb
	end
	view.wide = math.max(fit(view.verb, verb, P.Verb), fit(view.place, place, P.Place))
	local top = (P.Size - P.Verb - (if place == "" then 0 else P.Place)) / 2
	view.verb.Position, view.place.Position = UDim2.fromOffset(0, top), UDim2.fromOffset(0, top + P.Verb)
	view.words.Size = UDim2.fromOffset(view.wide, P.Size)
	widen(view)
end

-- no toque o botão tem pelo menos TouchPx na tela, qualquer que seja a escala dela (o do primeiro roubo, mais)
local function growth(touch: boolean, isFirst: boolean): number
	return if touch then math.max(1, (if isFirst then P.First.TouchPx else P.TouchPx) / (P.Size * UI.currentScale())) else 1
end

local guard: (fn: (...any) -> ()) -> (...any) -> ()

local function build(prompt: ProximityPrompt, input: Enum.ProximityPromptInputType)
	again[prompt] = nil
	local touch = input == Enum.ProximityPromptInputType.Touch
	local isFirst = first(prompt)
	local mul = growth(touch, isFirst)
	local px = P.Size * UI.currentScale() * mul
	local color = C[if prompt:GetAttribute("Slow") == true then "Red" else P.Colors[prompt:GetAttribute("ActionKey")] or "Blue"]
	local art = ready("toy_botao") and ready("toy_anel") and ready("toy_miolo")
	local root = UI.create("TextButton", {
		Name = "Prompt", Text = "", AutoButtonColor = false, Selectable = false, BackgroundTransparency = 1, Size = UDim2.fromOffset(P.Size, P.Size), Visible = false, Parent = gui,
	})
	local round = UI.create("Frame", { Name = "Round", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(P.Size / 2, P.Size / 2), Size = UDim2.fromOffset(P.Size, P.Size), BackgroundTransparency = 1, Parent = root })
	local cap = UI.create("Frame", { Name = "Cap", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 4, Parent = round })
	if art then
		picture(round, "Case", "toy_botao", 1)
		picture(cap, "Dome", "toy_miolo", 3, color)
	else
		circle(circle(round, "Case", 1, 1, C.White, 3), "Well", 0.88, 1, C.Ink)
		UI.lid().Parent = circle(cap, "Dome", 0.58, 3, color, 2)
	end
	glyph(prompt, input, cap)
	local hand: ImageLabel? = nil
	if touch and isFirst then
		hand = UI.create("ImageLabel", {
			Name = "Hand", Image = if ready("toy_mao") then AssetIds.toy_mao else TAP, BackgroundTransparency = 1, ScaleType = Enum.ScaleType.Fit, ZIndex = 6,
			Size = UDim2.fromScale(P.First.Hand, P.First.Hand),
			AnchorPoint = Vector2.new(0.42, 0.06), Position = UDim2.fromScale(0.5, 0.5), Parent = round, -- (a ponta do dedo é a âncora)
		})
	end
	local words = UI.create("Frame", { Name = "Words", Position = UDim2.fromOffset(P.Size + P.Gap, 0), BackgroundTransparency = 1, Parent = root })
	local function line(name: string, size: number, color3: Color3, stroke: number): TextLabel
		return UI.label({
			Name = name, Text = "", Size = UDim2.fromOffset(10, size), Font = UI.TitleFont, TextScaled = false, TextSize = size, TextColor3 = color3, TextXAlignment = Enum.TextXAlignment.Left, StrokeThickness = stroke, Parent = words,
		})
	end
	local view: View = {
		prompt = prompt, root = root, cap = cap, grow = UI.create("UIScale", { Name = "Grow", Parent = round }), tip = circle(round, "Tip", 0.13, 3, C.Paper), right = half(round, true, art, px), left = half(round, false, art, px),
		words = words, verb = line("Verb", P.Verb, C.White, 3.5), place = line("Place", P.Place, color:Lerp(C.White, 0.45), 3), fill = UI.create("UIGradient", {
			Color = ColorSequence.new({ ColorSequenceKeypoint.new(0, C.Action), ColorSequenceKeypoint.new(0.499, C.Action), ColorSequenceKeypoint.new(0.501, C.White), ColorSequenceKeypoint.new(1, C.White) }),
		}),
		color = color, touch = touch, mul = mul, wide = 0, w = P.Size, full = true, first = isFirst, hand = hand, born = os.clock(), teach = hand ~= nil, hint = 0, far = 0, ring = 0, down = 0, world = nil, at = nil, from = nil, shift = Vector2.zero, low = false, pull = 0, speed = 0, conns = {},
	}
	view.fill.Parent = view.verb
	views[prompt] = view
	write(view)
	turn(view)
	for _, name in { "ActionText", "ObjectText" } do
		table.insert(view.conns, prompt:GetPropertyChangedSignal(name):Connect(guard(function()
			write(view)
		end)))
	end
	local down = guard(function(event: InputObject)
		local kind = event.UserInputType
		-- o dedo que já arrastava a câmera e passou por cima do botão chega aqui como Change: não segura nada
		if event.UserInputState == Enum.UserInputState.Begin and (kind == Enum.UserInputType.Touch or (kind == Enum.UserInputType.MouseButton1 and prompt.ClickablePrompt)) and shown[prompt] and not knocked() then
			press(prompt, event)
		end
	end)
	root.InputBegan:Connect(down)
	if hand then -- quem toca na mão, e não no botão, também acertou
		local reach = UI.create("TextButton", {
			Name = "Reach", Text = "", AutoButtonColor = false, Selectable = false, BackgroundTransparency = 1, ZIndex = 0, AnchorPoint = Vector2.new(0.5, 0.35), Position = UDim2.fromScale(0.5, 0.5),
			Size = UDim2.fromScale(1.3, 1.8), Parent = round,
		})
		reach.InputBegan:Connect(down)
	end
	UI.autoScale(root, mul)
	UI.popIn(root)
	if isFirst and PromptUI.Seen then
		task.spawn(pcall, PromptUI.Seen, input.Name) -- (um erro lá não pode tirar o botão)
	end
end

local function remove(prompt: ProximityPrompt)
	local view = views[prompt]
	if view then
		views[prompt] = nil
		for _, c in view.conns do
			c:Disconnect()
		end
		view.root.Active = false
		UI.popOut(view.root, OUT)
		for _, stroke in view.root:GetDescendants() do -- o contorno não encolhe com a escala: sem isso sobra um borrão escuro no fim
			if stroke:IsA("UIStroke") then
				TweenService:Create(stroke, TweenInfo.new(OUT), { Thickness = 0 }):Play()
			end
		end
	end
end

-- saiu do alcance (ou do mapa): some, e o dedo que o segurava solta
local function gone(prompt: ProximityPrompt)
	shown[prompt], again[prompt] = nil, nil
	if finger and finger.prompt == prompt then
		slip()
	end
	if key == prompt then
		letKey()
	end
	if loose == prompt then
		letLoose()
	end
	remove(prompt)
end

-- o estouro: um anel que abre e oito gotas gordinhas que voam
local function burst(at: Vector2, px: number, color: Color3)
	if UI.lessMotion() then
		return
	end
	local info = TweenInfo.new(P.Burst, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
	local host = UI.create("Frame", { Name = "Burst", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(at.X, at.Y), Size = UDim2.fromOffset(px, px), BackgroundTransparency = 1, ZIndex = 3, Parent = gui })
	local ring = circle(host, "Ring", 0.8, 1, C.White)
	ring.BackgroundTransparency = 1
	local stroke = UI.border(C.White, px * 0.22)
	stroke.Parent = ring
	TweenService:Create(ring, info, { Size = UDim2.fromScale(1.9, 1.9) }):Play()
	TweenService:Create(stroke, info, { Thickness = 0 }):Play()
	for i = 1, 8 do
		local a = math.rad(i * 45 + 22)
		local out = Vector2.new(math.sin(a), -math.cos(a))
		local drop = UI.create("Frame", {
			Name = "Drop", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5 + 0.5 * out.X, 0.5 + 0.5 * out.Y), Size = UDim2.fromScale(0.17, 0.36), Rotation = math.deg(a), BorderSizePixel = 0, ZIndex = 2,
			BackgroundColor3 = if i % 2 == 0 then C.Action else color, Skin = false, Parent = host,
		}, { UI.create("UICorner", { CornerRadius = UDim.new(1, 0) }), UI.border(C.Ink, 2.5) })
		TweenService:Create(drop, info, { Position = UDim2.fromScale(0.5 + 1.3 * out.X, 0.5 + 1.3 * out.Y), Size = UDim2.fromScale(0.06, 0.06) }):Play()
	end
	task.delay(P.Burst, function()
		host:Destroy()
	end)
end

---------------------------------------------------------------------
-- Cada quadro: onde cada botão fica
---------------------------------------------------------------------
local function pointOf(prompt: ProximityPrompt): Vector3?
	local holder = prompt.Parent
	if not holder then
		return nil
	elseif holder:IsA("Attachment") then
		return holder.WorldPosition
	elseif holder:IsA("BasePart") then
		return holder.Position
	end
	return if holder:IsA("PVInstance") then holder:GetPivot().Position else nil
end

-- afasta o retângulo {x0, y0, x1, y1} dos que já têm lugar, pelo lado mais curto
local function apart(box: { number }, taken: { { number } }): Vector2
	local x, y = 0, 0
	for _ = 1, 3 do
		local moved = false
		for _, t in taken do
			local left, right, up, down = box[3] + x + 4 - t[1], t[3] + 4 - box[1] - x, box[4] + y + 4 - t[2], t[4] + 4 - box[2] - y
			local least = math.min(left, right, up, down)
			if least > 0 then
				moved = true
				if least == left then
					x -= left
				elseif least == right then
					x += right
				elseif least == up then
					y -= up
				else
					y += down
				end
			end
		end
		if not moved then
			break
		end
	end
	return Vector2.new(x, y)
end

local function place(view: View, size: Vector2, taken: { { number } }, dt: number)
	local k = UI.currentScale() * view.mul
	local mid, right = P.Size / 2 * k, view.w * k - P.Size / 2 * k
	local world = view.world :: Vector2
	local x0, y0 = P.Margin + mid, UI.TOP_INSET + P.Margin + mid
	local spot = world
	if view.hand then -- o do primeiro roubo, no toque: ao alcance do dedão, e não lá em cima, no caixa
		local F = P.First
		spot = Vector2.new(size.X * F.X, size.Y * (if size.Y > size.X then F.YTall else F.Y))
	end
	local home = Vector2.new(math.clamp(spot.X, x0, math.max(x0, size.X - P.Margin - right)), math.clamp(spot.Y, y0, math.max(y0, size.Y - P.Margin - mid)))
	local dock = Vector2.new(size.X / 2 - (right - mid) / 2, size.Y * (1 - Config.Cutscenes.BarFrac) - P.DockGap - mid)
	local low = docked and held == view.prompt
	if low and not view.low then
		-- sai de onde está na tela, não do lugar no mapa: a câmera da cena já pode ter cortado
		local at = view.at or home
		view.from = if view.pull > 0.01 and view.pull < 0.99 then (at - dock * view.pull) / (1 - view.pull) else at
	end
	view.low = low
	local still = UI.lessMotion()
	local goal = if low then 1 else 0
	if still or (math.abs(goal - view.pull) < 0.001 and math.abs(view.speed) < 0.01) then
		view.pull, view.speed = goal, 0
	else
		view.speed += ((goal - view.pull) * P.Stiff - view.speed * P.Damp) * dt
		view.pull += view.speed * dt
	end
	local shift = apart({ home.X - mid, home.Y - mid, home.X + right, home.Y + mid }, taken)
	view.shift = if still or not view.at then shift else view.shift:Lerp(shift, 1 - math.exp(-14 * dt))
	home += view.shift
	table.insert(taken, { home.X - mid, home.Y - mid, home.X + right, home.Y + mid })
	local from = if low and view.from then view.from else home
	local at = from + (dock - from) * view.pull
	view.at = at
	view.root.Position = UDim2.fromOffset(at.X, at.Y)
end

local function feel(view: View, now: number, dt: number)
	local prompt = view.prompt
	local mine = held == prompt
	local hold = prompt.HoldDuration
	local goal = if hold <= 0 then 1 elseif mine then (now - since) / hold else 0
	-- apertado, o miolo afunda; no toque o botão também cresce um pouco, para a volta aparecer em volta do dedo
	local pressed = mine or (finger ~= nil and finger.prompt == prompt)
	local hand = view.hand
	if hand then
		hand.Visible = not pressed
		local icon = view.cap:FindFirstChild("Key") :: GuiObject?
		if icon then
			icon.Visible = pressed -- uma mão só
		end
		if not pressed and not UI.lessMotion() then
			local away, down, part = lesson(now - view.born)
			hand.Position = UDim2.fromScale(0.5 + 0.34 * away, 0.5 + 0.5 * away)
			pressed, goal = down, part
		end
	end
	local teach = (hand ~= nil and not mine) or view.hint > now
	if teach ~= view.teach then
		view.teach = teach
		write(view)
	end
	view.ring = if goal >= view.ring then goal else math.max(goal, view.ring - 7 * dt)
	turn(view)
	local down = if UI.lessMotion() then 0 else view.down + ((if pressed then 1 else 0) - view.down) * (1 - math.exp(-22 * dt))
	view.down = down
	view.cap.Size = UDim2.fromScale(1 - 0.1 * down, 1 - 0.1 * down)
	local grow = if view.touch then 0.2 * down else 0
	view.grow.Scale = 1 + grow
	view.words.Position = UDim2.fromOffset(P.Size * (1 + grow / 2) + P.Gap, 0)
end

local function step(dt: number)
	checkHold()
	local now = os.clock()
	dt = math.min(dt, 0.05)
	if docked and not held and now - dockAt > 0.5 then
		docked = false -- ninguém começou a segurar: não vale para o próximo
	end
	local low = docked and held ~= nil
	if low then
		frontUntil = now + P.Burst + 0.2
	end
	(gui :: ScreenGui).DisplayOrder = if now < frontUntil then P.DockOrder else P.DisplayOrder
	for prompt in shown do
		if not prompt:IsDescendantOf(workspace) then
			gone(prompt)
			over(prompt)
		end
	end
	for prompt, at in again do
		if now >= at and not low and not (finger and finger.prompt == prompt) then
			build(prompt, shown[prompt])
		end
	end
	local camera = workspace.CurrentCamera
	if next(views) == nil or not camera then
		return
	end
	local body = player.Character
	local root = body and body:FindFirstChild("HumanoidRootPart") :: BasePart?
	local list: { View } = {}
	for prompt, view in views do
		local point = pointOf(prompt)
		if point then
			local at = camera:WorldToViewportPoint(point)
			if at.Z > 0 then
				view.world = Vector2.new(at.X, at.Y)
			end
			view.far = if prompt == held then -1 elseif root then (point - root.Position).Magnitude * (if view.full then P.Keep else 1) else 0
		end
		table.insert(list, view)
	end
	table.sort(list, function(a, b)
		return a.far < b.far
	end)
	local size, taken = UI.viewport(), {}
	for i, view in list do
		if view.full ~= (i <= P.Words) then
			view.full = i <= P.Words
			widen(view)
		end
		local mul = growth(view.touch, view.first)
		if mul ~= view.mul then -- virou o celular, ou mudou o tamanho da janela
			view.mul = mul
			UI.autoScale(view.root, mul)
		end
		feel(view, now, dt)
		if view.world and (not low or view.prompt == held) then
			place(view, size, taken, dt)
			view.root.Visible = true
		else
			view.root.Visible = false
		end
	end
end

---------------------------------------------------------------------
-- Ligar, e voltar ao botão do Roblox se algo falhar
---------------------------------------------------------------------
local conns: { RBXScriptConnection } = {}
local styler: ((Enum.ProximityPromptStyle) -> ())? = nil
local dead = false

local function fail(err: any)
	if dead then
		return
	end
	dead = true
	warn("[PromptUI] fica o botão do Roblox:", err)
	pcall(letGo)
	pcall(letKey)
	pcall(letLoose)
	pcall(RunService.UnbindFromRenderStep, RunService, STEP)
	for _, c in conns do
		c:Disconnect()
	end
	if gui then
		gui:Destroy()
	end
	if styler then
		styler(Enum.ProximityPromptStyle.Default)
	end
end

function guard(fn)
	return function(...)
		if not dead then
			local ok, err = pcall(fn, ...)
			if not ok then
				fail(err)
			end
		end
	end
end

local function draw()
	gui = UI.create("ScreenGui", {
		Name = "AvenidaPrompts", ResetOnSpawn = false, IgnoreGuiInset = true, DisplayOrder = P.DisplayOrder, ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Parent = player:WaitForChild("PlayerGui"),
	})
	local function on(event: RBXScriptSignal, fn: (...any) -> ())
		table.insert(conns, event:Connect(guard(fn)))
	end
	on(ProximityPromptService.PromptShown, function(prompt: ProximityPrompt, input: Enum.ProximityPromptInputType)
		if prompt.Style ~= Enum.ProximityPromptStyle.Custom then
			return
		end
		local same = shown[prompt] == input
		shown[prompt] = input
		if views[prompt] and not same and held ~= prompt then
			remove(prompt) -- trocou do teclado para o controle, ou para o toque
		end
		if not views[prompt] then
			build(prompt, input)
		end
		task.delay(Config.RobHands.Resume, guard(resume), prompt)
	end)
	on(ProximityPromptService.PromptHidden, gone)
	on(ProximityPromptService.PromptButtonHoldBegan, function(prompt: ProximityPrompt, who: Player)
		if who ~= player then
			return
		end
		if shown[prompt] and not views[prompt] then
			build(prompt, shown[prompt])
		end
		local code = pushed(prompt)
		if code then
			keys[code] = true
		end
	end)
	on(ProximityPromptService.PromptTriggered, function(prompt: ProximityPrompt, who: Player)
		if who == player then
			forget() -- este aperto já valeu: o próximo botão pede outro
			if finger then
				finger.spent = true
			end
			if key == prompt then
				letKey()
			end
			if loose == prompt then
				letLoose()
			end
		end
		local view = views[prompt]
		if who ~= player or not view then
			return
		end
		if view.at then
			burst(view.at, P.Size * UI.currentScale() * view.mul, view.color)
		end
		if prompt.HoldDuration > 0 then
			view.ring = 1
			turn(view)
			UI.pulse(view.root, 0.25)
			again[prompt] = os.clock() + P.After
			remove(prompt)
		else
			UI.pulse(view.root, 0.14)
		end
	end)
	on(UserInputService.InputBegan, function(event: InputObject, taken: boolean)
		if not taken and (event.UserInputType == Enum.UserInputType.Keyboard or event.UserInputType == Enum.UserInputType.Gamepad1) then
			keys[event.KeyCode.Name] = true
		end
	end)
	on(UserInputService.InputEnded, function(event: InputObject)
		local click = Enum.UserInputType.MouseButton1
		local function up(f: Finger?): boolean
			return f ~= nil and (event == f.input or (event.UserInputType == click and f.input.UserInputType == click))
		end
		if up(finger) then
			raise()
		end
		if up(lost) then
			lost = nil
		end
		if event.UserInputType == Enum.UserInputType.Keyboard or event.UserInputType == Enum.UserInputType.Gamepad1 then
			keys[event.KeyCode.Name] = nil
			if key and not pushed(key) then
				letKey()
			end
		end
	end)
	on(UserInputService.WindowFocusReleased, function()
		letGo()
		letKey()
		letLoose()
		forget()
	end)
	RunService:BindToRenderStep(STEP, Enum.RenderPriority.Last.Value, guard(step))
end

function PromptUI.Start(setStyle: (Enum.ProximityPromptStyle) -> ())
	-- quem está segurando o quê: as cenas perguntam, com ou sem o nosso desenho
	ProximityPromptService.PromptButtonHoldBegan:Connect(function(prompt, who)
		if who == player then
			held, since = prompt, os.clock()
		end
	end)
	local function mine(prompt, who)
		if who == player then
			over(prompt)
		end
	end
	ProximityPromptService.PromptButtonHoldEnded:Connect(mine)
	ProximityPromptService.PromptTriggered:Connect(mine)
	ProximityPromptService.PromptHidden:Connect(over)
	styler = setStyle
	local ok, err = pcall(draw)
	if ok then
		setStyle(Enum.ProximityPromptStyle.Custom)
	else
		fail(err)
	end
end

function PromptUI.Dock(on: boolean)
	docked, dockAt = on == true, os.clock()
end

function PromptUI.Ready(): boolean
	return gui ~= nil and not dead
end

function PromptUI.Pressed(prompt: ProximityPrompt): boolean
	return (finger ~= nil and finger.prompt == prompt) or loose == prompt or pushed(prompt) ~= nil
end

function PromptUI.Holding(): (ProximityPrompt?, number?)
	if held then
		return held, since
	end
	return nil
end

return PromptUI
