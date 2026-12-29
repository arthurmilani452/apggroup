--[[
	Toy (ModuleScript em StarterPlayer > StarterPlayerScripts)
	As peças das telas no estilo "Calçadão" (Config.UI.Kit): janela escura com uma faixa de cor viva no alto, as ondas do calçadão e uma luz inclinada por
	cima, o desenho saindo torto da faixa, letra gordinha e cartões em degradê com beirada de brinquedo. Tudo é Frame, UICorner, UIStroke e UIGradient:
	a tela fica pronta também sem as imagens.
	  Toy.Build(painel, tema, título, cor?, desenho?)   o corpo da janela; devolve fit(w, h) -> { X, Y, W, H } do miolo, a placa do título, a faixa e o desenho
	  Toy.Card(pai, props, tom, ao tocar?)              o cartão; tom = nome do Kit.Tones ("Raro"...) ou uma cor. Com função, é um botão que afunda
	  Toy.Rays(cartão, força?), Toy.Dots(cartão, altura, força?)   os raios atrás da figura e a retícula de bolinhas do pé
	  Toy.Title(pai, texto, props)                      letra de título: creme em cima, dourada embaixo
	  Toy.Sign(pai, texto, cor, centro, altura)         a plaquinha da cor pedida com letra creme; devolve a placa e o rótulo
	  Toy.Tube(pai, props, cor, texto?)                 a barra que enche; devolve o quadro, fill(0..1, cor?, segundos?) e o rótulo do meio
	  Toy.Badge(pai, lugar, tamanho?)                   o selo vermelho; devolve o quadro e show(número, "!" ou nil)
	  Toy.Coins(de onde, quantas?)                      as moedas que voam até o dinheiro da pessoa
	  Toy.Plate(quadro, cor, escala?)                   a plaquinha de papel com aro de cor, para texto escuro (avisos, rota, tutorial); devolve quem troca a cor
	  Toy.Slice(pai, nome, peça, props, escala, cor)    uma peça de imagem cortada em nove em volta do retângulo props.Position/Size
	  Toy.Image(pai, nome, imagem, props)               uma imagem inteira
	  Toy.Photo(lugar)                                  o nome da foto de um lugar (Toy.Image), com o letreiro no idioma da pessoa
	  Toy.Shadow(objeto, transparência, queda)          a sombra macia de um objeto pendurado
	  Toy.Bar(pai, props, cor, anel, setas?)            a barra grande da tela do jogo: capa, anel de cor, geleia e vidro; devolve o quadro, a
	                                                    função fill(0..1, cor?, segundos?) e as setas que correm dentro dela (ou nil)
	Os tamanhos são em pixels de referência (o UIScale do painel cuida do resto).
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextService = game:GetService("TextService")
local TweenService = game:GetService("TweenService")
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))

local Skin = require(script.Parent:WaitForChild("Skin"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local C = UI.Colors
local K = Config.UI.Kit
local INK, WHITE = Color3.fromHex(K.Ink), Color3.new(1, 1, 1)
local MIDDLE = Vector2.new(0.5, 0.5)
local Toy = {}

-- as contas do art/telas3d/pecas.py (test_kit.py confere): a imagem, a borda que não estica, o contorno em volta e os pixels por pixel da tela
local PIECES: { [string]: any } = {
	parede = { W = 318, H = 318, Edge = { 84, 69, 84, 69 }, Over = 6, Px = 1.5 },
	vitrine = { W = 468, H = 468, Edge = { 129, 69, 129, 174 }, Over = 6, Px = 1.5 },
	moldura = { W = 474, H = 474, Edge = { 147, 147, 147, 147 }, Over = 8, Px = 1.5 },
	placa = { W = 424, H = 216, Edge = { 124, 92, 124, 92 }, Over = 6, Px = 2 },
	placa_aro = { W = 424, H = 216, Edge = { 124, 92, 124, 92 }, Over = 6, Px = 2 },
	rua = { W = 464, H = 204, Edge = { 108, 88, 108, 88 }, Over = 6, Px = 2 },
	tubo = { W = 260, H = 100, Edge = { 58, 48, 58, 48 }, Over = 5, Px = 2 },
	cheio = { W = 120, H = 40, Edge = { 24, 18, 24, 18 }, Over = 0, Px = 2 },
	barra = { W = 304, H = 128, Edge = { 72, 62, 72, 62 }, Over = 6, Px = 2 },
	barra_aro = { W = 304, H = 128, Edge = { 72, 62, 72, 62 }, Over = 6, Px = 2 },
	barra_vidro = { W = 304, H = 128, Edge = { 72, 62, 72, 62 }, Over = 6, Px = 2 },
	geleia = { W = 120, H = 58, Edge = { 30, 28, 30, 28 }, Over = 0, Px = 2 },
	etiqueta = { W = 280, H = 112, Edge = { 96, 48, 48, 48 }, Over = 4, Px = 2 },
	cartela = { W = 363, H = 510, Edge = { 98, 98, 98, 98 }, Over = 5, Px = 1.5 },
	sombra = { W = 144, H = 144, Edge = { 72, 72, 72, 72 }, Over = 0, Px = 2 },
	nicho = { W = 332, H = 392, Edge = { 130, 138, 130, 110 }, Over = 3, Px = 2 },
	nicho_ouro = { W = 332, H = 392, Edge = { 130, 138, 130, 110 }, Over = 3, Px = 2 },
}
Toy.Pieces = PIECES
local TINGED = { moldura = true, placa_aro = true, cartela = true, barra_aro = true, geleia = true } -- as que o jogo pinta por inteiro

function Toy.Image(parent: Instance, name: string, image: string, props: { [string]: any }): ImageLabel
	props.Name, props.Image, props.BackgroundTransparency, props.Parent = name, AssetIds[image] or "", 1, parent
	return UI.create("ImageLabel", props)
end

-- a foto de um lugar mostra o letreiro dele: quem lê em inglês vê a toy_foto_<lugar>_en. O lugar que mudou de cara ganha uma foto nova, com um 2 no nome
-- (toy_foto_<lugar>2 e 2_en). Enquanto uma não tem ID, vale a de antes
function Toy.Photo(place: string): string
	local name = "toy_foto_" .. string.lower(place)
	for _, ending in if Locale.Language() == "en" then { "2_en", "_en", "2" } else { "2" } do
		if (AssetIds[name .. ending] or "") ~= "" then
			return name .. ending
		end
	end
	local drawing = "loja_" .. string.lower(place)
	if not AssetIds[name] and AssetIds[drawing] then -- loja que ainda não tem foto: o desenho dela e, sem ele, o de loja
		return if AssetIds[drawing] ~= "" then drawing else "loja"
	end
	return name
end

function Toy.Slice(parent: Instance, name: string, piece: string, props: { [string]: any }, scale: number?, tint: Color3?): ImageLabel
	local p = PIECES[piece]
	local s = scale or 1
	local over = p.Over * s
	local at, size = props.Position or UDim2.new(), props.Size or UDim2.fromScale(1, 1)
	props.Position, props.Size = at - UDim2.fromOffset(over, over), size + UDim2.fromOffset(2 * over, 2 * over)
	props.ScaleType = Enum.ScaleType.Slice
	props.SliceCenter = Rect.new(p.Edge[1], p.Edge[2], p.W - p.Edge[3], p.H - p.Edge[4])
	props.SliceScale = s / p.Px
	props.ImageColor3 = if tint and TINGED[piece] then Skin.Tint(tint) else tint or C.White
	return Toy.Image(parent, name, "toy_" .. piece, props)
end

-- a sombra macia embaixo do que está pendurado: `drop` pixels mais para baixo que o objeto
function Toy.Shadow(parent: GuiObject, transparency: number, drop: number, inset: number?): ImageLabel
	local out = 11 - (inset or 0)
	return Toy.Slice(parent, "Shadow", "sombra", {
		Position = UDim2.fromOffset(-out, drop - out), Size = UDim2.new(1, 2 * out, 1, 2 * out), ImageTransparency = transparency, ZIndex = 0,
	}, 1)
end

local function down(top: Color3, bottom: Color3): UIGradient
	return UI.create("UIGradient", { Color = ColorSequence.new(top, bottom), Rotation = 90 })
end

-- o primeiro desenho da lista que já tem ID
local function drawn(names: { string }): string?
	for _, name in names do
		if (AssetIds[name] or "") ~= "" then
			return name
		end
	end
	return nil
end

-- o cartão. props.Radius: o canto (o normal é 14); props.Edge: o contorno. Com `onClick` ele é um TextButton que afunda, com som e área de toque
function Toy.Card(parent: Instance, props: { [string]: any }, tone: string | Color3, onClick: (() -> ())?): any
	local radius, edge = props.Radius or K.Card.Radius, props.Edge or K.Card.Edge
	props.Radius, props.Edge, props.Parent = nil, nil, parent
	local card: any
	if onClick then
		props.Radius, props.Skin = radius, false
		card = UI.button(props, "", onClick)
		card.UIStroke.Thickness = edge
	else
		props.Skin = false
		card = UI.create("Frame", props, { UI.corner(radius), UI.border(INK, edge) })
	end
	Skin.Tone(card, tone)
	Skin.Dress(card, { Button = onClick ~= nil, Tone = if type(tone) == "string" then tone else nil })
	return card
end

-- o fundo vivo de um cartão: os raios atrás da figura (somem para baixo, onde fica o texto) e a retícula de bolinhas no pé
function Toy.Rays(card: GuiObject, strength: number?): ImageLabel
	local rays = Toy.Image(card, "Rays", "kit_raios", { Size = UDim2.new(1, 0, 1, -K.Card.LipMax), ImageTransparency = 1 - (strength or 0.2), ScaleType = Enum.ScaleType.Crop, ZIndex = 1 })
	UI.corner(K.Card.Radius).Parent = rays
	UI.create("UIGradient", { Rotation = 90, Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(0.45, 0), NumberSequenceKeypoint.new(0.85, 1), NumberSequenceKeypoint.new(1, 1) }), Parent = rays })
	return rays
end

function Toy.Dots(card: GuiObject, height: number, strength: number?): ImageLabel
	local dots = Toy.Image(card, "Dots", "kit_pontos", {
		AnchorPoint = Vector2.new(0, 1), Position = UDim2.new(0, 0, 1, -K.Card.LipMax), Size = UDim2.new(1, 0, 0, height), ImageTransparency = 1 - (strength or 0.14), ScaleType = Enum.ScaleType.Tile, TileSize = UDim2.fromOffset(height * 80 / 312, height), ZIndex = 1,
	})
	UI.corner(K.Card.Radius).Parent = dots
	return dots
end

-- a letra dos títulos: creme em cima e dourada embaixo, com o contorno grosso
function Toy.Title(parent: Instance, text: string, props: { [string]: any }): TextLabel
	props.Text, props.Font, props.TextColor3, props.StrokeThickness, props.Parent = text, UI.TitleFont, WHITE, props.StrokeThickness or K.Title.Stroke, parent
	local label = UI.label(props);
	(label:FindFirstChildOfClass("UIStroke") :: UIStroke).Color = INK
	down(Color3.fromHex(K.Title.Text[1]), Color3.fromHex(K.Title.Text[2])).Parent = label
	return label
end

-- a plaquinha da cor pedida, com a letra creme; a largura acompanha o texto (até `max`)
function Toy.Sign(parent: Instance, text: string, color: Color3, center: UDim2, height: number, max: number, z: number): (Frame, TextLabel)
	local letter = height * 0.66
	local wide = TextService:GetTextSize(text, letter, UI.TitleFont, Vector2.new(4000, 400)).X
	local plate = Toy.Card(parent, {
		Name = "TitlePlate", AnchorPoint = MIDDLE, Position = center, Size = UDim2.fromOffset(math.min(max, wide + height * 1.24), height), ZIndex = z, Radius = math.floor(height * 0.28), Edge = if height < 40 then 3 else 4,
	}, color)
	local label = UI.label({
		Name = "Title", AnchorPoint = MIDDLE, Position = UDim2.new(0.5, 0, 0.5, -math.floor(height * 0.04)), Size = UDim2.new(1, -height * 0.5, 0, height * 0.72), Text = text, Font = UI.TitleFont, TextColor3 = C.Paper,
		StrokeThickness = 3.5, ZIndex = 3, Parent = plate,
	})
	return plate, label
end

-- a plaquinha de papel com o aro de cor, para o texto escuro e sem contorno. Devolve quem troca a cor do aro
function Toy.Plate(frame: GuiObject, color: Color3, scale: number?): (Color3) -> ()
	local s = scale or 0.6
	local rim, radius = math.max(4, math.floor(s * 9)), math.clamp(math.floor(s * 28), 10, 22)
	frame.BackgroundTransparency = 1
	Toy.Shadow(frame, 0.6, 6)
	local ring = UI.create("Frame", { Name = "Rim", Size = UDim2.fromScale(1, 1), BackgroundColor3 = color, Skin = false, ZIndex = 0, Parent = frame }, { UI.corner(radius), UI.border(INK, 4) })
	UI.create("Frame", {
		Name = "Paper", Position = UDim2.fromOffset(rim, rim), Size = UDim2.new(1, -2 * rim, 1, -2 * rim - 1), BackgroundColor3 = WHITE, BorderSizePixel = 0, Skin = false, ZIndex = 0, Parent = frame,
	}, { UI.corner(math.max(4, radius - rim)), down(Color3.fromHex("#FFFBEE"), Color3.fromHex("#FFECC2")) })
	return function(c)
		ring.BackgroundColor3 = c
	end
end

-- as listras inclinadas da barra: blocos lado a lado, cada um com quatro (o degradê aceita até vinte marcas)
local STRIPES = 4
local function stripes(parent: Instance, wide: number, height: number)
	local marks = { NumberSequenceKeypoint.new(0, 1) }
	for i = 1, STRIPES do
		local from, to = (i - 0.75) / STRIPES, (i - 0.25) / STRIPES
		for _, mark in { { from, 1 }, { from + 0.004, K.Bar.Stripe }, { to, K.Bar.Stripe }, { to + 0.004, 1 } } do
			table.insert(marks, NumberSequenceKeypoint.new(mark[1], mark[2]))
		end
	end
	table.insert(marks, NumberSequenceKeypoint.new(1, 1))
	local block = K.Bar.Slant * 2 * STRIPES
	for i = 0, math.ceil(wide / block) - 1 do
		UI.create("Frame", { Name = "Stripes", Position = UDim2.fromOffset(i * block, 0), Size = UDim2.new(0, block, 1, 0), BackgroundColor3 = WHITE, BorderSizePixel = 0, ZIndex = 1, Parent = parent }, {
			UI.create("UIGradient", { Rotation = 24, Transparency = NumberSequence.new(marks) }),
		})
	end
	-- a luz do alto
	UI.create("Frame", { Name = "Gloss", Position = UDim2.new(0, 5, 0, math.floor(height * 0.12)), Size = UDim2.new(1, -10, 0, math.max(2, math.floor(height * 0.2))), BackgroundColor3 = WHITE, BackgroundTransparency = 0.62, BorderSizePixel = 0, ZIndex = 2, Parent = parent }, { UI.corner(99) })
end

-- a barra: o trilho escuro e o que enche. `props` posiciona o trilho; `text` = o que fica escrito no meio (o rótulo é a terceira coisa devolvida)
function Toy.Tube(parent: Instance, props: { [string]: any }, color: Color3, text: string?): (Frame, (number, Color3?, number?) -> (), TextLabel?)
	local height, wide = props.Size.Y.Offset, if props.Size.X.Scale > 0 then 640 else props.Size.X.Offset
	local radius, pad = math.floor(height * 0.42), math.max(3, math.floor(height * 0.13))
	props.BackgroundColor3, props.Skin, props.Parent = Color3.fromHex(K.Bar.Track), false, parent
	local tube = UI.create("Frame", props, { UI.corner(radius), UI.border(INK, if height < 30 then 2 else 3) })
	local z = props.ZIndex or 1
	local room = UI.create("Frame", { Name = "Room", Position = UDim2.fromOffset(pad, pad), Size = UDim2.new(1, -2 * pad, 1, -2 * pad), BackgroundTransparency = 1, ZIndex = z + 1, Parent = tube })
	local shade: any = UI.create("UIGradient", { Name = "Shade", Rotation = 90 })
	local fill = UI.create("Frame", { Name = "Fill", Size = UDim2.fromScale(0, 1), BackgroundColor3 = WHITE, BorderSizePixel = 0, ClipsDescendants = true, Skin = false, ZIndex = z + 1, Parent = room }, { UI.corner(math.max(3, radius - pad)), shade })
	local tall = height - 2 * pad
	stripes(fill, wide, tall)
	local function paint(tint: Color3)
		shade.Color = ColorSequence.new(Skin.Pair(tint)) -- (por ela mesma, e não pelo nome: a janela pode já ter saído da tela)
	end
	paint(color)
	local label = if text then UI.label({
		Name = "Text", AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, -height * 0.6, 0, math.max(24, height * K.Bar.Text)), Text = text, Font = UI.TitleFont, StrokeThickness = 3, ZIndex = z + 2, Parent = tube,
	}) else nil
	return tube, function(value: number, tint: Color3?, seconds: number?)
		-- pouco cheia, a barra encosta na ponta redonda em vez de virar um risco
		local v = math.clamp(value, 0, 1)
		fill.Visible = v > 0
		if tint then
			paint(tint)
		end
		local goal = UDim2.new(v, (1 - v) * math.min(1, v * 12) * tall, 1, 0)
		if seconds and not UI.lessMotion() then
			TweenService:Create(fill, TweenInfo.new(seconds, Enum.EasingStyle.Quad), { Size = goal }):Play()
		else
			fill.Size = goal
		end
	end, label
end

-- o selo: a bolinha vermelha com número, na quina do que espera a pessoa (`position` = o meio dela; o normal é a quina de cima à direita).
-- show(3) ou show("!") faz aparecer, com um pulinho; show(nil) e show(0) escondem
function Toy.Badge(parent: Instance, position: UDim2?, size: number?): (Frame, (number | string | nil) -> ())
	local side = size or K.Badge.Size
	local badge = UI.create("Frame", {
		Name = "Badge", AnchorPoint = MIDDLE, Position = position or UDim2.new(1, -4, 0, 4), Size = UDim2.fromOffset(side, side), BackgroundColor3 = Color3.fromHex(K.Badge.Color), Skin = false, Visible = false, ZIndex = 12, Parent = parent,
	}, { UI.corner(99), UI.border(INK, 3) })
	local label = UI.label({ Name = "Text", AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.9, K.Badge.Text), Text = "", Font = UI.TitleFont, StrokeThickness = 0, ZIndex = 13, Parent = badge })
	return badge, function(what: number | string | nil)
		local on = what ~= nil and what ~= 0 and what ~= ""
		local text = if not on then "" elseif type(what) == "number" and what > 99 then "99" else tostring(what)
		local new = on and (not badge.Visible or label.Text ~= text)
		badge.Visible, label.Text = on, text
		if new then
			UI.pulse(badge, 0.35)
		end
	end
end

-- pegou o prêmio: as moedas saem de `from` e voam até o dinheiro da pessoa, que dá um pulinho. Só enfeite: o dinheiro de verdade é o servidor que dá
function Toy.Coins(from: GuiObject, count: number?)
	local player = Players.LocalPlayer
	local gui = player and player:WaitForChild("PlayerGui")
	local hud = gui and gui:FindFirstChild("AvenidaHud")
	local wallet = hud and hud:FindFirstChild("Wallet", true)
	if not gui or not wallet or not wallet:IsA("GuiObject") or UI.lessMotion() then
		return
	end
	local O = K.Coins
	local screen = UI.create("ScreenGui", { Name = "AvenidaCoins", IgnoreGuiInset = true, ResetOnSpawn = false, DisplayOrder = Config.UI.Panel.ToastDisplayOrder, ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Parent = gui })
	local scale, inset = UI.currentScale(), GuiService:GetGuiInset()
	local start = from.AbsolutePosition + from.AbsoluteSize / 2 + inset
	local goal = wallet.AbsolutePosition + Vector2.new(math.min(wallet.AbsoluteSize.X, 60 * scale), wallet.AbsoluteSize.Y) / 2 + inset
	local n = if player:GetAttribute("LowGfx") then 4 else count or O.Count
	local total = 0
	for i = 1, n do
		local size, wait = O.Size * scale, (i - 1) * O.Step
		local coin = UI.create("Frame", { Name = "Coin", AnchorPoint = MIDDLE, Position = UDim2.fromOffset(start.X, start.Y), Size = UDim2.fromOffset(size, size), BackgroundColor3 = WHITE, Skin = false, Parent = screen }, { UI.corner(99), UI.border(INK, 3 * scale), down(Color3.fromHex("#FFE98A"), Color3.fromHex("#FFA51F")) })
		UI.create("Frame", { Name = "Mark", AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.22, 0.5), BackgroundColor3 = Color3.fromHex("#D97A0E"), Skin = false, Parent = coin }, { UI.corner(99) })
		-- primeiro ela salta para o lado, depois cai no dinheiro
		local angle = i / n * math.pi * 2
		local out = start + Vector2.new(math.cos(angle), math.sin(angle) * 0.7) * O.Spread * scale
		TweenService:Create(coin, TweenInfo.new(0.18, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Position = UDim2.fromOffset(out.X, out.Y) }):Play()
		task.delay(0.18 + wait, function()
			TweenService:Create(coin, TweenInfo.new(O.Time, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Position = UDim2.fromOffset(goal.X, goal.Y), Size = UDim2.fromOffset(size * 0.6, size * 0.6) }):Play()
		end)
		total = 0.18 + wait + O.Time
	end
	task.delay(total, function()
		screen:Destroy()
		if wallet.Parent then
			UI.pulse(wallet, 0.1)
		end
	end)
end

-- a barra grande: a geleia nunca é menor que uma bola (as pontas são redondas)
function Toy.Bar(parent: Instance, props: { [string]: any }, color: Color3, rim: Color3, arrows: boolean?): (Frame, (number, Color3?, number?) -> (), ImageLabel?)
	local height = props.Size.Y.Offset
	props.BackgroundTransparency, props.Parent = 1, parent
	local bar = UI.create("Frame", props)
	local z, s = props.ZIndex or 1, height / 52
	Toy.Slice(bar, "Case", "barra", { ZIndex = z }, s)
	Toy.Slice(bar, "Ring", "barra_aro", { ZIndex = z + 1 }, s, rim)
	local pad, tall = 11.5 * s, 29 * s
	local room = UI.create("Frame", { Name = "Room", Position = UDim2.fromOffset(pad, pad), Size = UDim2.new(1, -2 * pad, 0, tall), BackgroundTransparency = 1, ZIndex = z + 2, Parent = bar })
	local fill = Toy.Slice(room, "Fill", "geleia", { Size = UDim2.fromScale(0, 1), ZIndex = z + 2 }, s, color)
	local belt: ImageLabel? = nil
	if arrows then
		local clip = UI.create("Frame", { Name = "Belt", Position = UDim2.fromOffset(tall * 0.4, 0), Size = UDim2.new(1, -tall * 0.8, 1, 0), BackgroundTransparency = 1, ClipsDescendants = true, ZIndex = 1, Parent = fill })
		belt = Toy.Image(clip, "Arrows", "toy_setas", { Position = UDim2.fromOffset(-32 * s, 0), Size = UDim2.new(1, 32 * s, 1, 0), ScaleType = Enum.ScaleType.Tile, TileSize = UDim2.fromOffset(32 * s, tall), ImageTransparency = 0.74 })
	end
	-- o brilho da geleia: o risco no alto e a ponta mais clara
	Toy.Image(fill, "Gloss", "toy_brilho", {
		Position = UDim2.fromOffset(tall * 0.3, tall * 0.1), Size = UDim2.new(1, -tall * 0.6, 0, tall * 0.34), ScaleType = Enum.ScaleType.Slice, SliceCenter = Rect.new(26, 23, 190, 25), SliceScale = tall * 0.34 / 48, ImageTransparency = 0, ZIndex = 2,
	})
	Toy.Slice(bar, "Glass", "barra_vidro", { ZIndex = z + 3 }, s)
	return bar, function(value: number, tint: Color3?, seconds: number?)
		local v = math.clamp(value, 0, 1)
		fill.Visible = v > 0
		fill.ImageColor3 = if tint then Skin.Tint(tint) else fill.ImageColor3
		local goal = UDim2.new(v, (1 - v) * tall, 1, 0)
		if seconds and not UI.lessMotion() then
			TweenService:Create(fill, TweenInfo.new(seconds, Enum.EasingStyle.Quad), { Size = goal }):Play()
		else
			fill.Size = goal
		end
	end, belt
end

export type Room = { X: number, Y: number, W: number, H: number, K: number }

-- a faixa do cabeçalho: a cor em degradê, as ondas do calçadão, a luz inclinada e a beirada escura do pé
function Toy.Band(parent: Instance, props: { [string]: any }, color: Color3): Frame
	local B = K.Band
	local top, bottom = Skin.Pair(color)
	props.BackgroundColor3, props.Skin, props.Parent = Skin.Deep(bottom), false, parent
	local band = UI.create("Frame", props, { UI.corner(B.Radius), UI.border(INK, K.Edge) })
	local size = UDim2.new(1, 0, 1, -B.Foot)
	UI.create("Frame", { Name = "Cloth", Size = size, BackgroundColor3 = WHITE, BorderSizePixel = 0, Skin = false, ZIndex = 1, Parent = band }, { UI.corner(B.Radius), down(top, bottom) })
	local waves = drawn({ "mi_ondas" })
	local tile = if waves then UDim2.fromOffset(B.Wave, B.Wave) else UDim2.fromOffset(B.OldWave, B.OldWave / 2)
	UI.corner(B.Radius).Parent = Toy.Image(band, "Waves", waves or "calcadao_ondas", { Size = size, ScaleType = Enum.ScaleType.Tile, TileSize = tile, ImageTransparency = if waves then B.WaveFade else B.OldFade, ZIndex = 2 })
	if drawn({ "mi_brilho" }) then
		local tall = B.H - B.Foot
		Toy.Image(band, "Shine", "mi_brilho", { Position = UDim2.new(0.62, 0, 0, 0), Size = UDim2.fromOffset(tall * 2, tall), ImageTransparency = B.Shine, ZIndex = 3 })
	else
		local marks = {}
		for _, mark in { { 0, 1 }, { 0.6, 1 }, { 0.601, B.Shine }, { 0.68, B.Shine }, { 0.681, 1 }, { 0.7, 1 }, { 0.701, B.Shine }, { 0.72, B.Shine }, { 0.721, 1 }, { 1, 1 } } do
			table.insert(marks, NumberSequenceKeypoint.new(mark[1], mark[2]))
		end
		UI.create("Frame", { Name = "Shine", Size = size, BackgroundColor3 = WHITE, BorderSizePixel = 0, Skin = false, ZIndex = 3, Parent = band }, { UI.corner(B.Radius), UI.create("UIGradient", { Rotation = 28, Transparency = NumberSequence.new(marks) }) })
	end
	return band
end

-- as cores das janelas que ainda pedem pelo tema (quem abre pode mandar a dela)
local THEMES: { [string]: string } = { casa = "#FF7A2F", vitrine = "#FF3F8E", galpao = "#FF4351", mural = "#FF8A1F", estante = "#2FA84F", ficha = "#E8323C", pombal = "#2F8DF0", caixa = "#2FA8FF" }
Toy.Themes = THEMES

-- o corpo da janela. `color`: a cor da faixa; `icon`: o desenho que sai dela (o nome no AssetIds). Devolve quem mede o miolo, a placa do título, a faixa e o desenho
function Toy.Build(panel: Frame, theme: string, title: string, color: Color3?, icon: string?): ((number, number) -> Room, Frame, Frame, ImageLabel?)
	local B, I = K.Band, K.Icon
	local tint = color or Color3.fromHex(THEMES[theme] or THEMES.caixa)
	panel.BackgroundColor3 = WHITE
	down(Color3.fromHex(K.Body[1]), Color3.fromHex(K.Body[2])).Parent = panel
	local edge = panel:FindFirstChildOfClass("UIStroke")
	if edge then
		edge.Color, edge.Thickness = INK, K.Edge
	end
	UI.create("Frame", { Name = "Line", Position = UDim2.fromOffset(K.LineIn, K.LineIn), Size = UDim2.new(1, -2 * K.LineIn, 1, -2 * K.LineIn), BackgroundTransparency = 1, Skin = false, ZIndex = 1, Parent = panel }, { UI.corner(Config.UI.Panel.Radius - K.LineIn), UI.border(Color3.fromHex(K.Line), 2) })
	local band = Toy.Band(panel, { Name = "Band", Position = UDim2.fromOffset(-B.Over, -B.Rise), Size = UDim2.new(1, 2 * B.Over, 0, B.H), ZIndex = 5 }, tint)
	local middle = (B.H - B.Foot) / 2 - B.Rise
	local image = if icon then drawn({ icon }) else nil
	local plate = UI.create("Frame", { Name = "TitlePlate", AnchorPoint = MIDDLE, Position = UDim2.new(0.5, 0, 0, middle), Size = UDim2.new(1, 0, 0, B.H - B.Foot), BackgroundTransparency = 1, ZIndex = 7, Parent = panel })
	local label = Toy.Title(plate, UI.upper(title), { Name = "Title", AnchorPoint = Vector2.new(0, 0.5), TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 7 })
	local art: ImageLabel? = nil
	if image then
		art = Toy.Image(panel, "Icon", image, { AnchorPoint = MIDDLE, Size = UDim2.fromOffset(I.Size, I.Size), Rotation = I.Tilt, ScaleType = Enum.ScaleType.Fit, ZIndex = 8 })
	end
	return function(w: number, h: number): Room
		local left = 22
		if art then
			-- o desenho sai da faixa para o lado e para cima só o que a tela deixa; o título começa depois dele
			local view, scale = UI.viewport(), UI.currentScale()
			local out = math.min(B.Over + I.Out, math.max(0, (view.X / scale - w) / 2 - 2))
			art.Position = UDim2.fromOffset(I.Size / 2 - out, math.max(middle + 2, I.Size / 2 + 3 - (view.Y / scale - h) / 2))
			left = I.Size - out + 12
		end
		label.Position, label.Size = UDim2.new(0, left, 0.5, 0), UDim2.new(1, -left - Config.UI.Panel.CloseSize - 14, 0, K.Title.Size)
		return { X = K.Side, Y = K.Up, W = w - 2 * K.Side, H = h - K.Up - K.Down, K = w / Config.UI.Scale.RefW }
	end, plate, band, art
end

-- onde fica o X: dentro da ponta direita da faixa
function Toy.CloseAt(): UDim2
	local B, size = K.Band, Config.UI.Panel.CloseSize
	return UDim2.new(1, B.Over - size / 2 - 12, 0, (B.H - B.Foot) / 2 - B.Rise)
end

-- o meio da faixa, contado do alto do miolo: quem põe abas nela usa isto
function Toy.BandY(): number
	local B = K.Band
	return math.floor((B.H - B.Foot) / 2 - B.Rise) - K.Up
end

return Toy
