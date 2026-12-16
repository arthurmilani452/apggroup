# AVENIDA DO ASSALTO: teste fechado (zonas 1 a 5)

Arquivo para abrir no Roblox Studio: **`avenida/place/AvenidaDoAssalto.rbxlx`**

## Como o jogo funciona
- **Base:** cada jogador nasce no próprio terreno (7 terrenos), com cofre, farm, casa e portão. O cofre enche sozinho; segure E nele para recolher.
- **Avenida:** a praça leva a 5 zonas, cada uma com luz própria e estabelecimentos (Pastelaria, Quiosque, Posto, Eletrônicos, Joalheria).
- **Assalto:** segure E no caixa da loja. Toca o alarme, os seguranças correm atrás de você. Leve o malote para a base e ganhe dinheiro e itens.
- **Malote:** dá para derrubar e roubar de quem carrega. Caído no chão, some em 20 s.
- **Invasão:** decodificadores abrem a porta de outra base e dão 40% do cofre (o segundo invasor pega 40% do que sobrou). Depois a base fica protegida por 3 min.
- **Ferro-Velho:** balcão da praça para comprar armas (Soco, Chinelo, Taco de Madeira, Pé de Cabra, Estilingue, Taco de Alumínio, Pistola), pistões e decodificadores.
- **Combate:** sem sangue. Fôlego zero deixa o alvo tonto por 3 s. Na praça só leva dano quem carrega malote.
- **Progresso salvo:** dinheiro, base, armas, tutorial (DataStore). **Idiomas:** português e inglês, automático.
- **Controles:** PC: clique = atacar, E (segurar) = interagir. Celular: botão ATACAR e botão Base. Botão Ajustes: "Gráficos baixos".

## Como abrir e testar
1. Abra `avenida/place/AvenidaDoAssalto.rbxlx` no Roblox Studio.
2. **Game Settings > Security:** ligue *Enable Studio Access to API Services* (para testar o save).
3. **Test > Start** (ou Test > Clients and Servers com 2 ou 3 jogadores) e siga a lista de teste abaixo.
4. Celular: **Test > Device**, aparelho deitado de 844 x 390.
5. Algo deu errado? Olhe a janela **Output** (View > Output). Não deve aparecer `[ClientMain] ... falhou` nem erro vermelho.

## Lista de teste no Studio
Faça na ordem. Cada item diz o que fazer e o que deve acontecer. Se algo não bater, anote o número do item.

### A. Entrar e título
1. **Terrenos (2 jogadores):** cada um nasce no seu terreno; o outro não passa pelo portão; quem for empurrado para dentro sai pelo portão.
2. **Título (jogador novo, apague o save):** câmera na praça com faixas pretas, logo "AVENIDA / DO ASSALTO", botão JOGAR pulsando, "Pular ›" e "Teste fechado · v0.1"; HUD escondido. A câmera voa uns 9 s (praça, avenida até a zona 5, desce até a sua base) sem atravessar prédios nem o chão e termina olhando a sua casa. **Confira o enquadramento do voo.** JOGAR ou Pular corta o voo, a tela some em 0,5 s e o personagem nasce na base com a câmera normal e o HUD de volta. Sem clicar, sai sozinho em 20 s. Voltando (Tutorial >= 1) o voo é curto. PT e EN corretos.
3. **Tutorial:** pílula "1/5 Vá até a Pastelaria" com seta no mundo até o caixa (**confira a direção da seta**); entrar na zona 1 vira "2/5 Segure E no caixa"; segurar E vira "3/5 Leve para casa!"; a primeira entrega gira a câmera 2 s em volta da casa e vira "4/5 Melhore a farm" (seta de tela no botão Base); comprar Farm 2 vira "5/5 Compre o Chinelo" com seta até o Ferro-Velho; comprar o Chinelo mostra 2 s a Quiosque "Novo na avenida: Quiosque!" e a pílula some. Sair e voltar retoma o passo; quem já tem Farm 2 ou Chinelo pula o passo. Cutscene curta não roda (e para na hora, devolvendo a câmera) se estiver nocauteado, com malote ou com alarme.

### B. Base e economia
4. **Cofre e compras:** o cofre enche sozinho; segurar E recolhe (a fração fica no cofre); comprar Farm 2 tira $100 e aumenta a renda; sair e voltar mostra o cofre cheio (até o limite da casa). Pistão, decodificador, arma e estrela só compram perto do balcão do Ferro-Velho (longe aparece "Vá até o Ferro-Velho"); melhorias da base só dentro do próprio terreno.
5. **Painel da Base (celular deitado):** o botão Base dentro do terreno abre "MINHA BASE" pulando, cabe na tela, mostra cofre/renda/segurança e 5 linhas (Casa, Cercado, Farm, Velocidade, Fôlego) com o "próximo:" certo. Botão verde (MELHORAR) com dinheiro, cinza com preço sem dinheiro, cinza "MÁX" no máximo; dois toques rápidos compram uma vez; sem dinheiro avisa e treme. Fora do terreno: "Vá até a sua base"; sair com o painel aberto fecha o painel.
6. **Painel do Ferro-Velho:** segurar o prompt no balcão abre "FERRO-VELHO" com carteira e Peças e as abas Armas, Pistões e Decodificadores (a troca de aba anima). Armas: cartas com estrelas, "Dano/Alcance", "$500" verde com dinheiro, "Subir ★N" para arma que já tem, "★MÁX" na ★3, "$25K + Planta" cinza sem a Planta. Pistões: pontos, preço e "você tem N". Decodificadores: Comum a $5K; Raro/Épico "Só no assalto". A lista rola com o dedo, Esc / X / tocar fora fecham, só um painel por vez, e andar mais de 20 studs do balcão fecha. **Confira se o ★ aparece (fonte Fredoka One).**

### C. Assalto e malote
7. **Assalto completo (marco 1):** correr até a Pastelaria, segurar E 3 s no caixa (sirene e luz ligam; o outro jogador vê o prompt sumir), levar o malote para casa e ver +$60 (aviso, dinheiro subindo, confete). A loja fecha 20 s só para você ("Fechado! Reabre em Ns"). Soltar antes de 3 s, ser nocauteado ou **sair do jogo segurando o caixa libera o caixa para o outro**. O HUD mostra carteira, renda, fôlego, decodificadores, Peças e botão Base; o Reset do Roblox está desligado; PT e EN corretos.
8. **Malote nas costas:** para ter um malote sem assaltar, use o Command Bar: `require(game.ServerScriptService.Game.Carry).Give(player, {Kind="shop", Amount=500, ShopId="Pastelaria"})`. Ele aparece nas costas e brilha, a velocidade cai 25%, a arma vai para a mochila e não equipa. Entrar no terreno entrega na hora (carteira, itens sorteados, chuva de dinheiro, aviso); a primeira entrega mostra o evento de primeira entrega.
9. **Malote caído:** nocaute ou sair do jogo derruba um malote dourado com prompt "Pegar" (segurar E 0,5 s). **Outro jogador consegue pegar e entregar** (itens sorteados para ele); **o malote continua com o jogador mesmo se ele for empurrado para fora de uma porta fechando**. O dono de um malote de invasão que pega o próprio malote vê o valor voltar ao cofre. Em 20 s sem ninguém, o de assalto some e o de invasão volta ao cofre da vítima. Dois jogadores segurando E juntos: só um leva.
10. **Limites do malote:** 3 min segurando faz ele cair; teleportar com ele faz cair ali; entrega rápida demais (teleportar para dentro do terreno logo depois de pegar) derruba em vez de entregar; morrer/resetar o deixa no chão; quem já tem malote não pega outro.

### D. Combate
11. **Soco e fôlego:** clicar sem ferramenta dá Soco e tira fôlego de outro jogador à frente (cone de 70 graus, sem acertar através de parede). O fôlego só volta (10/s) após 4 s sem dano. Fôlego zero deixa o alvo tonto e parado 3 s, solta malote e caixa, e levanta cheio com 2 s sem dano. Quem está parado ou protegido não leva dano; na praça só leva dano quem carrega malote; o dono dentro da base leva metade. **Confira a sensação do empurrão (knockback).**
12. **Armas:** comprar no Ferro-Velho põe a ferramenta na mochila (sem repetir, nem depois de morrer). Chinelo, Estilingue e Pistola acertam por mira (rastro azul/verde); Taco de Madeira empurra cerca de 10 studs; Pé de Cabra quebra o portão do outro (3x), não o seu; Taco de Alumínio acerta todos num raio de 7; Pistola gasta 8 tiros e mostra "RECARREGANDO..." 1,5 s. Com malote não ataca (some o botão ATACAR). **Confira a pegada (Grip) e a direção do balanço de cada arma, e o atributo `Ammo` da Pistola (ainda não há contador na tela).**

### E. Seguranças, câmeras e lasers
13. **Seguranças:** cada posto tem um segurança uniformizado (pasteleiro de branco com chapéu, salva-vidas de vermelho e amarelo), passeando até 8 studs do posto. Sem alarme não persegue. Com alarme, o mais perto (raio 40) corre atrás do jogador mais próximo, bate (tira fôlego) e não passa de 60 studs do posto (volta andando). Bater nele o faz perseguir 10 s; vida zero o deixa tonto 20 s e ele volta cheio ao posto. O pasteleiro nunca bate: grita "PEGA LADRÃO!" uma vez. **Confira os pés no chão, andando, com a altura certa (R15, HipHeight 2), se não fica "pesado" e se contorna balcões.**
14. **Câmeras e lasers:** nos Eletrônicos, com alarme, ficar 2 s à vista de uma câmera (cone de 70 graus, até 40 studs, sem parede) traz reforço pela porta dos fundos (máx. 2). Na Joalheria os 4 lasers ligam e desligam a cada 2 s; pisar num ligado tira 15 de fôlego e liga o alarme; pular alto (acima de 6 studs) passa por cima.

### F. Invasão (3 jogadores)
15. **Portão:** dono A com cerca de Madeira ou Alambrado e segurança 2 (dois pistões de Ferro numa Casa de Madeira); B e C com 1 decodificador Comum cada. Bater no portão tira vida (`HP`/`MaxHP` do `Built.Gate`) e dá alarme ao dono (no máximo um a cada 20 s). Vida zero deixa o portão transparente e sem colisão 30 s (tiros passam), volta cheio e recupera 5%/s 10 s após o último golpe. Pé de Cabra é 3x mais rápido; a Cerca de Madeira dá para pular. O escudo de novato fica desligado no Studio (`Config.Invasion.StudioShield = false`); para testar, ponha `true` e confira a placa com o tempo e "Escudo de novato...".
16. **Porta e decodificador:** B e C seguram E na porta 1 s (cada um gasta 1 Comum; o dono recebe o alarme). Afastar mais de 10 studs ou ser nocauteado perde o decodificador ("Decodificador perdido!"). Com os dois perto, em 1,5 s os pontos somam 2/2, os pistões descem, a porta gira para dentro e fica sem colisão 25 s. **Confira a descida dos pistões, o giro da porta (85 graus) e o portão com o modelo 3D, com e sem `Models3D`.**
17. **Cofre:** com a porta aberta o dono vê "O cofre está trancado durante o alarme!". B segura E 3 s e sai com 40%; C pega 40% do que sobrou; B de novo vê "Você já pegou um malote nesta abertura". A recebe "B roubou $X".
18. **Fechar a porta:** pistões sobem, quem ficou dentro sai pela frente, o alarme desliga e A fica 3 min protegido (portão sem dano, porta recusa decodificador). Comprar pistão, cercado ou casa durante a invasão mantém prompts, portão e porta como estavam.
19. **Casa sem pistão (segurança 0):** a porta fica aberta para todos; segurar E no cofre o tranca só durante os 3 s e liga o alarme; soltar antes destranca e desliga, sem proteção; o roubo completo tranca o cofre 25 s e dá 3 min de proteção.
20. **O dono foge:** com decodificador trabalhando ou porta aberta e B e C dentro, A sai do jogo: B e C recebem "O dono fugiu! +$X" (40% do cofre, valor igual para cada) e A volta com 60%. Sem invasão, sair não tira nada. Invasor que sai perde o decodificador. Dono que volta dentro dos 3 min continua protegido.

### G. Mundo, efeitos e visual
21. **Luz e placas:** andar da praça ao fim da zona 5 e ver a luz mudar em 1,5 s em cada arco (1 sol, 2 praia, 3 deserto com névoa, 4 neon roxo, 5 dourado) e voltar ao normal na praça e nas bases. As placas só aparecem de perto e não atravessam paredes: nome do dono de longe (até 300 studs), cartão "Cofre / Segurança / Protegida 2:31 ou Escudo de novato" a menos de 90 studs, nome da zona/perigo/arma recomendada em cada arco, "Reabre em 0:42" sobre o caixa só para quem assaltou.
22. **Contornos:** todo personagem tem contorno preto (não aparece atrás de parede); quem leva malote fica dourado; o segurança que persegue fica vermelho; com mais de 24 por perto só os mais próximos têm contorno.
23. **Efeitos (um a um):** sirene da loja com luz vermelha girando; pistão/portão com fumaça e faíscas; decodificador com faíscas e anel enchendo no sentido horário no tempo certo; tonto com 3 estrelas por 3 s; impacto diferente por arma e no segurança; chinelo voando e voltando; rastro azul (Estilingue) e verde (Pistola); balão "PEGA LADRÃO!" 1,5 s; câmera com cone vermelho só enquanto vê alguém (**o cone sai pela frente, o -Z da câmera; senão troque o eixo em `CameraSpot` no FX**); laser brilhando ligado; chuva de notas ao entregar; malote dourado até entregar ou largar.
24. **Alarme do dono:** com outro jogador invadindo a porta, faixa vermelha pulsando "Fulano está invadindo a sua base!" no topo (avisos descem sem cobrir), seta vermelha até a porta, soco de FOV e tremida pequena sem perder o controle; some quando a invasão acaba e sozinha em 60 s.
25. **Gráficos baixos:** o botão Ajustes liga e desliga; ligado, somem partículas e luzes de efeito, Bloom e SunRays saem e os contornos caem para 8, mas sons, estrelas, balões, anel e avisos continuam.
26. **Telhados, toldos e morros:** os telhados, toldos e morros (WedgeParts) têm cumeeira (pontas para cima), não vales. Cada loja mostra o letreiro certo. A colina da zona 5 perto da barreira não serve de rampa para pular para as zonas 6 a 8.
27. **Desempenho (celular):** no emulador (Test > Device) o mapa tem cerca de 84 luzes e 5,5 mil peças; veja se a taxa de quadros é boa. Se estiver lenta, ligue Gráficos baixos e compare. Anote o aparelho e se melhorou.
28. **Toque (844 x 390):** o HUD, o Ajustes, o JOGAR/Pular, os painéis e os botões cabem e respondem ao toque. Alguns botões têm só 21 a 30 px de altura: **avise quais são difíceis de tocar**.

### H. Analytics
29. **Eventos:** `primeiro_assalto`, `assalto`, `primeira_invasao`, `invasao_fim` e `sessao_fim` só aparecem no Creator Hub > Analytics > Custom events depois de publicar e de algumas horas. No Studio nada é enviado: o Output mostra uma linha `[Analytics] (Studio, não enviado)` por evento (para enviar de verdade, `Config.Analytics.LogInStudio = true`). Os dois eventos "primeiro" saem uma vez por jogador, mesmo saindo e entrando de novo.

## Modelos 3D, efeitos, sons e animações (opcionais)
O jogo já vem com tudo montado com peças. Para trocar por algo melhor:
- **`ReplicatedStorage > Models3D`:** um Model (ou MeshPart) com o nome exato troca a peça. Nomes: `Casa1` a `Casa4`, `Cerca1` a `Cerca3`, `Farm`, `Cofre`, `Porta`, `Pistao<Id>` (por exemplo `PistaoFerro`), `Malote`, o id de cada arma (`Soco`, `Chinelo`, `TacoMadeira`, `PeDeCabra`, `Estilingue`, `TacoAluminio`, `Pistola`) e o tipo de cada segurança (`Pasteleiro`, `SalvaVidas`, `Posto`, `Eletronicos`, `Joalheria`; o modelo de segurança precisa de `HumanoidRootPart`). Scripts que vierem junto são ignorados. Gere o modelo no gerador de 3D do Studio ou importe `.glb`/`.fbx`.
- **`ReplicatedStorage > VFX`:** uma peça com um `ParticleEmitter` e o atributo `EmitCount` (número de partículas por disparo) troca o efeito em código. Nomes: `Siren`, `Pistons`, `Decoder`, `Dizzy`, `Hit_<idDaArma>` (por exemplo `Hit_Soco`), `Hit_Guard`, `Throw`, `Tracer`, `Shout`, `CameraSpot`, `Laser`, `CashRain`, `BagGlow`. Sem `EmitCount`, vale `Config.FX.VFXEmitCount`.
- **Sons:** em `Config.Sounds` cole IDs (`rbxassetid://...`). Vazio = silêncio, sem erro.
- **Animações:** em `Config.Animations` (`GrabCash`, `Carry`, `Dizzy`, `Punch`, `Melee`, `Throw`, `Shoot`) cole IDs de animação. Vazio = animação padrão. O ID precisa ser da mesma conta ou grupo dono do jogo.
- **Ícones na tela:** `Shared/AssetIds.luau`, vazio por enquanto (a tela mostra um rótulo de texto). Os 21 ícones prontos estão em `avenida/art/icons/` e serão enviados ao Roblox em um passo futuro, que preenche esse arquivo.
- **Arte de conceito:** `avenida/art/concept/`.

## Ajustar o jogo
Todos os números ficam em `ReplicatedStorage > Shared > Config`: renda, preços, armas, seguranças, zonas, invasão, malote, tutorial e analytics. Duas chaves úteis no Studio: `Config.Invasion.StudioShield` (escudo de novato, desligado no Studio) e `Config.Analytics.LogInStudio`.

## Antes de publicar
- **Game Settings > Security:** *Enable Studio Access to API Services* ligado (save).
- **Places > Server Size:** 7 jogadores.
- **Questionário de maturidade:** violência *Leve* (sem sangue).
- **Publicar:** no Studio, File > Publish to Roblox. Se preferir, peça à Claude para publicar pelo Open Cloud quando a experiência já existir.

## Para quem programa
- `avenida/src`: scripts (Luau), um arquivo por script. `avenida/builder/build.py`: gera o `.rbxlx` (mapa, luzes, scripts). Rode `python3 avenida/builder/build.py` depois de mudar qualquer coisa em `src` ou no gerador.
- Testes: `lune run avenida/tests/run`, `python3 -m pytest avenida/tests -q` e `selene avenida/src`.
- Prévia do mapa sem abrir o Studio: `avenida/tools/preview/README.md` (as folhas de contato ficam em `avenida/art/`).
- O servidor decide tudo: o jogador só pede ("ataquei", "comprar X") e o servidor confere. Detalhes das regras: `avenida/docs/GDD.md`.
