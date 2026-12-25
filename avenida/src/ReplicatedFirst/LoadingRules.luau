--[[
	LoadingRules (ModuleScript em ReplicatedFirst): as contas e os textos da tela de carregamento (Loading.client). Puro e sozinho: roda antes
	de o resto do jogo chegar, então não usa o Config nem o Strings (o carregando_spec confere que os números e os textos repetidos são iguais).
	  • LoadingRules.Over(elapsed, sinceLoaded, ready) - a tela sai agora? Pronto (com um mínimo na tela) ou um dos dois prazos: ninguém fica preso
	  • LoadingRules.Goal(state) / Step(shown, goal, dt) - até onde a barra vai, e a barra andando (só para a frente)
	      state = { elapsed, loaded = o jogo chegou, left = quanto falta da fila de imagens e modelos (1 a 0), ready = o título está pronto }
	  • LoadingRules.Language(code), Tip(elapsed, count, first), Scale(w, h), BarWidth(w, h)
]]

local LoadingRules = {}

LoadingRules.Limits = {
	Hard = 60, -- s: no máximo isto na tela, haja o que houver
	AfterLoaded = 12, -- s depois de o jogo chegar, se o título não avisar que está pronto
	MinShow = 1.2, -- s: para não piscar em quem carrega rápido
	Fade = 0.4, -- s: sumir
	TipTime = 4, -- s por dica
}

-- o logo no mesmo lugar do logo da tela de título: na troca ele não sai do lugar
-- Line1 = "ROUBE A", em ouro, com o selo BETA do lado; Line2 = "AVENIDA", maior, branca com o lado vermelho (Side = o quanto ele desce), como no letreiro
-- da praça e nas capas
LoadingRules.Logo = {
	Y = 0.31, Rotation = -4, W = 620, H = 230,
	Line1 = { X = 0, Y = 0, W = 505, H = 106 }, Line2 = { X = 0, Y = 94, W = 620, H = 132 }, Side = 6,
	Stamp = { X = 550, Y = 46, W = 138, H = 52, Rotation = 12 },
}
-- com a arte da capa no fundo: o logo sobe para não tampar o ladrão (e desce para o lugar do título na saída)
LoadingRules.Cover = { LogoY = 0.2, Shade = 0.5 }

LoadingRules.Text = {
	pt = {
		GAME_NAME = "ROUBE A AVENIDA",
		STAMP = "BETA",
		LOADING = "CARREGANDO",
		TIP = "DICA",
		TIPS = {
			"Segure o caixa até o fim para pegar o malote.",
			"O dinheiro só é seu quando o malote chega na sua base!",
			"A polícia está vindo? Entre no bueiro ou se esconda na lixeira.",
			"Jogue uma casca de banana e veja a polícia escorregar.",
			"Quanto mais longe a loja, maior o prêmio.",
			"Melhore a farm: ela enche o seu cofre sozinha.",
			"O jogo é beta: conte o que achou no botão Opinião!",
		},
	},
	en = {
		GAME_NAME = "ROB THE AVENUE",
		STAMP = "BETA",
		LOADING = "LOADING",
		TIP = "TIP",
		TIPS = {
			"Hold the register until the end to grab the bag.",
			"The money is only yours once the bag reaches your base!",
			"Cops coming? Jump in a sewer or hide in a trash bin.",
			"Drop a banana peel and watch the cops slip.",
			"The farther the shop, the bigger the prize.",
			"Upgrade your farm: it fills your vault by itself.",
			"This is a beta: tell us what you think with the Feedback button!",
		},
	},
}

local LOAD, QUEUE, TITLE = 0.72, 0.9, 0.96 -- até onde a barra vai: o jogo chegando, a fila de imagens, o título montando

function LoadingRules.Over(elapsed: number, sinceLoaded: number?, ready: boolean): boolean
	local L = LoadingRules.Limits
	if ready and elapsed >= L.MinShow then
		return true
	end
	return elapsed >= L.Hard or (sinceLoaded ~= nil and sinceLoaded >= L.AfterLoaded)
end

function LoadingRules.Goal(state: { elapsed: number, loaded: boolean?, left: number?, ready: boolean? }): number
	if state.ready then
		return 1
	elseif state.loaded then
		return LOAD + (QUEUE - LOAD) * (1 - math.clamp(state.left or 0, 0, 1))
	end
	return LOAD * (1 - math.exp(-state.elapsed / 7)) -- não dá para saber quanto falta: anda cada vez mais devagar
end

function LoadingRules.Step(shown: number, goal: number, dt: number): number
	if goal ~= goal or dt <= 0 then
		return shown
	end
	if goal >= 1 then
		return math.min(1, shown + dt * 1.8)
	end
	local toward = shown + math.max(0, goal - shown) * (1 - math.exp(-dt * 5))
	return math.max(shown, math.min(TITLE, toward + (if shown > LOAD then dt * 0.006 else 0))) -- um tiquinho sempre, para não parecer travada
end

function LoadingRules.Language(code: string?): string
	return if type(code) == "string" and string.sub(string.lower(code), 1, 2) == "pt" then "pt" else "en"
end

function LoadingRules.Tip(elapsed: number, count: number, first: number): number
	return (first + math.floor(elapsed / LoadingRules.Limits.TipTime)) % count + 1
end

-- a mesma conta do UIKit.currentScale (Config.UI.Scale)
function LoadingRules.Scale(w: number, h: number): number
	return math.clamp(math.min(w / 1280, h / 720), 0.55, 1.25)
end

-- a largura da barra (antes da escala): 760, ou o que couber na tela em pé
function LoadingRules.BarWidth(w: number, h: number): number
	return math.min(760, (w - 48) / LoadingRules.Scale(w, h))
end

return LoadingRules
