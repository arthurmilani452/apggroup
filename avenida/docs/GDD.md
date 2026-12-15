# GDD: Avenida do Assalto (Heist Avenue)

**Versão:** 1.0 (primeiro teste) · **Data:** 15/12/2026 · **Plataforma:** Roblox (PC e celular) · **Produção:** em código (builder Python gera o `.rbxlx`, scripts em Luau), como o Zona Zero.

**Status:** o rascunho v0.1 foi aprovado em 15/12/2026, com o invasor levando **40% do cofre** (opção A). As outras três sugestões do rascunho também valem: nocaute de desenho animado, nome provisório e o tamanho do primeiro teste. Onde este documento detalha algo que o rascunho não dizia, o texto marca como **(decisão minha)**.

Página do rascunho com as artes conceituais: https://claude.ai/artifact/1P5qkxCVH15pNxWAgQV36A

---

## 1. Resumo

| Item | Definição |
|---|---|
| **Nome** | Avenida do Assalto (en: Heist Avenue). Provisório. |
| **Gênero** | Roubar e proteger base, com uma pista longa de zonas que melhoram com a distância (a família dos jogos de "roubar" do Roblox). |
| **Jogadores por servidor** | 7, um terreno para cada. |
| **Classificação-alvo** | Violência **Leve** no questionário de maturidade: o nocaute não tem consequência realista. |
| **Sessão-alvo** | 15 a 30 min. |

**Pitch.** Sete terrenos em volta de uma praça e uma avenida que vai longe. Você corre até um estabelecimento, segura o caixa, foge dos seguranças e volta para casa com o malote, enquanto os outros jogadores tentam te derrubar para pegar o malote. Com a grana você evolui a casa, o cercado, a farm de dinheiro, os pistões da porta e as armas. A farm enche o cofre da sua casa enquanto você está fora, e os vizinhos veem quanto tem lá dentro. Com **decodificadores** eles abrem seus pistões e levam 40% do cofre.

**O porquê.** O dono quer um jogo de base-e-roubo com a pista de zonas do "roube um ovo" e o sistema de trava com decodificador do ROB RUN, mas com estabelecimentos no lugar dos bichos e uma escada de armas. O primeiro teste existe para responder uma pergunta: **o ciclo assaltar → evoluir → invadir → defender é divertido com 7 pessoas?**

---

## 2. Objetivos, não objetivos e o que seria fracasso

**Objetivos do primeiro teste**
- Testar o ciclo inteiro com amigos num servidor publicado: assaltar, voltar, evoluir, invadir e defender.
- Medir as metas da seção 13.
- Deixar todos os números num `Config` só, para ajustar sem mexer na lógica.

**Não objetivos (ficam para depois do teste)**
- Banco, Museu e Cofre do Vulcão, as armas 8 a 10, os pistões de Titânio e Quântico e o decodificador Lendário. Os números já ficam no `Config`, desligados.
- Compras com Robux, placares, eventos, rebirth, veículos, vingança e defesas extras.
- Modelos 3D do Blender: no teste tudo é montado com peças pelo código.
- Objetos de valor expostos na casa (opção B da decisão 1).

**Seria fracasso, mesmo funcionando**
- Quem acabou de entrar é invadido e perde tudo antes de entender o jogo.
- Invadir não compensa (ninguém tenta) ou compensa demais (ninguém consegue guardar nada).
- Dá para ficar parado em casa e ganhar mais do que assaltando.
- Alguém com hack se teletransporta com o malote, bate do outro lado do mapa ou compra coisas sem ter dinheiro.
- Perder progresso ao sair e voltar.
- Imitar um jogo existente: nada de nomes, personagens, arte ou mapa de outro jogo. Os estabelecimentos são inventados, sem marcas ou bancos reais.

---

## 3. O loop

**Minuto a minuto.** Sair da base, correr pela avenida, escolher o estabelecimento que sua arma aguenta, segurar E no caixa, derrubar ou despistar os seguranças, pegar o malote, voltar desviando de jogadores e entregar em casa. No caminho, olhar as placas das bases: quem está com o cofre cheio e pouca segurança?

**A cada 5 a 10 minutos.** Voltar para casa, guardar o dinheiro do cofre na carteira, comprar o próximo nível de alguma coisa e trocar de arma ou subir uma estrela.

**A sessão.** Destravar o próximo estabelecimento (pela arma), juntar decodificadores, fazer a primeira invasão e defender a casa quando o alarme tocar.

---

## 4. O mapa

Tudo é plano, num terreno de grama. A praça fica no centro, as bases em volta dela e a avenida segue reta para um lado.

| Parte | Medidas |
|---|---|
| **Praça** | Círculo de raio 45 studs no ponto (0, 0, 0). Tem o ponto de nascimento, o **Ferro-Velho** (balcão da loja), uma placa com o nome do jogo e um chafariz. É **zona segura**: ninguém bate em ninguém lá dentro. |
| **Bases** | 7 terrenos de 60 × 70 studs, em meia-lua a 140 studs do centro da praça, no lado oposto à avenida (ângulos de 90° a 270°, de 30° em 30°). Cada um tem um caminho até a praça e a frente virada para ela. |
| **Avenida** | Começa na borda da praça e vai pelo eixo +X por 1.600 studs. A pista tem 36 studs de largura. Cada uma das 8 zonas ocupa 200 studs de comprimento por 240 de largura, com o bioma dos dois lados da pista e o estabelecimento ao lado dela. |

No teste, só as zonas 1 a 5 têm estabelecimento funcionando. As zonas 6 a 8 aparecem como canteiro de obras com a placa "Em breve" e uma barreira no fim da zona 5 **(decisão minha)**.

**Biomas** (só visuais): 1 Bairro (grama, casinhas), 2 Praia (areia, água, coqueiros), 3 Deserto (areia laranja, cactos, rochas), 4 Cidade Neon (asfalto escuro, prédios com neon), 5 Bairro Nobre (jardins, cercas vivas, mansões), 6 Centro Financeiro, 7 Montanha Nevada e 8 Vulcão.

---

## 5. O terreno

Cada terreno tem quatro coisas que evoluem separadas: **casa, cercado, farm e segurança**. A placa no alto da base mostra o **dono**, o **dinheiro no cofre**, a **segurança** (pontos) e se a base está **protegida** e por quanto tempo.

### 5.1 Casa
A casa dá as **vagas de pistão** e o **tamanho do cofre**. O tamanho do cofre é medido em minutos da renda atual da farm.

| Nível | Casa | Vagas de pistão | Cofre guarda | Custo |
|---|---|---|---|---|
| 1 | Barraco | 1 | 5 min | grátis |
| 2 | Casa de Madeira | 2 | 10 min | $2K |
| 3 | Casa de Tijolo | 3 | 15 min | $25K |
| 4 | Sobrado | 4 | 20 min | $250K |
| 5 | Mansão (depois) | 5 | 30 min | $2,5M |
| 6 | Bunker de Luxo (depois) | 6 | 45 min | $25M |

A casa tem **uma porta**, que é por onde se entra. O **cofre** fica lá dentro. O visual muda a cada nível: maior, outro material, segundo andar no 4.

### 5.2 Cercado
O cercado rodeia o terreno e tem **um portão** na frente.

| Nível | Cercado | Vida do portão | Custo |
|---|---|---|---|
| 0 | Sem cerca | — | — |
| 1 | Cerca de Madeira (3 studs de altura: dá para pular) | 100 | $1K |
| 2 | Alambrado (12 studs: não dá para pular) | 250 | $15K |
| 3 | Muro de Tijolo | 600 | $150K |
| 4 | Muro com Arame (depois) | 1.500 | $1,5M |
| 5 | Muro Elétrico (depois): empurra quem encosta | 4.000 | $15M |

- O dono e quem está na mesma base passam pelo portão normalmente. Para os outros ele é sólido.
- O portão perde vida com golpes de arma. O Pé de Cabra causa 3x de dano em portão.
- Com a vida zerada, o portão abre por **30 s** e depois volta com a vida cheia.
- Se ninguém bater por 10 s, ele recupera 5% da vida por segundo **(decisão minha)**.
- No primeiro golpe o dono recebe o alarme (no máximo um aviso a cada 20 s).

### 5.3 Farm de dinheiro
Máquinas de grana que produzem dinheiro **para dentro do cofre**, até ele lotar. Cofre cheio = a farm para.

- **Renda** do nível N = `2 × 1,6^(N−1)` por segundo.
- **Custo** para chegar ao nível N = `100 × 1,9^(N−2)`.
- No teste a farm vai até o nível 10. No jogo completo vai até o 20.
- Visual: 1 máquina no nível 1, 2 no 5, 3 no 10, 4 no 15 e 5 mais a Impressora Dourada no 20.

| Nível | Renda | Custo para chegar |
|---|---|---|
| 1 | $2/s | grátis |
| 5 | $13/s | $686 |
| 10 | $137/s | $17K |
| 15 | $1,4K/s | $420K |
| 20 | $15K/s | $10,4M |

**Cofre e carteira**
- O dinheiro do **cofre** pode ser roubado. O dinheiro da **carteira** não.
- O dono **coleta** segurando E no cofre (0,5 s): tudo vai para a carteira.
- Toda compra sai da carteira.
- Enquanto o dono está fora do jogo, a farm continua enchendo o cofre até lotar. Quando ele volta, o cofre aparece com o que produziu, limitado ao tamanho **(decisão minha)**. Ninguém invade quem não está no servidor.

### 5.4 Segurança (pistões)
- O jogador guarda pistões num inventário. A **segurança** da casa é a soma dos pontos dos melhores pistões que cabem nas vagas da casa.
- Os pistões entram sozinhos nas vagas, sempre os mais fortes primeiro. Não existe tela de montar **(decisão minha)**.
- A porta mostra um pistão por vaga ocupada, com a cor do tipo.

| Pistão | Pontos | Como consegue | No teste |
|---|---|---|---|
| Ferro | 1 | Ferro-Velho, $3K | sim |
| Aço | 2 | Ferro-Velho, $40K, ou cai nos Eletrônicos | sim |
| Blindado | 3 | Ferro-Velho, $500K (no jogo completo também cai no Banco) | sim |
| Titânio | 4 | Ferro-Velho, $5M | depois |
| Quântico | 6 | Só cai no Cofre do Vulcão | depois |

---

## 6. Invasão

### 6.1 Decodificadores

| Decodificador | Tira | Onde cai | No teste |
|---|---|---|---|
| Comum | 1 ponto | Pastelaria, Quiosque e Posto. Também no Ferro-Velho, $5K | sim |
| Raro | 2 pontos | Eletrônicos e Joalheria | sim |
| Épico | 4 pontos | Joalheria (e no jogo completo também Banco e Museu) | sim |
| Lendário | 7 pontos | Museu e Cofre do Vulcão | depois |

### 6.2 Passo a passo
1. **Cercado.** O invasor pula a Cerca de Madeira ou quebra o portão. O dono recebe o alarme.
2. **Porta.** O invasor segura E na porta por 1 s para **encaixar um decodificador**.
   - O jogo escolhe qual: o menor que sozinho cobre os pontos que faltam. Se nenhum cobrir, usa o maior que ele tiver **(decisão minha)**.
   - O decodificador é gasto na hora. Depois ele trabalha por **1,5 s por ponto**, e o invasor precisa ficar a até 10 studs da porta.
   - Se o invasor se afastar ou for nocauteado, aquele decodificador é perdido e não conta. Assim, defender vale a pena.
   - Os pontos tirados somam entre invasores: dois jogadores podem abrir a mesma porta juntos.
   - Se ninguém terminar um decodificador por **45 s**, o progresso zera.
   - O dono recebe o alarme quando o primeiro decodificador começa.
3. **Porta aberta.** Com pontos tirados ≥ segurança, os pistões recuam e a porta abre por **25 s** para todo mundo.
   - Casa com segurança 0 (sem pistão) tem a porta sempre destrancada para invasores. Mesmo assim o roubo só vale se a base não estiver protegida.
4. **Cofre.** O invasor segura E no cofre por **3 s** e sai com um **malote de 40%** do cofre naquele momento. O valor sai do cofre na hora.
   - Cada invasor pega um malote por abertura. Um segundo invasor pega 40% do que sobrou.
   - Cofre abaixo de $10 não dá malote **(decisão minha)**.
5. **Fuga.** Ver o malote (seção 8).
6. **Depois.** Quando a porta fecha, os pistões voltam e o progresso zera. Se alguém levou malote nessa abertura, a vítima fica **3 min protegida**: nesse tempo o portão não toma dano e a porta não aceita decodificador.

### 6.3 Proteções
- **Escudo de novato:** ninguém invade a base de quem tem menos de **10 min de jogo somados**. Esse tempo fica salvo.
- **Pós-roubo:** 3 min (passo 6).
- **Fora do jogo:** a base de quem saiu some, e o cofre fica salvo.
- **Sem invasão em casa própria:** o dono não pode "roubar" o próprio cofre.

---

## 7. A avenida e os assaltos

### 7.1 Estabelecimentos

| Zona | Estabelecimento | Começa em | Segurança | Arma recomendada | Grana | Pode cair | Reabre | No teste |
|---|---|---|---|---|---|---|---|---|
| 1 Bairro | Pastelaria | 150 | O pasteleiro grita, mas não bate | Soco | $60 | Decodificador Comum 5% | 20 s | sim |
| 2 Praia | Quiosque | 350 | 1 salva-vidas lento | Chinelo | $300 | Comum 15%, Peças ×1 | 40 s | sim |
| 3 Deserto | Posto | 550 | 2 seguranças | Taco de Madeira | $1,5K | Comum 25%, Peças ×2, Planta do Pé de Cabra 10% | 60 s | sim |
| 4 Cidade Neon | Eletrônicos | 750 | 3 seguranças e câmeras que chamam reforço | Pé de Cabra | $8K | Raro 15%, Peças ×3, Pistão de Aço 5% | 90 s | sim |
| 5 Bairro Nobre | Joalheria | 950 | 3 seguranças e lasers no chão | Estilingue ou Taco de Alumínio | $40K | Raro 25%, Épico 3%, Planta da Pistola 8% | 2 min | sim |
| 6 Centro Financeiro | Banco | 1.150 | 4 guardas-robô e cofre com timer de 10 s | Pistola ★3 | $200K | Épico 15%, Peças ×8, Pistão Blindado 5% | 3 min | depois |
| 7 Montanha Nevada | Museu | 1.350 | 5 guardas e lasers que se mexem | Lançador de Rede | $1M | Épico 25%, Lendário 3%, Planta da Bazuca 5% | 4 min | depois |
| 8 Vulcão | Cofre do Vulcão | 1.600 | O Guardião (robô gigante) e lava | Bazuca de Grana | $5M | Lendário 12%, Pistão Quântico 4%, Peças ×25 | 6 min | depois |

"Começa em" é a distância em studs a partir da praça. Os itens de "Pode cair" são sorteados um a um, cada um com sua chance. "Peças ×N" sempre cai.

### 7.2 Como é um assalto
1. Cada estabelecimento tem um **caixa** (ou cofre) com um ProximityPrompt. Segurar E leva **3, 4, 6, 8 e 10 s** nas zonas 1 a 5 e **12 s** nas próximas.
2. Quando alguém **começa** a segurar, o **alarme** dispara por 30 s: luz vermelha, som e seguranças em alerta.
3. Quando termina, a pessoa pega o **malote** com a grana daquele estabelecimento. O estabelecimento fica **fechado para ela** pelo tempo de "Reabre". Para os outros jogadores continua aberto.
4. A grana e os itens são entregues quando o malote chega na base dela (seção 8). Os itens de "Pode cair" são sorteados **na entrega** **(decisão minha)**.
5. O caixa só pode ser segurado por uma pessoa de cada vez.

### 7.3 Seguranças
São personagens do jogo controlados pelo servidor, não jogadores.

- Cada um fica num posto dentro ou na porta do estabelecimento e anda em volta dele.
- Com o alarme ligado, ou quando alguém bate nele, ele persegue o jogador mais perto num raio de 40 studs e bate. Nunca sai a mais de 60 studs do posto: se o jogador fugir disso, ele volta.
- Nocauteado, o segurança fica 20 s fora e depois volta ao posto com a vida cheia.
- O pasteleiro só grita "PEGA LADRÃO!" e não bate.
- As câmeras dos Eletrônicos ficam no teto. Se o alarme estiver ligado e alguém ficar 2 s na mira de uma, 1 segurança extra entra pela porta dos fundos (no máximo 2 extras). Os extras somem quando o alarme acaba.
- Os lasers da Joalheria são faixas no chão que ligam e desligam a cada 2 s. Pisar num laser ligado tira 15 de fôlego e dispara o alarme.

| Segurança | Vida | Dano por golpe | Intervalo | Velocidade |
|---|---|---|---|---|
| Salva-vidas (Quiosque) | 60 | 8 | 1,4 s | 12 |
| Segurança do Posto | 100 | 12 | 1,2 s | 15 |
| Segurança dos Eletrônicos | 160 | 16 | 1,1 s | 16 |
| Segurança da Joalheria | 260 | 22 | 1,0 s | 17 |

Na velocidade inicial (16), o jogador sem malote empata com os mais rápidos e perde para eles com malote. Por isso as armas e a velocidade importam.

---

## 8. O malote

- Só dá para carregar **um malote** por vez. Ele aparece nas costas, e a arma vai para a mochila.
- Carregando: **−25% de velocidade**, sem atacar e sem pular alto (pulo normal).
- Cada malote guarda a **grana**, a **origem** (estabelecimento ou base da vítima) e o **estabelecimento** (para sortear os itens).
- **Entrega:** entrar no **próprio terreno** com o malote entrega na hora.
  - Malote de assalto: grana direto na **carteira**, mais os itens sorteados.
  - Malote de invasão: grana direto na **carteira** do invasor **(decisão minha)**. Mandar para o cofre deixaria o dinheiro roubado ser roubado de novo na hora.
- **Nocaute:** quem é nocauteado deixa o malote no chão por **20 s**. Qualquer um pode pegar segurando E por 0,5 s.
  - Se o **dono** de um malote de invasão pegar o malote, o dinheiro volta para o **cofre** dele.
  - Se outra pessoa pegar, ela leva o malote para a própria base. Um malote de assalto entregue por outra pessoa sorteia os itens para ela.
  - Se ninguém pegar em 20 s: o malote de invasão volta para o cofre da vítima, e o de assalto some.
- **Limite:** malote carregado por mais de **3 min** cai sozinho, para ninguém ficar parado segurando.
- **Anti-teleporte:** a cada 0,15 s o servidor compara a posição com a anterior, como no Steal a Critter v28. Um salto maior que `(velocidade × 2 + 30) × tempo + 8` duas vezes seguidas faz o malote cair ali. Na entrega também confere o tempo mínimo de corrida desde onde o malote foi pego.
- Quem sair do jogo com malote deixa o malote cair onde estava.

---

## 9. Armas

### 9.1 Lista

| Nº | Arma | Tipo | Dano (★1) | Alcance | Intervalo | Especial | Como libera | No teste |
|---|---|---|---|---|---|---|---|---|
| 1 | Soco | corpo a corpo | 5 | 5 | 0,5 s | — | começa com ele | sim |
| 2 | Chinelo | arremesso | 8 | 15 | 0,7 s | volta para a mão | $500 | sim |
| 3 | Taco de Madeira | corpo a corpo | 15 | 6 | 0,8 s | empurrão de 10 studs | $5K | sim |
| 4 | Pé de Cabra | corpo a corpo | 22 | 6 | 0,8 s | 3x dano em portão | $25K + Planta (Posto) | sim |
| 5 | Estilingue | distância | 18 | 60 | 0,9 s | — | $80K | sim |
| 6 | Taco de Alumínio | corpo a corpo | 40 | 7 | 1,0 s | acerta todos num raio de 7 em volta | $250K | sim |
| 7 | Pistola | distância | 35 | 100 | 0,4 s, 8 tiros, recarga 1,5 s | — | $700K + Planta (Joalheria) | sim |
| 8 | Lançador de Rede | distância | 10 | 50 | 2,0 s | prende 2,5 s | $3M | depois |
| 9 | Escopeta de Espuma | cone curto | 70 | 20 | 1,2 s | empurra longe | $10M | depois |
| 10 | Bazuca de Grana | área (raio 12) | 140 | 120 | 3,0 s | nocauteia em área | $40M + Planta (Museu) | depois |

- Compra no **Ferro-Velho** da praça. A Planta é consumida na compra.
- Todas as armas compradas ficam com o jogador para sempre e aparecem na barra de ferramentas.
- O Soco é a mão vazia: clicar sem ferramenta equipada dá soco **(decisão minha)**.

### 9.2 Estrelas
- Cada arma sobe de ★1 a ★5. Cada estrela dá **+15% de dano** sobre o dano base.
- Custo para ★N: `Peças = 2 × (N−1) × número da arma` e `dinheiro = 20% do preço da arma × (N−1)` **(decisão minha)**. O Soco usa preço $200 para essa conta.
- No teste, até ★3.

### 9.3 Peças e Plantas
- **Peças:** cai nos estabelecimentos (tabela 7.1). Servem só para estrelas.
- **Plantas:** itens únicos que liberam uma arma. Quem já tem a arma não recebe mais aquela Planta.

---

## 10. Combate e nocaute

- **Fôlego** é a vida do jogador. Começa em 100 e ganha +20 por nível de treino (seção 11).
  - Volta 10 por segundo depois de 4 s sem levar dano.
  - O jogo não usa a vida do Humanoid: ninguém morre e não existe "renascer" por dano.
- **Nocaute:** com o fôlego zerado, o personagem fica parado e tonto com estrelinhas por **3 s**. Ele solta o malote, se tiver, e não pode ser acertado nesse tempo. Depois levanta com o fôlego cheio. Sem queda realista e sem sangue: violência **Leve**.
  - Se o jogador cair do mapa, volta para a própria base.
- **Proteção ao levantar:** 2 s sem levar dano depois de levantar.
- **Onde vale:** dá para bater em jogadores em qualquer lugar menos na **praça**. Ninguém bate de dentro da praça, e ninguém é acertado dentro dela.
- **Dono em casa:** dentro do próprio terreno, o dono leva **metade do dano** de invasores **(decisão minha)**. A vantagem pequena de defender em casa incentiva voltar quando o alarme toca.
- **Servidor decide tudo:**
  - Corpo a corpo: o cliente manda só "ataquei". O servidor confere o intervalo, procura alvos no alcance e num cone de 70° à frente, confere a linha de visão e aplica o dano.
  - Distância: o cliente manda o ponto mirado. O servidor faz o raycast a partir da cabeça, com o alcance da arma.
  - Armas que o jogador não tem são ignoradas.
- O jogador acerta jogadores, seguranças e portões.

---

## 11. Personagem

| Melhoria | Efeito | Níveis no teste | Custo do nível N |
|---|---|---|---|
| Velocidade | +2 de velocidade por nível (16 → 40 em 12 níveis) | 1 a 6 | `500 × 2,2^(N−1)` |
| Fôlego | +20 de fôlego por nível | 1 a 5 | `800 × 2,4^(N−1)` |

No teste essas melhorias são **compradas** no painel da base. A esteira de treino fica para depois **(decisão minha)**.

---

## 12. Interface

- **HUD:** carteira, fôlego (barra), decodificadores (Comum, Raro e Épico com quantidade), Peças, e um botão **Base** que só funciona dentro do próprio terreno.
- **Painel da Base:** Casa, Cercado, Farm, Velocidade e Fôlego, cada um com nível atual, o que o próximo nível dá, o preço e o botão Melhorar. Mostra também o cofre, a renda por segundo e a segurança.
- **Ferro-Velho** (prompt no balcão da praça): abas **Armas** (comprar e subir estrela), **Pistões** e **Decodificadores** (só o Comum se compra).
- **Alarme:** faixa vermelha no topo com "Fulano está invadindo sua casa!" e uma seta no mundo apontando para a base.
- **Placas no mundo:** em cada base (dono, cofre, segurança e proteção), em cada zona (nome, perigo de 1 a 5 estrelas e arma recomendada) e em cada caixa (tempo para reabrir, só para você).
- **Avisos curtos** no meio da tela: "+$1.500", "Decodificador Raro!", "Malote perdido!", "Estabelecimento fechado: 0:42".
- **Tutorial** em 5 passos, com seta e texto, salvo para não repetir:
  1. Vá até a Pastelaria.
  2. Segure E no caixa.
  3. Leve o malote para casa.
  4. Abra o painel Base e melhore a farm.
  5. Compre um Pistão de Ferro no Ferro-Velho.
- **Celular:** botões grandes para atacar e para o prompt. Os painéis cabem em tela de celular deitado.
- **Idiomas:** português e inglês, escolhidos pelo idioma do jogador, como no Zona Zero. O servidor manda chaves de texto, não frases.

---

## 13. O primeiro teste

**Entra:** tudo marcado "sim" ou "no teste" acima.
- 7 bases, praça e avenida com as zonas 1 a 5 funcionando.
- Casa até 4, cercado até 3, farm até 10, velocidade até 6 e fôlego até 5.
- Pistões Ferro, Aço e Blindado. Decodificadores Comum, Raro e Épico.
- Armas 1 a 7, até ★3.
- Assaltos com seguranças, câmeras e lasers. Malote, roubo de malote e invasão completa.
- Save, PT e EN, PC e celular, tutorial.

**O que medimos** (eventos de analytics do Roblox, `AnalyticsService:LogCustomEvent`):

| Medida | Meta |
|---|---|
| Tempo até o primeiro assalto | menos de 60 s |
| Tempo até a primeira invasão tentada | 10 a 15 min |
| Invasões que chegam em casa com o malote | 40 a 60% |
| Sessão média | mais de 15 min |
| Assaltos por zona | todas as zonas usadas, nenhuma ignorada |

No fim do teste, perguntar aos testadores o que acharam injusto.

---

## 14. Abordagens consideradas

| Abordagem | Prós | Contras |
|---|---|---|
| **A. Lugar novo gerado por código, reaproveitando módulos** (escolhida) | Mesmo jeito do Zona Zero e do Bate a Meta. Código limpo, só com o que o jogo usa. Os números ficam num `Config`. As partes testadas do Steal a Critter e do Zona Zero (save, trava de base, anti-teleporte, combate no servidor, idiomas) entram copiadas e adaptadas. | Mapa e modelos começam de peças simples, até chegarem os modelos do Blender. |
| B. Copiar o place do Steal a Critter e trocar os bichos por estabelecimentos | Já vem com base, roubo, loja e save funcionando. | São 15 mil linhas de sistemas que não servem (bichos, fusão, mundos, montarias, minigames). Limpar sai mais caro que refazer, e o balanceamento fica preso ao jogo antigo. |
| C. Montar à mão no Roblox Studio com modelos do Blender | Visual bonito desde o primeiro teste. | Foge do jeito de trabalhar sem abrir o Studio e é mais lento de mudar. Os modelos do Blender entram depois, pela pasta `Models3D`, sem trocar de abordagem. |

O dono aprovou a abordagem A junto com o rascunho, na seção "Como vamos produzir".

---

## 15. Produção (o que já está decidido)

- **Pasta:** `avenida/`, com `builder/build.py`, `src/` no estilo Rojo, `place/AvenidaDoAssalto.rbxlx`, `tests/` e `LEIA-ME.md`.
- **Gerador:** usa `tools/rbxlx.py`. O dono abre o `.rbxlx` no Studio e publica.
- **Reaproveitar do Steal a Critter** (copiar e adaptar, sem depender da pasta `src/` dele):
  - a trava de sessão e o save seguro (via `Data` do Zona Zero, que já é a mesma base com a correção da v28);
  - a passagem só para o dono por grupo de colisão (`Plots`);
  - o anti-teleporte de quem carrega algo (`CritterService`, v28);
  - o limite de pedidos por ação (v28);
  - o escudo de novato (`Fairness`).
- **Reaproveitar do Zona Zero:**
  - `Locale` e `Strings`, para PT e EN;
  - `Registry` e `Remotes`;
  - o jeito de `Main.server` ligar cada sistema num `pcall`;
  - o raycast de tiro conferido no servidor (`Combat`);
  - as armas montadas com peças (`WeaponBuilder`);
  - a IA de bots como ponto de partida dos seguranças (`Bots`);
  - a pasta `Models3D` que troca peças por modelo 3D pelo nome.
- **Testes:** as fórmulas e regras puras (economia, decodificação, sorteio de itens, estrelas) ficam em módulos sem serviços do Roblox e são testadas com o Lune, como no Bate a Meta.
- **Higgsfield:** as 5 artes conceituais do rascunho, depois o ícone, as thumbnails e o trailer.
- **Blender:** casas por nível, os estabelecimentos e as armas, depois do teste. O Blender não está instalado na sessão da Claude: ou o dono modela, ou a Claude escreve scripts `bpy` para o dono rodar.
- **VFX Studio:** efeitos de alarme, pistão recuando, chuva de notas na entrega e estrelinhas do nocaute, depois do teste.
- **Configuração no Creator Hub** (o dono faz):
  - tamanho do servidor 7;
  - *Enable Studio Access to API Services* ligado para testar o save no Studio;
  - questionário de maturidade com violência Leve.

---

## 16. Fica a critério de quem construir

- Formas exatas e cores das casas, dos cercados, dos estabelecimentos e dos biomas, dentro das medidas da seção 4.
- Rotas de patrulha dos seguranças e posições das câmeras e dos lasers.
- Layout dos painéis, desde que caibam no celular.
- Sons, partículas e animações simples.
- A organização interna dos módulos, desde que as regras puras fiquem testáveis.

---

## 17. Depois do teste

- Zonas 6 a 8, armas 8 a 10, Titânio, Quântico e Lendário. Casa 5 e 6, cercado 4 e 5, farm até 20.
- Objetos de valor expostos na casa (opção B).
- Veículos na avenida, defesas extras (câmera, cão de guarda, cola), vingança e polícia em eventos.
- Robux: passes e produtos (por exemplo "Trancar Tudo" por 10 min), a decidir com os números do teste.
- Placar semanal, eventos de fim de semana, Luva de Ouro e rebirth.
- Modelos 3D do Blender e efeitos do VFX Studio.
