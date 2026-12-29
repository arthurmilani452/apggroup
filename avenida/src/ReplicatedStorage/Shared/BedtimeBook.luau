--[[
	BedtimeBook (ModuleScript em ReplicatedStorage > Shared): os números do BOA NOITE, LADRÃO (Shared/BedtimeRules e BedtimeActs; Game/Bedtime; na tela, Bedtime,
	BedtimeScene e BedtimeCard). A pessoa vai sair do jogo: o ladrão dela dorme em cima do dinheiro do dia, e um cartão mostra HOJE e o que fica pronto AMANHÃ.
	Não paga nada: o prêmio é ver o amanhã.
]]
return {
	On = true, -- false: nem botão, nem convite, nem cena
	-- a linha "o primeiro roubo do dia vale o dobro". SÓ LIGAR com o servidor pagando o dobro de verdade: sem isso o cartão prometeria o que não existe
	Double = false,
	Hours = 8, -- o cofre da noite do cartão: quanto junta de verdade em tantas horas fora, a partir de agora
	Lines = 3, -- quantas coisas do amanhã
	-- o tamanho da cama: o dinheiro de hoje, em minutos da máquina da pessoa. Passou de Sizes[1], a cama 2; de Sizes[3], a 4
	Sizes = { 10, 45, 150 },
	-- o convite do canto: depois de After segundos jogados HOJE, na primeira vez que ela chega em casa em paz (perto assim, ou dentro). Um por dia (quem conta é o
	-- servidor), e nunca encostado em outro cartãozinho (Config.Tomorrow.Note.Apart). Settle = a tela livre por tanto tempo; Stay = quanto ele fica
	Invite = { After = 1500, Settle = 1.2, Stay = 12, Tick = 1 },
	Turn = 15, -- de quanto em quanto tempo o servidor vê se virou o dia de quem está jogando (s)
	Rate = 1, -- pedidos por segundo
	Event = "boa_noite", EventAsk = "boa_noite_convite", -- Analytics (o valor do primeiro: os roubos entregues hoje)
	-- a cama no salão (Shared/HomeLayout): no meio do caminho, com o cofre atrás. O ladrão deita atravessado, a cabeça para a esquerda de quem entra
	Bed = { X = 0, Z = -23.5 },
	Scales = { 0.92, 1, 1.09, 1.18 }, -- vezes o modelo CamaGrana
	-- as pilhas do salão que aparecem em volta, por tamanho: { x, z, qual PilhaGrana, giro, a partir de que cama }, no quadro da cama
	Piles = {
		{ -5.4, -2.4, 1, 20, 2 }, { 5.3, -2.2, 1, -40, 2 }, { -6.5, 1.0, 2, 70, 3 }, { -3.6, -4.3, 3, 10, 3 }, { 6.6, 0.8, 2, -80, 4 }, { 0.6, -4.9, 2, -25, 4 }, { 4.6, -4.8, 3, 40, 4 },
	},
	-- a luz: o salão apaga (Dim) em Dark segundos; Moon e Warm = { x, y, z, alcance, brilho, cor } no quadro da cama
	Dim = 0.72, Dark = 2.6,
	Moon = { -5, 10, 8, 34, 1.0, { 178, 196, 255 } }, Warm = { 1.5, 3.6, 5.2, 15, 0.75, { 255, 206, 140 } },
	-- os sons, baixinhos: { nome no Config.Sounds, volume, velocidade }. O ronco é o do Sargento Bigode (Shared/JailActs)
	Quiet = 8, -- o ronco para de fazer som tanto tempo depois de o cartão entrar (s)
	Flop = { "Hit_Chinelo", 0.3, 0.6 }, Snore = { "Pistons", 0.13, 0.35 },
	Cut = 0.42, -- a passagem da rua para o salão, e a volta: as pálpebras fecham e abrem (s, cada lado)
	-- o cartão, em pixels de referência (o UIScale das telas). Side = a folga até a beirada; Low = até o pé da tela, com ela em pé; Out = quanto a lua passa do papel
	Card = {
		W = 560, Side = 26, Low = 64, Head = 78, Out = 40, Moon = 126, In = 0.42, Count = 0.9,
		Today = 146, Art = 88, Row = 66, Slot = 58, Eye = 60, Pad = 18, Sign = 34, Go = { W = 372, H = 66 }, Bye = 32,
	},
	Note = { W = 404, H = 166, Moon = 136, Go = { W = 150, H = 54 } }, -- o convite do canto (a largura é a dos outros de lá)
}
