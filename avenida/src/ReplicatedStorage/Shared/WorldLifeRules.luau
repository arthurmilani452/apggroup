--[[
	WorldLifeRules: as contas puras da Vida no mapa (StarterPlayerScripts/WorldLife, Task 21), sem Roblox (o Lune testa).
	  • List(text)                         -> { string }  "tela_1,tela_3" (o atributo Screens) vira a lista, sem espaços
	  • LabelValue(text)                   -> rótulo?, número?  "Holo:0.6" (os atributos Hover e Spin)
	  • LabelValues(text)                  -> { { label, value } }  "Rabo:14,Tenis:6" (o atributo Sway: várias peças da mesma âncora); o
	                                          que não tem número (ou tem zero) fica de fora
	  • ScreenIndex(t, count, every, off)  -> a imagem da vez (1 a count; 0 sem imagem): troca a cada `every` s
	  • Hover(t, amp, period, phase)       -> quanto o holograma está acima do meio (studs, de -amp a amp)
	  • SpinAngle(t, rpm)                  -> o giro (radianos) depois de t s no rpm
	  • SpinPhase(index, degrees?)         -> de onde a peça sai na volta (radianos): cada uma de um ponto, menos quem tem o atributo
	                                          SpinPhase, que sai dali (em graus; 0 é como foi desenhada)
	  • SkyYaw(t, phaseDeg, swingDeg, period) -> o giro do holofote em volta do Y (radianos): vai e volta swing de cada lado
	  • SkyDir(yaw, tiltDeg)               -> x, y, z: o feixe tilt graus da vertical, para -Z girado yaw em volta do Y
	  • Night(clock)                       -> 0 de dia, 1 de noite (o ClockTime do Lighting), aos poucos no fim de tarde e
	                                          no amanhecer
	  • Near(dx, dy, dz, range)            -> se está a até range da câmera
	  • RouteLength(points), Route(points, dist) -> o laço fechado dos carros voadores ({ {x, y, z}, ... }): o tamanho (pelas
	                                          retas) e o ponto na distância dist (x, y, z) com a direção (tx, ty, tz), por uma
	                                          curva (Catmull-Rom) que passa em cada ponto
	Task 24 (gaivotas, chafariz, neon piscando, bandeirinhas, barcos, marcos, relógio e a máquina de dinheiro):
	  • Shown(index, low, every)           -> se a entrada aparece: com "gráficos baixos" fica 1 em cada `every`
	  • Hash(x, y, z, salt)                -> de 0 a 1 (exclusive), fixo para a posição: o sorteio de cada coisa do mapa
	  • ClockHands(clock)                  -> o giro (radianos, sentido horário a partir das 12) do ponteiro das horas e do
	                                          dos minutos na hora `clock` (0 a 24)
	  • Bob(t, phase, B)                   -> dy (studs), roll e pitch (radianos) do barco (Config.WorldLife.Bob)
	  • Sway(t, ampDeg, period, phase)     -> o giro (radianos) da bandeirinha ou do varal: vai e volta até ampDeg
	  • WindPhase(x, z, wave)              -> a fase do balanço no ponto: a onda do vento passando pelo mapa
	  • BlinkPlan(h1, h2, h3, K, mode?)    -> { mode = "pisca" | "falha" | "corre", period, duty, phase, every }, sorteado pelos
	                                          números h1..h3 (de Hash) e o Config.WorldLife.Blink (every: a falha tem every períodos);
	                                          mode (o atributo BlinkMode) escolhe o jeito em vez do sorteio
	  • BlinkLit(t, plan, k, n)            -> se a peça k (de n) do letreiro está acesa
	  • Jet(reach, rise, drop, g)          -> vh, vy, T: o arco de água que anda reach no chão, sobe rise acima da boca e acaba
	                                          drop abaixo dela, na gravidade g: as velocidades na boca e o tempo; nil se não dá
	  • JetPoint(vh, vy, g, t)             -> dh, dy: onde a gota está t s depois de sair da boca
	  • JetCurve(vh, vy, g, T)             -> c0, c1, endVy: os tamanhos da curva do Beam (CurveSize0 e CurveSize1, com os eixos
	                                          dos Attachments na direção da água na boca e no fim) e a velocidade vertical no fim
	  • GullPlan(i, n, G)                  -> o voo da gaivota i de n (Config.WorldLife.Gulls): o centro (cx, cz) e a altura (h0)
	                                          em volta do ponto, o raio r, a velocidade da volta w (rad/s, o sinal é o lado), ...
	  • Gull(t, plan)                      -> x, y, z (em volta do ponto), vx, vy, vz (a direção do voo) e bank (o giro em volta
	                                          da frente: para dentro da volta)
	  • GullWing(t, plan)                  -> o giro (radianos, para cima) da asa e o da ponta em relação à asa
	  • GullBeat(t, plan)                  -> a mesma batida para a gaivota de juntas (CritterMoves): quantas batidas já foram e o quanto a
	                                          asa bate agora (0 = planando, 1 = tudo)
	  • PrintStep(t, every, out)           -> n, slide: o número da nota (uma a cada `every` s) e quanto ela já saiu (0 a 1: sai
	                                          na parte `out` do ciclo e fica toda para fora até a próxima)
	Task 31 (mar mais vivo: os peixes, o golfinho e a espuma da Praia; L = Config.WorldLife.Fish ou .Dolphin):
	  • Leap(u, L)                         -> along, up, pitch: na fração u (0 a 1) do salto, quanto andou no chão (0 a Length),
	                                          a altura em relação à água (sai de Depth abaixo, sobe até Height no meio e volta a
	                                          Depth abaixo) e o giro do nariz (radianos, para cima > 0) seguindo o arco
	  • LeapSurface(L)                     -> uOut, uIn: as frações do salto em que ele fura a água (sai e volta)
	  • LeapGap(h, every)                  -> os segundos até o próximo salto, de every[1] a every[2] pelo sorteio h (0 a 1)
	  • LeapDir(h1, h2, turnDeg)           -> dx, dz: o rumo no chão (tamanho 1), ao longo da praia (+X com h1 < 0,5, senão
	                                          -X), girado até turnDeg graus (por h2): quem está na areia vê o salto de lado
	  • School(k, n, spread, stagger)      -> side, delay: o peixe k de n do cardume, de lado (studs, em volta do ponto, spread
	                                          entre vizinhos) e quantos segundos depois do primeiro ele salta
	  • Foam(t, amp, period, phase, alpha) -> offset, transparency: quanto a espuma foi para a areia (de -amp a amp) e a
	                                          Transparency da Texture (alpha[1] lá na areia, mais branca, até alpha[2] no mar)
	Task 3 da parte C (a viatura da polícia; flash = Config.Police.Post.Flash):
	  • SirenLit(t, flash)                 -> 1 | 2: qual giroflex (atributo Color) está aceso no instante t (s); troca a cada
	                                          `flash` s, começando no 1 (todo mundo vê o mesmo, pelo relógio do servidor)
	  • SirenSide(name, color)             -> 1 | 2 | nil: de que lado é a peça `name` (o atributo Color, ou o sufixo de cor do nome
	                                          Giroflex_FF2828 / Giroflex_285AFF do modelo do Blender); nil se não é giroflex
	Task 32 (rua com mais detalhe: os semáforos das faixas de pedestre; T = Config.WorldLife.Traffic):
	  • TrafficLamp(t, half, T)            -> "Verde" | "Amarelo" | "Vermelho": a lâmpada acesa no instante t (s) do semáforo
	                                          da fase `half` (0 ou 1, o atributo Traffic): cada fase dura T.Phase s e os últimos
	                                          T.Yellow s do "anda" são o amarelo; a fase 1 é a 0 deslocada de T.Phase (meio ciclo)
]]

local WorldLifeRules = {}

function WorldLifeRules.List(text: any): { string }
	local out = {}
	if type(text) ~= "string" then
		return out
	end
	for item in string.gmatch(text, "[^,]+") do
		local trimmed = string.match(item, "^%s*(.-)%s*$")
		if trimmed and trimmed ~= "" then
			table.insert(out, trimmed)
		end
	end
	return out
end

function WorldLifeRules.LabelValue(text: any): (string?, number?)
	if type(text) ~= "string" then
		return nil, nil
	end
	local label, value = string.match(text, "^([%w_]+):([%d%.%-]+)$")
	if label then
		return label, tonumber(value)
	end
	label = string.match(text, "^([%w_]+)$")
	return label, nil
end

function WorldLifeRules.LabelValues(text: any): { { label: string, value: number } }
	local out = {}
	for _, item in WorldLifeRules.List(text) do
		local label, value = WorldLifeRules.LabelValue(item)
		if label and value and value > 0 then
			table.insert(out, { label = label, value = value })
		end
	end
	return out
end

function WorldLifeRules.ScreenIndex(t: number, count: number, every: number, offset: number): number
	if count <= 0 then
		return 0
	end
	local step = math.floor(math.max(t, 0) / math.max(every, 1e-3))
	return (step + offset) % count + 1
end

function WorldLifeRules.Hover(t: number, amp: number, period: number, phase: number): number
	return amp * math.sin(2 * math.pi * t / math.max(period, 1e-3) + phase)
end

function WorldLifeRules.SpinAngle(t: number, rpm: number): number
	return t * rpm * 2 * math.pi / 60
end

function WorldLifeRules.SpinPhase(index: number, degrees: any): number
	return if type(degrees) == "number" then math.rad(degrees) else index * 2.4
end

function WorldLifeRules.SkyYaw(t: number, phaseDeg: number, swingDeg: number, period: number): number
	return math.rad(phaseDeg + swingDeg * math.sin(2 * math.pi * t / math.max(period, 1e-3)))
end

function WorldLifeRules.SkyDir(yaw: number, tiltDeg: number): (number, number, number)
	local tilt = math.rad(tiltDeg)
	local s = math.sin(tilt)
	-- (0, cos, -sin) girado yaw em volta do Y (mão direita, como CFrame.Angles(0, yaw, 0))
	return -s * math.sin(yaw), math.cos(tilt), -s * math.cos(yaw)
end

-- dia das 7 às 17 h, noite das 19 às 5 h, e a passagem em 2 h nas duas pontas
function WorldLifeRules.Night(clock: number): number
	local h = clock % 24
	if h >= 19 or h <= 5 then
		return 1
	elseif h >= 7 and h <= 17 then
		return 0
	elseif h > 17 then
		return (h - 17) / 2
	end
	return (7 - h) / 2
end

function WorldLifeRules.Near(dx: number, dy: number, dz: number, range: number): boolean
	return dx * dx + dy * dy + dz * dz <= range * range
end

local function dist3(a: { number }, b: { number }): number
	return math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2 + (b[3] - a[3]) ^ 2)
end

function WorldLifeRules.RouteLength(points: { { number } }): number
	local n = #points
	if n < 2 then
		return 0
	end
	local total = 0
	for i = 1, n do
		total += dist3(points[i], points[i % n + 1])
	end
	return total
end

-- Catmull-Rom entre p1 e p2 (vizinhos p0 e p3) no u de 0 a 1: o ponto e a derivada
local function catmull(p0: number, p1: number, p2: number, p3: number, u: number): (number, number)
	local u2, u3 = u * u, u * u * u
	local pos = 0.5 * (2 * p1 + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u2 + (3 * p1 - p0 - 3 * p2 + p3) * u3)
	local der = 0.5 * ((p2 - p0) + 2 * (2 * p0 - 5 * p1 + 4 * p2 - p3) * u + 3 * (3 * p1 - p0 - 3 * p2 + p3) * u2)
	return pos, der
end

function WorldLifeRules.Route(points: { { number } }, dist: number): (number, number, number, number, number, number)
	local n = #points
	local total = WorldLifeRules.RouteLength(points)
	if total <= 0 then
		local p = points[1] or { 0, 0, 0 }
		return p[1], p[2], p[3], 0, 0, -1
	end
	local d = dist % total
	local i = 1
	local seg = dist3(points[1], points[2]) -- com total > 0 há pelo menos 2 pontos
	while d > seg and i < n do
		d -= seg
		i += 1
		seg = dist3(points[i], points[i % n + 1])
	end
	local u = if seg > 0 then math.clamp(d / seg, 0, 1) else 0
	local p0, p1 = points[(i - 2) % n + 1], points[i]
	local p2, p3 = points[i % n + 1], points[(i + 1) % n + 1]
	local x, tx = catmull(p0[1], p1[1], p2[1], p3[1], u)
	local y, ty = catmull(p0[2], p1[2], p2[2], p3[2], u)
	local z, tz = catmull(p0[3], p1[3], p2[3], p3[3], u)
	local len = math.sqrt(tx * tx + ty * ty + tz * tz)
	if len < 1e-9 then
		return x, y, z, 0, 0, -1
	end
	return x, y, z, tx / len, ty / len, tz / len
end

---------------------------------------------------------------------
-- Task 24
---------------------------------------------------------------------

function WorldLifeRules.Shown(index: number, low: boolean, every: number): boolean
	return not (low and index % math.max(every, 1) == 0)
end

function WorldLifeRules.Hash(x: number, y: number, z: number, salt: number): number
	local v = math.sin(x * 12.9898 + y * 4.1414 + z * 78.233 + salt * 37.719) * 43758.5453
	return v - math.floor(v)
end

function WorldLifeRules.ClockHands(clock: number): (number, number)
	local h = clock % 12
	return h / 12 * 2 * math.pi, (clock % 1) * 2 * math.pi
end

local function wave(t: number, period: number, phase: number): number
	return math.sin(2 * math.pi * t / math.max(period, 1e-3) + phase)
end

function WorldLifeRules.Bob(t: number, phase: number, B: any): (number, number, number)
	local dy = B.Amp * wave(t, B.Period, phase)
	local roll = math.rad(B.Roll) * wave(t, B.Period * 1.37, phase * 1.7 + 0.4)
	local pitch = math.rad(B.Pitch) * wave(t, B.Period * 0.83, phase * 0.6 + 1.1)
	return dy, roll, pitch
end

function WorldLifeRules.Sway(t: number, ampDeg: number, period: number, phase: number): number
	-- a onda principal e uma rajada mais curta por cima (0,7 + 0,3: nunca passa de ampDeg)
	return math.rad(ampDeg) * (0.7 * wave(t, period, phase) + 0.3 * wave(t, period / 2.13, phase * 1.9 + 0.5))
end

function WorldLifeRules.WindPhase(x: number, z: number, wavePerStud: number): number
	return -(x + 0.6 * z) * wavePerStud
end

local function lerp(range: { number }, u: number): number
	return range[1] + (range[2] - range[1]) * u
end

function WorldLifeRules.BlinkPlan(h1: number, h2: number, h3: number, K: any, chosen: any): any
	local mode = if h1 < K.Chase then "corre" elseif h1 < K.Chase + K.Flicker then "falha" else "pisca"
	if chosen == "corre" or chosen == "falha" or chosen == "pisca" then
		mode = chosen
	end
	local period = lerp(K.Period, h2)
	local cycle = if mode == "falha" then period * K.FlickerEvery else period
	return { mode = mode, period = period, duty = lerp(K.Duty, h3), phase = ((h2 + h3) % 1) * cycle, every = K.FlickerEvery }
end

function WorldLifeRules.BlinkLit(t: number, plan: any, k: number, n: number): boolean
	local mode = plan.mode
	if mode == "corre" and n >= 2 then
		-- a luz anda: com 2 peças, uma de cada vez; com mais, uma apagada passando por todas (letreiro de parque)
		local step = math.floor((t + plan.phase) / (plan.period / n))
		if n == 2 then
			return step % 2 == k - 1
		end
		return (step + k) % n ~= 0
	elseif mode == "falha" then
		-- quase sempre aceso, com duas piscadas rápidas no começo de cada ciclo (neon com defeito)
		local cycle = plan.period * (plan.every or 3)
		local u = ((t + plan.phase) % cycle) / cycle
		return not (u < 0.05 or (u >= 0.1 and u < 0.14))
	end
	local u = ((t + plan.phase) % plan.period) / plan.period
	return u < plan.duty
end

function WorldLifeRules.Jet(reach: number, rise: number, drop: number, g: number): (number?, number?, number?)
	if reach <= 0 or rise < 0 or g <= 0 or rise + drop <= 0 then
		return nil, nil, nil
	end
	local vy = math.sqrt(2 * g * rise)
	local T = vy / g + math.sqrt(2 * (rise + drop) / g)
	return reach / T, vy, T
end

function WorldLifeRules.JetPoint(vh: number, vy: number, g: number, t: number): (number, number)
	return vh * t, vy * t - g * t * t / 2
end

-- o arco (uma parábola) é a curva de Bézier cúbica com os pontos de controle a 1/3 do tempo na velocidade da boca e na do fim
function WorldLifeRules.JetCurve(vh: number, vy: number, g: number, T: number): (number, number, number)
	local endVy = vy - g * T
	return math.sqrt(vh * vh + vy * vy) * T / 3, math.sqrt(vh * vh + endVy * endVy) * T / 3, endVy
end

-- frações fixas e bem espalhadas para a gaivota i (a razão áurea e outras irracionais)
local function frac(i: number, k: number, offset: number): number
	local v = i * k + offset
	return v - math.floor(v)
end

function WorldLifeRules.GullPlan(i: number, n: number, G: any): any
	local f1, f2, f3 = frac(i, 0.618034, 0.11), frac(i, 0.414214, 0.3), frac(i, 0.732051, 0.6)
	local r = lerp(G.Radius, f1)
	local speed = lerp(G.Speed, f2)
	local dir = if i % 2 == 0 then -1 else 1
	local ca = 2 * math.pi * (i - 1) / math.max(n, 1)
	local cd = G.Spread * (0.45 + 0.55 * f3)
	return {
		cx = cd * math.cos(ca),
		cz = cd * math.sin(ca),
		h0 = (2 * f2 - 1) * G.Height,
		r = r,
		w = dir * speed / r,
		phase = 2 * math.pi * f3,
		bob = G.Bob,
		bobPeriod = lerp(G.BobPeriod, f1),
		bank = math.rad(G.Bank),
		cycle = lerp(G.Cycle, f3),
		share = G.FlapShare,
		flap = math.rad(G.Flap),
		rate = G.FlapRate,
		glide = math.rad(G.Glide),
		tip = math.rad(G.Tip),
	}
end

function WorldLifeRules.Gull(t: number, p: any): (number, number, number, number, number, number, number)
	local a = p.phase + p.w * t
	local c, s = math.cos(a), math.sin(a)
	local b = 2 * math.pi / p.bobPeriod
	local y = p.h0 + p.bob * math.sin(b * t + p.phase)
	local vx, vz = -p.r * p.w * s, p.r * p.w * c
	local vy = p.bob * b * math.cos(b * t + p.phase)
	-- girando para + (w > 0) o centro fica à direita de quem voa: inclina para a direita (bank negativo, em volta da frente)
	local bank = if p.w > 0 then -p.bank else p.bank
	return p.cx + p.r * c, y, p.cz + p.r * s, vx, vy, vz, bank
end

function WorldLifeRules.GullBeat(t: number, p: any): (number, number)
	local u = ((t + p.phase / (2 * math.pi) * p.cycle) % p.cycle) / p.cycle
	return p.rate * t, if u >= p.share then 0 else math.sin(math.pi * u / p.share)
end

function WorldLifeRules.GullWing(t: number, p: any): (number, number)
	local beats, much = WorldLifeRules.GullBeat(t, p)
	if much == 0 then
		return p.glide, p.tip -- planando
	end
	local beat = much * math.sin(2 * math.pi * beats)
	return p.glide + p.flap * beat, p.tip - 0.5 * p.flap * beat
end

function WorldLifeRules.PrintStep(t: number, every: number, out: number): (number, number)
	local e = math.max(every, 1e-3)
	local n = math.floor(math.max(t, 0) / e)
	local u = (math.max(t, 0) - n * e) / e
	return n, math.min(1, u / math.max(out, 1e-3))
end

---------------------------------------------------------------------
-- Task 31 (mar mais vivo)
---------------------------------------------------------------------

-- a parábola de Depth abaixo da água até Height acima (no meio) e de volta, andando Length no chão em passo igual
function WorldLifeRules.Leap(u: number, L: any): (number, number, number)
	local k = math.clamp(u, 0, 1)
	local rise = L.Height + L.Depth
	local up = -L.Depth + rise * 4 * k * (1 - k)
	-- o nariz na direção do arco: a derivada da altura (rise * 4 * (1 - 2k)) sobre a do chão (Length), as duas por u
	return L.Length * k, up, math.atan2(rise * 4 * (1 - 2 * k), L.Length)
end

function WorldLifeRules.LeapSurface(L: any): (number, number)
	local rise = L.Height + L.Depth
	if L.Depth <= 0 or rise <= 0 then
		return 0, 1
	end
	-- -Depth + rise * 4u(1 - u) = 0
	local d = math.sqrt(1 - L.Depth / rise)
	return (1 - d) / 2, (1 + d) / 2
end

function WorldLifeRules.LeapGap(h: number, every: { number }): number
	return every[1] + (every[2] - every[1]) * math.clamp(h, 0, 1)
end

function WorldLifeRules.LeapDir(h1: number, h2: number, turnDeg: number): (number, number)
	local a = math.rad((2 * h2 - 1) * turnDeg) + (if h1 < 0.5 then 0 else math.pi)
	return math.cos(a), math.sin(a)
end

function WorldLifeRules.School(k: number, n: number, spread: number, stagger: number): (number, number)
	return (k - (n + 1) / 2) * spread, (k - 1) * stagger
end

function WorldLifeRules.Foam(t: number, amp: number, period: number, phase: number, alpha: { number }): (number, number)
	local s = math.sin(2 * math.pi * t / math.max(period, 1e-3) + phase)
	return amp * s, alpha[1] + (alpha[2] - alpha[1]) * (1 - s) / 2
end

---------------------------------------------------------------------
-- Task 32 (os semáforos)
---------------------------------------------------------------------

-- o ciclo de 2 fases: o "anda" (verde e, no fim, amarelo) e o "para" (vermelho); a fase 1 começa no "para"
function WorldLifeRules.TrafficLamp(t: number, half: number, T: any): string
	local phase = math.max(T.Phase, 1e-3)
	local u = (t + (half % 2) * phase) % (2 * phase)
	if u < phase - T.Yellow then
		return "Verde"
	elseif u < phase then
		return "Amarelo"
	end
	return "Vermelho"
end

-- de que lado é uma peça Giroflex: o atributo Color (1 ou 2) ou, sem ele, o sufixo de cor do nome do modelo do Blender
-- (Giroflex_FF2828 = 1, Giroflex_285AFF = 2, com ou sem material depois); nil se não for um giroflex
function WorldLifeRules.SirenSide(name: string, color: any): number?
	if string.sub(name, 1, 8) ~= "Giroflex" then
		return nil
	end
	if color == 1 or color == 2 then
		return color
	end
	local hex = string.sub(name, 10, 15)
	if string.sub(name, 9, 9) == "_" then
		if hex == "FF2828" then
			return 1
		elseif hex == "285AFF" then
			return 2
		end
	end
	return nil
end

-- o giroflex aceso: o 1 na primeira metade do ciclo, o 2 na segunda
function WorldLifeRules.SirenLit(t: number, flash: number): number
	return (math.floor(t / math.max(flash, 1e-3)) % 2) + 1
end

return WorldLifeRules
