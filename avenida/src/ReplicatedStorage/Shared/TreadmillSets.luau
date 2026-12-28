--[[
	TreadmillSets (ModuleScript em ReplicatedStorage > Shared)
	O cenário dos quatro mini-jogos novos da esteira, em números: dado o jogo (TreadmillPlay.Make), os toques e o instante t, diz tudo o que está em
	cena e onde. É a semente e os toques, de novo: a tela de quem joga, a do vizinho, as fotos de estudo (tools/preview/esteira) e os testes desenham
	com a MESMA conta. Puro, sem serviços do Roblox (tests/treadmill_sets_spec). Os números são do Config.FX.TreadmillSets; as peças, do TreadmillToys.
	Medidas em studs no frame da esteira: o painel fica no -X, o +Z é a esquerda de quem corre e y = 0 é o tampo do palco (a lona está em Belt.Top).
	  LASER!      dois pilares de museu vêm pela lona com o feixe entre eles; alguns trocam de altura no caminho
	  COFRE!      o porco-cofre sobe da lona, na frente do arco da esteira; o ponteiro anda na trilha da porta dele, o verde é onde vale, e no fim a
	              porta salta feito rolha, dá a volta por cima e cai na beirada do palco, tonta
	  CHINELADA!  seis bueiros no palco; a tampa treme, abre, e sai a cabeça; a chinela voa da mão dele até ela
	  PILHA!      o guindaste balança a sacola em cima do caminhãozinho; o que fica para fora cai rolando

	  Sets.Scene(game, presses, t, still?): { Node }   tudo o que se vê agora (nada, no PULA! e no PEGA!: o TreadmillGames desenha os dois). still =
	                                                   "menos movimento": sem tremer nem balançar
	  Sets.Cues(game, presses): { Cue }                o que acontece uma vez só, na ordem: o pulo, a pancada, o tropeço... (o som, a faísca e o corpo
	                                                   dele são da tela)
	  Sets.Score(game, presses, t): number             o que o placar mostra: igual ao Play.Score, contado na hora em que se VÊ (a chinela chega, a
	                                                   sacola cai)
	  Sets.Lift(game, presses, t): number              quanto a PILHA! já cresceu: a câmera sobe junto (0 nos outros)
	  Sets.Board(game, presses, t, aspect, look?): Spot   onde fica o placar: { X, Y, Z }, o tamanho K e o pé do poste { StemX, StemZ } (nil = pendurado no
	                                                   guindaste). look = de que lado está a câmera (1 = a esquerda dele): o placar fica do lado de lá
	  Sets.Grip(k, along): number                      onde o braço do poste acaba, para trás do meio da placa de tamanho k: encostado nas costas dela, sem
	                                                   furar a frente. along = o cosseno entre o braço e a frente da placa
	  Sets.Hole(h): (number, number)                   CHINELADA!: o x e o z do bueiro h: 1 a 3 à esquerda dele, da frente para trás; 4 a 6 à direita
	  Sets.Aim(x, y, spots, reach): number?            CHINELADA!: qual dos seis pontos da tela ({ { X, Y } }) é o do toque em (x, y), a até reach
	  Sets.Toward(row, side): number                   CHINELADA!: o bueiro da fileira row (-1 frente, 0 meio, 1 trás) do lado side (1 esquerda, -1 direita)
]]

local Config = require(script.Parent.Config)
local Play = require(script.Parent.TreadmillPlay)

local Sets = {}

local P = Config.TreadmillPlay
local V = Config.FX.TreadmillPlay
local S = Config.FX.TreadmillSets
local TOP = Config.PlotLook.Treadmill.Belt.Top
local FIRST = P.Beat * 3 + P.Ready

-- uma coisa em cena: um modelo (Thing: Toys.Models ou Toys.Rows) ou uma peça só (Shape, Size, Color). At = { x, y, z, rx, ry, rz }, como no Toys.Place.
-- Scale = 1 é o tamanho do desenho; Stretch = { x, y, z } estica cada eixo do modelo; Hand = At conta da mão direita dele
export type Node = {
	Key: string, At: { number }, Thing: string?, Scale: number?, Stretch: { number }?,
	Shape: string?, Size: { number }?, Color: { number }?, Neon: boolean?, Alpha: number?, Hand: boolean?,
}
export type Cue = { Key: string, At: number, What: string, X: number, Y: number, Z: number, N: number, Side: number?, Streak: number? }
export type Spot = { X: number, Y: number, Z: number, K: number, StemX: number?, StemZ: number? }

local function part(t: number, from: number, time: number): number
	return math.clamp((t - from) / time, 0, 1)
end

local function smooth(u: number): number
	return u * u * (3 - 2 * u)
end

-- passa um pouco do ponto e volta
local function over(u: number): number
	local k = u - 1
	return if u >= 1 then 1 else 1 + 2.7 * k * k * k + 1.7 * k * k
end

-- um tranco que morre: a segundos depois dele
local function jolt(a: number, rate: number, fade: number): number
	return if a <= 0 then 0 else math.exp(-fade * a) * math.sin(rate * a)
end

-- o que sai do palco: 0 = lá embaixo, 1 = no lugar. from = quando começa a subir, out = quando o jogo sai
local function risen(t: number, from: number, out: number): number
	return math.max(0, over(part(t, from, S.Rise)) - smooth(part(t, out - S.Sink, S.Sink)))
end

---------------------------------------------------------------------
-- LASER!
---------------------------------------------------------------------

-- a altura do feixe n no caminho: os que trocam deslizam de uma para a outra logo depois da FlipAt
local function beamAt(item: any, s: number): number
	local L = S.Laser
	local now = if item.Lane > 0 then L.Low else L.High
	if item.Flip then
		local before = if item.Lane > 0 then L.High else L.Low
		return before + (now - before) * smooth(math.clamp((s - P.Laser.FlipAt) / L.Slide, 0, 1))
	end
	return now
end

local function laser(game: any, presses: { any }, t: number, still: boolean): { any }
	local L, X, list = S.Laser, V.Cross, {}
	-- a faixa de pedestre onde o feixe vai passar, a mesma do PULA!: o feixe pisou nela, é a hora
	local showing = part(t, -P.Lead, 0.4) * (1 - part(t, math.min(game.Last + 0.4, Play.EndsAt(game, presses) - 0.4), 0.39))
	if showing > 0 then
		local a, b = Play.Zone(game)
		local near = false
		for _, item in game.Items do
			near = near or (t >= item.At - P.Laser.Early and t <= item.At + P.Laser.Late)
		end
		for k = 1, X.Bars do
			table.insert(list, {
				Key = "faixa" .. k, Shape = "Block", Size = { b - a, X.High, X.Width }, Color = if near then X.Now else X.Color, Neon = near, Alpha = 1 - showing * (1 - (if near then X.Fade else 0)),
				At = { (a + b) / 2, TOP + X.High / 2, (k - (X.Bars + 1) / 2) * X.Step, 0, 0, 0 },
			} :: any)
		end
	end
	for n, item in game.Items do
		local way = Play.Way(t, item, game.RunX)
		if way.S <= 0 or way.X >= V.Out then
			continue
		end
		local grow = over(part(way.S, 0, 0.12))
		local high = beamAt(item, way.S) * grow
		local past = t - Play.JudgeAt(game, item)
		local judged = if past >= 0 then Play.Judge(game, item, presses) else nil
		-- passou por ele: o feixe apaga (acertou: some no meio; errou: estoura e pisca antes)
		local light = if judged == "Hit" then 1 - part(past, 0, 0.16) elseif judged == "Miss" then (if past < L.Zap and (still or math.floor(past * 20) % 2 == 0) then 1.6 else 0) else 1
		-- a cor vai com a altura: vermelho embaixo (pula), azul em cima (abaixa)
		local share = math.clamp((beamAt(item, way.S) - L.Low) / (L.High - L.Low), 0, 1)
		local tone = if judged == "Hit" then L.Good else { L.Red[1] + (L.Blue[1] - L.Red[1]) * share, L.Red[2] + (L.Blue[2] - L.Red[2]) * share, L.Red[3] + (L.Blue[3] - L.Red[3]) * share }
		for _, k in { -1, 1 } do
			local z = k * L.Half
			table.insert(list, { Key = "pe" .. n .. k, Thing = "JogoPilar", At = { way.X, TOP, z, 0, 0, 0 }, Scale = grow } :: any)
			table.insert(list, {
				Key = "haste" .. n .. k, Shape = "Cylinder", Size = { math.max(0.1, high), L.Pole, L.Pole }, Color = L.Brass, At = { way.X, TOP + high / 2, z, 0, 0, 90 },
			} :: any)
			table.insert(list, { Key = "olho" .. n .. k, Thing = "JogoLente", At = { way.X, TOP + high, z, 0, if k > 0 then 0 else 180, 0 }, Scale = grow } :: any)
			if light > 0 then -- a luz saindo da lente, na cor do feixe
				local ball = L.Thick[3] * grow * math.min(1.3, light)
				table.insert(list, { Key = "brilho" .. n .. k, Shape = "Ball", Size = { ball, ball, ball }, Color = tone, Neon = true, At = { way.X, TOP + high, z - k * 0.36, 0, 0, 0 } } :: any)
			end
		end
		if light > 0 then
			local long, soft = 2 * L.Half - 0.5, if still then 0 else 0.03 * math.sin(t * 9 + n)
			for _, ray in { { "miolo", L.Thick[1], L.Core, 0 }, { "clarao", L.Thick[2] + soft, tone, L.Glow } } do
				table.insert(list, {
					Key = ray[1] .. n, Shape = "Cylinder", Size = { math.max(0.1, long * math.min(1, light)), ray[2] * light, ray[2] * light }, Color = ray[3],
					Neon = true, Alpha = ray[4], At = { way.X, TOP + high, 0, 0, 90, 0 },
				} :: any)
			end
			-- a luz dele na lona: diz onde o feixe está mesmo com as pernas na frente; a do de cima, que vem lá do alto, é mais fraca
			local spill = L.Spill
			local dim = 1 - (1 - (spill.Low + (spill.High - spill.Low) * share)) * math.min(1, light)
			table.insert(list, {
				Key = "luz" .. n, Shape = "Block", Size = { spill.Wide, 0.05, long * math.min(1, light) * grow + 0.05 }, Color = tone, Neon = true, Alpha = dim,
				At = { way.X, TOP + 0.055, 0, 0, 0, 0 },
			} :: any)
		end
	end
	return list
end

---------------------------------------------------------------------
-- COFRE!
---------------------------------------------------------------------

-- a porta agora: onde está o meio dela e como está virada, em graus (a conta do Toys.Place). Fechada, olha para quem corre
type Door = { X: number, Y: number, Z: number, Rx: number, Ry: number, Rz: number }

-- um ponto da porta vista de frente: right e up do meio dela, front para fora, na escala do desenho
local function leaf(door: Door, right: number, up: number, front: number): (number, number, number)
	local k = S.Safe.Size
	local rx, ry, rz = math.rad(door.Rx), math.rad(door.Ry), math.rad(door.Rz)
	local x, y, z = -right * k, up * k, -front * k
	x, y = x * math.cos(rz) - y * math.sin(rz), x * math.sin(rz) + y * math.cos(rz)
	y, z = y * math.cos(rx) - z * math.sin(rx), y * math.sin(rx) + z * math.cos(rx)
	return door.X + x * math.cos(ry) + z * math.sin(ry), door.Y + y, door.Z - x * math.sin(ry) + z * math.cos(ry)
end

-- a porta no instante age (segundos depois da última trava): incha com o ouro, salta feito rolha por cima, à esquerda dele, quica na beirada do palco e
-- fica encostada nela, balançando feito moeda. y = a altura do meio do cofre agora; sunk = quanto o cenário já desceu
local function doorAt(y: number, sunk: number, age: number, still: boolean): Door
	local K = S.Safe
	local door: Door = { X = K.X, Y = y, Z = 0, Rx = 0, Ry = -90, Rz = 0 }
	if age <= 0 then
		return door
	end
	if still then -- com "menos movimento" ela só desce, feito porta de loja
		door.X += K.Swell * part(age, K.OpenAt - 0.3, 0.3)
		door.Y -= 7 * K.Size * smooth(part(age, K.OpenAt, K.Fly))
		return door
	end
	local u = part(age, K.OpenAt, K.Fly)
	door.X += K.Swell * over(part(age, K.OpenAt - 0.32, 0.26))
	door.Rz = 5 * math.sin(age * 58) * part(age, K.OpenAt - 0.4, 0.4) * (1 - u) ^ 2
	if u > 0 then
		local L, swing = K.Land, smooth(u)
		local after = age - K.OpenAt - K.Fly
		local hop = part(after, 0, K.Hop)
		door.X += (L[1] - door.X) * u + 4 * K.Arc[1] * u * (1 - u)
		door.Y += (L[2] - sunk - door.Y) * u + 4 * K.Arc[2] * u * (1 - u) + 4 * K.Arc[3] * hop * (1 - hop)
		door.Z = L[3] * u
		local rest = math.max(0, after - K.Hop)
		door.Rx = (L[4] + 360 * K.Turns) * swing + (if after > K.Hop then 9 * math.exp(-4.5 * rest) * math.sin(rest * 21) else 0)
		door.Ry += (L[5] + 90) * swing
		door.Rz += L[6] * swing + 14 * hop * (1 - hop)
	end
	return door
end

-- os graus do ponteiro agora: parado onde a pessoa tocou, voltando para o alto e, antes de sair, um passinho para trás (é a deixa do lado)
local function handAt(game: any, run: any, t: number, still: boolean): number
	local K = S.Safe
	local lock, last = game.Items[run.Stage], run.Results[#run.Results]
	if lock and t >= run.Since then
		return Play.Pointer(lock, t - run.Since)
	end
	local age = if last then t - last.At else math.huge
	local was = if last then (last.Turn + 180) % 360 - 180 else 0
	if last and (age < K.Hold or not lock) then
		return was + (if last.Hit or still then 0 else 10 * (1 - part(age, 0, K.Hold)) * math.sin(age * 52))
	end
	return was * (1 - smooth(part(age, K.Hold, K.Back))) - (if lock then lock.Lane * K.Wind * math.sin(math.pi * part(t, run.Since - K.WindTime, K.WindTime)) else 0)
end

local function safe(game: any, presses: { any }, t: number, still: boolean): { any }
	local K, list = S.Safe, {}
	local run = Play.Run(game, presses, t)
	local ending, out = Play.OverAt(game, presses), Play.EndsAt(game, presses)
	local up = risen(t, K.From, out)
	if up <= 0 then
		return list
	end
	local last = run.Results[#run.Results]
	local age = t - ending -- desde que acabou (< 0: ainda valendo)
	local shake = if still or not last then 0 else 0.09 * jolt(t - last.At, 46, 7)
	local sunk = (1 - up) * K.Deep
	local y = TOP + K.Y - sunk + shake
	local size = K.Size
	table.insert(list, { Key = "cofre", Thing = "JogoCofre", At = { K.X, y, 0, 0, -90, 0 }, Scale = size } :: any)
	local door = doorAt(y, sunk, age, still)
	-- uma coisa presa na porta: em (right, up, front) dela, virada spin graus a mais no eixo dela
	local function pin(right: number, high: number, front: number, spin: number): { number }
		local x1, y1, z1 = leaf(door, right, high, front)
		return { x1, y1, z1, door.Rx, door.Ry, door.Rz + spin }
	end
	table.insert(list, { Key = "porta", Thing = "JogoPorta", At = pin(0, 0, 0, 0), Scale = size } :: any)
	-- o focinho é o volante: meia volta em cada trava, e duas voltas no fim
	local spin = 720 * smooth(part(age, K.OpenAt - K.Whirl, K.Whirl))
	for _, r in run.Results do
		spin += if r.Hit then 180 * smooth(part(t, r.At, 0.35)) else 0
	end
	table.insert(list, { Key = "focinho", Thing = "JogoFocinho", At = pin(0, K.Nose[1], K.Nose[2], spin), Scale = size } :: any)
	-- os olhos seguem o ponteiro, na hora do pânico arregalam e, depois do voo, rodam de tontura
	local hand = handAt(game, run, t, still)
	local dizzy = age > K.OpenAt + 0.1 and not still
	local wide = 1 + 0.22 * (if last then math.max(0, 1 - (t - last.At) / 0.5) else 0) + (if age > 0 then 0.18 else 0)
	for _, k in { -1, 1 } do
		table.insert(list, { Key = "olho" .. k, Shape = "Ball", Size = { 0.62 * wide * size, 0.7 * wide * size, 0.3 * size }, Color = { 255, 252, 244 }, At = pin(k * K.Eye[1], K.Eye[2], K.Eye[3], 0) } :: any)
		local a = if dizzy then age * 9 * k else math.rad(hand)
		table.insert(list, { Key = "pupila" .. k, Shape = "Ball", Size = { 0.3 * size, 0.34 * size, 0.16 * size }, Color = { 28, 26, 40 }, At = pin(k * K.Eye[1] + 0.13 * math.sin(a), K.Eye[2] + 0.14 * math.cos(a), K.Eye[3] + 0.13, 0) } :: any)
	end
	-- as cinco travas em volta: a que abriu recolhe e acende verde; a que emperrou acende vermelho e, no fim, espirra longe (a tela joga)
	for n = 1, #game.Items do
		local r = run.Results[n]
		local since = if r then t - r.At else 0
		if not (r and not r.Hit and age > K.OpenAt - 0.12) then
			local b = K.Bolts[n]
			local far = K.Ring[1] - (if r and r.Hit then K.Ring[2] * over(part(since, 0.05, 0.22)) else 0) + (if r and not r.Hit and not still then 0.07 * jolt(since, 60, 6) else 0)
			table.insert(list, { Key = "trava" .. n, Thing = "JogoTrava", At = pin(far * math.sin(math.rad(b)), far * math.cos(math.rad(b)), 0, b), Scale = size } :: any)
			local lamp = K.Lamp[3] * size
			table.insert(list, {
				Key = "luz" .. n, Shape = "Ball", Size = { lamp, lamp, lamp }, Neon = r ~= nil, Color = if not r then K.Dark elseif r.Hit then K.Green else K.Red,
				At = pin(K.Lamp[1] * math.sin(math.rad(b)), K.Lamp[1] * math.cos(math.rad(b)), K.Lamp[2], 0),
			} :: any)
		end
	end
	-- o verde da trava de agora, pipocando pedaço por pedaço; acertou, vira ouro e abre; errou, vermelho
	local stage, shown = run.Stage, t >= run.Since - K.Show and age < 0
	if last and t - last.At < K.Flash then -- o da que acabou de ser tocada
		stage, shown = run.Stage - 1, true
	end
	local lock = game.Items[stage]
	if shown and lock then
		local r = run.Results[stage]
		local many = math.ceil(2 * lock.Half / K.Step)
		local each = 2 * lock.Half / many
		local turn = if r then nil else (lock.Lane * hand - lock.Aim + 180) % 360 - 180
		local inside = turn ~= nil and t >= run.Since and math.abs(turn) <= lock.Half
		for i = 1, many do
			local a = lock.Lane * (lock.Aim - lock.Half + (i - 0.5) * each)
			local pop = if r then 1 - part(t, r.At + K.Flash * 0.5, K.Flash * 0.5) else over(part(t, run.Since - K.Show + i * 0.02, 0.16))
			local far = K.Track + (if r and r.Hit then 0.5 * part(t, r.At, K.Flash) else 0)
			if pop > 0.03 then
				table.insert(list, {
					Key = "verde" .. i, Shape = "Block", Size = { (2 * far * math.sin(math.rad(each / 2)) + 0.03) * size, K.Wide * pop * size, 0.14 * size }, Neon = inside or r ~= nil,
					Color = if r and r.Hit then K.Gold elseif r then K.Red elseif inside then K.Now else K.Green, At = pin(far * math.sin(math.rad(a)), far * math.cos(math.rad(a)), K.Paint, a),
				} :: any)
			end
		end
	end
	if t >= FIRST - K.Show then
		table.insert(list, { Key = "ponteiro", Thing = "JogoPonteiro", At = pin(0, 0, K.Hand, hand + 3 * spin * (if age > 0 then 1 else 0)), Scale = size * math.max(0.05, over(part(t, FIRST - K.Show, 0.2))) } :: any)
	end
	-- lá dentro: o ouro, conforme quantas abriram; sem nenhuma, só poeira e a traça (a tela solta)
	if age > K.OpenAt - 0.05 and run.Hits > 0 then
		local share = 0.5 + 0.5 * run.Hits / #game.Items
		for i, pile in K.Piles do
			if run.Hits >= pile[1] then
				table.insert(list, { Key = "monte" .. i, Thing = pile[2], At = { K.X + pile[3] * size, y + K.Floor * size, pile[4] * size, 0, -90, 0 }, Scale = share * size } :: any)
			end
		end
	end
	return list
end

---------------------------------------------------------------------
-- CHINELADA!
---------------------------------------------------------------------

function Sets.Hole(h: number): (number, number)
	local at = S.Slap.Holes[(h - 1) % 3 + 1]
	return at[1], if h <= 3 then at[2] else -at[2]
end

function Sets.Toward(row: number, side: number): number
	return math.clamp(row, -1, 1) + 2 + (if side < 0 then 3 else 0)
end

function Sets.Aim(x: number, y: number, spots: { { X: number, Y: number } }, reach: number): number?
	local best, least = nil :: number?, reach
	for h, spot in spots do
		local far = math.sqrt((spot.X - x) ^ 2 + (spot.Y - y) ^ 2)
		if far <= least then
			best, least = h, far
		end
	end
	return best
end

-- em que cabeça cada chinela acertou, e que chinela acertou cada cabeça: a conta só muda com um toque novo
local memo: { [any]: { count: number, last: any, struck: { [number]: number }, by: { [number]: number } } } = setmetatable({}, { __mode = "k" }) :: any
local function hits(game: any, presses: { any }): ({ [number]: number }, { [number]: number })
	local m = memo[game]
	if not m or m.count ~= #presses or m.last ~= presses[#presses] then
		m = { count = #presses, last = presses[#presses], struck = {}, by = {} }
		for k = 1, #presses do
			local n = Play.Struck(game, presses, k)
			if n then
				m.struck[k], m.by[n] = n, k
			end
		end
		memo[game] = m
	end
	return m.struck, m.by
end

-- quanto a cabeça n está para fora (0 = nada, 1 = inteira) e há quanto tempo a chinela bateu nela (nil = não bateu)
local function headAt(game: any, presses: { any }, by: { [number]: number }, n: number, t: number): (number, number?)
	local K, item = S.Slap, game.Items[n]
	local up = over(part(t, item.At - 0.05, K.Out))
	local press = if by[n] then presses[by[n]] else nil
	local hit = if press then press.T + K.Fly else nil
	if hit and t >= hit then
		local stay = if item.Bad then K.Bite else K.Stun
		return up * (1 - smooth(part(t, hit + stay, K.Down))), t - hit
	end
	if hit then
		return up, nil -- a chinela já está no ar: ele espera por ela
	end
	return up * (1 - smooth(part(t, item.At + item.Stay - K.Down * 0.6, K.Down))), nil
end

local function slap(game: any, presses: { any }, t: number, still: boolean): { any }
	local K, list = S.Slap, {}
	local struck, by = hits(game, presses)
	local out = Play.EndsAt(game, presses)
	local lid: { [number]: number } = {}
	for n, item in game.Items do
		local warn = item.At - K.Warn
		if t < warn or t > item.At + item.Stay + K.Bite + K.Down + 0.1 then
			continue
		end
		local h, up, bump = item.Lane, headAt(game, presses, by, n, t)
		local x, z = Sets.Hole(h)
		local side = math.sign(z)
		if t < item.At - 0.05 then -- a deixa: a tampa treme
			lid[h] = if still then 4 else 3.5 + 3.5 * math.sin(t * 58) * part(t, warn, K.Warn)
			continue
		end
		lid[h] = K.Lid * math.min(1, up * 1.15)
		if up <= 0.02 then
			continue
		end
		local tall = if item.Bad then K.High[2] else K.High[1] -- o busto sai do buraco: o pé dele é a beirada
		local flat = if bump and not item.Bad then 1 - 0.42 * math.exp(-7 * bump) * math.cos(bump * 24) else 1 - 0.2 * jolt(t - item.At, 22, 6)
		-- olha para quem corre, meio de lado; procura para um lado e para o outro; e balança depois da pancada
		local look = if item.Bad then 16 * math.sin(t * 16) else 20 * math.sin((t - item.At) * 6 + n)
		local tilt = if bump and not item.Bad then 22 * math.exp(-3 * bump) * math.cos(bump * 17) else 0
		table.insert(list, {
			Key = "cara" .. n, Thing = if item.Bad then "CaraCaramelo" else item.Thing, Stretch = { 1 / math.sqrt(flat), flat, 1 / math.sqrt(flat) },
			At = { x, -tall * (1 - up), z, 0, -90 + side * 24 + (if still then 0 else look), if still then 0 else tilt * side },
		} :: any)
		if bump and not item.Bad and bump < K.Stars then
			table.insert(list, { Key = "estrela" .. n, Thing = "Estrela", Scale = 1.15 * over(part(bump, 0, 0.12)) * (1 - part(bump, K.Stars - 0.12, 0.12)) + 0.02, At = { x + 0.9, tall + 0.5, z, 0, 90, 40 * bump } } :: any)
		end
	end
	for h = 1, K.Many do
		local x, z = Sets.Hole(h)
		local side, a = math.sign(z), math.rad(lid[h] or 0)
		local grow = risen(t, K.From + 0.07 * h, out - 0.05 * h)
		if grow > 0.03 then
			table.insert(list, { Key = "bueiro" .. h, Thing = "JogoBueiro", Scale = grow, At = { x, 0, z, 0, 0, 0 } } :: any)
			table.insert(list, {
				Key = "tampa" .. h, Thing = "JogoTampa", Scale = grow,
				At = { x, K.Rim + K.R * grow * math.sin(a), z + side * K.R * grow * (1 - math.cos(a)), side * math.deg(a), if side > 0 then 0 else 180, 0 },
			} :: any)
		end
	end
	-- as chinelas: na mão, no ar, grudada na cara de quem levou, na boca do caramelo ou quicando para fora
	local last = presses[#presses]
	local free = 0
	for k, press in presses do
		local a, n = t - press.T, struck[k]
		if a < 0 then
			continue
		end
		free = press.T + (if n then P.Slap.Quick else P.Slap.Lost)
		local x, z = Sets.Hole(press.V)
		local side = math.sign(z)
		local x0, y0, z0 = game.RunX - 0.4, TOP + K.Hand, side * 0.9
		local x1, y1, z1 = x + 0.5, (if n then K.High[if game.Items[n].Bad then 2 else 1] - 0.5 else 0.5), z - side * 0.2
		local at: { number }?
		if a < K.Fly then
			local u = a / K.Fly
			at = { x0 + (x1 - x0) * u, y0 + (y1 - y0) * u + K.Arc * 4 * u * (1 - u), z0 + (z1 - z0) * u, 0, 1080 * u, 70 * (1 - u) }
		elseif n then
			local up, bump = headAt(game, presses, by, n, t)
			if up > 0.05 and bump then
				local dog = game.Items[n].Bad
				at = { x + (if dog then 1.55 else 0.75), (K.High[if dog then 2 else 1] - (if dog then 1.15 else 0.35)) * up - (1 - up) * 1.2, z, if dog then 0 else 62, if dog then 0 else 90, if dog then 8 * math.sin(t * 16) else 0 }
			end
		else
			local b = a - K.Fly
			if b < K.Bounce then
				at = { x1 + 2 * b, y1 + 15 * b - 34 * b * b, z1 + side * 5 * b, 700 * b, 200 * b, 0 }
			end
		end
		if at then
			table.insert(list, { Key = "chinela" .. k, Thing = "Chinelo", Scale = K.Slipper, At = at } :: any)
		end
	end
	if t >= FIRST - 1.2 and t >= free and t < Play.OverAt(game, presses) + 0.2 and not (last and t < last.T) then
		table.insert(list, { Key = "namao", Thing = "Chinelo", Scale = K.Slipper * 0.8 * math.max(0.05, over(part(t, math.max(free, FIRST - 1.2), 0.14))), At = { 0, -0.35, -0.5, 0, 0, 0 }, Hand = true } :: any)
	end
	return list
end

---------------------------------------------------------------------
-- PILHA!
---------------------------------------------------------------------

function Sets.Lift(game: any, presses: { any }, t: number): number
	if game.Kind ~= "Stack" then
		return 0
	end
	local K, lift = S.Stack, 0
	for _, floor in Play.Run(game, presses, t).Floors do
		lift += K.High * smooth(part(t, floor.At + K.Fall, 0.45))
	end
	return lift
end

-- a altura do andar n (o pé dele) e a da ponta do guindaste
local function floorAt(n: number): number
	return S.Stack.Bed + (n - 1) * S.Stack.High
end

local function hookAt(lift: number): number
	local K = S.Stack
	return K.Bed + lift + K.Clear + K.High + K.Rope
end

-- a sacola do andar n: a verde e a clara, uma em cima da outra, para dar para contar a pilha
local function sack(n: number): string
	return if n % 2 == 1 then "JogoSacola" else "JogoSacolaB"
end

local function stack(game: any, presses: { any }, t: number, still: boolean): { any }
	local K, list = S.Stack, {}
	local run = Play.Run(game, presses, t)
	local out = Play.EndsAt(game, presses)
	local up = risen(t, K.From, out)
	if up <= 0 then
		return list
	end
	local sunk = -(1 - up) * K.Deep
	local cx, cz = K.At[1], K.At[2]
	local lift = Sets.Lift(game, presses, t)
	-- o caminhãozinho afunda na mola a cada sacola que cai nele
	local dip = 0
	for _, floor in run.Floors do
		local a = t - floor.At - K.Fall
		if a > 0 and a < 0.8 then
			dip = -0.16 * math.exp(-6 * a) * math.cos(a * 20)
		end
	end
	if still then
		dip = 0
	end
	table.insert(list, { Key = "caminhao", Thing = "JogoCaminhao", At = { cx, sunk + dip, cz, 0, 0, 0 } } :: any)
	local tip = hookAt(lift) + sunk
	table.insert(list, { Key = "guindaste", Thing = "JogoGuindaste", At = { cx, tip, cz, 0, 0, 0 } } :: any)
	-- os andares: cada um amassa e volta quando cai; a pilha inteira dá uma balançada que morre logo
	local last = run.Results[#run.Results]
	local sway = if last and last.Hit and not still then math.clamp(last.Off - (if #run.Floors > 1 then run.Floors[#run.Floors - 1].X else 0), -1, 1) * 0.12 * jolt(t - last.At - K.Fall, 13, 5) else 0
	for n, floor in run.Floors do
		local a = t - floor.At - K.Fall
		if a >= 0 then
			local flat = if still then 1 else 1 - 0.3 * math.exp(-8 * a) * math.cos(a * 22)
			table.insert(list, {
				Key = "andar" .. n, Thing = sack(n), Stretch = { floor.W / K.Wide, flat, 1 + (1 - flat) * 0.4 },
				At = { cx + floor.X + sway * n, sunk + dip + floorAt(n), cz, 0, 0, 0 },
			} :: any)
			if floor.Perfect and a < K.Shine then -- encaixou: um anel de luz abre em volta
				local u = a / K.Shine
				table.insert(list, {
					Key = "brilho" .. n, Shape = "Block", Size = { floor.W + 0.3 + 1.6 * u, 0.1, K.Thick + 0.3 + 1.6 * u }, Color = K.Gold, Neon = true, Alpha = 0.25 + 0.75 * u,
					At = { cx + floor.X, sunk + floorAt(n) + 0.05, cz, 0, 0, 0 },
				} :: any)
			end
		end
	end
	-- o que caiu: o pedaço que sobrou para fora, ou a sacola inteira que errou o caminhão
	local floors = 0
	for n, r in run.Results do
		local a = t - r.At
		local base = sunk + floorAt(floors + 1)
		if a < K.Fall then -- ainda no ar
			local u = a / K.Fall
			table.insert(list, { Key = "caindo", Thing = sack(floors + 1), Stretch = { r.W / K.Wide, 1 + 0.12 * u, 1 }, At = { cx + r.Off, base + K.Clear * (1 - u * u), cz, 0, 0, 0 } } :: any)
		elseif r.Cut ~= 0 and a - K.Fall < K.Gone then
			local b, side, wide = a - K.Fall, math.sign(r.Cut), math.abs(r.Cut)
			local x = if r.Hit then r.Off + side * (r.W - wide) / 2 else r.Off
			local y = base + 5 * b - 38 * b * b
			local low = 0.1
			if y < low then
				y = low
			end
			table.insert(list, {
				Key = "resto" .. n, Thing = sack(floors + 1), Stretch = { math.max(0.12, wide / K.Wide), 1, 1 }, Scale = math.max(0.05, 1 - part(b, K.Gone - 0.2, 0.2)),
				At = { cx + x + side * (0.3 + 4.5 * b), y, cz + 2.2 * b, 0, 0, -side * 300 * math.min(b, 0.55) },
			} :: any)
		end
		floors += if r.Hit then 1 else 0
	end
	-- a sacola no gancho, balançando
	local item = game.Items[run.Stage]
	if item and t >= run.Since - K.Show and t < Play.OverAt(game, presses) then
		local wide = if run.Floors[#run.Floors] then run.Floors[#run.Floors].W else P.Stack.Wide
		if run.Streak >= P.Stack.Streak then
			wide = math.min(P.Stack.Wide, wide + P.Stack.Grow)
		end
		local x = Play.Swing(item, t - run.Since)
		local down = math.sqrt(K.Rope * K.Rope - x * x)
		local grow = over(part(t, run.Since - K.Show, 0.25))
		local lean = math.deg(math.asin(x / K.Rope))
		table.insert(list, { Key = "corda", Shape = "Cylinder", Size = { K.Rope, 0.14, 0.14 }, Color = K.Cable, At = { cx + x / 2, tip - down / 2, cz, 0, 0, 90 + lean } } :: any)
		table.insert(list, { Key = "gancho", Shape = "Ball", Size = { 0.5, 0.5, 0.5 }, Color = K.Hook, At = { cx + x, tip - down, cz, 0, 0, lean } } :: any)
		table.insert(list, {
			Key = "sacola", Thing = sack(#run.Floors + 1), Stretch = { math.max(0.05, wide / K.Wide * grow), math.max(0.05, grow), math.max(0.05, grow) },
			At = { cx + x + K.High * math.sin(math.rad(lean)), tip - down - K.High * math.cos(math.rad(lean)), cz, 0, 0, lean },
		} :: any)
	end
	return list
end

local SCENE: { [string]: any } = { Laser = laser, Safe = safe, Slap = slap, Stack = stack }

function Sets.Scene(game: any, presses: { any }, t: number, still: boolean?): { Node }
	local draw = SCENE[game.Kind]
	return if draw then draw(game, presses, t, still == true) else {}
end

---------------------------------------------------------------------
-- O que acontece uma vez só
---------------------------------------------------------------------

local function add(list: { any }, key: string, at: number, what: string, x: number, y: number, z: number, n: number, side: number?, streak: number?)
	table.insert(list, { Key = key, At = at, What = what, X = x, Y = y, Z = z, N = n, Side = side, Streak = streak } :: any)
end

local CUES: { [string]: (any, { any }) -> { any } } = {
	Laser = function(game, presses)
		local list = {}
		for k, press in presses do
			add(list, "toque" .. k, press.T, if press.V > 0 then "Jump" else "Duck", game.RunX, TOP, 0, k)
		end
		for n, item in game.Items do
			local what = Play.Judge(game, item, presses)
			add(list, "coisa" .. n, Play.JudgeAt(game, item), if what == "Hit" then "Hit" else "Zap", game.RunX, TOP + (if item.Lane > 0 then S.Laser.Low else S.Laser.High), 0, n)
		end
		return list
	end,
	Safe = function(game, presses)
		local K, list = S.Safe, {}
		local run, ending = Play.Run(game, presses), Play.OverAt(game, presses)
		local shut = doorAt(TOP + K.Y, 0, 0, true)
		for n, r in run.Results do
			local a = math.rad(r.Turn)
			local x, y, z = leaf(shut, K.Track * math.sin(a), K.Track * math.cos(a), K.Hand)
			add(list, "trava" .. n, r.At, if r.Hit then "Hit" else "Miss", x, y, z, n)
		end
		if game.Items[run.Stage] == nil or #presses > 0 then
			for n, r in run.Results do
				if not r.Hit then
					local b = math.rad(K.Bolts[n])
					local x, y, z = leaf(shut, K.Ring[1] * math.sin(b), K.Ring[1] * math.cos(b), 0.3)
					add(list, "solta" .. n, ending + K.OpenAt - 0.12, "Bolt", x, y, z, n)
				end
			end
			add(list, "abre", ending + K.OpenAt + 0.02, if run.Hits > 0 then "Burst" else "Moth", K.X + 0.6, TOP + K.Y - 0.6, 0, run.Hits)
			add(list, "cai", ending + K.OpenAt + K.Fly, "Clang", K.Land[1], 0.4, K.Land[3], run.Hits)
		end
		return list
	end,
	Slap = function(game, presses)
		local K, list = S.Slap, {}
		local struck = hits(game, presses)
		for k, press in presses do
			local n, x, z = struck[k], Sets.Hole(press.V)
			add(list, "joga" .. k, press.T, "Throw", game.RunX, TOP + K.Hand, 0, k, math.sign(z))
			add(list, "bate" .. k, press.T + K.Fly, if not n then "Lost" elseif game.Items[n].Bad then "Dog" else "Hit", x, if n then K.High[1] else 0.3, z, k, math.sign(z))
		end
		return list
	end,
	Stack = function(game, presses)
		local K, list = S.Stack, {}
		local floors, streak = 0, 0
		for n, r in Play.Run(game, presses).Results do
			streak = if r.Perfect then streak + 1 else 0
			add(list, "solta" .. n, r.At, "Drop", game.RunX, TOP, 0, n)
			add(list, "cai" .. n, r.At + K.Fall, if r.Perfect then "Perfect" elseif r.Hit then "Hit" else "Miss", K.At[1] + r.Off, floorAt(floors + 1), K.At[2], n, nil, streak)
			floors += if r.Hit then 1 else 0
		end
		return list
	end,
}

function Sets.Cues(game: any, presses: { any }): { Cue }
	local make = CUES[game.Kind]
	local list = if make then make(game, presses) else {}
	table.sort(list, function(a, b)
		return a.At < b.At
	end)
	return list
end

function Sets.Score(game: any, presses: { any }, t: number): number
	local good, bad = 0, 0
	if game.Kind == "Slap" then -- a chinela tem de chegar
		for k, n in hits(game, presses) do
			if t >= presses[k].T + S.Slap.Fly then
				good += if game.Items[n].Bad then 0 else 1
				bad += if game.Items[n].Bad then 1 else 0
			end
		end
	elseif game.Kind == "Stack" then -- e a sacola, de cair
		for _, r in Play.Run(game, presses, t).Results do
			good += if r.Hit and t >= r.At + S.Stack.Fall then 1 else 0
		end
	else
		return Play.Score(game, Play.Tally(game, presses, t))
	end
	return math.max(0, good - bad)
end

function Sets.Board(game: any, presses: { any }, t: number, aspect: number, look: number?): Spot
	if game.Kind == "Stack" then -- pendurado no guindaste: sobe com ele
		local K = S.Stack
		local up = risen(t, K.From, Play.EndsAt(game, presses))
		local spot = if aspect < 1 then K.Sign[2] else K.Sign[1]
		return { X = K.At[1] + spot[1], Y = hookAt(Sets.Lift(game, presses, t)) - (1 - up) * K.Deep + spot[2], Z = K.At[2] + spot[3], K = spot[4] or 1 }
	end
	local camera = Play.Spot(game.Kind, aspect)
	local at, side = camera.Board, if camera.Yaw == 0 then 1 else (look or 1) -- quem vê por trás tem o placar sempre à direita
	local post = camera.Post or (if aspect < 1 then V.Board.PostUp else V.Board.Post)
	return { X = at[1], Y = TOP + at[2], Z = at[3] * side, K = at[4], StemX = post[1], StemZ = post[2] * side }
end

function Sets.Grip(k: number, along: number): number
	return -(0.12 + V.Board.Thick * 0.8) * k - V.Board.Post[3] / 2 * math.sqrt(math.max(0, 1 - along * along))
end

return Sets
