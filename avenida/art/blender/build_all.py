"""
Gera todos os modelos 3D do Avenida do Assalto (FBX + prévia PNG em out/), grava out/models.json
(triângulos, caixa em studs, centro, peças) e monta a folha de prévia avenida/art/blender/preview.jpg.

  python3 avenida/art/blender/build_all.py            # todos
  python3 avenida/art/blender/build_all.py Cofre      # só os que têm esse pedaço no nome do script

Precisa do Blender como módulo Python (pip install bpy, versão 5.x) e do Pillow.
"""
import importlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402

SCRIPTS = ["Chinelo", "TacoMadeira", "PeDeCabra", "Estilingue", "TacoAluminio", "Pistola",
           "Malote", "Decodificador", "Travas", "Cofre", "Caixa", "Macarico", "Ventosa", "SacoAreia", "Gota", "PanoMagico", "VaraPesca", "NotaChao",
           # modelos do mapa (fase 3): peça Pivot na origem, no chão
           "Vulcao", "Arvores", "Carros", "Rua", "Interiores", "Itens", "Montanhas", "Casas", "Barcos", "Marcos", "Trampolim", "Praia", "CasasBase", "Natureza", "Fachadas", "Construcoes", "Portas", "Neon", "Praca", "Bases", "Esteiras", "EsteirasNovas", "EsteirasNovas2", "EsteirasNovas3",
           # as esteiras tradicionais com tema (EsteiraTema<n>); as formas comuns moram na primeira
           "EsteirasTema", "EsteirasTema2", "EsteirasTema3",
           "Maquinas", "Bichinhos", "Tirolesa", "Mar", "Obras", "Sinalizacao", "DetalhesParede", "Enfeites", "DesertoPraca", "Museu",
           # as entradas das zonas e o tapume do fim da avenida (letras 3D por idioma: Letras3D.py)
           "Entradas",
           # a zona 6 por fora: o Banco Cofrão, o porco, o nome, a praça e a rua dele (a entrada, o poste, o vaso e as torres)
           "Cofrao",
           # a rua de cada zona: os postes, o que cruza a avenida no alto e a peça única de cada uma
           "RuaZonas",
           # os mesmos postes com a luminária de vidro: o globo transparente e a lâmpada dentro
           "PostesVidro",
           # peças da farda dos seguranças (parte C, Task 7): a Pivot no ponto onde cada uma encosta no membro do R15
           "Fardas",
           # as roupas dos cinco seguranças da casa (Seu Zé, Dona Neide, Tonhão, El Trovão e o Cavaleiro Dourado), no mesmo sistema das fardas
           "GuardasCasa",
           # as peças da fuga: bomba de fumaça, casca de banana, skate e os dois esconderijos
           "Fuga",
           # o helicóptero da polícia e o rolo de fumaça (a cena de abertura)
           "Helicoptero", "Fumacinha",
           # o fogo da mão quente, no saco das costas
           "FogoSaco",
           # o carro-forte de cada 10 minutos
           "CarroForte",
           # o painel do ranking e a coroa do primeiro lugar
           "Ranking",
           # os quatro painéis grandes de líderes, nos gramados da boca da avenida
           "Lideres",
           # as cinco lojinhas novas (parte D da noite): telhados e fachadas, itens, móveis
           "Lojinhas", "LojinhasItens", "LojinhasMoveis",
           # os letreiros gigantes das cinco lojas grandes, em cima do telhado
           "Letreiros",
           # três das lojinhas por dentro: a sala, o balcão e o que se mexe (o pincel das três é o SalasPincel.py)
           "SalaSorveteria",
           # o Natal: a árvore da praça, o varal, a bengala, o boneco de neve, o Ladrão Noel e o gorro dos bichinhos
           "Natal",
           # o hacker da vitrine do Lendário: a tranca de gambiarra do pedestal e o aparelho na mão
           "TravaLendario", "Geringonca",
           # a estante de troféus da base
           "Estante",
           # as peças de ouro da ficha limpa (o renascer), soldadas no R15 como as fardas, e o carimbo
           "Ouros",
           # o Banco Cofrão por dentro: a porta redonda do cofre, o saguão, o cofre, a furadeira, as pilhas e as peças do robô (soldadas no R15)
           "CofraoDentro",
           # a casa por dentro (Shared/HomeLayout): os níveis 1 e 2, o barraco do malandro e a casinha da vó
           "CasaDentroA",
           # as três fantasias da loja de Robux (Shared/Costume): cada peça com a Pivot no centro do membro
           "Fantasias",
           # os itens dourados e arco-íris vistos da rua: o arco-íris e a base do boneco inflável no telhado, e o cavalete da calçada
           "Brilho",
           # o clima maluco: a vela do apagão e o saco rasgado da chuva de dinheiro
           "Clima",
           # a casa por dentro (Shared/HomeLayout): os níveis 3 e 4, o pedestal dos troféus e as pilhas de dinheiro
           "CasaDentroB",
           # a mala trancada, na casa: a bancada, o Zé Gazua e as quatro malas; os oito achados e as ferramentas dele
           "Malas", "MalasAchados",
           # as peças dos golpes: as luas, a estrela, o anel do chão, a poeira, o raio, o passarinho e a sola
           "GolpesPecas",
           # o povo da rua: as peças do corpo, que todos dividem, e o modelo de cada pessoa (soldado no R15)
           "Pedestres",
           # o portão das bases: as duas folhas que abrem e o cadeado mascarado
           "Portoes",
           # o Expresso Cochilo, o trem abandonado do Deserto: por fora, por dentro, a porta que bate, o condutor, o trilho e as dunas
           "Trem",
           # as lojas grandes por dentro: o balcão, o piso e o que veste as paredes e o teto de cada uma
           "SalaoEletronicos",
           # a rua nova: o meio-fio com sarjeta, a quina, a rampa, a boca de lobo, a tampa do bueiro, a lombada, os remendos e a tinta
           "RuaNova",
           # as lojinhas por dentro: a sala, o balcão e o que se mexe de cada uma (builder/small_shops.ROOMS)
           "SalaPadaria", "SalaBrinquedos",
           # a Roda das Frutas da Praia: a roda, as seis cabines, a base, o siri da alavanca e o guarda-sol de quem pula
           "RodaFrutas",
           # a mala trancada: a bancada, o Zé Gazua e as quatro malas; os oito achados e as ferramentas dele
           # as lojas grandes por dentro: o balcão, o piso, as paredes e o teto e a peça que se mexe (builder/interiors.py: ROOM_LIMITS)
           "SalaoPosto", "SalaoPastelaria",
           # a corrida: os pórticos infláveis, o pódio, a capivara juíza, o cronômetro da praça e as peças da festa
           "Corrida",
           # a Praça do mês: o trio elétrico do Carnaval, os dois bonecos gigantes, a serpentina dos postes e a máscara de penas
           "PracaMes",
           # o jardim da Madame, no Bairro Nobre: a cerca viva do labirinto, os bichos podados, a estátua e o caminho
           "Labirinto",
           # o beco da Cidade Neon: o que veste as paredes do Arcade, o gato do espetinho e o cavalete de piso molhado
           "Beco",
           # a Joalheria e o Quiosque por dentro: o balcão que é a cara da loja, o piso, as paredes e o teto e a peça que gira
           "SalaoJoalheria",
           # as outras duas lojinhas do mesmo pincel da Sorveteria (SalasPincel.py): dentro de um relógio e o fliperama de 1989
           "SalaRelojoaria", "SalaArcade",
           "SalaoQuiosque",
           # a senha do dia, o cartão do ladrão e a quadrilha: o Barão Toucinho com a miniatura dele, a placa do cartão e a bandeira
           "Toucinho", "Desenhos",
           # a vingança: o cartaz de procurado, o carimbo gigante e a marca que fica no portão
           "Vinganca",
           "Disputa",
           # o Delegado Robô, o chefão de sábado: ele, a rosquinha, o buraco e a rachadura, as cinco peças e o mini que elas montam
           "Robo",
           # a Delegacia da Avenida (Shared/JailLook): a cela, o Sargento Bigode e as ferramentas da fuga
           "Cadeia",
           # o túnel da casa (Shared/TunnelLook): o alçapão, o Doutor Tatu, o carrinho de mina, o trecho e a tábua do mapa
           "Tunel",
           # a praça nova: o piso inteiro (o meio-fio, o calçadão de ondas, a rosa dos ventos e o mármore), o banco em arco e o caminho das bases
           "PracaNova",
           # o Ferro-Velho: o ônibus velho que virou loja na praça
           "FerroVelho",
           # a mala do amanhã (Config.Tomorrow): a mala da noite, a lua sozinha das telas e a plaquinha com o nome do achado
           "MalaAmanha",
           # o BOA NOITE, LADRÃO: a cama de dinheiro, a coberta, a touca e o tapa-olho
           "BoaNoite",
           # os guardas da casa: os cinco cachorros, o pano, o osso e a caixa em que eles chegam
           "Caes",
           # as casinhas dos guardas: a vazia e uma para cada cachorro
           "Casinhas",
           # a vitrine dos tesouros roubados, na frente da base: uma para cada nível da casa (os lugares dos itens: art/tesouros.json)
           "Tesouros",
           # e os três estandartes de colocação, ao lado da vitrine de quem tem os melhores tesouros da praça
           "Estandartes",
           # os cinco visuais raros dos cachorros (a pessoa troca por biscoito de ouro)
           "Feras",
           # os presentes do dia: o pombo-correio e as doze embalagens
           "Pacotes",
           # as armas raras: oito visuais novos para as armas de sempre (a mesma força)
           "ArmasRaras",
           # as armas nos oito minérios da base (Shared/LevelBook): o pincel é o ArmasMinerioKit; as sete de sempre e, na outra, as três de atirar que chegaram e o que elas atiram
           "ArmasMinerio", "ArmasMinerioTiro",
           # os três ladrões rivais, que moram nas casas vagas (Config.RivalLook), e o saco de cada um
           "Ladroes",
           # o canto da casa de cada um deles e o monte de sacos roubados
           "CantosRivais",
           # a porta da sala das câmeras, por onde entra e sai o segurança de reforço
           "PortaReforco",
           # os seis seguranças das lojas ricas (Config.EliteLook): o trio do fliperama e o trio de mordomos
           "SegurancasElite",
           # os quatro atendentes das lojas grandes (Config.VendorLook): o que é só de cada um, com o que segura e o estrado
           "AtendentesBarraca",
           # os cinco policiais da avenida (Config.PoliceLook): o que é só de cada um, com a arma na mão, no corpo do povo da rua
           "Policiais",
           "Policia2",  # a tropa nova: os mesmos cinco, redesenhados
           "Onca",  # a fera da polícia (Config.BeastLook)
           # o nome em inglês dos prédios que já estavam no jogo com a letra só em português (builder/nomes_ingles.py)
           "NomesIngles", "CasasIngles",
           # as pessoas que tomam conta das lojas perto da praça (Config.StaffLook): o corpo de cada uma e o que ela tem na mão
           "SegurancasLoja",
           # os cinco atendentes das lojas pequenas (Config.ClerkLook): um em cada balcão, com a mania dele
           "AtendentesBalcao",
           # metade do povo da rua, refeita: o surfista, o vendedor de picolé, o executivo, a DJ, o jardineiro e a madame (o corpo é o PedCorpo, do Pedestres.py)
           "PovoA",
           # o pedreiro do café, no fim da avenida (Config.WorksLook): um atendente sem loja, com o balde, a marmita e os tijolos dele
           "Pedreiro",
           # os cinco seguranças que se compra para a casa (Config.KeeperLook), agora no corpo redondo: os de blocos são o GuardasCasa
           "SegurancasCasa",
           # e a outra metade: a Vó Cida, o entregador, a estudante, o craque, o roqueiro e o turista
           "PovoB",
           # o Ladrão Noel vivo (Config.NoelLook): de perto, ele entra no lugar da estátua dele no pé da árvore da praça (a de longe é a do Natal.py)
           "LadraoNoel",
           # os bichos da rua e do mar com juntas (Config.CritterLook): substituem os do Bichinhos.py e do Mar.py quando tiverem número
           "Bichos",
           # os veículos da corrida (Config.Rides), que as taças abrem: soldados no boneco pelo Game/Rides e postos para andar pelo Shared/RideMoves
           "Veiculos",
           "VeiculosB",
           # ---- as lojas novas (pacote 28): cada uma com o telhado, a fachada, a sala, o balcão, o que se mexe, os dois móveis e os três itens
           "LojaPetShop", "LojaSurf",
           # ---- TREM VELHO (antiquário) e MOEDA FORTE (câmbio), e os atendentes das duas
           "LojaAntiquario", "LojaCambio", "AtendentesNovosC",
           # e quem atende nelas
           "AtendentesNovos",
           # os mini-jogos da esteira: o quadro dos seis botões e as coisas do cofre-porco, dos bueiros, do guindaste e do feixe
           "Minijogos",
           # as outras duas da mesma leva, a do Deserto e a da Cidade Neon, e quem atende nelas
           "LojaFosseis", "LojaTenis", "AtendentesNovosB",
           # a velocidade mínima de cada lugar, em cima da plaquinha do cartão
           "PlacaVelocidade",
           # o prédio que cresce atrás da casa: um andar para cada minério dos 30 níveis da base (Shared/LevelBook)
           "Predios",
           # o muro e o portão de cada minério da base (Shared/LevelBook): um desenho para cada um dos oito
           "Muralhas",
           # o pavimento que cada nível põe a mais no prédio da base, entre um minério e outro
           "Andares",
           # a portaria do prédio, uma por minério da Pedra em diante
           "Portarias",
           # as salas dos andares por dentro (Shared/FloorLayout), uma por minério da Pedra em diante, cada uma um lugar diferente
           "AndaresDentro",
           # a obra do próximo nível, no alto do prédio (Shared/ScaffoldRules): o andaime, uma fileira de tijolos e a fita de inauguração
           "Andaime"]

# os que não fazem modelo: o movimento das armas, que vira o Shared/WeaponClips.luau e o WeaponClipsZoeira.luau, e o do skate, o Shared/SkateMoves.luau
MOVES = ["Golpes", "Manobras"]

STATS = os.path.join(lp.OUT, "models.json")
SHEET = os.path.join(HERE, "preview.jpg")


def contact_sheet(stats, path, cell=300, columns=8):  # (um JPEG tem no máximo 65.535 de altura)
    from PIL import Image, ImageDraw, ImageFont

    rows = (len(stats) + columns - 1) // columns
    sheet = Image.new("RGB", (cell * columns, (cell + 40) * rows), (24, 26, 34))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", 20)
        small = ImageFont.truetype("DejaVuSans.ttf", 15)
    except OSError:
        font = small = ImageFont.load_default()
    for i, row in enumerate(stats):
        x, y = (i % columns) * cell, (i // columns) * (cell + 40)
        png = os.path.join(lp.OUT, row["name"] + ".png")
        if os.path.exists(png):
            sheet.paste(Image.open(png).convert("RGB").resize((cell, cell)), (x, y))
        draw.text((x + 10, y + cell + 2), row["name"], fill=(255, 255, 255), font=font)
        size = " x ".join(f"{v:.3g}" for v in row["size"])
        draw.text((x + 10, y + cell + 22), f"{row['triangles']} tri  {size} studs", fill=(170, 176, 190), font=small)
    sheet.save(path, quality=88)


def main(argv):
    wanted = [s for s in SCRIPTS if not argv or any(a.lower() in s.lower() for a in argv)]
    old = {}
    if os.path.exists(STATS):
        with open(STATS, encoding="utf-8") as f:
            old = {row["name"]: row for row in json.load(f)}
    for script in MOVES:
        if not argv or any(a.lower() == script.lower() for a in argv):
            importlib.import_module(script).main()
    if argv and not wanted:
        return
    for script in wanted:
        module = importlib.import_module(script)
        for row in lp.run(module.build):
            old[row["name"]] = {**row, "script": script + ".py"}
    order = {name: i for i, name in enumerate(SCRIPTS)}
    stats = sorted(old.values(), key=lambda r: (order.get(r["script"][:-3], 99), r["name"]))
    with open(STATS, "w", encoding="utf-8", newline="\n") as f:
        json.dump(stats, f, indent=1, ensure_ascii=False)
        f.write("\n")
    contact_sheet(stats, SHEET)
    print(f"{len(stats)} modelos; folha de prévia em {SHEET}")


if __name__ == "__main__":
    main(sys.argv[1:])
