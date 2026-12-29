"""
simplify: junta triângulos que ninguém distingue (limpeza de peso, depois do hidden.py). Cada forma solta da malha (um poste, uma
bolinha, uma tábua) perde triângulos até o limite em que a superfície sairia do lugar mais que a tolerância do modelo.
A tolerância é de cerca de 1 pixel, numa tela de 1080 linhas, na distância de onde o modelo costuma ser visto: NEAR studs para o
que fica na rua, menos por dentro das lojas e das casas, mais para o horizonte. O que o jogador olha de perto (os itens das vitrines, a
relíquia, os bichinhos, as armas, a farda) não entra.
A caixa de cada peça não muda e o sombreado vem da malha original.
"""
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc

PIXEL = 0.0013  # studs por stud de distância que 1 pixel cobre (altura 1080, campo de visão 70 graus)
NEAR = 30  # rua, praça, praia: a câmera do jogo fica uns 12 studs atrás do boneco, e de perto 1 pixel vira 2
# distância (studs) de onde se vê cada modelo, pelo começo do nome; None: não simplifica
DISTANCE = {"Item": None, "MuseuReliquia": None, "Cachorro": None, "Caranguejo": None, "Gato": None, "Pombo": None, "Peixe": None,
            "Golfinho": None,
            # a fuga (Fuga.py) e o ranking (Ranking.py): na mão, no pé, na cabeça ou com o jogador do lado, e já dentro do limite
            "BombaFumaca": None, "CascaBanana": None, "Skate": None, "LixeiraEsconde": None, "ArbustoEsconde": None, "PainelRanking": None,
            # os quatro painéis grandes de líderes (Lideres.py): do gramado da frente, para ler a lista inteira, a pessoa fica a uns 30 studs
            "PainelRicos": 40, "PainelLadroes": 40, "PainelTempo": 40, "PainelQuadrilha": 40,
            "Coroa": None,
            # o Natal (Natal.py): o jogador encosta neles, e as listras de duas cores dividem a mesma beirada
            "BengalaDoce": None, "BonecoNeve": None, "GorroNatal": None, "LadraoNoel": None, "VaralNatal": None,
            "Serpentina": None,  # a Praça do mês (PracaMes.py): fita de papel, que não tem o que alisar
            # as entradas das zonas (Entradas.py): em cima da rua, vistas a mais de 40 studs. As duas primeiras aparecem juntas no pior lugar
            # da avenida para o celular: o alívio é mais forte nelas, menos no nome (Model.crisp)
            "ArcoBairro": 140, "ArcoPraia": 140, "ArcoDeserto": 60, "ArcoNeon": 60, "ArcoNobre": 60, "ArcoObra": 60,
            # o Banco Cofrão (Cofrao.py): na porta e nas colunas se encosta; o porco e o nome ficam a mais de 40 studs de quem está na praça
            "CofraoPredio": 15, "CofraoPraca": 15, "CofraoPorco": 45, "CofraoNome": 45, "ArcoFinanceiro": 60, "TorreFinanceira": 50,
            "Rua": None,  # a rua nova (RuaNova.py): já nasce leve, e o relevo de 0,03 da tinta, do remendo e da tampa é menor que a tolerância
            "Helicoptero": None,  # a cena de abertura chega bem perto, e é uma cópia só
            "CarroForte": 25,  # a turma bate nele de perto; também é uma cópia só
            # a corrida (Corrida.py): só existe enquanto ela dura, uma cópia de cada, e as cenas chegam bem perto
            "CapivaraJuiza": None, "PeruaCorrida": 15, "Podio": None, "FitaChegada": None, "Garrafinha": None, "Medalha": None, "TenisOuro": None, "CronometroPlaca": 15,
            # os letreiros gigantes das lojas grandes (Letreiros.py): em cima do telhado, a mais de 35 studs de quem passa na rua
            "LetreiroPastelaria": 45, "LetreiroQuiosque": 45, "LetreiroPosto": 45, "LetreiroEletronicos": 45, "LetreiroJoalheria": 45,
            # por dentro e de pertinho: lojas, museu, bases
            "Dentro": 15, "Balcao": 15, "Piso": 15, "Salao": 15, "Vivo": 15, "Fachada": 15, "PortaLoja": 15, "MuseuPredio": 15, "FerroVelho": 15, "Casa1": 15, "Casa2": 15,
            "Casa3": 15, "Casa4": 15, "CasaDentro": 15, "Cofre": 15, "Farm": 15, "Esteira": 15,
            # a mala trancada (Malas.py e MalasAchados.py): a câmera da cena chega de pertinho
            "MalaBancada": 15, "MalaComum": None, "MalaRara": None, "MalaEpica": None, "MalaLendaria": None, "ZeGazua": None, "Achado": None,
            "Gazua": None,
            # as lojinhas novas: os itens do pedestal e os móveis (a MesaSorvete antes da Mesa, que é a montanha)
            "PaoFrances": None, "BoloMorango": None, "SonhoOuro": None, "Picole": None, "MilkShake": None, "SorveteDiamante": None,
            "Piao": None, "RoboCorda": None, "UrsoGigante": None, "FichasArcade": None, "CartuchoRaro": None, "PeluciaGarra": None,
            "Despertador": None, "RelogioCuco": None, "RelogioBolso": None, "VitrinePaes": 15, "FornoPadaria": 15, "FreezerSorvete": 15,
            "MesaSorvete": 15, "EstanteBrinquedos": 15, "TremBrinquedo": 15, "Fliperama": 15, "MaquinaGarra": 15, "RelogioPendulo": 15,
            "Maquina": 15,  # as de dinheiro da base (a MaquinaGarra vem antes)
            "BalcaoRelojoeiro": 15,
            # o trem do Deserto: corre-se por dentro dele, e o condutor se vê de pertinho (o TremBrinquedo vem antes)
            "TremTatu": None, "TremPalpebra": None, "TremZ": None, "TremCorreioDentro": 15, "TremRestauranteDentro": 15, "TremLeitoDentro": 15,
            "Sala": 15, "Mesao": 15, "Vivo": 15,  # as lojinhas por dentro (o Mesao também antes da Mesa)
            # a mala trancada (Malas.py e MalasAchados.py): a câmera da cena chega de pertinho (a MalaBancada antes das malas)
            "MalaBancada": 15, "MalaComum": None, "MalaRara": None, "MalaEpica": None, "MalaLendaria": None, "ZeGazua": None, "Achado": None,
            "Gazua": None,
            "GatoBandido": 15, "BecoArcade": 15, "PlacaMolhado": None,  # o beco (Beco.py): a pessoa passa do lado
            # atrás das cercas e no horizonte
            "CasinhaBairro": 50, "Mansao": 50, "Predio": 50, "Montanha": 100, "Mesa": 100, "Morro": 100, "Vulcao": 100,
            "TorreHorizonte": 100}
# a mala do amanhã (MalaAmanha.py): a cena e as telas chegam de pertinho
DISTANCE |= {"MalaAmanha": None, "LuaAmanha": None, "LuaAcordada": None, "MalaEtiqueta": None}
# o boa noite (BoaNoite.py): a câmera da cena chega de pertinho
DISTANCE |= {"CamaGrana": None, "CobertaLadrao": None, "ToucaDormir": None, "TapaOlho": None}
# o balcão, o piso e o salão das lojas grandes (Salao*.py): por dentro e de pertinho, como o Interior
DISTANCE |= {part + shop: 15 for shop in ("Eletronicos", "Joalheria", "Quiosque") for part in ("Balcao", "Piso", "Salao")}
# ---- o Banco Cofrão por dentro (CofraoDentro.py): a porta passa rente à câmera na cena do assalto e as pilhas se pegam na mão; o resto é de
# pertinho, como as lojas
DISTANCE |= {"CofraoPorta": None, "CofraoFuradeira": None, "CofraoPilha": None, "CofraoSaguao": 15, "CofraoSala": 15, "CofraoMontanha": 15,
             "CofraoParede": 15, "CofraoTubo": 15, "CofraoRelogio": 15}
# ---- fim do Banco Cofrão por dentro
# ---- o cartão e a quadrilha (Desenhos.py): já nascem leves
# a praça nova (PracaNova.py): o chão já nasce leve, e a junta das pedras é menor que a tolerância. O PisoPraca vem antes de tudo (vale o primeiro
# começo de nome que bate, e há um "Piso" das lojas): sem isso as ondas do calçadão perdiam pontos e ficavam com quina
DISTANCE = {"PisoPraca": None} | DISTANCE | {"BancoPraca": 15, "CaminhoPraca": None}
DISTANCE |= {"PlacaCartao": None, "BandeiraQuadrilha": None}
# ---- fim do cartão e da quadrilha
DISTANCE |= {"CartazProcurado": None, "CarimboGigante": None, "MarcaCarimbo": None}  # a vingança (Vinganca.py): no portão se chega de pertinho
# a disputa (Disputa.py): a câmera da cena da coroa fica a 24 studs dela e a esteira a uns 15; no gatinho e na caixinha dele se encosta (a
# CoroaAvenida antes da "Coroa", que é a da loja)
DISTANCE = {"CoroaAvenida": 24} | DISTANCE | {"CoroaCabeca": None, "GatoMaquina": None, "CaixaGato": None, "PataGato": None, "NotaFio": None, "TenisAsa": 15, "PegadaOuro": None}
# o Delegado Robô (Robo.py): um só, visto de 15 a 40 studs, com a cena de entrada chegando perto; o resto já nasce leve e se vê de pertinho
DISTANCE |= {"DelegadoRobo": 15, "MiniDelegado": None, "Rosquinha": None, "BuracoPe": None, "Rachadura": None, "Peca": None}
# ---- a cadeia (Cadeia.py) e o túnel (Tunel.py): a câmera das cenas chega de pertinho, e o que vai na mão já nasce leve
DISTANCE |= {"Cela": 15, "SargentoBigode": None, "ColherPau": None, "ColherFerro": None, "ColherOuro": None, "ColherDiamante": None, "Serrote": None,
             "VaraAnzol": None, "ChaveDelegacia": None, "TampaFlor": None, "Alcapao": 15, "DoutorTatu": None, "Carrinho": None, "TunelTrecho": 15,
             "MapaLinhas": None}
DISTANCE |= {"OnibusSucata": 20, "GambaSucataPerto": None, "GambaSucata": 15, "LojaSucata": None}  # o Ferro-Velho (FerroVelho.py): o ônibus se vê do balcão para fora; o Perto (a cena e o painel) vem antes do outro, e a Loja só existe na cena
# os guardas da casa (Caes.py): se faz carinho neles de pertinho e a carta deles enche a tela; já nascem leves
DISTANCE |= {"CaoCaramelo": None, "CaoSalsicha": None, "CaoMarombeiro": None, "CaoAgente": None, "CaoTresCabecas": None, "PanoCalca": None, "OssoCao": None, "CaixaPet": None}
DISTANCE |= {"CaoCristal": None, "CaoAnjo": None, "CaoDragao": None, "CaoCarneiro": None, "CaoGalaxia": None, "BiscoitoOuro": None}  # os raros (Feras.py): a transformação chega pertinho
DISTANCE |= {"CasinhaCao": 15}  # as casinhas deles (Casinhas.py): o dono para do lado
DISTANCE |= {"VitrineTesouro": None, "EstandarteTesouro": None}  # a vitrine dos tesouros e o estandarte dela (Tesouros.py, Estandartes.py): quem vai roubar chega de pertinho; já nascem leves
DISTANCE |= {"PomboCorreio": None, "Pac": None}  # os presentes do dia (Pacotes.py): a cena da entrega chega de pertinho; já nascem leves
DISTANCE |= {"Bic": None}  # os bichos da rua e do mar com juntas (Bichos.py): já nascem leves
DISTANCE |= {"Veic": None}  # os veículos da corrida (Veiculos.py): a câmera anda colada neles, e já nascem leves
# ---- as seis lojas novas (LojasNovasKit.py): o item do pedestal se vê de pertinho e já nasce leve; o móvel, como os das lojinhas (a MesaEscavacao vem
# antes de tudo, porque a "Mesa" é a montanha)
DISTANCE |= {"Coleira": None, "AquarioBravo": None, "OssoOuro": None, "PeDePato": None, "PranchaTubarao": None, "ConchaPerola": None, "DenteDino": None,
             "OvoRachado": None, "CranioCristal": None, "CadarcoNeon": None, "TenisFoguete": None, "TenisDiamante": None, "VasoRachado": None,
             "QuadroCapivara": None, "CoroaRei": None, "Cofrinho": None, "BarraOuro": None, "MoedaGigante": None}
DISTANCE = {"MesaEscavacao": 15} | DISTANCE | {name: 15 for name in (
    "BanheiraPet", "CasinhasPet", "RackPranchas", "AraraBoias", "EstanteFosseis", "ParedeTenis", "ProvadorTenis", "PianoVelho", "CristaleiraVelha",
    "CofreMoedas", "MaquinaMoedas")}
# ---- fim das seis lojas novas
DISTANCE |= {"QuadroJogos": None, "Jogo": None}  # os mini-jogos da esteira (Minijogos.py): a câmera deles chega de pertinho; já nascem leves
DISTANCE |= {"AndaimeBase": 60, "AndaimeFileira": 60, "AndaimeLaco": 60, "AndaimePalete": None}  # a obra do próximo nível (Andaime.py): no alto do prédio; no palete, do lado da porta, a pessoa encosta
SMALLEST = 12  # forma com menos triângulos que isso já é simples
TRIES = 6


def tolerance(name, scale=1.0):
    """Quanto a superfície do modelo `name` pode sair do lugar (studs do desenho), no mapa até `scale` vezes maior; None: nada."""
    for start, distance in DISTANCE.items():
        if name.startswith(start):
            return None if distance is None else distance * PIXEL / scale
    return NEAR * PIXEL / scale


def _shapes(mesh):
    """As formas soltas da malha: listas de índices de faces ligadas por vértices no mesmo lugar."""
    parent = {}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    where = [tuple(round(c, 4) for c in v.co) for v in mesh.vertices]
    for poly in mesh.polygons:
        keys = [where[i] for i in poly.vertices]
        for k in keys:
            parent.setdefault(k, k)
        for k in keys[1:]:
            parent[find(k)] = find(keys[0])
    out = {}
    for poly in mesh.polygons:
        out.setdefault(find(where[poly.vertices[0]]), []).append(poly.index)
    return list(out.values())


class Surface:
    def __init__(self, triangles):
        self.triangles = triangles
        points = [p for t in triangles for p in t]
        self.tree = BVHTree.FromPolygons(points, [(i, i + 1, i + 2) for i in range(0, len(points), 3)], epsilon=0.0)
        self.samples = points + [q for a, b, c in triangles
                                 for q in ((a + b + c) / 3, (a + b) / 2, (b + c) / 2, (a + c) / 2,
                                           (a * 4 + b + c) / 6, (a + b * 4 + c) / 6, (a + b + c * 4) / 6)]

    def off(self, other, limit):
        """Alguma parte desta superfície fica a mais de `limit` da outra?"""
        return any(other.tree.find_nearest(p)[3] > limit for p in self.samples)


    def faces_like(self, other):
        """Cada triângulo daqui olha para o mesmo lado que a outra superfície ali perto? (Ao juntar vértices, um
        triângulo pode dobrar para o avesso, e o Roblox só desenha a frente.)"""
        for a, b, c in self.triangles:
            normal = (b - a).cross(c - a).normalized()
            middle = (a + b + c) / 3
            _, there, _, distance = other.tree.find_nearest(middle)
            if normal.dot(there) < 0.5:
                near = other.tree.find_nearest_range(middle, distance + 0.02)
                if max(normal.dot(n) for _, n, _, _ in near) < 0.5:
                    return False
        return True


def _box(triangles):
    points = [p for t in triangles for p in t]
    return [min(p[k] for p in points) for k in range(3)] + [max(p[k] for p in points) for k in range(3)]


def _decimate(points, faces, ratio):
    mesh = bpy.data.meshes.new("shape")
    mesh.from_pydata(points, [], faces)
    obj = bpy.data.objects.new("shape", mesh)
    bpy.context.scene.collection.objects.link(obj)
    mod = obj.modifiers.new("less", "DECIMATE")
    mod.ratio = ratio
    mod.use_collapse_triangulate = True
    done = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    out = [tuple(done.vertices[i].co.copy() for i in p.vertices) for p in done.polygons if p.area > 1e-9]
    bpy.data.objects.remove(obj)
    bpy.data.meshes.remove(mesh)
    bpy.data.meshes.remove(done)
    return out


def lighter(triangles, limit, whole):
    """A forma com menos triângulos, a no máximo `limit` da original (nos dois sentidos); `whole` = a caixa da peça inteira, que
    não pode mudar. Sem ganho: None."""
    index, points, faces = {}, [], []
    for t in triangles:
        face = []
        for p in t:
            key = tuple(round(c, 5) for c in p)
            if key not in index:
                index[key] = len(points)
                points.append(p)
            face.append(index[key])
        if len(set(face)) == 3:
            faces.append(face)
    original, box = Surface(triangles), _box(triangles)
    holds = [k for k in range(6) if abs(box[k] - whole[k]) < 1e-4]
    low, high, best = 0.0, 1.0, None
    for _ in range(TRIES):
        ratio = (low + high) / 2
        fewer = _decimate(points, faces, ratio)
        good = len(fewer) >= 4 and len(fewer) < len(triangles)
        if good:
            now = _box(fewer)
            good = all(abs(now[k] - box[k]) < 1e-4 for k in holds)
        if good:
            surface = Surface(fewer)
            good = surface.faces_like(original) and not surface.off(original, limit) and not original.off(surface, limit)
        if good:
            high = ratio
            if best is None or len(fewer) < len(best):
                best = fewer
        else:
            low = ratio
    return best


def _borrow(surface, normals, triangle):
    """As normais dos cantos do triângulo novo, tiradas da superfície original ali perto (do lado certo das quinas vivas)."""
    a, b, c = triangle
    middle = (a + b + c) / 3
    face = (b - a).cross(c - a).normalized()
    out = []
    for p in triangle:
        # um pouco para dentro do triângulo: na quina viva, pega o lado dele
        best = None
        for _, _, i, d in surface.tree.find_nearest_range(p.lerp(middle, 0.1), surface.tree.find_nearest(p.lerp(middle, 0.1))[3] + 0.01):
            corners = surface.triangles[i]
            flat = (corners[1] - corners[0]).cross(corners[2] - corners[0]).normalized()
            score = flat.dot(face) - d * 5
            if best is None or score > best[0]:
                best = (score, i)
        i = best[1]
        where = BVHTree.FromPolygons(surface.triangles[i], [(0, 1, 2)]).find_nearest(p)[0]
        weights = poly_3d_calc(surface.triangles[i], where)
        n = sum((normals[i][k] * weights[k] for k in range(3)), Vector((0, 0, 0)))
        out.append(tuple(n.normalized() if n.length > 1e-6 else face))
    return out


def simplify(obj, limit):
    """Refaz a malha triangulada do objeto com menos triângulos. Devolve quantos saíram."""
    old = obj.data
    raw = [Vector(n.vector) for n in old.corner_normals]
    corner = [[raw[k] for k in p.loop_indices] for p in old.polygons]
    faces = [tuple(old.vertices[i].co.copy() for i in p.vertices) for p in old.polygons]
    whole = _box(faces)
    new, new_normals, saved = [], [], 0
    for shape in _shapes(old):
        mine, theirs = [faces[i] for i in shape], [corner[i] for i in shape]
        best = lighter(mine, limit, whole) if len(mine) >= SMALLEST else None
        if best is None:
            new += mine
            new_normals += [n for t in theirs for n in t]
        else:
            saved += len(mine) - len(best)
            surface = Surface(mine)
            new += best
            new_normals += [n for t in best for n in _borrow(surface, theirs, t)]
    if saved == 0:
        return 0
    index, points, polys, corners = {}, [], [], []
    for t, k in zip(new, range(0, len(new_normals), 3)):
        poly = []
        for p in t:
            key = tuple(round(c, 6) for c in p)
            if key not in index:
                index[key] = len(points)
                points.append(tuple(p))
            poly.append(index[key])
        if len(set(poly)) == 3:  # triângulo sem área derruba o Blender nas normais
            polys.append(poly)
            corners += new_normals[k:k + 3]
    mesh = bpy.data.meshes.new(old.name)
    mesh.from_pydata(points, [], polys)
    mesh.polygons.foreach_set("use_smooth", [True] * len(polys))
    for material in old.materials:
        mesh.materials.append(material)
    mesh.normals_split_custom_set([tuple(n) for n in corners])
    mesh.update()
    name = old.name
    obj.data = mesh
    bpy.data.meshes.remove(old)
    mesh.name = name
    return len(faces) - len(polys)
