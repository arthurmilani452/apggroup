--[[
	FloorBook (ModuleScript em ReplicatedStorage > Shared): os números dos ANDARES POR DENTRO da base (as contas: Shared/FloorRules; as medidas e o contrato das
	salas: Shared/FloorLayout; quem manda: Game/Floors). Num módulo próprio porque o Config está perto do tamanho máximo.
	Da Pedra (nível 4) em diante a base tem, por dentro, um andar por minério, em cima do salão. No meio de cada um, um monte daquele minério que enche sozinho.
	O dono recolhe; quem invade pode levar um. O andar é sempre o número do minério no LevelBook.Ores: 2 = Pedra ... 8 = Diamante; o 1 é o salão.
	Nunca mude depois de publicar: o campo Floors do save.
]]

return {
	On = true, -- false = sem elevador e sem andares: o jogo de antes, inteiro
	Full = 7200, -- em quanto tempo o monte enche (s): 2 horas, também com o dono fora, até um cheio
	Least = 0.05, -- menos cheio que isto está vazio: ninguém recolhe nem leva
	Sizes = { 0.05, 0.25, 0.5, 0.75, 0.98 }, -- a partir de quanto o monte tem cada um dos 5 tamanhos que se veem

	-- quanto vale um monte CHEIO. Times = vezes, do primeiro andar (Pedra) ao sétimo (Diamante): o de cima sempre vale mais, para o dono e para o ladrão
	Times = { 1, 1.2, 1.4, 1.6, 1.8, 2, 2.2 },
	-- para o DONO: segundos da máquina de dinheiro dele. Os sete juntos dão 40 x 11,2 = 448 s a cada 2 h: quem só tem a máquina e recolhe todos na hora em que enchem
	-- faz o caminho do nível 1 ao 30 em 4% menos tempo; quem também rouba, em 2% (o teto combinado é 5%; a conta está no tests/floors_spec.luau)
	Own = 40,
	-- para o LADRÃO: vezes o caixa da loja grande da zona mais alta que ELE já roubou (entre um item Raro, 1,5, e um Épico, 4), em preço de rua: na entrega sobe
	-- com o nível de quem entrega, como todo roubo (LevelRules.Loot). Na base completa dá de 80 s (Pedra) a 176 s (Diamante) da máquina dele
	Good = 2.5,
	-- o teto, em segundos da máquina de quem ENTREGA, para o sétimo andar (os de baixo, na proporção do Times). É a metade do que um cofre cheio paga na base completa
	-- (40% de 20 min = 480 s): roubar o andar de um rico nunca pula nível, e o cofre continua sendo o prêmio grande
	Most = 240,

	PerRaid = 2, -- tesouros de andar por invasão (a mesma abertura da porta), ao todo; cada ladrão leva um malote só, do cofre ou de um andar
	Hold = { Own = 0.6, Steal = 3.6, Each = 0.2 }, -- segurar o botão (s): o dono; o ladrão no primeiro andar e quanto soma cada andar mais alto (Pedra 3,6; Diamante 4,8)
	Prompt = 8, -- de quantos studs o monte oferece o botão
	-- o elevador: a viagem (s) até o primeiro andar e quanto soma cada andar mais alto (Pedra 1,7; Diamante 2,6), de quantos studs a porta oferece o botão, a folga de lag
	-- ao conferir a distância (studs), pedidos por segundo e a espera entre uma viagem e outra da mesma pessoa (s)
	Ride = { Time = 1.7, Each = 0.15, Prompt = 7, Slack = 4, Rate = 4, Every = 0.6 },
	Event = "andar", EventStolen = "andar_roubado", -- Analytics: o dono recolheu, e o ladrão levou (valor: quanto; campo: o minério)
}
