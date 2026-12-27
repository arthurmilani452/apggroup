--[[
	PanelBits (ModuleScript em StarterPlayer > StarterPlayerScripts)
	As peças que as janelas do dia a dia dividem (Golpes, Missões, Quadrilha, Cartão, Amigos, Danças, Ferro-Velho, Guardas, Malas, Máquina, Ficha):
	cartões vivos em degradê, no corpo azul-noite da janela. Medidas em pixels de referência (o UIScale do painel cuida do resto): no celular
	deitado a escala é 0,55, então letra menor que Bits.Small não se lê.
	  Bits.Card(pai, nome, tinta, props, toque?)     um cartão: degradê, contorno grosso, luz em cima e a beirada embaixo. Com `toque` ele é um botão
	  Bits.Paint(cartão, tinta)                      troca a cor dele. tinta = um nome de Bits.Tints ou duas cores { "#clara", "#escura" }
	  Bits.Button(pai, nome, jeito, texto, props, toque)  o botão; devolve ele e o rótulo. jeito = "take" (pegar, comprar), "go" (seguir), "stop" (parar),
	                                                 "gold" (o que está valendo) ou "off" (não dá agora: ainda responde, para dizer o motivo)
	  Bits.Style(botão, rótulo, jeito, texto)        troca o jeito e o texto. Bits.Wear(quadro, jeito): só a cor, de um botão desenhado
	  Bits.Icon(nome, reserva)                       o desenho novo (mi_<nome>) ou, enquanto ele não tem número, o que o jogo já tem
	  Bits.Text(pai, nome, texto, letra, caixa, props)  texto de até `letra` px dentro de { x, y, largura, altura }, claro com contorno
	  Bits.Bar(pai, nome, props, tinta?)             a barra que enche: devolve o quadro e set(0..1, texto?)
	  Bits.Badge(pai, texto, lado?)                  a bolinha vermelha do que está esperando
	  Bits.Check(pai, centro, lado, z)               a bolinha verde com o certo (o que já foi)
	  Bits.Tag(pai, nome, texto, tinta, centro, altura, z, torto?)  a etiqueta: abraça o texto
	  Bits.Line(pai, nome, desenho, texto, letra, x, y, z, cor?)    um desenho e um texto do lado, sem caixa; devolve a largura e o rótulo
	  Bits.Queue(cartões)                            eles entram em fila (os oito primeiros)
	  Bits.Head(janela, texto, desenho?)             troca o título e o desenho do cabeçalho
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextService = game:GetService("TextService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local UI = require(script.Parent:WaitForChild("UIKit"))

local Bits = {}

Bits.Small = 22 -- a menor letra: 12 px de verdade no celular deitado

local C = UI.Colors
local LIP = 6 -- a beirada de baixo do cartão
local QUEUE, STEP = 8, 0.03
local CENTER, LEFT = Enum.TextXAlignment.Center, Enum.TextXAlignment.Left
local WHITE = Color3.new(1, 1, 1)

export type Tint = string | { string }

function Bits.Icon(name: string, spare: string): string
	return if (AssetIds["mi_" .. name] or "") ~= "" then "mi_" .. name else spare
end

-- clara em cima, escura embaixo
local TINTS: { [string]: { string } } = {
	common = { "#8FA3C8", "#5C6E98" }, rare = { "#4FB4FF", "#1F6FE0" }, epic = { "#C27BFF", "#7B34E0" }, legend = { "#FFD84A", "#FF9A1F" },
	money = { "#6BF08B", "#1FB457" }, event = { "#FF7BB8", "#E03682" }, night = { "#3B4785", "#272F5E" }, danger = { "#FF6A7C", "#E11D3C" }, off = { "#8B95B8", "#636D90" },
	orange = { "#FFB347", "#F2701D" }, teal = { "#4FE3D0", "#129A94" },
}
Bits.Tints = TINTS
local LOOKS: { [string]: { string } } = { take = TINTS.money, go = TINTS.rare, stop = TINTS.danger, gold = TINTS.legend, off = TINTS.off }

local function pair(tint: Tint): (Color3, Color3)
	local two = if type(tint) == "table" then tint else TINTS[tint] or TINTS.night
	return Color3.fromHex(two[1]), Color3.fromHex(two[2])
end

-- a cor da beirada: a de baixo, mais funda
local function deep(color: Color3): Color3
	local h, s, v = color:ToHSV()
	return Color3.fromHSV(h, math.min(1, s * 1.08), v * 0.62)
end

local function down(light: Color3, dark: Color3): UIGradient
	return UI.create("UIGradient", { Name = "Tint", Color = ColorSequence.new(light, dark), Rotation = 90 })
end

---------------------------------------------------------------------
-- O cartão
---------------------------------------------------------------------
function Bits.Card(parent: Instance, name: string, tint: Tint, props: { [string]: any }, onTap: (() -> ())?): any
	local radius, edge = props.Radius or 14, props.Edge or 4
	props.Edge, props.Radius = nil, nil
	local light, dark = pair(tint)
	props.Name, props.Parent, props.BackgroundColor3, props.BorderSizePixel, props.Skin = name, parent, deep(dark), 0, false
	local card: any
	if onTap then
		props.Radius = radius
		card = UI.button(props, "", onTap)
		card.AutoButtonColor = false
		card.Lid:Destroy();
		(card:FindFirstChildOfClass("UIStroke") :: UIStroke).Thickness = edge
	else
		card = UI.create("Frame", props, { UI.corner(radius), UI.border(C.Ink, edge) })
	end
	local face = UI.create("Frame", { Name = "Skin", Size = UDim2.new(1, 0, 1, -LIP), BackgroundColor3 = WHITE, BorderSizePixel = 0, Skin = false, ZIndex = 0, Parent = card }, { UI.corner(radius), down(light, dark) })
	UI.create("Frame", { Name = "Light", Position = UDim2.fromOffset(4, 4), Size = UDim2.new(1, -8, 0.4, 0), BackgroundColor3 = WHITE, BorderSizePixel = 0, Skin = false, ZIndex = 0, Parent = face }, {
		UI.corner(math.max(4, radius - 4)), UI.create("UIGradient", { Transparency = NumberSequence.new(0.78, 0.95), Rotation = 90 }),
	})
	return card
end

function Bits.Paint(card: any, tint: Tint)
	local light, dark = pair(tint)
	card.BackgroundColor3 = deep(dark)
	card.Skin.Tint.Color = ColorSequence.new(light, dark)
end

---------------------------------------------------------------------
-- O botão: o do UIKit (mola, som, toque e controle), com o degradê e a beirada de brinquedo
---------------------------------------------------------------------
-- veste o que nasceu com a beirada do kit (UI.lid): o botão, ou o botão desenhado no pé de um cartão que já é botão
function Bits.Wear(object: any, look: string)
	local light, dark = pair(LOOKS[look] or LOOKS.off)
	local foot = deep(dark)
	object.BackgroundColor3 = WHITE
	object.Lid.Color = ColorSequence.new({
		ColorSequenceKeypoint.new(0, light), ColorSequenceKeypoint.new(0.88, dark), ColorSequenceKeypoint.new(0.885, foot), ColorSequenceKeypoint.new(1, foot),
	})
end

function Bits.Style(button: TextButton, label: TextLabel, look: string, text: string)
	Bits.Wear(button, look)
	button:SetAttribute("State", if look == "off" then "gray" else nil)
	button:SetAttribute("ActionText", text)
	if label.Text ~= text and not button:GetAttribute("Busy") then
		label.Text = text
	end
end

function Bits.Button(parent: Instance, name: string, look: string, text: string, props: { [string]: any }, onTap: () -> ()): (TextButton, TextLabel)
	local size = props.TextSize
	props.Name, props.Parent, props.BackgroundColor3, props.Skin, props.Radius, props.TextSize = name, parent, WHITE, false, props.Radius or 14, nil
	local button, label = UI.button(props, text, onTap)
	button.AutoButtonColor = false;
	(button:FindFirstChildOfClass("UIStroke") :: UIStroke).Thickness = 4
	label.AnchorPoint, label.Position = Vector2.new(0.5, 0.5), UDim2.fromScale(0.5, 0.46)
	label.Size = if size then UDim2.new(1, -16, 0, size) else UDim2.new(1, -16, 0.56, 0)
	Bits.Style(button, label, look, text)
	return button, label
end

---------------------------------------------------------------------
-- Texto
---------------------------------------------------------------------
-- a altura do rótulo é a das linhas dele: a letra acompanha a escala da tela e nunca passa de `size`. Lines = quantas linhas cabem (1)
function Bits.Text(parent: Instance, name: string, text: string, size: number, box: { number }, props: { [string]: any }?): TextLabel
	local p: { [string]: any } = props or {}
	local tall = math.min(box[4], size * (p.Lines or 1))
	local y = if p.TextYAlignment == Enum.TextYAlignment.Top then box[2] elseif p.TextYAlignment == Enum.TextYAlignment.Bottom then box[2] + box[4] - tall else box[2] + (box[4] - tall) / 2
	p.Lines = nil
	p.Name, p.Text, p.Parent, p.Position, p.Size = name, text, parent, UDim2.fromOffset(box[1], y), UDim2.fromOffset(box[3], tall)
	p.Font, p.TextColor3 = p.Font or UI.TitleFont, p.TextColor3 or C.White
	p.StrokeThickness, p.TextXAlignment, p.ZIndex = p.StrokeThickness or 3, p.TextXAlignment or LEFT, p.ZIndex or 3
	return UI.label(p)
end

function Bits.Wide(text: string, size: number, font: Enum.Font?): number
	return TextService:GetTextSize(text, size, font or UI.TitleFont, Vector2.new(4000, 400)).X
end

function Bits.Tag(parent: Instance, name: string, text: string, tint: Tint, center: UDim2, height: number, z: number, tilt: number?): (Frame, TextLabel)
	local light, dark = pair(tint)
	local letters = math.floor(height * 0.66)
	local tag = UI.create("Frame", {
		Name = name, AnchorPoint = Vector2.new(0.5, 0.5), Position = center, Size = UDim2.fromOffset(Bits.Wide(text, letters) + height * 0.8, height), Rotation = tilt or 0, BackgroundColor3 = WHITE, BorderSizePixel = 0, Skin = false, ZIndex = z, Parent = parent,
	}, { UI.corner(height * 0.28), UI.border(C.Ink, 3), down(light, dark) })
	local label = UI.label({ Name = "TagText", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, -height * 0.4, 0, letters), Text = text, Font = UI.TitleFont, StrokeThickness = 2.5, ZIndex = z, Parent = tag })
	return tag, label
end

-- (o meio da linha fica em `y`)
function Bits.Line(parent: Instance, name: string, image: string?, text: string, size: number, x: number, y: number, z: number, color: Color3?): (number, TextLabel)
	local side = math.floor(size * 1.5)
	local from = x
	if image then
		UI.create("ImageLabel", { Name = name .. "Icon", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(side, side), BackgroundTransparency = 1, Image = AssetIds[image] or "", ScaleType = Enum.ScaleType.Fit, ZIndex = z, Parent = parent })
		from += side + 6
	end
	local wide = Bits.Wide(text, size) + 8
	local label = Bits.Text(parent, name, text, size, { from, y - size / 2, wide, size }, { TextColor3 = color, ZIndex = z })
	return from + wide - x, label
end

---------------------------------------------------------------------
-- A barra que enche: as listras inclinadas são o próprio degradê (um quadro só)
---------------------------------------------------------------------
local function stripes(light: Color3, dark: Color3, wide: number): ColorSequence
	local bands = math.clamp(math.floor(wide / 17 + 0.5), 2, 10)
	local keys = {}
	for i = 0, bands - 1 do
		local color = if i % 2 == 0 then light else light:Lerp(dark, 0.55)
		table.insert(keys, ColorSequenceKeypoint.new(if i == 0 then 0 else i / bands + 0.001, color))
		table.insert(keys, ColorSequenceKeypoint.new((i + 1) / bands, color))
	end
	return ColorSequence.new(keys)
end

function Bits.Bar(parent: Instance, name: string, props: { [string]: any }, tint: Tint?): (Frame, (number, string?) -> ())
	local light, dark = pair(tint or "money")
	props.Name, props.Parent, props.BackgroundColor3, props.BorderSizePixel, props.Skin = name, parent, Color3.fromHex("#0A0D1E"), 0, false
	local wide, tall = props.Size.X.Offset, props.Size.Y.Offset
	local tube = UI.create("Frame", props, { UI.corner(99), UI.border(C.Ink, 3) })
	local grade = UI.create("UIGradient", { Name = "Stripes", Rotation = 18 })
	local fill = UI.create("Frame", { Name = "Fill", Position = UDim2.fromOffset(3, 3), Size = UDim2.fromOffset(0, tall - 6), BackgroundColor3 = WHITE, BorderSizePixel = 0, Skin = false, ZIndex = 1, Visible = false, Parent = tube }, { UI.corner(99), grade })
	local text = UI.label({ Name = "Count", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, -20, 0, math.max(math.min(tall, Bits.Small), tall * 0.76)), Text = "", Font = UI.TitleFont, StrokeThickness = 3, ZIndex = 3, Parent = tube })
	return tube, function(part: number, words: string?)
		local long = math.clamp(part, 0, 1) * (wide - 6)
		fill.Visible = part > 0
		fill.Size = UDim2.fromOffset(math.max(tall - 6, long), tall - 6)
		grade.Color = stripes(light, dark, math.max(tall, long))
		if words then
			text.Text = words
		end
	end
end

---------------------------------------------------------------------
-- O selo e o certo
---------------------------------------------------------------------
function Bits.Badge(parent: Instance, text: string, side: number?): Frame
	local size = side or 38
	local badge = UI.create("Frame", {
		Name = "Badge", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(1, -4, 0, 4), Size = UDim2.fromOffset(size, size), BackgroundColor3 = C.Danger, BorderSizePixel = 0, Skin = false, ZIndex = 9, Parent = parent,
	}, { UI.corner(99), UI.border(C.Ink, 3) })
	UI.label({ Name = "Text", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.86, 0.7), Font = UI.TitleFont, Text = text, StrokeThickness = 0, ZIndex = 10, Parent = badge })
	UI.popIn(badge)
	return badge
end

function Bits.Check(parent: Instance, center: UDim2, side: number, z: number): Frame
	local ball = UI.create("Frame", {
		Name = "Check", AnchorPoint = Vector2.new(0.5, 0.5), Position = center, Size = UDim2.fromOffset(side, side), BackgroundColor3 = WHITE, BorderSizePixel = 0, Skin = false, ZIndex = z, Parent = parent,
	}, { UI.corner(999), UI.border(C.Ink, math.max(3, side * 0.06)), down(pair("money")) })
	for i, leg in { { 0.36, 0.57, 0.3, 45 }, { 0.58, 0.48, 0.52, -48 } } do -- as duas perninhas do certo
		UI.create("Frame", {
			Name = "Leg" .. i, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(leg[1], leg[2]), Size = UDim2.fromScale(leg[3], 0.15), Rotation = leg[4], BackgroundColor3 = WHITE, BorderSizePixel = 0, Skin = false, ZIndex = 2, Parent = ball,
		}, { UI.corner(99) })
	end
	return ball
end

---------------------------------------------------------------------
-- O jeito de entrar e o cabeçalho
---------------------------------------------------------------------
function Bits.Queue(cards: { GuiObject })
	if UI.lessMotion() then
		return
	end
	for i, card in cards do
		if i > QUEUE then
			break
		end
		card.Visible = false
		task.delay((i - 1) * STEP, function()
			if card.Parent then
				card.Visible = true
				UI.popIn(card)
			end
		end)
	end
end

function Bits.Head(open: any, text: string, image: string?)
	local plate = open.Panel:FindFirstChild("TitlePlate")
	local title = plate and plate:FindFirstChild("Title")
	if title then
		title.Text = text
	end
	local icon = open.Panel:FindFirstChild("HeadIcon")
	if icon and image then
		icon.Image = AssetIds[image] or ""
	end
end

Bits.Center = CENTER

return Bits
