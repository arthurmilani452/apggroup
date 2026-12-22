# Avenida do Assalto: ranking dos mais ricos (desenho curto)

**Por quê:** o dono pediu (22/12): "tem que ter o ranking dos mais ricos". Ranking dá meta, rivalidade e motivo para voltar.
Hoje o jogo não tem ranking nenhum (nem a lista do canto da tela).

**O que conta como "rico" (o dono perguntou qual era melhor; escolha do desenho):** o **dinheiro de agora**, carteira + cofre.
Cria rivalidade (dá para ver quem vale a pena invadir para derrubar do topo). Para quem começou agora também ter chance, há um
segundo ranking, **da semana**, que conta quanto cada um **ganhou** na semana e zera toda segunda-feira.

## Objetivos
- A lista do canto da tela (a de todo jogo do Roblox) mostra o dinheiro de cada jogador do servidor.
- Um painel grande na praça com o **Top 10 do jogo inteiro** (todos os servidores) pelo dinheiro de agora, com o boneco do
  primeiro lugar em cima, de coroa.
- Um segundo painel ao lado com o **Top 10 da semana** (quanto ganhou desde segunda-feira 00:00, horário de Brasília).
- Quando alguém do servidor entra no Top 10, aviso para todo o servidor.

## Não objetivos
- Prêmio em dinheiro ou em Robux para o topo (pode vir depois, com o dono).
- Ranking de outras coisas (roubos, invasões): só dinheiro por enquanto.
- Telas novas (a parte B troca a cara dos painéis depois).

## O que seria fracasso mesmo funcionando
- Número falso no ranking: só o servidor escreve, e o valor sai do save.
- Contas de teste do dono aparecendo no topo: ficam de fora por uma lista no `Config`.
- Estourar o limite do DataStore do Roblox (gravações por minuto) ou o peso do celular (a praça tem uns 44.000 triângulos de
  folga; o mapa tem umas 190 peças de folga).

## Abordagens consideradas
1. **Lista do canto + painéis com OrderedDataStore** (o jeito padrão do Roblox). **Escolha.**
2. Só a lista do canto: fácil, mas só mostra o servidor, não o jogo inteiro.
3. Ranking num site fora do Roblox: fora do jogo, ninguém vê.

## O desenho
- **Lista do canto:** a pasta `leaderstats` de cada jogador com um número "Dinheiro" (carteira + cofre), atualizado quando o
  dinheiro muda.
- **Top 10 geral:** cada servidor grava o dinheiro de agora dos seus jogadores num `OrderedDataStore` próprio a cada poucos
  minutos e quando o jogador sai; e lê o Top 10 a cada poucos minutos. Os números (intervalos) ficam no `Config`, dentro do
  limite de gravações do Roblox.
- **Top 10 da semana:** o save ganha `Week = { Key, Earned }`; todo dinheiro **ganho** (entrega de malote, renda da base,
  item vendido, recompensas) soma em `Earned`; gasto e roubo sofrido não diminuem. Na virada da semana, `Earned` zera. Um
  `OrderedDataStore` por semana (o nome leva a semana, então o da semana passada fica parado).
- **Painéis na praça:** dois painéis 3D redondos (modelo do Blender, com a versão em blocos por baixo), perto do disco de nascer,
  sem atrapalhar caminho. Cada um mostra posição, nome e valor das 10 linhas (texto do jogo por chave, PT e EN). Em cima do
  painel geral, o boneco do primeiro lugar (a roupa dele, montada pelo servidor como os seguranças) com uma coroa, trocado
  quando o primeiro muda.
- **Aviso:** "{nome} entrou no Top 10 dos mais ricos!" para o servidor inteiro, uma vez por subida.
- **Contas de fora:** `Config.Ranking.Exclude` (as contas de teste do dono).
- **Analytics:** entrou no Top 10 (geral e da semana).

## O que fica para quem constrói
- Os intervalos exatos de gravar e ler (dentro do limite do Roblox), e o formato curto dos valores ($1,2M).
- Onde exatamente ficam os painéis na praça, dentro da folga de peso.
- Como o boneco do primeiro lugar é montado e atualizado sem travar o servidor.
