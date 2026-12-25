--[[
	GangBadge (ModuleScript em StarterPlayer > StarterPlayerScripts)
	O emblema, a cor e o nome de uma quadrilha (Shared/GangRules.Look), iguais em todo lugar: a tela, o painel da praça, o malote, a bandeira e a placa.
	  GangBadge.Name(look)                         - "BONDE DO PASTEL", na língua da pessoa
	  GangBadge.Color(look)                        - a cor do bando
	  GangBadge.Draw(pai, look, props, coroa?)     - o emblema num quadro quadrado; coroa = é a campeã da semana passada
	  GangBadge.Flag(pai, props)                   - a bandeira no mastro, com o pano balançando; devolve (quadro, paint(look, coroa?)): trocar o
	                                                 desenho não recomeça o balanço. Com "menos movimento" o pano fica parado, já ondulado
	Com as imagens (EmblemaFundo1 a 3, pintada na cor do bando, e Emblema<id> por cima) é a arte que aparece. Sem elas, o desenho daqui: MARKS, feito
	de pastilhas redondas brancas em cima da mesma forma de fundo.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local GangBadge = {}

local C = Config.Gang
local WHITE, GRAY, INK, GOLD = Color3.new(1, 1, 1), Color3.fromHex("#CBD3E6"), Color3.fromHex("#20253C"), Color3.fromHex("#FFC927")

-- cada pastilha: { x, y, largura, altura, giro, tom, canto } num quadro de 100 x 100. Tom: 0 = branca, 1 = cinza, 2 = escura, 3 = a cor do bando,
-- 4 = ouro. Canto em partes do lado menor (sem ele, 0.5: redonda)
local MARKS: { [string]: { { number } } } = {
	Pombo = {
		{ 82, 60, 30, 15, 24, 1 }, { 54, 58, 54, 40 }, { 60, 58, 34, 20, 14, 1 }, { 33, 42, 20, 34, 12 }, { 30, 32, 28, 28 }, { 13, 35, 14, 8, 8, 4 }, { 27, 30, 8, 8, 0, 2 },
		{ 46, 82, 5, 14, 0, 4 }, { 60, 82, 5, 14, 0, 4 },
	},
	Capivara = {
		{ 27, 31, 17, 17, 0, 1 }, { 73, 31, 17, 17, 0, 1 }, { 50, 54, 62, 54, 0, 0, 0.36 }, { 50, 67, 46, 30, 0, 1 }, { 50, 21, 17, 17, 0, 4 }, { 32, 48, 12, 5, 0, 2 }, { 68, 48, 12, 5, 0, 2 },
		{ 42, 62, 5, 9, 0, 2 }, { 58, 62, 5, 9, 0, 2 },
	},
	Tatu = {
		{ 14, 66, 28, 8, 24, 1 }, { 36, 76, 12, 16, 0, 1 }, { 62, 76, 12, 16, 0, 1 }, { 84, 62, 26, 17, 18 }, { 78, 46, 8, 16, -14, 1 }, { 48, 54, 62, 46 }, { 34, 54, 4, 40, 0, 1, 0.3 }, { 45, 54, 4, 45, 0, 1, 0.3 },
		{ 56, 54, 4, 44, 0, 1, 0.3 }, { 87, 58, 6, 6, 0, 2 },
	},
	Gato = {
		{ 29, 33, 26, 26, 24, 0, 0.18 }, { 71, 33, 26, 26, -24, 0, 0.18 }, { 50, 56, 64, 50 }, { 37, 53, 9, 15, 0, 2 }, { 63, 53, 9, 15, 0, 2 }, { 50, 66, 9, 6, 0, 3 },
		{ 12, 60, 20, 4, 8 }, { 12, 69, 20, 4, -8 }, { 88, 60, 20, 4, -8 }, { 88, 69, 20, 4, 8 },
	},
	Coxinha = {
		{ 50, 38, 40, 40, 45, 0, 0.16 }, { 50, 62, 58, 48 }, { 50, 70, 36, 12, 0, 1 }, { 36, 52, 5, 5, 0, 1 }, { 60, 48, 5, 5, 0, 1 }, { 49, 38, 5, 5, 0, 1 }, { 67, 62, 5, 5, 0, 1 }, { 33, 64, 5, 5, 0, 1 },
	},
	Mascara = {
		{ 88, 36, 22, 9, -32, 1 }, { 91, 53, 20, 9, 24, 1 }, { 46, 48, 76, 36 }, { 34, 58, 30, 26 }, { 58, 58, 30, 26 }, { 32, 50, 17, 13, 0, 2 }, { 60, 50, 17, 13, 0, 2 },
	},
	Chave = {
		{ 62, 60, 56, 11, 38, 0, 0.35 }, { 77, 84, 9, 19, 38, 0, 0.35 }, { 64, 74, 9, 17, 38, 0, 0.35 }, { 34, 36, 42, 42 }, { 34, 36, 19, 19, 0, 3 },
	},
	Raio = {
		{ 57, 30, 22, 46, 26, 0, 0.2 }, { 50, 50, 44, 17, -12, 0, 0.25 }, { 44, 70, 18, 44, 26, 0, 0.25 },
	},
	Colher = {
		{ 63, 65, 10, 56, -45 }, { 34, 35, 34, 44, -45 }, { 32, 33, 20, 28, -45, 1 },
	},
	Porco = {
		{ 27, 32, 24, 24, 20, 1, 0.3 }, { 73, 32, 24, 24, -20, 1, 0.3 }, { 50, 54, 64, 54 }, { 50, 64, 32, 22, 0, 1 }, { 43, 64, 5, 9, 0, 2 }, { 57, 64, 5, 9, 0, 2 }, { 33, 48, 8, 8, 0, 2 }, { 67, 48, 8, 8, 0, 2 },
	},
	Coroa = {
		{ 27, 52, 26, 26, 45, 0, 0.12 }, { 50, 46, 32, 32, 45, 0, 0.12 }, { 73, 52, 26, 26, 45, 0, 0.12 }, { 50, 64, 58, 24, 0, 0, 0.1 }, { 50, 76, 62, 11, 0, 1 }, { 21, 34, 11, 11 }, { 50, 24, 13, 13 }, { 79, 34, 11, 11 },
		{ 50, 58, 11, 11, 45, 3, 0.2 },
	},
	Caveira = {
		{ 50, 74, 36, 26, 0, 0, 0.35 }, { 50, 44, 64, 56 }, { 35, 47, 21, 21, 0, 3 }, { 65, 47, 21, 21, 0, 3 }, { 35, 47, 11, 11, 0, 2 }, { 65, 47, 11, 11, 0, 2 }, { 50, 61, 7, 9, 0, 2 }, { 43, 79, 3, 12, 0, 1 }, { 50, 79, 3, 12, 0, 1 },
		{ 57, 79, 3, 12, 0, 1 }, { 50, 25, 9, 9, 45, 3, 0.3 },
	},
}
-- a coroa da campeã da semana passada, torta na ponta do emblema: de ouro, com o contorno escuro para aparecer em cima de qualquer cor
local CROWN = { { 27, 52, 26, 26, 45, 4, 0.12 }, { 50, 46, 32, 32, 45, 4, 0.12 }, { 73, 52, 26, 26, 45, 4, 0.12 }, { 50, 66, 60, 26, 0, 4, 0.14 }, { 21, 33, 13, 13, 0, 4 }, { 50, 22, 15, 15, 0, 4 }, { 79, 33, 13, 13, 0, 4 }, { 50, 62, 13, 13, 45, 3, 0.2 } }
local CROWN_RIM = {}
for i, m in CROWN do
	CROWN_RIM[i] = { m[1], m[2], m[3] + 13, m[4] + 13, m[5], 2, m[7] or 0.5 }
end

-- as três formas do fundo; cada emblema usa uma, sempre a mesma
local function shapeOf(emblem: string): number
	return ((table.find(C.Emblems, emblem) or 1) - 1) % 3 + 1
end

-- a imagem pelo nome do contrato (EmblemaPombo) ou como o art/icons escreve (emblema_pombo)
local function image(name: string): string?
	local snake = string.gsub(string.gsub(name, "(%l)(%u)", "%1_%2"), "(%a)(%d)", "%1_%2")
	local id = AssetIds[name] or AssetIds[string.lower(snake)]
	return if id and id ~= "" then id else nil
end
GangBadge.Image = image

function GangBadge.Name(look: any): string
	return if look then Locale.T("GANG_NAME", { a = Locale.T("GANG_A_" .. look.A), b = Locale.T("GANG_B_" .. look.B) }) else ""
end

function GangBadge.Color(look: any): Color3
	return Color3.fromHex(C.Colors[look and look.Color or 1] or C.Colors[1])
end

local function marks(parent: Instance, list: { { number } }, color: Color3, z: number)
	for i, m in list do
		local tone = m[6]
		UI.create("Frame", {
			Name = "Mark" .. i, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(m[1] / 100, m[2] / 100), Size = UDim2.fromScale(m[3] / 100, m[4] / 100), Rotation = m[5] or 0,
			BackgroundColor3 = if tone == 1 then GRAY elseif tone == 2 then INK elseif tone == 3 then color elseif tone == 4 then GOLD else WHITE, BorderSizePixel = 0, Skin = false, ZIndex = z, Parent = parent,
		}, { UI.create("UICorner", { CornerRadius = UDim.new(m[7] or 0.5, 0) }) })
	end
end

function GangBadge.Draw(parent: Instance, look: any, props: { [string]: any }, crown: boolean?): Frame
	props.Name = props.Name or "GangBadge"
	props.BackgroundTransparency, props.Parent = 1, parent
	local badge = UI.create("Frame", props)
	local z, color = props.ZIndex or 1, GangBadge.Color(look)
	local shape = shapeOf(look.Emblem)
	local back, front = image("EmblemaFundo" .. shape), image("Emblema" .. look.Emblem)
	local full = { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), ZIndex = z, Parent = badge }
	if back and front then
		local function layer(name: string, art: string, tint: Color3, size: number)
			UI.create("ImageLabel", { Name = name, AnchorPoint = full.AnchorPoint, Position = full.Position, Size = UDim2.fromScale(size, size), BackgroundTransparency = 1, Image = art, ImageColor3 = tint, ScaleType = Enum.ScaleType.Fit, ZIndex = z, Parent = badge })
		end
		local dark = color.R + color.G + color.B < 1.2 -- o preto some no painel e na própria bandeira: ganha a beirada branca, como no desenho daqui
		if dark then
			layer("Rim", back, WHITE, 1)
		end
		local size = if dark then 0.88 else 1
		layer("Back", back, color, size)
		layer("Emblem", front, WHITE, size)
	else
		-- a forma: um remendo redondo, um quadradão de cantos macios ou um losango gordo; a beirada branca costurada e o miolo na cor do bando
		local round = ({ 0.5, 0.3, 0.26 })[shape]
		local size, turn = if shape == 3 then 0.78 else 0.96, if shape == 3 then 45 else 0
		for i, layer in { { 1, INK }, { 0.93, WHITE }, { 0.81, color } } do
			local plate = UI.create("Frame", {
				Name = "Back" .. i, AnchorPoint = full.AnchorPoint, Position = full.Position, Size = UDim2.fromScale(size * layer[1], size * layer[1]), Rotation = turn, BackgroundColor3 = layer[2], BorderSizePixel = 0, Skin = false, ZIndex = z, Parent = badge,
			}, { UI.create("UICorner", { CornerRadius = UDim.new(round, 0) }) })
			if i == 3 then
				UI.create("UIGradient", { Rotation = 90 - turn, Color = ColorSequence.new(WHITE, Color3.fromRGB(196, 196, 208)), Parent = plate })
			end
		end
		local art = UI.create("Frame", { Name = "Emblem", AnchorPoint = full.AnchorPoint, Position = full.Position, Size = UDim2.fromScale(0.62, 0.62), BackgroundTransparency = 1, ZIndex = z, Parent = badge })
		marks(art, MARKS[look.Emblem] or MARKS.Mascara, color, z)
	end
	if crown then
		local top = UI.create("Frame", { Name = "Crown", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.84, 0.1), Size = UDim2.fromScale(0.5, 0.5), Rotation = 18, BackgroundTransparency = 1, ZIndex = z + 1, Parent = badge })
		marks(top, CROWN_RIM, color, z + 1)
		marks(top, CROWN, color, z + 2)
	end
	return badge
end

---------------------------------------------------------------------
-- A bandeira: o pano é uma fila de tiras; cada uma sobe e desce um pouco depois da vizinha, e clareia ou escurece conforme a dobra
---------------------------------------------------------------------
local STRIPS = 34
local BEAT = 1 / 30 -- s entre um desenho e o outro
local WAVE, SPEED = 0.055, 3.2 -- a altura da onda (em partes da altura do pano) e a pressa dela

function GangBadge.Flag(parent: Instance, props: { [string]: any }): (Frame, (look: any, crown: boolean?) -> ())
	props.Name = props.Name or "Flag"
	props.BackgroundTransparency, props.Parent = 1, parent
	local flag = UI.create("Frame", props)
	local z = props.ZIndex or 1
	local rim, cloth = {}, {}
	for i = 1, STRIPS do
		rim[i] = UI.create("Frame", { Name = "Rim", BackgroundColor3 = INK, BorderSizePixel = 0, Skin = false, ZIndex = z, Parent = flag })
		cloth[i] = UI.create("Frame", { Name = "Cloth", BorderSizePixel = 0, Skin = false, ZIndex = z + 1, Parent = flag })
	end
	local badge: Frame? = nil
	local color = WHITE
	-- o mastro de madeira com a bola de ouro
	UI.create("Frame", { Name = "Pole", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.055, 0.05), Size = UDim2.new(0, 15, 0.95, 0), BackgroundColor3 = Color3.fromHex("#B9773F"), Skin = false, ZIndex = z + 3, Parent = flag }, {
		UI.corner(99), UI.border(INK, 3), UI.create("UIGradient", { Color = ColorSequence.new(WHITE, Color3.fromRGB(170, 160, 170)) }),
	})
	UI.create("Frame", { Name = "Ball", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.055, 0.05), Size = UDim2.fromOffset(27, 27), BackgroundColor3 = GOLD, Skin = false, ZIndex = z + 4, Parent = flag }, { UI.corner(99), UI.border(INK, 3) })

	local left, top, wide, tall = 0.075, 0.13, 0.9, 0.7
	local function draw(clock: number)
		for i = 1, STRIPS do
			local t = (i - 0.5) / STRIPS
			local grip = math.min(1, t * 1.6) -- preso no mastro: a ponta balança mais
			local phase = t * 7.2 - clock * SPEED
			local lift, slope = math.sin(phase) * WAVE * grip, math.cos(phase) * grip
			local x, y = left + (i - 1) / STRIPS * wide, top + lift
			rim[i].Position, rim[i].Size = UDim2.new(x, -3, y, -4), UDim2.new(wide / STRIPS, 7, tall, 8)
			cloth[i].Position, cloth[i].Size = UDim2.new(x, 0, y, 0), UDim2.new(wide / STRIPS, 1, tall, 0)
			cloth[i].BackgroundColor3 = if slope > 0 then color:Lerp(WHITE, slope * 0.2) else color:Lerp(INK, -slope * 0.24)
		end
		if badge then
			local phase = 0.5 * 7.2 - clock * SPEED
			badge.Position = UDim2.fromScale(left + wide * 0.5, top + tall / 2 + math.sin(phase) * WAVE * 0.8)
			badge.Rotation = math.cos(phase) * 3.4
		end
	end
	local clock = 0.6
	draw(clock)
	if not UI.lessMotion() then
		local since = 0
		local beat = RunService.Heartbeat:Connect(function(dt: number)
			since += dt
			if since >= BEAT then
				clock += since
				since = 0
				draw(clock)
			end
		end)
		flag.Destroying:Once(function()
			beat:Disconnect()
		end)
	end
	return flag, function(look: any, crown: boolean?)
		color = GangBadge.Color(look)
		if badge then
			badge:Destroy()
		end
		badge = GangBadge.Draw(flag, look, { AnchorPoint = Vector2.new(0.5, 0.5), Size = UDim2.fromScale(tall * 0.92, tall * 0.92), SizeConstraint = Enum.SizeConstraint.RelativeYY, ZIndex = z + 2 }, crown)
		draw(clock)
	end
end

return GangBadge
