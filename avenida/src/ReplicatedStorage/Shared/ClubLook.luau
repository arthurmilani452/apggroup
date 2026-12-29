--[[
	ClubLook (ModuleScript em ReplicatedStorage > Shared): as medidas da COMUNIDADE e do LIKE na tela, em pixels de referência (o Config já está perto do tamanho
	máximo de um script, e só a tela usa isto). As regras e os números do prêmio ficam no Config.Club.
	  Looks   a cor de cada cartãozinho e os desenhos dele: o primeiro que já tiver ID (o último é o de antes, até o novo ser enviado)
	  Card    os dois cartões (ClubCard), no canto da nota rápida. Peek = quanto o desenho passa do alto do papel; Art = o tamanho dele; Head = a letra do título;
	          SayH = as duas linhas da frase do like. Wait, Settle, Tick, Stay, In e Out são como os do Config.UI.Rate; Arm = o dedo que já estava ali não aperta
	          nada; Read = só depois disto um toque fora fecha (s)
	  Strip   a faixa da janela PRESENTES (ClubStrip). H e HTall = a altura dela, deitada e com o celular em pé (mais estreita que TwoLines, em duas linhas);
	          WindowH = a altura da janela com ela
]]

return {
	Looks = {
		Club = { Tone = "Raro", Icons = { "comunidade", "mi_presentes", "presente" } },
		Fav = { Tone = "Epico", Icons = { "favoritar", "kit_i_estrela", "mi_estrela" } },
		Like = { Tone = "Evento", Icons = { "curtir", "cara_4" } },
	} :: { [string]: { Tone: string, Icons: { string } } },
	Card = {
		W = 410, H = 174, Peek = 18, Art = 122, Pad = 14, Head = 36, Letter = 28, Chip = 42, SayH = 50, ButtonH = 50, Cross = 42,
		Wait = 25, Settle = 0.6, Tick = 0.25, Stay = 14, Arm = 0.5, Read = 1.5, In = 0.42, Out = 0.24,
	},
	Strip = {
		Tone = "Epico", H = 60, HTall = 84, Gap = 12, WindowH = 644, TwoLines = 800, Side = 12, Art = 72, Head = 30, Letter = 27, Chip = 42, ChipGap = 24,
		ButtonW = 160, ButtonH = 46, StampW = 154, StampH = 38, SealW = 100,
	},
}
