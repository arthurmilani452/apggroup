--[[
	OpeningRules: as contas da cena de abertura (Config.Opening), a que passa uma vez para quem entra pela primeira vez. Puro (sem serviços
	nem tipos do Roblox; testado no Lune): quem desenha é o StarterPlayerScripts/Opening. Pontos são { x, y, z }.
	  • OpeningRules.Wants(loaded, tutorial)        - toca? só com o save carregado e o tutorial no passo 0
	  • OpeningRules.Total(shots) / At(shots, t)    - a duração, e (quadro, segundos dentro dele, 0 a 1); nil = acabou
	  • OpeningRules.Camera(shot, alpha, still)     - (posição, alvo); still ("menos movimento") = parada no meio do caminho
	  • OpeningRules.Fov(fov, aspect)               - a lente: na tela em pé ela abre, para caber a mesma cena
	  • OpeningRules.Aim(pos, look, star, fov, aspect) - o alvo virado o bastante para `star` ({ x, z }) caber na largura da tela (em pé)
	  • OpeningRules.Walk(path, seconds, yaw?)      - (posição, giro em graus, studs/s) de um ator; path = { { segundo, x, y, z }, ... }
	  • OpeningRules.Toward(at, { x, z })           - o giro (graus) de quem está em `at` e olha para o ponto
	  • OpeningRules.Step(list, seconds)            - (qual da lista vale agora, há quanto tempo): a casa que cresce
	  • OpeningRules.Pop(seconds)                   - o tamanho (0 a 1, passando um pouco) de quem acabou de aparecer
	  • OpeningRules.Money(alpha, top)              - o número que sobe até top
	  • OpeningRules.Note(i, seconds, area)         - (x, y, z, giro) da nota i da chuva de dinheiro
	  • OpeningRules.Arc(from, to, lift, alpha)     - o caminho de quem pula de um lugar para outro
]]

local OpeningRules = {}

type Point = { number }
export type Shot = { Id: string, Time: number, Camera: { From: { Pos: Point, Look: Point }, To: { Pos: Point, Look: Point }, Ease: string? } }

local POP_TIME = 0.28

local function mix(a: Point, b: Point, k: number): Point
	return { a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k, a[3] + (b[3] - a[3]) * k }
end

local function ease(name: string?, k: number): number
	if name == "In" then
		return k * k
	elseif name == "Out" then
		return 1 - (1 - k) * (1 - k)
	elseif name == "InOut" then
		return k * k * (3 - 2 * k)
	end
	return k
end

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

function OpeningRules.Camera(shot: any, alpha: number, still: boolean?): (Point, Point)
	local c = shot.Camera
	local k = if still then 0.5 else ease(c.Ease, math.clamp(alpha, 0, 1))
	return mix(c.From.Pos, c.To.Pos, k), mix(c.From.Look, c.To.Look, k)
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

-- o boneco do Roblox olha para -Z: girado `yaw` graus, ele olha para onde anda
local function heading(dx: number, dz: number): number
	return math.deg(math.atan2(-dx, -dz))
end

-- o giro de quem está em `at` e olha para o ponto { x, z }
function OpeningRules.Toward(at: Point, face: { number }): number
	return heading(face[1] - at[1], face[2] - at[3])
end

function OpeningRules.Walk(path: { { number } }, seconds: number, yaw: number?): (Point, number, number)
	local face = yaw or 0
	for i = 1, #path - 1 do
		local a, b = path[i], path[i + 1]
		local dx, dz = b[2] - a[2], b[4] - a[4]
		if yaw == nil and dx * dx + dz * dz > 1e-4 then
			face = heading(dx, dz)
		end
		if seconds < b[1] then
			local span = b[1] - a[1]
			local k = math.clamp((seconds - a[1]) / span, 0, 1)
			return mix({ a[2], a[3], a[4] }, { b[2], b[3], b[4] }, k), face, math.sqrt(dx * dx + dz * dz) / span
		end
	end
	local last = path[#path]
	return { last[2], last[3], last[4] }, face, 0
end

function OpeningRules.Step(list: { any }, seconds: number): (number, number)
	local at = 1
	for i, item in list do
		if seconds >= item.T then
			at = i
		end
	end
	return at, math.max(0, seconds - list[at].T)
end

-- a mesma mola curta dos popIn das telas (Back, Out)
function OpeningRules.Pop(seconds: number): number
	local k = math.clamp(seconds / POP_TIME, 0, 1)
	if k <= 0 then
		return 0
	elseif k >= 1 then
		return 1
	end
	local s = 1.9
	local u = k - 1
	return 1 + (s + 1) * u * u * u + s * u * u
end

function OpeningRules.Money(alpha: number, top: number): number
	local k = math.clamp(alpha, 0, 1)
	return math.floor(top * k * k * k + 1e-6)
end

-- um número de 0 a 1 que parece sorteado, mas é sempre o mesmo para o mesmo i
local function pick(i: number, salt: number): number
	local v = math.sin(i * 12.9898 + salt * 78.233) * 43758.5453
	return v - math.floor(v)
end

function OpeningRules.Note(i: number, seconds: number, area: any): (number, number, number, number)
	local fall = area.Fall * (0.8 + 0.4 * pick(i, 1))
	local y = area.High - (pick(i, 2) * area.High + seconds * fall) % area.High
	local sway = math.sin(seconds * 2.4 + i) * 0.04
	local x = math.clamp(pick(i, 3) - 0.5 + sway, -0.5, 0.5) * area.Wide
	local z = (pick(i, 4) - 0.5) * area.Deep
	return x, y, z, seconds * (90 + 180 * pick(i, 5)) + 360 * pick(i, 6)
end

function OpeningRules.Arc(from: Point, to: Point, lift: number, alpha: number): Point
	local k = math.clamp(alpha, 0, 1)
	local at = mix(from, to, k)
	at[2] += lift * 4 * k * (1 - k)
	return at
end

return OpeningRules
