--[[
	Skin (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Veste botões e cartões de plástico de brinquedo (avenida/art/telas3d, modelado no Blender): o corpo fofo com luz, a base mais escura
	embaixo, o risco de brilho e o contorno grosso. A aba e o balão de fala são do kit desenhado (avenida/art/kit/pecas.py). Quem monta as telas continua igual: o botão e o cartão nascem com UICorner e UIStroke, e o
	Skin troca o desenho por imagens em volta do MESMO objeto.
	  Skin.Dress(objeto, opções)  veste (ou espera as imagens chegarem). Opções:
	      Kind   "chapa" (botão e cartão), "aba" (aba de pasta), "balao" (fala) ou "painel" (só o contorno grosso)
	      Button = true: a base (onde o botão afunda) e o risco de luz
	      Top    = ZIndex do contorno (o normal é ficar embaixo do conteúdo)
	  Skin.Fade(objeto, t)        a transparência do fundo, vestido ou não; Skin.FadeOut(objeto, info): some aos poucos
	  Skin.When(função)           chama a função quando as imagens chegarem (ou já, se chegaram)
	  Skin.Sink(objeto, px, info) o conteúdo desceu px: a chapa de baixo e o contorno ficam no lugar
	A cor continua sendo o BackgroundColor3 do objeto e a do contorno a Color do UIStroke: mudar as duas pinta as imagens.
	Se alguma imagem não chegar (internet ruim, imagem recusada), nada é vestido e a tela fica com o desenho antigo, inteiro.
]]

local ContentProvider = game:GetService("ContentProvider")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))

local Skin = {}

type Options = { Kind: string?, Button: boolean?, Top: number? }
type Look = {
	Target: GuiObject, Stroke: UIStroke?, Focus: UIStroke?, Alpha: number,
	Fill: ImageLabel?, Foot: ImageLabel?, Ring: ImageLabel, Light: ImageLabel?, Home: { [ImageLabel]: UDim2 },
}

-- As contas do art/telas3d/pecas.py e do art/kit/pecas.py (test_kit.py confere): tamanho da imagem, a borda que não estica (Edge) e quanto ela passa do
-- retângulo (Over), por lado: esquerda, cima, direita, baixo. Radius: o canto redondo na imagem
local KINDS: { [string]: any } = {
	chapa = { Fill = "toy_base", Body = "toy_corpo", Ring = "toy_aro", W = 184, H = 152, Edge = { 56, 56, 56, 56 }, Over = { 12, 12, 12, 12 }, Radius = 36 },
	aba = { Fill = "kit_aba", Ring = "kit_aba_aro", W = 176, H = 144, Edge = { 46, 46, 46, 30 }, Over = { 14, 14, 14, 14 }, Radius = 32 },
	balao = { Fill = "kit_balao", Ring = "kit_balao_aro", W = 208, H = 168, Edge = { 86, 48, 48, 74 }, Over = { 14, 14, 14, 38 }, Radius = 32 },
	painel = { Ring = "toy_aro", W = 184, H = 152, Edge = { 56, 56, 56, 56 }, Over = { 12, 12, 12, 12 }, Radius = 36 },
}
Skin.Kinds = KINDS
local NEEDED = {
	"toy_base", "toy_corpo", "toy_aro", "toy_brilho", "kit_aba", "kit_aba_aro", "kit_balao", "kit_balao_aro",
	"toy_telhado", "toy_grama", "toy_parede", "toy_toldo", "toy_vitrine", "toy_topo", "toy_moldura", "toy_furos", "toy_faixa", "toy_cortica",
	"toy_placa", "toy_placa_aro", "toy_tubo", "toy_cheio", "toy_xis",
}
-- não fazem falta para vestir, mas já ficam baixadas para a hora em que aparecem
local WARM = { "kit_estouro", "kit_i_estrela", "toy_foto", "toy_pino", "toy_rua", "toy_corrente", "toy_etiqueta", "toy_cartela", "toy_parafuso", "toy_sombra", "toy_rabisco", "toy_barra", "toy_barra_aro", "toy_barra_vidro", "toy_geleia", "toy_setas", "toy_medalha", "toy_bussola", "toy_seta", "toy_botao", "toy_anel", "toy_miolo", "toy_mao", "toy_janela_1", "toy_janela_2", "toy_janela_3", "toy_janela_4", "toy_janela_5" }
local LIP = Config.UI.Motion.Lip
local MIN_RADIUS = 8 -- canto menor que isto é tracinho de enfeite, não cartão
local MAX_RADIUS = 60 -- maior que isto é disco ou pílula (o canto 999), não cartão; e a moldura nunca cresce mais que a deste canto
local TRIES, RETRY = 4, 6 -- quantas vezes tenta baixar as imagens, e de quantos em quantos segundos

Skin.On = false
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
-- a chapa de baixo: a mesma cor, mais escura e mais forte (o amarelo vai para o laranja, como no kit)
function Skin.Deep(color: Color3): Color3
	local h, s, v = color:ToHSV()
	if h > 0.09 and h < 0.18 then
		return Color3.fromHSV(h - 0.035, math.min(1, s + 0.1), v * 0.9)
	end
	return Color3.fromHSV(h, math.min(1, s * 1.1), v * 0.64)
end

-- as peças brancas são um pouco cinza (TINGE no pecas.py), para a luz ter para onde subir: a tinta compensa, e a cor na tela é a pedida
function Skin.Tint(color: Color3): Color3
	local k = 1 / 0.96
	return Color3.new(math.min(1, color.R * k), math.min(1, color.G * k), math.min(1, color.B * k))
end

local function faded(color: Color3): boolean -- cinza (indisponível): sem o risco de luz
	local _, s, v = color:ToHSV()
	return s < 0.32 and v < 0.7
end

local function paint(look: Look)
	local color, alpha = look.Target.BackgroundColor3, look.Alpha
	local plain = faded(color)
	if look.Fill then
		look.Fill.ImageColor3, look.Fill.ImageTransparency = Skin.Tint(color), alpha
	end
	if look.Foot then
		look.Foot.ImageColor3, look.Foot.ImageTransparency = Skin.Tint(Skin.Deep(color)), alpha
	end
	if look.Light then
		look.Light.ImageTransparency = 0.45 + 0.55 * alpha
		look.Light.Visible = not plain
	end
	local stroke, focus = look.Stroke, look.Focus
	look.Ring.ImageColor3 = if focus and focus.Enabled then Color3.new(1, 1, 1) elseif stroke then stroke.Color else Color3.new()
	look.Ring.Visible = stroke == nil or stroke.Enabled
end

---------------------------------------------------------------------
-- Vestir
---------------------------------------------------------------------
-- a imagem cortada em nove em volta do objeto; scale: pixels da tela por pixel da imagem; tall: a parte da altura que ela cobre
local function slice(look: Look, name: string, image: string, kind: any, scale: number, tall: number, z: number): ImageLabel
	local over, edge = kind.Over, kind.Edge
	local label = Instance.new("ImageLabel")
	label.Name = name
	label.BackgroundTransparency = 1
	label.Image = AssetIds[image] or "" -- sem o ID ainda: a imagem fica vazia, a tela não para
	label.ScaleType = Enum.ScaleType.Slice
	label.SliceCenter = Rect.new(edge[1], edge[2], kind.W - edge[3], kind.H - edge[4])
	label.SliceScale = scale
	label.Position = UDim2.fromOffset(-over[1] * scale, -over[2] * scale)
	label.Size = UDim2.new(1, (over[1] + over[3]) * scale, tall, (over[2] + over[4]) * scale)
	label.ZIndex = z
	label.Parent = look.Target
	look.Home[label] = label.Position
	return label
end

local function radiusOf(target: GuiObject): number
	local corner = target:FindFirstChildOfClass("UICorner")
	return if corner then corner.CornerRadius.Offset else 0
end

local function dress(target: GuiObject, options: Options)
	if looks[target] then
		return
	end
	local name = options.Kind or "chapa"
	local kind = KINDS[name]
	local stroke: UIStroke? = nil
	for _, child in target:GetChildren() do
		if child:IsA("UIStroke") and child.Name ~= "Focus" and child.ApplyStrokeMode == Enum.ApplyStrokeMode.Border then
			stroke = child
			break
		end
	end
	local radius = math.min(radiusOf(target), MAX_RADIUS)
	local scale = radius / kind.Radius
	local look: any = { Target = target, Stroke = stroke, Alpha = target.BackgroundTransparency, Home = {} }
	local button = options.Button == true and kind.Body ~= nil
	local tall = if button then 1 - LIP else 1
	if button then
		look.Foot = slice(look, "SkinFoot", kind.Fill, kind, scale, 1, 0)
	end
	if kind.Fill and look.Alpha < 1 then
		look.Fill = slice(look, "SkinFill", if button then kind.Body else kind.Fill, kind, scale, tall, 0)
	end
	if button then
		-- o risco de luz: só no alto, com as pontas redondas inteiras
		local tallPx = target.Size.Y.Offset
		local h = math.clamp(math.ceil(tallPx * 0.13), 5, 14) -- inteiro: o tamanho em pixels é cortado, e as pontas têm de caber
		local light = Instance.new("ImageLabel")
		light.Name = "SkinLight"
		light.BackgroundTransparency = 1
		light.Image = AssetIds.toy_brilho or ""
		light.ScaleType = Enum.ScaleType.Slice
		light.SliceCenter = Rect.new(26, 23, 190, 25)
		light.SliceScale = h / 48
		light.Position = UDim2.fromOffset(radius * 0.7, math.max(3, tallPx * 0.07))
		light.Size = UDim2.new(1, -radius * 1.4, 0, h)
		light.ZIndex = 0
		light.Parent = target
		look.Light = light
	end
	look.Ring = slice(look, "SkinRing", kind.Ring, kind, scale, 1, options.Top or 0)
	looks[target] = look
	if kind.Fill then
		target.BackgroundTransparency = 1
	end
	if stroke then
		stroke.Transparency = 1
		stroke:GetPropertyChangedSignal("Color"):Connect(function()
			paint(look)
		end)
		stroke:GetPropertyChangedSignal("Enabled"):Connect(function()
			paint(look)
		end)
	end
	target:GetPropertyChangedSignal("BackgroundColor3"):Connect(function()
		paint(look)
	end)
	local focus = target:FindFirstChild("Focus")
	if focus and focus:IsA("UIStroke") then
		look.Focus = focus
		focus.Transparency = 1
		focus:GetPropertyChangedSignal("Enabled"):Connect(function()
			paint(look)
		end)
	end
	paint(look)
end

function Skin.Dress(target: GuiObject, options: Options?)
	local opts: Options = options or {}
	if looks[target] or waiting[target] then
		return
	end
	forget(target)
	if Skin.On then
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
	local radius, size = radiusOf(target), target.Size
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

function Skin.Fade(target: GuiObject, transparency: number)
	local look = looks[target]
	if look then
		look.Alpha = transparency
		paint(look)
	else
		target.BackgroundTransparency = transparency
	end
end

-- some aos poucos (o aviso que sai da tela): o fundo, o contorno e as imagens
function Skin.FadeOut(target: GuiObject, info: TweenInfo)
	local look = looks[target]
	if not look then
		TweenService:Create(target, info, { BackgroundTransparency = 1 }):Play()
		local stroke = target:FindFirstChildOfClass("UIStroke")
		if stroke then
			TweenService:Create(stroke, info, { Transparency = 1 }):Play()
		end
		for _, image in target:GetChildren() do -- a plaquinha (Toy.Plate) é feita de imagens
			if image:IsA("ImageLabel") then
				TweenService:Create(image, info, { ImageTransparency = 1 }):Play()
			end
		end
		return
	end
	for _, image in { look.Fill or false, look.Foot or false, look.Ring, look.Light or false } :: { any } do
		if image then
			TweenService:Create(image, info, { ImageTransparency = 1 }):Play()
		end
	end
end

function Skin.HasFoot(target: GuiObject): boolean
	local look = looks[target]
	return look ~= nil and look.Foot ~= nil
end

function Skin.Sink(target: GuiObject, px: number, info: TweenInfo)
	local look = looks[target]
	if not look or not look.Foot then
		return -- cartão sem chapa de baixo: desce inteiro
	end
	for _, still in { look.Foot :: ImageLabel, look.Ring } do
		if still then
			TweenService:Create(still, info, { Position = look.Home[still] - UDim2.fromOffset(0, px) }):Play()
		end
	end
end

---------------------------------------------------------------------
-- As imagens
---------------------------------------------------------------------
-- liga o kit: veste quem estava esperando e, daqui em diante, veste na hora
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
			return -- o kit ainda não foi enviado: fica o desenho antigo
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
					table.insert(extra, AssetIds[name])
				end
				pcall(ContentProvider.PreloadAsync, ContentProvider, extra)
				return
			end
			task.wait(RETRY)
		end
	end)
end

return Skin
