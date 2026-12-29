--[[
	HaulBook (ModuleScript em ReplicatedStorage > Shared): os números da ENTREGA PREMIADA (Shared/HaulRules faz as contas; Game/Haul manda). Num módulo próprio porque
	o Config está perto do tamanho máximo. São três coisas, ideias aprovadas pelo dono em 29/12:
	  Hot    a MÃO QUENTE: cada entrega seguida sem ser preso paga um pouco mais, com fogo no saco
	  Marks  a ENTREGA MARCADA: a 5ª, a 10ª, a 25ª... entrega da vida dá um prêmio certo, que aparece antes
	  Twice  o PRIMEIRO ROUBO DO DIA paga em dobro
	Tudo só com o jogo: nada se vende, nada se sorteia. O campo do save é o Haul (Game/Data): Marks.At e Marks.Every nunca mudam depois de publicar.
	A CONTA (escada/entregas/sim.py, a mesma simulação dos 30 níveis; uma pessoa simulada que joga 1 h por dia, não medida com gente): as três juntas encurtam o caminho
	até o 30 em 3,0% (quem é preso 3 vezes em 10) e 2,4% (quem quase nunca é). Sem o descanso do fogo (Fuel), a mão quente sozinha encurtaria 6% e 15%.
]]

return {
	Hot = {
		On = true,
		Steps = { 0.1, 0.2, 0.3, 0.4, 0.5 }, -- quanto a mais paga o 2º saco seguido, o 3º... o 6º: cada um é um degrau do fogo
		Fuel = 5, -- quantos sacos pegam fogo até ele descansar: dá para uma subida inteira
		Refill = 3600, -- ele volta no dia seguinte ou depois de tanto tempo de JOGO (s), o que vier antes
		Cool = 300, -- tanto tempo sem entregar (s) e ele baixa um degrau; mais tanto, outro
	},
	Twice = { On = true, Day = 2 }, -- a partir do segundo dia de jogo da pessoa: o primeiro tem o ritmo dele
	Marks = {
		On = true,
		-- um prêmio por marca: Parts = peças; Decoder = o decodificador (N deles); Cookies = biscoitos de ouro; Arm = uma arma rara que ela ainda não tem. Na 2ª, na 3ª e na
		-- 5ª entrega já saem as malas (Config.Malas.Start e Tomorrow): por isso a 5ª daqui é pequena. 3 biscoitos é o preço do primeiro visual do cachorro
		List = {
			{ At = 5, Parts = 10 }, { At = 10, Decoder = "Raro" }, { At = 25, Cookies = 3 }, { At = 50, Decoder = "Epico" }, { At = 75, Parts = 25 }, { At = 100, Arm = true },
			{ At = 150, Cookies = 5 }, { At = 200, Arm = true }, { At = 300, Decoder = "Epico", N = 2 }, { At = 400, Arm = true }, { At = 500, Cookies = 8 }, { At = 600, Arm = true },
			{ At = 750, Decoder = "Epico", N = 3 }, { At = 1000, Arm = true },
		} :: { { [string]: any } },
		Every = 250, -- depois da última, uma a cada tantas, com estes prêmios em roda: nunca acaba
		Loop = { { Cookies = 8 }, { Arm = true }, { Decoder = "Epico", N = 3 }, { Parts = 60 } } :: { { [string]: any } },
		Full = { Decoder = "Epico", N = 3 } :: { [string]: any }, -- já tem as armas raras todas
		Seen = 20, -- faltando até tantas, ela entra na fila do bilhete do próximo prêmio (NextMore.Mark)
		Near = 3, -- faltando até tantas, o cartão da entrega conta quanto falta
	},
	-- a tela, em pontos da de 720 (StarterPlayerScripts/HaulTag). No aviso do roubo (LootTag): Flame = a chama atrás do saco (o meio, o tamanho no primeiro degrau e quanto
	-- cresce em cada um); Chip = a plaquinha do +20% no pé da etiqueta (x, y, largura, altura, nela); Seal = o selo 2x no canto dela (o meio e o tamanho). No cartão da
	-- entrega: Row = a altura de uma linha, Won = a da marca que saiu, Gap = o respiro, Side = a folga dos lados, Icon = o desenho
	Look = {
		Flame = { X = 50, Y = 24, Size = 76, Each = 8 }, Chip = { 182, 70, 68, 26 }, Seal = { 243, 4, 46, 12 },
		Row = 40, Won = 50, Gap = 6, Side = 16, Icon = 46,
		Ember = "#C8391B", Gold = "#FFC53D",
	},
	Event = { Hot = "mao_quente", Twice = "dobro_do_dia", Mark = "entrega_marcada" }, -- Analytics (valor: o degrau, 1 e o número da entrega)
}
