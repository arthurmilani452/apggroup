#!/usr/bin/env python3
"""
Confere a CORRIDA DO CAMBURÃO na tela de cada um (StarterPlayerScripts/RaceScreen e RaceFX) num servidor do Roblox de verdade (Open Cloud).

    python3 avenida/tools/smoke/corrida_tela_check.py                 # confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/corrida_tela_check.py --contas        # só as contagens (ou --cenas: só as cenas)
    python3 avenida/tools/smoke/corrida_tela_check.py --cenas --modelos  # as cenas com os modelos de verdade, carregados pelos IDs do Config
    python3 avenida/tools/smoke/corrida_tela_check.py --dump ui.json  # também grava a árvore das telas (a foto de estudo é desenhada dela)
    python3 avenida/tools/smoke/corrida_tela_check.py --script        # só escreve o script

O servidor é o Game/Race de verdade, com os corredores e o relógio de mentira do corrida_check. Cada pessoa tem a sua cópia dos módulos da tela, o seu
tamanho de tela e as suas mãos (dois celulares com toque, um computador com teclado e quem entra no meio da corrida): a placa, o cartão, o 3, 2, 1 e o
cronômetro têm de mostrar o mesmo segundo para todos, com um aviso grande de cada vez, e o resto da tela tem de voltar por qualquer motivo que a corrida
acabe. Na segunda volta os pórticos, a capivara e a placa usam dublês com os rótulos dos modelos do Blender.
AS CENAS (RaceScene) rodam num servidor à parte: cada uma tem de começar, acabar e devolver a câmera, os controles, o boneco e a tela, também com o
PULAR, com a pessoa caindo no meio, com um erro no meio e com "menos movimento".
Não exercitado: o dedo num botão, o som e o desenho na tela de um aparelho de verdade.
"""
import json
import re
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import cenas_check  # noqa: E402
import corrida_check  # noqa: E402
import game_check  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402

MODELS = ("PorticoLargada", "PorticoChegada", "CapivaraJuiza", "CronometroPlaca")  # os que ganham dublê na segunda volta
REAL = ("PorticoLargada", "PorticoChegada", "CapivaraJuiza", "PomboFotografo", "PeruaCorrida", "Podio", "MedalhaOuro", "MedalhaPrata", "MedalhaBronze", "TenisOuro", "FitaChegada")
MARK = "	-- 1) quem entra e quem não entra"  # daqui para cima, no corrida_check: os dublês, os corredores e o relógio


PARTS = ("contas", "cenas")


def client_source(name):
    text = cenas_check.client_source(name)
    if name == "RaceScreen":
        text = screens_check.swap(text, 'ReplicatedStorage:WaitForChild("Remotes")', "(_G.Tela.Remotes :: any)", name)
    return text


def sign_tree():
    """A CronometroPlaca montada agora pelo gerador (builder/corrida.py)."""
    sys.path.insert(0, os.path.join(game_check.AVENIDA, "builder"))
    import corrida

    return corrida.build()


def templates():
    """{modelo: {peça: centro}} do models.json, em Luau: os dublês dos modelos do Blender."""
    with open(os.path.join(game_check.AVENIDA, "art", "blender", "out", "models.json"), encoding="utf-8") as f:
        rows = {r["name"]: r for r in json.load(f)}
    out = []
    for name in MODELS:
        parts = ", ".join(f"[{json.dumps(p)}] = Vector3.new({c[0]}, {c[1]}, {c[2]})" for p, c in sorted(rows[name]["part_centers"].items()))
        out.append(f"{name} = {{ {parts} }}")
    return "{ " + ", ".join(out) + " }"


def box(name):
    """A caixa do modelo no desenho do Blender (models.json): { menor canto, maior canto, quantas peças }."""
    with open(os.path.join(game_check.AVENIDA, "art", "blender", "out", "models.json"), encoding="utf-8") as f:
        row = next(r for r in json.load(f) if r["name"] == name)
    corners = ", ".join("Vector3.new(" + ", ".join(str(v) for v in row[k]) + ")" for k in ("min", "max"))
    return "{ " + corners + f", {sum(1 for p in row['part_centers'] if p != 'Pivot')} }}"


def build_script(what):
    sources = dict(corrida_check.game_sources())
    wanted = dict(game_check.modules(game_check.GAME))
    for name in ("Models", "Swaps"):
        sources[name] = wanted[name]
    names = screens_check.with_needs(("RaceScreen", "RaceFX", "RaceScene", "WeaponBar", "AttackInput"))
    server = corrida_check.SERVER
    assert server.count(MARK) == 1, "o corrida_check.py mudou de lugar o começo da parte 1"
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(sorted(sources.items())),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, client_source(n)) for n in names]),
        "local TREE = " + game_check.lua_inst(sign_tree()),
        "local TEMPLATES = " + templates(),
        game_check.default_data(),
        museum_check.HEAD.replace(', Workspace:FindFirstChild("BigHeists")', ""), museum_check.build_node_source(), DUMP,
        "local SCENES = " + ("true" if what == "cenas" else "false"),
        "local REAL_MODELS = " + ("true" if what == "cenas" and "--modelos" in sys.argv else "false"),
        "local REAL = { " + ", ".join(f"{n} = {box(n)}" for n in REAL) + " }",
        server[:server.index(MARK)] + RIG + (SCENES if what == "cenas" else LAPS), "return answer_(out)",
    ])


# a árvore da tela em JSON (a do screens_check); press = a função que cada botão recebeu
DUMP = "local press = setmetatable({}, { __mode = \"k\" })\nlocal TextService = game:GetService(\"TextService\")\nlocal AssetIds = require(Shared.AssetIds)\n" + cenas_check._tree() + "\nout.shots = {}\nlocal tidy = round\n"

RIG = r"""
	---------------------------------------------------------------------
	-- as telas: cada pessoa com a cópia dela dos módulos, o tamanho de tela e as mãos
	---------------------------------------------------------------------
	local lap = 1 -- a volta da vez
	local function signal()
		local s = { list = {}, waiting = {} }
		function s:Connect(fn)
			local key = {}
			s.list[key] = fn
			return { Disconnect = function() s.list[key] = nil end }
		end
		s.Once = s.Connect
		function s:Fire(...)
			local asleep = s.waiting
			s.waiting = {}
			for _, fn in table.clone(s.list) do fn(...) end
			for _, thread in asleep do task.spawn(thread, ...) end
		end
		function s:Wait() table.insert(s.waiting, coroutine.running()) return coroutine.yield() end
		return s
	end
	for _, name in { "Map", "Plots", "Shops", "Pedestrians" } do -- o lugar publicado sai da frente (só nesta sessão de teste)
		local old = Workspace:FindFirstChild(name)
		if old then old.Parent = nil end
	end
	local camera = Instance.new("Camera")
	camera.CameraType, camera.Parent = Enum.CameraType.Custom, Workspace
	Workspace.CurrentCamera = camera
	for name in table.clone(Config.Models) do if not (REAL_MODELS and REAL[name]) then Config.Models[name] = nil end end
	require(GameFolder.Models).Init()
	-- o rótulo de uma peça: o modelo do Blender traz a cor no nome (Corpo_FF7C30)
	local function named(d, label) return (string.match(d.Name, "^(.-)_%x%x%x%x%x%x") or d.Name) == label end
	local Locale = require(Shared.Locale)
	Locale.Set("pt")
	local screens = {}
	local plainFire = Registry.Remotes.Event.FireClient
	-- a câmera desta sessão é uma só: cada tela guarda a dela de um quadro para o outro
	local function eyes(c, fn)
		_G.Tela = c.tela
		camera.CameraType, camera.FieldOfView, camera.CFrame = c.cam[1], c.cam[2], c.cam[3]
		fn()
		c.cam = { camera.CameraType, camera.FieldOfView, camera.CFrame }
	end
	Registry.Remotes.Event.FireClient = function(self, who, kind, data)
		plainFire(self, who, kind, data)
		local c = who.screen
		if not c then return end
		eyes(c, function()
			if kind == "RaceStart" then camera.CFrame = CFrame.lookAt(Vector3.new(500, 60, 90), Vector3.new(900, 0, 0)) end -- a câmera de antes, olhando para outro lado
			c.told[kind], c.data[kind] = clock, data
			c.heard:Fire(kind, HttpService:JSONDecode(HttpService:JSONEncode(data))) -- pela rede vai uma cópia
			if kind == "RaceStart" then c.face = { camera.CFrame.LookVector.X, camera.CFrame.Position.X - at(who).X } end
		end)
	end
	local snapshot = { Wallet = 8000, Vault = 1250, VaultCap = 20000, Income = 32, House = 2, Fence = 1, Farm = 3, Treadmill = { Tier = 1, Level = 10, Bar = 10 }, Stamina = 2, Pistons = { Ferro = 1 },
		Decoders = { Comum = 3, Raro = 1 }, Parts = 14, Blueprints = {}, Weapons = { Soco = 1, Chinelo = 2, TacoMadeira = 1 }, Escape = { Smoke = 2, Banana = 0, Skate = false }, Security = 3,
		ProtectedUntil = 0, ShieldLeft = 0, Cooldowns = {}, Tutorial = Config.Tutorial.Steps + 1, PlotIndex = 1 }

	local function screen(p, o)
		local gui, bag = Instance.new("Folder"), Instance.new("Folder")
		gui.Name, gui.Parent = "Tela_" .. p.Name, game:GetService("StarterGui")
		local c = { p = p, gui = gui, beat = signal(), heard = signal(), view = Vector2.new(o.w, o.h), asked = {}, toasts = {}, sounds = {}, binds = {}, bottom = 0, bottoms = 0, trail = {}, touch = o.touch == true,
			cam = { Enum.CameraType.Custom, 70, CFrame.lookAt(Vector3.new(0, 10, 0), Vector3.new(-10, 6, 0)) }, told = {}, data = {}, steps = {}, ran = -math.huge }
		p.WaitForChild = function(_, name) return if name == "Backpack" then bag else gui end
		p.FindFirstChild = p.WaitForChild
		p.FindFirstChildOfClass = function(_, class) return if class == "Backpack" then bag else nil end
		p.CharacterAdded = signal()
		p:SetAttribute("Tutorial", Config.Tutorial.Steps + 1)
		-- os controles do Roblox (PlayerModule): um dublê que só conta se estão ligados
		local keys = Instance.new("ModuleScript")
		keys.Name = "PlayerModule"
		keys.Source = "local keys = { On = true } function keys:Enable() keys.On = true end function keys:Disable() keys.On = false end return { GetControls = function() return keys end }"
		keys.Parent = gui
		c.keys = require(keys):GetControls()
		local remotes = { Event = { OnClientEvent = c.heard }, Race = { FireServer = function(_, what, value)
			table.insert(c.asked, what)
			if what == "Dash" then Race.Push(p, value) else Race[what](p) end
		end } }
		remotes.WaitForChild = function(_, name) return remotes[name] or { FireServer = function() end, OnClientEvent = signal() } end
		c.input = { TouchEnabled = c.touch, KeyboardEnabled = not c.touch, MouseEnabled = not c.touch, GamepadEnabled = false, PreferredInput = if c.touch then Enum.PreferredInput.Touch else Enum.PreferredInput.KeyboardAndMouse,
			InputBegan = signal(), InputEnded = signal(), InputChanged = signal(), GetFocusedTextBox = function() return nil end,
			GetLastInputType = function() return c.hand or (if c.touch then Enum.UserInputType.Touch else Enum.UserInputType.Keyboard) end, GetPropertyChangedSignal = function() return signal() end }
		c.tela = {
			Players = { LocalPlayer = p, GetPlayers = function() return table.clone(people) end, PlayerAdded = signal(), PlayerRemoving = signal(),
				GetPlayerFromCharacter = function(_, m) for _, q in people do if q.Character == m then return q end end return nil end,
				GetPlayerByUserId = function(_, id) for _, q in people do if q.UserId == id then return q end end return nil end },
			GuiService = { ReducedMotionEnabled = false, SelectedObject = nil, TouchControlsEnabled = true, GetGuiInset = function() return Vector2.new(0, 58) end, IsTenFootInterface = function() return false end, GetPropertyChangedSignal = function() return signal() end },
			UserInputService = c.input,
			RunService = { RenderStepped = signal(), Heartbeat = c.beat, PreSimulation = signal(), PreRender = signal(), IsClient = function() return true end,
				BindToRenderStep = function(_, name, order, fn) c.steps[name] = { order, fn } end, UnbindFromRenderStep = function(_, name) c.steps[name] = nil end },
			ContextActionService = { BindActionAtPriority = function(_, name, fn, _, _, ...) c.binds[name] = { fn, { ... } } end, BindAction = function(_, name, fn) c.binds[name] = { fn, {} } end, UnbindAction = function(_, name) c.binds[name] = nil end },
			ProximityPromptService = { Enabled = true, PromptTriggered = signal(), PromptButtonHoldBegan = signal(), PromptButtonHoldEnded = signal(), PromptShown = signal(), PromptHidden = signal() },
			StarterGui = { SetCoreGuiEnabled = function() end },
			Remotes = remotes, Buy = { InvokeServer = function() return true end }, Zone = 0,
			Pedestrians = { Each = function() end, Face = function() end }, Critters = { Pets = function() end },
			HomeInside = { Frame = function() return nil end, Prepare = function() end, Show = function() return false end, Hide = function() end, Shown = function() return false end, Changed = signal() }, HomeScene = { Busy = function() return false end },
		}
		_G.Tela = c.tela
		local M = makeFolder(ReplicatedStorage, "Tela_" .. p.Name, CLIENT_SOURCES)
		local UIKit = require(M.UIKit)
		UIKit.viewport = function() return c.view end
		local realButton = UIKit.button
		UIKit.button = function(props, text, fn)
			local b, t = realButton(props, text, fn)
			press[b] = fn
			return b, t
		end
		require(M.Skin).Enable()
		require(M.PanelKit).Init(gui, function(text) table.insert(c.toasts, text) end)
		local FX = require(M.FX)
		local plain = Config.FX.Folder
		Config.FX.Folder = "Efeitos_" .. p.Name -- cada tela com a pasta dela
		c.fx = FX.Folder()
		Config.FX.Folder = plain
		FX.Sound = function(name) table.insert(c.sounds, name) return nil end
		-- o mundo da tela dela: a placa da praça, montada pelo gerador
		c.map = Instance.new("Folder")
		c.map.Name = "Map"
		c.sign = buildNode(TREE)
		c.sign.Parent = c.map
		for _, q in screens do q.map.Parent = nil end
		c.map.Parent = Workspace
		-- a tela do jogo por baixo: o HUD, as armas, o botão de atacar e as pílulas
		c.hud = Instance.new("ScreenGui")
		c.hud.Name, c.hud.Parent = "AvenidaHud", gui
		for _, name in { "AvenidaRoute", "AvenidaTutorial" } do
			local other = Instance.new("ScreenGui")
			other.Name, other.Enabled, other.Parent = name, name == "AvenidaTutorial", gui
		end
		c.Hud = require(M.Hud)
		c.Hud.Mount(c.hud)
		c.Hud.Update(snapshot)
		for _, id in { "Chinelo", "TacoMadeira" } do
			local tool = Instance.new("Tool")
			tool.Name = id
			tool:SetAttribute("WeaponId", id)
			tool.Parent = bag
		end
		require(M.WeaponBar).Start(c.hud)
		require(M.AttackInput).Start(c.hud)
		c.Cutscenes, c.Danger = require(M.Cutscenes), UIKit.Colors.Danger
		c.Screen, c.FX = require(M.RaceScreen), require(M.RaceFX)
		c.Screen.Now = function() return clock end
		c.FX.Now = c.Screen.Now
		c.Screen.Start(function(px) c.bottom, c.bottoms = px, c.bottoms + 1 end)
		c.FX.Start()
		c.M, c.Scene = M, require(M.RaceScene)
		c.Scene.Now = c.Screen.Now
		if SCENES then c.Scene.Start() end
		p.screen = c
		table.insert(screens, c)
		return c
	end

	-- o que cada tela mostra agora
	local function text(label) return if label.Visible then label.Text else "" end
	local function board(c, X) -- o que o painel do pórtico diz dos dois lados: (grande, pequeno), ou nil apagado
		local big, small, sides = nil, nil, 0
		local race = c.fx:FindFirstChild("Corrida")
		for _, d in if race then race:GetChildren() else {} do
			if d.Name == "Placar" and math.abs(d.Position.X - X) < 6 and d.Gui.Enabled then
				sides += 1
				if big and (big ~= d.Gui.Big.Text or small ~= d.Gui.Small.Text) then big = "os dois lados diferentes" end
				big, small = big or d.Gui.Big.Text, small or d.Gui.Small.Text
			end
		end
		return if sides == 2 then big else nil, small
	end
	local function read(c)
		local card, watch, count = c.gui.AvenidaRace.Card, c.gui.AvenidaRace.Watch, c.gui.AvenidaRaceCount.Count
		local cells, color = {}, nil
		for _, cell in watch.Digits:GetChildren() do
			if cell:IsA("TextLabel") then cells[tonumber(string.sub(cell.Name, 5)) :: number] = cell.Text color = cell.TextColor3 end
		end
		local v = {
			Sign = c.sign.Visor.Front.Time.Text, Back = c.sign.Visor.Back.Time.Text,
			Card = if card.Visible then card.Number.Text else nil, Caption = if card.Visible then card.Caption.Text else nil, Join = card.Visible and card.Join.Visible, Leave = card.Visible and card.Leave.Visible,
			Number = if count.Visible and count.Number.Visible then count.Number.Text else nil, Above = if count.Visible then text(count.Above) else "", Line = if count.Visible then count.Line.Text else "",
			Digits = if watch.Visible then table.concat(cells) else nil, Red = watch.Visible and color == c.Danger, Big = if watch.Visible then watch.Text.Text else "",
			Under = if watch.Visible then watch.Line.Text .. (if watch.Purse.Visible then "   " .. watch.Purse.Value.Text else "") else "", Extra = if watch.Visible and watch.Tag.Visible then watch.Tag.Extra.Text else "", Dash = c.gui.AvenidaRace.Dash.Visible, Color = color and color:ToHex(),
		}
		v.Start, v.StartSmall = board(c, C.From)
		v.Finish, v.FinishSmall = board(c, C.To)
		return v
	end

	-- um quadro de cada tela, e o que tem de valer sempre
	local wrong, frames = {}, 0
	local function fail(c, what)
		if #wrong < 12 then table.insert(wrong, string.format("%.1f s %s: %s", clock - (noon + lap * C.Every + C.Offset), c.p.Name, what)) end
	end
	local NAMES = { "AvenidaHud", "AvenidaClock", "AvenidaTutorial" }
	local function tick(c)
		_G.Tela = c.tela
		for _, q in screens do if q ~= c then q.map.Parent = nil end end
		c.map.Parent = Workspace
		eyes(c, function()
			local CAMERA = Enum.RenderPriority.Camera.Value
			local order = {}
			for _, step in c.steps do table.insert(order, step) end
			table.sort(order, function(a, b) return a[1] < b[1] end)
			for _, step in order do if step[1] < CAMERA then step[2](1 / 60) end end
			-- a câmera do Roblox, por alto: 14 studs atrás do boneco, olhando para onde ela já olhava
			local body = c.p.Character
			local eye = c.eye or if body and body.Parent then at(c.p) + Vector3.new(0, 1.5, 0) else Vector3.new(0, 10, 0)
			if c.eye then
				camera.CFrame = CFrame.lookAt(eye + Vector3.new(14, 8, 0), eye)
			elseif camera.CameraType == Enum.CameraType.Custom then
				camera.CFrame = CFrame.new(eye) * camera.CFrame.Rotation * CFrame.new(0, 0, 14)
			end
			for _, step in order do if step[1] >= CAMERA then step[2](1 / 60) end end
			c.tela.RunService.RenderStepped:Fire(1 / 60)
			c.beat:Fire(1 / 60)
		end)
	end
	-- os bonecos desta sessão são um só para todas as telas: a cena de uma esconde o de quem está no palco dela
	local function anyScene()
		for _, c in screens do if c.Scene.On() then return true end end
		return false
	end
	local function judge(c)
		local v = read(c)
		c.now = v
		frames += 1
		local eta = RR.Clock(RR.Eta(clock, RR.Next(clock)))
		if v.Sign ~= eta or v.Back ~= eta then fail(c, "a placa diz " .. v.Sign .. " e faltam " .. eta) end
		if v.Card and v.Card ~= eta then fail(c, "o cartão diz " .. v.Card .. " e a placa " .. eta) end
		if v.Number and v.Start and v.Start ~= v.Number then fail(c, "no meio " .. v.Number .. ", no painel " .. v.Start) end
		local big = (if v.Number then 1 else 0) + (if v.Big ~= "" then 1 else 0) + (if v.Card then 1 else 0)
		if big > 1 then fail(c, "dois avisos grandes ao mesmo tempo") end
		local racing = c.p:GetAttribute("Racing") == true
		if racing or c.Scene.On() then c.ran = clock end
		local free = clock - c.ran > Config.UI.Race.Back + 0.15 -- a corrida (e a cena dela) já acabou, e a espera curta também
		for _, name in NAMES do
			local on = c.gui[name].Enabled
			if (racing or c.Scene.On()) and on then fail(c, name .. " na frente de quem corre") end
			if free and not on and not (name == "AvenidaClock" and v.Card and c.touch) then fail(c, name .. " não voltou") end
		end
		if c.gui.AvenidaRoute.Enabled then fail(c, "a rota, que estava escondida, apareceu") end
		local busy = c.p:GetAttribute("HandsBusy") == true
		if racing and not busy or free and busy then fail(c, "as armas ficaram " .. (if racing then "soltas" else "presas")) end
		-- fora de uma cena a pessoa anda, a câmera é a dela e o boneco aparece
		if not c.Scene.On() then
			local body = c.p.Character
			if not c.keys.On or not c.tela.GuiService.TouchControlsEnabled or not c.tela.ProximityPromptService.Enabled then fail(c, "os controles ficaram presos") end
			if c.cam[1] ~= Enum.CameraType.Custom then fail(c, "a câmera não voltou") end
			if not anyScene() and body and body.Parent and body.Head.LocalTransparencyModifier ~= 0 then fail(c, "o boneco ficou escondido") end
			if c.fx:FindFirstChild("CenaCorrida") then fail(c, "sobrou peça da cena na rua") end
		end
		for _, key in { "Sign", "Card", "Number", "Digits", "Start", "Finish", "Line", "Big" } do
			local list = c.trail[key]
			if not list then list = {} c.trail[key] = list end
			local now = v[key] or ""
			if #list == 0 or list[#list][2] ~= now then table.insert(list, { clock, now }) end
		end
	end
	local function all()
		for _, c in screens do
			tick(c)
			judge(c)
		end
	end
	local steps = 0
	local function run(to, watch) -- o servidor e as telas andam juntos; de vez em quando a sessão respira (as animações da tela são de verdade)
		advance(to, function()
			all()
			if watch then watch() end
			steps += 1
			if steps % 40 == 0 then task.wait() end
		end)
	end
	local function hold(seconds) -- a hora parada: só as animações andam
		local t0 = os.clock()
		while os.clock() - t0 < seconds do
			all()
			task.wait()
		end
	end
	local function flush() for _, c in screens do c.trail = {} table.clear(c.sounds) table.clear(c.asked) table.clear(c.toasts) end end
	local function heard_(c, name) local n = 0 for _, s in c.sounds do if s == name then n += 1 end end return n end
	local function shot(name, c) -- todas as telas ligadas dela, na ordem em que o Roblox desenha
		local list = {}
		for _, g in c.gui:GetChildren() do if g:IsA("ScreenGui") and g.Enabled then table.insert(list, g) end end
		table.sort(list, function(a, b) return a.DisplayOrder < b.DisplayOrder end)
		local tree = { class = "Folder", name = name, children = {} }
		for _, g in list do for _, child in tidy(dump(g)).children or {} do table.insert(tree.children, child) end end
		local v = read(c) -- o que o mundo diz nesta hora: a foto de estudo escreve o mesmo na placa e nos painéis
		out.shots[name] = { w = c.view.X, h = c.view.Y, lang = Locale.Language(), tree = tree, world = { sign = v.Sign, start = { v.Start or "", v.StartSmall or "" }, finish = { v.Finish or "", v.FinishSmall or "" } } }
	end
	-- a lista de mudanças de um texto entre duas horas, para comparar duas telas
	local function changes(c, key, from, to)
		local list = {}
		for _, e in c.trail[key] or {} do if e[1] >= from and e[1] <= to then table.insert(list, string.format("%.1f=%s", e[1] - from, e[2])) end end
		return table.concat(list, " ")
	end

"""

LAPS = r"""
	---------------------------------------------------------------------
	-- a primeira volta: em blocos
	---------------------------------------------------------------------
	local day = tostring(RR.Day(noon))
	store.data[day] = { Time = 31.2, Id = 77, Splits = { 6.1, 12.5, 18.9, 25.2 } }
	Race.Step(clock)
	local start = nextStart()
	local go, over = RR.Go(start), RR.Over(start)
	local bia, zeca, veloz = person("Bia_Relampago", 10), person("Zeca_Pipoca", 10), person("Veloz_99", 80)
	local phone, pc, quick = screen(bia, { w = 812, h = 375, touch = true }), screen(zeca, { w = 1280, h = 720 }), screen(veloz, { w = 812, h = 375, touch = true })
	advance(start - 75)
	hold(0.4)
	r.quiet = { phone.now.Card == nil, pc.now.Card == nil, phone.now.Digits == nil, phone.now.Number == nil, phone.fx:FindFirstChild("Corrida") == nil, phone.now.Sign }
	run(start - 60.2)
	r.before = phone.now.Card == nil and pc.now.Card == nil
	run(start - 58)
	r.card = { phone.now.Card, pc.now.Card, quick.now.Card, phone.now.Caption, phone.now.Join, phone.now.Leave, heard_(phone, "Whistle"), phone.gui.AvenidaClock.Enabled == false, pc.gui.AvenidaClock.Enabled == true }
	-- quem está ocupado não vê o convite, e ele volta
	r.hides = {}
	for _, case in { { bia, "Chased", true, nil }, { bia, "Tutorial", 2, Config.Tutorial.Steps + 1 }, { bia.Character, "Knocked", true, false }, { bia.Character, "Carrying", 300, 0 } } do
		case[1]:SetAttribute(case[2], case[3])
		tick(phone)
		local gone, clockBack = read(phone).Card == nil, phone.gui.AvenidaClock.Enabled
		case[1]:SetAttribute(case[2], case[4])
		tick(phone)
		r.hides[case[2]] = gone and clockBack and read(phone).Card ~= nil and not phone.gui.AvenidaClock.Enabled
	end
	local scene = false -- numa cena: o cartão sai, e o relógio do canto não aparece no meio dela
	phone.Cutscenes.Busy = function() return scene end
	scene = true
	tick(phone)
	r.scene = { read(phone).Card == nil, phone.gui.AvenidaClock.Enabled == false }
	scene = false
	tick(phone)
	r.scene[3] = read(phone).Card ~= nil
	run(start - 45)
	hold(0.45)
	shot("cel_cartao", phone)
	shot("pc_cartao", pc)
	-- CORRER, o X, CORRER de novo; o R do teclado (não quando outra tela pegou a tecla) e o Y do controle
	local function card(c) return c.gui.AvenidaRace.Card end
	press[card(phone).Join]()
	press[card(phone).Join]() -- dedo nervoso: um pedido só
	all()
	r.join = { table.concat(phone.asked, " "), bia:GetAttribute("RaceIn") == start, phone.now.Caption, phone.now.Join, phone.now.Leave, heard_(phone, "UiEquip") }
	task.wait(Config.UI.Race.Lock + 0.05)
	press[card(phone).Leave]()
	all()
	r.leave = { table.concat(phone.asked, " "), bia:GetAttribute("RaceIn") == nil, phone.now.Join, phone.now.Caption }
	task.wait(Config.UI.Race.Lock + 0.05)
	press[card(phone).Join]()
	pc.input.InputBegan:Fire({ KeyCode = Enum.KeyCode.R }, true)
	r.keys = { #pc.asked == 0 }
	pc.input.InputBegan:Fire({ KeyCode = Enum.KeyCode.R }, false)
	quick.input.InputBegan:Fire({ KeyCode = Enum.KeyCode.ButtonY }, false)
	all()
	r.keys[2], r.keys[3], r.keys[4] = zeca:GetAttribute("RaceIn") == start, veloz:GetAttribute("RaceIn") == start, bia:GetAttribute("RaceIn") == start
	run(start - 10.5)
	flush()
	run(start - 8)
	hold(0.4)
	shot("cel_inscrito", phone)
	run(start - 0.1)
	r.ticks = { heard_(phone, "UiPress"), heard_(pc, "UiPress"), changes(phone, "Card", start - 10, start) == changes(pc, "Card", start - 10, start), changes(phone, "Card", start - 10, start) }

	-- a largada: o pórtico enche, o resto da tela some, e o 3, 2, 1 é o mesmo no meio, no painel e nas duas telas
	run(start + 0.1)
	r.gone = { phone.now.Card == nil, phone.now.Number == nil, phone.now.Start == nil }
	local function tall(c) local top = 0 for _, d in c.fx.Corrida:GetChildren() do if d.Name == "Tubo" then top = math.max(top, d.Position.Y) end end return top end
	r.air = { tall(phone) }
	local most = 0
	run(start + C.Arch.Time + 0.2, function() most = math.max(most, tall(phone)) end)
	r.air[2], r.air[3], r.air[4] = most, tall(phone), phone.now.Start
	r.face = { phone.face, pc.face }
	run(go - C.Count - 0.1)
	r.line = { phone.now.Number == nil, quick.now.Number == nil, phone.now.Start, quick.now.Start, phone.now.Finish, phone.now.FinishSmall, phone.binds.CorridaArrancada == nil }
	run(go - C.Count + 0.1)
	r.three = { phone.now.Number, pc.now.Number, phone.now.Start, pc.now.Start, phone.now.Line, pc.now.Line, phone.now.Dash, pc.now.Dash, pc.binds.CorridaArrancada ~= nil, quick.now.Number == "13" and quick.now.Start == "13" and quick.now.Above == "VOCÊ SAI EM" }
	hold(0.16)
	shot("cel_3", phone)
	shot("pc_3", pc)
	run(go - 0.9)
	pc.binds.CorridaArrancada[1]("CorridaArrancada", Enum.UserInputState.Begin) -- cedo demais: queima a chance
	pc.binds.CorridaArrancada[1]("CorridaArrancada", Enum.UserInputState.Begin)
	all()
	r.early = { table.concat(pc.asked, " "), pc.now.Line, pc.binds.CorridaArrancada == nil }
	run(go + 0.05)
	r.go = { phone.now.Number, pc.now.Number, phone.now.Start, walk(bia) > 0, phone.now.Dash }
	hold(0.14)
	shot("cel_ja", phone)
	shot("pc_ja", pc)
	press[phone.gui.AvenidaRace.Dash]()
	press[phone.gui.AvenidaRace.Dash]()
	all()
	r.dash = { table.concat(phone.asked, " "), phone.now.Line, walk(bia), phone.now.Number }
	for _, p in { bia, zeca } do p.legs = 1 end
	zeca.stop = 420
	run(go + 0.6)
	r.after = { phone.now.Dash, phone.binds.CorridaArrancada == nil }
	run(go + 1.65)
	r.center = { phone.now.Number == nil and phone.now.Line == "", phone.now.Digits, pc.now.Digits, phone.now.Under, phone.bottom > 40 }
	for key, name in { Number = "cel", Start = "painel" } do r["same" .. key] = changes(phone, key, go - 3.5, go + 1.5) == changes(pc, key, go - 3.5, go + 1.5) and changes(phone, key, go - 3.5, go + 1.5) end
	-- quem é rápido: a conta dele, no meio e no painel
	local wait = veloz:GetAttribute("RaceGo") - go
	r.wait = wait
	run(go + wait - 8 + 0.1)
	r.out = { quick.now.Number, quick.now.Above, quick.now.Line, quick.now.Start, quick.now.StartSmall }
	hold(0.4)
	shot("cel_saiem", quick)
	run(go + wait - 3 + 0.05)
	r.own = { quick.now.Number, quick.now.Above, quick.now.Start }
	run(go + wait + 0.05)
	r.own[4], r.own[5] = quick.now.Number, walk(veloz) > 0
	veloz.legs = 1
	-- a garrafinha: some só na tela de quem pega
	local function rings(c) local n = 0 for _, d in c.fx.Corrida:GetChildren() do if d.Name == "Rodela" then n += 1 end end return n end
	r.rings = { rings(phone) }
	local function ahead() local near = nil for _, b in RR.Bottles(start) do if b.X < at(bia).X and (not near or b.X > near.X) then near = b end end return near end
	local target = ahead()
	if at(bia).X - target.X < 30 then -- perto demais para virar: passa por esta fileira na linha do meio, sem pegar, e mira na seguinte
		run(clock + (at(bia).X - target.X) / 30 + 0.1)
		target = ahead()
	end
	bia.aim = target.Z
	run(clock + (at(bia).X - target.X) / 30 + 0.67)
	bia.aim = nil
	r.rings[2], r.rings[3], r.rings[4] = rings(phone), rings(pc), heard_(phone, "Glass_Pop")
	-- o cronômetro de cada um é o tempo dele; correndo, a tela só tem ele
	run(go + 23.4)
	r.watch = { phone.now.Digits, pc.now.Digits, quick.now.Digits, phone.now.Under, phone.now.Red }
	hold(0.1)
	shot("cel_correndo", phone)
	shot("pc_correndo", pc)

	-- quem entra no meio: tudo já de pé, com a conta certa, e a tela dele inteira
	local tarde = person("Tarde", 10)
	local late = screen(tarde, { w = 1280, h = 720 })
	all()
	r.late = { late.now.Sign == phone.now.Sign, math.abs(tall(late) - tall(phone)) < 0.01, late.now.Start, late.now.Finish == phone.now.Finish and late.now.FinishSmall, late.now.Number == nil and late.now.Digits == nil and late.now.Card == nil,
		late.gui.AvenidaHud.Enabled, rings(late) }

	-- o peso de um quadro com a corrida na tela
	do
		_G.Tela = phone.tela
		local cost, worst = 0, 0
		for i = 1, 400 do
			local t0 = os.clock()
			phone.Screen.Step(clock + i / 1e4)
			phone.FX.Step(clock + i / 1e4, os.clock())
			local spent = os.clock() - t0
			cost += spent
			worst = math.max(worst, spent)
			if i % 50 == 0 then task.wait() end
		end
		r.cost = { cost / 400 * 1000, worst * 1000 }
		local parts, guis = 0, 0
		for _, d in phone.fx.Corrida:GetDescendants() do if d:IsA("BasePart") then parts += 1 elseif d:IsA("SurfaceGui") then guis += 1 end end
		r.parts = { parts, guis }
	end

	-- a chegada: o número para, o painel mostra o tempo de quem passou, e a tela volta
	bia.stop, veloz.stop = C.To - 12, C.To - 12
	local crossed = false
	run(over - 16, function()
		if veloz:GetAttribute("RaceTime") and not r.first then r.first = { late.now.Finish, late.now.FinishSmall, RR.Watch(veloz:GetAttribute("RaceTime"), "pt"), (select(2, late.FX.Judge())) } end
		if bia:GetAttribute("RaceTime") and not crossed then
			crossed = true
			run(clock + Config.UI.Race.Back + 0.2)
			hold(0.35)
			r.result = { phone.now.Digits, RR.Watch(bia:GetAttribute("RaceTime"), "pt"), phone.now.Under, phone.now.Extra, phone.now.Color, phone.gui.AvenidaHud.Enabled, bia:GetAttribute("HandsBusy") == nil, phone.now.Finish }
			shot("cel_resultado", phone)
			shot("pc_olhando", late) -- quem só assiste: a tela de sempre, e o tempo de quem passou no pórtico
		end
	end)
	r.done = { phone.now.Digits == nil, phone.bottom == 0 }
	run(over - 9)
	r.red = { pc.now.Digits, pc.now.Red }
	shot("pc_final", pc)
	run(over + 0.4)
	r.up = { pc.now.Big, pc.now.Digits, pc.gui.AvenidaHud.Enabled }
	hold(0.4)
	shot("pc_acabou", pc)
	run(start + RR.Long() + 0.5)
	r.clean = { phone.fx:FindFirstChild("Corrida") == nil, pc.fx:FindFirstChild("Corrida") == nil, late.fx:FindFirstChild("Corrida") == nil, Workspace:GetAttribute("RaceAt") == nil }
	run(clock + Config.UI.Race.Watch.Hold)
	r.empty = { pc.now.Big, pc.now.Digits == nil }

	---------------------------------------------------------------------
	-- a segunda volta: com os dublês dos modelos, menos movimento, quem morre e quem desiste
	---------------------------------------------------------------------
	lap = 2
	flush()
	local models = ReplicatedStorage:FindFirstChild("Models3D") or Instance.new("Folder")
	models.Name, models.Parent = "Models3D", ReplicatedStorage
	for name, list in TEMPLATES do
		local model = Instance.new("Model")
		for label, where in list do
			local part = Instance.new("Part")
			part.Name, part.Size, part.CFrame, part.Anchored, part.Parent = label, Vector3.one, CFrame.new(where), true, model
		end
		model.Name, model.PrimaryPart, model.Parent = name, model.Pivot, models
	end
	local Swaps = require(GameFolder.Swaps)
	for _, c in screens do r.swapped = (r.swapped ~= false) and Swaps.Apply(c.sign, models.CronometroPlaca) ~= nil end
	bia:SetAttribute("LessMotion", true)
	start = nextStart()
	go, over = RR.Go(start), RR.Over(start)
	run(start - 30)
	for _, p in { bia, zeca, veloz } do Race.Join(p) end
	for _, c in screens do c.eye = Vector3.new(30, 5, -10) end -- na praça, do lado da placa
	local function groupAt(c, name) return c.sign.Model3D[name]:GetPivot() end
	local function spread(c, name, seconds) -- quanto um pedaço da placa se mexe
		local lo, hi, y0, y1 = math.huge, -math.huge, math.huge, -math.huge
		local home = groupAt(c, name)
		local to = clock + seconds
		run(to, function()
			local now = groupAt(c, name)
			local a = select(2, home:ToObjectSpace(now):ToOrientation())
			lo, hi, y0, y1 = math.min(lo, a), math.max(hi, a), math.min(y0, now.Y), math.max(y1, now.Y)
		end)
		return hi - lo, y1 - y0
	end
	r.sign = { (spread(pc, "PeD", 2)), (spread(pc, "AsaD", 1)) }
	run(start - 9)
	r.sign[3], r.sign[4], r.sign[5] = (spread(pc, "AsaD", 2)), select(2, spread(pc, "Botao", 2)), (spread(phone, "AsaD", 2))
	for _, c in screens do c.eye = nil end
	run(start + 0.1)
	r.still = { phone.now.Start ~= nil, pc.now.Start == nil } -- menos movimento: cheio na hora
	local function piece(c, name) return c.fx.Corrida:FindFirstChild(name, true) end
	run(start + 0.5)
	r.model = { piece(pc, "Tubo_22B258") ~= nil, piece(pc, "Tubo_22B258").Size.Y, piece(phone, "Tubo_22B258").Size.Y, piece(pc, "Helice_FFFCF4").Size.Y }
	run(start + 3)
	local turned = piece(pc, "Helice_FFFCF4").CFrame
	hold(0.1)
	r.model[5], r.model[6] = (piece(pc, "Helice_FFFCF4").Position - turned.Position).Magnitude > 0.02, math.abs(piece(pc, "Tubo_22B258").Size.Y - 1) < 1e-3
	-- a bandeira da capivara: sobe no 3, desce no JÁ!
	local function flag(c) return piece(c, "Bandeira_FFFCF4").Position.Y end
	r.flag = {}
	for _, t in { go - 2.9, go - 0.9, go + 0.1 } do
		run(t)
		hold(0.4)
		table.insert(r.flag, { select(2, pc.FX.Judge()), flag(pc) })
	end
	r.flag[4] = { select(2, phone.FX.Judge()), flag(phone) }
	r.star = phone.gui.AvenidaRaceCount.Count.Burst.ImageTransparency -- menos movimento: sem o brilho atrás do número
	for _, p in { bia, zeca, veloz } do p.legs = 1 end
	run(go + 6)
	-- um morre, outro desiste: a tela volta na hora
	local old = zeca.Character
	zeca.Character = bones:Clone()
	zeca.Character.Parent = Workspace
	old:Destroy()
	run(clock + 0.6)
	r.died = { zeca:GetAttribute("Racing") == nil, pc.gui.AvenidaHud.Enabled, zeca:GetAttribute("HandsBusy") == nil, pc.now.Big == "" and pc.now.Digits == nil }
	Race.Leave(bia)
	run(clock + 0.6)
	r.quit = { phone.gui.AvenidaHud.Enabled, bia:GetAttribute("HandsBusy") == nil, phone.now.Digits == nil }
	veloz.stop = C.To - 12
	run(start + RR.Long())
	r.clean2 = { phone.fx:FindFirstChild("Corrida") == nil, pc.fx:FindFirstChild("Corrida") == nil }

	-- em inglês, a terceira volta só até a largada: as fotos e os textos
	lap = 3
	flush()
	Locale.Set("en")
	local amy = person("Amy_Rocket", 10)
	local english = screen(amy, { w = 812, h = 375, touch = true })
	start = nextStart()
	run(start - 30)
	hold(0.4)
	shot("en_cartao", english)
	r.english = { english.now.Caption }
	Race.Join(amy)
	run(start - 5)
	hold(0.3)
	shot("en_inscrito", english)
	run(RR.Go(start) - 2.9)
	hold(0.16)
	shot("en_3", english)
	r.english[2], r.english[3], r.english[4] = english.now.Line, english.now.Number, english.now.Finish
	Locale.Set("pt")
	r.wrong, r.frames, r.toasts = wrong, frames, phone.toasts
end, debug.traceback)
r.serverErr = if ok then false else tostring(err)
"""

SCENES = r"""
	---------------------------------------------------------------------
	-- as cenas: uma corrida curta com três pessoas, e outra com quem corre sozinho
	---------------------------------------------------------------------
	local RaceCut, SceneClips = require(Shared.RaceCut), require(Shared.RaceClips)
	local F, R_ = Config.FX.Race, Config.Race
	Race.Step(clock)
	-- o que uma cena prende e tem de devolver, agora, nesta tela
	local function state(c)
		local body = c.p.Character
		local cinema = c.gui:FindFirstChild("AvenidaCinema")
		local stage = c.fx:FindFirstChild("CenaCorrida")
		return {
			On = c.Scene.On() or "", Type = c.cam[1].Name, Keys = c.keys.On, Touch = c.tela.GuiService.TouchControlsEnabled, Prompts = c.tela.ProximityPromptService.Enabled,
			Body = body.Head.LocalTransparencyModifier, Shadow = body.Head.CastShadow, Hud = c.gui.AvenidaHud.Enabled, Stage = stage ~= nil, Lens = c.cam[2],
			Skip = cinema ~= nil and cinema:FindFirstChild("Skip") ~= nil, Statue = stage ~= nil and stage:FindFirstChild("Statue") ~= nil,
			Look = { c.cam[3].LookVector.X, c.cam[3].LookVector.Z }, At = { c.cam[3].Position.X, c.cam[3].Position.Y, c.cam[3].Position.Z },
			Over = c.gui.AvenidaRace.DisplayOrder > Config.Cutscenes.DisplayOrder,
		}
	end
	local function back(c) -- tudo de volta?
		local s = state(c)
		return s.On == "" and s.Type == "Custom" and s.Keys and s.Touch and s.Prompts and s.Body == 0 and s.Shadow and s.Hud and not s.Stage and s.Lens == 70 and not s.Over
			and c.p:GetAttribute("HandsBusy") == nil and s.Look[1] < -0.9, s
	end
	local function skip(c) -- (a tela da cena de antes ainda pode estar saindo: as faixas somem no relógio de verdade)
		for _, gui in c.gui:GetChildren() do if gui.Name == "AvenidaCinema" then press[gui.Skip]() end end
	end
	local start = nextStart()
	local go = RR.Go(start)
	local bia, zeca, leo = person("Bia_Relampago", 10), person("Zeca_Pipoca", 10), person("Leo_Foguete", 10)
	local phone, pc, third = screen(bia, { w = 812, h = 375, touch = true }), screen(zeca, { w = 1280, h = 720 }), screen(leo, { w = 1280, h = 720 })
	if REAL_MODELS then -- cada peça do tamanho e no lugar do desenho do Blender, de pé e virada para o lado certo
		_G.Tela, r.real = phone.tela, {}
		local Kit = require(ReplicatedStorage["Tela_" .. bia.Name].RaceKit)
		for name, want in REAL do
			local set = Kit.Build(name, CFrame.new(0, 900, 0) * CFrame.Angles(0, 1, 0), Workspace)
			Kit.Rest(set)
			local lo, hi, mesh = Vector3.one * -0.05, Vector3.one * 0.05, 0 -- (a caixa do desenho conta a peça da origem)
			for _, piece in set.Pieces do
				local cf, half = set.At:ToObjectSpace(piece.Part.CFrame), piece.Part.Size / 2
				local reach = cf.RightVector:Abs() * half.X + cf.UpVector:Abs() * half.Y + cf.LookVector:Abs() * half.Z
				lo, hi = lo:Min(cf.Position - reach), hi:Max(cf.Position + reach)
				mesh += if piece.Part:IsA("MeshPart") then 1 else 0
			end
			local off = (lo - want[1]):Abs():Max((hi - want[2]):Abs())
			r.real[name] = { math.max(off.X, off.Y, off.Z), mesh, want[3], tostring(lo), tostring(hi) }
			for _, part in set.Parts do part:Destroy() end
		end
	end
	run(start - 30)
	for _, p in { bia, zeca, leo } do Race.Join(p) end

	-- a largada: a perua chega, cada um pula para o lugar dele, a câmera passa na frente da fila e volta para trás da pessoa antes do 3
	local B = F.Start
	local function loose(c) -- a câmera, os controles e o corpo já são da pessoa? (a corrida continua: o HUD e as armas só voltam no fim dela)
		local s = state(c)
		return s.On == "" and s.Type == "Custom" and s.Keys and s.Touch and s.Prompts and s.Body == 0 and s.Shadow and not s.Stage and s.Lens == 70 and not s.Over and s.Look[1] < -0.9, s
	end
	local shut, leaves_ = 0, 0 -- onde fica a porta fechada, no quadro da perua
	_G.Tela = phone.tela
	local parked = require(ReplicatedStorage["Tela_" .. bia.Name].RaceKit).Build("PeruaCorrida", CFrame.identity, Workspace)
	for _, piece in parked.Pieces do
		if piece.Label == "PortaLado" then shut, leaves_ = shut + piece.Rel.Z, leaves_ + 1 end
		piece.Part:Destroy()
	end
	shut /= leaves_
	local function row(c) -- a fila de cópias desta tela, da esquerda para a direita, os nomes acesos e a perua
		local stage = c.fx:FindFirstChild("CenaCorrida")
		local v = { Row = {}, Names = {}, Van = {}, Door = 0 }
		local axle, wheels, door, leaves, side = Vector3.zero, 0, Vector3.zero, 0, nil :: Vector3?
		for _, d in if stage then stage:GetDescendants() else {} do
			if d.Name == "Statue" then table.insert(v.Row, { d.HumanoidRootPart.Position.X - C.From, d.HumanoidRootPart.Position.Z, d.HumanoidRootPart.Position.Y - F.Road })
			elseif d:IsA("BillboardGui") and d.Enabled then table.insert(v.Names, d.Who.Text .. " " .. d.Time.Text)
			elseif named(d, "RodaF") or named(d, "RodaT") then axle, wheels, side = axle + d.Position, wheels + 1, d.CFrame.RightVector
			elseif named(d, "PortaLado") then door, leaves = door + d.Position, leaves + 1 end
		end
		table.sort(v.Row, function(a, b) return a[2] < b[2] end)
		table.sort(v.Names)
		if side then -- o meio das rodas é o meio da perua; a porta, quanto ela correu para trás
			axle /= wheels
			v.Van = { axle.X - C.From, axle.Z, side.X }
			v.Door = math.abs((door / leaves - axle):Dot(side:Cross(Vector3.yAxis)) - shut)
		end
		return v
	end
	local shows = { pc.Screen.After.RaceStart, third.Screen.After.RaceStart }
	pc.Screen.After.RaceStart, third.Screen.After.RaceStart = nil, nil -- (os bonecos daqui são um só para as três telas: só uma esconde a fila)
	run(start + 0.3)
	r.start = { late = phone.told.RaceStart - start, first = state(phone), far = row(phone) }
	run(start + B.Van.In + 0.35)
	r.start.stop = row(phone)
	run(start + 2.1)
	r.start.row, r.start.cam = row(phone), state(phone)
	shot("cel_largada", phone)
	run(start + B.Cut + 0.1)
	r.start.behind, r.start.gone = state(phone), row(phone)
	run(start + B.Time - 0.04)
	r.start.last = state(phone)
	run(start + B.Time + 0.12)
	r.start.back = { (loose(phone)), phone.now.Number == nil }
	for i, p in { bia, zeca, leo } do r.start.back[i + 2] = p.Character.Head.LocalTransparencyModifier == 0 and p.Character.Head.CastShadow end
	r.start.after = state(phone)
	run(start + 4.05)
	r.start.count = { phone.now.Number, pc.now.Number, third.now.Number }
	pc.Screen.After.RaceStart, third.Screen.After.RaceStart = shows[1], shows[2]
	hold(0.7) -- as faixas da cena somem no relógio de verdade
	for _, c in screens do table.clear(c.sounds) end
	run(go + 0.2)
	-- a Bia na frente, o Zeca e o Leo atrás
	for i, p in { bia, zeca, leo } do
		p.legs = 1
		p.stop = C.To - 9
	end
	zeca.legs, leo.legs = 0.9, 0.82
	local seen = {}
	local function until_(c, kind, limit) -- anda até o aviso chegar nesta tela
		c.told[kind] = nil
		local to = clock + limit
		while clock < to and not c.told[kind] do run(clock + 0.1) end
		return c.told[kind]
	end

	-- a chegada: só na tela de quem cruza
	local crossed = until_(phone, "RaceFinish", 80)
	r.finish = { first = state(phone), others = { state(pc).On, state(third).On }, card = { phone.now.Digits, RR.Watch(bia:GetAttribute("RaceTime"), "pt") } }
	local stage = phone.fx.CenaCorrida
	local function tape() -- até onde vai a ponta de cada metade, e quanto dela sobrou
		local list = {}
		for _, d in stage:GetDescendants() do if named(d, "FitaD") and d.Size.Y > 0.9 then table.insert(list, { d.CFrame:PointToWorldSpace(Vector3.new(-d.Size.X / 2, 0, 0)).X - C.To, d.Size.X }) end end
		return list[1]
	end
	local head = {}
	local function look() table.insert(head, { stage.Statue.Head.Position.X, stage.Statue.Head.Position.Y, tape(), clock - crossed }) end
	look()
	run(crossed + 0.4) look()
	r.finish.bits = #stage:GetChildren()
	shot("cel_chegada", phone)
	run(crossed + 0.6) look()
	r.finish.burst = { #stage:GetChildren(), phone.gui.AvenidaCinema.Flash.BackgroundTransparency, heard_(phone, "Boing") }
	run(crossed + 1.1) look()
	r.finish.head, r.finish.cam, r.finish.pigeon = head, state(phone), 0
	for _, d in phone.fx:GetDescendants() do if named(d, "Flash") and d:IsA("BasePart") then r.finish.pigeon = d.Position.Y end end
	run(crossed + F.Finish.Time + 0.7)
	r.finish.back, r.finish.last = back(phone)
	hold(0.5)
	r.finish.gui = phone.gui:FindFirstChild("AvenidaCinema") == nil

	-- o PULAR: devolve tudo na hora. A Bia, parada na chegada, não aparece no meio da cena do Zeca (e volta depois)
	bia.Character:PivotTo(CFrame.new(C.To - 12, at(bia).Y, 0))
	until_(pc, "RaceFinish", 30)
	r.skip = { state(pc).On, bia.Character.Head.LocalTransparencyModifier }
	skip(pc)
	run(clock + 0.1)
	r.skip[3], r.skip[4], r.skip[5] = state(pc).On, state(pc).Type, state(pc).Keys
	run(clock + 0.5)
	r.skip[6], r.skip[7] = back(pc)
	r.skip[8] = bia.Character.Head.LocalTransparencyModifier

	-- a pessoa cai no meio da cena: o corpo novo já nasce solto
	until_(third, "RaceFinish", 30)
	r.fall = { state(third).On }
	local old = leo.Character
	leo.Character = bones:Clone()
	leo.Character.Parent = Workspace
	leo.Character:PivotTo(CFrame.new(C.To - 9, TOP + 3, 0))
	old:Destroy()
	run(clock + 0.7)
	r.fall[2], r.fall[3] = back(third)

	-- o pódio. O Zeca está com a polícia atrás: vê tudo na rua, sem a câmera sair dele; a Bia vê a cena inteira; o Leo pula
	local P = F.Podium
	local function stand(c) -- o que está montado nesta tela: as cópias, as peças de medalha que aparecem, os nomes e o objeto da dança
		local home = c.fx:FindFirstChild("PodioCorrida")
		local cast = home and home:FindFirstChild("Gente")
		local v = { Up = home ~= nil, High = 0, People = {}, Medals = 0, Names = {}, Props = {}, Bits = 0 }
		for _, d in if home then home:GetDescendants() else {} do
			if d:IsA("BasePart") and named(d, "Boia") then v.High = math.max(v.High, d.Size.Y) end
		end
		for _, d in if cast then cast:GetDescendants() else {} do
			if d:FindFirstAncestor("Statue") then continue -- (o que a cópia veste não conta)
			elseif d.Name == "Statue" then
				local q = d.HumanoidRootPart.Position
				table.insert(v.People, { q.X, q.Y, q.Z })
			elseif named(d, "Medalha") and d:IsA("BasePart") and d.Transparency < 1 then v.Medals += 1
			elseif d.Name == "Confete" then v.Bits += 1
			elseif d:IsA("BillboardGui") then table.insert(v.Names, d.Who.Text .. " " .. d.Time.Text)
			elseif string.sub(d.Name, 1, 5) == "Danca" then table.insert(v.Props, d.Name) end
		end
		table.sort(v.People, function(a, b) return a[1] < b[1] end)
		table.sort(v.Names)
		return v
	end
	local function judgeAt(c) -- a capivara, contada do meio do pódio
		local at_ = c.FX.Judge()
		return { at_.X - P.At[1], at_.Y - P.At[2], at_.Z - P.At[3] }
	end
	zeca:SetAttribute("Chased", true)
	phone.heard:Fire("Dance", { Model = leo.Character, Id = "Pombo" }) -- a última dança do Leo é a que ele faz
	local t0 = until_(phone, "RacePodium", 6)
	local ups = heard_(phone, "LevelUp") -- o som do recorde, na chegada, é o mesmo
	run(t0 + 0.06)
	r.podium = { small = stand(phone) }
	run(t0 + 0.2)
	r.podium.first, r.podium.others, r.podium.pc = state(phone), { state(pc).On, state(pc).Type, state(third).On }, stand(pc).Up
	skip(third)
	run(t0 + 0.4)
	r.podium.skipped = { state(third).On, stand(third).Up, #stand(third).People }
	run(t0 + P.Medal[3] + 0.05)
	r.podium.bronze = { stand(phone).Medals, judgeAt(phone) }
	run(t0 + P.Medal[2] + 0.05)
	r.podium.silver = { stand(phone).Medals, judgeAt(phone) }
	run(t0 + P.Medal[1] + 0.3)
	r.podium.gold, r.podium.pcGold = stand(phone), stand(pc)
	r.podium.sounds = { heard_(phone, "Tchaching"), heard_(phone, "LevelUp") - ups }
	run(t0 + 3.7)
	r.podium.late, r.podium.side, r.podium.cam = stand(phone), judgeAt(phone), state(phone)
	shot("cel_podio", phone)
	run(t0 + R_.Podium.Time - 0.05)
	r.podium.still_ = state(phone).On
	run(t0 + R_.Podium.Time + 0.5)
	r.podium.back, r.podium.last = back(phone)
	r.podium.others2 = { (back(pc)), (back(third)) }
	r.podium.fold = stand(phone)
	zeca:SetAttribute("Chased", nil)

	-- o que se veste, no corpo de verdade: a medalha de cada um e o tênis de quem tem o recorde
	local function worn(p)
		local list = {}
		for _, box in p.Character:GetChildren() do
			if box.Name == "CorridaWear" then
				for _, set in box:GetChildren() do
					local n, far = 0, 0
					for _, d in set:GetDescendants() do
						if d:IsA("BasePart") then
							n += 1
							local weld = d:FindFirstChildOfClass("Weld")
							if weld and weld.Part0 and weld.Part0.Parent == p.Character and not d.Anchored and d.Massless and not d.CanCollide then
								far = math.max(far, (weld.C0.Position).Magnitude)
							else
								far = 99
							end
						end
					end
					table.insert(list, set.Name .. (if n > 0 and far < 2.4 then "" else " solto"))
				end
			end
		end
		table.sort(list)
		return list
	end
	hold(0.8)
	r.wear = { worn(bia), worn(zeca), worn(leo), { bia:GetAttribute("Medal"), zeca:GetAttribute("Medal"), leo:GetAttribute("Medal"), bia:GetAttribute("RaceKing") } }
	old = leo.Character
	leo.Character = bones:Clone()
	leo.Character.Parent = Workspace
	leo.Character:PivotTo(CFrame.new(C.To - 9, TOP + 3, 0))
	old:Destroy()
	hold(0.8)
	r.wear[5] = worn(leo)
	run(start + RR.Long() + 1)
	r.podium.gone = { stand(phone).Up, stand(pc).Up, stand(third).Up }

	-- a segunda volta, sozinho: menos movimento não tem cena; um erro no meio devolve tudo
	start = nextStart()
	go = RR.Go(start)
	bia:SetAttribute("LessMotion", true)
	run(start - 30)
	Race.Join(bia)
	run(start + 0.5)
	local signs = phone.fx:FindFirstChild("PlaquinhasCorrida")
	r.quiet = { state(phone).On, state(phone).Type, if signs and signs:FindFirstChild("Nome") then signs.Nome.Time.Text else "" }
	run(start + 3.9)
	r.quiet[4] = phone.fx:FindFirstChild("PlaquinhasCorrida") == nil
	run(go + 0.2)
	bia.legs, bia.stop = 1, C.To - 9
	until_(phone, "RaceFinish", 80)
	r.still = { state(phone).On, state(phone).Type, phone.gui:FindFirstChild("AvenidaCinema") == nil, phone.now.Digits == RR.Watch(bia:GetAttribute("RaceTime"), "pt") }
	hold(0.8)
	r.wear[6] = { worn(bia), worn(zeca) } -- começou outra corrida: as medalhas da anterior saíram, e o tênis fica com quem tem o recorde
	t0 = until_(phone, "RacePodium", 6)
	run(t0 + 0.1)
	r.alone = { state(phone).On, stand(phone), judgeAt(phone), state(pc).On, #stand(pc).People }
	run(start + RR.Long() + 1)
	bia:SetAttribute("LessMotion", nil)
	start = nextStart()
	go = RR.Go(start)
	run(start - 30)
	Race.Join(bia)
	run(start + 0.4)
	local plain = RaceCut.Row
	r.broke = { state(phone).On, #row(phone).Row }
	RaceCut.Row = function() error("de propósito", 0) end
	run(start + 0.7)
	RaceCut.Row = plain
	r.broke[3], r.broke[4] = loose(phone)
	-- o aviso que chega atrasado entra no meio da cena, e o PULAR devolve tudo na hora; tarde demais, não tem cena
	local function again() eyes(phone, function() phone.heard:Fire("RaceStart", phone.data.RaceStart) end) end
	run(start + 1.1)
	again()
	run(start + 1.3)
	r.again = { state(phone).On, state(phone).At[1] - C.From, row(phone).Door }
	skip(phone)
	run(clock + 0.1)
	r.again[4], r.again[5] = loose(phone)
	run(start + B.Late + 0.1)
	again()
	run(clock + 0.1)
	r.again[6] = state(phone).On
	hold(0.7)
	run(go + 0.2)
	plain = RaceCut.Chest
	bia.legs, bia.stop = 1, C.To - 9
	until_(phone, "RaceFinish", 80)
	r.broken = { state(phone).On }
	RaceCut.Chest = function() error("de propósito", 0) end
	run(clock + 0.7)
	RaceCut.Chest = plain
	r.broken[2], r.broken[3] = back(phone)
	t0 = until_(phone, "RacePodium", 6)
	run(t0 + 0.3)
	r.broken[4] = state(phone).On
	plain = RaceCut.Eye
	RaceCut.Eye = function() error("de propósito", 0) end
	run(t0 + 1)
	RaceCut.Eye = plain
	r.broken[5], r.broken[6] = back(phone)
	r.broken[7] = #stand(phone).People
	run(start + RR.Long() + 1)
	r.wrong, r.frames, r.from = wrong, frames, C.From
end, debug.traceback)
r.serverErr = if ok then false else tostring(err)
"""

OURS = ("[Race", "[Hud]", "[UIKit]", "[FX]", "[Swaps]", "[WeaponBar]", "[AttackInput]", *corrida_check.OURS)


def check_scenes(result):
    lines, bad = [], 0

    def row(ok, text, got=None):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok    " if ok else "FALHOU ") + text + ("" if ok or got is None else f" (veio {json.dumps(got, ensure_ascii=False)[:1200]})"))

    r = result["r"]
    if r.get("serverErr"):
        row(False, "a conferência das cenas não terminou: " + r["serverErr"])
        row(not r.get("wrong"), "", r.get("wrong"))
        return lines, bad
    if "--modelos" in sys.argv:
        real = r.get("real") or {}
        wrong = {n: real.get(n) for n in REAL if n not in real or real[n][1] != real[n][2] or real[n][0] > 0.12}
        row(not wrong, f"as {len(REAL)} peças de verdade chegaram, inteiras, do tamanho e no lugar do desenho", wrong)
    row(not r["wrong"], f"cenas, em {r['frames']} quadros: fora delas a pessoa anda, a câmera é a dela, o boneco aparece e não sobra peça na rua", r["wrong"])
    b = r["start"]
    s = b["first"]
    row(s["On"] == "Start" and s["Type"] == "Scriptable" and s["Skip"] and s["Body"] == 1 and not s["Keys"] and b["late"] < 0.3 and 0 < s["At"][0] - r["from"] < 5 and s["Look"][0] > 0.9,
        "a largada começa na tela de quem corre, com o PULAR, olhando para a perua que chega", b)
    far, stop = b["far"], b["stop"]
    row(far["Van"][0] > 40 and not far["Names"] and far["Door"] < 0.4 and 17.6 < stop["Van"][0] < 21.7 and stop["Van"][2] < -0.99 and stop["Door"] > 2.8, "a perua vem de longe, para atravessada atrás da fila e abre a porta", [far, stop])
    q = b["row"]
    row([round(v[1], 1) for v in q["Row"]] == [-4.6, 0, 4.6] and all(abs(v[0] - 4) < 0.6 and 1.5 < v[2] < 3.4 for v in q["Row"]) and len(q["Names"]) == 3 and all(re.fullmatch(r"\S+ \d+ km/h", n) for n in q["Names"]),
        "cada um pulou para o lugar dele, com o nome e a velocidade", q)
    row(-8 < b["cam"]["At"][0] - r["from"] < -5 and b["cam"]["At"][1] < 3 and b["cam"]["Look"][0] > 0.9, "a câmera passa baixa na frente da fila", b["cam"])
    e = b["behind"]
    row(e["On"] == "Start" and e["At"][0] - r["from"] > 6 and e["Look"][0] < -0.7 and not b["gone"]["Names"] and not b["gone"]["Van"], "depois do corte, por trás da pessoa, com a avenida na frente", [e, b["gone"]])
    row(max(abs(x - y) for x, y in zip(b["last"]["At"], b["after"]["At"])) < 1.2 and b["last"]["On"] == "Start", "ela chega na câmera do jogo sem salto", [b["last"], b["after"]])
    row(b["back"] == [True] * 5 and b["count"] == ["3", "3", "3"], "a câmera e os controles são da pessoa antes do 3, e o 3 aparece na hora", [b["back"], b["count"], b["after"]])
    a = r["again"]
    row(a[0] == "Start" and a[1] < 2.9 and a[2] > 2.8, "o aviso que chega atrasado entra no meio da cena", a)
    row(a[3] and a[5] == "", "o PULAR da largada devolve tudo na hora, e o aviso que chega tarde demais não abre a cena", a)
    n = r["quiet"]
    row(n[:2] == ["", "Custom"] and n[2].endswith("km/h") and n[3], "com menos movimento: só a velocidade em cima de cada um, até o 3", n)
    row(r["broke"][0] == "Start" and r["broke"][1] == 1 and r["broke"][2], "um erro no meio da largada também devolve tudo", r["broke"])
    f = r["finish"]
    s = f["first"]
    row(s["On"] == "Finish" and s["Type"] == "Scriptable" and s["Skip"] and s["Statue"] and s["Over"] and f["others"] == ["", ""], "a chegada começa só na tela de quem cruzou, com o PULAR, e o resultado fica por cima das faixas", f)
    row(not s["Keys"] and not s["Touch"] and not s["Prompts"] and s["Body"] == 1 and not s["Shadow"] and not s["Hud"], "enquanto ela passa, o boneco de verdade fica parado e escondido, e o resto da tela também", s)
    row(f["card"][0] == f["card"][1], f"o tempo no alto é o do servidor ({f['card'][0]})", f["card"])
    h = f["head"]
    row(all(a[0] > b[0] for a, b in zip(h, h[1:])) and h[0][0] - h[-1][0] < 9, "o corpo passa a linha em câmera lenta, sempre para a frente", h)
    row(abs(h[0][2][0]) < 0.3 and h[1][2][0] < -1.6 and h[1][2][1] > 25 and h[3][2][1] < 14, "a fita estica no peito e, quando arrebenta, cada metade encolhe para a perna do pórtico", h)
    row(f["burst"][0] - f["bits"] == 34 and f["burst"][1] < 0.95 and f["burst"][2] == 1, "na hora do rasgo: o confete, o clarão da foto e o som, uma vez", [f["bits"], f["burst"]])
    c = f["cam"]
    row(c["At"][0] < 60 and c["Look"][0] > 0.8 and f["pigeon"] > 1, "a câmera abre para trás, de frente para o pórtico, com o pombo do lado", [c, f["pigeon"]])
    row(f["back"] and f["gui"], "depois de 1,4 s: a câmera atrás dele, olhando para onde olhava, os controles, o boneco e a tela de volta", [f["last"], f["gui"]])
    k = r["skip"]
    row(k[0] == "Finish" and k[1] == 1 and k[2:5] == ["", "Custom", True] and k[5] and k[7] == 0, "o PULAR devolve tudo na hora; quem estava parado no meio do palco só some durante a cena", k)
    row(r["fall"][0] == "Finish" and r["fall"][1], "quem cai no meio da cena acorda com tudo solto", r["fall"])
    row(r["still"] == ["", "Custom", True, True], "com menos movimento não tem cena: só o resultado", r["still"])
    p = r["podium"]
    s, g = p["first"], p["gold"]
    row(s["On"] == "Podium" and s["Type"] == "Scriptable" and s["Skip"] and not s["Keys"] and s["Body"] == 1 and p["others"] == ["", "Custom", "Podium"] and p["pc"],
        "o pódio começa para quem correu; quem está com a polícia atrás vê o pódio na rua, com a câmera dele", [s, p["others"], p["pc"]])
    row(p["skipped"] == ["", True, 3], "quem pula tem a câmera de volta e o pódio continua na rua", p["skipped"])
    row(p["bronze"][0] == 2 and p["silver"][0] == 4 and g["Medals"] == 6 and p["pcGold"]["Medals"] == 6 and p["sounds"] == [3, 1], "a medalha do 3º, do 2º e do 1º, cada uma na hora dela, nas duas telas", [p["bronze"], p["silver"], g["Medals"], p["sounds"]])
    b, v = p["bronze"][1], p["silver"][1]
    row(abs(b[0] - 4.68) < 0.3 and b[1] > 3 and b[2] < -3 and abs(v[0] + 4.68) < 0.3 and v[1] > 4.2 and v[2] < -3 and p["side"][0] < -9 and p["side"][2] > 1, "a capivara pula por trás de quem recebe e depois fica do lado", [b, v, p["side"]])
    h = [q[1] for q in g["People"]]
    row(len(h) == 3 and h[1] - h[0] > 1 and h[0] - h[2] > 1 and [n.split(" ")[0].strip("!") for n in g["Names"]] == ["Bia_Relampago", "Leo_Foguete", "Zeca_Pipoca"] and all(":" in n for n in g["Names"]) and p["late"]["Bits"] == 40 and "DancaVaral" in p["late"]["Props"],
        "cada um no degrau dele, com o nome e o tempo, dançando com o objeto da dança, e o confete", [g, p["late"]])
    row(0 < p["small"]["High"] < 2 and p["gold"]["High"] > 3 and p["cam"]["On"] == "Podium" and p["still_"] == "", f"o pódio enche do chão e a câmera volta antes de ele murchar", [p["small"]["High"], p["still_"]])
    row(p["back"] and p["others2"] == [True, True] and p["fold"]["Up"] and not p["fold"]["People"] and p["gone"] == [False, False, False], "no fim: tudo de volta, as cópias somem, o pódio murcha e não sobra nada", [p["last"], p["others2"], p["fold"], p["gone"]])
    w = r["wear"]
    row(w[3] == [1, 2, 3, True] and set(w[0]) == {"MedalhaOuro", "TenisOuro"} and set(w[1]) == {"MedalhaPrata"} and set(w[2]) == {"MedalhaBronze"} and set(w[4]) == {"MedalhaBronze"},
        "no corpo de verdade: a medalha de cada um, o tênis dourado de quem tem o recorde, também depois de renascer", w)
    row(set(w[5][0]) == {"TenisOuro"} and not w[5][1], "na corrida seguinte as medalhas saem e o tênis fica", w[5])
    a = r["alone"]
    row(a[0] == "" and a[1]["Up"] and len(a[1]["People"]) == 1 and a[1]["Medals"] == 2 and a[1]["Bits"] == 0 and a[2][0] < -9 and a[3] == "" and a[4] == 1, "sozinho e com menos movimento: o pódio pronto, com a medalha, parado e sem câmera", a)
    row(r["broken"][0] == "Finish" and r["broken"][1], "um erro no meio da cena também devolve tudo", r["broken"])
    row(r["broken"][3] == "Podium" and r["broken"][4] and r["broken"][6] == 1, "no pódio também, e ele continua na rua", r["broken"])
    return lines, bad


def check(result):
    lines, bad = [], 0

    def row(ok, text, got=None):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok    " if ok else "FALHOU ") + text + ("" if ok or got is None else f" (veio {json.dumps(got, ensure_ascii=False)[:900]})"))

    r = result["r"]
    if r.get("serverErr"):
        row(False, "a conferência não terminou: " + r["serverErr"])
        row(not r.get("wrong"), "", r.get("wrong"))
        return lines, bad
    row(not r["wrong"], f"em {r['frames']} quadros: a placa, o cartão, o meio da tela e o painel dizem o mesmo; um aviso grande por vez; o resto da tela some na corrida e volta depois", r["wrong"])
    q = r["quiet"]
    row(all(q[:5]) and q[5] == "1:15" and r["before"], "fora do último minuto só a placa da praça fala (1:15), sem cartão, sem cronômetro e sem nada na rua", [q, r["before"]])
    row(r["card"] == ["0:58", "0:58", "0:58", "CORRIDA EM", True, False, 1, True, True], "no último minuto o cartão aparece para os três, com o mesmo tempo da placa; no celular o relógio do canto dá o lugar", r["card"])
    row(len(r["hides"]) == 4 and all(r["hides"].values()), "com a polícia atrás, na lição, tonto ou com malote o cartão sai, e volta depois", r["hides"])
    row(all(r["scene"]), "no meio de uma cena o cartão sai sem acender o relógio do canto", r["scene"])
    row(r["join"] == ["Join", True, "VOCÊ VAI CORRER!", False, True, 1], "CORRER pede uma vez só e o cartão vira VOCÊ VAI CORRER! com o X", r["join"])
    row(r["leave"] == ["Join Leave", True, True, "CORRIDA EM"], "o X desiste e o convite volta", r["leave"])
    row(r["keys"] == [True] * 4, "o R do teclado (menos quando outra tela pegou a tecla) e o Y do controle também inscrevem", r["keys"])
    t = r["ticks"]
    row(t[0] == t[1] == 10 and t[2], "nos 10 segundos finais, um tique por segundo, nos mesmos segundos nas duas telas", t)
    row(all(r["gone"]) and r["air"][0] < 3 and r["air"][1] > r["air"][2] + 0.3 and abs(r["air"][2] - 18.72) < 0.05 and r["air"][3] == "LARGADA",
        "na hora: o cartão sai e o pórtico enche do chão, passa um pouco do ponto e para, com LARGADA no painel", [r["gone"], r["air"]])
    row(all(x and x[0] < -0.9 and 8 < x[1] < 20 for x in r["face"]), "na linha a câmera vai para trás de cada um, olhando para onde se corre", r["face"])
    row(r["line"] == [True, True, "LARGADA", "LARGADA", "CHEGADA", "RECORDE DE HOJE 0:31,2", True], "antes do 3 não há nada no meio da tela; o painel da chegada já mostra o recorde de hoje", r["line"])
    x = r["three"]
    row(x[:4] == ["3"] * 4 and x[4] and x[5] and x[4] != x[5] and x[6] is True and x[7] is False and x[8] is True and x[9],
        "o 3 estoura no meio e no painel, com a dica da arrancada de cada aparelho (o botão no toque, a tecla no computador); quem sai depois já vê a conta dele", x)
    row(r["early"][0].endswith("Dash") and r["early"][0].count("Dash") == 1 and r["early"][1] == "CEDO DEMAIS!" and r["early"][2], "arrancada antes da hora: uma chance só, e diz que foi cedo", r["early"])
    row(r["go"] == ["JÁ!", "JÁ!", "JÁ!", True, True], "o JÁ! aparece igual nas duas telas e no painel, na hora em que as pernas soltam", r["go"])
    row(r["dash"][0].count("Dash") == 1 and r["dash"][1] == "ARRANCADA!" and abs(r["dash"][2] - 37.5) < 0.01 and r["dash"][3] == "JÁ!", "arrancada no JÁ!: o servidor aceita, a tela diz, e 30 vira 37,5", r["dash"])
    row(r["after"] == [False, True], "depois da janela o botão some e o Espaço volta a ser o pulo", r["after"])
    row(bool(r["sameNumber"]) and bool(r["sameStart"]), f"o 3, 2, 1, JÁ! muda nos mesmos instantes nas duas telas e nos painéis: {r['sameNumber']}", [r["sameNumber"], r["sameStart"]])
    c = r["center"]
    row(c[0] and c[1] == c[2] == "0:01,6" and c[3] == "RECORDE DE HOJE 0:31,2" and c[4], "depois do JÁ! o meio fica limpo: só o cronômetro no alto e, pequeno, o tempo a bater", c)
    row(6.7 < r["wait"] <= 9.31 and r["out"] == ["8", "VOCÊ SAI EM", f"VOCÊ É RÁPIDO: DÁ {round(r['wait'])} s DE VANTAGEM", "8", "VOCÊ SAI EM"], "quem é rápido vê a conta dele (VOCÊ SAI EM 8), no meio e no painel", [r["wait"], r["out"]])
    row(r["own"] == ["3", "", "3", "JÁ!", True], "e depois o 3, 2, 1, JÁ! dele, com as pernas soltando na hora", r["own"])
    row(r["rings"] == [45, 44, 45, 1], "45 garrafinhas na rua; a que uma pessoa pega some só na tela dela", r["rings"])
    w = r["watch"]
    row(w[0] == w[1] == "0:23,4" and w[2] == f"0:{23.4 - r['wait']:04.1f}".replace(".", ",") and w[3] == "RECORDE DE HOJE 0:31,2" and w[4] is False, "o cronômetro é o tempo de cada um, contado da saída dele", w)
    row(r["late"] == [True, True, "LARGADA", "RECORDE DE HOJE 0:31,2", True, True, 0], "quem entra no meio vê a placa e os pórticos certos, a tela dele inteira, e nenhuma garrafinha", r["late"])
    row(r["cost"][0] < 1.0 and r["parts"][0] < 260, f"o peso: {r['cost'][0]:.2f} ms por quadro (o pior, {r['cost'][1]:.1f}), {r['parts'][0]} peças e {r['parts'][1]} painéis só durante a corrida", [r["cost"], r["parts"]])
    f = r.get("first") or ["", "", "", ""]
    row(f[0] == f[2] and f[1].startswith("RECORDE DE HOJE ") and f[3] == "Cheer", "no pórtico da chegada: o tempo de quem acabou de passar e o recorde de hoje, e a capivara comemora", f)
    x = r["result"]
    row(x[0] == x[1] == x[7] and "º LUGAR" in x[2] and "+$" in x[2] and x[5] and x[6], f"quem cruza vê o tempo parar ({x[0]}), o lugar e o dinheiro ({x[2]}), e a tela volta na hora", x)
    row(all(r["done"]), "o resultado some sozinho e os avisos do alto voltam para o lugar", r["done"])
    row(r["red"] == ["0:09", True], "nos 15 segundos finais do limite o cronômetro fica vermelho e conta para trás", r["red"])
    row(r["up"] == ["TEMPO ESGOTADO", "", True] and r["empty"] == ["", True], "no limite: TEMPO ESGOTADO, um só, e some", [r["up"], r["empty"]])
    row(all(r["clean"]) and all(r["clean2"]), "quando acaba, nada fica na rua", [r["clean"], r["clean2"]])
    s = r["sign"]
    row(r["swapped"] and s[0] > 0.2 and s[1] == 0 and s[2] > 0.5 and s[3] > 0.2 and s[4] == 0,
        "a placa com o modelo: o pé bate no último minuto; as asas e o botão, só nos 10 segundos finais; com menos movimento, nada", [r["swapped"], s])
    m = r["model"]
    row(all(r["still"]) and m[0] and m[1] < 0.9 and m[2] == 1 and m[3] == 1 and m[4] and m[5], "os pórticos com o modelo: o pano enche, a hélice gira sem esticar; com menos movimento, aparecem cheios", [r["still"], m])
    g = r["flag"]
    row([x[0] for x in g] == ["3", "1", "0", "0"] and g[1][1] > g[0][1] + 3 and g[1][1] > g[2][1] + 3 and abs(g[2][1] - g[3][1]) < 0.2 and r["star"] == 1, "a capivara sobe a bandeira do 3 até o 1 e desce no JÁ!", [g, r["star"]])
    row(all(r["died"]) and all(r["quit"]), "quem morre ou desiste no meio tem a tela inteira de volta na hora, sem aviso", [r["died"], r["quit"]])
    row(r["english"] == ["RACE IN", "TAP ON GO!", "3", "FINISH"], "em inglês também", r["english"])
    row(len(result["shots"]) == 17, f"{len(result['shots'])} telas desenhadas")
    return lines, bad


def main():
    parts = [p for p in PARTS if f"--{p}" in sys.argv] or PARTS
    scripts = {p: build_script(p) for p in parts}
    if "--script" in sys.argv:
        print("\n".join(scripts.values()))
        return 0
    lines, over = game_check.sized([(f"da tela da corrida ({p})", scripts[p]) for p in parts])
    print("\n".join(lines))
    if over:
        return 1
    total, bad, shots = 0, 0, {}
    for part in parts:
        result = game_check.run_one(f"da tela da corrida ({part})", scripts[part], "240s")
        if result is None:
            return 1
        shots.update(result["shots"])
        lines, failed = (check if part == "contas" else check_scenes)(result)
        # o erro de propósito da última volta das cenas é o único que pode aparecer no Output
        errors = [x for x in result["logs"] if (x["kind"] == "MessageError" or any(t in x["text"] for t in OURS)) and "de propósito" not in x["text"]]
        print("\n".join(lines))
        print(("ok    " if not errors else "FALHOU ") + f"o Output fica sem erro nem aviso do jogo ({len(result['logs'])} linhas) " + "; ".join(x["text"][:300] for x in errors[:5]))
        total, bad = total + len(lines) + 1, bad + failed + (1 if errors else 0)
    if "--dump" in sys.argv:
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump({"shots": shots}, f, ensure_ascii=False)
    print(f"\n{total - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
