-- A tela de carregamento (ReplicatedFirst/LoadingRules): nunca prende, as letras só acendem para a frente, a foto casa com a abertura, os textos são os do jogo
return function(t)
	local R = t.require("ReplicatedFirst/LoadingRules")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local L = R.Limits

	-- quando sai: com o título pronto (e um mínimo para não piscar); sem ele, pelos dois prazos
	t.eq(R.Over(0.2, 0, true), false, "não pisca")
	t.eq(R.Over(L.MinShow, 0, true), true)
	t.eq(R.Over(5, nil, false), false, "ainda baixando")
	t.eq(R.Over(L.Hard, nil, false), true, "o prazo de tudo, mesmo sem o jogo carregar")
	t.eq(R.Over(30, L.AfterLoaded - 0.1, false), false)
	t.eq(R.Over(30, L.AfterLoaded, false), true, "o jogo carregou e o título não veio")
	t.check(L.Hard <= 60 and L.MinShow <= 2, "prazos curtos")
	-- cabe o que o título espera antes de avisar (o save e os bonecos da abertura), com folga
	t.check(L.AfterLoaded >= Config.Cutscenes.Title.LoadWait + Config.Opening.Prepare + 3, "a cortina espera a abertura montar")

	-- a barra: só para a frente, nunca cheia antes de pronto, cheia quando pronto
	local function run(states)
		local shown, clock = 0, 0
		for _, s in states do
			for _ = 1, math.floor(s[1] * 30) do
				clock += 1 / 30
				local before = shown
				s[2].elapsed = clock
				shown = R.Step(shown, R.Goal(s[2]), 1 / 30)
				t.check(shown >= before and shown <= 1, "não volta")
				t.check(s[2].ready or shown < 1, "não enche antes da hora")
			end
		end
		return shown
	end
	t.check(run({ { 2, { loaded = false } } }) > 0.12, "já anda nos primeiros 2 s")
	local slow = run({ { 40, { loaded = false } } })
	t.check(slow > 0.5 and slow < 0.8, "demorando: " .. slow)
	t.check(run({ { 3, { loaded = false } }, { 3, { loaded = true, left = 0.5 } } }) > 0.6, "carregou")
	t.eq(run({ { 3, { loaded = false } }, { 2, { loaded = true, left = 0 } }, { 1, { loaded = true, left = 0, ready = true } } }), 1, "pronto em 1 s")
	t.check(R.Goal({ elapsed = 5, loaded = true, left = 0 }) > R.Goal({ elapsed = 5, loaded = true, left = 1 }), "menos fila, mais barra")
	t.eq(R.Step(0.4, 0.9, 0), 0.4)
	t.eq(R.Step(0.4, 0 / 0, 0.1), 0.4, "conta quebrada não mexe")

	-- o clique de cada letra: sempre um pouquinho mais agudo, e baixo
	for i = 2, 13 do
		t.check(R.Pitch(i, 13) > R.Pitch(i - 1, 13), "o tom sobe")
	end
	t.check(R.Pitch(1, 13) >= 0.9 and R.Pitch(13, 13) <= 1.2, "sem virar outro som")
	t.eq(R.Pitch(1, 1), R.Pitch(1, 13), "um nome de uma letra só não quebra a conta")
	t.check(R.Click.Volume <= Config.Sounds.Volume, "não toca mais alto que os outros sons")

	-- idioma como o do jogo
	t.eq(R.Language("pt-br"), "pt")
	t.eq(R.Language("PT_pt"), "pt")
	t.eq(R.Language("en-us"), "en")
	t.eq(R.Language("es-es"), "en")
	t.eq(R.Language(nil), "en")

	-- os textos repetidos do jogo são iguais aos dele, e os dois idiomas têm o mesmo tanto de dicas
	for _, lang in { "pt", "en" } do
		local text = R.Text[lang]
		t.eq(text.GAME_NAME, Strings[lang].GAME_NAME)
		-- (dono, 28/12: "nao e beta mais") nem carimbo nem dica falam em beta; o botão Opinião continua na dica
		t.check(text.STAMP == nil and (Strings :: any)[lang].TITLE_STAMP == nil, "sem o carimbo de beta")
		t.check(string.find(string.lower(table.concat(text.TIPS, " ")), "beta", 1, true) == nil, "nenhuma dica fala em beta")
		t.check(#text.TIP > 0)
		t.check(#text.TIPS >= 6, "dicas")
		for _, tip in text.TIPS do
			t.check(utf8.len(tip) <= 72, "dica curta: " .. tip)
		end
	end
	t.eq(#R.Text.pt.TIPS, #R.Text.en.TIPS)

	-- as dicas rodam, uma de cada vez, a partir de qualquer uma
	t.eq(R.Tip(0, 7, 0), 1)
	t.eq(R.Tip(L.TipTime + 0.1, 7, 0), 2)
	t.eq(R.Tip(0, 7, 6), 7)
	t.eq(R.Tip(L.TipTime + 0.1, 7, 6), 1, "volta para a primeira")

	-- as letras do letreiro são a barra: nenhuma no começo, uma a uma, e a última só com tudo pronto
	for _, count in { 12, 13 } do
		t.eq(R.Lit(0, count), 0)
		t.eq(R.Lit(1, count), count)
		local before = 0
		for i = 0, 999 do
			local lit = R.Lit(i / 1000, count)
			t.check(lit >= before and lit - before <= 1 and lit < count, "uma de cada vez")
			before = lit
		end
		t.eq(before, count - 1)
	end
	-- cada letra acende como lâmpada: falha uma vez e firma; com "menos movimento", sobe direto
	t.eq(R.Glow(-0.1), 0)
	t.eq(R.Glow(9), 1)
	t.check(R.Glow(0.03) > R.Glow(0.1) and R.Glow(0.1) < R.Glow(0.3), "pisca uma vez")
	local before = 0
	for i = 0, 30 do
		local k = R.Glow(i / 60, true)
		t.check(k >= before and k <= 1, "sem piscar")
		before = k
	end
	t.eq(before, 1)

	-- cada letra do nome tem o seu lugar na foto, na ordem de ler (a de cima antes da de baixo) e dentro dela
	local Letters = t.require("ReplicatedFirst/LoadingLetters")
	for _, lang in { "pt", "en" } do
		local name = string.gsub(R.Text[lang].GAME_NAME, " ", "")
		t.eq(#Letters[lang], utf8.len(name), "uma peça por letra de " .. name)
		local row, x = 0, -1
		for i, k in Letters[lang] do
			t.check(k[1] == row or k[1] == row + 1, "a linha da letra " .. i)
			if k[1] ~= row then
				row, x = k[1], -1
			end
			t.check(k[2] > x and k[2] + k[4] < 1 and k[3] > 0 and k[3] + k[5] < 0.6, "a letra " .. i .. " está na placa")
			x = k[2]
		end
		t.eq(row, 1, "duas linhas")
	end

	-- a foto é o primeiro quadro da abertura, com a mesma lente: na tela, uma cobre a outra ponto por ponto
	local Opening = t.require("ReplicatedStorage/Shared/OpeningRules")
	local _, _, lens = Opening.Camera(Config.Opening.Shots[1], 0)
	t.eq(R.Lens, lens, "a lente da foto")
	for _, v in { { 1280, 720 }, { 844, 390 }, { 1024, 768 }, { 2560, 1080 }, { 390, 844 } } do
		local w, h = R.Frame(v[1], v[2], Letters.Aspect)
		local open = math.tan(math.rad(Opening.Fov(lens, v[1] / v[2]) / 2))
		local size = v[2] * math.tan(math.rad(lens / 2)) / open -- a altura da foto na lente do jogo
		t.check(w / h > Letters.Aspect - 1e-6 and w / h < Letters.Aspect + 1e-6, "sem esticar")
		if size * Letters.Aspect >= v[1] then
			t.check(math.abs(h - size) < 1e-6, `a foto casa com a cena em {v[1]}x{v[2]}`)
		else
			t.check(w >= v[1] - 1e-6, "tela larga demais: a foto cresce até cobrir")
		end
	end
	-- e a época dela é a do mapa
	t.eq(R.Snow.From, Config.Natal.From)
	t.eq(R.Snow.Until, Config.Natal.Until)
	t.eq(R.Season(R.Snow.From), "neve")
	t.eq(R.Season(R.Snow.From - 1), "normal")
	t.eq(R.Season(R.Snow.Until), "normal")
	t.eq(R.Image("pt", "neve", 2), "entrada_pt_neve_2")
	t.eq(R.Image("en", "neve", "letras"), "entrada_en_letras")

	-- a escala é a das telas do jogo
	local S = Config.UI.Scale
	for _, v in { { 1280, 720 }, { 844, 390 }, { 390, 844 }, { 1024, 768 }, { 3840, 2160 } } do
		t.eq(R.Scale(v[1], v[2]), math.clamp(math.min(v[1] / S.RefW, v[2] / S.RefH), S.Min, S.Max))
	end

	-- o clique da letra é pedido antes de o jogo carregar, e o Roblox às vezes nega: quando o jogo termina de carregar, pede de novo (só se ainda não veio, e uma vez)
	local src = t.readFile("avenida/src/ReplicatedFirst/Loading.client.luau")
	local once = string.find(src, "if not loadedAt and game:IsLoaded() then", 1, true)
	local again = string.find(src, "if click and not click.IsLoaded then", 1, true)
	t.check(once ~= nil and again ~= nil and again > once and again - once < 120, "o som negado é pedido de novo quando o jogo carrega")
end
