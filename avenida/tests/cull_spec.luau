-- "Gráficos baixos" (revisão final da parte A, I3): o corte dos modelos 3D longe da câmera (Shared/CullRules, Config.LowGfx)
return function(t)
	local Rules = t.require("ReplicatedStorage/Shared/CullRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local L = Config.LowGfx

	t.eq(L.ModelCullRange, 300, "o raio da conta por vista do celular (VIEW_RADIUS, decisão R32)")
	t.check(L.CullMargin > 0 and L.CullMargin < L.ModelCullRange / 4, "a folga da borda é pequena e positiva")
	t.check(L.SizeFactor >= 4, "o modelo grande só some pequeno na tela")
	t.check(L.CullPerFrame >= 10 and L.CullPerFrame <= 200, "poucas âncoras por quadro")

	-- até onde aparece
	t.eq(Rules.Range(nil, L), 300, "modelo que ainda não chegou: o raio")
	t.eq(Rules.Range(5, L), 300, "banco, lixeira: o raio")
	t.eq(Rules.Range(0 / 0, L), 300, "tamanho NaN: o raio")
	t.eq(Rules.Range(100, L), 100 * L.SizeFactor, "prédio grande: SizeFactor vezes o tamanho")
	t.check(Rules.Range(645, L) > 3000, "o vulcão nunca some dentro do mapa")

	-- o miúdo some de longe com qualquer gráfico; o resto, só com os baixos
	local D = Config.Details
	t.eq(Rules.Rule(1.8, false), D, "flor: some de longe sempre")
	t.eq(Rules.Rule(D.Size, false), D, "no limite ainda é miúdo")
	t.eq(Rules.Rule(1.8, true), D, "com gráficos baixos o miúdo some na distância menor")
	-- um grandão na rua (o carro-forte, o Delegado Robô): o miúdo some mais perto, e só o miúdo
	local busy = Rules.Rule(1.8, false, nil, true)
	t.eq(busy, Rules.Rule(D.Size, true, nil, true), "a mesma tabela toda vez, com qualquer gráfico")
	t.check(busy ~= D and busy.ModelCullRange == D.Crowd and busy.CullMargin == D.CullMargin and Rules.Range(4, busy) == D.Crowd, "a distância menor, com a mesma folga")
	t.check(D.Crowd >= 100 and D.Crowd < D.ModelCullRange, "ainda longe: ninguém vê sumir")
	t.eq(Rules.Rule(D.Size + 0.1, false, nil, true), nil, "o que não é miúdo não muda")
	t.eq(Rules.Rule(D.Size + 0.1, true, nil, true), L, "nem com gráficos baixos")
	t.eq(Rules.Range(4, Rules.Rule(4, false, 60, true)), 60, "nem o que é de dentro de uma loja")
	t.eq(Rules.Rule(1.8, false, nil, false), D, "ele foi embora: volta a distância de sempre")
	t.eq(Rules.Rule(D.Size + 0.1, false), nil, "maior que isso, com gráficos normais, nunca some")
	t.eq(Rules.Rule(D.Size + 0.1, true), L, "e com os baixos, na conta de sempre")
	t.eq(Rules.Rule(nil, false), nil, "modelo que ainda não chegou: fica")
	t.eq(Rules.Rule(0 / 0, false), nil, "tamanho NaN: fica")
	-- o segundo degrau, ou a distância que ainda está fechando: a tabela que o ModelCull manda, só para o que não é miúdo nem de dentro
	local other = { ModelCullRange = 700, SizeFactor = 5, CullMargin = 30 }
	t.eq(Rules.Rule(D.Size + 0.1, other), other, "vale a tabela mandada")
	t.eq(Rules.Rule(1.8, other), D, "o miúdo não muda")
	t.eq(Rules.Range(4, Rules.Rule(4, other, 60)), 60, "nem o de dentro de uma loja")
	t.eq(Rules.Rule(nil, other), other, "modelo que ainda não chegou: também")
	t.check(D.Size <= 5 and D.ModelCullRange >= 150 and D.ModelCullRange < L.ModelCullRange, "só o que tem poucos pixels")
	t.check(D.CullMargin >= 20 and D.CullMargin <= L.CullMargin, "com folga: não pisca na beira")
	t.eq(Rules.Range(4, D), D.ModelCullRange, "todo miúdo na mesma distância")
	t.check(Rules.Hidden(D.ModelCullRange + D.CullMargin + 1, 0, 2, false, D) and not Rules.Hidden(D.ModelCullRange, 0, 2, true, D), "some e volta")

	-- o que fica DENTRO de uma loja ou de um vagão (o atributo CullAt da âncora): só aparece de perto, com qualquer gráfico
	local room = Rules.Rule(80, false, 150)
	t.check(room ~= nil and Rules.Range(80, room) == 150, "a sala de 80 studs some a 150, e não a 6 vezes o tamanho dela")
	t.eq(room.CullMargin, D.CullMargin, "com a mesma folga do miúdo")
	t.eq(Rules.Rule(80, true, 150), room, "e com gráficos baixos, igual")
	t.eq(Rules.Rule(80, false, 150), room, "a mesma tabela toda vez: o laço não cria lixo")
	t.check(Rules.Rule(80, false, 90) ~= room, "outra distância, outra conta")
	t.eq(Rules.Rule(80, false, 0), nil, "CullAt zero: não vale")
	t.eq(Rules.Rule(80, false, 0 / 0), nil, "CullAt NaN: não vale")
	t.check(Rules.Hidden(0, 150 + room.CullMargin + 1, 80, false, room) and not Rules.Hidden(0, 150, 80, true, room), "some e volta")

	-- com histerese: aparece a até Range, some só depois de Range + CullMargin
	local R, M = L.ModelCullRange, L.CullMargin
	t.check(not Rules.Hidden(R - 1, 0, 5, false, L), "perto: aparece")
	t.check(not Rules.Hidden(R, 0, 5, false, L), "na borda: aparece")
	t.check(not Rules.Hidden(R + M / 2, 0, 5, false, L), "na faixa da folga, se estava aparecendo, continua")
	t.check(Rules.Hidden(R + M / 2, 0, 5, true, L), "na faixa da folga, se estava escondida, continua")
	t.check(not Rules.Hidden(R + M, 0, 5, false, L), "no fim da folga ainda aparece")
	t.check(Rules.Hidden(R + M + 1, 0, 5, false, L), "longe: some")
	t.check(not Rules.Hidden(R, 0, 5, true, L), "voltando: aparece de novo na borda")
	t.check(Rules.Hidden(0, -(R + M + 1), 5, false, L), "vale em qualquer direção (z)")
	t.check(not Rules.Hidden(R * 0.6, R * 0.6, 5, false, L), "na diagonal, dentro do raio")
	t.check(Rules.Hidden(R * 0.85, R * 0.85, 5, false, L), "na diagonal, fora do raio e da folga")
	t.check(not Rules.Hidden(500, 0, 100, false, L), "o prédio grande a 500: aparece")
	t.check(Rules.Hidden(100 * L.SizeFactor + M + 1, 0, 100, false, L), "o prédio grande bem longe: some")

	-- quem corre no computador recebe antes o que está na frente (Config.CullSmooth): o que ele vai andar na direção dela em Lead segundos
	local S = Config.CullSmooth
	t.eq(Rules.Lead(300, 0, 54, 0, S), 54 * S.Lead, "correndo para ela")
	t.eq(Rules.Lead(300, 0, 500, 0, S), S.LeadMax, "com teto")
	t.eq(Rules.Lead(-300, 0, 54, 0, S), 0, "a de trás, nada")
	t.eq(Rules.Lead(0, 300, 54, 0, S), 0, "a de lado, nada")
	t.eq(Rules.Lead(0, 0, 54, 0, S), 0, "em cima dela, nada")
	t.eq(Rules.Lead(300, 0, 0, 0, S), 0, "parado, nada")
	t.check(not Rules.Hidden(R + 50, 0, 5, true, L, 54, S.LeadMax) and Rules.Hidden(R + 55, 0, 5, true, L, 54, S.LeadMax), "aparece esses studs antes")
	t.check(not Rules.Hidden(R + M + S.LeadMax, 0, 5, false, L, 0, S.LeadMax) and Rules.Hidden(R + M + S.LeadMax + 1, 0, 5, false, L, 0, S.LeadMax), "e some depois do maior adiantamento que há")
	for _, v in { 0, 20, 54, 200 } do -- quem para bem na beira: o que entrou por causa da corrida não sai porque ela acabou
		local far = R + Rules.Lead(1, 0, v, 0, S)
		t.check(not Rules.Hidden(far, 0, 5, true, L, Rules.Lead(1, 0, v, 0, S), S.LeadMax) and not Rules.Hidden(far, 0, 5, false, L, 0, S.LeadMax), "correu a " .. v .. " e parou: fica")
	end

	-- acender e apagar em passos: começa em 0, acaba em 1, só sobe, e nenhum passo se nota sozinho
	local see = 0
	for i = 0, 100 do
		local now = Rules.See(i / 100, S.Steps)
		t.check(now >= see and now - see < 0.2, "um passo por vez: " .. i)
		see = now
	end
	t.check(Rules.See(0, S.Steps) == 0 and Rules.See(1, S.Steps) == 1 and Rules.See(2, S.Steps) == 1 and Rules.See(-1, S.Steps) == 0, "de nada a inteiro")
	t.check(S.In >= 0.3 and S.In <= 1 and S.Out > 0 and S.Out <= S.In, "rápido, mas nunca de uma vez")
	t.check(S.Lead * 54 <= S.LeadMax and S.Lead >= S.Round + S.In - 0.01, "quem corre: a volta e o acender cabem no adiantamento")
	t.check(S.Show >= 40 and S.Show <= 100 and S.Near < D.Crowd, "poucas peças por quadro, e só o que está bem perto entra inteiro")

	-- os gráficos leves de cada aparelho
	local M2 = Config.LowGfxDesk
	t.check(Rules.Low(true, false) == L and Rules.Low(true, true) == L.More, "celular: os de sempre")
	t.check(Rules.Low(false, false) == M2 and Rules.Low(false, true) == M2.More, "computador: os dele")
	t.check(M2.More.ModelCullRange < M2.ModelCullRange and M2.More.SizeFactor < M2.SizeFactor, "o segundo degrau corta mais")

	-- o que sobra da versão em blocos depois da troca (limpeza de peso): a peça escondida que não faz mais nada sai do mapa
	local function block(over: { [string]: any }?): any
		local p = { Name = "Leaf", CanCollide = false, CanTouch = false, Attributes = {}, Children = {} }
		for k, v in over or {} do
			p[k] = v
		end
		return p
	end
	t.check(Rules.Leftover(block()), "folha, telhado, janela: sai")
	t.check(Rules.Leftover(block({ Children = { "SpecialMesh" } })), "só com a forma dentro: sai")
	t.check(Rules.Leftover(block({ Attributes = { NightGlow = true } })), "a janela que acendia à noite: quem acende é o modelo")
	t.check(not Rules.Leftover(block({ Name = "Hitbox" })), "a Hitbox fica")
	t.check(not Rules.Leftover(block({ Name = "Anchor" })), "a Anchor fica")
	t.check(not Rules.Leftover(block({ Name = "Hinge" })), "a dobradiça da porta fica (ShopDoors)")
	t.check(not Rules.Leftover(block({ Name = "Panel" })), "a folha da porta fica, aberta ou fechada (ShopDoors)")
	t.check(not Rules.Leftover(block({ Name = "Manhole" })), "a tampa redonda do asfalto fica (o túnel e a cadeia saem nela)")
	t.check(not Rules.Leftover(block({ Name = "Passagem" })), "a caixa da cerca falsa fica (MazeFX: as folhas mexem quando alguém atravessa)")
	t.check(not Rules.Leftover(block({ CanCollide = true })), "a que colide fica (paredes, piso e telhado das lojas)")
	t.check(not Rules.Leftover(block({ CanTouch = true })), "a que sente o toque fica (o Bounce do trampolim)")
	t.check(not Rules.Leftover(block({ Attributes = { Color = 1 } })), "a que tem atributo do jogo fica (o giroflex)")
	t.check(not Rules.Leftover(block({ Children = { "SurfaceGui" } })), "a que segura o letreiro fica")
	t.check(not Rules.Leftover(block({ Children = { "SpecialMesh", "PointLight" } })), "a que segura uma luz fica")
	t.check(not Rules.Leftover(block({ Children = { "Attachment" } })), "a que segura um ponto fica")

	-- a câmera indo e voltando perto da borda: o estado troca só uma vez em cada sentido (não pisca)
	local hidden, changes = false, 0
	for step = 0, 200 do
		local x = R + M / 2 + math.sin(step * 0.7) * (M / 2 - 1) -- sempre dentro da faixa da folga
		local now = Rules.Hidden(x, 0, 5, hidden, L)
		if now ~= hidden then
			changes += 1
		end
		hidden = now
	end
	t.eq(changes, 0, "balançando dentro da folga não pisca")
	hidden, changes = false, 0
	for x = 0, 800, 10 do
		local now = Rules.Hidden(x, 0, 5, hidden, L)
		changes += if now ~= hidden then 1 else 0
		hidden = now
	end
	for x = 800, 0, -10 do
		local now = Rules.Hidden(x, 0, 5, hidden, L)
		changes += if now ~= hidden then 1 else 0
		hidden = now
	end
	t.eq(changes, 2, "indo até longe e voltando: some uma vez e aparece uma vez")

	-- quais âncoras somem para uma câmera (o que a tela decide, uma por uma)
	local anchors = {
		{ name = "Banco", x = 100, z = 0, size = 4.9, attrs = { Model3D = "Banco" } },
		{ name = "Lixeira", x = 450, z = 20, size = 1.8, attrs = { Model3D = "Lixeira", Color_Body = true } },
		{ name = "Mansao", x = 450, z = -60, size = 48.5, attrs = { Model3D = "Mansao" } },
		{ name = "Guindaste", x = 440, z = 60, size = 70.8, attrs = { Model3D = "Guindaste" } },
		{ name = "Montanha", x = 1500, z = 300, size = 333, attrs = { Model3D = "MontanhaNeve1" } },
		{ name = "RodaFrutas", x = 900, z = 0, size = 60, attrs = { Model3D = "RodaFrutas", Pivot_Roda = true } },
		{ name = "SemModelo", x = 10, z = 0, size = nil, attrs = {} },
	}
	local hiddenNow = {}
	for _, a in anchors do
		if Rules.Cullable(a.attrs) and Rules.Hidden(a.x - 0, a.z - 0, a.size, false, L) then
			hiddenNow[a.name] = true
		end
	end
	t.check(not hiddenNow.Banco, "o banco perto aparece")
	t.check(hiddenNow.Lixeira, "a lixeira longe some")
	t.check(hiddenNow.Mansao, "a mansão (48,5 de tamanho, abaixo de 300 / SizeFactor) a 454 some")
	t.check(not hiddenNow.Guindaste, "o guindaste (70,8 de tamanho) a 444 aparece")
	t.check(not hiddenNow.Montanha, "a montanha longe aparece")
	t.check(not hiddenNow.RodaFrutas, "a roda-gigante (peça que se mexe) nunca some")
	t.check(not hiddenNow.SemModelo, "o que não é âncora não entra")

	-- o miúdo das esteiras e das máquinas (Perto_): some a partir de Far, com folga para não piscar na beira; nos gráficos leves, antes
	local N = Config.FX.Near
	t.check(Rules.Near(N.Far, false, N) and not Rules.Near(N.Far + 0.1, false, N), "aparece até Far")
	t.check(Rules.Near(N.Far + N.Margin, true, N) and not Rules.Near(N.Far + N.Margin + 0.1, true, N), "quem já aparece só some depois da folga")
	t.check(Rules.Near(N.LowFar, false, N, true) and not Rules.Near(N.LowFar + 0.1, false, N, true), "nos gráficos leves some antes")
	t.check(N.LowFar < N.Far and N.Margin > 0, "a ordem das distâncias")

	-- quem pode sumir
	t.check(Rules.Cullable({ Model3D = "Banco" }), "âncora comum")
	t.check(Rules.Cullable({ Model3D = "CarroSeda", Color_Body = true }), "âncora com cor própria")
	t.check(not Rules.Cullable({ Model3D = "TorreRelogio", Pivot_Ponteiro = 1, Clock = true }), "peça que se mexe fica")
	t.check(Rules.Cullable({ Model3D = "BaraoToucinho", Pivot_Cartola = 1, CullMoves = true }), "a que se mexe e avisa (CullMoves) some de longe")
	t.check(not Rules.Cullable({ Pivot_Cartola = 1, CullMoves = true }), "CullMoves sem Model3D")
	t.check(not Rules.Cullable({}), "sem Model3D")
	t.check(not Rules.Cullable({ Model3D = 5 }), "Model3D que não é nome")

	-- a casca quase invisível das lojas (some só da tela, a colisão fica)
	local A = Config.Combat.WallModelAlpha
	t.check(Rules.Shell({ Name = "WallL", CanCollide = true, Transparency = A }), "parede da loja em WallModelAlpha")
	t.check(Rules.Shell({ Name = "Panel", CanCollide = true, Transparency = A + 1e-7 }), "folha da porta (float32)")
	t.check(not Rules.Shell({ Name = "Hitbox", CanCollide = true, Transparency = A }), "a Hitbox não é casca")
	t.check(not Rules.Shell({ Name = "Sign", CanCollide = false, Transparency = 1 }), "placa sem colisão")
	t.check(not Rules.Shell({ Name = "WallL", CanCollide = true, Transparency = 0 }), "parede visível (sem modelo) não some")
	t.check(not Rules.Shell({ Name = "WallL", CanCollide = false, Transparency = A }), "peça que não colide")

	-- a fiação: o ClientMain carrega o ModelCull num pcall (com um substituto vazio) e liga com os outros do mundo na tela;
	-- o ModelCull lê o LowGfx ao vivo, mexe só no clone Model3D (Parent) e na casca (LocalTransparencyModifier)
	local main = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/ClientMain.client.luau")
	t.check(main:find("local cullLoaded, ModelCull = pcall(function()", 1, true) ~= nil, "o ModelCull carrega num pcall")
	t.check(main:find("ModelCull = { Start = function() end }", 1, true) ~= nil, "sem o módulo, um substituto vazio")
	t.check(main:find("ModelCull = ModelCull.Start,", 1, true) ~= nil, "o ModelCull liga com os outros do mundo na tela")
	local cull = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/ModelCull.luau")
	t.check(cull:find('for _, name in { "LowGfx", "LowGfxMore" } do\n\t\tplayer:GetAttributeChangedSignal(name)', 1, true) ~= nil, "liga, desliga e sobe de degrau ao vivo")
	t.check(cull:find("CullRules.Rule(e.size, cut, e.at, next(crowd) ~= nil)", 1, true) ~= nil, "a regra de cada um (o miúdo, sempre) é do CullRules")
	-- (os dois caminhos por inteiro: o game_check embute no script os arquivos que acha assim)
	local big = {
		Robo = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/RoboFight.luau"),
		CarroForte = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/ArmoredTruck.luau"),
	}
	for who, source in big do
		local on, off = source:find(`ModelCull.Crowd("{who}", true)`, 1, true), source:find(`ModelCull.Crowd("{who}", false)`, 1, true)
		t.check(on ~= nil and off ~= nil, who .. " avisa quando entra na rua e quando sai")
	end
	t.check(cull:find("CullRules.Hidden(", 1, true) ~= nil and cull:find("CullRules.Cullable(", 1, true) ~= nil, "as contas são do CullRules")
	t.check(cull:find("CanCollide =", 1, true) == nil and cull:find("CanQuery =", 1, true) == nil, "nunca mexe na colisão")
	t.check(cull:find(".Transparency =", 1, true) == nil, "nunca mexe na Transparency (a do servidor)")
	t.check(cull:find("L.CullPerFrame", 1, true) ~= nil, "olha poucas âncoras por quadro")
end
