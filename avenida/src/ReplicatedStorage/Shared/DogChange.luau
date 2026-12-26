-- PROVISÓRIO (não vai para o commit): só para rodar a tela enquanto a frente dos cachorros não entrega o de verdade
local DogMoves = require(script.Parent.DogMoves)
local DogChange = {}
DogChange.Beats = { Bite = 0.8, Rise = 1.6, Born = 2.8, Land = 3.1, Pose = 3.5 }
DogChange.Length = 5
function DogChange.At(from: number, to: number, t: number): any
	local B = DogChange.Beats
	local row: any = {}
	if t < B.Bite then
		row.Biscuit = CFrame.new(0, 1 + 3 * math.sin(math.pi * t / B.Bite), -5 + 4 * t / B.Bite)
	end
	local up = if t < B.Rise then 0 elseif t < B.Born then 3 * (t - B.Rise) / (B.Born - B.Rise) elseif t < B.Land then 3 * (1 - (t - B.Born) / (B.Land - B.Born)) else 0
	local pose = DogMoves.Pose(if t < B.Born then from else to, "home", t, { Clock = t })
	local one = { At = CFrame.new(0, up, 0), Pose = pose, Scale = 1 }
	if t < B.Born then row.Old = one else row.New = one end
	if t > B.Rise and t < B.Land then row.Glow = { At = Vector3.new(0, up + 1, 0), Size = 5, Alpha = 0.5 } end
	if t > B.Born and t < B.Born + 1 then row.Ring = { Size = 14 * (t - B.Born), Alpha = 1 - (t - B.Born) } end
	return row
end
function DogChange.Cam(_from: number, _to: number, t: number): (Vector3, Vector3, number)
	return Vector3.new(4, 3, -8), Vector3.new(0, 1.5, 0), 50
end
function DogChange.Get(name: string): any
	return if name == "BiscoitoOuro" then { { Label = "Corpo", Shape = "Ball", Size = { 0.9, 0.9, 0.3 }, At = { 0, 0, 0 }, Turn = { 0, 0, 0 }, Color = 0xFFC634 } } else nil
end
return DogChange
