--[[
	SackMouth: a boca do malote aberta (a cena da arma rara). O modelo do malote é uma peça só, amarrada em cima: na hora de abrir o nó e as notas somem (SackMouth.Gone) e esta
	boca de pano entra em volta do gargalo, com a luz no fundo.
	Puro (o Lune testa): quem desenha é o RareScene, e a prévia de estudo (tools/preview/raras).
	  SackMouth.Bits(bag, light, tint) -> { { Shape, At, Size, Color, Alpha, Neon } }   bag = a linha do RareActs.At ({ At, Stretch, Open }): At é o meio da BASE do malote;
	                                                                                     light = quanto a luz do fundo está acesa (0 a 1), da cor tint (0xRRGGBB)
	  SackMouth.Grown(k, turn) -> Vector3                                                quanto cada lado de uma peça virada cresce quando o quadro em volta dela estica k
]]

local SackMouth = {}

SackMouth.Base = 0.85 -- do meio do modelo do malote até o chão
SackMouth.Gone = { Rope = false, Bill = false, BillBand = false } -- as peças dele que somem quando ela abre (no jeito das moves do MalaModel.Put)

local FOLDS = 12 -- as dobras do pano, em roda, uma por cima da outra
local CLOTH = { 0xDCB072, 0xCFA263 } -- uma clara e uma escura, como o pano do malote
local RIM = Vector3.new(0.24, 1.24, 0.18) -- a roda onde elas nascem, no gargalo: o saco é achatado
local FOLD = Vector3.new(0.5, 0.66, 0.17)
local COLLAR = Vector3.new(0.66, 0.44, 0.46) -- o gargalo, onde elas se juntam
local SHUT, LEAN = 4, 33 -- quanto cada dobra tomba para fora, fechada e aberta (graus)
local WELL = Vector3.new(0.7, 0.4, 0.52) -- a luz

function SackMouth.Grown(k: Vector3, turn: CFrame): Vector3
	return Vector3.new((k * turn.RightVector).Magnitude, (k * turn.UpVector).Magnitude, (k * turn.LookVector).Magnitude)
end

function SackMouth.Bits(bag: any, light: number, tint: number): { any }
	local rows, open, k = {}, bag.Open, bag.Stretch
	if open <= 0 then
		return rows
	end
	for i = 1, FOLDS do
		local a = 2 * math.pi * i / FOLDS
		local wide = 0.75 + 0.45 * open
		local place = CFrame.new(RIM.X * wide * math.cos(a), RIM.Y, RIM.Z * wide * math.sin(a)) * CFrame.Angles(0, math.pi / 2 - a, 0)
			* CFrame.Angles(math.rad(SHUT + (LEAN - SHUT) * open + 7 * (i % 2)), 0, 0) * CFrame.new(0, FOLD.Y * 0.36, 0)
		table.insert(rows, { Shape = "Ball", At = bag.At * CFrame.new(place.Position * k) * place.Rotation, Size = FOLD * SackMouth.Grown(k, place), Color = CLOTH[i % 2 + 1], Alpha = 1, Neon = false })
	end
	table.insert(rows, { Shape = "Ball", At = bag.At * CFrame.new(0, (RIM.Y - 0.02) * k.Y, 0), Size = COLLAR * k, Color = CLOTH[2], Alpha = 1, Neon = false })
	if light > 0.02 then
		table.insert(rows, { Shape = "Ball", At = bag.At * CFrame.new(0, (RIM.Y + 0.27) * k.Y, 0), Size = WELL * k * (0.6 + 0.4 * light), Color = tint, Alpha = light, Neon = true })
	end
	return rows
end

return SackMouth
