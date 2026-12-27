#!/usr/bin/env python3
"""
Confere o Natal num servidor do Roblox de verdade (Open Cloud, Luau Execution).

    python3 avenida/tools/smoke/natal_check.py            # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/natal_check.py --script   # só imprime o script Luau que seria enviado

O molde do museum_check: os módulos de verdade de avenida/src no lugar dos do lugar publicado e a praça montada pelo gerador de agora. O
servidor liga cinco vezes na mesma sessão, cada uma com os módulos, o mapa e os modelos novos em folha: fora do período; com o evento
(Test = true, só aqui); com o evento e sem o modelo da árvore; com a árvore e sem o Ladrão Noel; e na virada da data fim. Os modelos que
ainda não foram enviados são de mentira (peças simples com os nomes do Blender); os da cerca, da árvore florida, do chafariz, da estátua
e da fachada são os enviados. O jogador é falso (tabela com UserId e um corpo) e o Data é um gravador: nenhum DataStore é tocado. Não
exercitado aqui: segurar o E num prompt de verdade, as telas e a volta que avisa a virada do dia (o natal_spec confere a conta dela).
"""
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import museum_check  # noqa: E402

WANTED = ("Models", "Natal", "Swaps", "TerrainBuilder")
ALWAYS = ("Registry", "Remotes", "Data", "RateLimit", "Economy", "Ranking")
REGIONS = ("bairro", "nobre", "financeiro", "praia", "deserto", "neon", "vulcao")
SNOWY = ("bairro", "nobre", "financeiro")
ROOFS = {"Shops": ("Shell", ("Pastelaria", "Joalheria", "Quiosque")), "SmallShops": ("Hall", ("Padaria", "Relojoaria", "Sorveteria"))}


def game_sources():
    texts = dict(game_check.modules(game_check.GAME))
    seen, pending = set(), list(WANTED) + list(ALWAYS)
    while pending:
        name = pending.pop()
        if name not in seen:
            seen.add(name)
            pending.extend(game_check.game_requires(texts[name]))
    return [(n, t) for n, t in sorted(texts.items()) if n in seen]


def map_trees():
    """Os pedaços do mapa que o Natal muda, tirados do mapa inteiro do gerador (build_world): [Inst] para o Workspace."""
    sys.path.insert(0, os.path.join(game_check.AVENIDA, "builder"))
    import build
    import common
    import world
    from rbxlx import Content, Inst

    common.reset()
    tops = {t.name: t for t in world.build_world(build.read_asset_ids())}

    def walk(inst):
        yield inst
        for child in inst.children:
            yield from walk(child)

    def named(inst, name):
        return next(c for c in inst.children if c.name == name)

    def folder(name, children, cls="Model"):
        out = Inst(cls, name)
        for c in children:
            out.add(c)
        return out

    full = tops["Map"]
    plaza = named(full, "PlazaDecor")
    checker = [next(p for p in named(full, "Checker").children if p.name.split("_")[1] == region) for region in REGIONS]
    greens = []
    for model in ("CercaViva", "ArvoreFlorida", "Arbusto1", "Flores"):
        greens.append(next(m for m in walk(full) if m.attributes.get("Model3D") == model and any(k.startswith("Color_") for k in m.attributes)))
    trees = [folder("Map", [folder("PlazaDecor", [named(plaza, "PlazaFountain"), named(plaza, "MascotStatue")]),
                            folder("Checker", checker, "Folder"), folder("Greens", greens)])]
    for group, (hall, ids) in ROOFS.items():
        shops = []
        for sid in ids:
            old = named(named(tops[group], sid), hall)
            # da casca, só o telhado e a Anchor (a Pastelaria vai com o atributo do modelo da fachada)
            new = folder(hall, [c for c in old.children if c.name in ("Roof", "Anchor")])
            if sid == "Pastelaria":
                new.attributes.update(old.attributes)
            shops.append(folder(sid, [new]))
        trees.append(folder(group, shops, "Folder"))
    for tree in trees:
        for inst in walk(tree):  # o lua_inst não conhece o Content (a imagem do xadrez): vai como texto
            inst.props.update({k: v.url for k, v in inst.props.items() if isinstance(v, Content)})
    return trees


def build_script():
    order = [s for s in game_check.systems() if s in WANTED]
    if set(order) != set(WANTED):
        raise SystemExit("o Main.server.luau não liga todos os sistemas do Natal")
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(game_sources()),
        "local SYSTEMS = { " + ", ".join(json.dumps(s) for s in order) + " }",
        "local TREES = { " + ", ".join(game_check.lua_inst(t) for t in map_trees()) + " }",
        game_check.default_data(),
        museum_check.HEAD, museum_check.build_node_source(), BODY,
    ])


BODY = r"""
for _, name in { "Map", "Shops", "SmallShops", "Plots" } do
	local old = Workspace:FindFirstChild(name)
	if old then old:Destroy() end
end
local REAL = { "CercaViva", "ArvoreFlorida", "Flores", "Chafariz", "EstatuaMascote", "FachadaPastelaria" } -- os enviados
local NEW = { "ArvoreNatal", "LadraoNoel", "VaralNatal", "BengalaDoce", "BonecoNeve" } -- os de mentira

-- um modelo de mentira: { nome da peça, posição, tamanho }, com a Pivot na origem
local SHAPES = {
	ArvoreNatal = { { "Base_8C94A0", Vector3.new(0, 0.5, 0), Vector3.new(21, 1, 21) }, { "Folhas_2E7D43", Vector3.new(0, 20, 0), Vector3.new(20, 30, 20) } },
	LadraoNoel = { { "Casaco_C8283C", Vector3.new(0, 2.4, 0), Vector3.new(2, 4.8, 2) }, { "Presente_2EA34F", Vector3.new(0, 2.5, -1.4), Vector3.one } },
	VaralNatal = { { "Luz1_FFD34D_Neon", Vector3.new(30, 8, 0), Vector3.one } },
	BengalaDoce = { { "Haste_FFFFFF", Vector3.new(0, 3, 0), Vector3.new(0.6, 6, 0.6) }, { "Gancho_E02B3A", Vector3.new(-1.2, 6, 0), Vector3.new(2, 0.6, 0.6) } },
	BonecoNeve = { { "Neve_FFFFFF", Vector3.new(0, 2.5, 0), Vector3.new(3, 5, 3) }, { "Nariz_F07F2E", Vector3.new(0, 4.5, -1.6), Vector3.one * 0.4 } },
	Arbusto1 = { { "FolhaClara_6CC45A", Vector3.new(0, 1.5, 0), Vector3.one }, { "Folha_40A048", Vector3.new(0, 1, 0), Vector3.one }, { "FolhaEscura_2A7038", Vector3.new(0, 0.5, 0), Vector3.one } },
}
local function sham(name)
	local model = Instance.new("Model")
	model.Name = name
	for _, row in SHAPES[name] do
		local p = Instance.new("Part")
		p.Name, p.Size, p.Position, p.Anchored, p.Parent = row[1], row[3], row[2], true, model
	end
	local pivot = Instance.new("Part")
	pivot.Name, pivot.Size, pivot.Position, pivot.Transparency, pivot.Parent = "Pivot", Vector3.one * 0.1, Vector3.zero, 1, model
	return model
end

local function hex(color) return string.upper(color:ToHex()) end
-- tudo o que o Natal poderia mudar no mapa, em texto: antes e depois do Init fora do período tem de ser igual
local function fingerprint()
	local rows = {}
	for _, top in { "Map", "Shops", "SmallShops" } do
		for _, d in Workspace[top]:GetDescendants() do
			local row = { d:GetFullName(), d.ClassName }
			local attrs = {}
			for k, v in d:GetAttributes() do table.insert(attrs, k .. "=" .. tostring(v)) end
			table.sort(attrs)
			table.insert(row, table.concat(attrs, ","))
			if d:IsA("BasePart") then table.insert(row, hex(d.Color) .. tostring(d.CFrame) .. tostring(d.Size) .. d.Transparency .. tostring(d.CanCollide)) end
			if d:IsA("Texture") then table.insert(row, d.Texture) end
			table.insert(rows, table.concat(row, "|"))
		end
	end
	for k, v in Workspace:GetAttributes() do table.insert(rows, k .. "=" .. tostring(v)) end
	table.sort(rows)
	return table.concat(rows, "\n")
end

local loaded = nil -- os modelos enviados, baixados uma vez só (antes da pintura)
local world: any = nil

-- liga um servidor novo: módulos, mapa e modelos novos em folha. opts: Test, Until, missing = { modelo que ainda não chegou }, cut = a data acaba entre o Models e o Natal
local function boot(opts)
	for _, inst in { Workspace:FindFirstChild("Map"), Workspace:FindFirstChild("Shops"), Workspace:FindFirstChild("SmallShops"),
		ReplicatedStorage:FindFirstChild("Shared"), ServerScriptService:FindFirstChild("Game"), ReplicatedStorage:FindFirstChild("Models3D") } do
		inst:Destroy()
	end
	Workspace:SetAttribute("Natal", nil)
	Shared = makeFolder(ReplicatedStorage, "Shared", SHARED_SOURCES)
	GameFolder = makeFolder(ServerScriptService, "Game", GAME_SOURCES)
	for _, tree in TREES do buildNode(tree, Workspace) end
	local Config = require(Shared.Config)
	Config.Natal.Test = opts.Test
	if opts.Until then Config.Natal.From, Config.Natal.Until = 0, opts.Until end
	Config.Models = table.clone(Config.Models)
	local ids = {}
	for _, name in REAL do ids[name] = Config.Models[name] end
	for name in table.clone(Config.Models) do Config.Models[name] = nil end
	local models = Instance.new("Folder")
	models.Name, models.Parent = "Models3D", ReplicatedStorage
	if loaded then
		for _, model in loaded:GetChildren() do model:Clone().Parent = models end
	end
	for name, id in ids do Config.Models[name] = id end -- o Models os baixa (a 1ª vez) ou só os pinta
	for _, name in NEW do
		Config.Models[name] = 0
		if not table.find(opts.missing or {}, name) then sham(name).Parent = models end
	end
	local w: any = { Config = Config, Models3D = models, Registry = require(GameFolder.Registry), sent = {}, told = {}, saves = 0, pushes = 0, earned = 0, logs = {}, ok = true }
	local quiet = { FireClient = function() end, FireAllClients = function() end }
	local Registry = w.Registry
	Registry.Remotes = { Effect = quiet, State = quiet, Buy = {}, NotifyAll = function() end,
		Event = { FireClient = function(_, _, kind, data) table.insert(w.sent, { kind = kind, data = data }) end, FireAllClients = function() end },
		NotifyPlayer = function(_, key) table.insert(w.told, key) end }
	Registry.Data = { Get = function(p) return p.profile end, Save = function(p)
		w.saves += 1
		w.savedDay, w.savedWallet = p.profile.Data.Natal.Day, p.profile.Data.Wallet
	end } -- nunca o Data de verdade
	Registry.RateLimit = require(GameFolder.RateLimit)
	Registry.Analytics = { Log = function(_, name, value) table.insert(w.logs, name .. "=" .. tostring(value)) end }
	Registry.Economy = require(GameFolder.Economy) -- só o Snapshot: o Init dele não roda aqui
	w.Snapshot = Registry.Economy.Snapshot
	Registry.Economy.Push = function() w.pushes += 1 end
	Registry.Ranking = { Earned = function(_, amount) w.earned += amount end }
	for _, name in SYSTEMS do
		if name == "TerrainBuilder" and not opts.terrain then continue end
		if name == "Natal" then
			if not loaded then
				-- guarda os baixados como vieram, para os outros servidores
				loaded = Instance.new("Folder")
				for _, real in REAL do
					local model = models:FindFirstChild(real)
					if model then model:Clone().Parent = loaded end
				end
			end
			w.before = fingerprint()
		end
		local ok, err = pcall(function()
			Registry[name] = require(GameFolder[name])
			Registry[name].Init()
		end)
		w.ok = w.ok and ok
		table.insert(out.inits, { name = name, ok = ok, err = if ok then false else tostring(err) })
		if name == "Natal" then w.after = fingerprint() end
		if name == "Models" and opts.cut then Config.Natal.Until = 1 end
	end
	w.Natal, w.Map = Registry.Natal, Workspace.Map
	w.Rules = require(Shared.NatalRules)
	world = w
	return w
end

local bodies = 0
local function fake(w, at)
	bodies += 1
	local character = Instance.new("Model")
	local root = Instance.new("Part")
	root.Name, root.Anchored, root.CanCollide, root.CanQuery, root.Position, root.Parent = "HumanoidRootPart", true, false, false, at, character
	Instance.new("Humanoid").Parent = character
	character.Parent = Workspace
	local data = defaultData()
	data.Tutorial, data.Wallet, data.Farm = w.Config.Tutorial.Steps + 1, 100, 1
	return { UserId = 900 + bodies, Name = "P" .. bodies, Parent = Players, Character = character, profile = { Data = data, CanSave = true, Final = false } }
end
local function claim(w, p)
	local ok, why = w.Natal.Claim(p)
	return tostring(ok) .. ":" .. tostring(why)
end
local function counts(root)
	local n = { visible = 0, hit = 0, jets = 0, lights = 0 }
	for _, d in root:GetDescendants() do
		local inModel = false
		local up = d
		while up and up ~= root do
			inModel = inModel or up.Name == "Model3D"
			up = up.Parent
		end
		if d:IsA("BasePart") then
			if d.Name == "Hitbox" then n.hit += 1 end
			if not inModel and d.Transparency < 1 then n.visible += 1 end
		elseif d:IsA("Attachment") and d.Name == "Jato" then n.jets += 1
		elseif d:IsA("Light") and not inModel then n.lights += 1 end
	end
	return n
end
local function prompts()
	local list = {}
	for _, d in Workspace.Map:GetDescendants() do
		if d:IsA("ProximityPrompt") then
			local at = d.Parent.WorldPosition
			table.insert(list, { holder = d.Parent.Name, anchor = d.Parent.Parent.Parent.Name, name = d.Name, x = at.X, y = at.Y, z = at.Z, forWho = d:GetAttribute("For"), plot = d:GetAttribute("PlotIndex"),
				action = d:GetAttribute("ActionKey"), object = d:GetAttribute("ObjectKey"), hold = d.HoldDuration, reach = d.MaxActivationDistance, sight = d.RequiresLineOfSight, enabled = d.Enabled })
		end
	end
	return list
end
-- a cor de cada rótulo das peças do modelo no lugar
local function painted(anchor)
	local clone = anchor and anchor:FindFirstChild("Model3D")
	if not clone then return nil end
	local colors = {}
	for _, d in clone:GetDescendants() do
		local label, born = string.match(d.Name, "^(.-)_(%x%x%x%x%x%x)")
		if label and d:IsA("BasePart") then colors[label] = { now = hex(d.Color), born = born } end
	end
	return colors
end
local function green(name)
	for _, m in Workspace.Map.Greens:GetChildren() do
		if m:GetAttribute("Model3D") == name then return m end
	end
	return nil
end
local function anchorColors(m)
	local list = {}
	for k, v in m:GetAttributes() do
		if string.sub(k, 1, 6) == "Color_" then list[string.sub(k, 7)] = hex(v) end
	end
	return list
end
local function roofs()
	local list = {}
	for _, d in Workspace:GetDescendants() do
		if d.Name == "Roof" and d:IsA("BasePart") then list[d.Parent.Parent.Name] = { color = hex(d.Color), solid = d.CanCollide, clear = d.Transparency, material = d.Material.Name } end
	end
	return list
end
local function ground()
	local list = {}
	for _, p in Workspace.Map.Checker:GetChildren() do
		list[string.split(p.Name, "_")[2]] = { color = hex(p.Color), image = p.Xadrez.Texture }
	end
	return list
end

-- 1) fora do período: nada muda
local w = boot({ Until = 1 })
r.off = { ok = w.ok, same = w.before == w.after, size = #w.before, attribute = Workspace:GetAttribute("Natal") == nil, folder = w.Map:FindFirstChild("Natal") == nil, prompts = #prompts() }
do
	local p = fake(w, Vector3.new(0, 3, 14))
	local snap = w.Snapshot(p)
	local keys = 0
	for _ in snap do keys += 1 end
	r.off.snapshot, r.off.snapKeys = snap.Natal == nil and snap.Wallet == 100, keys
	r.off.claim, r.off.wallet, r.off.sent = claim(w, p), p.profile.Data.Wallet, #w.sent + #w.told + w.saves
	r.off.hedge, r.off.hedgeAnchor = painted(green("CercaViva")), anchorColors(green("CercaViva"))
	r.off.facade = painted(Workspace.Shops.Pastelaria.Shell)
	r.off.roofs, r.off.ground = roofs(), ground()
	local fountain = w.Map.PlazaDecor.PlazaFountain
	r.off.fountain = fountain:GetAttribute("Model3D") == "Chafariz" and fountain:FindFirstChild("Model3D") ~= nil and fountain:GetAttribute("Fountain") ~= nil
	r.off.jets = counts(fountain).jets
end

-- 2) com o evento e todos os modelos
w = boot({ Test = true, Until = 1, terrain = true, missing = { "Arbusto1" } })
local C = w.Config.Natal
local on: any = { ok = w.ok, attribute = Workspace:GetAttribute("Natal") == true, prompts = prompts() }
r.on = on
do
	local fountain = w.Map.PlazaDecor.PlazaFountain
	on.tree = { model = fountain:GetAttribute("Model3D"), fountain = fountain:GetAttribute("Fountain") == nil, alpha = 0, swapped = fountain:FindFirstChild("Model3D") ~= nil and fountain.Model3D:FindFirstChild("Folhas_2E7D43", true) ~= nil,
		counts = counts(fountain), statue = w.Map.PlazaDecor:FindFirstChild("MascotStatue") == nil }
	for k in fountain:GetAttributes() do if string.sub(k, 1, 6) == "Alpha_" then on.tree.alpha += 1 end end
	-- a base: quem anda por cima pisa a 1,3; nada do chafariz por dentro da árvore aparece; do disco de nascer dá para chegar no Noel
	local ray = RaycastParams.new()
	ray.FilterType, ray.FilterDescendantsInstances = Enum.RaycastFilterType.Include, { w.Map }
	local floor = Workspace:Raycast(Vector3.new(0, 6, 5), Vector3.new(0, -10, 0), ray)
	on.floor = floor and floor.Position.Y
	local way = Workspace:Raycast(Vector3.new(0, 3, 30), Vector3.new(0, 0, -29), ray)
	on.way = way and { part = way.Instance.Name, owner = way.Instance.Parent.Name, z = way.Position.Z }
	local scene = { lights = {}, canes = {}, snowmen = {}, loose = 0, total = 0, swapped = 0, lamps = 0 }
	for _, d in w.Map.Natal:GetDescendants() do
		if d:IsA("PointLight") and d:GetAttribute("NightLight") == true and not d.Enabled and not d.Shadows then scene.lamps += 1 end
	end
	for _, m in w.Map.Natal:GetChildren() do
		scene.total += if m:IsA("Model") then 1 else 0
		local clone = m:FindFirstChild("Model3D")
		if clone then
			scene.swapped += 1
			for _, d in clone:GetDescendants() do
				if d:IsA("BasePart") then
					if d.CanCollide or d.CanTouch or d.CanQuery or not d.Anchored then scene.loose += 1 end
					local at = { x = d.Position.X, y = d.Position.Y, z = d.Position.Z }
					if m.Name == "VaralNatal" then table.insert(scene.lights, math.round(math.deg(math.atan2(at.z, at.x)) % 360)) end
					if d.Name == "Gancho_E02B3A" then table.insert(scene.canes, { x = at.x, z = at.z, ax = m.Anchor.Position.X, az = m.Anchor.Position.Z }) end
					if d.Name == "Nariz_F07F2E" then table.insert(scene.snowmen, { x = at.x, z = at.z }) end
					if d.Name == "Presente_2EA34F" then scene.gift = at end
				end
			end
		end
	end
	table.sort(scene.lights)
	local hit = w.Map.Natal.LadraoNoel:FindFirstChild("Hitbox")
	scene.hit = hit and { x = hit.Position.X, y = hit.Position.Y, z = hit.Position.Z, clear = hit.Transparency, solid = hit.CanCollide, touch = hit.CanTouch, tall = hit.Size.X, wide = hit.Size.Y, up = math.abs(hit.CFrame.RightVector.Y) }
	on.scene = scene
	-- a neve
	on.hedge, on.hedgeAnchor = painted(green("CercaViva")), anchorColors(green("CercaViva"))
	on.blossom, on.flowers, on.facade = painted(green("ArvoreFlorida")), painted(green("Flores")), painted(Workspace.Shops.Pastelaria.Shell)
	on.roofs, on.ground = roofs(), ground()
	local terrain = Workspace.Terrain
	on.terrain = { Grass = hex(terrain:GetMaterialColor(Enum.Material.Grass)), LeafyGrass = hex(terrain:GetMaterialColor(Enum.Material.LeafyGrass)), Sand = hex(terrain:GetMaterialColor(Enum.Material.Sand)) }
	-- o arbusto que chega depois: como o Models faz (põe na pasta e pinta), e o Swaps troca no quadro seguinte
	local bush = green("Arbusto1")
	on.bushBefore = bush:FindFirstChild("Model3D") == nil
	local late = sham("Arbusto1")
	late.Parent = w.Models3D
	w.Registry.Models.Prepare(late)
	task.wait(0.3)
	on.bush, on.bushAnchor = painted(bush), anchorColors(bush)
end
do -- o presente
	local p = fake(w, Vector3.new(0, 3, 14))
	local before = w.Snapshot(p).Natal
	on.stateBefore = before
	on.first = claim(w, p)
	local data = p.profile.Data
	task.wait()
	on.paid = { wallet = data.Wallet, smoke = data.Escape.Smoke, banana = data.Escape.Banana, sent = w.sent[1], saves = w.saves, savedWallet = w.savedWallet, savedDay = w.savedDay, day = w.Rules.Day(C, os.time()), earned = w.earned, pushes = w.pushes, logs = table.clone(w.logs) }
	on.stateAfter = w.Snapshot(p).Natal
	on.now = os.time()
	on.second, on.secondWallet, on.secondTold = claim(w, p), data.Wallet, w.told[#w.told]
	on.third = claim(w, p) -- a taxa: 2 por segundo
	-- dois pedidos no mesmo instante, em duas threads
	local twin = fake(w, Vector3.new(0, 3, 14))
	local paid = 0
	for _ = 1, 2 do
		task.spawn(function() if w.Natal.Claim(twin) then paid += 1 end end)
	end
	on.twin = { paid = paid, wallet = twin.profile.Data.Wallet, count = twin.profile.Data.Natal.Count }
	-- quem não recebe
	local sent = #w.sent
	local function refused(change, at)
		local q = fake(w, at or Vector3.new(0, 3, 14))
		change(q)
		local answer = claim(w, q)
		return answer .. ":" .. (if q.profile then q.profile.Data.Wallet else 100)
	end
	on.refused = {
		unloaded = refused(function(q) q.profile = nil end),
		readonly = refused(function(q) q.profile.CanSave = false end),
		leaving = refused(function(q) q.profile.Final = true end),
		far = refused(function() end, Vector3.new(0, 3, 26)),
		dead = refused(function(q) q.Character.Humanoid.Health = 0 end),
		knocked = refused(function(q) q.Character:SetAttribute("Knocked", true) end),
		nobody = refused(function(q) q.Character = nil end),
		tutorial = refused(function(q) q.profile.Data.Tutorial = 3 end),
	}
	on.refusedSent = #w.sent - sent
	-- a data fim passa com o servidor ligado: o presente para e o cenário fica
	C.Test = nil
	local q = fake(w, Vector3.new(0, 3, 14))
	on.over = { claim = claim(w, q), wallet = q.profile.Data.Wallet, told = w.told[#w.told], state = w.Snapshot(q).Natal == nil, prompts = #prompts(), folder = w.Map:FindFirstChild("Natal") ~= nil }
end

-- 3) com o evento e sem o modelo da árvore: o chafariz inteiro, com o prompt no mesmo ponto
w = boot({ Test = true, missing = { "ArvoreNatal" } })
do
	local bare: any = { ok = w.ok, prompts = prompts(), names = {} }
	r.bare = bare
	local fountain, statue = w.Map.PlazaDecor.PlazaFountain, w.Map.PlazaDecor:FindFirstChild("MascotStatue")
	local function look()
		return { model = fountain:GetAttribute("Model3D"), fountain = fountain:GetAttribute("Fountain") ~= nil, water = fountain:GetAttribute("Alpha_Agua"), jets = counts(fountain).jets, hit = counts(fountain).hit,
			statue = statue ~= nil and statue.Parent ~= nil and statue:FindFirstChild("Model3D") ~= nil, tree = fountain:FindFirstChild("Folhas_2E7D43", true) ~= nil }
	end
	bare.look = look()
	for _, m in w.Map.Natal:GetChildren() do bare.names[m.Name] = (bare.names[m.Name] or 0) + 1 end -- sem a árvore, sem as luzes dela
	local p = fake(w, Vector3.new(0, 3, 14))
	bare.claim = claim(w, p)
	-- a árvore chega depois: nada muda até o servidor fechar
	local late = sham("ArvoreNatal")
	late.Parent = w.Models3D
	w.Registry.Models.Prepare(late)
	task.wait(0.3)
	bare.later = look()
end

-- 4) a árvore veio e o Ladrão Noel não: o prompt com o nome do presente, sem colisão no ar; ele chega e fica com a colisão
w = boot({ Test = true, missing = { "LadraoNoel" } })
do
	local alone: any = { ok = w.ok, prompts = prompts() }
	r.alone = alone
	local giver = w.Map.Natal.LadraoNoel
	alone.hit = giver:FindFirstChild("Hitbox") ~= nil
	alone.claim = claim(w, fake(w, Vector3.new(0, 3, 14)))
	local late = sham("LadraoNoel")
	late.Parent = w.Models3D
	w.Registry.Models.Prepare(late)
	task.wait(0.3)
	alone.later = giver:FindFirstChild("Model3D") ~= nil and giver:FindFirstChild("Hitbox") ~= nil
end

-- 5) o servidor liga no último instante: a data acaba entre a pintura dos modelos e o cenário. A decisão é uma só: os dois com neve
w = boot({ Until = os.time() + 3600, cut = true })
do
	local p = fake(w, Vector3.new(0, 3, 14))
	r.edge = { ok = w.ok, on = Workspace:GetAttribute("Natal") == true, state = w.Snapshot(p).Natal == nil, claim = claim(w, p), hedge = painted(green("CercaViva")) }
end
return HttpService:JSONEncode(out)
"""


def snow(name, label, color):
    """A mistura do NatalRules.SnowColor, refeita aqui a partir da lista SNOW do arquivo (a mesma leitura do test_natal.py)."""
    sys.path.insert(0, os.path.join(game_check.AVENIDA, "tests"))
    import test_natal

    much = test_natal._snow().get(name, {}).get(label, 0)
    if isinstance(much, dict):
        much = much.get(color, 0)
    rgb = [int(color[i:i + 2], 16) for i in (0, 2, 4)]
    return "".join(f"{int(v + (w - v) * much + 0.5):02X}" for v, w in zip(rgb, (0xF2, 0xF7, 0xFF)))


def hex_of(color):
    """A cor de um atributo do gerador: (r, g, b) de 0 a 255, ou um Color de 0 a 1."""
    rgb = color if isinstance(color, (tuple, list)) else [round(c * 255) for c in (color.r, color.g, color.b)]
    return "".join(f"{int(c):02X}" for c in rgb)


def off_axis(x, z):
    """A distância de um ponto ao eixo do caminho das bases mais perto (90, 120 ... 270 graus)."""
    return min(abs(x * math.sin(math.radians(a)) - z * math.cos(math.radians(a))) for a in range(90, 271, 30)
               if x * math.cos(math.radians(a)) + z * math.sin(math.radians(a)) > 0)


def check(result):
    lines, bad = [], 0

    def row(ok, text):
        nonlocal bad
        bad += not ok
        lines.append(("ok    " if ok else "FALHOU ") + text)

    r = result["r"]
    failed = [i for i in result["inits"] if not i["ok"]]
    row(not failed and len(result["inits"]) >= 16, f"os sistemas ligam nos cinco servidores ({len(result['inits'])}) {failed[:2]}")
    attrs = {m.attributes["Model3D"]: {k[6:]: v for k, v in m.attributes.items() if k.startswith("Color_")}
             for m in next(c for c in map_trees()[0].children if c.name == "Greens").children}
    born = {m: {k: hex_of(v) for k, v in cs.items()} for m, cs in attrs.items()}
    white = "F4F8FF"

    off = r["off"]
    row(off["same"] and off["size"] > 5000 and off["attribute"] and off["folder"] and off["prompts"] == 0,
        f"fora do período o Init não muda nada no mapa ({off['size']} letras iguais antes e depois), sem atributo, pasta nem prompt")
    row(off["snapshot"] and off["claim"] == "false:nil" and off["wallet"] == 100 and off["sent"] == 0, f"fora do período o State não tem o Natal e o pedido não paga ({off['claim']})")
    plain = {k: v["now"] for k, v in off["hedge"].items()}
    # a fachada da Pastelaria: a cor de cada peça é a do atributo Color_ da âncora (o teto e a lâmpada têm a deles) ou a do modelo
    shell = next(c for t in map_trees() for s in t.children if s.name == "Pastelaria" for c in s.children if c.name == "Shell").attributes
    front = {k: next((hex_of(shell[c]) for c in (f"Color_{k}", f"Color_{k}_{v['born']}") if c in shell), v["born"]) for k, v in off["facade"].items()}
    wrong = {k: v["now"] for k, v in off["facade"].items() if v["now"] != front[k]}
    row(plain == born["CercaViva"] and not wrong and off["fountain"] and off["jets"] == 24,
        f"fora do período as cores são as de hoje e o chafariz jorra ({plain}; {len(front)} cores na fachada" + (f", erradas {wrong}; {off['jets']} jatos" if wrong or off["jets"] != 24 else "") + ")")

    on = r["on"]
    row(on["attribute"], "com o evento, Workspace.Natal = true")
    t = on["tree"]
    row(t["model"] == "ArvoreNatal" and t["fountain"] and t["alpha"] == 0 and t["swapped"] and t["statue"], f"o chafariz virou a árvore e a estátua saiu ({t})")
    row(t["counts"] == {"visible": 0, "hit": 2, "jets": 0, "lights": 0}, f"nada do chafariz aparece dentro da árvore; ficam as 2 Hitboxes ({t['counts']})")
    row(abs((on.get("floor") or 0) - 1.3) < 0.01, f"dá para subir na base: o piso está a {on.get('floor')}")
    way = on.get("way") or {}
    row(way.get("owner") == "LadraoNoel" and 10 < way.get("z", 0) < 10.7, f"do disco de nascer, o primeiro no caminho é o Ladrão Noel ({way})")
    s = on["scene"]
    row(s["total"] == s["swapped"] == 25 and s["loose"] == 0, f"os 24 enfeites e o Ladrão Noel trocados pelos modelos, sem colidir ({s['swapped']} de {s['total']})")
    row(s["lamps"] == 6, f"as 6 luzes da árvore nascem apagadas e com o NightLight dos postes ({s['lamps']})")
    row(s["lights"] == [30, 105, 135, 165, 195, 225, 255, 285], f"os varais vão para os 8 postes ({s['lights']})")
    row(len(s["canes"]) == 14 and all(abs(off_axis(c["x"], c["z"]) - 4) < 0.01 and abs(off_axis(c["ax"], c["az"]) - 5.2) < 0.01 for c in s["canes"]),
        "as 14 bengalas a 5,2 do eixo dos caminhos das bases, com o gancho para dentro")
    row(len(s["snowmen"]) == 2 and all(math.hypot(m["x"], m["z"]) < 51 for m in s["snowmen"]), "os 2 bonecos de neve olham para a árvore")
    h = s.get("hit") or {}
    row(h.get("solid") is True and h.get("touch") is False and h.get("clear") == 1 and abs(h.get("up", 0) - 1) < 1e-3 and abs(h.get("y", 0) - 3.8) < 0.01
        and abs(h.get("z", 0) - 9.1) < 0.01 and (s.get("gift") or {}).get("z", 0) > 9.1, f"o Ladrão Noel em cima da base, com a colisão dele, de frente para o disco ({h})")

    def prompt_ok(p, anchor, obj):
        return (len(p) == 1 and p[0]["anchor"] == anchor and p[0]["holder"] == "PromptPoint" and p[0]["name"] == "Prompt" and p[0]["action"] == "NATAL_PROMPT"
                and p[0]["object"] == obj and p[0]["forWho"] == "All" and p[0]["plot"] == 0 and p[0]["hold"] == 0.5 and p[0]["reach"] == 12 and p[0]["sight"] is False
                and p[0]["enabled"] is True and max(abs(p[0]["x"]), abs(p[0]["y"] - 3.9), abs(p[0]["z"] - 9.1)) < 0.01)
    row(prompt_ok(on["prompts"], "LadraoNoel", "NATAL_GIVER"), f"um prompt só, no Ladrão Noel ({on['prompts']})")

    want = {k: snow("CercaViva", k, v) for k, v in born["CercaViva"].items()}
    got = {k: v["now"] for k, v in (on["hedge"] or {}).items()}
    row(got == want and got != born["CercaViva"], f"a cerca viva com cor na âncora sai com neve ({got})")
    got = {k: v["now"] for k, v in (on["blossom"] or {}).items() if k in born["ArvoreFlorida"]}
    want = {k: snow("ArvoreFlorida", k, v) for k, v in born["ArvoreFlorida"].items()}
    row(got == want and len(got) >= 2 and got != {k: born["ArvoreFlorida"][k] for k in got}, f"a árvore florida também ({got})")
    trunk = (on["blossom"] or {}).get("Tronco") or {}
    row(trunk.get("now") == trunk.get("born") and trunk, f"o tronco dela não ({trunk})")
    flowers = {k: v["now"] for k, v in (on["flowers"] or {}).items() if k.startswith("Flor")}
    row(flowers and all(v == born["Flores"].get(k, v) for k, v in flowers.items()), f"as flores ficam com a cor delas ({flowers})")
    got = {k: v["now"] for k, v in (on["bush"] or {}).items()}
    want = {k: snow("Arbusto1", k, v) for k, v in born["Arbusto1"].items()}
    row(on["bushBefore"] and got and all(got[k] == want.get(k) for k in got if k in want) and got != born["Arbusto1"] and set(want) <= set(got),
        f"o arbusto cujo modelo chega depois também sai com neve ({got})")
    f = on["facade"] or {}
    row((f.get("Telhado") or {}).get("now") == snow("FachadaPastelaria", "Telhado", "CE362E") and (f.get("Parede") or {}).get("now") == (f.get("Parede") or {}).get("born"),
        f"o telhado da fachada da Pastelaria com neve, a parede sem ({f.get('Telhado')})")
    snowed = {k for k, v in on["roofs"].items() if v["color"] == white}
    kept = all({**v, "color": 0, "clear": 0} == {**off["roofs"][k], "color": 0, "clear": 0} and v["clear"] == off["roofs"][k]["clear"] for k, v in on["roofs"].items())
    row(snowed == {"Pastelaria", "Joalheria", "Padaria", "Relojoaria"} and kept and off["roofs"]["Quiosque"] == on["roofs"]["Quiosque"],
        f"o telhado em bloco das quatro lojas da cor da neve, só a cor ({sorted(snowed)})")
    g, g0 = on["ground"], off["ground"]
    row(all(g[k]["color"] == white and g[k]["image"] == "rbxassetid://140127290540771" for k in SNOWY) and all(g[k] == g0[k] for k in g if k not in SNOWY) and len(g) == 7,
        f"o xadrez branco no Bairro, no Bairro Nobre e no Financeiro; as outras {len(g) - 3} regiões ficam")
    row(on["terrain"] == {"Grass": "E2EAF6", "LeafyGrass": "CEDCE8", "Sand": "F0DCA0"}, f"o capim do terreno com neve, a areia não ({on['terrain']})")

    a, b = on["stateBefore"], on["stateAfter"]
    row(a.get("Count") == 0 and a.get("Ready") is True and b.get("Count") == 1 and b.get("Ready") is False, f"State: {a} antes, {b} depois")
    p = on["paid"]
    card = (p.get("sent") or {}).get("data") or {}
    row(on["first"] == "true:nil" and p["wallet"] == 460 and p["smoke"] == 1 and p["banana"] == 1 and p["earned"] == 360 and p["pushes"] == 1 and p["logs"] == ["natal_presente=1"],
        f"o primeiro presente: $360, 1 fumaça e 1 casca, uma vez ({ {k: v for k, v in p.items() if k != 'sent'} })")
    row(p["saves"] == 1 and p["savedWallet"] == 460 and p["savedDay"] == p["day"] == card.get("day"), "salva com o dinheiro e o dia juntos")
    row((p.get("sent") or {}).get("kind") == "NatalGift" and card.get("number") == 1
        and card.get("items") == [{"kind": "Money", "amount": 360}, {"kind": "Smoke", "amount": 1}, {"kind": "Banana", "amount": 1}],
        f"a tela recebe NatalGift ({card})")
    row(on["second"] == "false:NATAL_TODAY" and on["secondWallet"] == 460 and on["secondTold"] == "NATAL_TODAY" and on["third"] == "false:nil",
        f"o segundo do dia não paga e avisa; o terceiro no mesmo segundo cai na taxa ({on['second']}, {on['third']})")
    row(on["twin"] == {"paid": 1, "wallet": 460, "count": 1}, f"dois pedidos no mesmo instante pagam um ({on['twin']})")
    ref = on["refused"]
    row(ref.pop("tutorial") == "false:NATAL_TUTORIAL:100" and all(v == "false:nil:100" for v in ref.values()) and on["refusedSent"] == 0,
        f"não recebem: sem perfil, só-leitura, saindo, longe, morto, caído, sem corpo e no tutorial ({ref})")
    o = on["over"]
    row(o == {"claim": "false:NATAL_OVER", "wallet": 100, "told": "NATAL_OVER", "state": True, "prompts": 1, "folder": True}, f"passou da data fim: não paga, avisa, e o cenário fica ({o})")

    bare = r["bare"]
    whole = {"model": "Chafariz", "fountain": True, "water": 0.3, "jets": 24, "hit": 2, "statue": True, "tree": False}
    look = {**bare["look"], "water": round(bare["look"].get("water") or 0, 3)}
    later = {**bare["later"], "water": round(bare["later"].get("water") or 0, 3)}
    row(look == whole and later == whole, f"sem o modelo da árvore o chafariz e a estátua ficam inteiros, mesmo quando ele chega depois ({look})")
    row(bare["names"] == {"BengalaDoce": 14, "BonecoNeve": 2} and prompt_ok(bare["prompts"], "PlazaFountain", "NATAL_READY") and bare["claim"] == "true:nil",
        f"sem a árvore: sem varal no ar, e o presente no chafariz, no mesmo ponto ({bare['names']}, {bare['claim']})")
    al = r["alone"]
    row(prompt_ok(al["prompts"], "LadraoNoel", "NATAL_READY") and al["hit"] is False and al["claim"] == "true:nil" and al["later"] is True,
        "sem o Ladrão Noel: o prompt no lugar dele e nenhuma colisão no ar; ele chega e ganha a dele")
    e = r["edge"]
    got = {k: v["now"] for k, v in (e["hedge"] or {}).items()}
    row(e["ok"] and e["on"] and e["state"] and e["claim"] == "false:NATAL_OVER" and got == {k: snow("CercaViva", k, v) for k, v in born["CercaViva"].items()},
        f"a data acaba enquanto o servidor liga: o cenário e a neve combinam, e o presente já não sai ({e['claim']})")
    errors = [q for q in result["logs"] if re.search(r"\[(Natal|Swaps|Models|TerrainBuilder|Economy)\]", q["text"]) or q["kind"] == "MessageError"]
    row(not errors, f"o Output fica sem erro nem aviso do jogo {[q['text'][:160] for q in errors[:4]]}")
    return lines, bad


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    size = len(script.encode("utf-8"))
    print(f"info  script: {size} bytes de {game_check.SIZE_LIMIT}")
    if size > game_check.SIZE_LIMIT:
        print("FALHOU o script passa do limite do Open Cloud")
        return 1
    result = game_check.run_one("do Natal", script, "180s")
    if result is None:
        return 1
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
