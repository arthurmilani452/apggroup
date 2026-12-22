# Avenida do Assalto: ferramentas de fuga e esconderijos (desenho)

**Por quê:** a polícia entrou no ar na v12 (22/12). Hoje, quem não treinou na esteira não tem o que fazer quando a polícia
corre atrás: perde. O dono escolheu, da lista de novidades, primeiro "ferramentas de fuga na loja" junto com "esconderijos no
mapa", para que fugir seja divertido, e não só difícil. Depois virão o carro-forte e os bichinhos ajudantes, cada um com o seu
desenho.

**O que o dono aprovou (22/12, "pode continuar" à proposta):** bomba de fumaça e casca de banana de usar e acabar; skate
comprado uma vez; esconderijos no mapa (lixeiras, caixas, arbustos). Caixas soltas na rua não existem no mapa, então os
esconderijos ficam nas lixeiras e nos arbustos (decisão do desenho).

## Objetivos

- Dar a quem carrega malote ou item jeitos de escapar que pedem esperteza: usar na hora certa, escolher o caminho.
- Tudo funciona contra os policiais **e** contra os seguranças das lojas, do jeito que cada um persegue hoje: os policiais
  vão atrás de quem carrega; os seguranças, de quem bateu neles e de quem está roubando no alarme (perto do posto deles).
- As ferramentas aparecem numa aba nova "Fuga" do ferro-velho, compradas com o dinheiro do jogo.

## Não objetivos

- Vender por Robux. O jogo hoje não vende nada por Robux; isso fica para outra conversa.
- Telas novas. A interface nova (parte B) vem das imagens que o dono vai mandar; aqui fica o estilo de painel de hoje.
- Mudar a polícia em si (velocidades C-1, recuperação, postos).

## O que seria fracasso mesmo funcionando

- **A esteira deixar de valer.** O skate e as ferramentas ajudam, mas nas zonas altas a polícia continua mais rápida que quem
  não treinou.
- **Esconderijo virar casa.** Ficar escondido para sempre, ou esconder na cara do policial.
- **Atrapalhar outros jogadores** (cascas de banana espalhadas na base dos outros, fumaça para roubar sem risco).
- **O celular pesar mais.** Modelos leves, efeitos simples, e o "gráficos baixos" de sempre.

## Restrições do projeto (as mesmas de sempre)

- O servidor decide tudo que vale dinheiro e tudo que muda quem é perseguido. A tela só mostra e anima.
- Os textos só por chave do `Shared/Strings.luau`, em PT e EN.
- O nome do DataStore nunca muda. Os campos novos do save entram com valor padrão no `Data.reconcile`.
- Os modelos saem do Blender pelo caminho de sempre, redondos, com a versão em blocos por baixo.
- Fotos a cada passo visível, legendas em português simples.

## Abordagens consideradas

1. **De usar e acabar** (o dono escolheu para a fumaça e a banana): compra unidades, usa, compra de novo. Faz voltar à loja e
   pensar antes de usar.
2. **Compra uma vez, com espera entre usos**: mais simples, mas vira rotina depois de comprada. (O dono escolheu só para o
   skate, que é um "equipamento", não um item gasto.)
3. Esconderijos como zona segura fixa (igual à praça). Descartado: vira casa, e esvazia a perseguição.

## O desenho

### 1. Bomba de fumaça (de usar e acabar)
- Até **3** na mochila. Usar: aperta e sai uma nuvem redonda em volta do jogador, que dura **6 s**.
- Todo policial e segurança que estiver perseguindo o jogador, ou a até **25 studs** dele, larga o alvo e **não consegue
  escolhê-lo de novo por 4 s** depois que a nuvem some (o jogador fica "sumido" durante a nuvem e esses 4 s).
- Funciona mesmo carregando malote (é para isso).
- Não esconde de outros jogadores (só dos policiais e seguranças): roubar com fumaça não dá vantagem contra gente.
- Com "gráficos baixos": nuvem mais simples.

### 2. Casca de banana (de usar e acabar)
- Até **3** na mochila. Usar: o jogador larga uma casca no chão atrás dele.
- O primeiro **policial ou segurança** que passar por ela escorrega e fica **2 s** caído (sem andar nem bater). A casca some.
- Se ninguém pisar, some sozinha em **20 s**. No máximo **2 cascas** de um mesmo jogador no chão ao mesmo tempo.
- **Jogadores não escorregam** (escolha do desenho, para não virar implicância na base dos outros; o dono pode mudar).
- Não pode largar dentro das bases nem na praça.

### 3. Skate (compra uma vez)
- Fica na mochila como as armas. Equipado e andando no chão, soma **+3 de velocidade** antes da conta de quem carrega
  (hoje quem carrega anda a 0,75 × (16 + 0,2 × nível da esteira)).
  - Conta de referência: sem treino e com skate, quem carrega anda a 0,75 × 19 = 14,25. Foge da zona 2 (polícia a 13), não
    foge da 3 (15) para cima. O skate vale mais ou menos 15 níveis de esteira; nas zonas altas a esteira continua mandando.
- **Qualquer golpe derruba do skate**: o jogador perde o bônus por **3 s** (e o golpe vale normal). A polícia continua perigosa.
- Não funciona dentro das bases nem segurando arma (equipar o skate guarda a arma).

### 4. Esconderijos
- **Onde:** lixeiras e arbustos que já existem no mapa (não há caixas soltas na rua; a "caixa" saiu da lista), nas zonas 2 a 5 (onde tem polícia), perto das calçadas e das
  lojas. Nem todos: o gerador escolhe uma parte (sempre os mesmos, pela posição) e marca. Os marcados têm um botão "Esconder".
  Meta: uns 4 a 6 por zona, bem espalhados.
- **Entrar:** o jogador entra (some, e a câmera fica olhando de fora do esconderijo, que balança um pouco).
  - Se algum policial ou segurança estiver a até **8 studs** e olhando, **não entra**: aparece "A polícia está vendo!".
  - Senão, todos que estavam perseguindo largam o alvo e ninguém consegue escolhê-lo enquanto ele estiver lá dentro.
- **Dentro:** no máximo **20 s**; depois sai sozinho. Pode sair antes apertando o botão de novo.
  Não ataca, não rouba, não entrega malote lá de dentro. Pode estar carregando malote (é para isso).
- **Sair:** sai do lado do esconderijo, com **1,5 s** em que a polícia ainda não o escolhe (para dar tempo de correr).
- **Espera:** o mesmo jogador só usa o mesmo esconderijo de novo depois de **30 s**. Um esconderijo cabe uma pessoa.
- Nocauteado não entra. Quem sai do jogo escondido sai do esconderijo.

### 5. A loja (aba "Fuga" do ferro-velho)
- Três linhas: Bomba de fumaça, Casca de banana, Skate. Preço, quantas tem / o máximo, botão comprar.
- **Preços (proposta; ficam no `Config`, o dono pode mudar):** fumaça **$2.500** cada, banana **$800** cada, skate
  **$60.000** (uma vez).
- O servidor confere dinheiro e limite, como já faz com as armas (`PurchaseRules`).

### 6. O que cada sistema precisa saber
- **Polícia e seguranças:** a regra de "quem pode ser alvo" (`PoliceRules.Pick` e a escolha dos seguranças) ganha "não está
  sumido" (fumaça ou esconderijo). Quem some sai do `Chased` pelo `Chase`, como hoje.
- **Combate:** golpe em quem está escondido não acontece; golpe em quem está no skate derruba do skate.
- **Save:** campos novos com padrão: fumaça 0, banana 0, skate não comprado.
- **Analytics:** comprou, usou (qual), escondeu, escapou (perdeu a perseguição por causa de quê).

### 7. Modelos do Blender (redondos)
- Bomba de fumaça (na mão), casca de banana (no chão), skate (com o boneco em cima).
- Os esconderijos usam os modelos que já existem (lixeira, caixa, arbusto); o marcado ganha só um detalhe pequeno (por exemplo
  a tampa da lixeira entreaberta) para o jogador reconhecer.

### 8. Fotos
- Uma folha por parte visível: a loja (aba Fuga), a fumaça, a banana, o skate e os esconderijos. Quadros posados marcados.

## Decisões do desenho depois da leitura de quem vai construir (22/12)

Cada uma é escolha do desenho; o dono pode mudar.

- **F-1. Como se usa carregando malote.** Hoje quem carrega não segura ferramenta (o `Carry` guarda tudo na mochila e o
  `Combat` recusa ataque). Por isso fumaça, banana e skate **não são Tools**: ganham uma barrinha de ação pequena, no estilo de
  hoje, com três botões (fumaça com a quantidade, banana com a quantidade, skate liga/desliga) e teclas no computador (por
  exemplo F, G e B). A barrinha aparece só para quem tem o item. Quando chegarem as telas novas (parte B), ela muda de cara.
- **F-2. Skate é um "modo".** Ligado, o boneco anda em cima do skate (o modelo aparece embaixo dos pés) e soma +3 na
  velocidade base, antes da conta de quem carrega (o mesmo caminho da esteira: `BaseWalkSpeed` → velocidade de quem
  carrega). Em cima do skate não se ataca; para brigar, desce do skate.
- **F-3. "Sumido" vale para todos os policiais e seguranças** (um estado só do jogador, no servidor), não por policial.
  - Durante a nuvem, os 4 s depois dela e o tempo no esconderijo: ninguém escolhe o jogador como alvo. Ao sumir, os
    policiais e seguranças esquecem também que ele bateu neles e que ele estava segurando o caixa no alarme.
  - **Depois disso, o rastro fica frio por 10 s:** nesse tempo um policial só volta a perseguir o jogador se estiver a até
    **15 studs** (em vez dos 50 de sempre). Assim a fuga é de verdade para quem usou o tempo para se afastar, e quem fica parado
    do lado do policial é pego de novo.
  - "Escapou" (para a contagem do jogo) = usou fumaça ou esconderijo e ninguém o perseguiu nos 15 s seguintes.
- **F-4. Nada de roubar sem risco.** Usar a fumaça ou entrar num esconderijo **cancela o roubo em andamento** (quem estava
  segurando o caixa ou a vitrine solta). Com o malote já na mão, pode tudo.
- **F-5. Escondido de verdade.** O boneco vai para dentro do esconderijo (um passo curto, que o antitrapaça de teletransporte
  do malote não pode tomar por trapaça), fica parado e invisível para todos, e ninguém esbarra nele. O tempo máximo de
  carregar o malote (180 s) **continua correndo** lá dentro: esconder tem custo.

## Pedidos do dono depois do plano (22/12): bueiros, animações e cenas curtas

- **F-6. Bueiros como esconderijo-túnel.** O dono pediu bueiros. Os bueiros que já existem na rua das zonas 2 a 5 viram
  entrada de túnel: o jogador aperta "Entrar no bueiro", a tampa desliza, ele desce, e **2 s** depois sai por **outro bueiro da
  mesma zona** (o mais longe à frente de onde ele olhava). Valem as mesmas regras do esconderijo: não entra com policial ou
  segurança a até 8 studs olhando, solta o roubo em andamento, fica sumido durante a viagem, sai com 1,5 s de folga e rastro
  frio. Espera de **30 s** para usar bueiro de novo. Zona com menos de 2 bueiros não tem túnel (fica só com lixeiras e arbustos).
- **F-7. Animações e cenas curtas**, todas feitas por código (como a pose dos seguranças e o balanço das armas), sem pesar:
  - jogar a bomba (o braço balança, a bomba rola e estoura em nuvem redonda);
  - largar a casca; o policial escorregando (pés para cima, cai de costas, estrelinhas, a casca voa);
  - o skate (o boneco dá um impulso ao subir, inclina nas curvas, balança e cai quando leva golpe);
  - a lixeira (a tampa abre, o boneco pula dentro, a tampa fecha e treme), o arbusto (balança), o bueiro (a tampa desliza e o
    boneco desce; na saída a tampa salta e ele pula para fora);
  - **cenas curtas de câmera** (com as faixas pretas e o botão Pular do `Cutscenes`): descer no bueiro (a câmera olha para o
    buraco e escurece, um túnel escuro com barulho de água, e a câmera volta na saída) e "ESCAPOU!" (um letreiro e a câmera
    afastando um pouco quando a fuga conta). Nenhuma cena toma a câmera com perigo por perto: a do bueiro só roda porque o
    jogador está sumido, e a "ESCAPOU!" só quando ninguém persegue. Com "gráficos baixos", tudo mais simples.

## O que fica para quem constrói

- Os nomes de módulos e onde mora cada regra (o caminho natural é um `Shared/EscapeRules.luau` puro, testado no Lune, e um
  `Game/Escape.luau` no servidor).
- Como o "sumido" é guardado (atributo do jogador ou estado no servidor).
- O jeito da câmera dentro do esconderijo e o efeito da nuvem, dentro do limite de peso.
- Quais lixeiras, caixas e arbustos viram esconderijo, dentro da meta de 4 a 6 por zona e longe das portas das lojas.
- Os testes ao vivo (linhas novas no `police_check`/`game_check`), no estilo "decisão" de sempre (sem física no Luau Execution).
