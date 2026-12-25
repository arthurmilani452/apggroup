--[[
	WheelRides (ModuleScript em ReplicatedStorage > Shared): as contas da Roda das Frutas (a roda-gigante da Praia), puras (sem serviços do
	Roblox): o servidor (Game/Wheel), a tela de cada um (StarterPlayerScripts/WheelRide) e os testes (wheel_spec.luau, no Lune) usam as mesmas.
	Os números vêm de Config.Wheel (C); o tamanho da roda vem do mapa (os atributos do modelo FruitWheel). Ângulos em graus, tempos em segundos.

	O GIRO: onde a roda está sai só da hora do servidor e de um plano: { From, Speed, Start, To }. Até Start ela segue a Speed e em Start está em
	From; dali vai até To (acelera, segue, freia e para) ou, sem To, volta ao ritmo de vazia. O servidor avisa cada mudança C.Lead segundos antes
	de ela valer, e o plano novo é igual ao velho até lá: a tela que recebe um pouco depois não vê tranco.
	  Times(plan, C) -> quando começa a frear, quando para (vazia: nunca)      Turn(plan, now, C) -> o ângulo, a velocidade
	  Write(plan) -> o texto do atributo      Read(text) -> o plano, ou nil
	  PodAngle(turn, pod, pods) -> o ângulo da cabine: 270 embaixo, 0, 90 no alto, 180      Pin(turn, pod, pods, radius) -> x, y do pino dela, do eixo
	  Seat(turn, pod, pods, radius, seat, tall) -> x, y, z da raiz de quem está sentado nela, do eixo
	  AtBottom(turn, pods), AtTop(turn, pods) -> a cabine de baixo e a de cima com a roda parada em turn

	A FILA: New(now, pods) -> a roda vazia. Cada cabine leva uma pessoa; a roda para na primeira cabine que serve a alguém: a livre para quem está
	na fila, a do alto para quem ainda não viu a vista, a de baixo para quem está voltando.
	  Ask(ring, id) -> nil (entrou na fila), "waiting", "riding" ou "full"      Leave(ring, id) -> a cabine que ficou livre, ou nil
	  Step(ring, now, C, fit) -> o que aconteceu: { Kind, Id, Pod }, com Kind "Seat" (sentou), "Lost" (perdeu a vez: fit(id) disse não), "Top"
	    (chegou no alto) e "Out" (saiu embaixo). O plano novo, quando muda, é outra tabela em ring.Plan
	  CanJump(ring, id, now, C) -> pode pular agora? (do alto até C.Past graus depois)
	  Refuse(state, cooldown) -> nil (pode subir) ou a primeira razão, nesta ordem: "character", "riding", "cooldown", "knocked", "carrying" (com
	    malote), "chased" (com a polícia atrás), "invading" (dentro de uma casa) e "far"

	NA TELA: Hop(u) -> quanto do caminho do pulinho (chão e banco), a altura dele (0 a 1)
	  Swing(swing, plan, now, dt, pod, pods, radius, C): o balanço da cabine ({ Angle, Speed }), nunca mais que C.Swing.Max
	  Scene(t, C.Scene) -> a câmera da cena do alto, para onde ela olha e a lente; nil = acabou

	O VOO de guarda-sol: Fall(t, C) -> a altura (a partir de onde pulou), a velocidade para cima      AirTime(height, C) -> até o chão
	  Steer(heading, want, dt, C) -> o rumo, virando aos poucos para onde o direcional pede
	  Astray(t, distance, rise, height, C) -> nil (está certo) ou "far", "late", "high": o que o servidor confere
]]

local WheelRides = {}

export type Plan = { From: number, Speed: number, Start: number, To: number? }
export type Rider = { Pod: number, Stage: string, Until: number? }
export type Ring = { Plan: Plan, Pods: number, Line: { any }, Riders: { [any]: Rider }, Arrived: Plan?, Busy: number }
export type Event = { Kind: string, Id: any, Pod: number? }
export type State = {
	Alive: boolean,
	Riding: boolean,
	Since: number,
	Knocked: boolean,
	Carrying: boolean,
	Chased: boolean,
	Invading: boolean,
	Distance: number,
	Reach: number,
}

local function finite(value: number?): boolean
	return value ~= nil and value == value and math.abs(value) < math.huge
end

---------------------------------------------------------------------
-- O giro
---------------------------------------------------------------------

-- a viagem até To: a velocidade mais alta e os segundos (de Start) em que ela chega nessa velocidade, começa a frear e para
local function legs(plan: Plan, C: any): (number, number, number, number)
	local way, a, v0 = (plan.To :: number) - plan.From, C.Ramp, plan.Speed
	local peak = math.min(C.Cruise, math.sqrt(math.max(a * way + v0 * v0 / 2, 0)))
	peak = math.max(peak, v0, 1e-6)
	local up = (peak - v0) / a
	local brake = up + math.max(way - (2 * peak * peak - v0 * v0) / (2 * a), 0) / peak
	return peak, up, brake, brake + peak / a
end

function WheelRides.Times(plan: Plan, C: any): (number, number)
	if not plan.To then
		return math.huge, math.huge
	end
	local _, _, brake, stop = legs(plan, C)
	return plan.Start + brake, plan.Start + stop
end

function WheelRides.Turn(plan: Plan, now: number, C: any): (number, number)
	local t, a = now - plan.Start, C.Ramp
	if t <= 0 then
		return plan.From + plan.Speed * t, plan.Speed
	end
	if not plan.To then
		local change = C.Idle - plan.Speed
		local ramp = math.abs(change) / a
		if t < ramp then
			local push = math.sign(change) * a
			return plan.From + plan.Speed * t + push * t * t / 2, plan.Speed + push * t
		end
		return plan.From + (plan.Speed + C.Idle) / 2 * ramp + C.Idle * (t - ramp), C.Idle
	end
	local peak, up, brake, stop = legs(plan, C)
	if t < up then
		return plan.From + plan.Speed * t + a * t * t / 2, plan.Speed + a * t
	elseif t < brake then
		return plan.From + (plan.Speed + peak) / 2 * up + peak * (t - up), peak
	elseif t < stop then
		local left = stop - t
		return plan.To - a * left * left / 2, a * left
	end
	return plan.To, 0
end

function WheelRides.Write(plan: Plan): string
	return ("%.4f;%.4f;%.4f;%s"):format(plan.From, plan.Speed, plan.Start, if plan.To then ("%.4f"):format(plan.To) else "")
end

function WheelRides.Read(text: any): Plan?
	if type(text) ~= "string" then
		return nil
	end
	local parts = string.split(text, ";")
	local from, speed, start = tonumber(parts[1]), tonumber(parts[2]), tonumber(parts[3])
	if #parts ~= 4 or not (finite(from) and finite(speed) and finite(start)) then
		return nil
	end
	local to = tonumber(parts[4])
	if parts[4] ~= "" and not finite(to) then
		return nil
	end
	return { From = from :: number, Speed = speed :: number, Start = start :: number, To = to }
end

function WheelRides.PodAngle(turn: number, pod: number, pods: number): number
	return (turn + (pod - 1) * 360 / pods) % 360
end

function WheelRides.Pin(turn: number, pod: number, pods: number, radius: number): (number, number)
	local a = math.rad(WheelRides.PodAngle(turn, pod, pods))
	return radius * math.cos(a), radius * math.sin(a)
end

-- o HumanoidRootPart de quem está sentado na cabine, a partir do eixo; tall = a altura da raiz dele (o boneco maior senta mais alto)
function WheelRides.Seat(turn: number, pod: number, pods: number, radius: number, seat: any, tall: number): (number, number, number)
	local x, y = WheelRides.Pin(turn, pod, pods, radius)
	return x + seat.X, y + seat.Y + (tall - 2) / 2, seat.Z
end

local function podAt(angle: number, turn: number, pods: number): number
	return math.round((angle - turn) * pods / 360) % pods + 1
end

function WheelRides.AtBottom(turn: number, pods: number): number
	return podAt(270, turn, pods)
end

function WheelRides.AtTop(turn: number, pods: number): number
	return podAt(90, turn, pods)
end

---------------------------------------------------------------------
-- A fila, as cabines e as paradas
---------------------------------------------------------------------

function WheelRides.New(now: number, pods: number): Ring
	return { Plan = { From = 0, Speed = 0, Start = now }, Pods = pods, Line = {}, Riders = {}, Busy = now }
end

function WheelRides.Ask(ring: Ring, id: any): string?
	if ring.Riders[id] then
		return "riding"
	elseif table.find(ring.Line, id) then
		return "waiting"
	end
	local taken = #ring.Line
	for _ in ring.Riders do
		taken += 1
	end
	if taken >= ring.Pods then
		return "full"
	end
	table.insert(ring.Line, id)
	return nil
end

function WheelRides.Leave(ring: Ring, id: any): number?
	local place = table.find(ring.Line, id)
	if place then
		table.remove(ring.Line, place)
	end
	local rider = ring.Riders[id]
	ring.Riders[id] = nil
	return if rider then rider.Pod else nil
end

local function riderIn(ring: Ring, pod: number): (Rider?, any)
	for id, rider in ring.Riders do
		if rider.Pod == pod then
			return rider, id
		end
	end
	return nil, nil
end

-- a primeira parada que serve a alguém, de `least` graus em diante (nil = ninguém precisa dela)
local function nextStop(ring: Ring, least: number): number?
	if #ring.Line == 0 and not next(ring.Riders) then
		return nil
	end
	local step = 360 / ring.Pods
	local first = math.ceil(least / step - 1e-6)
	for n = first, first + ring.Pods do
		local low = riderIn(ring, WheelRides.AtBottom(n * step, ring.Pods))
		local high = riderIn(ring, WheelRides.AtTop(n * step, ring.Pods))
		if (#ring.Line > 0 and not low) or (low and low.Stage == "down") or (high and high.Stage == "up") then
			return n * step
		end
	end
	return nil
end

-- a velocidade é uma só, de agora até a mudança valer? (só assim o plano novo começa igual ao velho)
local function steady(plan: Plan, now: number, lead: number, C: any): boolean
	if not plan.To then
		return now >= plan.Start + math.abs(C.Idle - plan.Speed) / C.Ramp
	end
	local _, up, brake, stop = legs(plan, C)
	return now >= plan.Start + stop or (now >= plan.Start + up and lead <= plan.Start + brake)
end

-- escolhe a parada e troca o plano, se for hora; se a roda está acelerando ou freando, tenta no próximo passo
local function drive(ring: Ring, now: number, C: any)
	local plan, lead = ring.Plan, now + C.Lead
	local angle, speed = WheelRides.Turn(plan, lead, C)
	local stop = nextStop(ring, angle + speed * speed / (2 * C.Ramp))
	if plan.To and stop then
		if stop == plan.To then
			return
		end
		-- a mesma viagem com outra parada: até a primeira das duas freadas é tudo igual
		local other = { From = plan.From, Speed = plan.Speed, Start = plan.Start, To = stop }
		if WheelRides.Times(plan, C) >= lead and WheelRides.Times(other, C) >= lead - 1e-4 then
			ring.Plan = other
			return
		end
	elseif not plan.To and not stop then
		return
	end
	if steady(plan, now, lead, C) then
		-- as voltas inteiras saem da conta: o número não cresce para sempre
		local turns = math.floor(angle / 360) * 360
		ring.Plan = { From = angle - turns, Speed = speed, Start = lead, To = if stop then stop - turns else nil }
	end
end

function WheelRides.Step(ring: Ring, now: number, C: any, fit: (any) -> boolean): { Event }
	local events: { Event } = {}
	local plan = ring.Plan
	local _, stop = WheelRides.Times(plan, C)
	if now >= stop then
		local low = WheelRides.AtBottom(plan.To :: number, ring.Pods)
		local top, topId = riderIn(ring, WheelRides.AtTop(plan.To :: number, ring.Pods))
		if ring.Arrived ~= plan then
			ring.Arrived = plan
			ring.Busy = now
			if top and top.Stage == "up" then
				top.Stage = "top"
				top.Until = now + C.Top
				table.insert(events, { Kind = "Top", Id = topId, Pod = top.Pod })
			end
			local back, backId = riderIn(ring, low)
			if back and back.Stage == "down" then
				ring.Riders[backId] = nil
				ring.Busy = now + C.Unload
				table.insert(events, { Kind = "Out", Id = backId, Pod = low })
			end
		end
		while #ring.Line > 0 and now >= ring.Busy and not riderIn(ring, low) do
			local id = table.remove(ring.Line, 1)
			if fit(id) then
				ring.Riders[id] = { Pod = low, Stage = "up" }
				ring.Busy = now + C.Load
				table.insert(events, { Kind = "Seat", Id = id, Pod = low })
			else
				table.insert(events, { Kind = "Lost", Id = id })
			end
		end
		if now < ring.Busy or (top and top.Stage == "top" and now < (top.Until :: number)) then
			return events
		end
		if top and top.Stage == "top" then
			top.Stage = "down"
		end
	end
	drive(ring, now, C)
	return events
end

function WheelRides.CanJump(ring: Ring, id: any, now: number, C: any): boolean
	local rider = ring.Riders[id]
	if not rider then
		return false
	end
	-- só o lugar da cabine conta (e não a etapa, que o Step só troca no passo seguinte): a tela mostra o PULA! no instante em que a roda para
	local past = WheelRides.PodAngle(WheelRides.Turn(ring.Plan, now, C), rider.Pod, ring.Pods) - 90
	return past >= -0.5 and past <= C.Past
end

function WheelRides.Refuse(state: State, cooldown: number): string?
	if not state.Alive then
		return "character"
	elseif state.Riding then
		return "riding"
	elseif state.Since < cooldown then
		return "cooldown"
	elseif state.Knocked then
		return "knocked"
	elseif state.Carrying then
		return "carrying"
	elseif state.Chased then
		return "chased"
	elseif state.Invading then
		return "invading"
	elseif state.Distance > state.Reach then
		return "far"
	end
	return nil
end

---------------------------------------------------------------------
-- Na tela: o pulinho para o banco e o balanço da cabine
---------------------------------------------------------------------

function WheelRides.Hop(u: number): (number, number)
	local k = math.clamp(u, 0, 1)
	return k * k * (3 - 2 * k), 4 * k * (1 - k)
end

-- a cabine é um pêndulo: quando o pino acelera para um lado, ela fica para trás
function WheelRides.Swing(swing: any, plan: Plan, now: number, dt: number, pod: number, pods: number, radius: number, C: any)
	local S = C.Swing
	local turn, speed = WheelRides.Turn(plan, now, C)
	local _, before = WheelRides.Turn(plan, now - 0.05, C)
	local a, w, push = math.rad(WheelRides.PodAngle(turn, pod, pods)), math.rad(speed), math.rad(speed - before) / 0.05
	local side = -radius * (math.cos(a) * w * w + math.sin(a) * push)
	local left = math.min(dt, 0.25)
	while left > 0 do
		local h = math.min(left, 1 / 60)
		left -= h
		swing.Speed += (-side * S.Push - swing.Angle * S.Spring - swing.Speed * S.Drag) * h
		swing.Angle += swing.Speed * h
		if math.abs(swing.Angle) > S.Max then
			swing.Angle = math.clamp(swing.Angle, -S.Max, S.Max)
			swing.Speed = 0
		end
	end
end

-- a cena do alto, `t` s depois do começo: a câmera, para onde ela olha (studs no mundo, a partir de quem está sentado) e a lente; nil = acabou
function WheelRides.Scene(t: number, S: any): ({ number }?, { number }?, number?)
	for _, shot in S.Shots do
		if t < shot.Time then
			local u = math.max(t, 0) / shot.Time
			local k = u * u * (3 - 2 * u)
			local at, look = {}, {}
			for i = 1, 3 do
				at[i] = shot.From[i] + (shot.To[i] - shot.From[i]) * k
				look[i] = shot.Look[1][i] + (shot.Look[2][i] - shot.Look[1][i]) * k
			end
			return at, look, shot.Lens[1] + (shot.Lens[2] - shot.Lens[1]) * k
		end
		t -= shot.Time
	end
	return nil, nil, nil
end

---------------------------------------------------------------------
-- O voo de guarda-sol
---------------------------------------------------------------------

function WheelRides.Fall(t: number, C: any): (number, number)
	local F = C.Fly
	local settle = (F.Hop + F.Fall) / F.Gravity -- o pulinho acaba e o guarda-sol segura
	local k = math.clamp(t, 0, settle)
	local y = F.Hop * k - F.Gravity * k * k / 2
	if t <= settle then
		return y, F.Hop - F.Gravity * k
	end
	return y - F.Fall * (t - settle), -F.Fall
end

function WheelRides.AirTime(height: number, C: any): number
	local F = C.Fly
	local settle = (F.Hop + F.Fall) / F.Gravity
	return settle + math.max(height + WheelRides.Fall(settle, C), 0) / F.Fall
end

function WheelRides.Steer(heading: number, want: number?, dt: number, C: any): number
	if not want then
		return heading
	end
	local away = (want - heading + 180) % 360 - 180
	local most = C.Fly.Turn * dt
	return heading + math.clamp(away, -most, most)
end

function WheelRides.Astray(t: number, distance: number, rise: number, height: number, C: any): string?
	local F = C.Fly
	if not (finite(distance) and finite(rise)) or distance > F.Speed * t + F.Slack then
		return "far"
	elseif t > WheelRides.AirTime(height, C) + F.Late then
		return "late"
	elseif rise > WheelRides.Fall(t, C) + F.High then
		return "high"
	end
	return nil
end

return WheelRides
