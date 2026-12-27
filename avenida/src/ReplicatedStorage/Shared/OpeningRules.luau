--[[
	OpeningRules: as contas da cena de abertura (Config.Opening), a fuga que passa uma vez para quem entra pela primeira vez. Puro (sem
	serviços nem tipos do Roblox; testado no Lune): quem desenha é o StarterPlayerScripts/Opening, e as fotos de estudo
	(tools/preview/abertura) usam as mesmas contas. Pontos são { x, y, z } em studs, giros em graus, tempos em segundos dentro do quadro.
	  • OpeningRules.Wants(loaded, tutorial)           - toca? só com o save carregado e o tutorial no passo 0
	  • OpeningRules.Total(shots) / At(shots, t)       - a duração, e (quadro, segundos dentro dele, 0 a 1); nil = acabou
	  • OpeningRules.Start(shots, id)                  - o segundo em que o quadro `id` começa (nil = não existe)
	  • OpeningRules.Curve(keys, t, n, rest?)          - n números no instante t, passando por todas as chaves { segundo, n números... }
	                                                     sem passar do ponto (quem para numa chave para mesmo); rest = começa e acaba parado
	  • OpeningRules.Camera(shot, t, still?)           - (posição, alvo, lente, tombo); still ("menos movimento") = parada no Still do quadro
	  • OpeningRules.Fov(fov, aspect)                  - a lente: na tela em pé ela abre, para caber a mesma cena
	  • OpeningRules.Aim(pos, look, star, fov, aspect) - o alvo virado o bastante para `star` ({ x, z }) caber na largura da tela (em pé)
	  • OpeningRules.Fill(at, pos)                     - onde fica a luz que anda com o ladrão, do lado da câmera
	  • OpeningRules.Land(t, time, blend)              - 0 a 1: quanto a câmera já é a do jogo (o fim da cena)
	  • OpeningRules.Walk(path, t, yaw?)               - (posição, giro, studs/s); path = { { segundo, x, y, z, giro? }, ... }: com o giro
	                                                     escrito, é ele (a viatura derrapando anda para um lado e olha para outro)
	  • OpeningRules.Hop(hops, t)                      - quanto o corpo está no ar; hops = { { de, até, altura }, ... }
	  • OpeningRules.Place(shot, who, t)               - (posição, giro, studs/s) do ator ou do modelo que o quadro chama de `who`, ou nil
	  • OpeningRules.Lid(lid, t)                       - (lugar, giro x, y, z) da tampa do bueiro
	  • OpeningRules.Puffs(shot, t, half?)             - as nuvens de pneu e poeira vivas em t: { x, y, z, tamanho, giro, tombo, cor? }
	  • OpeningRules.Sparks(shot, t, half?)            - as faíscas vivas em t: { x, y, z, vx, vy, vz, tamanho }
	  • OpeningRules.Cash(shot, t, half?)              - as notas que voam do saco: { x, y, z, giro x, giro y, giro z }
	                                                     half = só metade delas ("gráficos leves"), sempre as mesmas
	Os policiais da cena (Config.Opening.Crew), cada um com o corpo e a corrida dele:
	  • OpeningRules.Crew(want, have, count)           - quais corpos copiar, na ordem da cena; have = o Id de quem é cada corpo (false = o boneco comum)
	  • OpeningRules.Gone(path, t)                     - quantos studs ele já andou
	  • OpeningRules.Beat(shot, who, t, per, still?)   - o segundo do clipe da corrida dele (1 s = uma passada; per = passadas por stud, do PoliceClips)
	  • OpeningRules.Face(person, label)               - uma peça da pasta Wear no rosto de bravo: 0 = à mostra, 1 = escondida, nil = como está
	  • OpeningRules.Keeps(person, label)              - é do rosto? É o que fica em quem perde a tralha (o corpo de rua que faz um papel)
	  • OpeningRules.Blink(who, t)                     - está piscando?
]]

local OpeningRules = {}

type Point = { number }

function OpeningRules.Wants(loaded: any, tutorial: any): boolean
	return loaded == true and type(tutorial) == "number" and tutorial == 0
end

function OpeningRules.Total(shots: { any }): number
	local total = 0
	for _, shot in shots do
		total += shot.Time
	end
	return total
end

function OpeningRules.At(shots: { any }, t: number): (number?, number, number)
	local left = math.max(0, t)
	for i, shot in shots do
		if left < shot.Time then
			return i, left, left / shot.Time
		end
		left -= shot.Time
	end
	return nil, 0, 1
end

function OpeningRules.Start(shots: { any }, id: string): number?
	local at = 0
	for _, shot in shots do
		if shot.Id == id then
			return at
		end
		at += shot.Time
	end
	return nil
end

---------------------------------------------------------------------
-- Curvas
---------------------------------------------------------------------

-- a inclinação da curva na chave i, para o número k: a média freada das duas pontas (parado antes ou depois é parado mesmo)
local function slope(keys: { { number } }, i: number, k: number, rest: boolean?): number
	if i == 1 or i == #keys then
		if rest then
			return 0
		end
		local a = if i == 1 then keys[1] else keys[i - 1]
		local b = if i == 1 then keys[2] else keys[i]
		return (b[k] - a[k]) / (b[1] - a[1])
	end
	local a, b, c = keys[i - 1], keys[i], keys[i + 1]
	local h0, h1 = b[1] - a[1], c[1] - b[1]
	local d0, d1 = (b[k] - a[k]) / h0, (c[k] - b[k]) / h1
	if d0 * d1 <= 0 then
		return 0
	end
	local w0, w1 = 2 * h1 + h0, h1 + 2 * h0
	return (w0 + w1) / (w0 / d0 + w1 / d1)
end

function OpeningRules.Curve(keys: { { number } }, t: number, n: number, rest: boolean?): { number }
	local count = #keys
	local out = table.create(n, 0)
	if count == 1 or t <= keys[1][1] or t >= keys[count][1] then
		local key = if count == 1 or t <= keys[1][1] then keys[1] else keys[count]
		for k = 1, n do
			out[k] = key[k + 1]
		end
		return out
	end
	local i = 1
	while t >= keys[i + 1][1] do
		i += 1
	end
	local a, b = keys[i], keys[i + 1]
	local span = b[1] - a[1]
	local u = (t - a[1]) / span
	local u2, u3 = u * u, u * u * u
	for k = 2, n + 1 do
		out[k - 1] = (2 * u3 - 3 * u2 + 1) * a[k]
			+ (u3 - 2 * u2 + u) * span * slope(keys, i, k, rest)
			+ (3 * u2 - 2 * u3) * b[k]
			+ (u3 - u2) * span * slope(keys, i + 1, k, rest)
	end
	return out
end

---------------------------------------------------------------------
-- Câmera
---------------------------------------------------------------------

-- as chaves da câmera ({ segundo, posição, alvo, lente?, tombo? }) numa fila de números, montada uma vez por quadro
local flat: { [any]: { { number } } } = setmetatable({}, { __mode = "k" }) :: any
local function cameraKeys(shot: any): { { number } }
	local keys = flat[shot]
	if not keys then
		keys = {}
		local fov, roll = shot.Fov or 58, 0
		for i, k in shot.Camera do
			fov, roll = k[4] or fov, k[5] or roll
			keys[i] = { k[1], k[2][1], k[2][2], k[2][3], k[3][1], k[3][2], k[3][3], fov, roll }
		end
		flat[shot] = keys
	end
	return keys
end

function OpeningRules.Camera(shot: any, t: number, still: boolean?): (Point, Point, number, number)
	local v = OpeningRules.Curve(cameraKeys(shot), if still then shot.Still else t, 8)
	return { v[1], v[2], v[3] }, { v[4], v[5], v[6] }, v[7], if still then 0 else v[8]
end

local MIN_WIDE = math.tan(math.rad(24)) -- a cena sempre cabe em pelo menos 48 graus de largura
function OpeningRules.Fov(fov: number, aspect: number): number
	if aspect <= 0 then
		return fov
	end
	local half = math.max(math.tan(math.rad(fov / 2)), MIN_WIDE / aspect)
	return math.max(fov, math.min(95, math.deg(math.atan(half)) * 2))
end

local EDGE = 0.72 -- quem importa fica até aqui (0 = meio, 1 = beirada)
function OpeningRules.Aim(pos: Point, look: Point, star: { number }, fov: number, aspect: number): Point
	local dx, dz = look[1] - pos[1], look[3] - pos[3]
	local sx, sz = star[1] - pos[1], star[2] - pos[3]
	local turn = math.atan2(dx * sz - dz * sx, dx * sx + dz * sz) -- do alvo até quem importa
	local limit = math.atan(math.tan(math.rad(fov / 2)) * math.max(0.1, aspect) * EDGE)
	local by = turn - math.clamp(turn, -limit, limit)
	local c, s = math.cos(by), math.sin(by)
	return { pos[1] + dx * c - dz * s, look[2], pos[3] + dx * s + dz * c }
end

-- a luz que anda com o ladrão: perto dele, do lado da câmera e um pouco acima (o rosto e o peito nunca ficam no escuro)
function OpeningRules.Fill(at: Point, pos: Point): Point
	local dx, dy, dz = pos[1] - at[1], pos[2] - at[2] - 3, pos[3] - at[3]
	local far = math.max(1, math.sqrt(dx * dx + dy * dy + dz * dz))
	local k = math.min(6, far * 0.6) / far
	return { at[1] + dx * k, at[2] + 3 + dy * k + 1.8, at[3] + dz * k }
end

function OpeningRules.Land(t: number, time: number, blend: number): number
	local k = math.clamp((t - (time - blend)) / blend, 0, 1)
	return k * k * (3 - 2 * k)
end

---------------------------------------------------------------------
-- Quem anda
---------------------------------------------------------------------

-- o boneco do Roblox olha para -Z: girado `yaw` graus, ele olha para onde anda
local function heading(dx: number, dz: number): number
	return math.deg(math.atan2(-dx, -dz))
end

local STEP = 0.07 -- o giro e a velocidade saem do caminho em volta do instante: quem faz a curva vira aos poucos
function OpeningRules.Walk(path: { { number } }, t: number, yaw: number?): (Point, number, number)
	local first, last = path[1][1], path[#path][1]
	local at = OpeningRules.Curve(path, t, 3)
	local t0, t1 = math.clamp(t - STEP, first, last), math.clamp(t + STEP, first, last)
	local a, b = OpeningRules.Curve(path, t0, 3), OpeningRules.Curve(path, t1, 3)
	local dx, dz = b[1] - a[1], b[3] - a[3]
	local speed = if t1 > t0 then math.sqrt(dx * dx + dz * dz) / (t1 - t0) else 0
	if path[1][5] then
		return at, OpeningRules.Curve(path, t, 4)[4], speed
	elseif yaw then
		return at, yaw, speed
	elseif dx * dx + dz * dz > 1e-4 then
		return at, heading(dx, dz), speed
	end
	-- parado: olha para onde andou por último (ou, antes de andar, para onde vai)
	local face, found = 0, false
	for i = 1, #path - 1 do
		local p, q = path[i], path[i + 1]
		local px, pz = q[2] - p[2], q[4] - p[4]
		if px * px + pz * pz > 1e-4 and (not found or p[1] < t) then
			face, found = heading(px, pz), true
		end
	end
	return at, face, speed
end

function OpeningRules.Hop(hops: { { number } }?, t: number): number
	for _, h in hops or {} do
		if t > h[1] and t < h[2] then
			local k = (t - h[1]) / (h[2] - h[1])
			return h[3] * 4 * k * (1 - k)
		end
	end
	return 0
end

function OpeningRules.Place(shot: any, who: string, t: number): (Point?, number, number)
	for _, actor in shot.Actors do
		if actor.Who == who then
			local at, yaw, speed = OpeningRules.Walk(actor.Path, t, actor.Yaw)
			at[2] += OpeningRules.Hop(actor.Hop, t)
			return at, yaw, speed
		end
	end
	for _, prop in shot.Props or {} do
		if (prop.Id or prop.Model) == who then
			return OpeningRules.Walk(prop.Path, t)
		end
	end
	return nil, 0, 0
end

-- a tampa do bueiro: At = o lugar dela fechada; Keys = { segundo, x, y, z, giro x, giro y, giro z } a partir dali
function OpeningRules.Lid(lid: any, t: number): (Point, number, number, number)
	local v = OpeningRules.Curve(lid.Keys, t, 6)
	return { lid.At[1] + v[1], lid.At[2] + v[2], lid.At[3] + v[3] }, v[4], v[5], v[6]
end

-- um número de 0 a 1 que parece sorteado, mas é sempre o mesmo para o mesmo i
local function pick(i: number, salt: number): number
	local v = math.sin(i * 12.9898 + salt * 78.233) * 43758.5453
	return v - math.floor(v)
end

---------------------------------------------------------------------
-- Os policiais
---------------------------------------------------------------------

-- cada um no papel dele; o papel de quem faltou fica com outra pessoa que ainda não está na cena, e só se não houver outra alguém se repete
function OpeningRules.Crew(want: { string }, have: { any }, count: number): { number }
	local out: { number }, used: { [any]: boolean } = {}, {}
	local function take(fits: (number) -> boolean): number?
		for i in have do
			if not used[i] and fits(i) then
				used[i] = true
				if have[i] then
					used[have[i]] = true
				end
				return i
			end
		end
		return nil
	end
	local slots: { [number]: number } = {}
	for n = 1, count do
		slots[n] = take(function(i)
			return have[i] == want[n]
		end) :: number
	end
	for n = 1, count do
		slots[n] = slots[n] or take(function(i)
			return not have[i] or not used[have[i]]
		end) or take(function()
			return true
		end) :: number
		table.insert(out, slots[n]) -- (sem mais nenhum corpo, a lista acaba antes)
	end
	return out
end

local SLICE = 0.05
local walked: { [any]: { number } } = setmetatable({}, { __mode = "k" }) :: any -- os studs andados a cada SLICE segundos, somados uma vez por caminho
function OpeningRules.Gone(path: { { number } }, t: number): number
	local sum = walked[path]
	if not sum then
		sum = { 0 }
		local a = OpeningRules.Curve(path, 0, 3)
		for k = 1, math.ceil(path[#path][1] / SLICE) do
			local b = OpeningRules.Curve(path, k * SLICE, 3)
			sum[k + 1] = sum[k] + math.sqrt((b[1] - a[1]) ^ 2 + (b[3] - a[3]) ^ 2)
			a = b
		end
		walked[path] = sum
	end
	local at = math.clamp(t / SLICE, 0, #sum - 1)
	local i = math.floor(at)
	return sum[i + 1] + ((sum[i + 2] or sum[i + 1]) - sum[i + 1]) * (at - i)
end

local OPEN = 0.2 -- o pé de trás empurrando o chão: a passada bem aberta, para a imagem parada
function OpeningRules.Beat(shot: any, who: string, t: number, per: number, still: boolean?): number
	local n = tonumber(string.match(who, "%d+$")) or 0
	for _, actor in shot.Actors do
		if actor.Who == who and not still then
			return 1 + pick(n, 14) + OpeningRules.Gone(actor.Path, t) * per -- cada um numa parte da passada: ninguém corre em coro
		end
	end
	return 1 + OPEN + n % 2 / 2
end

-- o olho e a boca são da pasta Wear em quem tem Eyes na ficha (a boca é o Scream); o resto do que é do rosto vai junto
local FACE = {
	HeadOlho = true, HeadIris = true, HeadPupila = true, HeadSombra = true, HeadOlheira = true, HeadNariz = true,
	HeadDente = true, HeadBatom = true, HeadBigode = true, HeadBarba = true,
}

function OpeningRules.Face(person: any, label: string): number?
	if table.find(person.Angry or {}, label) then
		return 0
	elseif table.find(person.Calm or {}, label) or table.find(person.Wink or {}, label) then
		return 1
	end
	return nil
end

function OpeningRules.Keeps(person: any, label: string): boolean
	return FACE[label] == true or label == person.Scream or OpeningRules.Face(person, label) ~= nil
end

local EVERY, SHUT = 1.3, 0.11 -- de quanto em quanto tempo ele pisca, e por quanto (s)
function OpeningRules.Blink(who: string, t: number): boolean
	local n = tonumber(string.match(who, "%d+$")) or 0
	return (t - 0.3 - n * EVERY / 3) % EVERY < SHUT -- um de cada vez: dois policiais nunca piscam juntos
end

---------------------------------------------------------------------
-- Fumaça, faísca e notas: nada guarda memória, o instante diz tudo (parar, voltar e fotografar dá sempre o mesmo desenho)
---------------------------------------------------------------------

-- um ponto de quem solta (x = direita dele, z = atrás dele) no lugar do quadro
local function from(at: Point, yaw: number, x: number, y: number, z: number): (number, number, number)
	local c, s = math.cos(math.rad(yaw)), math.sin(math.rad(yaw))
	return at[1] + x * c + z * s, at[2] + y, at[3] - x * s + z * c
end

-- chama fn(spec, i, idade, ponto, lugar, giro) para cada um que já nasceu e ainda vive em t: um por ponto de At a cada Every segundos,
-- de From a To, no lugar em que `Who` estava quando ele nasceu
local function living(shot: any, list: { any }?, t: number, half: boolean?, fn: (any, number, number, Point, Point, number) -> ())
	for _, spec in list or {} do
		local first = math.max(0, math.ceil((t - spec.Life - spec.From) / spec.Every))
		local last = math.floor((math.min(t, spec.To) - spec.From) / spec.Every + 1e-6)
		for k = first, last do
			local age = t - (spec.From + k * spec.Every)
			local at, yaw = OpeningRules.Place(shot, spec.Who, t - age)
			if at and age >= 0 and age < spec.Life then
				for j, point in spec.At do
					if not half or (k + j) % 2 == 0 then
						fn(spec, k * #spec.At + j, age, point, at, yaw)
					end
				end
			end
		end
	end
end

-- a nuvem é um chumaço de desenho: abre depressa, sobe um pouco e encolhe até sumir (sem virar vidro no meio do caminho). Size = { ao nascer,
-- aberta }, Wide = quanto espalha, Rise = quanto sobe
function OpeningRules.Puffs(shot: any, t: number, half: boolean?): { any }
	local list = {}
	living(shot, shot.Smoke, t, half, function(spec, i, age, point, at, yaw)
		local x, y, z = from(at, yaw, point[1], point[2], point[3])
		local u = age / spec.Life
		local open = 1 - (1 - u) ^ 3
		local size = (spec.Size[1] + (spec.Size[2] - spec.Size[1]) * open) * (0.6 + 0.7 * pick(i, 1))
		if u > 0.4 then
			size *= math.cos((u - 0.4) / 0.6 * math.pi / 2)
		end
		local turn = pick(i, 2) * math.pi * 2
		local far = spec.Wide * open * (0.4 + 0.6 * pick(i, 3))
		table.insert(list, {
			x + math.cos(turn) * far,
			y + spec.Rise * open * (0.6 + 0.8 * pick(i, 4)) + size * 0.3,
			z + math.sin(turn) * far,
			size,
			math.deg(turn) + 70 * open, -- cada rolo de um lado, e girando enquanto abre
			360 * pick(i, 13),
			spec.Color,
		})
	end)
	return list
end

-- a faísca espirra para os lados e cai: Speed = para os lados, Up = para cima (studs/s)
function OpeningRules.Sparks(shot: any, t: number, half: boolean?): { any }
	local list = {}
	living(shot, shot.Sparks, t, half, function(spec, i, age, point, at, yaw)
		local x, y, z = from(at, yaw, point[1], point[2], point[3])
		local turn = pick(i, 5) * math.pi * 2
		local speed = spec.Speed * (0.5 + 0.5 * pick(i, 6))
		local vx, vz = math.cos(turn) * speed, math.sin(turn) * speed
		local vy = spec.Up * (0.4 + 0.6 * pick(i, 7))
		table.insert(list, {
			x + vx * age, math.max(0.15, y + vy * age - 40 * age * age), z + vz * age,
			vx, vy - 80 * age, vz,
			spec.Size * (1 - 0.7 * age / spec.Life),
		})
	end)
	return list
end

-- a nota pula do saco (Up), fica para trás (Back) e para os lados (Wide), desce balançando (Fall) e pousa deitada em Floor
function OpeningRules.Cash(shot: any, t: number, half: boolean?): { any }
	local list = {}
	living(shot, shot.Cash, t, half, function(spec, i, age, point, at, yaw)
		local push = (1 - math.exp(-2.6 * age)) / 2.6 -- o ar segura a nota: o empurrão acaba logo
		local side = (pick(i, 8) - 0.5) * 2 * spec.Wide * push + math.sin(age * 5 + i) * 0.35
		local x, y, z = from(at, yaw, point[1] + side, point[2], point[3] + spec.Back * (0.4 + 0.6 * pick(i, 9)) * push)
		y += spec.Up * (0.4 + 0.6 * pick(i, 10)) * push - spec.Fall * (0.7 + 0.6 * pick(i, 11)) * (age - push)
		local landed = y <= spec.Floor
		table.insert(list, {
			x, math.max(y, spec.Floor), z,
			if landed then 0 else 50 * math.sin(age * 6 + i * 2),
			360 * pick(i, 12) + (if landed then 0 else age * 160),
			if landed then 0 else 60 * math.sin(age * 4.4 + i),
		})
	end)
	return list
end

return OpeningRules
