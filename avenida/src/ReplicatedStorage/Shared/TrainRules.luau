--[[
	TrainRules (ModuleScript em ReplicatedStorage > Shared)
	Regras puras do Expresso Cochilo, o trem abandonado do Deserto (builder/trem.py). Sem serviços do Roblox: testadas no Lune
	(tests/train_spec). Todo número vem do Config.Train. O servidor (Game/Train) decide a portada e a hora de acordar com elas; a tela
	(TrainFX) usa as mesmas só para mostrar.

	O frame de uma porta: a origem no meio do vão, -Z = a frente do trem (a locomotiva), X = a largura, Y = a altura.

	A PORTA NA CARA (s = Config.Train.Slam):
	  Crossed(from, to, s)       1 ou -1 = passou pelo vão, para o lado de +Z ou de -Z; nil = não passou
	  Run(), Chased(run, on, now, s)   a perseguição de uma pessoa: continua por Forget s depois que o último larga (o tombo do policial
	                             apaga o Chased enquanto ele está no chão), e só então as portadas dela voltam a zero
	  Door(), CanSlam(door, run, now, s), Slam(door, run, now, s), Shut(door, now)
	  Chaser(side, bodies, s)    o índice de quem vem atrás, do outro lado da porta; Free(people, s): ninguém no vão;
	  Through(side, spot, s)     a pessoa já saiu do vão; Bumps(side, body, s): deu de cara na porta fechada; Recoil(side, body, s): onde ele
	                             cai (o baque o joga um pouco para trás, e o pé não atravessa a porta)
	O TREM ACORDA (w = Config.Train.Wake): Wakes(last, now, w); Eye, Rock, Lamp e Hop dizem como ele está `age` s depois
	A TELA: Leaf(age, s) a porta que corre; Inside, Blocks e EndHides, o que some na frente da câmera
]]

local TrainRules = {}

export type Spot = { X: number, Y: number, Z: number }
export type Run = { Count: number, Last: number? }
export type Door = { ReadyAt: number, ShutUntil: number }
export type Box = { X: number, Y0: number, Y1: number, Z: number }
export type Hole = { X: number, Y0: number, Y1: number }

local function smooth(t: number): number
	t = math.clamp(t, 0, 1)
	return t * t * (3 - 2 * t)
end

local function inFrame(p: Spot, s: any, half: number): boolean
	return math.abs(p.X) <= half and math.abs(p.Y) <= s.High
end

---------------------------------------------------------------------
-- A porta na cara
---------------------------------------------------------------------

function TrainRules.Crossed(from: Spot, to: Spot, s: any): number?
	local side = if from.Z < 0 and to.Z >= 0 then 1 elseif from.Z > 0 and to.Z <= 0 then -1 else nil
	if side == nil or math.abs(to.Z - from.Z) > s.Jump then
		return nil
	end
	local t = from.Z / (from.Z - to.Z)
	local x, y = from.X + (to.X - from.X) * t, from.Y + (to.Y - from.Y) * t
	return if math.abs(x) <= s.Half and math.abs(y) <= s.High then side else nil
end

function TrainRules.Run(): Run
	return { Count = 0, Last = nil }
end

function TrainRules.Chased(run: Run, on: boolean, now: number, s: any): boolean
	if on then
		if run.Last == nil or now - run.Last > s.Forget then
			run.Count = 0
		end
		run.Last = now
		return true
	end
	if run.Last ~= nil and now - run.Last <= s.Forget then
		return true
	end
	run.Count, run.Last = 0, nil
	return false
end

function TrainRules.Door(): Door
	return { ReadyAt = 0, ShutUntil = 0 }
end

function TrainRules.CanSlam(door: Door, run: { Count: number }, now: number, s: any): boolean
	return now >= door.ReadyAt and run.Count < s.PerChase
end

function TrainRules.Slam(door: Door, run: { Count: number }, now: number, s: any)
	door.ReadyAt, door.ShutUntil = now + s.Rest, now + s.Hold
	run.Count += 1
end

function TrainRules.Shut(door: Door, now: number): boolean
	return now < door.ShutUntil
end

-- bodies: quem persegue e está de pé, no frame da porta. O mais perto dela, do lado oposto ao de quem passou
function TrainRules.Chaser(side: number, bodies: { Spot }, s: any): number?
	local best, near = nil :: number?, s.Reach
	for i, p in bodies do
		local d = math.sqrt(p.X * p.X + p.Z * p.Z)
		if p.Z * side < 0 and d <= near and math.abs(p.Y) <= s.High + 4 then
			best, near = i, d
		end
	end
	return best
end

function TrainRules.Free(people: { Spot }, s: any): boolean
	for _, p in people do
		if math.abs(p.Z) < s.Doorway and inFrame(p, s, s.Half) then
			return false
		end
	end
	return true
end

function TrainRules.Through(side: number, p: Spot, s: any): boolean
	return p.Z * side >= s.Past
end

function TrainRules.Bumps(side: number, p: Spot, s: any): boolean
	return p.Z * side <= 0 and math.abs(p.Z) <= s.Bump and inFrame(p, s, s.Half)
end

function TrainRules.Recoil(side: number, p: Spot, s: any): Spot
	return { X = math.clamp(p.X, -s.Lane, s.Lane), Y = p.Y, Z = -side * math.max(math.abs(p.Z), s.Back) }
end

-- a porta que corre, `age` s depois da batida: 0 = aberta, 1 = fechada. Fecha cada vez mais depressa, e abre com calma
function TrainRules.Leaf(age: number?, s: any): number
	if age == nil or age <= 0 or age >= s.Hold + s.Open then
		return 0
	elseif age < s.Close then
		local t = age / s.Close
		return t * t
	elseif age <= s.Hold then
		return 1
	end
	return 1 - smooth((age - s.Hold) / s.Open)
end

---------------------------------------------------------------------
-- O trem que acorda
---------------------------------------------------------------------

function TrainRules.Wakes(last: number?, now: number, w: any): boolean
	return last == nil or now - last >= w.Time + w.Rest
end

-- a pálpebra: 0 = dormindo, 1 = arregalada. Abre de susto (Lift s), pisca uma vez no meio e cai devagar nos últimos Drop s
function TrainRules.Eye(age: number?, w: any): number
	if age == nil or age <= 0 or age >= w.Time then
		return 0
	end
	local open = smooth(age / w.Lift) * (1 - smooth((age - (w.Time - w.Drop)) / w.Drop))
	local blink = math.abs(age - w.Blink)
	return if blink < 0.16 then open * blink / 0.16 else open
end

-- o tanto que ele está acordado: entra e sai de mansinho
local function awake(age: number, w: any): number
	return smooth(age / 0.5) * (1 - smooth((age - (w.Time - w.Drop)) / w.Drop))
end

-- o balanço do carro k (graus): cada um atrasado um pouco do da frente
function TrainRules.Rock(age: number?, k: number, w: any): number
	if age == nil or age <= 0 or age >= w.Time then
		return 0
	end
	return w.Rock * awake(age, w) * math.sin(age * w.Beat * 2 * math.pi - k * 0.9)
end

-- a luz de dentro do carro k: 1 = acesa. Pisca Flicker vezes por segundo, cada carro num tempo, com um fio de luz sempre aceso
function TrainRules.Lamp(age: number?, k: number, w: any): number
	if age == nil or age <= 0 or age >= w.Time then
		return 1
	end
	local wave = 0.5 + 0.5 * math.cos((age * w.Flicker + k * 0.37) * 2 * math.pi)
	return 1 - awake(age, w) * (1 - w.Dim) * (1 - wave)
end

-- o pulo do tatu (studs): o susto, um quique menor e o bumbum de volta no degrau
function TrainRules.Hop(age: number?, w: any): number
	if age == nil or age <= 0 or age >= w.Time then
		return 0
	end
	local t, high = age, w.Hop
	for _ = 1, 3 do
		local air = w.Air * math.sqrt(high / w.Hop)
		if t < air then
			local u = t / air
			return 4 * high * u * (1 - u)
		end
		t -= air
		high *= 0.3
	end
	return 0
end

---------------------------------------------------------------------
-- A câmera (no frame de um carro: a origem no meio dele, no piso; -Z = a frente do trem)
---------------------------------------------------------------------

function TrainRules.Inside(p: Spot, box: Box): boolean
	return math.abs(p.X) <= box.X and math.abs(p.Z) <= box.Z and p.Y >= box.Y0 and p.Y <= box.Y1
end

-- a casca deste carro fica entre a câmera e a cabeça de quem joga? Com a câmera dentro dele, não: a casca só se vê de fora
function TrainRules.Blocks(eye: Spot, head: Spot, box: Box): boolean
	if TrainRules.Inside(eye, box) then
		return false
	end
	local t0, t1 = 0, 1
	for _, axis in { { eye.X, head.X, -box.X, box.X }, { eye.Y, head.Y, box.Y0, box.Y1 }, { eye.Z, head.Z, -box.Z, box.Z } } do
		local from, d = axis[1], axis[2] - axis[1]
		if math.abs(d) < 1e-6 then
			if from < axis[3] or from > axis[4] then
				return false
			end
		else
			local a, b = (axis[3] - from) / d, (axis[4] - from) / d
			t0, t1 = math.max(t0, math.min(a, b)), math.min(t1, math.max(a, b))
		end
	end
	return t0 < t1
end

-- a parede da ponta em z: a linha da câmera passa por ela fora do vão da porta?
function TrainRules.EndHides(eye: Spot, head: Spot, z: number, hole: Hole): boolean
	if (eye.Z - z) * (head.Z - z) >= 0 then
		return false
	end
	local t = (z - eye.Z) / (head.Z - eye.Z)
	local x, y = eye.X + (head.X - eye.X) * t, eye.Y + (head.Y - eye.Y) * t
	return math.abs(x) > hole.X or y < hole.Y0 or y > hole.Y1
end

return TrainRules
