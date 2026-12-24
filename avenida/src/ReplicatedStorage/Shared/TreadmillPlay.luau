--[[
	TreadmillPlay (ModuleScript em ReplicatedStorage > Shared)
	Os mini-jogos da esteira: as regras puras (números no Config.TreadmillPlay e, o desenho, no Config.FX.TreadmillPlay). Sem serviços do Roblox:
	testadas no Lune (tests/treadmill_play_spec). O servidor sorteia a semente e publica { Id, Kind, Seed, Start } no modelo da esteira; a tela de
	quem corre, a de quem olha e o juiz montam o MESMO jogo com ela e julgam com a MESMA conta. Todo tempo aqui é em segundos desde o começo (Start).
	  "Hop"   PULA!: cone, chinelo gigante, casca de banana e o caramelo dormindo vêm pela lona; vale quem toca na hora
	  "Catch" PEGA!: notas, coxinhas e filas de moedas em três faixas (-1, 0, 1), e o boleto para desviar

	  Play.Make(kind, seed): Game             o jogo inteiro: Items = { { At, Thing, Lane, Bad } } na ordem, Good = quantos valem, Last, Length
	  Play.Encode(id, kind, seed, start): string     o atributo Game do modelo
	  Play.Decode(text): Call?
	  Play.Count(t): number?                  3, 2, 1 (ou nada)
	  Play.Accept(game, presses, t, value): boolean  um toque: se vale, entra em presses ({ { T, V } }); V = 0 no PULA!, a faixa nova no PEGA!
	  Play.LaneAt(presses, t): number         a faixa em que ele está
	  Play.JudgeAt(game, item): number        quando dá para julgar
	  Play.Judge(game, item, presses): string "Hit" (acertou), "Miss" (tropeçou ou deixou passar) ou "Clear" (desviou do boleto)
	  Play.Worth(game): (number, number)      quanto vale cada acerto e o "PERFEITO!", em segundos de corrida
	  Play.NextAt(now, last, roll): number    quando pode vir o próximo (last = o começo do último; roll de 0 a 1)
	  Play.Kind(n): string                    o jogo de número n (0, 1, 2...): um de cada vez
	  Play.Way(t, item, runX): Way            onde a coisa está: X (o -X é o painel), Y (acima da lona), S (0 saindo, 1 no pé dele), Landed (quantas quicadas)
	  Play.Zone(game): (number, number)       o começo e o fim da faixa de pedestre em x: enquanto a coisa está nela, o toque vale
	  Play.Pull(offset): number               a força (studs/s) com que a lona leva ele de volta, a offset do lugar
	  Play.View(kind, far, side, aspect, ledge): View?   de onde a câmera olha: Yaw e Pitch em graus, contando de trás dele (side = 1 ou -1: de que lado),
	                                          a lente Fov, a distância Far e o centro da tela X, Y (acima da lona). aspect = largura / altura; ledge = onde
	                                          começa o que mora embaixo na tela (0 a 1: a barra e, no celular, o dinheiro): a faixa e os pés ficam em cima
	                                          disso. Aside = a cabeça dele chega no 3, 2, 1: o número vai para o lado da palavra. nil = fica como está
	  Play.Height(view, x, y, z): (number, number)   a altura na tela (0 = em cima, 1 = embaixo) de um ponto da lona nessa câmera, e a distância até ele
	  Play.InTheWay(kind, aspect, side, x, z): boolean   quem está nesse ponto, no frame da esteira, tapa o jogo de quem joga?
	  Play.Spot(kind, aspect): lugar          qual dos lugares do Config.FX.TreadmillPlay.Camera é o desse jogo nessa tela (em pé, os dois são do alto)
	  Play.Fit(width, depth, fov, aspect, under, word): (number, number, number)   as letras de balão (width studs de largura, a depth studs da câmera)
	                                          na tela de agora: quanto elas encolhem para caber de lado a lado, quanto acima do centro fica o pé delas e
	                                          quanto para a direita. O número: under = quanto embaixo da palavra; ou do lado dela, com word = a largura dela
]]

local Config = require(script.Parent.Config)
local Rng = require(script.Parent.Rng)

local Play = {}

local P = Config.TreadmillPlay
local V = Config.FX.TreadmillPlay
local KINDS = { "Hop", "Catch" }

export type Item = { At: number, Thing: string, Lane: number, Bad: boolean }
export type Game = { Kind: string, Seed: number, Items: { Item }, Good: number, Last: number, Length: number, RunX: number }
export type Press = { T: number, V: number }
export type Call = { Id: number, Kind: string, Seed: number, Start: number }
export type Way = { X: number, Y: number, S: number, Landed: number }
export type View = { Yaw: number, Pitch: number, Fov: number, Far: number, X: number, Y: number, Aside: boolean }

local function finite(x: any): boolean
	return type(x) == "number" and x == x and math.abs(x) < math.huge
end

-- PULA!: começa num cone, um caramelo por jogo (nunca o primeiro), nenhuma coisa igual à de antes
local function hop(rng: any): { Item }
	local H = P.Hop
	local list: { Item } = {}
	local dog = rng:NextInt(3, H.Count)
	local at, before = P.Beat * 3 + P.Ready, ""
	for n = 1, H.Count do
		local thing = H.Things[1]
		if n == dog then
			thing = "Caramelo"
		elseif n > 1 then
			local bag = {}
			for _, t in H.Things do
				if t ~= before and t ~= "Caramelo" then
					table.insert(bag, t)
				end
			end
			thing = rng:Pick(bag)
		end
		table.insert(list, { At = at, Thing = thing, Lane = 0, Bad = false })
		before = thing
		at += rng:Pick(H.Gaps)
	end
	return list
end

-- PEGA!: cada leva na faixa do lado (ou na mesma); o boleto vem na faixa em que ele estava, junto com a leva da faixa nova
local function catch(rng: any): { Item }
	local K = P.Catch
	local list: { Item } = {}
	local rows = {}
	for n = 1, K.Rows do
		rows[n] = if n <= K.Lines then "Moeda" elseif n % 2 == 0 then "Nota" else "Coxinha"
	end
	rng:Shuffle(rows)
	local bills = {}
	for n = 2, K.Rows do
		table.insert(bills, n)
	end
	rng:Shuffle(bills)
	local billed = {}
	for n = 1, K.Bills do
		billed[bills[n]] = true
	end
	-- a primeira já vem de um lado, e do meio ele sempre tem de sair: ficar parado pega pouca coisa
	local at, lane = P.Beat * 3 + P.Ready, if rng:Chance(0.5) then 1 else -1
	for n, thing in rows do
		if n > 1 then
			local old = lane
			if old == 0 then
				lane = if rng:Chance(0.5) then 1 else -1
			elseif billed[n] or rng:Chance(0.5) then
				lane = 0
			end
			if billed[n] then
				table.insert(list, { At = at, Thing = "Boleto", Lane = old, Bad = true })
			end
		end
		for k = 1, if thing == "Moeda" then K.Line else 1 do
			table.insert(list, { At = at + (k - 1) * K.LineGap, Thing = thing, Lane = lane, Bad = false })
		end
		at += K.Gap + (if thing == "Moeda" then (K.Line - 1) * K.LineGap else 0)
	end
	return list
end

function Play.Make(kind: string, seed: number): Game
	local rng = Rng.new(seed)
	local items = if kind == "Catch" then catch(rng) else hop(rng)
	local good, last = 0, 0
	for _, item in items do
		good += if item.Bad then 0 else 1
		last = math.max(last, item.At)
	end
	local name = if kind == "Catch" then "Catch" else "Hop"
	return { Kind = name, Seed = seed, Items = items, Good = good, Last = last, Length = last + P.Tail, RunX = V.RunX[name] }
end

function Play.Encode(id: number, kind: string, seed: number, start: number): string
	return string.format("%d;%s;%d;%.3f", id, kind, seed, start)
end

function Play.Decode(text: any): Call?
	if type(text) ~= "string" then
		return nil
	end
	local id, kind, seed, start = string.match(text, "^(%d+);(%a+);(%d+);(%d+%.?%d*)$")
	if not (id and table.find(KINDS, kind)) then
		return nil
	end
	return { Id = tonumber(id) :: number, Kind = kind, Seed = tonumber(seed) :: number, Start = tonumber(start) :: number }
end

function Play.Count(t: number): number?
	if t < 0 or t >= P.Beat * 3 then
		return nil
	end
	return 3 - math.floor(t / P.Beat)
end

function Play.LaneAt(presses: { Press }, t: number): number
	local lane = 0
	for _, press in presses do
		if press.T + P.Catch.Step <= t then
			lane = press.V
		end
	end
	return lane
end

function Play.Accept(game: Game, presses: { Press }, t: any, value: any): boolean
	if not (finite(t) and finite(value)) or t < 0 or t > game.Length or #presses >= P.Most then
		return false
	end
	local last = presses[#presses]
	if game.Kind == "Hop" then
		if value ~= 0 or (last and t - last.T < P.Hop.Cooldown - 1e-3) then
			return false
		end
	else
		local lane = if last then last.V else 0
		if math.abs(value) > 1 or math.abs(value - lane) ~= 1 or (last and t - last.T < P.Catch.Quick - 1e-3) then
			return false
		end
	end
	table.insert(presses, { T = t, V = value })
	return true
end

function Play.JudgeAt(game: Game, item: Item): number
	return if game.Kind == "Hop" then item.At + P.Hop.Late else item.At
end

function Play.Judge(game: Game, item: Item, presses: { Press }): string
	if game.Kind == "Hop" then
		for _, press in presses do
			if press.T >= item.At - P.Hop.Early and press.T <= item.At + P.Hop.Late then
				return "Hit"
			end
		end
		return "Miss"
	end
	local there = Play.LaneAt(presses, item.At) == item.Lane
	if item.Bad then
		return if there then "Miss" else "Clear"
	end
	return if there then "Hit" else "Miss"
end

function Play.Worth(game: Game): (number, number)
	return P.Hit / math.max(1, game.Good), P.Perfect
end

function Play.NextAt(now: number, last: number?, roll: number): number
	local first = now + P.First
	return if last then math.max(first, last + P.Every[1] + (P.Every[2] - P.Every[1]) * math.clamp(roll, 0, 1)) else first
end

function Play.Kind(n: number): string
	return KINDS[n % #KINDS + 1]
end

function Play.Way(t: number, item: Item, runX: number): Way
	local s = 1 + (t - item.At) / P.Fly
	local x = V.From + (runX - V.From) * s
	local y, landed = 0, 0
	local from = 0
	for n, hopped in V.Bounce do
		if s >= hopped[1] then
			landed = n
		elseif s >= from then
			local u = (s - from) / (hopped[1] - from)
			y = hopped[2] * 4 * u * (1 - u) + (if n == 1 then V.High * (1 - u) else 0)
		end
		from = hopped[1]
	end
	if s < 0 then
		y = V.High
	end
	return { X = x, Y = y, S = s, Landed = landed }
end

function Play.Zone(game: Game): (number, number)
	local pace = (game.RunX - V.From) / P.Fly
	if game.Kind ~= "Hop" then
		return game.RunX, game.RunX
	end
	return game.RunX - P.Hop.Early * pace, game.RunX + P.Hop.Late * pace
end

function Play.Pull(offset: number): number
	return math.clamp(-offset * V.Pull, -V.PullMax, V.PullMax)
end

function Play.Spot(kind: string, aspect: number): any
	return if kind == "Hop" and aspect >= 1 then V.Camera.Hop else V.Camera.Catch
end

function Play.Height(view: View, x: number, y: number, z: number): (number, number)
	local rp, ry = math.rad(-view.Pitch), math.rad(view.Yaw)
	local along, dy = (x - view.X) * math.cos(ry) + z * math.sin(ry), y - view.Y
	local depth = view.Far - along * math.cos(rp) - dy * math.sin(rp)
	return 0.5 - (dy * math.cos(rp) - along * math.sin(rp)) / (2 * depth * math.tan(math.rad(view.Fov) / 2)), depth
end

function Play.View(kind: string, far: number, side: number, aspect: number, ledge: number?): View?
	local C, X = V.Camera, V.Cross
	if far > C.Far or far < 2 then
		return nil
	end
	local spot = Play.Spot(kind, aspect)
	local view: View = { Yaw = spot.Yaw, Pitch = spot.Pitch, Fov = if aspect < 1 then C.Tall else spot.Fov, Far = math.clamp(far, C.Near, C.Most), X = spot.X, Y = spot.Y, Aside = false }
	local rp = math.rad(-view.Pitch)
	-- o que não pode ficar atrás da barra: no PULA!, o meio da beirada de cá da faixa de pedestre; no PEGA!, os pés dele
	local x, z = V.RunX.Catch + 0.3, 0
	if kind == "Hop" then
		x, z = V.RunX.Hop - (P.Hop.Early - P.Hop.Late) / 2 * (V.RunX.Hop - V.From) / P.Fly, (X.Bars - 1) / 2 * X.Step + X.Width / 2
	end
	local edge = math.clamp(ledge or 1, 0.6, 1)
	local over = (Play.Height(view, x, 0, z) - 0.5) / (edge - 0.5)
	if over > 1 and spot.Wide then -- do alto, a lente abre: descendo a câmera, o painel sumia por cima
		view.Fov = math.clamp(math.deg(2 * math.atan(math.tan(math.rad(view.Fov) / 2) * over)), view.Fov, math.max(view.Fov, spot.Wide))
	end
	local at, depth = Play.Height(view, x, 0, z)
	if at > edge then -- a câmera desce, e na tela tudo sobe
		local lens = 2 * math.tan(math.rad(view.Fov) / 2)
		view.Y -= (at - edge) * lens * depth / (math.cos(rp) - (edge - 0.5) * lens * math.sin(rp))
	end
	view.Aside = Play.Height(view, V.RunX[kind], V.Tall, 0) < C.Aside
	if side < 0 then
		view.Yaw = -view.Yaw
	end
	return view
end

function Play.InTheWay(kind: string, aspect: number, side: number, x: number, z: number): boolean
	local B, W = Config.PlotLook.Treadmill.Belt, V.Crowd
	local beside = Play.Spot(kind, aspect).Yaw ~= 0
	local out = z * side -- quanto ele está para o lado da câmera
	return x > B.X0 and x < B.X1 + W.Back and out > -B.Half and out < B.Half + (if beside then W.Side else 0)
end

function Play.Fit(width: number, depth: number, fov: number, aspect: number, under: number?, word: number?): (number, number, number)
	local W = V.Word
	local half = math.tan(math.rad(fov) / 2) * depth * V.Edge -- do centro até a beirada que as letras podem usar
	local k = math.min(1, half * 2 * aspect / width)
	local rise = math.min(W.Rise, half - (W.Tall + W.Fat / 2 + W.Back) * k)
	if word then
		return k, rise - (V.Digit.Tall - W.Tall) / 2 * k, ((word + width) / 2 + W.Gap * 2) * k
	end
	return k, rise - (under or 0) * k, 0
end

return Play
