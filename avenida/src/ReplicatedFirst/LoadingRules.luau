--[[
	LoadingRules (ModuleScript em ReplicatedFirst): as contas e os textos da tela de carregamento (Loading.client). Puro e sozinho: roda antes
	de o resto do jogo chegar, então não usa o Config nem o Strings (o carregando_spec confere que os números e os textos repetidos são iguais).
	  • LoadingRules.Over(elapsed, sinceLoaded, ready) - a tela sai agora? Pronto (com um mínimo na tela) ou um dos dois prazos: ninguém fica preso
	  • LoadingRules.Goal(state) / Step(shown, goal, dt) - até onde o carregamento vai, e ele andando (só para a frente)
	      state = { elapsed, loaded = o jogo chegou, left = quanto falta da fila de imagens e modelos (1 a 0), ready = o título está pronto }
	  • LoadingRules.Lit(shown, count)                 - quantas letras do letreiro já estão acesas: elas são a barra
	  • LoadingRules.Glow(age, calm)                   - a luz de uma letra (0 a 1), `age` segundos depois de ligar: pisca uma vez e firma
	  • LoadingRules.Pitch(i, count)                  - o tom do clique da letra i: sobe um pouquinho a cada uma, como quem termina uma frase
	  • LoadingRules.Frame(w, h, aspect)               - o tamanho da foto na tela, com a lente da cena de abertura: a foto vira o jogo sem corte
	  • LoadingRules.Season(now), Image(lang, season, part) - a foto da época (com neve no Natal) e o nome de cada imagem
	  • LoadingRules.Language(code), Tip(elapsed, count, first), Scale(w, h)
]]

local LoadingRules = {}

LoadingRules.Limits = {
	Hard = 60, -- s: no máximo isto na tela, haja o que houver
	AfterLoaded = 12, -- s depois de o jogo chegar, se o título não avisar que está pronto
	MinShow = 1.2, -- s: para não piscar em quem carrega rápido
	Hold = 0.55, -- s com o nome inteiro aceso antes de a foto virar o jogo
	Fade = 0.5, -- s: sumir
	TipTime = 4.5, -- s por dica
}

-- a câmera da foto (art/capa/entrada.py): a primeira do quadro "letreiro" da cena de abertura (Config.Opening) e a do título
LoadingRules.Lens = 70
-- o aviso de beta no canto: o do título (Config.Cutscenes.Title.Beta) fica no mesmo lugar
LoadingRules.Beta = { Right = 18, Top = 14, W = 90, H = 28, Size = 20, Clear = 0.25 }
-- o clique de luz de cada letra: baixo, porque é a primeira coisa que se ouve no jogo
LoadingRules.Click = { Name = "som_golpe_letra", Volume = 0.5 }
-- a foto com neve vale nos mesmos dias do Config.Natal
LoadingRules.Snow = { From = 1797994800, Until = 1799290800 }

LoadingRules.Text = {
	pt = {
		GAME_NAME = "ROUBE A AVENIDA",
		STAMP = "BETA",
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

local LOAD, QUEUE, TITLE = 0.72, 0.9, 0.96 -- até onde ele vai: o jogo chegando, a fila de imagens, o título montando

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
		return math.min(1, shown + dt * 1.3) -- as letras que faltam acendem uma atrás da outra, sem virar um clarão só
	end
	local toward = shown + math.max(0, goal - shown) * (1 - math.exp(-dt * 5))
	return math.max(shown, math.min(TITLE, toward + (if shown > LOAD then dt * 0.006 else 0))) -- um tiquinho sempre, para não parecer travada
end

function LoadingRules.Lit(shown: number, count: number): number
	if shown >= 1 then
		return count
	end
	return math.clamp(math.floor(shown * (count - 0.6) + 0.6), 0, count - 1) -- a última só com tudo pronto
end

-- a lâmpada velha: acende, falha uma vez e firma, passando um pouquinho do ponto
function LoadingRules.Glow(age: number, calm: boolean?): number
	if age < 0 then
		return 0
	elseif calm then
		return math.min(1, age / 0.25)
	elseif age < 0.06 then
		return 0.8
	elseif age < 0.15 then
		return 0.25
	end
	return math.min(1, 0.55 + (age - 0.15) / 0.2 * 0.45)
end

function LoadingRules.Pitch(i: number, count: number): number
	return 0.92 + 0.24 * math.clamp((i - 1) / math.max(1, count - 1), 0, 1)
end

local MIN_WIDE = math.tan(math.rad(24)) -- a mesma conta do OpeningRules.Fov: a cena cabe em pelo menos 48 graus de largura
function LoadingRules.Frame(w: number, h: number, aspect: number): (number, number)
	local lens = math.tan(math.rad(LoadingRules.Lens / 2))
	local open = math.min(math.tan(math.rad(95 / 2)), math.max(lens, MIN_WIDE * h / math.max(1, w)))
	local tall = h * lens / open
	local grow = math.max(1, w / (tall * aspect)) -- a tela larga demais: a foto cresce até cobrir
	return tall * aspect * grow, tall * grow
end

function LoadingRules.Season(now: number): string
	return if now >= LoadingRules.Snow.From and now < LoadingRules.Snow.Until then "neve" else "normal"
end

-- part = 1 ou 2 (as metades da foto) ou "letras"
function LoadingRules.Image(lang: string, season: string, part: number | string): string
	return if part == "letras" then `entrada_{lang}_letras` else `entrada_{lang}_{season}_{part}`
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

return LoadingRules
