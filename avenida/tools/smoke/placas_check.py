#!/usr/bin/env python3
"""
Confere as entradas das zonas (#91: builder/placas.py, Swaps, WorldSigns, SignRules, WorldLife e NightLights) num servidor do Roblox de verdade (Open Cloud,
Luau Execution).

    python3 avenida/tools/smoke/placas_check.py            # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/placas_check.py --script   # só imprime o script Luau que seria enviado

A sessão não tem cliente e os modelos ainda não têm ID. O script monta, longe do mapa publicado, os seis arcos e o tapume como o gerador faz agora
e, no lugar de cada modelo do Blender, um de mentira com os nomes e os lugares das peças do models.json (MeshParts vazias). Roda o Swaps, o
WorldSigns (duas vezes: uma tela em português e outra em inglês), o WorldLife e o NightLights de verdade, com um jogador e uma câmera de mentira. Confere:
  1. sem o modelo: os blocos aparecem, com o nome da zona escrito e a colisão só nos dois pilares;
  2. com o modelo: os blocos somem, o nome em texto (BlockOnly) também, e as frases pintadas ficam, na letra de pincel; o modelo que chega atrasado
     troca do mesmo jeito;
  3. o idioma: sem a tela vale o português; em cada tela aparece só o nome do idioma dela, e as frases vêm no idioma dela;
  4. nada voa: nenhum BillboardGui nas entradas nem cartão ZoneInfoSign no lugar, com o WorldSigns ligado;
  5. o que se mexe balança poucos graus em volta do eixo do models.json, sem sair do lugar, e para com menos movimento; a letra da Cidade Neon falha e
     volta, e fica acesa com menos movimento; a letra do outro idioma continua escondida enquanto pisca;
  6. de noite o nome acende (menos o da Cidade Neon, que é aceso sempre), na cor da própria letra e só no idioma da pessoa; de manhã volta ao que era;
  7. a rua livre: raios a 1, 3, 6 e 9 studs do chão atravessam cada entrada de calçada a calçada; nos pilares eles batem na Hitbox;
  8. nenhum erro nem aviso no LogService.
A chave da API não aparece aqui: o proxy de rede põe o cabeçalho (veja luau_exec.py). Nunca imprima cabeçalhos.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import luau_exec  # noqa: E402
import museum_check  # noqa: E402

CLIENT = os.path.join(game_check.SRC, "StarterPlayer", "StarterPlayerScripts")
MODELS = os.path.join(game_check.AVENIDA, "art", "blender", "out", "models.json")
FAR, STEP, UP = 6000.0, 90.0, 400.0  # as entradas enfileiradas longe do mapa: x = FAR + STEP n, o chão em UP


def swapped(path, pairs):
    """O texto do módulo com cada troca feita uma vez só."""
    text = game_check.read(path)
    for old, new in pairs:
        if text.count(old) != 1:
            raise SystemExit(f"{os.path.basename(path)}: {old!r} não achado uma vez só (atualize o placas_check.py)")
        text = text.replace(old, new)
    return text


def tree():
    """As sete entradas (seis arcos e o tapume) montadas agora pelo gerador, numa pasta, e a tabela {nome da âncora: modelo}."""
    sys.path.insert(0, os.path.join(game_check.AVENIDA, "builder"))
    import placas
    from rbxlx import Inst

    root = Inst("Folder", "PlacasTest")
    for n in placas.ARCHES:
        placas.zone_entrance(root, n, FAR + STEP * n, y0=UP)
    placas.hoarding(root, FAR + STEP * (len(placas.ARCHES) + 1) + placas.SOON["x"], y0=UP)
    names = {f"ZoneArch{n}": a["model"] for n, a in placas.ARCHES.items()}
    names["SoonArch"] = placas.SOON["model"]
    return root, names


def templates(names):
    """{modelo: {peça: centro}} do models.json, em Luau."""
    with open(MODELS, encoding="utf-8") as f:
        rows = {r["name"]: r for r in json.load(f)}
    out = []
    for name in names.values():
        parts = ", ".join(f"[{json.dumps(p)}] = Vector3.new({c[0]}, {c[1]}, {c[2]})" for p, c in sorted(rows[name]["part_centers"].items()) if p != "Pivot")
        out.append(f"[{json.dumps(name)}] = {{ {parts} }}")
    return "{ " + ", ".join(out) + " }"


def build_script():
    root, names = tree()
    import placas  # o tree já pôs a pasta do gerador no caminho
    import travessas

    client = [(n, game_check.read(os.path.join(CLIENT, n + ".luau"))) for n in ("UISound", "Skin", "UIKit")]
    signs = game_check.read(os.path.join(CLIENT, "WorldSigns.luau"))
    life = swapped(os.path.join(CLIENT, "WorldLife.luau"), [
        ("local player = Players.LocalPlayer", "local player = Players.LocalPlayer or _G.PlacasPlayer"),
        ("local camera = Workspace.CurrentCamera", "local camera = _G.PlacasCamera or Workspace.CurrentCamera"),
    ])
    night = swapped(os.path.join(CLIENT, "NightLights.luau"), [("local player = Players.LocalPlayer", "local player = Players.LocalPlayer or _G.PlacasPlayer")])
    client += [("SignsPt", signs), ("SignsEn", signs), ("WorldLife", life), ("NightLights", night)]
    shared = [(n, t if n != "Locale" else swapped(os.path.join(game_check.SHARED, "Locale.luau"),
                                                  [("\nreturn Locale", "\nfunction Locale.Force(l) lang = l end\nreturn Locale")]))
              for n, t in game_check.modules(game_check.SHARED)]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(shared),
        "local GAME_SOURCES = " + game_check.lua_list([(n, t) for n, t in game_check.modules(game_check.GAME) if n == "Swaps"]),
        "local CLIENT_SOURCES = " + game_check.lua_list(client),
        "local TREE = " + game_check.lua_inst(root),
        "local MODEL_OF = { " + ", ".join(f"{a} = {json.dumps(m)}" for a, m in names.items()) + " }",
        "local TEMPLATES = " + templates(names),
        # entre os pilares a rua e as calçadas ficam livres até |z| = FREE (o pé de um arco pode pegar até 1 stud da beira de fora da calçada, que tem
        # 10); PILLAR é o meio de cada pilar
        f"local FREE, PILLAR = {int(travessas.WALK1) - 1}, {placas.HALF:g}",
        museum_check.HEAD, museum_check.build_node_source(), BODY,
    ])


BODY = r"""
local Client = makeFolder(ReplicatedStorage, "PlacasClient", CLIENT_SOURCES)
local Locale, Strings, Config = require(Shared.Locale), require(Shared.Strings), require(Shared.Config)
local Swaps = require(GameFolder.Swaps)
local root = buildNode(TREE, Workspace)
local ARCHES = { "ZoneArch1", "ZoneArch2", "ZoneArch3", "ZoneArch4", "ZoneArch5", "ZoneArch6", "SoonArch" }
local LATE = "ZoneArch4" -- o modelo deste chega depois

local function arch(name) return root:FindFirstChild(name, true) end
local function v3(v) return { v.X, v.Y, v.Z } end

---------------------------------------------------------------------
-- 1. sem o modelo
---------------------------------------------------------------------
local function survey(name)
	local m = arch(name)
	local s = { shown = 0, solid = {}, names = {}, phrases = {}, boards = 0, meshes = {}, clone = m:FindFirstChild("Model3D") ~= nil, swapped = m:GetAttribute("Swapped") == true }
	for _, d in m:GetDescendants() do
		if d:IsA("BillboardGui") then
			s.boards += 1
		elseif d:IsA("TextLabel") then
			local key = d:GetAttribute("TextKey")
			local row = { key = key, text = d.Text, font = d.Font.Name, inClone = s.clone and d:IsDescendantOf(m.Model3D) }
			table.insert(if d.Parent:GetAttribute("BlockOnly") then s.names else s.phrases, row)
		elseif d:IsA("BasePart") then
			local inClone = s.clone and d:IsDescendantOf(m.Model3D)
			if d.CanCollide then table.insert(s.solid, { name = d.Name, pos = v3(d.Position), size = v3(d.Size) }) end
			if inClone then
				s.meshes[d.Name] = d.Transparency
				if d.CanCollide or d.CanQuery or d.CanTouch then s.cloneTouches = true end
			elseif d.Transparency < 0.99 then
				s.shown += 1
			end
		end
	end
	return s
end
local function surveyAll()
	local all = {}
	for _, name in ARCHES do all[name] = survey(name) end
	return all
end
r.blocks = surveyAll()

---------------------------------------------------------------------
-- 2. os modelos de mentira: os nomes e os lugares das peças do models.json
---------------------------------------------------------------------
local folder = Instance.new("Folder")
folder.Name = "Models3D"
folder.Parent = ReplicatedStorage
local function template(name)
	local t = Instance.new("Model")
	t.Name = name
	for part, at in TEMPLATES[name] do
		local p = Instance.new("MeshPart")
		p.Name, p.Size, p.CFrame, p.Anchored = part, Vector3.one, CFrame.new(at), true
		p.Color = Color3.fromHex(string.match(part, "_(%x%x%x%x%x%x)"))
		if string.sub(part, -5) == "_Neon" then p.Material = Enum.Material.Neon end
		p.Parent = t
	end
	local pivot = Instance.new("Part")
	pivot.Name, pivot.Size, pivot.CFrame, pivot.Anchored, pivot.Transparency, pivot.Parent = "Pivot", Vector3.one * 0.2, CFrame.new(), true, 1, t
	return t
end
for name, model in MODEL_OF do
	if name ~= LATE then template(model).Parent = folder end
end
Swaps.Init()
r.server = surveyAll() -- como o servidor deixa, sem tela nenhuma

---------------------------------------------------------------------
-- 3. a tela em português, o modelo atrasado, a tela em inglês
---------------------------------------------------------------------
Locale.Force("pt")
task.spawn(require(Client.SignsPt).Start)
template(MODEL_OF[LATE]).Parent = folder
local t0 = os.clock()
while os.clock() - t0 < 3 and arch(LATE):GetAttribute("Swapped") ~= true do task.wait() end
r.lateSeconds = os.clock() - t0
task.wait(0.3)
r.pt = surveyAll()
Locale.Force("en")
task.spawn(require(Client.SignsEn).Start)
task.wait(0.3)
r.en = surveyAll()
r.want = { pt = {}, en = {} }
for _, name in ARCHES do
	for _, p in r.blocks[name].phrases do
		r.want.pt[p.key], r.want.en[p.key] = Strings.pt[p.key], Strings.en[p.key]
	end
end
-- 4. nada voa: o cartão antigo não nasce em lugar nenhum
r.cards = 0
for _, d in Workspace:GetDescendants() do
	if d.Name == "ZoneInfoSign" then r.cards += 1 end
end

---------------------------------------------------------------------
-- 5. o que se mexe, com a tela em inglês
---------------------------------------------------------------------
local player = Instance.new("Folder")
_G.PlacasPlayer = player
_G.PlacasCamera = { CFrame = CFrame.new(ARCH_MIDDLE) }
local base, moves, lamps = {}, {}, {}
for _, name in ARCHES do
	for _, c in arch(name).Model3D:GetChildren() do
		if c:IsA("Model") then
			local key = name .. "." .. c.Name
			base[key] = { model = c, at = c:GetPivot() }
			moves[key] = { max = 0, offAxis = 0, drift = 0 }
		end
	end
end
for _, d in arch("ZoneArch4").Model3D:GetDescendants() do
	if d:IsA("BasePart") and string.sub(d.Name, 1, 5) == "Pisca" then
		lamps[d.Name] = { part = d, neon = d.Material == Enum.Material.Neon, off = 0, on = 0, alpha = d.Transparency, alphaKept = true }
	end
end
local function sample(seconds)
	local s0 = os.clock()
	while os.clock() - s0 < seconds do
		task.wait(0.04)
		for key, b in base do
			local rel = b.at:ToObjectSpace(b.model:GetPivot())
			local axis, angle = rel:ToAxisAngle()
			if angle > math.pi then angle = 2 * math.pi - angle end
			local m = moves[key]
			m.max, m.drift = math.max(m.max, angle), math.max(m.drift, rel.Position.Magnitude)
			if angle > 1e-3 then m.offAxis = math.max(m.offAxis, 1 - math.abs(axis.Y)) end
		end
		for _, l in lamps do
			if l.part.Material == Enum.Material.Neon then l.on += 1 else l.off += 1 end
			l.alphaKept = l.alphaKept and l.part.Transparency == l.alpha
		end
	end
end
local function report()
	local out2 = { moves = {}, lamps = {} }
	for key, m in moves do
		out2.moves[key] = { max = m.max, offAxis = m.offAxis, drift = m.drift }
		m.max, m.offAxis, m.drift = 0, 0, 0
	end
	for name, l in lamps do
		out2.lamps[name] = { on = l.on, off = l.off, neon = l.neon, alphaKept = l.alphaKept, alpha = l.alpha }
		l.on, l.off = 0, 0
	end
	return out2
end
require(Client.WorldLife).Start()
sample(9)
r.alive = report()
player:SetAttribute("LessMotion", true)
task.wait(0.3)
sample(3)
r.calm = report()

---------------------------------------------------------------------
-- 6. de noite o nome acende na cor dele; de manhã volta ao que era
---------------------------------------------------------------------
local NightLights = require(Client.NightLights)
local function letters()
	local all = {}
	for _, name in ARCHES do
		all[name] = { names = {}, others = 0 }
		for _, d in arch(name).Model3D:GetDescendants() do
			if d:IsA("BasePart") and string.sub(d.Name, 1, 4) == "Nome" then
				all[name].names[d.Name] = { neon = d.Material == Enum.Material.Neon, hex = d.Color:ToHex(), alpha = d.Transparency }
			elseif d:IsA("BasePart") and d.Material == Enum.Material.Neon then
				all[name].others += 1
			end
		end
	end
	return all
end
NightLights.Hold(false)
NightLights.Start()
r.day = letters()
NightLights.Hold(true)
r.night = letters()
NightLights.Hold(false)
r.dawn = letters()

---------------------------------------------------------------------
-- 7. a rua livre
---------------------------------------------------------------------
local params = RaycastParams.new()
params.FilterType, params.FilterDescendantsInstances = Enum.RaycastFilterType.Include, { root }
r.road = {}
for i, name in ARCHES do
	local x = arch(name).Anchor.Position.X
	local row = { rays = 0, blocked = {}, pillars = 0 }
	for _, y in { 1, 3, 6, 9 } do
		for z = -FREE, FREE do
			row.rays += 1
			local hit = Workspace:Raycast(Vector3.new(x - 9, UP + y, z), Vector3.new(18, 0, 0), params)
			if hit then table.insert(row.blocked, { y = y, z = z, part = hit.Instance.Name }) end
		end
		for _, z in { -PILLAR, PILLAR } do
			local hit = Workspace:Raycast(Vector3.new(x - 9, UP + y, z), Vector3.new(18, 0, 0), params)
			if hit and hit.Instance.Name == "Hitbox" then row.pillars += 1 end
		end
	end
	r.road[name] = row
end
root:Destroy()
folder:Destroy()
Client:Destroy()
_G.PlacasPlayer, _G.PlacasCamera = nil, nil
return HttpService:JSONEncode(out)
""".replace("ARCH_MIDDLE", f"{FAR + STEP * 3.5}, {UP + 12}, 0").replace("UP +", f"{UP} +")


def check(result):
    """Imprime cada linha e devolve quantas falharam."""
    root, names = tree()
    r, failures = result["r"], 0

    def row(ok, text):
        nonlocal failures
        failures += not ok
        print(("OK   " if ok else "FALHA ") + text)

    anchors = {i.name: i for i in walk(root) if i.name in names}
    # 1. sem o modelo
    b = r["blocks"]
    row(all(s["shown"] >= 4 and s["names"] and not s["clone"] for s in b.values()),
        "sem o modelo: blocos à vista com o nome escrito (" + ", ".join(f"{k} {s['shown']}" for k, s in b.items()) + " blocos)")
    for stage, label in (("blocks", "em blocos"), ("en", "com o modelo")):
        solid = {k: [p["name"] for p in s["solid"]] for k, s in r[stage].items()}
        row(all(v == ["Hitbox", "Hitbox"] for k, v in solid.items() if k != "SoonArch") and not solid["SoonArch"],
            f"{label}: só os dois pilares de cada arco colidem; o tapume não colide (a barreira é que fecha a rua)")
    # 2. com o modelo
    e = r["en"]
    row(all(s["clone"] and s["swapped"] and s["shown"] == 0 for s in e.values()), "com o modelo: todos trocaram e nenhum bloco ficou à vista")
    row(all(not s["names"] for s in e.values()), "com o modelo: o nome em texto (BlockOnly) saiu; quem mostra o nome são as letras 3D")
    row(all(len(s["phrases"]) == len(b[k]["phrases"]) and all(p["font"] == "PermanentMarker" and not p["inClone"] for p in s["phrases"]) for k, s in e.items()),
        f"as {sum(len(s['phrases']) for s in e.values())} frases pintadas continuam, na letra de pincel")
    row(not any(s.get("cloneTouches") for s in e.values()), "nenhuma peça dos modelos colide, toca ou entra em consulta")
    row(r["lateSeconds"] < 2, f"o modelo que chega atrasado (Cidade Neon) troca em {r['lateSeconds']:.2f} s")
    # 3. o idioma
    def spoken(survey, language):
        """As peças do idioma à vista (0) e as do outro escondidas (1)."""
        bad, seen = [], 0
        for k, s in survey.items():
            for part, alpha in s["meshes"].items():
                label = part.split("_")[0]
                want = 0
                if label.startswith(("Nome", "Pisca", "Contorno")):
                    seen += 1
                    want = 0 if label.endswith(language) else 1
                if abs(alpha - want) > 1e-3:
                    bad.append(f"{k}.{part}={alpha}")
        return bad, seen
    late = {k: s for k, s in r["server"].items() if s["clone"]}
    for survey, language, text in ((late, "Pt", "sem a tela (o servidor) vale o português"), (r["pt"], "Pt", "a tela em português mostra só o nome em português"),
                                   (e, "En", "a tela em inglês mostra só o nome em inglês")):
        bad, seen = spoken(survey, language)
        row(not bad and seen > 0, f"{text} ({seen} peças de letra em {len(survey)} entradas)" + (f": {bad[:4]}" if bad else ""))
    for language in ("pt", "en"):
        wrong = [p["key"] for s in r[language].values() for p in s["phrases"] if p["text"] != r["want"][language].get(p["key"]) or not p["text"]]
        row(not wrong, f"as frases estão em {language}" + (f": {wrong}" if wrong else ""))
    # 4. nada voa
    boards = sum(s["boards"] for stage in ("blocks", "pt", "en") for s in r[stage].values())
    row(boards == 0 and r["cards"] == 0, f"nada voa em cima das placas: {boards} BillboardGui nas entradas e {r['cards']} cartões ZoneInfoSign no lugar inteiro")
    # 5. o que se mexe
    want = {}
    for name, inst in anchors.items():
        for piece in inst.attributes["Sway"].split(","):
            label, degrees = piece.split(":")
            want[f"{name}.{label}"] = float(degrees)
    alive, calm = r["alive"]["moves"], r["calm"]["moves"]
    row(set(alive) == set(want), f"as {len(want)} peças que se mexem existem nos modelos: {', '.join(sorted(want))}")
    turned = {k: math.degrees(alive[k]["max"]) for k in want if k in alive}
    row(all(0.6 * want[k] <= turned.get(k, 0) <= want[k] + 0.05 for k in want), "balançam poucos graus: " + ", ".join(f"{k} {v:.1f}" for k, v in sorted(turned.items())))
    row(all(m["offAxis"] < 1e-3 and m["drift"] < 0.01 for m in alive.values()), "cada uma em volta do eixo dela, sem sair do lugar")
    row(all(m["max"] < 1e-3 for m in calm.values()), "com menos movimento tudo fica parado")
    lamps = {k: v for k, v in r["alive"]["lamps"].items() if v["neon"]}
    share = [v["off"] / max(1, v["on"] + v["off"]) for v in lamps.values()]
    row(len(lamps) >= 2 and all(0 < s < 0.3 for s in share), f"a letra da Cidade Neon falha e volta (apagada {100 * max(share, default=0):.0f}% do tempo)")
    row(all(v["off"] == 0 for v in r["calm"]["lamps"].values() if v["neon"]), "com menos movimento a letra fica acesa")
    row(all(v["alphaKept"] and v["alpha"] == (0 if k.split("_")[0].endswith("En") else 1) for k, v in r["alive"]["lamps"].items()),
        "a letra do outro idioma continua escondida enquanto a certa pisca")
    # 6. a noite
    def lit(stage, k):
        return {n for n, p in r[stage][k]["names"].items() if p["neon"]}
    tones = {k: i.attributes.get("NightTone") for k, i in anchors.items()}
    row(all(not lit("day", k) and lit("night", k) == set(r["night"][k]["names"]) for k, t in tones.items() if t),
        f"de noite o nome acende em {sum(1 for t in tones.values() if t)} entradas; de dia nenhuma letra delas é de neon")
    dim = [f"{k}.{n}" for k, t in tones.items() if t for n, p in r["night"][k]["names"].items()
           if any(abs(int(p["hex"][i:i + 2], 16) - t * int(r["day"][k]["names"][n]["hex"][i:i + 2], 16)) > 1.5 for i in (0, 2, 4))]
    row(not dim, "aceso na cor da própria letra, no tom de cada entrada" + (f": {dim[:4]}" if dim else ""))
    row(r["dawn"] == r["day"] and all(r["night"][k]["others"] == r["day"][k]["others"] for k in tones) and r["night"]["ZoneArch4"] == r["day"]["ZoneArch4"],
        "de manhã volta ao que era; o resto da entrada e a Cidade Neon (acesa sempre) não mudam")
    row(all(p["alpha"] == (0 if n.split("_")[0].endswith("En") else 1) for k in tones for n, p in r["night"][k]["names"].items()), "aceso só no idioma da pessoa")
    # 7. a rua
    road = r["road"]
    row(all(not s["blocked"] for s in road.values()), f"a rua e as calçadas livres: {sum(s['rays'] for s in road.values())} raios passam pelas {len(road)} entradas"
        + "".join(f"; {k}: {s['blocked'][:3]}" for k, s in road.items() if s["blocked"]))
    row(all(s["pillars"] == (0 if k == "SoonArch" else 8) for k, s in road.items()), "os raios nos pilares batem na Hitbox")
    # 8. o registro
    row(not result["logs"], "nenhum erro nem aviso no LogService" + (f": {result['logs'][:4]}" if result["logs"] else ""))
    return failures


def walk(inst):
    yield inst
    for child in inst.children:
        yield from walk(child)


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    state, results, error, logs = luau_exec.run(script)
    if state != "COMPLETE" or not results:
        print("FALHA a sessão não terminou:", state, json.dumps(error, ensure_ascii=False), json.dumps(logs, ensure_ascii=False)[:2000] if logs else "")
        return 1
    result = json.loads(results[0])
    if "--json" in sys.argv:
        print(json.dumps(result, ensure_ascii=False, indent=1))
    failures = check(result)
    print("PASS" if not failures else f"FAIL: {failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
