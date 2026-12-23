# Página do jogo no Roblox: o que colar

Tudo aqui existe na v17, que está no ar. Hoje a página está sem descrição e sem gênero.

## Nome

**[BETA] Avenida do Assalto**

No Natal, se quiser: `[BETA] Avenida do Assalto 🎄` (tire o enfeite depois de 6 de janeiro). Trocar de nome muitas vezes atrapalha quem procura o jogo.

## Descrição (cole esta: português e inglês juntos)

```
🚨 BETA: o jogo está no ar e ainda está crescendo! Pode ter erro, e muita coisa vai mudar.

Roube, fuja e fique rico!
💰 Assalte as lojas da avenida: da pastelaria à joalheria
🚓 Fuja da polícia com o malote na mão
🏠 Leve tudo para a sua base e melhore a casa, a farm e o cofre
😈 Invada a base dos vizinhos e proteja a sua
🌞 Encare o golpe do Museu do Sol

Ache um erro ou tenha uma ideia? Use o botão Opinião dentro do jogo.

🚨 BETA: the game is live and still growing! Expect bugs and big changes.

Rob, run and get rich!
💰 Rob the shops along the avenue
🚓 Outrun the police with the loot bag
🏠 Bring it home: upgrade your house, farm and vault
😈 Break into your neighbors' bases and protect yours
🌞 Take on the Sun Museum heist

Found a bug? Tell us with the Feedback button in the game.
```

## Descrição completa, uma por língua (para a parte de traduções do painel)

### Português

```
🚨 JOGO EM BETA 🚨
A Avenida do Assalto já está no ar, mas ainda está crescendo. Pode aparecer erro, e muita coisa vai mudar.

ROUBE, FUJA E FIQUE RICO!
💰 Assalte lojas em 5 zonas: Bairro, Praia, Deserto, Cidade Neon e Bairro Nobre
🚓 Pegue o malote e corra: o dinheiro só é seu quando chega na sua base
🍌 Despiste a polícia com fumaça, casca de banana, skate, lixeiras e bueiros
🏠 Melhore a sua casa, a cerca, a farm de dinheiro e o cofre
🏃 Treine na esteira para correr mais
😈 Invada a base dos vizinhos com decodificadores e tranque a sua com pistões
🌞 Resolva o desafio do Museu do Sol
🏆 Entre no ranking dos mais ricos

Achou um erro ou teve uma ideia? Use o botão Opinião dentro do jogo: chega direto no nosso time.
```

### English

```
🚨 GAME IN BETA 🚨
Avenida do Assalto is live, but it is still growing. You may find bugs, and a lot will change.

ROB, RUN AND GET RICH!
💰 Rob shops in 5 zones: Suburb, Beach, Desert, Neon City and Uptown
🚓 Grab the bag and run: the money is only yours once it reaches your base
🍌 Lose the police with smoke, banana peels, a skateboard, trash bins and manholes
🏠 Upgrade your house, fence, money farm and vault
🏃 Train on the treadmill to run faster
😈 Break into your neighbors' bases with decoders and lock yours with pistons
🌞 Solve the Sun Museum challenge
🏆 Climb the richest players ranking

Found a bug or have an idea? Use the Feedback button in the game: it goes straight to our team.
```

### Linha de Natal (ponha no começo e tire depois de 6 de janeiro)

```
🎄 NATAL: neve na avenida e um presente por dia do Ladrão Noel, até 6 de janeiro!
🎄 CHRISTMAS: snow on the avenue and a daily gift from Robber Claus, until January 6!
```

## Gênero

**Ação > Ação em mundo aberto** (Action > Open World Action): o que mais se faz é roubar e fugir pela avenida.
Segunda opção: **Simulação > Tycoon**, pela base e pela farm. O Roblox só deixa trocar uma vez a cada 30 dias, então escolha antes de ligar o anúncio.

## Imagens

| Onde | Arquivo | O que mostra |
| --- | --- | --- |
| Ícone (512 x 512) | `icone.png` | o ladrão rindo com o saco de dinheiro, luz da polícia atrás |
| Ícone, outra opção | `icone_beta.png` | o mesmo com o carimbo BETA |
| Página, 1ª (até 6 de janeiro) | `pagina_natal.png` | a fuga com neve, gorro e presentes, com o logo e BETA |
| Pronta, espera o sim para ser a 1ª até 6 de janeiro | `pagina_noel.png` | personagem grande: o Ladrão Noel foge com o presentão, o policial atrás, neve e NATAL! |
| Página, 2ª | `pagina_golpe.png` | o golpe na joalheria: laser, alarme e a gaveta do caixa |
| Página, 3ª | `pagina_invasao.png` | personagem grande: o vizinho foge com o diamante e o dono leva um susto |
| Página, 4ª (vira a 1ª depois de 6 de janeiro) | `pagina_roubo.png` | personagem grande: o ladrão com o saco, o policial atrás e o +$1.000.000 |
| Guardada | `pagina_fuga.png` | a primeira fuga: polícia atrás, avenida, logo e BETA |
| Guardada | `pagina_base.png` | a primeira base: cheia, com três vizinhos levando o dinheiro |
| Tela de carregamento | `capa_carregando.png` | sem texto; no jogo é a imagem `capa_carregando` do AssetIds |

São desenhos feitos com os nossos modelos, não fotos do jogo. O Roblox pede que a página mostre o que o jogador encontra, então vale pôr também 2 ou 3 fotos tiradas dentro do jogo depois delas.

## Onde colar

1. Painel do criador (create.roblox.com), jogo Avenida do Assalto.
2. Nome, descrição e ícone: Configurações > Lugares > o lugar com a estrela.
3. Imagens da página: no mesmo lugar, Miniaturas. Há uma aba para a página do jogo e outra para a página inicial.
4. Gênero: Configurações de publicação > Detalhes do jogo.

Dá para fazer nome, descrição, ícone e imagens pela Open Cloud, a API que já usamos para publicar. A chave precisa das permissões `universe.place:write` (nome e descrição) e `asset:write` (ícone e imagens). Nada foi enviado.

## Refazer as imagens

```bash
python3 capa.py
```

Precisa do Blender como módulo do Python (bpy 5.x), Pillow e numpy. A letra do logo é a Bangers, livre para uso (licença em `Bangers-OFL.txt`).
