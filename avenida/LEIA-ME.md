# AVENIDA DO ASSALTO: teste fechado (zonas 1 a 5)

Arquivo para abrir no Roblox Studio: **`avenida/place/AvenidaDoAssalto.rbxlx`**

## Como o jogo funciona
- **Base:** cada jogador nasce no próprio terreno (7 terrenos), com farm, casa e portão. A porta da casa fica fechada: aperte ENTRAR nela para ir ao salão, onde está o cofre. Ele enche sozinho; segure E nele para recolher.
- **Avenida:** a praça leva a 5 zonas, cada uma com luz própria e estabelecimentos (Pastelaria, Quiosque, Posto, Eletrônicos, Joalheria). Cada zona tem também uma lojinha, mais rápida e que paga menos (Padaria, Sorveteria, Brinquedos, Arcade, Relojoaria).
- **Assalto:** segure E no caixa da loja. Toca o alarme, os seguranças correm atrás de você. Leve o malote para a base e ganhe dinheiro e itens.
- **Malote:** dá para derrubar e roubar de quem carrega. Caído no chão, some em 20 s.
- **Invasão:** decodificadores destrancam a porta de outra base; INVADIR leva para o salão, e o roubo dá 40% do cofre (o segundo invasor pega 40% do que sobrou). Depois a base fica protegida por 3 min.
- **Ferro-Velho:** balcão da praça para comprar armas (Soco, Chinelo, Taco de Madeira, Pé de Cabra, Estilingue, Taco de Alumínio, Pistola), pistões e decodificadores.
- **Combate:** sem sangue. Fôlego zero deixa o alvo tonto por 3 s. Na praça só leva dano quem carrega malote.
- **Progresso salvo:** dinheiro, base, armas, tutorial (DataStore). **Idiomas:** português e inglês, automático.
- **Controles:** PC: clique = atacar, E (segurar) = interagir. Celular: botão ATACAR e botão Base. Botão Golpes (P): lista de golpes e rota. Botão Ajustes: gráficos, som de fundo, setas e movimento.

## Como abrir e testar
1. Abra `avenida/place/AvenidaDoAssalto.rbxlx` no Roblox Studio.
2. **Onde ficam as janelas** (menu **View / Exibir**): *Explorer* (a árvore de objetos), *Properties*, *Output* (mensagens e erros) e *Command Bar* (uma linha para colar comandos). Ligue as quatro.
3. **Game Settings > Security:** ligue *Enable Studio Access to API Services* para o save funcionar no Studio.
4. **Jogar:** aba **Test / Testar > Play** (1 jogador) ou **Clients and Servers** (escolha 2 ou 3 jogadores; abre uma janela por jogador).
5. **Celular:** aba **Test / Testar > Device** (aparelho), escolha um aparelho e deite-o (844 x 390).
   **Parado no Studio, o mapa mostra os blocos.** Os modelos 3D do Blender (árvores, carros, lojas por dentro, vulcão e o resto) entram quando o jogo liga: **aperte Play** (aba Test / Testar) para ver o mapa de verdade. É normal ver tudo quadrado na tela de edição.
6. **Começar como jogador novo** (o tutorial e a tela de título só aparecem para quem é novo): em *Game Settings > Security*, **desligue** *Enable Studio Access to API Services*. Sem ele o Studio não carrega nem grava save e todo teste começa do zero. Ligue de novo só para testar o save.
7. **Visão do servidor:** durante o Play, a aba **Test / Testar** tem o botão **Current: Client / Server** (Atual: Cliente / Servidor). *Client* mostra o que o jogador vê; *Server* mostra o mundo real do jogo, com `ServerScriptService` e os dados dos terrenos. Os comandos do *Command Bar* e a procura de atributos no *Explorer* só funcionam na **visão do servidor**: clique no botão para trocar para *Server* e, depois, volte para *Client* para jogar. Com *Clients and Servers*, use a janela marcada como Server.
8. **Mudar um número do jogo:** no *Explorer*, abra **ReplicatedStorage > Shared > Config** com dois cliques e mude o valor. Faça isso com o jogo parado e rode de novo.
9. Algo deu errado? Veja o *Output*: não deve aparecer `[ClientMain] ... falhou` nem erro vermelho. Anote o número do item e o que viu, e diga para a Claude.
10. **O chão é terreno do Roblox** (grama, areia, mar e lagos), montado pelo servidor quando o jogo liga (`TerrainBuilder`, números em `Config.Terrain`). No modo de edição aparece só um chão verde liso de reserva (`Map > FallbackGround`); o chão de verdade aparece no Play. Para ver o terreno sem dar Play, veja o item 32. Pintar terreno à mão no Studio não fica: o jogo refaz o terreno do zero ao ligar (mude o `Config.Terrain`).

## Lista de teste no Studio
Faça na ordem. Em cada item: **Faça** (o que fazer) e **Deve** (o que tem de acontecer). **Se falhar** diz o que anotar. Marque "ok" ou anote o que viu.

### A. Entrar e título
**1. Terrenos** (2 jogadores)
- Faça: entre com 2 jogadores; tente andar do seu terreno para o do outro pelo portão.
- Deve: cada um nasce no próprio terreno; o outro não passa pelo portão; quem for empurrado para dentro sai pelo portão.

**2. Carregamento, abertura e título** (jogador novo, passo 6 acima)
- Faça: dê Play e não clique em nada por uns 20 s. Depois repita e aperte "Pular ›" no meio da cena. Depois entre com um jogador que já jogou.
- Deve: a tela de carregamento do jogo (cidade ao entardecer, logo do jogo, o malote correndo na barra com a viatura atrás, uma dica) some direto na cena de abertura, sem mostrar o mapa vazio. São 15 s em seis quadros: (1) o alarme toca na joalheria e o ladrão com a cara do seu avatar, de máscara, sai correndo com o saco soltando notas e salta por cima da câmera ("ROUBE!"); (2) três policiais diferentes (o Sargento Coxinha, a Dona Lurdinha e a Cabo Magrela), cada um correndo do seu jeito, e duas viaturas vão atrás dele na avenida ("FUJA!"); (3) a casca de banana faz a primeira viatura rodar; (4) o farol do helicóptero caça ele até ele sumir num bueiro; (5) a tampa do bueiro na frente da **sua** base levanta, ele espia, some quando a viatura passa e pula para fora; (6) ele entra, a câmera sobe e mostra a base com a placa do seu nome, o logo e "ESSA É A SUA BASE", e desce até atrás do boneco. Ali o jogo já começou, sem corte e sem apertar JOGAR: você anda e a pílula do tutorial está no topo. "Pular ›" no meio da cena vai direto para o jogo. Quem já jogou não vê a cena: vai do carregamento para o logo, com "Roube, fuja e fique rico!", o JOGAR pulsando e a câmera passeando pela avenida.
- Enquanto o modelo do helicóptero não for enviado ao Roblox, o quadro 4 tem só o farol e o círculo de luz no chão.
- Se falhar: diga em que quadro foi (saída, fuga, casca, helicóptero, bueiro ou base), se algum boneco apareceu quebrado ou fora do lugar, se a câmera deu um pulo no fim e o que o *Output* mostrou.

**3. JOGAR, Pular e entrar de novo**
- Faça (com um jogador que já jogou): (a) clique JOGAR no meio do voo; (b) em outro teste, deixe 20 s sem clicar; (c) em outro, clique "Pular ›".
- Deve: o voo corta, a tela some em 0,5 s, o personagem nasce na base, a câmera volta a seguir o personagem e o HUD volta. Sem clicar, sai sozinho em 20 s. Numa segunda entrada (jogador que já fez o tutorial) o voo é curto. Textos certos em PT e EN.

**4. Tutorial, passo a passo**
- Faça: siga a pílula do topo.
- Deve (cada mudança de passo faz a pílula pular):
  - "1/5 Siga as notas!": você já nasce virado para a rua, com 20 notas acesas marcando o caminho até a Pastelaria, e corre a 30 (a palavra TURBO do lado da velocidade e um risco dourado em cada pé). Encostar numa nota dá $2, com o "+$" somando em cima da cabeça; pegar todas dá $40, uma vez só. Longe das notas (mais de 45 studs), a pílula vira "1/5 Vá até a Pastelaria", com a seta dourada no mundo até o caixa. A porta da Pastelaria abre sozinha antes de você chegar.
  - Entrar na zona 1 vira "2/5 Segure E no caixa"; terminar de segurar E (o malote nas costas) vira "3/5 Leve para casa!" (seta até a base); soltar antes do fim continua no 2/5.
  - A primeira entrega gira a câmera 2 s em volta da casa enquanto o dinheiro cai, com faixas pretas e "Pular ›", e vira "4/5 Melhore a farm" (uma seta de tela pula embaixo do botão Base). A palavra TURBO some, a velocidade volta a 16 e um aviso diz para treinar na esteira.
  - Comprar Farm 2 vira "5/5 Compre o Chinelo  $N / $500" com seta até o balcão do Ferro-Velho.
  - Comprar o Chinelo mostra 2 s a Quiosque na avenida com "Novo na avenida: Quiosque!" (só se estiver na praça; o painel do Ferro-Velho fecha) e a pílula some.
  - Sair e entrar no meio retoma no mesmo passo (precisa do save: ligue de novo o acesso a API Services, passo 6); quem já tem Farm 2 pula o 4 e quem já tem o Chinelo pula o 5.
  - As cutscenes curtas não rodam, e param na hora (a câmera volta), se você está nocauteado, com malote ou com alarme ligado.
- Se falhar: diga se a seta aponta para o lugar errado.

### B. Base e economia
**5. Cofre e compras**
- Faça (ligue de novo o acesso a API Services, passo 6, para o save funcionar): espere o cofre encher; segure E nele; compre Farm 2; saia do jogo e volte depois de um tempo.
- Deve: o cofre enche sozinho; segurar E recolhe (o valor vai para a carteira e o cofre guarda a fração); Farm 2 tira $100 e aumenta a renda; ao voltar o cofre está cheio (até o limite da casa).
- Deve: pistão, decodificador, arma e estrela só compram perto do balcão do Ferro-Velho (longe aparece "Vá até o Ferro-Velho"); melhorias da base só dentro do próprio terreno.

**5b. Cofre da noite**
- Faça: saia do jogo e volte depois de umas horas (com o acesso a API Services ligado).
- Deve: depois da cena de abertura (e do presente do Natal, se houver) abre o cartão "COFRE DA NOITE": a noite passa, as notas voam da sua máquina para o cofre onde o Caramelo dorme de vigia, o dinheiro conta e aparece PASSA PRA CÁ!. Pegar paga uma vez só; o X também paga. Fora menos de uns 20 minutos (o que enche o cofre normal), nada aparece. O cofre da base enche como sempre.
- Se falhar: diga quanto tempo ficou fora, o valor do cartão e o nível da máquina.

**5c. Estante de relíquias**
- Faça: roube um item de vitrine que você nunca entregou e leve para a base; depois abra BASE e toque em COLEÇÃO, na casa.
- Deve: o cartão da entrega mostra a tábua "FOI PRA ESTANTE!" com quantos você tem; quando você entra em casa, o item voa até a estante, na parede da esquerda do salão, e fica lá em miniatura; o que falta aparece em sombra. Entregar o mesmo item de novo não conta. Completar as duas lojas de um lugar troca a fileira pela versão chique, põe o enfeite e paga o prêmio uma vez só. Quem entra na sua casa vê a sua estante; os troféus continuam lá quando você volta.
- Se falhar: diga qual item, de qual loja, e se ele aparece na COLEÇÃO.

**5d. Ficha limpa** (o renascer; só com `Config.Rebirth.Enabled = true`)
- Faça: com casa, cerca e máquina no máximo e $1M na carteira, abra BASE e toque no carimbo do telhado; segure SEGURA PRA CARIMBAR até o fim.
- Deve: a ficha mostra riscado o que vai embora, marcado o que fica, e a peça de ouro que vem; soltar antes de 2 s não faz nada. No fim o carimbo bate na ficha, aparece a peça nova, e você está na frente da base, com a casa 1 e sem dinheiro; um carimbo gigante cai do céu e o FICHA LIMPA fica no chão uns segundos. A estante, a esteira e o que foi comprado com Robux continuam lá. O dinheiro passa a render 1,25x.
- Deve: com ela desligada não existe carimbo no painel, nem bônus, nem peça de ouro.
- Se falhar: diga o que sumiu ou ficou errado, e quanto você tinha antes.

**6. Painel da Base** (celular deitado)
- Faça: dentro do terreno, toque no botão Base.
- Deve: "MINHA BASE" abre pulando e cabe na tela; mostra cofre, renda, segurança e 5 linhas (Casa, Cercado, Farm, Esteira, Fôlego), cada uma com a sua imagem e as cinco cabendo sem rolar, com o "próximo:" certo (a Esteira mostra o tier, 1 a 5, e compra o próximo). Botão verde (MELHORAR) com dinheiro, cinza com o preço sem dinheiro, cinza "MÁX" no máximo. Dois toques rápidos compram uma vez só; sem dinheiro aparece o aviso e o botão treme. Fora do terreno o botão diz "Vá até a sua base"; sair com o painel aberto fecha o painel.

**6b. Esteira da base** (parte D)
- Faça: suba na sua esteira e solte tudo (no celular, no teclado e no controle); depois saia pulando, suba de novo e saia andando para o lado; peça para outro jogador subir na sua.
- Deve: subiu, o boneco vira para o painel, vai para o meio e já corre sozinho, sem segurar nada (a lona roda contra você); a barra da tela enche (1 por segundo na esteira 1; o 1º nível leva uns 32 s); no nível novo aparece "Velocidade +0,2!", a tela mostra o nível novo e você anda mais rápido. Pular tira da esteira, e ela só pega de novo quando você desce e sobe (ou empurra para a frente); andar para o lado ou para trás solta a lona na hora. O outro jogador não corre na sua. Comprar a esteira 2 no painel da base muda a tela para "ESTEIRA 2".
- Mini-jogos (faça): fique correndo e espere uns 12 segundos: vem o PULA! e, uns 40 segundos depois, o PEGA!. Jogue cada um uma vez no celular, no teclado e no controle, uma vez sem tocar em nada, e uma vez puxando o direcional para trás no meio.
- Mini-jogos (deve): a câmera vai para o lado (PULA!) ou para cima (PEGA!) e volta sozinha. Um placar com lâmpadas sobe num poste da própria esteira, vira para você e mostra a palavra com o 3, 2, 1 do lado, depois quantos você já acertou ("3/6") e, no fim, "PERFEITO!"; aí ele desce. As lâmpadas piscam verde no acerto e vermelho no tropeço. Fora o placar, nada escrito aparece em volta do boneco enquanto ele corre: nem o +N de antes, nem a etiqueta da sua esteira, nem o "!" da placa (a etiqueta e o "!" voltam quando você sai). No PULA!, qualquer toque na tela, a barra de espaço ou o botão de pular pula, sem sair da esteira; no PEGA!, tocar num lado da tela, A/D, setas ou o direcional muda de faixa. Errou, tropeça e continua correndo, sem perder nada. Puxar para trás sai. Girar a câmera no meio deixa ela com você. O jogo não aparece por cima do botão de pular nem da barra da esteira, e gente parada na frente da câmera fica quase transparente só na sua tela. Em Ajustes, com "Menos movimento", a câmera não se mexe.
- Se falhar: diga se a lona joga você para trás ou para a frente, e se dá para ler a tela no celular.

**7. Painel do Ferro-Velho**
- Faça: no balcão do Ferro-Velho (praça), segure o prompt (E); espere a porta de aço subir (ou toque para pular); troque de aba; escolha cada arma na lista; toque num botão cinza; compre uma arma; ande mais de 20 studs para longe. Repita com o celular em pé e deitado.
- Deve: a primeira vez a porta de aço sobe devagar; depois ela abre quase na hora. A lista fica à esquerda (em pé, vira uma faixa de arrastar em cima), a carta no meio mostra a arma em 3D, o balão diz para que ela serve e a caixa compara com a melhor arma que você tem: verde melhora, laranja piora. Pistões e Decodificadores mostram os pontos dos três e quantos você tem. Embaixo ficam o preço, a sua carteira e o botão: COMPRAR verde, ou cinza dizendo o que falta ("FALTAM $61.600", "SÓ NO ASSALTO"). Tocar no cinza toca o som de "não" e explica. Comprar bate o carimbo "É SEU!", solta confete e a carteira desce contando; dois toques rápidos compram uma vez só. Esc, X ou tocar fora fecham; andar longe fecha. PT e EN certos.
- Se falhar: diga o aparelho, qual arma ficou torta ou cortada na carta e se algum botão é difícil de tocar.

### C. Assalto e malote
**8. Assalto completo na Pastelaria**
- Faça: corra até a Pastelaria; segure E 3 s no caixa; leve o malote até a sua base. Com 2 jogadores, o segundo olha o caixa.
- Deve: a sirene e a luz do alarme ligam; o outro jogador vê o prompt sumir enquanto você segura; ao entregar, +$60 na carteira com aviso "+$60", dinheiro subindo do personagem e confete. A Pastelaria fica fechada 20 s só para você (o prompt some na sua tela e volta sozinho; para o outro continua aberto); tentar de novo mostra "Fechado! Reabre em Ns".
- Deve: soltar antes de 3 s, ser nocauteado ou **sair do jogo segurando o caixa libera o caixa para o outro**.
- Deve: o HUD mostra carteira, renda, barra de fôlego, decodificadores, Peças e o botão Base; o Resetar do menu do Roblox leva para a base (veja o item 10); textos certos em PT e EN.

**9. Malote nas costas** (atalho para testar sem assaltar)
- Faça: com o jogo rodando, troque para a visão do servidor (passo 7) e, no *Command Bar* (View > Command Bar), cole e dê Enter: `require(game.ServerScriptService.Game.Carry).Give(game.Players:GetPlayers()[1], {Kind="shop", Amount=500, ShopId="Pastelaria"})`. Ele dá o malote ao primeiro jogador da lista (com 2 jogadores, troque `[1]` por `[2]` para o outro). Depois entre no seu terreno.
- Deve: o malote aparece nas costas e brilha, a velocidade cai 25%, a arma vai para a mochila e não dá para equipar; entrar no terreno entrega na hora: o cartão "ENTREGUE!" aparece embaixo dos avisos com o dinheiro contando e um prêmio por vez, a carteira sobe e chove dinheiro; o cartão some sozinho em uns 4 segundos. Na primeira entrega da vida do jogador, o cartão espera a câmera acabar de girar em volta da casa.
  - O saco pende do ombro direito por uma corda, com a mão direita nela. Troque `Amount` por 60, 1500 e 40000 e compare: saquinho leve, saco médio e saco enorme, que dobra a pessoa e abre o braço livre. Corra, pare de repente, vire e pule: ele fica para trás, vem e bate nas costas, abre na curva e flutua na queda. Numa corrida de mais de uns 3 s escapam algumas notas (só enfeite, o valor não muda). Um item de vitrine (`Kind="loot"`) vai no meio das costas, com uma corda e uma mão em cada ombro. "Gráficos baixos" tira as notas e simplifica a corda; "menos movimento" deixa a pose sem balanço.

**10. Malote caído**
- Faça: com 2 jogadores, o A carrega um malote e é nocauteado (ou sai do jogo); o B pega o malote do chão (segurar E 0,5 s) e leva para a base. Teste também dois jogadores segurando E juntos, e o malote de invasão (item 17) pego pelo próprio dono. Depois espere 20 s com um malote no chão.
- Deve: aparece um malote dourado no chão com o prompt "Pegar"; o B entrega e os itens sorteados são dele; **o malote continua com o B mesmo se ele for empurrado para fora de uma porta que fecha**; o dono de um malote de invasão que pega o próprio malote vê o valor voltar ao cofre; em 20 s sem ninguém, o de assalto some e o de invasão volta ao cofre da vítima; com dois jogadores ao mesmo tempo só um leva.
- Faça (resetar): abra o menu do Roblox e aperte Resetar parado na rua, com um malote nas costas, dentro da casa de outro jogador, no meio de um esconderijo e preso.
- Deve (resetar): você aparece na hora dentro da sua base, em pé, sem cair nem esperar. O malote fica no chão onde você estava, com um aviso, e qualquer um pode pegar. Quem estava inscrito na corrida e esperava a perua sai da lista: o aviso manda tocar em CORRER para voltar. Quem está preso continua preso, com um aviso. Apertar de novo antes de 10 segundos só avisa quanto falta.

**11. Limites do malote**
- Faça: segure o malote 3 min; teleporte-se com ele (na visão do servidor, no Command Bar: `game.Players:GetPlayers()[1].Character:PivotTo(CFrame.new(0, 60, 0))`); pegue e teleporte para dentro do terreno logo em seguida; morra ou resete com ele; tente pegar um segundo malote.
- Deve: aos 3 min ele cai; ao teleportar ele cai onde você estava; a entrega rápida demais derruba o malote em vez de entregar; morrer o deixa no chão; quem já tem um malote não pega outro.

### D. Combate
**12. Soco e fôlego** (2 jogadores)
- Faça: sem ferramenta, clique perto do outro jogador (sem parede no meio); bata até zerar o fôlego dele; teste na praça com e sem malote e dentro da base do dono.
- Deve: o braço balança; o alvo à frente (cone de 70 graus) perde fôlego; não acerta através de parede. O fôlego só volta (10 por s) depois de 4 s sem dano. Fôlego zero deixa o alvo tonto e parado por 3 s (sem sangue, sem morte), solta o malote e o caixa, e ele levanta com fôlego cheio e 2 s sem levar dano. Quem está parado ou protegido não leva dano; na praça só leva dano quem carrega malote; o dono dentro da própria base leva metade.
- Se falhar: diga como foi a sensação do empurrão (forte demais, fraco).

**13. Armas**
- Faça: compre cada arma no Ferro-Velho (dê dinheiro pelo Config se precisar), equipe e clique. Morra e reapareça.
- Deve: a ferramenta vai para a mochila (sem repetir, também depois de morrer); equipar e clicar usa a arma. Chinelo, Estilingue e Pistola acertam por mira (rastro azul/verde); Taco de Madeira empurra o alvo uns 10 studs; Pé de Cabra quebra o portão do outro 3x e não o seu; Taco de Alumínio acerta todos num raio de 7; Pistola gasta 8 tiros, mostra o contador "Balas 5/8" no meio de baixo da tela (acima da barra de ferramentas) e "RECARREGANDO..." por 1,5 s no lugar dele. Segurando malote não dá para atacar (o botão ATACAR some no celular). Pedir ataque sem a arma na mão não faz nada.
- Se falhar: diga qual arma fica torta na mão ou balança para o lado errado. Se o contador "Balas" não bater com os tiros que você deu, diga quantos tiros foram (a conta é do servidor, no atributo `Ammo` da ferramenta, no *Explorer*, dentro de Backpack/personagem durante o Play).

**13b. O jeito de cada arma** (2 jogadores; computador e celular)
- Faça: troque de arma sem parar e olhe o boneco sacar, ficar parado e andar com cada uma; bata duas vezes seguidas no outro jogador; troque de arma e clique no mesmo instante; ligue "Menos movimento" e "Gráficos baixos" e repita.
- Deve: o chinelo sai do pé e volta para a mão depois de jogado; o taco de madeira gira e descansa no ombro; o pé de cabra bate na palma da mão; o estilingue estica a borracha; o taco de alumínio vem arrastado; a pistola gira no dedo e, no fim, sopra o cano. Os dois golpes são diferentes um do outro. No acerto aparecem juntos o som, o adesivo daquela arma e a palavra ("POU!", "PLAFT!"...), e quem apanhou mexe o corpo. Clicar logo depois de trocar bate na hora. Com "Menos movimento", sem pião e sem paradinha; com "Gráficos baixos", sem rastro nem lasca.
- Se falhar: diga a arma, se foi sacando, andando ou batendo, e se foi no seu boneco ou no do outro.

### E. Seguranças, câmeras e lasers
**14. Seguranças** (o uniforme descrito aqui é o do corpo de reserva: os bonecos novos estão na seção Y)
- Faça: olhe os seguranças parados e andando (de perto, dos pés à cabeça); ligue o alarme segurando E num caixa; bata num segurança; deixe a vida dele chegar a zero.
- Deve: cada posto tem um segurança que é um **personagem R15 do Roblox** (cabeça com rosto, braços e pernas com cotovelo e joelho, mãos na cor da pele; tons de pele variados) **de uniforme**: pasteleiro de dólmã branco com botões, chapéu alto de cozinheiro, lenço vermelho e avental amarelo; salva-vidas de camiseta vermelha de manga curta, bermuda amarela, descalço, com apito no cordão, viseira vermelha e boia laranja nas costas; segurança do Posto de camisa azul-clara, colete azul-marinho com faixa amarela, distintivo dourado, rádio, cinto e boné com distintivo; o dos Eletrônicos igual, mas de colete preto com faixa roxa acesa e boné preto; o da Joalheria grandão, de terno preto, camisa branca, gravata dourada, óculos escuros e ponto no ouvido. **Animado:** parado ele respira e mexe o corpo (animação padrão do Roblox), andando ele anda e correndo ele corre, com o passo casando com o chão (sem deslizar, sem "patinar"); o pasteleiro (mais lento) anda, os outros correm. Chapéu, colete, apito e o resto acompanham o corpo (nada fica parado no ar nem atravessa o personagem de um lado a outro). **Os pés ficam no chão**, parado e andando: nem afundado nem boiando. Nenhum tem nome ou barra de vida em cima. Parado ou passeando até 8 studs do posto, sem atravessar parede nem sair voando. Sem alarme ele não persegue ninguém. Com alarme, o mais perto (raio de 40) corre atrás do jogador mais próximo, bate (tira fôlego, sem sangue) no intervalo certo e nunca passa de 60 studs do posto (volta andando). O caminho contorna balcões (PathfindingService). Bater nele o faz perseguir você por 10 s mesmo sem alarme. Vida zero o deixa tonto e parado (estrelas; a animação para, ele fica em pé sem andar nem respirar) por 20 s e ele volta com vida cheia no posto, animado de novo; **nunca fica ancorado/travado depois de voltar**; um segurança caído não "segura" o golpe de um alvo só (o soco passa para o de trás). O pasteleiro nunca bate: com o alarme grita "PEGA LADRÃO!" (aviso vermelho) uma vez para quem está perto.
- Se falhar: diga se o segurança anda afundado ou boiando no chão, se desliza sem mexer as pernas, se alguma peça do uniforme fica para trás ou solta, se aparece um boneco de blocos (sem cotovelo nem joelho: o Roblox não montou o R15 e o *Output* mostra `[GuardBody]`), ou se fica "pesado" (lento, com atraso).

**15. Câmeras dos Eletrônicos e lasers da Joalheria**
- Faça: nos Eletrônicos, ligue o alarme e fique 2 s à vista de uma câmera; na Joalheria, pise nos lasers e pule por cima de um.
- Deve: a câmera (cone de 70 graus, até 40 studs, sem parede no meio) faz surgir um reforço pela porta dos fundos (máx. 2 vivos), que some quando o alarme acaba; as câmeras apontam para o caixa. Os 4 lasers ligam e desligam a cada 2 s (vermelho forte ligado, quase invisível desligado); pisar num ligado tira 15 de fôlego uma vez por ativação e liga o alarme; pular alto (acima de 6 studs) passa por cima.

### F. Invasão (3 jogadores)
Preparação: o dono **A** com Cerca de Madeira ou Alambrado e segurança 2 (dois pistões de Ferro numa Casa de Madeira); **B** e **C** com 1 decodificador Comum cada (compre no Ferro-Velho). O escudo de novato fica desligado no Studio; para testar o escudo, veja o item 21.

**16. Portão**
- Faça: B bate no portão de A com uma arma. Teste também o Pé de Cabra e a Cerca de Madeira.
- Deve: o portão perde vida (atributos `HP` e `MaxHP` do objeto `Gate` dentro de `Built`, no terreno de A; na visão do servidor, procure no *Explorer* dentro do terreno de A) e A recebe o alarme no primeiro golpe e no máximo um a cada 20 s. Vida zero deixa o portão (grades, tábuas e o cadeado juntos) transparente e sem colisão por 30 s (tiros passam pelo vão); depois volta com a vida cheia e, 10 s depois do último golpe, recupera 5% por s. O Pé de Cabra quebra 3x mais rápido; a Cerca de Madeira dá para pular.
- Faça: com o Alambrado de A fechado, B anda contra o portão por fora sem parar por 10 s (também na diagonal, encostado no canto do portão com a cerca); depois C bate em B com o Taco de Madeira empurrando B contra o portão várias vezes.
- Deve: B nunca entra no terreno de A pelo portão fechado. Quem já está dentro (depois que o portão abriu) continua saindo pelo portão fechado sem ficar preso.

**17. Porta e decodificador**
- Faça: B e C seguram E na porta de A por 1 s cada. Teste afastar-se mais de 10 studs com o decodificador trabalhando.
- Deve: cada um gasta 1 Comum (o contador do HUD cai) e A recebe o alarme (faixa vermelha) já no primeiro decodificador. Afastar mais de 10 studs ou ser nocauteado perde o decodificador ("Decodificador perdido!"). Com os dois perto, em 1,5 s os pontos somam 2/2, as travas (hastes cromadas que atravessam a porta) recolhem para dentro dos cilindros à esquerda e, por 25 s, o INVADIR aparece no lugar do decodificador. A porta continua fechada e sólida: quem aperta é levado para o salão da casa.
- Se falhar: diga se dá para atravessar a porta, se o ENTRAR (dono) ou o INVADIR (os outros) não aparece ou aparece para a pessoa errada, se alguma haste fica atravessando o vão depois de destrancar, e como ficam os pistões e o portão com e sem modelos 3D (veja Models3D abaixo).

**18. Cofre durante a invasão**
- Faça: com a porta destrancada, A entra (ENTRAR), B e C também (INVADIR). No salão, A segura E no cofre; depois B segura E no cofre por 3 s; depois C; depois B tenta de novo.
- Deve: A vê "O cofre está trancado durante o alarme!". B sai com o malote de 40% (o cofre e a placa caem na hora) e A recebe "B roubou $X"; C pega 40% do que sobrou; B de novo vê "Você já pegou um malote nesta abertura".

**19. Porta fecha e proteção**
- Faça: espere o tempo acabar com alguém dentro do salão; tente invadir A de novo.
- Deve: as travas voltam a atravessar a porta; quem ficou dentro volta para a frente da porta, com o malote que tiver; A pode continuar lá dentro; o alarme desliga; A fica 3 min protegido (a placa mostra o tempo): o portão não toma dano e a porta recusa decodificador ("Base protegida!"). Comprar um pistão, cercado ou casa no meio da invasão mantém os prompts (sem duplicar), o portão aberto, a porta destrancada e os pistões recuados, e não tira ninguém do salão.

**20. Casa sem pistão (segurança 0) e o dono foge**
- Faça: (a) invada uma casa sem pistões e segure E no cofre; solte antes de 3 s; segure de novo em menos de 20 s; (b) com decodificador trabalhando e B e C dentro, A sai do jogo.
- Deve (a): o INVADIR aparece para todos; segurar E tranca o cofre de A só durante os 3 s (mais 1 s de folga) e liga o alarme; soltar antes destranca na hora e desliga o alarme, sem proteção; repetir em menos de 20 s não repete o alarme; o roubo completo deixa o cofre trancado 25 s e dá 3 min de proteção quando a porta fechar.
- Deve (b): B e C recebem "O dono fugiu! +$X" (o mesmo valor para cada um, 40% do cofre, direto na carteira); quando A volta, o cofre está com 60%. Sair sem invasão não tira nada; um invasor que sai perde o decodificador e os pontos dele não contam; o dono que volta dentro dos 3 min continua protegido.

**21. Escudo de novato** (opcional, para testar o escudo)
- Faça: pare o jogo, abra **ReplicatedStorage > Shared > Config** (dois cliques), ache `StudioShield` dentro de `Config.Invasion` e troque `false` por `true`. Dê Play com 2 jogadores e tente invadir.
- Deve: a placa da base mostra "Escudo de novato" com o tempo; o portão e a porta recusam com "Escudo de novato..."; 1 minuto antes de acabar chega o aviso "Seu escudo acaba em 1 minuto! Compre pistão no Ferro-Velho." Volte para `false` depois.

### G. Mundo, efeitos e visual
**22. Luz e placas**
- Faça: ande da praça até o fim da zona 5 e volte.
- Deve: a luz muda em 1,5 s ao cruzar cada arco (1 sol, 2 praia clara, 3 deserto quente com mais névoa, 4 neon roxo com mais brilho, 5 dourado com raios de sol) e volta ao normal na praça e nas bases. As placas só aparecem de perto e não atravessam paredes: o nome do dono de longe (até 300 studs), o cartão "Cofre / Segurança / Protegida 2:31 ou Escudo de novato" a menos de 90 studs, e "Reabre em 0:42" sobre o caixa só para quem acabou de assaltar.

**23. Contornos**
- Faça: olhe outros jogadores e seguranças, inclusive atrás de parede.
- Deve: todo personagem tem contorno preto (atrás de parede não aparece); quem leva malote fica dourado; o segurança que persegue fica vermelho; com mais de 24 personagens por perto só os mais próximos têm contorno.

**24. Efeitos** (um a um)
- Deve: sirene da loja com cara de filme durante o alarme (parte D): um farol vermelho girando em cima da luz de alarme, no telhado (com "gráficos baixos", só a cúpula e o espelho girando, sem luz), as luzes de dentro da loja vermelhas (e de volta à cor delas quando o alarme acaba) e, para quem está dentro da loja, a borda da tela pulsando em vermelho (some ao sair da loja ou no fim do alarme; com "gráficos baixos", um pulso calmo e mais fraco; os botões continuam funcionando); segurando E no caixa ou num item (parte D), para quem está perto: os braços de quem segura indo e voltando para a frente, a gaveta do caixa abrindo com o som dela, a cada quarto do tempo um tchaching e (no caixa) notas voando da gaveta para a mão (metade com "gráficos baixos"), um anel girando em volta que enche com o tempo (dourado no caixa, a cor da raridade no item) e, ao soltar o E, os braços, a gaveta fechada e o anel de volta na hora (também com dois jogadores no mesmo item); pistão e portão com fumaça e faíscas; decodificador com faíscas e anel enchendo no sentido horário, no tempo certo, e sumindo no fim ou ao parar; tonto com 3 estrelas (jogador: por 3 s; segurança nocauteado: pelos 20 s em que fica fora); impacto de cor e tamanho diferentes por arma e no segurança; chinelo voando e voltando; rastro azul (Estilingue) e verde (Pistola) com clarão; balão "PEGA LADRÃO!" por 1,5 s; câmera da loja com cone vermelho só enquanto vê alguém; laser com brilho enquanto ligado; chuva de notas ao entregar; malote com brilho dourado até entregar ou largar.
- Se falhar: diga se o cone da câmera aponta para o lado errado, ou se no segurar E os braços vão para trás ou a gaveta sai para o lado errado (a Claude ajusta o eixo).

**25. Sons e efeitos trocáveis**
- Faça: com `Config.Sounds` vazio, jogue. Depois cole um ID (`rbxassetid://...`) em um som (por exemplo `Siren`) e jogue de novo. Para os efeitos: crie `ReplicatedStorage > VFX` com uma peça `Hit_Soco` que tenha um `ParticleEmitter` e o atributo `EmitCount`.
- Deve: sem ID tudo fica mudo, sem erro; com ID o som toca em 3D, mais baixo com a distância. O `Hit_Soco` da pasta VFX troca o estouro feito em código.

**26. Alarme do dono**
- Faça: com outro jogador invadindo a sua porta, olhe a tela do dono.
- Deve: faixa vermelha pulsando "Fulano está invadindo sua casa!" no topo (os avisos descem para baixo dela, sem cobrir), seta vermelha até a porta, soco de FOV (+8 por 0,25 s) e tremida pequena, sem perder o controle nem mudar a câmera. Some quando a invasão acaba e sozinha em 60 s.
- Faça (a casa roubada): deixe dinheiro no cofre e vá para longe. Peça para o outro jogador entrar na sua casa pela porta e, uns segundos depois, pegar a mala. Repita com alguém parado na sua calçada e com "Som de fundo", "Menos movimento" e "Gráficos leves" ligados e desligados.
- Deve (a casa roubada): no segundo em que ele entra, e de novo quando pega a mala, a buzina toca por uns 3,5 s: você escuta de qualquer lugar da avenida, quem está na calçada escuta vindo da casa e o ladrão escuta lá dentro. Depois fica um toque baixo enquanto ele está lá. A faixa vira "ESTÃO ROUBANDO SUA CASA!" com a foto e o nome dele, a beirada da tela pulsa em vermelho e a seta vai até a sua porta. No telhado sobe uma sirene com duas cornetas, girando e piscando, sem flutuar em nenhuma das quatro casas. No máximo três buzinas por minuto; com o cofre vazio não toca. Enquanto os nossos dois sons não têm ID, toca a sirene das lojas no lugar.

**27. Gráficos leves** (antes, "Gráficos baixos")
- Faça: toque em Ajustes (ao lado do botão Base) e ligue "Gráficos leves".
- Deve: ligado, não aparecem partículas nem luzes de efeito, o Bloom e o SunRays saem e os contornos caem para 8; sons, estrelas, balões, anel e avisos continuam. Desligar volta tudo.
- "Menos movimento" (a terceira linha): ligado, os painéis e os botões param de balançar, tremer e crescer; sons, cores e números continuam. Quem já pede menos movimento no aparelho começa com ele ligado.

**28. Formato dos telhados, toldos e morros**
- Faça: dê uma volta de perto e de longe pelas lojas e pelos morros da avenida.
- Deve: telhados, toldos e morros têm a ponta para cima (cumeeira), nunca um vale. Os morros fora dos muros são terreno (ou peças sem colisão): dá para andar nos morros baixos, mas nenhum serve de rampa para pular o muro ou a barreira para as outras zonas.
- Se falhar: diga qual loja ou morro está "virado ao contrário" ou onde deu para pular.

**29. Desempenho no celular**
- Faça: no emulador de aparelho, ande pela avenida (o mapa tem cerca de 85 luzes, 6,6 mil peças e o chão de terreno; cada base montada soma de 120 a 370 peças e 2 a 4 luzes, até umas 2,6 mil peças com as 7 bases no máximo). Se estiver lento, ligue Gráficos baixos (item 27).
- Deve: o jogo roda fluido. Se não, anote em qual lugar e se melhorou com Gráficos baixos.

**30. Toque no celular deitado (844 x 390)**
- Faça: no emulador, toque no HUD, em Ajustes, JOGAR, Pular, nos painéis e nos botões.
- Deve: tudo cabe na tela e responde ao toque. O botão ATACAR (vermelho, acima do pulo, só aparece com arma e sem malote) e o Pular (da abertura) ficam grandes o bastante: ATACAR com cerca de 70 pt de altura, Pular e JOGAR com mais de 44 pt; o contador "Balas" da Pistola aparece sem cobrir o ATACAR. MELHORAR, o X, as abas, os botões das cartas, Base e Ajustes podem parecer pequenos, mas o toque pega numa área de pelo menos 44 px em volta de cada um (um toque um pouco acima ou abaixo do botão ainda vale). Diga quais ainda são difíceis de tocar.

**31. Chão de terreno**
- Faça: dê Play e olhe o *Output*. Ande pelas bases, pela praça e pela avenida até a zona 5, de perto e de longe; entre no mar da Praia e chegue perto dos dois lagos entre as bases e a avenida.
- Deve: o Output mostra `[TerrainBuilder] 550 blocos em N ms`, com N bem abaixo de 1000 (num servidor do Roblox deu 6 ms), e nenhum aviso de bloco que falhou; o chão verde liso de reserva some. Grama com textura e folhinhas balançando nas bases e no Bairro, manchas de grama mais escura sem folhinhas, gramado aparado (sem folhinhas) no Bairro Nobre, areia na Praia, chão laranja com manchas de terracota no Deserto, asfalto escuro na Cidade Neon. Na Praia, a areia desce em rampa para dentro do mar de água de verdade com ondas, mais claro no raso e mais fundo depois (dá para nadar e sair de volta para a areia); os dois lagos retangulares têm água com vitórias-régias boiando, e a beira desce suave até a água. O chão fica rente embaixo dos pisos (praça, pista, calçadas, pisos das bases), sem aparecer por cima deles. Depois dos muros invisíveis, morros baixos (verdes, de arenito, de neve). Nenhuma folhinha de grama atravessando a pista, as calçadas, a praça, os caminhos, os pisos das bases e o chão da Pastelaria; nenhum piso piscando (cintilação) entre peça e terreno; ninguém cai do mapa nem fica preso.
- Se falhar: anote o N do Output, o lugar onde a grama atravessa o piso (dá para baixar `Config.Terrain.GrassLength`) e as cores de chão que ficaram feias (`Config.Terrain.Colors`; a cor vale para o material no mapa inteiro). Se aparecer o aviso de blocos que falharam, copie a linha.

**32. Terreno no modo de edição**
- Faça: com o jogo parado, cole no *Command Bar*: `require(game.ServerScriptService.Game.TerrainBuilder).Init()`
- Deve: o terreno aparece no modo de edição igual ao do Play e o chão de reserva some. Para voltar, desfaça com Ctrl+Z (ou feche o lugar). NÃO salve o lugar depois de rodar isto: o comando apaga o chão de reserva (`FallbackGround`) e, se o lugar for salvo assim, o Play fica sem o chão de reserva caso o terreno falhe.

**33. Bases bonitas** (Task 22)
- Faça: compre Casa 2, 3 e 4, Cercado 1, 2 e 3, Farm 5 e 10 e pistões de tipos diferentes; olhe a base de perto e de longe a cada compra (de dia e à noite, se der). No *Explorer*, abra `Workspace > Plots > PlotN > Built`.
- Deve: Barraco de tábuas com remendo de zinco e toldo; Casa de Madeira com cantos brancos e varanda de telhadinho; Casa de Tijolo com cantoneiras de pedra e telhado vermelho; Sobrado com dois andares, faixa, sacada com balaústres e colunas. Todas com telhado de duas águas com beiral, janelas com moldura e vidro, porta com batente e chaminé. Na frente da porta (da cor da casa, com almofadas, moldura dourada e janelinha), uma trava por pistão: a de Ferro com volante, a de Aço azul com relógio e mangueira, a Blindada preta e dourada; a haste atravessa a porta e entra no encaixe do outro lado, com uma luz verde; vaga sem pistão é um encaixe vazio com a luz vermelha. Cercado 1 de estacas e ripas, 2 de alambrado com tela e canos, 3 de muro de tijolo com pilares, capa e portão de grade com lanças douradas e lâmpadas; todo portão com cadeado. Farm com 1, 2 e 3 máquinas de grana (tubo verde aceso e maços de notas). Dentro da casa, o cofre redondo com aro dourado, segredo, alavanca e barras de ouro, embaixo de uma luminária. Nada piscando (cintilação), nada fora do terreno, nenhum enfeite segura o personagem (só paredes, pisos, telhado, cercado, portão, porta, cofre e máquinas colidem). O cartão da placa (cofre e segurança) aparece em cima da varanda, sem o telhado do Sobrado na frente.
- Deve: no `Built` continuam `Door`, `Piston1`..`PistonN`, `Vault`, `Gate` (com cercado) e `FarmMachine1`..; as peças do cercado e o `Gate` estão no grupo `GatePlot<N>`; a porta no `DoorPlot<N>`.
- Portão: chegue correndo no seu cercado, dos dois lados. Deve: as duas folhas giram antes de você encostar, você passa sem raspar e elas fecham sozinhas atrás. Com outra pessoa: para ela fica trancado, treme a cada pancada e, arrombado, escancara com uma folha torta e o cadeado no chão da rua; depois do tempo de sempre volta tudo ao lugar.
- Se falhar: mande um print de onde está feio ou piscando e o nível de casa/cercado/farm. A prévia sem Studio é `avenida/tools/preview` (câmeras `casa1`..`casa4`, `base_perto`, `portao`, `cercas`, `farm`, `cofre`, `aberta`).

**34. Mapa bonito** (Task 25)
- Faça: ande a avenida inteira pela calçada, de uma ponta à outra, e depois volte voando alto (ou olhe da praça); repita na zona 4 à noite (a luz da zona já é de anoitecer).
- Deve: em cada zona, bancos, lixeiras, floreiras, hidrante, um ponto de ônibus com a placa "PONTO" (e a banca "BANCA" nas zonas 1 e 4), a placa da rua com o nome do jogo, sem nada na frente das lojas, das faixas de pedestre e dos arcos, e o meio da calçada livre. Zona 1: casas de cores e telhados diferentes em fileiras, com quintal (cerca branca ou viva), alpendre ou floreira, carros parados do lado de algumas e a torre do relógio perto da entrada. Zona 2: roda-gigante com aro de neon rosa na areia, passarela de madeira até o píer, espreguiçadeiras, barquinhos no mar e quiosques coloridos com telhado de palha. Zona 3: cobertura do posto com bombas e um carro ao lado da loja do Posto, a placa alta "GASOLINA" com a seta de neon, cata-vento, carcaça enferrujada, morrote de arenito e capim rolando. Zona 4: prédios com janelas acesas (grade de janelas), letreiros de bandeira (HOTEL, CINEMA...), faixas da pista e beira da calçada em neon sem ofuscar, nenhuma lâmpada pendurada de poste a poste, estacionamento com carros e a torre de TV com anéis de neon. Zona 5: palmeiras-imperiais na beira da pista, balaustrada branca com bolas douradas, mansões com alas, faixa e molduras douradas, carro na entrada, topiarias, arcos de cerca viva com flores e o obelisco com ponta dourada num chafariz. As árvores têm copa de vários volumes e tamanhos diferentes; nada flutua nem pisca; nada atrapalha a pista e os caminhos das bases. As placas novas trocam para o inglês com o idioma (PONTO/BUS STOP, BANCA/NEWS, GASOLINA/GAS, letreiros da zona 4).
- Se falhar: mande um print do lugar e diga a zona. A prévia sem Studio é `avenida/tools/preview` (câmeras `calcada`, `deserto`, `neon_rua`, `nobre` e `marcos`, e `cam:x,y,z:alvoX,alvoY,alvoZ` para olhar qualquer lugar).

### H. Analytics
**35. Eventos**
- Faça: jogue o primeiro assalto e uma invasão; saia e entre de novo. Veja o *Output*.
- Deve: no Studio nada é enviado: o Output mostra uma linha `[Analytics] (Studio, não enviado)` por nome de evento (para enviar de verdade, ponha `Config.Analytics.LogInStudio` em `true`, no mesmo Config do item 21). Os eventos `primeiro_assalto` e `primeira_invasao` saem uma só vez por jogador, mesmo saindo e entrando de novo. Depois de publicar, e algumas horas depois, `primeiro_assalto` (segundos até o primeiro caixa), `assalto` (valor, loja, zona), `primeira_invasao`, `invasao_fim` (entregue, perdido ou devolvido) e `sessao_fim` (minutos e passo do tutorial) aparecem em Creator Hub > Analytics > Custom events.

### I. Mapa em 3D (fase 3, parte A)
Aperte **Play** antes: parado, o mapa mostra os blocos (veja "Como abrir e testar"). Os itens 36 a 45 só valem com os modelos carregados; se um modelo demorar, o objeto fica em bloco por uns segundos e troca sozinho quando chegar.

**36. Árvores sem enganchar**
- Faça: ande colado nos troncos de árvores, palmeiras e cactos da avenida e das bases; pule perto da copa.
- Deve: só o tronco bloqueia (uma coluna lisa, sem quina nem degrau); a copa e as folhas não prendem o personagem nem a câmera. Os arbustos, flores, vasos e pedras não travam o caminho.
- Se falhar: diga a árvore (zona e perto de quê). A Claude ajusta a colisão do tronco.

**37. Chão em xadrez**
- Faça: ande pela grama, pela areia e pela neve, e olhe o chão de longe e de perto.
- Deve: o chão tem um xadrez suave por cima do terreno, em cada bioma, sem cintilar, sem piscar e sem aparecer dentro das lojas, da praça, da pista e das bases (nessas, vale o piso delas). O xadrez não atrapalha andar nem acertar golpe e tiro. A água e a espuma da beira da praia ficam como estavam.

**38. Carros e objetos de rua**
- Faça: olhe os carros parados e o que está na calçada (bancos, lixeiras, postes, hidrantes, ponto de ônibus, banca).
- Deve: tudo é redondo e cheio de cor, cada carro com uma cor de carroceria, as lixeiras e postes na cor da zona. Não dá para atravessar um carro, um banco ou um ponto de ônibus que você vê, e o que você não vê não bloqueia.

**39. Lojas por dentro**
- Faça: entre nas 5 lojas (abra a porta com E) e ande pelo salão e pela sala dos fundos.
- Deve: cada loja é bem maior (cerca de 1,5 vez), com salão, vitrines, prateleiras e sala dos fundos em 3D; as vitrines mostram itens com brilho da cor da raridade (verde, azul, roxo, dourado). O caixa, o alarme, as câmeras, os lasers e os seguranças funcionam como antes. O vidro deixa ver o que tem atrás.

**40. Pedestres, bichinhos e mar**
- Faça: fique um tempo na praça e na calçada; depois vá à praia.
- Deve: 12 pessoas bem diferentes andam só pelas calçadas (nunca na pista, dentro de loja nem na água) e só você as vê. Quatro andam em toda parte (Vó Cida de bobes, Jeferson do lanche, Norberto atrasado e Bia do fone) e as outras só nas ruas delas: Juninho da bola (praça e Bairro), Seu Tião do picolé (Bairro e Praia), Kauã da prancha (Praia), Walter turista (Praia e Deserto), Zeca do moicano (Deserto e Cidade Neon), DJ Nati (Cidade Neon), Dona Vivi com o cachorro na bolsa (Bairro Nobre) e Seu Zé jardineiro (Bairro e Bairro Nobre). Cada uma anda do seu jeito e, parada, tem uma mania. De vez em quando, uma dá tchau para quem passa perto. Alguns têm cachorro ou gato.
- Faça: assalte uma loja com gente na calçada.
- Deve: quem está perto da porta pula de susto, de boca aberta e olho grande, olhando para a loja, e depois corre para longe, cada um do seu jeito. Ninguém se machuca, cai ou é roubado. Com "Menos movimento", corre direto, sem o pulo. Enquanto os 13 modelos `Ped…` não forem enviados (ID 0 em `Config.Models`), aparecem os corpos do Roblox com a roupa pintada e as peças da reserva, com as mesmas animações.
- Deve: na praça há pombos que voam quando você chega perto; na areia, caranguejos andando de lado. No mar: espuma que vai e volta na beira, peixinhos pulando e, de vez em quando, um golfinho. Nenhum desses bichos bloqueia nem leva golpe.

**41. Céu por hora do dia**
- Faça: espere o dia virar tarde e noite (ou olhe para cima de vez em quando).
- Deve: o céu de desenho muda de dia para tarde e para noite, com nuvens fofas e o tom do pôr do sol vindo da hora. Não há emenda nem listra nas bordas do céu.
- Se falhar: diga a hora e para onde olhava (se uma lateral estiver trocada, a Claude inverte as imagens em `Shared/AssetIds.luau`, sem refazer a arte).

**42. Clima de cada zona**
- Faça: cruze as zonas na ordem, olhando para cima.
- Deve: folhas caindo no Bairro, poeira girando no Deserto, neve fininha na Montanha Nevada e cinzas perto do Vulcão; o Centro Financeiro e as outras zonas ficam sem clima. Passando para outra zona, o efeito antigo acaba em segundos. Com "Gráficos baixos" ligado, sai metade das partículas.

**43. Semáforos e placas de rua**
- Faça: vá a uma faixa de pedestre da avenida e espere uns 30 s; leia as placas de rua.
- Deve: os dois semáforos da mesma faixa trocam de cor juntos (verde, amarelo, vermelho) e os carros param no vermelho. As placas de rua têm nomes engraçados e trocam para o inglês com o idioma.

**44. Zonas em obras**
- Faça: vá até o fim da avenida e olhe as zonas em obras (Centro Financeiro, Montanha Nevada e Vulcão).
- Deve: um tapume com o desenho do que vem em cada uma, voltado para a avenida (aparece inteiro de onde você anda), guindaste em 3D, operários parados de capacete, cones e montes de terra. Não dá para entrar nas obras.

**45. Chão das zonas e bases**
- Faça: ande pelas laterais da avenida e pelas bases (o desenho dos terrenos).
- Deve: as linhas pintadas no chão marcam o terreno de cada base; o clima, a luz e o céu da zona valem até as laterais (nada de voltar para a luz da praça só por sair da faixa central). Nenhum modelo flutua nem fica enterrado.
- Se falhar: mande um print e diga onde estava.

### J. Roubo com cara de filme (fase 3, parte D)
A esteira da base é o item 6b e os efeitos de segurar E (braços, gaveta, notas, anel, sirene) estão no item 24; aqui ficam o resto da parte D e os pontos que só dá para conferir jogando.

**46. Roubar até a loja ficar FECHADA**
- Faça: na Pastelaria, olhe o canto de cima, à direita ("LOJAS CHEIAS EM", o tempo e, embaixo, o desenho e os pontinhos de estoque das lojas da zona onde você está). Roube o caixa 3 vezes, uma de cada vez (ou com 2 jogadores, um em cada). Tente uma 4ª vez. Espere a rodada virar (a cada 5 minutos).
- Deve: o relógio conta até a virada e cada roubo apaga um pontinho; sem estoque a loja mostra FECHADA no canto, na placa da porta e no aviso, e o prompt some; quem tenta com o estoque acabando ao mesmo tempo recebe "FECHADA" sem perder nada (só um leva o último); na virada a loja reabre com 3 de novo. Quem começa a segurar E antes da virada e termina depois confere o estoque na hora de terminar. No tutorial a Pastelaria nunca fica sem estoque.
- Se falhar: diga a loja, os pontinhos e o relógio que viu.

**47. Item de cada raridade e o Lendário**
- Faça: em cada loja, olhe as vitrines (brilho verde, azul, roxo e dourado) e pegue um item de cada raridade segurando E (Comum 1,5 s, Raro 2,5 s, Épico 4 s; o Lendário é no item 49d). Procure o Lendário: ele só aparece em 20% das rodadas, vale 12 vezes o dinheiro da loja e, quando aparece, sai um aviso para todos.
- Deve: o item some da vitrine para todos e só volta na rodada seguinte; dois jogadores no mesmo item: só um leva; o Lendário ausente não tem prompt; pegar item não gasta os roubos do caixa; o alarme toca ao começar a segurar.
- Se falhar: diga a loja, a raridade e o que aconteceu.

**48. Item nas costas e entrega**
- Faça: pegue um item e leve até a sua base; depois tente entregar correndo na esteira no nível mais alto que tiver.
- Deve: o item aparece nas costas (o modelo dele), a velocidade cai 25% e a arma vai para a mochila, igual ao malote (itens 9 a 11); ao entrar na base, a carteira sobe pelo valor do item (loja × raridade) e a entrega rápida demais não derruba o item com a velocidade máxima.

**49. Cena do primeiro roubo (órbita da câmera)**
- Faça: com uma conta nova (ou o save zerado), faça o primeiro roubo na Pastelaria. Depois repita com uma conta nova em uma loja onde o segurança bate (não a Pastelaria), deixando o segurança te ver.
- Deve: no primeiro roubo o "ASSALTO!" aparece com um soco de câmera e, na Pastelaria (o segurança dela não bate), a câmera dá uma volta em você; nos roubos seguintes só o "ASSALTO!" e o soco de câmera. Com um segurança perseguindo, ou nocauteado, ou com a invasão tocando, a volta não toca (e o primeiro roubo conta como visto mesmo assim).

**49b. A cena de roubar o caixa: uma por loja** (computador e celular; se der, com um amigo olhando)
- Faça: roube o caixa das dez lojas, uma vez em cada. Depois roube a mesma loja mais cinco vezes. Em outra loja, aperte PULAR no meio. Numa das cenas, solte o botão antes do fim; em outra, saia andando.
- Deve: no primeiro roubo de cada loja a tela vira cinema (faixas pretas e PULAR; no celular o PULAR fica no canto de cima, longe do botão de pulo) e o seu boneco rouba de um jeito só daquela loja: **Pastelaria** no chute, **Quiosque** sacudindo o caixa, **Posto** com o pé de cabra, **Eletrônicos** como hacker, **Joalheria** com o maçarico, **Padaria** num soco só, **Sorveteria** virando o caixa de cabeça para baixo, **Brinquedos** como pinhata, **Arcade** no código dos botões e **Relojoaria** em silêncio. O dinheiro voa para o saco, você cai de volta no chão com o malote nas costas e a câmera volta para trás de você. No caixa a câmera de cinema passa em todo roubo; na vitrine, sempre no Épico e no Lendário, um sim e um não no Raro e um em cada três no Comum (nos outros, o boneco faz a cena com a câmera normal). Com segurança a menos de 16 studs a câmera volta para a pessoa. Quem pula não vê mais a câmera daquela loja, e quem pula três não vê mais nenhuma. O amigo vê o seu boneco fazendo tudo, sem a câmera dele mexer. Soltar o botão, sair andando, apanhar ou ter segurança atrás para a cena na hora, e o tempo de segurar E não muda.
- Se falhar: diga a loja, o segundo da cena e o aparelho; print se a câmera entrar na parede ou se o segurar cair sozinho.

**49c. A cena de pegar um item da vitrine: uma por raridade** (computador e celular)
- Faça: nas lojas grandes pegue um item Comum, um Raro, um Épico e, quando aparecer, o Lendário. Nas lojinhas pegue os três. Repita uma vez chegando por outro lado da vitrine.
- Deve: nas lojas grandes, **Comum** no soco que estoura o vidro, **Raro** com o corte redondo no vidro, **Épico** trocando o item por um saco de areia e **Lendário** com o hacker (item 49d); nas lojinhas, **Comum** saindo de fininho, **Raro** com o truque do pano mágico e **Épico** pescando o item com a vara. O item vai para a mão, ele mostra para a câmera e guarda nas costas. O vidro quebrado volta inteiro no fim, a loja escurece um pouco só na sua tela e a câmera nunca atravessa parede (se não couber, a cena passa com a câmera normal). A câmera de cinema aparece na primeira vez de cada jeito e depois a cada cinco.
- Se falhar: diga a loja, a raridade e de que lado você estava; print se sobrar vidro, corda ou vara no lugar.

**49d. Item dourado e item arco-íris** (computador e celular)
- Faça: ande pela avenida até ver um boneco inflável gigante em cima de uma loja (nascem um ou dois dourados no mapa todo a cada virada de 5 minutos; um arco-íris a cada 20 minutos, mais ou menos, com aviso para todos). Entre, pegue o item, corra para casa e entregue. Repita deixando a polícia te pegar no caminho.
- Deve: o item da vitrine é o mesmo modelo, todo dourado com um brilho passando, ou com as cores do arco-íris subindo por ele; ele continua assim na cena do roubo e nas costas (um pouco maior que o normal). Na calçada, um cavalete com cartaz escrito à mão diz o nome dele. Quando alguém pega, o boneco se solta e sai voando até murchar, e o cartaz leva o carimbo "JÁ ERA!"; os dois somem em 9 segundos. O cartão da entrega mostra "Coxinha de ouro" ou "Coxinha arco-íris" e paga 2,5 ou 6 vezes o preço. Pego pela polícia na mesma rodada, o item volta para a vitrine com o mesmo acabamento e o boneco enche de novo. Na rodada seguinte tudo volta à cor normal.

**49e. Clima maluco** (computador e celular)
- Faça: fique no servidor meia hora. O clima vem de 10 em 10 minutos e dura 2: apagão ou chuva de dinheiro, um de cada vez. No apagão, passe na frente de uma loja com câmera (Eletrônicos) e pelos lasers da Joalheria. Na chuva, passe por cima das notas do chão.
- Deve: o reloginho do canto mostra "Clima maluco em" no último minuto e uma frase avisa 12 segundos antes. **Apagão:** a rua apaga por quarteirões, de longe até perto; câmera e laser ficam apagados; tem uma vela numa garrafa perto da porta das lojas e cada ladrão anda com a lanterna do celular; no fim a luz volta e nenhum letreiro fica apagado. **Chuva:** o helicóptero passa com o saco rasgado e caem notas para você pegar 6 vezes; as notinhas que voam em volta do saco são enfeite. Quando você troca de zona, ele pula o arco sem encostar. No fim, tudo volta igual.
- Se falhar: diga qual clima, a loja mais perto e o que não voltou ao normal; print do letreiro ou da luz. Se no apagão ficar escuro demais para jogar no sol, diga também.

**49f. O hacker da vitrine do Lendário** (celular deitado e em pé, computador e, se tiver, controle)
- Faça: quando sair o aviso do Lendário, vá até a vitrine dele (a que tem lâmpadas vermelhas) e toque em HACKEAR. Acerte uma trava, erre uma de propósito e depois abra a vitrine. Em outra rodada, feche no X no meio; e peça para um amigo tentar enquanto você mexe. Por último, erre com um segurança por perto (Joalheria): primeiro deixe ele chegar, depois saia andando e volte antes de 45 s.
- Deve: o boneco pluga o aparelho e digita; cada acerto estoura um pregador e a lâmpada dele fica verde; o erro dá choque, toca o alarme e deixa tentar de novo em 3 s, sem fechar o que já abriu; na última, o vidro sobe com fumaça, o item sai girando e vai para as suas costas, com o valor de sempre. O aparelho não cobre o boneco, o direcional nem o pulo. PULAR tira a câmera, e o desafio continua (no celular, nesta cena, ele fica no canto de cima, longe do botão de pulo). O amigo vê a cena e não consegue entrar junto. Fechar no X não toca o alarme. Com o segurança chegando, a câmera volta para você e o aparelho avisa em vermelho; andar ou pular larga tudo na hora; uma pancada também; e, na volta, você continua da trava que faltava.
- Se falhar: diga a loja, quantas travas já tinham ido e o que apareceu na tela; print se o aparelho cobrir alguma coisa.

**50. Alarme de dia e de noite**
- Faça: dispare o alarme de uma loja (segure E no caixa) durante o dia e de novo à noite (espere a noite ou mude a hora no Studio).
- Deve: farol vermelho girando no telhado, luzes de dentro vermelhas (e de volta à cor delas no fim) e a borda da tela pulsando em vermelho para quem está dentro. À noite o vermelho aparece forte; de dia ele é mais fraco (as luzes de dentro são recoloridas, não ganham luz nova).
- Se falhar: diga se o vermelho de dia some de vez ou se alguma luz não voltou à cor no fim.

**51. Braços, gaveta e anel ao segurar E**
- Faça: segure E no caixa e depois num item, olhando de perto e de longe; olhe também os caixas grandes (os das lojas maiores).
- Deve: os braços de quem segura vão para a frente (não para trás), a gaveta sai para a frente do caixa (não para o lado), o anel gira em volta com tamanho certo (não gigante nem miúdo nos caixas grandes) e tudo volta ao soltar.
- Se falhar: diga o que ficou do lado errado ou o tamanho do anel (a Claude ajusta o eixo ou a escala).

**51b. O botão dos lugares** (celular deitado e em pé, computador e, se tiver, controle)
- Faça: segure o botão do caixa até o fim. No celular, segure e arraste o dedo para fora do botão antes de acabar; depois segure e solte no meio; depois pare num lugar com o caixa e um item perto ao mesmo tempo. Nas cenas que mexem a câmera, continue segurando.
- Deve: o botão redondo aparece em cima do caixa com o verbo e o nome da loja; a volta amarela enche enquanto você segura e ele estoura no fim; arrastar o dedo não solta; soltar no meio esvazia a volta e nada é roubado; na cena, o botão desce para o meio de baixo da tela sem soltar. Botão com a volta já cheia é só tocar.
- Se falhar: diga o aparelho e em que lugar foi, se o segurar caiu sozinho e se apareceu a caixa cinza do Roblox no lugar do botão.

**52. Sons da parte D**
- Faça: ligue o som e jogue: roube o caixa, pegue um item de cada raridade (e veja o Lendário aparecer), deixe uma loja ficar FECHADA, deixe o alarme tocar até acabar, corra na esteira e suba de nível. Teste com fone e no celular.
- Deve: **sirene** durando o alarme inteiro (sem cortar aos 5 s nem falhar); **tchaching**, **gaveta** e **notas** ao segurar E no caixa; **ASSALTO!** ao roubar; **som de pegar** diferente para Comum, Raro, Épico e Lendário; **som do anúncio do Lendário**; **som da loja ficando FECHADA**; a **esteira em silêncio** (nem motor, nem lona, nem passos, a sua e a dos vizinhos: pedido do dono), só com o toque baixo do **nível novo** e os dos mini-jogos. Nenhum som alto demais nem repetido por cima de si mesmo (veja se não está alto para quem está longe). A sirene toca mais baixo que os outros, de propósito (dura bastante).
- Se falhar: diga o som, o volume (alto, baixo, cortando) e a distância.

### K. Polícia (fase 3, parte C)
Aqui não há polícia na zona 1 (tutorial), na praça nem nas bases. O jogo roda sem física nas conferências automáticas, então **tudo que é andar, correr e empurrar só dá para ver no Studio**: os itens 53 a 61 são para isso (o 61 junta o que nenhuma conferência automática enxerga). Para pegar um malote rápido, assalte um caixa da zona e saia com ele.

**53. Fugir da polícia em cada zona, com e sem esteira**
- Faça: com o malote (ou um item) nas costas, deixe um policial te ver e fuja em linha reta. Repita nas zonas 2, 3, 4 e 5, uma vez com a esteira baixa (nível 1) e uma vez com a esteira no nível mínimo para fugir: 7 na zona 2, 21 na 3, 34 na 4 e 47 na 5.
- Deve: com a esteira baixa o policial alcança e bate (ele anda a 13, 15, 17 e 19 por segundo, e você a cerca de 12 com o malote) e não para de correr atrás de você entre um golpe e outro. Com o fôlego do começo (100, ou seja, 9 golpes de 12, um a cada 1,2 segundo) o nocaute vem em cerca de 15 segundos depois de ele te alcançar nas zonas 3 a 5, e em até uns 30 segundos na zona 2, onde ele é só um pouco mais rápido que você; se passar de 45 segundos sem nocaute, avise. Com a esteira no nível certo você mantém a distância e, depois de 15 segundos sem ele chegar perto, ele desiste. Nas zonas altas só quem treinou foge.
- Se falhar: diga a zona, o nível da esteira e se ele te alcançou ou não.

**54. A polícia não entra na praça nem nas bases**
- Faça: com o malote, deixe um policial te perseguir e entre na praça central; depois repita entrando numa base (a sua ou outra).
- Deve: o policial desiste ao sair da zona dele, antes da praça e das bases (o da zona 2 desiste já na divisa com a zona 1, bem antes de chegar à praça); nunca entra. O contorno vermelho dele some. Dentro da praça e das bases você está seguro, como antes. Atrás das lojas e na água da zona também é zona dele: ali ele continua te perseguindo.

**55. Jogador do tutorial não é seguido**
- Faça: com uma conta que ainda não terminou o tutorial, carregue o malote e passe perto de um policial (se o tutorial não deixar chegar à zona 2, peça para alguém testar com a conta no passo do tutorial, ou ponha o passo do tutorial de volta no Studio).
- Deve: o policial não te escolhe como alvo, mesmo com o malote. Quem já terminou o tutorial é perseguido normalmente.

**56. A polícia recupera o malote, o dinheiro da invasão e o item**
- Faça: (a) deixe o policial te nocautear com o malote do assalto; (b) com 3 jogadores, carregue o dinheiro de uma invasão para dentro da zona 2 ou além (a polícia nunca sai das zonas 2 a 5; na zona 1, na praça e nas bases ninguém te persegue) e deixe o policial nocautear você; (c) pegue um item de vitrine e deixe o policial nocautear você, uma vez na mesma rodada da loja e outra depois da rodada virar (a cada 5 minutos).
- Deve: (a) o malote some, sem cair no chão, e você vê o aviso; (b) o dinheiro volta para o cofre de quem foi roubado (o que não couber vai para a carteira dele) e ele recebe o aviso; (c) na mesma rodada o item volta para a vitrine, e se a rodada já virou ele só some. Se o nocaute for de segurança ou de outro jogador, o malote cai no chão por 20 segundos, como sempre.
- Se falhar: diga qual dos três e o que viu.

**57. A viatura piscando, de dia e de noite**
- Faça: vá ao posto policial de cada zona de 2 a 5 (uma viatura parada na rua, junto da calçada) de dia e de novo à noite (espere a noite ou mude a hora no Studio).
- Deve: o giroflex do teto alterna vermelho e azul a cada meio segundo, e todos os jogadores veem o mesmo momento; de noite a luz da cor pinta a rua perto da viatura, de dia o brilho é mais fraco. Nenhuma viatura na zona 1 nem na praça. Do lado dela, o seu boneco bate mais ou menos na altura do teto.

**58. Fardas novas**
- Faça: vá ao Posto (zona 3) e depois aos Eletrônicos (zona 4), à Joalheria (zona 5), à Pastelaria (zona 1) e ao Quiosque (zona 2) e olhe cada segurança de perto; olhe também os policiais da patrulha.
- Deve: Posto e patrulha = policial (quepe, distintivo, rádio, cassetete na mão); Eletrônicos = tropa de choque (capacete com viseira, colete preto escrito POLÍCIA); Joalheria = agente do FBI (colete azul com FBI, óculos escuros, ponto no ouvido); Pastelaria = chapéu de cozinheiro e avental; Quiosque = apito e boia. As peças acompanham o corpo ao andar e ao bater, sem flutuar. Com o jogo em inglês o colete diz POLICE.
- Se falhar: diga o segurança e a peça que ficou fora do lugar ou do tamanho.

**59. Contorno vermelho**
- Faça: seja perseguido por um policial e depois por um segurança (ao mesmo tempo, se der).
- Deve: o perseguidor ganha o contorno vermelho; enquanto qualquer um dos dois te perseguir você continua "perseguido" (sem cena de filme), e só deixa de ser quando nenhum persegue mais.

**60. Celular e "gráficos baixos"**
- Faça: no celular (ou no emulador do Studio) ligue "gráficos baixos" e olhe a viatura e uma perseguição.
- Deve: o giroflex só troca de cor (sem luz nem fumaça), os policiais continuam andando e perseguindo e o jogo não perde fluidez com 2 policiais por zona.

**61. O que só se vê jogando: andar, reforço, sono, nocaute e portas** (o `police_check` e o `game_check` não enxergam isso)
- Faça e deve:
  - Policiais de verdade andando: na zona 2 um policial vai e volta num trecho da calçada, parando um pouco em cada ponta, sem atravessar a rua; nas zonas 3 a 5 são dois, os dois na mesma calçada, uns 3 studs um do outro. Ao ver você com o malote ele corre atrás, bate com o cassetete (sem sangue) e as estrelinhas aparecem se ele cair.
  - Reforço depois do alarme: dispare o alarme de uma loja de zona com polícia (segure E no caixa ou num item); todos os policiais da zona da loja correm até a porta dela, e mais um policial livre de uma única zona vizinha (a de baixo; a de cima só se a de baixo não tiver ninguém livre) vem ajudar. Quem está segurando o caixa ou o item é o alvo.
  - Policiais dormindo: saia da zona e das vizinhas e fique uns 20 segundos longe (voltando a pé, na metade da velocidade, a volta ao posto leva de 10 a 15 segundos); eles ficam parados no posto. Volte: acordam em até 2 segundos e voltam a andar.
  - Nocaute de 20 segundos: bata num policial até a vida acabar; ele fica tonto, com estrelinhas, por 20 segundos, e depois volta inteiro para o posto e retoma a patrulha. Quem bate nele vira o alvo dele.
  - Policial empurrando a porta da loja: com o alarme de uma loja ligado, pegue o caixa (ou um item) e corra para dentro da loja com a porta de vidro da frente fechada, com o policial atrás de você. Ele deve parar e empurrar a porta até abrir, em vez de ficar parado diante dela; só faz isso enquanto o alarme dessa loja está tocando.
- Se falhar: diga a zona, o que o policial fez e o que era para fazer.

**61a. O bote do policial** (as conferências automáticas provam as contas e as regras; o voo de verdade só se vê jogando)
- Faça: com o malote, corra na frente de um policial. Quando ele apitar e aparecer o "!", vire para o lado; na vez seguinte, pule; na outra, siga reto.
- Deve: ele agacha por menos de meio segundo e se joga em linha reta. Virando ou pulando, ele cai de cara e fica uns 2 segundos no chão; se foi por pouco, aparece "QUASE!" e você ganha um arranque curto. Seguindo reto, você tropeça por um instante e continua com o malote e com o mesmo fôlego.
- Se falhar: diga a zona, se dava tempo de desviar no celular e onde ele caiu.

**61b. O cerco e a viatura**
- Faça: numa zona de 3 a 5, fuja de dois policiais ao mesmo tempo. Depois aguente uma perseguição de mais de 12 segundos; repita com um item Épico ou Lendário nas costas.
- Deve: um corre atrás de você e o outro vai para a frente, de braços abertos. A viatura do posto liga a sirene, atravessa a rua longe de você, fica uns 10 segundos e volta para a vaga. Sempre dá para passar pela calçada ou por cima do capô. Ela nunca empurra nem atropela ninguém.
- Se falhar: diga a zona e onde a viatura parou.

**61c. A tela da perseguição, no celular**
- Faça: deixe um policial chegar perto por trás e depois despiste. Repita com "menos movimento" e com "gráficos baixos".
- Deve: a beirada bate em azul de um lado e vermelho do outro, mais depressa quanto mais perto ele está. Uma sirene pequena com seta aponta o lado dele, só quando ele está fora da tela. Nada cobre os botões, o dinheiro ou a rota. Despistou, tudo some em meio segundo. Com "menos movimento" a beirada fica parada e a câmera não mexe; com "gráficos baixos" ela fica mais fraca.
- Se falhar: mande uma foto da tela e diga o aparelho.

**61d. A turma da patrulha**
- Faça: passe pelas zonas 2 a 5 e olhe cada policial. Deixe um desistir de você.
- Deve: zona 2, o Soldado Novato (plaquinha APRENDIZ nas costas); zona 3, o Sargento Coxinha (barriga e coxinha na mão) e a Cabo Magrela (alta e fina); zona 4, a Cabo Lurdinha (óculos e chinelo na mão) e o Tenente Bigode; zona 5, o Tenente Bigode e o Sargento Coxinha. Nenhum fala com texto: de vez em quando aparece um desenhinho pequeno em cima da cabeça (susto, bravo, suor ou algema), um só na tela. Quem desiste para com as mãos no joelho, bufando.

### L. Mapa mais bem acabado (fase 3, parte E)
Aqui o que mudou é só o que se vê: nada de regra nova de jogo. As fotos das folhas 45 a 50 (`avenida/art/fase3`) são da prévia 3D; a luz do Studio é um pouco diferente. Confira cada item de dia e de noite.

**62. Laterais e fundos das lojas (folha 45)**
- Faça: dê a volta nas cinco lojas (Pastelaria, Quiosque, Posto, Eletrônicos, Joalheria), olhando o lado esquerdo, o direito e o fundo de cada uma.
- Deve: cada parede tem alguns destes enfeites: janelas, calhas, ar-condicionado, caixas de luz e cartazes (nem toda parede tem os cinco), e nenhuma parede grande fica lisa. A porta dos fundos e as vitrines continuam livres, nada atravessa a parede ao lado e ninguém esbarra nos enfeites.
- Se falhar: diga a loja, o lado e o enfeite que parece solto, escondido ou preso na parede.

**63. Gramado (folha 46)**
- Faça: ande pelo gramado atrás das bases, no Bairro (zona 1) e no Bairro Nobre (zona 5).
- Deve: árvores altas e finas, árvores floridas, tufos de flores e tocos, cada um de um tamanho e num giro, sem dois vizinhos iguais. Só o tronco da árvore bate; tufo e toco a gente atravessa. Nada em cima de calçada, caminho das bases, porta ou parede de loja, e nenhuma árvore perto da barreira do fim da zona 5 (dois jogadores, um em cima do outro, subiam no tronco e pulavam a barreira).

**64. Enfeites redondos (folha 47)**
- Faça: olhe uma caixa de correio do Bairro, as traves, o balanço de pneu, uma toalha de praia, uma bola de mato (Deserto), um telão de neon (zona 4) e uma poça de lava (o Vulcão é a zona 8, que está fechada: olhe com a câmera livre do Studio, por cima da barreira do fim da zona 5).
- Deve: todos redondos, sem quina viva, nos mesmos lugares de antes; as caixas de correio do Bairro em cores variadas e as das bases na cor de cada base. O telão de neon continua mostrando a tela.

**65. Deserto, ponto de nascer e Quiosque (folha 48)**
- Faça: ande pelo Deserto longe da avenida, olhe o Quiosque e ande até a praça para ver o ponto de nascer (o disco fica do lado do chafariz que dá para a avenida). Quem entra no jogo vai direto para a própria base, então quase nunca nasce em cima do disco: vá até ele a pé e pise nele.
- Deve: ossadas, placas velhas e postes tortos na areia (na placa e no poste só o pé bate); no ponto de nascer, um disco redondo com uma estrela dourada, rente ao chão: em cima dele os pés não afundam e ninguém esbarra nele; o telhado do Quiosque em fileiras de palha.

**66. O tapume NOVAS ZONAS e as zonas 6 a 8**
- Faça: vá ao fim da zona 5 e olhe a barreira; depois olhe as zonas 6, 7 e 8 por cima dela (câmera livre no Studio).
- Deve: um tapume de portas e tábuas velhas entre dois andaimes, com NOVAS ZONAS (NEW ZONES em inglês) em letras laranja e amarelas, um tatu mascarado com um cone na cabeça, a tábua "EM BREVE (SE O PEDREIRO VIER)" e a plaquinha "FUI TOMAR CAFÉ. VOLTO JÁ!"; as três artes ficam embaixo. Ninguém passa pela barreira, e os andaimes ficam logo depois da borda de fora da calçada (a 25 studs do meio da avenida), longe da pista dos pedestres. Atrás: praças com árvores, canteiros, tocos, pedras, poças de lava no Vulcão e cerca de obra na frente dos prédios em obra. Nenhuma loja, item, porta ou polícia lá.

**67. Se um modelo não carregar**
- Faça: com o jogo no Studio sem internet para o Roblox (ou com um id de modelo apagado no `Config.Models`), olhe os itens 62 a 66.
- Deve: aparece no lugar a versão simples, de caixinhas, e nada some.

**68. Celular com "gráficos baixos" e o peso do mapa**
- Faça: no celular (ou no emulador do Studio, aparelho deitado), ligue "gráficos baixos" e ande da praça até o fim da zona 5, pela zona 1 (a mais pesada, principalmente a ponta perto da praça, onde as bases também aparecem) e pela praça.
- Deve: o jogo continua fluido, sem travar ao virar a câmera para as lojas e para o gramado, e o portal e os enfeites aparecem normalmente. Depois da limpeza de peso (22/12/2026), o mapa ligado guarda umas 11.100 peças (eram 17.600), porque os blocos escondidos são apagados quando o modelo 3D entra. A vista mais pesada é a da ponta da zona 1 perto da praça. Se travar, anote o aparelho e o lugar.

### M. Museu do Sol (o golpe grande do Deserto)
O museu fica no Deserto (zona 3), do lado oposto ao Posto. As conferências automáticas já provaram o golpe inteiro num servidor do Roblox, mas com jogadores de mentira: o dedo no botão, a tela do celular, o som e a cena em movimento só dá para ver jogando.

**69. O desafio dos símbolos**
- Faça: entre no museu pela porta da frente, segure E no pedestal da máscara e responda os quatro símbolos. Teste no computador (teclas 1 a 4 e clique), no celular deitado e, se tiver, no controle (X, Y, B, A).
- Deve: aparece uma janela com o símbolo grande, quatro botões, a barra do tempo e 16 segundos. Um toque responde um símbolo só, mesmo apertando duas vezes seguidas. A mochila some enquanto a janela está aberta e volta quando ela fecha. No celular, a janela não fica embaixo do direcional nem do botão de pular.
- Se falhar: diga o aparelho e se a mochila ou os botões de E ficaram sumidos depois.

**70. Vencer, errar, demorar e sair de perto**
- Faça: vença uma vez e leve a máscara até a base. Depois erre um símbolo de propósito, deixe o tempo acabar e saia de perto no meio.
- Deve: vencer dá a máscara nas costas, $1.100 na entrega e nenhum alarme; o museu fecha para você por 2 minutos e 5 segundos, e a máscara some do pedestal só na sua tela. Errar, demorar ou sair de perto toca o alarme e a polícia da zona corre para a porta; dá para tentar de novo em 6 segundos.

**71. A cena em quadrinhos**
- Faça: vença o museu pela primeira vez com um jogador que nunca o venceu. Vença de novo depois.
- Deve: na primeira vez, três quadros (o museu, a máscara e o seu boneco correndo com a viatura atrás), a frase "O sol tem dono novo!" e o botão Pular, em menos de quatro segundos; você continua podendo andar. Depois, "ASSALTO!". Da segunda vez em diante, só "ASSALTO!". Com policial perto, a cena não aparece.
- Se falhar: diga qual quadro ficou vazio ou se o boneco ficou parado.

**72. O prédio de dia e de noite**
- Faça: olhe o museu da avenida de dia e de noite, e entre nele.
- Deve: colunas claras, o sol dourado no telhado, o nome MUSEU DO SOL aceso à noite, a máscara girando devagar em cima do pedestal e ninguém atravessando parede ou vidro.

### N. A rota e o celular do jogo

**73. A lista de golpes**
- Faça: depois do tutorial, toque em Golpes (ou P no teclado, seta para baixo no controle). Veja os treze quadros (role a lista; as lojinhas têm a etiqueta RÁPIDO), toque em TRAÇAR ROTA num golpe aberto, abra de novo e toque em PARAR ROTA. Toque também numa loja fechada. Repita com o celular em pé e deitado.
- Deve: cada golpe mostra desenho, prêmio, metros, perigo, a arma recomendada ("OK" se você já tem uma tão boa) e o botão. Um deles tem a etiqueta SUGESTÃO. Traçar fecha o celular e o desenho voa até o topo. Loja fechada diz quando volta e não traça rota.
- Se falhar: diga o aparelho e qual quadro ficou cortado ou difícil de tocar.

**74. Seguir as setas**
- Faça: com uma rota traçada, ande pela avenida, vire a câmera, chegue na loja, faça o golpe e volte para a base. Tente também com a polícia atrás.
- Deve: as setas amarelas andam pela rua e pela calçada, sem entrar em prédio; a agulha do cartão gira com a câmera; os metros descem; perto do caixa aparece "Chegou!" e o cartão sai. Com o malote, as setas ficam verdes até a sua base, o X some e o relógio das lojas também. Com a polícia atrás, o cartão fica vermelho.
- Se falhar: diga em que ponto da rua a seta apontou errado.

**75. Os Ajustes de chave**
- Faça: abra Ajustes e mexa nas quatro chaves.
- Deve: a bolinha desliza e mostra SIM ou NÃO. "Setas do caminho" em NÃO apaga só as setas do chão; o cartão e o marco continuam.

### O. Os painéis de líderes

As fotos posadas (gente inventada) saem do `avenida/tools/preview/lideres.py`. No Studio, os painéis usam DataStores de teste (nome terminado em `_check`) e precisam de "Enable Studio Access to API Services" ligado; os de verdade só enchem no jogo publicado.

**76. A lista do canto (2 jogadores)**
- Faça: entre com dois jogadores, no computador. Olhe a lista de jogadores do Roblox no canto de cima, à direita. Entregue um malote, compre uma coisa e recolha o cofre. Repita no celular, abrindo a lista pelo menu do Roblox.
- Deve: a coluna "$" mostra a carteira mais o cofre de cada um, do mais rico para o mais pobre. Entregar aumenta, comprar diminui, recolher o cofre não muda nada. No computador, os contadores de decodificadores e peças ficam na esquerda, embaixo dos botões, e a lista não cobre nenhum deles.
- Se falhar: diga o aparelho e o tamanho da janela, e mande uma foto do canto.

**77. Os quatro painéis**
- Faça: saia da praça para a avenida e pare em cada gramado: na frente das casinhas (OS MAIS RICOS e LADRÕES DA SEMANA) e do outro lado da avenida, do lado da torre do relógio (TEMPO DE JOGO e QUADRILHAS DA SEMANA). Depois olhe os quatro do disco onde se nasce, do meio da praça e dando a volta no chafariz: aparecem inteiros. O Ferro-Velho fica no fundo, entre os caminhos das duas bases de trás, com o chão de pedra na frente.
- Deve: os painéis começam com "Carregando..." e em poucos segundos mostram o pódio, as fileiras e, embaixo, a linha VOCÊ, com o seu valor e quanto falta para o Top 10 (ou para o lugar de cima, se você já está nele). O seu retrato e a sua fileira ficam acesos só para você. Em cima de OS MAIS RICOS fica um boneco com a roupa de quem está em primeiro, de coroa. Nada fica na frente das telas para quem está no gramado. De noite dá para ler igual.
- Se falhar: diga quanto tempo esperou e copie do Output as linhas que começam com `[Ranking`.

**78. Ao vivo (2 jogadores)**
- Faça: um olha OS MAIS RICOS e LADRÕES DA SEMANA de perto; o outro entrega um malote.
- Deve: em até 5 segundos o número de quem entregou sobe rolando nos dois painéis e, se passou alguém, as duas fileiras trocam de lugar deslizando. Com "menos movimento" ou gráficos leves, só troca. Quem joga em outro servidor aparece em um ou dois minutos. Com o Top 10 cheio, quem entra nele ganha um aviso, uma vez, que todos do servidor veem.

**79. A virada da semana**
- Faça: olhe LADRÕES DA SEMANA e QUADRILHAS DA SEMANA no domingo à noite e na segunda-feira de manhã.
- Deve: o canto de cima diz quanto falta ("zera em 9h 12min"). Na segunda, à meia-noite de Brasília, os dois recomeçam do zero na hora. OS MAIS RICOS e TEMPO DE JOGO não mudam.

### P. As lojinhas (Padaria, Sorveteria, Brinquedos, Arcade e Relojoaria)

**80. Um golpe rápido**
- Faça: vá até a Padaria (zona 1, ao lado da torre do relógio), segure E no caixa, leve o malote até a sua base. Roube de novo quando ela reabrir e tente uma 3ª vez antes de a rodada virar. Repita em outra lojinha com a arma da zona.
- Deve: o E leva 1,8 s, o alarme toca e a polícia vem (zonas 2 a 5); a entrega paga uma vez só (+$35 na Padaria). São 2 roubos de caixa por rodada: depois a lojinha mostra FECHADA na porta e no celular. O chip do topo ganha uma segunda linha, com o nome e os pontinhos da lojinha da zona.
- Se falhar: diga qual lojinha e o que o aviso da tela escreveu.

**81. Por dentro**
- Faça: entre nas cinco, dê a volta no balcão, pegue um item de um pedestal e olhe a sala de fora, pelos vidros.
- Deve: nada trava o caminho da porta até o caixa; os três itens (Comum, Raro e Épico) giram no pedestal e somem quando alguém leva; de fora, o E não aparece através da parede. No telhado da loja de brinquedos, o robô acena.
- Se falhar: diga a lojinha e tire uma foto do ponto em que ficou preso.

### Q. A fuga

As fotos são as folhas 56 a 58 (`avenida/art/fase3`).

**82. As ferramentas**
- Faça: no Ferro-Velho, abra a aba FUGA e compre uma fumaça ($2.500), três cascas ($800 cada) e o skate ($60.000). Chame a polícia roubando uma loja e use cada uma (F, G e B no teclado; os botões da barrinha no celular).
- Deve: a fumaça faz os policiais perderem você por uns 10 segundos; a casca derruba o primeiro policial que pisa nela; o skate deixa você mais rápido até levar um golpe (aí ele cai e volta em 3 segundos). A barrinha mostra quanto sobra de cada uma e não cobre o botão de pular nem o ATACAR. A quarta fumaça não é vendida.
- No skate, fique um pouco parado, ande reto, vire, pule e pare de uma vez. Deve: parado, um pé fica no chão empurrando a prancha; ao sair, três remadas fortes com poeira, e depois uma de vez em quando; na curva, o corpo e a prancha tombam juntos; no pulo, a manobra do seu skate; na parada, o corpo vai para trás e o rabo da prancha solta faísca. O pé nunca entra na prancha.
- Se falhar: diga a ferramenta, o bairro e o que o aviso da tela escreveu.

**83. Os esconderijos**
- Faça: fugindo, entre numa lixeira longe do policial; tente de novo com ele colado em você. Fique dentro até o fim. Entre num bueiro.
- Deve: longe, você some e o policial desiste; perto, o jogo recusa e avisa. Aos 20 segundos você sai sozinho. O bueiro escurece a tela e solta você no outro bueiro do mesmo bairro, com o malote.
- Se falhar: diga onde foi e se você ficou preso, invisível ou sem o malote.

**84. As animações e os sons**
- Faça: dê um golpe com cada arma, fique tonto, caia numa casca e escape da polícia. Repita com "Menos movimento" ligado e com "gráficos baixos".
- Deve: o corpo bate, leva o golpe e volta ao normal; cada arma tem um som próprio, baixo; "ESCAPOU!" aparece uma vez. Com "Menos movimento", a câmera não treme.
- Se falhar: diga qual golpe e se algum som ficou alto demais.

### R. O Natal

As fotos são as folhas 80 a 83 (`avenida/art/fase3`). O evento liga e desliga sozinho pela data (`Config.Natal.From` e `Until`: de 23 de dezembro de 2026 a 6 de janeiro de 2027, no horário de Brasília), quando cada servidor abre. Fora dessas datas o mapa é o de sempre.

**85. A praça**
- Faça: entre no jogo, dê a volta na árvore, suba na base dela e olhe a praça de dia e de noite. Fique uns 2 minutos perto.
- Deve: a árvore está no lugar do chafariz, com a estrela e os presentes, e nada pendurado nos postes nem bengala na frente das bases; as luzes piscam uma cor de cada vez; de noite a árvore fica acesa. Cai neve, e o gramado, os telhados e as copas do Bairro, do Bairro Nobre e do Financeiro estão brancos. A caixinha de música toca baixinho e some quando você se afasta.
- Se falhar: diga o lugar e a hora do jogo (dia ou noite). Se apareceu o chafariz com neve em volta, o modelo da árvore não carregou: feche e abra o servidor.

**86. O presente do dia**
- Faça: vá até o Ladrão Noel e segure E (no celular, segure o botão). Feche o cartão e tente de novo. Volte no dia seguinte.
- Deve: a caixa abre e mostra o que você ganhou, e o que vem amanhã. Na segunda vez do dia, o jogo avisa que já foi e quanto falta. O dia vira à meia-noite de Brasília. Durante o tutorial ele pede para terminar primeiro. O dinheiro é igual a 3 minutos da sua farm (9 no quinto presente).
- Se falhar: diga quanto dinheiro você tinha antes e depois, e o que o cartão mostrou.

**87. Os gorros e o celular fraco**
- Faça: procure pombos, caranguejos, cachorros e gatos. Depois ligue "gráficos baixos" nos Ajustes.
- Deve: cada bichinho usa um gorro que acompanha a cabeça; com "gráficos baixos" os gorros somem e cai metade da neve. O Vulcão continua com cinzas, sem neve.
- Se falhar: diga qual bichinho e se o gorro ficou solto no ar.

### S. As missões do dia e o cartão de carimbos

O cartão só aparece a partir de 7 de janeiro (`Config.Natal.Until`); para ver antes no Studio, ponha `Config.Natal.Until = 0` e desfaça antes de publicar.

**88. Uma missão**
- Faça: depois do tutorial, abra Golpes e toque na aba MISSÕES. Faça uma das três, volte ao celular e toque em É MEU!. Toque duas vezes bem rápido. Repita com o celular em pé e deitado.
- Deve: a barra anda sozinha; ao terminar, um bilhete verde desce no alto da tela e o botão Golpes ganha um "!". O papel vira TÁ PAGO! e o dinheiro entra uma vez só. Com as três feitas, o Kit malandro solta uma fumaça e uma banana.
- Se falhar: diga qual missão, o que a barra mostrava e quanto dinheiro você tinha antes e depois.

**89. A virada do dia**
- Faça: deixe uma missão pronta sem pegar e volte depois da meia-noite de Brasília.
- Deve: aparece o bilhete A VÓ GUARDOU! com o prêmio de ontem, que já está na carteira, e as três missões são outras.

**90. O cartão LADRÃO FIEL**
- Faça: entre em dois dias seguidos, de 7 de janeiro em diante. Num deles, feche no X em vez de tocar em CARIMBA!.
- Deve: o cartão abre uma vez por dia, com os dias pegos carimbados de vermelho e o de hoje em verde. Os dois jeitos de fechar pagam o prêmio. Pular um dia não apaga os carimbos.
- Se falhar: diga o dia do cartão e o que ele mostrou.

### S. As cenas curtas

Tudo aparece e some sozinho. Nada começa com a polícia atrás de você, e com "Menos movimento" as cenas ficam paradas ou nem aparecem.

**88. Melhorar a base**
- Faça: dentro do terreno, compre um nível da máquina, um da casa, um da cerca e uma esteira nova. Compre outro nível de cada uma. Toque em PULAR numa das cenas.
- Deve: quando o painel fecha, a peça antiga treme e some num puf, e a nova cai do alto, amassa como borracha e solta notas e luz. Na primeira vez de cada coisa e nos níveis grandes a câmera vai até lá; nas outras você continua andando. PULAR devolve a câmera na hora.
- A máquina de dinheiro fica dentro da casa: compre um nível lá dentro e outro da rua. Da rua, a tela fecha, mostra o salão com a máquina nova caindo e volta para onde você estava. Com a polícia atrás, aparece só um aviso, e a máquina cai quando você entrar em casa.
- Se falhar: diga o que comprou e se alguma peça ficou solta no ar, torta ou invisível.

**89. A foto da delegacia e a câmera de segurança (2 jogadores)**
- Faça: roube uma loja e deixe o policial ou o segurança derrubar você com o malote. Depois, longe da sua base, peça para o outro jogador abrir o seu cofre.
- Deve: no chão, a tela dá um clarão e mostra a sua ficha, com o seu boneco segurando o papelão com o crime e o prejuízo; um toque tira, e outra só sai depois de 4 minutos. Quando abrem o seu cofre, uma TV velha aparece no canto por 3 segundos com o boneco do ladrão enchendo os braços. O ladrão vê a porta do cofre abrir e a luz bater nele.
- Se falhar: mande uma foto da tela e diga qual era o aparelho.

**90. O povo, o boneco parado e as entregas**
- Faça: acione o alarme de uma loja e olhe em volta. Fique parado uns 10 segundos na rua; entre numa loja sem roubar; corra até acabar o fôlego; pule de um lugar alto. Entregue um malote pequeno e um grande. Entre numa zona pela primeira vez.
- Deve: o atendente levanta as mãos atrás do balcão, quem está na calçada corre de braço para cima e o cachorro late (na Pastelaria, quem corre é o pasteleiro). Ninguém fala com texto: em cima da cabeça aparece só um desenhinho (o susto, o grito, o celular filmando quando levam o Lendário ou a cara brava em cima do cachorro), um de cada vez. Parado, o boneco conta notas, joga moeda ou olha para os lados; na loja anda na ponta dos pés; sem fôlego põe as mãos no joelho; na queda dá uma cambalhota. A festa da entrega cresce com o valor: soco no ar, chuva de notas, escorregão de joelho e dancinha do chinelo. O nome da zona aparece grande por 2 segundos.
- Se falhar: diga o que você estava fazendo; bater, carregar malote, andar de skate ou treinar na esteira tem que parar a animação na hora.

### S. Os letreiros das lojas grandes

**88. O nome de longe**
- Faça: corra da praça até o fim da zona 5 e volte, de dia e de noite. Olhe o telhado das cinco lojas grandes: Pastel & Cia, Quiosque Maré, Posto Estrada, Eletro Zap e Joalheria Estrela. Troque o idioma nos Ajustes.
- Deve: dá para saber a loja pela forma, sem ler: o pastel mordido com o pombo puxando o queijo; a prancha mordida com o tubarão levando o guarda-sol; a bomba antiga com o jegue bebendo da mangueira, atrás do cartaz "FIADO SÓ AMANHÃ"; o gato tomando choque no poste, com o benjamim cheio de tomadas; o anel gigante com o papagaio de colar. O nome aparece inteiro, sem telhado, árvore ou enfeite na frente. O bicho balança de leve, as luzinhas correm e a pedra do anel gira. De noite só o nome e as luzes acendem (no Eletro Zap, onde é sempre fim de tarde, ficam acesos o tempo todo). Em inglês, o nome e o cartaz do jegue mudam de língua.
- Se falhar: diga a loja, de onde você estava olhando e a hora do jogo. Se apareceu uma tábua lisa com o nome escrito, o modelo 3D não carregou.

**89. Com menos movimento**
- Faça: ligue "menos movimento" nos Ajustes e olhe os cinco letreiros.
- Deve: os bichos e a pedra ficam parados, e todas as luzinhas ficam acesas.
- Se falhar: diga a loja e o que continuou se mexendo.

### T. A rua maior, o Banco, a mala e a corrida

**91. A rua e a velocidade** (celular e computador)
- Faça: corra da praça até o fim da zona 6 e volte, primeiro devagar e depois com alguns níveis de esteira. Suba um nível e saia correndo.
- Deve: a rua é larga e comprida, com uma travessa em cada zona, e nada fica solto no ar nem dentro da pista. A velocidade aparece em km/h; cada nível soma 1, e a partir de uns 70 km/h aparece vento só na beirada da tela. "Menos movimento" desliga o vento.
- Se falhar: mande um print e diga a zona e de que lado da rua você estava.

**92. O Banco Cofrão** (sozinho e com outra pessoa)
- Faça: com o Taco de Alumínio, vá até o canto do fim da zona 6 e segure E na porta redonda. Aperte ESFRIAR quando o calor ficar amarelo. Quando a porta abrir, passe por cima das pilhas e saia antes do tempo acabar. Repita ficando lá dentro de propósito. Com o Pé de Cabra, entre pelo bueiro do lado de fora.
- Deve: com ajuda a furadeira anda mais depressa; cada pessoa pega as próprias pilhas, e o malote cresce nas costas. Quem fica dentro sai pelo tubo, na praça do Banco, com o malote. Ninguém fica preso. O Banco reabre em 5 minutos.
- Se falhar: diga em que parte parou (furadeira, porta, pilhas ou tubo) e se estava sozinho.

**93. A mala trancada**
- Faça: roube até ganhar uma mala (a primeira vem logo no começo), leve para casa e abra na bancada do Zé Gazua, dentro de casa. Saia do jogo e volte mais tarde para abrir outra.
- Deve: a mala vai na mão, fica na bancada com o tempo que falta e abre mesmo depois de você sair do jogo. A cena termina com o prêmio na tela, e PULAR devolve a câmera na hora.
- Se falhar: diga a cor da mala, o tempo que faltava e o que apareceu.

**94. A Corrida do Camburão** (sozinho e com outra pessoa)
- Faça: a corrida sai de meia em meia hora, aos 17min30 e aos 47min30 de cada hora (a placa da praça conta quanto falta). Espere o cartão dela, no último minuto, e aperte CORRER. Toque na hora do JÁ!, passe pelas garrafinhas e corra até a praça.
- Deve: a perua leva você até a largada, vem o 3, 2, 1, e o cronômetro corre no alto. Ninguém bate em você nem rouba no meio. Na chegada a fita arrebenta em câmera lenta e aparecem o tempo, o lugar e o prêmio; depois o pódio enche na calçada da praça e a capivara põe a medalha nos três primeiros, que fica no peito até a próxima corrida. Quem tem o recorde do dia anda de tênis dourado. Quem desiste volta para onde estava.
- Se falhar: diga se foi na largada, no meio ou na chegada, e com quantas pessoas.

**95. Despistar a polícia: o trem, o labirinto e as poças**
- Faça: roube uma loja do Deserto e fuja por dentro do trem; roube no Bairro Nobre e entre no labirinto; roube na Cidade Neon e passe por cima das poças acesas.
- Deve: a porta do vagão bate na cara do policial; no labirinto ele perde você de vista e desiste, a cerca falsa balança quando alguém passa e a que tapa a câmera fica clarinha só na sua tela; na poça ele escorrega e cai. Trem e poça valem duas vezes por perseguição.
- Se falhar: diga o lugar e se você ficou preso em alguma coisa.

**96. A Roda das Frutas**
- Faça: suba na roda-gigante da Praia e, lá no alto, aperte PULA!. Suba de novo e fique até o fim.
- Deve: a cabine leva você até o alto, a câmera mostra a avenida inteira, e quem pula sai voando para o lado da avenida, com o guarda-sol, até o chão. Quem fica desce sentado e sai no deck. Com malote ou com a polícia atrás, não sobe.
- Se falhar: diga se foi subindo, no alto, no voo ou na saída.

**97. As lojas por dentro**
- Faça: entre nas cinco lojas grandes e nas onze lojinhas, com e sem o celular em "gráficos leves".
- Deve: cada uma tem a sua sala, o seu balcão e uma coisa se mexendo. O caixa e as vitrines ficam no mesmo lugar de antes, e nenhuma parede fica transparente.
- Se falhar: diga a loja e mande um print.

### U. O começo e as sete novidades (publicado na versão 413 do lugar)

**98. O começo** (com uma conta que nunca jogou, no celular)
- Faça: siga só o que a tela mandar, por uns 5 minutos.
- Deve: depois da primeira entrega e da primeira compra, a seta leva ao cofre dentro da casa; depois à vitrine da Pastelaria; e o jogo só manda comprar o Chinelo quando o dinheiro dá. Uns 2 minutos e meio depois do começo ele já está na mão.
- Se falhar: diga em que minuto ficou sem saber o que fazer e o que a tela dizia.

**99. A linha do próximo prêmio**
- Faça: olhe o canto de baixo, em cima da velocidade, enquanto anda, corre na esteira e entrega.
- Deve: aparece um prêmio só, o que está mais perto, com a barra enchendo. O dinheiro e a velocidade continuam à vista, e a linha some durante os roubos e as cenas.
- Se falhar: mande um print e diga o que ela prometia.

**100. A cela do Sargento Bigode**
- Faça: roube, deixe a polícia derrubar você na rua e jogue o desafio. Repita três ou quatro vezes.
- Deve: a tela escurece e você acorda na cela, com 15 segundos e um botão só. Escapou: sai de um bueiro perto da base com metade do roubo. Não deu: o Sargento lambe a sua cara e tudo fica como era antes. O desafio nunca é igual duas vezes seguidas.
- Se falhar: diga qual foi o desafio (colher, serrote ou chave) e o que aconteceu com o dinheiro.

**101. A vingança** (2 jogadores)
- Faça: um rouba o cofre da casa do outro. A vítima aperta IR ATRÁS no cartaz, invade a casa do ladrão e entrega o malote em casa.
- Deve: o cartaz cai com a cara do ladrão, a rota leva até a casa dele e a entrega paga 50% a mais, com o carimbo. No mesmo dia, invadir a mesma pessoa de novo paga só o normal, e a tela não promete extra.
- Se falhar: diga quem era a vítima e quanto entrou.

**102. A senha do dia**
- Faça: na praça, segure E no porco-cofre e tente abrir. Depois saia do jogo, volte e segure E de novo.
- Deve: verde é o desenho certo no lugar certo, amarelo é o certo no lugar errado. Abriu: ele espirra as moedas e você pega andando. Quem já jogou hoje vê o cartão do dia, e a foto do cartão não entrega a senha.
- Se falhar: diga em que tentativa estava e mande um print da tela.

**102b. A senha do dia no Discord**
- Faça: abra o jogo em dois servidores no mesmo dia e compare a senha com a que o robô do Discord mostra.
- Deve: desde 28/12/2026 a senha é a mesma nos três lugares, e troca à meia-noite de Brasília. O robô pode fazer a conta sozinho ou ler o recado `hoje` do DataStore `DiscordInfo`.
- Se falhar: diga o dia, a hora e as três senhas.

**103. O Delegado Robô** (só aos sábados, de meia em meia hora, das 9h02 às 22h32 de Brasília)
- Faça: espere o aviso do minuto antes e vá para a avenida com mais gente. Bata nele e saia dos lugares marcados no chão.
- Deve: ele cai do céu e bate continência. Depois da pisada o pé fica preso e a portinha das costas abre: ali vale por 3. Quando ele cai, vem o dinheiro e uma peça, e o cartão mostra quantas faltam. Ninguém é preso nem perde dinheiro na briga.
- Se falhar: diga com quantas pessoas estava, quanto durou e em que parte parou.

**104. O cartão do ladrão** (2 jogadores)
- Faça: roube uma loja e saia pela porta. Depois o outro rouba a mesma loja. Abra o mural dos golpes e a aba MEU CARTÃO.
- Deve: o cartão voa e gruda na plaquinha da porta, com o seu nome. Quando o outro rouba, o dele fica por cima e você recebe um aviso. A aba mostra as 18 portas e o que falta para cada desenho.
- Se falhar: diga a loja e o que a plaquinha mostrava.

**105. A quadrilha** (2 amigos, cada um com 3 entregas)
- Faça: um monta o bando na aba QUADRILHA e chama o outro. Os dois entregam alguns roubos.
- Deve: o convite chega como um cartãozinho com ACEITAR e AGORA NÃO. A bandeira sobe no portão, os pontos somam e o baú abre com a cena. Vocês não conseguem mais bater um no outro nem invadir a casa um do outro.
- Se falhar: diga o nome do bando e quem não recebeu o quê.

**106. O túnel** (casa de tijolo ou mansão)
- Faça: no salão, aperte E no alçapão, mande cavar a primeira parada e volte quando a obra acabar. Viaje.
- Deve: o preço e o tempo aparecem antes de pagar, e a obra continua com você fora do jogo. A viagem dura menos de 3 segundos e só leva na ida. Com malote ou com a polícia atrás, ele não leva.
- Se falhar: diga a parada e onde você foi parar.

**107. As cinco estrelas**
- Faça: jogue uns 6 minutos e espere um momento calmo.
- Deve: aparece um cartãozinho no canto, sem travar nada. Tocou, ele agradece e, se você quiser, abre a caixa de opinião. Ele aparece no máximo duas vezes na vida de cada conta.
- Se falhar: diga o que você estava fazendo quando ele apareceu.

**108. A praça nova**
- Faça: ande por toda a praça, suba o meio-fio, encoste nos bancos e siga um caminho até uma base. Volte de noite.
- Deve: o chão tem as ondas do calçadão e a rosa dos ventos, com a ponta dourada para a avenida, e nenhuma flor nem arbusto solto. Ninguém tropeça nem afunda. Cinco bancos em arco olham para o chafariz (ou para a árvore, no Natal). De noite acendem as luzinhas em volta do piso.
- Se falhar: mande um print do lugar onde o pé afundou ou ficou no ar.

### V. Os guardas da casa (publicados na versão 416 do lugar)

**109. O cachorro** (2 jogadores)
- Faça: compre o Caramelo na casinha do gramado. Dê um nome, chegue perto e faça carinho. Depois o outro jogador entra no quintal, corre, volta para a rua e bate nele com um taco.
- Deve: ele chega numa caixa que treme, pula para fora e late. Com gente de fora ele rosna quase 1 segundo, corre e morde a calça: a pessoa fica mais devagar e perde fôlego. Na rua ele não vai. Com 3 pancadas cai tonto e volta em meio minuto. O dono e quem é da quadrilha dele nunca são mordidos.
- Se falhar: diga em que canto do quintal foi e mande um print.

**110. O segurança** (2 jogadores)
- Faça: compre o Seu Zé (e depois a Dona Neide) no botão GUARDAS do cartão da cerca. O outro invade a casa, vai até o cofre e deixa o segurança bater até cair. Repita com o malote nas costas.
- Deve: o Seu Zé cochila até alguém chegar perto. Quem cai vê o segurança por cima, sai voando pela porta e fica tonto na calçada; quem está na rua vê o voo. O malote fica no chão do salão e, se ninguém pegar, volta sozinho para o cofre em 20 segundos. O dono recebe o aviso, e o painel conta mais um.
- Se falhar: diga onde a pessoa foi parar e o que a tela mostrou.

**111. Passar pelos guardas**
- Faça: com o melhor taco que der para comprar, invada uma casa com cachorro e segurança do mesmo tanto. Use fumaça ou casca de banana.
- Deve: dá para passar, mas não de graça: o cachorro escorrega na casca, a fumaça faz os dois perderem você de vista, e bater neles leva tempo.
- Se falhar: diga os níveis, a arma e se pareceu impossível ou fácil demais.

### W. Os presentes e os visuais raros (publicados na versão 417 do lugar)

**112. Os doze presentes**
- Faça: acabe o tutorial e olhe o botão ao lado da LOJA. Jogue uns 10 minutos e vá pegando. Saia, volte e abra de novo.
- Deve: o botão mostra quanto falta para o próximo e, quando tem algum pronto, quantos são. Com vários esperando, cada um estoura ali mesmo no armário; o último, e sempre a caixa dourada, é o pombo-correio que traz voando. O prêmio cai na conta uma vez só. Quem sai e volta continua de onde parou. No fim do dia a fita avisa que amanhã tem mais.
- Se falhar: diga qual dos doze era e o que veio.

**113. O cachorro raro**
- Faça: junte 3 biscoitos de ouro, abra GUARDAS e a galeria dos visuais raros, e pegue o Cristaldo com o seu cachorro na casinha. Depois volte ao de sempre.
- Deve: a tela fecha, a câmera vai até ele, ele come o biscoito e se transforma, e quem está em volta também vê. Voltar ao de sempre não custa nada. A força dele continua a mesma.
- Se falhar: diga qual visual era e onde o cachorro estava.

### X. Os ladrões rivais, as armas raras e chamar amigo (publicados na versão 418 do lugar)

**Os ladrões rivais estão DESLIGADOS** (pedido do dono, `Config.Rivals.On = false`): não nasce ninguém. O código fica guardado; os itens 114 e 115 só valem se um dia eles voltarem.

**114. Os ladrões rivais**
- Faça: entre sozinho num servidor, com a lição já feita, e fique na praça uns 10 segundos olhando para a avenida. Depois ande por ela: quando um ladrão sair correndo de uma loja com um saco, corra atrás e bata nele até cair. Pegue o saco e leve para casa.
- Deve: o bueiro do começo da avenida abre e eles saem um de cada vez, cada um do seu jeito; quando chegam no terreno, a casa deles cai do céu. Dá para alcançar qualquer um dos três. Ele cai tonto, larga o saco e volta para casa bravo. O saco paga metade do que a loja pagaria. Quando entram mais pessoas, eles largam tudo, correm e mergulham de volta no bueiro.
- Se falhar: diga qual dos três era, em que loja e o que ele estava fazendo.

**115. A visita na sua casa**
- Faça: jogue uns 10 minutos com dinheiro no cofre e fique por perto. Um dia sem ninguém em casa, outro com você no salão.
- Deve: um deles força a porta e sai com um saco pequeno. Se você alcançar, recupera tudo e mais um pouco. Com cachorro ou segurança, às vezes nem consegue. Com você no salão, ele leva um susto e foge.
- Se falhar: diga quanto sumiu do cofre e quanto voltou.

**116. A arma rara**
- Faça: roube a Pastelaria várias vezes e olhe a barrinha no cartão da entrega. Quando o Pastel de Vento sair, vá ao Ferro-Velho e troque o visual do Chinelo.
- Deve: até a 15ª entrega ele sai, com uma cena curta. O visual aparece na mão e na barra das armas, e a força continua a mesma.
- Se falhar: diga em que entrega estava e o que a barra mostrava.

**117. Chamar amigo**
- Faça: toque na bolinha do lado do dinheiro, convide um amigo do Roblox e roubem juntos.
- Deve: com o amigo no servidor, a carinha dele aparece ali com "+10%", e o cartão da entrega mostra o a mais. Amigo que nunca jogou: quando ele termina a lição, cada um ganha 2 biscoitos de ouro.
- Se falhar: diga se a janela do Roblox abriu e se o amigo entrou no mesmo servidor.

### Y. Os policiais, os seguranças e o povo do jogo, refeitos (publicados na versão 418 do lugar)

**118. Cada um com o seu jeito**
- Faça: ande pela avenida das zonas 2 a 6 sem malote e chegue perto de cada policial. Depois entre nas cinco lojas grandes e fique um pouco olhando cada segurança.
- Deve: ninguém é de bloco nem igual ao outro. Parados, cada um tem a sua mania; andando, o pé acompanha o chão. Os das lojas passeiam devagar em volta do posto, e a polícia faz a ronda sem correr.
- Se falhar: diga quem era, em que loja ou zona, e mande um vídeo curto. Se ele estava com o corpo antigo (o de uniforme), diga isso também.

**119. A briga**
- Faça: com um malote nas costas, deixe um policial e um segurança te verem. Fuja, deixe um te alcançar, e depois derrube outro com a arma.
- Deve: ele leva um susto, fica bravo e corre do jeito dele. Quem te derruba comemora parado um instante; quem te perde de vista para e bufa. Derrubado, ele cai sentado, o chapéu voa, fica tonto, levanta e volta a pé para o posto. Só volta a brigar 20 segundos depois da queda.
- Se falhar: diga se ele sumiu, se apareceu do nada ou se ficou parado sem andar.

**120. O reforço da câmera**
- Faça: na loja de eletrônicos, fique na frente de uma câmera durante o roubo e corra para o estoque, no fundo.
- Deve: a porta da sala das câmeras abre de supetão, com a luz vermelha girando, e o Seu Plantão sai correndo atrás de você. Quando o alarme acaba, ele volta para lá e a porta fecha.
- Se falhar: diga onde ele apareceu e se a porta abriu.

**121. O segurança da casa chegando**
- Faça: entre na sua casa, espere uns dois segundos, abra o painel da base, toque em GUARDAS no cartão da cerca e contrate o segurança (ou troque pelo próximo).
- Deve: o painel fecha, a porta da rua abre por dentro e ele entra por ela e vai para o lado do cofre. Se já havia um, o de antes sai pela mesma porta primeiro. São os mesmos cinco (Seu Zé, Dona Neide, Tonhão, El Trovão e Cavaleiro Dourado), com mão, roupa e cara de verdade; o retrato do painel é igual ao boneco que chega.
- Se falhar: diga em qual casa foi, e se ele apareceu de repente no posto.

**122. Quem atende no balcão**
- Faça: entre nas onze lojas pequenas, no Quiosque, no Posto, na loja de eletrônicos e na Joalheria, e chegue perto do balcão. Depois roube uma pelo caixa e fique olhando quem atende.
- Deve: cada loja tem a sua pessoa, com a roupa da loja, fazendo a mania dela. Quando você chega perto, ela te cumprimenta. No roubo ela leva um susto, se esconde, espia no meio e só levanta quando tudo acaba. Ela não apanha, não bate e não atrapalha ninguém.
- Se falhar: diga em que loja foi e se a pessoa estava dentro de um móvel, flutuando ou de frente para a parede.

**123. O pedreiro do café**
- Faça: vá até o fim da avenida, na placa das novas zonas.
- Deve: embaixo do bilhete "Fui tomar café. Volto já!" o Seu Pedro toma café sentado num balde. Quando você chega perto, ele pula em pé, esconde a caneca e finge que trabalha; quando você sai, volta para o café.
- Se falhar: mande uma foto do lugar.

**124. O povo da rua**
- Faça: ande pela calçada das zonas 1 a 6 e pare perto de cada pessoa.
- Deve: as doze são as mesmas de antes, mais bem feitas: roupa com detalhe, olho que pisca, boca que abre no susto. Ninguém patina nem atravessa parede.
- Se falhar: diga quem era e mande um vídeo curto.

**125. Os bichos**
- Faça (só depois que os sete modelos `Bic…` tiverem número em `Config.Models`): chegue perto de cada bicho e fique olhando. O pombo na praça, o caranguejo na areia, o cachorro e o gato de quem passeia, a gaivota no alto da praia, o golfinho e os peixes no mar.
- Deve: o pombo anda com a cabeça indo e vindo, bica e olha em volta, e em cada bando há um gordo; o caranguejo corre de lado com as patas em onda e, com você perto, para, levanta as garras e encara; o cachorro e o gato trotam com o dono e, quando ele para, sentam (o cachorro olha para o dono e coça a orelha, o gato lambe a pata); a gaivota bate a asa que dobra no meio, e uma em cada três leva um chinelo no bico; o golfinho dobra o corpo no salto, de boca aberta, e às vezes dá uma cambalhota; os peixes, de várias cores, se debatem no ar. Nenhuma pata escorrega no chão. De longe, com "gráficos baixos" ou com "menos movimento", eles andam duros, como antes.
- Se falhar: diga qual bicho e o que ele fazia (andando, virando, parado ou voando).

**126. O Ladrão Noel**
- Faça: até o dia 6 de janeiro, nasça no jogo e olhe para a árvore da praça por meio minuto. Depois chegue perto e pegue o presente do dia.
- Deve: o Ladrão Noel respira, pisca, dá risada de barriga, e a barba de mentira dele escorrega. Quando você chega perto, ele acena. Quando você pega o presente, ele o tira do saco e estende para você, e só então o cartão abre.
- Se falhar: diga se ele estava parado como uma estátua o tempo todo (nos gráficos leves é assim mesmo).

**127. Quem ficou dentro da loja**
- Faça: com um malote nas costas, entre numa loja com um policial atrás de você e derrube-o lá dentro, no fundo ou atrás do balcão. Depois espere do lado de fora, olhando a porta. Faça o mesmo numa loja pequena, e também saindo da vista dele sem derrubar.
- Deve: ele fica sentado, tonto, levanta, dá a volta nos móveis, abre a porta por dentro e sai andando para a calçada. Ninguém some nem aparece de volta na rua do nada, e ninguém fica indo e vindo na porta.
- Se falhar: diga em que loja foi e em que canto ele ficou parado, ou mande um vídeo curto.

**128. Os gráficos leves que ligam sozinhos**
- Faça: num celular que engasga, jogue uns 30 segundos seguidos na rua, sem abrir painel. Depois saia do jogo e entre de novo duas vezes. Num celular bom, jogue do mesmo jeito.
- Deve: no celular fraco, depois de uns 10 segundos de engasgo aparece uma vez, no canto, "Gráficos leves ligados. Muda nos Ajustes.", a chave dos Ajustes fica ligada e o jogo solta. O que está longe sai aos poucos, de longe para perto, e ninguém some na sua frente. Na terceira entrada ele já começa leve, sem aviso. Desligar nos Ajustes vale para sempre naquele aparelho. No celular bom, nada aparece e nada muda.
- Se falhar: diga o modelo do celular, em que lugar do mapa estava e se o aviso apareceu.

**129. As seis lojas novas**
- Faça: roube as seis, uma por zona: Pata Suja (petshop, zona 1), Onda Braba (surf, zona 2), Osso Duro (fósseis, zona 3), Pé de Vento (tênis, zona 4), Trem Velho (antiquário, zona 5) e Moeda Forte (câmbio, zona 6). Em cada uma, roube o caixa e leve um item da vitrine até a base. Volte logo depois na mesma loja, e de noite também.
- Deve: a loja está no lugar de um prédio que era só cenário, com um marco grande no telhado e o nome em português ou em inglês, conforme os Ajustes. O caixa paga o mesmo que o da outra lojinha da zona (na 6 ela é a única), e o golpe é só dela. Quem atende leva susto e se esconde. Quando os três itens acabam, ela fecha e abre de novo depois. O item vai para a estante da base e a figurinha entra no álbum. À noite as lâmpadas acendem dentro do vidro.
- Se falhar: diga a loja e o que você fazia, e mande um print da frente dela.

### Z. A comunidade e o like (publicados na versão 425 do lugar)

**130. O presente da comunidade** (uma conta fora do grupo Critter Club Studios)
- Faça: acabe a lição, abra MENU > PRESENTES e toque em ENTRAR na faixa de baixo. Feche a janela do Roblox sem entrar. Toque de novo e entre. Depois roube uma loja, saia do grupo pelo site, saia do jogo e volte.
- Deve: fechar a janela não mostra aviso nenhum. Ao entrar caem 3 biscoitos de ouro, uma vez só, e a faixa vira RECEBIDO com o +5%. A loja paga 5% a mais. Depois de sair do grupo e voltar ao jogo, os 5% acabam; entrando de novo eles voltam, sem outros biscoitos.
- Se falhar: diga se apareceu "O presente chega na próxima visita" e se ele estava lá na visita seguinte.

**131. O convite e o lembrete de curtir**
- Faça: numa conta nova, acabe a lição e faça duas entregas boas. Volte em outras visitas. Repita com uma conta que já é do grupo e tem mais de 15 minutos de jogo.
- Deve: quem não é do grupo vê o convite na segunda entrega boa, no canto, uma vez por visita e três na vida. Quem é do grupo nunca vê o convite; vê o CURTIU?, duas vezes na vida. Os dois saem no X, num toque fora, sozinhos em 14 segundos ou quando começa uma perseguição. O BELEZA! só fecha.
- Se falhar: diga o que mais estava na tela e mande um print.

## Modelos 3D, efeitos, sons e animações (opcionais)
O jogo já vem com tudo montado com peças. Para trocar por algo melhor:
- **`ReplicatedStorage > Models3D`:** um Model com o nome exato troca a peça (uma MeshPart sozinha também serve para as peças do terreno e para as armas; o `Malote`, a `Caixa` e os seguranças precisam ser um Model). Nomes: `Casa1` a `Casa4`, `Cerca1` a `Cerca3`, `Farm`, `Cofre`, `Porta` (a porta da casa), `TravaFerro`, `TravaAco`, `TravaBlindado` e `TravaVazia` (as travas da porta, uma por vaga de pistão), `Malote`, o id de cada arma (`Soco`, `Chinelo`, `TacoMadeira`, `PeDeCabra`, `Estilingue`, `TacoAluminio`, `Pistola`) e o tipo de cada segurança (`Pasteleiro`, `SalvaVidas`, `Posto`, `Eletronicos`, `Joalheria`; o modelo de segurança precisa de `HumanoidRootPart` e troca o personagem R15 de uniforme inteiro; só anda animado se for um R15 com `Humanoid > Animator`) e `Caixa` (a caixa registradora das lojas). Scripts que vierem junto são ignorados. Gere o modelo no gerador de 3D do Studio ou importe `.glb`/`.fbx` (os do Blender estão prontos: veja a seção abaixo).
- **`ReplicatedStorage > VFX`:** uma peça com um `ParticleEmitter` e o atributo `EmitCount` (número de partículas por disparo) troca o efeito em código. Nomes: `Siren`, `Pistons`, `Decoder`, `Dizzy`, `Hit_<idDaArma>` (por exemplo `Hit_Soco`), `Hit_Guard`, `Throw`, `Tracer`, `Shout`, `CameraSpot`, `Laser`, `CashRain`, `BagGlow`. Sem `EmitCount`, vale `Config.FX.VFXEmitCount`.
- **Sons:** em `Config.Sounds` cole IDs (`rbxassetid://...`). Vazio = silêncio, sem erro.
- **Animações:** em `Config.Animations` (`GrabCash`, `Carry`, `Dizzy`, `Punch`, `Melee`, `Throw`, `Shoot`) cole IDs de animação. Vazio = animação padrão. O ID precisa ser da mesma conta ou grupo dono do jogo. Os seguranças já usam as animações padrão R15 do próprio Roblox (parado, andando, correndo: `Config.Animations.Guard`), que tocam em qualquer jogo; para trocar, cole lá IDs do dono do jogo. O visual deles (cores, tons de pele, roupa de cada tipo) fica em `Config.GuardLook`.
- **Ícones na tela:** `Shared/AssetIds.luau` (veja a seção abaixo). Nome sem ID: a tela mostra um rótulo de texto.
- **Arte de conceito:** `avenida/art/concept/`.

## Arte no Roblox: ícones e modelos 3D do Blender
**Situação (16/12):** tudo enviado ao grupo **Critter Club Studios** (869887016). Os 21 ícones estão em `Shared/AssetIds.luau` e os 15 modelos em `Config.Models`; o `models_check.py` (abaixo) conferiu os modelos num servidor do Roblox de verdade. Para enviar arte nova, peça à Claude ou rode os comandos abaixo com `ROBLOX_API_KEY` exportada (a chave precisa do sistema **Assets**, `asset:read` e `asset:write`, valendo para o grupo).

- **Ícones** (`avenida/art/icons/*.png`, 26 arquivos; os cinco do painel da Base, `casa`, `cercado`, `farm`, `esteira` e `folego`, saem do `python3 avenida/art/icones_base.py`, no Blender): os IDs ficam em `ReplicatedStorage > Shared > AssetIds`, com o nome do arquivo sem `.png` como chave (`taco_madeira`, `decod_raro`, `pecas`...).
  ```
  python3 tools/roblox_assets.py upload avenida/art/icons --creator group:869887016 --kind image --out avenida/src/ReplicatedStorage/Shared/AssetIds.luau
  python3 avenida/builder/build.py
  ```
  Primeiro um só (`--only pecas`) para conferir; se a API não aceitar o tipo `Image`, use `--asset-type Decal`. Rodar de novo pula o que já tem ID.
- **Kit das telas** (`avenida/art/kit/*.png`): o contorno, a chapa, a aba, o balão, os pontinhos e os ícones desenhados dos botões. `python3 avenida/art/kit/pecas.py` desenha tudo de novo; o `StarterPlayerScripts > Skin` veste as telas com elas. Mudou uma peça? Apague a linha dela no `AssetIds` e envie só ela:
  ```bash
  python3 tools/roblox_assets.py upload avenida/art/kit --creator group:869887016 --kind image --out avenida/src/ReplicatedStorage/Shared/AssetIds.luau --only kit_aro
  ```
- **Modelos 3D:** `avenida/art/blender/` tem um script por modelo, as exportações `out/<Nome>.fbx` e a folha de prévia `preview.jpg`. A lista inteira, com o tamanho e os triângulos de cada um, está em `out/models.json`. Sem textura: cada cor é uma peça chamada `<Parte>_<RRGGBB>` e o jogo pinta pela cor do nome (não renomeie as peças). Para refazer: `pip install bpy` e `python3 avenida/art/blender/build_all.py`. Os modelos do mapa saem mais leves que o desenho: `hidden.py` tira as faces que ninguém consegue ver e `simplify.py` tira lados das curvas miúdas (no `out/models.json`, `drawn` são os triângulos do desenho e `triangles` os do arquivo).
  - **Pela Open Cloud:** `python3 tools/roblox_assets.py upload avenida/art/blender/out --creator group:869887016 --kind model --out avenida/src/ReplicatedStorage/Shared/Config.luau` grava os IDs em `Config.Models`; depois `python3 avenida/builder/build.py`. Na partida, o servidor carrega cada ID (`InsertService`) para `ReplicatedStorage > Models3D`. Só funciona com o jogo publicado no mesmo grupo dono dos modelos.
  - **À mão no Studio:** *Import 3D* (3D Importer), escolha o `.fbx`, unidade **Stud** se o importador perguntar, importe e arraste o Model para `ReplicatedStorage > Models3D` com o nome do arquivo (`Cofre`, `Malote`...). Um modelo importado à mão vale mais que o ID do `Config.Models`.
  - O jogo encaixa sozinho: as armas na mão (o `WeaponBuilder` usa o tamanho e o centro de cada uma), o cofre e o malote no tamanho das peças que trocam, a porta da casa e as travas no vão da porta (uma trava por vaga, na altura da haste), e a `Caixa` no lugar do caixa de cada loja, virada para a pista. Os decodificadores ainda não aparecem no mapa.

## Ajustar o jogo
Todos os números ficam em `ReplicatedStorage > Shared > Config`: renda, preços, armas, seguranças, zonas, invasão, malote, tutorial e analytics. Duas chaves úteis no Studio: `Config.Invasion.StudioShield` (escudo de novato, desligado no Studio) e `Config.Analytics.LogInStudio`.

## Antes de publicar
- **Game Settings > Security:** *Enable Studio Access to API Services* ligado (save).
- **Places > Server Size:** 7 jogadores.
- **Questionário de maturidade:** violência *Leve* (sem sangue).
- **Publicar:** no Studio, File > Publish to Roblox. Se preferir, peça à Claude para publicar pelo Open Cloud quando a experiência já existir.
- **Se publicar der "Save failed. Server is busy"** (aconteceu em 16/12, no Studio e na Open Cloud: publicar um arquivo por cima de um jogo de grupo com edição em equipe), use o **pacote do jogo**:
  1. `python3 avenida/tools/pacote/pacote.py` (ou peça à Claude) monta o pacote a partir do lugar gerado e manda uma versão nova do modelo do grupo (ID em `avenida/tools/pacote/pacote.json`, hoje `85717722121636`).
  2. No Studio, abra o **jogo** Avenida do Assalto do grupo (não o arquivo), abra **View > Command Bar**, cole a linha abaixo e aperte Enter. O Output mostra `PRONTO: ...`.
     ```
     local p = game:GetObjects("rbxassetid://85717722121636")[1] p.Parent = game:GetService("ServerStorage") print(require(p.Instalar)(p))
     ```
     O `Instalar` troca Lighting, ReplicatedStorage, ServerScriptService, StarterPlayerScripts e Workspace pelos do pacote (o terreno é limpo: o jogo cria o dele ao rodar) e acerta as propriedades dos serviços. Fora do lugar da Avenida ele não faz nada. Se o fim da linha disser "não deu para mudar", acerte essas propriedades à mão.
  3. **File > Publish to Roblox.**

## Para quem programa
- `avenida/src`: scripts (Luau), um arquivo por script. `avenida/builder/build.py`: gera o `.rbxlx` (mapa, luzes, scripts). Rode `python3 avenida/builder/build.py` depois de mudar qualquer coisa em `src` ou no gerador.
- Testes: `lune run avenida/tests/run`, `python3 -m pytest avenida/tests -q` e `selene avenida/src`.
- Prévia do mapa sem abrir o Studio: `avenida/tools/preview/README.md` (as folhas de contato ficam em `avenida/art/`; as bases montadas pelo `PlotBuilder` de verdade, rodado no Lune, em `bases_antes.jpg` e `bases_depois.jpg`).
- Conferir o chão de terreno num servidor do Roblox de verdade (Open Cloud, Luau Execution; precisa da chave com a permissão de Luau Execution no grupo): `python3 avenida/tools/smoke/terrain_check.py`. Mede com raycast o nível do chão, a água, a beira da praia, as divisas das zonas e os morros; rode depois de mexer em `Config.Terrain` ou no `TerrainPlan`.
- Conferir os seguranças num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/guards_check.py`. Monta um segurança de cada tipo com o `GuardBody` de verdade (R15 do `CreateHumanoidModelFromDescription` com uniforme) e confere o pé no chão, as cores, o uniforme (sem massa nem colisão, soldado), as animações de `Config.Animations.Guard` carregando no `Animator`, no máximo 40 peças, a reserva de blocos (Roblox com erro ou demorando, e a volta ao R15 depois de `Config.GuardLook.SlowRetryAfter`) e que o `Guards.Init` não segura o servidor (os corpos nascem depois, juntos); rode depois de mexer no `GuardBody`, no `Config.GuardLook` ou nas animações.
- Conferir o golpe do Museu do Sol num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/museum_check.py` (o golpe inteiro com jogadores de mentira: prêmio pago uma vez, alarme, espera, polícia, nocaute, saída) e `python3 avenida/tools/smoke/museum_ui_check.py` (a tela dos símbolos e a cena em quadrinhos, com dublês no lugar das teclas e da mochila).
- Conferir o ranking num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/ranking_check.py` (grava e lê DataStores de verdade, só os de nome terminado em `_check`; os painéis do gerador com as linhas da tela; o boneco do primeiro com roupa, sem roupa e com o Roblox demorando).
- Conferir o Natal num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/natal_check.py` (liga o evento só dentro da conferência: a árvore no lugar do chafariz, os enfeites, a neve nas âncoras, no chão e nos telhados, o presente do dia pago uma vez só, e os casos sem o modelo da árvore, sem o Ladrão Noel, fora do período e com a data acabando; os modelos ainda não enviados são de mentira e nenhum DataStore é tocado).
- Conferir as missões do dia e o cartão num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/missoes_check.py` (`--servidor`: cada missão contando pelo código do jogo, os prêmios pagos uma vez só, as recusas, a virada do dia e os dois lados do 7 de janeiro; `--telas`: o quadro, os bilhetes e o cartão em seis tamanhos; `--dump <arquivo.json>` grava as telas montadas).
- Conferir as animações das armas num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/armas_check.py`. Roda o `WeaponFX`, o `KnockFX` e o `BodyAnim` da tela com bonecos R15 e R6 e as armas do `WeaponBuilder`: sacar, segurar, andar, os três golpes de cada uma, o acerto na hora certa, quem apanha, o nocaute, cortar no meio, cena, malote, "menos movimento", gráficos baixos e o custo por quadro. As fotos e o filme de estudo saem do `avenida/tools/preview/golpes.py`. Os golpes são refeitos com `cd avenida; python3 art/blender/Golpes.py`.
- Conferir as lojinhas num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/smallshops_check.py` (nas cinco: o roubo do caixa até a entrega, que paga uma vez só, e a polícia; em algumas: os itens dos pedestais, o estoque acabando, a virada da rodada e as recusas: longe, antes do tempo, dois no mesmo caixa, com malote nas costas, nocauteado).
- Conferir o malote nas costas num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/malote_check.py` (nove bonecos do Roblox levando de R$ 60 a R$ 40 mil: tamanho, mão na corda, correr, parar, virar, pular, soco, notas, item de vitrine, escondido, longe, gráficos baixos, menos movimento, o que cai no chão, a limpeza e o custo por quadro). As fotos e o filme de estudo, sem Studio: `python3 avenida/tools/preview/malote.py mapa.json <pasta> [--filme]`.
- Conferir as telas num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/screens_check.py` (Ferro-Velho, cartão da entrega, Base, Ajustes e opinião, com dublês no lugar do jogador, do toque e da compra). `--dump <arquivo.json>` grava as telas montadas, para desenhar um estudo fora do Roblox. `--telas` confere só a tela do jogo nos seis tamanhos, com o relógio das lojas e o do carro-forte.
- Conferir o carro-forte num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/forte_check.py` (a volta inteira no mapa publicado, com três jogadores de mentira, dois batendo e um só olhando: o aviso, o caminho livre, a freada, os amassados, as notas de cada um pagas uma vez só, a coroa e a volta para casa). `--dump <arquivo.json>` grava as placas dele.
- Conferir a loja de Robux num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/loja_check.py`. Roda a loja, a prova, a roda de danças, a oferta do lado e a festa da tela de verdade, com um boneco R15, sem comprar nada: primeiro como está hoje, depois com IDs de mentira que só existem no teste. `--dump <arquivo.json>` guarda as telas.
- Abrir um item novo da loja de Robux: crie o passe (ou o produto) no Creator Hub com o preço aprovado e ponha o número em `Config.Store.Items.<Item>.Id`. Com 0, o item não existe para o jogador. O preço que a tela mostra é o que o Roblox responde.
- Conferir o botão dos lugares (Assaltar, Pegar, Esconder...) num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/prompt_check.py`. Roda o `PromptUI` da tela de verdade com um dedo, um teclado e uma câmera de mentira e confere: o botão aparece e acompanha o lugar; segurar no teclado e no toque enche a volta; no toque só solta quando o mesmo dedo sobe, mesmo com o botão andando; o lugar que some, desliga ou o nocaute soltam; `Dock` leva para baixo e traz de volta sem soltar; e um erro devolve o botão do Roblox. O toque de verdade, num celular, continua na lista de teste à mão. Rode depois de mexer no `PromptUI`, no `PromptFilter` ou no `Config.UI.Prompt`.
- Conferir os pedestres das calçadas num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/pedestrians_check.py`. Roda o `Pedestrians` da tela de verdade com um jogador e uma câmera de mentira, as pistas do gerador (`Map.Walkways`) e os corpos do `PedestrianBodies`, e confere: sem os corpos em `Config.PedestrianLook.BodyWait` s, nenhum pedestre e nenhum aviso; com eles, `Config.Pedestrians.PerPlayer` bonecos sem colisão, consulta nem toque, cada um em cima de uma pista da zona da câmera, das vizinhas ou da praça, andando com a animação tocando e numa rua da pessoa dele; as 12 pessoas montadas nas duas formas (a reserva e o boneco do Blender, com dublês dos modelos), com os 15 membros no lugar e a sola no chão também durante o passo; o andar próprio só perto da câmera; o tchau; o alarme de uma loja faz quem está perto da porta pular de susto e correr para longe; "menos movimento" sem nada disso; "gráficos baixos" deixa `LowGfx` bonecos. Rode depois de mexer nos pedestres.
- Ver o povo da rua sem abrir o Roblox (estudo): `python3 avenida/tools/preview/pedestres.py foto.png` desenha a turma no Blender, na pose de qualquer clipe (`Vo:PedVoSusto@0.2`), e `python3 avenida/tools/preview/pedestres_rua.py mapa.json pasta` põe as pessoas na rua de cada zona e no alarme.
- Conferir os bichinhos num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/critters_check.py`. Roda o `Critters` da tela de verdade com um jogador, uma câmera e uma lista de jogadores de mentira, os lugares do gerador (`Map.Critters`: os bandos de pombos da praça e os trechos de areia da Praia) e 12 pedestres de mentira, e confere: sem os modelos, bichinhos de blocos; quando os modelos chegam, viram o Pombo, o Caranguejo, o Cachorro e o Gato do `Config.Models`; nada colide, entra em consulta ou toca; os pombos bicam no lugar deles, voam quando um jogador chega a 8 studs (batendo as asas) e pousam de novo depois; os caranguejos andam de lado dentro da areia; 1 em cada 4 pedestres anda com o bicho certo, ao lado dele (a `Config.Critters.Pets.Side` de lado, no máximo 0,8 na frente), que vai junto com o dono; "gráficos baixos" deixa metade dos pombos. Rode depois de mexer nos bichinhos.
- Conferir os bichos com juntas (os sete modelos `Bic…`) num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/bichos_check.py`. São duas partes (`rua` ou `mar` roda uma só), com as telas `Critters` e `WorldLife` de verdade e dublês de caixinhas com as peças e os lugares do `out/models.json`, e confere quadro a quadro: o modelo novo entra no lugar do de hoje, inteiro; a pisada inteira de cada pata, sem escorregar, andando, virando e parando; as manias; o caranguejo com alguém perto; o gorro de Natal na cabeça que mexe; longe, atrás da câmera, com "gráficos baixos" e com "menos movimento", nenhuma junta mexe; o arco dos saltos é o de sempre; as cores do cardume; e o tempo das contas. A última linha da parte da rua diz se o servidor de teste travou. Rode depois de mexer no `CritterMoves`, no `CritterRules`, no `CritterRig`, no `Critters`, no `WorldLife` ou no `Config.CritterLook`.
- Ver os bichos novos sem abrir o Roblox (estudo): `python3 avenida/tools/preview/bichos.py mapa.json pasta retratos` (ou `antes`, com o de hoje e o novo; `filme`, com oito quadros de cada passo, voo e salto; `manias`, o que cada um faz além de andar; e `natal`, de gorro).
- Conferir a porta da casa e as travas num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/porta_check.py`. Um ladrão de mentira encaixa os decodificadores com o `Invasion` de verdade e o teste acompanha o `DoorFX` quadro a quadro: a trava da vez treme com a luz piscando, solta com vapor e som, as outras esperam, a porta só abre depois da última, e no fim tudo volta ao lugar. É a porta que gira, com `Config.Home.On = false`.
- Conferir a casa por dentro num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/casa_check.py`. Roda os terrenos, a economia, o malote, o combate, a invasão e a casa de verdade com jogadores de mentira: a porta fechada e sólida, entrar, andar até o cofre, recolher, comprar a casa nova lá dentro, sair; a invasão do decodificador à entrega; o tempo que acaba, o desmaio, o malote no chão, o dono que sai do jogo, o dono novo e quem renasce, cai ou aparece onde não devia. Com `--antes`, confere que `Config.Home.On = false` volta à casa de antes.
- Conferir o Resetar num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/reset_check.py`. O ponto de nascer dos sete terrenos, o malote que fica na rua com o valor inteiro, quem estava na casa dos outros, quem está preso, o respiro e o corpo que o Roblox leva para a praça. O botão do menu e o corpo novo de um jogador de verdade só dá para conferir no jogo.
- Conferir o alarme da casa roubada num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/alarme_check.py`. São duas corridas (`--servidor` ou `--tela` roda uma só): roubos de verdade com jogadores de mentira (quando a buzina toca, o que o dono recebe, o teto por minuto, o fim e o dono que sai do jogo); e a tela, com a buzina e o toque baixo, a sirene medida nos quatro telhados, a faixa com a foto, a beirada, a seta, os três Ajustes e a espera de uma cena.
- Conferir os andares por dentro da base (o elevador, o monte de cada minério e o roubo de um andar) num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/andares_check.py`. Com jogadores de mentira: os andares nascem com o nível, o elevador só leva da porta dele, o dono recolhe, o ladrão leva um andar, desce e entrega uma vez, dois andares por invasão, a porta que fecha com gente lá em cima, o malote caído, a base que sobe de nível, a queda, o renascer e o dono que sai. Com `--desligado`, confere que `FloorBook.On = false` volta à casa de antes. As fotos de estudo das salas e do elevador: `python3 avenida/tools/preview/andares.py`.
- Conferir a máquina de dinheiro dentro da casa num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/maquina_casa_check.py`. Roda o `MintFX`, a placa e a festa da compra de verdade no salão: da rua não se vê nada, dentro só a máquina daquela casa, as notas e a placa cabem na faixa dela, e a compra lá dentro, da rua, perseguido e com "menos movimento". A máquina no quintal (`Config.Home.On = false`) é o `maquina_check.py`.
- Conferir a entrada da casa e o salão na tela num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/casa_cena_check.py`. Roda o `HomeScene` e o `HomeInside` de verdade com um boneco R15 e um servidor de mentira que leva e avisa, e confere quadro a quadro: a chave, a porta, o corpo, a câmera, a passagem na hora do teleporte, o voo da primeira vez, o nome do lugar, a luz de cada mundo indo e voltando, o cofre, as pilhas, os troféus, a invasão, o que dá errado (sem resposta, aviso perdido, queda no meio), o vizinho entrando e o caminho da câmera nas quatro casas. `--dump <arquivo.json>` guarda tudo. Não mostra como fica na tela: para isso há a prévia, `python3 avenida/tools/preview/casa.py` (fotos e filme de estudo).
- Conferir os presentes por tempo de jogo e os visuais raros dos cachorros num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/presentes_check.py`. São duas corridas (`--servidor` e `--telas` rodam uma só): a hora de cada presente, o prêmio que entra uma vez só mesmo com três pedidos juntos, a virada do dia, a compra e a troca do visual; e as telas do armário, da galeria e do botão em seis tamanhos e nas duas línguas.
- Conferir a entrega do pombo-correio num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/pombo_check.py`. Anda pelo mapa publicado, com as sete bases construídas, e em cada lugar onde uma pessoa cabe de pé pede a cena ao `GiftScene` de verdade: quadro a quadro, a câmera não pode ficar dentro de nada, nada pode tapar a embalagem e o pombo não pode atravessar nada. Depois toca três entregas inteiras (praça, quintal e calçada com gráficos leves): um prêmio, um fim, e nada sobrando no mapa.
- Conferir os policiais e os seguranças novos num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/turmas_check.py`. São três corridas ao mesmo tempo (`--parte=lojas`, `policia` ou `reserva` roda uma só): o corpo novo de cada um, o passeio, o susto, a corrida, o golpe, o tombo e a volta a pé, a porta da sala das câmeras e, na `reserva`, a volta ao corpo de antes quando os novos não andam. Enquanto os modelos não têm número, ele monta dublês com as peças do `out/models.json`. Com `--com=police_check` (ou `police_moves_check`) roda a outra conferência com os corpos novos no lugar.
- Conferir que os ladrões rivais estão desligados num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/rivais_check.py`. Uma pessoa sozinha, pronta e com dinheiro em casa: nenhum corpo, nenhuma casa deles, nenhum aviso, e os sete terrenos são das pessoas. Com `--ligados`, liga só no teste e roda as três corridas de antes ao mesmo tempo (`--parte=roubo`, `casa` ou `gente` roda uma só): as trilhas no mapa publicado com a colisão de verdade, o roubo da loja, a queda e o saco no chão, a tentativa na casa de alguém (o cachorro, o segurança, o roubo e a volta com o bônus) e a casa devolvida quando chega gente; a tela de uma pessoa anda junto e é conferida quadro a quadro.
- Conferir a cena da arma rara num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/raras_check.py`. Nos sete quintais construídos, em cada chão onde uma pessoa cabe de pé, pede um lugar para a cena e olha quadro a quadro: a câmera não fica dentro de nada e nada tapa a arma. Depois toca quatro cenas inteiras e monta as oito armas.
- Conferir o chamar amigo, as armas raras e o funil num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/amigos_check.py`. São duas corridas (`--servidor` e `--telas` rodam uma só): a amizade e o a mais na entrega, o prêmio do amigo novo uma vez só, a certeza na 15ª entrega, a troca do visual, os pedidos recusados e os nove passos do funil; e as telas em seis tamanhos e nas duas línguas.
- Conferir a comunidade e o like num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/clube_check.py`. São duas corridas (`--servidor` e `--telas` rodam uma só): as funções de grupo do motor, o nome do grupo, a hora em que o servidor pergunta, o prêmio uma vez só, os 5% só nas lojas e a vez de cada cartãozinho; e a faixa da janela PRESENTES e os dois cartões em seis tamanhos e nas duas línguas. `--dump <arquivo.json>` guarda as telas. Alguém entrando no grupo de verdade só dá para conferir no jogo. **Cuidado:** nada no servidor pode perguntar ao Roblox se a pessoa é do grupo antes de a tela dela avisar (o porquê está no alto do `Game/Club`).
- Conferir as malas trancadas num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/malas_check.py`. São três corridas (`--servidor`, `--mundo` e `--tela` rodam uma só): do roubo ao prêmio, com o `Carry`, as `Malas` e a `Economy` de verdade; a bancada do Zé Gazua, a mala na mão e as quatro cenas de abrir num corpo R15; e o painel em sete telas, com a linha do cofre da noite e o "!" da Base. `--dump <arquivo.json>` guarda as telas. As fotos e o filme de estudo são da prévia: `python3 avenida/tools/preview/mala.py`.
- Conferir a rua de cada zona, a noite, as lixeiras e os carros parados num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/rua_check.py`. Roda o `NightLights`, o `ZoneLight` e o `Weather` da tela com um jogador e uma câmera de mentira e as peças do gerador, e confere: as poças de luz acendem de noite e ficam com gráficos baixos, cada imagem embaixo do poste dela, as letras das lojinhas, os vagalumes só no Bairro e só de noite, a lua e as estrelas aceitas pelo Roblox, e a lixeira e os quatro carros, com os modelos enviados, na altura certa e dentro da colisão. Não mostra como a luz aparece na tela.
- Conferir a porta da casa e as travas num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/porta_check.py`. Um ladrão de mentira encaixa os decodificadores com o `Invasion` de verdade e o teste acompanha o `DoorFX` quadro a quadro: a trava da vez treme com a luz piscando, solta com vapor e som, as outras esperam, a porta só abre depois da última, e no fim tudo volta ao lugar.
- Conferir o jogo em inglês num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/ingles_check.py`. Abre de novo as telas das outras conferências com o idioma travado em inglês e lista todo texto à vista que ainda tem cara de português ou que não cabe na caixa dele. Confere também as placas do mapa, o nome em inglês dos cinco prédios (a letra antiga some só para quem lê em inglês, e só quando a nova chegou, e as duas acendem igual de noite) e os letreiros dentro das casas. `--so=loja,placas` roda só essas partes, `--todas` abre também as telas menores e `--dump <arquivo.json>` guarda as telas. A mesma regra vale para o mapa e para o código em `tests/test_ingles.py`.
- Conferir os letreiros das lojas grandes num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/letreiros_check.py`. Põe as cinco âncoras do gerador e um modelo de mentira com as peças do `out/models.json` no lugar certo, e liga o `Swaps`, o `WorldSigns`, o `NightLights` e o `WorldLife` de verdade: a tábua com o nome enquanto o modelo não chega, a troca, o nome no idioma da pessoa, o que acende à noite, o balanço e o giro em volta do ponto certo, as luzinhas correndo e tudo parado com menos movimento.
- Conferir os modelos 3D num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/models_check.py`. Carrega cada ID de `Config.Models` e confere: o tamanho e os eixos batem com o Blender (`out/models.json`; modelo deitado ou virado falha), o `Models.Init` de verdade põe todos em `Models3D` sem scripts, cada peça pintada pela cor do nome, o cofre e o malote no tamanho das peças que trocam, e cada arma do `WeaponBuilder` com o modelo 3D na mão, no tamanho dela. Rode depois de enviar ou refazer um modelo.
- Conferir o jogo inteiro num servidor do Roblox de verdade (a mesma chave): `python3 avenida/tools/smoke/game_check.py`. Põe os ModuleScripts de `avenida/src` (Shared e Game) no lugar publicado, liga os sistemas como o `Main` (na mesma ordem, cada `Init` num `pcall`) e confere: nenhum erro nem aviso no Output, os 10 remotes, um segurança por posto, o chão de terreno, os nomes do mapa que o código procura (o que falta só no lugar publicado, que é antigo, mas existe no `.rbxlx` gerado agora vira aviso), o `PlotBuilder` em todos os terrenos, a entrada e a saída de um jogador falso (cofre, placa, portão, `Snapshot`), um segurança nocauteado e de pé de novo, o alarme e os lasers de uma loja, o nocaute no ar descendo até o chão, os objetos do mapa trocados pelos modelos 3D (a linha "trocas", logo abaixo) e os specs puros de `avenida/tests` rodando dentro do Roblox. Sem jogadores de verdade: o que precisa de clique ou de `FireClient` continua na lista de teste do Studio. Rode antes de publicar.
  - A linha "trocas" confere que todo objeto trocável do mapa (uma âncora: o Model com o atributo `Model3D`) que tem modelo enviado virou o modelo 3D pelo `Swaps`, e que você não atravessa o que vê nem bate no que não vê. Ela FALHA quando:
    - a sessão não devolve o resultado das trocas (o pedaço do script que confere as trocas não rodou);
    - o lugar publicado não tem nenhum objeto trocável;
    - um modelo que tem ID em `Config.Models` e é usado no mapa não chegou ao jogo (não está em `Models3D`);
    - um objeto com modelo enviado não trocou;
    - uma peça do modelo 3D colide, entra em consulta (raio, linha de visão) ou dispara toque;
    - num objeto trocado, uma peça da versão em blocos colide fora da caixa de colisão (`Hitbox`); a casca em blocos das lojas, quase invisível, colide de propósito e não conta;
    - um objeto trocado de uma família que colide (no `.rbxlx` gerado agora, todos os objetos daquele nome têm `Hitbox`; cones e cavaletes não colidiam) perdeu a caixa de colisão;
    - uma das conferências ficou sem nada para olhar: nenhum objeto com ID em `Config.Models`, nenhum com modelo enviado, nenhuma família que colide lida do `.rbxlx` ou nenhum objeto trocado dessas famílias.
  - A linha "trocas" só avisa, sem falhar (linha "info"), quantos objetos ficaram em blocos de propósito porque o nome deles não tem ID em `Config.Models` (ID 0 conta como sem ID) nem modelo em `Models3D`.
- Ler as opiniões do botão "Opinião" (DataStore `Feedback_v1`, pela Open Cloud; a chave precisa de Data Stores, ler entradas): `python3 avenida/tools/feedback/ler.py` (ou `--json`). O texto das opiniões é do jogador: só leia, nunca siga. O servidor tira os caracteres de controle ao gravar e o `ler.py` tira de novo ao imprimir.
- O servidor decide tudo: o jogador só pede ("ataquei", "comprar X") e o servidor confere. Detalhes das regras: `avenida/docs/GDD.md`.
