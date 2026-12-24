#!/usr/bin/env python3
"""
Confere os letreiros gigantes das cinco lojas grandes (builder/letreiros.py) num servidor do Roblox de verdade (Open Cloud, Luau Execution).

    python3 avenida/tools/smoke/letreiros_check.py            # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/letreiros_check.py --script   # só imprime o script Luau que seria enviado

O script enviado tira o mapa publicado da sessão (nada é gravado), põe o Shared e o Game do repositório no lugar e monta as cinco
placas como o gerador as faz (os atributos de verdade da âncora, a tábua com o texto e as pernas). Os modelos são de mentira: uma
MeshPart vazia para cada peça do models.json, com o nome e o lugar dela. As telas (WorldSigns, NightLights, WorldLife) são as DE
VERDADE, num ModuleScript, com o jogador local trocado por uma pasta falsa e a câmera por uma tabela. Confere:
  1. sem o modelo (o ID ainda é 0): a tábua continua lá, com o texto da loja, e nada colide;
  2. o modelo chega depois: troca, o texto em blocos some, sobra só a âncora, o servidor já esconde o inglês, e o bicho (e a pedra do anel)
     vira um Model com o pivô no ponto e no eixo certos;
  3. idioma: quem joga em inglês vê só as letras do inglês; em português, só as do português (e as do resto do letreiro não mudam);
  4. noite: as letras acendem no tom delas e voltam de dia; o fio de neon das do Eletro Zap fica aceso sempre;
  5. movimento: o bicho balança até os graus dele em volta do eixo, a pedra gira, as lâmpadas correm (nunca todas apagadas);
  6. menos movimento: tudo parado no lugar e todas as lâmpadas acesas;
  7. nenhum erro nem aviso no LogService.
A chave da API não aparece aqui: o proxy de rede põe o cabeçalho (veja luau_exec.py). Nunca imprima cabeçalhos.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(AVENIDA, "builder"))

import common  # noqa: E402
import game_check  # noqa: E402
import letreiros  # noqa: E402
import luau_exec  # noqa: E402
import shops  # noqa: E402

SCREENS = os.path.join(game_check.SRC, "StarterPlayer", "StarterPlayerScripts")
PLAYER = ("local player = Players.LocalPlayer", "local player = Players.LocalPlayer or _G.LetreirosPlayer")
SWAP = {
    "WorldSigns": [],
    "NightLights": [PLAYER],
    "WorldLife": [PLAYER, ("local camera = Workspace.CurrentCamera", "local camera = _G.LetreirosCamera or Workspace.CurrentCamera")],
}


def screen_source(name):
    src = game_check.read(os.path.join(SCREENS, name + ".luau"))
    for old, new in SWAP[name]:
        if src.count(old) != 1:
            raise SystemExit(f"{name}.luau: '{old}' não achado uma vez só (atualize o letreiros_check.py)")
        src = src.replace(old, new)
    return src


def lua(v):
    """Um valor do gerador (número, texto, sim/não, Vector3, lista, tabela) escrito em Luau."""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(round(float(v), 6))
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v, dict):
        return "{" + ", ".join(f"[{lua(k)}] = {lua(x)}" for k, x in v.items()) + "}"
    if isinstance(v, (list, tuple)):
        return "{" + ", ".join(lua(x) for x in v) + "}"
    if hasattr(v, "x") and hasattr(v, "z"):
        return f"Vector3.new({v.x!r}, {v.y!r}, {v.z!r})"
    raise TypeError(f"não sei escrever {v!r} em Luau")


def signs():
    """As cinco placas do gerador: a âncora, os atributos, as peças em blocos e as peças do modelo (models.json)."""
    with open(os.path.join(AVENIDA, "art", "blender", "out", "models.json"), encoding="utf-8") as f:
        stats = {row["name"]: row for row in json.load(f)}
    common.reset()
    out = []
    for shop_id in sorted(letreiros.LETREIROS):
        placa, = [c for c in shops.build_shop(shop_id).children if c.name == f"Placa{shop_id}"]
        blocks = []
        for p in placa.children:
            cf = p.props["CFrame"]
            size = p.props["Size"]
            row = dict(name=p.name, cf=[*cf.p, *cf.r], size=size, collide=p.props.get("CanCollide") is not False, alpha=p.props.get("Transparency", 0))
            for gui in p.children:
                if gui.cls == "SurfaceGui":
                    label, = [c for c in gui.children if c.cls == "TextLabel"]
                    row["gui"] = dict(attrs=gui.attributes, key=label.attributes["TextKey"], text=label.props["Text"])
            blocks.append(row)
        model = stats[letreiros.model_name(shop_id)]
        out.append(dict(shop=shop_id, attrs=placa.attributes, blocks=blocks, parts=[[n, *c] for n, c in model["part_centers"].items() if n != "Pivot"]))
    return out


def build_script():
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(game_check.modules(game_check.GAME)),
        "local SCREEN_SOURCES = " + game_check.lua_list([(name, screen_source(name)) for name in SWAP]),
        "local SIGNS = " + lua(signs()),
        """
local HttpService = game:GetService("HttpService")
local LogService = game:GetService("LogService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")
local Workspace = game:GetService("Workspace")
local out = { logs = {}, signs = {} }

local logConn = LogService.MessageOut:Connect(function(message, kind)
	if kind == Enum.MessageType.MessageError or kind == Enum.MessageType.MessageWarning then
		table.insert(out.logs, string.sub(message, 1, 300))
	end
end)

-- o mapa publicado sai da sessão (só desta: nada é gravado)
for _, c in Workspace:GetChildren() do
	if c:IsA("Folder") or c:IsA("Model") then
		c.Parent = nil
	end
end
for _, name in { "Plots", "Shops", "SmallShops", "BigHeists" } do -- as pastas que o WorldSigns espera, vazias
	local f = Instance.new("Folder")
	f.Name = name
	f.Parent = Workspace
end
for _, old in { ReplicatedStorage:FindFirstChild("Shared"), ServerScriptService:FindFirstChild("Game"), ReplicatedStorage:FindFirstChild("Models3D") } do
	old:Destroy()
end
local function makeFolder(parent, name, list)
	local folder = Instance.new("Folder")
	folder.Name = name
	for _, item in list do
		local m = Instance.new("ModuleScript")
		m.Name = item[1]
		m.Source = item[2]
		m.Parent = folder
	end
	folder.Parent = parent
	return folder
end
local Shared = makeFolder(ReplicatedStorage, "Shared", SHARED_SOURCES)
local GameFolder = makeFolder(ServerScriptService, "Game", GAME_SOURCES)
local screens = makeFolder(ReplicatedStorage, "LetreirosCheck", SCREEN_SOURCES)
local kit = Instance.new("ModuleScript") -- as placas daqui não usam o kit de telas: um de mentira basta para o WorldSigns carregar
kit.Name = "UIKit"
kit.Source = "return { Colors = {} }"
kit.Parent = screens

local models = Instance.new("Folder")
models.Name = "Models3D"
models.Parent = ReplicatedStorage

local fakePlayer = Instance.new("Folder")
fakePlayer.Name = "JogadorFalso"
local O = Vector3.new(6000, 300, 6000)
_G.LetreirosPlayer = fakePlayer
_G.LetreirosCamera = { CFrame = CFrame.new(O + Vector3.new(0, 8, 60)) }

local root = Instance.new("Folder")
root.Name = "LetreirosTest"
local anchors = {}
for i, s in SIGNS do
	local m = Instance.new("Model")
	m.Name = "Placa" .. s.shop
	for k, v in s.attrs do
		m:SetAttribute(k, v)
	end
	local from
	for _, b in s.blocks do
		if b.name == "Anchor" then
			from = CFrame.new(unpack(b.cf))
		end
	end
	local at = CFrame.new(O + Vector3.new((i - 3) * 90, 0, 0)) * from.Rotation -- lado a lado, no giro de cada uma
	for _, b in s.blocks do
		local p = Instance.new("Part")
		p.Name = b.name
		p.Size = b.size
		p.CFrame = at * from:ToObjectSpace(CFrame.new(unpack(b.cf)))
		p.Anchored = true
		p.CanCollide = b.collide
		p.Transparency = b.alpha
		if b.gui then
			local gui = Instance.new("SurfaceGui")
			for k, v in b.gui.attrs do
				gui:SetAttribute(k, v)
			end
			local label = Instance.new("TextLabel")
			label:SetAttribute("TextKey", b.gui.key)
			label.Text = b.gui.text
			label.Parent = gui
			gui.Parent = p
		end
		p.Parent = m
	end
	m.Parent = root
	anchors[i] = m
	out.signs[i] = { shop = s.shop }
end
root.Parent = Workspace

local Models = require(GameFolder.Models)
local Swaps = require(GameFolder.Swaps)
local Locale = require(Shared.Locale)

local function visible(m) -- as peças em blocos à vista
	local n = 0
	for _, p in m:GetChildren() do
		if p:IsA("BasePart") and p.Name ~= "Anchor" and p.Transparency < 1 then
			n += 1
		end
	end
	return n
end
local function solid(m)
	local n = 0
	for _, d in m:GetDescendants() do
		if d:IsA("BasePart") and d.CanCollide then
			n += 1
		end
	end
	return n
end
local function text(m)
	for _, d in m:GetDescendants() do
		if d:IsA("TextLabel") then
			return d.Text
		end
	end
	return nil
end

-- 1. sem os modelos
local okInit, errInit = pcall(Swaps.Init)
out.init = { ok = okInit, err = tostring(errInit) }
task.wait(0.2)
for i, m in anchors do
	local r = out.signs[i]
	r.fallback = { blocks = visible(m), text = text(m), swapped = m:GetAttribute("Swapped") == true, clone = m:FindFirstChild("Model3D") ~= nil, solid = solid(m) }
end

-- 2. os modelos chegam
local templates = {}
for i, s in SIGNS do
	local t = Instance.new("Model")
	t.Name = s.attrs.Model3D
	for _, p in s.parts do
		local mesh = Instance.new("MeshPart")
		mesh.Name = p[1]
		mesh.Size = Vector3.new(1, 1, 1)
		mesh.CFrame = CFrame.new(p[2], p[3], p[4])
		mesh.Anchored = true
		mesh.Parent = t
	end
	local pivot = Instance.new("Part")
	pivot.Name = "Pivot"
	pivot.Size = Vector3.new(0.2, 0.2, 0.2)
	pivot.CFrame = CFrame.new()
	pivot.Anchored = true
	pivot.Transparency = 1
	pivot.Parent = t
	Models.Prepare(t) -- a cor e o material pelo nome da peça, como no jogo
	templates[i] = t
end
for _, t in templates do
	t.Parent = models
end
task.wait(0.6)
local function v3(v) return { v.X, v.Y, v.Z } end
local function label(name) return string.match(name, "^([^_]+)_") or name end
local movers = {} -- { índice, rótulo, Model, base }
for i, m in anchors do
	local r = out.signs[i]
	local clone = m:FindFirstChild("Model3D")
	r.swap = { clone = clone ~= nil, swapped = m:GetAttribute("Swapped") == true, blocks = visible(m), text = text(m), solid = solid(m), hidden = {}, shown = {}, movers = {} }
	if not clone then
		continue
	end
	for _, d in clone:GetDescendants() do
		if d:IsA("MeshPart") then
			local lang = string.sub(label(d.Name), -2)
			if lang == "En" then
				table.insert(r.swap.hidden, d.Transparency)
			else
				table.insert(r.swap.shown, d.Transparency)
			end
		end
	end
	local ghost = (m :: any).Anchor.CFrame
	for key, point in SIGNS[i].attrs do
		local name = string.match(key, "^Pivot_(.+)$")
		if name then
			local mover = clone:FindFirstChild(name)
			local isModel = mover ~= nil and mover:IsA("Model")
			local base = if isModel then mover:GetPivot() else CFrame.new()
			local count = 0
			for _, d in clone:GetDescendants() do
				if d:IsA("MeshPart") and label(d.Name) == name and not (isModel and d:IsDescendantOf(mover)) then
					count += 1 -- peça do rótulo que ficou de fora do Model
				end
			end
			r.swap.movers[name] = {
				model = isModel, left = count, off = (base.Position - ghost * point).Magnitude,
				axis = base.UpVector:Dot(ghost:VectorToWorldSpace(SIGNS[i].attrs["Axis_" .. name])),
			}
			if isModel then
				table.insert(movers, { i = i, name = name, model = mover, base = base, turn = 0, off = 0, move = 0 })
			end
		end
	end
end

-- 3. o idioma da tela: em inglês, e depois em português (o letreiro chega de novo)
local language = "en"
Locale.Language = function()
	return language
end
local WorldSigns = require(screens.WorldSigns)
task.spawn(WorldSigns.Start)
local function readLanguages(into)
	task.wait(0.3)
	for i, m in anchors do
		local t = { Pt = {}, En = {}, rest = 0 }
		for _, d in m:GetDescendants() do
			if d:IsA("MeshPart") then
				local lang = string.sub(label(d.Name), -2)
				if t[lang] then
					table.insert(t[lang], d.Transparency)
				elseif d.Transparency ~= 0 then
					t.rest += 1
				end
			end
		end
		out.signs[i][into] = t
	end
end
readLanguages("english")
language = "pt"
root.Parent = nil
task.wait(0.1)
root.Parent = Workspace
readLanguages("portuguese")

-- 4. a noite
local NightLights = require(screens.NightLights)
NightLights.Hold(false)
NightLights.Start()
local function rgb(c) return { math.round(c.R * 255), math.round(c.G * 255), math.round(c.B * 255) } end
local function readLetters(into)
	task.wait(0.1)
	for i, m in anchors do
		local list = {}
		for _, d in m:GetDescendants() do
			if d:IsA("MeshPart") and string.sub(d.Name, 1, 4) == "Nome" then
				list[d.Name] = { neon = d.Material == Enum.Material.Neon, color = rgb(d.Color), alpha = d.Transparency }
			end
		end
		out.signs[i][into] = list
	end
end
readLetters("day")
NightLights.Hold(true)
readLetters("night")
NightLights.Hold(false)
readLetters("dawn")

-- 5. o movimento
local WorldLife = require(screens.WorldLife)
WorldLife.Start()
local function turn(base, now)
	local rel = base:ToObjectSpace(now)
	local axis, angle = rel:ToAxisAngle()
	if angle > math.pi then
		angle = 2 * math.pi - angle
	end
	return angle, math.sqrt(axis.X * axis.X + axis.Z * axis.Z), rel.Position.Magnitude
end
local lamps = {}
for i, m in anchors do
	local set = {}
	for _, name in string.split(SIGNS[i].attrs.Blink, ",") do
		set[name] = true
	end
	lamps[i] = { all = {}, on = {}, off = {}, dark = 0 }
	for _, d in m:GetDescendants() do
		if d:IsA("MeshPart") and set[label(d.Name)] and string.match(d.Name, "_Neon$") then
			table.insert(lamps[i].all, d)
		end
	end
end
local t0 = os.clock()
while os.clock() - t0 < 5 do
	task.wait()
	for _, c in movers do
		local a, off, move = turn(c.base, c.model:GetPivot())
		c.turn = math.max(c.turn, a)
		if a > 0.01 then
			c.off = math.max(c.off, off)
		end
		c.move = math.max(c.move, move)
	end
	for _, l in lamps do
		local lit = 0
		for k, p in l.all do
			if p.Material == Enum.Material.Neon then
				lit += 1
				l.on[k] = true
			else
				l.off[k] = true
			end
		end
		if lit == 0 then
			l.dark += 1
		end
	end
end
local function count(t) local n = 0; for _ in t do n += 1 end; return n end
for i in anchors do
	out.signs[i].move = {}
	out.signs[i].lamps = { count = #lamps[i].all, on = count(lamps[i].on), off = count(lamps[i].off), dark = lamps[i].dark }
end
for _, c in movers do
	out.signs[c.i].move[c.name] = { turn = c.turn, off = c.off, move = c.move }
end

-- 6. menos movimento
fakePlayer:SetAttribute("LessMotion", true)
task.wait(0.4)
for i in anchors do
	out.signs[i].calm = { turn = 0, unlit = 0 }
end
t0 = os.clock()
while os.clock() - t0 < 1.5 do
	task.wait()
	for _, c in movers do
		local a, _, move = turn(c.base, c.model:GetPivot())
		out.signs[c.i].calm.turn = math.max(out.signs[c.i].calm.turn, a, move)
	end
	for i, l in lamps do
		for _, p in l.all do
			if p.Material ~= Enum.Material.Neon then
				out.signs[i].calm.unlit += 1
			end
		end
	end
end

task.wait(0.2)
logConn:Disconnect()
root:Destroy()
return HttpService:JSONEncode(out)
""",
    ])


def check(out):
    failures = 0

    def row(ok, text):
        nonlocal failures
        if not ok:
            failures += 1
        print(("OK   " if ok else "FALHA ") + text)

    def all_near(values, want):
        return len(values) > 0 and all(abs(v - want) < 1e-3 for v in values)

    row(out["init"]["ok"], "Swaps.Init sem erro" + ("" if out["init"]["ok"] else f": {out['init']['err']}"))
    names = {s["shop"]: s for s in signs()}
    for s in out["signs"]:
        shop = s["shop"]
        spec = letreiros.LETREIROS[shop]
        want = next(b["gui"]["text"] for b in names[shop]["blocks"] if "gui" in b)
        f = s["fallback"]
        row(f["blocks"] >= 1 and f["text"] == want and not f["swapped"] and not f["clone"] and f["solid"] == 0,
            f"{shop}: sem o modelo fica a tábua com o texto \"{f.get('text')}\" ({f['blocks']} peças à vista, nenhuma colide)")
        w = s["swap"]
        row(w["clone"] and w["swapped"] and w["blocks"] == 0 and w.get("text") is None and w["solid"] == 0,
            f"{shop}: o modelo chega depois e troca; a tábua e o texto em blocos somem ({w['blocks']} à vista), nada colide")
        row(all_near(w["hidden"], 1) and all_near(w["shown"], 0), f"{shop}: o servidor já esconde o inglês ({len(w['hidden'])} peças) e mostra o resto ({len(w['shown'])})")
        for label, m in sorted(w["movers"].items()):
            row(m["model"] and m["left"] == 0 and m["off"] < 0.01 and m["axis"] > 0.9999, f"{shop}: {label} vira um Model com o pivô no ponto (a {m['off']:.4f}) e no eixo ({m['axis']:.4f})")
        row(set(w["movers"]) == set(spec["parts"]), f"{shop}: as peças que se mexem são {', '.join(sorted(spec['parts']))}")
        for key, own, other in (("english", "En", "Pt"), ("portuguese", "Pt", "En")):
            g = s[key]
            row(all_near(g[own], 0) and all_near(g[other], 1) and g["rest"] == 0, f"{shop}: quem joga em {'inglês' if own == 'En' else 'português'} vê só as letras {own}")
        day, night, dawn = s["day"], s["night"], s["dawn"]
        if "tone" in spec:
            tone = spec["tone"]
            ok = all(not d["neon"] for d in day.values()) and all(n["neon"] and all(abs(c - d * tone) <= 1.5 for c, d in zip(n["color"], day[k]["color"])) for k, n in night.items())
            row(ok and dawn == day, f"{shop}: as letras acendem à noite ({len(night)} peças, no tom {tone:g}) e apagam de dia")
        else:
            row({p["neon"] for p in day.values()} == {True, False} and dawn == day == night, f"{shop}: o fio de neon das letras fica aceso de dia e de noite")
        limits = {}
        for key in ("sway", "spin"):
            if key in spec:
                label, number = spec[key].split(":")
                limits[label] = (key, float(number))
        for label, m in sorted(s["move"].items()):
            key, number = limits[label]
            deg = math.degrees(m["turn"])
            if key == "sway":
                ok, what = 0.4 * number < deg <= number + 0.05, f"balança até {deg:.2f} graus (Sway {number:g})"
            else:
                ok, what = 0.6 * number * 6 * 5 < deg < 1.5 * number * 6 * 5, f"gira {deg:.0f} graus em 5 s ({number:g} voltas por minuto)"
            row(ok and m["off"] < 1e-2 and m["move"] < 0.01, f"{shop}: {label} {what} em volta do eixo, sem sair do lugar ({m['move']:.4f})")
        la = s["lamps"]
        row(la["count"] >= 3 and la["on"] == la["off"] == la["count"] and la["dark"] == 0, f"{shop}: as {la['count']} lâmpadas correm: todas acendem e apagam, e nunca apagam juntas ({la['dark']})")
        c = s["calm"]
        row(c["turn"] < 1e-3 and c["unlit"] == 0, f"{shop}: com menos movimento, tudo parado ({math.degrees(c['turn']):.3f} graus) e todas as lâmpadas acesas")
    row(not out["logs"], "nenhum erro nem aviso no LogService" + ("" if not out["logs"] else ": " + " | ".join(out["logs"][:3])))
    return failures


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return
    state, results, error, _logs = luau_exec.run(script, timeout="120s", wait=180)
    if state != "COMPLETE":
        print(f"FALHA tarefa {state}: {error}")
        sys.exit(1)
    failures = check(json.loads(results[0]))
    print(f"\n{failures} falha(s)")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
