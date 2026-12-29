--[[
	HudLayout (ModuleScript em ReplicatedStorage > Shared): onde fica cada coisa da tela do jogo, em pixels da tela. Puro: o Hud, a WeaponBar, a
	EscapeBar, a barra da esteira e os testes usam as mesmas contas. A regra: o meio da tela é do jogo e a tela é limpa. Do lado esquerdo ficam DOIS
	botões pequenos, um do lado do outro: o do MENU (tudo o que abre tela mora dentro dele) e o da LOJA; embaixo deles, a velocidade e o dinheiro. No
	alto, um recado por vez; no pé, as armas, com a bolsinha dos decodificadores no fim do cinto.
	  HudLayout.Of(tela) -> os lugares { X, Y, W, H } (o canto de cima à esquerda e o tamanho): Menu e Store (os quadrados), Row (os dois com os nomes),
	  Stats, Breath, Tokens, Dock, Pouch; Word = a altura do nome dos botões; e CenterTop. Upright = o celular em pé. A tela:
	      W, H     o tamanho em pixels           Touch  celular ou tablet (o direcional e o pulo do Roblox moram embaixo)
	      Scale    a escala da interface         Inset  a barra do Roblox no topo
	      Dock     a altura do que está no meio de baixo (as armas ou a barra da esteira), 0 = nada; DockW, a largura
	      Pouch    a bolsinha dos decodificadores no fim do cinto (HudLayout.Belt); nil = não está na tela
	Computador: os botões em cima do canto do dinheiro (o canto de cima da tela é do bate-papo do Roblox).
	Toque: o dinheiro fica em cima do direcional, que o dedo cobre, e os botões em cima do dinheiro. Com o celular em pé, as armas sobem para cima do
	direcional e do pulo, o dinheiro fica em cima das armas e a bolsinha, que não cabe no cinto, na ponta direita, em cima dele.
	  HudLayout.Belt(tela, armas, tipos) -> a largura do cinto com a bolsinha no fim, e a bolsinha: a largura dela, quantos tipos de decodificador ela
	                            mostra e se está em cima da ponta do cinto (Up). Um tipo só cabe num lugar de arma. Falta espaço? Ela mostra menos tipos (o
	                            melhor fica) e, se nem assim couber, sobe
	  HudLayout.Page(tela, armas, vista) -> as armas de `a` até `b` que o cinto mostra com a de número `vista` nele, e se ele tem páginas. Cabem todas? Vão
	                            todas. Não cabem (dez armas no celular)? Ele fica sempre cheio, e o último lugar é a seta que vira a página
	  HudLayout.Beside(tela, w, corpo) -> o X de um cartãozinho de w pixels do lado esquerdo do boneco (`corpo` = do meio da tela até ele), no celular
	                            deitado. Ali ele pisa nos dois botões ou no dinheiro? Chega mais perto do boneco. Nem assim (o celular estreito)? Fica no
	                            lugar da LOJA, que sai enquanto ele está na tela (o Hud cuida disso)
	  HudLayout.Hit(a, b)    -> um lugar pisa no outro?
	  HudLayout.Stacked(tela) -> os botões tomam a lateral inteira? Não mais: do lado esquerdo está livre tudo o que fica em cima do Menu (Row)
	  HudLayout.Attack(tela) -> o quadrado do botão de atacar (só no toque), em cima do pulo do Roblox
	  HudLayout.Race(tela)   -> o cartão da corrida (o último minuto): no toque, na ponta direita da faixa da barra do Roblox (o lugar do relógio do
	                            canto, que sai); no computador, embaixo à direita, em cima dos botões da fuga (o alto é da lista de jogadores)
	  HudLayout.RaceWatch(tela) -> a altura do cronômetro da corrida, no alto do meio
	  HudLayout.Thumbs(tela) -> a faixa do pé da tela em que os dedos moram (só no toque)
	  HudLayout.Escape(tela) -> os botões da fuga: o recuo da direita e o de baixo, em pixels, e se ficam um em cima do outro (celular em pé: ali o
	                            boneco enche o meio da tela); HudLayout.EscapeRect(tela, quantos) é o lugar que eles ocupam
	  HudLayout.Plate(tela, pe, w, h) -> uma placa de w x h (na tela de referência) com o pé em `pe` pixels: onde fica o meio dela, em pixels, e quanto ela
	                            encolhe. No meio da tela; se ali encosta no botão de atacar ou nos da fuga (celular em pé), vai para a esquerda deles
	  HudLayout.Toast(tela, w, letras) -> a caixa do aviso curto do alto, na tela de referência, e quantos segundos ele fica. w = a largura do texto numa
	                            linha, com a letra em Config.UI.Toast.Letter
]]

local Config = require(script.Parent.Config)

local HudLayout = {}

HudLayout.Tv = 0.045 -- no console, esta parte de cada lado da tela fica sem nada: há TV que corta as beiradas

export type Pouch = { W: number, Kinds: number, Up: boolean }
export type Screen = { W: number, H: number, Touch: boolean, Scale: number, Inset: number, Dock: number, DockW: number, Pouch: Pouch?, Edge: { number }? } -- Edge (x, y): no console, a beirada que a TV pode cortar
export type Rect = { X: number, Y: number, W: number, H: number }

local L = Config.UI.Hud
local B = Config.UI.Menu.Button

-- o pulo e o direcional do Roblox: pequenos na tela de até 500 px no lado menor
local function compact(s: Screen): boolean
	return math.min(s.W, s.H) <= Config.UI.Escape.SmallScreen
end

-- o tamanho de cada arma: no toque ele cresce até ter TouchPx na tela
function HudLayout.Slot(touch: boolean, scale: number): number
	local W = Config.UI.Weapons
	return if touch then math.max(W.Slot, math.ceil(W.TouchPx / scale)) else W.Slot
end

function HudLayout.DockWidth(slots: number, touch: boolean, scale: number): number
	return if slots > 0 then slots * HudLayout.Slot(touch, scale) + (slots - 1) * Config.UI.Weapons.Gap else 0
end

local function rect(x: number, y: number, w: number, h: number): Rect
	return { X = x, Y = y, W = w, H = h }
end

local function edge(s: Screen): (number, number)
	return if s.Edge then s.Edge[1] else 0, if s.Edge then s.Edge[2] else 0
end

local function upright(s: Screen): boolean -- o celular em pé
	return s.Touch and s.H > s.W and compact(s)
end

-- o que fica livre de cada lado do cinto: no computador, o do dinheiro ou o dos botões da fuga, o que for maior; deitado, o do direcional e o do pulo
local function beside(s: Screen): number
	if s.Touch then
		return if compact(s) then L.Stick.SmallW else L.Stick.BigW
	end
	return math.max((L.Margin + L.W + L.Gap) * s.Scale, s.W - HudLayout.EscapeRect(s, 3).X + L.Gap * s.Scale)
end

function HudLayout.Page(s: Screen, weapons: number, look: number): (number, number, boolean)
	local W, k = Config.UI.Weapons, s.Scale
	local side = if upright(s) then L.Margin * k else beside(s)
	local room = math.max(3, math.floor(((s.W - 2 * side) / k + W.Gap) / (HudLayout.Slot(s.Touch, k) + W.Gap)))
	if weapons <= room then
		return 1, weapons, false
	end
	local each = room - 1
	local first = math.min((math.max(look, 1) - 1) // each * each + 1, weapons - each + 1)
	return first, first + each - 1, true
end

function HudLayout.Belt(s: Screen, weapons: number, kinds: number): (number, Pouch?)
	local W = Config.UI.Weapons
	local k = s.Scale
	local belt = HudLayout.DockWidth(weapons, s.Touch, k)
	if kinds <= 0 then
		return belt, nil
	end
	local slot, tall = HudLayout.Slot(s.Touch, k), upright(s)
	-- o espaço que ela pode tomar, em medidas do desenho: no cinto, o que sobra entre o dinheiro (ou o direcional) e o pulo; em pé, a faixa do dinheiro
	local side = beside(s)
	local free = if tall then s.W / k - 2 * L.Margin - L.Touch.W - L.BreathW - 2 * L.Gap else (s.W - 2 * side) / k - (if belt > 0 then belt + W.Gap else 0)
	local shown = math.min(kinds, #W.Pouch.Wide)
	while shown > 1 and slot * W.Pouch.Wide[shown] > free do
		shown -= 1
	end
	-- no computador com o cinto cheio, ela sobe com todos os tipos em vez de esconder algum
	local lift = not s.Touch and belt > 0 and shown < math.min(kinds, #W.Pouch.Wide)
	if lift then
		shown = math.min(kinds, #W.Pouch.Wide)
	end
	local wide = math.floor(slot * W.Pouch.Wide[shown])
	local up = tall or lift or (belt > 0 and wide > free)
	return if up then belt elseif belt > 0 then belt + W.Gap + wide else wide, { W = wide, Kinds = shown, Up = up }
end

function HudLayout.Of(s: Screen): any
	local k, m = s.Scale, L.Margin
	local ex, ey = edge(s)
	local narrow = upright(s)
	-- embaixo de tudo: com o celular em pé, a pilha do meio fica em cima do direcional e do pulo
	local foot = if narrow then L.AboveThumbs else m * k + ey
	local dock = rect((s.W - s.DockW * k) / 2, s.H - foot - s.Dock * k, s.DockW * k, s.Dock * k)
	local above = if s.Dock > 0 then dock.Y - L.Gap * k else s.H - foot
	local stats: Rect
	if s.Touch then
		local h = L.Touch.StatsH * k
		local stick = s.H - (if compact(s) then L.Stick.Small else L.Stick.Big)
		stats = rect(m * k, (if narrow then math.min(stick, above) else stick) - h, L.Touch.W * k, h)
	else
		stats = rect(m * k + ex, s.H - (m + L.StatsH) * k - ey, L.W * k, L.StatsH * k)
	end
	-- os dois botões, com o nome embaixo de cada um: no celular, sempre do mesmo tamanho; no resto, crescem com a tela
	local side = if s.Touch and compact(s) then B.Small else B.Size * math.max(1, k)
	local word, apart = math.max(B.Word * k, B.WordPx), B.Gap * math.max(1, k)
	local row = rect(m * k + ex, stats.Y - B.Lift - word + B.Over - side, 2 * side + apart, side + word - B.Over)
	local menu, store = rect(row.X, row.Y, side, side), rect(row.X + side + apart, row.Y, side, side)
	-- a bolsinha: no fim do cinto ou, sem lugar, em cima da ponta dele (em pé, na beirada direita da tela)
	local slot, bag = HudLayout.Slot(s.Touch, k) * k, if s.Pouch then s.Pouch.W * k else 0
	local lifted = narrow or (s.Pouch ~= nil and s.Pouch.Up)
	local pouch = rect((if narrow then s.W - m * k else dock.X + dock.W) - bag, (if lifted then above else dock.Y + dock.H) - slot, bag, slot)
	-- o fôlego: no meio, em cima das armas; em pé, entre o dinheiro e a bolsinha
	local free = if bag > 0 then L.Gap * k else 0
	local breath = rect(if narrow then pouch.X - free - L.BreathW * k else (s.W - L.BreathW * k) / 2, above - L.TubeH * k, L.BreathW * k, L.TubeH * k)
	-- as peças, que aparecem um instante: do lado dos botões; em pé, mais embaixo, que ali do lado já é o meio da tela
	local th = L.CounterH * k
	local tokens = rect(math.max(row.X + row.W, stats.X + stats.W) + L.Gap * k, if narrow then row.Y + row.H - th / 3 else menu.Y + (side - th) / 2, L.TokensW * k, th)
	return {
		Dock = dock, Pouch = pouch, Stats = stats, Breath = breath, Tokens = tokens, Menu = menu, Store = store, Row = row, Word = word, Upright = narrow,
		Ledge = if narrow then stats.Y else nil, -- até onde sobe a pilha de baixo, quando o dinheiro também está nela
		CenterTop = s.Inset + Config.UI.Toast.Margin + ey, -- o topo do meio
	}
end

function HudLayout.Beside(s: Screen, w: number, body: number): number
	local at = HudLayout.Of(s)
	local x = s.W / 2 - body * s.Scale - w
	local free = math.max(at.Row.X + at.Row.W, at.Stats.X + at.Stats.W) + L.Gap * s.Scale
	return if x < free and free + w <= s.W / 2 - L.Near * s.Scale then free else x
end

function HudLayout.Hit(a: Rect, b: Rect): boolean
	return a.X < b.X + b.W and b.X < a.X + a.W and a.Y < b.Y + b.H and b.Y < a.Y + a.H
end

-- quem pergunta é o que mora do lado esquerdo e quer saber se desvia para o lado ou para cima deles (o quadro dos jogos da esteira)
function HudLayout.Stacked(_: Screen): boolean
	return false
end

function HudLayout.Attack(s: Screen): Rect
	local A = Config.UI.Attack
	local at = if compact(s) then A.Small else A.Big
	return rect(s.W - at.Right - at.Px, s.H - at.Bottom - at.Px - (if upright(s) then A.Tall else 0), at.Px, at.Px)
end

function HudLayout.Race(s: Screen): Rect
	local R = Config.UI.Race
	local right = s.W - L.Margin * s.Scale - (edge(s))
	local k = if s.Touch then math.min(s.Scale, (s.Inset - 2 * R.Drop) / R.H, (right - R.Free) / R.W) else s.Scale
	local w, h = R.W * k, R.H * k
	local top = if s.Touch then R.Drop else HudLayout.EscapeRect(s, 3).Y - R.Gap * k - h
	return rect(right - w, top, w, h)
end

function HudLayout.RaceWatch(s: Screen): number
	local top = Config.UI.Race.Watch
	local _, ey = edge(s)
	return (if s.W >= top.Wide then top.Top else s.Inset + top.Top) + ey
end

-- a faixa do pé da tela em que os dedos moram no toque: o direcional e o pulo do Roblox
function HudLayout.Thumbs(s: Screen): Rect
	local high = if compact(s) then L.Stick.Small else L.Stick.Big
	return rect(0, s.H - high, s.W, high)
end

function HudLayout.Escape(s: Screen): (number, number, boolean)
	local E = Config.UI.Escape
	if not s.Touch then
		local ex, ey = edge(s)
		return E.Right + ex, E.Bottom + ey, false
	end
	local tall = compact(s) and s.H > s.W
	local at = if tall then E.TouchTall elseif compact(s) then E.TouchSmall else E.TouchBig
	return at[1], at[2], tall
end

-- o lugar que os botões da fuga ocupam com `count` deles à mostra
function HudLayout.EscapeRect(s: Screen, count: number): Rect
	local E = Config.UI.Escape
	local right, bottom, tall = HudLayout.Escape(s)
	local k = s.Scale * (if s.Touch then E.TouchMul else 1)
	local long, wide = (count * E.Size + (count - 1) * E.Gap) * k, E.Size * k
	if tall then
		long, wide = wide, long
	end
	return rect(s.W - right - long, s.H - bottom - wide, long, wide)
end

function HudLayout.Plate(s: Screen, foot: number, w: number, h: number): (number, number)
	local k, m = s.Scale, L.Margin * s.Scale
	local right = s.W - m
	if s.Touch then
		for _, r in { HudLayout.Attack(s), HudLayout.EscapeRect(s, 3) } do
			if r.Y < foot and r.Y + r.H > foot - h * k and r.X > s.W / 2 then
				right = math.min(right, r.X - L.Gap * k)
			end
		end
	end
	local mul = math.min(1, (right - m) / (w * k))
	return math.min(s.W / 2, right - w * k * mul / 2), mul
end

function HudLayout.Toast(s: Screen, wide: number, letters: number): (number, number, number)
	local T = Config.UI.Toast
	if wide * 1.02 + T.Pad <= T.Width then -- (na letra pequena o Roblox arredonda para mais)
		return T.Width, T.Height, T.Duration
	end
	-- a segunda linha, com a letra do tamanho da do aviso curto. O que passa da metade é a folga da palavra que não coube na primeira
	local line = wide * (T.Height - 18) / T.Letter * 0.58 + T.Pad
	return math.clamp(line, T.Width, math.min(T.Wide, s.W / s.Scale - 2 * T.Margin)), T.Tall, T.Duration + letters / T.Slow
end

return HudLayout
