-- A tela de carregamento (ReplicatedFirst/LoadingRules): nunca prende, a barra só anda para a frente, os textos são os do jogo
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
		t.eq(text.STAMP, Strings[lang].TITLE_STAMP)
		t.check(#text.LOADING > 0 and #text.TIP > 0)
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

	-- a escala é a das telas do jogo, e o logo e o selo ficam onde ficam os do título (a troca não dá pulo)
	local S = Config.UI.Scale
	for _, v in { { 1280, 720 }, { 844, 390 }, { 390, 844 }, { 1024, 768 }, { 3840, 2160 } } do
		t.eq(R.Scale(v[1], v[2]), math.clamp(math.min(v[1] / S.RefW, v[2] / S.RefH), S.Min, S.Max))
		t.check(R.BarWidth(v[1], v[2]) * R.Scale(v[1], v[2]) <= v[1] - 30, "a barra cabe em " .. v[1])
		t.check(R.BarWidth(v[1], v[2]) >= 480, "e não some")
	end
	t.eq(R.Logo.Y, Config.Cutscenes.Title.LogoY)
	t.eq(R.Logo.Rotation, Config.Cutscenes.Title.LogoRotation)
	t.check(R.Cover.LogoY < R.Logo.Y and R.Cover.LogoY >= 0.16, "com a capa o logo sobe, sem sair da tela")
	for _, part in { "Stamp", "Line1", "Line2" } do
		for k, v in Config.Cutscenes.Title[part] do
			t.eq(R.Logo[part][k], v, "o logo do título: " .. part .. "." .. k)
		end
	end
	t.eq(R.Logo.Side, Config.Cutscenes.Title.Side)
	local K, one, two = R.Logo.Stamp, R.Logo.Line1, R.Logo.Line2
	t.check(K.X - K.W / 2 >= one.X + one.W - 26 and K.X + K.W / 2 <= R.Logo.W, "o selo fica do lado de ROUBE A, dentro do logo")
	t.check(two.H > one.H and two.Y + two.H + R.Logo.Side <= R.Logo.H + 4, "AVENIDA é a palavra grande")
end
