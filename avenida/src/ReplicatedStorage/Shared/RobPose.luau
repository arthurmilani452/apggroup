--[[
	RobPose: onde fica cada pedaço do corpo do ladrão (e a ferramenta, o saco, a gaveta e a câmera) em cada instante da cena do roubo. Puro:
	só CFrame e Vector3 (o Lune testa com o @lune/roblox). As cenas são os dados de Shared/RobActs; quem desenha são o RobStage (o
	corpo e o resto, para todo mundo) e o RobberyScene (a câmera, só de quem rouba); as fotos de estudo saem do tools/preview/roubo.

	Uma cena tem 5 partes, nesta ordem: Enter (chega no caixa), Work (a pancada, que se repete até dar o tempo do segurar; com uma WorkB na
	cena, as duas se revezam, para não ficar igual), Last (a última, que acaba no instante em que o segurar completa), Grab (a gaveta aberta:
	o dinheiro para o saco) e Leave (volta para o lugar).
	Tudo é medido no quadro do caixa: a origem no meio da base dele, -Z a frente (a rua), +Y para cima, em studs. Nas cenas dos itens das
	vitrines (Shared/RobItems), a origem é o meio do tampo do pedestal, -Z do lado em que o ladrão está; rig.Item é o tamanho do item.

	  • RobPose.At(act, t, hold, after?) -> (parte, segundo dentro dela, repetição)    after = segundos desde que o segurar completou
	  • RobPose.Length(act) -> number                         quanto dura o que vem depois do segurar (Grab + Leave)
	  • RobPose.Solve(act, rig, parte, segundo, casa, extra?) -> State        casa = onde o ladrão está de verdade (o pé dele, no quadro do caixa)
	  • RobPose.Beats(act, hold) -> { { t, kind, power, at? } }               as batidas (som, faísca, tremida), em ordem, no relógio da cena
	  • RobPose.Shake(act, beats, now) -> CFrame                              o tranco do caixa naquele instante
	  • RobPose.Camera(act, parte, segundo, hold, aspect, beats?, now?, espelhada?, giros?) -> (CFrame, lente, a distância do ponto olhado)
	  • RobPose.Mouth(act, state) -> CFrame                   de onde o dinheiro sai (-Z = para onde ele voa); o que voa é o Shared/RobMoney
	  • RobPose.Progress(act, t, hold, after?) -> 0 a 1       quanto do serviço já foi; RobPose.CutAt(act, progresso) = o ponto do corte
	  • RobPose.Mirror(act) -> act                            a mesma cena do outro lado: o x trocado em tudo e a mão direita no lugar da esquerda
]]

local ArmIK = require(script.Parent.ArmIK)
local BodyClips = require(script.Parent.BodyClips)

local RobPose = {}

export type Link = { C0: CFrame, C1: CFrame }
-- Stand = do chão ao meio da HumanoidRootPart; Item = largura, altura e fundo do item da vitrine (só nas cenas dele)
-- Low e Twist = só nos gestos feitos no lugar (Shared/RobGestures): o quanto ele agacha (studs) e o quanto a cintura vira para a coisa (radianos)
export type Rig = { Stand: number, Scale: number, Joints: { [string]: Link }, Item: Vector3?, Low: number?, Twist: number? }
export type State = {
	Mark: CFrame, -- o chão embaixo do ladrão desenhado
	Root: CFrame, -- onde a HumanoidRootPart estaria para o corpo ficar ali
	Joints: { [string]: CFrame }, -- o Transform de cada junta (o da raiz sem o desvio do lugar)
	Torso: CFrame,
	Palms: { R: CFrame, L: CFrame },
	Holding: { R: boolean, L: boolean }, -- a mão está levando notas da gaveta para o saco
	Tool: CFrame?,
	Tip: Vector3?, -- a ponta da ferramenta
	Cash: CFrame, -- de onde as mãos tiram o dinheiro
	Drawer: number, -- 0 fechada, 1 aberta
	Bag: number, -- o tamanho do saco (0 = não aparece)
	BagAt: CFrame, -- a base dele
	Lift: CFrame, -- o caixa inteiro fora do lugar (sem a tremida): quem o ladrão levanta
	Miss: { [string]: number }, -- o quanto faltou para cada mão (R, L) e cada pé (RF, LF) chegar onde a cena pediu
	Item: CFrame?, -- o item da vitrine: o meio da base dele (nil = sumiu)
	ItemScale: number,
	Prop: CFrame?, -- a outra peça da cena (ventosa, pano, saco de areia...): o meio da base dela
	PropScale: number,
	Pane: number, -- o vidro da frente: 0 no lugar, 1 levantado
	Lines: { { Vector3 } }, -- cordas e linhas esticadas: { de, até }
	Beams: number, -- os lasers: 0 apagados, 1 acesos
	Web: number, -- a trinca do vidro da frente
	Glory: number, -- os raios atrás do item
}

local PHASES = { "Enter", "Work", "WorkB", "Pop", "Shock", "Last", "Grab", "Leave" }

-- o que cada coisa faz enquanto a cena não diz nada
local REST: { [string]: any } = {
	Mark = "Home",
	Root = { 0, 0, 0 },
	Waist = { 0, 0, 0 },
	Neck = { 0, 0, 0 },
	R = { "B", 1.5, -1, -0.3 },
	L = { "B", -1.5, -1, -0.3 },
	RF = { "M", 0.5, 0, 0 },
	LF = { "M", -0.5, 0, 0 },
	Tool = false,
	Drawer = 0,
	Bag = 0,
	BagAt = "Bag",
	Lift = { 0, 0, 0 },
	Item = { "C", 0, 0.3, 0 }, -- flutuando em cima do tampo, como no mapa
	Fit = 0, -- 0 = do tamanho de verdade; 1 = do tamanho de carregar (Act.Carry); 2 = sumiu
	Prop = false,
	Pane = 0,
	Line = 0,
	Beam = 0,
	Web = 0, -- a trinca do vidro: 0 inteiro, 1 a teia toda (Shared/RobGlass)
	Glory = 0, -- os raios atrás do troféu, de 0 a 1
	Hair = 0, -- o cabelo e o chapéu em pé (o choque do RobItemsHack), de 0 a 1
}
local CARRY = 2.6 -- o maior lado do item na mão, sem Act.Carry

local EASES: { [string]: (number) -> number } = {
	Back = function(u: number): number -- passa um pouco e volta
		local v = u - 1
		return 1 + 2.7 * v * v * v + 1.7 * v * v
	end,
	Fast = function(u: number): number -- quase tudo no começo (o estouro)
		return 1 - (1 - u) ^ 4
	end,
	Slam = function(u: number): number -- quase tudo no fim (a pancada)
		return u * u * u
	end,
}

local function ease(name: string?, u: number): number
	local f = EASES[name or "InOut"] or BodyClips.Eases[name or "InOut"] or BodyClips.Eases.Linear
	return f(u)
end

---------------------------------------------------------------------
-- As linhas do tempo
---------------------------------------------------------------------

type Point = { t: number, ease: string?, v: any, arc: number }
type Part = { length: number, tracks: { [string]: { Point } } }

local compiled: { [any]: { [string]: Part } } = {}

-- cada coisa vira uma linha do tempo só dela, e cada parte começa de onde a de antes parou (a Work, que se repete, de onde ela mesma para)
local function compile(act: any): { [string]: Part }
	local out: { [string]: Part } = {}
	local now = table.clone(REST)
	for _, phase in PHASES do
		local clip = act[phase]
		if clip then
			local tracks: { [string]: { Point } } = {}
			for name in REST do
				local list: { Point } = {}
				for _, key in clip.Keys do
					if key[name] ~= nil then
						table.insert(list, { t = key.T, ease = key.Ease, v = key[name], arc = key.Arc or 0 })
					end
				end
				if #list == 0 or list[1].t > 0 then
					local from = if phase == "Work" and #list > 0 then list[#list].v else now[name]
					table.insert(list, 1, { t = 0, ease = nil, v = from, arc = 0 })
				end
				now[name] = list[#list].v
				tracks[name] = list
			end
			out[phase] = { length = clip.Length, tracks = tracks }
		end
	end
	return out
end

function RobPose.Compile(act: any): { [string]: Part }
	local c = compiled[act]
	if not c then
		c = compile(act)
		compiled[act] = c
	end
	return c
end

-- os dois quadros vizinhos, o peso já com a curva, e o arco da passagem
local function pick(list: { Point }, t: number): (any, any, number, number)
	local i = 1
	while i < #list and list[i + 1].t <= t do
		i += 1
	end
	local a, b = list[i], list[i + 1]
	if not b then
		return a.v, a.v, 0, 0
	end
	local u = math.clamp((t - a.t) / math.max(1e-4, b.t - a.t), 0, 1)
	return a.v, b.v, ease(b.ease, u), b.arc * 4 * u * (1 - u)
end

local function mix(a: number, b: number, w: number): number
	return a + (b - a) * w
end

-- três giros (graus) e um deslocamento (studs do boneco de tamanho 1)
local function turn(list: { Point }, t: number, scale: number): CFrame
	local a, b, w = pick(list, t)
	return CFrame.new(mix(a[4] or 0, b[4] or 0, w) * scale, mix(a[5] or 0, b[5] or 0, w) * scale, mix(a[6] or 0, b[6] or 0, w) * scale)
		* CFrame.Angles(math.rad(mix(a[1], b[1], w)), math.rad(mix(a[2], b[2], w)), math.rad(mix(a[3], b[3], w)))
end

---------------------------------------------------------------------
-- Que parte da cena é agora
---------------------------------------------------------------------

function RobPose.Length(act: any): number
	return act.Grab.Length + act.Leave.Length
end

-- quantas vezes a Work toca neste segurar, e quanto dura cada uma
local function loops(act: any, hold: number): (number, number, number)
	local enter, last = act.Enter.Length, act.Last.Length
	local fit = math.min(1, hold / (enter + last)) -- segurar curto: a chegada e a última encolhem juntas
	local span = hold - (enter + last) * fit
	if not act.Work or span < 0.05 then
		return fit, 0, 0
	end
	local n = math.max(1, math.floor(span / act.Work.Length + 0.5))
	return fit, n, span / n
end

function RobPose.At(act: any, t: number, hold: number, after: number?): (string, number, number)
	if after then
		if after < act.Grab.Length then
			return "Grab", math.max(0, after), 0
		end
		return "Leave", math.min(after - act.Grab.Length, act.Leave.Length), 0
	end
	t = math.clamp(t, 0, hold)
	local fit, n, each = loops(act, hold)
	local enter, last = act.Enter.Length * fit, act.Last.Length * fit
	if t < enter then
		return "Enter", t / fit, 0
	elseif n == 0 or t >= hold - last then
		return "Last", math.clamp((t - (hold - last)) / fit, 0, act.Last.Length), 0
	end
	local k = math.min(n - 1, math.floor((t - enter) / each))
	local name = if act.WorkB and k % 2 == 1 then "WorkB" else "Work"
	return name, math.clamp((t - enter - k * each) / each, 0, 1) * act[name].Length, k
end

-- quanto do serviço já foi (a parte do meio do segurar, de 0 a 1): o corte do maçarico anda com isto
function RobPose.Progress(act: any, t: number, hold: number, after: number?): number
	if after then
		return 1
	end
	local fit, n, each = loops(act, hold)
	return math.clamp((t - act.Enter.Length * fit) / math.max(0.05, n * each), 0, 1)
end

-- o ponto do corte: uma volta na parede do lado (act.Cut = { x, y, z, raio })
function RobPose.CutAt(act: any, progress: number): CFrame
	local cut, a = act.Cut, 2 * math.pi * progress
	if act.CutGlass then -- no vidro da frente do pedestal: a volta fica de frente para o ladrão
		return CFrame.new(cut[1] - (cut.Way or 1) * cut[4] * math.sin(a), cut[2] + cut[4] * math.cos(a), cut[3])
	end
	return CFrame.new(cut[1], cut[2] + cut[4] * math.cos(a), cut[3] + cut[4] * math.sin(a))
end

---------------------------------------------------------------------
-- O corpo
---------------------------------------------------------------------

local function link(joints: { [string]: Link }, name: string): Link
	return joints[name] or { C0 = CFrame.identity, C1 = CFrame.identity }
end

-- o membro de duas juntas: do ombro (ou quadril) ao cotovelo (joelho) e dele à ponta
local function limb(joints: { [string]: Link }, side: string, top: string, middle: string, ending: string): (CFrame, Vector3, Vector3)
	local a, b, c = link(joints, side .. top), link(joints, side .. middle), link(joints, side .. ending)
	local upper = (a.C1:Inverse() * b.C0).Position
	local lower = (b.C1:Inverse() * c.C0).Position
	return a.C0, upper, lower
end

function RobPose.Solve(act: any, rig: Rig, phase: string, t: number, home: CFrame, extra: { Shake: CFrame?, Progress: number? }?): State
	local tracks = RobPose.Compile(act)[phase].tracks
	local s, joints = rig.Scale, rig.Joints
	local shake = extra and extra.Shake or CFrame.identity

	-- onde ele pisa: a subida faz a curva por cima da quina do balcão
	local function mark(v: any): CFrame
		if v == "Home" then
			return home
		end
		return CFrame.new(v[1], v[2], v[3]) * CFrame.Angles(0, math.rad(v[4]), 0)
	end
	local ma, mb, mw, arc = pick(tracks.Mark, t)
	local from, to = mark(ma), mark(mb)
	local rise = to.Position.Y - from.Position.Y
	local height = if rise > 0 then 1 - (1 - mw) * (1 - mw) else mw * mw
	local flat = from:Lerp(to, mw)
	local at = Vector3.new(flat.Position.X, from.Position.Y + rise * height + arc, flat.Position.Z)
	local M = CFrame.new(at) * flat.Rotation

	-- o caixa, a gaveta, o saco e a ferramenta
	local lift = turn(tracks.Lift, t, 1)
	local C = lift * shake
	local da, db, dw = pick(tracks.Drawer, t)
	local drawer = mix(da, db, dw)
	if act.Crack and (phase == "Work" or phase == "WorkB" or phase == "Last") then -- cede um pouco a cada puxada
		drawer = math.max(drawer, act.Crack * (extra and extra.Progress or 0))
	end
	local D = if act.Cash
		then (if act.Cash[4] then CFrame.identity else C) * CFrame.new(act.Cash[1], act.Cash[2], act.Cash[3]) -- (o 4º = o monte no balcão, que não sai dali)
		else C * CFrame.new(0, 0, -drawer * (act.Slide or 1.6))
	local ba, bb, bw = pick(tracks.Bag, t)
	local bag = mix(ba, bb, bw)
	if act.Fill then -- o saco que cresce com o progresso (os gestos no lugar)
		bag *= mix(act.Fill[1], act.Fill[2], extra and extra.Progress or 0)
	end
	local G = if act.Bag then CFrame.new(act.Bag[1], act.Bag[2], act.Bag[3]) * CFrame.Angles(0, math.rad(act.Bag[4] or 0), 0) else CFrame.identity
	local function number(name: string): number
		local a, b, w = pick(tracks[name], t)
		return mix(a, b, w)
	end

	-- o tronco: raiz, cintura e pescoço
	local H = M * CFrame.new(0, rig.Stand, 0)
	local root = turn(tracks.Root, t, s)
	local waist = turn(tracks.Waist, t, s)
	local neck = turn(tracks.Neck, t, s)
	if rig.Low then
		root = CFrame.new(0, -rig.Low, 0) * root
		waist = CFrame.Angles(0, rig.Twist or 0, 0) * waist
	end
	local lower = H * link(joints, "Root").C0 * root * link(joints, "Root").C1:Inverse()
	local upper = lower * link(joints, "Waist").C0 * waist * link(joints, "Waist").C1:Inverse()
	local head = upper * link(joints, "Neck").C0 * neck * link(joints, "Neck").C1:Inverse()

	local T: CFrame? = nil
	local frames: { [string]: CFrame } = { C = C, D = D, G = G, M = M, B = upper, H = lower, N = head }
	if act.Cut then
		frames.O = C * RobPose.CutAt(act, extra and extra.Progress or 0)
	end
	-- o item: do tamanho de verdade até o de carregar, e daí até sumir. Os pontos no quadro dele (I) contam em meios lados (x, z) e em alturas (y)
	local size = rig.Item or Vector3.one
	local fit = number("Fit")
	local small = (act.Carry or CARRY) / math.max(size.X, size.Y, size.Z)
	local itemScale = if fit <= 1 then mix(1, math.min(1, small), fit) else math.min(1, small) * math.max(0, 2 - fit)
	-- S: o lugar em que o meio do item fica na altura dos olhos (Act.Eye), seja ele baixinho ou comprido
	frames.S = C * CFrame.new(0, math.max(0.3, (act.Eye or 1.7) - size.Y * itemScale / 2), 0)
	frames.U = upper * CFrame.new(0, size.Y * itemScale, 0) -- o item pendurado nas mãos de quem está de cabeça para baixo: a altura marcada é a do topo dele
	local function spot(v: any): Vector3
		if v[1] == "I" then
			return Vector3.new(v[2] * size.X / 2, v[3] * size.Y, v[4] * size.Z / 2) * itemScale
		end
		return Vector3.new(v[2], v[3], v[4]) * (if v[1] == "M" or v[1] == "B" or v[1] == "H" or v[1] == "N" then s else 1)
	end
	local function place(v: any): CFrame
		return frames[v[1]] * CFrame.new(spot(v)) * CFrame.Angles(math.rad(v[5] or 0), math.rad(v[6] or 0), math.rad(v[7] or 0))
	end
	-- o item e a outra peça: cada um pode estar preso ao outro, ou a uma mão (aí, só depois dos braços)
	local loose: { [string]: string } = { I = "Item", P = "Prop" }
	local function settle()
		for _ = 1, 2 do
			for letter, name in loose do
				local a, b, w, arced = pick(tracks[name], t)
				a, b = a or b, b or a
				if a and frames[a[1]] and frames[b[1]] then
					frames[letter] = CFrame.new(0, arced, 0) * place(a):Lerp(place(b), w)
					loose[letter] = nil
				end
			end
		end
	end
	settle()
	-- a ferramenta: a ponta dela (act.Tip, no desenho do modelo) num lugar, o cabo saindo dali numa direção
	local tipAt: Vector3? = nil
	local ta, tb, tw, tarc = pick(tracks.Tool, t)
	local tool = ta or tb
	if tool then
		if not ta or not tb then
			ta, tb, tw = tool, tool, 0
		end
		local function tip(v: any): (Vector3, Vector3)
			local f = frames[v[1]]
			return f * spot(v), f:VectorToWorldSpace(Vector3.new(v[5], v[6], v[7]).Unit)
		end
		local pa, da2 = tip(ta)
		local pb, db2 = tip(tb)
		local y = -da2:Lerp(db2, tw).Unit
		local x = y:Cross(if math.abs(y.Y) < 0.97 then Vector3.yAxis else Vector3.zAxis).Unit
		T = CFrame.new(pa:Lerp(pb, tw) + Vector3.new(0, tarc, 0))
			* CFrame.fromMatrix(Vector3.zero, x, y, x:Cross(y))
			* CFrame.Angles(0, math.rad(mix(ta[8] or 0, tb[8] or 0, tw)), 0)
			* CFrame.new(-act.Tip[1], -act.Tip[2], -act.Tip[3])
		frames.T = T :: CFrame
		tipAt = pa:Lerp(pb, tw) + Vector3.new(0, tarc, 0)
		frames.X = CFrame.new(tipAt) * M.Rotation
	end
	frames.T = frames.T or upper
	settle()

	local out: { [string]: CFrame } = { Root = root, Waist = waist, Neck = neck }
	local palms, holding, miss = {} :: any, {} :: any, {} :: any
	for _, side in { "Right", "Left" } do
		local letter, sign = string.sub(side, 1, 1), if side == "Right" then 1 else -1
		-- o braço: a palma vai ao ponto
		local a, b, w, lifted = pick(tracks[letter], t)
		local function point(v: any): Vector3
			return (frames[v[1]] or upper) * spot(v)
		end
		local target = point(a):Lerp(point(b), w) + Vector3.new(0, lifted + 4 * w * (1 - w) * (b[5] or 0), 0)
		local top, up, low = limb(joints, side, "Shoulder", "Elbow", "Wrist")
		low += link(joints, side .. "Wrist").C1:Inverse().Position -- até o meio da mão
		local shoulder = upper * top
		local st, et = ArmIK.Solve(up, low, shoulder:PointToObjectSpace(target), sign)
		out[side .. "Shoulder"], out[side .. "Elbow"] = st, et
		palms[letter] = shoulder * st * CFrame.new(up) * et * CFrame.new(low)
		miss[letter] = (palms[letter].Position - target).Magnitude
		holding[letter] = a[1] == "D" and b[1] ~= "D"
		-- a perna: o pé pisa onde a cena manda
		local fa, fb, fw, farc = pick(tracks[letter .. "F"], t)
		local pa, pb = place({ fa[1], fa[2], fa[3], fa[4] }), place({ fb[1], fb[2], fb[3], fb[4] })
		local sole = pa.Position:Lerp(pb.Position, fw) + Vector3.new(0, farc, 0)
		local pitch = math.rad(mix(fa[5] or 0, fb[5] or 0, fw))
		local flatFoot = M.Rotation
		if fa[1] == "H" or fb[1] == "H" then -- o pé preso ao quadril (pendurado, de ponta-cabeça) acompanha o corpo
			flatFoot = (if fa[1] == "H" then lower.Rotation else flatFoot):Lerp(if fb[1] == "H" then lower.Rotation else flatFoot, fw)
		end
		flatFoot *= CFrame.Angles(pitch, 0, 0)
		local hipTop, thigh, shin = limb(joints, side, "Hip", "Knee", "Ankle")
		local ankleLink = link(joints, side .. "Ankle")
		local footHalf = 0.156 * s
		local ankle = sole + flatFoot.UpVector * (footHalf + ankleLink.C1.Position.Y)
		local hip = lower * hipTop
		local ht, kt = ArmIK.Leg(thigh, shin, hip:PointToObjectSpace(ankle), sign)
		out[side .. "Hip"], out[side .. "Knee"] = ht, kt
		out[side .. "Ankle"] = (hip * ht * kt).Rotation:Inverse() * flatFoot
		miss[letter .. "F"] = ((hip * ht * CFrame.new(thigh) * kt * CFrame.new(shin)).Position - ankle).Magnitude
	end
	-- o saco: no lugar dele, noutro quadro, ou na mão de quem o levanta (pendurado pela boca, em pé)
	local function hang(v: any): CFrame
		if v == "Bag" then
			return G
		elseif frames[v[1]] then
			return place(v)
		end
		return CFrame.new(palms[v[1]].Position + Vector3.new(0, -1.75 * bag, 0)) * M.Rotation * CFrame.new(v[2], v[3], v[4]) * CFrame.Angles(math.rad(v[5] or 0), math.rad(v[6] or 0), math.rad(v[7] or 0))
	end
	local ga, gb, gw = pick(tracks.BagAt, t)
	local bagAt = hang(ga):Lerp(hang(gb), gw)
	-- o que está na mão: em pé, do lado para onde ele olha
	frames.R, frames.L = CFrame.new(palms.R.Position) * M.Rotation, CFrame.new(palms.L.Position) * M.Rotation
	settle()
	local lines = {}
	if number("Line") > 0.5 then
		for i, l in act.Lines or {} do
			if frames[l.From[1]] and frames[l.To[1]] then
				lines[i] = { frames[l.From[1]] * spot(l.From), frames[l.To[1]] * spot(l.To) }
			end
		end
	end
	local function shown(name: string): (boolean, number)
		local a, b, w = pick(tracks[name], t)
		return a ~= false and a ~= nil, mix(if a then a[8] or 1 else 1, if b then b[8] or 1 else 1, w)
	end
	local itemOn = shown("Item")
	local propOn, propScale = shown("Prop")
	return {
		Mark = M,
		Root = H,
		Joints = out,
		Torso = upper,
		Palms = palms,
		Holding = holding,
		Tool = if ta or tb then T else nil,
		Tip = tipAt,
		Cash = D,
		Drawer = drawer,
		Bag = bag,
		BagAt = bagAt,
		Lift = lift,
		Miss = miss,
		Item = if itemOn and itemScale > 0.02 then frames.I else nil,
		ItemScale = itemScale,
		Prop = if propOn then frames.P else nil,
		PropScale = propScale,
		Pane = number("Pane"),
		Lines = lines,
		Beams = number("Beam"),
		Web = number("Web"),
		Glory = number("Glory"),
		Hair = number("Hair"),
	}
end

---------------------------------------------------------------------
-- As batidas e o tranco do caixa
---------------------------------------------------------------------

export type Beat = { t: number, kind: string, power: number, at: { number }? }

function RobPose.Beats(act: any, hold: number): { Beat }
	local out: { Beat } = {}
	local function add(phase: string, start: number, rate: number)
		for _, b in act[phase].Beats or {} do
			table.insert(out, { t = start + b[1] * rate, kind = b[2], power = b[3] or 1, at = b[4] })
		end
	end
	local fit, n, each = loops(act, hold)
	add("Enter", 0, fit)
	for k = 0, n - 1 do
		local name = if act.WorkB and k % 2 == 1 then "WorkB" else "Work"
		add(name, act.Enter.Length * fit + k * each, each / act[name].Length)
	end
	add("Last", hold - act.Last.Length * fit, fit)
	add("Grab", hold, 1)
	add("Leave", hold + act.Grab.Length, 1)
	table.sort(out, function(a: Beat, b: Beat): boolean
		return a.t < b.t
	end)
	return out
end

-- cada pancada joga o caixa para o lado contrário do ladrão (act.Side) e ele balança até parar; sem Side, ele pula no lugar
function RobPose.Shake(act: any, beats: { Beat }, now: number): CFrame
	local push, tilt = 0, 0
	for _, b in beats do
		local age = now - b.t
		if (b.kind == "Hit" or b.kind == "Burst") and age >= 0 and age < 0.7 then
			local k = b.power * math.exp(-8 * age)
			push += k * 0.16 * math.cos(34 * age)
			tilt += k * 0.085 * math.sin(34 * age + 0.6)
		end
	end
	if not act.Side then
		return CFrame.new(0, math.abs(push) * 1.1, math.abs(push) * 0.5) * CFrame.Angles(tilt * 0.8, 0, tilt)
	end
	local way = -act.Side
	return CFrame.new(way * push, math.abs(tilt) * 1.6, 0) * CFrame.Angles(0, 0, -way * tilt)
end

---------------------------------------------------------------------
-- A câmera
---------------------------------------------------------------------

local function v3(p: { number }): Vector3
	return Vector3.new(p[1], p[2], p[3])
end

-- Shot.Else = { A, B }: a outra câmera, para quando a de sempre não cabe naquele lugar (turns[n] = RobPose.ELSE)
RobPose.ELSE = 360

-- flip = a mesma cena vista do outro lado (as vitrines: de um lado pode ter parede); turns = quantos graus cada câmera (pelo número dela nos
-- Shots) anda em volta do ponto que ela olha, para sair de trás de alguma coisa (o RobberyScene mede)
function RobPose.Camera(act: any, phase: string, t: number, hold: number, aspect: number, beats: { Beat }?, now: number?, flip: boolean?, turns: { [number]: number }?): (CFrame, number, number)
	-- quanto da parte já passou (a Work conta todas as repetições juntas)
	local u = t / act[phase].Length
	if phase == "WorkB" or phase == "Pop" or phase == "Shock" then
		phase = "Work"
	end
	if phase == "Work" and act.Live and now then -- ao vivo ninguém sabe quanto falta: a câmera só vai chegando perto
		u = (now - act.Enter.Length) / act.Drift
	elseif phase == "Work" and now then
		local fit, n, each = loops(act, hold)
		u = (now - act.Enter.Length * fit) / math.max(0.05, n * each)
	end
	u = math.clamp(u, 0, 1)
	local shot, number = act.Shots[1], 1
	for i, s in act.Shots do
		if s.Phase == phase and u >= (s.From or 0) - 1e-6 then
			shot, number = s, i
		end
	end
	local turned = turns and turns[number] or 0
	local view = if turned == RobPose.ELSE and shot.Else then shot.Else else shot
	local a, b = view.A, view.B or view.A
	local w = ease(shot.Ease or "InOut", math.clamp((u - (shot.From or 0)) / math.max(1e-3, (shot.To or 1) - (shot.From or 0)), 0, 1))
	local pos, look = v3(a.Pos):Lerp(v3(b.Pos), w), v3(a.Look):Lerp(v3(b.Look), w)
	local fov, roll = mix(a.Fov or 60, b.Fov or a.Fov or 60, w), mix(a.Roll or 0, b.Roll or a.Roll or 0, w)
	if flip then
		pos, look, roll = Vector3.new(-pos.X, pos.Y, pos.Z), Vector3.new(-look.X, look.Y, look.Z), -roll
	end
	if turned ~= 0 and turned ~= RobPose.ELSE then
		pos = look + CFrame.Angles(0, math.rad(turned), 0) * (pos - look)
	end
	-- cada pancada sacode a câmera (Act.Kick = o quanto a mais, e aí a lente também dá um soco para dentro)
	local kick, swing, hard, punch = 0, 0, act.Kick or 1, 0
	for _, beat in beats or {} do
		local age = (now or 0) - beat.t
		if (beat.kind == "Hit" or beat.kind == "Burst" or beat.kind == "Pop" or beat.kind == "Shock") and age >= 0 and age < 0.6 then
			local k = beat.power * math.exp(-9 * age)
			kick += k * math.cos(46 * age)
			swing += k * math.sin(39 * age)
			punch += k * math.exp(-5 * age)
		end
	end
	if act.Kick then
		fov -= 4.5 * punch * hard
	end
	kick, swing = kick * hard, swing * hard
	local cf = CFrame.lookAt(pos, look) * CFrame.new(swing * 0.1, kick * 0.12, -math.abs(kick) * 0.35) * CFrame.Angles(0, 0, math.rad(roll + swing * 1.6))
	-- na tela mais estreita que 16:9 a lente abre, para caber a mesma cena
	if aspect < 16 / 9 then
		fov = math.min(100, math.deg(2 * math.atan(math.tan(math.rad(fov / 2)) * (16 / 9) / aspect)))
	end
	return cf, fov, (look - pos).Magnitude
end

---------------------------------------------------------------------
-- A cena do outro lado
---------------------------------------------------------------------

local OTHER = { R = "L", L = "R", RF = "LF", LF = "RF" }

-- { x, y, z, ... }: troca o sinal dos números desses lugares (do from-ésimo em diante, contando o quadro)
local function swap(v: any, places: { number }): any
	if type(v) ~= "table" then
		return v
	end
	local out = table.clone(v)
	for _, i in places do
		if type(out[i]) == "number" then
			out[i] = -out[i]
		end
	end
	if OTHER[out[1]] then
		out[1] = OTHER[out[1]]
	end
	return out
end

-- que números de cada coisa mudam de lado: o x, e os giros em volta de y e de z
local TURN, SPOT, PIECE = { 2, 3, 4 }, { 2 }, { 2, 6, 7 }
local SIDES: { [string]: { number } } = {
	Mark = { 1, 4 }, Root = TURN, Waist = TURN, Neck = TURN, Lift = TURN, R = SPOT, L = SPOT, RF = SPOT, LF = SPOT,
	Tool = { 2, 5, 8 }, BagAt = PIECE, Item = PIECE, Prop = PIECE,
}
local mirrored: { [any]: any } = {}

function RobPose.Mirror(act: any): any
	if mirrored[act] then
		return mirrored[act]
	end
	local out = table.clone(act)
	for _, phase in PHASES do
		local clip = act[phase]
		if clip then
			local keys, beats = {}, {}
			for i, key in clip.Keys do
				local k = {}
				for name, v in key do
					k[OTHER[name] or name] = if SIDES[name] then swap(v, SIDES[name]) else v
				end
				keys[i] = k
			end
			for i, b in clip.Beats or {} do
				local copy = table.clone(b)
				copy[4] = swap(b[4], { 1 })
				beats[i] = copy
			end
			out[phase] = { Length = clip.Length, Keys = keys, Beats = beats }
		end
	end
	for name, places in { Bag = { 1, 4 }, Mouth = { 1, 4 }, Cash = { 1 }, Tip = { 1 }, Cut = { 1 }, Light = { 1 }, Pane = { 1 }, Break = { 1 } } do
		out[name] = swap(act[name], places)
	end
	if out.Cut then
		out.Cut.Way = -(act.Cut.Way or 1)
	end
	out.Side = act.Side and -act.Side
	local function each(list: any, f: (any) -> any): any
		local got = list and {}
		for i, v in list or {} do
			got[i] = f(v)
		end
		return got
	end
	out.Lights = each(act.Lights, function(v: any): any
		return swap(v, { 1 })
	end)
	out.Lines = each(act.Lines, function(l: any): any
		local copy = table.clone(l)
		copy.From, copy.To = swap(l.From, SPOT), swap(l.To, SPOT)
		return copy
	end)
	out.Beams = each(act.Beams, function(b: any): any
		return { swap(b[1], { 1 }), swap(b[2], { 1 }), b[3] }
	end)
	local function view(s: any): any
		local copy = table.clone(s)
		for _, k in { "A", "B" } do
			if s[k] then
				copy[k] = table.clone(s[k])
				copy[k].Pos, copy[k].Look, copy[k].Roll = swap(s[k].Pos, { 1 }), swap(s[k].Look, { 1 }), -(s[k].Roll or 0)
			end
		end
		copy.Else = s.Else and view(s.Else)
		return copy
	end
	out.Shots = each(act.Shots, view)
	mirrored[act], mirrored[out] = out, act
	return out
end

---------------------------------------------------------------------
-- De onde o dinheiro sai
---------------------------------------------------------------------

-- act.Mouth = { x, y, z, giro, meia largura, chuva? } no quadro do caixa (que pode estar no ar); -Z = para onde ele voa
function RobPose.Mouth(act: any, state: State): CFrame
	local m = act.Mouth
	local at = state.Lift * CFrame.new(m[1], m[2], m[3] - (if act.Cash then 0 else state.Drawer * (act.Slide or 1.6) * 0.6))
	return if m[6] then CFrame.new(at.Position) else at * CFrame.Angles(0, math.rad(m[4] or 0), 0)
end

return RobPose
