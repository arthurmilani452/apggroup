--[[
	TreadmillPlay (ModuleScript em ReplicatedStorage > Shared)
	Os seis mini-jogos da esteira: as regras puras (números no Config.TreadmillPlay e, o desenho, no Config.FX.TreadmillPlay). Sem serviços do Roblox:
	testadas no Lune (tests/treadmill_play_spec e treadmill_six_spec). O servidor sorteia a semente e publica { Id, Kind, Seed, Start } no modelo da
	esteira; a tela de quem corre, a de quem olha e o juiz montam o MESMO jogo com ela e julgam com a MESMA conta: a semente e os toques são o jogo
	inteiro. Todo tempo aqui é em segundos desde o começo (Start).
	  "Hop"   PULA!: cone, chinelo gigante, casca de banana, pneu, siri e o caramelo dormindo vêm pela lona; vale quem toca na hora (V = 0)
	  "Catch" PEGA!: notas, coxinhas, pastéis e filas de moedas em três faixas (-1, 0, 1), e o boleto para desviar (V = a faixa nova)
	  "Laser" LASER!: os feixes do museu: o de baixo pula (V = 1), o de cima abaixa (V = -1)
	  "Safe"  COFRE!: cinco travas, um toque em cada (V = 0): vale com o ponteiro no pedaço verde
	  "Slap"  CHINELADA!: os guardas põem a cabeça para fora de seis bueiros (V = o bueiro); no caramelo não pode
	  "Stack" PILHA!: o guindaste balança a sacola (V = 0 solta); o que fica para fora do andar de baixo cai

	  Play.Kinds                              os seis, na ordem do quadro
	  Play.Make(kind, seed): Game             o jogo inteiro: Items (na ordem; o que tem em cada um está no tipo Item), Good = quantos valem, Length = o
	                                          máximo que dura
	  Play.Encode(id, kind, seed, start): string     o atributo Game do modelo
	  Play.Decode(text): Call?
	  Play.EncodePresses(presses): string     o atributo Act: todos os toques aceitos até agora (os vizinhos montam o jogo com eles)
	  Play.DecodePresses(text): { Press }
	  Play.Count(t): number?                  3, 2, 1 (ou nada)
	  Play.Accept(game, presses, t, value): boolean  um toque: se vale, entra em presses ({ { T, V } })
	  Play.LaneAt(presses, t): number         PEGA!: a faixa em que ele está
	  Play.Struck(game, presses, n): number?  CHINELADA!: em que cabeça o toque n acertou (nil = a chinela se perdeu)
	  Play.Pointer(lock, u): number           COFRE!: os graus do ponteiro u segundos depois de sair (0 = no alto, positivo = sentido do relógio)
	  Play.Swing(bag, u): number              PILHA!: onde a sacola está, u segundos depois de sair (studs do meio)
	  Play.Run(game, presses, t?): Run        COFRE! e PILHA!, que andam com os toques: a trava ou a sacola de agora (Stage; acabou = uma a mais), desde
	                                          quando (Since), o que deu cada uma (Results) e os andares (Floors). Sem t, com todos os toques
	  Play.JudgeAt(game, item): number        quando dá para julgar (nos outros quatro)
	  Play.Judge(game, item, presses): string "Hit" (acertou), "Miss" (tropeçou, deixou passar ou bateu no que não podia) ou "Clear" (deixou em paz)
	  Play.Tally(game, presses, t): Tally     a conta até t, igual nos seis: Hits, Bad (boletos e caramelos), Done (quantos já foram), Over (acabou)
	  Play.Perfect(game, tally): boolean      o PERFEITO!
	  Play.Score(game, tally): number         o que vale para o recorde: os acertos menos o que não podia
	  Play.OverAt(game, presses): number      quando a última coisa foi julgada (no COFRE! e na PILHA!, também quando o tempo acaba)
	  Play.EndsAt(game, presses): number      quando o jogo sai, com a festa (acabou antes, sai antes; ninguém tocou em nada, sai no Idle)
	  Play.Idle(presses, t): boolean          ninguém tocou em nada: o jogo vai embora
	  Play.Worth(game): (number, number)      quanto vale cada acerto e o "PERFEITO!", em segundos de corrida
	  Play.PaysAt(last, roll): number         a partir de quando um jogo paga de novo (last = o começo do último que pagou; roll de 0 a 1)
	  Play.NextAt(now, last, roll): number    quando pode vir o próximo sozinho
	  Play.Draw(last, roll): string           o sorteio: qualquer um menos o último
	  Play.Top(kind): number                  o máximo de acertos
	  Play.Goals(kind): (number, number, number)     quantos acertos dão o bronze, a prata e o ouro
	  Play.Medal(kind, score): number         0 = nenhuma, 1 = bronze, 2 = prata, 3 = ouro
	  Play.Clean(raw): Toys                   o campo Toys do save, saneado: { Best = { [jogo] = recorde }, Gold = { [jogo] = 1, All = 1 } } (Gold = o
	                                          prêmio daquele ouro já foi dado)
	  Play.Finish(toys, kind, score): End     fecha um jogo no save: Record (recorde novo), Medal, Up (a medalha subiu), First (o primeiro ouro dele: dá
	                                          prêmio) e All (completou os seis agora)
	  Play.EncodeToys(toys): string           o atributo Toys do modelo da esteira: o recorde de cada jogo, na ordem do quadro, e a coroa
	  Play.DecodeToys(text): Shown            { Best = { [jogo] = recorde }, Medal = { [jogo] = 0 a 3 }, Crown = tem a coroa dos seis de ouro }
	  Play.Way(t, item, runX): Way            onde a coisa está: X (o -X é o painel), Y (acima da lona), S (0 saindo, 1 no pé dele), Landed (quantas quicadas)
	  Play.Zone(game): (number, number)       o começo e o fim da faixa de pedestre em x: enquanto a coisa está nela, o toque vale
	  Play.Pull(offset): number               a força (studs/s) com que a lona leva ele de volta, a offset do lugar
	  Play.View(kind, far, side, aspect, ledge): View?   de onde a câmera olha: Yaw e Pitch em graus, contando de trás dele (side = 1 ou -1: de que lado),
	                                          a lente Fov, a distância Far e o centro da tela X, Y (acima da lona) e Z. aspect = largura / altura; ledge = onde
	                                          começa o que mora embaixo na tela (0 a 1: a barra e, no celular, o dinheiro): a faixa e os pés ficam em cima
	                                          disso. nil = fica como está
	  Play.Height(view, x, y, z): (number, number)   a altura na tela (0 = em cima, 1 = embaixo) de um ponto da lona nessa câmera, e a distância até ele
	  Play.InTheWay(kind, aspect, side, x, z): boolean   quem está nesse ponto, no frame da esteira, tapa o jogo de quem joga?
	  Play.Spot(kind, aspect): lugar          o lugar do Config.FX.TreadmillPlay.Camera desse jogo nessa tela (em pé, o PULA! e o PEGA! são os dois do alto; os
	                                          outros têm o que muda no Up)
	  Play.Fit(width, depth, fov, aspect): number   quanto uma coisa de width studs, a depth studs da câmera, encolhe para caber de lado a lado na tela
]]

local Config = require(script.Parent.Config)
local Rng = require(script.Parent.Rng)

local Play = {}

local P = Config.TreadmillPlay
local V = Config.FX.TreadmillPlay
local KINDS = { "Hop", "Catch", "Laser", "Safe", "Slap", "Stack" }
Play.Kinds = KINDS

-- At = quando chega nele (ou aparece); Lane = a faixa, a resposta do LASER!, o lado do ponteiro e da sacola ou o bueiro; Bad = não pode
export type Item = {
	At: number, Thing: string, Lane: number, Bad: boolean,
	Flip: boolean?, -- LASER!: troca de altura no caminho
	Stay: number?, -- CHINELADA!: quanto fica para fora
	Speed: number?, Aim: number?, Half: number?, -- COFRE!: graus/s, o meio do verde e a metade dele; PILHA!: Speed em rad/s
}
export type Game = { Kind: string, Seed: number, Items: { Item }, Good: number, Last: number, Length: number, RunX: number }
export type Press = { T: number, V: number }
export type Call = { Id: number, Kind: string, Seed: number, Start: number }
export type Tally = { Hits: number, Bad: number, Done: number, Over: boolean }
export type Floor = { X: number, W: number, At: number, Perfect: boolean }
-- Off = onde a sacola estava quando soltou; Cut = quanto dela ficou para fora (com o sinal do lado)
export type Result = { At: number, Hit: boolean, Turn: number?, Off: number?, Cut: number?, W: number?, Perfect: boolean? }
export type Run = { Stage: number, Since: number, Results: { Result }, Hits: number, Floors: { Floor }, Streak: number }
export type Toys = { Best: { [string]: number }, Gold: { [string]: number } }
export type Shown = { Best: { [string]: number }, Medal: { [string]: number }, Crown: boolean }
export type End = { Record: boolean, Medal: number, Up: boolean, First: boolean, All: boolean }
export type Way = { X: number, Y: number, S: number, Landed: number }
export type View = { Yaw: number, Pitch: number, Fov: number, Far: number, X: number, Y: number, Z: number }

local FIRST = P.Beat * 3 + P.Ready -- a hora da primeira coisa

local function finite(x: any): boolean
	return type(x) == "number" and x == x and math.abs(x) < math.huge
end

-- o valor da coisa n de count: vai de range[1], na primeira, a range[2], na última
local function ramp(range: { number }, n: number, count: number): number
	return range[1] + (range[2] - range[1]) * math.clamp((n - 1) / math.max(1, count - 1), 0, 1)
end

local function other(rng: any, list: { string }, before: string): string
	local bag = {}
	for _, thing in list do
		if thing ~= before then
			table.insert(bag, thing)
		end
	end
	return rng:Pick(bag)
end

-- PULA!: começa num cone, o caramelo dorme Naps vezes (nunca nos dois primeiros), nada igual à de antes, e cada vez mais perto uma da outra
local function hop(rng: any): { Item }
	local H = P.Hop
	local list: { Item } = {}
	local naps: { [number]: boolean } = {}
	for k = 1, H.Naps do -- uma soneca em cada pedaço do jogo
		local from, to = 3 + math.floor((H.Count - 2) * (k - 1) / H.Naps), 2 + math.floor((H.Count - 2) * k / H.Naps)
		naps[rng:NextInt(from, if k < H.Naps then to - 1 else to)] = true
	end
	local at, before = FIRST, ""
	for n = 1, H.Count do
		local thing = if naps[n] then "Caramelo" elseif n == 1 then H.Things[1] else other(rng, H.Things, before)
		table.insert(list, { At = at, Thing = thing, Lane = 0, Bad = false })
		before = thing
		at += ramp(H.Pace, n, H.Count - 1) + rng:NextNumber(-H.Sway, H.Sway)
	end
	return list
end

-- PEGA!: cada leva na faixa do lado (ou na mesma); o boleto vem na faixa em que ele estava, junto com a leva da faixa nova
local function catchOnce(rng: any): ({ Item }, number)
	local K = P.Catch
	local list: { Item } = {}
	local rows = {}
	for n = 1, K.Rows do
		rows[n] = if n <= K.Lines then "Moeda" else K.Things[n % #K.Things + 1]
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
	local at, lane, middle = FIRST, if rng:Chance(0.5) then 1 else -1, 0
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
		local many = if thing == "Moeda" then K.Line else 1
		for k = 1, many do
			table.insert(list, { At = at + (k - 1) * K.LineGap, Thing = thing, Lane = lane, Bad = false })
		end
		middle += if lane == 0 then many else 0
		at += ramp(K.Pace, n, K.Rows - 1) + (many - 1) * K.LineGap
	end
	return list, middle
end

local function catch(rng: any): { Item }
	local best, least = catchOnce(rng)
	for _ = 1, 8 do -- quem fica parado no meio não pode levar metade
		if least <= Play.Top("Catch") * 0.45 then
			break
		end
		local list, middle = catchOnce(rng)
		if middle < least then
			best, least = list, middle
		end
	end
	return best
end

-- LASER!: em cima ou embaixo, no máximo Same iguais seguidos; no fim, Flips deles trocam de altura no caminho
local function laser(rng: any): { Item }
	local L = P.Laser
	local list: { Item } = {}
	local flips: { [number]: boolean } = {}
	local late = {}
	for n = math.ceil(L.Count / 2) + 1, L.Count do
		table.insert(late, n)
	end
	rng:Shuffle(late)
	for k = 1, L.Flips do
		flips[late[k]] = true
	end
	local at, run, lane, low = FIRST, 0, 1, 0
	for n = 1, L.Count do
		-- o primeiro é de pular, que todo mundo já sabe; depois, sorteado, mas sem deixar um dos dois sumir
		local left, need = L.Count - n + 1, 4
		local up = if n == 1 then true elseif run >= L.Same then lane < 0 elseif need - low >= left then true elseif need - (n - 1 - low) >= left then false else rng:Chance(0.5)
		local now = if up then 1 else -1
		run = if now == lane and n > 1 then run + 1 else 1
		lane = now
		low += if up then 1 else 0
		table.insert(list, { At = at, Thing = if up then "Baixo" else "Alto", Lane = lane, Bad = false, Flip = flips[n] })
		at += ramp(L.Pace, n, L.Count - 1) + rng:NextNumber(-L.Sway, L.Sway)
	end
	return list
end

-- COFRE!: a primeira trava gira para o lado do relógio; das outras, pelo menos uma vai ao contrário, nunca todas
local function safe(rng: any): { Item }
	local S = P.Safe
	local list: { Item } = {}
	local sure = rng:NextInt(2, S.Locks)
	for n = 1, S.Locks do
		local back = n > 1 and (n == sure or rng:Chance(0.35))
		table.insert(list, {
			At = FIRST, Thing = "Trava", Lane = if back then -1 else 1, Bad = false,
			Speed = S.Speed[n], Half = S.Half[n], Aim = rng:NextNumber(S.Aim[1], S.Aim[2]),
		})
	end
	return list
end

-- CHINELADA!: os caramelos nunca logo no começo nem dois seguidos; cada um num bueiro que está livre, diferente do de antes
local function slap(rng: any): { Item }
	local C = P.Slap
	local list: { Item } = {}
	local total = C.Count + C.Dogs
	local spots = {}
	for n = 3, total do
		table.insert(spots, n)
	end
	rng:Shuffle(spots)
	local dogs: { [number]: boolean }, left = {}, C.Dogs
	for _, n in spots do
		if left > 0 and not dogs[n - 1] and not dogs[n + 1] then
			dogs[n] = true
			left -= 1
		end
	end
	local free = table.create(C.Holes, 0)
	local at, hole, before = FIRST, 0, ""
	for n = 1, total do
		local stay = ramp(C.Stay, n, total)
		local bag = {}
		for h = 1, C.Holes do
			if h ~= hole and free[h] <= at then
				table.insert(bag, h)
			end
		end
		hole = rng:Pick(bag)
		free[hole] = at + stay + C.Rest
		local thing = if dogs[n] then "Caramelo" else other(rng, C.Things, before)
		before = thing
		table.insert(list, { At = at, Thing = thing, Lane = hole, Bad = dogs[n] == true, Stay = stay })
		at += ramp(C.Pace, n, total - 1)
	end
	return list
end

-- PILHA!: uma sacola de cada lado, cada vez mais rápido
local function stack(rng: any): { Item }
	local K = P.Stack
	local list: { Item } = {}
	local side = if rng:Chance(0.5) then 1 else -1
	for n = 1, K.Count do
		table.insert(list, { At = FIRST, Thing = "Sacola", Lane = side, Bad = false, Speed = 2 * math.pi / ramp(K.Period, n, K.Count) })
		side = -side
	end
	return list
end

local MAKE = { Hop = hop, Catch = catch, Laser = laser, Safe = safe, Slap = slap, Stack = stack }
-- os dois que andam com os toques: uma trava ou uma sacola de cada vez, e o tempo do jogo inteiro
local STAGED: { [string]: any } = { Safe = P.Safe, Stack = P.Stack }

function Play.Top(kind: string): number
	local K = P.Catch
	local top = { Hop = P.Hop.Count, Catch = K.Rows + K.Lines * (K.Line - 1), Laser = P.Laser.Count, Safe = P.Safe.Locks, Slap = P.Slap.Count, Stack = P.Stack.Count }
	return top[kind] or 0
end

function Play.Make(kind: string, seed: number): Game
	local name = if MAKE[kind] then kind else "Hop"
	local items = MAKE[name](Rng.new(seed))
	local last = 0
	for _, item in items do
		last = math.max(last, item.At + (item.Stay or 0))
	end
	local staged = STAGED[name]
	local length = if staged then FIRST + staged.Time + staged.Tail else last + P.Tail
	return { Kind = name, Seed = seed, Items = items, Good = Play.Top(name), Last = last, Length = length, RunX = V.RunX[name] or V.RunX.Hop }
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

function Play.EncodePresses(presses: { Press }): string
	local list = {}
	for i, press in presses do
		list[i] = string.format("%d:%d", press.V, math.floor(press.T * 1000 + 0.5))
	end
	return table.concat(list, ";")
end

function Play.DecodePresses(text: any): { Press }
	local presses: { Press } = {}
	if type(text) ~= "string" then
		return presses
	end
	for _, part in string.split(text, ";") do
		local v, at = string.match(part, "^(%-?%d+):(%d+)$")
		if not v then
			return {}
		end
		table.insert(presses, { T = (tonumber(at) :: number) / 1000, V = tonumber(v) :: number })
	end
	return presses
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

function Play.Struck(game: Game, presses: { Press }, n: number): number?
	local press = presses[n]
	for i, head in game.Items do
		if press and head.Lane == press.V and press.T >= head.At and press.T <= head.At + (head.Stay or 0) then
			for k = 1, n - 1 do -- já levou: a segunda chinela passa direto
				local before = presses[k]
				if before.V == press.V and before.T >= head.At then
					return nil
				end
			end
			return i
		end
	end
	return nil
end

function Play.Pointer(lock: Item, u: number): number
	return lock.Lane * (lock.Speed or 0) * math.max(0, u)
end

function Play.Swing(bag: Item, u: number): number
	return bag.Lane * P.Stack.Reach * math.cos((bag.Speed or 0) * math.max(0, u))
end

-- a trava: o ponteiro está no verde, em qualquer volta? Quem toca um tiquinho depois de ele sair também leva
local function unlocks(lock: Item, u: number): boolean
	local S = P.Safe
	local speed, half = lock.Speed or 0, lock.Half or 0
	local past = (speed * u - (lock.Aim or 0) + 180) % 360 - 180
	return past >= -half and past <= half + S.Slack * speed
end

function Play.Run(game: Game, presses: { Press }, t: number?): Run
	local S = STAGED[game.Kind]
	local K = P.Stack
	local run: Run = { Stage = 1, Since = FIRST, Results = {}, Hits = 0, Floors = {}, Streak = 0 }
	for _, press in presses do
		local item = game.Items[run.Stage]
		if not item or (t and press.T > t) then
			break
		end
		local u = press.T - run.Since
		local result: Result = { At = press.T, Hit = false }
		if game.Kind == "Safe" then
			result.Hit, result.Turn = unlocks(item, u), Play.Pointer(item, u)
		else
			local top = run.Floors[#run.Floors]
			local under, wide = if top then top.X else 0, if top then top.W else K.Wide
			if run.Streak >= K.Streak then
				wide = math.min(K.Wide, wide + K.Grow)
			end
			local x, bed = Play.Swing(item, u), if top then top.W else K.Bed
			local off = x - under
			result.Off, result.W = x, wide
			if math.abs(off) <= K.Perfect then
				result.Hit, result.Perfect, result.Cut = true, true, 0
				run.Streak += 1
				table.insert(run.Floors, { X = under, W = wide, At = press.T, Perfect = true })
			else
				local left, right = math.max(x - wide / 2, under - bed / 2), math.min(x + wide / 2, under + bed / 2)
				run.Streak = 0
				result.Hit = right - left >= K.Least
				result.Cut = if result.Hit then math.sign(off) * (wide - (right - left)) else math.sign(off) * wide
				if result.Hit then
					table.insert(run.Floors, { X = (left + right) / 2, W = right - left, At = press.T, Perfect = false })
				end
			end
		end
		table.insert(run.Results, result)
		run.Hits += if result.Hit then 1 else 0
		run.Stage += 1
		run.Since = press.T + S.Gap
	end
	return run
end

-- o tempo do COFRE! e da PILHA! acabou?
local function outOfTime(game: Game, t: number): boolean
	return t >= FIRST + STAGED[game.Kind].Time
end

-- PULA! e LASER!: quanto o corpo descansa depois deste pulo. Se não tinha nada chegando nem acabando de passar, foi no vazio e demora mais: quem
-- martela perde a hora da próxima; quem errou a hora de uma coisa de verdade, não
local function rest(game: Game, press: Press?): number
	local W: any = if game.Kind == "Laser" then P.Laser else P.Hop
	if press then
		for _, item in game.Items do
			if press.T >= item.At - W.Early and press.T <= item.At + W.Near then
				return W.Cooldown
			end
		end
		return W.Lost
	end
	return 0
end

function Play.Accept(game: Game, presses: { Press }, t: any, value: any): boolean
	if not (finite(t) and finite(value)) or t < 0 or t > game.Length or #presses >= P.Most then
		return false
	end
	local last = presses[#presses]
	local since = if last then t - last.T + 1e-3 else math.huge -- (o milésimo é da conta, não da pessoa)
	if since < 0 then
		return false
	end
	local fine = false
	if game.Kind == "Hop" then
		fine = value == 0 and since >= rest(game, last)
	elseif game.Kind == "Catch" then
		local lane = if last then last.V else 0
		fine = math.abs(value) <= 1 and math.abs(value - lane) == 1 and since >= P.Catch.Quick
	elseif game.Kind == "Laser" then
		fine = math.abs(value) == 1 and since >= rest(game, last)
	elseif game.Kind == "Slap" then
		local C = P.Slap
		fine = value % 1 == 0 and value >= 1 and value <= C.Holes and since >= (if last and Play.Struck(game, presses, #presses) then C.Quick elseif last then C.Lost else 0)
	else -- um toque por trava (ou sacola), e só com ela andando
		local run = Play.Run(game, presses)
		fine = value == 0 and game.Items[run.Stage] ~= nil and t >= run.Since and not outOfTime(game, t)
	end
	if fine then
		table.insert(presses, { T = t, V = value })
	end
	return fine
end

function Play.JudgeAt(game: Game, item: Item): number
	return item.At + (if game.Kind == "Hop" then P.Hop.Late elseif game.Kind == "Laser" then P.Laser.Late else item.Stay or 0)
end

function Play.Judge(game: Game, item: Item, presses: { Press }): string
	local there = false
	if game.Kind == "Catch" then
		there = Play.LaneAt(presses, item.At) == item.Lane
	else
		local from, to = item.At, item.At + (item.Stay or 0)
		if game.Kind ~= "Slap" then
			local W = if game.Kind == "Laser" then P.Laser else P.Hop
			from, to = item.At - W.Early, item.At + W.Late
		end
		for _, press in presses do
			there = there or (press.V == item.Lane and press.T >= from and press.T <= to)
		end
	end
	if item.Bad then
		return if there then "Miss" else "Clear"
	end
	return if there then "Hit" else "Miss"
end

function Play.Tally(game: Game, presses: { Press }, t: number): Tally
	if STAGED[game.Kind] then
		local run = Play.Run(game, presses, t)
		return { Hits = run.Hits, Bad = 0, Done = #run.Results, Over = game.Items[run.Stage] == nil or outOfTime(game, t) }
	end
	local tally: Tally = { Hits = 0, Bad = 0, Done = 0, Over = false }
	for _, item in game.Items do
		if t >= Play.JudgeAt(game, item) then
			local what = Play.Judge(game, item, presses)
			tally.Done += 1
			tally.Hits += if what == "Hit" then 1 else 0
			tally.Bad += if what == "Miss" and item.Bad then 1 else 0
		end
	end
	tally.Over = tally.Done == #game.Items
	return tally
end

function Play.Perfect(game: Game, tally: Tally): boolean
	return tally.Over and tally.Hits == game.Good and tally.Bad == 0
end

function Play.Score(_: Game, tally: Tally): number
	return math.max(0, tally.Hits - tally.Bad)
end

function Play.OverAt(game: Game, presses: { Press }): number
	local S = STAGED[game.Kind]
	if not S then
		return game.Last + (P[game.Kind].Late or 0)
	end
	local run = Play.Run(game, presses)
	return if game.Items[run.Stage] then FIRST + S.Time else run.Results[#run.Results].At
end

function Play.EndsAt(game: Game, presses: { Press }): number
	local S = STAGED[game.Kind]
	local last = if S then Play.OverAt(game, presses) + S.Tail else game.Length
	return if #presses == 0 then math.min(last, P.Idle) else last
end

function Play.Idle(presses: { Press }, t: number): boolean
	return #presses == 0 and t >= P.Idle
end

function Play.Worth(game: Game): (number, number)
	return P.Hit / math.max(1, game.Good), P.Perfect
end

function Play.PaysAt(last: number?, roll: number): number
	return if last then last + P.Every[1] + (P.Every[2] - P.Every[1]) * math.clamp(roll, 0, 1) else 0
end

function Play.NextAt(now: number, last: number?, roll: number): number
	return math.max(now + P.First, Play.PaysAt(last, roll))
end

function Play.Draw(last: string?, roll: number): string
	local bag = {}
	for _, kind in KINDS do
		if kind ~= last then
			table.insert(bag, kind)
		end
	end
	return bag[math.clamp(math.floor(roll * #bag) + 1, 1, #bag)]
end

function Play.Goals(kind: string): (number, number, number)
	local top, M = Play.Top(kind), P.Medals
	local function part(share: number): number
		return math.ceil(top * share - 1e-9)
	end
	return part(M[1]), part(M[2]), part(M[3])
end

function Play.Medal(kind: string, score: number?): number
	local bronze, silver, gold = Play.Goals(kind)
	local n = score or 0
	return if gold < 1 or n < bronze then 0 elseif n < silver then 1 elseif n < gold then 2 else 3
end

function Play.Clean(raw: any): Toys
	local toys: Toys = { Best = {}, Gold = {} }
	local best, gold = if type(raw) == "table" then raw.Best else nil, if type(raw) == "table" then raw.Gold else nil
	for _, kind in KINDS do
		local n = if type(best) == "table" then best[kind] else nil
		if finite(n) and n >= 1 then
			toys.Best[kind] = math.min(math.floor(n), Play.Top(kind))
		end
	end
	for _, name in { "All", table.unpack(KINDS) } do
		local mark = if type(gold) == "table" then gold[name] else nil
		if mark == true or (finite(mark) and mark >= 1) then
			toys.Gold[name] = 1
		end
	end
	return toys
end

function Play.Finish(toys: Toys, kind: string, score: number): End
	local before = toys.Best[kind] or 0
	local medal = Play.Medal(kind, score)
	local fin: End = { Record = false, Medal = medal, Up = false, First = false, All = false }
	if not table.find(KINDS, kind) or not finite(score) then
		return fin
	end
	fin.Record = score > before
	fin.Up = medal > Play.Medal(kind, before)
	if fin.Record then
		toys.Best[kind] = math.min(math.floor(score), Play.Top(kind))
	end
	if medal == 3 and not toys.Gold[kind] then
		toys.Gold[kind] = 1
		fin.First = true
	end
	local all = true
	for _, name in KINDS do
		all = all and toys.Gold[name] ~= nil
	end
	if all and not toys.Gold.All then
		toys.Gold.All = 1
		fin.All = true
	end
	return fin
end

function Play.EncodeToys(raw: any): string
	local toys, list = Play.Clean(raw), {}
	for i, kind in KINDS do
		list[i] = tostring(if toys.Gold[kind] then Play.Top(kind) else toys.Best[kind] or 0) -- quem já ganhou o ouro não perde ele
	end
	return table.concat(list, ";") .. (if toys.Gold.All then ";1" else ";0")
end

function Play.DecodeToys(text: any): Shown
	local parts = if type(text) == "string" and string.match(text, "^[%d;]+$") then string.split(text, ";") else {}
	local fine = #parts == #KINDS + 1
	local shown: Shown = { Best = {}, Medal = {}, Crown = fine and parts[#parts] == "1" }
	for i, kind in KINDS do
		local best = if fine then tonumber(parts[i]) or 0 else 0
		shown.Best[kind], shown.Medal[kind] = best, Play.Medal(kind, best)
	end
	return shown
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
	local pace, W = (game.RunX - V.From) / P.Fly, P[game.Kind]
	if game.Kind ~= "Hop" and game.Kind ~= "Laser" then
		return game.RunX, game.RunX
	end
	return game.RunX - W.Early * pace, game.RunX + W.Late * pace
end

function Play.Pull(offset: number): number
	return math.clamp(-offset * V.Pull, -V.PullMax, V.PullMax)
end

-- com o celular em pé: o que o Up de cada jogo diz, por cima do resto
local upright: { [string]: any } = {}
for _, kind in KINDS do
	local spot = V.Camera[kind]
	if spot.Up then
		local mixed = table.clone(spot)
		for name, value in spot.Up do
			mixed[name] = value
		end
		upright[kind] = mixed
	end
end

function Play.Spot(kind: string, aspect: number): any
	return if aspect < 1 then upright[kind] or V.Camera[kind] else V.Camera[kind]
end

function Play.Height(view: View, x: number, y: number, z: number): (number, number)
	local rp, ry = math.rad(-view.Pitch), math.rad(view.Yaw)
	local along, dy = (x - view.X) * math.cos(ry) + (z - view.Z) * math.sin(ry), y - view.Y
	local depth = view.Far - along * math.cos(rp) - dy * math.sin(rp)
	return 0.5 - (dy * math.cos(rp) - along * math.sin(rp)) / (2 * depth * math.tan(math.rad(view.Fov) / 2)), depth
end

function Play.View(kind: string, far: number, side: number, aspect: number, ledge: number?): View?
	local C, X = V.Camera, V.Cross
	if far > C.Far or far < 2 then
		return nil
	end
	local spot = Play.Spot(kind, aspect)
	local view: View = {
		Yaw = spot.Yaw, Pitch = spot.Pitch, Fov = if aspect < 1 then C.Tall else spot.Fov, Far = spot.Far or math.clamp(far, C.Near, C.Most), X = spot.X, Y = spot.Y, Z = spot.Z or 0,
	}
	if aspect >= 1 and aspect < V.Board.Wide then -- no tablet, a lente abre: para os lados cabe o mesmo tanto
		view.Fov = math.deg(2 * math.atan(math.tan(math.rad(view.Fov) / 2) * V.Board.Wide / aspect))
	end
	local rp = math.rad(-view.Pitch)
	-- o que não pode ficar atrás da barra: no PULA!, o meio da beirada de cá da faixa de pedestre; no PEGA!, os pés dele; nos outros, o Foot
	local x, y, z = V.RunX.Catch + 0.3, 0, 0
	if spot.Foot then
		x, y, z = spot.Foot[1], spot.Foot[2], spot.Foot[3]
	elseif kind == "Hop" then
		x, z = V.RunX.Hop - (P.Hop.Early - P.Hop.Late) / 2 * (V.RunX.Hop - V.From) / P.Fly, (X.Bars - 1) / 2 * X.Step + X.Width / 2
	end
	local edge = math.clamp(ledge or 1, 0.6, 1)
	local over = (Play.Height(view, x, y, z) - 0.5) / (edge - 0.5)
	if over > 1 and spot.Wide then -- do alto, a lente abre: descendo a câmera, o painel sumia por cima
		view.Fov = math.clamp(math.deg(2 * math.atan(math.tan(math.rad(view.Fov) / 2) * over)), view.Fov, math.max(view.Fov, spot.Wide))
	end
	local at, depth = Play.Height(view, x, y, z)
	if at > edge then -- a câmera desce, e na tela tudo sobe
		local lens = 2 * math.tan(math.rad(view.Fov) / 2)
		view.Y -= (at - edge) * lens * depth / (math.cos(rp) - (edge - 0.5) * lens * math.sin(rp))
	end
	if side < 0 and not spot.Fixed and view.Yaw ~= 0 then -- quem vê por trás tem sempre o placar à direita: não espelha
		view.Yaw, view.Z = -view.Yaw, -view.Z
	end
	return view
end

function Play.InTheWay(kind: string, aspect: number, side: number, x: number, z: number): boolean
	local B, W = Config.PlotLook.Treadmill.Belt, V.Crowd
	local box = W[kind]
	if box then -- os que usam o palco inteiro
		return x > box[1] and x < box[2] and z > box[3] and z < box[4]
	end
	local beside = Play.Spot(kind, aspect).Yaw ~= 0
	local out = z * side -- quanto ele está para o lado da câmera
	return x > B.X0 and x < B.X1 + W.Back and out > -B.Half and out < B.Half + (if beside then W.Side else 0)
end

function Play.Fit(width: number, depth: number, fov: number, aspect: number): number
	return math.min(1, math.tan(math.rad(fov) / 2) * math.max(depth, 2) * 2 * aspect * V.Board.Edge / width)
end

return Play
