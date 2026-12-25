--[[
	RateRules (ModuleScript em ReplicatedStorage > Shared)
	As contas da NOTA RÁPIDA, o cartãozinho de 5 estrelas (Config.UI.Rate), sem serviços do Roblox: o servidor (Game/Feedback) diz quando pergunta, e a
	tela (RateCard) onde ele fica. O spec do Lune usa as mesmas.
	O campo Rated do save: 0 = nunca viu; 1 = viu uma vez e não respondeu; 2 = respondeu, ou já viu duas vezes: nunca mais.
	  RateRules.Asks(rated, seconds, good) -> pergunta agora? seconds = o tempo de jogo somado nas visitas; good = a entrega foi boa
	  RateRules.Seen(rated)                -> o Rated depois que o cartão apareceu
	  RateRules.Good(visit, amount)        -> guarda a entrega em visit ({ Count, Sum }, desta visita); true se foi boa: pelo menos a média das outras
	  RateRules.Spot(tela)                 -> em pixels: o canto de cima à esquerda e o tamanho (X, Y, W, H), o X de fora da tela por onde ele entra e
	                                          sai (Out) e o lado de cada estrela antes da escala (Star). tela = a do HudLayout (Hud.Screen())
	  RateRules.Faces                      -> a cara do ladrãozinho em cada nota, a mesma do painel da opinião
]]

local Config = require(script.Parent.Config)
local HudLayout = require(script.Parent.HudLayout)

local RateRules = {}

export type Visit = { Count: number, Sum: number }
export type Spot = { X: number, Y: number, W: number, H: number, Out: number, Star: number }

local C = Config.UI.Rate

RateRules.Faces = { "cara_1", "cara_2", "cara_3", "cara_3", "cara_4" }

function RateRules.Asks(rated: any, seconds: any, good: boolean): boolean
	return good and (rated == 0 or rated == 1) and type(seconds) == "number" and seconds >= C.After
end

function RateRules.Seen(rated: any): number
	return if rated == 0 then 1 else 2
end

function RateRules.Good(visit: Visit, amount: any): boolean
	if type(amount) ~= "number" or not (amount > 0 and amount < math.huge) then
		return false
	end
	local good = visit.Count == 0 or amount >= visit.Sum / visit.Count
	visit.Count += 1
	visit.Sum += amount
	return good
end

-- computador e tablet: embaixo à direita, em cima do que mora naquele canto (os botões da fuga e, no toque, o ATACAR). No celular a direita é do
-- ATACAR e do pulo, e o canto de baixo à esquerda é do dedão que anda: ele fica do lado esquerdo do boneco, embaixo do cartão da rota (e, se a tela é
-- curta, embaixo também dos botões pequenos); em pé, embaixo dos botões
function RateRules.Spot(s: HudLayout.Screen): Spot
	local k = s.Scale
	local star = if s.Touch then math.max(C.Star, math.ceil(Config.UI.Touch.MinPx / k)) else C.Star
	local w, h = (5 * star + 2 * C.Pad) * k, (C.Peek + C.Head + star + C.Foot) * k
	local gap = C.Gap * k
	if not s.Touch or math.min(s.W, s.H) > Config.UI.Escape.SmallScreen then
		local foot = HudLayout.EscapeRect(s, 3).Y
		if s.Touch then
			foot = math.min(foot, HudLayout.Attack(s).Y)
		end
		return { X = math.floor(s.W - C.Margin * k - w), Y = math.floor(foot - gap - h), W = w, H = h, Out = s.W + 60, Star = star }
	end
	local at = HudLayout.Of(s)
	local x, y = C.Margin * k, at.CenterTop + Config.Route.Card.H * k + gap
	if s.W > s.H then
		x = s.W / 2 - C.Body * k - w
		if x < at.Menu.X + at.Menu.W + gap then
			y = math.max(y, at.Menu.Y + s.Small * at.Step * k + 1) -- (a casa de cada botão já tem folga em volta do desenho)
		end
	else
		y = math.max(y, at.Menu.Y + at.Menu.H + gap)
	end
	return { X = math.floor(x), Y = math.ceil(y), W = w, H = h, Out = -w - 60, Star = star }
end

return RateRules
