# Avenida do Assalto: acabamento do mapa (desenho curto)

**Por quê:** o dono pediu para olhar o que ainda está cru (21/12). A vistoria mostrou o seguinte:
- Todas as 1.151 âncoras já têm modelo do Blender.
- As reclamações antigas do dono aparecem resolvidas nas fotos.
- O cru que sobra é outro: paredes laterais e fundos lisos das lojas, gramado vazio e repetido, enfeites ainda em bloco, o deserto meio vazio, a placa lisa da praça, o sapê liso do Quiosque e as zonas 6 a 8 ("Em breve") quase vazias.

O dono escolheu o "acabamento do mapa" para depois da polícia.

**Objetivo:** o jogador não ver mais parede lisa, chão vazio nem enfeite de bloco nas zonas 1 a 5, na praça e em volta das bases. As zonas 6 a 8 continuam "Em breve", mas ficam bonitas de ver.

**Não objetivos:**
- Abrir as zonas 6 a 8.
- Mexer na interface. Ela vem com as telas novas que o dono vai mandar (parte B).
- Mudar regras de jogo.

**O que seria fracasso mesmo funcionando:**
- O celular pesar mais. As travas de triângulos por vista que já existem nos testes não podem estourar.
- Coisa nova onde o boneco engancha, em cima de pista, porta ou faixa.
- Ficar tudo igual e repetido.

**Abordagens consideradas:**
1. **Modelos novos no Blender + o gerador espalha** (o caminho de sempre, com a versão em blocos por baixo). Fica no estilo, é automático e testável. **Escolha.**
2. Texturas (imagens) nas paredes. Pesam no celular e saem do estilo de cor chapada.
3. Só mais cópias dos modelos que já existem. Barato, mas piora a repetição que a vistoria apontou.

**O desenho:**

1. **Laterais e fundos das lojas**
   - Modelos novos: janela lateral, calha, ar-condicionado, caixa de luz e cartaz.
   - Ficam por fora, nas paredes da fachada, porque os interiores da Joalheria e do Posto estão no limite de triângulos.
2. **Gramado**
   - Modelos novos: árvore alta, árvore florida, tufo de flores e toco.
   - O gerador espalha, sempre igual pela semente, em volta das bases e nos gramados das zonas 1 e 5.
   - Nada em pista, caminho, terreno de base ou porta. A árvore só bate no tronco.
3. **Enfeites que viram modelo**
   - Caixa de correio, trave do campinho, balanço com pneu, toalha de praia, bola de mato, telão neon e poça de lava.
   - A versão em blocos de hoje fica por baixo de reserva.
4. **Deserto e praça**
   - **Deserto:** ossada, placa velha e poste torto, espalhados nos vazios da zona 3, junto com os cactos e as pedras que já existem.
   - **Praça:** o ponto de nascer vira um disco com a estrela do jogo.
   - **Quiosque:** o sapê ganha palha em camadas, com o mesmo id do modelo.
5. **Zonas 6 a 8 bonitas sem abrir**
   - A barreira da zona 5 para a 6 vira um portal "Em breve" com luzes.
   - As praças vazias ganham canteiros, árvores, cerca de obra colorida e as máquinas que já existem.
   - As poças de lava viram modelo.
6. **Fechamento:** checks, documentos, folha de fotos e álbum, e o "sim" do dono antes de publicar.

**Fica a critério de quem constrói:**
- o desenho exato de cada modelo, no estilo redondo dos bichinhos;
- quantos de cada coisa, dentro das travas de triângulos;
- os pontos exatos de cada peça.
