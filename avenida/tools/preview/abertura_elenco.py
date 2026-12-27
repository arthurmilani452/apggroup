#!/usr/bin/env python3
"""
Os policiais da cena de abertura (Config.Opening.Crew) para o abertura.py: o corpo de cada um, como o jogo o monta, num FBX de passagem. Vai em pé e em pedaços,
uma malha por membro e cor (<Membro>_<RRGGBB>): quem mexe cada membro, a cada instante, é o desenhista (main.js), com as contas do abertura.luau. Os olhos vão à parte
(HeadOlho e HeadPupila), para piscar.

    python3 avenida/tools/preview/abertura_elenco.py <pasta>     # Cena<Id>.fbx e elenco.json (o meio dos olhos de cada um); o abertura.py acha com --elenco=<pasta>
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ladroes  # noqa: E402
import pedestres_rua as rua  # noqa: E402

EYES = ("HeadOlho", "HeadPupila")


def crew():
    """Os Ids da ficha, na ordem dos papéis."""
    with open(os.path.join(ladroes.pedestres.AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8") as f:
        return re.findall(r'"(\w+)"', re.search(r"^Config\.Opening\.Crew = \{([^}]*)\}", f.read(), re.M).group(1))


class Standing(dict):
    """A pose de quem está em pé: todo membro no lugar dele. Anota o último que a conta pediu, que é o da peça de agora."""

    limb = ""

    def __getitem__(self, limb):
        self.limb = limb
        return [0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1]


class Elenco(ladroes.Palco):
    def mesh(self, bm, color, kind, where):
        for v in bm.verts:
            where(v.co)
            break
        name = self.names.get(id(bm))
        self.bags = self.shelves.setdefault(name if name in EYES else self.pose.limb, {})
        rua.Baker.mesh(self, bm, color, kind, where)

    def bake(self, path, data, person):
        import bpy

        lp, who = self.lp, data["look"]["People"][person]
        self.reset()
        self.shelves, self.pose, self.names = {}, Standing(), {id(g["bm"]): g["label"] for g in self.models[who["Model"]].groups.values()}
        self.thief(data, person, self.pose, face="bravo")
        middle = {}
        for label, bags in self.shelves.items():
            for (color, kind), b in bags.items():
                if label in EYES:
                    box = [[v.co[i] for v in b.verts] for i in range(3)]
                    middle[label] = [round((min(c) + max(c)) / 2, 4) for c in box]
                lp.bmesh.ops.transform(b, matrix=lp.ROBLOX_TO_BLENDER, verts=b.verts)
                b.normal_update()
                for f in b.faces:
                    f.smooth = True
                for e in b.edges:
                    e.smooth = e.is_manifold and e.calc_face_angle(3.2) <= lp.ORGANIC_ANGLE
                mesh = bpy.data.meshes.new("%s_%s%s" % (label, color, "_" + kind if kind else ""))
                b.to_mesh(mesh)
                b.free()
                mesh.materials.append(bpy.data.materials.new(mesh.name))
                self.col.objects.link(bpy.data.objects.new(mesh.name, mesh))
        lp.export_fbx(path)
        return middle


def bake(folder):
    os.makedirs(folder, exist_ok=True)
    data = ladroes.ask_lune([], "policia")
    ids = [p["Id"] for p in data["look"]["People"]]
    studio, eyes = Elenco((), "policia"), {}
    for who in crew():
        eyes[who] = studio.bake(os.path.join(folder, "Cena%s.fbx" % who), data, ids.index(who))
    with open(os.path.join(folder, "elenco.json"), "w", encoding="utf-8") as f:
        json.dump(eyes, f)
    print(len(eyes), "policiais em", folder)


if __name__ == "__main__":
    bake(os.path.abspath(sys.argv[1]))
