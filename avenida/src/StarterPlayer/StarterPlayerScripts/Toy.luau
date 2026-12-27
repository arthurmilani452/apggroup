--[[
	Toy (ModuleScript em StarterPlayer > StarterPlayerScripts)
	As telas de brinquedo: o corpo de cada painel é um objeto modelado no Blender (avenida/art/telas3d/pecas.py), no mesmo jeito das esteiras.
	A Base é uma casa, a LOJA uma vitrine com toldo, o Ferro-Velho um galpão com a parede furada, os Golpes um mural de cortiça.
	  Toy.Slice(pai, nome, peça, props, escala, cor)  a peça cortada em nove em volta do retângulo props.Position/Size
	  Toy.Image(pai, nome, imagem, props)             uma imagem inteira
	  Toy.Photo(lugar)                                o nome da foto de um lugar (Toy.Image), com o letreiro no idioma da pessoa
	  Toy.Shadow(objeto, transparência, queda)          a sombra macia de um objeto pendurado
	  Toy.Sign(pai, texto, cor, centro, altura)       a placa branca com a beirada colorida; devolve o rótulo
	  Toy.Tube(pai, props, cor)                       a barra que enche; devolve o quadro e a função fill(0..1, cor?)
	  Toy.Plate(quadro, cor, escala?)                 a plaquinha branca com aro de cor (rota, avisos, tutorial, entrega); devolve quem troca a cor
	  Toy.Bar(pai, props, cor, anel, setas?)          a barra grande da tela do jogo: capa, anel de cor, geleia e vidro; devolve o quadro, a
	                                                  função fill(0..1, cor?, segundos?) e as setas que correm dentro dela (ou nil)
	  Toy.Build(painel, tema, título)                 monta o corpo; devolve fit(w, h) -> { X, Y, W, H } do miolo e o rótulo do título
	Os tamanhos são em pixels de referência (o UIScale do painel cuida do resto). Sem as imagens (internet ruim) o painel fica com uma cor lisa:
	tudo que se lê e se toca é texto e botão de verdade, não imagem.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextService = game:GetService("TextService")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Locale = require(Shared:WaitForChild("Locale"))

local Skin = require(script.Parent:WaitForChild("Skin"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local C = UI.Colors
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
local ART = 1200 -- a largura em que o telhado, o toldo, a viga e o gramado foram desenhados

-- o corpo de cada painel, nas medidas do desenho. Top/Foot: { imagem, altura }; Wall: a peça esticada e onde ela começa;
-- In: o miolo (dos lados, em cima e embaixo; o que tem F é em partes da largura do desenho); Sign: altura do centro da placa
local THEMES: { [string]: any } = {
	casa = { Plain = "#FFD98A", Top = { "toy_telhado", 248 }, Foot = { "toy_grama", 154 }, Wall = { "parede", 60, 130, 60, 70 }, Side = 78, Up = 244, Down = 56, Sign = 150, Color = "#2F7BFF", X = { 60, 96 } },
	vitrine = { Plain = "#FF5FA2", Top = { "toy_toldo", 212 }, Wall = { "vitrine", 46, 60, 46, 8 }, Side = 124, Up = 224, Down = 70, Sign = 58, Color = "#9A5BFF", X = { 34, 22 } },
	galpao = { Plain = "#2BB3B1", Top = { "toy_topo", 208 }, Frame = "#FF8A1F", Wall = { "moldura", 8, 66, 8, 6 }, Back = { "toy_furos", 44 }, Strip = 40, Side = 58, Up = 196, Down = 66, Sign = 92, Color = "#FF4351", X = { 26, 60 } },
	mural = { Plain = "#E3A661", Frame = "#8A4BFF", Wall = { "moldura", 8, 52, 8, 6 }, Back = { "toy_cortica" }, Bolts = true, Side = 58, Up = 122, Down = 60, Sign = 62, Color = "#FF8A1F", X = { 26, 66 } },
	estante = { Plain = "#C98F57", Frame = "#8A5230", Wall = { "moldura", 8, 52, 8, 6 }, Back = { "toy_cortica" }, Bolts = true, Side = 52, Up = 120, Down = 56, Sign = 62, Color = "#2FA84F", X = { 26, 66 } },
	ficha = { Plain = "#FFF6DC", Frame = "#D9A45B", Wall = { "moldura", 8, 52, 8, 6 }, Back = { "" }, Side = 52, Up = 122, Down = 50, Sign = 62, Color = "#E8323C", X = { 26, 66 } },
	pombal = { Plain = "#A9662F", Frame = "#8A5230", Wall = { "moldura", 8, 52, 8, 6 }, Back = { "" }, Bolts = true, Side = 44, Up = 112, Down = 46, Sign = 62, Color = "#2F7BFF", X = { 26, 66 } },
	caixa = { Plain = "#FFF1D6", Frame = true, Wall = { "moldura", 8, 52, 8, 6 }, Back = { "" }, Side = 62, Up = 132, Down = 64, Sign = 62, X = { 26, 66 } },
}
Toy.Themes = THEMES

function Toy.Image(parent: Instance, name: string, image: string, props: { [string]: any }): ImageLabel
	props.Name, props.Image, props.BackgroundTransparency, props.Parent = name, AssetIds[image] or "", 1, parent
	return UI.create("ImageLabel", props)
end

-- a foto de um lugar mostra o letreiro dele: quem lê em inglês vê a toy_foto_<lugar>_en; enquanto ela não tem ID, a de sempre
function Toy.Photo(place: string): string
	local name = "toy_foto_" .. string.lower(place)
	local english = AssetIds[name .. "_en"]
	local drawing = "loja_" .. string.lower(place)
	if not AssetIds[name] and AssetIds[drawing] then -- loja que ainda não tem foto: o desenho dela e, sem ele, o de loja
		return if AssetIds[drawing] ~= "" then drawing else "loja"
	end
	return if Locale.Language() == "en" and english and english ~= "" then name .. "_en" else name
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

-- a placa com o texto; a largura acompanha o texto (até `max`)
function Toy.Sign(parent: Instance, text: string, color: Color3, center: UDim2, height: number, max: number, z: number): (Frame, TextLabel)
	local letter = height * 0.66
	local wide = TextService:GetTextSize(text, letter, UI.TitleFont, Vector2.new(4000, 400)).X
	local plate = UI.create("Frame", {
		Name = "TitlePlate", AnchorPoint = Vector2.new(0.5, 0.5), Position = center, Size = UDim2.fromOffset(math.min(max, wide + height * 1.24), height), BackgroundTransparency = 1, ZIndex = z, Parent = parent,
	})
	local s = height / 96
	Toy.Shadow(plate, 0.62, height * 0.12)
	Toy.Slice(plate, "Paper", "placa", { ZIndex = 1 }, s)
	Toy.Slice(plate, "Rim", "placa_aro", { ZIndex = 2 }, s, color)
	for i = 0, 1 do
		Toy.Image(plate, "Screw" .. i, "toy_parafuso", { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(i, (1 - 2 * i) * height * 0.26, 0.5, 0), Size = UDim2.fromOffset(height * 0.19, height * 0.19), ZIndex = 3 })
	end
	local label = UI.label({
		Name = "Title", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, -height * 0.8, 0, height * 0.72), Text = text, Font = UI.TitleFont, TextColor3 = color, StrokeThickness = 3.5,
		ZIndex = 3, Parent = plate,
	})
	return plate, label
end

-- a plaquinha: papel branco e aro de cor no lugar da caixa. O texto em cima é escuro e sem contorno. Devolve quem troca a cor do aro
function Toy.Plate(frame: GuiObject, color: Color3, scale: number?): (Color3) -> ()
	if not AssetIds.toy_placa then
		frame.BackgroundTransparency, frame.BackgroundColor3 = 0, Color3.new(1, 1, 1)
		UI.corner(14).Parent = frame
		local stroke = UI.border(color, 4)
		stroke.Parent = frame
		return function(c)
			stroke.Color = c
		end
	end
	local s = scale or 0.6
	frame.BackgroundTransparency = 1
	Toy.Shadow(frame, 0.6, 6)
	Toy.Slice(frame, "Paper", "placa", { ZIndex = 0 }, s)
	local rim = Toy.Slice(frame, "Rim", "placa_aro", { ZIndex = 0 }, s, color)
	return function(c)
		rim.ImageColor3 = Skin.Tint(c)
	end
end

-- a barra: o tubo branco e o líquido que enche. `props` posiciona o tubo
function Toy.Tube(parent: Instance, props: { [string]: any }, color: Color3): (Frame, (number, Color3?, number?) -> ())
	local height = props.Size.Y.Offset
	props.BackgroundTransparency, props.Parent = 1, parent
	local tube = UI.create("Frame", props)
	local z = props.ZIndex or 1
	Toy.Slice(tube, "Glass", "tubo", { ZIndex = z }, height / 40)
	local pad = height * 0.27
	local room = UI.create("Frame", { Name = "Room", Position = UDim2.fromOffset(pad, pad), Size = UDim2.new(1, -2 * pad, 1, -2 * pad), BackgroundTransparency = 1, ZIndex = z + 1, Parent = tube })
	local fill = Toy.Slice(room, "Fill", "cheio", { Size = UDim2.fromScale(0, 1), ZIndex = z + 1 }, (height - 2 * pad) / 20, color)
	return tube, function(value: number, tint: Color3?, seconds: number?)
		-- pouco cheia, a barra encosta na ponta redonda em vez de virar um risco
		local v = math.clamp(value, 0, 1)
		fill.Visible = v > 0
		fill.ImageColor3 = tint or fill.ImageColor3
		local goal = UDim2.new(v, (1 - v) * math.min(1, v * 12) * (height - 2 * pad), 1, 0)
		if seconds and not UI.lessMotion() then
			TweenService:Create(fill, TweenInfo.new(seconds, Enum.EasingStyle.Quad), { Size = goal }):Play()
		else
			fill.Size = goal
		end
	end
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

-- o corpo do painel. `color`: a cor da placa (e da moldura, na "caixa")
function Toy.Build(panel: Frame, theme: string, title: string, color: Color3?): ((number, number) -> Room, Frame)
	local t = THEMES[theme]
	local tint = if t.Color then Color3.fromHex(t.Color) else color or C.Blue
	panel.BackgroundColor3 = Color3.fromHex(t.Plain)
	local art = UI.create("Frame", { Name = "Art", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Visible = false, ZIndex = 1, Parent = panel })
	Skin.When(function()
		if panel.Parent then
			art.Visible = true
			panel.BackgroundTransparency = 1;
			(panel:FindFirstChildOfClass("UIStroke") :: UIStroke).Enabled = false
		end
	end)
	local back: ImageLabel? = nil
	if t.Back then
		back = Toy.Image(art, "Back", t.Back[1], { ZIndex = 1 })
		if t.Back[2] then
			back.ScaleType, back.TileSize = Enum.ScaleType.Tile, UDim2.fromOffset(t.Back[2] * 0.8, t.Back[2] * 0.8)
		else
			back.ScaleType = Enum.ScaleType.Crop
		end
		back.BackgroundTransparency, back.BackgroundColor3 = 0, Color3.fromHex(t.Plain)
	end
	local wall: ImageLabel? = nil
	local strip = if t.Strip then Toy.Image(art, "Strip", "toy_faixa", { ZIndex = 4 }) else nil
	local top = if t.Top then Toy.Image(art, "Top", t.Top[1], { ZIndex = 5 }) else nil
	local foot = if t.Foot then Toy.Image(art, "Foot", t.Foot[1], { ZIndex = 4 }) else nil
	local bolts: { ImageLabel } = {}
	if t.Bolts then
		for i = 1, 4 do
			bolts[i] = Toy.Image(art, "Bolt" .. i, "toy_parafuso", { ImageColor3 = Color3.fromHex("#FFD23D"), AnchorPoint = Vector2.new(0.5, 0.5), ZIndex = 4 })
		end
	end
	local plate = Toy.Sign(panel, title, tint, UDim2.fromScale(0.5, 0), 86, 470, 8)
	return function(w: number, h: number): Room
		local k = w / ART
		-- em pé o painel é estreito: o telhado encolhe junto, mas a placa não pode sumir
		local lift = math.max(k, 0.62)
		plate.Position = UDim2.new(0.5, 0, 0, t.Sign * (if t.Top then k else lift))
		local a = t.Wall
		if wall then
			wall:Destroy() -- a grossura da moldura acompanha a largura
		end
		wall = Toy.Slice(art, "Wall", a[1], { Position = UDim2.fromOffset(a[2] * k, a[3] * k), Size = UDim2.new(1, -(a[2] + a[4]) * k, 1, -(a[3] + a[5]) * k), ZIndex = 3 }, lift, if t.Frame == true then tint elseif t.Frame then Color3.fromHex(t.Frame) else nil)
		if back then
			local edge = 22 * lift
			back.Position, back.Size = UDim2.fromOffset(a[2] * k + edge, a[3] * k + edge), UDim2.new(1, -(a[2] + a[4]) * k - 2 * edge, 1, -(a[3] + a[5]) * k - 2 * edge)
		end
		if top then
			top.Size = UDim2.new(1, 0, 0, t.Top[2] * k)
		end
		if foot then
			foot.Position, foot.Size = UDim2.new(0, 0, 1, -t.Foot[2] * k), UDim2.new(1, 0, 0, t.Foot[2] * k)
		end
		if strip then
			strip.Position, strip.Size = UDim2.new(0, 46 * k, 1, -(t.Strip + 14) * k), UDim2.new(1, -92 * k, 0, t.Strip * k)
		end
		for i, bolt in bolts do
			bolt.Size = UDim2.fromOffset(34 * lift, 34 * lift)
			bolt.Position = UDim2.new(if i % 2 == 1 then 0 else 1, (if i % 2 == 1 then 1 else -1) * (a[2] * k + 22 * lift), if i < 3 then 0 else 1, if i < 3 then a[3] * k + 22 * lift else -a[5] * k - 22 * lift)
		end
		local x, y = t.Side * k, t.Up * (if t.Top then k else lift)
		return { X = x, Y = y, W = w - 2 * x, H = h - y - t.Down * k, K = k }
	end, plate
end

-- onde fica o X: na quina de cima à direita do corpo
function Toy.CloseAt(theme: string, k: number): UDim2
	local x = THEMES[theme].X
	return UDim2.new(1, -x[1] * k, 0, x[2] * k)
end

return Toy
