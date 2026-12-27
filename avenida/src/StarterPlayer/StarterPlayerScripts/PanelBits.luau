--[[
	PanelBits (ModuleScript em StarterPlayer > StarterPlayerScripts)
	O que as janelas do dia a dia dividem e o kit (Toy, UIKit, Skin) não tem: texto medido, linha com desenho, etiqueta e o certo. As medidas são em
	pixels de referência (o UIScale do painel cuida do resto).
	  Bits.Small                                     a menor letra: no celular deitado (escala 0,55) menos que isto passa de 12 px para baixo
	  Bits.Icon(nome, reserva)                       o desenho novo (mi_<nome>) ou, enquanto ele não tem número, o que o jogo já tem
	  Bits.Wide(texto, letra, fonte?)                a largura dele
	  Bits.Text(pai, nome, texto, letra, caixa, props)  texto de até `letra` dentro de { x, y, largura, altura }, claro com contorno. Lines = quantas linhas
	  Bits.Line(pai, nome, desenho?, texto, letra, x, y, z, cor?)  um desenho e um texto do lado, sem caixa, com o meio em y; devolve a largura e o rótulo
	  Bits.Tag(pai, nome, texto, tom, centro, altura, z, torto?)   a etiqueta que abraça o texto; devolve ela e o rótulo (TagText)
	  Bits.Check(pai, centro, lado, z)               a bolinha verde com o certo: o que já foi
	  Bits.Head(janela, desenho)                     troca o desenho do cabeçalho
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextService = game:GetService("TextService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local Bits = {}

Bits.Small = 22

local C = UI.Colors
local WHITE, MIDDLE = Color3.new(1, 1, 1), Vector2.new(0.5, 0.5)

function Bits.Icon(name: string, spare: string): string
	return if (AssetIds["mi_" .. name] or "") ~= "" then "mi_" .. name else spare
end

function Bits.Wide(text: string, size: number, font: Enum.Font?): number
	return TextService:GetTextSize(text, size, font or UI.TitleFont, Vector2.new(4000, 400)).X
end

-- a altura do rótulo é a das linhas dele: a letra acompanha a escala da tela e nunca passa de `size`
function Bits.Text(parent: Instance, name: string, text: string, size: number, box: { number }, props: { [string]: any }?): TextLabel
	local p: { [string]: any } = props or {}
	local tall = math.min(box[4], size * (p.Lines or 1))
	local y = if p.TextYAlignment == Enum.TextYAlignment.Top then box[2] elseif p.TextYAlignment == Enum.TextYAlignment.Bottom then box[2] + box[4] - tall else box[2] + (box[4] - tall) / 2
	p.Lines = nil
	p.Name, p.Text, p.Parent, p.Position, p.Size = name, text, parent, UDim2.fromOffset(box[1], y), UDim2.fromOffset(box[3], tall)
	p.Font, p.TextColor3 = p.Font or UI.TitleFont, p.TextColor3 or C.White
	p.StrokeThickness, p.TextXAlignment, p.ZIndex = p.StrokeThickness or 3, p.TextXAlignment or Enum.TextXAlignment.Left, p.ZIndex or 3
	return UI.label(p)
end

function Bits.Line(parent: Instance, name: string, image: string?, text: string, size: number, x: number, y: number, z: number, color: Color3?): (number, TextLabel)
	local side = math.floor(size * 1.5)
	local from = x
	if image then
		Toy.Image(parent, name .. "Icon", image, { AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(side, side), ScaleType = Enum.ScaleType.Fit, ZIndex = z })
		from += side + 6
	end
	local wide = Bits.Wide(text, size) + 8
	local label = Bits.Text(parent, name, text, size, { from, y - size / 2, wide, size }, { TextColor3 = color, ZIndex = z })
	return from + wide - x, label
end

function Bits.Tag(parent: Instance, name: string, text: string, tone: string | Color3, center: UDim2, height: number, z: number, tilt: number?): (Frame, TextLabel)
	local letters = math.floor(height * 0.66)
	local tag = Toy.Card(parent, { Name = name, AnchorPoint = MIDDLE, Position = center, Size = UDim2.fromOffset(Bits.Wide(text, letters) + height * 0.8, height), Rotation = tilt or 0, Radius = math.floor(height * 0.28), Edge = 3, ZIndex = z }, tone)
	return tag, UI.label({ Name = "TagText", AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.46), Size = UDim2.new(1, -height * 0.4, 0, letters), Text = text, Font = UI.TitleFont, StrokeThickness = 2.5, ZIndex = 3, Parent = tag })
end

function Bits.Check(parent: Instance, center: UDim2, side: number, z: number): Frame
	local ball = Toy.Card(parent, { Name = "Check", AnchorPoint = MIDDLE, Position = center, Size = UDim2.fromOffset(side, side), Radius = math.floor(side / 2), Edge = math.max(3, math.floor(side * 0.07)), ZIndex = z }, "Dinheiro")
	for i, leg in { { 0.36, 0.55, 0.3, 45 }, { 0.58, 0.46, 0.52, -48 } } do -- as duas perninhas do certo
		UI.create("Frame", {
			Name = "Leg" .. i, AnchorPoint = MIDDLE, Position = UDim2.fromScale(leg[1], leg[2]), Size = UDim2.fromScale(leg[3], 0.15), Rotation = leg[4], BackgroundColor3 = WHITE, BorderSizePixel = 0, Skin = false, ZIndex = 2, Parent = ball,
		}, { UI.corner(99) })
	end
	return ball
end

function Bits.Head(open: any, image: string)
	local icon = open.Panel:FindFirstChild("Icon")
	if icon and (AssetIds[image] or "") ~= "" then
		icon.Image = AssetIds[image]
	end
end

return Bits
