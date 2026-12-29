--[[
	Skin (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Veste botões e cartões no estilo "Calçadão" (Config.UI.Kit): o corpo em degradê com o brilho no alto, a beirada mais escura embaixo (o botão afunda
	nela) e o contorno grosso. É tudo Frame, UICorner e UIGradient em volta do MESMO objeto: aparece na hora, sem esperar imagem. Só o balão de fala
	continua sendo do kit desenhado (avenida/art/kit/pecas.py). Quem monta as telas continua igual: o botão e o cartão nascem com UICorner e UIStroke.
	  Skin.Dress(objeto, opções)  veste. Opções:
	      Kind   "chapa" (botão e cartão), "painel" (só o contorno, sem corpo) ou "balao" (fala: espera as imagens chegarem)
	      Button = true: o botão, que afunda. O cartão também tem a beirada, mas não se mexe
	      Tone   = um tom do Config.UI.Kit.Tones ("Raro", "Epico"...) no lugar da cor do objeto
	  Skin.Tone(objeto, tom)      troca o tom de quem já está vestido (um nome do Tones, ou uma cor)
	  Skin.Fade(objeto, t)        a transparência do fundo, vestido ou não; Skin.FadeOut(objeto, info): some aos poucos
	  Skin.When(função)           chama a função quando as imagens que as telas usam chegarem (ou já, se chegaram)
	  Skin.Sink(objeto, px, info) o conteúdo desceu px: a beirada fica no lugar
	A cor continua sendo o BackgroundColor3 do objeto e a do contorno a Color do UIStroke: mudar as duas pinta o vestido.
]]

local ContentProvider = game:GetService("ContentProvider")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))

local Skin = {}

type Options = { Kind: string?, Button: boolean?, Tone: string? }
type Look = {
	Target: GuiObject, Stroke: UIStroke?, Alpha: number, Button: boolean, Lip: number,
	Fill: Frame?, Shade: UIGradient?, Foot: Frame?, Light: Frame?, Art: { ImageLabel }, Pair: { Color3 }?, Mid: Color3?, -- Pair: o tom pedido; Mid: a cor que o objeto tem com ele
}

local K = Config.UI.Kit
local CARD = K.Card
-- o balão, cortado em nove. As contas do art/kit/pecas.py (test_kit.py confere): tamanho da imagem, a borda que não estica (Edge) e quanto ela passa do
-- retângulo (Over), por lado: esquerda, cima, direita, baixo. Radius: o canto redondo na imagem
local KINDS: { [string]: any } = {
	balao = { Fill = "kit_balao", Ring = "kit_balao_aro", W = 208, H = 168, Edge = { 86, 48, 48, 74 }, Over = { 14, 14, 14, 38 }, Radius = 32 },
}
local NEEDED = { "kit_balao", "kit_balao_aro", "toy_cartela", "toy_sombra", "toy_xis" }
-- não fazem falta para vestir, mas já ficam baixadas para a hora em que aparecem
local WARM = { "toy_ficha", "toy_chama", "toy_dobro", "toy_foto_pastelaria", "toy_foto_pastelaria_en", "mi_ondas", "mi_brilho", "calcadao_ondas", "kit_estouro", "kit_i_estrela", "toy_foto", "toy_pino", "toy_rua", "toy_corrente", "toy_etiqueta", "toy_rabisco", "toy_barra", "toy_barra_aro", "toy_barra_vidro", "toy_geleia", "toy_setas", "toy_medalha", "toy_bussola", "toy_seta", "toy_botao", "toy_anel", "toy_miolo", "toy_mao", "toy_niveis" }
local MIN_RADIUS = 8 -- canto menor que isto é tracinho de enfeite, não cartão
local MAX_RADIUS = 60 -- maior que isto é disco ou pílula (o canto 999), não cartão; e a moldura do balão nunca cresce mais que a deste canto
local TRIES, RETRY = 4, 6 -- quantas vezes tenta baixar as imagens, e de quantos em quantos segundos
local WHITE = Color3.new(1, 1, 1)

Skin.On = false -- as imagens chegaram
-- quem espera as imagens e quem já está vestido; sai da lista quando o objeto é destruído
local waiting: { [GuiObject]: Options } = {}
local looks: { [GuiObject]: Look } = {}
local later: { () -> () } = {}

local function forget(target: GuiObject)
	target.Destroying:Connect(function()
		waiting[target] = nil
		looks[target] = nil
	end)
end

---------------------------------------------------------------------
-- As cores
---------------------------------------------------------------------
-- a beirada de baixo: a mesma cor, mais escura e mais forte (o amarelo vai para o laranja: escurecido, ele vira lama)
function Skin.Deep(color: Color3): Color3
	local h, s, v = color:ToHSV()
	if h > 0.09 and h < 0.18 then
		return Color3.fromHSV(h - 0.035, math.min(1, s + 0.1), v * 0.9)
	end
	return Color3.fromHSV(h, math.min(1, s * 1.1), v * 0.64)
end

-- as peças brancas de imagem são um pouco cinza (TINGE no pecas.py), para a luz ter para onde subir: a tinta compensa, e a cor na tela é a pedida
function Skin.Tint(color: Color3): Color3
	local k = 1 / 0.96
	return Color3.new(math.min(1, color.R * k), math.min(1, color.G * k), math.min(1, color.B * k))
end

-- o degradê de uma cor: a de cima (mais clara) e a de baixo (mais forte)
function Skin.Pair(color: Color3): (Color3, Color3)
	local h, s, v = color:ToHSV()
	local top = Color3.fromHSV(h, s * 0.8, math.min(1, v * 1.12))
	if s < 0.3 and v > 0.8 then -- papel e branco: embaixo só um pouco mais quente
		return top, Color3.fromHSV(h, s * 1.4, v * 0.955)
	elseif h > 0.09 and h < 0.18 then
		return top, Color3.fromHSV(h - 0.022, math.min(1, s * 1.06), v * 0.97)
	end
	return top, Color3.fromHSV(h, math.min(1, s * 1.08), v * 0.84)
end

local function faded(color: Color3): boolean -- cinza (indisponível): sem o brilho
	local _, s, v = color:ToHSV()
	return s < 0.32 and v < 0.75
end

local function paint(look: Look)
	local color, alpha = look.Target.BackgroundColor3, look.Alpha
	local fill, foot, light = look.Fill, look.Foot, look.Light
	if fill and look.Shade then
		local top, bottom = Skin.Pair(color)
		local pair = look.Pair
		if pair then
			top, bottom = pair[1], pair[2]
		end
		look.Shade.Color = ColorSequence.new(top, bottom)
		fill.BackgroundTransparency = alpha
		if foot then
			foot.BackgroundColor3, foot.BackgroundTransparency = Skin.Deep(bottom), alpha
		end
		if light then
			light.BackgroundTransparency = alpha
			light.Visible = not faded(color)
		end
	end
	for i, image in look.Art do -- o balão: o corpo e o contorno
		if i == 1 then
			image.ImageColor3, image.ImageTransparency = Skin.Tint(color), alpha
		else
			image.ImageColor3 = if look.Stroke then look.Stroke.Color else Color3.new()
			image.Visible = look.Stroke == nil or look.Stroke.Enabled
		end
	end
end

---------------------------------------------------------------------
-- Vestir
---------------------------------------------------------------------
local function layer(target: GuiObject, name: string, corner: UDim, position: UDim2, size: UDim2): Frame
	local frame = Instance.new("Frame")
	frame.Name = name
	frame.BorderSizePixel = 0
	frame.Position, frame.Size = position, size
	frame.ZIndex = 0 -- embaixo do conteúdo
	local round = Instance.new("UICorner")
	round.CornerRadius = corner
	round.Parent = frame
	frame.Parent = target
	return frame
end

local function gradient(parent: Instance, colors: ColorSequence?, alphas: NumberSequence?): UIGradient
	local shade = Instance.new("UIGradient")
	shade.Rotation = 90
	if colors then
		shade.Color = colors
	end
	if alphas then
		shade.Transparency = alphas
	end
	shade.Parent = parent
	return shade
end

local function cornerOf(target: Instance): UDim
	local corner = target:FindFirstChildOfClass("UICorner")
	return if corner then corner.CornerRadius else UDim.new()
end

-- o corpo: a beirada escura (o objeto inteiro), o degradê por cima (menos a beirada) e o brilho no alto
local function build(look: Look)
	local target = look.Target
	local corner = cornerOf(target)
	local height = target.Size.Y
	local tall = if height.Scale == 0 and height.Offset > 0 then height.Offset else nil
	look.Lip = if tall then math.clamp(math.floor(tall * CARD.Lip + 0.5), if tall < 24 then 2 else CARD.LipMin, CARD.LipMax) else CARD.LipMax - 1
	look.Foot = layer(target, "SkinFoot", corner, UDim2.new(), UDim2.fromScale(1, 1))
	local fill = layer(target, "SkinFill", corner, UDim2.new(), UDim2.new(1, 0, 1, -look.Lip))
	fill.BackgroundColor3 = WHITE
	look.Fill, look.Shade = fill, gradient(fill)
	local inset = 4
	local gloss = if tall then UDim.new(0, math.min(CARD.Gloss, math.floor(tall * CARD.ShineH))) else UDim.new(CARD.ShineH * 0.6, 0)
	local light = layer(target, "SkinLight", UDim.new(corner.Scale, math.max(0, corner.Offset - inset)), UDim2.fromOffset(inset, inset), UDim2.new(UDim.new(1, -2 * inset), gloss))
	light.BackgroundColor3 = WHITE
	gradient(light, nil, NumberSequence.new(CARD.Shine, 1 - (1 - CARD.Shine) * 0.55))
	look.Light = light
end

-- o balão: a imagem cortada em nove em volta do objeto
local function slice(look: Look, name: string, image: string, kind: any, scale: number)
	local over, edge = kind.Over, kind.Edge
	local label = Instance.new("ImageLabel")
	label.Name = name
	label.BackgroundTransparency = 1
	label.Image = AssetIds[image] or "" -- sem o ID ainda: a imagem fica vazia, a tela não para
	label.ScaleType = Enum.ScaleType.Slice
	label.SliceCenter = Rect.new(edge[1], edge[2], kind.W - edge[3], kind.H - edge[4])
	label.SliceScale = scale
	label.Position = UDim2.fromOffset(-over[1] * scale, -over[2] * scale)
	label.Size = UDim2.new(1, (over[1] + over[3]) * scale, 1, (over[2] + over[4]) * scale)
	label.ZIndex = 0
	label.Parent = look.Target
	table.insert(look.Art, label)
end

local function dress(target: GuiObject, options: Options)
	if looks[target] then
		return
	end
	local kind = options.Kind or "chapa"
	local stroke: UIStroke? = nil
	for _, child in target:GetChildren() do
		if child:IsA("UIStroke") and child.Name ~= "Focus" and child.ApplyStrokeMode == Enum.ApplyStrokeMode.Border then
			stroke = child
			break
		end
	end
	local look: Look = { Target = target, Stroke = stroke, Alpha = target.BackgroundTransparency, Button = options.Button == true, Lip = 0, Art = {} }
	looks[target] = look
	if KINDS[kind] then
		local scale = math.min(cornerOf(target).Offset, MAX_RADIUS) / KINDS[kind].Radius
		slice(look, "SkinFill", KINDS[kind].Fill, KINDS[kind], scale)
		slice(look, "SkinRing", KINDS[kind].Ring, KINDS[kind], scale)
		target.BackgroundTransparency = 1
		if stroke then
			stroke.Transparency = 1
		end
	elseif kind ~= "painel" and look.Alpha < 1 then
		build(look)
		target.BackgroundTransparency = 1
	end
	if options.Tone then
		Skin.Tone(target, options.Tone)
	end
	target:GetPropertyChangedSignal("BackgroundColor3"):Connect(function()
		if look.Mid ~= target.BackgroundColor3 then
			look.Pair = nil -- pintaram o objeto de outra cor: ela vale mais que o tom
		end
		paint(look)
	end)
	paint(look)
end

function Skin.Dress(target: GuiObject, options: Options?)
	local opts: Options = options or {}
	if looks[target] or waiting[target] then
		return
	end
	forget(target)
	if Skin.On or not KINDS[opts.Kind or "chapa"] then
		dress(target, opts)
	else
		waiting[target] = opts
	end
end

-- o cartão montado pelo UIKit.create: tem canto redondo e contorno de borda. Pílula, disco e tracinho ficam como são
function Skin.IsCard(target: Instance): boolean
	if not (target:IsA("Frame") or target:IsA("TextButton")) or target:FindFirstChildOfClass("UIListLayout") or target:FindFirstChildOfClass("UIPadding") then
		return false
	end
	local radius, size = cornerOf(target).Offset, target.Size
	local stroke = target:FindFirstChildOfClass("UIStroke")
	if not stroke or stroke.ApplyStrokeMode ~= Enum.ApplyStrokeMode.Border or radius < MIN_RADIUS or radius > MAX_RADIUS then
		return false
	end
	local function round(axis: UDim): boolean
		return axis.Scale == 0 and axis.Offset > 0 and radius * 2 >= axis.Offset
	end
	return not round(size.X) and not round(size.Y)
end

-- quantos objetos o Skin está guardando (a conferência olha se as telas fechadas saem da lista)
function Skin.Count(): number
	local n = 0
	for _ in looks do
		n += 1
	end
	return n
end

function Skin.Tone(target: GuiObject, tone: string | Color3)
	if type(tone) ~= "string" then
		target.BackgroundColor3 = tone :: Color3
		return
	end
	local pair = K.Tones[tone]
	local top, bottom = Color3.fromHex(pair[1]), Color3.fromHex(pair[2])
	target.BackgroundColor3 = top:Lerp(bottom, 0.5) -- a cor do objeto acompanha: quem ler acha a do meio
	local look = looks[target]
	if look then
		look.Pair, look.Mid = { top, bottom }, target.BackgroundColor3
		paint(look)
	end
end

function Skin.Fade(target: GuiObject, transparency: number)
	local look = looks[target]
	if look then
		look.Alpha = transparency
		paint(look)
	else
		target.BackgroundTransparency = transparency
	end
end

-- some aos poucos (o aviso que sai da tela): o fundo, o contorno e as camadas do vestido ou da plaquinha (Toy.Plate)
local LAYERS = { SkinFoot = true, SkinFill = true, SkinLight = true, Rim = true, Paper = true }
function Skin.FadeOut(target: GuiObject, info: TweenInfo)
	local function gone(object: Instance)
		if object:IsA("ImageLabel") then
			TweenService:Create(object, info, { ImageTransparency = 1 }):Play()
			return
		end
		TweenService:Create(object, info, { BackgroundTransparency = 1 }):Play()
		local stroke = object:FindFirstChildOfClass("UIStroke")
		if stroke then
			TweenService:Create(stroke, info, { Transparency = 1 }):Play()
		end
	end
	gone(target)
	for _, child in target:GetChildren() do
		if child:IsA("ImageLabel") or LAYERS[child.Name] then
			gone(child)
		end
	end
end

function Skin.HasFoot(target: GuiObject): boolean
	return Skin.Lip(target) ~= nil
end

-- quanto o botão desce até a beirada sumir (nil = não é um botão vestido)
function Skin.Lip(target: GuiObject): number?
	local look = looks[target]
	return if look and look.Button and look.Foot then look.Lip else nil
end

function Skin.Sink(target: GuiObject, px: number, info: TweenInfo)
	local look = looks[target]
	if look and look.Button and look.Foot then
		TweenService:Create(look.Foot, info, { Position = UDim2.fromOffset(0, -px) }):Play()
	end
end

---------------------------------------------------------------------
-- As imagens
---------------------------------------------------------------------
-- as imagens chegaram: veste os balões que estavam esperando e chama quem pediu para saber
function Skin.Enable()
	if Skin.On then
		return
	end
	Skin.On = true
	for target, options in waiting do
		local ok, err = pcall(dress, target, options)
		if not ok then
			warn("[Skin]", err)
		end
	end
	table.clear(waiting)
	for _, call in later do
		task.spawn(call)
	end
	table.clear(later)
end

function Skin.When(call: () -> ())
	if Skin.On then
		call()
	else
		table.insert(later, call)
	end
end

function Skin.Start()
	local ids = {}
	for _, name in NEEDED do
		local id = AssetIds[name]
		if not id then
			return -- o kit ainda não foi enviado: fica o desenho sem imagem
		end
		table.insert(ids, id)
	end
	task.spawn(function()
		for _ = 1, TRIES do
			local good = 0
			local ok = pcall(function()
				ContentProvider:PreloadAsync(ids, function(_, status: Enum.AssetFetchStatus)
					if status == Enum.AssetFetchStatus.Success then
						good += 1
					end
				end)
			end)
			if ok and good >= #ids then
				Skin.Enable()
				local extra = {}
				for _, name in WARM do
					if (AssetIds[name] or "") ~= "" then
						table.insert(extra, AssetIds[name])
					end
				end
				pcall(ContentProvider.PreloadAsync, ContentProvider, extra)
				return
			end
			task.wait(RETRY)
		end
	end)
end

return Skin
