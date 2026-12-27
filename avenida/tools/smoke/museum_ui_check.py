#!/usr/bin/env python3
"""
Confere as telas do Museu do Sol (o desafio dos símbolos e a cena em quadrinhos) num servidor do Roblox de verdade.

    python3 avenida/tools/smoke/museum_ui_check.py                 # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/museum_ui_check.py --dump <a.json> # também grava a árvore das telas, para desenhar o estudo de composição

Os módulos são os de avenida/src. No MuseumGame e no Comic.Play, os serviços que só existem na tela de um jogador (teclas, barra das armas, o
jogador, a PlayerGui, remotes) entram como dublês: a conta deles (uma resposta por símbolo, toque duplo, abrir e devolver a barra das armas, fechar
sozinho, tocar, pular, parar com a polícia) é a de verdade. Não exercitado: o dedo num botão, o tamanho numa tela de verdade, a animação de
corrida se mexendo (aqui só se vê que ela foi carregada e está tocando) e o som.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import museum_check  # noqa: E402

CLIENT = os.path.join(game_check.SRC, "StarterPlayer", "StarterPlayerScripts")
FAKES = ("ContextActionService", "ProximityPromptService", "UserInputService", "Players", "Workspace", "ReplicatedStorage")


def with_fakes(module, names, table):
    """O texto de um módulo da tela com os serviços `names` trocados por dublês (_G.<table>.<serviço>)."""
    text = game_check.read(os.path.join(CLIENT, module + ".luau"))
    for name in names:
        old = f'local {name} = game:GetService("{name}")'
        if text.count(old) != 1:
            raise SystemExit(f"o {module} não pega mais o {name} como antes (atualize o museum_ui_check.py)")
        text = text.replace(old, f"local {name} = _G.{table}.{name} :: any")
    return text


def game_source():
    """O MuseumGame com dublês; o Shared continua o de verdade."""
    text = with_fakes("MuseumGame", FAKES, "Fake")
    old = 'local Shared = ReplicatedStorage:WaitForChild("Shared")'
    if text.count(old) != 1:
        raise SystemExit("o MuseumGame não acha mais o Shared como antes")
    return text.replace(old, 'local Shared = game:GetService("ReplicatedStorage"):WaitForChild("Shared")')


def build_script():
    client = [("UISound", game_check.read(os.path.join(CLIENT, "UISound.luau"))),
              ("Skin", game_check.read(os.path.join(CLIENT, "Skin.luau"))),
              ("UIKit", game_check.read(os.path.join(CLIENT, "UIKit.luau"))),
              ("Toy", game_check.read(os.path.join(CLIENT, "Toy.luau"))),
              ("MuseumScreen", game_check.read(os.path.join(CLIENT, "MuseumScreen.luau"))),
              ("Comic", game_check.read(os.path.join(CLIENT, "Comic.luau"))),
              ("MuseumGame", game_source()),
              ("ComicPlay", with_fakes("Comic", ("ContextActionService", "Players"), "FakeComic")),
              ("WorldSigns", game_check.read(os.path.join(CLIENT, "WorldSigns.luau"))),
              ("FX", "return { Sound = function(name) table.insert(_G.Fake.Sounds, name) end }"),
              ("Alarm", "return { IsActive = function() return false end }")]
    game = [(n, t) for n, t in game_check.modules(game_check.GAME) if n in ("Models", "Registry")]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list(client),
        "local TREE = " + game_check.lua_inst(game_check.museum_tree()),
        museum_check.HEAD, museum_check.build_node_source(), BODY,
    ])


BODY = r"""
local Client = makeFolder(ReplicatedStorage, "ClientCheck", CLIENT_SOURCES)
local Config = require(Shared.Config)
local Locale = require(Shared.Locale)
for name in table.clone(Config.Models) do
	if name ~= "MuseuPredio" and name ~= "MuseuReliquia" and name ~= "Viatura" then Config.Models[name] = nil end
end
require(GameFolder.Models).Init()
local M = Config.MuseumUI

local fakeGui = Instance.new("ScreenGui")
fakeGui.Name, fakeGui.Parent = "Check", game:GetService("StarterGui")

---------------------------------------------------------------------
-- a árvore da tela em JSON (o estudo de composição é desenhado fora daqui)
---------------------------------------------------------------------
local function hex(c) return c:ToHex() end
local function dump(o)
	local n = { class = o.ClassName, name = o.Name, children = {} }
	if o:IsA("GuiObject") then
		n.pos = { o.Position.X.Scale, o.Position.X.Offset, o.Position.Y.Scale, o.Position.Y.Offset }
		n.size = { o.Size.X.Scale, o.Size.X.Offset, o.Size.Y.Scale, o.Size.Y.Offset }
		n.anchor = { o.AnchorPoint.X, o.AnchorPoint.Y }
		n.bg, n.bgT, n.rot, n.z, n.visible, n.order = hex(o.BackgroundColor3), o.BackgroundTransparency, o.Rotation, o.ZIndex, o.Visible, o.LayoutOrder
		if o:IsA("TextLabel") or o:IsA("TextButton") then n.text, n.color = o.Text, hex(o.TextColor3) end
	elseif o:IsA("UICorner") then n.r = { o.CornerRadius.Scale, o.CornerRadius.Offset }
	elseif o:IsA("UIStroke") then n.color, n.w, n.mode = hex(o.Color), o.Thickness, o.ApplyStrokeMode.Name
	elseif o:IsA("UIGradient") then
		local k = o.Color.Keypoints
		n.a, n.b = hex(k[1].Value), hex(k[#k].Value)
	elseif o:IsA("UIAspectRatioConstraint") then n.ratio = o.AspectRatio
	elseif o:IsA("UIListLayout") then n.pad = o.Padding.Offset end
	for _, c in o:GetChildren() do
		if c:IsA("GuiObject") or c:IsA("UIComponent") then table.insert(n.children, dump(c)) end
	end
	return n
end

local ok, err = pcall(function()
	-- 1) a tela do desafio
	local Screen = require(Client.MuseumScreen)
	local pressed = {}
	local s = Screen.Build(fakeGui, function(key) table.insert(pressed, key) end)
	r.buttons, r.names, r.symbols = #s.Buttons, {}, {}
	for i, b in s.Buttons do
		local text = b:FindFirstChildWhichIsA("TextLabel")
		r.names[i] = text and text.Text or ""
		r.symbols[i] = b:FindFirstChild("Symbol") and b.Symbol:GetAttribute("Symbol") or 0
		-- a silhueta de cada símbolo sem a cor: quantas peças, tamanhos e giros
		local shape = {}
		for _, p in b.Symbol:GetChildren() do
			if p:IsA("Frame") then table.insert(shape, ("%.2f,%.2f,%.2f,%d"):format(p.Size.X.Scale, p.Size.Y.Scale, p.UICorner.CornerRadius.Scale, p.Rotation)) end
		end
		r.shapes = r.shapes or {}
		r.shapes[i] = table.concat(shape, ";")
	end
	s.SetStep(1, 4, 3) s.SetStep(2, 4, 1) s.SetStep(3, 4, 4)
	s.SetTime(9.2, 16)
	s.SetKeys("keyboard")
	r.target = s.Root.Target.Symbol:GetAttribute("Symbol")
	r.targets = 0
	for _, c in s.Root.Target:GetChildren() do if c.Name == "Symbol" then r.targets += 1 end end
	r.marks = {}
	for i = 1, 4 do local m = s.Root.Marks["Mark" .. i]:FindFirstChild("Symbol") r.marks[i] = m and m:GetAttribute("Symbol") or 0 end
	r.secs, r.bar = s.Root.Seconds.Text, s.Root.Time.Fill.Size.X.Scale
	local function hintCount() local n = 0 for _, b in s.Buttons do for _, c in b:GetChildren() do if c.Name == "KeyHint" then n += 1 end end end return n end
	r.hintsKeyboard = hintCount()
	s.Press(2)
	task.wait(0.5)
	out.screen = dump(s.Root)
	s.SetKeys("gamepad") r.hintsPad = hintCount()
	s.SetKeys("touch") r.hintsTouch = hintCount()
	s.SetTime(-3, 16) r.zero = s.Root.Seconds.Text
	s.Win() s.Fail()
	s.Root:Destroy()
	-- os textos cabem nos dois idiomas: contados pelo TextService, no tamanho da tela de referência
	local TextService = game:GetService("TextService")
	r.long = {}
	for _, lang in { "pt", "en" } do
		local t = require(Shared.Strings)[lang]
		for key, box in { MUSEUM_TITLE = { 520, 32 }, MUSEUM_HINT = { 520, 20 }, MUSEUM_COMIC = { 438, 42 }, MUSEUM_SYMBOL_1 = { 100, 22 }, MUSEUM_SYMBOL_2 = { 100, 22 }, MUSEUM_SYMBOL_3 = { 100, 22 }, MUSEUM_SYMBOL_4 = { 100, 22 } } do
			local size = TextService:GetTextSize(t[key], box[2] * 0.8, Enum.Font.FredokaOne, Vector2.new(9999, 999))
			if size.X > box[1] then table.insert(r.long, lang .. " " .. key .. " " .. size.X) end
		end
	end

	-- 2) a cena em quadrinhos, com um corpo de verdade
	local Comic = require(Client.Comic)
	local folder = ReplicatedStorage.Models3D
	local rig = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	rig.Parent = Workspace
	rig:PivotTo(CFrame.new(300, 50, 80) * CFrame.Angles(0, 1, 0))
	local scenes = Comic.Build(fakeGui, { Place = folder.MuseuPredio, Prize = folder.MuseuReliquia, Police = folder.Viatura }, rig)
	r.panels = #scenes.Panels
	out.comic = dump(scenes.Root)
	out.scenes = {}
	for i, p in scenes.Panels do
		local view = p.Back.Scene
		local world = view:FindFirstChildOfClass("WorldModel")
		local cam = view.CurrentCamera
		local scene = { fov = cam.FieldOfView, cam = { cam.CFrame:GetComponents() }, parts = {}, models = {}, ambient = hex(view.Ambient) }
		for _, c in world:GetChildren() do
			if c:IsA("BasePart") then
				table.insert(scene.parts, { size = { c.Size.X, c.Size.Y, c.Size.Z }, cf = { c.CFrame:GetComponents() }, color = hex(c.Color) })
			elseif c:FindFirstChildOfClass("Humanoid") then
				scene.rig = {}
				for _, d in c:GetDescendants() do
					if d:IsA("BasePart") and d.Transparency < 1 then
						table.insert(scene.rig, { name = d.Name, size = { d.Size.X, d.Size.Y, d.Size.Z }, cf = { d.CFrame:GetComponents() }, color = hex(d.Color), prize = d:FindFirstAncestor("MuseuReliquia") ~= nil })
					end
				end
				local root = c.HumanoidRootPart
				local low = math.huge
				for _, d in c:GetDescendants() do if d:IsA("BasePart") and d.Transparency < 1 then low = math.min(low, d.Position.Y - d.Size.Y / 2) end end
				r.rig = { look = root.CFrame.LookVector.Z, low = low, x = root.Position.X, scripts = c:FindFirstChildWhichIsA("LuaSourceContainer", true) ~= nil }
				local bag = c:FindFirstChild("MuseuReliquia")
				r.rigBag = bag ~= nil and (bag:GetBoundingBox().Position - c.UpperTorso.Position).Z
			else
				table.insert(scene.models, { name = c.Name, cf = { c:GetPivot():GetComponents() } })
				-- onde as peças caíram de verdade (o pivô sozinho não mostra um modelo enterrado no chão)
				local low, high = math.huge, -math.huge
				for _, d in c:GetDescendants() do
					if d:IsA("BasePart") and d.Transparency < 1 then
						local box, size = d.CFrame, d.Size / 2
						local half = math.abs(box.RightVector.Y) * size.X + math.abs(box.UpVector.Y) * size.Y + math.abs(box.LookVector.Y) * size.Z
						low, high = math.min(low, box.Y - half), math.max(high, box.Y + half)
					end
				end
				r.spans = r.spans or {}
				r.spans[c.Name] = { low, high }
			end
			-- tudo que tem de aparecer está dentro do que a câmera vê
		end
		out.scenes[i] = scene
	end
	r.archivable = rig.Archivable
	scenes.Root:Destroy()
	local noRig = Comic.Build(fakeGui, { Place = folder.MuseuPredio, Prize = folder.MuseuReliquia, Police = folder.Viatura }, nil)
	r.noRig = #noRig.Panels == 3
	noRig.Root:Destroy()
	rig:Destroy()

	-- 3) o MuseumGame com dublês
	local sent, binds, eventFn, stateFn = {}, {}, nil, nil
	-- as mãos ocupadas: o atributo que tira a barra das armas (WeaponBar) enquanto a tela do golpe usa as teclas de 1 a 4
	local marks = Instance.new("Folder")
	local function busy() return marks:GetAttribute("HandsBusy") == true end
	local playerGui = Instance.new("Folder")
	playerGui.Name, playerGui.Parent = "FakePlayerGui", ReplicatedStorage
	local museum, relic = Instance.new("Model"), Instance.new("Model")
	relic.Name, relic.Parent = "Relic", museum
	local mask = Instance.new("Part") mask.Parent = relic
	local none = { Connect = function() return { Disconnect = function() end } end }
	local prompts = { Enabled = true }
	local fakeRemotes = {
		Event = { OnClientEvent = { Connect = function(_, fn) eventFn = fn end } },
		State = { OnClientEvent = { Connect = function(_, fn) stateFn = fn end } },
		HeistKey = { FireServer = function(_, step, key) table.insert(sent, { step, key }) end },
	}
	fakeRemotes.WaitForChild = function(self, name) return self[name] end
	_G.Fake = {
		Sounds = {},
		ContextActionService = {
			BindActionAtPriority = function(_, name, fn) binds[name] = fn end,
			UnbindAction = function(_, name) binds[name] = nil end,
		},
		ProximityPromptService = prompts,
		UserInputService = { GetLastInputType = function() return Enum.UserInputType.Keyboard end, TouchEnabled = false, KeyboardEnabled = true, LastInputTypeChanged = none },
		Players = { LocalPlayer = { WaitForChild = function() return playerGui end, SetAttribute = function(_, k, v) marks:SetAttribute(k, v) end, GetAttribute = function(_, k) return marks:GetAttribute(k) end } },
		Workspace = { WaitForChild = function() return { WaitForChild = function() return museum end } end,
			GetServerTimeNow = function() return workspace:GetServerTimeNow() end },
		ReplicatedStorage = { WaitForChild = function(_, name) return if name == "Remotes" then fakeRemotes else nil end },
	}
	require(Client.MuseumGame).Start()
	local function step(n, key, left) eventFn("MuseumStep", { step = n, total = 4, key = key, left = left or 16, seconds = 16 }) end
	local function press(code) local fn = binds.AvenidaMuseumKeys if fn then fn("", Enum.UserInputState.Begin, { KeyCode = code }) end end
	local function windows() return #playerGui:GetChildren() end
	step(1, 2)
	r.opened = windows() == 1 and busy() and prompts.Enabled == false and binds.AvenidaMuseumKeys ~= nil
	press(Enum.KeyCode.Two)
	r.tooSoon = #sent == 0
	task.wait(M.Accept + 0.05)
	press(Enum.KeyCode.Two)
	press(Enum.KeyCode.Two)
	r.once = #sent == 1 and sent[1][1] == 1 and sent[1][2] == 2
	step(2, 4)
	press(Enum.KeyCode.Two) -- o segundo toque de um toque duplo, já com o símbolo novo na tela
	r.doubleTap = #sent == 1
	task.wait(M.Accept + 0.05)
	press(Enum.KeyCode.ButtonA)
	r.pad = #sent == 2 and sent[2][1] == 2 and sent[2][2] == 4
	eventFn("MuseumEnd", { reason = "won" })
	r.released = not busy() and prompts.Enabled == true and binds.AvenidaMuseumKeys == nil
	task.wait(0.4)
	r.closed = windows() == 0
	-- lixo e fim sem tela não abrem nem quebram nada
	eventFn("MuseumEnd", { reason = "wrong" }) eventFn("MuseumStep", { step = 1 }) eventFn("MuseumStep", "x") eventFn("Outro", nil)
	step(1, 9)
	r.junk = windows() == 0 and not busy()
	-- errar; outro golpe logo depois
	step(1, 1) eventFn("MuseumEnd", { reason = "wrong" })
	r.wrongReleased = not busy() and binds.AvenidaMuseumKeys == nil
	step(1, 3)
	r.again = busy() and binds.AvenidaMuseumKeys ~= nil
	task.wait(M.Close + 0.3)
	r.againStays = windows() == 1 and busy()
	step(1, 4) -- golpe novo sem o fim do outro
	task.wait(0.1)
	r.restarted = windows() == 1 and busy() and binds.AvenidaMuseumKeys ~= nil
	eventFn("MuseumEnd", { reason = "knocked" })
	task.wait(0.1)
	-- o servidor some: a tela fecha sozinha
	step(1, 1, 0.2)
	task.wait(0.2 + M.Grace + 0.5)
	r.alone = windows() == 0 and not busy() and prompts.Enabled == true
	-- a máscara do pedestal: some só para quem a levou
	local now = workspace:GetServerTimeNow()
	stateFn({ Cooldowns = { MuseuSol = now + 6 } })
	r.failKeeps = mask.LocalTransparencyModifier == 0
	stateFn({ Cooldowns = { MuseuSol = now + 125 } })
	local late = Instance.new("Part") late.Parent = relic
	r.taken = mask.LocalTransparencyModifier == 1 and late.LocalTransparencyModifier == 1
	stateFn({ Cooldowns = {} })
	r.back = mask.LocalTransparencyModifier == 0 and late.LocalTransparencyModifier == 0
	-- o Museu inteiro apagado de longe (o ModelCull, nos gráficos leves): a máscara levada enquanto isso continua sumida quando ele volta
	local function fold(on)
		for _, p in { mask, late } do p.LocalTransparencyModifier = if on then 1 else 0 end
		museum:SetAttribute("Folded", if on then true else nil)
		task.wait()
	end
	fold(true)
	stateFn({ Cooldowns = { MuseuSol = now + 125 } })
	fold(false)
	r.farTaken = mask.LocalTransparencyModifier == 1 and late.LocalTransparencyModifier == 1
	fold(true)
	stateFn({ Cooldowns = {} })
	r.farDark = mask.LocalTransparencyModifier == 1
	fold(false)
	r.farBack = mask.LocalTransparencyModifier == 0 and late.LocalTransparencyModifier == 0
	playerGui:Destroy()

	-- 4) o Comic.Play com um jogador falso: monta, o corpo corre, acaba sozinho, Pular, polícia
	local body = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	local animate = body:FindFirstChild("Animate")
	if not animate then
		animate = Instance.new("Folder") animate.Name = "Animate"
		local run = Instance.new("StringValue") run.Name, run.Parent = "run", animate
		local a = Instance.new("Animation") a.Name, a.AnimationId, a.Parent = "RunAnim", Config.Animations.Guard.Run, run
		animate.Parent = body
	end
	body.Parent = Workspace
	body:PivotTo(CFrame.new(300, 60, 80))
	local screen = Instance.new("Folder")
	screen.Name, screen.Parent = "FakeScreen", game:GetService("StarterGui")
	local chased, skip, ends = false, nil, 0
	_G.FakeComic = {
		Players = { LocalPlayer = { Character = body, GetAttribute = function() return chased end, WaitForChild = function() return screen end } },
		ContextActionService = { BindActionAtPriority = function(_, _, fn) skip = fn end, UnbindAction = function() skip = nil end },
	}
	local Play = require(Client.ComicPlay).Play
	local function done() ends += 1 end
	r.played = Play("MuseuSol", done)
	local gui = screen:FindFirstChild("AvenidaComic")
	r.shown = gui ~= nil and gui.Enabled and skip ~= nil
	local animator = gui and gui:FindFirstChildWhichIsA("Animator", true)
	local tracks = if animator then animator:GetPlayingAnimationTracks() else {}
	-- o id vem do script Animate do corpo, que pode escrever o mesmo número de outro jeito (http://…?id=)
	local id = #tracks == 1 and string.match(tracks[1].Animation.AnimationId, "%d+$")
	r.runs = id == string.match(Config.Animations.Guard.Run, "%d+$") and tracks[1].Looped
	r.runInfo = { animate = animate.ClassName, animator = animator ~= nil, tracks = #tracks, id = #tracks > 0 and tracks[1].Animation.AnimationId, looped = #tracks > 0 and tracks[1].Looped }
	r.oneAtATime = Play("MuseuSol", done) == false
	task.wait(Config.Comic.Seconds + 0.4)
	r.endsAlone = ends == 1 and #screen:GetChildren() == 0 and skip == nil
	Play("MuseuSol", done)
	if skip then skip("", Enum.UserInputState.Begin) end
	r.skips = ends == 2 and #screen:GetChildren() == 0 and skip == nil
	Play("MuseuSol", done)
	local beat = Workspace:FindFirstChild("Police") or Instance.new("Folder")
	beat.Name, beat.Parent = "Police", Workspace
	local officer = Instance.new("Model")
	officer:SetAttribute("IsPolice", true)
	local badge = Instance.new("Part") badge.Anchored, badge.CFrame, badge.Parent = true, CFrame.new(310, 60, 80), officer
	officer.Parent = beat
	task.wait(0.6)
	r.policeStops = ends == 3 and #screen:GetChildren() == 0 and Play("MuseuSol", done) == false
	officer:Destroy()
	chased = true
	r.chased = Play("MuseuSol", done) == false
	chased = false
	r.shopNo = Play("Posto", done) == false and ends == 3
	screen:Destroy() body:Destroy()

	-- 5) a placa "Reabre em" do museu (WorldSigns), com o prédio do gerador de agora
	buildNode(TREE, Workspace)
	local Signs = require(Client.WorldSigns)
	Signs.SetSnapshot({ Cooldowns = { MuseuSol = workspace:GetServerTimeNow() + 102 } })
	Signs.Start()
	local register = Workspace.BigHeists.MuseuSol.Register
	local sign = register:FindFirstChild("ReopenSign")
	local text = sign and sign:FindFirstChildWhichIsA("TextLabel", true)
	r.sign = sign ~= nil and sign.Enabled and text.Text or ""
	r.signAbove = sign ~= nil and register.Position.Y + sign.StudsOffsetWorldSpace.Y
end)
r.err = if ok then false else tostring(err)
fakeGui:Destroy()
Client:Destroy()
return HttpService:JSONEncode(out)
"""


def museum_top():
    """A altura (studs) do ponto mais alto da máscara no pedestal."""
    import museum  # o builder já está no sys.path (museum_tree)

    return museum.RELIC_AT[1] + 2.2


def check(result):
    lines, bad = [], 0

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    r = result["r"]
    row(not r.get("err"), f"as telas montam sem erro {r.get('err') or ''}")
    shapes = r.get("shapes") or []
    row(r.get("buttons") == 4 and r.get("symbols") == [1, 2, 3, 4] and all(r.get("names") or [""]) and len(set(shapes)) == 4,
        f"quatro botões com nome, e as quatro silhuetas são diferentes sem contar a cor ({r.get('names')})")
    row(r.get("target") == 4 and r.get("targets") == 1 and r.get("marks") == [3, 1, 0, 0], f"o símbolo da vez troca e os já acertados ficam marcados ({r.get('marks')})")
    row(r.get("secs") == "10 s" and abs(r.get("bar", 0) - 9.2 / 16) < 0.001 and r.get("zero") == "0 s", f"o tempo aparece em número e na barra ({r.get('secs')})")
    row(r.get("hintsKeyboard") == 4 and r.get("hintsPad") == 4 and r.get("hintsTouch") == 0, "a legenda das teclas troca com o teclado, o controle e o toque")
    row(r.get("long") == [], f"os textos cabem em português e em inglês {r.get('long')}")
    g = r.get("rig") or {}
    row(r.get("panels") == 3 and r.get("noRig") is True, "a cena tem três quadros, também sem o corpo do jogador")
    row(g.get("look", 0) > 0.8 and abs(g.get("low", 9)) < 0.35 and not g.get("scripts") and -2 < (r.get("rigBag") or 0) < -0.3,
        f"o jogador foge na direção de quem olha, em pé no chão, com a máscara nas costas ({g}, máscara {r.get('rigBag')})")
    spans = r.get("spans") or {}
    with open(os.path.join(game_check.AVENIDA, "art", "blender", "out", "models.json"), encoding="utf-8") as f:
        wanted = {m["name"]: (m["min"][1], m["max"][1]) for m in json.load(f) if m["name"] in ("MuseuPredio", "Viatura", "MuseuReliquia")}
    row(set(spans) == set(wanted) and all(abs(spans[n][i] - wanted[n][i]) < 0.25 for n in wanted for i in (0, 1)),
        f"o museu e a viatura aparecem em cima do chão, não enterrados ({ {n: [round(v, 2) for v in s] for n, s in spans.items()} })")
    row(re.fullmatch(r"Reabre em 1:[0-4]\d|Reopens in 1:[0-4]\d", r.get("sign") or "") is not None and (r.get("signAbove") or 0) > museum_top(),
        f"o museu fechado mostra a placa com o tempo, acima da máscara ({r.get('sign')}, altura {r.get('signAbove')})")
    for key, text in (
        ("played", "a cena toca no primeiro golpe"),
        ("shown", "e aparece, com o Pular ligado"),
        ("runs", f"o corpo do jogador está com a animação de corrida tocando ({r.get('runInfo')})"),
        ("oneAtATime", "uma cena por vez"),
        ("endsAlone", "ela acaba sozinha, some da tela e avisa uma vez"),
        ("skips", "Pular fecha na hora"),
        ("policeStops", "policial perto fecha a cena no meio e não deixa outra abrir"),
        ("chased", "perseguido não vê a cena"),
        ("shopNo", "loja comum não abre a cena"),
        ("opened", "o primeiro símbolo abre a tela, esconde a barra das armas e os botões de E e liga as teclas"),
        ("tooSoon", "um símbolo que acabou de aparecer ainda não aceita resposta"),
        ("once", "uma resposta por símbolo, mesmo apertando duas vezes"),
        ("doubleTap", "o segundo toque de um toque duplo não responde o símbolo seguinte"),
        ("pad", "o controle responde (A = estrela)"),
        ("released", "vencer devolve a barra das armas, os botões de E e as teclas na hora"),
        ("closed", "e a tela fecha"),
        ("junk", "aviso inválido não abre nem quebra nada"),
        ("wrongReleased", "errar devolve tudo na hora"),
        ("again", "um golpe novo logo depois de errar abre normal"),
        ("againStays", "e a tela antiga, ao fechar, não fecha a nova nem devolve a barra das armas"),
        ("restarted", "golpe novo sem o fim do anterior: uma tela só"),
        ("alone", "sem notícia do servidor, a tela fecha sozinha e devolve tudo"),
        ("failKeeps", "quem falhou continua vendo a máscara no pedestal"),
        ("taken", "quem levou a máscara não a vê no pedestal"),
        ("back", "e ela volta quando o museu reabre"),
        ("farTaken", "gráficos leves: levada com o Museu apagado de longe, a máscara continua sumida quando ele volta"),
        ("farDark", "e, com ele apagado, nada acende sozinho"),
        ("farBack", "e reabrindo de longe ela volta junto com ele"),
    ):
        row(r.get(key) is True, text)
    errors = [q for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Comic|Models|Museum)", q["text"])]
    row(not errors, f"o Output fica sem erro nem aviso {[q['text'][:200] for q in errors[:4]]}")
    return lines, bad


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    result = game_check.run_one("das telas do museu", script, "120s")
    if result is None:
        return 1
    if "--dump" in sys.argv:
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump(result, f)
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
