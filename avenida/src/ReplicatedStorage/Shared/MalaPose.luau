--[[
	MalaPose: onde fica cada pedaço do Zé Gazua (Config.Malas; o guaxinim chaveiro) em cada instante. Puro: só CFrame e Vector3 (o Lune testa com o
	@lune/roblox). Uma pose é uma lista de números (graus e studs), que mistura fácil: a rotina dele na bancada (Idle) e o que ele faz nas cenas de
	abrir (Shared/MalaActs) são poses; Frames diz para onde vai cada rótulo do modelo. Quem desenha: MalaBench (a bancada) e MalaScene (a cena).
	Tudo no frame da bancada: a origem no chão, no meio da frente; a frente = -Z (o lado da pessoa), X para a direita, Y para cima.
	  • MalaPose.Idle(relógio, esperando, prontas, olhar?) -> (Pose, ferramenta?)     a rotina: qual mala ele cutuca agora, e como
	  • MalaPose.Mix(a, b, w) -> Pose
	  • MalaPose.Frames(pose, ferramenta?) -> { At, Moves = { [rótulo] = CFrame }, Tool?, Extra = { peças soltas: pálpebra, bolha do ronco, borracha } }
	  • MalaPose.Slot(n) -> CFrame                        a base da mala daquele lugar, no tampo
	  • MalaPose.Hook(n) -> CFrame                        o meio do achado naquele gancho
	  • MalaPose.Box(MalaLook, caixas?, nome) -> (tamanho, meio)      a caixa do modelo (a medida de verdade, se vier em caixas) ou a das peças simples
]]
local MalaPose = {}

export type Pose = { [string]: number }
export type Look = { X: number, Z: number, W: number, Since: number } -- a pessoa: onde está (frame da bancada), o peso do olhar e há quanto tempo chegou
export type Extra = { Shape: string, At: CFrame, Size: Vector3, Color: number, Material: string?, Alpha: number? }

-- as medidas dos modelos (art/blender/Malas.py): tests/test_malas_modelo.py confere com o models.json quando eles existem
MalaPose.Top = 2.9 -- o tampo
MalaPose.Slots = { -2.7, 0, 2.7 }
MalaPose.SlotZ = 0.9
MalaPose.Stand = 2.1 -- o z do Zé, atrás do tampo
MalaPose.Lift = 0.72 -- o caixote a mais em cima do carrinho: a cara dele passa por cima da mala
MalaPose.Hooks = { X = { -3, -1, 1, 3 }, Y = { 7.3, 5.6 }, Z = 3.0 }
MalaPose.Joints = {
	Corpo = { 0, 1.3, 0.05 }, Cabeca = { 0, 3.32, 0.1 }, OlhoE = { -0.41, 4.14, -0.44 }, OlhoD = { 0.41, 4.14, -0.44 },
	OrelhaE = { -0.64, 4.58, 0.12 }, OrelhaD = { 0.64, 4.58, 0.12 }, BracoE = { -0.6, 3.1, 0.06 }, BracoD = { 0.6, 3.1, 0.06 },
	Rabo = { -0.35, 1.8, 0.4 }, Lanterna = { 0, 4.62, -0.42 },
}
MalaPose.Parent = {
	Cabeca = "Corpo", BracoE = "Corpo", BracoD = "Corpo", Rabo = "Corpo", OlhoE = "Cabeca", OlhoD = "Cabeca", OrelhaE = "Cabeca", OrelhaD = "Cabeca", Lanterna = "Cabeca",
}
MalaPose.Fist = { 0.8, 3.12, -0.56 } -- o meio da pata fechada (a direita; a esquerda tem o x trocado)
MalaPose.Hinge = { Comum = { 0.645, 0.42 }, Rara = { 0.685, 0.4 }, Epica = { 0.685, 0.44 }, Lendaria = { 0.625, 0.43 } } -- { y, z } da dobradiça
MalaPose.Locks = { -- o alto do arco de cada cadeado
	Comum = { { 0, 0.76, -0.53 } }, Rara = { { 0.58, 0.8, -0.51 }, { -0.58, 0.8, -0.51 } },
	Epica = { { 0.72, 0.62, -0.56 }, { 0, 0.62, -0.58 }, { -0.72, 0.62, -0.56 } }, Lendaria = { { 0.7, 0.74, -0.57 }, { 0, 0.74, -0.59 }, { -0.7, 0.74, -0.57 } },
}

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

-- o que muda de um serviço para o outro, com u = os segundos dentro dele
local JOBS: { [string]: (number) -> (Pose, string?) } = {
	-- escuta com o estetoscópio, a orelha em pé, a cabeça de lado; no fim, "hum!"
	Ouvir = function(u: number): (Pose, string?)
		local tick = math.sin(u * 5.2)
		local hum = hump(u, 4.6, 5.4)
		return {
			X = 0.5, Lean = -9 + 6 * hum, Tilt = 4, HX = 1 + 9 * hum, HY = 8 + 9 * math.sin(u * 0.9), HZ = -17 + 2.5 * tick,
			EE = 6 + 7 * math.max(0, tick), ED = -16 - 14 * hump(u, 1.8, 2.2) - 20 * hum,
			ADx = -10 + 3 * tick, ADy = 24, AEx = 40 * smooth(ramp(u, 0, 0.5)), AEy = -8, Tail = 6 * math.sin(u * 2.2),
		}, "GazuaEstetoscopio"
	end,
	-- cutuca a fresta com a gazua, a língua de fora de tanta atenção; de vez em quando ela escapa
	Gazua = function(u: number): (Pose, string?)
		local work = math.sin(u * 11) * (0.5 + 0.5 * math.sin(u * 1.7))
		local slip = hump(u, 3.4, 3.75)
		return {
			X = 0.4, Lean = -10 + 10 * slip, HX = -3 + 12 * slip, HY = 6 + 4 * math.sin(u * 1.3), HZ = 9 + 3 * work,
			EE = 8 * slip, ED = -8 * slip, ADx = -4 + 26 * slip + 3 * work, ADy = 18 + 5 * work, ADz = 5 * work, AEx = -12, AEy = -26 + 3 * work, Tail = 9 * math.sin(u * 3.1),
		}, "GazuaFerro"
	end,
	-- marteladinhas de leve, três de cada vez, e olha para ver se abriu
	Martelo = function(u: number): (Pose, string?)
		local v = u % 2.6
		local n = math.min(2, math.floor(v / 0.42))
		local w = ramp(v - n * 0.42, 0, 0.42)
		local up = if v < 1.26 then (if w < 0.55 then smooth(w / 0.55) else 1 - ((w - 0.55) / 0.45) ^ 3) else 0
		local peek = smooth(ramp(v, 1.35, 1.6)) * (1 - smooth(ramp(v, 2.3, 2.6)))
		return {
			X = 0.5, Lean = -7 + 5 * up - 8 * peek, HX = 1 + 7 * up - 9 * peek, HZ = 6 - 18 * peek, HY = 6 + 12 * peek,
			EE = 10 * up + 10 * peek, ED = -10 * up - 10 * peek, ADx = -6 + 62 * up, ADy = 10, AEx = -8, AEy = -20, Tail = 5 * math.sin(u * 2.6),
		}, "GazuaMartelo"
	end,
	-- cochila em pé: a cabeça vai caindo, a bolha do ronco enche e esvazia, estoura e ele acorda assustado
	Cochilo = function(u: number): (Pose, string?)
		local sleep = smooth(ramp(u, 0.2, 1.4)) * (1 - ramp(u, 5.5, 5.6))
		local breath = 0.5 - 0.5 * math.cos((u - 1) * 2 * math.pi / 2.2)
		local wake = ramp(u, 5.5, 5.62) * (1 - smooth(ramp(u, 6.2, 6.8)))
		return {
			X = 0.9 * sleep, Lean = -5 * sleep - 2 * breath * sleep + 8 * wake, HX = -9 * sleep - 5 * breath * sleep + 10 * wake, HZ = 13 * sleep, HY = 26 * wake * math.sin((u - 5.5) * 9),
			EE = 24 * sleep - 16 * wake, ED = -24 * sleep + 16 * wake, AEx = -26 * sleep + 60 * wake, ADx = -26 * sleep + 60 * wake, AEy = -14 * sleep, ADy = 14 * sleep,
			Tail = -6 * sleep + 14 * wake * math.sin(u * 20), Lids = if sleep > 0.55 then 1 else 0, Bubble = sleep * (0.25 + 0.75 * breath) * ramp(u, 1.2, 1.8), Y = 0.1 * wake,
		}, nil
	end,
	-- a mala abriu: ele apresenta o serviço, de braço aberto, dando pulinho
	Pronta = function(u: number): (Pose, string?)
		local hop = math.abs(math.sin(u * 4.2)) * (0.5 + 0.5 * math.sin(u * 0.8))
		return {
			X = 0.95, Y = 0.22 * hop, Tilt = 4 * math.sin(u * 4.2), HX = 6, HY = 16, HZ = 7 * math.sin(u * 4.2),
			EE = 9 * hop, ED = -9 * hop, AEx = 58 + 10 * hop, AEy = 34, ADx = 70 + 14 * hop, ADy = -26, Tail = 14 * math.sin(u * 8.4),
		}, nil
	end,
	-- sem mala nenhuma: tamborila no tampo e olha para os lados, esperando serviço
	Espera = function(u: number): (Pose, string?)
		local tap = math.max(0, math.sin(u * 9))
		return {
			Lean = -4, HX = 5, HY = 30 * math.sin(u * 0.85), HZ = 5 * math.sin(u * 0.6), EE = 8 * hump(u, 2, 2.3), ED = -8 * hump(u, 4, 4.3),
			ADx = -16 + 14 * tap, ADy = 4, AEx = -16 + 14 * math.max(0, math.sin(u * 9 + 2)), AEy = -4, Tail = 10 * math.sin(u * 1.7),
		}, nil
	end,
}

-- o serviço da vez: { nome, lugar }
local function job(n: number, waiting: { number }, ready: { number }): (string, number)
	local pick = hash(n)
	if #ready > 0 and (#waiting == 0 or n % 2 == 0) then
		return "Pronta", ready[n % #ready + 1]
	elseif #waiting > 0 then
		local slot = waiting[n % #waiting + 1]
		return if pick < 0.34 then "Ouvir" elseif pick < 0.62 then "Gazua" elseif pick < 0.86 then "Martelo" else "Cochilo", slot
	end
	return if pick < 0.55 then "Cochilo" else "Espera", 2
end
MalaPose.Job = job

function MalaPose.Idle(clock: number, waiting: { number }, ready: { number }, look: Look?): (Pose, string?)
	local n = math.floor(clock / CYCLE)
	local u = clock - n * CYCLE
	local name, slot = job(n, waiting, ready)
	local before, from = job(n - 1, waiting, ready)
	local pose, tool = JOBS[name](math.max(0, u - 0.9))
	-- de um serviço para o outro: recolhe, rola o carrinho até a outra mala e começa
	local move = smooth(ramp(u, 0.12, 0.95))
	local a, b = MalaPose.Slots[from], MalaPose.Slots[slot]
	local old = JOBS[before](CYCLE - 0.9)
	pose = MalaPose.Mix(old, pose, smooth(ramp(u, 0.45, 1.1)))
	-- na mala da ponta direita ele fica do lado de dentro da bancada
	local side = if slot == 3 then -1 else 1
	pose.X = (pose.X or 0) * side + a + (b - a) * move
	local rush = (b - a) * hump(u, 0.12, 0.95)
	pose.Tilt = (pose.Tilt or 0) + 3.2 * rush
	pose.Tail = (pose.Tail or 0) + 9 * rush
	if u < 0.6 then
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

---------------------------------------------------------------------
-- Da pose para as peças
---------------------------------------------------------------------

-- como cada ferramenta fica na pata (graus) e em qual
local HOLD: { [string]: { any } } = {
	GazuaEstetoscopio = { "BracoD", 0, 0, 0 }, GazuaFerro = { "BracoD", -118, 0, 0 }, GazuaMartelo = { "BracoD", -34, 0, 0 },
}
MalaPose.Hold = HOLD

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
	local up = MalaPose.Lift + (p.Y or 0)
	local body = CFrame.new(0, up, 0) * pivot(J.Corpo, turn(p.Lean, p.Turn, p.Tilt))
	local head = body * pivot(J.Cabeca, turn(p.HX, p.HY, p.HZ))
	local moves = {
		Corpo = body, Cabeca = head, Lanterna = head, OlhoE = head, OlhoD = head, Banquinho = CFrame.new(0, math.min(0, up), 0), -- (escondido, o carrinho desce junto)
		OrelhaE = head * pivot(J.OrelhaE, turn(p.EX, 0, p.EE)), OrelhaD = head * pivot(J.OrelhaD, turn(p.EX, 0, p.ED)),
		BracoE = body * pivot(J.BracoE, turn(p.AEx, p.AEy, p.AEz)), BracoD = body * pivot(J.BracoD, turn(p.ADx, p.ADy, p.ADz)),
		Rabo = body * pivot(J.Rabo, turn(0, 0, p.Tail)),
	}
	local F = MalaPose.Fist
	local fists = { E = at * moves.BracoE * CFrame.new(-F[1], F[2], F[3]), D = at * moves.BracoD * CFrame.new(F[1], F[2], F[3]) }
	local extra: { Extra } = {}
	if up > 0.05 then -- o caixote a mais, embaixo das patas
		local h = math.min(up, MalaPose.Lift)
		table.insert(extra, { Shape = "Block", At = at * CFrame.new(0, 1.22 + h / 2, 0.06), Size = Vector3.new(1.16, h, 0.78), Color = 0xC98A4B, Material = "Wood" })
	end
	local face = at * head
	if (p.Lids or 0) > 0.5 then -- a pálpebra fechada, com o cílio
		for _, s in { -1, 1 } do
			table.insert(extra, { Shape = "Ball", At = face * CFrame.new(s * 0.41, 4.14, -0.5), Size = Vector3.new(0.68, 0.74, 0.54), Color = LID })
			table.insert(extra, { Shape = "Block", At = face * CFrame.new(s * 0.41, 4.03, -0.755) * turn(0, s * -8, s * -5), Size = Vector3.new(0.44, 0.06, 0.05), Color = INK })
		end
	end
	local bubble = p.Bubble or 0
	if bubble > 0.05 then -- a bolha do ronco, na ponta do nariz
		local size = 0.16 + 0.62 * bubble
		local center = face * Vector3.new(0.16 + size * 0.32, 3.84 - size * 0.1, -0.78 - size * 0.42)
		table.insert(extra, { Shape = "Ball", At = CFrame.new(center), Size = Vector3.one * size, Color = 0xCDF0FF, Alpha = 0.45 })
		table.insert(extra, { Shape = "Ball", At = CFrame.new(center + Vector3.new(-size * 0.18, size * 0.2, -size * 0.36)), Size = Vector3.one * size * 0.2, Color = 0xFFFFFF, Alpha = 0.1 })
	end
	local held: CFrame? = nil
	if tool and HOLD[tool] then
		local h = HOLD[tool]
		held = (if h[1] == "BracoD" then fists.D else fists.E) * turn(h[2], h[3], h[4])
		if tool == "GazuaEstetoscopio" then -- a borracha: das duas orelhas até o disco
			local disc = (held :: CFrame) * Vector3.new(0, 0.02, 0.1)
			local chin = face * Vector3.new(0.1, 3.3, -0.72)
			local last = chin
			for i = 1, 5 do
				local u = i / 5
				local at2 = chin:Lerp(disc, u) + Vector3.new(0, -0.34 * math.sin(math.pi * u), -0.12 * math.sin(math.pi * u))
				table.insert(extra, rod(last, at2, 0.09, TUBE))
				last = at2
			end
			for _, s in { -1, 1 } do
				local mid = face * Vector3.new(s * 0.86, 3.62, -0.42)
				table.insert(extra, rod(chin, mid, 0.09, TUBE))
				table.insert(extra, rod(mid, face * Vector3.new(s * 0.86, 4.42, 0.06), 0.09, TUBE))
			end
		end
	end
	return { At = at, Moves = moves, Tool = held, Fists = fists, Extra = extra }
end

return MalaPose
