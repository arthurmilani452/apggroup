"""
As TRILHAS dos LADRÕES RIVAIS (Config.Rivals, Shared/RivalRules, Game/Rivals): por onde eles andam sem atravessar parede, balcão, poste nem carro parado.

Os rivais não têm física: o servidor diz em que ponto da trilha cada um está, e cada tela desenha o corpo ali. Por isso o caminho é achado aqui, com o mapa
inteiro já montado, e conferido peça por peça (tests/test_trilhas.py). Vai num StringValue só (Map.Trilhas), uma linha por trilha: "nome=x,y,z;x,y,z;...".
  Casa<k>        da frente do palco da base k (o canto do ladrão que mora ali) até o começo da avenida
  Casa<j>_<k>    da frente do palco da base j até a frente do portão da base k
  Loja_<id>      do começo da avenida até o balcão da loja, do lado do freguês
  Bueiro         do começo da avenida até a beirada do bueiro da primeira quadra: é por ele que cada ladrão chega e vai embora
O quintal e o canto de cada um não estão aqui: são do terreno, e o RivalRules os tira das âncoras dele.

Como: entre dois pontos, a reta; se ela esbarra em alguma coisa, um A* numa grade em volta e, depois, a corda esticada (só ficam as quinas). Nada aqui sorteia.
"""
import heapq
import math

import bases
import cartao
import common
import small_shops
import world
from rbxlx import Inst

BODY = 1.0  # o raio do corpo
WIDE = 1.9  # a folga que ele procura ter (o vaivém de quem corre); onde não cabe, serve o corpo
STEP, HEAD = 0.55, 5.5  # do que o pé passa por cima até o alto da cabeça
CELL = 1.5
PAD = 34.0  # quanto a grade passa dos dois pontos
HUB = (54.0, 0.0)  # o começo da avenida, logo depois do arco
LANE = 13.0  # por onde ele corre na pista, para o lado da loja
TURN = 34.0  # quantos studs antes da porta ele sai da pista
OUT, IN = 8.0, 4.5  # antes e depois do vão da porta
TILL = 0.25  # a folga entre o corpo dele e o balcão, do lado do freguês
BESIDE = (5.0, -5.0, 4.0, -4.0, 6.0, -6.0, 0.0)  # ele rouba do lado do caixa: o meio fica para a pessoa
GATE = 45.0  # a frente do portão, no quadro do terreno (o portão fica em 34)
FRONT = 12.5  # a frente do palco, a tantos studs do meio dele, para o lado da praça (o Corner.Out de cada um para antes, em 10,5)
HOLE = 2.3  # a beirada em que ele cai em pé, a tantos studs do meio do bueiro, para o lado da praça (o Way.Hole do Config.Rivals)
IGNORE = {"FrontDoor"}  # as folhas da porta abrem para ele


class Ground:
    """O que segura um corpo em pé, em caixas de 16 studs, e o chão de cada ponto."""

    def __init__(self, roots):
        self.solid, self.floor = {}, {}
        for root in roots:
            self._visit(root, False)

    def _visit(self, inst, door):
        for child in inst.children:
            inside = door or child.name in IGNORE
            if child.cls in ("Part", "WedgePart", "CornerWedgePart", "Seat", "TrussPart") and not inside:
                if child.props.get("CanCollide", True) or child.props.get("Transparency", 0.0) < 1:
                    shape = world._walk_shape(child)
                    reach = shape[2] if shape[0] == "circle" else math.hypot(*shape[3])
                    low, high = shape[-2], shape[-1]
                    if high <= STEP:
                        self._put(self.floor, shape, reach)
                    elif low < HEAD:
                        self._put(self.solid, shape, reach + WIDE)
            self._visit(child, inside)

    @staticmethod
    def _put(table, shape, reach):
        (cx, cz) = shape[1]
        for i in range(int((cx - reach) // 16), int((cx + reach) // 16) + 1):
            for j in range(int((cz - reach) // 16), int((cz + reach) // 16) + 1):
                table.setdefault((i, j), []).append(shape)

    def height(self, x, z):
        tops = [s[-1] for s in self.floor.get((int(x // 16), int(z // 16)), ()) if world._walk_inside(x, z, s)]
        return max(tops, default=world.TERRAIN["Top"])

    def free(self, x, z, margin):
        for s in self.solid.get((int(x // 16), int(z // 16)), ()):
            (cx, cz) = s[1]
            if s[0] == "circle":
                if math.hypot(x - cx, z - cz) < s[2] + margin:
                    return False
            elif all(abs((x - cx) * ux + (z - cz) * uz) < h + margin for (ux, uz), h in zip(s[2], s[3])):
                return False
        return True

    def clear(self, a, b, margin):
        seen, length = set(), math.hypot(b[0] - a[0], b[1] - a[1])
        for k in range(int(length // 8) + 2):
            t = min(1.0, k * 8 / length) if length > 0 else 0.0
            key = (int((a[0] + (b[0] - a[0]) * t) // 16), int((a[1] + (b[1] - a[1]) * t) // 16))
            if key in seen:
                continue
            seen.add(key)
            for s in self.solid.get(key, ()):
                if world._span_hit(a, b, s, margin):
                    return False
        return True

    def route(self, a, b):
        """Os pontos de a até b (sem a, com b)."""
        for margin in (WIDE, 1.4, BODY):
            path = [b] if self.clear(a, b, margin) else self._search(a, b, margin)
            if path:
                return path
        raise ValueError(f"sem caminho de {a} a {b}")

    def _search(self, a, b, margin):
        x0, z0 = min(a[0], b[0]) - PAD, min(a[1], b[1]) - PAD
        nx, nz = int((abs(a[0] - b[0]) + 2 * PAD) / CELL) + 1, int((abs(a[1] - b[1]) + 2 * PAD) / CELL) + 1

        def at(c):
            return x0 + c[0] * CELL, z0 + c[1] * CELL

        def near(p):  # o quadradinho livre mais perto do ponto, à vista dele
            ci, cj = round((p[0] - x0) / CELL), round((p[1] - z0) / CELL)
            best = None
            for i in range(ci - 3, ci + 4):
                for j in range(cj - 3, cj + 4):
                    q = at((i, j))
                    if 0 <= i < nx and 0 <= j < nz and self.free(*q, margin) and self.clear(p, q, BODY):
                        d = math.dist(p, q)
                        if best is None or d < best[0]:
                            best = (d, (i, j))
            return best and best[1]

        start, goal = near(a), near(b)
        if not start or not goal:
            return None
        cost, back, done, heap = {start: 0.0}, {}, set(), [(0.0, start)]
        ok = {}
        while heap:
            _, c = heapq.heappop(heap)
            if c == goal:
                break
            if c in done:
                continue
            done.add(c)
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                n = (c[0] + di, c[1] + dj)
                if not (0 <= n[0] < nx and 0 <= n[1] < nz) or n in done:
                    continue
                if n not in ok:
                    ok[n] = self.free(*at(n), margin)
                if not ok[n]:
                    continue
                g = cost[c] + math.hypot(di, dj)
                if g < cost.get(n, 1e9):
                    cost[n], back[n] = g, c
                    heapq.heappush(heap, (g + math.dist(n, goal), n))
        if goal not in back and goal != start:
            return None
        cells = [goal]
        while cells[-1] != start:
            cells.append(back[cells[-1]])
        points = [a] + [at(c) for c in reversed(cells)] + [b]
        # a corda: de cada quina, o ponto mais longe que dá para ver (perto das pontas, que podem ser apertadas, basta o corpo)
        def sees(p, q):
            run = math.dist(p, q)
            cut0, cut1 = 6.0 if p == a else 0.0, 6.0 if q == b else 0.0
            if run <= cut0 + cut1:
                return self.clear(p, q, BODY)
            inner = [tuple(u + (v - u) * t for u, v in zip(p, q)) for t in (cut0 / run, 1 - cut1 / run)]
            return self.clear(p, q, BODY) and self.clear(*inner, margin)

        out, i = [], 0
        while i < len(points) - 1:
            i = next((k for k in range(len(points) - 1, i + 1, -1) if sees(points[i], points[k])), i + 1)
            out.append(points[i])
        return out

    def counter(self, x, z, oz):
        """Onde ele para do lado do caixa (x, z), do lado do freguês (oz = para a porta), encostado no balcão: os dois últimos pontos (chega de frente)."""
        for u in BESIDE:
            k = next((k for k in range(8, 40) if self.free(x + u, z + oz * k / 4, BODY + TILL)), None)
            if k is not None and not self.free(x + u, z + oz * (k / 4 - 1.6), BODY) and self.free(x + u, z + oz * (k / 4 + 2), BODY + TILL):
                return (x + u, z + oz * (k / 4 + 2)), (x + u, z + oz * k / 4)
        raise ValueError(f"sem lugar na frente do caixa ({x}, {z})")

    def through(self, points):
        out = [points[0]]
        for p in points[1:]:
            out += self.route(out[-1], p)
        return out


def plot(k, u, w):
    """O ponto (u para a direita, w para a frente) do quadro da base k, no mapa."""
    th = math.radians(world.MAP["PlotAngles"][k - 1])
    r = world.MAP["PlotRadius"] - w
    return r * math.cos(th) - u * math.sin(th), r * math.sin(th) + u * math.cos(th)


def gate(k):
    """A frente do portão da base k."""
    return plot(k, 0.0, GATE)


def stage(k, ahead=FRONT):
    """A frente do palco da base k: a linha dele aponta para o centro da praça."""
    (u, w), turn = bases.STAGE["at"], math.radians(bases.STAGE["yaw"])
    return plot(k, u - ahead * math.cos(turn), w + ahead * math.sin(turn))


def tills(roots):
    """{loja: (x, z) do caixa} das lojas em que se rouba o caixa."""
    out = {}
    for root in roots:
        if root.name in ("Shops", "SmallShops"):
            for shop in root.children:
                register = shop.find("Register")
                if register is not None:
                    x, _, z = register.props["CFrame"].p
                    out[shop.name] = (x, z)
    return out


def bumps(ground, points):
    """A mesma linha, com um ponto antes e um depois de cada degrau do chão (a faixa de pedestre alta): o pé sobe nela em vez de atravessar."""
    out = [points[0]]
    for a, b in zip(points, points[1:]):
        n = max(1, math.ceil(math.dist(a, b) / 0.5))
        steps = [tuple(p + (q - p) * k / n for p, q in zip(a, b)) for k in range(n + 1)]
        tops = [ground.height(*p) for p in steps]
        for k in range(1, n):
            if abs(tops[k] - tops[k - 1]) > 0.25 or abs(tops[k + 1] - tops[k]) > 0.25:
                out.append(steps[k])
        out.append(b)
    return out


def over_plaza(ground, points):
    """A mesma linha, com um ponto no alto da praça quando ela passa reto por ali: sem ele o pé ia pela altura das duas pontas e afundava no mármore."""
    out = [points[0]]
    for a, b in zip(points, points[1:]):
        dx, dz = b[0] - a[0], b[1] - a[1]
        t = -(a[0] * dx + a[1] * dz) / max(dx * dx + dz * dz, 1e-9)  # onde ela passa mais perto do meio da praça
        middle = (a[0] + dx * t, a[1] + dz * t)
        if 0.1 < t < 0.9 and ground.height(*middle) - max(ground.height(*a), ground.height(*b)) > 0.25:
            out.append(middle)
        out.append(b)
    return out


def manhole(roots):
    """(x, z) do meio do bueiro da primeira quadra da avenida."""
    found = []

    def visit(inst):
        for c in inst.children:
            if c.name == "RoadManhole":
                x, _, z = c.find("Manhole").props["CFrame"].p
                found.append((x, z))
            visit(c)

    for root in roots:
        visit(root)
    return min(found)


def routes(roots):
    """{nome: [(x, y, z)]} de todas as trilhas."""
    ground = Ground(roots)
    lines = {}
    front, _, _ = cartao.table()
    count = len(world.MAP["PlotAngles"])
    for j in range(1, count + 1):
        lines[f"Casa{j}"] = ground.through([stage(j), HUB])
        for k in range(1, count + 1):
            if k != j:
                lines[f"Casa{j}_{k}"] = over_plaza(ground, ground.through([stage(j), gate(k)]))
    x, z = manhole(roots)
    lines["Bueiro"] = bumps(ground, ground.through([HUB, (x - HOLE - 5, z), (x - HOLE, z)]))  # chega de frente para ele
    for sid, (x, z) in sorted(tills(roots).items()):
        dx, dz, (ox, oz) = cartao.door_line(sid, front)
        side = -oz
        lines[f"Loja_{sid}"] = ground.through([HUB, (max(HUB[0] + 6, dx - TURN), side * LANE), (dx, dz + oz * OUT), (dx, dz - oz * IN), *ground.counter(x, z, oz)])
    return {name: [(x, ground.height(x, z), z) for x, z in points] for name, points in lines.items()}


def text(lines):
    return "\n".join(f"{name}=" + ";".join(f"{x:.1f},{y:.2f},{z:.1f}" for x, y, z in points) for name, points in sorted(lines.items()))


def build(roots):
    """O StringValue Trilhas, para a pasta Map."""
    return Inst("StringValue", "Trilhas", Value=text(routes(roots)))
