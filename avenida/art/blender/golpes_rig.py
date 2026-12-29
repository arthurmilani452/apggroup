"""
O esqueleto dos golpes no Blender (quem usa é o Golpes.py): o mesmo R15 do jogo, com as juntas, os tamanhos e os pivôs do boneco da prévia
(tools/preview/boneco_r15.json, lidos num servidor do Roblox), e por cima dele os ossos de controle que a animação move:
  quadril   o corpo inteiro: giro (graus, na ordem do CFrame.Angles) e lugar, em volta de um pivô que também anda (o calcanhar, o meio do corpo)
  cintura, pescoco                 giros
  mao.R, mao.L                     onde está cada palma, no quadro do peito: o tronco gira e leva o braço
  cotovelo.R, cotovelo.L           para que lado o cotovelo aponta
  arma                             para onde a arma aponta: em graus contados sem parar (volta em pé, altura, giro nela mesma), ou por uma seta e pela frente dela
  pe.R, pe.L                       onde cada pé pisa, no chão: o quadril anda e a perna dobra sozinha (IK), então o pé não escorrega
  junta.<nome>                     as juntas soltas (FK) de quem apanha
Cada movimento vira uma ação com curvas de verdade (Bezier, Back, Elastic, Bounce, Quart...). O bake() lê as curvas, dobra os braços e as pernas com a
mesma conta do jogo (Shared/ArmIK), grava as poses nos ossos do R15 e devolve os giros de cada junta (Motor6D) em graus.
Tudo em studs e nas coordenadas do Roblox: X direita, Y para cima, -Z a frente, a HumanoidRootPart na origem.
"""
import json
import math
import os

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.dirname(os.path.dirname(HERE))
FPS = 60
with open(os.path.join(AVENIDA, "tools", "preview", "boneco_r15.json"), encoding="utf-8") as _f:
    RIG = json.load(_f)

# as medidas da conta do braço e da perna (as mesmas do Shared/WeaponMoves)
SHOULDER = (0.9716, 0.5975)
UPPER, LOWER, WRIST = Vector((0.5005, -0.7739, 0)), Vector((0, -0.9385, 0)), 0.1316
THIGH, SHIN = Vector((0, -0.9207, 0)), Vector((0, -1.0097, 0))
HIP = (0.4979, -0.2002)
SOLE, ANKLE, FLOOR = 0.156, 0.106, -3.1924
STRETCH = 0.995
BEND = math.radians(62)
GRIP = Matrix.Translation((0, -0.15, 0)) @ Matrix.Rotation(-math.pi / 2, 4, "X")
TO_BLENDER = Matrix.Rotation(math.radians(90), 4, "X")  # Roblox (x, y, z) -> Blender (x, -z, y)

JOINTS = ["Root", "Waist", "Neck", "RightShoulder", "RightElbow", "RightWrist", "LeftShoulder", "LeftElbow", "LeftWrist",
          "RightHip", "RightKnee", "RightAnkle", "LeftHip", "LeftKnee", "LeftAnkle"]
LEGS = {"Root", "RightHip", "RightKnee", "RightAnkle", "LeftHip", "LeftKnee", "LeftAnkle"}
SHORT = dict(W="Waist", N="Neck", RS="RightShoulder", RE="RightElbow", RW="RightWrist", LS="LeftShoulder", LE="LeftElbow", LW="LeftWrist",
             RH="RightHip", RK="RightKnee", RA="RightAnkle", LH="LeftHip", LK="LeftKnee", LA="LeftAnkle")

# canal da animação -> osso de controle, o que ele move e quantos números
CHANNELS = {
    "H": ("quadril", "rotation_euler", 3), "P": ("quadril", "location", 3), "V": ("pivo", "location", 3), "Turn": ("volta", "rotation_euler", 1),
    "W": ("cintura", "rotation_euler", 3), "N": ("pescoco", "rotation_euler", 3),
    "R": ("mao.R", "location", 3), "L": ("mao.L", "location", 3), "Grab": ("mao.L", "scale", 1), "Re": ("cotovelo.R", "location", 3), "Le": ("cotovelo.L", "location", 3),
    "A": ("arma", "rotation_euler", 3), "D": ("arma", "location", 3), "F": ("arma", "scale", 3), "Spin": ("dedo", "rotation_euler", 1), "Slip": ("dedo", "location", 3), "Pull": ("dedo", "scale", 1),
    "RF": ("pe.R", "location", 3), "LF": ("pe.L", "location", 3), "Rt": ("pe.R", "rotation_euler", 2), "Lt": ("pe.L", "rotation_euler", 2),
}
for _short, _joint in SHORT.items():
    if _short not in ("W", "N"):
        CHANNELS[_short] = ("junta." + _joint, "rotation_euler", 3)
CONTROLS = sorted({c[0] for c in CHANNELS.values()})
TURNS = {k for k, c in CHANNELS.items() if c[1] == "rotation_euler"}

# o jeito de chegar no quadro -> a curva do Blender (interpolação e lado) do quadro de antes até ele
EASES = {
    "lin": ("LINEAR", "AUTO"), "in": ("CUBIC", "EASE_IN"), "in4": ("QUART", "EASE_IN"), "expo": ("EXPO", "EASE_IN"), "out": ("CUBIC", "EASE_OUT"), "out2": ("QUAD", "EASE_OUT"),
    "in2": ("QUAD", "EASE_IN"), "out4": ("QUART", "EASE_OUT"), "io": ("SINE", "EASE_IN_OUT"), "io3": ("CUBIC", "EASE_IN_OUT"), "back": ("BACK", "EASE_OUT"), "el": ("ELASTIC", "EASE_OUT"),
    "bo": ("BOUNCE", "EASE_OUT"), "sp": ("BEZIER", "AUTO"),
}


def angles(x, y=0.0, z=0.0):
    """O CFrame.Angles do Roblox (graus)."""
    return Euler((math.radians(x), math.radians(y), math.radians(z)), "ZYX").to_matrix()


def unit(v, other):
    return v.normalized() if v.length > 1e-4 else Vector(other)


def flat(v, axis, other):
    w = v - axis * v.dot(axis)
    if w.length < 0.05:
        w = other - axis * other.dot(axis)
    return w.normalized()


def columns(x, y, z):
    return Matrix((x, y, z)).transposed()


def _basis(x, lean):
    y = lean - x * lean.dot(x)
    if y.length < 1e-3:
        other = Vector((0, 1, 0)) if abs(x.y) < 0.9 else Vector((0, 0, 1))
        y = other - x * other.dot(x)
    y.normalize()
    return columns(x, y, x.cross(y))


def bend(upper, lower, target, lean, way):
    """O ArmIK.Solve do jogo: o giro da junta de cima e o da do meio."""
    x = upper.x + lower.x
    far = math.sqrt(x * x + (math.hypot(upper.y, upper.z) + math.hypot(lower.y, lower.z)) ** 2) * STRETCH
    want = min(max(target.length, 0.05), far)
    p = upper.y * lower.y + upper.z * lower.z
    q = upper.z * lower.y - upper.y * lower.z
    m = (want * want - upper.dot(upper) - lower.dot(lower)) / 2 - upper.x * lower.x
    length = max(1e-6, math.hypot(p, q))
    turn = math.atan2(q, p) + way * math.acos(max(-1, min(1, m / length)))
    middle = Matrix.Rotation(turn, 3, "X")
    tip = upper + middle @ lower
    top = _basis(unit(target, (0, -1, 0)), lean) @ _basis(unit(tip, (0, -1, 0)), upper).inverted()
    return top, middle


def tool_frame(axis, yaw, pitch, roll):
    """A arma apontada: volta em pé (0 = para a frente, + = esquerda), altura (90 = para cima) e o giro em volta dela mesma."""
    if axis == "Y":
        return angles(0, yaw, 0) @ angles(pitch - 90, 0, 0) @ angles(0, roll, 0)
    return angles(0, yaw, 0) @ angles(pitch, 0, 0) @ angles(0, 0, roll)


def chest(waist):
    return Matrix.Translation((0, -0.5995, 0)) @ angles(*waist).to_4x4() @ Matrix.Translation((0, 0.849, 0))


def to_chest(point, waist):
    """Um ponto escrito no quadro da raiz, no quadro do peito daquela pose."""
    return tuple(chest(waist).inverted() @ Vector(point))


def solve(v, kit):
    """Os controles de um instante -> { junta: Matrix 4x4 }, com a arma na mão ("Grip", "Tool") e as palmas, no quadro da raiz sem o quadril."""
    out, info = {}, {}
    waist = v.get("W")
    if waist:
        out["Waist"] = angles(*waist).to_4x4()
    if v.get("N"):
        out["Neck"] = angles(*v["N"]).to_4x4()
    body = chest(waist or (0, 0, 0))

    def arm(side, target, lean):
        word = "Right" if side > 0 else "Left"
        top = body @ Matrix.Translation((side * SHOULDER[0], SHOULDER[1], 0))
        up = Vector((side * UPPER.x, UPPER.y, 0))
        a, b = bend(up, LOWER, top.inverted() @ target, Vector(lean), 1)
        out[word + "Shoulder"], out[word + "Elbow"] = a.to_4x4(), b.to_4x4()
        fore = top @ a.to_4x4() @ Matrix.Translation(up) @ b.to_4x4()
        palm = fore @ LOWER
        info["far" + word[0]] = (palm - target).length
        return fore, palm

    palm = None
    point = None
    if v.get("R"):
        fore, palm = arm(1, body @ Vector(v["R"]), v.get("Re") or (0.55, -0.8, 0.35))
        info["PalmR"] = palm
        if (v.get("A") or v.get("D")) and kit and kit.get("Axis"):
            if v.get("A"):
                tool = tool_frame(kit["Axis"], *v["A"])
                point = tool.col[1].copy() if kit["Axis"] == "Y" else -tool.col[2]
            else:
                point = unit(Vector(v["D"]), (0, 1, 0))
                front = flat(Vector(v.get("F") or (0, 0, -1)), point, Vector((0.001, 1, 0.3)))
                tool = columns(point.cross(-front), point, -front) if kit["Axis"] == "Y" else columns(front.cross(-point), front, -point)
            if kit.get("Free"):  # o taco é redondo: rola na mão para o pulso não torcer
                front = -flat(fore.col[1].xyz, point, -fore.col[2].xyz)
                tool = columns(point.cross(-front), point, -front)
            wrist = fore.to_3x3().inverted() @ tool @ GRIP.to_3x3().inverted()
            up = wrist.col[1]
            angle = math.acos(max(-1, min(1, up.y)))
            if angle > BEND:  # o pulso dobra até aqui; o resto a arma gira dentro da mão
                axis = Vector((0, 1, 0)).cross(up)
                wrist = Matrix.Rotation(BEND - angle, 3, unit(axis, (1, 0, 0))) @ wrist
            out["RightWrist"] = wrist.to_4x4()
            hand = Matrix.Translation(fore @ (LOWER + Vector((0, WRIST, 0)))) @ fore.to_3x3().to_4x4() @ wrist.to_4x4() @ Matrix.Translation((0, -WRIST, 0))
            held = hand @ GRIP
            grip = (held.to_3x3().inverted() @ tool).to_4x4()
            spin = (v.get("Spin") or [0])[0]
            if spin:
                pivot = Matrix.Translation(kit.get("Pivot") or (0, 0, 0))
                grip = grip @ pivot @ angles(spin).to_4x4() @ pivot.inverted()
            slip = v.get("Slip") or kit.get("Slip")
            if slip:
                grip = grip @ Matrix.Translation(slip)
            out["Grip"] = grip
            info["Tool"] = held @ grip
    if v.get("L"):
        target = body @ Vector(v["L"])
        grab = (v.get("Grab") or [0])[0]
        if grab > 0 and palm is not None and point is not None:
            high = tool.col[1] * kit["Up"] if kit.get("Up") else Vector((0, 0, 0))  # a mão de apoio mais alta que a pega
            target = target.lerp(palm + point * kit.get("Second", -0.8) + high, min(1, grab))
        info["PalmL"] = arm(-1, target, v.get("Le") or (-0.55, -0.8, 0.35))[1]

    turn = (v.get("Turn") or [0])[0]
    if v.get("H") or v.get("RF") or v.get("LF"):
        h, p, piv = v.get("H") or (0, 0, 0), Vector(v.get("P") or (0, 0, 0)), Vector(v.get("V") or (0, 0, 0))
        spin = angles(0, turn, 0) @ angles(*h)
        root = Matrix.Translation(p + piv - spin @ piv) @ spin.to_4x4()
        out["Root"] = root
        lower = Matrix.Translation((0, -1, 0)) @ root @ Matrix.Translation((0, 0.2002, 0))
        for side, word, f, tip in ((1, "Right", v.get("RF"), v.get("Rt")), (-1, "Left", v.get("LF"), v.get("Lt"))):
            if not f:
                continue
            tip = tip or (0, 0)
            stand = Matrix.Rotation(math.radians(turn), 4, "Y") @ Matrix.Translation((f[0], FLOOR + f[1], f[2])) @ (angles(0, tip[1], 0) @ angles(tip[0], 0, 0)).to_4x4()
            ankle = stand @ Vector((0, SOLE + ANKLE, 0))
            hip = lower @ Matrix.Translation((side * HIP[0], HIP[1], 0))
            a, b = bend(THIGH, SHIN, hip.inverted() @ ankle, Vector((side * 0.22, 0, -1)), -1)
            out[word + "Hip"], out[word + "Knee"] = a.to_4x4(), b.to_4x4()
            out[word + "Ankle"] = ((hip.to_3x3() @ a @ b).inverted() @ stand.to_3x3()).to_4x4()
            info["far" + word + "Foot"] = ((hip @ a.to_4x4() @ Matrix.Translation(THIGH) @ b.to_4x4() @ SHIN) - ankle).length
    for short, joint in SHORT.items():  # as juntas soltas (FK) ganham de tudo
        if short not in ("W", "N") and v.get(short):
            out[joint] = angles(*v[short]).to_4x4()
    return out, info


def parts_of(joints):
    """As peças do boneco no quadro da raiz (Motor6D: Part1 = Part0 * C0 * giro * C1 invertido)."""
    out = {"HumanoidRootPart": Matrix.Identity(4)}
    left = dict(RIG["joints"])
    while left:
        for name, (a, b, c0, c1) in list(left.items()):
            if a in out:
                out[b] = out[a] @ Matrix.Translation(c0) @ joints.get(name, Matrix.Identity(4)) @ Matrix.Translation(c1).inverted()
                del left[name]
    return out


def aside(v, kit, way=None):
    """O solve com a arma desviando da cabeça e do chão: a mão vai para fora o que faltar. kit["Body"] = as grossuras da arma, [(de, até, raio, altura)]
    ao longo dela. Devolve (juntas, info, para onde desviou)."""
    joints, info = solve(v, kit)
    if not (kit and kit.get("Body") and "Tool" in info):
        return joints, info, way
    waist = chest(v.get("W") or (0, 0, 0)).to_3x3().inverted()
    for _ in range(7):
        head = parts_of({k: m for k, m in joints.items() if k in ("Waist", "Neck")})["Head"]
        box, inv = [n / 2 for n in RIG["parts"]["Head"]], head.inverted()
        full = Matrix.Translation((0, -1, 0)) @ joints.get("Root", Matrix.Identity(4)) @ Matrix.Translation((0, 1, 0))
        deep, push, low = 0.02, None, 0.02
        for a, b, r, *lift in kit["Body"]:
            for i in range(13):
                d = a + (b - a) * i / 12
                spot = info["Tool"] @ (Vector((0, d, 0)) if kit["Axis"] == "Y" else Vector((0, lift[0] if lift else 0, -d)))
                q = inv @ spot
                far = [abs(q[n]) - box[n] for n in range(3)]
                gap = Vector([max(n, 0) for n in far]).length + min(max(far), 0) - r - 0.08
                if -gap > deep:
                    out = head.to_3x3() @ Vector((q.x, 0.4 * q.y, q.z))
                    way = out.normalized() if out.length > 0.3 or way is None else way
                    deep, push = -gap, way
                under = FLOOR - 0.02 - ((full @ spot).y - r)
                if under > low:
                    low = under
        move = Vector((0, 0, 0))
        if push is not None:
            move += push * deep
        if low > 0.02:
            move += full.to_3x3().inverted() @ Vector((0, low, 0))
        if move.length < 0.02:
            break
        v = dict(v, R=tuple(Vector(v["R"]) + waist @ move))
        joints, info = solve(v, kit)
    return joints, info, way


def lowest(parts):
    low = math.inf
    for name, cf in parts.items():
        if name == "HumanoidRootPart":
            continue
        w, h, d = (s / 2 * 0.94 for s in RIG["parts"][name])
        r = cf.to_3x3()
        low = min(low, cf.translation.y - abs(r[1][0]) * w - abs(r[1][1]) * h - abs(r[1][2]) * d)
    return low


# ---------------------------------------------------------------------------
# a cena do Blender: o esqueleto, os controles e as ações
# ---------------------------------------------------------------------------

def build_scene():
    """O esqueleto do R15 com os ossos de controle. Cada osso do boneco fica no pivô da junta dele."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = FPS
    data = bpy.data.armatures.new("R15")
    rig = bpy.data.objects.new("Boneco", data)
    scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    rest = parts_of({})
    turn = TO_BLENDER.to_3x3()
    for name, (above, below, c0, c1) in RIG["joints"].items():
        bone = data.edit_bones.new(name)
        head = rest[above] @ Vector(c0)
        half = RIG["parts"][below][1] / 2
        tail = head + Vector((0, 0.5 if name in ("Root", "Waist", "Neck") else -max(0.2, half), 0))
        bone.head, bone.tail = turn @ head, turn @ tail
    parents = {below: name for name, (_, below, _, _) in RIG["joints"].items()}
    for name, (above, _, _, _) in RIG["joints"].items():
        if above in parents:
            data.edit_bones[name].parent = data.edit_bones[parents[above]]
    for i, name in enumerate(CONTROLS):
        bone = data.edit_bones.new(name)
        bone.head, bone.tail = (3 + 0.3 * (i % 6), 0, 0.4 * (i // 6)), (3 + 0.3 * (i % 6), 0, 0.4 * (i // 6) + 0.25)
        bone.use_deform = False
    bpy.ops.object.mode_set(mode="POSE")
    for bone in rig.pose.bones:
        bone.rotation_mode = "ZYX" if bone.name in CONTROLS else "QUATERNION"
    rig.animation_data_create()
    return rig


def _curves(rig, action):
    """Onde moram as curvas de uma ação (o Blender 5 guarda em camada, tira e saco de canais)."""
    slot = action.slots.new(id_type="OBJECT", name=rig.name)
    strip = action.layers.new("Base").strips.new(type="KEYFRAME")
    return slot, strip.channelbag(slot, ensure=True)


# quanto cada canal atrasa (s) nos quadros que não são a pancada: o quadril puxa, o peito vai atrás, a arma chega por último
LAG = {"H": -0.012, "P": -0.012, "RF": -0.008, "LF": -0.008, "Rt": -0.008, "Lt": -0.008, "N": 0.012, "A": 0.014, "R": 0.006, "L": 0.02}


def make_action(rig, name, move):
    """Escreve as curvas de um movimento; devolve { canal: [curvas] }."""
    action = bpy.data.actions.new(name)
    action.use_fake_user = True
    slot, bag = _curves(rig, action)
    keys, hit, length = move["keys"], move.get("Hit"), move["Length"]
    drag = move.get("Lag", 1.0)
    curves = {}
    for channel, (bone, what, count) in CHANNELS.items():
        rows = [(k["T"], k.get("E", "io"), k[channel]) for k in keys if channel in k]
        if not rows:
            continue
        lag = LAG.get(channel, 0) * drag
        times = []
        for t, _, _ in rows:
            fixed = t <= 0 or t >= length - 1e-6 or (hit is not None and abs(t - hit) < 0.004)
            times.append(t if fixed else t + lag)
        for i in range(1, len(times)):
            times[i] = max(times[i], times[i - 1] + 0.004)
        list_of = []
        for i in range(count):
            fc = bag.fcurves.new('pose.bones["%s"].%s' % (bone, what), index=i)
            for (_, _, value), t in zip(rows, times):
                n = value[i] if isinstance(value, (tuple, list)) else value
                key = fc.keyframe_points.insert(t * FPS, math.radians(n) if channel in TURNS else n, options={"FAST"})
                key.handle_left_type = key.handle_right_type = "AUTO_CLAMPED"
            for k, (_, ease, _) in enumerate(rows[1:]):
                kind, side = EASES[ease]
                key = fc.keyframe_points[k]
                key.interpolation, key.easing = kind, side
                if kind == "ELASTIC":
                    key.amplitude, key.period = 0, move.get("Period", 0.16) * FPS
                elif kind == "BACK":
                    key.back = move.get("Back", 1.7)
            fc.update()
            list_of.append(fc)
        curves[channel] = list_of
    return action, slot, bag, curves


def read(curves, t):
    out = {}
    for channel, list_of in curves.items():
        row = [fc.evaluate(t * FPS) for fc in list_of]
        out[channel] = tuple(math.degrees(n) for n in row) if channel in TURNS else tuple(row)
    return out


def euler_of(m, last):
    """Os três ângulos (graus, ordem do CFrame.Angles) mais perto dos do quadro de antes: 179 vira -181, e não um pulo de uma volta."""
    e = m.to_3x3().to_euler("ZYX")
    a = [math.degrees(e.x), math.degrees(e.y), math.degrees(e.z)]
    b = [a[0] + 180, 180 - a[1], a[2] + 180]
    if last is None:
        def size(q):
            return sum(abs((k + 180) % 360 - 180) for k in q)
        return a if size(a) <= size(b) + 60 else [(k + 180) % 360 - 180 for k in b]
    best, least = a, math.inf
    for v in (a, b):
        v = [k + 360 * math.floor((o - k) / 360 + 0.5) for k, o in zip(v, last)]
        gap = sum(abs(k - o) for k, o in zip(v, last))
        if gap < least:
            best, least = v, gap
    return best


def bake(rig, name, move, kit, step=1 / 120):
    """Lê as curvas e devolve os instantes: [{ t, joints: { junta: Matrix }, angles: { junta: [x, y, z(, px, py, pz)] }, info, controls }]."""
    action, slot, bag, curves = make_action(rig, name, move)
    rows, last, way = [], {}, None
    n = max(1, round(move["Length"] / step))
    times = sorted({round(i * move["Length"] / n, 5) for i in range(n + 1)} | {round(t, 5) for t in [move.get("Hit")] if t})
    for t in times:
        v = read(curves, t)
        joints, info, way = aside(v, kit, way)
        if move.get("Floor") and "Root" in joints:  # ninguém afunda no chão: o corpo sobe o que faltar
            up = FLOOR - lowest(parts_of(joints))
            if up > 0:
                joints["Root"] = Matrix.Translation((0, up, 0)) @ joints["Root"]
        turns = {}
        for joint, m in joints.items():
            if joint == "Root" and "H" in v:  # o giro do quadril já está em graus na curva: nada de adivinhar as voltas
                if "Turn" in v and any(abs(k) > 1e-3 for k in v["H"]):
                    e = euler_of(m, last.get(joint, [v["H"][0], v["Turn"][0], v["H"][2]]))
                else:
                    e = [v["H"][0], v["H"][1] + v.get("Turn", (0,))[0], v["H"][2]]
            else:
                e = euler_of(m, last.get(joint))
            last[joint] = e
            turns[joint] = list(e) + (list(m.translation) if joint in ("Root", "Grip") else [])
        rows.append(dict(t=t, joints=joints, angles=turns, info=info, controls=v))
    _write_poses(rig, bag, rows)
    return rows


def _write_poses(rig, bag, rows):
    """As poses assadas nos ossos do R15 (a cada 1/60 s), na mesma ação: quem abrir o arquivo vê o boneco se mexer."""
    turn = TO_BLENDER.to_3x3()
    rest = {b.name: b.matrix_local.to_3x3() for b in rig.data.bones}
    picked = rows[::2]
    for joint in JOINTS:
        if joint not in picked[0]["joints"]:
            continue
        local = rest[joint]
        quats, spots = [], []
        old = None
        for r in picked:
            m = r["joints"][joint]
            q = (local.inverted() @ turn @ m.to_3x3() @ turn.inverted() @ local).to_quaternion()
            if old is not None:
                q.make_compatible(old)
            old = q
            quats.append(q)
            spots.append(local.inverted() @ turn @ m.translation)
        for path, list_of, count in (("rotation_quaternion", quats, 4), ("location", spots, 3 if joint == "Root" else 0)):
            for i in range(count):
                fc = bag.fcurves.new('pose.bones["%s"].%s' % (joint, path), index=i)
                fc.keyframe_points.add(len(picked))
                flat_list = []
                for r, value in zip(picked, list_of):
                    flat_list += [r["t"] * FPS, value[i]]
                fc.keyframe_points.foreach_set("co", flat_list)
                fc.update()


# ---------------------------------------------------------------------------
# menos quadros: a curva reduzida
# ---------------------------------------------------------------------------

def reduce(rows, joint, tol, tol_move, forced=()):
    """Os instantes que bastam para a linha reta entre eles não errar mais que tol graus (e tol_move studs) em nenhum momento."""
    data = [(r["t"], r["angles"][joint]) for r in rows if joint in r["angles"]]
    if not data:
        return []
    keep = {0, len(data) - 1}
    for f in forced:
        keep.add(min(range(len(data)), key=lambda i: abs(data[i][0] - f)))

    def error(i, a, b):
        t0, v0 = data[a]
        t1, v1 = data[b]
        t, v = data[i]
        u = (t - t0) / (t1 - t0)
        worst = 0
        for k in range(len(v)):
            gap = abs(v[k] - (v0[k] + (v1[k] - v0[k]) * u))
            worst = max(worst, gap / (tol if k < 3 else tol_move))
        return worst
    todo = [(a, b) for a, b in zip(sorted(keep), sorted(keep)[1:])]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        i = max(range(a + 1, b), key=lambda q: error(q, a, b))
        if error(i, a, b) > 1:
            keep.add(i)
            todo += [(a, i), (i, b)]
    return [data[i] for i in sorted(keep)]
