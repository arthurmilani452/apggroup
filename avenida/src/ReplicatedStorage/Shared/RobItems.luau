--[[
	RobItems: o roubo dos ITENS das vitrines, em dados, um jeito para cada raridade: nas lojas grandes (o item dentro da caixa de vidro) e nas
	lojinhas (o item num pedestal aberto). As contas são as do Shared/RobPose e o formato é o do Shared/RobActs (leia lá: Keys, Beats, Shots). Puro.
	As cenas estão em dois módulos: o RobItemsBig e o RobItemsSmall.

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
	  quadros a mais: I = o item (x e z em MEIOS LADOS dele, y em ALTURAS: { "I", 1, 0.5, 0 } é o meio do lado direito, seja qual for o item);
	        P = a outra peça; H = o quadril (os pés de quem está pendurado); R e L = a palma, em pé, virada para onde ele olha (só para Item, Prop
	        e Lines); X = a ponta da ferramenta
	  Teeth = { x, y, z, largura, altura }: os cacos que ficam na moldura depois do 1º Burst; Money.Glass = quantos cacos voam
	  Cut = { x, y, z, raio, Glass = true, Color }: o corte redondo no vidro; a rodela sai grudada na outra peça (a base da ventosa)
	  Tune (batida) = uma notinha de música: o assobio
	A câmera pode ser espelhada (x trocado) quando de um lado tem parede: a cena tem de ficar boa dos dois lados.
	  • RobItems.For(loja, raridade) -> cena?
]]

local Config = require(script.Parent.Config)

local RobItems = {}

RobItems.Acts = {} :: { [string]: any } -- pelo Style
for _, group in { "RobItemsBig", "RobItemsSmall" } do
	for name, act in require((script.Parent :: any)[group]) :: any do
		RobItems.Acts[name] = act
	end
end

local BIG = { Comum = "Smash", Raro = "Cut", Epico = "Swap", Lendario = "Rope" }
local SMALL = { Comum = "Sneak", Raro = "Magic", Epico = "Fishing" }

function RobItems.For(shopId: any, rarity: any): any
	local list = if Config.SmallShops[shopId] then SMALL elseif Config.Shops[shopId] then BIG else nil
	local name = list and list[rarity]
	return if name then RobItems.Acts[name] else nil
end

return RobItems
