--[[
	WorldLifeRules: as contas puras da Vida no mapa (StarterPlayerScripts/WorldLife, Task 21), sem Roblox (o Lune testa).
	  • List(text)                         -> { string }  "tela_1,tela_3" (o atributo Screens) vira a lista, sem espaços
	  • LabelValue(text)                   -> rótulo?, número?  "Holo:0.6" (os atributos Hover e Spin)
	  • ScreenIndex(t, count, every, off)  -> a imagem da vez (1 a count; 0 sem imagem): troca a cada `every` s
	  • Hover(t, amp, period, phase)       -> quanto o holograma está acima do meio (studs, de -amp a amp)
	  • SpinAngle(t, rpm)                  -> o giro (radianos) depois de t s no rpm
	  • SkyYaw(t, phaseDeg, swingDeg, period) -> o giro do holofote em volta do Y (radianos): vai e volta swing de cada lado
	  • SkyDir(yaw, tiltDeg)               -> x, y, z: o feixe tilt graus da vertical, para -Z girado yaw em volta do Y
	  • Night(clock)                       -> 0 de dia, 1 de noite (o ClockTime do Lighting), aos poucos no fim de tarde e
	                                          no amanhecer
	  • PortalOffset(t, speed, tile)       -> o deslocamento (0 até tile, studs) dos brilhos da cortina do portal depois de t s
	  • PortalAlpha(t, base, amp, period, phase) -> a Transparency do portal (0 a 1): pulsa amp em volta de base
	  • Near(dx, dy, dz, range)            -> se está a até range da câmera
	  • RouteLength(points), Route(points, dist) -> o laço fechado dos carros voadores ({ {x, y, z}, ... }): o tamanho (pelas
	                                          retas) e o ponto na distância dist (x, y, z) com a direção (tx, ty, tz), por uma
	                                          curva (Catmull-Rom) que passa em cada ponto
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

function WorldLifeRules.PortalOffset(t: number, speed: number, tile: number): number
	return (t * speed) % math.max(tile, 1e-3)
end

function WorldLifeRules.PortalAlpha(t: number, base: number, amp: number, period: number, phase: number): number
	return math.clamp(base + amp * math.sin(2 * math.pi * t / math.max(period, 1e-3) + phase), 0, 1)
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

return WorldLifeRules
