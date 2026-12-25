--[[
	CardArt (ModuleScript em StarterPlayer > StarterPlayerScripts): desenha o cartão do ladrão, na tela do celular, nos avisos e nas plaquinhas da
	rua (um SurfaceGui). Tudo em partes do pai, então serve em qualquer tamanho; a proporção certa é a do CardLook (512 x 352).
	  CardArt.Card(pai, { Style, Name?, Gold?, Locked?, Close?, Props? })  a cartinha: a imagem Marca<Style> do AssetIds; sem ela, o desenho de peças
	                                                               do Shared/CardLook. Name = o que vai no lugar do nome; Gold = a moldura dourada
	                                                               (quem tem as 12 portas); Locked = escurecida, com o cadeado no canto; Close = de
	                                                               perto: só o bicho, sem o lugar do nome (a grade dos 12). Devolve o quadro
	  CardArt.Back(pai, style)      o verso, nas cores dela (o cartão girando)
	  CardArt.Empty(pai)            o contorno de um cartão, com um "?": a porta que ninguém marcou
	  CardArt.Color(style)          a cor da pessoa nas bolinhas do mapa
	  CardArt.Gui(peça, frente, claridade, longe)  um SurfaceGui do tamanho do cartão numa face da peça
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local CardLook = require(Shared:WaitForChild("CardLook"))
local Config = require(Shared:WaitForChild("Config"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local CardArt = {}

local W, H = CardLook.W, CardLook.H
local WHITE, INK = Color3.new(1, 1, 1), Color3.fromHex("#2B2236")
local GOLD = { "#FFF1A6", "#F2A81C" }

local function imageOf(name: string): string?
	local id = AssetIds[name]
	return if type(id) == "string" and id ~= "" then id else nil
end

-- uma peça de tela pelo centro, em pixels do desenho (512 x 352)
local function piece(parent: Instance, name: string, x: number, y: number, w: number, h: number, color: Color3, radius: number, z: number, turn: number?): Frame
	local frame = Instance.new("Frame")
	frame.Name = name
	frame.AnchorPoint = Vector2.new(0.5, 0.5)
	frame.Position = UDim2.fromScale(x / W, y / H)
	frame.Size = UDim2.fromScale(w / W, h / H)
	frame.Rotation = turn or 0
	frame.BackgroundColor3 = color
	frame.BorderSizePixel = 0
	frame.ZIndex = z
	if radius > 0 then
		local corner = Instance.new("UICorner")
		corner.CornerRadius = UDim.new(math.min(0.5, radius / math.min(w, h)), 0)
		corner.Parent = frame
	end
	frame.Parent = parent
	return frame
end

local function shade(parent: Instance, top: string, bottom: string)
	local gradient = Instance.new("UIGradient")
	gradient.Color = ColorSequence.new(Color3.fromHex(top), Color3.fromHex(bottom))
	gradient.Rotation = 90
	gradient.Parent = parent
end

local function picture(parent: Instance, name: string, id: string, z: number, radius: number): ImageLabel
	local image = Instance.new("ImageLabel")
	image.Name = name
	image.BackgroundTransparency = 1
	image.Size = UDim2.fromScale(1, 1)
	image.Image = id
	image.ZIndex = z
	if radius > 0 then
		local corner = Instance.new("UICorner")
		corner.CornerRadius = UDim.new(radius, 0)
		corner.Parent = image
	end
	image.Parent = parent
	return image
end

-- o quadro do cartão e o fundo dele: a beirada (branca, ou dourada) e o miolo na cor de cada um
local function sheet(parent: Instance, name: string, style: string, gold: boolean, props: { [string]: any }?): (Frame, Frame)
	local root = Instance.new("Frame")
	root.Name = name
	root.BackgroundTransparency = 1
	root.Size = UDim2.fromScale(1, 1)
	for key, value in props or {} do
		(root :: any)[key] = value
	end
	local rim = piece(root, "Rim", W / 2, H / 2, W, H, WHITE, CardLook.Corner, 1)
	if gold then
		shade(rim, GOLD[1], GOLD[2])
	end
	local look = CardLook.Cards[style] or CardLook.Cards[Config.Card.Styles[1].Id]
	local inset = CardLook.Rim
	local field = piece(root, "Field", W / 2, H / 2, W - 2 * inset, H - 2 * inset, WHITE, CardLook.Corner - inset, 2)
	shade(field, look.Back[1], look.Back[2])
	local rays = imageOf("kit_raios")
	if rays then
		local beam = picture(field, "Rays", rays, 1, (CardLook.Corner - inset) / (H - 2 * inset))
		beam.ScaleType, beam.ImageTransparency = Enum.ScaleType.Crop, 0.8
	end
	root.Parent = parent
	return root, field
end

function CardArt.Color(style: string): Color3
	local look = CardLook.Cards[style] or CardLook.Cards[Config.Card.Styles[1].Id]
	return Color3.fromHex(look.Dot or look.Back[2])
end

function CardArt.Card(parent: Instance, opts: { [string]: any }): Frame
	local style, gold = opts.Style, opts.Gold == true
	local root = sheet(parent, "Card", style, gold, opts.Props)
	local image = imageOf("Marca" .. style)
	if image then
		(root :: any).Rim.Size = UDim2.fromScale((W - 6) / W, (H - 6) / H) -- a imagem cobre tudo: nada de um fio branco em volta dela
		local art = picture(root, "Picture", image, 3, CardLook.Corner / H) -- por cima do fundo: enquanto ela não chega, o cartão já tem a cor dele
		if opts.Close then
			local c = CardLook.Close
			art.ImageRectOffset, art.ImageRectSize = Vector2.new(c[1], c[2]), Vector2.new(c[3], c[4])
		end
	else
		local z = 3
		for _, s in (CardLook.Cards[style] or CardLook.Cards[Config.Card.Styles[1].Id]).Shapes do
			if s[1] == "O" then
				piece(root, "O", s[2], s[3], s[4], s[4], Color3.fromHex(s[5]), s[4] / 2, z)
			else
				piece(root, "B", s[2], s[3], s[4], s[5], Color3.fromHex(s[6]), s[7] or 0, z, s[8])
			end
			z += 1
		end
	end
	if opts.Name then
		local n = CardLook.Name
		local plate = piece(root, "Plate", n[1] + n[3] / 2, n[2] + n[4] / 2, n[3], n[4], WHITE, n[4] / 2, 60)
		plate.BackgroundTransparency = if image then 1 else 0 -- a imagem já traz o lugar dele
		local label = Instance.new("TextLabel")
		label.Name = "Name"
		label.AnchorPoint = Vector2.new(0.5, 0.5)
		label.Position = UDim2.fromScale(0.5, 0.5)
		label.Size = UDim2.fromScale(0.9, 0.8)
		label.BackgroundTransparency = 1
		label.Font = UI.NumberFont
		label.TextScaled = true
		label.TextColor3 = INK
		label.Text = opts.Name
		label.ZIndex = 2
		label.Parent = plate
	end
	if gold then
		local frame = imageOf("MarcaMoldura")
		if frame then
			picture(root, "Gold", frame, 70, 0)
		else -- as quatro joias dos cantos
			for i = 0, 3 do
				local x, y = if i % 2 == 0 then 30 else W - 30, if i < 2 then 30 else H - 30
				piece(root, "Jewel", x, y, 34, 34, Color3.fromHex("#F2A81C"), 8, 70, 45)
				piece(root, "Jewel", x, y, 22, 22, Color3.fromHex("#FFF1A6"), 5, 71, 45)
			end
		end
	end
	if opts.Locked then
		local veil = piece(root, "Veil", W / 2, H / 2, W, H, INK, CardLook.Corner, 80)
		veil.BackgroundTransparency = 0.5
		local lock = imageOf("kit_i_cadeado")
		if lock then
			local mark = picture(veil, "Lock", lock, 1, 0)
			mark.AnchorPoint, mark.Position, mark.Size = Vector2.new(0.5, 0.5), UDim2.fromScale(0.86, 0.26), UDim2.fromScale(0.32, 0.46) -- no canto: dá para ver o que se vai ganhar
			mark.ScaleType = Enum.ScaleType.Fit
		end
	end
	return root
end

function CardArt.Back(parent: Instance, style: string): Frame
	local root = sheet(parent, "Back", style, false)
	local x, y = W / 2, H / 2
	piece(root, "Seal", x, y, 220, 220, WHITE, 110, 3).BackgroundTransparency = 0.72
	-- a máscara, a marca de todo ladrão da avenida
	piece(root, "KnotA", x + 104, y - 14, 60, 24, INK, 12, 4, -24)
	piece(root, "KnotB", x + 104, y + 14, 60, 24, INK, 12, 4, 24)
	piece(root, "Mask", x, y, 208, 86, INK, 43, 5)
	piece(root, "EyeA", x - 48, y, 62, 62, WHITE, 31, 6)
	piece(root, "EyeB", x + 48, y, 62, 62, WHITE, 31, 6)
	return root
end

function CardArt.Empty(parent: Instance): Frame
	local root = Instance.new("Frame")
	root.Name = "Empty"
	root.BackgroundTransparency = 1
	root.Size = UDim2.fromScale(1, 1)
	local line = piece(root, "Outline", W / 2, H / 2, W - 28, H - 28, WHITE, CardLook.Corner, 1)
	line.BackgroundTransparency = 0.88
	local stroke = Instance.new("UIStroke")
	stroke.Color, stroke.Thickness, stroke.Transparency = Color3.fromHex("#FFF1D6"), 9, 0.15
	stroke.Parent = line
	local label = Instance.new("TextLabel")
	label.Name = "Who"
	label.AnchorPoint = Vector2.new(0.5, 0.5)
	label.Position = UDim2.fromScale(0.5, 0.54)
	label.Size = UDim2.fromScale(0.6, 0.66)
	label.BackgroundTransparency = 1
	label.Font = UI.TitleFont
	label.TextScaled = true
	label.TextColor3 = Color3.fromHex("#FFF1D6")
	label.TextTransparency = 0.15
	label.Text = "?"
	label.ZIndex = 2
	label.Parent = root
	root.Parent = parent
	return root
end

function CardArt.Gui(part: BasePart, face: Enum.NormalId, influence: number, far: number): SurfaceGui
	local gui = Instance.new("SurfaceGui")
	gui.Name = "Card" .. face.Name
	gui.Face = face
	gui.SizingMode = Enum.SurfaceGuiSizingMode.FixedSize
	gui.CanvasSize = Vector2.new(W, H)
	gui.LightInfluence = influence
	gui.MaxDistance = far
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	gui.ResetOnSpawn = false
	gui.AutoLocalize = false -- o nome da pessoa não é texto para traduzir
	gui.Parent = part
	return gui
end

return CardArt
