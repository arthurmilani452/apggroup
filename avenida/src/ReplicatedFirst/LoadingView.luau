--[[
	LoadingView (ModuleScript em ReplicatedFirst): o desenho da tela de carregamento. O Loading.client é quem manda nela.
	Tudo é feito de peças simples (degradê, prédios, a barra que é uma rua) e já nasce pronto, sem esperar imagem nenhuma; as imagens do kit
	(LoadingImages, que o build.py escreve a partir do Shared/AssetIds) entram por cima quando chegam. A arte da capa (capa_carregando, 16:9, com
	o assunto no meio) cobre os prédios quando existir; sem ela, a tela é a cidade no fim da tarde.
	  view = LoadingView.Build(parent, { images, lang, size, still })
	  view.Step(segundos, barra de 0 a 1, dica, parada)   view.Arrived(id): a imagem baixou   view.Fade(segundos)   view.Destroy()
	Duas telas: a de trás cobre tudo (até o recorte da câmera do celular); a da frente respeita as bordas, como a do título.
]]

local TweenService = game:GetService("TweenService")

local Rules = require(script.Parent:WaitForChild("LoadingRules"))

local LoadingView = {}

local function hex(value: string): Color3
	return Color3.fromHex(value)
end
local INK, NIGHT, PAPER, GOLD, RED, BLUE, WHITE = hex("#0E1027"), hex("#171B39"), hex("#FFF5DA"), hex("#FFC83D"), hex("#FF3455"), hex("#3D8BFF"), Color3.new(1, 1, 1)
local TITLE_FONT, TEXT_FONT = Enum.Font.Bangers, Enum.Font.FredokaOne
local MIDDLE = Vector2.new(0.5, 0.5)
local BAR_H, ICON, CAR_GAP, RIDE_H = 34, 82, 116, 104 -- a barra, o saco, a distância da viatura e a altura da faixa onde os dois andam

local function make(class: string, props: { [string]: any }, children: { Instance }?): any
	local inst = Instance.new(class) :: any
	for key, value in props do
		if key ~= "Parent" then
			inst[key] = value
		end
	end
	for _, child in children or {} do
		child.Parent = inst
	end
	inst.Parent = props.Parent
	return inst
end

local function corner(radius: number): UICorner
	return make("UICorner", { CornerRadius = UDim.new(0, radius) })
end

local function stroke(thickness: number, color: Color3?): UIStroke
	return make("UIStroke", { Color = color or INK, Thickness = thickness, ApplyStrokeMode = Enum.ApplyStrokeMode.Border })
end

local function box(props: { [string]: any }, children: { Instance }?): Frame
	props.BorderSizePixel = 0
	return make("Frame", props, children)
end

local function label(props: { [string]: any }, thickness: number?): TextLabel
	props.BackgroundTransparency = 1
	props.TextScaled = true
	props.Font = props.Font or TEXT_FONT
	props.TextColor3 = props.TextColor3 or WHITE
	return make("TextLabel", props, if thickness then { make("UIStroke", { Color = INK, Thickness = thickness, LineJoinMode = Enum.LineJoinMode.Miter }) } else nil)
end

-- a cidade: a largura, a altura e quantas colunas de janelas de cada prédio (em partes da tela), do fundo e da frente
local BACK = { { 0.09, 0.3 }, { 0.07, 0.42 }, { 0.1, 0.34 }, { 0.06, 0.5 }, { 0.09, 0.38 }, { 0.08, 0.28 }, { 0.07, 0.46 }, { 0.1, 0.36 }, { 0.06, 0.52 }, { 0.09, 0.33 }, { 0.1, 0.44 }, { 0.09, 0.3 } }
local FRONT = { { 0.12, 0.2, 4 }, { 0.09, 0.3, 3 }, { 0.13, 0.17, 4 }, { 0.1, 0.27, 3 }, { 0.12, 0.15, 4 }, { 0.11, 0.24, 3 }, { 0.09, 0.32, 3 }, { 0.13, 0.19, 4 }, { 0.11, 0.26, 3 } }

-- devolve a função que ajusta a cidade ao formato da tela (em pé, os prédios são estreitos: metade das janelas, mais largas)
local function skyline(parent: Instance, ground: number): (Vector2) -> ()
	local windows: { any }, signs: { UIScale } = {}, {}
	-- cada prédio desce um pouco atrás da rua: o canto redondo de baixo não aparece
	local function tower(name: string, x: number, w: number, h: number, colors: { string }, z: number): Frame
		return box({ Name = name, AnchorPoint = Vector2.new(0, 1), Position = UDim2.new(x, -1, ground, 24), Size = UDim2.new(w, 2, h, 24), BackgroundColor3 = WHITE, ZIndex = z, Parent = parent }, {
			corner(10), make("UIGradient", { Rotation = 90, Color = ColorSequence.new(hex(colors[1]), hex(colors[2])) }),
		})
	end
	local x = 0
	for i, b in BACK do
		local far = tower("Longe", x, b[1], b[2], { "#8B3E9E", "#C4508C" }, 3)
		if i % 3 == 1 then -- a antena, com a luzinha
			box({ AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromScale(0.5, 0.02), Size = UDim2.new(0, 4, 0.12, 0), BackgroundColor3 = hex("#8B3E9E"), ZIndex = 3, Parent = far })
			box({ AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, -0.1), Size = UDim2.fromOffset(8, 8), BackgroundColor3 = RED, ZIndex = 3, Parent = far }, { corner(4) })
		end
		x += b[1]
	end
	x = 0
	for i, b in FRONT do
		local building = tower("Perto", x, b[1], b[2], { "#3A2470", "#1E1542" }, 4)
		if i == 2 or i == 8 then -- o letreiro de néon no telhado
			box({ AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromScale(0.5, 0), Size = UDim2.fromOffset(6, 12), BackgroundColor3 = hex("#3A2470"), ZIndex = 4, Parent = building })
			local sign = box({ Name = "Letreiro", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 0, -8), Size = UDim2.fromOffset(44, 44), BackgroundColor3 = INK, ZIndex = 4, Parent = building }, { corner(12), stroke(4, hex(if i == 2 then "#35D97C" else "#FF62B8")) })
			label({ Position = UDim2.fromOffset(6, 4), Size = UDim2.new(1, -12, 1, -8), Text = "$", Font = TITLE_FONT, TextColor3 = GOLD, ZIndex = 5, Parent = sign })
			table.insert(signs, make("UIScale", { Parent = sign }))
		end
		for column = 1, b[3] do
			for row = 1, 3 do
				if (i * 7 + column * 5 + row * 3) % 4 ~= 0 then -- umas janelas acesas, outras não: sempre as mesmas
					local window = box({ AnchorPoint = MIDDLE, BackgroundColor3 = GOLD, BackgroundTransparency = if (i + column + row) % 3 == 0 then 0.6 else 0.12, ZIndex = 4, Parent = building }, { corner(3) })
					table.insert(windows, { window, column, row, b[3] })
				end
			end
		end
		x += b[1]
	end
	return function(size: Vector2)
		local tall = size.Y > size.X
		for _, w in windows do
			local count = if tall then 2 else w[4]
			w[1].Visible = w[2] <= count
			w[1].Position = UDim2.fromScale((w[2] - 0.5) / count, w[3] * 0.24 - 0.08)
			w[1].Size = UDim2.fromScale(0.4 / count, if tall then 0.07 else 0.1)
		end
		for _, sign in signs do
			sign.Scale = math.clamp(math.min(size.X, size.Y) / 720, 0.6, 1.5)
		end
	end
end

-- a viatura, de lado, indo para a direita (104 x 62)
local function policeCar(parent: Instance): (Frame, Frame, Frame)
	local car = box({ Name = "Viatura", AnchorPoint = Vector2.new(0.5, 1), Size = UDim2.fromOffset(104, 62), BackgroundTransparency = 1, ZIndex = 8, Parent = parent })
	local red = box({ Name = "Vermelho", Position = UDim2.fromOffset(36, 2), Size = UDim2.fromOffset(14, 12), BackgroundColor3 = RED, ZIndex = 8, Parent = car }, { corner(4), stroke(3) })
	local blue = box({ Name = "Azul", Position = UDim2.fromOffset(52, 2), Size = UDim2.fromOffset(14, 12), BackgroundColor3 = BLUE, ZIndex = 8, Parent = car }, { corner(4), stroke(3) })
	box({ Position = UDim2.fromOffset(22, 12), Size = UDim2.fromOffset(56, 26), BackgroundColor3 = hex("#BFE0FF"), ZIndex = 9, Parent = car }, { corner(11), stroke(4) })
	box({ Position = UDim2.fromOffset(49, 14), Size = UDim2.fromOffset(4, 20), BackgroundColor3 = INK, ZIndex = 10, Parent = car })
	local body = box({ Position = UDim2.fromOffset(4, 27), Size = UDim2.fromOffset(96, 25), BackgroundColor3 = WHITE, ZIndex = 11, Parent = car }, { corner(9), stroke(4) })
	box({ Position = UDim2.new(0, 0, 0.42, 0), Size = UDim2.new(1, 0, 0.3, 0), BackgroundColor3 = BLUE, ZIndex = 12, Parent = body })
	box({ Position = UDim2.new(1, -9, 0, 5), Size = UDim2.fromOffset(8, 8), BackgroundColor3 = GOLD, ZIndex = 13, Parent = body }, { corner(4) })
	for _, x in { 15, 69 } do
		box({ Position = UDim2.fromOffset(x, 40), Size = UDim2.fromOffset(21, 21), BackgroundColor3 = NIGHT, ZIndex = 14, Parent = car }, { corner(11), stroke(3) })
		box({ Position = UDim2.fromOffset(x + 6, 46), Size = UDim2.fromOffset(9, 9), BackgroundColor3 = hex("#C9D2F0"), ZIndex = 15, Parent = car }, { corner(5) })
	end
	return car, red, blue
end

-- sem a imagem do kit ainda: o saco de dinheiro em formas simples
local function plainBag(parent: Instance): Frame
	local bag = box({ Name = "SacoSimples", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 16, Parent = parent })
	box({ Position = UDim2.fromScale(0.32, 0.08), Size = UDim2.fromScale(0.36, 0.3), BackgroundColor3 = hex("#35D97C"), ZIndex = 16, Parent = bag }, { corner(7), stroke(4) })
	box({ Position = UDim2.fromScale(0.12, 0.3), Size = UDim2.fromScale(0.76, 0.64), BackgroundColor3 = hex("#35D97C"), ZIndex = 17, Parent = bag }, { corner(24), stroke(4) })
	box({ Position = UDim2.fromScale(0.28, 0.24), Size = UDim2.fromScale(0.44, 0.13), BackgroundColor3 = GOLD, ZIndex = 18, Parent = bag }, { corner(5), stroke(3) })
	label({ Position = UDim2.fromScale(0.25, 0.4), Size = UDim2.fromScale(0.5, 0.46), Text = "$", TextColor3 = GOLD, Font = TITLE_FONT, ZIndex = 19, Parent = bag }, 3)
	return bag
end

local function plainHouse(parent: Instance): Frame
	local house = box({ Name = "CasaSimples", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 16, Parent = parent })
	box({ AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.42), Size = UDim2.fromScale(0.56, 0.56), Rotation = 45, BackgroundColor3 = BLUE, ZIndex = 16, Parent = house }, { corner(8), stroke(4) })
	box({ Position = UDim2.fromScale(0.2, 0.44), Size = UDim2.fromScale(0.6, 0.5), BackgroundColor3 = PAPER, ZIndex = 17, Parent = house }, { corner(5), stroke(4) })
	box({ Position = UDim2.fromScale(0.41, 0.62), Size = UDim2.fromScale(0.18, 0.32), BackgroundColor3 = RED, ZIndex = 18, Parent = house }, { corner(4), stroke(3) })
	return house
end

export type Options = { images: { [string]: string }, lang: string, size: Vector2, still: boolean? }

function LoadingView.Build(parent: Instance, options: Options): any
	local images = options.images
	local text = (Rules.Text :: any)[options.lang] or Rules.Text.en
	local still = options.still == true
	local arrived: { [string]: boolean } = {} -- as imagens que já baixaram (o Loading avisa pelo view.Arrived)
	local swaps: { () -> boolean } = {} -- cada um troca o desenho simples pela imagem quando ela chega; true = trocou
	local function here(image: ImageLabel): boolean
		return arrived[image.Image] == true
	end

	local function picture(name: string, props: { [string]: any }): ImageLabel?
		local id = images[name]
		if type(id) ~= "string" or id == "" then
			return nil
		end
		props.Name = props.Name or name
		props.BackgroundTransparency = 1
		props.BorderSizePixel = 0
		props.Image = id
		return make("ImageLabel", props)
	end

	local back = make("ScreenGui", { Name = "EntradaFundo", ResetOnSpawn = false, ScreenInsets = Enum.ScreenInsets.None, DisplayOrder = 100, ZIndexBehavior = Enum.ZIndexBehavior.Sibling })
	local front = make("ScreenGui", { Name = "EntradaCarregando", ResetOnSpawn = false, IgnoreGuiInset = true, DisplayOrder = 101, ZIndexBehavior = Enum.ZIndexBehavior.Sibling })

	-----------------------------------------------------------------
	-- o fundo
	-----------------------------------------------------------------
	local sky = box({ Name = "Ceu", Size = UDim2.fromScale(1, 1), BackgroundColor3 = WHITE, Active = true, ZIndex = 1, Parent = back }, {
		make("UIGradient", { Rotation = 90, Color = ColorSequence.new({
			ColorSequenceKeypoint.new(0, hex("#2A1A66")), ColorSequenceKeypoint.new(0.38, hex("#B0388F")),
			ColorSequenceKeypoint.new(0.66, hex("#FF6B5E")), ColorSequenceKeypoint.new(1, hex("#FFC04D")),
		}) }),
	})
	-- o sol atrás do logo, com os raios girando devagar
	local rays = picture("kit_raios", { Name = "Raios", AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.36), Size = UDim2.fromScale(1.9, 1.9), SizeConstraint = Enum.SizeConstraint.RelativeXX,
		ImageColor3 = hex("#FFE9A8"), ImageTransparency = 0.86, ZIndex = 2, Parent = sky })
	for i, size in { 0.92, 0.7, 0.5 } do
		box({ Name = "Sol", AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.36), Size = UDim2.fromScale(size, size), SizeConstraint = Enum.SizeConstraint.RelativeYY,
			BackgroundColor3 = hex("#FFD978"), BackgroundTransparency = 0.94 - i * 0.09, ZIndex = 2, Parent = sky }, { make("UICorner", { CornerRadius = UDim.new(0.5, 0) }) })
	end
	local ground = 0.8
	local fitCity = skyline(sky, ground)
	local dots = picture("kit_pontos", { Name = "Pontos", AnchorPoint = Vector2.new(0, 1), Position = UDim2.fromScale(0, ground), Size = UDim2.new(1, 0, 0, 180), ScaleType = Enum.ScaleType.Tile, TileSize = UDim2.fromOffset(46, 180),
		ImageColor3 = INK, ImageTransparency = 0.82, ZIndex = 5, Parent = sky })
	-- a avenida, com as faixas passando
	local road = box({ Name = "Avenida", Position = UDim2.fromScale(0, ground), Size = UDim2.fromScale(1, 1 - ground), BackgroundColor3 = NIGHT, ClipsDescendants = true, ZIndex = 5, Parent = sky })
	box({ Name = "Calcada", Size = UDim2.new(1, 0, 0, 8), BackgroundColor3 = hex("#8A6BC9"), ZIndex = 5, Parent = road })
	local dashes = box({ Name = "Faixas", Position = UDim2.fromScale(0, 0.18), Size = UDim2.new(1, 240, 0, 8), BackgroundTransparency = 1, ZIndex = 5, Parent = road })
	for i = 0, math.ceil(options.size.X / 120) + 2 do
		box({ Position = UDim2.fromOffset(i * 120, 0), Size = UDim2.fromOffset(64, 8), BackgroundColor3 = GOLD, BackgroundTransparency = 0.45, ZIndex = 5, Parent = dashes }, { corner(4) })
	end
	-- a arte da capa, quando existir: cobre a cidade; em pé, corta os lados
	local art = picture("capa_carregando", { Name = "Capa", Size = UDim2.fromScale(1, 1), ScaleType = Enum.ScaleType.Crop, ImageTransparency = 1, ZIndex = 6, Parent = sky })
	local logo: Frame = nil :: any
	if art then
		local shade = box({ Name = "Sombra", AnchorPoint = Vector2.new(0, 1), Position = UDim2.fromScale(0, 1), Size = UDim2.fromScale(1, Rules.Cover.Shade), BackgroundColor3 = INK, BackgroundTransparency = 1, ZIndex = 7, Parent = sky }, {
			make("UIGradient", { Rotation = 90, Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.5, 0.55), NumberSequenceKeypoint.new(1, 0.2) }) }),
		})
		table.insert(swaps, function()
			if not here(art) then
				return false
			end
			local info = TweenInfo.new(if still then 0 else 0.35, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
			TweenService:Create(art, info, { ImageTransparency = 0 }):Play()
			TweenService:Create(shade, info, { BackgroundTransparency = 0 }):Play()
			TweenService:Create(logo, info, { Position = UDim2.fromScale(0.5, Rules.Cover.LogoY) }):Play()
			return true
		end)
	end

	-----------------------------------------------------------------
	-- o logo (no lugar do logo do título)
	-----------------------------------------------------------------
	local L = Rules.Logo
	local scales: { UIScale } = {}
	local function scaled(target: GuiObject)
		table.insert(scales, make("UIScale", { Parent = target }))
	end
	-- a última palavra fica sozinha embaixo: "ROUBE A" / "AVENIDA"
	local word, rest = string.match(text.GAME_NAME, "^(.+)%s+(%S+)$")
	logo = box({ Name = "Logo", AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, L.Y), Size = UDim2.fromOffset(L.W, L.H), Rotation = L.Rotation, BackgroundTransparency = 1, ZIndex = 20, Parent = front })
	local function line(name: string, at: any, down: number, said: string, color: Color3, thickness: number?)
		label({ Name = name, Position = UDim2.fromOffset(at.X, at.Y + down), Size = UDim2.fromOffset(at.W, at.H), Text = said, TextColor3 = color, ZIndex = 20, Parent = logo }, thickness)
	end
	line("Line1", L.Line1, 0, word or text.GAME_NAME, GOLD, 8)
	line("Line2Back", L.Line2, 0, rest or "", RED, 8)
	line("Line2Side", L.Line2, L.Side, rest or "", RED, 8)
	line("Line2", L.Line2, 0, rest or "", WHITE)
	local stamp = box({ Name = "Stamp", AnchorPoint = MIDDLE, Position = UDim2.fromOffset(L.Stamp.X, L.Stamp.Y), Size = UDim2.fromOffset(L.Stamp.W, L.Stamp.H), Rotation = L.Stamp.Rotation, BackgroundColor3 = RED, ZIndex = 21, Parent = logo },
		{ corner(14), stroke(5) })
	label({ Position = UDim2.new(0, 8, 0, 4), Size = UDim2.new(1, -16, 1, -8), Text = text.STAMP, Font = TITLE_FONT, ZIndex = 22, Parent = stamp }, 3)
	scaled(logo)

	-----------------------------------------------------------------
	-- a barra: a rua por onde o saco foge até a casa, com a viatura atrás
	-----------------------------------------------------------------
	local width = Rules.BarWidth(options.size.X, options.size.Y)
	local rail = box({ Name = "Barra", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0.7), Size = UDim2.fromOffset(width, BAR_H), BackgroundColor3 = NIGHT, ZIndex = 20, Parent = front }, { corner(BAR_H / 2), stroke(5) })
	local track = box({ Name = "Trilho", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 20, Parent = rail })
	for i = 1, 7 do
		box({ AnchorPoint = MIDDLE, Position = UDim2.fromScale(i / 8, 0.5), Size = UDim2.new(0, 26, 0, 5), BackgroundColor3 = hex("#56609A"), ZIndex = 20, Parent = track }, { corner(3) })
	end
	local fill = box({ Name = "Cheio", Size = UDim2.new(0, BAR_H, 1, 0), BackgroundColor3 = WHITE, ZIndex = 21, Parent = rail }, {
		corner(BAR_H / 2), make("UIGradient", { Rotation = 90, Color = ColorSequence.new({ ColorSequenceKeypoint.new(0, hex("#FFF0A0")), ColorSequenceKeypoint.new(0.35, hex("#FFCE22")), ColorSequenceKeypoint.new(1, hex("#F08C00")) }) }),
	})
	-- quem anda em cima da barra (recortado na ponta esquerda: a viatura entra em cena atrás do saco)
	local ride = box({ Name = "Corrida", AnchorPoint = Vector2.new(0, 1), Position = UDim2.fromOffset(-14, 12), Size = UDim2.new(1, 14 + ICON / 2, 0, RIDE_H), BackgroundTransparency = 1, ClipsDescendants = true, ZIndex = 22, Parent = rail })
	local house = box({ Name = "Casa", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(1, -34, 0, 12), Size = UDim2.fromOffset(92, 92), BackgroundTransparency = 1, ZIndex = 21, Parent = rail })
	local car, red, blue = policeCar(ride)
	local bag = box({ Name = "Saco", AnchorPoint = Vector2.new(0.5, 1), Size = UDim2.fromOffset(ICON, ICON), BackgroundTransparency = 1, ZIndex = 23, Parent = ride })
	for _, pair in { { bag, "kit_i_malote", plainBag }, { house, "kit_i_casa", plainHouse } } :: { any } do
		local plain = pair[3](pair[1])
		local icon = picture(pair[2], { Name = "Icone", Size = UDim2.fromScale(1, 1), ScaleType = Enum.ScaleType.Fit, ZIndex = 24, Visible = false, Parent = pair[1] })
		if icon then
			table.insert(swaps, function()
				if not here(icon) then
					return false
				end
				icon.Visible = true
				plain.Visible = false
				return true
			end)
		end
	end
	local word1 = label({ Name = "Carregando", Position = UDim2.new(0, 10, 1, 10), Size = UDim2.new(0.6, 0, 0, 32), Text = text.LOADING, Font = TITLE_FONT, TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 20, Parent = rail }, 3)
	local percent = label({ Name = "Conta", AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, -10, 1, 10), Size = UDim2.new(0.3, 0, 0, 32), Text = "0%", Font = TITLE_FONT, TextColor3 = GOLD, TextXAlignment = Enum.TextXAlignment.Right, ZIndex = 20, Parent = rail }, 3)
	scaled(rail)

	-----------------------------------------------------------------
	-- a dica
	-----------------------------------------------------------------
	local card = box({ Name = "Dica", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -18), Size = UDim2.fromOffset(width, 76), BackgroundColor3 = PAPER, ZIndex = 20, Parent = front }, { corner(20) })
	local ring = stroke(5)
	ring.Parent = card
	local tip = label({ Name = "Texto", Position = UDim2.fromOffset(28, 20), Size = UDim2.new(1, -56, 1, -32), TextColor3 = INK, TextWrapped = true, ZIndex = 23, Parent = card })
	make("UITextSizeConstraint", { MaxTextSize = 27, Parent = tip })
	local tag = box({ Name = "Etiqueta", AnchorPoint = MIDDLE, Position = UDim2.fromOffset(64, -5), Size = UDim2.fromOffset(92, 34), Rotation = -5, BackgroundColor3 = GOLD, ZIndex = 24, Parent = card }, { corner(10), stroke(4) })
	label({ Position = UDim2.fromOffset(6, 3), Size = UDim2.new(1, -12, 1, -6), Text = text.TIP, Font = TITLE_FONT, TextColor3 = INK, ZIndex = 25, Parent = tag })
	scaled(card)
	-- o cartão com o traço do kit (as mesmas contas do Skin: canto 32 na imagem, 14 px de sobra)
	local k = 20 / 32
	local pieces: { any } = {}
	for name, color in { kit_lisa = PAPER, kit_aro = INK } do
		local piece = picture(name, { ImageColor3 = color, ScaleType = Enum.ScaleType.Slice, SliceCenter = Rect.new(46, 46, 130, 98), SliceScale = k, Visible = false,
			Position = UDim2.fromOffset(-14 * k, -14 * k), Size = UDim2.new(1, 28 * k, 1, 28 * k), ZIndex = if name == "kit_aro" then 22 else 21, Parent = card })
		if piece then
			table.insert(pieces, piece)
		end
	end
	if #pieces == 2 then
		table.insert(swaps, function()
			if not (here(pieces[1]) and here(pieces[2])) then
				return false
			end
			pieces[1].Visible, pieces[2].Visible = true, true
			card.BackgroundTransparency, ring.Enabled = 1, false
			return true
		end)
	end

	-----------------------------------------------------------------
	-- viva
	-----------------------------------------------------------------
	local view: any = { Back = back, Front = front, Images = {} }
	for _, d in back:GetDescendants() do
		if d:IsA("ImageLabel") then
			table.insert(view.Images, d)
		end
	end
	for _, d in front:GetDescendants() do
		if d:IsA("ImageLabel") then
			table.insert(view.Images, d)
		end
	end

	function view.Arrived(id: string)
		arrived[id] = true
	end

	function view.Resize(size: Vector2)
		width = Rules.BarWidth(size.X, size.Y)
		local value = Rules.Scale(size.X, size.Y)
		for _, scale in scales do
			scale.Scale = value
		end
		-- em pé sobra altura: a dica cresce para duas linhas
		local tall = size.Y > size.X
		fitCity(size)
		if dots then
			local by = size.Y / 720
			dots.Size, dots.TileSize = UDim2.new(1, 0, 0, math.floor(180 * by)), UDim2.fromOffset(math.floor(46 * by), math.floor(180 * by))
		end
		rail.Size = UDim2.fromOffset(width, BAR_H)
		card.Size = UDim2.fromOffset(width, if tall then 112 else 76)
		card.Position = UDim2.new(0.5, 0, 1, if tall then -math.floor(size.Y * 0.06) else -math.floor(18 * value))
	end
	view.Resize(options.size)

	local lastTip = 0
	function view.Step(seconds: number, shown: number, index: number, calm: boolean?)
		local quiet = still or calm == true
		for i = #swaps, 1, -1 do
			if swaps[i]() then
				table.remove(swaps, i)
			end
		end
		local head = math.max(BAR_H, math.floor(width * shown))
		fill.Size = UDim2.new(0, head, 1, 0)
		-- o saco para na porta de casa
		local x = 14 + math.min(head - BAR_H / 2, width - 34)
		local hop = if quiet then 0 else math.abs(math.sin(seconds * 9))
		bag.Position = UDim2.new(0, x, 1, -10 - 9 * hop)
		bag.Rotation = if quiet then 0 else math.sin(seconds * 9) * 7
		car.Position = UDim2.new(0, x - CAR_GAP - (if quiet then 0 else 5 * math.sin(seconds * 1.7)), 1, -11 - (if quiet then 0 else math.floor(seconds * 14) % 2))
		local lit = quiet or math.floor(seconds * 2.5) % 2 == 0
		red.BackgroundColor3 = if lit then RED else hex("#6E1430")
		blue.BackgroundColor3 = if lit and not quiet then hex("#16326E") else BLUE
		percent.Text = `{math.floor(shown * 100)}%`
		word1.Text = text.LOADING .. (if quiet then "..." else string.rep(".", math.floor(seconds * 2.5) % 4))
		if not quiet then
			if rays then
				rays.Rotation = seconds * 5 % 360
			end
			dashes.Position = UDim2.new(0, -(seconds * 150 % 120), 0.18, 0)
		end
		if index ~= lastTip then
			tip.Text = text.TIPS[index] or ""
			if lastTip ~= 0 and not quiet then -- a dica nova entra com um pulinho da etiqueta
				tag.Rotation = 8
				TweenService:Create(tag, TweenInfo.new(0.35, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Rotation = -5 }):Play()
			end
			lastTip = index
		end
	end

	-- some inteira, sem mostrar o que está por baixo peça por peça
	function view.Fade(seconds: number)
		local info = TweenInfo.new(seconds, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
		TweenService:Create(logo, TweenInfo.new(seconds, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Position = UDim2.fromScale(0.5, L.Y) }):Play() -- na troca o logo cai no do título
		for _, gui in { back, front } do
			local group = make("CanvasGroup", { Name = "Tudo", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1 })
			for _, child in gui:GetChildren() do
				child.Parent = group
			end
			group.Parent = gui
			TweenService:Create(group, info, { GroupTransparency = 1 }):Play()
		end
		sky.Active = false
	end

	function view.Destroy()
		back:Destroy()
		front:Destroy()
	end

	front.Parent = parent
	back.Parent = parent
	return view
end

return LoadingView
