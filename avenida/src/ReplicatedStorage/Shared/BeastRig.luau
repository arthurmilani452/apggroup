--!strict
--[[
	BeastRig (ModuleScript em ReplicatedStorage > Shared): o esqueleto da fera da polícia (a onça, Config.BeastLook): um bicho de quatro patas com os nomes de peça
	do R15 (a perna da frente é o braço, a de trás é a perna) e mais o rabo em dois pedaços e o queixo. Lógica pura, testada no Lune; usam o servidor (BeastBody, que
	monta), os clipes (BeastClips) e as fotos (tools/preview/onca.luau).
	As juntas têm nome próprio (RootJoint, Spine, FrontR...): o clipe de gente que alguém tocar nele não acha nenhuma, e nada entorta.
	  BeastRig.Bone(label)       -> (a peça do boneco, o resto do rótulo)      "TailAPele" -> "TailA", "Pele"; "ArmRPlaca" -> "RightUpperArm", "Placa"
	  BeastRig.Joints(rig)       -> { { name, parent, child, at } }, de cima para baixo. A que acaba em R tem a da esquerda no espelho (L)
	  BeastRig.New(rig)          -> o corpo com a pose vazia e as quatro patas no chão: { pose, feet = { FR, FL, HR, HL }, ... }
	  BeastRig.Solve(b)          dobra as quatro pernas para as patas chegarem em b.feet, com o tronco e a anca como estão na pose. Cada pata = { x para fora, y, z
	                             (- = para a frente), calcanhar levantado em graus (- = os dedos para cima), virada para fora }, a partir de onde ela fica em pé
	  BeastRig.Frames(rig, pose) -> { [peça] = { x, y, z, r00..r22 } }: o ponto p do boneco em pé vai para giro*p + (x, y, z)
]]

local ClipRig = require(script.Parent.ClipRig)
local PedRig = require(script.Parent.PedRig)

local turn, mul, back, on, angles = ClipRig.turn, ClipRig.mul, ClipRig.back, ClipRig.on, ClipRig.angles

local BeastRig = {}

export type V = { number }
export type Joint = { name: string, parent: string, child: string, at: V }
type Frame = { m: V, o: V }
type Leg = { torso: boolean, names: { string }, s: V, u: V, l: V, wrist: V, toe: V, heel: V, side: number }
export type Beast = { pose: { [string]: V }, feet: { [string]: V }, rig: any, legs: { [string]: Leg }, [string]: any }

local MORE = { "TailA", "TailB", "Jaw" }

function BeastRig.Bone(label: string): (string?, string)
	for _, bone in MORE do
		if string.sub(label, 1, #bone) == bone then
			return bone, string.sub(label, #bone + 1)
		end
	end
	return PedRig.Limb(label)
end

function BeastRig.Joints(rig: any): { Joint }
	local out: { Joint } = {}
	for _, row in rig.Joints do
		local name, parent, child, at = row[1], row[2], row[3], row[4]
		table.insert(out, { name = name, parent = parent, child = child, at = at })
		if string.sub(name, -1) == "R" then
			table.insert(out, {
				name = string.sub(name, 1, -2) .. "L", at = { -at[1], at[2], at[3] },
				parent = (string.gsub(parent, "^Right", "Left")), child = (string.gsub(child, "^Right", "Left")),
			})
		end
	end
	return out
end

local function minus(a: V, b: V): V
	return { a[1] - b[1], a[2] - b[2], a[3] - b[3] }
end

-- a peça filha de uma junta: gira em volta do ponto `at`, que anda junto com a mãe
local function child(parent: Frame, at: V, pose: V?): Frame
	if not pose then
		return parent
	end
	local m = mul(parent.m, turn(pose))
	local a, b, move = on(parent.m, at), on(m, at), on(parent.m, { pose[4] or 0, pose[5] or 0, pose[6] or 0 })
	return { m = m, o = { parent.o[1] + a[1] - b[1] + move[1], parent.o[2] + a[2] - b[2] + move[2], parent.o[3] + a[3] - b[3] + move[3] } }
end

local STILL: Frame = { m = { 1, 0, 0, 0, 1, 0, 0, 0, 1 }, o = { 0, 0, 0 } }

function BeastRig.New(rig: any): Beast
	local at: { [string]: V } = {}
	for _, j in BeastRig.Joints(rig) do
		at[j.name] = j.at
	end
	local legs: { [string]: Leg } = {}
	for key, row in { F = { "Front", "Fore", "Paw", rig.Toe[1], rig.Heel[1] }, H = { "Hind", "Shank", "Hock", rig.Toe[2], rig.Heel[2] } } :: { [string]: { any } } do
		for side, k in { R = 1, L = -1 } do
			local s, e, w = at[row[1] .. side], at[row[2] .. side], at[row[3] .. side]
			legs[key .. side] = {
				torso = key == "F", names = { row[1] .. side, row[2] .. side, row[3] .. side }, s = s, u = minus(e, s), l = minus(w, e), wrist = w,
				toe = { w[1], 0, row[4] }, heel = { w[1], 0, row[5] }, side = k,
			}
		end
	end
	return { pose = {}, feet = { FR = { 0, 0, 0, 0 }, FL = { 0, 0, 0, 0 }, HR = { 0, 0, 0, 0 }, HL = { 0, 0, 0, 0 } }, rig = rig, legs = legs, at = at }
end

-- a perna: dois ossos que dobram para o lado de sempre (o cotovelo para trás, o joelho para a frente) e a pata virada como se pediu. Devolve quanto falta para chegar
local function reach(b: Beast, leg: Leg, frame: Frame, foot: V): number
	local heel = foot[4] or 0
	local pivot = if heel < 0 then leg.heel else leg.toe -- quem encosta no chão
	local paw = turn({ -heel, -(foot[5] or 0) * leg.side, 0 })
	local up = on(paw, minus(leg.wrist, pivot))
	local w = { pivot[1] + foot[1] * leg.side + up[1], pivot[2] + foot[2] + up[2], pivot[3] + foot[3] + up[3] }
	local s = on(frame.m, leg.s)
	local d = on(back(frame.m), { w[1] - s[1] - frame.o[1], w[2] - s[2] - frame.o[2], w[3] - s[3] - frame.o[3] })
	local u, l = leg.u, leg.l
	local lu, ll = math.sqrt(u[2] ^ 2 + u[3] ^ 2), math.sqrt(l[2] ^ 2 + l[3] ^ 2)
	local far = math.sqrt(d[1] ^ 2 + d[2] ^ 2 + d[3] ^ 2)
	local wide = u[1] + l[1]
	local flat = math.clamp(math.sqrt(math.max(0, far * far - wide * wide)), math.abs(lu - ll) + 0.05, lu + ll - 0.003)
	-- o ângulo entre os dois ossos (0 = esticada), para o mesmo lado do boneco em pé
	local rest = math.atan2(l[3], l[2]) - math.atan2(u[3], u[2])
	rest -= 2 * math.pi * math.round(rest / (2 * math.pi))
	local bend = math.acos(math.clamp((flat * flat - lu * lu - ll * ll) / (2 * lu * ll), -1, 1)) * (if rest < 0 then -1 else 1) - rest
	local c, sn = math.cos(bend), math.sin(bend)
	local v = { wide, u[2] + l[2] * c - l[3] * sn, u[3] + l[2] * sn + l[3] * c }
	-- abre para o lado (z) e depois gira para a frente ou para trás (x)
	local r = math.sqrt(v[1] ^ 2 + v[2] ^ 2)
	local open = math.clamp(-math.acos(math.clamp(d[1] * flat / math.max(far, 1e-6) / math.max(r, 1e-6), -1, 1)) - math.atan2(v[2], v[1]), -0.9, 0.9)
	local y = v[1] * math.sin(open) + v[2] * math.cos(open)
	local swing = math.atan2(d[3], d[2]) - math.atan2(v[3], y)
	local first, second = { math.deg(swing), 0, math.deg(open) }, { math.deg(bend), 0, 0 }
	b.pose[leg.names[1]], b.pose[leg.names[2]] = first, second
	b.pose[leg.names[3]] = angles(mul(back(mul(frame.m, mul(turn(first), turn(second)))), paw))
	return math.max(0, far - math.sqrt((lu + ll - 0.003) ^ 2 + wide * wide))
end

function BeastRig.Solve(b: Beast): number
	local torso = child(STILL, b.at.RootJoint, b.pose.RootJoint)
	local hip = child(torso, b.at.Spine, b.pose.Spine)
	local short = 0
	for key, leg in b.legs do
		short = math.max(short, reach(b, leg, if leg.torso then torso else hip, b.feet[key]))
	end
	return short
end

function BeastRig.Frames(rig: any, pose: { [string]: V }): { [string]: V }
	local frames: { [string]: Frame } = { HumanoidRootPart = STILL }
	local out: { [string]: V } = {}
	for _, j in BeastRig.Joints(rig) do
		local f = child(frames[j.parent], j.at, pose[j.name])
		frames[j.child] = f
		out[j.child] = { f.o[1], f.o[2], f.o[3], f.m[1], f.m[2], f.m[3], f.m[4], f.m[5], f.m[6], f.m[7], f.m[8], f.m[9] }
	end
	return out
end

return BeastRig
