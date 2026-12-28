--[[
	TreadmillMenu (ModuleScript em ReplicatedStorage > Shared): o quadro dos jogos, do lado da esteira: seis botões em relevo, cada um a coisa de um dos
	mini-jogos (o cone, a coxinha, o raio, o cofre, a chinela, a sacola), com a medalha embaixo. Puro (testado no Lune): onde ele fica, onde cada botão
	cai na tela e como ele se mexe. Quem desenha e ouve o clique é o TreadmillPicker; quem joga, o TreadmillGames; quem manda, o servidor.
	A placa: a origem é o meio da frente dela, a frente olha para o -Z (a direita de quem vê é o -X), como os modelos do Blender.
	  Menu.Kinds                               os seis, na ordem dos botões (1 a 3 em cima, 4 a 6 embaixo)
	  Menu.Stand() -> Place                    o lugar de quem passa: na grama do lado do palco, virado para o portão e para quem corre
	  Menu.Beside(tela) -> Place               o do dono, com a câmera de sempre atrás de quem corre: ele acha o retângulo que sobra na tela entre os botões
	                                           (o MENU e a LOJA) e o corredor, do lado deles ou em cima deles, onde o dedo ficar maior, e empurra o quadro
	                                           para o fundo até ele pousar na grama do lado do palco
	  Menu.Above(tela) -> Place                com o celular em pé: no alto, em cima da cabeça de quem corre
	  Menu.Place(tela, correndo) -> Place      o que vale agora. tela = a do HudLayout (Hud.Screen())
	      Place = { X, Y, Z, Yaw, Tilt, K, High }: o meio da placa no frame da esteira, o giro (graus), a escala
	  Menu.Pole(lugar) -> (x, z)               onde está o poste, atrás do meio da placa
	  Menu.Turned(lugar, giro) -> Place        a placa girada em volta do poste (a do dono olha para a câmera dele)
	  Menu.Tall(tela) -> boolean               com esta tela o quadro do dono sobe para o alto quando ele corre
	  Menu.Pixel(tela, lugar, direita, alto, frente) -> (x, y, fundo)   onde um ponto da placa cai na tela dele
	  Menu.Spot(n) -> (direita, alto)          o meio do botão n na placa, para quem olha
	  Menu.Cell(direita, alto) -> number?      que botão fica ali: cada um vale até a metade do caminho para o vizinho
	  Menu.Next(n, direita, alto) -> number    o controle: o botão do lado (na ponta, fica)
	  Menu.Pad(na lona, janela, escolhendo) -> 0, 1 ou 2   as teclas do controle que são do quadro: nenhuma, os lados, ou todas (com A e B). Com uma janela
	                                           aberta (ou um botão da tela selecionado), nenhuma
	  Menu.Dip(t) -> number                    quanto o botão está afundado t s depois do toque (1 = no fundo; passa um pouco da volta)
	  Menu.Shake(t), Menu.Wave(n, t)           o balanço do quadro de outra pessoa (-1 a 1) e o pulinho do convite (0 a 1)
	  Menu.Shift(u, lugar) -> number           quantos studs fora do lugar com `u` de presença (0 = sumido, embaixo da grama ou em cima da tela; 1 = no lugar)
	  Menu.Rows() -> { Row }                   a placa em blocos, enquanto o modelo não chega; Menu.Things = o que vai em cima de cada botão dela
]]

local Config = require(script.Parent.Config)
local HudLayout = require(script.Parent.HudLayout)
local TreadmillPlay = require(script.Parent.TreadmillPlay)

local Menu = {}

local M = Config.FX.TreadmillMenu
local KINDS = TreadmillPlay.Kinds
local ACROSS = 3 -- botões por fileira
Menu.Kinds = KINDS

export type Place = { X: number, Y: number, Z: number, Yaw: number, Tilt: number, K: number, High: boolean }
export type Row = { Part: string, Shape: string, Size: { number }, At: { number }, Color: { number } }

function Menu.Spot(n: number): (number, number)
	local column, row = (n - 1) % ACROSS, (n - 1) // ACROSS
	return (column - 1) * M.Cols, (0.5 - row) * M.Rows + M.Lift
end

function Menu.Cell(right: number, up: number): number?
	if math.abs(right) > M.W / 2 or math.abs(up) > M.H / 2 then
		return nil
	end
	local column = math.clamp(math.round(right / M.Cols), -1, 1) + 1
	return column + (if up > M.Lift then 0 else ACROSS) + 1
end

function Menu.Next(n: number, right: number, up: number): number
	local column, row = (n - 1) % ACROSS, (n - 1) // ACROSS
	column = math.clamp(column + right, 0, ACROSS - 1)
	row = math.clamp(row - up, 0, #KINDS // ACROSS - 1)
	return row * ACROSS + column + 1
end

function Menu.Pad(on: boolean, window: boolean, choosing: boolean): number
	if not on or window then
		return 0
	end
	return if choosing then 2 else 1
end

---------------------------------------------------------------------
-- o lugar
---------------------------------------------------------------------
local PITCH = math.rad(M.Eye.Pitch)
local COS, SIN = math.cos(PITCH), math.sin(PITCH)
local EYE = { X = M.Eye.X + M.Eye.Far * COS, Y = M.Eye.Y + M.Eye.Far * SIN } -- a câmera de sempre, atrás de quem corre (olha para o -X)

local function lens(screen: HudLayout.Screen): number -- px de 1 stud a 1 stud do olho
	return screen.H / 2 / math.tan(math.rad(M.Eye.Fov / 2))
end

-- o ponto que cai em (x, y) da tela, a `depth` do olho
local function through(screen: HudLayout.Screen, x: number, y: number, depth: number): (number, number, number)
	local f = lens(screen)
	local right, up = (x - screen.W / 2) / f * depth, (screen.H / 2 - y) / f * depth
	return EYE.X - depth * COS - up * SIN, EYE.Y - depth * SIN + up * COS, -right
end

function Menu.Pixel(screen: HudLayout.Screen, place: Place, right: number, up: number, front: number): (number, number, number)
	local tilt, yaw = math.rad(place.Tilt), math.rad(place.Yaw)
	local c, s = math.cos(yaw), math.sin(yaw)
	local ct, st = math.cos(tilt), math.sin(tilt)
	-- os três eixos da placa: a direita de quem vê (-X), o alto (+Y) e a frente (-Z)
	local a, b, d = right * place.K, up * place.K, front * place.K
	local x = place.X - a * c + b * s * st - d * s * ct
	local y = place.Y + b * ct + d * st
	local z = place.Z + a * s + b * c * st - d * c * ct
	local dx, dy = x - EYE.X, y - EYE.Y
	local depth = -dx * COS - dy * SIN
	local f = lens(screen)
	return screen.W / 2 - z * f / depth, screen.H / 2 - (dy * COS - dx * SIN) * f / depth, depth
end

function Menu.Tall(screen: HudLayout.Screen): boolean
	return screen.H > screen.W
end

function Menu.Stand(): Place
	local S = M.Stand
	return { X = S.X, Y = S.Y, Z = S.Z, Yaw = S.Yaw, Tilt = M.Tilt, K = S.K, High = false }
end

local FOOT = M.H / 2 + M.Frame -- do meio da placa ao pé da moldura
local TOP = M.Rows / 2 + M.Lift + M.R -- e ao alto dos botões de cima

local function wanted(screen: HudLayout.Screen): number -- os px por stud que o dedo (ou o mouse) quer
	return math.clamp((if screen.Touch then M.Want.Touch else M.Want.Mouse) * screen.H, M.Px[1], if screen.Touch then M.Px[2] else M.Px[3]) / (2 * M.R)
end

-- um retângulo que sobra na tela, de `edge` até o guardião da esteira e da barra do Roblox até `floor`: os px por stud da maior placa que cabe ali (até o
-- que o dedo quer), e a beirada esquerda dela
local function fit(screen: HudLayout.Screen, edge: number, floor: number): (number, number)
	local f, want = lens(screen), wanted(screen)
	-- o botão sai da placa para a câmera, e na beirada da tela isso o empurra para fora
	local left = edge + M.Gap + (M.Frame + M.Front / f * (screen.W / 2 - edge)) * want
	local s = math.min(want, (screen.W / 2 - M.Inner * f / M.Deep - left) / M.W)
	-- na faixa de cima, a do Roblox, entram a moldura e as orelhas; botão, não
	return math.min(s, (floor - screen.Inset - 1) / (FOOT + TOP + M.Front / f * (screen.H / 2 - screen.Inset))), left
end

function Menu.Beside(screen: HudLayout.Screen): Place
	local at, f = HudLayout.Of(screen), lens(screen)
	-- do lado dos dois botões da tela, o MENU e a LOJA, até o dinheiro; se ali o dedo fica apertado entre eles e o guardião, em cima deles, desde a beirada
	local floor = at.Stats.Y - M.Gap
	local s, left = fit(screen, at.Row.X + at.Row.W, floor)
	if s < wanted(screen) then
		local over, start = fit(screen, 0, at.Row.Y - M.Gap)
		if over > s * 0.95 then
			s, left, floor = over, start, at.Row.Y - M.Gap
		end
	end
	-- do olho para o fundo, até o poste sair do palco e a placa de perto da esteira
	local depth = math.max(M.Least * f / s, M.Inner * f / math.max(1, screen.W / 2 - left - M.W * s))
	while true do
		local k = s * depth / f
		-- a altura: o pé da placa a Foot studs do chão; se os botões de baixo da tela não deixam, mais alto
		local rise = (M.Foot + M.H / 2 * k * COS - EYE.Y + depth * SIN) / COS
		local y = math.min(floor - FOOT * s, screen.H / 2 - rise * f / depth)
		local x = math.max(left + M.W / 2 * s, screen.W / 2 - M.Side * f / depth) -- na tela muito larga, perto da esteira e não na beirada
		local px, py, pz = through(screen, x, y, depth)
		if math.sqrt((px - M.Back * k - M.Middle) ^ 2 + pz ^ 2) >= M.Ring or depth > M.Deep * 3 then
			return { X = px, Y = py, Z = pz, Yaw = -90, Tilt = M.Tilt, K = k, High = false }
		end
		depth += 0.05
	end
end

function Menu.Above(screen: HudLayout.Screen): Place
	local at, f, H = HudLayout.Of(screen), lens(screen), M.High
	local roof = at.CenterTop -- os recados do alto da tela; só as orelhas passam
	-- o alto da cabeça de quem corre, na tela
	local dx, dy = M.Eye.X - EYE.X, H.Head - EYE.Y
	local head = screen.H / 2 - (dy * COS - dx * SIN) * f / (-dx * COS - dy * SIN) - M.Gap
	local s = math.clamp(M.Want.Tall * screen.H, M.Px[1], M.Px[3]) / (2 * M.R)
	s = math.min(s, screen.W * H.Wide / M.W, (head - roof) / M.H)
	local y = head - M.H / 2 * s -- rente à cabeça: por cima da placa sobra o olho do guardião
	local depth = (EYE.X - H.X) / (COS + (screen.H / 2 - y) / f * SIN)
	local px, py, pz = through(screen, screen.W / 2, y, depth)
	return { X = px, Y = py, Z = pz, Yaw = -90, Tilt = M.Tilt, K = s * depth / f, High = true }
end

function Menu.Place(screen: HudLayout.Screen, running: boolean): Place
	if Menu.Tall(screen) then
		return if running then Menu.Above(screen) else Menu.Stand()
	end
	return Menu.Beside(screen)
end

-- o poste em volta do qual a placa gira: onde ele está (x, z), e o meio da placa com ela virada para `yaw`
function Menu.Pole(place: Place): (number, number)
	local a, b = math.rad(place.Yaw), M.Back * place.K
	return place.X + b * math.sin(a), place.Z + b * math.cos(a)
end

function Menu.Turned(place: Place, yaw: number): Place
	local x, z = Menu.Pole(place)
	local a, b = math.rad(yaw), M.Back * place.K
	local turned = table.clone(place)
	turned.X, turned.Z, turned.Yaw = x - b * math.sin(a), z - b * math.cos(a), yaw
	return turned
end

---------------------------------------------------------------------
-- como ele se mexe
---------------------------------------------------------------------
local function smooth(u: number): number
	u = math.clamp(u, 0, 1)
	return u * u * (3 - 2 * u)
end

function Menu.Dip(t: number): number
	local D = M.Press
	if t <= 0 or t >= D.Down + D.Hold + D.Back then
		return 0
	elseif t < D.Down then
		return smooth(t / D.Down)
	elseif t < D.Down + D.Hold then
		return 1
	end
	local u = (t - D.Down - D.Hold) / D.Back
	return (1 - smooth(u / 0.6)) - D.Over * math.sin(math.pi * math.clamp((u - 0.45) / 0.55, 0, 1))
end

function Menu.Shake(t: number): number
	local D = M.Deny
	if t <= 0 or t >= D.Time then
		return 0
	end
	local u = t / D.Time
	return math.sin(u * D.Turns * 2 * math.pi) * (1 - u)
end

function Menu.Wave(n: number, t: number): number
	local W = M.Wave
	local u = (t - (n - 1) * W.Each) / W.Time
	return if u > 0 and u < 1 then math.sin(math.pi * u) else 0
end

function Menu.Shift(u: number, place: Place): number
	if place.High then
		return (1 - smooth(u)) * M.Hoist
	end
	local whole = place.Y + (M.H / 2 + M.Ears) * place.K - M.Ground + 0.3 -- até a ponta da orelha entrar na grama
	return -((1 - smooth(u)) - 0.04 * math.sin(math.pi * math.clamp((u - 0.7) / 0.3, 0, 1))) * whole
end

---------------------------------------------------------------------
-- a placa em blocos
---------------------------------------------------------------------
-- o que vai em cima de cada botão enquanto o modelo não chega: a coisa do TreadmillToys, a escala, e onde (direita, alto, frente) e como ela fica virada
-- (graus: tomba, gira, roda), no frame do botão
Menu.Things = {
	Hop = { Thing = "Cone", K = 0.62, At = { 0, -0.5, 0.35 }, Turn = { 12, 0, 0 } },
	Catch = { Thing = "Coxinha", K = 0.72, At = { 0, -0.55, 0.35 }, Turn = { 12, 0, 0 } },
	Laser = { Thing = "JogoRaio", K = 0.95, At = { 0, 0, 0.35 }, Turn = { 0, 0, 0 } },
	Safe = { Thing = "JogoPorta", K = 0.21, At = { 0, 0, 0.3 }, Turn = { 0, 0, 0 } },
	Slap = { Thing = "Chinelo", K = 0.4, At = { 0, 0, 0.3 }, Turn = { -90, 0, 24 } },
	Stack = { Thing = "JogoSacola", K = 0.36, At = { 0, -0.34, 0.35 }, Turn = { 0, 0, 0 } },
}

-- Os nomes são os do modelo: Quadro, Moldura, Claro (os olhos), Aro e AroMedalha (os dois moldes do aro, no lugar do botão 1), Coroa. O que acaba em Lado
-- só aparece no quadro do lado da esteira; em Alta, só no de cima da cabeça
function Menu.Rows(): { Row }
	local C, rows = M.Colors, {} :: { Row }
	local function add(part: string, shape: string, size: { number }, at: { number }, color: { number })
		table.insert(rows, { Part = part, Shape = shape, Size = size, At = { at[1], at[2], at[3], at[4] or 0, at[5] or 0, at[6] or 0 }, Color = color })
	end
	-- em pé, com a placa deitada para trás: um ponto a (y, z) do meio dela, medido no prumo
	local t = math.rad(M.Tilt)
	local function plumb(y: number, z: number): (number, number)
		return y * math.cos(t) + z * math.sin(t), -y * math.sin(t) + z * math.cos(t)
	end
	local w, h, r = M.W, M.H, M.R
	add("Quadro", "Block", { w, h, 0.34 }, { 0, 0, 0.17 }, C.Board)
	add("Moldura", "Block", { w + 0.36, h + 0.36, 0.3 }, { 0, 0, 0.3 }, C.Rim)
	for _, x in { -1, 1 } do
		add("Moldura", "Cylinder", { 0.3, 1.5, 1.5 }, { x * (w / 2 - 0.9), h / 2 + 0.1, 0.36, 0, 90, 0 }, C.Rim) -- as orelhas
		add("Claro", "Cylinder", { 0.12, 0.42, 0.42 }, { x * 0.62, h / 2 - 0.02, -0.06, 0, 90, 0 }, C.Light) -- os olhos, na beirada de cima
	end
	local y, z = plumb(0.6 - M.Pole / 2, M.Back)
	add("PosteLado", "Cylinder", { M.Pole + 1.2, 0.5, 0.5 }, { 0, y, z, -M.Tilt, 0, 90 }, C.Rim)
	local far = M.High.Mast -- o mastro fica fora da tela, do lado esquerdo de quem corre
	y, z = plumb(0, 0.6)
	add("BracoAlta", "Cylinder", { far, 0.4, 0.4 }, { far / 2, y, z }, C.Rim)
	y, z = plumb(-8, 0.6)
	add("BracoAlta", "Cylinder", { 16.4, 0.5, 0.5 }, { far, y, z, -M.Tilt, 0, 90 }, C.Rim)
	local right, up = Menu.Spot(1)
	for _, part in { "Aro", "AroMedalha" } do
		add(part, "Cylinder", { 0.26, 2 * r, 2 * r }, { -right, up, -0.13, 0, 90, 0 }, C.Ring)
	end
	add("AroMedalha", "Cylinder", { 0.36, 0.62, 0.62 }, { -right, up - M.Medal, -0.18, 0, 90, 0 }, C.Ring)
	for i = -1, 1 do
		add("Coroa", "Block", { 0.5, 0.5, 0.24 }, { i * 0.55, h / 2 + 0.75 + (if i == 0 then 0.12 else 0), 0.2, 0, 0, 45 }, C.Rim)
	end
	add("Coroa", "Block", { 1.7, 0.36, 0.3 }, { 0, h / 2 + 0.5, 0.2 }, C.Rim)
	return rows
end

return Menu
