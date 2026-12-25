--[[
	CodeSign (ModuleScript em StarterPlayer > StarterPlayerScripts): os oito desenhos da SENHA DO DIA (Config.DailyCode.Signs), iguais nas teclas da
	tela (CodeScreen) e nas janelas da barriga do porco (CodePig).
	  CodeSign.Draw(parent, sign?, props?) -> o desenho, quadrado: ocupa props.Size (o normal é 0,84 do pai, no meio); sem sign, um "certo" (Check)
	  CodeSign.Tint(mark?) -> a cor da plaquinha: 2 = verde, 1 = amarelo, 0 = cinza, nil = ainda sem resposta (o creme da louça)
	O desenho é a imagem Senha<Nome> do AssetIds. Enquanto ela não está no Roblox (ou não chega), um desenho de peças redondas no lugar.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local CodeSign = {}

local L = Config.DailyCode.Look
local INK = Color3.fromRGB(38, 34, 62)

-- as peças de cada um, em centésimos do quadrado: x, y (o meio), largura, altura, canto, giro, cor. Todas ganham o contorno grosso
local SHAPES: { [string]: { { any } } } = {
	Coxinha = { { 50, 62, 66, 56, 28, 0, "e9983c" }, { 50, 36, 40, 44, 20, 0, "e9983c" }, { 50, 16, 13, 22, 6, 0, "fff1d2" }, { 38, 62, 10, 22, 5, 14, "ffc777", true } },
	Pastel = { { 50, 50, 84, 58, 10, 0, "f4be55" }, { 50, 50, 62, 36, 6, 0, "ffdd8c", true }, { 36, 48, 14, 10, 5, 0, "fff3cc", true }, { 60, 56, 18, 11, 5, 0, "fff3cc", true } },
	Pombo = { { 46, 62, 62, 46, 23, -8, "8fa0c4" }, { 68, 34, 34, 34, 17, 0, "a9b8da" }, { 88, 38, 16, 9, 4, 10, "ffb03a" }, { 74, 30, 9, 9, 5, 0, "26223e", true }, { 38, 62, 34, 22, 11, -14, "6e7fa8", true } },
	Diamante = { { 50, 52, 54, 54, 6, 45, "5fd8f5" }, { 50, 32, 74, 18, 6, 0, "a8efff" }, { 50, 56, 20, 34, 6, 45, "d6f8ff", true } },
	Chave = { { 30, 50, 44, 44, 22, 0, "ffc634" }, { 30, 50, 17, 17, 9, 0, "fff6de" }, { 70, 50, 44, 13, 5, 0, "ffc634" }, { 78, 61, 11, 18, 4, 0, "ffc634" }, { 90, 60, 11, 15, 4, 0, "ffc634" } },
	Colher = { { 50, 68, 13, 56, 6, 0, "b9c6dc" }, { 50, 28, 40, 46, 20, 0, "d3ddee" }, { 44, 26, 13, 22, 7, 8, "ffffff", true } },
	Mascara = { { 50, 48, 88, 38, 17, 0, "3a3358" }, { 29, 48, 23, 19, 9, 8, "ffffff", true }, { 71, 48, 23, 19, 9, -8, "ffffff", true }, { 50, 64, 22, 9, 4, 0, "3a3358", true } },
	Nota = { { 50, 50, 88, 52, 8, 0, "58c472" }, { 50, 50, 70, 36, 6, 0, "8fe3a2", true }, { 50, 50, 28, 28, 14, 0, "2f8f4c", true } },
	-- não é um dos oito: o "certo" (o contorno e, por cima, o branco)
	Check = { { 33, 63, 51, 26, 13, 45, "26223e", true }, { 60, 52, 80, 26, 13, -48, "26223e", true }, { 33, 63, 40, 15, 7.5, 45, "ffffff", true }, { 60, 52, 69, 15, 7.5, -48, "ffffff", true } },
}

function CodeSign.Tint(mark: number?): Color3
	local c = if mark then L.Marks[mark + 1] else L.Tile
	return Color3.fromRGB(c[1], c[2], c[3])
end

function CodeSign.Draw(parent: Instance, sign: number?, props: { [string]: any }?): GuiObject
	local name = if sign then Config.DailyCode.Signs[sign] or "" else "Check"
	local all: { [string]: any } = { Name = if sign then "Sign" else "Check", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.84, 0.84), BackgroundTransparency = 1 }
	for key, value in props or {} do
		all[key] = value
	end
	all.Parent = parent
	local image = AssetIds["Senha" .. name]
	if image and image ~= "" then
		all.Image, all.ScaleType = image, Enum.ScaleType.Fit
		return UI.create("ImageLabel", all)
	end
	local z = all.ZIndex or 1
	local holder = UI.create("Frame", all, { UI.aspect(1) })
	for i, p in SHAPES[name] or {} do
		local w, h = p[3] / 100, p[4] / 100
		local piece = UI.create("Frame", {
			Name = "Piece" .. i, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(p[1] / 100, p[2] / 100), Size = UDim2.fromScale(w, h), Rotation = p[6],
			BackgroundColor3 = Color3.fromHex(p[7]), BorderSizePixel = 0, ZIndex = z, Skin = false, Parent = holder,
		}, { UI.create("UICorner", { CornerRadius = UDim.new(math.min(0.5, p[5] / math.min(p[3], p[4])), 0) }) })
		if not p[8] then
			UI.border(INK, 2.5).Parent = piece
		end
	end
	return holder
end

return CodeSign
