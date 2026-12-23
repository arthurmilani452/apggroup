#!/usr/bin/env python3
"""
Confere a entrada do jogo num servidor do Roblox de verdade: a tela de carregamento (ReplicatedFirst) e a cena de abertura.

    python3 avenida/tools/smoke/entrada_check.py                    # as duas partes
    python3 avenida/tools/smoke/entrada_check.py --tela | --cena    # só uma
    python3 avenida/tools/smoke/entrada_check.py --dump ui.json     # também grava a árvore de cada tela (o estudo de composição usa)

Os módulos são os de avenida/src, com o que só existe na tela de um jogador (o jogador, a câmera, o quadro de desenho, a tela padrão do
Roblox) como dublê. Não exercitado: a ordem de chegada das coisas num aparelho de verdade, o som, e como fica num celular de verdade.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import anim_check  # noqa: E402
import game_check  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402

FIRST = os.path.join(game_check.SRC, "ReplicatedFirst")
sys.path.insert(0, os.path.join(os.path.dirname(game_check.SRC), "builder"))


def first_sources():
    """Os módulos do ReplicatedFirst; o Loading.client vira um módulo que devolve uma função (roda quantas vezes o teste quiser)."""
    import build
    ids = build.read_asset_ids()
    items = [(n, game_check.read(os.path.join(FIRST, n + ".luau"))) for n in ("LoadingRules", "LoadingView")]
    items.append(("LoadingImages", build.loading_images(ids).props["Source"]))
    text = game_check.read(os.path.join(FIRST, "Loading.client.luau"))
    for service in ("ContentProvider", "GuiService", "LocalizationService", "Players", "ReplicatedFirst", "RunService", "Workspace"):
        text = screens_check.swap(text, f'game:GetService("{service}")', f"(_G.Entrada.{service} :: any)", "Loading")
    text = screens_check.swap(text, "game:IsLoaded()", "_G.Entrada.IsLoaded()", "Loading")
    items.append(("Loading", "return function()\n" + text + "\nend\n"))
    return items


TELA = r"""
local First = makeFolder(ReplicatedStorage, "EntradaCheck", FIRST_SOURCES)
local Rules = require(First.LoadingRules)
local LoadingView = require(First.LoadingView)
local Images = require(First.LoadingImages)
r.images = Images

-- as fotos: as duas telas (o fundo e a frente) numa árvore só
local guiRoot = Instance.new("Folder")
guiRoot.Name, guiRoot.Parent = "Telas", playerGui
local function both(name, v)
	local children = {}
	for _, gui in { v.Back, v.Front } do
		for _, c in gui:GetChildren() do
			if c:IsA("GuiObject") then
				local n = dump(c)
				n.z = if gui == v.Front then 100 + (n.z or 1) else n.z
				table.insert(children, n)
			end
		end
	end
	out.shots[name] = { w = view.X, h = view.Y, lang = "pt", tree = round({ class = "ScreenGui", name = name, children = children }) }
end
local fake = table.clone(Images)
fake.capa_carregando = "estudo://capa_carregando"
images["estudo://capa_carregando"] = "capa_carregando"
for name, id in Images do images[id] = name end
r.outside = {}
for _, kind in { { "pc", 1280, 720, "pt" }, { "celular", 844, 390, "pt" }, { "empe", 390, 844, "pt" }, { "tablet", 1024, 768, "en" } } do
	view = Vector2.new(kind[2], kind[3])
	for _, way in { { "", Images, 0.64, 3 }, { "_simples", {}, 0.08, 1 }, { "_capa", fake, 1, 5 } } do
		local v = LoadingView.Build(guiRoot, { images = way[2], lang = kind[4], size = view, still = false })
		for _, id in way[2] do v.Arrived(id) end
		v.Step(2.03, way[3], way[4], false)
		if way[1] == "_capa" then task.wait(0.6) end
		both("carregando_" .. kind[1] .. way[1], v)
		v.Destroy()
	end
end
r.leftover = #guiRoot:GetChildren()

-- o script de verdade, com a vida dele: pronto, título mudo, jogo que nunca chega, erro no desenho e erro no meio
local L = Rules.Limits
r.life = {}
local function run(name, opts)
	for k, v in opts.limits or {} do L[k] = v end
	local home = Instance.new("Folder")
	home.Parent = playerGui
	local set, removed, step2 = {}, 0, signal()
	_G.Entrada = {
		ContentProvider = { RequestQueueSize = 0, PreloadAsync = function(_, list, fn) for _, i in list do fn(i.Image, Enum.AssetFetchStatus.Success) end end },
		GuiService = { ReducedMotionEnabled = opts.still == true },
		LocalizationService = { RobloxLocaleId = "pt-br" },
		Players = { LocalPlayer = { GetAttribute = function(_, k) return set[k] end, SetAttribute = function(_, k, v) set[k] = v end, WaitForChild = function() return home end } },
		ReplicatedFirst = { RemoveDefaultLoadingScreen = function() removed += 1 end },
		RunService = { RenderStepped = step2 },
		Workspace = { CurrentCamera = { ViewportSize = Vector2.new(844, 390) } },
		IsLoaded = function() return opts.loaded ~= false end,
	}
	local build = LoadingView.Build
	if opts.breakBuild then LoadingView.Build = function() error("quebrou") end end
	if opts.breakStep then
		LoadingView.Build = function(...) local v = build(...) v.Step = function() error("quebrou no meio") end return v end
	end
	local heart = game:GetService("RunService").Heartbeat:Connect(function(dt) step2:Fire(dt) end)
	local began = os.clock()
	require(First.Loading)()
	LoadingView.Build = build
	local one = { guis = #home:GetChildren(), removed = removed }
	if opts.ready then task.delay(opts.ready, function() set.TitleStage = "Pronto" one.readyAt = os.clock() - began end) end
	local seen = 0
	while #home:GetChildren() > 0 and os.clock() - began < 8 do
		local fill = home:FindFirstChild("Cheio", true)
		if fill then one.back = (one.back or 0) + (if fill.Size.X.Offset < seen then 1 else 0) seen = math.max(seen, fill.Size.X.Offset) end
		if not one.tip then local t = home:FindFirstChild("Texto", true) one.tip = t and t.Text end
		task.wait()
	end
	one.gone, one.left, one.steps = os.clock() - began, #home:GetChildren(), step2:Count()
	heart:Disconnect()
	home:Destroy()
	r.life[name] = one
end
local normal = table.clone(L)
run("pronto", { ready = 1.5 })
run("quieto", { ready = 1.5, still = true })
run("mudo", { limits = { AfterLoaded = 2 } })
run("nunca", { loaded = false, limits = { Hard = 2.5 } })
for k, v in normal do L[k] = v end
run("semDesenho", { breakBuild = true })
run("noMeio", { breakStep = true })
r.normal = normal
task.wait(0.2)
return HttpService:JSONEncode(out)
"""


def build_tela():
    return screens_check.build_script("local FIRST_SOURCES = " + game_check.lua_list(first_sources()) + "\n" + TELA)


# a árvore da tela em JSON, a mesma do screens_check
TREE = screens_check.PRELUDE.split("-- a árvore da tela em JSON", 1)[1].split("\n", 2)[2].split("local panels = playerGui", 1)[0]
# os dublês (jogador, quadro, câmera e bonecos), os mesmos do anim_check
STAGE = anim_check.BODY.split("local function joints(m)", 1)[0]


def scene_models():
    """Os modelos que a cena usa (Config.Opening, a farda e o saco): só eles são baixados nesta corrida."""
    text = game_check.read(os.path.join(game_check.SHARED, "Config.luau"))
    block = text.split("Config.Opening = {", 1)[1].split("\n}\n", 1)[0]
    names = set(re.findall(r'Model = "(\w+)"', block)) | set(re.findall(r'\{ "(\w+)", -?[\d.]+, -?[\d.]+, -?\d+', block))
    return sorted(names | {"Malote", "Coroa", "Quepe", "Distintivo", "Radio", "Cassetete"})


CENA = r"""
local GuardBody, PedestrianBodies = require(GameFolder.GuardBody), require(GameFolder.PedestrianBodies)
for name in table.clone(Config.Models) do if not table.find(SCENE_MODELS, name) then Config.Models[name] = nil end end
require(GameFolder.Models).Init()
PedestrianBodies.Init()
local TextService = game:GetService("TextService")
local AssetIds = require(Shared.AssetIds)
local Locale = require(Shared.Locale)
local Opening = require(Client.Opening)
local ZoneLight = require(Client.ZoneLight)
local Rules = require(Shared.OpeningRules)
local Lighting = game:GetService("Lighting")
local SoundService = game:GetService("SoundService")
require(Client.Skin).Enable()
local O, TC = Config.Opening, Config.Cutscenes.Title
local realPlayers = game:GetService("Players")
_G.Tela.Players.GetHumanoidDescriptionFromUserId = function(_, id) return realPlayers:GetHumanoidDescriptionFromUserId(id) end
_G.Tela.Players.CreateHumanoidModelFromDescription = function(_, desc, kind) return realPlayers:CreateHumanoidModelFromDescription(desc, kind) end
local view = Vector2.new(1280, 720)
UIKit.viewport = function() return view end
local police = Instance.new("Folder")
police.Name, police.Parent = "Police", Workspace
for n = 1, 3 do
	local m = GuardBody.Build("Officer_5_" .. n, "Policial", n)
	m.Name = "Officer_5_" .. n
	m:SetAttribute("IsPolice", true)
	m.PrimaryPart.Anchored = true
	m.Parent = police
end
local waited = 0
while waited < 20 and not (ReplicatedStorage:FindFirstChild("PedestrianBodies") and ReplicatedStorage.PedestrianBodies:GetAttribute("Ready")) do waited += task.wait(0.2) end
""" + "--TREE--" + r"""
out.shots = {}
local function capture(name, gui, size)
	view = size
	out.shots[name] = { w = size.X, h = size.Y, lang = Locale.Language(), tree = round(dump(gui)) }
end

local function sirens() local n = 0 for _, d in SoundService:GetChildren() do if d.Name == "SirenLoop" then n += 1 end end return n end
local function doorParts()
	local list = {}
	for _, leaf in { "Leaf1", "Leaf2" } do
		for _, d in Workspace.Shops.Joalheria.FrontDoor[leaf]:GetDescendants() do if d:IsA("BasePart") then list[d] = d.CFrame end end
	end
	return list
end
local crownItem
for _, item in Workspace.Shops.Joalheria.LootItems:GetChildren() do if item:GetAttribute("Slot") == 5 then crownItem = item end end
local function crownHidden()
	local hidden, all = 0, 0
	for _, d in crownItem:GetDescendants() do if d:IsA("BasePart") then all += 1 if d.LocalTransparencyModifier == 1 then hidden += 1 end end end
	return hidden, all
end

-- onde um ponto cai na imagem: x e y de -1 a 1, e a distância
local function onScreen(at)
	local p = camera.CFrame:PointToObjectSpace(at)
	local tall = math.tan(math.rad(camera.FieldOfView / 2))
	return p.X / (-p.Z * tall * view.X / view.Y), p.Y / (-p.Z * tall), -p.Z
end
-- o que tapa a vista entre a câmera e o ponto (fora a própria cena e o que é transparente)
local function blocker(at, folder)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	local skip = { folder, police, stage }
	for _ = 1, 12 do
		params.FilterDescendantsInstances = skip
		local hit = Workspace:Raycast(camera.CFrame.Position, at - camera.CFrame.Position, params)
		if not hit then return nil end
		if hit.Instance.Transparency < 0.5 and hit.Instance.LocalTransparencyModifier < 1 then return hit.Instance:GetFullName() end
		table.insert(skip, hit.Instance)
	end
	return "muitas"
end
local function floorUnder(root, lift, folder)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { folder, police, stage }
	params.RespectCanCollide = true
	local hit = Workspace:Raycast(root.Position, Vector3.new(0, -40, 0), params)
	return if hit then root.Position.Y - lift - hit.Position.Y else nil
end

r.runs = {}
local ok, err = pcall(function()
	for _, mode in { "normal", "fraco", "parado", "semPolicia" } do
		attributes:SetAttribute("LowGfx", mode == "fraco")
		attributes:SetAttribute("LessMotion", mode == "parado")
		police.Parent = if mode == "semPolicia" then nil else Workspace
		local before, doors = camera.FieldOfView, doorParts()
		local began = os.clock()
		local scene = Opening.Prepare(12)
		local one = { made = scene ~= nil, took = os.clock() - began, actors = {}, frames = {}, bad = {} }
		r.runs[mode] = one
		if scene then
			for who, a in scene.Actors do
				one.actors[who] = { lift = a.lift, mask = a.model:FindFirstChild("Mascara") ~= nil, bag = a.bag ~= nil, crown = a.crown ~= nil, run = a.run ~= nil, uniform = a.model:FindFirstChild("Uniform") ~= nil }
			end
			one.props = {}
			for key in scene.Props do table.insert(one.props, key) end
			table.sort(one.props)
			for _, d in scene.Folder:GetDescendants() do
				if d:IsA("LuaSourceContainer") or d:IsA("ProximityPrompt") or (d:IsA("BasePart") and (d.CanCollide or d.CanQuery or d.CanTouch)) then table.insert(one.bad, d:GetFullName()) end
			end
			scene.Mount(playerGui)
			one.clock, one.hidden, one.all = Lighting.ClockTime, crownHidden()
			local openNow = 0
			for d, cf in doors do if (d.CFrame.Position - cf.Position).Magnitude > 0.3 then openNow += 1 end end
			one.doors = openNow
			local clock = 0
			for i, shot in O.Shots do
				for step = 0, 8 do
					local t = shot.Time * step / 8.001
					scene.Frame(i, t, clock + t)
					local robber = scene.Actors.Robber
					local f = { shot = shot.Id, t = t, siren = sirens() }
					for tag, size in { largo = Vector2.new(1280, 720), empe = Vector2.new(390, 844) } do
						view = size
						scene.Frame(i, t, clock + t)
						local star = if shot.Id == "casca" and scene.Actors.Cop1 then scene.Actors.Cop1 else robber -- na casca, a graça é o policial
						local x, y, far = onScreen(star.torso.Position)
						f[tag] = { x, y, far, camera.FieldOfView }
						for who, a in scene.Actors do
							if who ~= "Robber" and a.root.Position.Y < 1000 and tag == "largo" then
								local cx, cy, cfar = onScreen(a.torso.Position)
								f.cops = (f.cops or 0) + (if cfar > 0 and math.abs(cx) < 1 and math.abs(cy) < 1 then 1 else 0)
							end
						end
					end
					view = Vector2.new(1280, 720)
					scene.Frame(i, t, clock + t)
					f.blocked = blocker(robber.torso.Position, scene.Folder)
					if not shot.Stage then f.floor = floorUnder(robber.root, robber.lift, scene.Folder) end
					table.insert(one.frames, f)
				end
				-- a foto da tela da cena, no meio do quadro
				if mode == "normal" then
					for kind, size in { pc = Vector2.new(1280, 720), celular = Vector2.new(844, 390), empe = Vector2.new(390, 844), tablet = Vector2.new(1024, 768) } do
						view = size
						local gui = playerGui.EntradaCena
						scene.Frame(if i == 5 then 3 else 5, 0, 0) -- vai e volta: o quadro entra de novo, com a palavra dele
						for _, t in { 0, shot.Still, if shot.Id == "rico" then 2.6 else shot.Still } do scene.Frame(i, t, 100.33 + t) end
						task.wait(0.6)
						scene.Frame(i, if shot.Id == "rico" then 2.6 else shot.Still, 100.33 + 9)
						capture("cena_" .. shot.Id .. "_" .. kind, gui, size)
					end
					view = Vector2.new(1280, 720)
				end
				clock += shot.Time
			end
			scene.Clear()
			scene.Clear()
			local away = 0
			for d, cf in doors do if (d.CFrame.Position - cf.Position).Magnitude > 0.01 then away += 1 end end
			one.after = { folder = Workspace:FindFirstChild("OpeningScene") ~= nil, gui = playerGui:FindFirstChild("EntradaCena") ~= nil, doors = away, crown = crownHidden(), siren = sirens(),
				fov = math.abs(camera.FieldOfView - before) < 0.01, clock = math.abs(Lighting.ClockTime - ZoneLight.CycleClock()) < 0.05, frames = frame:Count() }
		end
	end
	police.Parent = Workspace

	-- o título inteiro: a primeira vez até o fim, a primeira vez com o Pular, quem já jogou, e a abertura quebrada
	attributes:SetAttribute("LowGfx", false)
	attributes:SetAttribute("LessMotion", false)
	O.TitleStay = 1.5
	r.titles = {}
	local function title(name, opts)
		for k, v in { Loaded = true, Tutorial = opts.tutorial } do attributes:SetAttribute(k, v) end
		attributes:SetAttribute("TitleStage", nil)
		attributes:SetAttribute("LoadingGone", true)
		local prepare = Opening.Prepare
		if opts.broken then Opening.Prepare = function() error("quebrou de propósito") end end
		if opts.breakAt then
			Opening.Prepare = function(...)
				local scene = prepare(...)
				local real = scene.Frame
				scene.Frame = function(i, t, now) if i >= opts.breakAt then error("quebrou de propósito") end return real(i, t, now) end
				return scene
			end
		end
		local began, one = os.clock(), { plays = 0, playedAt = nil }
		Cutscenes.Title(function() one.plays += 1 one.playedAt = os.clock() - began end)
		local gui = playerGui:FindFirstChild("AvenidaTitle")
		while os.clock() - began < (opts.limit or 30) and one.plays == 0 do
			local cena = playerGui:FindFirstChild("EntradaCena") ~= nil
			local content = gui and gui:FindFirstChild("Content")
			if attributes:GetAttribute("TitleStage") and not one.readyAt then one.readyAt = os.clock() - began one.sceneAtReady = cena end
			if cena and not one.sceneAt then one.sceneAt = os.clock() - began end
			if one.sceneAt and not cena and not one.sceneEnd then one.sceneEnd = os.clock() - began one.logo = content ~= nil and content.Visible end
			if cena and content and content.Visible then one.mixed = true end
			if opts.skipAt and one.sceneAt and os.clock() - began > one.sceneAt + opts.skipAt then press[gui.Skip]() end
			if opts.playAt and os.clock() - began > opts.playAt then press[content.Play]() end
			camera.CameraType = Enum.CameraType.Custom -- como se o personagem nascesse no meio
			task.wait()
			if one.plays == 0 and camera.CameraType ~= Enum.CameraType.Scriptable then one.loose = (one.loose or 0) + 1 end
		end
		Opening.Prepare = prepare
		task.wait(TC.Fade + 0.4)
		one.left = (playerGui:FindFirstChild("AvenidaTitle") and 1 or 0) + (playerGui:FindFirstChild("EntradaCena") and 1 or 0) + (Workspace:FindFirstChild("OpeningScene") and 1 or 0)
		one.camera, one.siren = camera.CameraType.Name, sirens()
		r.titles[name] = one
	end
	title("primeira", { tutorial = 0 })
	title("pular", { tutorial = 0, skipAt = 3 })
	title("volta", { tutorial = 6, playAt = 2 })
	title("quebrada", { tutorial = 0, broken = true, playAt = 3 })
	title("noMeio", { tutorial = 0, breakAt = 3 })

	-- as fotos do título
	for _, kind in { { "pc", 1280, 720, "pt" }, { "celular", 844, 390, "pt" }, { "empe", 390, 844, "pt" }, { "tablet", 1024, 768, "en" } } do
		view = Vector2.new(kind[2], kind[3])
		Locale.Set(kind[4])
		attributes:SetAttribute("Tutorial", 6)
		Cutscenes.Title(function() end)
		task.wait(0.7)
		capture("titulo_" .. kind[1], playerGui.AvenidaTitle, view)
		press[playerGui.AvenidaTitle.Content.Play]()
		task.wait(TC.Fade + 0.4)
	end
end)
r.err = if ok then false else tostring(err)
pump:Disconnect()
Workspace.CurrentCamera = oldCamera
task.wait(0.2)
return HttpService:JSONEncode(out)
"""


def build_cena():
    game = [(n, t) for n, t in game_check.modules(game_check.GAME) if n in ("Models", "Registry", "GuardBody", "PedestrianBodies")]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, screens_check.client_source(n)) for n in anim_check.MODULES]),
        "local SCENE_MODELS = { " + ", ".join(f'"{n}"' for n in scene_models()) + " }",
        museum_check.HEAD, STAGE, CENA.replace("--TREE--", TREE),
    ])


def tell(lines, ok, text):
    lines.append(("ok    " if ok else "FALHA ") + text)
    return 0 if ok else 1


def check_tela(result):
    r, lines, bad = result["r"], [], 0
    kinds = ("pc", "celular", "empe", "tablet")
    want = {f"carregando_{k}{w}" for k in kinds for w in ("", "_simples", "_capa")}
    bad += tell(lines, want <= set(result["shots"]), f"a tela de carregamento montou em {len(want)} jeitos (tela, com e sem imagem, com a capa)")
    bad += tell(lines, r["leftover"] == 0, "nada sobra depois de tirar a tela")
    life = r["life"]
    one = life["pronto"]
    bad += tell(lines, one["guis"] == 2 and one["removed"] == 1, "a nossa entra e a do Roblox sai no mesmo quadro")
    late = one["gone"] - one["readyAt"]
    bad += tell(lines, one["left"] == 0 and late < 1.6, f"título pronto aos {one['readyAt']:.1f} s: a tela sai {late:.2f} s depois")
    bad += tell(lines, one["back"] == 0, "a barra nunca volta")
    bad += tell(lines, one["steps"] == 0, "nenhum laço fica ligado depois")
    late = life["quieto"]["gone"] - life["quieto"]["readyAt"]
    bad += tell(lines, life["quieto"]["left"] == 0 and late < 1.2, f"menos movimento: sai sem sumir aos poucos ({late:.2f} s)")
    bad += tell(lines, life["mudo"]["left"] == 0 and 1.9 < life["mudo"]["gone"] < 3.2, f"título que não avisa: sai no prazo ({life['mudo']['gone']:.1f} s, prazo de teste 2)")
    bad += tell(lines, life["nunca"]["left"] == 0 and 2.4 < life["nunca"]["gone"] < 3.8, f"jogo que nunca chega: sai no prazo ({life['nunca']['gone']:.1f} s, prazo de teste 2,5)")
    one = life["semDesenho"]
    bad += tell(lines, one["guis"] == 0 and one["removed"] == 1, "erro ao desenhar: sem a nossa tela e sem a do Roblox (o jogo segue)")
    bad += tell(lines, life["noMeio"]["left"] == 0 and life["noMeio"]["gone"] < 0.5, "erro no meio: a tela sai na hora")
    errors = [e for e in output_errors(result) if "quebrou" not in e]
    bad += tell(lines, not errors, "nada de erro na saída" + "".join("\n        " + e for e in errors[:6]))
    return lines, bad


def check_cena(result):
    r, lines, bad = result["r"], [], 0
    bad += tell(lines, r["err"] is False, f"a corrida foi até o fim {r['err'] or ''}")
    names = {"normal": "", "fraco": " (gráficos baixos)", "parado": " (menos movimento)", "semPolicia": " (sem policial no mapa)"}
    for mode, label in names.items():
        one = r.get("runs", {}).get(mode) or {}
        if not one.get("made"):
            bad += tell(lines, False, "a cena monta" + label)
            continue
        cast = one["actors"]
        cops = [a for k, a in cast.items() if k.startswith("Cop")]
        rob = cast["Robber"]
        want = 2 if mode == "fraco" else 3
        good = rob["mask"] and rob["bag"] and rob["crown"] and rob["run"] and len(cops) == want and all(c["run"] for c in cops)
        bad += tell(lines, good, f"a cena monta em {one['took']:.1f} s: o ladrão de máscara, saco e coroa e {len(cops)} policiais{label}")
        if mode == "normal":
            bad += tell(lines, all(c["uniform"] for c in cops), "os policiais são os do mapa, de farda")
        missing = set(scene_models()) - {"Malote", "Coroa", "Quepe", "Distintivo", "Radio", "Cassetete"} - set(one["props"]) - ({"Casa2", "Casa3"} if mode == "fraco" else set())
        sets = sum(1 for k in one["props"] if k.startswith("Set"))
        missing -= {"Coqueiro", "ArvoreFlorida", "Cofre", "ItemDiamanteGigante"} if sets == 7 else set()
        bad += tell(lines, not missing, f"todos os modelos da cena chegaram{label} {sorted(missing) or ''}")
        bad += tell(lines, not one["bad"], f"nada na cena colide, toca ou roda script{label} {one['bad'][:3] or ''}")
        bad += tell(lines, one["doors"] > 0 and one["hidden"] == one["all"] > 0 and abs(one["clock"] - 15.6) < 0.01, f"porta aberta, coroa de verdade escondida e a hora da cena{label}")
        # na joalheria ele entra e sai correndo pela borda; na casca e na base, entram correndo
        inside = [f for f in one["frames"] if mode == "parado" or not (f["shot"] == "coroa" and not 0.4 < f["t"] < 1.6 or f["shot"] in ("casca", "rico") and f["t"] < 0.5)]
        off = [f for f in inside if any(abs(f[k][0]) > 0.92 or abs(f[k][1]) > 0.92 or f[k][2] <= 0 for k in ("largo", "empe"))]
        bad += tell(lines, not off, f"quem importa no quadro dentro da imagem, deitada e em pé ({len(inside)} instantes){label} " + "; ".join(f"{f['shot']} {f['t']:.2f} {f['largo'][:2]} {f['empe'][:2]}" for f in off[:4]))
        hidden = [f for f in one["frames"] if f.get("blocked")]
        bad += tell(lines, len(hidden) <= 3, f"quase nunca tapado pelo mapa ({len(hidden)} de {len(one['frames'])}){label} " + "; ".join(f"{f['shot']} {f['t']:.2f} {f['blocked']}" for f in hidden[:4]))
        feet = [f for f in one["frames"] if "floor" in f and abs(f["floor"]) > 0.35 or (f["shot"] != "rico" and "floor" not in f)]
        bad += tell(lines, not feet, f"o pé no chão do mapa{label} " + "; ".join(f"{f['shot']} {f['t']:.2f} {f.get('floor')}" for f in feet[:4]))
        chase = [f.get("cops", 0) for f in one["frames"] if f["shot"] == "rua"]
        bad += tell(lines, min(chase) >= (1 if mode == "fraco" else 2), f"a polícia aparece na fuga o tempo todo {chase}{label}")
        bad += tell(lines, all((f["siren"] == 1) == (f["shot"] in ("rua", "casca") or (f["shot"] == "coroa" and (f["t"] >= 1.1 if mode != "parado" else False))) for f in one["frames"]), f"a sirene toca só com o alarme{label}")
        a = one["after"]
        bad += tell(lines, not (a["folder"] or a["gui"] or a["doors"] or a["crown"] or a["siren"]) and a["fov"] and a["clock"], f"no fim volta tudo: porta, coroa, hora, lente e som{label} {a if a['doors'] or a['crown'] else ''}")
    titles = r.get("titles") or {}
    for name, seen in titles.items():
        if "readyAt" not in seen or name in ("primeira", "pular", "noMeio") and "sceneAt" not in seen:
            return lines + [f"FALHA abertura {name}: não chegou a aparecer {seen}"] + ["        " + e for e in output_errors(result)[:6]], bad + 1
    one = titles.get("primeira") or {}
    if one.get("sceneEnd"):
        lasts = one["sceneEnd"] - one["readyAt"]
        bad += tell(lines, one["sceneAtReady"] and 10.5 < lasts < 11.8, f"primeira vez: a cena já está na tela quando a de carregamento pode sair, e dura {lasts:.1f} s")
        bad += tell(lines, one["logo"] and not one.get("mixed"), "o logo com o JOGAR só entra quando ela acaba")
        bad += tell(lines, one["plays"] == 1 and one["left"] == 0 and one["playedAt"] - one["sceneEnd"] < 2.2, f"sem clique, o título sai sozinho uma vez só ({one['playedAt']:.1f} s; aqui a espera do logo é de 1,5 s)")
    else:
        bad += tell(lines, False, f"primeira vez: a cena tocou {one}")
    one = titles.get("pular") or {}
    bad += tell(lines, one.get("plays") == 1 and one.get("left") == 0 and one["playedAt"] - one.get("sceneAt", -99) < 3.4 and one["siren"] == 0, f"Pular no meio: vai direto para o jogo, uma vez só, sem sobrar nada {'' if 'sceneAt' in one else one}")
    one = titles.get("volta") or {}
    bad += tell(lines, one.get("plays") == 1 and not one.get("sceneAt") and one["readyAt"] < 0.5 and one["left"] == 0, f"quem já jogou: título de sempre, pronto em {one.get('readyAt', 9):.2f} s")
    one = titles.get("quebrada") or {}
    bad += tell(lines, one.get("plays") == 1 and not one.get("sceneAt") and one["readyAt"] < 0.5 and one["left"] == 0, "abertura quebrada: o voo de antes, com o JOGAR")
    one = titles.get("noMeio") or {}
    bad += tell(lines, one.get("plays") == 1 and one.get("sceneEnd") and one["logo"] and one["left"] == 0, "erro no meio da cena: cai no logo com o JOGAR")
    loose = {k: v["loose"] for k, v in titles.items() if v.get("loose")}
    bad += tell(lines, len(titles) == 5 and not loose, f"a câmera nunca fica solta durante o título, nem se o personagem nascer no meio {loose or ''}")
    errors = [e for e in output_errors(result) if "de propósito" not in e]
    bad += tell(lines, not errors, "nada de erro na saída" + "".join("\n        " + e for e in errors[:6]))
    return lines, bad


def output_errors(result):
    found = [q for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Loading|Opening|Cutscenes|ZoneLight|Models)", q["text"])]
    return [q["text"][:200] for q in found]


def main():
    want_tela, want_cena = "--cena" not in sys.argv, "--tela" not in sys.argv
    lines, bad, shots, whole = [], 0, {}, {}
    parts = []
    if want_tela:
        parts.append(("da tela de carregamento", build_tela(), check_tela))
    if want_cena:
        parts.append(("da cena de abertura", build_cena(), check_cena))
    if "--script" in sys.argv:
        print(parts[0][1])
        return 0
    for name, script, judge in parts:
        one = game_check.run_one(name, script, "180s")
        if one is None:
            return 1
        more, worse = judge(one)
        lines, bad = lines + more, bad + worse
        shots.update(one.get("shots", {}))
        whole[name] = {k: v for k, v in one.items() if k != "shots"}
    if "--dump" in sys.argv:
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump({"shots": shots, "results": whole}, f, ensure_ascii=False)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
