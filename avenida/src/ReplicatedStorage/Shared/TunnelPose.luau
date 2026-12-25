--[[
	TunnelPose: onde fica cada pedaço da obra do Doutor Tatu (Config.Tunnel) em cada instante. Puro: só CFrame e Vector3 (o Lune testa com o
	@lune/roblox). Uma pose é uma lista de números (graus e studs), como as do MalaPose. Quem desenha: TunnelHole (o alçapão do salão) e TunnelRide (a
	viagem). Tudo no quadro do alçapão: a origem no piso, no meio dele; a frente = +Z (o lado da pessoa), X para a direita de quem olha dali, Y para cima.
	  • TunnelPose.Idle(relógio, como está, olhar?) -> Pose      a rotina: cavando, esperando do lado da tampa, festejando ou escondido
	  • TunnelPose.Depart(t, cavando?) -> Pose                   alguém embarcou há t segundos: ele sai da frente, abre a tampa e fecha
	  • TunnelPose.Ride(t, de onde, quadril) -> Ride             a viagem inteira: a câmera, o boneco, o carrinho, o aceno, a freada
	  • TunnelPose.Sparks(t, freada, u) / Rumble(t) -> { peças soltas }   as faíscas e o vento do carrinho; as pedrinhas em volta da tampa da rua
	  • TunnelPose.Clods(relógio) -> { peças soltas }            a terra que voa da pá e do buraco (e, de vez em quando, um osso ou uma bota)
	  • TunnelPose.Tosses(relógio) -> número                     quantas vezes a terra já voou: mudou = voou de novo (é a hora do efeito do dono)
	  • TunnelPose.Site(o quanto da obra, relógio) -> { ... }    o monte de terra, que cresce com a obra, e o cone
	  • TunnelPose.Joints(caixa) -> Joints                       as juntas, medidas nas caixas dos rótulos: valem no modelo do Blender e nos blocos
	  • TunnelPose.Boards(caixa) -> { Sign, Lid }                 os dois quadros escritos, medidos no modelo do Blender
	  • TunnelPose.Frames(pose, juntas) -> { At, Moves, Hatch }  para onde vai cada rótulo do tatu e do alçapão
]]
local MalaPose = require(script.Parent.MalaPose)

local TunnelPose = {}

export type Pose = MalaPose.Pose
export type Extra = MalaPose.Extra
export type Look = { X: number, Z: number, W: number, Since: number } -- a pessoa: onde está, o peso do olhar e há quanto tempo chegou
export type State = { Digging: boolean, News: boolean?, Full: boolean?, Hidden: boolean?, Level: number }
export type Joints = { [string]: Vector3 }
export type Frames = { At: CFrame, Moves: { [string]: CFrame }, Hatch: { [string]: CFrame } }

local ramp, smooth, hump, hash, turn = MalaPose.Ramp, MalaPose.Smooth, MalaPose.Hump, MalaPose.Hash, MalaPose.Turn

local CYCLE = 6.6 -- s: sobe, joga três pás de terra, enxuga a testa e mergulha outra vez
local THROWS = { 0.75, 1.75, 2.75 }
local RELEASE = 0.47 -- quanto depois de começar a pazada a terra sai da pá
local BURSTS = { 5.2, 5.9 } -- lá de baixo, a terra espirra sozinha
local HIGH, DEEP = -0.94, -3.1 -- a sola do tatu, no buraco: da cintura para cima à vista, e sumido
local SPOT = { 0.12, 0.5 } -- onde ele cava: x e z
local STAND = { 3.45, 0.5 } -- onde ele espera: no chão, do lado da tampa e perto do mapa da parede (em cima da tampa ele taparia a placa)
local OPEN = 90 -- a tampa aberta fica em pé, na frente da placa: a contagem passa para a face de baixo dela
local PILE = Vector3.new(-2.5, 0, 2.35) -- o monte de terra
local CONE = Vector3.new(2.55, 0, 2.5)
local G = 34

TunnelPose.Cycle, TunnelPose.Open, TunnelPose.Pile, TunnelPose.Stand = CYCLE, OPEN, PILE, STAND
-- o que está escrito, em dois quadros: { x, y, z do meio, largura, altura }. Sign = na placa em pé, virado para +Z; Lid = na face de baixo da tampa, no
-- quadro dela fechada (aberta, ela fica em pé virada para a pessoa, com a dobradiça embaixo). São os das peças simples: Boards mede os do modelo
TunnelPose.Sign = { 0, 2.06, -2.2, 3.84, 1.74 }
TunnelPose.Lid = { 0, 0.44, 0.1, 3.5, 2.3 }

local function mix(a: number, b: number, w: number): number
	return a + (b - a) * w
end

-- sobe um pouco além e volta
local function spring(u: number): number
	return smooth(u) + 0.16 * math.sin(math.pi * math.clamp(u * 1.15 - 0.15, 0, 1)) * (1 - u) * 2
end

---------------------------------------------------------------------
-- As poses
---------------------------------------------------------------------

-- um quadro da obra: o que ele faz no segundo u do ciclo
local function dig(clock: number): Pose
	local u = clock % CYCLE
	local up = spring(ramp(u, 0, 0.42)) * (1 - ramp(u, 4.55, 4.8) ^ 2)
	local p: Pose = {
		X = SPOT[1], Z = SPOT[2], Y = mix(DEEP, HIGH, up), Yaw = 0, Lean = 3, ADx = 46, ADz = 4, AEx = 34, AEz = 6, HX = 4,
		Lid = OPEN, Lamp = 9 * math.sin(clock * 3.3), Tail = 14 * math.sin(clock * 5), Steps = 1,
	}
	if u < 0.75 then -- botou a cabeça para fora: olha de um lado e do outro
		p.HY = 34 * math.sin(ramp(u, 0.3, 0.8) * math.pi * 2)
	end
	for _, at in THROWS do
		local w = u - at
		if w >= 0 and w < 1 then
			local dip, heave, back = smooth(ramp(w, 0, 0.3)), smooth(ramp(w, 0.32, 0.5)), smooth(ramp(w, 0.62, 1))
			p.ADx = mix(mix(mix(46, 6, dip), 156, heave), 46, back)
			p.ADz = mix(4, 16, heave * (1 - back))
			p.Lean = mix(mix(mix(3, 20, dip), -9, heave), 3, back)
			p.Y = (p.Y or 0) - 0.16 * dip * (1 - heave) + 0.12 * heave * (1 - back)
			p.Turn = mix(0, -26, heave) * (1 - back) -- a terra vai para o monte, à esquerda de quem olha
			p.HX = mix(-12, 14, heave) * (1 - back)
			p.AEx = mix(34, 60, dip * (1 - back))
		end
	end
	local wipe = hump(u, 3.75, 4.5)
	if wipe > 0 then -- enxuga a testa e olha o relógio
		p.AEx, p.AEz, p.HX, p.HZ = mix(34, 148, wipe), mix(6, -22, wipe), 12 * wipe, 8 * wipe
	end
	for _, at in BURSTS do
		p.Lamp = (p.Lamp or 0) + 12 * hump(u, at, at + 0.5) * math.sin(clock * 21)
	end
	return p
end

-- do lado da tampa: apoiado na pá, olha o relógio, dá um pulinho
local WAIT = 8.4
local function wait_(clock: number, level: number): Pose
	local u, n = clock % WAIT, math.floor(clock / WAIT)
	local breath = math.sin(clock * 2.1)
	local p: Pose = {
		X = STAND[1], Z = STAND[2], Y = 0, Yaw = -14 + 6 * math.sin(clock * 0.5), Lean = 1.5 * breath, ADx = 14, ADz = 8, AEx = 6 + 3 * breath, AEz = 10,
		HX = 2 * breath, HY = 16 * math.sin(clock * 0.62), Lid = 0, Lamp = 2.4 * math.sin(clock * 1.6), Tail = 10 * math.sin(clock * 2.6), Steps = 0,
	}
	local watch, hop = hump(u, 2.2, 4.0), hump(u, 5.6, 5.95)
	if watch > 0 then -- que horas são? prazo é prazo
		local w = math.min(1, watch * 1.7)
		p.AEx, p.AEz, p.HX, p.HY = mix(p.AEx, 96, w), mix(10, -30, w), mix(p.HX, -16, w), mix(p.HY, 24, w)
	end
	if hash(n) > 0.35 and hop > 0 then
		p.Y = 0.42 * hop
		p.AEz, p.ADz = 10 + 38 * hop, 8 + 24 * hop
	end
	if level == 0 then -- ainda sem obra: chama o freguês com a mão
		local call = hump(u, 6.4, 8.2)
		if call > 0 then
			p.AEx, p.AEz = mix(p.AEx, 132 + 16 * math.sin(clock * 9), math.min(1, call * 2)), mix(p.AEz, 14, call)
		end
	end
	return p
end

local function party(clock: number): Pose
	local u = clock % 0.9
	local up = hump(u, 0.12, 0.66)
	return {
		X = STAND[1], Z = STAND[2], Y = 0.8 * up, Yaw = 22 * math.sin(clock * 3.5), Lean = -5 * up, ADx = 150 + 14 * math.sin(clock * 13), ADz = 14, AEx = 160 + 12 * math.sin(clock * 15),
		AEz = 18, HX = 10 * up, Lid = 0, Lamp = 6 * math.sin(clock * 5), Tail = 30 * math.sin(clock * 12), Steps = 0,
	}
end

-- a casa está sendo roubada: lá dentro, só os óculos na fresta da tampa
local function hide(clock: number): Pose
	local peek = smooth(ramp(math.sin(clock * 0.8), 0.1, 0.5))
	return {
		X = 0, Z = 0.95, Y = mix(DEEP, -1.72, peek), Yaw = 0, ADx = 0, AEx = 0, HX = 6, HY = 26 * math.sin(clock * 1.9) * peek, Lid = 13 * peek, Lamp = 1.5 * math.sin(clock * 1.6), Steps = 0,
	}
end

function TunnelPose.Idle(clock: number, state: State, look: Look?): Pose
	local p = if state.Hidden then hide(clock) elseif state.Digging then dig(clock) elseif state.News then party(clock) else wait_(clock, state.Level)
	if look and look.W > 0 and not state.Hidden then
		local a = math.deg(math.atan2(look.X - (p.X or 0), look.Z - (p.Z or 0)))
		local w = smooth(look.W)
		local body = math.clamp(a, -70, 70) * (if state.Digging then 0.25 else 0.6)
		if not (state.Digging and (p.Turn or 0) ~= 0) then
			p.Yaw = mix(p.Yaw or 0, body, w)
			p.HY = mix(p.HY or 0, math.clamp(a - (p.Yaw or 0), -46, 46), w * (if state.News then 0.4 else 1))
		end
		local hello = hump(look.Since, 0.15, 1.75) -- chegou alguém: acena
		if hello > 0 and not state.News then
			local h = math.min(1, hello * 2) * w
			p.AEx, p.AEz = mix(p.AEx or 0, 152, h), mix(p.AEz or 0, 12 + 20 * math.sin(look.Since * 15), h)
		end
	end
	return p
end

-- t segundos desde o embarque: ele dá um pulo, a tampa abre, a pessoa desce, ele bate continência e a tampa cai
function TunnelPose.Depart(t: number, digging: boolean?): Pose
	if digging then -- a tampa já está aberta: ele mergulha na frente
		return { X = SPOT[1], Z = SPOT[2], Y = mix(HIGH, DEEP, ramp(t, 0, 0.16)), Lid = OPEN, Lamp = 14 * math.sin(t * 14) * (1 - ramp(t, 0.6, 2.4)), Steps = 1 }
	end
	local turned = smooth(ramp(t, 0, 0.26)) * (1 - smooth(ramp(t, 2.2, 2.6))) -- vira para quem embarca
	local open = smooth(ramp(t, 0.06, 0.3)) * (1 - ramp(t, 1.85, 2.15) ^ 2)
	local salute = math.min(ramp(t, 0.36, 0.56), 1 - ramp(t, 1.6, 1.85))
	return {
		X = STAND[1], Z = STAND[2], Y = 0.5 * (hump(t, 0, 0.26) + hump(t, 2.2, 2.6)), Yaw = mix(-14, -74, turned),
		ADx = 14, ADz = 8, AEx = mix(8, 150, salute), AEz = mix(10, -34, salute), HX = -14 * salute, Lid = OPEN * open + 7 * hump(t, 2.15, 2.4), Lamp = 11 * math.sin(t * 9) * (1 - ramp(t, 1, 2.6)),
		Tail = 16 * math.sin(t * 9), Steps = open,
	}
end

---------------------------------------------------------------------
-- A viagem (2,6 s): o salão, o túnel e a rua. Cada pedaço no quadro dele: o do alçapão; o do trilho (a origem no trilho, onde o carrinho sai, e a
-- viagem para -Z); o da tampa do bueiro (a origem no asfalto, e -Z para onde a pessoa vai olhar)
---------------------------------------------------------------------

-- Long = o servidor devolve a pessoa; End = a câmera já é dela. O carrinho para em 110 (Fast x 0,85), entre duas escoras (uma a cada 12), e a placa da
-- parada fica pregada na seguinte, a 120. Stop = em que pedaço do caminho começa a freada
local RIDE = { Hall = 0.62, Street = 2.2, Long = 2.6, End = 2.95, Fast = 110 / 0.85, Stop = 0.7, Sign = 9.5 }
TunnelPose.RideTimes = RIDE
TunnelPose.Piece = 12 -- o comprimento de um TunelTrecho
-- os sons, na hora deles: { segundo, som, volume, velocidade }
TunnelPose.Scrapes = { 1.74, 1.86, 1.98 } -- na freada, as três raspadas do efeito do dono: cada uma onde o carrinho está naquela hora
TunnelPose.Beats = { { 0.04, "Gaveta", 0.8, 0.8 }, { 0.42, "HideIn", 0.8, 1.1 }, { 0.62, "Skate", 1, 0.72 }, { 1.12, "Skate", 0.9, 0.86 }, { 1.72, "Slip", 0.7, 0.7 } }

export type Ride = {
	Phase: string, Camera: CFrame, Fov: number, Floor: CFrame?, Body: { [string]: { number } }?, -- Floor = o chão embaixo do boneco; Body = as juntas, em graus
	Cart: CFrame?, Spin: number, Guide: CFrame?, Wave: Pose?, Brake: number, Flash: number, Sign: CFrame?, U: number,
}

local SIT = {
	Root = { -6, 0, 0 }, Waist = { 8, 0, 0 }, RightHip = { 84, 0, 7 }, LeftHip = { 84, 0, -7 }, RightKnee = { -62, 0, 0 }, LeftKnee = { -62, 0, 0 },
}

local function blend(a: { [string]: { number } }, b: { [string]: { number } }, w: number): { [string]: { number } }
	local out: { [string]: { number } } = {}
	for _, list in { a, b } do
		for name in list do
			local p, q = a[name] or { 0, 0, 0 }, b[name] or { 0, 0, 0 }
			out[name] = { mix(p[1], q[1], w), mix(p[2], q[2], w), mix(p[3], q[3], w) }
		end
	end
	return out
end

local STAND_UP, HANDS_UP = {}, {
	RightShoulder = { 158, 0, 16 }, LeftShoulder = { 158, 0, -16 }, RightElbow = { 16, 0, 0 }, LeftElbow = { 16, 0, 0 }, Neck = { 12, 0, 0 },
	RightHip = { 34, 0, 4 }, LeftHip = { 12, 0, -4 }, RightKnee = { -58, 0, 0 }, LeftKnee = { -26, 0, 0 },
}
local CROUCH = {
	Root = { -16, 0, 0 }, RightHip = { 52, 0, 0 }, LeftHip = { 52, 0, 0 }, RightKnee = { -76, 0, 0 }, LeftKnee = { -76, 0, 0 }, RightShoulder = { -34, 0, 10 }, LeftShoulder = { -34, 0, -10 },
}

-- quanto o carrinho já andou com u (0 a 1) da viagem: rápido, e uma freada no fim
local function far(u: number): number
	local b = ramp(u, RIDE.Stop, 1)
	return RIDE.Fast * (math.min(u, RIDE.Stop) + (1 - RIDE.Stop) * (b - 0.5 * b * b))
end
TunnelPose.Far = far(1)

-- from = onde a pessoa estava, no quadro do alçapão (no chão; de longe, conta como se estivesse na beirada); hips = a altura do quadril dela em pé;
-- zoom = a que distância a câmera dela fica: na rua, a cena acaba onde a câmera do jogo começa
function TunnelPose.Ride(t: number, from: Vector3, hips: number, zoom: number?): Ride
	if t < RIDE.Hall then -- pula no buraco, e a câmera mergulha atrás
		local crouch, fly = hump(t, 0.02, 0.24), ramp(t, 0.17, RIDE.Hall)
		local hole = Vector3.new(0.35, 0, 0.35)
		local flat = Vector3.new(from.X, 0, math.max(from.Z, 1.2))
		from = if flat.Magnitude > 4.2 then flat.Unit * 4.2 else flat
		local y = 1.35 * math.sin(math.pi * math.min(1, fly * 1.5)) - 11 * math.max(0, fly - 0.52) ^ 1.3 * 2.2
		local at = from:Lerp(hole, smooth(math.min(1, fly * 1.7))) + Vector3.new(0, y - 0.35 * crouch, 0)
		local dive = smooth(ramp(t, 0.35, RIDE.Hall))
		local eye = Vector3.new(-5.2, 4.6, 7.6):Lerp(Vector3.new(-0.3, 3.1, 2.5), dive)
		local aim = Vector3.new(0.3, 3.3, 0.9):Lerp(Vector3.new(0.34, -2, 0.2), dive)
		return {
			Phase = "Hall", Camera = CFrame.lookAt(eye, aim), Fov = mix(61, 74, dive), Floor = CFrame.new(at) * turn(0, 8 * (1 - fly), 0),
			Body = if fly > 0 then blend(CROUCH, HANDS_UP, smooth(math.min(1, fly * 3))) else blend(STAND_UP, CROUCH, crouch), Spin = 0, Brake = 0, Flash = 0, U = 0,
		}
	elseif t < RIDE.Street then
		local u = (t - RIDE.Hall) / (RIDE.Street - RIDE.Hall)
		local s, brake = far(u), ramp(u, RIDE.Stop, 1)
		local bump = math.abs(math.sin(s * 0.52))
		local sway = math.sin(u * 8.5)
		local cart = CFrame.new(0, 0.07 * bump, -s) * turn(-2.6 * smooth(brake) * (1 - brake) * 4, 0, 1.6 * sway)
		local up = smooth(ramp(u, 0.06, 0.24)) * (1 - smooth(ramp(u, 0.67, 0.79)))
		local thrown = smooth(ramp(brake, 0.1, 0.5)) -- na freada o corpo vai para a frente: por cima das costas dele aparecem o tatu e a placa
		local arms = {
			RightShoulder = { mix(48, 146, up) + 9 * math.sin(t * 23) * up + 26 * thrown, 0, 14 - 6 * thrown }, LeftShoulder = { mix(48, 146, up) + 9 * math.sin(t * 23 + 1.2) * up + 26 * thrown, 0, -14 + 6 * thrown },
			RightElbow = { mix(36, 14, up), 0, 0 }, LeftElbow = { mix(36, 14, up), 0, 0 }, Neck = { 6 * up + 20 * thrown, 0, 3 * sway }, Waist = { 8 - 50 * thrown, 0, 2 * sway },
		}
		local body = table.clone(SIT)
		for name, v in arms do
			body[name] = v
		end
		local lens = 66 + 20 * smooth(ramp(u, 0, 0.3)) - 27 * smooth(brake)
		-- a câmera vai para a direita dele: o túnel, o tatu e a placa aparecem pelo lado; e por baixo das vigas das escoras (o ar livre do pedaço de
		-- túnel vai até 4 de altura e até 2 para a direita)
		local aside = smooth(ramp(u, 0.6, 0.8)) -- na chegada ela sai de trás da cabeça dele: a placa da parada aparece inteira
		local eye = Vector3.new(1.3 + 0.35 * math.sin(u * 5) + 0.8 * aside, 3.78 + 0.14 * brake, -s + 6.9 - 1.2 * smooth(ramp(u, 0, 0.4)) + 0.6 * brake)
		local stop = -far(1) - 4.7
		return {
			Phase = "Tunnel", Camera = CFrame.lookAt(eye, Vector3.new(0.5 - 0.3 * math.sin(u * 5) - aside, 2.75 + 0.4 * brake, -s - 9)) * turn(0, 0, 4.5 * math.sin(u * 5.6) * (1 - brake)), Fov = lens,
			Floor = cart * CFrame.new(0, 1.02 - hips, 0.62), Body = body, Cart = cart, Spin = s / 0.4, Brake = brake * (1 - ramp(u, 0.96, 1)), Flash = 0.5 * (1 - ramp(u, 0, 0.1)), U = u,
			-- o Doutor Tatu espera embaixo da placa, acenando com a pá
			Guide = CFrame.new(2.3, 0, stop) * turn(0, math.deg(math.atan2(-2.3, -s - stop)) + 180, 0),
			Wave = { ADx = 152 + 10 * math.sin(t * 16), ADz = 10, AEx = 140 + 24 * math.sin(t * 19), AEz = 16, HX = 6, Y = 0.35 * math.abs(math.sin(t * 10)), Tail = 24 * math.sin(t * 14) },
			Sign = CFrame.new(0, 3.55, -far(1) - RIDE.Sign),
		}
	end
	-- a rua: de perto e de baixo, a tampa pula com ele, e a câmera sobe para o lugar dela
	local head = Vector3.new(0, hips + 2.5, 0)
	local home = head + Vector3.new(0, 0.34, 1).Unit * (zoom or 12)
	local w = smooth(ramp(t, RIDE.Long + 0.02, RIDE.End))
	return {
		Phase = "Street", Camera = CFrame.lookAt(Vector3.new(2.7, 1.6, 6.8):Lerp(home, w), Vector3.new(0, 1.5, 0):Lerp(head, w)), Fov = mix(64, 70, w), Spin = 0, Brake = 0, Flash = 0.85 * (1 - ramp(t, RIDE.Street, RIDE.Street + 0.22)), U = 1,
	}
end

-- em que pedaço do túnel (0, 1, 2...) está o z da câmera: o pedaço n vai de -12n+6 a -12n-6
function TunnelPose.Slot(z: number): number
	return math.max(0, math.floor((-z + TunnelPose.Piece / 2) / TunnelPose.Piece))
end

-- as faíscas das rodas e os riscos do vento, no quadro do carrinho. brake < 0 = sem faísca (na freada, quem faz é o efeito do dono)
function TunnelPose.Sparks(t: number, brake: number, u: number): { Extra }
	local out: { Extra } = {}
	local count = if brake < 0 then 0 elseif brake > 0.02 then 14 elseif math.sin(t * 13) > 0.55 then 5 else 0
	for i = 1, count do
		local age = (t * 5.5 + MalaPose.Hash(i * 7)) % 1
		local side = if i % 2 == 0 then 1 else -1
		local r = MalaPose.Hash(i * 13 + math.floor(t * 5.5 + MalaPose.Hash(i * 7)))
		local at = Vector3.new(side * (1.02 + 0.7 * age * r), 0.16 + (0.5 + 1.5 * r) * age * (1 - age) * 2, (if i % 4 < 2 then -1 else 1) + 3.6 * age * (0.5 + r))
		table.insert(out, { Shape = "Ball", At = CFrame.new(at), Size = Vector3.one * (0.2 * (1 - age) + 0.03), Color = if r > 0.5 then 0xFFE27A else 0xFF9A2E, Material = "Neon" })
	end
	local rush = smooth(ramp(u, 0.05, 0.3)) * (1 - smooth(ramp(u, 0.66, 0.78)))
	if rush > 0.05 then
		for i = 1, 8 do
			local a = i * 2.4 + 0.6
			local z = 14 - 34 * ((t * 2.7 + MalaPose.Hash(i * 3)) % 1)
			table.insert(out, { Shape = "Cylinder", At = CFrame.new(math.cos(a) * 2.7, 2.9 + math.sin(a) * 2.1, -z) * turn(0, 90, 0), Size = Vector3.new(4.5, 0.05, 0.05), Color = 0xFFE9C4, Material = "Neon", Alpha = 1 - 0.45 * rush })
		end
	end
	return out
end

-- na rua, antes de a tampa pular: as pedrinhas dançam em volta dela e a poeira sai pela beirada. No quadro da tampa
function TunnelPose.Rumble(t: number): { Extra }
	local out: { Extra } = {}
	local fade = 1 - ramp(t, RIDE.Long, RIDE.Long + 0.2)
	for i = 1, if fade > 0 then 14 else 0 do
		local a, r = i * 2.4, MalaPose.Hash(i * 3)
		local hop = math.abs(math.sin(t * (17 + 6 * r) + i))
		table.insert(out, {
			Shape = "Ball", At = CFrame.new(math.cos(a) * (1.75 + 0.5 * r), 0.08 + 0.55 * hop * (0.4 + r), math.sin(a) * (1.75 + 0.5 * r)), Size = Vector3.one * (0.12 + 0.14 * r) * fade,
			Color = if i % 3 == 0 then 0x8A8EA3 else 0x8A5530,
		})
	end
	for i = 1, if fade > 0 then 7 else 0 do
		local a, u = i * 0.9, (t * 2.6 + MalaPose.Hash(i * 11)) % 1
		table.insert(out, {
			Shape = "Ball", At = CFrame.new(math.cos(a) * (1.4 + 1.1 * u), 0.2 + 0.7 * u, math.sin(a) * (1.4 + 1.1 * u)), Size = Vector3.one * (0.35 + 0.6 * u) * fade, Color = 0xCDB79A,
			Alpha = 0.45 + 0.55 * u,
		})
	end
	return out
end

---------------------------------------------------------------------
-- As peças soltas
---------------------------------------------------------------------

local EARTH = { 0x8A5530, 0x6B3F22, 0xA66A3C, 0x7A4828 }

local function add(out: { Extra }, shape: string, at: CFrame, size: Vector3, color: number, material: string?)
	table.insert(out, { Shape = shape, At = at, Size = size, Color = color, Material = material })
end

-- o osso (0) e a bota velha (1): cada três mergulhos sai uma coisa que não é terra
local function junk(out: { Extra }, kind: number, at: CFrame)
	if kind == 0 then
		add(out, "Cylinder", at, Vector3.new(0.66, 0.16, 0.16), 0xFFF4E2)
		for _, x in { -0.33, 0.33 } do
			for _, y in { -0.1, 0.1 } do
				add(out, "Ball", at * CFrame.new(x, y, 0), Vector3.one * 0.23, 0xFFF4E2)
			end
		end
	else
		add(out, "Cylinder", at * CFrame.new(0, 0.16, 0.1) * turn(0, 0, 90), Vector3.new(0.48, 0.32, 0.32), 0x4A5A8A)
		add(out, "Ball", at * CFrame.new(0, -0.08, -0.06), Vector3.new(0.34, 0.3, 0.62), 0x4A5A8A)
		add(out, "Ball", at * CFrame.new(0, -0.18, -0.06), Vector3.new(0.36, 0.14, 0.66), 0x2B2D48)
	end
end

function TunnelPose.Clods(clock: number): { Extra }
	local out: { Extra } = {}
	local u, n = clock % CYCLE, math.floor(clock / CYCLE)
	for i, at in THROWS do
		local t = u - at - RELEASE
		if t > 0 and t < 0.72 then
			local from = Vector3.new(-0.62, 1.5, 1.0)
			for k = 1, 6 do
				local r = hash(n * 31 + i * 7 + k)
				local fly = 0.5 + 0.2 * r
				local to = PILE + Vector3.new((hash(k + i * 3) - 0.5) * 1.1, 0.35, (hash(k * 5 + n) - 0.5) * 1.1)
				if t < fly then
					local v = (to - from) / fly + Vector3.new(0, G * fly / 2, 0)
					local p = from + v * t - Vector3.new(0, G * t * t / 2, 0)
					if k == 1 and i == 3 and n % 3 == 2 then
						junk(out, n // 3 % 2, CFrame.new(p) * turn(t * 700, 30, t * 400))
					else
						add(out, "Ball", CFrame.new(p), Vector3.new(1, 0.86, 1) * (0.17 + 0.2 * r), EARTH[k % 4 + 1])
					end
				end
			end
		end
	end
	for i, at in BURSTS do
		local t = u - at
		if t > 0 and t < 0.8 then
			for k = 1, 7 do
				local r, a = hash(n * 17 + i * 11 + k), hash(k * 3 + i + n) * math.pi * 2
				local p = Vector3.new(0.1 + math.cos(a) * (0.5 + 1.9 * t * r), 0.1 + (8 + 4 * r) * t - G * t * t / 2, 0.4 + math.sin(a) * (0.5 + 1.9 * t * r))
				if p.Y > 0.08 then
					add(out, "Ball", CFrame.new(p), Vector3.new(1, 0.86, 1) * (0.16 + 0.2 * r), EARTH[k % 4 + 1])
				end
			end
		end
	end
	return out
end

-- cada pazada e cada espirro lá de baixo soma uma
function TunnelPose.Tosses(clock: number): number
	local u, count = clock % CYCLE, math.floor(clock / CYCLE) * (#THROWS + #BURSTS)
	for _, at in THROWS do
		count += if u > at + RELEASE then 1 else 0
	end
	for _, at in BURSTS do
		count += if u > at then 1 else 0
	end
	return count
end

-- share = 0 a 1: quanto da obra já foi. O monte cresce com ela
local HEAP = { -- { x, y, z, largura, altura, fundo, cor }
	{ 0, 0.05, 0, 1.7, 0.8, 1.6, 2 }, { -0.1, 0.4, -0.06, 1.16, 0.8, 1.1, 1 }, { 0.02, 0.78, -0.02, 0.66, 0.5, 0.64, 3 }, { 0.6, 0.02, 0.42, 0.7, 0.42, 0.66, 4 },
	{ -0.66, 0.02, 0.4, 0.62, 0.4, 0.6, 1 }, { -0.56, 0.04, -0.6, 0.66, 0.4, 0.6, 3 }, { 0.32, 0.34, 0.5, 0.42, 0.34, 0.4, 3 }, { -0.36, 0.44, 0.48, 0.3, 0.26, 0.3, 2 },
	{ 1.04, 0.02, 0.1, 0.24, 0.18, 0.24, 1 }, { 0.1, 0.02, 0.98, 0.2, 0.16, 0.2, 3 }, { -1.02, 0.02, -0.1, 0.26, 0.2, 0.24, 4 },
}

function TunnelPose.Site(share: number): { Extra }
	local out: { Extra } = {}
	local k = 0.48 + 0.6 * math.clamp(share, 0, 1)
	for _, v in HEAP do
		add(out, "Ball", CFrame.new(PILE + Vector3.new(v[1], v[2], v[3]) * k), Vector3.new(v[4], v[5], v[6]) * k, EARTH[v[7]])
	end
	add(out, "Ball", CFrame.new(PILE + Vector3.new(0.36, 0.56, 0.22) * k) * turn(20, 30, 10), Vector3.new(0.34, 0.24, 0.28) * k, 0x9AA0B4)
	-- o cone
	add(out, "Block", CFrame.new(CONE + Vector3.new(0, 0.05, 0)), Vector3.new(0.84, 0.1, 0.84), 0xE8551A)
	for i = 0, 8 do
		local w = 0.62 - i * 0.055
		add(out, "Cylinder", CFrame.new(CONE + Vector3.new(0, 0.17 + i * 0.13, 0)) * turn(0, 0, 90), Vector3.new(0.135, w, w), if i // 2 % 2 == 1 then 0xFFFFFF else 0xFF6A1F)
	end
	add(out, "Ball", CFrame.new(CONE + Vector3.new(0, 1.29, 0)), Vector3.new(0.18, 0.12, 0.18), 0xFF6A1F)
	return out
end

---------------------------------------------------------------------
-- Os rótulos
---------------------------------------------------------------------

-- box(modelo, rótulo?) -> (tamanho, meio), no quadro do modelo
function TunnelPose.Joints(box: (name: string, label: string?) -> (Vector3?, Vector3?)): Joints
	local function edges(name: string, label: string): (Vector3, Vector3)
		local size, mid = box(name, label)
		local s, m = size or Vector3.one, mid or Vector3.zero
		return m - s / 2, m + s / 2
	end
	local bodyLow, bodyHigh = edges("DoutorTatu", "Corpo")
	local headLow = edges("DoutorTatu", "Cabeca")
	local out: Joints = { Cabeca = Vector3.new(0, headLow.Y + 0.14, (bodyLow.Z + bodyHigh.Z) / 2 - 0.08) }
	for _, name in { "BracoE", "BracoD" } do
		local low, high = edges("DoutorTatu", name)
		local side = if low.X + high.X < 0 then -1 else 1
		out[name] = Vector3.new(side * (math.min(math.abs(low.X), math.abs(high.X)) + 0.14), high.Y - 0.18, (low.Z + high.Z) / 2 + 0.1)
	end
	local tailLow, tailHigh = edges("DoutorTatu", "Rabo")
	out.Rabo = Vector3.new(0, (tailLow.Y + tailHigh.Y) / 2, tailLow.Z + 0.1)
	local lidLow = edges("Alcapao", "Tampa")
	out.Tampa = Vector3.new(0, lidLow.Y + 0.1, lidLow.Z + 0.12)
	local lampLow, lampHigh = edges("Alcapao", "Lanterna")
	out.Lanterna = Vector3.new((lampLow.X + lampHigh.X) / 2, lampHigh.Y - 0.04, (lampLow.Z + lampHigh.Z) / 2)
	local stepsLow, stepsHigh = edges("Alcapao", "Escada")
	out.Escada = Vector3.new(0, stepsHigh.Y - math.max(0, stepsLow.Y), 0) -- o quanto ela desce para sumir
	return out
end

-- os dois quadros do que está escrito, medidos no modelo do Blender: a frente da Placa (a metade de cima dela) e a barriga da Tampa
function TunnelPose.Boards(box: (name: string, label: string?) -> (Vector3?, Vector3?)): { Sign: { number }, Lid: { number } }
	local sign, signMid = box("Alcapao", "Placa")
	local lid, lidMid = box("Alcapao", "Tampa")
	if not (sign and signMid and lid and lidMid) then
		return { Sign = TunnelPose.Sign, Lid = TunnelPose.Lid }
	end
	local tall = sign.Y * 0.56
	return {
		Sign = { signMid.X, signMid.Y + sign.Y / 2 - tall / 2 - 0.12, signMid.Z + sign.Z / 2, sign.X * 0.94, tall },
		Lid = { lidMid.X, lidMid.Y - lid.Y / 2, lidMid.Z, lid.X * 0.86, lid.Z * 0.56 },
	}
end

local function pivot(p: Vector3, spin: CFrame): CFrame
	return CFrame.new(p) * spin * CFrame.new(-p)
end

-- o tatu olha para a pessoa: a frente do modelo (-Z) vira para +Z
function TunnelPose.Frames(p: Pose, J: Joints): Frames
	local at = CFrame.new(p.X or 0, p.Y or 0, p.Z or 0) * turn(0, 180 + (p.Yaw or 0), 0)
	local hips = Vector3.new(0, 0.6, 0)
	local body = pivot(hips, turn(-(p.Lean or 0), p.Turn, p.Tilt))
	local head = body * pivot(J.Cabeca, turn(p.HX, p.HY, p.HZ))
	local right = body * pivot(J.BracoD, turn(p.ADx, 0, p.ADz))
	return {
		At = at,
		Moves = {
			Corpo = body, Cabeca = head, Capacete = head, Oculos = head, BracoD = right, Pa = right,
			BracoE = body * pivot(J.BracoE, turn(p.AEx, 0, -(p.AEz or 0))), Rabo = body * pivot(J.Rabo, turn(0, p.Tail, 0)),
		},
		Hatch = {
			Tampa = pivot(J.Tampa, turn(-(p.Lid or 0), 0, 0)), Lanterna = pivot(J.Lanterna, turn((p.Lamp or 0) * 0.35, 0, p.Lamp)),
			Escada = CFrame.new(0, -(1 - (p.Steps or 0)) * (J.Escada.Y + 0.1), 0),
		},
	}
end

return TunnelPose
