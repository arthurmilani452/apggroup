--[[
	UIKit (ModuleScript em StarterPlayer > StarterPlayerScripts)
	O "kit" de interface do jogo: use em TODOS os menus para tudo ficar com a mesma cara.
	  • Paleta de cores (UIKit.Colors, vinda de Config.UI.Colors) e fonte Fredoka One
	  • autoScale() e TOP_INSET - escala automática 0,55 a 1,25 (base 1280 x 720) e a margem da barra do Roblox
	  • create()  - cria qualquer objeto com propriedades e filhos
	  • label()   - texto com contorno
	  • button()  - botão arredondado com uma beirada embaixo: ao tocar ele afunda e faz o som; no celular o toque
	                pega numa área de pelo menos Config.UI.Touch.MinPx px na tela (touchArea).
	                Atributos: PressSound = nome do som no lugar do UiPress ("" = mudo); State = "gray" (indisponível: toca
	                UiDeny, mas o onClick roda, para o jogador saber o motivo); Busy = esperando o servidor (não responde)
	  • lessMotion() - "Menos movimento" dos Ajustes (ou do aparelho): sem mola, pulo nem tremida
	  • countTo() - número que conta até o valor
	  • o desenho: o Skin veste botões e cartões no estilo "Calçadão" (Config.UI.Kit). Em create(), Skin = false deixa o cartão sem o kit; em
	                button(), Skin = false idem, Tone = um tom do Kit.Tones no lugar da cor, e Radius = canto redondo
	  • iconButton() - botão com ícone grande em cima e texto embaixo (menus)
	  • popIn() / pulse() / shake() - animações prontas (todas com TweenService); queue(lista) - os cartões entram em fila
	  • cross(props, fechar) - o quadrado vermelho com o X
	  • strip() - a faixa de aviso calma: um desenho, uma linha e um valor, sem estouro, sem contorno e sem pulo
	Escala: o Roblox aplica UM UIScale por objeto. Aqui cada objeto tem um só, e o tamanho dele é a escala da tela
	(autoScale, atributo Base) vezes as animações (mola do botão, popIn, pulse), cada uma num fator próprio: um
	botão pode ter autoScale, mola e pulo juntos (JOGAR, Pular, ATACAR, comprar) sem um apagar o outro.
	Exemplo:
		local UI = require(script.Parent.UIKit)
		UI.button({ Size = UDim2.fromOffset(200, 60), BackgroundColor3 = UI.Colors.Green, Parent = frame }, "PLAY", function() end)
]]

local GuiService = game:GetService("GuiService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextService = game:GetService("TextService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))

local player = game:GetService("Players").LocalPlayer
local Rules = require(Shared:WaitForChild("MotionRules"))
local Skin = require(script.Parent:WaitForChild("Skin"))
local UISound = require(script.Parent:WaitForChild("UISound"))
local M = Config.UI.Motion
local KIT = Config.UI.Kit
local UIKit = {}

-- sem escolha nos Ajustes (LessMotionManual), acompanha a opção do aparelho
if player and player:GetAttribute("LessMotion") == nil then
	local function followSystem()
		if not player:GetAttribute("LessMotionManual") then
			player:SetAttribute("LessMotion", Rules.Less(nil, GuiService.ReducedMotionEnabled))
		end
	end
	followSystem()
	GuiService:GetPropertyChangedSignal("ReducedMotionEnabled"):Connect(followSystem)
end

function UIKit.lessMotion(): boolean
	return player ~= nil and player:GetAttribute("LessMotion") == true
end

UIKit.Font = Enum.Font.FredokaOne

-- Paleta: vem do Figma "Avenida do Assalto: UI" (Config.UI.Colors, em hexadecimal)
local palette = Config.UI.Colors
local function hex(name: string): Color3
	return Color3.fromHex(palette[name])
end
UIKit.Colors = {
	White = hex("Branco"),
	Text = hex("Texto"),
	TextSoft = hex("TextoSuave"),
	Dark = hex("Borda"),
	Shadow = hex("Sombra"),
	Panel = hex("Painel"),
	Row = hex("PainelClaro"),
	Green = hex("Verde"),
	Blue = hex("Azul"),
	Purple = hex("Roxo"),
	Red = hex("Vermelho"),
	Gold = hex("Dinheiro"),
	Orange = hex("Laranja"),
	Pink = hex("Rosa"),
	Teal = hex("Ciano"),
	Gray = hex("Cinza"),
	-- telas novas
	Ink = hex("Tinta"),
	Night = hex("Noite"),
	NightRow = hex("NoiteClara"),
	Picked = hex("Escolhido"),
	Paper = hex("Papel"),
	Action = hex("Acao"),
	Gain = hex("Ganho"),
	Buy = hex("Compra"),
	Off = hex("Desligado"),
	Danger = hex("Perigo"),
	Mute = hex("Apagado"),
	Track = hex("Trilho"),
	Before = hex("Hoje"),
}
UIKit.TitleFont = Enum.Font.LuckiestGuy -- títulos, botões e números: gordinha e em pé, como as telas de brinquedo
UIKit.NumberFont = Enum.Font.FredokaOne -- textos pequenos


UIKit.Radius = KIT.Card.Radius

local C = UIKit.Colors

function UIKit.create(className: string, props: { [string]: any }, children: { Instance }?): any
	local instance = Instance.new(className)
	for key, value in props do
		if key ~= "Parent" and key ~= "Skin" then
			(instance :: any)[key] = value
		end
	end
	if children then
		for _, child in children do
			child.Parent = instance
		end
		if props.Skin ~= false and Skin.IsCard(instance) then
			Skin.Dress(instance, if type(props.Skin) == "table" then props.Skin else nil)
		end
	end
	if props.Parent then
		instance.Parent = props.Parent
	end
	return instance
end

local create = UIKit.create

function UIKit.corner(radius: number?): UICorner
	return create("UICorner", { CornerRadius = UDim.new(0, radius or UIKit.Radius) })
end

function UIKit.border(color: Color3?, thickness: number?): UIStroke
	return create("UIStroke", {
		Color = color or C.Dark,
		Thickness = thickness or 3,
		ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
	})
end

function UIKit.shine(): UIGradient
	return create("UIGradient", {
		Color = ColorSequence.new(C.White, Color3.fromRGB(200, 200, 200)),
		Rotation = 90,
	})
end

-- O corpo do botão: a parte de cima lisa e uma beirada escura embaixo (Config.UI.Motion.Lip da altura). Ao apertar, o springy
-- empurra o degradê para baixo e a beirada some: o botão afunda na própria sombra. Vale para qualquer cor de fundo.
local LID_REST = Vector2.zero
local LID_DOWN = Vector2.new(0, M.Lip * 0.8)
function UIKit.lid(): UIGradient
	local edge = 1 - M.Lip
	return create("UIGradient", {
		Name = "Lid",
		Color = ColorSequence.new({
			ColorSequenceKeypoint.new(0, C.White),
			ColorSequenceKeypoint.new(edge - 0.005, Color3.fromRGB(222, 222, 222)),
			ColorSequenceKeypoint.new(edge, Color3.fromRGB(128, 128, 128)),
			ColorSequenceKeypoint.new(1, Color3.fromRGB(112, 112, 112)),
		}),
		Rotation = 90,
	})
end

function UIKit.textStroke(thickness: number?): UIStroke
	return create("UIStroke", {
		Color = C.Dark,
		Thickness = thickness or 2,
		LineJoinMode = Enum.LineJoinMode.Round,
	})
end

---------------------------------------------------------------------
-- Escala automática e margem do topo
---------------------------------------------------------------------
-- a barra nova do Roblox tem ~58 px (o GetGuiInset às vezes ainda diz 36): usa o maior
UIKit.TOP_INSET = math.max(Config.UI.TopInset, GuiService:GetGuiInset().Y)

local scales: { UIScale } = {}
local scaleHooked = false

-- Um UIScale por objeto: Scale = Base (escala da tela, 1 sem autoScale) x cada fator ("spring", "pop", "pulse").
-- Cada fator é um NumberValue (filho do UIScale) que o TweenService anima; o UIScale recebe o produto.
type Chain = { scale: UIScale, factors: { [string]: NumberValue }, tweens: { [string]: Tween } }
local chains: { [UIScale]: Chain } = {}

local function applyChain(chain: Chain)
	local value = tonumber(chain.scale:GetAttribute("Base")) or 1
	for _, f in chain.factors do
		value *= f.Value
	end
	chain.scale.Scale = value
end

local function chainOf(obj: Instance): Chain
	local s = obj:FindFirstChildOfClass("UIScale")
	if not s then
		s = Instance.new("UIScale")
		s.Name = "Scale"
		s.Parent = obj
	end
	local scale = s :: UIScale
	local chain = chains[scale]
	if not chain then
		local made: Chain = { scale = scale, factors = {}, tweens = {} }
		chains[scale] = made
		scale.Destroying:Connect(function()
			chains[scale] = nil
		end)
		chain = made
	end
	return chain :: Chain
end

-- anima o fator `key` de `from` (se houver) até `to`; devolve o movimento (nil com menos movimento)
local function animateFactor(chain: Chain, key: string, to: number, info: TweenInfo, from: number?): Tween?
	if UIKit.lessMotion() then
		return nil
	end
	local f = chain.factors[key]
	if not f then
		local value = Instance.new("NumberValue")
		value.Name = "Factor_" .. key
		value.Value = 1
		value.Parent = chain.scale
		value.Changed:Connect(function()
			applyChain(chain)
		end)
		chain.factors[key] = value
		f = value
	end
	local factor = f :: NumberValue
	local old = chain.tweens[key]
	if old then
		old:Cancel()
	end
	if from then
		factor.Value = from
	end
	local tween = TweenService:Create(factor, info, { Value = to })
	chain.tweens[key] = tween
	tween:Play()
	applyChain(chain)
	return tween
end

-- escala automática de agora (a mesma conta do autoScale) e o tamanho da tela
function UIKit.viewport(): Vector2
	local camera = workspace.CurrentCamera
	local s = Config.UI.Scale
	return if camera then camera.ViewportSize else Vector2.new(s.RefW, s.RefH)
end

-- o tamanho de uma tela (ScreenGui): já vem sem o recorte da câmera do celular. Antes de ela existir (ou no meio de uma virada do celular, quando
-- ela ainda não combina com a câmera), o tamanho da câmera
function UIKit.area(gui: ScreenGui?): Vector2
	local view = UIKit.viewport()
	local size = if gui then gui.AbsoluteSize else Vector2.zero
	local fits = size.X <= view.X + 1 and size.Y <= view.Y + 1 and size.X >= view.X * 0.7 and size.Y >= view.Y * 0.7
	return if fits then size else view
end

function UIKit.currentScale(): number
	local s = Config.UI.Scale
	local size = UIKit.viewport()
	return math.clamp(math.min(size.X / s.RefW, size.Y / s.RefH), s.Min, s.Max)
end

local function updateScales()
	local value = UIKit.currentScale()
	for _, scale in scales do
		-- Base = a escala da tela deste objeto (as animações multiplicam por cima)
		scale:SetAttribute("Base", value * (tonumber(scale:GetAttribute("Mul")) or 1))
		applyChain(chainOf(scale.Parent :: Instance))
	end
end

-- O UIScale do objeto passa a acompanhar o tamanho da tela. Use UM por coluna/painel (os itens de dentro não têm o
-- seu). Reaproveita o UIScale que o objeto já tiver (mola do botão, popIn): o Roblox só aplica um por objeto.
function UIKit.autoScale(guiObject: GuiObject, multiplier: number?): UIScale
	local scale = chainOf(guiObject).scale
	scale:SetAttribute("Mul", multiplier or 1)
	if table.find(scales, scale) then
		updateScales()
		return scale
	end
	table.insert(scales, scale)
	scale.Destroying:Connect(function()
		local i = table.find(scales, scale)
		if i then
			table.remove(scales, i)
		end
	end)
	if not scaleHooked then
		scaleHooked = true
		workspace:GetPropertyChangedSignal("CurrentCamera"):Connect(function()
			local camera = workspace.CurrentCamera
			if camera then
				camera:GetPropertyChangedSignal("ViewportSize"):Connect(updateScales)
			end
			updateScales()
		end)
		local camera = workspace.CurrentCamera
		if camera then
			camera:GetPropertyChangedSignal("ViewportSize"):Connect(updateScales)
		end
	end
	updateScales()
	return scale
end

-- Quadrado (ou outra proporção) que acompanha a escala: ícones, botões redondos
function UIKit.aspect(ratio: number?): UIAspectRatioConstraint
	return create("UIAspectRatioConstraint", { AspectRatio = ratio or 1 })
end

-- a LuckiestGuy mora no alto da linha (as maiúsculas vão de 0 a 0,7 da altura): desce o texto para o meio
function UIKit.level(label: TextLabel)
	create("UIPadding", { Name = "Level", PaddingTop = UDim.new(0.13, 0), PaddingBottom = UDim.new(-0.13, 0), Parent = label })
end

-- em maiúsculas, com os acentos (o string.upper só conhece as letras sem acento)
local ACCENTS = { ["á"] = "Á", ["à"] = "À", ["â"] = "Â", ["ã"] = "Ã", ["é"] = "É", ["ê"] = "Ê", ["í"] = "Í", ["ó"] = "Ó", ["ô"] = "Ô", ["õ"] = "Õ", ["ú"] = "Ú", ["ü"] = "Ü", ["ç"] = "Ç", ["ñ"] = "Ñ" }
function UIKit.upper(text: string): string
	return (string.gsub(string.upper(text), "[\194-\195][\128-\191]", ACCENTS))
end

function UIKit.label(props: { [string]: any }): TextLabel
	local thickness = props.StrokeThickness
	props.StrokeThickness = nil
	props.BackgroundTransparency = props.BackgroundTransparency or 1
	props.Font = props.Font or UIKit.Font
	props.TextScaled = if props.TextScaled == nil then true else props.TextScaled
	props.TextColor3 = props.TextColor3 or C.White
	local label = create("TextLabel", props, { UIKit.textStroke(thickness) })
	if props.Font == UIKit.TitleFont then
		UIKit.level(label)
	end
	return label
end

-- O toque: afunda na hora (PressTime), faz o som no aperto e volta com uma mola curta (ReleaseTime); com o mouse cresce um pouco
local PRESS = TweenInfo.new(M.PressTime, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
local RELEASE = TweenInfo.new(M.ReleaseTime, Enum.EasingStyle.Back, Enum.EasingDirection.Out)

-- Desce o que está dentro do botão (texto e ícone) e esconde a beirada. A posição do botão não muda: quem o arruma na tela
-- (listas, painéis que trocam o botão de lugar) não briga com a animação.
local function sink(target: GuiButton, down: boolean, info: TweenInfo)
	local padding = target:FindFirstChild("Sink")
	if not padding then
		if not down or target:FindFirstChildOfClass("UIPadding") then
			return
		end
		padding = create("UIPadding", { Name = "Sink", Parent = target })
	end
	local px = if not down then 0 else Skin.Lip(target) or M.Sink -- o botão vestido desce até a beirada dele sumir
	TweenService:Create(padding :: UIPadding, info, { PaddingTop = UDim.new(0, px), PaddingBottom = UDim.new(0, -px) }):Play()
	Skin.Sink(target, px, info)
	local lid = target:FindFirstChild("Lid")
	if lid then
		TweenService:Create(lid, info, { Offset = if down then LID_DOWN else LID_REST }):Play()
	end
end

-- O botão e sua TouchArea dividem o mesmo estado, inclusive ao soltar fora da área.
local bindings = {}
local function isPress(input: InputObject): boolean
	return input.UserInputType == Enum.UserInputType.MouseButton1
		or input.UserInputType == Enum.UserInputType.Touch or input.KeyCode == Enum.KeyCode.ButtonA
end

function UIKit.springy(target: GuiButton, input: GuiButton?)
	local source = input or target
	local binding = bindings[target]
	if not binding then
		local chain = chainOf(target)
		local down: InputObject? = nil
		local hovering = false
		local focus = UIKit.border(Color3.new(1, 1, 1), 3)
		focus.Name = "Focus"
		focus.Enabled = false
		focus.Parent = target
		local function move(pressed: boolean)
			local less = UIKit.lessMotion()
			local info = if pressed then PRESS else RELEASE
			animateFactor(chain, "spring", if pressed then Rules.Pressed(less) else Rules.Rest(hovering, less), info)
			sink(target, pressed and not less, info)
		end
		local function release()
			if down then
				down = nil
				move(false)
			end
		end
		local function press(event: InputObject)
			if down or not isPress(event) or not target.Active or not target.Interactable then
				return
			end
			local sound = Rules.PressSound(target:GetAttribute("Busy") == true, target:GetAttribute("State") == "gray", target:GetAttribute("PressSound"))
			if not sound then
				return
			end
			down = event
			UISound.Play(sound)
			move(true)
		end
		binding = { press = press, release = release, hover = function(on: boolean)
			hovering = on and UserInputService.PreferredInput == Enum.PreferredInput.KeyboardAndMouse
			if not down then
				move(false)
			end
		end }
		bindings[target] = binding
		target.SelectionGained:Connect(function()
			focus.Enabled = true
		end)
		target.SelectionLost:Connect(function()
			focus.Enabled = false
			release()
		end)
		target.Destroying:Connect(function()
			bindings[target] = nil
		end)
	end
	source.InputBegan:Connect(binding.press)
	source.InputEnded:Connect(function(event)
		if isPress(event) then
			binding.release()
		end
	end)
	source.MouseEnter:Connect(function()
		binding.hover(true)
	end)
	source.MouseLeave:Connect(function()
		binding.hover(false)
		binding.release()
	end)
	source.Activated:Connect(binding.release)
end

UserInputService.InputBegan:Connect(function(event)
	local selected = GuiService.SelectedObject
	if event.KeyCode == Enum.KeyCode.ButtonA and selected and bindings[selected] then
		bindings[selected].press(event)
	end
end)

if player then
	player:GetAttributeChangedSignal("LessMotion"):Connect(function()
		if UIKit.lessMotion() then
			for _, chain in chains do
				for key, tween in chain.tweens do
					tween:Cancel()
					chain.factors[key].Value = 1
				end
			end
			for _, binding in bindings do
				binding.release()
			end
		end
	end)
end

-- escala de agora e "em repouso" (sem a mola/pulo) que vale para obj: o UIScale de obj e de cada pai
-- (o Roblox usa um UIScale por objeto; a escala da tela fica no atributo Base, sem as animações)
local function scaleChain(obj: Instance): (number, number)
	local now, rest = 1, 1
	local node: Instance? = obj
	while node and node:IsA("GuiObject") do
		local s = node:FindFirstChildOfClass("UIScale")
		if s then
			now *= s.Scale
			rest *= tonumber(s:GetAttribute("Base")) or 1
		end
		node = node.Parent
	end
	return now, rest
end

-- Celular: o toque pega numa área de pelo menos Config.UI.Touch.MinPx px na tela (depois do UIScale), mesmo
-- quando o botão desenhado é menor (ex.: MELHORAR a 0,55 tem ~21 px). A área é invisível, filha do botão e
-- centrada nele, e chama a mesma ação; o desenho e o layout não mudam. Sem toque (PC/console): nada.
function UIKit.touchArea(btn: GuiButton, onClick: () -> ()): TextButton?
	if not UserInputService.TouchEnabled then
		return nil
	end
	local area = create("TextButton", {
		Name = "TouchArea",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Text = "",
		AutoButtonColor = false,
		Selectable = false,
		ZIndex = btn.ZIndex + 2,
		Parent = btn,
	})
	local function fit()
		local now, rest = scaleChain(btn)
		if now <= 0 or rest <= 0 then
			return
		end
		local minDesign = Config.UI.Touch.MinPx / rest -- em unidades do botão, para dar MinPx na tela em repouso
		local w = btn.AbsoluteSize.X / now
		local h = btn.AbsoluteSize.Y / now
		area.Size = UDim2.new(1, math.max(0, minDesign - w), 1, math.max(0, minDesign - h))
	end
	btn:GetPropertyChangedSignal("AbsoluteSize"):Connect(fit)
	btn:GetPropertyChangedSignal("ZIndex"):Connect(function()
		area.ZIndex = btn.ZIndex + 2
	end)
	btn:GetPropertyChangedSignal("Active"):Connect(function()
		area.Active = btn.Active
	end)
	fit()
	area.Activated:Connect(onClick)
	return area
end

function UIKit.button(props: { [string]: any }, text: string, onClick: () -> ()): (TextButton, TextLabel)
	local look, radius, tone = props.Skin, props.Radius, props.Tone
	props.Skin, props.Radius, props.Tone = false, nil, nil
	props.Text = ""
	props.AutoButtonColor = true
	local height = props.Size and props.Size.Y
	local btn = create("TextButton", props, { UIKit.corner(radius), UIKit.border(C.Ink, if height and height.Scale == 0 and height.Offset < 44 then 3 else KIT.Card.Edge), UIKit.lid() })
	local txt = UIKit.label({
		Size = UDim2.new(1, -12, 1 - M.Lip, -6),
		Position = UDim2.fromOffset(6, 3),
		Text = text,
		Font = UIKit.TitleFont,
		StrokeThickness = 2.5,
		ZIndex = props.ZIndex,
		Parent = btn,
	})
	UIKit.springy(btn)
	if look ~= false then
		Skin.Dress(btn, { Button = true, Tone = tone })
	end
	local lastInput: InputObject? = nil
	local function activate(event: InputObject?)
		if not btn.Active or not btn.Interactable or btn:GetAttribute("Busy") then
			return
		end
		if event and event == lastInput then
			return
		end
		lastInput = event
		task.defer(function()
			lastInput = nil
		end)
		onClick()
	end
	btn.Activated:Connect(activate)
	local area = UIKit.touchArea(btn, activate)
	if area then
		UIKit.springy(btn, area)
	end
	return btn, txt
end

-- O botão sem caixa: o desenho é o botão. A mola, o toque, o som e o foco do controle continuam
function UIKit.bare(props: { [string]: any }, text: string, onClick: () -> ()): (TextButton, TextLabel)
	props.Skin = false
	local btn, txt = UIKit.button(props, text, onClick)
	btn.AutoButtonColor = false
	btn.BackgroundTransparency = 1
	btn.Lid:Destroy();
	(btn:FindFirstChildOfClass("UIStroke") :: UIStroke).Enabled = false
	return btn, txt
end

-- o X de fechar: o quadrado vermelho de canto redondo. `props` = o lugar (e o tamanho; o normal é o Panel.CloseSize)
function UIKit.cross(props: { [string]: any }, onClose: () -> ()): TextButton
	local size = Config.UI.Panel.CloseSize
	props.Name, props.Size, props.Radius, props.Tone = props.Name or "CloseButton", props.Size or UDim2.fromOffset(size, size), KIT.Close.Radius, "Perigo"
	local btn, txt = UIKit.button(props, "X", onClose)
	txt.AnchorPoint, txt.Position, txt.Size = Vector2.new(0.5, 0.5), UDim2.fromScale(0.5, 0.5 - M.Lip / 2), UDim2.fromScale(1, KIT.Close.Text)
	btn:SetAttribute("PressSound", "") -- fechar já tem o som dele
	return btn
end

-- Ícone: imagem se houver ID ("rbxassetid://..."), senão um rótulo curto de texto (nada de emoji)
function UIKit.icon(props: { [string]: any }, imageId: string?, fallbackText: string): GuiObject
	if imageId and imageId ~= "" then
		props.StrokeThickness = nil -- propriedades de texto não existem no ImageLabel
		props.TextColor3 = nil
		props.BackgroundTransparency = 1
		props.Image = imageId
		props.ScaleType = Enum.ScaleType.Fit
		return create("ImageLabel", props)
	end
	props.Text = fallbackText
	return UIKit.label(props)
end

-- Botão de menu: ícone grande em cima, texto embaixo
function UIKit.iconButton(props: { [string]: any }, imageId: string?, iconText: string, text: string, onClick: () -> ()): (TextButton, TextLabel)
	local btn, txt = UIKit.button(props, "", onClick)
	txt.Size = UDim2.new(1, -8, 0.32, 0)
	txt.Position = UDim2.new(0, 4, 0.58, -2)
	txt.Text = text
	UIKit.icon({
		Name = "Icon",
		Size = UDim2.new(1, -8, 0.56, 0),
		Position = UDim2.fromOffset(4, 3),
		ZIndex = props.ZIndex,
		StrokeThickness = 0,
		Parent = btn,
	}, imageId, iconText)
	return btn, txt
end

-- Caixa de confirmação ("Tem certeza?") por cima de tudo: uma janelinha com a faixa da cor do sim. scaleWith = função que aplica a escala do celular.
function UIKit.confirm(parent: Instance, title: string, body: string, yesText: string, yesColor: Color3, onYes: () -> (), scaleWith: ((GuiObject) -> ())?)
	local Toy = require(script.Parent:WaitForChild("Toy")) :: any -- só na hora: é o Toy que usa este arquivo
	local A = KIT.Ask
	local host, above = parent, parent.Parent
	if parent:IsA("GuiObject") and above and above:IsA("GuiObject") then -- veio de uma janela: a pergunta cobre a tela toda, e some junto com a janela
		host, scaleWith = above, scaleWith or UIKit.autoScale
	end
	local old = host:FindFirstChild("ConfirmDialog")
	if old then
		old:Destroy()
	end
	local shade = create("TextButton", {
		Name = "ConfirmDialog",
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = C.Dark,
		BackgroundTransparency = 0.45,
		AutoButtonColor = false,
		Text = "",
		ZIndex = 40,
		Parent = host,
	})
	local box = create("Frame", {
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.fromOffset(A.W, A.H),
		Active = true, -- tocar dentro da caixa não fecha
		Skin = false,
		ZIndex = 41,
		Parent = shade,
	}, { UIKit.corner(Config.UI.Panel.Radius), UIKit.border(C.Ink, KIT.Edge) })
	if scaleWith then
		scaleWith(box)
	end
	local fit, plate = Toy.Build(box, "caixa", title, yesColor)
	local room = fit(A.W, A.H)
	local name = plate:FindFirstChild("Title") :: TextLabel
	name.Position, name.Size, name.TextXAlignment = UDim2.new(0, room.X, 0.5, 0), UDim2.new(1, -2 * room.X, 0, KIT.Title.Size), Enum.TextXAlignment.Center
	UIKit.label({
		Size = UDim2.fromOffset(room.W, room.H - A.Button - A.Gap),
		Position = UDim2.fromOffset(room.X, room.Y),
		Text = body,
		TextWrapped = true,
		StrokeThickness = 1.5,
		ZIndex = 3,
		Parent = box,
	})
	local function close()
		shade:Destroy()
	end
	UIKit.button({
		Position = UDim2.fromOffset(room.X, room.Y + room.H - A.Button),
		Size = UDim2.fromOffset((room.W - A.Gap) / 2, A.Button),
		BackgroundColor3 = C.Gray,
		ZIndex = 3,
		Parent = box,
	}, Locale.T("UI_CANCEL"), close)
	UIKit.button({
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.fromOffset(room.X + room.W, room.Y + room.H - A.Button),
		Size = UDim2.fromOffset((room.W - A.Gap) / 2, A.Button),
		BackgroundColor3 = yesColor,
		ZIndex = 3,
		Parent = box,
	}, yesText, function()
		close()
		onYes()
	end)
	shade.Activated:Connect(close)
	UIKit.popIn(box)
	-- controle de videogame: começa no CANCELAR (mais seguro)
	if UserInputService:GetLastInputType().Name:find("Gamepad") then
		local cancel = box:FindFirstChildOfClass("TextButton")
		if cancel then
			game:GetService("GuiService").SelectedObject = cancel
		end
	end
	return shade
end

-- Aparece crescendo (use ao abrir janela, cartão e aviso): passa um pouco do tamanho e assenta (Kit.Open). `wait` = segundos até começar; até lá ele
-- fica encolhido, sem aparecer
function UIKit.popIn(frame: GuiObject, wait: number?)
	local O, chain = KIT.Open, chainOf(frame)
	local grow = animateFactor(chain, "pop", O.Over, TweenInfo.new(O.Up, Enum.EasingStyle.Quad, Enum.EasingDirection.Out, 0, false, wait or 0), if wait then 0 else O.From)
	if grow then
		grow.Completed:Once(function(state)
			if state == Enum.PlaybackState.Completed and chain.tweens.pop == grow then
				animateFactor(chain, "pop", 1, TweenInfo.new(O.Down, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut))
			end
		end)
	end
end

-- os cartões entram em fila: um depois do outro, e do oitavo em diante todos juntos
function UIKit.queue(cards: { GuiObject }, wait: number?)
	for i, card in cards do
		UIKit.popIn(card, (wait or 0) + (math.min(i, KIT.Open.Row) - 1) * KIT.Open.Step)
	end
end

-- O contrário do popIn: encolhe em `time` s e apaga o objeto
function UIKit.popOut(object: GuiObject, time: number)
	if UIKit.lessMotion() then
		object:Destroy()
		return
	end
	animateFactor(chainOf(object), "pop", 0, TweenInfo.new(time, Enum.EasingStyle.Quad, Enum.EasingDirection.In))
	task.delay(time, function()
		object:Destroy()
	end)
end

-- Número que conta de `from` até `to` em `seconds` s; paint(n) escreve o texto. Chamar de novo no mesmo rótulo recomeça daí.
function UIKit.countTo(label: TextLabel, from: number, to: number, seconds: number, paint: (number) -> ())
	local old = label:FindFirstChild("Counter")
	if old then
		old:Destroy()
	end
	if from == to or UIKit.lessMotion() then
		paint(to)
		return
	end
	local alpha = create("NumberValue", { Name = "Counter", Parent = label })
	paint(from)
	alpha.Changed:Connect(function(value: number)
		paint(Rules.Count(from, to, value))
	end)
	TweenService:Create(alpha, TweenInfo.new(seconds, Enum.EasingStyle.Linear), { Value = 1 }):Play()
end

-- Pulinho rápido (ex.: dinheiro aumentou): fator "pulse", junto com a mola e a escala da tela
function UIKit.pulse(object: GuiObject, amount: number?)
	animateFactor(chainOf(object), "pulse", 1, TweenInfo.new(0.3, Enum.EasingStyle.Back, Enum.EasingDirection.Out), 1 + (amount or 0.12))
end

-- Tremidinha (ex.: erro, sem dinheiro): vai e volta 4 vezes. Duas seguidas partem do mesmo lugar; depois que parou, o lugar é onde ele estiver (a tela
-- pode ter virado)
local SHAKE = TweenInfo.new(0.05, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, 3, true)
local SHAKE_TIME = 0.45 -- (s) as quatro idas e voltas, com folga

function UIKit.shake(object: GuiObject)
	if UIKit.lessMotion() then
		return
	end
	local clock = os.clock()
	local home = object:GetAttribute("ShakeHome")
	if typeof(home) ~= "UDim2" or clock > (tonumber(object:GetAttribute("ShakeTill")) or 0) then
		home = object.Position
		object:SetAttribute("ShakeHome", home)
	end
	object:SetAttribute("ShakeTill", clock + SHAKE_TIME)
	object.Position = home :: UDim2
	TweenService:Create(object, SHAKE, { Position = (home :: UDim2) + UDim2.fromOffset(7, 0) }):Play()
end

-- o letreiro de quadrinho (as festas): a palavra em cima do estouro do kit, meio torta. Devolve o quadro e a função que o apaga em t segundos
function UIKit.burst(parent: Instance, name: string, text: string, size: number, y: number): (Frame, (number) -> ())
	local holder = create("Frame", {
		Name = name, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, y), Size = UDim2.fromOffset(size * 6, size), BackgroundTransparency = 1, Parent = parent,
	})
	local image = AssetIds.kit_estouro
	local star = if image
		then create("ImageLabel", {
			Name = "Burst", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromOffset(size * 6, size * 3.3), BackgroundTransparency = 1,
			Image = image, ScaleType = Enum.ScaleType.Fit, Rotation = 2, ZIndex = 0, Parent = holder,
		})
		else nil
	local label = UIKit.label({
		Name = "Text", Size = UDim2.fromScale(1, 1), Text = text, Font = UIKit.TitleFont, TextColor3 = C.White, StrokeThickness = 5, Rotation = -4, Parent = holder,
	})
	UIKit.autoScale(holder)
	UIKit.popIn(holder)
	return holder, function(seconds: number)
		local info = TweenInfo.new(seconds, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
		TweenService:Create(label, info, { TextTransparency = 1 }):Play()
		TweenService:Create(label:FindFirstChildOfClass("UIStroke") :: UIStroke, info, { Transparency = 1 }):Play()
		if star then
			TweenService:Create(star, info, { ImageTransparency = 1 }):Play()
		end
	end
end

-- a faixa de aviso calma, no meio, à altura y da tela: o desenho (o nome dele no AssetIds), a letra miúda em cima do nome e, na direita, o valor em verde. Entra subindo um pouco e
-- fica parada. Devolve o quadro e a função que o apaga em t segundos
function UIKit.strip(parent: Instance, name: string, y: number, o: { Icon: string?, Small: string?, Text: string, Value: string?, In: number?, Rise: number? }): (Frame, (number) -> ())
	local S = KIT.Strip
	local function wide(text: string, size: number): number
		return math.ceil(TextService:GetTextSize(text, size, UIKit.Font, Vector2.new(4000, 200)).X) + 2
	end
	local left = S.Pad + (if o.Icon and AssetIds[o.Icon] then S.Icon + S.Gap else 0)
	local middle = math.max(wide(o.Text, S.Text), if o.Small then wide(o.Small, S.Small) else 0)
	local value = if o.Value then S.Gap * 2 + wide(o.Value, S.Text) else 0
	local frame = create("Frame", {
		Name = name, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, y), Size = UDim2.fromOffset(left + middle + value + S.Pad, S.H),
		BackgroundColor3 = C.Ink, BackgroundTransparency = 1, Skin = false, Parent = parent,
	}, { create("UICorner", { CornerRadius = UDim.new(0, S.Radius) }) })
	local function line(key: string, text: string, size: number, x: number, w: number, top: number, color: Color3): TextLabel
		return create("TextLabel", {
			Name = key, Position = UDim2.fromOffset(x, top), Size = UDim2.fromOffset(w, size + 4), BackgroundTransparency = 1, Font = UIKit.Font, TextSize = size, Text = text,
			TextColor3 = color, TextTransparency = 1, TextXAlignment = Enum.TextXAlignment.Left, Parent = frame,
		})
	end
	local top = if o.Small then (S.H - S.Small - S.Text - 6) / 2 else (S.H - S.Text - 4) / 2
	local texts = { line("Text", o.Text, S.Text, left, middle, if o.Small then top + S.Small + 2 else top, C.White) }
	if o.Small then
		table.insert(texts, line("Small", o.Small, S.Small, left, middle, top, C.TextSoft))
	end
	if o.Value then
		table.insert(texts, line("Value", o.Value, S.Text, left + middle + S.Gap * 2, value - S.Gap * 2, (S.H - S.Text - 4) / 2, C.Green))
	end
	local icon = if o.Icon and AssetIds[o.Icon]
		then create("ImageLabel", {
			Name = "Icon", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, S.Pad, 0.5, 0), Size = UDim2.fromOffset(S.Icon, S.Icon), BackgroundTransparency = 1,
			Image = AssetIds[o.Icon], ScaleType = Enum.ScaleType.Fit, ImageTransparency = 1, Parent = frame,
		})
		else nil
	local camera = workspace.CurrentCamera
	UIKit.autoScale(frame, if camera and math.min(camera.ViewportSize.X, camera.ViewportSize.Y) < S.Below then S.Phone else 1) -- (no celular a escala da tela deixaria a letra miúda demais)
	local function show(on: boolean, seconds: number)
		local info = TweenInfo.new(seconds, Enum.EasingStyle.Quad, if on then Enum.EasingDirection.Out else Enum.EasingDirection.In)
		TweenService:Create(frame, info, { BackgroundTransparency = if on then S.Alpha else 1 }):Play()
		for _, text in texts do
			TweenService:Create(text, info, { TextTransparency = if on then 0 else 1 }):Play()
		end
		if icon then
			TweenService:Create(icon, info, { ImageTransparency = if on then 0 else 1 }):Play()
		end
	end
	local time = o.In or 0.18
	show(true, time)
	if o.Rise and not UIKit.lessMotion() then
		local home = frame.Position
		frame.Position = home + UDim2.fromOffset(0, o.Rise)
		TweenService:Create(frame, TweenInfo.new(time, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Position = home }):Play()
	end
	return frame, function(seconds: number)
		show(false, seconds)
	end
end

UIKit.fade = Skin.Fade -- a transparência do fundo de um botão ou cartão, com ou sem o kit
UIKit.fadeOut = Skin.FadeOut
UIKit.deep = Skin.Deep -- a mesma cor, mais escura: sombra e retícula
UIKit.dress = Skin.Dress -- veste um objeto que nasceu com Skin = false
Skin.Start()

return UIKit
