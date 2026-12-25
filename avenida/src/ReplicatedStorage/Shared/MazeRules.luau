--[[
	MazeRules: as contas do Jardim da Madame, o labirinto de cerca viva do Bairro Nobre onde se despista a polícia. O desenho é a GRADE do
	builder/labirinto.py, que chega nos atributos do modelo Workspace.Map.Labirinto; o servidor (Game/Maze) decide, a tela (MazeFX) só mostra. Sem serviços
	do Roblox: o Lune testa (maze_spec).

	Tudo no frame do labirinto (o da peça Centro): u = o X dela, w = o Z dela, com a frente (a rua) em +w. As celas vão da fila 0 (a da frente) à N - 1 e,
	em volta delas, há um anel de celas de fora: o mesmo caminho serve para entrar, para sair e para dar a volta por fora.
	A cerca falsa (~ e !) é cerca para o policial em tudo: não anda, não vê e não bate através dela. Mas ela só despista quem passa: parado no meio
	das folhas, a pessoa é vista e pode apanhar (ninguém fica escondido para sempre lá dentro).

	  Read(grade, pitch, thick, statue?) -> Maze?    lê a grade ("linha/linha/..."); statue = o lado da estátua do meio, que também tapa; nil = não é um labirinto
	  Cell(maze, u, w) -> number                     a cela do ponto (longe, a do anel mais perto)
	  Inside(maze, u, w) -> boolean                  entre as cercas de fora
	  Center(maze, cell) -> (number, number)         o meio da cela
	  Blocked(maze, u1, w1, u2, w2, pad?) -> boolean tem cerca na reta entre os dois pontos? pad = a folga de um corpo
	  Sees(maze, u1, w1, u2, w2) -> boolean          quem está no primeiro ponto enxerga o segundo? (a cerca falsa em que um deles está não tapa)
	  Route(maze, from, to) -> { number }            as celas do caminho mais curto, com as duas pontas
	  Way(maze, u1, w1, u2, w2, body) -> (number, number)   para onde andar agora para chegar lá sem bater na cerca
	  Wander(maze, cell, came?, left) -> number      a próxima cela de quem anda em voltas, com a mão na cerca
	  Hunt(maze, s?, id, me, prey, now, cfg) -> (Hunt?, Order?)   um passo de quem persegue: Order nil = está vendo a pessoa (ou o labirinto não tem nada
	                                                 com isso); senão, para onde ir sem saber onde ela está, quando sai o "?" e quando desiste
	  Hides(screens, u, w, y, eyeU, eyeW, eyeY) -> { number }   as peças da lista que ficam entre a câmera (eye) e a pessoa: tapam a tela dela
]]

local MazeRules = {}

-- um trecho reto de cerca; False = a que a pessoa atravessa
export type Wall = { U0: number, U1: number, W0: number, W1: number, False: boolean }
export type Maze = { N: number, Side: number, Pitch: number, Thick: number, Half: number, Open: { { number } }, Walls: { Wall }, Exits: { number } }
export type Point = { U: number, W: number }
-- uma peça alta: a caixa dela no chão e de que altura até que altura ela tapa
export type Screen = { U0: number, U1: number, W0: number, W1: number, Low: number, Top: number }
export type Hunt = { Id: number, U: number, W: number, Last: number, Cell: number?, Came: number?, Next: number?, Look: number, Ask: number }
export type Order = { Goal: Point?, Slow: boolean?, Ask: boolean?, Quit: boolean? }

local HEDGE = { ["-"] = true, ["|"] = true }
local FALSE = { ["~"] = true, ["!"] = true }
local ARCH = "A"
local NEAR = 2.5 -- (studs) perto assim de onde viu a pessoa, chegou (o policial para a 2 studs do lugar para onde vai)
local TURN = 4 -- (studs) andando em voltas, perto assim do meio da cela já escolhe a próxima: não para em cada uma
local POST = 0.2 -- o pilar da ponta passa um pouco da grossura da cerca

---------------------------------------------------------------------
-- A grade
---------------------------------------------------------------------

function MazeRules.Read(grade: string, pitch: number, thick: number, statue: number?): Maze?
	local lines = string.split(grade, "/")
	local n = (#lines - 1) / 2
	if n < 1 or n % 1 ~= 0 then
		return nil
	end
	for _, line in lines do
		if #line ~= #lines then
			return nil
		end
	end
	local function at(row: number, col: number): string -- a letra da linha e da coluna da grade, de 0 a 2N
		return string.sub(lines[row + 1], col + 1, col + 1)
	end
	local side, half = n + 2, n * pitch / 2
	local open: { { number } } = table.create(side * side)
	for _ = 1, side * side do
		table.insert(open, {})
	end
	local function cell(row: number, col: number): number
		return (row + 1) * side + col + 2
	end
	local exits = {}
	local function join(a: number, b: number, letter: string, inside: number)
		if HEDGE[letter] or FALSE[letter] then
			return
		end
		table.insert(open[a], b)
		table.insert(open[b], a)
		if letter == ARCH then
			table.insert(exits, inside)
		end
	end
	for row = -1, n do
		for col = -1, n do
			local here = cell(row, col)
			if col < n then
				local free = row == -1 or row == n
				join(here, here + 1, if free then " " else at(2 * row + 1, 2 * col + 2), if col == -1 then here + 1 else here)
			end
			if row < n then
				local free = col == -1 or col == n
				join(here, here + side, if free then " " else at(2 * row + 2, 2 * col + 1), if row == -1 then here + side else here)
			end
		end
	end

	local walls: { Wall } = {}
	local reach = thick / 2 + POST
	for _, flat in { true, false } do
		for i = 0, n do
			for _, letters in { HEDGE, FALSE } do
				local from = 0
				while from < n do
					local to = from
					while to < n and letters[if flat then at(2 * i, 2 * to + 1) else at(2 * to + 1, 2 * i)] do
						to += 1
					end
					if to > from then
						local a, b = from * pitch - half - reach, to * pitch - half + reach
						local line = i * pitch - half
						if flat then
							table.insert(walls, { U0 = a, U1 = b, W0 = -line - thick / 2, W1 = -line + thick / 2, False = letters == FALSE })
						else
							table.insert(walls, { U0 = line - thick / 2, U1 = line + thick / 2, W0 = -b, W1 = -a, False = letters == FALSE })
						end
					end
					from = math.max(to, from + 1)
				end
			end
		end
	end
	if statue then
		table.insert(walls, { U0 = -statue / 2, U1 = statue / 2, W0 = -statue / 2, W1 = statue / 2, False = false })
	end
	return { N = n, Side = side, Pitch = pitch, Thick = thick, Half = half, Open = open, Walls = walls, Exits = exits }
end

function MazeRules.Cell(maze: Maze, u: number, w: number): number
	local row = math.clamp(math.floor((maze.Half - w) / maze.Pitch), -1, maze.N)
	local col = math.clamp(math.floor((u + maze.Half) / maze.Pitch), -1, maze.N)
	return (row + 1) * maze.Side + col + 2
end

local function rowCol(maze: Maze, cell: number): (number, number)
	return (cell - 1) // maze.Side - 1, (cell - 1) % maze.Side - 1
end

local function within(maze: Maze, cell: number): boolean
	local row, col = rowCol(maze, cell)
	return row >= 0 and row < maze.N and col >= 0 and col < maze.N
end

function MazeRules.Inside(maze: Maze, u: number, w: number): boolean
	return math.abs(u) <= maze.Half and math.abs(w) <= maze.Half
end

function MazeRules.Center(maze: Maze, cell: number): (number, number)
	local row, col = rowCol(maze, cell)
	return (col + 0.5) * maze.Pitch - maze.Half, maze.Half - (row + 0.5) * maze.Pitch
end

---------------------------------------------------------------------
-- A vista e o caminho
---------------------------------------------------------------------

-- a parte (0 a 1) da reta em que ela entra e sai da caixa; nil = não encosta
local function cross(u1: number, w1: number, u2: number, w2: number, wall: Wall, pad: number): (number?, number?)
	if math.max(u1, u2) < wall.U0 - pad or math.min(u1, u2) > wall.U1 + pad or math.max(w1, w2) < wall.W0 - pad or math.min(w1, w2) > wall.W1 + pad then
		return nil, nil -- quase sempre está longe
	end
	local a, b = 0, 1
	for _, axis in { { u1, u2 - u1, wall.U0 - pad, wall.U1 + pad }, { w1, w2 - w1, wall.W0 - pad, wall.W1 + pad } } do
		local from, delta, low, high = axis[1], axis[2], axis[3], axis[4]
		if math.abs(delta) < 1e-9 then
			if from < low or from > high then
				return nil, nil
			end
		else
			local s, t = (low - from) / delta, (high - from) / delta
			if s > t then
				s, t = t, s
			end
			a, b = math.max(a, s), math.min(b, t)
			if a > b then
				return nil, nil
			end
		end
	end
	return a, b
end

local function holds(wall: Wall, u: number, w: number): boolean
	return u >= wall.U0 and u <= wall.U1 and w >= wall.W0 and w <= wall.W1
end

-- a reta passa longe do labirinto inteiro?
local function away(maze: Maze, u1: number, w1: number, u2: number, w2: number, pad: number): boolean
	local far = maze.Half + maze.Thick + pad
	return math.min(u1, u2) > far or math.max(u1, u2) < -far or math.min(w1, w2) > far or math.max(w1, w2) < -far
end

function MazeRules.Blocked(maze: Maze, u1: number, w1: number, u2: number, w2: number, pad: number?): boolean
	local room = pad or 0
	if away(maze, u1, w1, u2, w2, room) then
		return false
	end
	for _, wall in maze.Walls do
		if cross(u1, w1, u2, w2, wall, room) then
			return true
		end
	end
	return false
end

function MazeRules.Sees(maze: Maze, u1: number, w1: number, u2: number, w2: number): boolean
	if away(maze, u1, w1, u2, w2, 0) then
		return true
	end
	for _, wall in maze.Walls do
		if cross(u1, w1, u2, w2, wall, 0) and not (wall.False and (holds(wall, u1, w1) or holds(wall, u2, w2))) then
			return false
		end
	end
	return true
end

function MazeRules.Route(maze: Maze, from: number, to: number): { number }
	local before = { [from] = from }
	local queue, head = { from }, 1
	while before[to] == nil and queue[head] do
		local cell = queue[head]
		head += 1
		for _, other in maze.Open[cell] do
			if before[other] == nil then
				before[other] = cell
				table.insert(queue, other)
			end
		end
	end
	if before[to] == nil then
		return { from }
	end
	local back = { to }
	while back[#back] ~= from do
		table.insert(back, before[back[#back]])
	end
	local path = {}
	for i = #back, 1, -1 do
		table.insert(path, back[i])
	end
	return path
end

-- a pessoa no meio da cerca falsa: o ponto do lado de cá dela, de quem está em (u1, w1). O policial chega nas folhas e não passa
local function hither(maze: Maze, u1: number, w1: number, u: number, w: number, body: number): (number, number)
	for _, wall in maze.Walls do
		if wall.False and holds(wall, u, w) then
			if wall.U1 - wall.U0 > wall.W1 - wall.W0 then
				return u, if w1 > (wall.W0 + wall.W1) / 2 then wall.W1 + body + 0.05 else wall.W0 - body - 0.05
			end
			return if u1 > (wall.U0 + wall.U1) / 2 then wall.U1 + body + 0.05 else wall.U0 - body - 0.05, w
		end
	end
	return u, w
end

-- o ponto, um pouco para dentro da cela se está colado na cerca (é por onde o corpo passa)
local function clear(maze: Maze, u: number, w: number, body: number): (number, number)
	local cell = MazeRules.Cell(maze, u, w)
	if not within(maze, cell) then
		return u, w
	end
	local cu, cw = MazeRules.Center(maze, cell)
	local free = maze.Pitch / 2 - maze.Thick / 2 - body - 0.05
	return cu + math.clamp(u - cu, -free, free), cw + math.clamp(w - cw, -free, free)
end

function MazeRules.Way(maze: Maze, u1: number, w1: number, goalU: number, goalW: number, body: number): (number, number)
	if away(maze, u1, w1, goalU, goalW, body) then
		return goalU, goalW
	end
	local function free(u: number, w: number): boolean
		return not MazeRules.Blocked(maze, u1, w1, u, w, body)
	end
	local u2, w2 = hither(maze, u1, w1, goalU, goalW, body)
	if free(u2, w2) then
		return u2, w2
	end
	local from, to = MazeRules.Cell(maze, u1, w1), MazeRules.Cell(maze, u2, w2)
	local c, d = clear(maze, u2, w2, body)
	if free(c, d) then
		return c, d
	end
	local path = MazeRules.Route(maze, from, to)
	for i = #path, 1, -1 do -- a cela mais adiante do caminho a que se chega em linha reta
		local u, w = MazeRules.Center(maze, path[i])
		if free(u, w) then
			return u, w
		end
	end
	-- encostado numa cerca: primeiro desencosta
	if within(maze, from) then
		return clear(maze, u1, w1, body)
	end
	return MazeRules.Center(maze, from)
end

function MazeRules.Wander(maze: Maze, cell: number, came: number?, left: boolean): number
	local inside = {}
	for _, other in maze.Open[cell] do
		if within(maze, other) then
			inside[other] = true
		end
	end
	if not within(maze, cell) then -- do lado de fora: entra, ou segue em volta até achar por onde
		for _, other in maze.Open[cell] do
			if inside[other] then
				return other
			end
		end
		for _, other in maze.Open[cell] do
			if other ~= came then
				return other
			end
		end
	end
	local go = if came then cell - came else maze.Side
	-- à direita de quem vai, em frente, à esquerda; voltar, só se não houver outra
	local turn = { [1] = maze.Side, [maze.Side] = -1, [-1] = -maze.Side, [-maze.Side] = 1 }
	local right = turn[go] or 1
	local sides = if left then { -right, go, right, -go } else { right, go, -right, -go }
	for _, step in sides do
		if inside[cell + step] then
			return cell + step
		end
	end
	return cell
end

---------------------------------------------------------------------
-- A perseguição lá dentro
---------------------------------------------------------------------

local function dist(a: Point, u: number, w: number): number
	return math.sqrt((a.U - u) ^ 2 + (a.W - w) ^ 2)
end

-- cfg = { GiveUp (s sem ver a pessoa), Look (s parado, olhando para os lados), Ask (s entre dois "?"), Body (a folga do corpo), Left (com que mão ele
-- segue a cerca) }
function MazeRules.Hunt(maze: Maze, s: Hunt?, id: number, me: Point, prey: Point, now: number, cfg: any): (Hunt?, Order?)
	local fresh: Hunt = { Id = id, U = prey.U, W = prey.W, Last = now, Look = 0, Ask = 0 }
	if MazeRules.Sees(maze, me.U, me.W, prey.U, prey.W) then
		local near = MazeRules.Inside(maze, me.U, me.W) or MazeRules.Inside(maze, prey.U, prey.W)
		return if near then fresh else nil, nil
	end
	local h: Hunt = if s and s.Id == id then s else fresh
	if now - h.Last >= cfg.GiveUp then
		return nil, { Quit = true }
	end
	-- 1) corre até onde a viu pela última vez
	if h.Cell == nil then
		local u, w = hither(maze, me.U, me.W, h.U, h.W, cfg.Body)
		u, w = clear(maze, u, w, cfg.Body)
		if dist(me, u, w) > NEAR then
			return h, { Goal = { U = u, W = w } }
		end
		h.Cell = MazeRules.Cell(maze, me.U, me.W)
		h.Look = now + cfg.Look
	end
	local ask = now >= h.Ask
	if ask then
		h.Ask = now + cfg.Ask
	end
	-- 2) para e olha para os lados
	if now < h.Look then
		return h, { Ask = ask }
	end
	-- 3) e anda em voltas
	local target = h.Next
	if target == nil then
		target = MazeRules.Wander(maze, h.Cell :: number, h.Came, cfg.Left)
	else
		local u, w = MazeRules.Center(maze, target)
		if dist(me, u, w) <= TURN then
			h.Came, h.Cell = h.Cell, target
			target = MazeRules.Wander(maze, target, h.Came, cfg.Left)
		end
	end
	h.Next = target
	local u, w = MazeRules.Center(maze, target :: number)
	return h, { Goal = { U = u, W = w }, Slow = true, Ask = ask }
end

---------------------------------------------------------------------
-- A câmera
---------------------------------------------------------------------

function MazeRules.Hides(screens: { Screen }, u: number, w: number, y: number, eyeU: number, eyeW: number, eyeY: number): { number }
	local list = {}
	for i, screen in screens do
		local a, b = cross(u, w, eyeU, eyeW, screen :: any, 0)
		if a and b then
			local from, to = y + (eyeY - y) * a, y + (eyeY - y) * b
			if math.min(from, to) < screen.Top and math.max(from, to) > screen.Low then
				table.insert(list, i)
			end
		end
	end
	return list
end

return MazeRules
