--[[
	RobItems: o roubo dos ITENS das vitrines, em dados, um jeito para cada raridade: nas lojas grandes (o item dentro da caixa de vidro) e nas
	lojinhas (o item num pedestal aberto). As contas são as do Shared/RobPose e o formato é o do Shared/RobActs (leia lá: Keys, Beats, Shots). Puro.
	As cenas estão em três módulos: o RobItemsBig, o RobItemsSmall e o RobItemsHack (o Lendário, com o desafio do hacker no meio).

	O quadro: a origem no meio do TAMPO do pedestal, -Z para o lado em que o ladrão está, +X e -X os lados, +Y para cima, em studs. O chão da
	loja fica em y = -4 (grandes), -4,4 (Lendário, com um degrau redondo de raio 3,4 em -3,9) e -3,2 (lojinhas). O pedestal das grandes tem 4,4 de
	lado e o vidro 3,8 x 3,8 x 5,2 de altura (Lendário: 4,4 x 4,4 x 5): o vidro da frente fica em z = -1,9 (-2,2). O das lojinhas é redondo, 3,4.
	O que estas cenas têm a mais:
	  Item   o item: { quadro, x, y, z, giros }: o meio da BASE dele. Sem nada, flutua no lugar ({ "C", 0, 0.3, 0 }); false = sumiu
	  Fit    0 = do tamanho de verdade; 1 = do tamanho de carregar (Act.Carry = o maior lado, em studs); 2 = sumiu (encolhe até o fim)
	  Prop   a outra peça da cena (Act.Prop = o modelo; ventosa, saco de areia, pano): { quadro, x, y, z, giros, tamanho } ou false
	  Pane   o vidro da frente: 0 no lugar, 1 levantado (Act.Pane = { x, y da base, z, largura, altura, quanto sobe })
	  Line   1 = as cordas e linhas aparecem (Act.Lines = { { From = { quadro, x, y, z }, To = { ... }, Thick, Color } })
	  Beam   os lasers, de 0 a 1 (Act.Beams = { { { x, y, z }, { x, y, z }, balanço } })
	  quadros a mais: S = na altura dos olhos: { "S", x, 0, z } põe o MEIO do item sempre na mesma altura (Act.Eye), baixinho ou comprido, para
	        ele aparecer igual na câmera; I = o item (x e z em MEIOS LADOS dele, y em ALTURAS: { "I", 1, 0.5, 0 } é o meio do lado direito, seja qual for o item);
	        U = pendurado nas mãos de quem está de cabeça para baixo (a altura é a do TOPO do item); P = a outra peça; H = o quadril (os pés de quem está pendurado); R e L = a palma, em pé, virada para onde ele olha (só para Item, Prop
	        e Lines); X = a ponta da ferramenta
	  Web    a trinca do vidro da frente, de 0 a 1 (Act.Break: onde a pancada pega); no 1º Burst ele estoura pelas linhas dela
	  Glory  os raios atrás do item na hora do troféu, de 0 a 1 (na cor da raridade)
	  Case = { meio lado, altura }: os outros três lados do vidro (o da loja some na cena); Pane, Break, Cut e Slow (a câmera lenta dos cacos): no
	        Shared/RobGlass. Money.Glass = quantos farelos de vidro voam junto
	  Cut = { x, y, z, raio }, CutGlass = true, CutColor = { r, g, b }: o corte redondo no vidro; no 1º Burst a rodela sai grudada na outra peça (a
	        base da ventosa) e fica o buraco. DiscAt = o quanto o meio da rodela fica longe da ventosa, para ela não tapar o rosto
	  Eye    a altura do quadro S (sem ela, 1,7)
	  Lights = { { x, y, z, alcance, brilho, r, g, b, acende?, apaga?, pisca? } }: as luzes de cinema (StarterPlayerScripts/RobCase)
	  Grade  { Brightness, Contrast, Saturation, Side }: o tom de cinema desta cena, se não for o de todas (Config.RobberyFX.Scene.Grade)
	  Kick   o quanto a mais a câmera sacode em cada pancada (e a lente dá um soco); Floor = a altura do chão da loja, para os cacos
	  VFX    { Hit = nome, Burst = nome, Click = nome, Glory = nome }: o modelo do VFX Studio de cada momento, se não for o de sempre (RobStage)
	  Tune (batida) = uma notinha de música: o assobio; Sweat = gotas de suor; Bang = o "!" do susto em cima da cabeça
	A câmera pode ser espelhada (x trocado) quando de um lado tem parede: a cena tem de ficar boa dos dois lados. E uma câmera com parede na frente
	gira em volta do ponto que ela olha até achar lugar (até 100 graus; Turn = 15 num Shot segura isso, para uma câmera que só serve dali). Um Shot
	pode ter Else = { A, B }: a câmera que entra no lugar dela quando ela não cabe (um balcão colado na vitrine).
	  • RobItems.For(loja, raridade) -> cena?
]]

local Config = require(script.Parent.Config)

local RobItems = {}

RobItems.Acts = {} :: { [string]: any } -- pelo Style
for _, group in { "RobItemsBig", "RobItemsSmall", "RobItemsHack" } do
	for name, act in require((script.Parent :: any)[group]) :: any do
		RobItems.Acts[name] = act
	end
end

local BIG = { Comum = "Smash", Raro = "Cut", Epico = "Swap", Lendario = "Vault" }
local FAR = { Eletronicos = { Epico = "Rope" }, Joalheria = { Epico = "Rope" } } :: { [string]: any } -- as lojas de longe: o épico desce do teto pela corda
local SMALL = { Comum = "Sneak", Raro = "Magic", Epico = "Fishing" }

function RobItems.For(shopId: any, rarity: any): any
	local list = if Config.SmallShops[shopId] then SMALL elseif Config.Shops[shopId] then BIG else nil
	local far = FAR[shopId]
	local name = (far and far[rarity]) or (list and list[rarity])
	return if name then RobItems.Acts[name] else nil
end

return RobItems
