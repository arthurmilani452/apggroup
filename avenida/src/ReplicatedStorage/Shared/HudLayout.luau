--[[
	HudLayout (ModuleScript em ReplicatedStorage > Shared): onde fica cada coisa da tela do jogo, em pixels da tela. Puro: o Hud, a WeaponBar, a
	EscapeBar, a barra da esteira e os testes usam as mesmas contas. A regra: o meio da tela é do jogo. Na lateral esquerda, os botões um embaixo do
	outro (a Base primeiro), com os pequenos do lado, e, no canto de baixo, a velocidade e o dinheiro. No alto, um recado por vez; no pé, as armas.
	Em cima da velocidade mora a linha do próximo prêmio (NextPrize), menor que os dois. Ela nunca empurra nada: no computador o lugar dela fica guardado
	entre os botões e a velocidade; no celular, se falta espaço (Prize = nil), quem não aparece é ela.
	  HudLayout.Of(tela) -> os lugares { X, Y, W, H } (o canto de cima à esquerda e o tamanho): Menu, Prize, Stats, Friend, Breath, Tokens, Dock; e CenterTop.
	  Friend é o mais longe que o lugar do amigo vai (ele anda com o tamanho do dinheiro); nil = o que está embaixo no meio chega até ele. A tela:
	      W, H     o tamanho em pixels           Touch  celular ou tablet (o direcional e o pulo do Roblox moram embaixo)
	      Scale    a escala da interface         Inset  a barra do Roblox no topo
	      Menu     quantos botões grandes        Small  quantos pequenos
	      Dock     a altura do que está no meio de baixo (as armas ou a barra da esteira), 0 = nada; DockW, a largura
	Computador: os botões em pé logo em cima do canto do dinheiro (o canto de cima da tela é do bate-papo do Roblox).
	Toque: os botões começam embaixo da barra do Roblox e o dinheiro fica em cima do direcional, que o dedo cobre. Com o celular em pé, os botões
	vão deitados no alto (sobra largura e os recados do meio ficam embaixo deles), as armas sobem para cima do direcional e do pulo, e o dinheiro
	fica em cima das armas.
	  HudLayout.Attack(tela) -> o quadrado do botão de atacar (só no toque), em cima do pulo do Roblox
	  HudLayout.Race(tela)   -> o cartão da corrida (o último minuto): no toque, na ponta direita da faixa da barra do Roblox (o lugar do relógio do
	                            canto, que sai); no computador, embaixo à direita, em cima dos botões da fuga (o alto é da lista de jogadores)
	  HudLayout.RaceWatch(tela) -> a altura do cronômetro da corrida, no alto do meio
	  HudLayout.Thumbs(tela) -> a faixa do pé da tela em que os dedos moram (só no toque)
	  HudLayout.Escape(tela) -> os botões da fuga: o recuo da direita e o de baixo, em pixels, e se ficam um em cima do outro (celular em pé: ali o
	                            boneco enche o meio da tela); HudLayout.EscapeRect(tela, quantos) é o lugar que eles ocupam
	  HudLayout.Plate(tela, pe, w, h) -> uma placa de w x h (na tela de referência) com o pé em `pe` pixels: onde fica o meio dela, em pixels, e quanto ela
	                            encolhe. No meio da tela; se ali encosta no botão de atacar ou nos da fuga (celular em pé), vai para a esquerda deles
]]

local Config = require(script.Parent.Config)

local HudLayout = {}

export type Screen = { W: number, H: number, Touch: boolean, Scale: number, Inset: number, Menu: number, Small: number, Dock: number, DockW: number }
export type Rect = { X: number, Y: number, W: number, H: number }

local L = Config.UI.Hud
local MIDDLE = 0.66 -- com o celular em pé, até aqui (da altura da tela) o meio é do jogo

-- o pulo e o direcional do Roblox: pequenos na tela de até 500 px no lado menor
local function compact(s: Screen): boolean
	return math.min(s.W, s.H) <= Config.UI.Escape.SmallScreen
end

-- os botões ficam um embaixo do outro com a tela deitada (na janela baixinha do computador não cabem)
function HudLayout.Stacked(s: Screen): boolean
	return s.W > s.H and (s.Touch or s.H / s.Scale >= L.TallView)
end

-- os botões em pé, em unidades da interface: de um grande ao outro, e o quadrado de cada pequeno (no toque, o dedo precisa de Touch.MinPx)
function HudLayout.Steps(touch: boolean, scale: number): (number, number)
	if touch then
		local finger = math.ceil(Config.UI.Touch.MinPx / scale)
		return math.max(L.Touch.Step, finger), math.max(L.SmallStep, finger)
	end
	return L.Step, L.SmallStep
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

function HudLayout.Of(s: Screen): any
	local k, m = s.Scale, L.Margin
	local tall = s.H > s.W
	local stacked = HudLayout.Stacked(s)
	local narrow = s.Touch and tall and compact(s) -- o celular em pé
	-- embaixo de tudo: com o celular em pé, a pilha do meio fica em cima do direcional e do pulo
	local foot = if s.Touch and tall and compact(s) then L.AboveThumbs else m * k
	local dock = rect((s.W - s.DockW * k) / 2, s.H - foot - s.Dock * k, s.DockW * k, s.Dock * k)
	local above = if s.Dock > 0 then dock.Y - L.Gap * k else s.H - foot
	local stats: Rect
	if s.Touch then
		local h = L.Touch.StatsH * k
		local stick = s.H - (if compact(s) then L.Stick.Small else L.Stick.Big)
		stats = rect(m * k, (if narrow then math.min(stick, above) else stick) - h, L.Touch.W * k, h)
	else
		stats = rect(m * k, s.H - (m + L.StatsH) * k, L.W * k, L.StatsH * k)
	end
	local friend: Rect? = rect(stats.X + stats.W + (L.Friend.Gap - L.Friend.Room) * k, stats.Y, L.Friend.W * k, stats.H)
	if friend and s.Dock > 0 and friend.X + friend.W > dock.X and friend.Y + friend.H > dock.Y then
		friend = nil -- a barra da esteira é comprida: enquanto ela está, o amigo sai
	end
	local P = if s.Touch then Config.UI.NextPrize.Touch else Config.UI.NextPrize
	local long = (if s.Touch then L.Touch.Bag else L.Bag) + P.Gap + P.Max + 4 + P.Go -- o maior texto e a bolinha de tocar
	local prize = rect(stats.X, stats.Y - (P.Up + P.H) * k, long * k, P.H * k)
	-- o fôlego: no meio, em cima das armas; na tela estreita, do lado do dinheiro
	local breath = rect(if narrow then s.W - (m + L.BreathW) * k else (s.W - L.BreathW * k) / 2, above - L.TubeH * k, L.BreathW * k, L.TubeH * k)
	local menu: Rect
	local step, cell = HudLayout.Steps(s.Touch, k)
	if stacked then
		local w, h = (L.Col + cell) * k, math.max(s.Menu, s.Small) * step * k
		menu = rect(m * k, if s.Touch then s.Inset + L.Touch.Drop else prize.Y - L.Lift * k - h, w, h)
	else
		-- deitados, cada um na sua casa (no toque a área de um não pode pegar a do vizinho). No computador baixinho, em cima do dinheiro
		menu = rect(m * k, if s.Touch then s.Inset + L.Drop else prize.Y - (L.Lift + L.Step) * k, (s.Menu + s.Small) * L.Col * k, L.Step * k)
	end
	-- as fichas (peças e decodificadores), que aparecem um instante: do lado dos botões ou embaixo deles
	local tw, th = L.TokensW * k, L.CounterH * k
	local beside = menu.X + menu.W + L.Gap * k
	local tokens: Rect
	if stacked then
		tokens = rect(beside, menu.Y + (s.Menu - 1) * step * k, tw, th)
	elseif s.Touch and tall and beside + tw <= s.W - m * k then
		tokens = rect(beside, menu.Y + (menu.H - th) / 2, tw, th)
	else
		tokens = rect(menu.X, if s.Touch then menu.Y + menu.H + L.Gap * k else menu.Y - L.Gap * k - th, tw, th)
	end
	return {
		Stacked = stacked, Step = step, Cell = cell, Dock = dock, Stats = stats, Friend = friend, Breath = breath, Menu = menu, Tokens = tokens,
		Prize = if menu.Y + menu.H <= prize.Y and not (narrow and prize.Y < s.H * MIDDLE) then prize else nil,
		Ledge = if narrow then stats.Y else nil, -- até onde sobe a pilha de baixo, quando o dinheiro também está nela
		-- o topo do meio: com a tela em pé, embaixo dos botões (e das fichas, na tela estreita em que elas descem)
		CenterTop = if tall then math.max(menu.Y + menu.H, tokens.Y + tokens.H) + L.Drop else s.Inset + Config.UI.Toast.Margin,
	}
end

function HudLayout.Attack(s: Screen): Rect
	local A = Config.UI.Attack
	local at = if compact(s) then A.Small else A.Big
	return rect(s.W - at.Right - at.Px, s.H - at.Bottom - at.Px, at.Px, at.Px)
end

function HudLayout.Race(s: Screen): Rect
	local R = Config.UI.Race
	local right = s.W - L.Margin * s.Scale
	local k = if s.Touch then math.min(s.Scale, (s.Inset - 2 * R.Drop) / R.H, (right - R.Free) / R.W) else s.Scale
	local w, h = R.W * k, R.H * k
	local top = if s.Touch then R.Drop else HudLayout.EscapeRect(s, 3).Y - R.Gap * k - h
	return rect(right - w, top, w, h)
end

function HudLayout.RaceWatch(s: Screen): number
	local top = Config.UI.Race.Watch
	return if s.W >= top.Wide then top.Top else s.Inset + top.Top
end

-- a faixa do pé da tela em que os dedos moram no toque: o direcional e o pulo do Roblox
function HudLayout.Thumbs(s: Screen): Rect
	local high = if compact(s) then L.Stick.Small else L.Stick.Big
	return rect(0, s.H - high, s.W, high)
end

function HudLayout.Escape(s: Screen): (number, number, boolean)
	local E = Config.UI.Escape
	if not s.Touch then
		return E.Right, E.Bottom, false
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

return HudLayout
