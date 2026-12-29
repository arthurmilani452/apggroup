#!/usr/bin/env python3
"""
Confere a entrada do jogo num servidor do Roblox de verdade: a tela de carregamento (ReplicatedFirst) e a cena de abertura.

    python3 avenida/tools/smoke/entrada_check.py                    # tudo
    python3 avenida/tools/smoke/entrada_check.py --tela | --cena    # só a tela de carregamento, ou só a cena
    python3 avenida/tools/smoke/entrada_check.py --cena --so=quadros | --so=titulo    # uma das duas corridas da cena

A cena são duas corridas: os quadros (cada um montado no mapa publicado, deitado e em pé, em quatro jeitos) e o título inteiro (o que a pessoa
vê do começo até andar: com o boneco nascendo atrás da cena, atrasado, sem nascer, com o Pular, e com a cena quebrando em cada lugar).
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
    items = [(n, game_check.read(os.path.join(FIRST, n + ".luau"))) for n in ("LoadingRules", "LoadingView", "LoadingLetters")]
    items.append(("LoadingImages", build.loading_images(ids).props["Source"]))
    text = game_check.read(os.path.join(FIRST, "Loading.client.luau"))
    for service in ("ContentProvider", "GuiService", "LocalizationService", "Players", "ReplicatedFirst", "RunService", "SoundService", "Workspace"):
        text = screens_check.swap(text, f'game:GetService("{service}")', f"(_G.Entrada.{service} :: any)", "Loading")
    text = screens_check.swap(text, "game:IsLoaded()", "_G.Entrada.IsLoaded()", "Loading")
    items.append(("Loading", "return function()\n" + text + "\nend\n"))
    return items


TELA = r"""
local First = makeFolder(ReplicatedStorage, "EntradaCheck", FIRST_SOURCES)
local Rules = require(First.LoadingRules)
local LoadingView = require(First.LoadingView)
local Letters = require(First.LoadingLetters)
r.images = require(First.LoadingImages)
r.images[Rules.Click.Name] = r.images[Rules.Click.Name] or "rbxassetid://116969760560313" -- antes de o clique da letra subir, um som que já existe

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
-- as fotos com nomes de estudo: a tela inteira, também antes de elas irem para o Roblox
local fake = {}
for _, lang in { "pt", "en" } do
	for _, season in { "normal", "neve" } do
		for _, part in { 1, 2, "letras" } do
			local name = Rules.Image(lang, season, part)
			fake[name] = "estudo://" .. name
			images[fake[name]] = name
		end
	end
end
r.outside, r.lit, r.cover = {}, {}, {}
for _, kind in { { "pc", 1280, 720, "pt", "neve" }, { "celular", 844, 390, "pt", "neve" }, { "empe", 390, 844, "pt", "normal" }, { "tablet", 1024, 768, "en", "normal" }, { "larga", 1720, 720, "en", "neve" } } do
	view = Vector2.new(kind[2], kind[3])
	for _, way in { { "", fake, 0.02, 3 }, { "_simples", {}, 0.4, 1 }, { "_meio", fake, 0.55, 5 }, { "_pronto", fake, 1, 7 } } do
		local v = LoadingView.Build(guiRoot, { images = way[2], letters = Letters, lang = kind[4], season = kind[5], size = view, still = false })
		for _, image in v.Images do v.Arrived(image.Image) end
		v.Step(1, way[3], way[4], false)
		v.Step(3.03, way[3], way[4], false)
		task.wait()
		local name = "carregando_" .. kind[1] .. way[1]
		local photo = v.Back.Ceu.Foto
		local on = 0
		for _, image in v.Images do if image.ZIndex == 4 and image.ImageTransparency < 0.01 then on += 1 end end
		r.lit[name] = { on, #Letters[kind[4]] }
		r.cover[name] = { photo.AbsoluteSize.X / view.X, photo.AbsoluteSize.Y / view.Y }
		both(name, v)
		v.Destroy()
	end
end
r.leftover = #guiRoot:GetChildren()

-- o script de verdade, com a vida dele: pronto, título mudo, jogo que nunca chega, erro no desenho e erro no meio
local L = Rules.Limits
r.life = {}
local rooms = {} -- onde cada corrida pôs os sons dela
local function run(name, opts)
	for k, v in opts.limits or {} do L[k] = v end
	local home = Instance.new("Folder")
	home.Parent = playerGui
	local room = Instance.new("Folder")
	rooms[name] = room
	local set, removed, step2 = {}, 0, signal()
	_G.Entrada = {
		ContentProvider = { RequestQueueSize = 0, PreloadAsync = function(_, list, fn) for _, i in list do fn(i.Image, Enum.AssetFetchStatus.Success) end end },
		GuiService = { ReducedMotionEnabled = opts.still == true },
		LocalizationService = { RobloxLocaleId = "pt-br" },
		Players = { LocalPlayer = { GetAttribute = function(_, k) return set[k] end, SetAttribute = function(_, k, v) set[k] = v end, WaitForChild = function() return home end } },
		ReplicatedFirst = { RemoveDefaultLoadingScreen = function() removed += 1 end },
		RunService = { RenderStepped = step2 },
		SoundService = room,
		Workspace = { CurrentCamera = { ViewportSize = Vector2.new(844, 390) } },
		IsLoaded = function() return opts.loaded ~= false end,
	}
	local build = LoadingView.Build
	local one = { back = 0 }
	LoadingView.Build = function(...)
		if opts.breakBuild then error("quebrou") end
		local v = build(...)
		local step, seen = v.Step, 0
		v.Step = function(seconds, shown, ...)
			if opts.breakStep then error("quebrou no meio") end
			one.back += if shown < seen then 1 else 0
			seen = shown
			return step(seconds, shown, ...)
		end
		return v
	end
	local heart = game:GetService("RunService").Heartbeat:Connect(function(dt) step2:Fire(dt) end)
	local began = os.clock()
	require(First.Loading)()
	LoadingView.Build = build
	one.guis, one.removed = #home:GetChildren(), removed
	local sound = room:FindFirstChild("CliqueDaLetra")
	one.sounds, one.click = #room:GetChildren(), if sound then { sound.SoundId, sound.Volume } else nil
	if opts.ready then task.delay(opts.ready, function() set.TitleStage = "Pronto" one.readyAt = os.clock() - began end) end
	while #home:GetChildren() > 0 and os.clock() - began < 8 do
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
task.wait(1.6)
r.sounds = 0 -- o clique de todas as corridas foi embora com a tela
for _, room in rooms do r.sounds += #room:GetChildren() end
return HttpService:JSONEncode(out)
"""


def build_tela():
    return screens_check.build_script("local FIRST_SOURCES = " + game_check.lua_list(first_sources()) + "\n" + TELA)


# a árvore da tela em JSON, a mesma do screens_check
TREE = screens_check.PRELUDE.split("-- a árvore da tela em JSON", 1)[1].split("\n", 2)[2].split("local panels = playerGui", 1)[0]
# os dublês (jogador, quadro, câmera e bonecos), os mesmos do anim_check
STAGE = anim_check.BODY.split("local function joints(m)", 1)[0]


def scene_models():
    """Os modelos com ID que a cena usa (Config.Opening, a farda e o saco): só eles são baixados nesta corrida."""
    text = game_check.read(os.path.join(game_check.SHARED, "Config.luau"))
    block = text.split("Config.Opening = {", 1)[1].split("\n}\n", 1)[0]
    names = set(re.findall(r'Model = "(\w+)"', block)) & set(re.findall(r"^\t(\w+) = \d+,", text, re.M))
    return sorted(names | {"Malote", "Quepe", "Distintivo", "Radio", "Cassetete"})


# o que as duas corridas da cena têm em comum: os corpos, os modelos, os policiais, o terreno 3 como o da pessoa
PALCO = r"""
local GuardBody, PedestrianBodies = require(GameFolder.GuardBody), require(GameFolder.PedestrianBodies)
-- os policiais do Blender (Config.Opening.Crew e o corpo que eles dividem): entram na conferência quando todos já têm ID; até lá, valem os R15 de farda
local cast = { Config.PoliceLook.Body }
for _, person in Config.PoliceLook.People do if table.find(Config.Opening.Crew, person.Id) then table.insert(cast, person.Model) end end
r.crafted = Config.GuardLook.Crafted == true
for _, name in cast do if (Config.Models[name] or 0) == 0 then r.crafted = false end end
for name in table.clone(Config.Models) do
	if not (table.find(SCENE_MODELS, name) or r.crafted and table.find(cast, name)) then Config.Models[name] = nil end
end
require(GameFolder.Models).Init()
PedestrianBodies.Init()
local TextService = game:GetService("TextService")
local AssetIds = require(Shared.AssetIds)
local Locale = require(Shared.Locale)
local Opening = require(Client.Opening)
local ZoneLight = require(Client.ZoneLight)
local NightLights = require(Client.NightLights)
local DayCycle = require(Shared.DayCycle)
local Rules = require(Shared.OpeningRules)
local Lighting = game:GetService("Lighting")
local SoundService = game:GetService("SoundService")
require(Client.Skin).Enable()
local O, TC = Config.Opening, Config.Cutscenes.Title
local realPlayers = game:GetService("Players")
_G.Tela.Players.GetHumanoidDescriptionFromUserId = function(_, id) return realPlayers:GetHumanoidDescriptionFromUserId(id) end
_G.Tela.Players.CreateHumanoidModelFromDescription = function(_, desc, kind) return realPlayers:CreateHumanoidModelFromDescription(desc, kind) end
local WIDE, TALL = Vector2.new(1280, 720), Vector2.new(390, 844)
local view = WIDE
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
local function arrived(name) local f = ReplicatedStorage:FindFirstChild(name) return f ~= nil and f:GetAttribute("Ready") == true end
while waited < 20 and not (arrived("PedestrianBodies") and (not r.crafted or arrived("PoliceBodies"))) do waited += task.wait(0.2) end
""" + "--TREE--" + r"""
out.shots = {}
local function capture(name, gui, size)
	view = size
	out.shots[name] = { w = size.X, h = size.Y, lang = Locale.Language(), tree = round(dump(gui)) }
end
-- enquanto a música não foi enviada, um som nosso de 3 s faz as vezes dela (no servidor nada toca: o TimePosition fica onde o Play começou)
if not AssetIds.som_entrada_tema then AssetIds.som_entrada_tema = AssetIds.som_golpe_voo end
local function theme() return SoundService:FindFirstChild("OpeningTheme") end
local function sirens() local n = 0 for _, d in SoundService:GetChildren() do if d.Name == "SirenLoop" then n += 1 end end return n end
local plots = Workspace.Plots
local plot = plots.Plot3
-- onde a pessoa nasce: os quadros da loja são medidos dali (-Z é o caixa, +Z a rua)
local StartRules = require(Shared.StartRules)
local bornAt, bornSide = StartRules.Born()
local born = CFrame.lookAt(Vector3.new(bornAt.X, Config.Start.Born.Floor, bornAt.Z), Vector3.new(bornAt.X, Config.Start.Born.Floor, bornAt.Z + bornSide))
-- onde um ponto cai na imagem: x e y de -1 a 1, e a distância
local function onScreen(at)
	local p = camera.CFrame:PointToObjectSpace(at)
	local tall = math.tan(math.rad(camera.FieldOfView / 2))
	return p.X / (-p.Z * tall * view.X / view.Y), p.Y / (-p.Z * tall), -p.Z
end
"""

QUADROS = r"""
local function doorParts()
	local list = {}
	for _, shop in { "Joalheria", "Pastelaria" } do
		for _, leaf in { "Leaf1", "Leaf2" } do
			for _, d in Workspace.Shops[shop].FrontDoor[leaf]:GetDescendants() do if d:IsA("BasePart") then list[d] = d.CFrame end end
		end
	end
	return list
end
-- enquanto o helicóptero não tem ID, blocos com os nomes das peças dele provam as hélices, o giroflex e o farol; nas outras corridas ele falta
local function standIn()
	local m = Instance.new("Model")
	m.Name = "Helicoptero"
	for name, at in { Pivot = Vector3.zero, Corpo_1E2A55 = Vector3.new(0, 3, 0), Rotor_2B2F4A = Vector3.new(2, 6.35, 0.2), RotorCauda_2B2F4A = Vector3.new(0, 6.05, -9.7),
		Giroflex_FF2828 = Vector3.new(1, 1, 0), Giroflex_285AFF = Vector3.new(-1, 1, 0) } do
		local p = Instance.new("Part")
		p.Name, p.Size, p.Anchored, p.CFrame, p.Parent = name, Vector3.one, true, CFrame.new(at), m
	end
	m.Parent = ReplicatedStorage.Models3D
	return m
end
-- o rolo de fumaça do Blender: um de mentira em duas das corridas (a cena tem de copiar ele); nas outras duas ele falta, e valem as bolas
local function roll()
	local m, cloud, pivot = Instance.new("Model"), Instance.new("Part"), Instance.new("Part")
	m.Name = "Fumacinha"
	cloud.Name, cloud.Size, cloud.Parent = "Nuvem_F2EFEA", Vector3.one, m
	cloud:SetAttribute("Rolo", true)
	pivot.Name, pivot.Size, pivot.Parent = "Pivot", Vector3.one * 0.1, m
	m.Parent = ReplicatedStorage.Models3D
	return m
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
-- a câmera dentro de alguma coisa do mapa
local function swallowed(folder)
	local params = OverlapParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { folder, police, stage }
	for _, part in Workspace:GetPartBoundsInRadius(camera.CFrame.Position, 0.4, params) do
		if part.Transparency < 0.5 then return part:GetFullName() end
	end
	return nil
end
-- entre duas posições seguidas da câmera, a primeira coisa do mapa em que uma bola do tamanho da lente encosta
local function sweep(a, b, folder)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	local skip = { folder, police, stage }
	for _ = 1, 12 do
		params.FilterDescendantsInstances = skip
		local hit = Workspace:Spherecast(a, 0.5, b - a, params)
		if not hit then return nil end
		if hit.Instance.Transparency < 0.5 then return hit.Instance:GetFullName() end
		table.insert(skip, hit.Instance)
	end
	return nil
end
local function floorUnder(root, lift, folder)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { folder, police, stage }
	params.RespectCanCollide = true
	local hit = Workspace:Blockcast(CFrame.new(root.Position), Vector3.new(1.4, 0.2, 1.4), Vector3.new(0, -40, 0), params) -- do tamanho dos pés: não cai na fresta da porta
	return if hit then root.Position.Y - lift - hit.Position.Y else nil
end
local signs = {}
for _, name in { "OwnerSign", "DetailSign" } do
	local gui = Instance.new("BillboardGui")
	gui.Name, gui.Parent = name, plot.Anchors
	signs[name] = gui
end
local STAR = { casca = "Viatura1" } -- na casca, a graça é a viatura; nos outros, o ladrão

r.runs, r.volume = {}, O.Theme.Volume
local ok, err = pcall(function()
	ZoneLight.Start()
	NightLights.Start()
	for _, mode in { "normal", "fraco", "parado", "semPolicia" } do
		attributes:SetAttribute("LowGfx", mode == "fraco")
		attributes:SetAttribute("LessMotion", mode == "parado")
		-- sem policial no mapa e sem terreno ainda: os de reserva (e o primeiro terreno já tem dono)
		attributes:SetAttribute("Plot", if mode == "semPolicia" then nil else 3)
		plots.Plot1:SetAttribute("Owner", if mode == "semPolicia" then 5 else 0)
		police.Parent = if mode == "semPolicia" then nil else Workspace
		if mode == "semPolicia" and r.crafted then -- (a última corrida: sem os corpos do Blender também, para a reserva fazer o papel)
			for _, name in cast do Config.Models[name] = nil end
			ReplicatedStorage.PoliceBodies:Destroy()
		end
		local heli = if mode == "normal" and not Config.Models.Helicoptero then standIn() else nil
		local real = ReplicatedStorage.Models3D:FindFirstChild("Fumacinha")
		if real then real.Parent = nil end
		local smoke = if mode == "normal" or mode == "fraco" then roll() else nil
		local before, doors = camera.FieldOfView, doorParts()
		local began = os.clock()
		attributes:SetAttribute("AmbienceOff", if mode == "fraco" then true else nil)
		local scene = Opening.Prepare(12)
		attributes:SetAttribute("AmbienceOff", nil)
		local one = { made = scene ~= nil, took = os.clock() - began, actors = {}, frames = {}, bad = {} }
		local song = theme()
		one.song = song and { song.SoundId == AssetIds.som_entrada_tema, song.Volume, song.IsLoaded, song.IsPlaying }
		r.runs[mode] = one
		if scene then
			local low = mode == "fraco"
			for who, a in scene.Actors do
				one.actors[who] = { mask = a.model:FindFirstChild("Mascara") ~= nil, bag = a.model:FindFirstChild("Saco") ~= nil, run = a.run ~= nil, uniform = a.model:FindFirstChild("Uniform") ~= nil }
				local wear = a.model:FindFirstChild("Wear")
				if a.own and wear then -- quem é (pela corrida dele), se as contas dela ficaram prontas, e a cara: a sobrancelha brava à mostra, com os olhos
					local brow, eyes = wear:FindFirstChild("HeadBrava"), wear:FindFirstChild("HeadOlho")
					one.actors[who].own = { a.own.run, require(Shared.BodyClips).Get(a.own.run).Make == nil, brow ~= nil and brow.Transparency < 1 and eyes ~= nil and eyes.Transparency < 1 }
				end
			end
			one.props, one.lights, one.heli = {}, 0, ReplicatedStorage.Models3D:FindFirstChild("Helicoptero") ~= nil
			for key in scene.Props do table.insert(one.props, key) end
			table.sort(one.props)
			for _, d in scene.Folder:GetDescendants() do
				if d:IsA("LuaSourceContainer") or d:IsA("ProximityPrompt") or (d:IsA("BasePart") and (d.CanCollide or d.CanQuery or d.CanTouch)) then table.insert(one.bad, d:GetFullName()) end
				if d:IsA("Light") then one.lights += 1 end
			end
			scene.Mount(playerGui)
			one.clock, one.night = Lighting.ClockTime, NightLights.IsNight()
			one.doors = 0
			for d, cf in doors do if (d.CFrame.Position - cf.Position).Magnitude > 0.3 then one.doors += 1 end end
			signs.Depois = Instance.new("BillboardGui")
			signs.Depois.Name, signs.Depois.Parent = "VaultSign", plot.Anchors
			task.wait()
			one.quiet = { signs.OwnerSign:GetAttribute("Escondida") == true, signs.DetailSign:GetAttribute("Escondida") == true, signs.Depois:GetAttribute("Escondida") == true }
			local clock = 0
			for i, shot in O.Shots do
				local star = STAR[shot.Id] or "Robber"
				for step = 0, 10 do
					local t = shot.Time * step / 10.001
					local robber = scene.Actors.Robber
					local f = { shot = shot.Id, t = t }
					if shot.Swap and t >= shot.Swap and mode ~= "parado" then scene.Frame(i, shot.Swap, clock + shot.Swap) end -- a nuvem conta do instante em que a troca começou
					for tag, size in { largo = WIDE, empe = TALL } do
						view = size
						scene.Frame(i, t, clock + t)
						local at = if star == "Robber" then robber.head.Position else scene.Props[star].model:GetPivot().Position + Vector3.new(0, 2, 0)
						local x, y, far = onScreen(at)
						f[tag] = { x, y, far, camera.FieldOfView }
						f.star = at.Y < 1000
						if tag == "largo" then
							f.blocked, f.inside = if f.star then blocker(at, scene.Folder) else nil, swallowed(scene.Folder)
							f.cops = 0
							for who, a in scene.Actors do
								local cx, cy, cfar = onScreen(a.torso.Position)
								if who ~= "Robber" and a.root.Position.Y < 1000 and cfar > 0 and math.abs(cx) < 1 and math.abs(cy) < 1 then f.cops += 1 end
							end
						end
					end
					view = WIDE
					local at = if mode == "parado" then shot.Still else t
					if robber.root.Position.Y < 1000 then f.floor = floorUnder(robber.root, robber.lift, scene.Folder) end
					f.clouds, f.want, f.rolls = 0, #Rules.Puffs(shot, at, low), 0
					for _, d in scene.Folder:GetChildren() do
						if d.Name == "Nuvem" and d.Position.Y < 1000 then f.clouds += 1 f.rolls += if d:GetAttribute("Rolo") then 1 else 0 end
					end
					f.runs = 0 -- quantos policiais estão com a corrida deles por cima
					for _, a in scene.Actors do if a.own and a.own.halt then f.runs += 1 end end
					f.siren, f.clock = sirens(), Lighting.ClockTime
					table.insert(one.frames, f)
				end
				if shot.Id == "helicoptero" and scene.Props.Helicoptero then -- a hélice gira em volta do eixo dela, e o giroflex troca de lado
					local turn, lit, m = {}, {}, scene.Props.Helicoptero.model
					local function named(prefix)
						for _, d in m:GetDescendants() do if d:IsA("BasePart") and string.sub(d.Name, 1, #prefix) == prefix then return d end end
						return nil
					end
					local blade, tail = named("Rotor_"), named("RotorCauda_")
					local hub, hubTail = nil, nil
					for k = 0, 5 do
						scene.Frame(i, 0.4 + k * 0.07, clock + 0.4 + k * 0.3)
						local at = m:GetPivot()
						local _, yaw = at:ToObjectSpace(blade.CFrame):ToOrientation()
						local pitch = at:ToObjectSpace(tail.CFrame):ToEulerAnglesXYZ()
						-- visto da pá, o eixo não sai do lugar
						local a, b = blade.CFrame:PointToObjectSpace(at * Vector3.new(0, 6.35, 0.2)), tail.CFrame:PointToObjectSpace(at * Vector3.new(0, 5.05, -9.7))
						hub, hubTail = hub or a, hubTail or b
						table.insert(turn, { math.deg(yaw), math.deg(pitch), (a - hub).Magnitude, (b - hubTail).Magnitude })
						table.insert(lit, m:FindFirstChild("Giroflex_FF2828", true).Material == Enum.Material.Neon)
					end
					one.turn, one.lit = turn, lit
				end
				if shot.Id == "bueiro" then -- o bueiro em frente à loja
					scene.Frame(i, 0, clock)
					local p = born:PointToObjectSpace(scene.Actors.Robber.root.Position)
					one.spot = { p.X, p.Y - scene.Actors.Robber.lift, p.Z }
				end
				clock += shot.Time
			end
			if mode == "normal" then -- o caminho inteiro da câmera na rua, sem pular nenhum pedaço (o voo passa de 500 studs por segundo)
				one.path = { studs = 0, hits = {} }
				for _, shot in O.Shots do
					local last = nil
					for k = 0, math.floor(shot.Time * 60) do
						local p = Rules.Camera(shot, k / 60)
						local at = if shot.Base then born * Vector3.new(p[1], p[2], p[3]) else Vector3.new(p[1], p[2], p[3])
						if last and (at - last).Magnitude > 0.01 then
							one.path.studs += (at - last).Magnitude
							local hit = sweep(last, at, scene.Folder)
							if hit then table.insert(one.path.hits, string.format("%s %.2f %s", shot.Id, k / 60, hit)) end
						end
						last = at
					end
				end
			end
			one.edge = playerGui.EntradaCena.Alarme.Visible
			one.words = 0 -- nada escrito por cima da cena: nem logo, nem palavra grande
			for _, d in playerGui.EntradaCena:GetDescendants() do if d:IsA("TextLabel") or d:IsA("ImageLabel") then one.words += 1 end end
			if mode == "normal" then -- a saída de sempre: a luz anda do fim de tarde até a hora do jogo, sem pular
				local cycle = ZoneLight.CycleClock()
				local function far(a, b) return math.abs((a - b + 12) % 24 - 12) end
				scene.Clear(0.8)
				one.ease = { far(Lighting.ClockTime, O.Clock), far(cycle, O.Clock) }
				task.wait(0.4)
				table.insert(one.ease, far(Lighting.ClockTime, O.Clock))
				task.wait(0.6)
				one.ring = song and song.Parent ~= nil and song.Volume -- o último acorde ainda soa, no mesmo volume
				task.wait(math.max(0, O.Theme.Ring - 1) + 0.3)
			end
			scene.Clear()
			scene.Clear()
			task.wait(0.1)
			if mode ~= "normal" then
				one.fading = song and song.Volume
				task.wait(O.Theme.Fade + 0.2)
			end
			one.songLeft = theme() ~= nil or (song ~= nil and song.Parent ~= nil)
			local away = 0
			for d, cf in doors do if (d.CFrame.Position - cf.Position).Magnitude > 0.01 then away += 1 end end
			one.after = { folder = Workspace:FindFirstChild("OpeningScene") ~= nil or Workspace:FindFirstChild("LuzDoLetreiro") ~= nil, gui = playerGui:FindFirstChild("EntradaCena") ~= nil, doors = away, siren = sirens(), fov = math.abs(camera.FieldOfView - before) < 0.01,
				clock = math.abs(Lighting.ClockTime - ZoneLight.CycleClock()) < 0.05, night = NightLights.IsNight() == DayCycle.IsNight(ZoneLight.CycleClock(), Config.DayCycle), signs = (if signs.DetailSign:GetAttribute("Escondida") == nil then 0 else 1) + (if signs.Depois:GetAttribute("Escondida") == nil then 0 else 1) }
			signs.Depois:Destroy()
		end
		if heli then heli:Destroy() end
		if smoke then smoke:Destroy() end
		if real then real.Parent = ReplicatedStorage.Models3D end
	end
end)
"""

TITULO = r"""
local spawnAt = born * CFrame.new(0, Config.Plots.SpawnLift or 3, 0) -- quem é novo nasce na loja, virado para o caixa (Newcomer.Birth)
local away = me:GetPivot()
local binds = {}
_G.Tela.RunService.BindToRenderStep = function(_, name, _, fn) binds[name] = frame:Connect(fn) end
_G.Tela.RunService.UnbindFromRenderStep = function(_, name) if binds[name] then binds[name].Disconnect() binds[name] = nil end end
local module = Instance.new("ModuleScript") -- os controles do Roblox
module.Name, module.Source, module.Parent = "PlayerModule", "return { GetControls = function() return { Enable = function() _G.Andar = true end, Disable = function() _G.Andar = false end } end }", playerGui
local hud = Instance.new("ScreenGui")
hud.Name, hud.Parent = "AvenidaTeste", playerGui
local Shots, Prepare = table.clone(O.Shots), Opening.Prepare
local LATE, CHAR = O.Late, TC.CharWait
O.TitleStay = 1.5

r.titles, r.volume = {}, O.Theme.Volume
-- base = a cena começa num pedaço curto do helicóptero e vai direto para a base (as corridas que só querem a base não passam a avenida toda);
-- arrive = quanto depois do aviso ao servidor o boneco nasce
local quick = table.clone(Shots[5])
-- a câmera está na foto da tela de carregamento (o primeiro quadro da abertura)? devolve a que distância e a quantos graus
local function floods() -- os refletores do letreiro
	local folder = Workspace:FindFirstChild("LuzDoLetreiro")
	return if folder then folder:QueryDescendants("PointLight") else {}
end
local function photo()
	local from, to, wide = Rules.Camera(O.Shots[1], 0, attributes:GetAttribute("LessMotion") == true)
	local want = CFrame.lookAt(Vector3.new(table.unpack(from)), Vector3.new(table.unpack(to)))
	return { (camera.CFrame.Position - want.Position).Magnitude, math.deg(math.acos(math.clamp(camera.CFrame.LookVector:Dot(want.LookVector), -1, 1))),
		math.abs(camera.FieldOfView - Rules.Fov(wide, view.X / view.Y)), math.abs(Lighting.ClockTime - O.Clock), #floods() - #O.Flood.At }
end
quick.Time = 0.3
local function title(name, opts)
	view = opts.view or WIDE
	attributes:SetAttribute("LessMotion", opts.still == true)
	attributes:SetAttribute("Loaded", true)
	attributes:SetAttribute("Tutorial", opts.tutorial)
	attributes:SetAttribute("Plot", if opts.plotless then nil else 3)
	for _, p in plots:GetChildren() do p:SetAttribute("Owner", if opts.plotless then 9 else 0) end
	attributes:SetAttribute("TitleStage", nil)
	attributes:SetAttribute("Landed", nil)
	attributes:SetAttribute("LoadingGone", true)
	O.Late, TC.CharWait = opts.late or LATE, opts.charWait or CHAR
	table.clear(O.Shots)
	for _, shot in if opts.base then { quick, Shots[6], Shots[7] } else Shots do table.insert(O.Shots, shot) end
	player.Character = nil
	me:PivotTo(away)
	_G.Andar, _G.Tela.GuiService.TouchControlsEnabled, _G.Tela.ProximityPromptService.Enabled = true, true, true
	hud.Enabled = true
	if opts.broken then Opening.Prepare = function() error("quebrou de propósito") end end
	if opts.breakAt then
		Opening.Prepare = function(...)
			local scene = Prepare(...)
			local real = scene.Frame
			scene.Frame = function(i, t, now) if i >= opts.breakAt then error("quebrou de propósito") end return real(i, t, now) end
			return scene
		end
	end
	if opts.breakCaption then -- quebra no instante em que a legenda está saindo aos poucos
		Opening.Prepare = function(...)
			local scene = Prepare(...)
			local real = scene.Frame
			scene.Frame = function(i, t, now)
				local shot = O.Shots[i]
				if shot.Caption and t > shot.Caption[2] + 0.1 then error("quebrou de propósito") end
				return real(i, t, now)
			end
			return scene
		end
	end
	local began, one = os.clock(), { plays = 0, bare = 0, veiled = 0, loose = 0 }
	r.titles[name] = one
	one.base = Rules.Start(O.Shots, "bueiro")
	one.total = Rules.Total(O.Shots)
	Cutscenes.Title(function()
		one.plays += 1
		one.playedAt = os.clock() - began
		if opts.arrive then
			task.delay(opts.arrive, function()
				me:PivotTo(spawnAt)
				player.Character = me
				one.bornAt = os.clock() - began
			end)
		end
	end)
	local gui = playerGui.AvenidaTitle
	local content = gui.Content
	local function holding() return playerGui:FindFirstChild("EntradaCena") ~= nil or (gui.Parent ~= nil and content.Visible and content.GroupTransparency == 0) end
	local pressed, quiet, held = false, 0, true
	while os.clock() - began < 32 and quiet < 0.35 do
		local now = os.clock() - began
		local cena = playerGui:FindFirstChild("EntradaCena") ~= nil
		if attributes:GetAttribute("TitleStage") and not one.readyAt then one.readyAt, one.sceneAtReady, one.photo = now, cena, photo() end
		if cena and not one.sceneAt then one.sceneAt = now end
		local song = theme()
		if song and song.IsPlaying and not one.songAt then one.songAt, one.songFrom = now, song.TimePosition end
		if song and not cena and one.sceneEnd and now > one.sceneEnd + 0.15 then one.songAfter = math.min(one.songAfter or 1, song.Volume) end
		if attributes:GetAttribute("Landed") == true and not one.landedAt then one.landedAt = now end
		if one.sceneAt and not cena and not one.sceneEnd then
			one.sceneEnd = now
			if player.Character then -- onde a cena deixou a câmera, comparada com a do Roblox atrás dele
				local at = me.HumanoidRootPart.Position + Vector3.new(0, 1.5, 0)
				local eye = CFrame.lookAt(at, at + me.HumanoidRootPart.CFrame.LookVector) * CFrame.Angles(-math.rad(15), 0, 0) * CFrame.new(0, 0, 12.5)
				one.eye = { (camera.CFrame.Position - eye.Position).Magnitude, math.deg(math.acos(math.clamp(camera.CFrame.LookVector:Dot(eye.LookVector), -1, 1))), camera.FieldOfView }
			end
		end
		if gui.Parent and content.Visible and content.GroupTransparency < 0.5 then
			if content.Play.Visible then
				if one.readyAt then one.button, one.buttonEnd = one.button or now, now end -- antes disso a tela de carregamento ainda está por cima
				if one.readyAt and not one.sign then one.sign = photo() end -- a primeira vez que ele aparece: por trás, o letreiro
			elseif cena then
				one.over = (one.over or 0) + 1 -- o JOGAR e o beta não aparecem por cima da cena
			end
		end
		if pressed and opts.playAt and camera.CameraType == Enum.CameraType.Scriptable and camera.CFrame.Position.X > 47 and not one.under then
			one.under = { now - opts.playAt, camera.CFrame.Position.Y, math.abs(camera.CFrame.Position.Z) }
		end
		local said = gui.Parent and gui:FindFirstChild("Legenda")
		if said and said.GroupTransparency < 0.5 then
			one.saidAt = one.saidAt or now
			one.saidEnd = now
			if now - one.saidAt > 0.5 and not one.said then -- a legenda, dentro da tela e acima da faixa de baixo
				local scale = said:FindFirstChildWhichIsA("UIScale").Scale
				local low = said.Position.Y.Scale * view.Y + said.Position.Y.Offset
				one.said = { low, (1 - O.Bar) * view.Y, said.Size.X.Offset * scale / view.X, said.Texto.Text, said.Texto.TextSize * scale }
				capture("base_" .. name, gui, view)
			end
		end
		if cena and one.plays > 0 then
			one.locked = (one.locked or 0) + (if _G.Andar or _G.Tela.GuiService.TouchControlsEnabled or _G.Tela.ProximityPromptService.Enabled then 1 else 0)
			if player.Character == me then
				if me.Head.LocalTransparencyModifier == 1 and me.UpperTorso.LocalTransparencyModifier == 1 and not me.UpperTorso.CastShadow then one.veiled += 1 elseif not one.shownAt then one.shownAt = now end
			end
		end
		if hud.Enabled and holding() then one.hud = (one.hud or 0) + 1 end
		if not pressed and opts.skipAt and one.sceneAt and now > one.sceneAt + opts.skipAt then pressed = true press[gui.Skip]() end
		if not pressed and opts.playAt and now > opts.playAt then pressed = true press[content.Play]() end
		held = holding()
		if held then camera.CameraType = Enum.CameraType.Custom end -- como se o Roblox soltasse a câmera no meio
		local dt = task.wait()
		if held and holding() and camera.CameraType ~= Enum.CameraType.Scriptable then
			dt += task.wait() -- na saída, a câmera volta ao jogador um quadro antes de a tela começar a sumir: isso é o certo e não conta
			if holding() then one.loose += 1 end
		end
		quiet = if gui.Parent == nil and camera.CameraType == Enum.CameraType.Custom then quiet + dt else 0
	end
	one.endAt = os.clock() - began
	Opening.Prepare = Prepare
	task.wait(0.3)
	one.left = (if gui.Parent then 1 else 0) + (if playerGui:FindFirstChild("EntradaCena") then 1 else 0) + (if Workspace:FindFirstChild("OpeningScene") then 1 else 0) + #floods()
	for _ in binds do one.left += 1 end
	one.free = _G.Andar and _G.Tela.GuiService.TouchControlsEnabled and _G.Tela.ProximityPromptService.Enabled
	one.camera, one.siren, one.screen, one.body = camera.CameraType.Name, sirens(), hud.Enabled, me.Head.LocalTransparencyModifier + (if me.UpperTorso.CastShadow then 0 else 1)
end

local ok, err = pcall(function()
	title("primeira", { tutorial = 0, arrive = 1.2 })
	title("emPe", { tutorial = 0, arrive = 0.8, base = true, view = TALL })
	title("celular", { tutorial = 0, arrive = 0.8, base = true, view = Vector2.new(844, 390) })
	title("parada", { tutorial = 0, arrive = 0.8, base = true, still = true })
	title("atrasado", { tutorial = 0, arrive = 7, base = true })
	title("nunca", { tutorial = 0, base = true, late = 2, charWait = 1 })
	title("pular", { tutorial = 0, arrive = 0.6, skipAt = 3 })
	title("pularNaBase", { tutorial = 0, arrive = 0.8, base = true, skipAt = 3.2 })
	title("quebrada", { tutorial = 0, arrive = 0.3, broken = true, playAt = 3 })
	title("noMeio", { tutorial = 0, arrive = 0.3, breakAt = 3 })
	title("noMeioDaBase", { tutorial = 0, arrive = 0.8, base = true, breakAt = 3 })
	title("comALegenda", { tutorial = 0, arrive = 0.8, base = true, breakCaption = true })
	title("semTerreno", { tutorial = 0, arrive = 0.3, base = true, plotless = true })
	title("volta", { tutorial = 6, arrive = 0.3, playAt = 2 })
	title("voltaParada", { tutorial = 6, arrive = 0.3, playAt = 2, still = true })

	-- as fotos do título de quem já jogou
	attributes:SetAttribute("Plot", 3)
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
"""

FIM = r"""
r.err = if ok then false else tostring(err)
pump:Disconnect()
Workspace.CurrentCamera = oldCamera
task.wait(0.2)
return HttpService:JSONEncode(out)
"""


def scene_sources():
    """Os módulos da tela que a cena usa. PlayerToHideFrom só aceita um jogador de verdade: aqui, esconder a plaquinha vira um atributo nela."""
    items = []
    for name in anim_check.MODULES:
        text = screens_check.client_source(name)
        if name == "Opening":
            text = screens_check.swap(text, "d.PlayerToHideFrom = player", 'd:SetAttribute("Escondida", true)', name)
            text = screens_check.swap(text, "gui.PlayerToHideFrom = nil", 'gui:SetAttribute("Escondida", nil)', name)
        items.append((name, text))
    return items


def build_cena(body):
    game = [(n, t) for n, t in game_check.modules(game_check.GAME) if n in ("Models", "Registry", "GuardBody", "CraftedBody", "BeastBody", "PoliceBody", "PedestrianBodies")]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list(scene_sources()),
        "local SCENE_MODELS = { " + ", ".join(f'"{n}"' for n in scene_models()) + " }",
        museum_check.HEAD, STAGE, PALCO.replace("--TREE--", TREE), body, FIM,
    ])


def tell(lines, ok, text):
    lines.append(("ok    " if ok else "FALHA ") + text)
    return 0 if ok else 1


def check_tela(result):
    r, lines, bad = result["r"], [], 0
    kinds = ("pc", "celular", "empe", "tablet", "larga")
    want = {f"carregando_{k}{w}" for k in kinds for w in ("", "_simples", "_meio", "_pronto")}
    bad += tell(lines, want <= set(result["shots"]), f"a tela de carregamento montou em {len(want)} jeitos (tela; sem foto; começo, meio e fim)")
    lit = {k: tuple(v) for k, v in r["lit"].items()}
    stage = lambda k: k.removeprefix("carregando_").partition("_")[2]
    good = all({"": on == 0, "meio": 0.4 < on / total < 0.6, "pronto": on == total}.get(stage(k), on == 0) for k, (on, total) in lit.items())
    bad += tell(lines, good, f"as letras acendem com o carregamento: apagadas no começo, metade no meio, todas no fim {'' if good else lit}")
    cover = {k: v for k, v in r["cover"].items() if "empe" not in k}
    bad += tell(lines, all(x >= 0.999 and y >= 0.999 for x, y in cover.values()), f"a foto cobre a tela deitada inteira {'' if all(x >= 0.999 and y >= 0.999 for x, y in cover.values()) else cover}")
    bad += tell(lines, r["leftover"] == 0, "nada sobra depois de tirar a tela")
    life = r["life"]
    one = life["pronto"]
    bad += tell(lines, one["guis"] == 2 and one["removed"] == 1, "a nossa entra e a do Roblox sai no mesmo quadro")
    late = one["gone"] - one["readyAt"]
    bad += tell(lines, one["left"] == 0 and late < 1.9, f"título pronto aos {one['readyAt']:.1f} s: a tela sai {late:.2f} s depois")
    bad += tell(lines, one["back"] == 0, "nenhuma letra acesa apaga")
    click = one.get("click") or ["", 1]
    bad += tell(lines, one["sounds"] == 1 and click[0].startswith("rbxassetid://") and click[1] <= 0.5 and r["sounds"] == 0,
                f"o clique das letras: um som só, baixo ({click[1]:.2f}), que vai embora com a tela")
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


# quando quem importa está no quadro (fora daí ele ainda não entrou, já pulou por cima da câmera ou está dentro do bueiro)
ON_SCREEN = {"letreiro": (), "saida": ((0.6, 1.5),), "fuga": ((0, 9),), "casca": ((0.35, 9),), "helicoptero": ((0, 2.05),), "bueiro": ((0, 0.9), (1.65, 9)), "caixa": ((0, 2.07),)}
ON_FOOT = {"letreiro": (), "saida": ((0, 1.2),), "fuga": ((0, 9),), "casca": ((0, 9),), "helicoptero": ((0, 1.45),), "bueiro": (), "caixa": ((0, 2.07),)}


def during(windows, f):
    return any(a <= f["t"] <= b for a, b in windows[f["shot"]])


def in_photo(got):
    """A câmera na foto da tela de carregamento: a menos de 0,1 stud e meio grau, com a mesma lente, a mesma hora e os refletores do letreiro acesos."""
    return bool(got) and got[0] < 0.1 and got[1] < 0.5 and got[2] < 0.1 and got[3] < 0.01 and got[4] == 0


def check_quadros(result):
    r, lines, bad = result["r"], [], 0
    bad += tell(lines, r["err"] is False, f"a corrida dos quadros foi até o fim {r['err'] or ''}")
    names = {"normal": "", "fraco": " (gráficos leves)", "parado": " (menos movimento)", "semPolicia": " (sem policial no mapa e sem terreno ainda)"}
    for mode, label in names.items():
        one = r.get("runs", {}).get(mode) or {}
        if not one.get("made") or "after" not in one:
            bad += tell(lines, False, "a cena monta e vai até o fim" + label)
            continue
        cast, frames = one["actors"], one["frames"]
        cops = [a for k, a in cast.items() if k.startswith("Cop")]
        rob = cast["Robber"]
        good = rob["mask"] and rob["bag"] and rob["run"] and len(cops) == (2 if mode == "fraco" else 3) and all(c["run"] for c in cops)
        bad += tell(lines, good, f"a cena monta em {one['took']:.1f} s: o ladrão de máscara e saco e {len(cops)} policiais{label}")
        if mode == "normal" and not r["crafted"]:
            bad += tell(lines, all(c["uniform"] for c in cops), "os policiais são os do mapa, de farda")
        elif mode != "semPolicia" and r["crafted"]:
            own = [c.get("own") or ["", False, False] for c in cops]
            bad += tell(lines, len({o[0] for o in own}) == len(own) and all(o[1] and o[2] for o in own), f"os policiais são pessoas diferentes, bravas e com a corrida delas pronta{label}: {own}")
            legs = [f["runs"] for f in frames if f["shot"] == "fuga"]
            bad += tell(lines, min(legs) == len(cops), f"na fuga, cada um corre do seu jeito o tempo todo{label} {legs}")
        want = {"Viatura1", "Viatura2", "CascaBanana"} | ({"Helicoptero"} if one["heli"] else set())
        bad += tell(lines, set(one["props"]) == want, f"os modelos da cena chegaram{label}: {', '.join(one['props'])}")
        bad += tell(lines, not one["bad"], f"nada na cena colide, toca ou roda script{label} {one['bad'][:3] or ''}")
        bad += tell(lines, one["lights"] <= (3 if mode == "fraco" else 14), f"{one['lights']} luzes na cena{label}")
        bad += tell(lines, one["doors"] > 0 and abs(one["clock"] - 19.4) < 0.01 and one["night"], f"porta aberta, fim de tarde e as luzes da rua acesas{label}")
        bad += tell(lines, one["quiet"] == [False, True, True], f"das plaquinhas do mundo, só a do nome fica{label} {one['quiet']}")
        inside = [f for f in frames if (mode == "parado" and f["shot"] != "letreiro") or during(ON_SCREEN, f)]
        off = [f for f in inside if not f["star"] or any(abs(f[k][0]) > 0.92 or abs(f[k][1]) > 0.9 or f[k][2] <= 0 for k in ("largo", "empe"))]
        bad += tell(lines, not off, f"quem importa dentro da imagem, deitada e em pé ({len(inside)} instantes){label} " + "; ".join(f"{f['shot']} {f['t']:.2f} {f['largo'][:3]} {f['empe'][:3]}" for f in off[:4]))
        hidden = [f for f in inside if f.get("blocked")]
        bad += tell(lines, len(hidden) <= 3, f"quase nunca tapado pelo mapa ({len(hidden)} de {len(inside)}){label} " + "; ".join(f"{f['shot']} {f['t']:.2f} {f['blocked']}" for f in hidden[:4]))
        stuck = [f for f in frames if f.get("inside")]
        bad += tell(lines, not stuck, f"a câmera nunca entra em nada{label} " + "; ".join(f"{f['shot']} {f['t']:.2f} {f['inside']}" for f in stuck[:4]))
        if mode == "normal":
            path = one["path"]
            bad += tell(lines, path["studs"] > 1000 and not path["hits"], f"os {path['studs']:.0f} studs do caminho da câmera pela rua, sem encostar em nada " + "; ".join(path["hits"][:4]))
        if mode != "parado":
            feet = [f for f in frames if during(ON_FOOT, f) and abs(f.get("floor", 9)) > 0.35]
            bad += tell(lines, not feet, f"o pé no chão do mapa{label} " + "; ".join(f"{f['shot']} {f['t']:.2f} {f.get('floor')}" for f in feet[:4]))
        chase = [f["cops"] for f in frames if f["shot"] == "fuga"]
        bad += tell(lines, min(chase) >= (1 if mode == "fraco" else 2), f"a polícia aparece na fuga o tempo todo {chase}{label}")
        lost = [f for f in frames if f["clouds"] != f["want"] or f["rolls"] != (f["want"] if mode in ("normal", "fraco") else 0)]
        most = max(f["clouds"] for f in frames)
        bad += tell(lines, not lost and most > 0, f"toda a fumaça das contas está no mundo (até {most} nuvens){label} " + "; ".join(f"{f['shot']} {f['t']:.2f} {f['clouds']} de {f['want']}" for f in lost[:4]))
        calls = all(f["siren"] == 1 for f in frames if f["shot"] not in ("letreiro", "caixa")) and all(f["siren"] == 0 for f in frames if f["shot"] == "caixa" and f["t"] > 0.85)
        calls = calls and all(f["siren"] == 0 for f in frames if f["shot"] == "letreiro" and f["t"] < 1.5)
        bad += tell(lines, calls, f"no letreiro, silêncio; da joalheria até ele entrar na loja, uma sirene só{label}")
        bad += tell(lines, one["words"] == 0, f"nada escrito por cima da cena{label}")
        bad += tell(lines, abs(one["spot"][0]) < 0.01 and abs(one["spot"][1] + 0.1) < 0.02 and abs(one["spot"][2] - 34) < 0.01, f"ele sai do bueiro em frente à Pastelaria{label} {one['spot']}")
        dusk = [f for f in frames if abs(f["clock"] - 19.4) > 0.01]
        bad += tell(lines, not dusk, f"é fim de tarde do começo ao fim da cena{label}")
        if mode == "normal":
            start, way, half = one["ease"]
            bad += tell(lines, start < 0.05 * way + 0.02 and 0.15 * way < half < 0.95 * way, f"depois dela, a luz anda aos poucos até a hora do jogo ({start:.2f} h no começo, {half:.2f} no meio, de {way:.2f})")
        if one.get("turn"):
            angles, tail = ([round(a[k] % 360) for a in one["turn"]] for k in (0, 1))
            if mode == "parado":
                bad += tell(lines, len(set(angles)) == len(set(tail)) == len(set(one["lit"])) == 1, f"as hélices ficam paradas e o giroflex não pisca{label} {angles} {tail}")
            else:
                good = len(set(angles)) > 4 and len(set(tail)) > 4 and all(a[2] < 0.02 and a[3] < 0.02 for a in one["turn"]) and True in one["lit"] and False in one["lit"]
                bad += tell(lines, good, f"as hélices giram no eixo delas e o giroflex pisca{label} {angles} {tail}")
        elif mode == "normal":
            bad += tell(lines, False, "o helicóptero apareceu")
        song = one.get("song")
        if mode == "fraco":
            bad += tell(lines, not song, "com o \"Som de fundo\" desligado, a cena não tem música")
        else:
            full = lambda v: v is not None and abs(v - r["volume"]) < 0.01  # o Roblox guarda o volume com menos casas
            good = song and song[0] and full(song[1]) and song[2] and not song[3] and not one.get("songLeft")
            good = good and (full(one.get("ring")) if mode == "normal" else (one.get("fading") or 0) < r["volume"] - 0.01)
            bad += tell(lines, bool(good), f"a música chega com a cena, calada até o Play; {'no fim, o último acorde soa até acabar' if mode == 'normal' else 'cortada, some aos poucos'}, e o som sai da memória{label} {song} {one.get('ring')} {one.get('fading')}")
        a = one["after"]
        bad += tell(lines, not (a["folder"] or a["gui"] or a["doors"] or a["siren"] or a["signs"]) and a["fov"] and a["clock"] and a["night"], f"no fim volta tudo: porta, plaquinhas, hora, luzes, lente e som{label} {a}")
    errors = [e for e in output_errors(result) if "de propósito" not in e]
    bad += tell(lines, not errors, "nada de erro na saída" + "".join("\n        " + e for e in errors[:6]))
    return lines, bad


def check_titulo(result):
    r, lines, bad = result["r"], [], 0
    bad += tell(lines, r["err"] is False, f"a corrida do título foi até o fim {r['err'] or ''}")
    titles = r.get("titles") or {}
    landed = {"primeira": "primeira vez", "emPe": "primeira vez, celular em pé", "celular": "primeira vez, celular deitado", "parada": "primeira vez, menos movimento"}
    for name, label in landed.items():
        one = titles.get(name) or {}
        if "sceneEnd" not in one or "playedAt" not in one:
            bad += tell(lines, False, f"{label}: a cena tocou até o fim {one}")
            continue
        lasts = one["sceneEnd"] - one["sceneAt"]
        bad += tell(lines, one["sceneAtReady"] and one["total"] - 0.1 < lasts < one["total"] + 0.7, f"{label}: a cena já está na tela quando a de carregamento pode sair, e dura {lasts:.1f} s")
        told = one["playedAt"] - one["sceneAt"]
        bad += tell(lines, one["plays"] == 1 and one["base"] - 0.05 < told < one["base"] + 0.4, f"{label}: o servidor é avisado uma vez, no primeiro quadro da loja ({told:.1f} s)")
        bad += tell(lines, not one.get("button"), f"{label}: acaba sem pedir para apertar JOGAR")
        ends = one["endAt"] - one["sceneEnd"]
        bad += tell(lines, one["camera"] == "Custom" and one["free"] and one["screen"] and one["body"] == 0 and one["left"] == 0 and one["siren"] == 0 and ends < 1.6, f"{label}: a câmera, os controles e as telas do jogo voltam e nada sobra ({ends:.1f} s)")
        bad += tell(lines, one["veiled"] > 20 and one.get("locked", 1) == 0 and not one.get("hud"), f"{label}: até lá o boneco de verdade fica escondido e parado, e as telas do jogo fora ({one['veiled']} quadros)")
        if name != "parada":
            shown = one.get("shownAt", 0) - one["sceneAt"] - one["base"]
            bad += tell(lines, 4.45 < shown < 4.8, f"{label}: ele aparece dentro da nuvem de fumaça ({shown:.2f} s depois do primeiro quadro da loja)")
            bad += tell(lines, abs(one.get("landedAt", 0) - one.get("shownAt", 9)) < 0.12, f"{label}: as notas do caminho podem acender assim que ele aparece")
            gap, turn, lens = one.get("eye") or (99, 99, 0)
            bad += tell(lines, gap < 0.15 and turn < 0.5 and abs(lens - 70) < 0.5, f"{label}: a cena acaba na câmera do Roblox (a {gap:.2f} studs e {turn:.2f} graus dela, lente {lens:.0f})")
            bad += tell(lines, 1.6 < one.get("saidEnd", 0) - one.get("saidAt", 9) < 2.6, f"{label}: a legenda fica um instante e sai ({one.get('saidEnd', 0) - one.get('saidAt', 9):.1f} s)")
        low, bar, wide, words, size = one.get("said") or (9e9, 0, 9, "", 0)
        bad += tell(lines, low < bar and wide < 0.95 and words == "Só mais um roubo…" and size >= 16, f"{label}: a legenda fica acima da faixa ({low:.0f} de {bar:.0f}), cabe na largura ({wide:.0%}) e dá para ler ({size:.0f} px)")
        bad += tell(lines, in_photo(one["photo"]) and not one.get("over"), f"{label}: começa na imagem da tela de carregamento, e nem o JOGAR nem o beta aparecem na cena")
    one = titles.get("atrasado") or {}
    late = one.get("sceneEnd", 0) - one.get("bornAt", 0)
    bad += tell(lines, one.get("plays") == 1 and not one.get("button") and 0.4 < late < 0.8 and one["left"] == 0 and one["free"] and one["body"] == 0, f"boneco atrasado: a última imagem espera por ele, e só então vem a nuvem ({late:.2f} s depois de ele nascer)")
    one = titles.get("nunca") or {}
    held = one.get("sceneEnd", 0) - one.get("sceneAt", 0) - one.get("total", 0)
    bad += tell(lines, one.get("plays") == 1 and 1.9 < held < 2.6 and one["left"] == 0 and one["free"] and one["camera"] == "Custom", f"boneco que não nasce: ninguém fica preso (a cena espera {held:.1f} s, prazo de teste 2)")
    one = titles.get("pular") or {}
    bad += tell(lines, one.get("plays") == 1 and one.get("left") == 0 and one["playedAt"] - one.get("sceneAt", -99) < 3.4 and one["siren"] == 0 and one["free"] and one["body"] == 0 and one["camera"] == "Custom", f"Pular na avenida: vai direto para o jogo, uma vez só, sem sobrar nada {'' if 'sceneAt' in one else one}")
    one = titles.get("pularNaBase") or {}
    bad += tell(lines, one.get("plays") == 1 and one.get("left") == 0 and one["veiled"] > 20 and one["free"] and one["body"] == 0 and one["endAt"] - one["sceneAt"] < 5, "Pular já na base: o servidor não é avisado de novo e o boneco aparece")
    one = titles.get("quebrada") or {}
    bad += tell(lines, one.get("plays") == 1 and not one.get("sceneAt") and one["readyAt"] < 0.5 and one.get("button") and one["left"] == 0 and one["body"] == 0, "abertura que não monta: o letreiro com o JOGAR")
    for name, label in {"noMeio": "erro na avenida", "noMeioDaBase": "erro já na base", "comALegenda": "erro com a legenda saindo"}.items():
        one = titles.get(name) or {}
        good = one.get("plays") == 1 and one.get("sceneEnd") and one.get("button", 0) >= one["sceneEnd"] - 0.05 and one["buttonEnd"] - one["button"] > 1 and one["left"] == 0 and one["free"] and one["body"] == 0 and one["camera"] == "Custom" and one["endAt"] - one["sceneEnd"] < 4.5
        good = good and in_photo(one.get("sign"))
        bad += tell(lines, bool(good), f"{label}: cai no letreiro com o JOGAR, que sai sozinho {'' if good else one}")
    one = titles.get("semTerreno") or {}
    bad += tell(lines, one.get("plays") == 1 and one.get("sceneEnd") and not one.get("button") and one["left"] == 0 and one["free"] and one["body"] == 0 and one["camera"] == "Custom", "sem terreno ainda: a cena não depende dele e toca igual")
    one = titles.get("volta") or {}
    bad += tell(lines, one.get("plays") == 1 and not one.get("sceneAt") and one["readyAt"] < 0.5 and one.get("button") and one["left"] == 0 and one["screen"], f"quem já jogou: o letreiro com o JOGAR, pronto em {one.get('readyAt', 9):.2f} s")
    bad += tell(lines, in_photo(one.get("photo")), f"e ele começa na mesma imagem da tela de carregamento {one.get('photo')}")
    when, high, side = one.get("under") or (9, 99, 99)
    bad += tell(lines, when < 0.62 and high < 9 and side < 3, f"no JOGAR, a câmera passa por baixo do letreiro ({when:.2f} s depois, a {high:.1f} do chão e {side:.1f} do meio)")
    one = titles.get("voltaParada") or {}
    bad += tell(lines, one.get("plays") == 1 and in_photo(one.get("photo")) and not one.get("under") and one["left"] == 0 and one["camera"] == "Custom", "com menos movimento, o letreiro fica parado e o JOGAR entra direto")
    seen = {k: v for k, v in titles.items() if v.get("sceneAt")}
    out = {k: (v.get("songAt"), v["sceneAt"], v.get("songFrom")) for k, v in seen.items() if not v.get("songAt") or v["songAt"] - v["sceneAt"] > 0.25 or v["songFrom"] > 0.2}
    bad += tell(lines, len(seen) >= 12 and not out, f"a música começa junto com a cena, no segundo certo, nas {len(seen)} entradas com cena {out or ''}")
    mute = {k: titles.get(k, {}).get("songAfter", 0) for k in ("pular", "pularNaBase", "noMeio")}
    rest = titles.get("primeira", {}).get("songAfter")
    bad += tell(lines, all(v < r["volume"] - 0.01 for v in mute.values()) and rest is not None and abs(rest - r["volume"]) < 0.01, f"quem pula (ou cai num erro) para de ouvir; quem vê até o fim ouve o último acorde {mute} {rest}")
    loose = {k: v["loose"] for k, v in titles.items() if v.get("loose")}
    bad += tell(lines, len(titles) == 15 and not loose, f"a câmera nunca fica solta durante o título, nem se o Roblox a soltar no meio {loose or ''}")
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
    only = next((a[5:] for a in sys.argv if a.startswith("--so=")), None)
    if want_cena and only != "titulo":
        parts.append(("dos quadros da abertura", build_cena(QUADROS), check_quadros))
    if want_cena and only != "quadros":
        parts.append(("do título com a abertura", build_cena(TITULO), check_titulo))
    if "--script" in sys.argv:
        print(parts[0][1])
        return 0
    for name, script, judge in parts:
        one = game_check.run_one(name, script, "180s")
        if one is None:
            return 1
        shots.update(one.get("shots", {}))
        whole[name] = {k: v for k, v in one.items() if k != "shots"}
        if "--dump" in sys.argv:
            with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
                json.dump({"shots": shots, "results": whole}, f, ensure_ascii=False)
        more, worse = judge(one)
        lines, bad = lines + more, bad + worse
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
