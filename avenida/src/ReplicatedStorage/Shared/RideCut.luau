--[[
	RideCut (ModuleScript em ReplicatedStorage > Shared): as contas da CENA DE QUEM ABRIU UM VEÍCULO (os números: Config.FX.Rides.Scene; quem desenha: o RideScene).
	Puro: só números, CFrame e Vector3 (o Lune testa com o @lune/roblox), em segundos da cena e studs, no quadro da PESSOA: a origem no chão embaixo dela e a frente
	dela para -Z. Um caixote de feira despenca atrás dela com o guarda-sol fechado e um mico de vigia; o guarda-sol abre no susto, a caixa pousa, leva dois trancos
	de dentro para fora e abre como flor; a tampa vai embora com o guarda-sol e o mico, e o veículo pula para o lugar de onde o RideMoves.Mount sai: daí em diante
	quem mostra é o de verdade, que o servidor pôs embaixo dela (Config.Rides.Scene.Mount).
	  • RideCut.Crate(t, S) -> Crate              At = onde a caixa está; Fat e Tall = o amasso dela (largura e altura); Sun = quanto o guarda-sol está aberto; Moves =
	                                              { [junta] = CFrame }, no quadro dela; Up = a tampa ainda se vê?
	  • RideCut.Ride(t, S) -> (CFrame?, tamanho)  o veículo, ou nil enquanto está lá dentro
	  • RideCut.Clip(S, mount) -> Clip            o susto e a festa da pessoa (o clipe VeicSurpresa do BodyClips), até a hora de subir
	  • RideCut.Eye(t, S) -> (olho, alvo, lente)  a câmera de quem ganhou; no pouso da caixa ela treme
	  • RideCut.Top                               de onde o pano do guarda-sol fica pendurado
]]

local Kit = require(script.Parent.RideMovesKit)
local OpeningRules = require(script.Parent.OpeningRules)

local RideCut = {}

export type Crate = { At: CFrame, Fat: number, Tall: number, Sun: number, Moves: { [string]: CFrame }, Up: boolean }

local smooth, hump, mix, key, about = Kit.Smooth, Kit.Hump, Kit.Mix, Kit.Key, Kit.About
local rad, exp, sin, cos = math.rad, math.exp, math.sin, math.cos

local BOX = Kit.Shape("Caixa") :: any
local function joint(label: string): Vector3
	for _, j in BOX.Joints do
		if j.Label == label then
			return Vector3.new(j.At[1], j.At[2], j.At[3])
		end
	end
	error("RideCut: a caixa não tem a junta " .. label)
end
local HINGE = {} :: { [string]: Vector3 }
for _, label in { "ParedeF", "ParedeT", "ParedeE", "ParedeD", "Tampa", "Mico" } do
	HINGE[label] = joint(label)
end
RideCut.Top = Vector3.new(BOX.Points.Topo.At[1], BOX.Points.Topo.At[2], BOX.Points.Topo.At[3])
-- para onde cada parede tomba (a de cima dela para fora) e quanto espera pela da frente (s)
local WALLS: { [string]: { number } } = { ParedeF = { -1, 0, 0 }, ParedeE = { 0, 1, 0.03 }, ParedeD = { 0, -1, 0.05 }, ParedeT = { 1, 0, 0.08 } }

-- uma parede tombando: 0 = em pé, 1 = deitada; bate no chão e dá um pulinho
local function fall(x: number, time: number): number
	local u = math.max(0, x) / time
	return if u < 1 then u * u else 1 - 0.13 * exp(-7 * (x - time)) * math.abs(sin(15 * (x - time)))
end

function RideCut.Crate(t: number, S: any): Crate
	local moves: { [string]: CFrame } = {}
	-- a queda: em pé de guerra até o guarda-sol abrir; aí ela dá um tranco e desce balançando
	local glide = math.clamp((t - S.Open) / (S.Land - S.Open), 0, 1)
	local up = if t < S.Open then S.High + S.Fast * (S.Open - t) else S.High * (1 - glide * (1.55 - 0.55 * glide))
	local opened = math.max(0, t - S.Open)
	local sun = 1 - (1 - S.Shut) * exp(-15 * opened) * cos(25 * opened)
	local swing = (1 - glide * glide) * cos(2 * math.pi * (t - S.Open) / 0.7)
	local at = CFrame.new(0, up, S.Back) * CFrame.Angles(0, rad(S.Spin) * (1 - smooth(t / S.Land)), 0)
		* about(Vector3.new(0, 9, 0), CFrame.Angles(rad(0.45 * S.Swing) * swing, 0, rad(S.Swing) * swing))

	-- pousou: amassa; depois os trancos de quem quer sair
	local after = math.max(0, t - S.Land)
	local squash = 0.17 * exp(-9 * after) * cos(21 * after) * math.min(1, after / 0.03)
	local shake, lift = 0, 0
	for i, when in S.Knock do
		local h = hump(t, when, when + 0.045, when + 0.05, when + 0.115)
		shake += h * (if i % 2 == 0 then -1 else 1)
		lift += h
	end
	at *= CFrame.new(0, 0.34 * lift, 0) * CFrame.Angles(0, 0, rad(6) * shake)
	local lid = CFrame.new(0, 0.3 * lift, 0) * CFrame.Angles(0, 0, rad(-5) * shake)
	local sway = CFrame.Angles(0, 0, rad(-0.5 * S.Swing) * swing + rad(9) * exp(-5 * after) * sin(15 * after))
	local monkey = CFrame.new(0, 0.55 * lift + 0.5 * hump(after, 0.02, 0.09, 0.1, 0.2), 0) * CFrame.Angles(0, 0, rad(10) * swing * (if t < S.Open then 1 else 0.6))

	-- abriu: as paredes tombam e a tampa sobe, com o mico pendurado
	local open = t - S.Burst
	if open >= 0 then
		for label, w in WALLS do
			local angle = rad(S.Flat) * fall(open - w[3], S.Fall)
			moves[label] = about(HINGE[label], CFrame.Angles(w[1] * angle, 0, w[2] * angle))
		end
		lid = CFrame.new(-7 * open, 44 * open - 15 * open * open, 8 * open) * CFrame.Angles(0, rad(150) * open, rad(34) * smooth(open / 0.5))
		sun *= 1 - 0.3 * exp(-6 * open) * math.abs(sin(17 * open))
		monkey = CFrame.Angles(0, 0, rad(-82) * smooth(open / 0.16) + rad(15) * sin(27 * open))
	end
	moves.Tampa = about(HINGE.Tampa, lid)
	moves.Sol = moves.Tampa * about(HINGE.Tampa, sway)
	moves.Mico = moves.Sol * about(HINGE.Mico, monkey)
	return { At = at, Fat = 1 + squash * 0.55, Tall = 1 - squash, Sun = sun, Moves = moves, Up = open < 1.15 }
end

local GROW = { { 0, 0.3 }, { 0.5, 1.16 }, { 0.78, 0.96 }, { 1, 1 } }

function RideCut.Ride(t: number, S: any): (CFrame?, number)
	if t < S.Burst then
		return nil, 0
	end
	local u = math.min(1, (t - S.Burst) / (S.Out - S.Burst))
	if u < 1 then -- pula para fora, dando uma volta inteira
		local left = (1 - u) ^ 1.7
		return CFrame.new(0, mix(0.5, S.Ramp, u) + 4 * S.Jump * u * (1 - u), mix(S.Back, S.Slide, u))
			* CFrame.Angles(0, 2 * math.pi * left, 0) * CFrame.Angles(rad(24) * hump(u, 0, 0.25, 0.55, 0.96), 0, rad(-14) * sin(math.pi * u)), key(GROW, u)
	end
	-- e fica quicando no lugar, doido para sair, em cima da parede da frente (que virou rampa)
	local wait = t - S.Out
	local hop = math.abs(sin(math.pi * wait / 0.24)) * math.max(0.12, 0.62 - 1.6 * wait)
	return CFrame.new(0, S.Ramp + hop, S.Slide) * CFrame.Angles(rad(5) * hop / 0.6, 0, rad(2.5) * sin(math.pi * wait / 0.24)), 1
end

-- o susto: olha para o alto, cobre a cabeça, pula com o baque, espia por cima do ombro e comemora. Acaba em pé, na hora em que o RideFX a faz pular em cima
local BENT = { RightHip = { 35, 0, 4 }, LeftHip = { 35, 0, -4 }, RightKnee = { -60, 0, 0 }, LeftKnee = { -60, 0, 0 }, RightAnkle = { 25, 0, 0 }, LeftAnkle = { 25, 0, 0 } }
local FIRM = { RightHip = { 0, 0, 4 }, LeftHip = { 0, 0, -4 }, RightKnee = { 0, 0, 0 }, LeftKnee = { 0, 0, 0 }, RightAnkle = { 0, 0, 0 }, LeftAnkle = { 0, 0, 0 } }
local function pose(legs: { [string]: { number } }, more: { [string]: { number } }): { [string]: { number } }
	local out = table.clone(legs)
	for name, v in more do
		out[name] = v
	end
	return out
end
local function arms(x: number, open: number, elbow: number): (any, any, any, any)
	return { x, 0, open }, { x, 0, -open }, { elbow, 0, 0 }, { elbow, 0, 0 }
end
local function acting(legs: any, root: { number }, waist: { number }, neck: { number }, x: number, open: number, elbow: number): { [string]: { number } }
	local rs, ls, re, le = arms(x, open, elbow)
	return pose(legs, { Root = root, Waist = waist, Neck = neck, RightShoulder = rs, LeftShoulder = ls, RightElbow = re, LeftElbow = le })
end

function RideCut.Clip(S: any, mount: number): any
	return {
		Length = mount, Priority = 3, In = 0.1, Out = 0.08,
		Keys = {
			{ T = 0, Pose = acting(FIRM, { 0, 0, 0, 0, 0, 0 }, { 0, 0, 0 }, { 0, 0, 0 }, 6, 8, 12) },
			{ T = 0.2, Ease = "Out", Pose = acting(FIRM, { 0, 0, 0, 0, 0, 0 }, { 8, 16, 0 }, { 26, 26, 0 }, 14, 22, 34) },
			{ T = 0.46, Ease = "InOut", Pose = acting(FIRM, { 0, 0, 0, 0, 0, 0 }, { 10, 22, 0 }, { 34, 34, 0 }, 24, 30, 46) },
			{ T = 0.64, Ease = "Out", Pose = acting(BENT, { 0, 0, 0, 0, -0.26, 0 }, { -14, 0, 0 }, { -16, 0, 0 }, 158, -12, 96) },
			{ T = S.Land, Ease = "Out", Pose = acting(BENT, { 0, 0, 0, 0, -0.3, 0 }, { -20, 0, 0 }, { -18, 0, 0 }, 164, -14, 102) },
			{ T = S.Land + 0.12, Ease = "Out", Pose = acting(BENT, { 0, 0, 0, 0, 0.75, 0 }, { -6, 0, 0 }, { 6, 0, 0 }, 132, 30, 84) },
			{ T = S.Land + 0.24, Ease = "In", Pose = acting(BENT, { 0, 0, 0, 0, -0.2, 0 }, { -8, 18, 0 }, { 0, 30, 0 }, 60, 34, 74) },
			{ T = S.Burst + 0.06, Ease = "Out", Pose = acting(FIRM, { 0, 14, 0, 0, 0, 0 }, { 2, 34, 0 }, { 6, 46, 0 }, 54, 40, 82) },
			{ T = S.Burst + 0.3, Ease = "InOut", Pose = acting(FIRM, { 0, 18, 0, 0, 0, 0 }, { 6, 38, 0 }, { 14, 50, 0 }, 92, 26, 118) },
			{ T = S.Out, Ease = "Out", Pose = acting(FIRM, { 0, 0, 0, 0, 0.42, 0 }, { 8, 0, 0 }, { 12, 0, 0 }, 170, 20, 14) },
			{ T = S.Out + 0.16, Ease = "In", Pose = acting(BENT, { 0, 0, 0, 0, -0.22, 0 }, { -4, 0, 0 }, { 4, 0, 0 }, 150, 26, 40) },
			{ T = mount, Ease = "InOut", Pose = acting(FIRM, { 0, 0, 0, 0, 0, 0 }, { 0, 0, 0 }, { 0, 0, 0 }, 20, 12, 24) },
		},
	}
end

function RideCut.Eye(t: number, S: any): (Vector3, Vector3, number)
	local v = OpeningRules.Curve(S.Eye, t, 7, true)
	local after = t - S.Land
	local jolt = if after > 0 then S.Jolt * exp(-9 * after) * sin(46 * after) else 0
	return Vector3.new(v[1], v[2] + jolt, v[3]), Vector3.new(v[4], v[5] + jolt * 1.6, v[6]), v[7]
end

return RideCut
