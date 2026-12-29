# Suas animações, câmeras e efeitos

O jogo já tem uma versão pronta de tudo o que está nesta lista. Você não precisa fazer nada para ele funcionar.
Quando você fizer a sua versão, ela entra no lugar da nossa. Pode ser uma só, na ordem que quiser.

São três tipos de coisa:

| O que é | Onde você faz | O que você me manda |
|---|---|---|
| 1. Movimento do boneco (e 4. o das armas) | Moon Animator ou o Animation Editor do Roblox | o número (ID) da animação |
| 2. Câmera das duas cenas | Moon Animator | o arquivo da pasta |
| 3. Efeito (fumaça, faísca, água) | VFX Studio | o arquivo do efeito |

> Importante: não deixe nada só no Studio. Cada versão nova do jogo troca o lugar inteiro, e o que estava só lá se perde.
> Mande o número ou o arquivo, que eu coloco na versão seguinte.

---

## 1. Movimento do boneco

### Como fazer
1. Abra o Studio e crie um boneco **R15** (menu Avatar, "Rig Builder"). O jogo também aceita bonecos antigos (R6), mas a sua animação só toca em R15.
2. Anime esse boneco. O boneco olha **para a frente**.
3. Publique no Roblox. Na tela de publicar, em "Creator", escolha o **grupo dono do jogo**, e não a sua conta. Se for na sua conta, o Roblox não deixa tocar no jogo e a nossa versão continua valendo.
4. Copie o número da animação e me mande junto com o nome da lista. Exemplo: `Punch = 1234567890`.

O nome tem de ser igual ao da lista, com as mesmas letras maiúsculas.

### A lista

**Pancadas**

| Nome | O que mostra | Duração |
|---|---|---|
| `Punch` | Soco: puxa o braço, bate rápido e volta | 0,45 s |
| `Melee` | Golpe com taco de madeira, taco de alumínio e pé de cabra | 0,6 s |
| `Throw` | Joga o chinelo por cima do ombro | 0,55 s |
| `Shoot` | Tiro do estilingue e da pistola de brinquedo, com um tranco | 0,35 s |
| `Dizzy` | Tonto, balançando a cabeça. **Repete sem parar** | 1,8 s |

O golpe acerta na hora do clique. Por isso, deixe a batida bem no começo (até 0,2 s). A velocidade da arma não muda com a animação.

**Roubo**

| Nome | O que mostra | Duração |
|---|---|---|
| `Carry` | Segurando o malote enquanto anda. **Repete** | 0,8 s |
| `GrabCash` | Pegando dinheiro do caixa com as duas mãos. **Repete**; toca 4 vezes durante um roubo, mais rápido ou mais devagar conforme a loja | 0,9 s |

**Fuga**

| Nome | O que mostra | Duração |
|---|---|---|
| `ThrowSmoke` | Joga a bomba de fumaça no chão com a mão direita. A bomba sai da mão em 0,2 s | 0,6 s |
| `DropBanana` | Larga a casca de banana para trás | 0,55 s |
| `Slip` | O policial escorrega na casca: pés para cima, cai de costas, levanta. O jogo estica para 2 s | 1,9 s |
| `SkateOn` | Dá o impulso e sobe no skate | 0,6 s |
| `SkateRide` | Em cima do skate, de joelhos dobrados. **Repete** | 1,4 s |
| `SkateFall` | Voa de braços para a frente, cai de barriga, escorrega e levanta sacudindo a cabeça | 1,5 s |
| `HideJump` | Pula para dentro da lixeira ou do arbusto. Só o corpo: o jogo é que leva o boneco até lá | 0,55 s |
| `HideOut` | Sai da lixeira ou do arbusto | 0,75 s |
| `SewerDown` | Desce no bueiro. No fim, o corpo tem de estar 7,5 studs para baixo | 0,7 s |
| `SewerUp` | Sai do bueiro de braços para cima. Começa 7,5 studs para baixo e termina em pé | 0,9 s |
| `Escaped` | Comemora: despistou a polícia | 1,4 s |

**Perseguição da polícia**

| Nome | O que mostra | Duração |
|---|---|---|
| `DiveReady` | O policial avisa que vai se jogar: braços para cima, depois abaixa e joga os braços para trás. As pernas seguem correndo | 0,45 s |
| `Dive` | O bote: voa de barriga com os braços esticados. O jogo ajusta para o tempo do voo | 0,6 s |
| `DiveDown` | De cara no chão, bate os pés e levanta. O jogo estica para 2 s | 1,6 s |
| `Brace` | Fecha a rua feito goleiro, de braços abertos. **Repete** | 0,7 s |
| `Pant` | Desistiu: mãos no joelho, bufando. **Repete** | 0,9 s |
| `Stumble` | O jogador tropeça e quase cai. As pernas seguem correndo | 0,8 s |

**Cena de abertura**

| Nome | O que mostra | Duração |
|---|---|---|
| `Leap` | O salto por cima da câmera com o saco nas costas. Só o corpo: a cena é que leva o boneco para o alto | 0,84 s |
| `SewerPeek` | Só a cabeça para fora do bueiro, com a tampa em cima: olha para os dois lados, leva um susto e some. O corpo fica uns 4 studs para baixo | 1,4 s |
| `Shrug` | O policial que chega tarde: olha para o bueiro fechado e abre os braços, "sumiu!" | 1,3 s |

**Loja de Robux**

| Nome | O que mostra | Duração |
|---|---|---|
| `VipPose` | A pose do VIP: agacha, pula girando, cai num joelho com o braço para o céu e termina de braços cruzados | 3,4 s |

**Entrando em casa**

| Nome | O que mostra | Duração |
|---|---|---|
| `HomeKey` | Na porta de casa: estica o braço direito, vira a chave e empurra a porta. Só da cintura para cima, porque as pernas continuam andando. O jogo ajusta para o tempo da porta | 1 s |
| `HomeSneak` | Quem invade: anda agachado, pé ante pé, com a lanterna na mão direita, da porta da rua até a imagem abrir lá dentro. **Repete** | 0,72 s |

**O boneco vivo**

O jogo toca estas sozinho, e para na hora em que a pessoa anda, bate, sobe no skate ou pega o malote.

| Nome | O que mostra | Duração |
|---|---|---|
| `CountCash` | Parado: conta o maço de notas que está na mão esquerda. **Repete** | 0,9 s |
| `CoinFlip` | Parado: joga a moeda para cima com a mão direita e pega. A moeda sai da mão em 0,34 s e volta em 1,14 s | 1,8 s |
| `LookAround` | Parado: olha para um lado e depois para o outro, com a mão na testa, procurando a polícia | 2,8 s |
| `TipToe` | Dentro da loja, antes do alarme, e na casa dos outros: anda na ponta dos pés, curvado. **Repete**; vai mais rápido se a pessoa anda mais rápido | 1 s |
| `Winded` | Acabou o fôlego: mãos no joelho, o corpo subindo e descendo. **Repete** | 1 s |
| `RollLand` | Caiu de muito alto: dá uma cambalhota para a frente e sai de pé | 0,74 s |

**O povo no alarme**

| Nome | O que mostra | Duração |
|---|---|---|
| `HandsUp` | O atendente atrás do balcão: mãos para o alto, tremendo inteiro. **Repete** | 0,44 s |
| `Panic` | Quem foge sem ter corrida própria (o atendente das lojas) e quem está com o cachorro da casa pendurado na calça: braços para cima, balançando. Só da cintura para cima, porque as pernas continuam correndo. **Repete** | 0,5 s |

**O povo da rua**

As 12 pessoas da calçada têm animações só delas, feitas em código: cada uma anda, para com uma mania, pula de susto no alarme e foge do seu jeito. Elas ainda não têm lugar para ID nesta lista. Se você quiser trocar uma, me diga qual, que eu abro o lugar.

**A comemoração da entrega**

Quanto mais vale a entrega, maior a festa.

| Nome | O que mostra | Duração |
|---|---|---|
| `CheerPunch` | Entrega pequena: pula e dá um soco no ar | 1 s |
| `CheerRain` | Entrega boa: joga as notas para cima e fica embaixo da chuva, de braços abertos | 1,9 s |
| `KneeSlide` | Entrega grande: o escorregão de joelho de quem fez gol | 1,7 s |
| `ChineloDance` | Entrega de cinema: a dancinha do chinelo, com o chinelo na mão direita e a outra na cintura | 2,6 s |

**A roda-gigante da Praia**

| Nome | O que mostra | Duração |
|---|---|---|
| `WheelSit` | Sentado na meia fruta: braços na beirada, os pés para cima remando um de cada vez, a cabeça passeando pela vista. **Repete** | 4 s |
| `ParasolFly` | Descendo de guarda-sol: as duas mãos no cabo, lá em cima, e as pernas pedalando no vento. **Repete** | 1,4 s |

**A vingança**

| Nome | O que mostra | Duração |
|---|---|---|
| `Estalo` | Entrou na casa de quem roubou ele: estala os dedos na frente do peito e entorta o pescoço para um lado e para o outro. Só da cintura para cima, porque a pessoa pode estar andando | 1,2 s |

**Os guardas da casa**

| Nome | O que mostra | Duração |
|---|---|---|
| `PetDog` | O carinho no cachorro da casa: num joelho, esfregando a barriga dele | 2,8 s |

Os cinco cachorros e o jeito de cada segurança (o Seu Zé cochilando, a Dona Neide batendo o chinelo na mão) são feitos em código e ainda não têm lugar para ID.

**Preso na rede da Lança-Rede**

| Nome | O que mostra | Duração |
|---|---|---|
| `NetHop` | Com as pernas presas na rede da Lança-Rede: pulando no lugar. **Repete**. Só pernas e corpo: os braços ficam livres para bater | 0,56 s |

Em `SewerDown` e `SewerUp`, para descer ou subir o corpo inteiro, mova a peça **LowerTorso**.

Com a sua animação no `SkateRide`, ela toca sempre igual e a prancha fica parada embaixo do pé. A remada que acompanha a velocidade, o corpo e a prancha tombando na curva, a manobra no pulo e a freada só existem na nossa versão.

---

## 2. Câmera das duas cenas

| Nome | O que mostra | Duração |
|---|---|---|
| `Sewer` | A viagem pelo bueiro: olha o buraco, entra, e aparece na saída | sempre 2 s (o jogo estica ou aperta a sua para caber) |
| `Escaped` | "ESCAPOU!": a câmera em volta do jogador | a que você fizer, de 0,5 a 4 s. Sugestão: 1,5 s |

O nosso escuro com o túnel (no bueiro) e o nosso letreiro (no "ESCAPOU!") continuam por cima da sua câmera.

### Como fazer
1. Monte a cena num lugar vazio, com o centro dela em **0, 0, 0**, no chão. Esse ponto vira o bueiro (na `Sewer`) ou os pés do jogador (na `Escaped`).
2. O boneco olha para o lado **-Z**, que é a frente no Studio.
3. Anime a câmera.
4. A câmera tem de virar uma **pasta com um CFrameValue por quadro**, e o nome de cada um é o número do quadro: `0`, `1`, `2`, `3`... O jogo conta 60 quadros por segundo. Pode faltar quadro no meio: o jogo completa.
5. Dê à pasta o nome `Sewer` ou `Escaped`. Se os quadros estiverem numa pasta de dentro chamada `Frames`, também funciona.
6. Clique na pasta com o botão direito, "Save to File", e me mande o arquivo. No jogo ela fica em `ReplicatedStorage/CameraPaths`.

Se você já fez a cena longe do 0, 0, 0, não refaça: ponha dentro da pasta mais um CFrameValue chamado `Origem`, com a posição do centro da sua cena.

Na `Sewer`, a primeira metade é em volta do bueiro de entrada e a segunda metade, em volta do de saída.

Eu não abro o Moon Animator daqui. Então não sei dizer qual botão dele cria essa pasta. Se o seu não criar assim, mande o arquivo do jeito que ele salva e eu converto.

---

## 3. Efeitos do VFX Studio

### Como fazer
1. Faça o efeito e junte tudo num **Model** (ou numa peça só) com o nome da lista.
2. O centro do Model é o ponto onde o efeito aparece. A frente não importa: ele nunca é girado.
3. Em cada emissor de partículas, crie um atributo chamado **EmitCount** (número): quantas partículas saem de uma vez. Sem ele, saem 20.
4. Clique no Model com o botão direito, "Save to File", e me mande. No jogo ele fica em `ReplicatedStorage/VFX`.

### A lista

| Nome | O que mostra | Onde fica o centro | Quanto dura |
|---|---|---|---|
| `Smoke` | A nuvem da bomba de fumaça, com uns 22 studs de largura | no chão | 6 s |
| `Slip` | O escorregão: estrelinhas, casca voando | no chão | até 1 s |
| `HideShake` | Folhas ou poeira quando alguém entra ou sai da lixeira ou do arbusto (é o mesmo para os dois) | no meio da lixeira | até 1 s |
| `SewerBurst` | Água e tampa do bueiro. Toca na entrada e na saída | no chão | até 1,3 s |
| `SkateTrail` | O risco atrás do skate. **Fica ligado** enquanto ele anda | no chão, atrás do pé | sempre ligado |
| `Hit_Guard` | Batida do segurança ou do policial | em quem apanhou | até 0,5 s |
| `MelhoriaBase` | A peça nova da base batendo no chão: poeira, anel de luz e notas | na peça, no chão | até 3 s |
| `CofreAberto` | O dinheiro pulando do cofre aberto (a porta e a luz são nossas) | na boca do cofre | até 1,7 s |
| `Portao` | O portão da base arrombado: a faísca do trinco (as folhas e o cadeado voando são nossos) | no trinco | até 1 s |
| `Comemoracao` | A chuva de notas da entrega | no pé de quem entregou | até 2 s |
| `Caixa_Pancada` | Cada pancada no caixa da loja | onde a ferramenta bate | até 0,5 s |
| `Caixa_Estouro` | A gaveta (ou a tampa) do caixa abrindo de uma vez | na boca da gaveta | até 1 s |
| `Caixa_Dinheiro` | As notas entrando no saco | na boca do saco | até 0,5 s |
| `Item_Pancada` | Cada pancada para tirar um item da vitrine | onde bate | até 0,5 s |
| `Item_Estouro` | A hora em que o item se solta | onde ele se solta | até 1 s |
| `Item_Pegou` | A mão fechando no item | no item | até 0,4 s |
| `Item_Trofeu` | O item levantado para a câmera, no fim (do raro para cima: a cena do comum é curta e não tem) | no meio do item | até 1 s |
| `Vidro_Trinca` | O primeiro soco no vidro (só nos itens comuns das lojas grandes) | onde o punho bate | até 0,5 s |
| `Vidro_Estouro` | O vidro estourando em volta do punho | onde o punho passa | até 1 s |
| `Hack_Plug` | Item Lendário: o fio entrando na tomada da vitrine | na tomada | até 0,5 s |
| `Hack_Trava` | Item Lendário: uma trava estourando (o pregador que voa continua sendo o nosso) | na trava, no canto do pedestal | até 0,5 s |
| `Hack_Abertura` | Item Lendário: a vitrine abrindo, com fumaça e luz dourada. O pedestal tem 5 studs de lado; se quiser fumaça nos quatro cantos, ponha os quatro no mesmo Model | na frente do vidro, embaixo | até 1,5 s |
| `Hack_Choque` | Item Lendário: o choque de quem errou | na tomada | até 0,6 s |
| `Hack_Trofeu` | Item Lendário: o item subindo e, depois, levantado para a câmera | no meio do item | até 1 s |
| `MalaPop` | A mala trancada saltando do caixa (ou da pilha do banco) para a mão de quem roubou | de onde ela sai | até 0,5 s |
| `MalaLand` | Nas cinco cenas de abrir: a mala cai no meio do tapete da bancada | no tampo, embaixo da mala | até 0,5 s |
| `MalaTap` | Mala Comum e do Amanhã: a batidinha do martelo do Zé | no tampo, embaixo da mala | até 0,3 s |
| `MalaLock` | Um cadeado estourando: um na Comum, dois na Rara, três na Épica | no tampo, embaixo da mala | até 0,6 s |
| `MalaLid` | Mala Comum, Rara e do Amanhã: a tampa abrindo | no tampo, embaixo da mala | até 1 s |
| `MalaPrize` | Mala Comum, Rara, Épica e do Amanhã: o prêmio chegando na mão | no tampo, embaixo da mala | até 1 s |
| `MalaLeak` | Mala Rara: a luz azul vazando pela fresta | no tampo, embaixo da mala | até 1 s |
| `MalaShake` | Mala Rara: a mala dando uma tremida | no tampo, embaixo da mala | até 0,3 s |
| `MalaClick` | Mala Rara e Lendária: o clique da gazua no cadeado | no tampo, embaixo da mala | até 0,3 s |
| `MalaSmoke` | Mala Rara: a fumaça azul saindo da boca da mala | no tampo, embaixo da mala | até 1,5 s |
| `MalaRise` | Mala Rara: o prêmio subindo na coluna de luz | no tampo, embaixo da mala | até 1 s |
| `MalaDark` | Mala Épica e Lendária: a sala escurecendo | no tampo, embaixo da mala | até 1 s |
| `MalaBolt` | Mala Épica: o raio preso dentro da mala | no tampo, embaixo da mala | até 0,4 s |
| `MalaLink` | Mala Épica: cada par de elos da corrente arrebentando | no tampo, embaixo da mala | até 0,3 s |
| `MalaWind` | Mala Épica: a ventania saindo da mala para cima da pessoa | no tampo, embaixo da mala | até 0,5 s |
| `MalaBlast` | Mala Épica: a tampa voando | no tampo, embaixo da mala | até 1 s |
| `MalaSpot` | Mala Lendária: o canhão de luz acendendo em cima da mala | no tampo, embaixo da mala | até 0,5 s |
| `MalaThump` | Mala Lendária: a mala batendo feito coração | no tampo, embaixo da mala | até 0,3 s |
| `MalaSlow` | Mala Lendária: cada um dos três cadeados, em câmera lenta | no tampo, embaixo da mala | até 0,6 s |
| `MalaBloom` | Mala Lendária: a mala abrindo feito flor | no tampo, embaixo da mala | até 1,5 s |
| `MalaFall` | Mala Lendária: a pessoa caindo sentada com o clarão | no tampo, embaixo da mala | até 0,6 s |
| `MalaGlory` | Mala Lendária: o prêmio erguido para a câmera | no tampo, embaixo da mala | até 1,5 s |
| `MalaClap` | Mala Lendária: a palma do Zé, no fim | no tampo, embaixo da mala | até 0,3 s |
| `MalaWake` | Mala do Amanhã: a martelada acorda a lua que dorme na tranca, e ela sobe | no tampo, embaixo da mala | até 0,6 s |
| `TunelTerra` | O túnel da casa: a terra voando do buraco enquanto o Doutor Tatu cava. Toca a cada pazada (três) e a cada espirro lá de baixo (dois) | no meio do buraco, no chão, com a frente para a pessoa. O monte de terra fica na frente, no lado **+X** (uns 2,5 studs para o lado e 2,4 para a frente) | até 0,8 s |
| `TunelFaisca` | A viagem no túnel: a faísca das rodas na freada. Toca três vezes, uma atrás da outra | embaixo do carrinho, no trilho, com a frente para onde ele corre | até 0,5 s |
| `TunelTremor` | O fim da viagem no túnel: as pedrinhas e a poeira dançando em volta da tampa do bueiro, logo antes de ela pular (a tampa pulando é o `SewerBurst`) | no meio da tampa, no chão | até 0,6 s |
| `Arrancada` | A poeirinha do pé quando alguém arranca correndo (só na tela de quem corre) | no chão, atrás do pé | até 0,5 s |
| `Freada` | A poeirinha do pé quando quem vinha correndo para de uma vez (só na tela de quem corre) | no chão, na frente do pé | até 0,6 s |
| `Passo10` | O pé de quem corre no nível 10 ao 19 da esteira: poeira. **Fica ligado** enquanto ele corre no chão, e quem está perto vê | no chão, atrás do pé | sempre ligado |
| `Passo20` | O pé de quem corre no nível 20 ao 29 da esteira: faísca. **Fica ligado** enquanto ele corre no chão, e quem está perto vê | no chão, atrás do pé | sempre ligado |
| `Passo30` | O pé de quem corre no nível 30 ao 39 da esteira: fagulha azul. **Fica ligado** enquanto ele corre no chão, e quem está perto vê | no chão, atrás do pé | sempre ligado |
| `Passo40` | O pé de quem corre no nível 40 ao 49 da esteira: fogo. **Fica ligado** enquanto ele corre no chão, e quem está perto vê | no chão, atrás do pé | sempre ligado |
| `Passo50` | O pé de quem corre no nível 50 ao 59 da esteira: fogo azul. **Fica ligado** enquanto ele corre no chão, e quem está perto vê | no chão, atrás do pé | sempre ligado |
| `Passo60` | O pé de quem corre no nível 60 ao 69 da esteira: raio roxo. **Fica ligado** enquanto ele corre no chão, e quem está perto vê | no chão, atrás do pé | sempre ligado |
| `Passo70` | O pé de quem corre no nível 70 ao 79 da esteira: fogo verde. **Fica ligado** enquanto ele corre no chão, e quem está perto vê | no chão, atrás do pé | sempre ligado |
| `Passo80` | O pé de quem corre no nível 80 da esteira: cometa dourado. **Fica ligado** enquanto ele corre no chão, e quem está perto vê | no chão, atrás do pé | sempre ligado |
| `PuddleSplash` | O policial caindo na poça da Cidade Neon: a água espirrando em volta dele (ele caindo é a animação de sempre) | na água, onde ele cai | até 0,9 s |
| `PuddleStep` | O espirrinho de cada passo de quem corre por dentro da poça | na água, no pé | até 0,5 s |
| `TremApito` | O trem do Deserto acordando: o apito | na boca do apito | até 2 s |
| `TremFumaca` | O trem do Deserto acordando: cada baforada da chaminé | na boca da chaminé | até 2 s |
| `TremPorta` | A porta do vagão batendo na cara do policial | no meio da porta | até 1 s |
| `RodaPulo` | A roda-gigante da Praia: o pulo da cabine, o guarda-sol abrindo | no meio do corpo de quem pula | até 1,5 s |
| `RodaPouso` | O fim do voo de guarda-sol: a areia (ou a água) espirrando | no chão, onde a pessoa pousa | até 2 s |
| `CorridaPerua` | A largada da corrida: a perua velha freando atravessada atrás da fila. O seu entra no lugar da poeira dos pneus | no meio da perua, no chão, com a frente dela para a calçada | até 1,5 s |
| `CorridaFita` | A chegada da corrida: a fita arrebentando no peito de quem cruza. O seu entra no lugar do confete; a cena passa em câmera lenta | no rasgo da fita, na altura do peito, com a frente para onde a pessoa corre | até 0,9 s |
| `CorridaPodio` | O pódio da corrida: a medalha de ouro acabou de chegar no peito de quem ganhou. O seu entra no lugar do confete | em cima da cabeça do 1º lugar, com a frente para a rua | até 2,5 s |
| `VeiculoAbre` | O veículo novo que a corrida deu: a caixa de madeira que desceu de guarda-sol abre e as tábuas caem para os lados. O seu entra no lugar da palha voando e da fumaça (a caixa, o mico e o veículo saindo são nossos) | no meio da caixa, 2 studs acima do chão | até 1,5 s |
| `Juros` | A vingança: o carimbo gigante batendo no malote de quem pegou o dinheiro de volta (o carimbo e o recado "COM JUROS!" são nossos) | onde ele bate, na barriga do saco | até 0,8 s |
| `CoroaPousa` | A coroa da avenida pousando no telhado de quem a ganhou. O seu entra no lugar da poeira de ouro (a coroa voando e assentando é nossa) | no telhado, embaixo da coroa | até 1 s |
| `TenisPousa` | O tênis de ouro pousando em cima da esteira de quem passou na frente. O seu entra no lugar do brilho dourado (o tênis voando é nosso) | em cima da esteira, embaixo da sola | até 1 s |
| `GatoChega` | O gatinho mecânico mordendo a máquina de dinheiro, e a caixinha de luz dele aparecendo na parede, do lado de fora. O seu entra no lugar da faísca | nos dentes dele, ou no buraco da caixinha, com a frente para fora | até 0,6 s |
| `GatoSolta` | Alguém arrancou o fio: o gatinho pula da caixinha. O seu entra no lugar da faísca (a fuga até o bueiro é nossa) | no buraco da caixinha, com a frente para fora | até 0,6 s |
| `GatoSome` | Acabou o tempo do gatinho: a caixinha some da parede. O seu entra no lugar da fumacinha | na caixinha, com a frente para fora | até 0,8 s |
| `CartaoTac` | O cartão do ladrão grudando na plaquinha da porta: o "tac". O seu entra no lugar da poeirinha | no meio do cartão, com a frente para a rua | até 1 s |
| `QuadrilhaToque` | Entrou alguém no bando: as mãos se batendo no alto. O quadrinho com os bonecos aparece na tela; o seu efeito toca no mundo, em volta da pessoa | no meio do corpo | até 1 s |
| `QuadrilhaBau` | O baú da quadrilha estourando a tampa. O baú aparece na tela; o seu efeito toca no mundo, em volta da pessoa | no meio do corpo | até 1,5 s |
| `CaoVisual` | O cachorro da casa vestindo um visual raro: o clarão em que ele aparece transformado (o biscoito, o giro e o brilho são nossos) | no meio do cachorro, no ar, com a frente para onde ele olha | até 1,5 s |
| `PresenteEstouro` | O pombo-correio entregando o presente: a embalagem abre de uma vez (a tampa, o pombo voando e a surpresa de dentro são nossos) | na boca da embalagem, no ar | até 1,5 s |
| `ArmaRara` | A arma rara aparecendo: a boca do malote abre (o malote tremendo, a luz e a arma saindo são nossos). O seu entra no lugar da nossa nuvem | na boca do malote, no ar | até 1,5 s |
| `EsteiraNivel` | A esteira subiu um nível | no meio da lona | até 1,5 s |
| `EsteiraTroca` | Chegou uma esteira nova: a festa grande | no meio da lona | até 2,5 s |
| `Esteira_Velha` | Faísca na tomada, fumaça no motor, porca pulando fora. **Fica ligado** enquanto alguém corre | no meio da esteira, no chão | sempre ligado |
| `Esteira_Academia` | Suor voando e vapor na testa do halterofilista. **Fica ligado** | no meio da esteira, no chão | sempre ligado |
| `Esteira_Turbo` | Fumaça de pneu e de escapamento, faísca embaixo. **Fica ligado** | no meio da esteira, no chão | sempre ligado |
| `Esteira_Tubarao` | Bolhas e água espirrando da poça. **Fica ligado** | no meio da esteira, no chão | sempre ligado |
| `Esteira_Neon` | Notas de música saindo da caixa de som. **Fica ligado** | no meio da esteira, no chão | sempre ligado |
| `Esteira_Viatura` | Luzinhas vermelhas e azuis saindo da sirene, fumaça de pneu. **Fica ligado** | no meio da esteira, no chão | sempre ligado |
| `Esteira_Pirata` | Água espirrando na proa, fumaça nos canhões e brilho no baú. **Fica ligado** | no meio da esteira, no chão | sempre ligado |
| `Esteira_Robo` | Faísca entre as antenas e fumacinha da torradeira. **Fica ligado** | no meio da esteira, no chão | sempre ligado |
| `Esteira_Cofre` | Moedas voando da boca do cofre e brilho no ouro. **Fica ligado** | no meio da esteira, no chão | sempre ligado |
| `Esteira_Disco` | Luz verde subindo no raio da vaca e brilho na cabine. **Fica ligado** | no meio da esteira, no chão | sempre ligado |
| `Esteira_Ouro` | Moedas pulando em volta do rei sapo e brilho no ouro. **Fica ligado** | no meio da esteira, no chão | sempre ligado |
| `Esteira_Diamante` | Brilho estourando na pedra e beijinhos cor-de-rosa saindo da boca. **Fica ligado** | no meio da esteira, no chão | sempre ligado |
| `Esteira_Vulcao` | Fumaça, faísca e bolas de lava saindo da cratera. **Fica ligado** | no meio da esteira, no chão | sempre ligado |
| `Esteira_Foguete` | Fogo nos bocais, fumaça da decolagem no chão e faísca atrás. **Fica ligado** | no meio da esteira, no chão | sempre ligado |
| `Esteira_Dragao` | Fogo da boca do dragão e brilho no tesouro. **Fica ligado** | no meio da esteira, no chão | sempre ligado |
| `Esteira_TemaFerroVelho` | Fumacinha saindo da chaminé de lata e poeira saindo da lona. **Fica ligado** | no meio da esteira, no chão | sempre ligado |
| `Esteira_TemaAcademia` | Poeira de magnésio saindo da lona, brilho nos pesos da barra. **Fica ligado** | no meio da esteira, no chão | sempre ligado |
| `Esteira_TemaTurbo` | Fumaça de pneu na lona e nos escapamentos. **Fica ligado** | no meio da esteira, no chão | sempre ligado |
| `Esteira_TemaFliperama` | Poeira saindo da lona e um brilho de vitória no letreiro. **Fica ligado** | no meio da esteira, no chão | sempre ligado |
| `Esteira_TemaNeon` | Brilho colorido na frente dos dois toca-discos. **Fica ligado** | no meio da esteira, no chão | sempre ligado |
| `Esteira_TemaViatura` | Poeira de arrancada saindo da lona e luz de giroflex. **Fica ligado** | no meio da esteira, no chão | sempre ligado |
| `Esteira_TemaPirata` | Fumacinha na boca dos dois canhões e poeira saindo da lona. **Fica ligado** | no meio da esteira, no chão | sempre ligado |
| `Esteira_TemaToxica` | Bolhas verdes saindo da boca do frasco e poeira da lona. **Fica ligado** | no meio da esteira, no chão | sempre ligado |
| `Esteira_TemaCofre` | Brilho no ouro das costas e poeira saindo da lona. **Fica ligado** | no meio da esteira, no chão | sempre ligado |
| `Esteira_TemaMecha` | Faísca nos cotovelos de aço e poeira saindo da lona. **Fica ligado** | no meio da esteira, no chão | sempre ligado |
| `Esteira_TemaSamurai` | Pétalas de cerejeira voando em volta. **Fica ligado** | no meio da esteira, no chão | sempre ligado |
| `Esteira_TemaGelo` | Névoa gelada rente ao chão e neve caindo. **Fica ligado** | no meio da esteira, no chão | sempre ligado |
| `Esteira_TemaLava` | Brasas subindo da cratera e das duas colunas. **Fica ligado** | no meio da esteira, no chão | sempre ligado |
| `Esteira_TemaGalaxia` | Fumaça embaixo dos dois foguetes e estrelinhas em volta do planeta. **Fica ligado** | no meio da esteira, no chão | sempre ligado |
| `Esteira_TemaTrovao` | Raios roxos e dourados saltando do anel. **Fica ligado** | no meio da esteira, no chão | sempre ligado |

Os que começam com `Caixa_`, `Item_` e `Vidro_` são das cenas de roubo. Se faltar um dos `Vidro_`, o jogo usa o `Item_` do mesmo momento; se faltar esse também, usa o nosso.

As armas têm três momentos cada, e o nome é o do momento com o da arma:

| Arma | O golpe passando | A batida | O nocaute (o golpe que derruba) |
|---|---|---|---|
| Soco | `Swing_Soco` | `Hit_Soco` | `KO_Soco`: roda feito pião |
| Chinelo | `Swing_Chinelo` | `Hit_Chinelo` | `KO_Chinelo`: cai duro feito tábua, com a sola na cara |
| Taco de madeira | `Swing_TacoMadeira` | `Hit_TacoMadeira` | `KO_TacoMadeira`: voa e quica |
| Pé de cabra | `Swing_PeDeCabra` | `Hit_PeDeCabra` | `KO_PeDeCabra`: vira de ponta-cabeça |
| Estilingue | `Swing_Estilingue` | `Hit_Estilingue` | `KO_Estilingue`: roda zonzo, com passarinhos |
| Taco de alumínio | `Swing_TacoAluminio` | `Hit_TacoAluminio` | `KO_TacoAluminio`: afunda no chão feito prego |
| Pistola de brinquedo | `Swing_Pistola` | `Hit_Pistola` | `KO_Pistola`: o esqueletinho do choque |
| Lança-Rede | `Swing_LancaRede` | `Hit_LancaRede` | `KO_LancaRede`: a pessoa vira um pacote e sai rolando |
| Escopeta de Espuma | `Swing_EscopetaEspuma` | `Hit_EscopetaEspuma` | `KO_EscopetaEspuma`: senta e roda na espuma |
| Bazuca de Grana | `Swing_BazucaGrana` | `Hit_BazucaGrana` | `KO_BazucaGrana`: vai para o céu e cai nas notas |

- `Swing_` nasce no meio do corpo de quem bate, virado para onde ele olha. Dura até 0,35 s.
- `Hit_` nasce onde acertou, virado para onde a pancada vai. Dura até 0,5 s.
- `KO_` nasce em quem caiu, virado para quem bateu. Dura até 2,4 s. O corpo dele continua com a nossa animação (ou com a sua, da parte 4).

Os `Hack_` são do hacker da vitrine do Lendário. Os `Caixa_`, os `Item_` e os `Vidro_` são das outras cenas de roubo. Se faltar um dos `Vidro_`, o jogo usa o `Item_` do mesmo momento; se faltar esse também, usa o nosso.

O seu efeito entra **no lugar** do nosso. Então o `Slip` precisa ter a casca, o `HideShake` não balança mais a lixeira e o `SewerBurst` precisa ter a tampa, se você quiser que apareçam.

Para o `Smoke`, deixe os emissores **ligados** (Enabled) além do EmitCount: a nuvem continua saindo e o jogo desliga a tempo de tudo sumir em 6 s.
O seu `SkateTrail` vale para o skate de sempre. Quem comprou um estilo na loja de Robux continua vendo o rastro que comprou. Comece o risco transparente e longe da prancha: colado nela, visto por trás, ele vira uma bola de luz e esconde o skate.
A nuvem é só desenho. Quem decide quem some da polícia é o jogo.

Os que começam com `Esteira_` são das esteiras refeitas, uma para cada. São os únicos em que a frente importa: eles entram virados como a esteira. Os `Esteira_Guarda…` são das esteiras com o bicho em cima do arco: quando elas entrarem no jogo, valem esses, e os outros `Esteira_` deixam de aparecer.
O lado **-X** do seu Model é o da cara do bicho (a TV, o tubarão) e o **+X** é por onde a pessoa sobe. A lona vai de X = -4 a X = 5, a 0,8 do chão.
Assim você põe cada emissor no lugar certo: a fumaça no motor, a bolha na poça. Deixe até 15 partículas ao mesmo tempo em cada um.

Os que começam com `Passo` são do pé de quem corre, um para cada 10 níveis da esteira. Ponha só ParticleEmitter, até 3 em cada um: o jogo tira eles do
seu Model e prende no pé da pessoa. Deixe pequeno, rente ao chão e com vida curta (até 0,45 s), porque muita gente corre junta e a câmera vem atrás.
Quem anda de skate ou usa um rastro da loja de Robux não solta o do pé.

Os que começam com `Mala` são da mala trancada. O `MalaPop` entra no lugar das nossas estrelinhas. Os outros são das cenas de abrir, na bancada do
Zé Gazua, e **somam** com os nossos em vez de entrar no lugar. Eles entram virados como a mala: a frente, o lado **-Z** do seu Model, é a pessoa.
Os cadeados ficam desse lado, a uns 0,7 do tampo. Quem usa "menos movimento" não vê as cenas, então também não vê esses efeitos.

Os dois que começam com `Quadrilha` também **somam** com os nossos. Só quem é do bando vê, na tela dele. Quem usa "menos movimento" não vê.

### Para o celular não travar
Isto é conselho, o jogo não confere:
- até **40 partículas** ao mesmo tempo por efeito; na `Smoke`, até 60, das grandes;
- no `SkateTrail`, até 15, porque várias pessoas andam de skate juntas;
- no `PuddleStep`, até 8, porque toca a cada passo dentro da poça;
- imagens pequenas (256 x 256 já basta);
- sem luz (PointLight) dentro do efeito.

---

## 4. Cada arma do seu jeito

Cada arma tem o seu conjunto: o gesto de sacar, a pose de segurar parado e andando, três golpes, o jeito de quem apanha e o nocaute.
O `A` e o `B` se revezam. O `C` é o terceiro golpe seguido, o maior, e o nocaute (`KO`) é de quem levou o golpe que derruba.
Vale o mesmo "Como fazer" da parte 1. Dá para mandar um só; o resto continua com a nossa versão.

O nome é o da arma com o final do movimento. Exemplo: `ChineloDraw = 1234567890`.

| Arma | Sacar `Draw` | Segurar `Hold` | Andar `Run` | Golpe `A` (bate em) | Golpe `B` (bate em) | Golpe `C` (bate em) | Apanhar `Hurt` | Nocaute `KO` |
|---|---|---|---|---|---|---|---|---|
| `Soco` | 0,44 s | – | – | 0,48 s (0,16 s) | 0,48 s (0,16 s) | 0,5 s (0,18 s) | 0,5 s | 2,05 s |
| `Chinelo` | 0,45 s | 2,4 s | 0,6 s | 0,68 s (0,18 s) | 0,68 s (0,18 s) | 0,7 s (0,21 s) | 0,66 s | 2,1 s |
| `TacoMadeira` | 0,45 s | 3 s | 0,6 s | 0,76 s (0,2 s) | 0,76 s (0,2 s) | 0,78 s (0,23 s) | 0,58 s | 2,2 s |
| `PeDeCabra` | 0,43 s | 2,4 s | 0,6 s | 0,76 s (0,2 s) | 0,76 s (0,2 s) | 0,78 s (0,23 s) | 0,64 s | 2,15 s |
| `Estilingue` | 0,44 s | 2,2 s | 0,6 s | 0,74 s (0,18 s) | 0,74 s (0,18 s) | 0,8 s (0,2 s) | 0,6 s | 2,35 s |
| `TacoAluminio` | 0,45 s | 1,6 s | 0,6 s | 0,92 s (0,21 s) | 0,92 s (0,23 s) | 0,96 s (0,24 s) | 0,62 s | 2,1 s |
| `Pistola` | 0,43 s | 2,6 s | 0,6 s | 0,38 s (0,05 s) | 0,38 s (0,05 s) | 0,38 s (0,05 s) | 0,52 s | 2,2 s |
| `LancaRede` | 0,43 s | 3 s | 0,6 s | 0,95 s (0,18 s) | 0,95 s (0,18 s) | 1,05 s (0,22 s) | 0,6 s | 2,3 s |
| `EscopetaEspuma` | 0,45 s | 2,8 s | 0,6 s | 1,05 s (0,16 s) | 1,05 s (0,16 s) | 1,12 s (0,18 s) | 0,66 s | 2,35 s |
| `BazucaGrana` | 0,45 s | 3,2 s | 0,6 s | 1,1 s (0,2 s) | 1,1 s (0,18 s) | 1,3 s (0,2 s) | 0,66 s | 2,4 s |

Mais três, que só uma ou outra tem: `SocoGuard` (a guarda depois do soco, 0,8 s, **repete**), `PistolaGuard` (mirando depois do tiro, 1,2 s, **repete**) e
`PistolaBlow` (sopra o cano e gira a pistola, 0,95 s).

- `Hold` e `Run` **repetem**: o fim tem de encaixar no começo. Anime só braços, tronco e cabeça; as pernas são do Roblox.
- "Bate em" é a hora em que a arma chega. O som, a estrela e o corpo de quem apanhou esperam por ela; na sua animação, deixe a pancada nessa hora.
- O nocaute é o corpo inteiro: começa de pé, de frente para quem bateu, e termina de pé e tonto (a pose do `Dizzy`), no mesmo lugar.
- Com a sua animação a arma fica reta na mão, como hoje. O nosso gira a arma na mão também.
- Se você já mandou `Punch`, `Melee`, `Throw` ou `Shoot` e não mandar o golpe da arma, vale o que você mandou.
- O dano, o alcance e o intervalo entre os golpes não mudam com a animação.

---

## O que o jogo faz sozinho

- Quem liga **Gráficos baixos** não vê os efeitos do VFX Studio. Na fuga, vê uma versão nossa mais simples. Também não vê a câmera do "ESCAPOU!", só o letreiro.
- Quem liga **Menos movimento** não vê a sua câmera em nenhuma das duas cenas.
- Se um número de animação estiver errado ou for de outra conta, o jogo avisa no Output e volta para a nossa versão.
- Quando alguém fica tonto, a cena e a animação dessa pessoa param na hora.
