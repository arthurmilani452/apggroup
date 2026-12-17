# Avenida do Assalto, fase 3: mapa em 3D de verdade, interface dos jogos famosos e polícia

Data: 16/12/2026. Projeto: `avenida/`. Base: o jogo publicado (versão 5 do lugar 106982818972766), o GDD
(`avenida/docs/GDD.md`, seções 4, 7, 8, 10, 12 e 13) e as decisões R1–R23 (`avenida/docs/decisoes-e-pendencias.md`).

## 1. Por que

O dono jogou a versão 5 e achou o jogo **"cru" e "quadradão"**:
- o mapa todo é feito de blocos e cilindros montados por código;
- o vulcão é uma pilha de cilindros em degraus;
- tem árvore demais, e os jogadores enganchavam nelas ("isso não é legal pras crianças");
- carros e placas são quadrados;
- as lojas por dentro são pobres;
- os seguranças não convencem;
- a interface não ficou parecida com a dos jogos famosos que ele mandou pesquisar.

Ele quer:
- **3D de verdade feito no Blender**, com o Higgsfield e o Figma onde servirem;
- a **grama de quadradinho** dos jogos famosos;
- **pedestres andando na rua**;
- lojas bonitas por dentro;
- seguranças com **farda de polícia e FBI**;
- **bots de polícia que perseguem quem roubou**, para roubar não ficar tão fácil.

Ele gostou da água e da Cidade Neon. Disse que "pode melhorar tudo". O público são crianças.

**Referência:** o Steal An Egg ("roube um ovo"), o jogo mais jogado do Roblox em 2026 (pico de 14 milhões de jogadores), e o
Steal a Brainrot. A pesquisa (vidIQ, 16/12/2026, dois vídeos de gameplay do Steal An Egg) achou:

**Interface:**
- botões retangulares de canto arredondado (8 a 12 px), cor viva chapada ou com gradiente simples, **contorno preto grosso
  (2 a 4 px)** e sombra embaixo;
- ícone branco à esquerda e texto branco com contorno preto;
- o botão afunda e volta ao toque;
- na lateral esquerda, botões grandes verdes empilhados (Loja, Índice) com **bolinha vermelha de aviso**;
- embaixo à esquerda, **balões de contador** com ícone e "+" (dinheiro em verde, velocidade em azul);
- no topo ao centro, a faixa de evento com cronômetro;
- janelas com **faixa colorida no topo**, **X vermelho** (quadrado vermelho, X branco, contorno preto), corpo cinza-carvão,
  cartões com **borda na cor da raridade** e o fundo do jogo escurecido;
- aviso de compra no meio da tela, com visto verde e "OK!";
- placas no mundo com painel preto e texto branco grosso (nome, raridade, "+$41K/s", dono);
- números abreviados (1,2K, 1M, 1B).

**Mapa:**
- chão em **xadrez de dois tons** (no Steal An Egg, verde-limão claro e escuro), e cada bioma com o seu xadrez (roxo, areia,
  carvão com rios de lava, neve);
- zonas separadas por portais que brilham;
- objetos estilizados, de cor bem saturada, com neon;
- água clara com espuma.

Observação: o Steal An Egg ainda é bem blocado. O que o dono quer de diferente aqui é o objeto **arredondado, de desenho**,
feito no Blender.

## 2. Objetivos

1. Trocar os objetos quadrados do mapa por modelos 3D arredondados do Blender:
   - vulcão;
   - árvores;
   - carros;
   - placas e arcos das zonas;
   - postes, bancos, ponto de ônibus, banca e lixeiras;
   - o interior das 5 lojas, e depois as fachadas.
2. Chão em xadrez de dois tons por bioma, mantendo a água como está.
3. Menos árvores, e ninguém mais engancha nelas.
4. Pedestres andando nas calçadas.
5. Interface no estilo dos jogos famosos (seção 1), desenhada primeiro no Figma e aprovada pelo dono antes do código.
6. Seguranças com farda bem feita (polícia, tropa de choque, FBI) usando peças 3D do Blender.
7. Polícia que patrulha a avenida e persegue quem carrega malote.
8. Cada parte termina com **fotos para o dono** antes de publicar.

## 3. Não objetivos

- Trânsito de carros andando: bateria nas crianças e gasta física. Os carros continuam estacionados.
- Abrir as zonas 6 a 8 para jogar: continuam "Em breve". Ganham visual novo, mas sem loja funcionando.
- Moeda nova, passe pago, evento com cronômetro.
- Mexer na água, na luz por zona e nas regras de assalto, malote, invasão e combate, fora o que a polícia acrescenta (seção 6).

## 4. O que seria fracasso (mesmo funcionando)

- Lugar onde o boneco engancha ou fica preso: árvore, carro, poste, balcão, vulcão.
- Celular travando: modelos pesados demais, ou pedestres e polícia gastando servidor.
- Polícia tão forte que roubar fica impossível ou chato. Sempre tem que dar para fugir: correndo mais (melhoria de velocidade),
  lutando ou chegando na praça ou na base.
- Interface bonita que esconde o jogo no celular, ou que muda de lugar o que o jogador já sabe usar sem motivo.
- O jogo quebrar quando um modelo não carregar. Tudo continua com a versão em blocos por baixo (GDD 13).
- Violência acima de "leve": polícia sem arma de fogo (usa cassetete), sem sangue, nocaute com estrelinhas.

## 5. Abordagens consideradas

### 5.1 Como o 3D entra no jogo

1. **Blender por script → FBX → Open Cloud (grupo) → `Config.Models` → o servidor carrega e troca as peças pelo nome**
   (o caminho atual, conferido no servidor real pelo `models_check.py`).
   - Automático do começo ao fim, com a versão em blocos por baixo.
   - Contra: parado no Studio, o mapa ainda mostra os blocos (os modelos entram ao dar Play).
2. **Higgsfield (imagem para 3D):** bom para forma orgânica difícil, mas a malha sai pesada e com textura, fora do estilo de cor
   chapada, e gasta créditos.
3. **Pacotes grátis prontos (KayKit, CC0):** rápido, mas é estilo de outro jogo, e o dono pediu os modelos feitos por nós no
   Blender.

**Escolha: 1 (decisão minha, o dono deixou o "como" comigo).** O 2 fica de reserva para uma peça que o script não resolva,
com o custo em créditos mostrado antes. O 3 não entra.

### 5.2 Interface

1. **Repaginar pelo `UIKit`** (botão, painel, contador, aviso, placa no mundo) **e reorganizar o HUD** no layout da pesquisa.
   O que já funciona (compras, painéis, tutorial, alarme) continua com a mesma lógica.
2. Reescrever todas as telas do zero: mais risco de quebrar o que funciona, para o mesmo visual.
3. Interface toda em imagens fatiadas (9-slice) exportadas do Figma: mais brilho, porém mais pesada e difícil de ajustar.

**Escolha: 1 (decisão minha).** Imagem fatiada só onde o Figma mostrar que faz diferença (por exemplo, o fundo dos cartões
de raridade).

### 5.3 Polícia

1. **Policiais a pé patrulhando cada zona** e perseguindo quem carrega malote, mais reforço quando o alarme toca.
2. Viaturas andando pela avenida: física de carro, atropelamento de criança e bugs. Fica de fora.
3. Polícia só chamada pelo alarme, que some depois: pouca presença, roubar continua fácil.

**Escolha: 1 com o reforço do 3 (decisão minha).** As viaturas aparecem paradas, com a sirene piscando, como enfeite no posto
policial de cada zona.

## 6. O desenho

A ordem de entrega é **A (mapa) → D (roubo com cara de filme) → B (interface) → C (polícia)** (a D entrou em 16/12). As telas do Figma da parte B são desenhadas enquanto a A é
construída, porque precisam do "sim" do dono antes do código.
- **Publicação** (decisão minha): cada parte é publicada quando fica pronta, e as fotos vão junto. As correções do dono
  entram na rodada seguinte.
- **A única espera é o "sim" das telas do Figma** antes do código da parte B. Se ele ainda não tiver chegado quando a parte
  D acabar, a C vem antes da B.

### Parte A: mapa em 3D de verdade

**A.1 Troca genérica por modelo**
- O gerador continua montando a versão em blocos. Cada objeto trocável ganha um **ponto de troca**: o modelo em blocos de hoje
  (`ParkedCar`, `StreetLamp`...) recebe o atributo `Model3D = "<Nome>"`.
- Um sistema do servidor, depois do `Models`, troca cada ponto pelo clone de `Models3D/<Nome>`:
  - mesma posição e giro;
  - escala pelo maior lado da caixa do ponto;
  - esconde as peças em blocos.
- **A colisão fica numa caixa simples e invisível por objeto** (um bloco ou cilindro liso, sem quina para enganchar). As
  peças do modelo não colidem.
- Sem o modelo, nada muda.
- O `Models` já pinta pelo nome, centraliza e ajusta o tamanho. Este sistema reaproveita isso.
- **Cor por âncora:** um atributo `Color_<Rótulo>` (Color3) na âncora pinta as peças `<Rótulo>_...` do clone com essa cor.
  Assim uma casa do Blender sai em várias cores, como as casas em blocos de hoje.

**A.2 Modelos novos do Blender**
São feitos por script em `avenida/art/blender/`, com prévia PNG, no estilo dos 15 que já existem (cor por peça, sem textura,
canto chanfrado, arredondado). Limites de triângulos por modelo: até 1.500 nos objetos de rua, 800 por árvore, 2.500 por
carro, 6.000 por conjunto de loja e 20.000 no vulcão.

| Prioridade | Modelos | Hoje |
|---|---|---|
| 1 | **Vulcão** liso com cratera, rios de lava (peças Neon) e pedras. Fumaça e faíscas saindo da cratera (efeito do jogo) | 16 cilindros em degraus |
| 1 | **Árvores:** redonda, pinheiro, coqueiro e cacto, 2 tamanhos cada | 250 árvores em bolas e cubos |
| 2 | **Carros:** hatch, sedã e picape, mais uma carcaça enferrujada para o Deserto | 14 carros em blocos |
| 2 | **Placas:** os 5 arcos das zonas, as placas das lojas, placa de rua e totem da praça. O texto continua por código, em cima do modelo | blocos com texto |
| 2 | **Rua:** poste de rua, poste de jardim, banco, lixeira, hidrante, ponto de ônibus, banca | 50 + 30 postes, 5 pontos, 2 bancas |
| 3 | **Interior das lojas:** Pastelaria (balcão com vitrine de pastéis, fritadeira, mesas e banquinhos, cardápio na parede); Quiosque (balcão de palha, cocos, pranchas, boia, cadeira de salva-vidas); Posto (loja de conveniência com geladeiras de bebida, prateleiras de salgadinho, balcão com caixa); Eletrônicos (prateleiras com TVs, celulares e videogames, balcão de vidro, as 3 câmeras); Joalheria (vitrines de vidro com joias brilhando, colunas douradas, tapete vermelho, cofre grande). O caixa, os lasers, as câmeras e o posto do segurança ficam no mesmo lugar | poucos blocos |
| 3 | **Montanhas** (pedido do dono em 16/12): montanha de pedra e montanha com neve em 3 silhuetas cada, a mesa do Deserto e o morro verde, no lugar das cumeeiras em triângulo do horizonte e dos morros em volta do vulcão | 284 peças de cumeeira |
| 3 | **Casas e prédios dos biomas** (pedido do dono em 16/12): casinhas do Bairro, mansões do Bairro Nobre, prédios de neon, prédios do Centro Financeiro e torres do horizonte. Um modelo serve para várias cores: a âncora pode trocar a cor de uma peça pelo rótulo (seção A.1) | blocos |
| 3 | **Casas das bases** (níveis 1 a 4: `Casa1` a `Casa4`), pelos nomes que o `PlotBuilder` já troca | blocos |
| 3 | **Fachadas** das 5 lojas (paredes, telhado, toldo e enfeites de fora), no tamanho novo da A.6 | blocos |
| 3 | **Rua** (pedido do dono em 16/12): meio-fio arredondado, calçada em ladrilho (textura repetida, como o xadrez), faixas de pedestre e bueiros mais caprichados | blocos |

**A.3 Menos árvores, sem enganchar**
- De cerca de 250 para no máximo 80, só em canteiros, beiradas e fundos dos biomas.
- Nenhuma árvore a menos de 6 studs da calçada, da pista ou dos caminhos das bases.
- Colisão só no tronco: um cilindro liso invisível. A copa não colide.

**A.4 Chão em xadrez**
- O chão continua sendo **Terreno** para andar e para a água (é ele que não deixa ninguém preso, GDD 5.2, e é a água que o
  dono gostou). Morros, água e beira da praia ficam como estão.
- O xadrez é uma **camada só de visual por cima** (decisão minha). Fazer o xadrez trocando material do Terreno sai borrado e
  errado:
  - o Terreno mistura os materiais por uns 2 studs em cada divisa (`Config.Terrain.Under.Blend`), o que borra metade de um
    quadrado de 8;
  - a cor de cada material (`MaterialColors`) vale para o mapa todo, então recolorir mudaria os morros;
  - a grama animada só nasce num dos materiais.
- **Como é a camada:**
  - no chão plano de cada bioma, poucas peças finas (uma por área plana), 0,05 stud acima do chão;
  - sem colisão, sem toque e sem consulta (`CanCollide`, `CanTouch` e `CanQuery` desligados);
  - com uma **textura de xadrez de dois tons repetida** (`Texture` no topo, 16 studs por repetição, quadrados de 8);
  - uma imagem PNG por bioma, gerada pelo projeto e enviada ao grupo.
- **Tons por bioma:**

  | Bioma | Tons |
  |---|---|
  | Bairro e praça | dois verdes |
  | Praia | duas areias |
  | Deserto | dois laranjas |
  | Cidade Neon | asfalto escuro com o quadrado roxo bem fraco |
  | Bairro Nobre | dois verdes escuros |
  | Montanha | dois brancos |
  | Vulcão | dois carvões |

- A grama animada do Terreno sai onde ela furar a camada.
- O `game_check` confere que a camada não colide em lugar nenhum.

**A.6 Lojas maiores** (pedido do dono em 16/12: "as lojas que o pessoal rouba tão muito pequenas")
- As 5 lojas ficam **1,5 vez maiores** no chão (de 44 × 36 para 66 × 54 studs) e **mais altas** (paredes de 9 para 14).
- A porta passa de 8 para 12 de largura.
- Crescem junto, na mesma proporção:
  - o caixa e o balcão;
  - os postos dos seguranças;
  - as câmeras dos Eletrônicos e os lasers da Joalheria;
  - a porta dos fundos, a luz do alarme e a placa;
  - a fachada;
  - a câmera de apresentação da loja (`Config`).
- Entra antes dos modelos de placa e do interior, que já são desenhados no tamanho novo.

**A.5 Pedestres**
- **No máximo 12 por jogador**, andando nas calçadas das zonas 1 a 5 e da praça, entre pontos de caminho que o gerador marca.
- Ficam **só na tela de cada jogador** (o servidor não gasta nada): o cliente clona corpos de modelo e anima localmente.
- **Os corpos de modelo** são 8 roupas diferentes, montadas pelo servidor ao ligar, no mesmo jeito do `GuardBody` (R15 com
  roupa por código), e colocadas em `ReplicatedStorage`.
- Sem colisão, sem dano, ninguém bate neles.
- Quando o alarme de uma loja toca perto, os pedestres dali correm para longe (só visual).
- No celular com "gráficos baixos", metade.

**A.6b Tudo em 3D e mais detalhe por dentro** (pedido do dono em 16/12, depois de ver o interior das lojas)
- **Lojas:**
  - o interior ganha uma segunda passada, com mais objetos e prateleiras cheias (limite de 12.000 triângulos por loja);
  - o chão, as paredes de dentro e o teto (com luminárias) também viram 3D do Blender, junto com a fachada (casca
    completa, por dentro e por fora).
- **Casas das bases:** cada nível ganha um interior completo do Blender, pela mesma planta única (uma fonte para o jogo e
  para o Blender), com Hitbox nos móveis grandes:
  - **Barraco:** colchão, caixote, fogareiro, lampião;
  - **Casa de Madeira:** sofá, TV, mesa, cama;
  - **Casa de Tijolo:** sala com sofá, TV e tapete, cozinha com geladeira e fogão, quarto com cama e guarda-roupa;
  - **Sobrado:** o mesmo, maior, com escada e enfeites.

  Limite de 12.000 triângulos por casa com interior.

**A.6c Barcos na praia** (pedido do dono em 16/12)
- **Modelos do Blender**, até 2.500 triângulos cada:
  - `Lancha`: branca com faixa colorida e para-brisa;
  - `Veleiro`: com vela grande e listrada;
  - `BarcoPesca`: com cabine, boia e rede;
  - `Caiaque`: com remo;
  - `BoiaPato`: boia de pato gigante, a cara de jogo de criança.
- **No mar da Praia:**
  - os 4 barquinhos de hoje viram âncoras e ganham mais 6, espalhados longe da areia;
  - um **píer de madeira** curto saindo da areia, com 2 barcos amarrados nele.
- **Colisão:** casco com Hitbox, então dá para subir no barco.
- **Balanço:** os barcos balançam de leve (atributo `Bob`, animado na tela pela "Vida no mapa", ±0,15 stud, só visual).

**A.6d Marcos das zonas em 3D** (pedido do dono em 16/12: "o relógio também, coloca em 3D")
- **Modelos do Blender**, no lugar e no tamanho dos marcos em blocos de hoje:
  - `TorreRelogio` (Bairro);
  - `RodaGigante` (Praia);
  - `Moinho` (Deserto);
  - `TorreNeon` (Cidade Neon);
  - `Obelisco` (Bairro Nobre);
  - `TotemPosto` (o totem de preço do Posto).
- **O que se mexe:**
  - os ponteiros do relógio andam com a hora do jogo (o dia e noite);
  - a roda-gigante e as pás do moinho giram devagar (atributo `Spin`).
  - É só visual, na tela de cada jogador, pela "Vida no mapa".
- **Colisão:** Hitbox na base de cada marco.

**A.6e Cidade Neon caprichada** (proposta aprovada pelo dono em 16/12)
1. **Asfalto molhado:** pista com `Reflectance` e poças que refletem o neon.
2. **Telões e letreiros animados:** telões nos prédios com imagens coloridas que trocam (gato acenando, setas, "ZAP!",
   imagens geradas e enviadas ao grupo), e letreiros 3D que piscam e correm.
3. **Hologramas:** logos 3D (diamante, raio, estrela) flutuando e girando em cima dos prédios. Modelos do Blender
   semitransparentes (`Alpha_`), `Neon`.
4. **Holofotes no céu:** feixes (`Beam`) cruzando o céu devagar, mais fortes à noite.
5. **Vapor dos bueiros:** partículas subindo dos bueiros da zona 4, iluminadas.
6. **Carros voadores:** 3 ou 4 passando lá no alto em rotas fixas, só na tela de cada jogador, sem colisão.
7. **Barraquinhas de lanche de rua:** modelo do Blender com lanternas e letreiro de neon, nas calçadas da zona 4, com
   Hitbox no balcão.

Tudo o que se mexe é só visual, na tela de cada jogador, e entra na "Vida no mapa" com os atributos `Blink`, `Spin`, `Sky`
e `Steam`.

**A.6f Trampolins** (pedido do dono em 16/12: "3D e funcional, com animação")
- **Modelo do Blender `Trampolim`:** redondo, com molas, lona colorida e borda acolchoada. A lona é uma peça separada
  (`Lona`), que afunda e volta.
- **Lugares:** 3, no parquinho do Bairro, na areia da Praia e no gramado do Bairro Nobre. Ficam longe das bases e das
  lojas: nenhum muro, cerca ou telhado de base ou loja a menos de 40 studs.
- **Funciona:** quem pisa na lona é jogado para cima.
  - O servidor confere o toque e dá a velocidade (`AssemblyLinearVelocity`), uns 30 studs de altura.
  - Quem carrega malote pula só 8 studs.
  - Intervalo de 0,5 s por jogador.
- **Animação:**
  - a lona afunda e volta (na tela de todos, pelo remote `Effect`);
  - o boneco dá uma cambalhota no ar (só na tela de quem pulou);
  - som de "boing";
  - poeirinha de estrelas.
- **Números:** `Config.Trampoline = { Height = 30, CarryHeight = 8, Cooldown = 0.5 }`.

**A.6g Praia caprichada** (pedido do dono em 16/12: "tá muito quadradão")
- Viram modelos do Blender, arredondados:
  - a torre do salva-vidas (`TorreSalvaVidas`, onde fica o salva-vidas);
  - os quiosques de praia (`QuiosquePraia`, telhado de palha de verdade);
  - os guarda-sóis (`GuardaSol`, com gomos listrados, no lugar dos discos rosa e amarelo);
  - as cadeiras de praia (`CadeiraPraia`);
  - o castelo de areia (`CasteloAreia`, torres redondas, bandeirinha);
  - a rede e a bola de vôlei (`RedeVolei`);
  - as flores na areia, que viram plantas de praia (`PlantaPraia`).
- Cores variadas pela âncora (`Color_<Rótulo>`), como hoje.
- Hitbox só onde hoje colide (pernas da torre, corpo do quiosque, postes da rede).
- A roda-gigante já está nos marcos (A.6d).

**A.6h Letreiros e varais de luz** (pedido do dono em 16/12: "essas placas, essas luzes estão muito feias")
- Os varais de lâmpadas (`string_lights`), hoje bolas grandes num cabo reto, viram um modelo `VaralLuz`: cabo curvo,
  bocal e lâmpadinha de vidro com brilho. Cada lâmpada mantém a cor de hoje.
- Os letreiros de neon dos prédios da Cidade Neon (LANCHES, HOTEL, $$$, estrelas) ganham moldura 3D do Blender, com o
  texto do jogo por cima, como as placas das lojas.
- Os dois entram na tarefa da Cidade Neon. O varal vale para todo o mapa.

**A.7 Portas das lojas** (pedido do dono em 16/12)
- Porta dupla de vidro com moldura colorida no vão da frente de cada loja (12 studs), modelo do Blender.
- **Como abre:** perto dela aparece "Abrir" ou "Fechar"; apertar E (sem segurar) gira as duas folhas em ~0,4 s. Abre para
  os dois lados.
- **Colisão:** fechada bloqueia, aberta não.
- **Tática:** seguranças e policiais empurram a porta fechada para passar e perdem ~0,8 s. Fechar a porta na fuga ganha tempo.
- **Ninguém fica preso:** não tranca, qualquer um abre. Aberta e sem ninguém a 10 studs, fecha sozinha em 20 s.
- A porta dos fundos continua como está.

**A.8 Ambiente** (5 melhorias propostas e aprovadas pelo dono em 16/12)
1. **Dia e noite:**
   - ciclo de 12 min (8 de dia e 4 de noite), na tela de cada jogador;
   - a luz de cada zona continua dando o tom, a saturação, o bloom e a névoa; a Cidade Neon fica sempre no fim de tarde;
   - à noite acendem os postes, as janelas e o neon.
2. **Vitrines que mostram o que roubar:** produtos brilhando atrás das vitrines de cada loja, vistos de fora (joias,
   TVs ligadas, pastéis na estufa, cocos e pranchas, salgadinhos e bebidas). Entra junto com o interior das lojas e
   não colide.
3. **Sons de cada lugar:**
   - som de fundo em laço por zona, que troca devagar ao mudar de zona: mar e gaivotas na praia, rua com buzinas
     no bairro, música eletrônica baixa na Cidade Neon, vento no deserto, passarinhos no Bairro Nobre;
   - som do chafariz na praça.
   - O jogo hoje não tem som nenhum: os IDs do `Config.Sounds` estão vazios. Os áudios são gerados e enviados ao
     grupo, com o custo em créditos mostrado ao dono antes.
4. **Vida no mapa** (só na tela de cada jogador):
   - gaivotas voando em círculo na praia;
   - água caindo no chafariz (partículas);
   - letreiros de neon piscando;
   - bandeirinhas e varais de luz balançando.
5. **Portais das zonas:** cada arco de entrada ganha uma cortina de luz da cor da zona, que ondula. Não colide e dá para
   atravessar.

**A.9 Mais melhorias do mapa** (propostas e aprovadas pelo dono em 16/12: "faz tudo isso aí")
1. **Ferro-Velho e praça em 3D:**
   - o Ferro-Velho com balcão de sucata, ímã gigante num guindaste e pilha de carros amassados;
   - o chafariz em 3D, com água;
   - uma estátua dourada do mascote do jogo (personagem original: um ladrãozinho de desenho com malote);
   - canteiros.

   O balcão de compra continua funcionando igual.
2. **Bases em 3D por completo:**
   - cercas e portão do Blender (`Cerca1` a `Cerca3`, pelos nomes que o `PlotBuilder` já troca);
   - a máquina de dinheiro (`Farm`) imprimindo notas, com peças que se mexem;
   - o nome do dono num letreiro 3D de neon.
3. **Bichinhos** (só na tela de cada jogador, sem colisão):
   - pombos na praça, que voam quando alguém chega perto;
   - caranguejos andando de lado na praia;
   - cachorros e gatos acompanhando alguns pedestres.
4. **Tirolesa e escadas:**
   - uma tirolesa do morro até a praia: "Descer" no topo, o boneco desliza preso ao cabo e cai na areia. Quem carrega
     malote não usa, para não virar fuga;
   - escadas para subir em alguns telhados do Bairro e da Cidade Neon, a 40 studs ou mais de bases e lojas.
5. **Céu de desenho:**
   - céu personalizado (Sky com 6 imagens) com nuvens fofas, desenhado por script, sem custo; o Higgsfield fica de
     reserva;
   - o tom do pôr do sol vem do dia e noite.
6. **Clima de cada zona** (partículas em volta da câmera, metade com gráficos baixos):
   - folhas caindo no Bairro;
   - poeira girando no Deserto;
   - neve fininha na Montanha;
   - cinzas perto do Vulcão.
7. **Mar mais vivo:**
   - espuma na beira da areia, que vai e volta;
   - peixinhos pulando;
   - um golfinho que salta de vez em quando.
8. **Rua com mais detalhe:**
   - semáforos 3D que trocam de cor;
   - placas de rua com nomes engraçados (PT e EN);
   - tufos de grama alta nos gramados, sem colisão.
9. **Zonas em obras caprichadas:**
   - guindaste 3D;
   - tapumes com o desenho do que vem (Centro Financeiro, Montanha Nevada, Vulcão);
   - operários parados com capacete.

**A.10 O que o dono viu jogando a versão 8** (17/12; aprovado: "pode fazer assim")
- **Grama:** a grama animada do terreno sai de vez (feito na versão 8). Nada de tufo de grama no lugar: os tufos da A.9
  item 8 saem do plano.
- **Lojas bem grandes,** cerca de 1,5 vez maiores que as da A.6, de novo (área ~2,25 vezes):
  - cada loja vira uma loja de verdade, com salão, vitrines e prateleiras e uma sala dos fundos;
  - os alcances de gameplay (prompt, seguranças, lasers, câmeras) continuam como na regra R-A7;
  - se a loja não couber na zona, fica o maior tamanho que couber, nunca menos de 1,3 vez.
- **Vitrines com itens em 3D:** de 4 a 6 lugares por loja, cada um com um item do Blender ligado ao tema:
  - Pastelaria: pastel gigante, tacho de ouro;
  - Quiosque: coco dourado, prancha;
  - Posto: galão dourado, pneu cromado;
  - Eletrônicos: celular, notebook, videogame;
  - Joalheria: anel, colar, coroa, diamante.

  Cada item tem uma raridade com brilho de cor: Comum verde, Raro azul, Épico roxo, Lendário dourado. Na parte A eles só
  aparecem; quem faz o roubo funcionar é a parte D.

  **Lista fechada pelo dono em 17/12** ("pode ser essa lista aí ... qualquer coisa depois nós troca"): toda loja tem um item
  de cada raridade; a Pastelaria e o Quiosque ganham mais um pedestal (5), a Joalheria fica com 6.
  | Loja | Comum | Raro | Épico | Lendário |
  | --- | --- | --- | --- | --- |
  | Pastelaria | Coxinha, Pastel de queijo | Pastel gigante | Garrafão de caldo de cana | Tacho de ouro |
  | Quiosque | Coco, Chinelo | Prancha de surf | Boia de flamingo | Coco dourado |
  | Posto | Galão de gasolina, Pneu | Pneu cromado | Motor turbo | Galão dourado |
  | Eletrônicos | Fone de ouvido, Celular | Videogame | Notebook gamer | Robô de ouro |
  | Joalheria | Anel de prata | Colar de pérolas, Relógio de ouro | Coroa, Cetro | Diamante gigante |
- **Natureza em 3D:** arbustos, flores, cercas vivas, vasos e pedras de todo o mapa viram modelos do Blender, redondos e
  caprichados, e não blocos. As plantas das bases também. O lago e as pedras sem graça do lado da praça saem.
- **Construções que ainda são blocos viram 3D:**
  - o farol da praia;
  - a caixa d'água, as casinhas da vila e o muro do deserto;
  - o carrossel e os enfeites em volta da Joalheria no Bairro Nobre;
  - qualquer outro enfeite em blocos que ainda apareça. Um teste lista o que sobrou.
- **Bases:** linhas pintadas no chão marcam o terreno de cada base.
- **Bairro:** as casinhas ficam alinhadas para a rua, cada uma com uma ruazinha da calçada até a porta.

### Parte B: interface dos jogos famosos

**B.1 Figma primeiro**
- No arquivo "Avenida do Assalto: UI" (`lAWz0kgRJm4xeKzKJlf10L`), uma página nova **"Fase 3"** com as telas no estilo da seção 1:
  - HUD no celular e no PC;
  - Ferro-Velho (loja);
  - painel da Base;
  - aviso de compra;
  - alarme e assalto;
  - placas no mundo (dono, cofre, caixa).
- O dono aprova as telas antes do código. **As telas aprovadas são o desenho da parte B.**

**B.2 Regras que já valem** (da pesquisa)
- **Botão:**
  - cor viva com gradiente simples de cima para baixo;
  - contorno preto de 3 px e sombra deslocada embaixo;
  - ícone branco à esquerda, texto branco grosso com contorno preto;
  - afunda e volta ao toque.
- **HUD:**
  - botões grandes empilhados na **lateral esquerda** (Ferro-Velho, Base e Ajustes) com **bolinha vermelha** quando tem
    algo novo para comprar ou fazer;
  - **os painéis abrem de qualquer lugar para olhar, mas comprar continua como hoje** (decisão minha): o Ferro-Velho no
    balcão da praça (`ShopRadius`) e a Base dentro do próprio terreno. Longe, o botão de comprar vira "Ir até lá" e mostra
    a seta 3D até o lugar. O servidor e a regra da cutscene na praça não mudam;
  - **sem botão de Armas:** as armas continuam na barra do Roblox;
  - **contadores em balão embaixo à esquerda:** dinheiro verde, cofre dourado, decodificadores e Peças (GDD 12), com a barra
    de fôlego. Sem "+" (o jogo não vende Robux);
  - **faixa no topo ao centro** para a zona atual, o alarme e o aviso do tutorial;
  - o botão ATACAR do celular continua onde o jogador espera.
- **Janelas:**
  - faixa de título colorida;
  - **X vermelho** no canto (quadrado vermelho, X branco, contorno preto);
  - corpo cinza-carvão, cartões com **borda na cor da raridade**;
  - fundo do jogo escurecido em 50%.
- **Aviso de compra:** no centro da tela, com visto verde e botão "OK!", mais o confete e o dinheiro saltando do `Juice`
  que já existe.
- **Placas no mundo:** painel preto arredondado com texto branco grosso (dono, cofre "$12,5K", "+$40/s"), cor da raridade
  quando houver. As regras da GDD 13.3 continuam: só de perto, menos o nome do dono.
- **Ícones de interface** (moeda, cadeado, escudo, casa, cerca, engrenagem, seta, X, sacola da loja, armas):
  - os 24 vetores do Figma exportados em PNG 256 × 256;
  - enviados ao grupo pelo `tools/roblox_assets.py` e gravados no `AssetIds`.
  - Os 21 ícones de itens que já estão no ar continuam.

### Parte C: polícia

**C.1 Seguranças com farda nova** (`Config.GuardLook` e `GuardBody`)

| Loja | Segurança |
|---|---|
| Pastelaria | Pasteleiro continua (é piada), com chapéu e avental do Blender |
| Quiosque | Salva-vidas continua, com apito e boia do Blender |
| Posto | **Policial:** farda azul-escura, quepe com distintivo, cinto com rádio e cassetete |
| Eletrônicos | **Tropa de choque:** colete preto escrito POLÍCIA, capacete com viseira |
| Joalheria | **Agente do FBI:** terno preto, colete azul com "FBI" em amarelo, óculos escuros e ponto no ouvido |

- As peças da farda (quepe, capacete, colete, distintivo, rádio, cassetete, óculos) são modelos do Blender soldados no R15.
- As letras (POLÍCIA, FBI) são texto do jogo por cima do colete.
- Se um modelo faltar, fica a roupa feita por código que já existe.

**C.2 Patrulha** (sistema novo do servidor, `Police`, com os números em `Config.Police`)

- **Quem:** policiais a pé, com a farda do Policial.
  - **Nenhum na zona 1** (é a do tutorial), **1 na zona 2** e **2 nas zonas 3, 4 e 5**: 7 no total.
  - Uma viatura parada com a sirene piscando, como enfeite, num posto policial à beira da calçada de cada zona com polícia.
  - Valores de partida, ajustáveis no `Config`.
- **Patrulha:** cada policial anda pela calçada da sua zona, entre pontos marcados pelo gerador.
- **Persegue** (decisão minha):
  - quem **carrega malote** num raio de 50 studs;
  - quem bateu nele;
  - com o alarme de uma loja da zona tocando, os policiais da zona e 1 da zona vizinha correm para a loja e perseguem
    **quem está segurando E no caixa**, como os seguranças já fazem.
  - **Não persegue quem ainda não terminou o tutorial.**
- **Velocidade sobe por zona, como a dos seguranças:** 13 na zona 2, 15 na 3, 17 na 4 e 19 na 5 (decisão minha).
  - Quem carrega malote anda a 12 mais 1,5 por melhoria de velocidade (16 × 0,75, mais 2 × 0,75 por nível).
  - Para fugir correndo é preciso **1 melhoria na zona 2, 3 na zona 3, 4 na zona 4 e 5 na zona 5**. Assim a polícia pesa o
    jogo todo, como o dono pediu, e melhorar a velocidade vale a pena.
  - Sempre dá para escapar de outro jeito: nocautear o policial, sair da zona dele, esperar ele desistir ou chegar na praça
    ou na base.
- **Dano e vida:** como o Segurança do Posto (vida 100, golpe 12 a cada 1,2 s), com cassetete e estrelinhas no nocaute.
  - Nocauteado, fica 20 s fora e volta ao ponto de patrulha.
  - Contorno vermelho quando persegue (GDD 13.2).
- **Até onde vai:** desiste quando o alvo sai da zona dele ou depois de 15 s sem chegar perto. Nunca entra na praça nem nas
  bases. Lá é seguro, como hoje.
- **Quando a polícia nocauteia quem carrega malote, ela recupera o malote** (decisão minha, para a polícia fazer diferença
  como o dono pediu):
  - assalto: o malote some, e aparece "A polícia recuperou o malote!";
  - invasão: o dinheiro volta para o cofre da vítima.
  - Nocaute por jogador ou segurança continua como hoje: o malote fica no chão por 20 s.
- **Servidor leve:** no máximo 8 policiais, o mesmo motor dos seguranças (`Guards` e `GuardPose`), caminho simples pela
  calçada (sem PathfindingService em todo passo), parados quando não tem jogador na zona.

### Parte D: roubo com cara de filme (pedido do dono em 16/12)

O VFX Studio é um plugin do Studio do dono e não roda aqui. Os efeitos são feitos no código com as mesmas peças
(`ParticleEmitter`, `Beam`, luzes), como o `FX` já faz. Um efeito que o dono fizer no VFX Studio e salvar em
`ReplicatedStorage/VFX/<Nome>` toma o lugar do feito no código (GDD 13.4).

**Segurando E no caixa:**
- o boneco faz a animação de enfiar as mãos no caixa, mexendo os braços pelo código (`Motor6D.Transform`), sem animação
  publicada;
- a gaveta da caixa registradora abre;
- notas voam do caixa para a mão;
- um anel de progresso gira em volta do caixa;
- "tchaching" a cada quarto do tempo.

**Alarme disparando:**
- a luz da loja fica vermelha;
- a sirene gira;
- a borda da tela pisca em vermelho para quem está dentro.

**Malote na mão:**
- explosão de notas e confete;
- **"ASSALTO!"** grande na tela;
- "soco" de câmera (FOV e tremida).

**Cutscene curta (1,5 s), só no primeiro roubo de cada loja:** a câmera gira em volta do jogador com o malote. Nos outros
roubos, só o soco de câmera. Segue a regra da GDD 13.5: nenhuma cutscene tira o controle no meio de uma briga ou fuga,
então ela não roda se um segurança ou policial estiver perseguindo o jogador.

**Estoque das lojas e relógio do servidor** (pedido do dono em 17/12; ele escolheu a opção que eu recomendei):
- **Rodada:** a cada **5 minutos** todas as lojas do servidor reabastecem. O relógio é um só para o servidor inteiro.
- **Estoque:** cada loja aguenta **3 roubos por rodada**, somando todos os jogadores. Depois do terceiro, ela fica
  **FECHADA** até a próxima rodada:
  - placa e luz de "FECHADO" na porta;
  - o prompt do caixa some;
  - os seguranças continuam lá.
- **Relógio no topo da tela,** para todo mundo: "Lojas reabastecem em 4:32", e por loja o estoque que sobra (●●○).
- **A regra de hoje continua por cima:** cada loja reabre para quem roubou só depois do tempo de "Reabre" (20 s a 2 min,
  GDD 7.1), mas nunca antes da rodada dela ter estoque.
- **Números:** `Config.ShopStock = { Round = 300, PerRound = 3 }`. O estoque vem de um módulo puro testado no Lune.
- O tutorial nunca fica sem loja: a Pastelaria não tem limite para quem está no tutorial.

**Itens das vitrines com raridade** (pedido do dono em 17/12, desenho aprovado: "pode fazer assim"):
- Além do caixa, cada loja tem os itens das vitrines (A.10). O jogador **segura E** no item: quanto mais raro, mais tempo
  segurando e mais dinheiro vale. Valores iniciais, a acertar jogando:
  | Raridade | Brilho | Tempo segurando | Valor (vezes o caixa da loja) |
  | --- | --- | --- | --- |
  | Comum | verde | 1,5 s | 0,5 |
  | Raro | azul | 2,5 s | 1,5 |
  | Épico | roxo | 4 s | 4 |
  | Lendário | dourado | 6 s | 12 |
- Pegar um item dispara o alarme como o caixa.
- **O item vai nas costas até a base, como o malote,** pelas mesmas regras de carregar:
  - fica mais lento;
  - quem nocauteia o jogador derruba o item;
  - a polícia persegue quem carrega e, se nocautear, recupera o item.
- **Estoque:** os itens voltam com a rodada de 5 minutos.
- **O Lendário nem sempre aparece:** cada loja tem um lugar de Lendário, com chance de 20% por rodada. Quando ele
  aparece, o servidor avisa todo mundo ("Um item LENDÁRIO apareceu na Joalheria!").
- As regras ficam num módulo puro testado no Lune.

**Esteira de velocidade** (ideia do dono em 17/12, desenho aprovado: "pode fazer assim"):
- **Cada base ganha uma esteira em 3D.** O jogador sobe nela e corre parado, e enche uma barra de velocidade. Cada nível
  dá velocidade de verdade (`WalkSpeed`) e fica salvo.
- **Níveis da esteira,** comprados com dinheiro como a casa e a cerca: 1 a 5. A esteira melhor enche a barra mais rápido
  (1×, 1,5×, 2×, 3×, 4×).
- **Velocidade inicial (a acertar jogando):** 16 de base e +0,4 por nível, até 32. Carregar malote ou item continua
  deixando mais lento, pela mesma regra de hoje.
- **A polícia fica mais rápida a cada zona** (a parte C acerta os números): nas zonas altas, só quem treinou foge.
- **O mapa não estica agora.** Ele cresce com as zonas 6 a 8 (GDD 18). Depois de jogar com a velocidade, o dono decide se
  falta distância.
- **Não pode ser fácil** (dono, 17/12: "não faça a esteira fácil pro pessoal upar, que é o que faz o pessoal ficar viciado"):
  - os primeiros níveis saem rápido, para o jogador sentir que está crescendo;
  - depois cada nível pede bem mais que o anterior (curva que cresce em porcentagem a cada nível). Chegar na velocidade
    máxima leva muitas horas de esteira, mesmo com a esteira 5;
  - as esteiras melhores são caras: a 5 é uma meta de longo prazo;
  - números iniciais para o plano da parte D: nível n pede `30 × 1,08^n` de barra, +0,2 de velocidade por nível até 80
    níveis (16 → 32), esteiras 2 a 5 por $25K, $250K, $2,5M e $25M. Com a esteira 5 (4×) o máximo leva umas 13 horas de
    esteira; com a 1, umas 50. Acertar jogando.
- As regras (barra, níveis, preço) ficam num módulo puro testado no Lune.

**Botão de opinião** (pedido do dono em 17/12; entra antes do resto, logo depois das casas das bases):
- Um botão "Opinião" no menu da esquerda abre uma janela com:
  - estrelas de 1 a 5;
  - um campo de texto de até 300 letras;
  - o botão "Enviar".
- Cada jogador manda no máximo uma opinião a cada 10 minutos.
- A opinião fica guardada num DataStore (`Feedback_v1`) com a nota, o texto, a versão do lugar e a hora. Ela nunca
  aparece para outros jogadores.
- Uma ferramenta do repositório lê as opiniões pela Open Cloud, e quem coordena leva o resumo ao dono.
- A parte B deixa a janela no estilo novo.

**Ordem das partes:** A (mapa, com as lojas maiores) → D (roubo, itens raros, relógio e esteira) → B (interface) → C (polícia). O botão de opinião entra antes, logo depois das casas das bases.

## 7. Como se confere

**Fotos para o dono a cada entrega:**
- a folha de prévias do Blender;
- o mapa pelo renderizador do projeto (`avenida/tools/preview`), que passa a desenhar os modelos FBX no lugar dos blocos;
- as telas do Figma.

**Testes:**
- **Puros no Lune:** regra do xadrez, escolha do alvo da polícia, desistência, recuperação do malote e caminho dos pedestres.
- **No servidor de verdade (Open Cloud):**
  - o `models_check` com os modelos novos;
  - o `terrain_check` com o xadrez;
  - o `game_check` com a polícia ligada;
  - um `police_check` novo: um carregador falso perto do policial, perseguição, nocaute e malote recuperado; e um
    carregador na praça sem ser seguido.
- **Lista de teste no Studio** atualizada no `LEIA-ME`.
- **Limites:**
  - o mapa, depois das trocas, até cerca de 10 mil peças;
  - nenhuma peça visível colidindo onde o boneco passa, conferido por raycast no `game_check`.

**Publicação:** pela Open Cloud. Se der "Server is busy", pelo pacote (`avenida/tools/pacote`) ou pelo Studio.

## 8. Fica a critério de quem construir

- O desenho exato de cada modelo, dentro do estilo e dos limites.
- Os tons exatos do xadrez de cada bioma (contraste suave, a grama não pode cansar a vista).
- Os pontos de caminho dos pedestres e da polícia.
- As 8 roupas dos pedestres.
- A ordem das telas no Figma.
- Os textos curtos dos avisos (PT e EN, como o `Locale` de hoje).
- Quantas árvores ficam, até o máximo de 80.
