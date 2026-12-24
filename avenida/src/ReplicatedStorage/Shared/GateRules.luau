--[[
	GateRules: as contas do portão da base (quem abre, para que lado, a mola das folhas, a tremida, o arrombamento e o voo do cadeado).
	Só números, sem nada do Roblox: quem desenha é o GateFX, na tela de cada um; quem manda (HP, Open, colisão, quem passa) é o
	servidor. Os números vêm do Config.FX.Gate (r).

	O frame do portão: a origem no chão, no meio do vão; +Z = a rua, -Z = o quintal, X ao longo do muro. A folha E tem a dobradiça em
	-Hinge e a D em +Hinge. Ângulo em graus: 0 = fechada, mais = aberta para o quintal, menos = aberta para a rua.
]]

local GateRules = {}

-- quem está por perto, no frame do portão: vx e vz = a velocidade; key = tem passe (o dono, ou quem já está dentro e quer sair)
export type Person = { x: number, z: number, vx: number, vz: number, key: boolean }
export type Leaf = { a: number, v: number, goal: number, k: number, lo: number, hi: number, wait: number }

-- tem passe? A mesma regra do servidor (Plots): o dono, e quem está no grupo de saída deste terreno
function GateRules.Key(owner: any, userId: number, group: string?, exit: string, index: number): boolean
	return (owner ~= nil and owner == userId) or group == exit .. index
end

local function far(p: Person): number
	return math.sqrt(p.x * p.x + p.z * p.z)
end

local function pace(p: Person): number
	return math.sqrt(p.vx * p.vx + p.vz * p.vz)
end

local function side(z: number): number
	return if z < 0 then -1 else 1
end

-- as folhas devem estar abertas? open = estavam; from = de que lado veio quem abriu (1 = rua, -1 = quintal). Abre para quem VEM
-- vindo e fecha quando ele já está longe. O estranho não passa nem com a folha aberta (é a peça Gate do servidor): com um por perto na rua,
-- abre em cima da hora, fecha logo atrás de quem passou e não fica aberta à toa para quem parou perto dela
function GateRules.Wants(open: boolean, from: number, people: { Person }, r: any): (boolean, Person?)
	local stranger = false
	for _, p in people do
		stranger = stranger or (not p.key and p.z > 0 and far(p) <= r.Stranger)
	end
	local best: Person?, bestAt = nil, math.huge
	for _, p in people do
		if p.key then
			local at = far(p)
			local reach = math.clamp(pace(p) * r.Lead, r.Reach, r.ReachMax)
			if stranger and p.z > 0 then
				reach = math.max(r.Late, pace(p) * r.LateLead)
			end
			local ok
			if open then
				ok = at <= (if stranger and side(p.z) ~= from then r.Shut else reach + r.Slack)
					and (not stranger or pace(p) >= r.Coming or math.abs(p.z) <= r.Door)
			else
				ok = at <= reach and -(p.vx * p.x + p.vz * p.z) >= r.Coming * math.max(at, 0.01)
			end
			if ok and at < bestAt then
				best, bestAt = p, at
			end
		end
	end
	return best ~= nil, best
end

-- para que lado abre: para o quintal; só vai para a rua se quem vem de dentro já está tão perto que a folha passaria nele
function GateRules.Side(p: Person, r: any): number
	return if p.z < 0 and far(p) < r.Clear + pace(p) * r.ClearTime then -1 else 1
end

-- quão ligeira é a folha: quem vem correndo encontra o portão já aberto
function GateRules.Quick(speed: number, r: any): number
	return math.clamp(r.Open + (speed - r.Walk) * r.OpenLead, r.Open, r.OpenMax)
end

function GateRules.Leaf(): Leaf
	return { a = 0, v = 0, goal = 0, k = 0, lo = 0, hi = 0, wait = 0 }
end

-- manda a folha para goal (graus), com o batente nos dois lados: de um lado o fechado (0), do outro o fim do curso (stop). Ela mira
-- Push graus além do batente: bate nele, volta um tranquinho e para
function GateRules.Send(leaf: Leaf, open: boolean, way: number, stop: number, k: number, wait: number, r: any)
	leaf.k, leaf.wait = k, wait
	if open then
		leaf.goal = way * (stop + r.Push)
		leaf.lo, leaf.hi = math.min(0, way * stop, leaf.a), math.max(0, way * stop, leaf.a)
	else
		local from = if leaf.a < 0 then -1 else 1
		leaf.goal = -from * r.Push
		leaf.lo, leaf.hi = math.min(0, leaf.a), math.max(0, leaf.a)
	end
end

-- um passo da mola. Devolve a batida no batente (graus por segundo; 0 = não bateu) e se ainda está se mexendo
function GateRules.Step(leaf: Leaf, dt: number, bounce: number, r: any): (number, boolean)
	if leaf.k <= 0 then
		return 0, false
	end
	local left = math.min(dt, r.MaxStep)
	if leaf.wait > 0 then
		local used = math.min(leaf.wait, left)
		leaf.wait -= used
		left -= used
	end
	local hit = 0
	local n = math.ceil(left / r.Sub)
	local h = if n > 0 then left / n else 0
	for _ = 1, n do
		leaf.v += (leaf.k * leaf.k * (leaf.goal - leaf.a) - 2 * r.Damp * leaf.k * leaf.v) * h
		leaf.a += leaf.v * h
		local over = if leaf.a < leaf.lo then leaf.lo elseif leaf.a > leaf.hi then leaf.hi else nil
		if over then
			leaf.a = over
			-- o batente de onde ela está saindo não é batida
			if (over == leaf.lo) == (leaf.goal < leaf.a) then
				hit = math.max(hit, math.abs(leaf.v))
				if math.abs(leaf.v) < r.Rest then -- parou encostada
					leaf.v, leaf.k = 0, 0
					return hit, true
				end
			end
			leaf.v = -leaf.v * bounce
		end
	end
	return hit, true
end

-- onde fica um ponto da folha a `along` studs da dobradiça, com a folha em `a` graus: x e z no frame do portão (s = -1 a E, 1 a D)
function GateRules.Point(s: number, a: number, along: number, r: any): (number, number)
	local t = math.rad(a)
	return s * (r.Hinge - along * math.cos(t)), -along * math.sin(t)
end

-- o giro da folha no eixo Y do Roblox, em radianos
function GateRules.Turn(s: number, a: number): number
	return -s * math.rad(a)
end

-- quanto a pancada balança (graus), pela parte da vida que ela tirou
function GateRules.Power(damage: number, max: number, r: any): number
	if max <= 0 or damage <= 0 then
		return 0
	end
	return math.clamp(r.Hit[1] + (r.Hit[2] - r.Hit[1]) * damage / max / r.HitFull, r.Hit[1], r.Hit[2])
end

-- a tremida t segundos depois da pancada (graus, começa para dentro)
function GateRules.Rattle(t: number, power: number, r: any): number
	if t < 0 or t >= r.RattleTime then
		return 0
	end
	return power * math.exp(-r.RattleFade * t) * (1 - t / r.RattleTime) * math.sin(r.RattleRate * t)
end

-- apanhando, o portão vai cedendo para dentro: quanto (graus) com essa parte da vida
function GateRules.Sag(hp: number, max: number, r: any): number
	return if max > 0 then r.Sag * (1 - math.clamp(hp / max, 0, 1)) else 0
end

-- arrombado: a folha torta tomba para a frente t segundos depois de bater, balança e para (0 a 1, passa um pouco)
function GateRules.Fall(t: number, r: any): number
	return if t <= 0 then 0 elseif t > 3 then 1 else 1 - math.exp(-r.FallFade * t) * math.cos(r.FallRate * t)
end

-- o cadeado voando: t segundos depois do estouro, saindo de y studs de altura. Devolve x, y, z (z a partir da frente do portão), quanto
-- já girou (0 a 1) e quantas vezes já bateu no chão; no fim fica deitado, de cara para cima
function GateRules.Flight(t: number, y: number, r: any): (number, number, number, number, number)
	local F = r.Lock
	local x, z, vx, vy, vz = 0, 0, F.Speed[1], F.Speed[2], F.Speed[3]
	local from, left, total, hops = y, math.max(t, 0), 0, 0
	local spans = {}
	local vy2, from2 = vy, from
	for _ = 0, F.Hops do -- quanto dura cada pulo
		local span = (vy2 + math.sqrt(vy2 * vy2 + 2 * F.Gravity * math.max(from2 - F.Floor, 0))) / F.Gravity
		table.insert(spans, span)
		total += span
		vy2, from2 = (F.Gravity * span - vy2) * F.Bounce, F.Floor
	end
	for _, span in spans do
		local used = math.min(left, span)
		x += vx * used
		z += vz * used
		if left < span then
			return x, math.max(F.Floor, from + vy * used - F.Gravity * used * used / 2), z, math.min(t / total, 1), hops
		end
		left -= span
		hops += 1
		vy, from = (F.Gravity * span - vy) * F.Bounce, F.Floor
		vx *= F.Keep
		vz *= F.Keep
	end
	return x, F.Floor, z, 1, hops
end

-- o cadeado pendurado: a folha anda e ele fica para trás (graus para fora dela; nunca entra na folha)
function GateRules.Dangle(a: number, v: number, push: number, dt: number, r: any): (number, number)
	local n = math.max(1, math.ceil(math.min(dt, r.MaxStep) / r.Sub))
	local h = math.min(dt, r.MaxStep) / n
	for _ = 1, n do
		v += (r.Dangle.Rate ^ 2 * (push - a) - 2 * r.Dangle.Damp * r.Dangle.Rate * v) * h
		a += v * h
		if a < 0 then
			a, v = 0, -v * 0.4
		elseif a > r.Dangle.Max then
			a, v = r.Dangle.Max, -v * 0.3
		end
	end
	return a, v
end

return GateRules
