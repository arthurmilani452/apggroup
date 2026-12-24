--[[
	HudLayout (ModuleScript em ReplicatedStorage > Shared): onde fica cada coisa da tela do jogo, em pixels da tela. Puro: o Hud, a WeaponBar, a
	EscapeBar, a barra da esteira e os testes usam as mesmas contas. A regra: o meio da tela é do jogo. Em cima, só os botões e um recado por vez;
	embaixo, o dinheiro, a velocidade e as armas.
	  HudLayout.Of(tela) -> os lugares { X, Y, W, H } (o canto de cima à esquerda e o tamanho) e CenterTop. A tela:
	      W, H     o tamanho em pixels           Touch  celular ou tablet (o direcional e o pulo do Roblox moram embaixo)
	      Scale    a escala da interface         Inset  a barra do Roblox no topo
	      Menu     quantos botões grandes        Small  quantos pequenos
	      Dock     a altura do que está no meio de baixo (as armas ou a barra da esteira), 0 = nada; DockW, a largura
	Computador: o dinheiro e a velocidade no canto de baixo à esquerda e os botões em pé em cima deles (o canto de cima é do bate-papo do Roblox).
	Celular: os botões deitados no alto; o dinheiro e a velocidade numa linha no meio de baixo, em cima das armas. Com ele em pé, essa pilha sobe
	para cima do direcional e do pulo.
	  HudLayout.Attack(tela) -> o quadrado do botão de atacar (só no toque), em cima do pulo do Roblox
	  HudLayout.Escape(tela) -> os botões da fuga: o recuo da direita e o de baixo, em pixels, e se ficam um em cima do outro (celular em pé: ali o
	                            boneco enche o meio da tela); HudLayout.EscapeRect(tela, quantos) é o lugar que eles ocupam
]]

local Config = require(script.Parent.Config)

local HudLayout = {}

export type Screen = { W: number, H: number, Touch: boolean, Scale: number, Inset: number, Menu: number, Small: number, Dock: number, DockW: number }
export type Rect = { X: number, Y: number, W: number, H: number }

local L = Config.UI.Hud

-- o pulo e o direcional do Roblox: pequenos na tela de até 500 px no lado menor
local function compact(s: Screen): boolean
	return math.min(s.W, s.H) <= Config.UI.Escape.SmallScreen
end

-- os botões grandes ficam em pé só onde não tem direcional de toque embaixo deles e sobra altura
function HudLayout.Stacked(s: Screen): boolean
	return not s.Touch and s.W > s.H and s.H / s.Scale >= L.TallView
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
	-- embaixo de tudo: com o celular em pé, a pilha do meio fica em cima do direcional e do pulo
	local foot = if s.Touch and tall and compact(s) then L.AboveThumbs else m * k
	local dock = rect((s.W - s.DockW * k) / 2, s.H - foot - s.Dock * k, s.DockW * k, s.Dock * k)
	local above = if s.Dock > 0 then dock.Y - L.Gap * k else s.H - foot
	local stats: Rect
	if s.Touch then
		stats = rect((s.W - L.RowW * k) / 2, above - L.RowH * k, L.RowW * k, L.RowH * k)
		above = stats.Y - L.Gap * k
	else
		stats = rect(m * k, s.H - (m + L.StatsH) * k, L.W * k, L.StatsH * k)
	end
	local breath = rect((s.W - L.BreathW * k) / 2, above - L.TubeH * k, L.BreathW * k, L.TubeH * k)
	local menu: Rect
	if stacked then
		local h = (L.SmallStep + s.Menu * L.Step) * k
		menu = rect(m * k, stats.Y - L.Lift * k - h, L.Col * k, h)
	else
		-- deitados, cada um na sua casa (no toque a área de um não pode pegar a do vizinho). No computador baixinho, em cima do dinheiro
		menu = rect(m * k, if s.Touch then s.Inset + L.Drop else stats.Y - (L.Lift + L.Step) * k, (s.Menu + s.Small) * L.Col * k, L.Step * k)
	end
	-- as fichas (peças e decodificadores), que aparecem um instante: do lado dos botões ou embaixo deles
	local tw, th = L.TokensW * k, L.CounterH * k
	local beside = menu.X + menu.W + L.Gap * k
	local tokens: Rect
	if stacked then
		tokens = rect(beside, stats.Y - L.Lift * k - th, tw, th)
	elseif s.Touch and tall and beside + tw <= s.W - m * k then
		tokens = rect(beside, menu.Y + (menu.H - th) / 2, tw, th)
	else
		tokens = rect(menu.X, if s.Touch then menu.Y + menu.H + L.Gap * k else menu.Y - L.Gap * k - th, tw, th)
	end
	return {
		Stacked = stacked, Dock = dock, Stats = stats, Breath = breath, Menu = menu, Tokens = tokens,
		-- o topo do meio: com a tela em pé, embaixo dos botões (e das fichas, na tela estreita em que elas descem)
		CenterTop = if tall then math.max(menu.Y + menu.H, tokens.Y + tokens.H) + L.Drop else s.Inset + Config.UI.Toast.Margin,
	}
end

function HudLayout.Attack(s: Screen): Rect
	local A = Config.UI.Attack
	local at = if compact(s) then A.Small else A.Big
	return rect(s.W - at.Right - at.Px, s.H - at.Bottom - at.Px, at.Px, at.Px)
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

return HudLayout
