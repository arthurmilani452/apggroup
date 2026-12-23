# Natal na Avenida do Assalto: plano

**Pedido do dono (23/12/2026):** "Começar o Natal", em resposta à proposta: praça com árvore gigante e luzes, neve no mapa, gorro nos bichinhos e um presente por dia para quem jogar. Feito aqui, sem gastar créditos; fotos antes de publicar. Nada é publicado nem enviado ao Roblox sem um "sim" novo.

**Ideia central:** o evento liga e desliga pela data. Nada muda no gerador do mapa (`avenida/builder`) nem no arquivo do lugar além dos scripts: o servidor, ao ligar dentro do período, troca o chafariz pela árvore, põe os enfeites e pinta de neve. Num servidor que liga fora do período, o jogo é exatamente o de hoje.

## Regras que valem para todas as frentes
- Preços, tempos, polícia, tutorial, controles e saves antigos não mudam. O save só ganha `Natal = { Day = 0, Count = 0 }`.
- O servidor decide o presente (se pode, o quê, quanto). A tela só mostra.
- Enfeite nunca engancha: sem colisão, toque nem consulta. A única colisão nova é a do Ladrão Noel (um cilindro invisível de 2,4 x 5).
- Tetos: 10.000 peças do gerador (não muda), 12.000 peças com o mapa trocado, 600.000 triângulos por vista. O Natal inteiro na praça usa no máximo 26.000 triângulos.
- Tudo redondo e bem-feito, no estilo dos modelos atuais. Nada copiado de outro jogo, nada de arquivo de terceiros.
- Sem o modelo (não enviado ou não carregou), o chafariz fica como está e o presente continua funcionando.
- Textos em pt e en no `Strings.luau`. Comentários em português, no estilo dos arquivos vizinhos.
- Não publicar, não enviar nada ao Roblox, não fazer push, não gastar créditos, não instalar nada, não chamar outros agentes, não encerrar programas que não iniciou.
- Cada frente trabalha na sua pasta e só nos seus arquivos; faz commit no seu branch com as duas linhas de atribuição que já estão nos commits do repositório.

## Config (Frente B escreve; as outras leem com estes nomes)
```lua
Config.Natal = {
	From = 1797994800, -- 23/12/2026 00:00 de Brasília
	Until = 1799290800, -- 07/01/2027 00:00 de Brasília (o último dia é 6 de janeiro)
	Test = nil, -- true liga fora do período (só testes e fotos); nunca publicar com true
	UtcOffset = -3,
	FarmSeconds = 180, -- o dinheiro do presente: tantos segundos da renda da farm do jogador
	Gifts = { -- o presente número n (na roda, de 5 em 5); Money = vezes o dinheiro acima
		{ Money = 1, Smoke = 1, Banana = 1 },
		{ Money = 1, Decoder = "Comum" },
		{ Money = 1, Parts = 10 },
		{ Money = 1, Smoke = 2 },
		{ Money = 3, Decoder = "Raro" },
	},
	Hold = 0.5, PromptDistance = 12, Rate = 2,
	GiverAt = { 0, 1.3, 8.2 }, -- o Ladrão Noel: na beira da base da árvore, de frente para o disco de nascer
	Scene = { -- modelo, x, y, z, giro em graus, escala
		{ "VaralNatal", 0, 0.3, 0, <giro>, 1 }, -- 8, nos ângulos 30, 105, 135, 165, 195, 255, 300, 330
		{ "BengalaDoce", ... }, -- 14, em par na boca de cada caminho das bases (90, 120, ..., 270 graus), raio 46,5, a 5,2 do eixo
		{ "BonecoNeve", ... }, -- 2 no gramado do lado da avenida, raio 52, 45 e 315 graus
	},
	Snow = { Ground = { "bairro", "nobre", "financeiro" } }, -- regiões do xadrez que usam xadrez_montanha (já enviada)
	Weather = { Kind = "Neve", ... Rate = 45 }, -- a neve que cai em todas as zonas e na praça, menos no Vulcão
}
```
Ângulo na praça: x = r cos(a), z = r sin(a); a avenida está em 0 (+x), o disco de nascer em (0, 28), os caminhos das bases em 90 a 270. O topo do piso do meio é 0,30.

`Workspace:SetAttribute("Natal", true)` diz às telas que o evento está ligado neste servidor.

## Frente A: arte (branch natal-arte)
Arquivos: `avenida/art/blender/Natal.py` (novo), `build_all.py`/`models.json`/`out/*.fbx`, `avenida/art/icones_base.py` + `avenida/art/icons/presente.png` e `noel.png`, `avenida/art/sons/natal.py` + `.ogg`, `avenida/tests/test_natal_modelos.py`. **Não** mexe no Config (só diz os nomes).

Modelos (origem = peça Pivot no chão; frente = -Z; nomes de peça `<Rótulo>_<RRGGBB>[_<Material>]`):
| Modelo | Medida | Teto |
|---|---|---|
| ArvoreNatal | no frame do pé do chafariz. Base redonda de pedra coberta de neve: diâmetro 22, topo liso em y = 1,0 (a colisão do chafariz continua por baixo). Tronco dentro de um diâmetro de 3 até y = 6. Folhagem de y = 6,6 a 33, saia mais larga com raio 8,5, camadas gordinhas com neve nas pontas; estrela dourada grande até y = 38. Bolas, laços, festão. Lâmpadas em 3 grupos de rótulos `Luz1`, `Luz2`, `Luz3` (Neon). Caixas de presente em cima da base, raio 4,5 a 8,5, deixando livre o setor de 50 graus em volta de +Z | 9.000 triângulos, 16 cores |
| VaralNatal | fio do alto da árvore até um poste da praça: ao longo de +X, de (1,2; 31; 0) a (41,6; 10,0; 0), com barriga suave (nunca abaixo de 9,5), 14 lâmpadas em Luz1..3 | 450 |
| BengalaDoce | bengala de açúcar 6 de altura, listras em espiral vermelhas e brancas, laço verde, montinho de neve no pé | 260 |
| BonecoNeve | boneco de neve ladrão: 3 bolas, máscara preta de ladrão, nariz de cenoura, cachecol listrado, saquinho com $; 5,5 de altura | 1.100 |
| LadraoNoel | o mascote do jogo (o personagem do `estatua()` em Praca.py) colorido, vestido de Papai Noel: casaco e gorro vermelhos com pele branca, máscara de ladrão, saco de presentes nas costas, uma mão estendendo um presente; 5,2 de altura | 3.500 |
| GorroNatal | gorro de Papai Noel de 1 stud de largura na barra; origem no centro da barra (onde assenta na cabeça) | 200 |

Ícones 512 x 512 no estilo dos outros: `presente` (caixa com laço) e `noel` (a cabeça do Ladrão Noel).
Sons feitos por conta (numpy, sem arquivo de fora), nas medidas dos outros: `presente.ogg` (guizos e um acorde alegre, até 1,6 s, -24 LUFS) e `caixinha.ogg` (Jingle Bells de 1857, domínio público, em caixinha de música, laço perfeito de 16 a 24 s, -30 LUFS).
Entrega: fotos no Blender de cada modelo, contagem de triângulos, os testes de `test_blender_models.py` passando.

## Frente B: servidor (branch natal-servidor)
Arquivos: `Shared/NatalRules.luau` e `Game/Natal.luau` (novos), `Config.luau`, `Strings.luau`, `Data.luau`, `Models.luau` (o gancho da pintura), `Main.server.luau`, `Economy.luau` (só o Snapshot), `Analytics` se preciso, `tests/natal_spec.luau`, `tests/test_natal.py`, `tools/smoke/natal_check.py`.

`NatalRules` (puro, o Lune testa):
- `Active(cfg, now) -> boolean`: `cfg.Test == true` ou `From <= now < Until`.
- `Day(cfg, now) -> number`: o número do dia de Brasília.
- `CanClaim(cfg, state, now) -> (boolean, "NATAL_OVER" | "NATAL_TODAY"?)`: relógio para trás nunca dá outro presente (só com dia maior que o salvo).
- `Gift(cfg, count, income) -> { Number, Money, Smoke, Banana, Parts, Decoder }` do próximo presente (count = quantos já pegou); Money = round(vezes * FarmSeconds * income).
- `Apply(cfg, config, data, now, income) -> gift?`: marca o dia e soma tudo no save de uma vez; ferramenta acima do limite da mochila (Config.Escape.<X>.Max) vira dinheiro pelo preço dela.
- `SnowColor(modelName, label, hex) -> hex?`: a cor com neve (mistura com 0xF2F7FF) só para modelos do lado de fora: folhagem de árvores, arbustos, cercas vivas e telhados, lajes e chaminés de casas; nunca itens, armas, móveis, interiores, bichos, fardas, palmeira, cacto.

`Game/Natal.luau`: `Init()` roda depois do `Models` e antes do `Swaps` na lista SYSTEMS. Se ativo: pinta de neve (o gancho roda no `Models.Prepare`, então a decisão "ativo" tem de existir antes do Models.Init: use `NatalRules.Active(Config.Natal, os.time())`), troca o xadrez das regiões, e, com o modelo `ArvoreNatal` pronto, faz a âncora do chafariz virar a árvore (atributo Model3D trocado, sem Fountain, sem Alpha_*, sem os Attachment Jato) e tira a estátua; cria as âncoras da `Scene` e a do Ladrão Noel numa pasta `Workspace.Map.Natal`, no formato que o `Swaps` já troca. O prompt fica no Ladrão Noel (ou no chafariz, sem o modelo). `Natal.Claim(player)` confere: perfil carregado e salvável, tutorial terminado, perto (PromptDistance + folga), vivo, taxa; aplica, manda `Event "NatalGift"` com o presente e quanto falta, manda o State e salva. `Snapshot().Natal = { Count, Ready }` só com o evento ativo (Ready recalculado na virada do dia).

## Frente C: telas (branch natal-tela)
Arquivos: `StarterPlayerScripts/Natal.luau` (novo), `ClientMain.client.luau`, `Critters.luau` (o gorro), `Weather.luau` e `Shared/WeatherRules.luau` (a neve do evento), `tools/smoke/screens_check.py` (linhas e fotos do cartão), `tests/test_natal_tela.py`. Não mexe no Config, no Strings nem no AssetIds (usa as chaves abaixo; enquanto a frente B não junta, testa com valores de mentira).
- Lê `Workspace:GetAttribute("Natal")`; sem ele, nada liga.
- Luzes: as peças `Luz1_`, `Luz2_`, `Luz3_` da árvore e dos varais acendem em revezamento (0,6 s); com `LessMotion` ficam acesas paradas; longe (mais de 220 studs) não gastam nada.
- Placa em cima do Ladrão Noel: o ícone `presente` balançando e "PRESENTE DO DIA" quando há presente; "VOLTE AMANHÃ" e o tempo que falta quando já pegou.
- Aviso uma vez por entrada, depois do título e do tutorial, se o presente do dia está esperando.
- Cartão do presente (`Event "NatalGift"`): com o kit de telas; a caixa treme, abre com estouro de quadrinho e confete, e mostra o que veio com ícone e quantidade, "PRESENTE n", e o de amanhã. Botão "VALEU!". Cabe no celular deitado e em pé; controle e teclado; respeita LessMotion e o modo de som.
- Som `som_natal_presente` ao abrir; `som_natal_caixinha` em laço baixinho, com posição na árvore (some a 70 studs), que obedece ao botão "Som de fundo" (`AmbienceOff`).
- Gorro (`GorroNatal`) na cabeça de cada pombo, caranguejo, cachorro e gato, uma peça a mais por cor, junto do corpo no BulkMoveTo; com LowGfx, sem gorro.
- Neve caindo do `Config.Natal.Weather` em todas as zonas e na praça (0), menos no Vulcão.

Chaves de texto (a B escreve em pt e en): NATAL_PROMPT "Abrir presente", NATAL_GIVER "Ladrão Noel", NATAL_READY "PRESENTE DO DIA", NATAL_WAIT "VOLTE AMANHÃ", NATAL_CALL "O Ladrão Noel tem um presente para você na praça!", NATAL_TITLE "PRESENTE {n}", NATAL_THANKS "VALEU!", NATAL_TOMORROW "Amanhã: {what}", NATAL_LAST "Feliz Ano Novo!", NATAL_TODAY "Você já abriu o presente de hoje. Volte amanhã!", NATAL_OVER "O Natal acabou. Até o ano que vem!", NATAL_TUTORIAL "Termine o primeiro golpe para ganhar presente".

## Frente D: fotos e junção (quem coordena)
`tools/preview/export.py --natal` aplica a mesma cena e a mesma neve lendo o `Config.Natal` e o `NatalRules` pelo Lune; folhas `80_natal_praca`, `81_natal_mapa`, `82_natal_modelos` e `83_natal_presente`; juntar, suíte inteira, conferências ao vivo, fotos ao dono, e só com "sim": enviar 6 modelos, 2 ícones e 2 sons e publicar a v17.

## Decisões
- N1: a árvore no lugar do chafariz, e não ao lado: é a primeira coisa que se vê ao nascer e não tira espaço de ninguém. Custo se errada: uma linha do Config.
- N2: um presente por dia do calendário de Brasília, sem perder a conta de quem falta um dia.
- N3: a praia e o deserto continuam com areia; neva em cima deles.
- N4: o presente vale 3 minutos da farm do próprio jogador, então ajuda sem pular etapas.
