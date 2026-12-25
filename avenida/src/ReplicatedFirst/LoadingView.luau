--[[
	LoadingView (ModuleScript em ReplicatedFirst): o desenho da tela de carregamento. O Loading.client é quem manda nela.
	É o letreiro da praça no fim de tarde, com as letras apagadas, e elas acendem uma por uma: são a barra. A foto (art/capa/entrada.py) é da
	mesma câmera em que a cena de abertura e o título começam, então na saída ela vira o jogo no lugar. Enquanto as imagens não chegam (ou se
	falharem), o céu é um degradê com as cores da foto e o nome acende do mesmo jeito, em texto, no lugar do letreiro.
	  view = LoadingView.Build(parent, { images, letters, lang, season, size, still })
	  view.Step(segundos, de 0 a 1, dica, parada)   view.Arrived(id): a imagem baixou   view.Fade(segundos)   view.Destroy()
	images = LoadingImages (nome -> id, escrito pelo build.py); letters = LoadingLetters (onde fica cada letra, escrito pelo entrada.py)
	Duas telas: a de trás cobre tudo (até o recorte da câmera do celular); a da frente respeita as bordas, como a do título.
]]

local TweenService = game:GetService("TweenService")

local Rules = require(script.Parent:WaitForChild("LoadingRules"))

local LoadingView = {}

local WHITE = Color3.new(1, 1, 1)
local INK, GOLD = Color3.fromHex("#150F2B"), Color3.fromHex("#FFD438")
local OFF = { "#5B4A78", "#75698F" } -- as letras apagadas do texto, por linha
local ON = { "#FFD438", "#FFF6EA" }
local FLAKES = 34 -- a neve que cai na frente da foto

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

local function clear(class: string, props: { [string]: any }, children: { Instance }?): any
	props.BackgroundTransparency = 1
	props.BorderSizePixel = 0
	return make(class, props, children)
end

-- um número de 0 a 1 que parece sorteado, mas é sempre o mesmo para o mesmo i
local function pick(i: number, salt: number): number
	local v = math.sin(i * 12.9898 + salt * 78.233) * 43758.5453
	return v - math.floor(v)
end

export type Options = { images: { [string]: string }, letters: any, lang: string, season: string, size: Vector2, still: boolean? }

function LoadingView.Build(parent: Instance, options: Options): any
	local lang = if options.letters and options.letters[options.lang] then options.lang else "en"
	local text = (Rules.Text :: any)[options.lang] or Rules.Text.en
	local map = options.letters
	local letters = map[lang]
	local still = options.still == true
	local arrived: { [string]: boolean } = {}

	local back = make("ScreenGui", { Name = "EntradaFundo", ResetOnSpawn = false, ScreenInsets = Enum.ScreenInsets.None, DisplayOrder = 100, ZIndexBehavior = Enum.ZIndexBehavior.Sibling })
	local front = make("ScreenGui", { Name = "EntradaCarregando", ResetOnSpawn = false, IgnoreGuiInset = true, DisplayOrder = 101, ZIndexBehavior = Enum.ZIndexBehavior.Sibling })

	-----------------------------------------------------------------
	-- o céu, com as cores da foto, e a foto
	-----------------------------------------------------------------
	local sky = make("Frame", { Name = "Ceu", Size = UDim2.fromScale(1, 1), BackgroundColor3 = WHITE, BorderSizePixel = 0, Active = true, ZIndex = 1, Parent = back }, {
		make("UIGradient", { Rotation = 90, Color = ColorSequence.new({
			ColorSequenceKeypoint.new(0, Color3.fromHex("#7B68F3")), ColorSequenceKeypoint.new(0.28, Color3.fromHex("#B07EEA")), ColorSequenceKeypoint.new(0.5, Color3.fromHex("#E58EB1")),
			ColorSequenceKeypoint.new(0.72, Color3.fromHex("#FBA7A0")), ColorSequenceKeypoint.new(0.84, Color3.fromHex("#5A3A5E")), ColorSequenceKeypoint.new(1, Color3.fromHex("#2A1E48")),
		}) }),
	})
	local photo = clear("Frame", { Name = "Foto", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), ZIndex = 2, Parent = sky })
	local function picture(name: string, props: { [string]: any }): ImageLabel?
		local id = options.images[name]
		if type(id) ~= "string" or id == "" then
			return nil
		end
		props.Name = name
		props.Image = id
		props.ImageTransparency = 1
		props.Parent = photo
		return clear("ImageLabel", props)
	end
	local halves = {
		picture(Rules.Image(lang, options.season, 1), { Size = UDim2.fromScale(map.Half, 1), ZIndex = 2 }),
		picture(Rules.Image(lang, options.season, 2), { Position = UDim2.fromScale(map.Split, 0), Size = UDim2.fromScale(map.Half, 1), ZIndex = 3 }),
	}
	local lamps: { ImageLabel } = {}
	for i, p in letters do
		local lamp = picture(Rules.Image(lang, options.season, "letras"), {
			Position = UDim2.fromScale(p[2], p[3]), Size = UDim2.fromScale(p[4], p[5]), ImageRectOffset = Vector2.new(p[6], p[7]), ImageRectSize = Vector2.new(p[8], p[9]), ZIndex = 4,
		})
		if lamp then
			lamps[i] = lamp
		end
	end
	local complete = halves[1] ~= nil and halves[2] ~= nil and #lamps == #letters -- sem uma delas, fica o nome em texto

	-----------------------------------------------------------------
	-- o nome em texto, no lugar do letreiro
	-----------------------------------------------------------------
	local plain = make("CanvasGroup", { Name = "Nome", BackgroundTransparency = 1, Size = UDim2.fromScale(1, 1), ZIndex = 5, Parent = photo })
	local lines: { any } = {}
	do
		local first, last = string.match(text.GAME_NAME, "^(.+)%s+(%S+)$")
		for row, said in { first or text.GAME_NAME, last or "" } do
			local x0, y0, x1, y1 = 1, 1, 0, 0
			for _, p in letters do
				if p[1] == row - 1 then
					x0, y0, x1, y1 = math.min(x0, p[2]), math.min(y0, p[3]), math.max(x1, p[2] + p[4]), math.max(y1, p[3] + p[5])
				end
			end
			local label = clear("TextLabel", {
				Name = "Linha" .. row, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale((x0 + x1) / 2, (y0 + y1) / 2), Size = UDim2.fromScale((x1 - x0) / 2, (y1 - y0) * 0.47),
				Rotation = 5, Font = Enum.Font.Bangers, TextScaled = true, RichText = true, Text = "", TextColor3 = WHITE, ZIndex = 5, Parent = plain,
			}, { make("UIStroke", { Color = INK, Thickness = 3, LineJoinMode = Enum.LineJoinMode.Round }), make("UIScale", { Scale = 2 }) }) -- o TextScaled para em 100 px
			lines[row] = { label = label, said = said }
		end
	end
	local function write(lit: number)
		for row, line in lines do
			local out = {}
			for _, code in utf8.codes(line.said) do
				local letter = utf8.char(code)
				if letter ~= " " then
					lit -= 1
					letter = `<font color="{if lit >= 0 then ON[row] else OFF[row]}">{letter}</font>`
				end
				table.insert(out, letter)
			end
			line.label.Text = table.concat(out)
		end
	end
	write(0)

	-----------------------------------------------------------------
	-- a neve, a sombra de baixo e a dica
	-----------------------------------------------------------------
	local flakes: { any } = {}
	if options.season == "neve" and not still then
		for i = 1, FLAKES do
			local near = pick(i, 1)
			flakes[i] = {
				part = make("Frame", { Name = "Floco", AnchorPoint = Vector2.new(0.5, 0.5), BackgroundColor3 = WHITE, BackgroundTransparency = 0.5 - 0.35 * near, BorderSizePixel = 0, ZIndex = 6, Parent = sky },
					{ make("UICorner", { CornerRadius = UDim.new(0.5, 0) }) }),
				x = pick(i, 2), y = pick(i, 3), fall = 0.05 + 0.1 * near, sway = 0.006 + 0.012 * pick(i, 4), turn = 0.5 + pick(i, 5), size = 0.004 + 0.007 * near,
			}
		end
	end
	make("Frame", { Name = "Sombra", AnchorPoint = Vector2.new(0, 1), Position = UDim2.fromScale(0, 1), Size = UDim2.fromScale(1, 0.26), BackgroundColor3 = INK, BorderSizePixel = 0, ZIndex = 7, Parent = sky }, {
		make("UIGradient", { Rotation = 90, Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.6, 0.45), NumberSequenceKeypoint.new(1, 0.15) }) }),
	})
	local scales: { UIScale } = {}
	local foot = clear("Frame", { Name = "Dica", AnchorPoint = Vector2.new(0.5, 1), ZIndex = 20, Parent = front }, { make("UIScale", {}) })
	table.insert(scales, foot:FindFirstChildOfClass("UIScale"))
	local tip = clear("TextLabel", {
		Name = "Texto", Size = UDim2.fromScale(1, 1), Font = Enum.Font.FredokaOne, TextSize = 25, TextWrapped = true, RichText = true, TextColor3 = WHITE,
		TextYAlignment = Enum.TextYAlignment.Bottom, Text = "", ZIndex = 20, Parent = foot,
	}, { make("UIStroke", { Color = INK, Thickness = 2, Transparency = 0.35, LineJoinMode = Enum.LineJoinMode.Round }) })
	local B = Rules.Beta
	local beta = clear("TextLabel", {
		Name = "Beta", AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, -B.Right, 0, B.Top), Size = UDim2.fromOffset(B.W, B.H), Font = Enum.Font.FredokaOne, TextSize = B.Size, TextColor3 = WHITE,
		TextTransparency = B.Clear, TextXAlignment = Enum.TextXAlignment.Right, Text = text.STAMP, ZIndex = 20, Parent = front,
	}, { make("UIScale", {}) })
	table.insert(scales, beta:FindFirstChildOfClass("UIScale"))

	-----------------------------------------------------------------
	-- viva
	-----------------------------------------------------------------
	local view: any = { Back = back, Front = front, Images = {} }
	for _, d in photo:GetChildren() do
		if d:IsA("ImageLabel") then
			table.insert(view.Images, d)
		end
	end

	function view.Arrived(id: string)
		arrived[id] = true
	end

	function view.Resize(size: Vector2)
		local w, h = Rules.Frame(size.X, size.Y, map.Aspect)
		photo.Size = UDim2.fromOffset(math.ceil(w), math.ceil(h))
		local value = Rules.Scale(size.X, size.Y)
		for _, scale in scales do
			scale.Scale = value
		end
		local tall = size.Y > size.X -- em pé a dica fica em duas linhas
		foot.Position = UDim2.new(0.5, 0, 1, if tall then -math.floor(size.Y * 0.07) else -math.floor(22 * value))
		foot.Size = UDim2.fromOffset(math.min(860, (size.X - 40) / value), if tall then 84 else 40)
		for _, flake in flakes do
			local px = math.max(2, math.floor(flake.size * size.Y + 0.5))
			flake.part.Size = UDim2.fromOffset(px, px)
		end
	end
	view.Resize(options.size)

	local onAt: { number } = {}
	local shownAt: number? = nil -- quando a foto entrou
	local lastLit, lastTip, tipAt = 0, 0, 0
	function view.Step(seconds: number, shown: number, index: number, calm: boolean?)
		local quiet = still or calm == true
		local lit = Rules.Lit(shown, #letters)
		for i = #onAt + 1, lit do
			onAt[i] = seconds
		end
		if not shownAt and complete then
			local all = arrived[lamps[1].Image] == true
			for _, half in halves do
				all = all and arrived[(half :: ImageLabel).Image] == true
			end
			if all then
				shownAt = seconds
			end
		end
		local here = if not shownAt then 0 elseif quiet then 1 else math.min(1, (seconds - shownAt) / 0.35)
		for _, half in halves do
			(half :: ImageLabel).ImageTransparency = 1 - here
		end
		plain.GroupTransparency = here
		plain.Visible = here < 1
		for i, lamp in lamps do
			lamp.ImageTransparency = 1 - (if onAt[i] then Rules.Glow(seconds - onAt[i], quiet) * here else 0)
		end
		if lit ~= lastLit then
			lastLit = lit
			write(lit)
		end
		for _, flake in flakes do
			flake.part.Visible = not quiet
			flake.part.Position = UDim2.fromScale((flake.x + math.sin(seconds * flake.turn + flake.y * 6) * flake.sway - seconds * 0.008) % 1, (flake.y + seconds * flake.fall) % 1.06 - 0.03)
		end
		if index ~= lastTip then
			tip.Text = `<font color="#{GOLD:ToHex()}">{text.TIP}</font>  {text.TIPS[index] or ""}`
			tipAt = if lastTip == 0 then -1 else seconds
			lastTip = index
		end
		tip.TextTransparency = if quiet then 0 else 1 - math.clamp((seconds - tipAt) / 0.3, 0, 1)
	end

	-- some inteira, sem mostrar o que está por baixo peça por peça; o texto vai antes, para a foto virar o jogo sozinha
	function view.Fade(seconds: number)
		local info = TweenInfo.new(seconds, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut)
		for gui, time in { [back] = info, [front] = TweenInfo.new(seconds * 0.4) } :: { [any]: TweenInfo } do
			local group = make("CanvasGroup", { Name = "Tudo", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1 })
			for _, child in gui:GetChildren() do
				child.Parent = group
			end
			group.Parent = gui
			TweenService:Create(group, time, { GroupTransparency = 1 }):Play()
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
