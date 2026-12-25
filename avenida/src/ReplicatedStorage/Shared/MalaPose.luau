--[[
	MalaPose: onde fica cada pedaço do Zé Gazua (Config.Malas; o guaxinim chaveiro) em cada instante. Puro: só CFrame e Vector3 (o Lune testa com o
	@lune/roblox). Uma pose é uma lista de números (graus e studs), que mistura fácil: a rotina dele na bancada (Idle) e o que ele faz nas cenas de
	abrir (Shared/MalaActs) são poses; Frames diz para onde vai cada rótulo do modelo. Quem desenha: MalaBench (a bancada) e MalaScene (a cena).
	Tudo no frame da bancada: a origem no chão, no meio da frente; a frente = -Z (o lado da pessoa), X para a direita, Y para cima.
	  • MalaPose.Idle(relógio, esperando, prontas, olhar?) -> (Pose, ferramenta?)     a rotina: qual mala ele cutuca agora, e como
	  • MalaPose.Hide(relógio) -> Pose                    escondido embaixo da bancada, só com as orelhas de fora (a casa está sendo roubada)
	  • MalaPose.Rattle(relógio, n) -> CFrame             a mala destrancada dá um pulinho no tampo de vez em quando
	  • MalaPose.Mix(a, b, w) -> Pose;  MalaPose.Mirror(a) -> Pose    a mesma pose do outro lado (a mala à esquerda dele)
	  • MalaPose.Frames(pose, ferramenta?) -> { At, Moves = { [rótulo] = CFrame }, Tool?, Extra = { peças soltas: pálpebra, bolha do ronco, borracha } }
	  • MalaPose.Slot(n) -> CFrame                        a base da mala daquele lugar, no tampo
	  • MalaPose.Hook(n) -> CFrame                        o meio do achado naquele gancho
	  • MalaPose.Still(mala, aberta) -> moves?            a mala parada na bancada: o que não aparece enquanto está trancada
	  • MalaPose.Shade(tamanho, meio) -> (CFrame, escala)  o vulto do achado na janela da mala do amanhã, no quadro dela
	  • MalaPose.Crown(moves) -> CFrame                   a base da mala que espera na cabeça dele, no quadro do Zé
	  • MalaPose.Box(MalaLook, caixas?, nome) -> (tamanho, meio)      a caixa do modelo (a medida de verdade, se vier em caixas) ou a das peças simples
]]
local MalaPose = {}

export type Pose = { [string]: number }
export type Look = { X: number, Z: number, W: number, Since: number } -- a pessoa: onde está (frame da bancada), o peso do olhar e há quanto tempo chegou
export type Extra = { Shape: string, At: CFrame, Size: Vector3, Color: number, Material: string?, Alpha: number? }

-- as medidas dos modelos (art/blender/Malas.py): tests/malas_cena_spec.luau confere as juntas com o out/models.json
MalaPose.Top = 2.9 -- o tampo
MalaPose.Slots = { -2.7, 0, 2.7 }
MalaPose.SlotZ = 0.9
MalaPose.Stand = 2.1 -- o z do Zé, atrás do tampo
MalaPose.Station = 1.35 -- ele trabalha no vão entre duas malas (x = -1,35 ou 1,35), da cintura para cima à vista
MalaPose.Hooks = { X = { -3, -1, 1, 3 }, Y = { 9.0, 7.4 }, Z = 3.0 }
MalaPose.Board = { 0, 1.52, -0.14, 4.1, 1.16 } -- o meio da face da Placa (a contagem) e o tamanho dela
MalaPose.Sign = { 0, 10.4, 2.84, 4.7, 0.84 } -- o mesmo do Letreiro (o nome da oficina)
MalaPose.Joints = { -- ele já vem em cima dos caixotes: a sola fica na altura do tampo
	Corpo = { 0, 2.9, 0.05 }, Cabeca = { 0, 4.92, 0.1 }, OlhoE = { -0.41, 5.74, -0.44 }, OlhoD = { 0.41, 5.74, -0.44 },
	OrelhaE = { -0.68, 6.13, 0.12 }, OrelhaD = { 0.68, 6.13, 0.12 }, BracoE = { -0.6, 4.7, 0.06 }, BracoD = { 0.6, 4.7, 0.06 },
	Rabo = { -0.35, 3.4, 0.4 }, Lanterna = { 0, 6.22, -0.42 },
}
MalaPose.Parent = {
	Cabeca = "Corpo", BracoE = "Corpo", BracoD = "Corpo", Rabo = "Corpo", OlhoE = "Cabeca", OlhoD = "Cabeca", OrelhaE = "Cabeca", OrelhaD = "Cabeca", Lanterna = "Cabeca",
}
MalaPose.Fist = { 0.82, 4.72, -0.49, 12 } -- o meio da pata fechada e o giro dela (a direita; a esquerda tem o x e o giro trocados)
MalaPose.Hinge = { Comum = { 0.645, 0.39 }, Rara = { 0.645, 0.36 }, Epica = { 0.685, 0.39 }, Lendaria = { 0.625, 0.385 } } -- { y, z } da dobradiça
MalaPose.Grip = { Comum = 1.32, Rara = 1.36, Epica = 1.36, Lendaria = 1.44 } -- a altura do meio da alça
MalaPose.Locks = { -- o alto do arco de cada cadeado (1 = a esquerda de quem olha, +X)
	Comum = { { 0, 0.685, -0.478 } }, Rara = { { 0.6, 0.73, -0.44 }, { -0.6, 0.73, -0.44 } },
	Epica = { { 0.8, 0.725, -0.482 }, { 0, 0.725, -0.482 }, { -0.8, 0.725, -0.482 } }, Lendaria = { { 0.72, 0.66, -0.475 }, { 0, 0.66, -0.475 }, { -0.72, 0.66, -0.475 } },
}

-- a mala do amanhã (Config.Tomorrow): a janela redonda dela, onde fica o vulto do achado { x, y, z, o maior lado }; a plaquinha do nome, na beirada do
-- tampo (no quadro da bancada; o x é o do lugar) { y, z, largura, altura }; e, com a bancada cheia, a cabeça do Zé { x, y, z, escala }
MalaPose.Hinge.Amanha, MalaPose.Grip.Amanha, MalaPose.Locks.Amanha = { 0.545, 0.39 }, 1.64, { { 0, 0.58, -0.478 } }
MalaPose.Window = { 0, 0.95, -0.53, 0.54 }
MalaPose.Tag = { 2.6, -0.12, 2.14, 0.4 }
MalaPose.Held = { 0, 6.34, 0.14, 0.62 }

local LID, INK, TUBE = 0x5E6592, 0x2B2D48, 0x37C6A8

---------------------------------------------------------------------
-- As contas pequenas
---------------------------------------------------------------------

local function ramp(t: number, a: number, b: number): number
	return math.clamp((t - a) / math.max(1e-4, b - a), 0, 1)
end

local function smooth(u: number): number
	return u * u * (3 - 2 * u)
end

-- sobe e volta entre a e b
local function hump(t: number, a: number, b: number): number
	return math.sin(math.pi * ramp(t, a, b))
end

local function hash(n: number): number
	return (math.sin(n * 127.1 + 311.7) * 43758.5453) % 1
end

local function turn(x: number?, y: number?, z: number?): CFrame
	return CFrame.Angles(math.rad(x or 0), math.rad(y or 0), math.rad(z or 0))
end

MalaPose.Ramp, MalaPose.Smooth, MalaPose.Hump, MalaPose.Hash, MalaPose.Turn = ramp, smooth, hump, hash, turn

function MalaPose.Slot(n: number): CFrame
	return CFrame.new(MalaPose.Slots[n], MalaPose.Top, MalaPose.SlotZ)
end

-- a mala parada na bancada: a luz de dentro só vaza depois de destrancada; na do amanhã, a lua dorme até lá e amanhece de olho aberto
function MalaPose.Still(kind: string, open: boolean): { [string]: any }?
	if kind == "Amanha" then
		return if open then { Sono = false } else { Brilho = false, Acordada = false }
	end
	return if open then nil else { Brilho = false }
end

-- o vulto do achado na janela da mala do amanhã: onde fica a origem dele, no quadro da mala, e a escala; size e mid = a caixa do achado
function MalaPose.Shade(size: Vector3, mid: Vector3): (CFrame, number)
	local w = MalaPose.Window
	local k = w[4] / math.max(size.X, size.Y)
	return CFrame.new(w[1] - mid.X * k, w[2] - mid.Y * k, w[3] - mid.Z * k), k
end

-- a base da mala que espera na cabeça dele (no quadro do Zé); moves = os do MalaPose.Frames
function MalaPose.Crown(moves: { [string]: CFrame }): CFrame
	local h = MalaPose.Held
	return moves.Cabeca * CFrame.new(h[1], h[2], h[3])
end

function MalaPose.Hook(n: number): CFrame
	return CFrame.new(MalaPose.Hooks.X[(n - 1) % 4 + 1], MalaPose.Hooks.Y[if n <= 4 then 1 else 2], MalaPose.Hooks.Z)
end

function MalaPose.Mix(a: Pose, b: Pose, w: number): Pose
	if w <= 0 then
		return a
	elseif w >= 1 then
		return b
	end
	local out: Pose = {}
	for k, v in a do
		out[k] = v + ((b[k] or 0) - v) * w
	end
	for k, v in b do
		if a[k] == nil then
			out[k] = v * w
		end
	end
	return out
end

local SWAP = { ADx = "AEx", ADy = "AEy", ADz = "AEz", AEx = "ADx", AEy = "ADy", AEz = "ADz", EE = "ED", ED = "EE" }
local FLIP = { ADy = true, ADz = true, AEy = true, AEz = true, EE = true, ED = true, HY = true, HZ = true, Tilt = true, Turn = true, X = true }

function MalaPose.Mirror(a: Pose): Pose
	local out: Pose = {}
	for k, v in a do
		out[SWAP[k] or k] = if FLIP[k] then -v else v
	end
	out.Left = 1 - (a.Left or 0) -- a ferramenta passa para a outra pata
	return out
end

function MalaPose.Box(look: any, boxes: any?, name: string): (Vector3, Vector3)
	local known = boxes and boxes[name]
	if known then
		return Vector3.new(known[1], known[2], known[3]), Vector3.new(known[4], known[5], known[6])
	end
	local low, high = Vector3.one * 1e3, Vector3.one * -1e3
	for _, p in look.Get(name) or {} do
		local spin = turn(p.Turn[1], p.Turn[2], p.Turn[3])
		local x, y, z = spin.RightVector * p.Size[1] / 2, spin.UpVector * p.Size[2] / 2, spin.LookVector * p.Size[3] / 2
		local half = if p.Shape == "Ball" -- a bola esticada: a caixa certa é a do elipsoide
			then Vector3.new(math.sqrt(x.X ^ 2 + y.X ^ 2 + z.X ^ 2), math.sqrt(x.Y ^ 2 + y.Y ^ 2 + z.Y ^ 2), math.sqrt(x.Z ^ 2 + y.Z ^ 2 + z.Z ^ 2))
			else Vector3.new(math.abs(x.X) + math.abs(y.X) + math.abs(z.X), math.abs(x.Y) + math.abs(y.Y) + math.abs(z.Y), math.abs(x.Z) + math.abs(y.Z) + math.abs(z.Z))
		local at = Vector3.new(p.At[1], p.At[2], p.At[3])
		low, high = low:Min(at - half), high:Max(at + half)
	end
	return high - low, (high + low) / 2
end

---------------------------------------------------------------------
-- A rotina na bancada: um serviço a cada CYCLE segundos, sempre igual para todo mundo (o relógio é o do servidor)
---------------------------------------------------------------------

local CYCLE = 8
MalaPose.Cycle = CYCLE

-- o que muda de um serviço para o outro, com u = os segundos dentro dele. Desenhado com a mala à DIREITA dele (+X); para a da esquerda, o Mirror
local JOBS: { [string]: (number) -> (Pose, string?) } = {
	-- escuta com o estetoscópio na tampa, a cabeça de lado; muda o disco de lugar e, no fim, "hum!"
	Ouvir = function(u: number): (Pose, string?)
		local tick, hum = math.sin(u * 5.2), hump(u, 5.6, 6.5)
		local lift = hump(u, 2.5, 3.2) + hum -- tira o disco da tampa
		local side = smooth(ramp(u, 2.6, 3.1))
		return {
			X = 0.09 - 0.12 * side, Lean = -21.6 + 8 * lift, Turn = -13.6 + 5 * side, Tilt = 13.6 - 6 * lift, HX = 3 + 9 * hum + 1.5 * tick, HY = -20 + 8 * math.sin(u * 0.9), HZ = -20 + 3 * tick + 16 * hum,
			EE = 12 + 10 * hump(u, 1.8, 2.2) + 16 * hum, ED = -6 - 7 * math.max(0, tick),
			ADx = -34.9 + 26 * lift, ADy = -6 + 9 * side, ADz = 30 - 6 * side, AEx = 52 * smooth(ramp(u, 0, 0.5)) - 20 * hum, AEy = -22, Tail = 6 * math.sin(u * 2.2),
		}, "GazuaEstetoscopio"
	end,
	-- cutuca a fresta com a gazua, a língua de fora de tanta atenção; de vez em quando ela escapa
	Gazua = function(u: number): (Pose, string?)
		local work = math.sin(u * 11) * (0.5 + 0.5 * math.sin(u * 1.7))
		local slip = hump(u, 3.4, 3.75)
		return {
			X = 0.19, Lean = -16.6 + 11 * slip, Turn = -2 * work, Tilt = 11.3 - 9 * slip, HX = -2 + 13 * slip, HY = -24 + 4 * math.sin(u * 1.3), HZ = -12 - 3 * work,
			EE = 8 + 10 * slip, ED = -8 - 10 * slip, ADx = -15.2 + 40 * slip + 2 * work, ADy = 14.3 + 5 * work, ADz = -2.9 + 6 * work, AEx = -14, AEy = -30 + 3 * work, Tail = 9 * math.sin(u * 3.1),
		}, "GazuaFerro"
	end,
	-- marteladinhas de leve na tampa, três de cada vez, e olha para ver se abriu
	Martelo = function(u: number): (Pose, string?)
		local v = u % 2.6
		local n = math.min(2, math.floor(v / 0.42))
		local w = ramp(v - n * 0.42, 0, 0.42)
		local up = if v < 1.26 then (if w < 0.55 then smooth(w / 0.55) else 1 - ((w - 0.55) / 0.45) ^ 3) else 0
		local peek = smooth(ramp(v, 1.35, 1.6)) * (1 - smooth(ramp(v, 2.3, 2.6)))
		return {
			X = 0.16 + 0.12 * peek, Lean = -8.1 + 5 * up - 14 * peek, Turn = -9 - 6 * peek, Tilt = 3.9, HX = -6 + 7 * up - 10 * peek, HZ = -8 - 14 * peek, HY = -18 - 8 * peek,
			EE = 10 * up + 10 * peek, ED = -10 * up - 10 * peek, ADx = -43.5 + 66 * up + 22 * peek, ADy = 2.8, ADz = 10.7, AEx = -10, AEy = -22, Tail = 5 * math.sin(u * 2.6),
		}, "GazuaMartelo"
	end,
	-- cochila em pé: a cabeça vai caindo, a bolha do ronco enche e esvazia, estoura e ele acorda assustado
	Cochilo = function(u: number): (Pose, string?)
		local sleep = smooth(ramp(u, 0.2, 1.4)) * (1 - ramp(u, 5.5, 5.6))
		local breath = 0.5 - 0.5 * math.cos((u - 1) * 2 * math.pi / 2.2)
		local wake = ramp(u, 5.5, 5.62) * (1 - smooth(ramp(u, 6.2, 6.8)))
		return {
			X = 0.1 * sleep, Lean = -6 * sleep - 2 * breath * sleep + 8 * wake, HX = -9 * sleep - 5 * breath * sleep + 10 * wake, HZ = -13 * sleep, HY = 26 * wake * math.sin((u - 5.5) * 9),
			EE = 24 * sleep - 16 * wake, ED = -24 * sleep + 16 * wake, AEx = -40 * sleep + 60 * wake, ADx = -40 * sleep + 60 * wake, AEy = -24 * sleep, ADy = 24 * sleep,
			Tail = -6 * sleep + 14 * wake * math.sin(u * 20), Lids = if sleep > 0.55 then 1 else 0, Bubble = sleep * (0.25 + 0.75 * breath) * ramp(u, 1.2, 1.8), Y = 0.1 * wake,
		}, nil
	end,
	-- a mala abriu: ele apresenta o serviço, um braço para ela e o outro para o alto, dando pulinho
	Pronta = function(u: number): (Pose, string?)
		local hop = math.abs(math.sin(u * 4.2)) * (0.5 + 0.5 * math.sin(u * 0.8))
		return {
			X = 0, Y = 0.24 * hop, Tilt = -4 * math.sin(u * 4.2), HX = 6, HY = -10, HZ = 7 * math.sin(u * 4.2),
			EE = 9 * hop, ED = -9 * hop, ADx = -6 + 10 * hop, ADy = -50, AEx = 96 + 16 * hop, AEy = 12, Tail = 14 * math.sin(u * 8.4),
		}, nil
	end,
	-- sem mala nenhuma: roda a gazua na pata, assobia e olha para os lados, esperando serviço
	Espera = function(u: number): (Pose, string?)
		local tap = math.max(0, math.sin(u * 6))
		return {
			Lean = 2, HX = 6, HY = 30 * math.sin(u * 0.85), HZ = 6 * math.sin(u * 1.7), EE = 8 * hump(u, 2, 2.3), ED = -8 * hump(u, 4, 4.3), Y = 0.06 * tap,
			ADx = 22, ADy = 8, Spin = -(u * 420) % 360, AEx = -46, AEy = -32, Tail = 10 * math.sin(u * 1.7),
		}, "GazuaFerro"
	end,
}

-- o serviço da vez: { nome, lugar } (lugar 0 = nenhuma mala)
local function job(n: number, waiting: { number }, ready: { number }): (string, number)
	local pick = hash(n)
	if #ready > 0 and (#waiting == 0 or n % 2 == 0) then
		return "Pronta", ready[n % #ready + 1]
	elseif #waiting > 0 then
		local slot = waiting[n % #waiting + 1]
		return if pick < 0.34 then "Ouvir" elseif pick < 0.62 then "Gazua" elseif pick < 0.86 then "Martelo" else "Cochilo", slot
	end
	return if pick < 0.55 then "Cochilo" else "Espera", 0
end
MalaPose.Job = job

-- onde ele fica para cuidar daquela mala, e se ela está à direita dele: a do meio, ora de um lado, ora do outro
local function station(n: number, slot: number): (number, boolean)
	if slot == 0 then
		return 0, true
	end
	local right = if slot == 2 then hash(n * 1.7) < 0.5 else slot == 3
	return if slot == 2 and right or slot == 1 then -MalaPose.Station else MalaPose.Station, right
end

-- o serviço n no segundo u dele, já no lugar
local function serve(n: number, u: number, waiting: { number }, ready: { number }): (Pose, string?)
	local name, slot = job(n, waiting, ready)
	local x, right = station(n, slot)
	local pose, tool = JOBS[name](u)
	if not right then
		pose = MalaPose.Mirror(pose)
	end
	pose.X = (pose.X or 0) + x
	return pose, tool
end

function MalaPose.Idle(clock: number, waiting: { number }, ready: { number }, look: Look?): (Pose, string?)
	local n = math.floor(clock / CYCLE)
	local u = clock - n * CYCLE
	local pose, tool = serve(n, math.max(0, u - 0.9), waiting, ready)
	-- de um serviço para o outro: recolhe, rola o carrinho até a outra mala e começa
	local old = serve(n - 1, CYCLE - 0.9, waiting, ready)
	local a, b = old.X, pose.X
	pose = MalaPose.Mix(old, pose, smooth(ramp(u, 0.45, 1.1)))
	pose.X = a + (b - a) * smooth(ramp(u, 0.12, 0.95))
	local rush = (b - a) * hump(u, 0.12, 0.95)
	pose.Tilt = (pose.Tilt or 0) + 3.2 * rush
	pose.Tail = (pose.Tail or 0) + 9 * rush
	if u < 1 then
		tool = nil
	end
	-- pisca de vez em quando
	local blink = clock % 3.7
	if blink < 0.11 or (blink > 0.24 and blink < 0.33 and math.floor(clock / 3.7) % 3 == 0) then
		pose.Lids = 1
	end
	-- chegou gente: ele acorda, vira a cabeça para a pessoa e dá um tchauzinho
	if look and look.W > 0 then
		local toward = math.deg(math.atan2(-(look.X - pose.X), -(look.Z - MalaPose.Stand)))
		local hello = look.W * (1 - smooth(ramp(look.Since, 1.7, 2.1)))
		local seen = MalaPose.Mix(pose, { X = pose.X, Lean = -3, HX = 4, HY = math.clamp(toward, -48, 48), HZ = 6 * math.sin(look.Since * 5), EE = -6, ED = 6, ADx = 112, ADy = -8, ADz = 24 * math.sin(look.Since * 13), Tail = 14 * math.sin(look.Since * 9) }, hello)
		if hello > 0.3 then
			seen.Lids, seen.Bubble, tool = 0, 0, nil
		end
		pose = seen
		pose.HY = (pose.HY or 0) + math.clamp(toward, -40, 40) * 0.45 * look.W * (1 - hello)
	end
	return pose, tool
end

-- as orelhas tremendo na beirada do tampo; de vez em quando os olhos sobem para espiar e somem de novo
function MalaPose.Hide(clock: number): Pose
	local peek = hump(clock % 5.3, 3.2, 4.4)
	return {
		Y = -3.3 + 0.95 * peek + 0.02 * math.sin(clock * 60), HX = -4 + 6 * peek, HY = 24 * math.sin(clock * 5.1) * peek,
		EE = 10 + 5 * math.sin(clock * 47), ED = -10 + 5 * math.sin(clock * 43), ADx = 88, ADy = 26, AEx = 88, AEy = -26,
	}
end

function MalaPose.Rattle(clock: number, n: number): CFrame
	local u = (clock + n * 0.9) % 2.7
	return CFrame.new(0, 0.2 * hump(u, 0, 0.26) + 0.08 * hump(u, 0.26, 0.42), 0) * turn(0, 0, 5 * math.sin(u * 44) * (1 - ramp(u, 0, 0.45)))
end

---------------------------------------------------------------------
-- Da pose para as peças
---------------------------------------------------------------------

-- como cada ferramenta fica na pata (graus): na direita, ou na esquerda com Left = 1
local HOLD: { [string]: { number } } = { GazuaEstetoscopio = { 0, 0, 0 }, GazuaFerro = { -118, 0, 0 }, GazuaMartelo = { -34, 0, 0 } }
MalaPose.Hold = HOLD

local UP = MalaPose.Joints.OlhoD[2] - 4.14 -- as peças soltas do rosto foram medidas com o Zé fora dos caixotes

local function pivot(p: { number }, spin: CFrame): CFrame
	return CFrame.new(p[1], p[2], p[3]) * spin * CFrame.new(-p[1], -p[2], -p[3])
end

-- uma vareta de a até b (cilindro deitado em X)
local function rod(a: Vector3, b: Vector3, thick: number, color: number): Extra
	local d = b - a
	local x = if d.Magnitude < 1e-3 then Vector3.xAxis else d.Unit
	local y = (if math.abs(x.Y) < 0.95 then Vector3.yAxis else Vector3.zAxis):Cross(x).Unit
	return { Shape = "Cylinder", At = CFrame.fromMatrix((a + b) / 2, x, y, x:Cross(y)), Size = Vector3.new(d.Magnitude + thick * 0.5, thick, thick), Color = color }
end
MalaPose.Rod = rod

export type Ze = { At: CFrame, Moves: { [string]: CFrame }, Tool: CFrame?, Fists: { E: CFrame, D: CFrame }, Extra: { Extra } }

function MalaPose.Frames(p: Pose, tool: string?): Ze
	local J = MalaPose.Joints
	local at = CFrame.new(p.X or 0, 0, MalaPose.Stand + (p.Z or 0)) * turn(0, p.Yaw, 0)
	local body = CFrame.new(0, p.Y or 0, 0) * pivot(J.Corpo, turn(p.Lean, p.Turn, p.Tilt))
	local head = body * CFrame.new(0, -(p.Sink or 0), 0) * pivot(J.Cabeca, turn(p.HX, p.HY, p.HZ)) -- Sink = a cabeça encolhida entre os ombros
	local cart = CFrame.new(0, 0, -(p.Z or 0)) -- o carrinho só anda de lado: não inclina, não pula e não vai com ele para cima do tampo
	if p.Yaw then
		cart = turn(0, -p.Yaw, 0) * cart
	end
	local moves = {
		Corpo = body, Cabeca = head, Lanterna = head, OlhoE = head, OlhoD = head, Banquinho = cart,
		OrelhaE = head * pivot(J.OrelhaE, turn(p.EX, 0, p.EE)), OrelhaD = head * pivot(J.OrelhaD, turn(p.EX, 0, p.ED)),
		BracoE = body * pivot(J.BracoE, turn(p.AEx, p.AEy, p.AEz)), BracoD = body * pivot(J.BracoD, turn(p.ADx, p.ADy, p.ADz)),
		Rabo = body * pivot(J.Rabo, turn(0, 0, p.Tail)),
	}
	local F = MalaPose.Fist
	local fists = { E = at * moves.BracoE * CFrame.new(-F[1], F[2], F[3]) * turn(0, -F[4], 0), D = at * moves.BracoD * CFrame.new(F[1], F[2], F[3]) * turn(0, F[4], 0) }
	local extra: { Extra } = {}
	local face = at * head
	if (p.Lids or 0) > 0.5 then -- a pálpebra fechada, com o cílio
		for _, s in { -1, 1 } do
			table.insert(extra, { Shape = "Ball", At = face * CFrame.new(s * 0.41, 4.14 + UP, -0.5), Size = Vector3.new(0.68, 0.74, 0.54), Color = LID })
			table.insert(extra, { Shape = "Block", At = face * CFrame.new(s * 0.41, 4.03 + UP, -0.755) * turn(0, s * -8, s * -5), Size = Vector3.new(0.44, 0.06, 0.05), Color = INK })
		end
	end
	local bubble = p.Bubble or 0
	if bubble > 0.05 then -- a bolha do ronco, na ponta do nariz
		local size = 0.16 + 0.62 * bubble
		local center = face * Vector3.new(0.16 + size * 0.32, 3.84 + UP - size * 0.1, -0.78 - size * 0.42)
		table.insert(extra, { Shape = "Ball", At = CFrame.new(center), Size = Vector3.one * size, Color = 0xCDF0FF, Alpha = 0.45 })
		table.insert(extra, { Shape = "Ball", At = CFrame.new(center + Vector3.new(-size * 0.18, size * 0.2, -size * 0.36)), Size = Vector3.one * size * 0.2, Color = 0xFFFFFF, Alpha = 0.1 })
	end
	local held: CFrame? = nil
	if tool and HOLD[tool] then
		local h, left = HOLD[tool], (p.Left or 0) > 0.5
		held = (if left then fists.E else fists.D) * turn(h[1] + (p.Spin or 0), if left then -h[2] else h[2], if left then -h[3] else h[3])
		if tool == "GazuaEstetoscopio" then -- a borracha: das duas orelhas até o disco
			local disc = (held :: CFrame) * Vector3.new(0, 0.02, 0.1)
			local chin = face * Vector3.new(0, 3.3 + UP, -0.72)
			local last = chin
			for i = 1, 5 do
				local u = i / 5
				local at2 = chin:Lerp(disc, u) + Vector3.new(0, -0.34 * math.sin(math.pi * u), -0.12 * math.sin(math.pi * u))
				table.insert(extra, rod(last, at2, 0.09, TUBE))
				last = at2
			end
			for _, s in { -1, 1 } do
				local mid = face * Vector3.new(s * 0.86, 3.62 + UP, -0.42)
				table.insert(extra, rod(chin, mid, 0.09, TUBE))
				table.insert(extra, rod(mid, face * Vector3.new(s * 0.86, 4.42 + UP, 0.06), 0.09, TUBE))
			end
		end
	end
	return { At = at, Moves = moves, Tool = held, Fists = fists, Extra = extra }
end

return MalaPose
