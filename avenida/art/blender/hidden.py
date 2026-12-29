"""
hidden: tira dos modelos as faces que ninguém consegue ver (limpeza de peso). Os modelos são formas inteiras encaixadas umas
nas outras (o tronco dentro da copa, o poste dentro da base): a parte enterrada de cada uma pesava no celular sem aparecer.

O Roblox só desenha a frente das faces. Um ponto P de uma face fica escondido numa direção quando, saindo de P, o raio:
  - sai de dentro de um sólido (a primeira face é cruzada de trás para a frente): P está enterrado; ou
  - entra em outro sólido a menos de GAP studs: a câmera não cabe nesse vão.
  - bate no chão a menos de GAP studs, ou desce a partir do pé do modelo (só nos que ficam no chão: on_floor).
Um vão maior que GAP (um cômodo, a vitrine, o espaço embaixo da mesa) conta como visível, mesmo fechado dos lados. A face só sai
quando todos os pontos dela estão escondidos em todas as direções e nenhum dos raios soltos (seen_from_outside) a acerta.
Não escondem nada: o vidro, o neon (NO_SHADOW), os rótulos translúcidos (SEE_THROUGH) e as peças que se mexem ou somem sozinhas (Model.separate):
estas só perdem o que está enterrado nelas mesmas.
O sombreado não muda (as normais originais vão junto) e a caixa de cada peça também não (ficam os triângulos que a seguram):
part_centers, a escala e as âncoras continuam valendo.
"""
import math
import random

import bpy  # noqa: F401  antes do mathutils
from mathutils import Vector
from mathutils.bvhtree import BVHTree

GAP = 1.0
DIRECTIONS = 96
RAYS = 24000  # raios soltos por modelo, no mínimo; os grandes levam RAYS_PER_FACE por triângulo
RAYS_PER_FACE = 8
STEP = 1e-3
LIFT = 2e-3
# rótulos que as âncoras deixam translúcidos (Alpha_<Rótulo>): dá para ver através
SEE_THROUGH = {"Vidro", "Agua", "Jato", "Rede", "Holo", "Feixe", "Seta"}
SEE_THROUGH |= {"Bulbo", "Bolha"}  # o trem do Deserto (builder/trem.py): a lâmpada, com o fio dentro, e a bolha do nariz do condutor

# materiais que não escondem nada: o vidro e o campo de força deixam ver, e nenhum dos três segura a luz. A face encostada no globo
# aceso de um poste não se vê, mas sem ela o sol passava e abria um risco claro no meio da sombra
NO_SHADOW = ("Glass", "ForceField", "Neon")

# modelos que alguém pode ver por baixo: boiam, voam, ficam no alto, numa parede ou num pedestal. Os outros ficam sempre no chão
# e o fundo deles não aparece (test_leve confere a altura das âncoras)
FLOATS = {
    "Arbusto2",  # dois ficam a 1,3 do chão, na praça (PlazaDecor)
    "ArCondicionado", "BarcoPesca", "BoiaPato", "Cachorro", "Caiaque", "CaixaLuz", "Caranguejo", "CarroVoador", "Cartaz", "Escada",
    "EstatuaMascote", "Gato", "Golfinho", "Holofote", "Holograma1", "Holograma2", "Holograma3", "JanelaLateral", "Lancha",
    "LetreiroNeon", "MuseuReliquia", "Operario", "Peixe", "Pier", "Pombo", "TelaoNeon", "TorreTirolesa", "VaralLuz", "Veleiro",
}
FLOATS |= {"ArbustoEsconde", "BombaFumaca", "CascaBanana", "Coroa", "Skate"}  # na mão, no ar, na cabeça ou no lugar do Arbusto2
FLOATS |= {"Porta", "TravaFerro", "TravaAco", "TravaBlindado", "TravaVazia"}  # o frame da porta e das travas é no meio delas
FLOATS |= {"Helicoptero", "SacoRasgado"}  # voam: a cena de abertura e a chuva de dinheiro passam por baixo deles
FLOATS |= {"GorroNatal", "VaralNatal"}  # o Natal (Natal.py): na cabeça dos bichinhos e no alto da praça
FLOATS |= {"Serpentina"}  # a Praça do mês (PracaMes.py): enrolada no alto do poste de jardim
FLOATS |= {"Bandeirinhas"}  # a rua de cada zona (RuaZonas.py): atravessa a avenida no alto dos postes
# o trem do Deserto (Trem.py): o farol, a touca, o "Z" de vapor e a porta ficam no alto, e o condutor pula do degrau
FLOATS |= {"TremPalpebra", "TremTouca", "TremZ", "TremPorta", "TremTatu"}
FLOATS |= {"TravaLendario"}  # a tranca da vitrine do Lendário: em cima do tampo, passando da beirada
FLOATS |= {"RodaFrutas", "SiriRoda", "GuardaSolVoo"}  # a Roda das Frutas (RodaFrutas.py): no alto, no tablado e no ar
FLOATS |= {"VivoJoalheria", "VivoQuiosque"}  # a bailarina em cima do porta-joias e o ventilador no teto de palha (SalaoJoalheria.py, SalaoQuiosque.py)
FLOATS_PREFIX = ("Item", "Placa", "CasaDentro", "Cabine")
# modelos em ladeira ou na beira da água (medido no mapa: o chão desce de 0,4 a 7 studs em volta): também se veem por baixo
FLOATS |= {"Calha", "Coqueiro", "FachadaQuiosque", "Farol", "Mesa", "MontanhaNeve2", "MontanhaPedra1", "Morro", "Vulcao"}
# as lojinhas novas (Lojinhas*.py): o marco em cima do telhado e o item no pedestal
FLOATS |= {"TelhadoPadaria", "TelhadoSorveteria", "TelhadoBrinquedos", "TelhadoArcade", "TelhadoRelojoaria",
           "PaoFrances", "BoloMorango", "SonhoOuro", "Picole", "MilkShake", "SorveteDiamante", "Piao", "RoboCorda", "UrsoGigante",
           "FichasArcade", "CartuchoRaro", "PeluciaGarra", "Despertador", "RelogioCuco", "RelogioBolso"}
# ---- as seis lojas de 27/12 (LojasNovasKit.py e Loja*.py): o marco no telhado e o item no pedestal, e o vidro da lâmpada, que deixa ver a luz dentro
FLOATS |= {"TelhadoPetShop", "TelhadoSurf", "TelhadoFosseis", "TelhadoTenis", "TelhadoAntiquario", "TelhadoCambio",
           "Coleira", "AquarioBravo", "OssoOuro", "PeDePato", "PranchaTubarao", "ConchaPerola", "DenteDino", "OvoRachado", "CranioCristal",
           "CadarcoNeon", "TenisFoguete", "TenisDiamante", "VasoRachado", "QuadroCapivara", "CoroaRei", "Cofrinho", "BarraOuro", "MoedaGigante"}
SEE_THROUGH |= {"Globo"}
# ---- fim das seis lojas de 27/12
# os letreiros gigantes das lojas grandes (Letreiros.py): em cima do telhado, vistos da rua, de baixo para cima
FLOATS |= {"LetreiroPastelaria", "LetreiroQuiosque", "LetreiroPosto", "LetreiroEletronicos", "LetreiroJoalheria"}
# o Banco Cofrão (Cofrao.py): o porco fica no telhado e o nome no frontão, vistos de baixo; o prédio e a praça têm a origem na soleira e o
# chão deles é 1,2 mais baixo (sem isto, o rodapé, os degraus e a praça inteira contariam como enterrados)
FLOATS |= {"CofraoPorco", "CofraoNome", "CofraoPredio", "CofraoPraca"}
# a mala trancada (Malas.py e MalasAchados.py): a mala vai na mão, o Zé se abaixa atrás do tampo, os achados voam até o gancho. A bancada fica no chão
FLOATS |= {"ZeGazua", "MalaComum", "MalaRara", "MalaEpica", "MalaLendaria", "GazuaFerro", "GazuaMartelo", "GazuaEstetoscopio",
           "AchadoMeiaDaSorte", "AchadoCanecaDoChefe", "AchadoDentaduraDeOuro", "AchadoPatoReal", "AchadoPerucaDoPrefeito",
           "AchadoChuleEngarrafado", "AchadoOvoFritoDeCristal", "AchadoCoxinhaDeDiamante"}
# a mala do amanhã (MalaAmanha.py): vai na mão e na cabeça do Zé, a lua mora nas telas e a plaquinha fica na beirada do tampo
FLOATS |= {"MalaAmanha", "LuaAmanha", "LuaAcordada", "MalaEtiqueta"}
# o boa noite (BoaNoite.py): a cama fica no chão; a coberta, a touca e o tapa-olho vão no boneco
FLOATS |= {"CobertaLadrao", "ToucaDormir", "TapaOlho"}
# a corrida (Corrida.py): a capivara pula e levanta o pé, o tênis corre no pé de gente, a fita e o pombo ficam no ar, a garrafinha boia na pista
FLOATS |= {"CapivaraJuiza", "PomboFotografo", "FitaChegada", "Garrafinha", "TenisOuro"}
# os veículos da corrida (Veiculos.py): inclinam, pulam e dão pirueta com a pessoa em cima
FLOATS |= {"VeicBicicleta", "VeicPatinete", "VeicRolima", "VeicHoverboard", "VeicCarrinho", "VeicCapivara", "VeicCaixa"}
# ---- o Banco Cofrão por dentro (CofraoDentro.py): o piso dele fica 1,2 acima da praça, o relógio na parede e a boca do tubo na fachada, no alto
FLOATS |= {"CofraoSaguao", "CofraoSala", "CofraoMontanha", "CofraoParede", "CofraoPorta", "CofraoTubo", "CofraoRelogio", "CofraoFuradeira",
           "CofraoPilhaNota", "CofraoPilhaMoeda", "CofraoPilhaOuro"}
# ---- fim do Banco Cofrão por dentro
FLOATS |= {"GatoBandido"}  # o beco (Beco.py): em cima do ar-condicionado, visto da calçada
FLOATS |= {"GambaSucata", "GambaSucataPerto"}  # o Ferro-Velho (FerroVelho.py): o vendedor em cima do caixote, atrás do balcão
FLOATS |= {"PodaPombo", "PodaGato", "PodaCapivara", "QuepePerdido"}  # o labirinto do Bairro Nobre (Labirinto.py): em cima dos pilares da cerca viva
# ---- a senha, o cartão e a quadrilha (Toucinho.py e Desenhos.py): a miniatura fica na estante, a placa no prego e a bandeira no pilar. O Barão fica no chão
FLOATS |= {"Porquinho", "PlacaCartao", "BandeiraQuadrilha"}
# ---- fim da senha, do cartão e da quadrilha
FLOATS |= {"CartazProcurado", "CarimboGigante", "MarcaCarimbo"}  # a vingança (Vinganca.py): no alto do portão, e o carimbo no ar
# a disputa (Disputa.py): a coroa em cima do telhado, voando, e na cabeça; o gatinho pulando e correndo, e as peças dele na parede e no fio
FLOATS |= {"CoroaAvenida", "CoroaCabeca", "GatoMaquina", "CaixaGato", "PataGato", "NotaFio", "TenisAsa", "PegadaOuro"}
# o Delegado Robô (Robo.py): ele cai do céu e levanta o pé, a rosquinha rola, as peças ficam no ar. O buraco, a rachadura e o mini ficam no chão
FLOATS |= {"DelegadoRobo", "Rosquinha", "PecaSirene", "PecaDistintivo", "PecaBigode", "PecaBateria", "PecaPezinho"}
# ---- a cadeia (Cadeia.py): o buraco da cela desce do chão, o Sargento pula quando acorda, a ferramenta vai na mão e o ladrilho da flor sobe do buraco
FLOATS |= {"Cela", "SargentoBigode", "ColherPau", "ColherFerro", "ColherOuro", "ColherDiamante", "Serrote", "VaraAnzol", "ChaveDelegacia", "TampaFlor"}
# ---- o túnel (Tunel.py): o Doutor Tatu sai do buraco, o carrinho e o trecho passam rente à câmera e a tábua do mapa fica no alto
FLOATS |= {"DoutorTatu", "Carrinho", "CarrinhoOuro", "TunelTrecho", "MapaLinhas"}
# ---- os guardas da casa (Caes.py): eles pulam, rolam e correm; o pano vai no dente, o osso voa e a caixa cai do céu
FLOATS |= {"CaoCaramelo", "CaoSalsicha", "CaoMarombeiro", "CaoAgente", "CaoTresCabecas", "PanoCalca", "OssoCao", "CaixaPet"}
FLOATS |= {"CaoCristal", "CaoAnjo", "CaoDragao", "CaoCarneiro", "CaoGalaxia", "BiscoitoOuro"}  # os visuais raros deles e o biscoito (Feras.py)
# os presentes do dia (Pacotes.py): chegam pelo ar, pendurados no pombo, e a cena olha de baixo para cima
FLOATS |= {"PomboCorreio", "PacPao", "PacSapato", "PacBiscoito", "PacSorvete", "PacPizza", "PacMarmita", "PacFragil", "PacIsopor", "PacFerramenta",
           "PacBau", "PacCofre", "PacDourado"}
# ---- os ladrões rivais (Ladroes.py, CantosRivais.py): o saco vai no ombro de quem corre e pula, e o que ele conta, abana ou come vai na mão
FLOATS |= {"SacoMaoLeve", "SacoFumaca", "SacoPantufa", "NotasMaoLeve", "LequeFumaca", "PizzaPantufa"}
# ---- os bichos com juntas (Bichos.py): voam, pulam, levantam a pata, e o pedaço que um giro descobre não pode faltar
FLOATS |= {"BicPombo", "BicCaranguejo", "BicCao", "BicGato", "BicGaivota", "BicGolfinho", "BicPeixe"}
# ---- os mini-jogos da esteira (Minijogos.py): o quadro pode ficar no alto, a porta abre, a tampa vira, o guindaste passa por cima e a sacola cai rolando
FLOATS |= {"QuadroJogos", "JogoCofre", "JogoPorta", "JogoFocinho", "JogoTrava", "JogoPonteiro", "JogoLente", "JogoBueiro", "JogoTampa", "JogoCabecas",
           "JogoCaminhao", "JogoGuindaste", "JogoSacola"}
FLOATS |= {"AndaimeBase", "AndaimeFileira", "AndaimeLaco"}  # a obra do próximo nível (Andaime.py): no alto do prédio da base, vista da rua
FOOT = 1e-3  # a câmera nunca desce abaixo do pé do modelo: ela precisa de meio GAP acima do chão, e o chão está a no máximo 0,35
SINK = 0.9  # quanto o chão pode ficar abaixo do pé dos outros, em parte do GAP (no mapa: até 0,35 stud)
# quanto o mapa aumenta o modelo (o maior Model3DScale das âncoras, com folga): o vão da câmera e a tolerância encolhem junto. O
# que não está aqui fica até USUAL_SCALE vezes o tamanho desenhado (test_leve confere)
USUAL_SCALE = 1.35
SCALE = {
    "PedraDeserto1": 4.5, "PedraDeserto2": 4.5, "Pinheiro": 4.0, "ArvoreRedonda": 4.0, "MontanhaNeve2": 4.0, "MontanhaNeve1": 4.0,
    "Pedra3": 4.0, "MontanhaPedra1": 4.0, "Pedra2": 4.0, "MontanhaPedra2": 3.5, "Pedra1": 3.5, "TufoFlores": 3.2, "Toco": 2.5,
    "Holofote": 2.4, "BolaMato": 2.4, "Coqueiro": 2.0, "Morro": 1.8, "PredioFinanceiro1": 1.8, "Cacto": 1.7, "Arbusto2": 1.7, "ArbustoEsconde": 1.7,
    "CercaViva": 1.6, "ArvoreAlta": 1.6, "PredioNeon1": 1.6, "Canteiro": 1.6, "ArvoreFlorida": 1.6, "Ossada": 1.6,
    "TorreHorizonte": 1.6, "ChineloPerdido": 1.6,
    "QuadroJogos": 2.0,  # o tamanho dele muda com a tela de cada um (Shared/TreadmillMenu)
}
# os que o mapa aumentou depois de enviados (props.BIN_SCALE e BIN_HIDE, carros.SCALE, police.CAR_S): o arquivo continua o mesmo, feito para USUAL_SCALE.
# Refeitos para a escala nova sairiam quase iguais (de 0,3 a 7% de triângulos a mais, nas curvas): não vale enviar de novo
BIGGER_NOW = {"LixeiraEsconde": 2.2, "Lixeira": 1.7, "CarroHatch": 1.45, "CarroSeda": 1.45, "CarroPicape": 1.45, "CarroVelho": 1.45,
              "Viatura": 1.45}
# a rua larga (25/12) esticou estes numa direção só: os arcos na largura, o meio-fio, a passarela, a duna e o varal no comprimento, as montanhas do
# horizonte um pouco; o cacto e o vaso cresceram inteiros. Vistos de perto na prévia: nenhum buraco e nenhuma curva quebrada
BIGGER_NOW |= {"ArcoBairro": 1.43, "ArcoPraia": 1.43, "ArcoDeserto": 1.43, "ArcoNeon": 1.43, "ArcoNobre": 1.43, "ArcoObra": 1.41,
               "RuaMeioFio": 2.5, "RuaMeioFioNeon": 2.5, "RuaMeioFioNobre": 2.5, "RuaMeioFioCurto": 3.2, "RuaMeioFioCurtoNeon": 1.6, "RuaMeioFioCurtoNobre": 1.6,
               "Passarela": 2.3, "TremDuna": 1.8, "VaralLuz": 1.7, "MontanhaPedra2": 4.2, "MontanhaNeve1": 4.2, "MontanhaNeve2": 4.2, "Cacto": 2.1, "VasoFinanceiro": 2.3}


def on_floor(name):
    return name not in FLOATS and not name.startswith(FLOATS_PREFIX)


def scale_of(name):
    return SCALE.get(name, USUAL_SCALE)


def ground(name):
    """A altura do chão no modelo (None: pode ser visto por baixo). Fica um pouco abaixo do pé: a loja está na calçada e a grama do
    lado é 0,2 mais baixa, então a faixa entre as duas aparece."""
    return -SINK * GAP / scale_of(name) if on_floor(name) else None


# os pontos de cada triângulo: o meio, perto dos cantos e perto dos lados (é por ali que um triângulo meio enterrado aparece)
SAMPLES = [(1 / 3, 1 / 3), (0.03, 0.03), (0.94, 0.03), (0.03, 0.94), (0.485, 0.03), (0.03, 0.485), (0.485, 0.485),
           (0.25, 0.03), (0.72, 0.03), (0.03, 0.25), (0.03, 0.72), (0.25, 0.72), (0.72, 0.25), (0.2, 0.2), (0.6, 0.2), (0.2, 0.6)]


def _dome(count):
    """Direções espalhadas por igual na meia esfera (z para fora da face)."""
    golden = math.pi * (3 - math.sqrt(5))
    out = []
    for i in range(count):
        z = 1 - (i + 0.5) / count
        r = math.sqrt(1 - z * z)
        out.append((r * math.cos(golden * i), r * math.sin(golden * i), z))
    return out


DOME = _dome(DIRECTIONS)


class Soup:
    """Os triângulos de um conjunto de peças que ficam paradas umas em relação às outras."""

    def __init__(self, triangles, floor=None, gap=GAP):
        self.floor = floor  # altura do chão (eixo z do Blender), ou None
        self.gap = gap
        self.points = [p for t in triangles for p in t]
        self.normals = [(b - a).cross(c - a).normalized() for a, b, c in triangles]
        self.tree = BVHTree.FromPolygons(self.points, [(i, i + 1, i + 2) for i in range(0, len(self.points), 3)], epsilon=0.0)

    def covered(self, point, direction):
        """O raio de `point` para `direction` está tapado (ver o alto do arquivo)?"""
        at, free = point, 0.0
        if self.floor is not None:
            if point.z <= self.floor:
                return True
            if direction.z < 0 and (point.z <= FOOT or (self.floor - point.z) / direction.z < self.gap):
                return True
        for _ in range(24):
            where, _, index, distance = self.tree.ray_cast(at, direction)
            if where is None:
                return False
            free += distance + STEP
            if direction.dot(self.normals[index]) > 0:
                return True
            if free >= self.gap:
                return False
            at = where + direction * STEP
        return True

    def first_front(self, eye, direction):
        """(índice, ponto) da primeira face vista de frente: o que o Roblox desenha nessa direção."""
        at = eye
        for _ in range(64):
            where, _, index, _ = self.tree.ray_cast(at, direction)
            if where is None:
                return None
            if direction.dot(self.normals[index]) < 0:
                return index, where
            at = where + direction * STEP
        return None

    def free(self, point):
        """A câmera cabe em `point`? Fora dos sólidos: a primeira face em quase toda direção é vista de frente (ou nenhuma)."""
        inside = 0
        for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0.577, 0.577, 0.577), (-0.577, 0.577, 0.577)):
            d = Vector(d)
            where, _, index, _ = self.tree.ray_cast(point, d)
            if where is not None and d.dot(self.normals[index]) > 0:
                inside += 1
        return inside == 0 and self.tree.find_nearest(point)[3] > 0.05


def seen_from_outside(soup, rays, seed):
    """Raios soltos de câmeras dentro e em volta do modelo: (olho, direção, índice, ponto) do que se vê."""
    rng = random.Random(seed)
    lo = Vector([min(p[k] for p in soup.points) for k in range(3)])
    hi = Vector([max(p[k] for p in soup.points) for k in range(3)])
    size, count, base = hi - lo, len(soup.normals), soup.points
    margin = max(size) * 0.6 + 1
    made = tries = 0
    while made < rays and tries < rays:
        tries += 1
        eye = Vector([rng.uniform(lo[k] - margin * (tries % 3 > 0), hi[k] + margin * (tries % 3 > 0)) for k in range(3)])
        if soup.floor is not None and eye.z <= FOOT or not soup.free(eye):
            continue
        for _ in range(40):
            # mira num ponto de um triângulo sorteado: os pequenos também entram
            i = rng.randrange(count) * 3
            u, v = rng.random(), rng.random()
            if u + v > 1:
                u, v = 1 - u, 1 - v
            target = base[i] + (base[i + 1] - base[i]) * u + (base[i + 2] - base[i]) * v
            way = target - eye
            if way.length < 1e-6:
                continue
            way.normalize()
            made += 1
            hit = soup.first_front(eye, way)
            if hit is not None and (soup.floor is None or hit[1].z > soup.floor):
                yield eye, way, hit[0], hit[1]


def visible_mask(triangles, blockers, floor=None, gap=GAP, seed=1):
    """Para cada triângulo de `triangles`: dá para ver? `blockers` = os índices dos que tapam (opacos)."""
    soup = Soup([triangles[i] for i in blockers], floor, gap)
    out = []
    for a, b, c in triangles:
        n = (b - a).cross(c - a)
        if n.length < 1e-12:
            out.append(True)  # degenerado: fica, não pesa na conta de quem se vê
            continue
        n.normalize()
        side = n.orthogonal().normalized()
        up = n.cross(side)
        ways = [side * x + up * y + n * z for x, y, z in DOME]
        seen = False
        last = 0  # a direção que abriu no ponto de antes costuma abrir neste também
        for u, v in SAMPLES:
            p = a + (b - a) * u + (c - a) * v + n * LIFT
            for k in range(len(ways)):
                if not soup.covered(p, ways[(k + last) % len(ways)]):
                    seen, last = True, k + last
                    break
            if seen:
                break
        out.append(seen)
    if not all(out):
        for _, _, index, _ in seen_from_outside(soup, max(RAYS, RAYS_PER_FACE * len(triangles)), seed):
            out[blockers[index]] = True
    return out


def hold_box(triangles, keep):
    """Mantém os triângulos que seguram a caixa da peça (no máximo um por lado)."""
    used = [i for i, k in enumerate(keep) if k]
    for axis in range(3):
        for sign in (1, -1):
            best = max(range(len(triangles)), key=lambda i: max(sign * p[axis] for p in triangles[i]))
            edge = max(sign * p[axis] for p in triangles[best])
            if not used or max(sign * p[axis] for i in used for p in triangles[i]) < edge - 1e-5:
                keep[best] = True
                used.append(best)
    return keep


# rótulo que só deixa ver quando é de vidro: o globo das luminárias (LojasNovasKit.py). O globo espelhado do fliperama e o do trio têm o mesmo
# nome, são de massa e continuam escondendo o que está dentro
GLASS_ONLY = {"Globo"}


def clear(labels, material):
    """A peça não esconde nada: pelo material (NO_SHADOW) ou pelo rótulo (SEE_THROUGH)."""
    return material in NO_SHADOW or bool(labels & (SEE_THROUGH - GLASS_ONLY))


def trim(parts, floor=None, gap=GAP):
    """parts: [{"object": malha triangulada, "moves": rótulo ou None, "clear": translúcida?}]. Tira as faces escondidas de cada
    objeto e devolve quantas saíram."""
    removed = 0
    for rigid in sorted({p["moves"] or "" for p in parts}):
        group = [p for p in parts if (p["moves"] or "") == rigid]
        triangles, owner = [], []
        for p in group:
            mesh = p["object"].data
            for poly in mesh.polygons:
                triangles.append(tuple(mesh.vertices[i].co.copy() for i in poly.vertices))
                owner.append(p)
        blockers = [i for i, p in enumerate(owner) if not p["clear"]]
        if not blockers:
            continue
        keep = visible_mask(triangles, blockers, None if rigid else floor, gap)
        start = 0
        for p in group:
            count = len(p["object"].data.polygons)
            mine = hold_box(triangles[start:start + count], keep[start:start + count])
            start += count
            if not all(mine):
                removed += count - sum(mine)
                _keep_faces(p["object"], mine)
    return removed


def _keep_faces(obj, keep):
    """Refaz a malha só com as faces de `keep`, com as normais que ela tinha."""
    old = obj.data
    normals = [tuple(n.vector) for n in old.corner_normals]
    index, points, faces, corners = {}, [], [], []
    for poly, k in zip(old.polygons, keep):
        if not k:
            continue
        face = []
        for loop, vertex in zip(poly.loop_indices, poly.vertices):
            if vertex not in index:
                index[vertex] = len(points)
                points.append(tuple(old.vertices[vertex].co))
            face.append(index[vertex])
            corners.append(normals[loop])
        faces.append(face)
    mesh = bpy.data.meshes.new(old.name)
    mesh.from_pydata(points, [], faces)
    mesh.polygons.foreach_set("use_smooth", [True] * len(faces))
    for material in old.materials:
        mesh.materials.append(material)
    mesh.normals_split_custom_set(corners)
    mesh.update()
    name = old.name
    obj.data = mesh
    bpy.data.meshes.remove(old)
    mesh.name = name
