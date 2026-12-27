--[[
	RideMovesKit: o que todo jeito de andar dos veículos da corrida usa (Shared/RideMoves toca; RideMovesA e RideMovesB são os jeitos). Puro: só números,
	CFrame e Vector3 (o Lune testa com o @lune/roblox).
	Tudo em MEDIDA DO DESENHO (o boneco R15 padrão, com o quadril a LEG do chão; quem é maior ou menor é esticado no fim) e no quadro do veículo parado: a
	origem no chão, no meio dele; -Z para onde ele anda, +X a direita, Y para cima. Giros em graus: x + = para trás (empina), y + = para a esquerda, z + = tomba
	para a esquerda. D e E são direita e esquerda no desenho (RideShapes); Right e Left, no boneco.

	Um JEITO DE ANDAR (Act) é uma tabela, uma por veículo (RideMovesA.Bicicleta, por exemplo):
	  Wheels = { RodaF = 0.72 }    as peças que rolam no chão e o raio de cada uma: quem gira é o RideMoves (o Pose pode girar por cima)
	  Cadence = { 0.8, 2 }         o ciclo das pernas (r.Phase), em voltas por segundo: devagar e na velocidade cheia. Correr mais nunca vira um borrão
	  Rest = 0                     opcional: em que ponto do ciclo (rad) as pernas param quando ele para
	  Step(r, input, dt)           opcional: o que só ele guarda, em r.own (a remada, a corridinha), e os r.Events dele
	  Pose(r, p)                   a pose deste instante: lê o Rider e escreve no Plan, nesta ordem:
	      p.Base = CFrame          o veículo inteiro, visto do chão (o tombo da curva, o empinar, o flutuar). Quem é levado por ele vem por p:Of(nil, ...)
	      p.Turn.Guidao = CFrame   o giro de cada junta do desenho, em volta do ponto dela (quem não for escrito fica como no desenho)
	      p:Set()                  põe as peças no lugar. Daqui em diante:
	      p:Of(junta?, cf)         um lugar do desenho, levado pela junta (nil = pelo veículo; "Chao" = parado no chão)
	      p:Point(nome, junto?)    um ponto do desenho (RideShapes.Points) onde ele está agora, com a virada `junto` por cima
	      p.Hips = CFrame          o meio dos dois quadris. Em pé, LEG acima da sola
	      p.Floor = número?        em pé: a altura (Y) de onde ele pisa; a perna mais curta ou mais comprida sobe e desce o quadril a partir daí. nil = sentado
	      p.Deck = CFrame?         o mesmo, quando o chão dele tomba ou vira de cabeça para baixo junto com o veículo (o lombo da prancha): vale no lugar do Floor
	      p.Waist, p.Neck          os giros da cintura e do pescoço
	      p.Right, p.Left          a SOLA de cada pé: o meio dela, com o -Z para a ponta do pé
	      p.RightOn, p.LeftOn      1 = este pé tem de encostar (o quadril desce se a perna não chega); 0 = está solto no ar
	      p.RightKnee, p.LeftKnee  o joelho abre para fora tantos graus
	      p.RightHand, p.LeftHand  onde fica a palma (Vector3); vale na medida de p.RightGrip, p.LeftGrip (1 = segura, 0 = o braço solto)
	      p.RightArm, p.LeftArm    o braço solto, em graus: { para a frente, giro do braço, abre para fora, cotovelo }
	      p.RightElbow, p.LeftElbow  para que lado o cotovelo aponta quando segura (Vector3, visto do peito: x + = para fora)
	O Rider que o Pose lê (quem conta é o RideMoves.Step; tudo alisado, nada pula):
	  Speed (studs/s), Fast 0-1 (da velocidade cheia), Go 0-1 (andando), Pull -1 a 1 (arrancando, + ; perdendo velocidade, -), Lean (rad, + = esquerda) e
	  Steer -1 a 1 (a curva), Phase (rad, o ciclo das pernas), Air 0-1 (no ar), Far 0-1 (o quanto do pulo já foi), Fly (quanto dura, s), Turns (quantas manobras
	  cabem no pulo), Squash -1 a 1 (a mola: + = amassado no pouso, - = esticado), Skid 0-1 (freando) e Brake 0-1 (o quanto da freada já foi),
	  Idle (s parado), Up 0-1 (subindo nele), Clock (s) e Seed (cada um num ponto), Still ("menos movimento"), Events, own (a gaveta do jeito).
]]

local CritterRig = require(script.Parent.CritterRig)
local RideShapes = require(script.Parent.RideShapes) :: any

local Kit = {}

export type Shape = {
	Joints: { { Label: string, At: { number }, Parent: string? } },
	Points: { [string]: { At: { number }, On: string? } },
	Blocks: { { Name: string, At: { number }, Size: { number }, Color: { number } } },
}
export type Input = { Speed: number, Turn: number, Rise: number, Ground: boolean, Height: number?, Gravity: number?, Still: boolean? }
export type Rider = {
	Id: string, Speed: number, Fast: number, Go: number, Pull: number, Lean: number, Steer: number, Phase: number, Air: number, Far: number, Fly: number, Turns: number,
	Squash: number, Skid: number, Brake: number, Idle: number, Up: number, Clock: number, Seed: number, Still: boolean, Events: { [string]: any }, own: { [string]: any },
	Wheel: { [string]: number }, moving: boolean, slow: number, peak: number, stop: number, fall: number, air: number?, brake: number?, spring: number, plan: any,
}
export type Plan = {
	rig: any, shape: Shape, Base: CFrame, Turn: { [string]: CFrame },
	Hips: CFrame, Floor: number?, Deck: CFrame?, Waist: CFrame, Neck: CFrame,
	Right: CFrame, Left: CFrame, RightOn: number, LeftOn: number, RightKnee: number, LeftKnee: number,
	RightHand: Vector3?, LeftHand: Vector3?, RightGrip: number, LeftGrip: number, RightArm: { number }, LeftArm: { number }, RightElbow: Vector3?, LeftElbow: Vector3?,
	Set: (Plan) -> (), Of: (Plan, string?, CFrame) -> CFrame, Point: (Plan, string, CFrame?) -> CFrame,
}
export type Act = {
	Wheels: { [string]: number }?, Cadence: { number }?, Rest: number?,
	Step: ((Rider, Input, number) -> ())?, Pose: (Rider, Plan) -> (),
}

Kit.LEG = 2.1924 -- da junta do quadril à sola, no boneco padrão
Kit.HIP = 0.498 -- do meio do quadril a cada perna

-- o desenho de um veículo, de qualquer dos arquivos que o Blender escreve (o B é o da outra metade dos veículos)
local more = script.Parent:FindFirstChild("RideShapesB")
local extra = (if more then require(more) else {}) :: any
function Kit.Shape(id: string): Shape?
	return RideShapes[id] or extra[id]
end

---------------------------------------------------------------------
-- Contas
---------------------------------------------------------------------

local rad = math.rad

-- 0 a 1, sem quina nas pontas
function Kit.Smooth(k: number): number
	k = math.clamp(k, 0, 1)
	return k * k * (3 - 2 * k)
end

function Kit.Mix(a: number, b: number, k: number): number
	return a + (b - a) * k
end

-- sobe de a até b, fica, e desce de c até d (0 a 1)
function Kit.Hump(x: number, a: number, b: number, c: number, d: number): number
	return Kit.Smooth((x - a) / math.max(b - a, 1e-4)) * (1 - Kit.Smooth((x - c) / math.max(d - c, 1e-4)))
end

-- uma linha de pontos { quando, valor }: o valor no instante t, sem quina
function Kit.Key(keys: { { number } }, t: number): number
	if t <= keys[1][1] then
		return keys[1][2]
	end
	for i = 2, #keys do
		local a, b = keys[i - 1], keys[i]
		if t <= b[1] then
			return a[2] + (b[2] - a[2]) * Kit.Smooth((t - a[1]) / math.max(b[1] - a[1], 1e-4))
		end
	end
	return keys[#keys][2]
end

function Kit.Ease(now: number, goal: number, speed: number, dt: number): number
	return now + (goal - now) * (1 - math.exp(-speed * math.max(0, dt)))
end

-- volta, curva-se e tomba, nesta ordem, em graus: o "para a frente" é sempre o do próprio corpo
function Kit.Turned(x: number, y: number?, z: number?): CFrame
	return CFrame.Angles(0, rad(y or 0), 0) * CFrame.Angles(rad(x), 0, 0) * CFrame.Angles(0, 0, rad(z or 0))
end

-- gira `turn` em volta de um ponto
function Kit.About(at: Vector3, turn: CFrame): CFrame
	return CFrame.new(at) * turn * CFrame.new(-at)
end

-- a sola num ponto do chão ou do veículo: tip + = a ponta do pé para cima (gira no calcanhar), - = o calcanhar para cima (gira na ponta); yaw + = para a esquerda
function Kit.Sole(x: number, y: number, z: number, tip: number?, yaw: number?, roll: number?): CFrame
	local t = tip or 0
	local hinge = CFrame.new(0, 0, if t < 0 then -0.32 else 0.4)
	return CFrame.new(x, y, z) * CFrame.Angles(0, rad(yaw or 0), 0) * hinge * CFrame.Angles(rad(t), 0, 0) * hinge:Inverse() * CFrame.Angles(0, 0, rad(roll or 0))
end

-- de um lugar a outro (0 a 1), passando `arc` studs por cima no meio do caminho
function Kit.Over(a: CFrame, b: CFrame, k: number, arc: Vector3?): CFrame
	if k <= 0 then
		return a
	elseif k >= 1 then
		return b
	end
	local mid = a:Lerp(b, k)
	return if arc then CFrame.new(arc * (4 * k * (1 - k))) * mid else mid
end

---------------------------------------------------------------------
-- O Plan: a pose de um instante
---------------------------------------------------------------------

local Plan = {}
Plan.__index = Plan
local NONE = CFrame.new()

function Kit.Plan(shape: Shape): Plan
	local rig = CritterRig.New(shape)
	local p = setmetatable({ rig = rig, shape = shape, Turn = rig.pose, RightArm = {}, LeftArm = {} }, Plan) :: any
	Kit.Clear(p)
	return p
end

-- tudo de volta ao desenho: a pessoa em pé no meio dele, com os braços soltos
function Kit.Clear(p: Plan)
	for label in p.Turn do
		p.Turn[label] = NONE
	end
	p.Base, p.Waist, p.Neck = NONE, NONE, NONE
	p.Hips, p.Floor, p.Deck = CFrame.new(0, Kit.LEG, 0), nil, nil
	p.Right, p.Left = CFrame.new(Kit.HIP, 0, 0), CFrame.new(-Kit.HIP, 0, 0)
	p.RightOn, p.LeftOn, p.RightKnee, p.LeftKnee = 1, 1, 0, 0
	p.RightHand, p.LeftHand, p.RightGrip, p.LeftGrip, p.RightElbow, p.LeftElbow = nil, nil, 1, 1, nil, nil
	p.RightArm[1], p.RightArm[2], p.RightArm[3], p.RightArm[4] = 6, 0, 8, 14
	p.LeftArm[1], p.LeftArm[2], p.LeftArm[3], p.LeftArm[4] = 6, 0, 8, 14
end

function Plan.Set(p: any)
	CritterRig.Solve(p.rig, p.Base)
end

function Plan.Of(p: any, label: string?, cf: CFrame): CFrame
	if label == "Chao" then
		return cf
	end
	local j = if label then table.find(p.rig.names, label) or 0 else 0
	return if j == 0 then p.Base * cf else p.rig.frames[j] * CFrame.new(-p.rig.at[j]) * cf
end

function Plan.Point(p: any, name: string, by: CFrame?): CFrame
	local point = p.shape.Points[name]
	local at = CFrame.new(point.At[1], point.At[2], point.At[3])
	return p:Of(point.On, if by then at * by else at)
end

return Kit
