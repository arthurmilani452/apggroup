--[[
	WeaponMoves (ModuleScript em ReplicatedStorage.Shared): como cada arma se mexe na mão de quem a usa. Puro: só CFrame e Vector3 (o Lune testa com o
	@lune/roblox). Quem toca é o WeaponFX (StarterPlayerScripts), pelo BodyAnim; dano, alcance, intervalo e acerto são do servidor (Combat).

	Aqui não se escreve ângulo de junta: cada quadro diz ONDE a mão está e PARA ONDE a arma aponta, e a conta (ArmIK) dobra o braço. Assim a mão
	fica no cabo, o taco descansa em cima do ombro e a arma não entra no corpo (o weaponmoves_spec confere).
	Medidas em studs no boneco padrão, no quadro da HumanoidRootPart: x = direita dele, y = para cima, z = para trás (a frente é -Z).
	Ombros em (±1, 0,85, 0), queixo em y 1,1, cintura em -0,8, chão em -3,2; o braço alcança 1,78 do ombro.
	Um quadro (Keys): T = segundo; Ease = o jeito de chegar nele (os do BodyClips; "Spline" passa direto, na velocidade dos vizinhos)
	  Waist, Neck       giros em graus, como no BodyClips (x - inclina para a frente, y + vira para a esquerda, z + tomba para a esquerda)
	  R, L              a palma direita e a esquerda; L = { "T", d } = a mão esquerda na arma, a d studs da direita, para o lado da ponta
	  Re, Le            para que lado o cotovelo aponta
	  Aim, Face         para onde a ponta da arma aponta e a frente dela (o gancho, o alto da pistola, a sola virada). Sem Face, o giro é livre
	  Spin              a arma gira no dedo (graus, em volta do lado dela); Slip = a arma escorrega ou sai da mão (studs, no quadro dela)
	  Turn              o corpo inteiro gira (graus): o pião do Taco de Alumínio
	  Root, RF, LF      só com ele parado: o corpo abaixa ou avança { x, y, z, px, py, pz } e cada pé pisa em { x, z, altura, ponta do pé em graus }
	Coisa que não aparece em nenhum quadro não é mexida: continua com a animação do Roblox (o braço esquerdo balança sozinho ao andar).

	Os laços (segurar, andar, guarda) vêm do WeaponKits, nesses quadros. Sacar, bater, apanhar e o nocaute vêm prontos do Blender (WeaponClips): cada
	junta já tem o seu giro, com poucos quadros. As respostas daqui são as mesmas para os dois.

	  • WeaponMoves.Kits[arma]       { Draw, Hold, Run, Strikes, Guard?, Hurt, KO } (nomes de movimentos) e as medidas da arma
	  • WeaponMoves.Clips            [nome] = clipe do BodyClips (as juntas de cima); o WeaponFX dá todos ao BodyClips.Add
	  • WeaponMoves.Legs[nome]       o nome do clipe das pernas, se o movimento tem (o nocaute é um clipe só, com o corpo inteiro)
	  • WeaponMoves.Behind[nome]     o nome do mesmo tranco para quem levou pelas costas
	  • WeaponMoves.Grip(nome)       o clipe (junta "Grip") de como a arma fica na mão, ou nil: gira o RightGrip
	  • WeaponMoves.At(nome, t)      a pose resolvida: { Joints, Tool?, PalmR, PalmL }, para os testes e as fotos
	  • WeaponMoves.Path(nome, d, de, até, n)   por onde passa o ponto a d studs da mão: { { posição, velocidade } } (as fotos)
	  • WeaponMoves.When(nome, x, z)  o segundo em que a arma acerta quem está naquela direção: o Hit; no pião (Sweep), a vez de cada um
	  • WeaponMoves.Pull(nome, t)     1 = a borracha do estilingue está na mão esquerda
	  • WeaponMoves.Show(jeito, t)    o tamanho e o giro do adesivo do acerto (Mark.Show do WeaponKits)
]]

local ArmIK = require(script.Parent.ArmIK)
local BodyClips = require(script.Parent.BodyClips)
local WeaponClips = require(script.Parent.WeaponClips)
local WeaponKits = require(script.Parent.WeaponKits)

local WeaponMoves = {}

export type Key = { [string]: any }
export type Move = {
	Length: number,
	Looped: boolean?,
	Priority: number,
	In: number,
	Out: number,
	Weapon: string?,
	Hit: number?, -- o segundo em que a arma chega no alvo (ou em que a coisa sai da mão)
	Show: number?, -- o segundo em que ela aparece na mão de quem saca
	Lead: string?, -- "L" = quem bate é a mão esquerda
	Trail: { number }?, -- o rastro acende de um segundo ao outro (sem isso, em volta do Hit)
	Sweep: { number }?, -- a arma dá a volta neste pedaço: cada um apanha quando ela passa por ele
	Smoke: number?, -- o segundo em que sai a fumacinha do cano
	Special: boolean?, -- o terceiro golpe seguido: maior
	Slam: boolean?, -- termina no chão: a onda abre onde bateu
	Keys: { Key }?, -- os quadros por conta (WeaponKits)...
	Whole: boolean?, -- o nocaute: o corpo inteiro num clipe só, com as pernas
	Joints: { [string]: string }?, -- ...ou as juntas prontas do Blender (WeaponClips), com o pião (Turn) e a borracha (Pull)
	Turn: string?,
	Pull: string?,
}

local Moves: { [string]: Move } = table.clone(WeaponKits.Moves) :: any
for name, move in WeaponClips :: any do
	Moves[name] = move
end
WeaponMoves.Moves = Moves
WeaponMoves.Kits = WeaponKits.Kits

---------------------------------------------------------------------
-- O boneco padrão (as medidas do R15 do Roblox) e a conta
---------------------------------------------------------------------

local rad, deg = math.rad, math.deg
local SHOULDER = { X = 0.9716, Y = 0.5975 }
local UPPER, LOWER = Vector3.new(0.5005, -0.7739, 0), Vector3.new(0, -0.9385, 0) -- do ombro ao cotovelo e do cotovelo à palma
local WRIST = 0.1316 -- do pulso ao meio da mão
local THIGH, SHIN = Vector3.new(0, -0.9207, 0), Vector3.new(0, -1.0097, 0)
local HIP = CFrame.new(0.4979, -0.2002, 0)
local ANKLE, SOLE = 0.106, 0.156
local FLOOR = -3.1924
local GRIP = CFrame.new(0, -0.15, 0) * CFrame.Angles(-math.pi / 2, 0, 0) -- o RightGripAttachment
local BEND = rad(62) -- o pulso dobra até aqui; o resto do giro é da arma dentro da mão
local FINE, COARSE = 1 / 30, 1 / 10 -- de quanto em quanto tempo o movimento vira quadro (golpes; laços)

local EASES: { [string]: (number) -> number } = {
	Linear = function(u: number): number
		return u
	end,
	In = function(u: number): number
		return u * u
	end,
	Out = function(u: number): number
		return 1 - (1 - u) * (1 - u)
	end,
	InOut = function(u: number): number
		return u * u * (3 - 2 * u)
	end,
	Back = function(u: number): number -- passa um pouco e volta
		local v = u - 1
		return 1 + 2.7 * v * v * v + 1.7 * v * v
	end,
}
WeaponMoves.Eases = EASES

type Point = { t: number, ease: string, v: { any } }
type Track = { Point }

local CHANNELS = { "Waist", "Neck", "R", "L", "Re", "Le", "Aim", "Face", "Spin", "Slip", "Turn", "Root", "RF", "LF", "Lw", "Pull" }
-- "milésimos números|milésimos números": uma junta pronta do Blender, com o tempo já em segundos
local function parse(text: string): { { number } }
	local rows = {}
	for part in string.gmatch(text, "[^|]+") do
		local row = {}
		for n in string.gmatch(part, "%S+") do
			table.insert(row, tonumber(n) :: number)
		end
		row[1] /= 1000
		table.insert(rows, row)
	end
	return rows
end

local tracksOf: { [string]: { [string]: Track } } = {}

local function tracks(name: string): { [string]: Track }
	local out = tracksOf[name]
	if out then
		return out
	end
	out = {}
	for _, key in Moves[name].Keys or {} do
		for _, channel in CHANNELS do
			local v = key[channel]
			if v ~= nil then
				local list = out[channel] or {}
				out[channel] = list
				table.insert(list, { t = key.T, ease = key.Ease or "InOut", v = if type(v) == "table" then v else { v } })
			end
		end
	end
	for channel, text in { Turn = Moves[name].Turn, Pull = Moves[name].Pull } :: { [string]: string } do
		local list = {}
		for i, row in parse(text) do
			list[i] = { t = row[1], ease = "Linear", v = { row[2] } }
		end
		out[channel] = list
	end
	tracksOf[name] = out
	return out
end

-- os números de uma coisa no segundo t (nil = o movimento não fala dela). `at` traduz um valor especial ({ "T", d }) em números
local function sample(list: Track?, t: number, looped: number?, at: ((any) -> { number })?): { number }?
	if not list then
		return nil
	end
	local n = #list
	local i = 1
	while i < n and list[i + 1].t <= t do
		i += 1
	end
	local a, b = list[i], list[i + 1]
	local va = if at then at(a.v) else a.v
	if t <= a.t or not b then
		return va
	end
	local vb = if at then at(b.v) else b.v
	local span = b.t - a.t
	local u = (t - a.t) / span
	local out = table.create(#va, 0)
	if b.ease ~= "Spline" then
		local w = EASES[b.ease](u)
		for k = 1, math.max(#va, #vb) do
			local x = va[k] or 0
			out[k] = x + ((vb[k] or 0) - x) * w
		end
		return out
	end
	local before, after = list[i - 1], list[i + 2]
	local tb, ta = if before then before.t else 0, if after then after.t else 0
	if looped and n > 2 then
		if not before then
			before, tb = list[n - 1], list[n - 1].t - looped
		end
		if not after then
			after, ta = list[2], list[2].t + looped
		end
	end
	local pb = if before then (if at then at(before.v) else before.v) else nil
	local pa = if after then (if at then at(after.v) else after.v) else nil
	local u2, u3 = u * u, u * u * u
	for k = 1, math.max(#va, #vb) do
		local x, y = va[k] or 0, vb[k] or 0
		local ma = if pb then (y - (pb[k] or 0)) / (b.t - tb) * span else 0
		local mb = if pa then ((pa[k] or 0) - x) / (ta - a.t) * span else 0
		out[k] = (2 * u3 - 3 * u2 + 1) * x + (u3 - 2 * u2 + u) * ma + (3 * u2 - 2 * u3) * y + (u3 - u2) * mb
	end
	return out
end

-- os dois quadros em volta do segundo t e o quanto já andou de um para o outro (nil nos cantos e no "Spline")
local function between(list: Track, t: number): (number?, number?, number)
	for i = 2, #list do
		local a, b = list[i - 1], list[i]
		if t > a.t and t < b.t then
			if b.ease == "Spline" then
				return nil, nil, 0
			end
			return a.t, b.t, EASES[b.ease]((t - a.t) / (b.t - a.t))
		end
	end
	return nil, nil, 0
end

local function angles(v: { number }?): CFrame
	return if v then CFrame.Angles(rad(v[1]), rad(v[2] or 0), rad(v[3] or 0)) else CFrame.identity
end

local function vector(v: { number }): Vector3
	return Vector3.new(v[1], v[2], v[3])
end

local function unit(v: Vector3, other: Vector3): Vector3
	return if v.Magnitude > 1e-4 then v.Unit else other
end

-- `v` sem a parte dele na direção de `axis`
local function flat(v: Vector3, axis: Vector3, other: Vector3): Vector3
	local w = v - axis * v:Dot(axis)
	if w.Magnitude < 0.05 then
		w = other - axis * other:Dot(axis)
	end
	return w.Unit
end

-- a dobra do pulso até BEND: o giro em volta do antebraço é livre (a palma vira), o resto para no limite
local function limit(wrist: CFrame): CFrame
	local up = wrist.UpVector
	local angle = math.acos(math.clamp(up.Y, -1, 1))
	if angle <= BEND then
		return wrist
	end
	local axis = Vector3.yAxis:Cross(up)
	axis = if axis.Magnitude > 1e-4 then axis.Unit else Vector3.xAxis
	return CFrame.fromAxisAngle(axis, BEND - angle) * wrist
end

-- a arma virada para `point`, com a frente (na pistola e no chinelo, o alto) para `face`; sem face, o giro é livre
local function frame(kit: any, point: Vector3, face: Vector3?, fore: CFrame): CFrame
	if kit.Axis == "Y" then
		local front = if face
			then flat(face, point, Vector3.new(0, 0, -1))
			else -flat(fore.UpVector, point, fore.LookVector) -- giro livre: os dedos seguem o antebraço
		return CFrame.fromMatrix(Vector3.zero, point:Cross(-front), point, -front)
	end
	local up = flat(face or fore.LookVector, point, Vector3.yAxis)
	return CFrame.fromMatrix(Vector3.zero, up:Cross(-point), up, -point)
end

export type Pose = { Joints: { [string]: CFrame }, Grip: CFrame?, Tool: CFrame?, Frame: CFrame?, PalmR: Vector3?, PalmL: Vector3?, Turn: CFrame, Far: { [string]: number } }

-- o giro da arma num quadro escrito
local rests: { [string]: { [number]: CFrame } } = {}
local function rest(name: string, t: number): CFrame
	local list = rests[name] or {}
	rests[name] = list
	local cf = list[t]
	if not cf then
		cf = WeaponMoves.At(name, t).Frame
		list[t] = cf
	end
	return cf
end

-- o mesmo para os que vêm do Blender: as juntas já estão prontas, falta só seguir o braço até a arma
local function ready(name: string, t: number): Pose
	local joints: { [string]: CFrame } = {}
	local function read(clip: any)
		for joint, v in BodyClips.Sample(clip, t) do
			joints[joint] = CFrame.new(v[4], v[5], v[6]) * CFrame.Angles(v[1], v[2], v[3])
		end
	end
	read(WeaponMoves.Clips[name])
	if WeaponMoves.Legs[name] then
		read(WeaponMoves.Clips[WeaponMoves.Legs[name]])
	end
	local none = CFrame.new()
	local torso = CFrame.new(0, -0.5995, 0) * (joints.Waist or none) * CFrame.new(0, 0.849, 0)
	local pose: Pose = { Joints = joints, Turn = angles({ 0, (sample(tracks(name).Turn, t) or { 0 })[1], 0 }), Far = {} }
	for side, word in { [1] = "Right", [-1] = "Left" } do
		local fore = torso * CFrame.new(side * SHOULDER.X, SHOULDER.Y, 0) * (joints[word .. "Shoulder"] or none) * CFrame.new(side * UPPER.X, UPPER.Y, 0) * (joints[word .. "Elbow"] or none)
		if side < 0 then
			pose.PalmL = fore * LOWER
			continue
		end
		pose.PalmR = fore * LOWER
		local clip = WeaponMoves.Grip(name)
		if clip then
			local v = BodyClips.Sample(clip, t).Grip
			local grip = CFrame.new(v[4], v[5], v[6]) * CFrame.Angles(v[1], v[2], v[3])
			local hand = CFrame.new(fore * (LOWER + Vector3.new(0, WRIST, 0))) * fore.Rotation * (joints.RightWrist or none) * CFrame.new(0, -WRIST, 0)
			pose.Grip, pose.Tool = grip, hand * GRIP * grip
		end
	end
	return pose
end

-- o corpo no segundo t do movimento. Tool, PalmR e PalmL são no quadro da raiz, sem o Root (que só entra com ele parado)
function WeaponMoves.At(name: string, t: number): Pose
	local move = Moves[name]
	if move.Joints then
		return ready(name, t)
	end
	local list = tracks(name)
	local loop = if move.Looped then move.Length else nil
	local kit = WeaponMoves.Kits[move.Weapon or ""]
	local joints: { [string]: CFrame } = {}
	local far: { [string]: number } = {}

	local function read(channel: string, at: ((any) -> { number })?): { number }?
		return sample(list[channel], t, loop, at)
	end
	local waist, neck = read("Waist"), read("Neck")
	if waist then
		joints.Waist = angles(waist)
	end
	if neck then
		joints.Neck = angles(neck)
	end
	local torso = CFrame.new(0, -0.5995, 0) * angles(waist) * CFrame.new(0, 0.849, 0)

	-- o braço leva a palma ao ponto; devolve o antebraço e a palma
	local function arm(side: number, target: Vector3, lean: { number }?): (CFrame, Vector3)
		local word = if side > 0 then "Right" else "Left"
		local top = torso * CFrame.new(side * SHOULDER.X, SHOULDER.Y, 0)
		local up = Vector3.new(side * UPPER.X, UPPER.Y, 0)
		local way = if lean then top:VectorToObjectSpace(vector(lean)) else nil
		local shoulder, elbow = ArmIK.Solve(up, LOWER, top:PointToObjectSpace(target), side, way)
		joints[word .. "Shoulder"], joints[word .. "Elbow"] = shoulder, elbow
		local fore = top * shoulder * CFrame.new(up) * elbow
		local palm = fore * LOWER
		far[word] = (palm - target).Magnitude
		return fore, palm
	end

	local pose: Pose = { Joints = joints, Turn = angles({ 0, (read("Turn") or { 0 })[1], 0 }), Far = far }
	local right = read("R")
	local aim = read("Aim")
	local point = if aim then unit(vector(aim), Vector3.yAxis) else nil
	if right then
		local fore, palm = arm(1, vector(right), read("Re"))
		pose.PalmR = palm
		if point and kit then
			-- como a arma fica (Y dela para cima do cabo, -Z a frente) e a mão que a segura desse jeito
			local face = read("Face")
			local tool = frame(kit, point, if face then vector(face) else nil, fore)
			local from, to, w = between(list.Aim, t)
			if from and to then -- entre dois quadros a ponta anda em arco e a arma rola pelo lado mais curto, sem capotar na mão
				local a, b = rest(name, from), rest(name, to)
				local pa, pb = if kit.Axis == "Y" then a.UpVector else a.LookVector, if kit.Axis == "Y" then b.UpVector else b.LookVector
				local axis = pa:Cross(pb)
				axis = if axis.Magnitude > 1e-4 then axis.Unit else a.RightVector
				local arc = math.acos(math.clamp(pa:Dot(pb), -1, 1))
				local side, goal = (CFrame.fromAxisAngle(axis, arc) * a).RightVector, b.RightVector
				local roll = math.atan2(side:Cross(goal):Dot(pb), side:Dot(goal))
				point = CFrame.fromAxisAngle(axis, arc * w) * pa
				tool = CFrame.fromAxisAngle(point :: Vector3, roll * w) * CFrame.fromAxisAngle(axis, arc * w) * a
			end
			pose.Frame = tool
			local wrist = limit(fore.Rotation:Inverse() * tool * GRIP.Rotation:Inverse())
			joints.RightWrist = wrist
			local hand = CFrame.new((fore * CFrame.new(LOWER + Vector3.new(0, WRIST, 0))).Position) * fore.Rotation * wrist * CFrame.new(0, -WRIST, 0)
			local held = hand * GRIP
			local grip = held.Rotation:Inverse() * tool
			local slip = read("Slip") or kit.Slip
			local spin = read("Spin")
			if spin then
				local pivot = CFrame.new(vector(kit.Pivot or { 0, 0, 0 }))
				grip *= pivot * CFrame.Angles(rad(spin[1]), 0, 0) * pivot:Inverse()
			end
			if slip then
				grip *= CFrame.new(slip[1], slip[2], slip[3])
			end
			pose.Grip = grip
			pose.Tool = held * grip
		end
	end
	if list.L then
		local palm = pose.PalmR or Vector3.zero
		local held = read("L", function(v: any): { number }
			if v[1] ~= "T" then
				return v
			end
			local p = palm + (point or Vector3.yAxis) * v[2]
			return { p.X + (v[3] or 0), p.Y + (v[4] or 0), p.Z + (v[5] or 0) }
		end) :: { number }
		local _, left = arm(-1, vector(held), read("Le"))
		pose.PalmL = left
		local turn = read("Lw")
		if turn then
			joints.LeftWrist = angles(turn)
		end
	end

	-- as pernas: só com ele parado (outro clipe)
	local root = read("Root")
	if root or list.RF or list.LF then
		root = root or { 0, 0, 0 }
		local r = root :: { number }
		local body = CFrame.new(r[4] or 0, r[5] or 0, r[6] or 0) * pose.Turn * angles(r)
		joints.Root = body
		local lower = CFrame.new(0, -1, 0) * body * CFrame.new(0, 0.2002, 0)
		for side, channel in { [1] = "RF", [-1] = "LF" } do
			local foot = read(channel) or { side * 0.5, 0 }
			local word = if side > 0 then "Right" else "Left"
			local stand = pose.Turn * CFrame.new(foot[1], FLOOR + (foot[3] or 0), foot[2]) * CFrame.Angles(rad(foot[4] or 0), 0, 0)
			local ankle = stand * Vector3.new(0, SOLE + ANKLE, 0)
			local hip = lower * CFrame.new(side * HIP.X, HIP.Y, 0)
			local a, b = ArmIK.Leg(THIGH, SHIN, hip:PointToObjectSpace(ankle), side)
			joints[word .. "Hip"], joints[word .. "Knee"] = a, b
			joints[word .. "Ankle"] = (hip * a * b).Rotation:Inverse() * stand.Rotation
			far[word .. "Foot"] = ((hip * a * CFrame.new(THIGH) * b * CFrame.new(SHIN)).Position - ankle).Magnitude
		end
	end
	return pose
end

---------------------------------------------------------------------
-- De lugares para juntas: o clipe que o BodyAnim toca
---------------------------------------------------------------------

-- o giro em graus (a ordem do CFrame.Angles), perto do quadro de antes: 179 graus vira -181, e não um pulo de uma volta
local function turnOf(cf: CFrame, last: { number }?): { number }
	local x, y, z = cf:ToEulerAnglesXYZ()
	local a, b = { deg(x), deg(y), deg(z) }, { deg(x) + 180, 180 - deg(y), deg(z) + 180 }
	if not last then
		return if math.abs(a[1]) + math.abs(a[3]) <= math.abs((b[1] + 180) % 360 - 180) + math.abs((b[3] + 180) % 360 - 180) + 90 then a else b
	end
	local best, least = a, math.huge
	for _, v in { a, b } do
		local gap = 0
		for k = 1, 3 do
			v[k] += 360 * math.floor((last[k] - v[k]) / 360 + 0.5)
			gap += math.abs(v[k] - last[k])
		end
		if gap < least then
			best, least = v, gap
		end
	end
	return best
end

local LEG = { Root = true, RightHip = true, RightKnee = true, RightAnkle = true, LeftHip = true, LeftKnee = true, LeftAnkle = true }

type Baked = { Upper: { Key }, Legs: { Key }, Grip: { Key }? }
local baked: { [string]: Baked } = {}

-- os segundos que viram quadro: os escritos no movimento (a pancada cai certinha neles) e, entre um e outro, de passo em passo
local function times(move: Move): { number }
	local step = if move.Looped then COARSE else FINE
	local out = { 0 }
	local keys = move.Keys :: { Key }
	for i = 2, #keys do
		local from, to = keys[i - 1].T, keys[i].T
		local count = math.max(1, math.floor((to - from) / step + 0.5))
		for k = 1, count do
			table.insert(out, if k == count then to else from + (to - from) * k / count)
		end
	end
	return out
end

local function bake(name: string): Baked
	local done = baked[name]
	if done then
		return done
	end
	local move = Moves[name]
	local out: Baked = { Upper = {}, Legs = {}, Grip = {} }
	if move.Joints then
		for joint, text in move.Joints do
			local list: { Key } = if joint == "Grip" then out.Grip :: { Key } elseif LEG[joint] and not move.Whole then out.Legs else out.Upper
			for _, row in parse(text) do
				table.insert(list, { T = row[1], Ease = "Linear", Pose = { [joint] = { row[2], row[3], row[4], row[5], row[6], row[7] } } })
			end
		end
		for _, row in if move.Turn then parse(move.Turn) else {} do -- correndo, o pião gira o corpo com as pernas do Roblox
			table.insert(out.Upper, { T = row[1], Ease = "Linear", Pose = { Root = { 0, row[2], 0, 0, 0, 0 } } })
		end
		baked[name] = out
		return out
	end
	local last: { [string]: { number } } = {}
	local turning = tracks(name).Turn ~= nil
	for _, t in times(move) do
		local pose = WeaponMoves.At(name, t)
		local upper, legs = {}, {}
		for joint, cf in pose.Joints do
			local v = turnOf(cf, last[joint])
			if joint == "Root" then
				if turning then -- o pião passa de uma volta: o giro é o do quadro, não o da conta
					v[2] = (sample(tracks(name).Turn, t) :: { number })[1]
				end
				v[4], v[5], v[6] = cf.X, cf.Y, cf.Z
			end
			last[joint] = v
			if LEG[joint] then
				legs[joint] = v
			else
				upper[joint] = v
			end
		end
		if turning then
			upper.Root = { 0, (sample(tracks(name).Turn, t) :: { number })[1], 0, 0, 0, 0 }
		end
		table.insert(out.Upper, { T = t, Ease = "Linear", Pose = upper })
		table.insert(out.Legs, { T = t, Ease = "Linear", Pose = legs })
		if pose.Grip then
			local v = turnOf(pose.Grip, last.Grip)
			last.Grip = { v[1], v[2], v[3] }
			v[4], v[5], v[6] = pose.Grip.X, pose.Grip.Y, pose.Grip.Z
			table.insert(out.Grip :: { Key }, { T = t, Ease = "Linear", Pose = { Grip = v } })
		end
	end
	baked[name] = out
	return out
end
WeaponMoves.Bake = bake

local grips: { [string]: any } = {}

function WeaponMoves.Grip(name: string): any?
	if grips[name] == nil then
		local move = Moves[name]
		local keys = if move and move.Weapon then bake(name).Grip else nil
		grips[name] = if keys and #keys > 0
			then { Length = move.Length, Looped = move.Looped, Priority = move.Priority, In = 0, Out = 0, Keys = keys }
			else false
	end
	return grips[name] or nil
end

-- o ponto da arma a `d` studs da mão (ou a mão que bate) no segundo t, no quadro da raiz. legs = parado: o corpo também anda e gira nas pernas
function WeaponMoves.Spot(name: string, d: number, t: number, legs: boolean?): Vector3
	local kit = WeaponMoves.Kits[Moves[name].Weapon or ""]
	local pose = WeaponMoves.At(name, t)
	local tool = pose.Tool
	local at: Vector3
	if tool then
		at = if kit.Axis == "Y" then tool * Vector3.new(0, d, 0) else tool * Vector3.new(0, 0, -d)
	elseif Moves[name].Lead == "L" then
		at = pose.PalmL :: Vector3
	else
		at = (pose.PalmR or pose.PalmL) :: Vector3
	end
	if legs and pose.Joints.Root then
		return CFrame.new(0, -1, 0) * pose.Joints.Root * CFrame.new(0, 1, 0) * at
	end
	return pose.Turn * at
end

-- por onde passa o ponto da arma a `d` studs da mão, do segundo `from` ao `to`, em n pedaços (a posição e a velocidade, no quadro da raiz)
function WeaponMoves.Path(name: string, d: number, from: number, to: number, n: number): { { Vector3 } }
	local function spot(t: number): Vector3
		return WeaponMoves.Spot(name, d, t)
	end
	local out = {}
	local e = 0.004
	for i = 0, n do
		local t = from + (to - from) * i / n
		out[i + 1] = { spot(t), (spot(t + e) - spot(t - e)) / (2 * e) }
	end
	return out
end

---------------------------------------------------------------------
-- O adesivo do acerto: o tamanho (1 = o do WeaponKits) e o giro (graus) no segundo t; cada arma aparece de um jeito (Mark.Show)
---------------------------------------------------------------------

local function back(u: number): number -- passa um pouco do lugar e volta
	local v = u - 1
	return 1 + 2.7 * v * v * v + 1.7 * v * v
end
WeaponMoves.Back = back

local SHOWS: { [string]: (number) -> (number, number) } = {
	Pop = function(t: number): (number, number) -- estoura
		local u = math.min(1, t / 0.09)
		return 0.35 + 0.65 * back(u), (1 - u) * -26
	end,
	Stamp = function(t: number): (number, number) -- carimba: vem de fora e bate
		local u = math.min(1, t / 0.06)
		local bump = if t > 0.06 and t < 0.16 then math.sin((t - 0.06) / 0.1 * math.pi) * 0.08 else 0
		return 1.7 - 0.7 * u * u - bump, 0
	end,
	Burst = function(t: number): (number, number) -- a onda abre até o fim
		local u = math.min(1, t / 0.2)
		return 0.4 + 0.75 * (1 - (1 - u) * (1 - u)), u * 14
	end,
	Slash = function(_: number): (number, number) -- os riscos crescem um por um (o WeaponFX)
		return 1, 0
	end,
	Aim = function(t: number): (number, number) -- a mira fecha no alvo
		local u = math.min(1, t / 0.12)
		return 1.8 - 0.8 * back(u), (1 - u) * 90
	end,
	Shine = function(t: number): (number, number) -- o brilho gira e pisca
		local u = math.min(1, t / 0.12)
		return 0.2 + 0.8 * back(u) + 0.07 * math.sin(t * 60), 45 * (1 - u) + t * 40
	end,
	Buzz = function(t: number): (number, number) -- o choque pula de lado
		local beat = math.floor(t / 0.045)
		return if beat % 2 == 0 then 1 else 0.86, ({ 0, 38, -22, 60, 12 })[beat % 5 + 1]
	end,
}

function WeaponMoves.Show(kind: string, t: number): (number, number)
	return SHOWS[kind](t)
end

local turns: { [string]: { { Vector3 } } } = {}

function WeaponMoves.When(name: string, x: number, z: number): number
	local move = Moves[name]
	local sweep = move.Sweep
	local best = move.Hit or 0
	if not sweep then
		return best
	end
	local path = turns[name] or WeaponMoves.Path(name, 2.6, sweep[1], sweep[2], 20)
	turns[name] = path
	local goal, least = math.atan2(x, -z), math.huge
	for i, spot in path do -- a primeira passada: quem está na frente apanha no Hit, não no fim da volta
		local gap = math.abs((math.atan2(spot[1].X, -spot[1].Z) - goal + math.pi) % (2 * math.pi) - math.pi)
		if gap < least then
			best, least = sweep[1] + (sweep[2] - sweep[1]) * (i - 1) / (#path - 1), gap
		elseif least < math.rad(30) then
			break
		end
	end
	return math.max(best, move.Hit or 0)
end

function WeaponMoves.Pull(name: string, t: number): number
	local v = sample(tracks(name).Pull, t)
	return if v then v[1] else 0
end

---------------------------------------------------------------------
-- Os clipes
---------------------------------------------------------------------

-- quem leva pelas costas é jogado para a frente: o tranco de frente, virado
local function behind(name: string): { Key }
	local out = {}
	for i, key in bake(name).Upper do
		local pose = {}
		for joint, v in key.Pose do
			pose[joint] = if joint == "Waist" or joint == "Neck" then { -v[1], v[2], v[3] } else v
		end
		out[i] = { T = key.T, Ease = key.Ease, Pose = pose }
	end
	return out
end

WeaponMoves.Clips = {} :: { [string]: any }
WeaponMoves.Legs = {} :: { [string]: string }
WeaponMoves.Behind = {} :: { [string]: string }
for name, move in Moves do
	local function clip(part: string): any
		return {
			Length = move.Length,
			Looped = move.Looped,
			Priority = move.Priority,
			In = move.In,
			Out = move.Out,
			Keys = {},
			Make = function(): { Key } -- os quadros só são feitos na primeira vez que alguém toca o clipe (BodyClips.Tracks)
				return (bake(name) :: any)[part]
			end,
		}
	end
	WeaponMoves.Clips[name] = clip("Upper")
	local list = tracks(name)
	if if move.Joints then move.Joints.Root ~= nil and not move.Whole else (list.Root or list.RF or list.LF) ~= nil then
		WeaponMoves.Clips[name .. "Legs"] = clip("Legs")
		WeaponMoves.Legs[name] = name .. "Legs"
	end
	if move.Joints and not move.Weapon and not move.Whole then
		local turned = clip("Upper")
		turned.Make = function(): { Key }
			return behind(name)
		end
		WeaponMoves.Clips[name .. "Behind"] = turned
		WeaponMoves.Behind[name] = name .. "Behind"
	end
end

return WeaponMoves
