# GDD: Avenida do Assalto (Heist Avenue)

**Versão:** 1.1 (primeiro teste) · **Data:** 15/12/2026 · **Plataforma:** Roblox (PC e celular) · **Produção:** em código (builder Python gera o `.rbxlx`, scripts em Luau), como o Zona Zero.

**Status:** o rascunho v0.1 foi aprovado em 15/12/2026, com o invasor levando **40% do cofre** (opção A). As outras três sugestões do rascunho também valem: nocaute de desenho animado, nome provisório e o tamanho do primeiro teste. Onde este documento detalha algo que o rascunho não dizia, o texto marca como **(decisão minha)**.

**Novo na 1.1:** a seção 13 (visual: arte, interface, efeitos e cutscenes), tirada de uma pesquisa no vidIQ sobre o que viraliza ensinando a deixar jogo do Roblox bonito. Ela traz o uso do Higgsfield, do VFX Studio, do Blender e do Figma já no primeiro teste. Também fecha três brechas que uma revisão do documento achou: ninguém fica preso no terreno (5.2), o dono não escapa de uma invasão recolhendo o cofre ou saindo do jogo (6.2 e 6.3), e quem carrega malote pode ser acertado na praça (4 e 10).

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
- Medir as metas da seção 14.
- Deixar todos os números num `Config` só, para ajustar sem mexer na lógica.

**Não objetivos (ficam para depois do teste)**
- Banco, Museu e Cofre do Vulcão, as armas 8 a 10, os pistões de Titânio e Quântico e o decodificador Lendário. Os números já ficam no `Config`, desligados.
- Compras com Robux, placares, eventos, rebirth, veículos, vingança e defesas extras.
- Depender de arte pronta: o teste roda inteiro com peças montadas pelo código. Os modelos do Blender, os efeitos do VFX Studio e as imagens do Higgsfield entram por cima à medida que ficam prontos (seção 13).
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
| **Praça** | Círculo de raio 45 studs no ponto (0, 0, 0). Tem o ponto de nascimento, o **Ferro-Velho** (balcão da loja), uma placa com o nome do jogo e um chafariz. O piso é de calçadão, com a rosa dos ventos no meio, e o gramado em volta fica sem flor nem arbusto solto. É **zona segura** para quem está sem malote. Quem carrega malote pode ser acertado ali também (seção 10). |
| **Bases** | 7 terrenos de 60 × 70 studs, em meia-lua a 140 studs do centro da praça, no lado oposto à avenida (ângulos de 90° a 270°, de 30° em 30°). Cada um tem um caminho até a praça e a frente virada para ela. |
| **Avenida** | Começa na borda da praça e vai pelo eixo +X por 1.600 studs. A pista tem 36 studs de largura. Cada uma das 8 zonas ocupa 200 studs de comprimento por 240 de largura, com o bioma dos dois lados da pista e o estabelecimento ao lado dela. |

As zonas 1 a 5 têm loja e lojinha funcionando. A zona 6, o Centro Financeiro, está aberta com o Banco Cofrão no canto: não tem loja, preço nem porta para entrar. As zonas 7 e 8 aparecem como canteiro de obras, com o tapume NOVAS ZONAS ("em breve, se o pedreiro vier") e uma barreira no fim da zona 6 **(decisão minha)**.

Cada zona tem uma **entrada só dela** em cima da avenida, reconhecida de longe sem ler o nome: postes de madeira com fio embolado e o caramelo (Bairro, embaixo do nome do jogo), duas pranchas e a gaivota ladra (Praia), cactos com tábuas pregadas e o bode (Deserto), torres de caixa de som com letras roubadas e o mico (Cidade Neon), colunas com arbusto em cifrão e a capivara de peruca de barão (Bairro Nobre). O nome é em letras 3D, no idioma de cada pessoa, o número é uma peça do cenário, e quem volta com o malote lê uma piada nas costas. De noite o nome acende. Nada flutua em cima delas.

**Biomas** (só visuais): 1 Bairro (grama, casinhas), 2 Praia (areia, água, coqueiros), 3 Deserto (areia laranja, cactos, rochas), 4 Cidade Neon (asfalto escuro, prédios com neon), 5 Bairro Nobre (jardins, cercas vivas, mansões), 6 Centro Financeiro (gramado aparado e torres com cara de calculadora, gravata, sino da Bolsa e pilha de moedas), 7 Montanha Nevada e 8 Vulcão.

---

## 5. O terreno

Cada terreno tem quatro coisas que evoluem separadas: **casa, cercado, farm e segurança**. A placa no alto da base mostra o **dono**, o **dinheiro no cofre**, a **segurança** (pontos) e se a base está **protegida** e por quanto tempo.

### 5.1 Casa
A casa dá as **vagas de pistão** e o **tamanho do cofre**. O tamanho do cofre é medido em minutos da renda atual da farm.

| Nível | Casa | Vagas de pistão | Cofre guarda | Custo |
|---|---|---|---|---|
| 1 | Barraco | 1 | 5 min | grátis |
| 2 | Casa de Madeira | 2 | 10 min | $2K |
| 3 | Casa de Tijolo | 3 | 15 min | $60K |
| 4 | Sobrado | 4 | 20 min | $2M |
| 5 | Mansão (depois) | 5 | 30 min | $20M |
| 6 | Bunker de Luxo (depois) | 6 | 45 min | $200M |

A casa tem **uma porta**, sempre fechada. Apertar **ENTRAR** leva para o **salão** daquela casa, um lugar grande só dela, com o **cofre** no palco do fundo e a parede dos troféus. Para sair, é andar até a porta de dentro (ou apertar SAIR): a pessoa volta para a frente da casa. O visual muda a cada nível, por fora (maior, outro material, segundo andar no 4) e por dentro.

### 5.2 Cercado
O cercado rodeia o terreno e tem **um portão** na frente.

| Nível | Cercado | Vida do portão | Custo |
|---|---|---|---|
| 0 | Sem cerca | — | — |
| 1 | Cerca de Madeira (3 studs de altura: dá para pular) | 100 | $1K |
| 2 | Alambrado (12 studs: não dá para pular) | 250 | $40K |
| 3 | Muro de Tijolo | 600 | $1,2M |
| 4 | Muro com Arame (depois) | 1.500 | $12M |
| 5 | Muro Elétrico (depois): empurra quem encosta | 4.000 | $100M |

- O dono passa pelo portão nos dois sentidos. Para os outros, o portão é sólido para **entrar**, mas quem já está dentro do terreno **sai** por ele a qualquer momento. O portão nunca prende ninguém **(decisão minha)**.
- O portão perde vida com golpes de arma. O Pé de Cabra causa 3x de dano em portão.
- Com a vida zerada, o portão abre por **30 s** e depois volta com a vida cheia.
- Se ninguém bater por 10 s, ele recupera 5% da vida por segundo **(decisão minha)**.
- No primeiro golpe o dono recebe o alarme (no máximo um aviso a cada 20 s).

### 5.3 Farm de dinheiro
Máquinas de grana que produzem dinheiro **para dentro do cofre**, até ele lotar. Cofre cheio = a farm para.

- **Renda** por segundo em cada nível (`Config.Farm.Income`): 2, 4, 8, 15, 30, 55, 100, 190, 350 e 650.
- **Custo** para chegar em cada nível: a tabela `Config.Farm.Costs` (de 3 a 5 vezes o anterior). Os três primeiros saem nos primeiros 10 minutos; o nível 10 leva umas 9 horas (conta minha, em `decisoes-e-pendencias.md`).
- No teste a farm vai até o nível 10. No jogo completo vai até o 20.
- Visual: uma máquina diferente em cada um dos 10 níveis e mais 5 de coleção, que a pessoa troca quando quiser. Ela fica dentro da casa, no salão, perto do cofre (24/12/2026, na versão 406).

| Nível | Renda | Custo para chegar |
|---|---|---|
| 1 | $2/s | grátis |
| 5 | $30/s | $12K |
| 10 | $650/s | $8M |
| 15 | $1,4K/s | depois |
| 20 | $15K/s | depois |

**Cofre e carteira**
- O dinheiro do **cofre** pode ser roubado. O dinheiro da **carteira** não.
- O dono **coleta** segurando E no cofre (0,5 s): tudo vai para a carteira.
- Toda compra sai da carteira.
- Enquanto o dono está fora do jogo, a farm continua enchendo o cofre até lotar. Quando ele volta, o cofre aparece com o que produziu, limitado ao tamanho **(decisão minha)**. Ninguém invade quem não está no servidor.
- **Cofre da noite** (`Config.NightVault`): depois que o cofre enche, a máquina continua a 5% do ritmo, por até 8 horas, num cofre à parte que invasor não rouba. Uma noite inteira = 24 minutos da máquina. Na volta, um cartão mostra quanto juntou e a pessoa pega uma vez.

**Estante de relíquias** (`Config.Trophies`)
- Cada um dos 41 itens de vitrine entregue **pela primeira vez** vira uma miniatura na estante do salão da casa, que qualquer um vê quando entra. O que falta aparece em sombra só para o dono.
- São cinco fileiras, uma por zona. A fileira completa é reformada, ganha um enfeite e paga uma vez na vida: $60, $900, $3.500, $8.000 e $40.000 (o valor do caixa da loja grande da zona). Completar tudo deixa os pés dourados e põe o Caramelo de ouro em cima.
- Um troféu repetido só muda o acabamento, se vier dourado ou arco-íris. Quem já jogava começa com a estante vazia: o save antigo não tem essa lista.

**Ficha limpa, o renascer** (`Config.Rebirth`, **desligada** até o dono aprovar as regras)
- Para quem está com a casa, a cerca e a máquina no máximo e junta a taxa do cartório: $1M, $4M, $12M, $25M e $50M, uma por vez, até cinco.
- **Volta ao começo:** o dinheiro (carteira, cofre e cofre da noite), a casa, a cerca, a máquina, as travas e as armas.
- **Fica:** a estante, a esteira, as compras em Robux, as missões, os presentes, o ranking e as estatísticas.
- **Ganha:** +25% para sempre no que rouba e no que a máquina rende (até 2,25 vezes) e uma peça de ouro no boneco, que todo mundo vê: cordão do pastel, pochete de tiozão, óculos de camelô, chinelo com meia e o Caramelo no ombro.
- Na ficha da delegacia, a pessoa segura o carimbo por 2 s. Soltou antes, nada acontece. Quem está perto vê um carimbo gigante cair do céu em cima dela.

### 5.4 Segurança (pistões)
- O jogador guarda pistões num inventário. A **segurança** da casa é a soma dos pontos dos melhores pistões que cabem nas vagas da casa.
- Os pistões entram sozinhos nas vagas, sempre os mais fortes primeiro. Não existe tela de montar **(decisão minha)**.
- A porta mostra um pistão por vaga ocupada, com a cor do tipo.

| Pistão | Pontos | Como consegue | No teste |
|---|---|---|---|
| Ferro | 1 | Ferro-Velho, $3K | sim |
| Aço | 2 | Ferro-Velho, $40K, ou cai nos Eletrônicos | sim |
| Blindado | 3 | Ferro-Velho, $1,5M (no jogo completo também cai no Banco) | sim |
| Titânio | 4 | Ferro-Velho, $15M | depois |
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
3. **Porta destrancada.** Com pontos tirados ≥ segurança, os pistões recuam e por **25 s** qualquer um pode entrar: no lugar do decodificador aparece **INVADIR**, que leva para o salão. A porta continua fechada para quem olha da rua. No fim do tempo, quem é de fora e ainda está lá dentro volta para a frente da porta, com o malote que tiver.
   - Casa com segurança 0 (sem pistão) tem a porta sempre destrancada para invasores. Mesmo assim o roubo só vale se a base não estiver protegida.
4. **Cofre.** No salão, o invasor segura E no cofre por **3 s** e sai com um **malote de 40%** do cofre naquele momento. O valor sai do cofre na hora.
   - Cada invasor pega um malote por abertura. Um segundo invasor pega 40% do que sobrou.
   - **A casa grita:** no segundo em que alguém entra para roubar, e de novo quando pega a mala, toca uma buzina que o dono escuta de qualquer lugar da avenida; a sirene pula do telhado, e a tela do dono mostra a foto de quem é. No máximo três por minuto em cada casa.
   - Cofre abaixo de $10 não dá malote **(decisão minha)**.
   - Enquanto um decodificador está trabalhando ou a porta está destrancada, o cofre fica **trancado pelo alarme**: nem o dono consegue recolher **(decisão minha)**. Sem isso, o dono esvaziaria o cofre antes do invasor e a invasão nunca daria nada.
5. **Fuga.** Ver o malote (seção 8).
6. **Depois.** Quando a porta fecha, os pistões voltam e o progresso zera. Se alguém levou malote nessa abertura, a vítima fica **3 min protegida**: nesse tempo o portão não toma dano e a porta não aceita decodificador.

### 6.3 Proteções
- **Escudo de novato:** ninguém invade a base de quem tem menos de **10 min de jogo somados**. Esse tempo fica salvo.
- **Pós-roubo:** 3 min (passo 6).
- **Fora do jogo:** a base de quem saiu some, e o cofre fica salvo.
  - Exceção: se o dono sai com uma invasão em andamento (decodificador trabalhando ou porta aberta), conta como invasão bem-sucedida. Antes do save final, 40% do cofre sai e vai direto para a carteira dos invasores que estavam no terreno, dividido igualmente. Eles recebem o aviso "O dono fugiu!" **(decisão minha)**.
- **Sem invasão em casa própria:** o dono não pode "roubar" o próprio cofre.

---

## 7. A avenida e os assaltos

### 7.1 Estabelecimentos

| Zona | Estabelecimento | Começa em | Segurança | Arma recomendada | Grana | Pode cair | Reabre | No teste |
|---|---|---|---|---|---|---|---|---|
| 1 Bairro | Pastelaria | 150 | O pasteleiro grita, mas não bate | Soco | $60 | Decodificador Comum 5% | 20 s | sim |
| 2 Praia | Quiosque | 350 | 1 salva-vidas lento | Chinelo | $900 | Comum 15%, Peças ×1 | 40 s | sim |
| 3 Deserto | Posto | 550 | 2 seguranças | Taco de Madeira | $3,5K | Comum 25%, Peças ×2, Planta do Pé de Cabra 10% | 60 s | sim |
| 4 Cidade Neon | Eletrônicos | 750 | 3 seguranças e câmeras que chamam reforço | Pé de Cabra | $8K | Raro 15%, Peças ×3, Pistão de Aço 5% | 90 s | sim |
| 5 Bairro Nobre | Joalheria | 950 | 3 seguranças e lasers no chão | Estilingue ou Taco de Alumínio | $40K | Raro 25%, Épico 3%, Planta da Pistola 8% | 2 min | sim |
| 6 Centro Financeiro | Banco | 1.150 | 4 guardas-robô e cofre com timer de 10 s | Pistola ★3 | $200K | Épico 15%, Peças ×8, Pistão Blindado 5% | 3 min | depois |
| 7 Montanha Nevada | Museu | 1.350 | 5 guardas e lasers que se mexem | Lançador de Rede | $1M | Épico 25%, Lendário 3%, Planta da Bazuca 5% | 4 min | depois |
| 8 Vulcão | Cofre do Vulcão | 1.600 | O Guardião (robô gigante) e lava | Bazuca de Grana | $5M | Lendário 12%, Pistão Quântico 4%, Peças ×25 | 6 min | depois |

O Banco da zona 6 abriu de outro jeito: é o **Banco Cofrão**, um golpe que o servidor inteiro faz junto. Os números da linha dele na tabela são os do plano antigo; os que valem ficam em `Config.Cofrao`.

"Começa em" é a distância em studs a partir da praça. Os itens de "Pode cair" são sorteados um a um, cada um com sua chance. "Peças ×N" sempre cai.

**Hacker na vitrine do Lendário (na versão 406).** Nas cinco lojas grandes, o item Lendário (12 vezes a loja, em 20% das rodadas) fica trancado. Um toque em HACKEAR pluga o aparelho e cada desafio certo estoura uma trava. O alarme só toca no erro ou quando o item sai da vitrine. Com segurança perto a câmera volta e o aparelho avisa; andar larga na hora, e as travas soltas esperam 45 s. Os números ficam em `Config.Hacker`.

| Loja | Travas | O Lendário paga | Tempo de quem acerta (conta) |
|---|---|---|---|
| Pastelaria | 2 | $720 | 8 s |
| Quiosque | 2 | $3,6K | 8 s |
| Posto | 3 | $18K | 12 s |
| Eletrônicos | 3 | $96K | 12 s |
| Joalheria | 4 | $480K | 15 s |

**Lojinhas.** Cada zona de 1 a 5 tem também uma loja pequena, mais rápida e que paga menos por minuto que a grande. O assalto é o mesmo (7.2), com 2 roubos de caixa por rodada (a grande, 3), sem segurança próprio e sem item Lendário; os números ficam em `Config.SmallShops`.

| Zona | Lojinha | Segurar | Arma recomendada | Grana | Pode cair | Reabre |
|---|---|---|---|---|---|---|
| 1 Bairro | Padaria | 1,8 s | Soco | $35 | Decodificador Comum 3% | 20 s |
| 2 Praia | Sorveteria | 2,4 s | Chinelo | $495 | Comum 10%, 1 Peça 50% | 40 s |
| 3 Deserto | Brinquedos | 3,6 s | Taco de Madeira | $1.900 | Comum 15%, 1 Peça 60% | 60 s |
| 4 Cidade Neon | Arcade | 4,8 s | Pé de Cabra | $4,4K | Comum 15%, 2 Peças 60% | 90 s |
| 5 Bairro Nobre | Relojoaria | 6 s | Estilingue | $22K | Comum 20% | 2 min |

**Itens dourados e arco-íris.** A cada rodada das vitrines (5 min) o servidor sorteia cada item: 1 em 20 nasce **dourado** (2,5 vezes o preço) e 1 em 150 nasce **arco-íris** (6 vezes, com aviso para o servidor inteiro). Nenhum passa de 36 vezes o caixa da loja. Um boneco inflável gigante do item no telhado e um cavalete na calçada mostram onde ele está; quando alguém leva, o boneco se solta e sai voando. O ganho médio das vitrines sobe menos de 15%. Não existe sorteio pago.

**Clima maluco.** A cada 10 minutos, no meio do caminho entre dois carros-fortes, a rua muda por 2 minutos, com aviso 12 segundos antes. São dois, um de cada vez: **apagão** (rua escura, câmera e laser das lojas desligados, vela na garrafa e lanterna do celular) e **chuva de dinheiro** (o helicóptero com o saco rasgado; cada um vê e pega as suas notas, que juntas valem dois terços de um caixa da zona dele: são três chuvas por hora). No fim tudo volta ao que era.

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
| Salva-vidas (Quiosque) | 60 | 8 | 1,4 s | 19,5 |
| Segurança do Posto | 100 | 12 | 1,2 s | 27 |
| Segurança dos Eletrônicos | 160 | 16 | 1,1 s | 31,5 |
| Segurança da Joalheria | 260 | 22 | 1,0 s | 34,5 |

Na velocidade inicial (24, que a tela mostra como 80 km/h), o jogador sem malote só ganha do Salva-vidas; com malote, perde para todos. Por isso as armas e a esteira importam.

### 7.4 Polícia
Patrulha as zonas 2 a 6 (1, 2, 2, 2 e 2 policiais). Nunca entra na zona 1, na praça nem nas bases, e não persegue quem está no tutorial. Persegue quem carrega malote, item ou dinheiro de invasão. Velocidade 21, 27, 33, 39 e 45 (70, 90, 110, 130 e 150 km/h), para se escapar com o malote a partir dos níveis 7, 21, 34, 47 e 61 da esteira; cassetete de 12 de fôlego a cada 1,2 s; desiste depois de 15 s sem chegar perto. Os números ficam em `Config.Police`.

- **O bote.** Ele apita, mostra um "!" e agacha por 0,45 s; então se joga em linha reta para onde a pessoa iria seguindo em frente. Quem muda de direção ou pula desvia, e ele fica 2 s de cara no chão. Se pegar, a pessoa tropeça por 0,9 s, sem perder fôlego nem malote. Um bote por vez em cada pessoa.
- **QUASE!** Quem escapa por pouco ganha um instante de câmera lenta e corre 25% mais por 1 s.
- **O cerco.** Com dois atrás da mesma pessoa, um persegue e o outro corta o caminho para sair na frente.
- **A viatura.** Depois de 7 s de perseguição (3 s com item Épico, Lendário ou golpe grande), a viatura do posto atravessa a rua lá na frente por 10 s e volta para a vaga. Dá para passar pela calçada ou por cima do capô. O teto dela fica na altura da cabeça do boneco (13,5 studs de comprimento).
- **A turma.** Soldado Novato, Sargento Coxinha, Cabo Magrela, Cabo Lurdinha e Tenente Bigode, cada um com o seu corpo. Ninguém da rua fala com texto: só um desenhinho pequeno em cima da cabeça, um de cada vez, quando acontece alguma coisa. Quem desiste para com as mãos no joelho, bufando.
- **A tela.** Quanto mais perto ele está, mais a beirada bate em azul e vermelho. Uma sirene pequena com seta mostra de que lado ele vem quando está fora da tela.

### 7.5 Carro-forte
A cada **10 minutos**, pelo relógio do servidor, um carro-forte sai do portão das NOVAS ZONAS, desce a avenida em 59 s e para **70 s** na praça ("pausa pro pastel"). O servidor inteiro bate nele junto, com qualquer arma; andando também conta, mas na rua a vida dele não passa da metade.

- **Aviso:** uma frase 30 s antes e, no último minuto, a contagem no canto, no lugar do relógio das lojas. Quem está na lição do começo não é chamado.
- **Vida:** tempo de pancada, igual para toda arma. Um sozinho leva 19 s; com 7, de 25 a 27 s sem parar de bater. Ele amassa em três partes, e o motorista, um vira-lata caramelo, reclama a cada uma.
- **Quebrou:** as portas de trás voam e cada um que bateu vê e pega as suas notas no chão, por 20 s. Se ninguém quebrar, ele vai embora.
- **Prêmio:** uma viagem de roubo da zona da pessoa ($120, $900, $3.500, $8.000 ou $40.000). Quem mais bateu ganha 20% a mais e uma coroa por 20 s. Quem não bateu não ganha.
- Ele freia para quem está na frente, buzina e nunca derruba nem machuca.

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
| 6 | Taco de Alumínio | corpo a corpo | 40 | 7 | 1,0 s | acerta todos num raio de 7 em volta | $1,2M | sim |
| 7 | Pistola | distância | 35 | 100 | 0,4 s, 8 tiros, recarga 1,5 s | — | $4M + Planta (Joalheria) | sim |
| 8 | Lançador de Rede | distância | 10 | 50 | 2,0 s | prende 2,5 s | $15M | depois |
| 9 | Escopeta de Espuma | cone curto | 70 | 20 | 1,2 s | empurra longe | $60M | depois |
| 10 | Bazuca de Grana | área (raio 12) | 140 | 120 | 3,0 s | nocauteia em área | $250M + Planta (Museu) | depois |

- Compra no **Ferro-Velho** da praça. A Planta é consumida na compra.
- Todas as armas compradas ficam com o jogador para sempre, penduradas no cinto do ladrão, embaixo da tela.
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

- **Fôlego** é a vida do jogador. Começa em 100, ganha +20 por nível de treino (seção 11) e +10 por nível da base (até 490 no nível 30).
  - Volta 10 por segundo depois de 4 s sem levar dano.
  - O jogo não usa a vida do Humanoid: ninguém morre e não existe "renascer" por dano.
- **Nocaute:** com o fôlego zerado, o personagem fica parado e tonto com estrelinhas por **3 s**. Ele solta o malote, se tiver, e não pode ser acertado nesse tempo. Depois levanta com o fôlego cheio. Sem queda realista e sem sangue: violência **Leve**.
  - Se o jogador cair do mapa, volta para a própria base.
- **Proteção ao levantar:** 2 s sem levar dano depois de levantar.
- **Onde vale:** dá para bater em jogadores em qualquer lugar. Na **praça**, só vale acertar quem **carrega malote**. Quem está sem malote não é acertado lá dentro **(decisão minha)**.
  - Sem isso, o caminho de volta passaria pela zona segura, e o roubo de malote dependeria só do desenho do mapa. Quem carrega malote fica com contorno dourado (13.2), então todo mundo sabe quem é alvo.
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
| Velocidade | esteira: +2 km/h por nível (80 → 240 km/h em 80 níveis; no código, 24 → 72). Dentro das lojas e da casa há um teto (133 km/h; 160 com o malote ou com a polícia atrás) | 0 a 80 | treinando na esteira, não se compra |
| Fôlego | +20 de fôlego por nível | 1 a 5 | `800 × 2,4^(N−1)` |

No teste essas melhorias são **compradas** no painel da base. A esteira de treino fica para depois **(decisão minha)**.

---

## 12. Interface

- **HUD:** carteira, fôlego (barra), decodificadores (Comum, Raro e Épico com quantidade), Peças, e um botão **Base** que só funciona dentro do próprio terreno ou perto da própria esteira.
- **Painel da Base:** Casa, Cercado, Farm, Velocidade e Fôlego, cada um com nível atual, o que o próximo nível dá, o preço e o botão Melhorar. Mostra também o cofre, a renda por segundo e a segurança.
- **Ferro-Velho** (prompt no balcão da praça): abas **Armas** (comprar e subir estrela), **Pistões** e **Decodificadores** (só o Comum se compra).
- **Alarme:** faixa vermelha no topo com "Fulano está invadindo sua casa!" e uma seta no mundo apontando para a base.
- **Placas no mundo:** em cada base (dono, cofre, segurança e proteção), na entrada de cada zona (só o nome e o número: o perigo e a arma recomendada ficam na lista do celular) e em cada caixa (tempo para reabrir, só para você).
- **Letreiros das lojas grandes:** um por loja, em cima do telhado, reconhecido pela forma antes da leitura, com o nome em letras 3D no idioma da pessoa e um bicho mascarado roubando alguma coisa: o pombo no pastel, o tubarão com o guarda-sol, o jegue na bomba, o gato de luz no poste e o papagaio na joalheria.
- **Placas no mundo:** em cada base (dono, cofre, segurança e proteção), em cada zona (nome, perigo de 1 a 5 estrelas e arma recomendada) e em cada caixa (tempo para reabrir, só para você).
- **Avisos curtos** no meio da tela: "+$1.500", "Decodificador Raro!", "Malote perdido!", "Estabelecimento fechado: 0:42".
- **Tutorial** em 5 passos, cada um com no máximo 4 palavras e uma seta 3D até o alvo (13.3), salvo para não repetir:
  1. Vá até a Pastelaria.
  2. Segure E no caixa.
  3. Leve para casa!
  4. Melhore a farm. (A seta aponta o botão Base.)
  5. Compre o Chinelo. (A seta aponta o Ferro-Velho, com o progresso "$320 / $500".)
  - O último passo era "compre um Pistão de Ferro" ($3K). Mudou para o Chinelo ($500), que abre a próxima zona: na pesquisa, os jogadores saíam logo depois do tutorial quando não tinham dinheiro para a próxima compra **(decisão minha)**.
  - Um minuto antes do escudo de novato acabar, um aviso sugere comprar um pistão.
  - **Começo mais rápido (24/12/2026):** até a primeira entrega, quem é novo corre a 147 km/h (a palavra TURBO aparece do lado da velocidade; com o malote, 110) e segue 20 notas no chão até a Pastelaria, de $2 cada ($40, uma vez por save). O primeiro roubo cai de uns 41 s para uns 30 s depois de entrar. Depois da entrega, a velocidade volta à da esteira e nada mais muda.
- **Missões do dia (24/12/2026, ideia aprovada pelo dono, na versão 406):** três por dia, numa segunda aba do celular do jogo (GOLPES e MISSÕES; nenhum botão novo na tela). São papéis presos no quadro com fita, cada um com o apelido, o desenho, a barra e o prêmio: Passa o troco! (caixa 3 vezes), Pastel pra viagem (2 itens da vitrine), Embaixo do colchão (levar dinheiro para a base), Foi o caramelo! (despistar a polícia), Queima a coxinha (60 s de esteira) e Faz um puxadinho (melhorar a base). Cada uma paga 2 minutos da máquina de dinheiro da pessoa; as três juntas dão também o Kit malandro (1 fumaça e 1 banana). Trocam à meia-noite de Brasília; o prêmio pronto que ninguém pegou entra sozinho na próxima visita (A VÓ GUARDOU!). Só começam depois do tutorial.
- **Esteira que corre sozinha, com mini-jogos (24/12/2026, pedido do dono e dos jogadores, na versão 406):** subiu na sua esteira, o boneco já corre, sem segurar nada; pular ou andar para o lado sai. Uns 12 segundos depois vem um mini-jogo em 3D em cima da lona, e depois um a cada 35 a 40 segundos, revezando. No **PULA!** vêm cone de obra, chinelo gigante, casca de banana e o caramelo dormindo (ninguém machuca o bicho: ele acorda e vai embora pulando). No **PEGA!** vêm notas, moedas e coxinha em três faixas, e boletos bravos para desviar. Um placar de lâmpadas sobe num poste da própria esteira, mostra a palavra com o 3, 2, 1, depois a conta (3/6) e o PERFEITO!, e desce; é a única coisa escrita em volta de quem corre. Quem acerta tudo ganha 3,5 segundos de corrida (no máximo uns 10% a mais por hora); quem erra tropeça e continua. Sem Robux, sem dinheiro de prêmio e sem castigo. O tempo de cada nível, os preços e a velocidade não mudaram.
- **Seis mini-jogos e o quadro ao lado da esteira (28/12/2026, pedido do dono, pronto na cópia de teste):** ao lado de cada esteira fica um quadro 3D com seis botões grandes; tocou, joga ali mesmo, correndo. Entraram **LASER!** (pula o feixe baixo, abaixa no alto), **COFRE!** (para o ponteiro no verde, cinco travas), **CHINELADA!** (chinela nos guardas que saem do bueiro, menos no caramelo) e **PILHA!** (o guindaste empilha sacos de dinheiro no caminhão). Cada jogo dá medalha de bronze, prata ou ouro; o primeiro ouro de cada um dá um decodificador Raro uma vez na vida, e os seis juntos um Épico e a coroa no quadro. O tempo de corrida ganho por jogo é o de antes, e escolher no quadro não rende mais que esperar o jogo que vem sozinho. Errar não tira nada.
- **Cartão LADRÃO FIEL:** um carimbo por dia em que a pessoa entra, sete por cartão, e no 7º um decodificador Raro. Faltar não zera. Só começa em 7 de janeiro, quando o presente do Ladrão Noel acaba: os dois nunca saem juntos.
- **Celular:** botões grandes para atacar e para o prompt. Os painéis cabem em tela de celular deitado.
- **Idiomas:** português e inglês, escolhidos pelo idioma do jogador, como no Zona Zero. O servidor manda chaves de texto, não frases.
- **Visual da interface:** regras e reaproveitamento na seção 13.3. As telas desenhadas ficam no Figma (13.7).

---

## 13. Visual: arte, interface, efeitos e cutscenes

Esta seção vem de uma pesquisa no vidIQ feita em 15/12/2026. Foram vídeos que viralizaram no YouTube, no TikTok e no Instagram ensinando a deixar jogo do Roblox bonito (lista no fim). A ideia geral:
- O jogo é **estilizado e colorido, de desenho animado**, como as artes do rascunho.
- Tudo precisa dar para ler na tela do celular.
- O jogo **funciona inteiro com peças montadas pelo código**. Os modelos do Blender, os efeitos do VFX Studio e as imagens do Higgsfield entram **por cima, pelo nome**, à medida que ficam prontos. Sem eles nada quebra.

### 13.1 Direção de arte
- **Estilo:** low poly de desenho animado, com cores saturadas, cantos chanfrados e contorno preto nos personagens.
- **Paleta por zona** (a mesma do mapa da seção 4):

| Zona | Cores | Luz da zona |
|---|---|---|
| 1 Bairro | verde-grama, creme, telhado vermelho | dia neutro |
| 2 Praia | areia, turquesa, branco | mais quente e mais saturada |
| 3 Deserto | laranja, terracota, verde-cacto | quente, com mais névoa |
| 4 Cidade Neon | asfalto quase preto, roxo, ciano, rosa | anoitecer, brilho forte no neon |
| 5 Bairro Nobre | verde-escuro, branco, dourado | fim de tarde dourado, com raios de sol |

- **A rua de cada zona** (chão, cor e um poste próprio; poucas peças, grandes e com espaço entre elas):

| Zona | Calçada e pista | Poste | O detalhe nosso |
|---|---|---|---|
| 1 Bairro | caquinho de cerâmica vermelha | de concreto, com gambiarra de fios | orelhão, varal com roupa, bandeirinhas de festa junina num trecho |
| 2 Praia | calçadão de ondas preto e branco | bambu amarrado com corda | um chinelo perdido e a placa "Procura-se o outro pé" |
| 3 Deserto | pista queimada, areia entrando pelas beiras | tronco | um cacto de chapéu e a placa "Aluga-se sombra" |
| 4 Cidade Neon | a de sempre | o de sempre | a de sempre |
| 5 Bairro Nobre | pedra clara com losangos | dourado | o vira-lata caramelo em estátua de ouro |

- **Tamanho pelo boneco** (ele tem 5,3 studs): a lixeira de se esconder chega ao peito (3,9) e o teto dos carros, à cabeça.
- **Variação:** o gerador varia o tom de cada peça em até ±6% de brilho, com uma semente fixa. Assim a grama, as paredes e o chão não ficam com cor de chapa.
- **Sem cintilação (z-fighting):** nenhuma face pode coincidir com outra. O gerador afasta 0,05 stud as peças encostadas, e um teste confere isso.
- **Materiais:** SmoothPlastic na maior parte, Neon só onde é para brilhar, e Grass, Sand e Concrete no chão de cada zona.
- **Céu:** nuvens do próprio Roblox (`Clouds` no Terrain, cobertura 0,5). Um céu da Toolbox só entra se não tiver script **(decisão minha)**.

### 13.2 Iluminação
Valores de partida. O dono ajusta no Studio, e o número final vai para o gerador.

| Objeto | Valores | Por quê (pesquisa) |
|---|---|---|
| `Lighting` | Technology Future (ou LightingStyle Realistic, se o Studio tiver), Brightness 3, ClockTime 14,5, Ambient (110, 120, 145), OutdoorAmbient (150, 160, 190), ShadowSoftness 0,5 | Luz "realista" dá sombra boa; o Ambient azulado define o tom da sombra. |
| `Atmosphere` | Density 0,32, Offset 0, Glare 0,3 (cor clara), Haze 1 (Decay mais escuro) | Densidade entre 0,3 e 0,4, offset 0, pouco brilho claro e um pouco de névoa escura: profundidade sem cara de neblina. |
| `BloomEffect` | Intensity 0,8, Size 40, Threshold 1,6 | O que brilha (neon, dinheiro, raridade) se destaca. |
| `SunRaysEffect` | Intensity 0,05, Spread 0,6 | Um pouco, mais forte no fim de tarde. |
| `ColorCorrectionEffect` | Contrast 0,2, Saturation 0,25, Brightness 0,02, TintColor (248, 244, 255) | Segundo os vídeos, é o ajuste que mais muda o visual. O contraste deixa a imagem "limpa", e o tom fica levemente lilás. Os vídeos usam até 0,5, mas para um público infantil começamos mais leve. |

- **Luz por zona:** quando o jogador muda de zona, a tela dele faz uma transição de 1,5 s no tom, na hora do dia e no bloom (tabela da 13.1). É o mesmo esquema do `applyWorldSky` do Steal a Critter. Fica só na tela do jogador.
- **Noite:** letreiros e janelas acesos, uma poça de luz (imagem) embaixo de cada poste, lua grande com a cara do caramelo, mais estrelas e uns vagalumes no Bairro. Nenhuma luz dinâmica nova; com gráficos baixos, as luzes dos postes apagam e as poças ficam.
- **Contorno (Highlight)** nos personagens, com contorno preto e preenchimento transparente, escondido atrás de paredes (DepthMode Occluded). É o visual "de desenho" dos vídeos e serve também para o jogo:
  - quem carrega malote fica com contorno **dourado**, e todo mundo vê quem está levando dinheiro;
  - segurança perseguindo fica com contorno **vermelho**.
  - O Roblox desenha no máximo 31 Highlights ao mesmo tempo. A tela de cada jogador usa até 24: os 7 jogadores mais os seguranças mais perto **(decisão minha)**.

### 13.3 Interface
**Base reaproveitada do Steal a Critter:**
- o `UIKit`, com fonte Fredoka One, `create`, `label`, botão que cresce e afunda, `popIn`, `pulse`, `shake` e `confirm`;
- o `Juice`, com tremida de tela, confete e dinheiro saltando;
- a escala automática para celular (`UIScale`) e o recuo para a barra nova do Roblox (58 px).

A paleta muda para a do Avenida: painel azul-marinho escuro, dinheiro dourado, alarme vermelho e segurança ciano. Os valores exatos ficam no arquivo do Figma (13.7).

**Regras tiradas da pesquisa:**
1. **Ícone de verdade, nunca emoji nem formas coladas.**
   - Ícones de interface (moeda, cadeado, escudo, casa, cerca, engrenagem, seta, X) são desenhados em vetor no Figma.
   - Itens ilustrados (armas, decodificadores, pistões, Peças, malote, estabelecimentos) vêm do Higgsfield.
   - Enquanto um ícone não tem ID no Roblox, o código mostra um rótulo curto em texto no lugar.
2. **Contorno de texto sem falha:** `UIStroke` com `LineJoinMode` Miter. No modo Round, o contorno grosso sobrepõe as letras. Corrigir no `textStroke` do UIKit.
3. **Barras com canto arredondado dentro de `CanvasGroup`.** Sem isso, a barra quebra quando fica curta. Vale para quatro barras: fôlego, segurar E, decodificador e cofre (o CanvasGroup gasta memória, por isso só nessas).
4. **Painéis com `UIAspectRatioConstraint`** além do `UIScale`, para não esticar no iPad.
   - As abas do Ferro-Velho usam `UIPageLayout`, que já desliza animado.
   - As listas usam `ScrollingFrame.AutomaticCanvasSize = Y`.
5. **Placas no mundo só aparecem de perto:** `MaxDistance` de 60 a 90 studs.
   - A exceção é o **nome do dono**, em letras grandes bem acima da base, visível de longe (até 300 studs).
   - Nos vídeos, placas gigantes sempre visíveis foram a primeira reclamação.
6. **Tutorial com no máximo 4 palavras por passo e uma seta 3D** (Beam) do jogador até o alvo. Nada de telas de texto: criança pula sem ler. Os passos novos estão na seção 12.
7. **Toda ação tem reação:** som, efeito e uma tremida pequena.
   - Vale para golpe, nocaute, entrega, compra, subir de nível, alarme, cada ponto do decodificador e a porta abrindo.
   - Um jogo sem reação parece "chapado", e esse é o erro nº 1 da lista de polimento.
8. **Tela de título:** ao entrar, a câmera voa pela avenida atrás do logo "Avenida do Assalto" e de um botão JOGAR. Um toque e o jogador está jogando.

### 13.4 Efeitos (VFX) e animações
- **VFX Studio** é um plugin do Roblox Studio e roda no computador do dono.
  - Os efeitos feitos nele ficam como modelos em `ReplicatedStorage/VFX/<Nome>`, com `ParticleEmitter`, `Beam` e `Attachment`.
  - Cada emissor recebe o atributo `EmitCount`.
  - O código toca qualquer efeito com uma função só: clona, chama `:Emit(EmitCount)` e apaga depois. É o padrão ensinado nos vídeos de VFX.
- **Se o efeito ainda não existe,** o código usa uma versão simples montada nele mesmo, como faz o `WorldFX` do Steal a Critter.
- **Quem toca:** o servidor só manda "toque X em Y" pelo remote `Effect`. Cada tela toca sozinha, o que é mais leve que partículas no servidor.
- **Gráficos baixos** (já existe nos SETTINGS do Steal a Critter) corta partículas e luzes.
- **Efeitos do primeiro teste:**

| Efeito | Onde |
|---|---|
| Impacto do golpe (um por tipo de arma) e rastro do tiro (Beam + clarão na ponta) | combate |
| Estrelinhas girando | nocaute |
| Chuva de notas e brilho | entrega do malote, compra, subir de nível |
| Luz giratória vermelha e sirene | base com alarme, estabelecimento assaltado |
| Faíscas + anel de progresso | decodificador trabalhando |
| Vapor + faíscas | pistões recuando, porta abrindo |
| Brilho dourado nas costas | malote |
| Feixe vermelho e cone de visão | laser da Joalheria, câmeras |

- **Animações:** pegar o caixa, carregar o malote, um golpe por tipo de arma e o tonto.
  - São feitas no Moon Animator 2 (plugin do Studio) ou no Blender, com rig R15.
  - Um marcador de animação "hit" sincroniza o som e o efeito com o quadro do golpe.
  - **Atenção:** animação só toca se for publicada pela mesma conta ou grupo dono do jogo. É tarefa do dono, e os IDs vão para o `Config`.
  - Sem os IDs, o código usa as animações padrão do Roblox mais um balanço da arma feito por tween.
  - **24/12 (estudo):** cada arma tem o seu jeito de sacar, segurar, bater (três golpes) e derrubar. Os golpes vêm do Blender (`WeaponClips`) e o jogo toca com o `WeaponFX` e o `KnockFX`. Um ID do dono continua ganhando (`docs/animacoes-do-dono.md`, parte 4).

### 13.5 Cutscenes
As cutscenes são feitas com a câmera do Roblox: câmera em modo Scriptable, um caminho de pontos animado com TweenService, faixas pretas em cima e embaixo e um botão Pular. Ficam no código, sem vídeo. Reaproveita a câmera de suspense do ovo chocando do Steal a Critter.

| Cutscene | Quando | Duração |
|---|---|---|
| **Abertura:** a fuga da polícia em seis quadros (joalheria, avenida, casca de banana, helicóptero, bueiro e a base do jogador); termina na câmera do jogo, com o tutorial começando | primeira vez que entra (depois, só o voo curto atrás do título) | 15 s |
| **Primeiro malote entregue:** a câmera gira em volta da casa enquanto o dinheiro cai | só no tutorial | 2 s |
| **Estabelecimento novo destravado:** a câmera mostra o lugar na avenida | ao comprar a arma que destrava, no Ferro-Velho (praça segura) | 2 s |
| **Melhorou a base:** a peça antiga treme e some num puf, a nova cai do alto com um pulo de borracha, notas e luz | a câmera vai na primeira compra de cada coisa e nos níveis grandes; nas outras, o efeito acontece sem tirar o controle | 2,1 s |
| **Foto da delegacia:** clarão e a ficha da pessoa com o crime e o prejuízo escritos à mão | derrubado com o malote pela polícia ou pelo segurança, no máximo uma a cada 4 minutos | 2,1 s |
| **Câmera de segurança:** uma TV velha no canto mostra o ladrão enchendo os braços e dando tchauzinho | alguém abriu o cofre da pessoa | 3,2 s |

A rua tem 12 pessoas com roupa, cabelo, andar e mania próprios, cada uma nas ruas dela: a vó de bobes que dá bronca, o entregador que não acha o número, o craque da embaixadinha, o vendedor de picolé, a madame com o vira-lata na bolsa. Elas só se assustam e correm, cada uma do seu jeito: ninguém é atropelado, machucado ou roubado.

Fora da câmera, o jogo também reage: o povo corre do alarme, o boneco parado conta notas ou joga moeda, a entrega tem quatro comemorações conforme o valor, e cada zona se apresenta na primeira visita. Tudo aparece e some, sem peça nova no mapa.

**Nenhuma cutscene tira o controle no meio de uma briga.** Porta abrindo e alarme usam só um "soco" de FOV e tremida **(decisão minha)**.

### 13.6 Modelos 3D (Blender)
- **O Blender roda aqui, na sessão da Claude,** como módulo Python (`bpy` 5.x, sem janela). Os modelos são feitos **por script**, no mesmo espírito do resto do jogo.
  - Cada script gera um modelo low poly, exporta em FBX e renderiza uma prévia em PNG para conferir.
  - Tudo fica em `avenida/art/blender/`: os scripts e as exportações.
- **Prioridade no primeiro teste:**
  1. armas 1 a 7 (trocam as peças do `WeaponBuilder`);
  2. malote, os 3 decodificadores, os 3 pistões (visíveis na porta), o cofre e a caixa registradora;
  3. as fachadas dos 5 estabelecimentos e as casas dos níveis 1 a 4.
- **Limites:**
  - até 1.500 triângulos por arma, 3.000 por objeto, 8.000 por fachada e 9.000 por letreiro de loja grande (com os dois idiomas; cada pessoa desenha só o dela, até 7.000);
  - sem textura: cada cor vira uma MeshPart com `Color`, que combina com o estilo de desenho;
  - origem e escala em studs iguais às peças que o modelo substitui.
- **Como entram no jogo:**
  - O dono importa no Studio (3D Importer) para `ReplicatedStorage/Models3D` com o nome exato, e o código troca as peças pelo modelo, como no Zona Zero.
  - Com uma chave da Open Cloud, a Claude também consegue enviar sozinha.
- **Higgsfield 3D** (imagem para modelo) fica de reserva para algum objeto difícil de modelar por script.

### 13.7 Figma
- **O arquivo "Avenida do Assalto: UI"** já existe no Figma do dono: https://www.figma.com/design/lAWz0kgRJm4xeKzKJlf10L. Ele tem três páginas:
  - **Estilo:** o guia de estilo. A paleta está em variáveis, com o nome do `UIKit` na descrição de cada uma. Também tem os 7 estilos de texto (Fredoka One e Nunito), cantos, contornos, espaçamentos, os 24 ícones e as regras da 13.3.
  - **Componentes:** os 24 ícones em vetor, a peça de ícone em 8 cores, o botão em 6 estilos, a barra em 4 cores, o chip do HUD, a linha de melhoria, o card de arma e o cabeçalho de painel.
  - **Telas:** título, HUD no PC, HUD no celular, painel da Base, Ferro-Velho (aba Armas desenhada; Pistões e Decodificadores usam o mesmo card), alarme com tutorial e assalto, e as placas da base, da zona e do caixa. O fundo das telas é a arte do rascunho.
- **O Figma é a referência,** e o código reproduz as telas com o `UIKit` usando os mesmos números.
- **Os ícones saem do Figma em PNG** de 256 × 256 com fundo transparente.
- **A thumbnail do jogo** é uma cena renderizada no Blender com o título montado no Figma, o caminho mais usado nos vídeos. O Higgsfield fica como alternativa ilustrada.

### 13.8 Higgsfield
- **Ícones dos itens:** 7 armas, 3 decodificadores, 3 pistões, Peças, malote e 5 estabelecimentos.
  - Todos usam o mesmo prompt de estilo, com fundo removido.
  - São cerca de 25 imagens, uns **25 a 40 créditos**.
- **Ícone do jogo** (512 × 512) e **3 thumbnails** (1920 × 1080) para a página do Roblox.
- **As 5 artes do rascunho** servem de referência para os modelos do Blender.
- O **trailer** fica para depois do teste.

### 13.9 O que a pesquisa manda evitar
- Brilho falso feito com retângulo branco. Brilho é partícula ou Beam.
- Emoji como ícone e ícone montado com formas básicas.
- Tutorial com parágrafos.
- Placa gigante sempre visível.
- Modelo grátis da Toolbox **com script** dentro, que é a porta de entrada de backdoor. Da Toolbox só entram efeitos e céus sem script, conferidos.
- Peças sobrepostas cintilando.

### 13.10 Fontes da pesquisa (vidIQ, 15/12/2026)
| Vídeo | Visualizações | O que aproveitamos |
|---|---|---|
| Develuper, "Make Your Roblox Game Look 10x Better With Lighting" (YouTube, 2026) | 297 mil | Valores de Atmosphere, Bloom, SunRays e ColorCorrection, Highlight, variação de textura e cor |
| KH Studios, "How To Make Your Roblox Lighting 100X Better!" (TikTok, 2026) | 1,1 milhão | Valores de Lighting, ColorCorrection e Highlight |
| soysaucedev, "Polish Your Game DONT BE LAZY" (TikTok e Instagram, 2026) | 101 mil | As 5 falhas de polimento: z-fighting, ícones falsos, brilho falso, tutorial em texto, ação sem reação |
| Develuper, "How to ACTUALLY Use VFX in Roblox" (YouTube, 2026) | 279 mil | Tipos de efeito, propriedades de partícula, `:Emit`, eventos de animação, plugin VFX Studio |
| Hazaze, "How to SYNC VFX with your Animations in Moon Animator" (YouTube, 2024) | 351 mil | Atributo `EmitCount` e marcador de animação |
| Stewiepfing, "Essential UI Tips & Tricks" (YouTube, 2024) | 326 mil | UIStroke, CanvasGroup, UIAspectRatioConstraint, UIPageLayout e tamanho de lista |
| LanceyPoo, "I Tried Making a Viral Roblox Game With AI" (YouTube, 2026) | 615 mil | Placas que aparecem de perto, nome do dono no alto, ícones gerados no mesmo estilo e jogadores saindo depois do tutorial |
| tef, "Building a Viral Roblox Game with AI" (YouTube, 2026) | 484 mil | Tela de título com o mapa no fundo e visual quente |
| devfenzo e rblxdisconxt (TikTok, 2026) | 53 mil e 111 mil | Thumbnail com Blender e Figma |

---

## 14. O primeiro teste

**Entra:** tudo marcado "sim" ou "no teste" acima.
- 7 bases, praça e avenida com as zonas 1 a 6 abertas (lojas da 1 à 5, o Banco Cofrão na 6).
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

## 15. Abordagens consideradas

| Abordagem | Prós | Contras |
|---|---|---|
| **A. Lugar novo gerado por código, reaproveitando módulos** (escolhida) | Mesmo jeito do Zona Zero e do Bate a Meta. Código limpo, só com o que o jogo usa. Os números ficam num `Config`. As partes testadas do Steal a Critter e do Zona Zero (save, trava de base, anti-teleporte, combate no servidor, idiomas) entram copiadas e adaptadas. | Mapa e modelos começam de peças simples, até chegarem os modelos do Blender. |
| B. Copiar o place do Steal a Critter e trocar os bichos por estabelecimentos | Já vem com base, roubo, loja e save funcionando. | São 15 mil linhas de sistemas que não servem (bichos, fusão, mundos, montarias, minigames). Limpar sai mais caro que refazer, e o balanceamento fica preso ao jogo antigo. |
| C. Montar à mão no Roblox Studio com modelos do Blender | Visual bonito desde o primeiro teste. | Foge do jeito de trabalhar sem abrir o Studio e é mais lento de mudar. Os modelos do Blender entram depois, pela pasta `Models3D`, sem trocar de abordagem. |

O dono aprovou a abordagem A junto com o rascunho, na seção "Como vamos produzir".

---

## 16. Produção (o que já está decidido)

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
- **Reaproveitar do Steal a Critter, na tela do jogador:** `UIKit`, `Juice`, a escala para celular, o "gráficos baixos", a luz por mundo (`applyWorldSky`), a câmera de suspense e os efeitos base do `WorldFX` (seção 13).
- **Higgsfield, VFX Studio, Blender e Figma:** já no primeiro teste, como diz a seção 13. O jogo funciona sem eles, e cada um deixa o jogo mais bonito quando fica pronto.
- **Envio de arte para o Roblox:** ícones, modelos e animações precisam de ID do Roblox. Ou o dono importa no Studio, ou a Claude envia sozinha com uma chave da Open Cloud do dono (a decidir).
- **Configuração no Creator Hub** (o dono faz):
  - tamanho do servidor 7;
  - *Enable Studio Access to API Services* ligado para testar o save no Studio;
  - questionário de maturidade com violência Leve.

---

## 17. Fica a critério de quem construir

- Formas exatas e cores das casas, dos cercados, dos estabelecimentos e dos biomas, dentro das medidas da seção 4.
- Rotas de patrulha dos seguranças e posições das câmeras e dos lasers.
- Layout dos painéis, desde que caibam no celular.
- Sons, partículas e animações simples.
- A organização interna dos módulos, desde que as regras puras fiquem testáveis.

---

## 18. Depois do teste

- Zonas 6 a 8, armas 8 a 10, Titânio, Quântico e Lendário. Casa 5 e 6, cercado 4 e 5, farm até 20.
- Objetos de valor expostos na casa (opção B).
- Veículos na avenida, defesas extras (câmera, cão de guarda, cola), vingança e polícia em eventos.
- Robux: dinheiro e treino em dobro, turbo, kit, fantasias, danças e rastros, com oferta na hora certa. A lista, os preços propostos e as regras ficam em decisoes-e-pendencias.md, "Loja de Robux nova". Nunca à venda: arma, escudo de base e caixa surpresa.
- Placar semanal, eventos de fim de semana, Luva de Ouro e rebirth.
- Modelos das casas 5 e 6 e das zonas 7 e 8, efeitos novos e o trailer no Higgsfield.
- **Zonas 6 a 8** (anotado em 17/12; bloco próprio depois do mapa, da interface e da polícia, já no padrão 3D novo e com a
  polícia):
  - **Banco:** prédio de vidro, cofre redondo gigante, guardas-robô, cofre com relógio de 10 s;
  - **Museu na neve:** quadros, esqueleto de dinossauro, diamante numa redoma, lasers que se mexem; Lançador de Rede;
  - **Cofre do Vulcão:** pontes sobre a lava, o Guardião (robô gigante); Bazuca de Grana.
- **Zonas novas depois da 8** (ideias anotadas em 17/12):
  - Cassino (fichas, roletas, seguranças de terno);
  - Porto pirata (navio, baú do tesouro, canhões);
  - Fábrica de Doces (rio de chocolate, cofre de jujuba);
  - Pirâmide do Egito (armadilhas, múmias, ouro);
  - Base na Lua (foguete, gravidade baixa, alienígenas guardando cristais).
