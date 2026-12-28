#!/usr/bin/env python3
"""
Confere a SENHA DO DIA (o Barão Toucinho da praça) num servidor do Roblox de verdade (Open Cloud), do botão ao cartão.

    python3 avenida/tools/smoke/senha_check.py                 # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/senha_check.py --script        # só escreve o script
    python3 avenida/tools/smoke/senha_check.py --dump <a.json> # também grava a árvore das telas, a câmera e o porco, para desenhar as fotos
    ... --desenhos                                             # as fotos com as imagens Senha* no lugar do desenho em peças, mesmo antes de elas existirem aqui

Os módulos são os de avenida/src: o Game/DailyCode e o Game/NoteRain do servidor, o porco vivo (CodePig), a tela (CodeGame, CodeScreen, CodeSign), a câmera de
cena (Cutscenes) e as moedas no chão (NoteRain da tela), com o porco montado pelo gerador de agora no mapa publicado.
O DataStore é SEMPRE de mentira: o texto do servidor é trocado antes de ir (FAKE_STORE), e o script nem sai daqui se sobrar uma chamada ao de verdade.
Dublês: os jogadores (um corpo R15), as teclas, os remotos, o save e o relógio do dia. Não exercitado: o dedo num botão, um celular de verdade e o som.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import cofrao_ui_check  # noqa: E402
import game_check  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402

CLIENT = ("CodeGame", "NoteRain")
SERVER = ("Registry", "Models", "Swaps", "RateLimit", "NoteRain", "DiscordInfo", "DailyCode")
FAKE_STORE = ('game:GetService("DataStoreService")', "(_G.Tela.Store :: any)")
SIGNS = ("Coxinha", "Pastel", "Pombo", "Diamante", "Chave", "Colher", "Mascara", "Nota")
GREEN = "4acc62"  # Config.DailyCode.Look.Marks: lugar certo
# o salão de mentira, para os porquinhos em cima do cofre (CodeHome): só o sinal e o quadro dele
HALL = "return { Changed = _G.Tela.HomeChanged, Frame = function() return _G.Tela.HomeFrame end, Now = function() return nil end }"
LABELS = ("Corpo", "Barriga", "OrelhaE", "OrelhaD", "OlhoE", "OlhoD", "Focinho", "Cartola", "Monoculo", "Rabo", "Placa", "Janela1", "Janela2", "Janela3", "Janela4")


def pig_tree():
    """O porco montado agora pelo gerador (builder/porco.py), no lugar do Config.DailyCode.Place."""
    sys.path.insert(0, os.path.join(game_check.AVENIDA, "builder"))
    import porco

    return porco.build()


def pig_parts():
    """As peças do modelo do Blender (o nome e o centro): as do models.json, ou, enquanto ele não chega, uma por rótulo do contrato."""
    with open(os.path.join(game_check.AVENIDA, "art", "blender", "out", "models.json"), encoding="utf-8") as f:
        rows = {r["name"]: r for r in json.load(f)}
    if "BaraoToucinho" in rows:
        return dict(rows["BaraoToucinho"]["part_centers"])
    sys.path.insert(0, os.path.join(game_check.AVENIDA, "builder"))
    import porco

    out = {f"{name}_E9EFFA": porco.SPINS[name][0] if name in porco.SPINS else (0.0, 3.0, 0.0) for name in LABELS}
    out.update({"Corpo_1F2A56": (0.0, 0.165, 0.0), "Pivot": (0.0, 0.0, 0.0)})  # o pedestal também é "Corpo"
    return out


def server_sources():
    out = []
    for name, text in game_check.modules(game_check.GAME):
        if name in SERVER:
            text = text.replace('game:GetService("Players")', "(_G.Tela.Players :: any)")
            if name in ("DailyCode", "DiscordInfo"):
                text = screens_check.swap(text, FAKE_STORE[0], FAKE_STORE[1], name)
                text = screens_check.swap(text, "Now = os.time,", "Now = function() return os.time() + _G.Tela.Shift end,", name)
            if name == "DailyCode":
                text = screens_check.swap(text, "game:BindToClose(function()", "_G.Tela.Closing = (function()", name)
            out.append((name, text))
    return out


def build_script():
    names = screens_check.with_needs(CLIENT)
    parts = ", ".join(f'{{ "{n}", {x}, {y}, {z} }}' for n, (x, y, z) in sorted(pig_parts().items()))
    sources = server_sources()
    icons = [n for n in screens_check.icons_without_id() if not n.startswith("Senha")]
    if "--desenhos" in sys.argv:
        icons += ["Senha" + n for n in SIGNS]
    client = [(n, cofrao_ui_check.client_source(n)) for n in (*names, "CodeHome") if n != "HomeInside"] + [("HomeInside", HALL)]
    for name, text in sources + client:
        if "GetDataStore(" in text.replace("_G.Tela.Store :: any):GetDataStore(", ""):
            raise SystemExit(f"o {name} ainda fala com o DataStore de verdade: nada foi enviado")
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(sources),
        "local CLIENT_SOURCES = " + game_check.lua_list(client),
        "local ICONS_WITHOUT_ID = { " + ", ".join(f'"{n}"' for n in icons) + " }",
        "local TREE = " + game_check.lua_inst(pig_tree()),
        "local PIG_PARTS = { " + parts + " }",
        museum_check.HEAD, museum_check.build_node_source(),
        screens_check.swap(cofrao_ui_check.arvore(), "for _, c in o:GetChildren() do\n\t\tif c:IsA(\"GuiObject\")", "for _, c in if o:IsA(\"GuiObject\") and not o.Visible then {} else o:GetChildren() do\n\t\tif c:IsA(\"GuiObject\")", "a árvore"), BODY,
    ])


BODY = r"""
local RealRun = game:GetService("RunService")
local ServerStorage = game:GetService("ServerStorage")
local function signal()
	local s = { list = {} }
	function s:Connect(fn)
		local c = { fn = fn }
		table.insert(s.list, c)
		return { Connected = true, Disconnect = function() local i = table.find(s.list, c) if i then table.remove(s.list, i) end end }
	end
	s.Once = s.Connect
	function s:Wait() return task.wait() end
	function s:Fire(...) for _, c in table.clone(s.list) do task.spawn(c.fn, ...) end end
	return s
end
if ServerStorage:FindFirstChild("Models3D") then ServerStorage.Models3D:Destroy() end
local place = Instance.new("Folder")
place.Name, place.Parent = "CodeStage", Workspace
local all, byCharacter = {}, {}
local function person(id, name)
	local m = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	m.Name = name
	m.HumanoidRootPart.Anchored = true
	m.Parent = place
	local gui = Instance.new("Folder")
	gui.Name, gui.Parent = "Gui" .. name, game:GetService("StarterGui")
	local attributes = Instance.new("Folder")
	local p = {
		Character = m, UserId = id, Name = name, DisplayName = name, Parent = true, Gui = gui, CharacterAdded = signal(), CharacterRemoving = signal(), ChildAdded = signal(), wallet = 0,
		GetAttribute = function(_, k) return attributes:GetAttribute(k) end, SetAttribute = function(_, k, v) attributes:SetAttribute(k, v) end,
		GetAttributeChangedSignal = function(_, k) return attributes:GetAttributeChangedSignal(k) end,
		WaitForChild = function() return gui end, FindFirstChild = function() return gui end, FindFirstChildOfClass = function() return gui end,
	}
	byCharacter[m] = p
	table.insert(all, p)
	return p
end
local me, friend = person(11, "Lu"), person(22, "Amigo")
local beat, render, event = signal(), signal(), signal()
local binds, steps, keyKind = {}, {}, Enum.UserInputType.Touch
local inputChanged = signal()
local cloud = { data = {}, names = {}, reads = 0, down = false }
_G.Tela = {
	Shift = 0,
	Store = { GetDataStore = function(_, name)
		cloud.names[name] = true
		return { UpdateAsync = function(_, key, change)
			task.wait(0.05)
			if cloud.down then error("502 fora do ar (de mentira)") end
			cloud.reads += 1
			local new = change(cloud.data[key])
			if new ~= nil then cloud.data[key] = new end
			return new
		end, GetAsync = function(_, key)
			task.wait(0.05)
			if cloud.down then error("502 fora do ar (de mentira)") end
			return cloud.data[key]
		end }
	end },
	Players = {
		LocalPlayer = me, GetPlayers = function() return table.clone(all) end, PlayerAdded = signal(), PlayerRemoving = signal(),
		GetPlayerFromCharacter = function(_, m) return byCharacter[m] end,
		GetPlayerByUserId = function(_, id) for _, p in all do if p.UserId == id then return p end end return nil end,
	},
	GuiService = { ReducedMotionEnabled = false, SelectedObject = nil, TouchControlsEnabled = true, GetGuiInset = function() return Vector2.new(0, 58) end, IsTenFootInterface = function() return false end, GetPropertyChangedSignal = function() return signal() end },
	UserInputService = { TouchEnabled = true, KeyboardEnabled = false, MouseEnabled = false, GamepadEnabled = false, PreferredInput = Enum.PreferredInput.Touch, InputBegan = signal(), InputEnded = signal(), InputChanged = signal(),
		LastInputTypeChanged = inputChanged, GetFocusedTextBox = function() return nil end, GetLastInputType = function() return keyKind end, GetPropertyChangedSignal = function() return signal() end },
	RunService = { Heartbeat = beat, RenderStepped = render, PreRender = render, PreSimulation = signal(), IsClient = function() return true end, IsServer = function() return false end, IsStudio = function() return false end,
		BindToRenderStep = function(_, name, priority, fn) steps[name] = { p = priority, fn = fn } end, UnbindFromRenderStep = function(_, name) steps[name] = nil end },
	ContextActionService = { BindActionAtPriority = function(_, name, fn) binds[name] = fn end, BindAction = function(_, name, fn) binds[name] = fn end, UnbindAction = function(_, name) binds[name] = nil end },
	ProximityPromptService = { Enabled = true, PromptTriggered = signal(), PromptButtonHoldBegan = signal(), PromptButtonHoldEnded = signal(), PromptShown = signal(), PromptHidden = signal() },
	StarterGui = { SetCoreGuiEnabled = function() end, SetCore = function() end },
}
local T = _G.Tela
T.HomeChanged, T.HomeFrame = signal(), CFrame.new(300, 260, 300) * CFrame.Angles(0, math.rad(37), 0)
local serverRemote = {} -- o Game/DailyCode põe o OnServerInvoke aqui
local mute = false -- a rede caiu: o servidor não responde
local asks = 0
local robbery = signal() -- o Remotes.Alarm: estão roubando a casa dela
T.Remotes = { WaitForChild = function(_, name)
	if name == "Alarm" then return { OnClientEvent = robbery } end
	if name == "DailyCode" then
		return { InvokeServer = function(_, day, list)
			asks += 1
			task.wait(0.12)
			if mute then task.wait(1e6) end
			local fine, reply = xpcall(serverRemote.OnServerInvoke, debug.traceback, me, day, HttpService:JSONDecode(HttpService:JSONEncode(list)))
			if not fine then
				r.broke = tostring(reply)
				error("o servidor falhou")
			end
			return reply
		end }
	end
	return { OnClientEvent = if name == "Event" then event else signal(), FireServer = function() end }
end }
local oldCamera = Workspace.CurrentCamera
local camera = Instance.new("Camera")
camera.Parent = place
Workspace.CurrentCamera = camera

local pump
local ok, err = xpcall(function()
	local Config = require(Shared.Config)
	local C = Config.DailyCode
	C.From = nil -- as senhas daqui são as que já estão no DataStore de mentira (num dia da conta, a da data valeria mais: discord_spec)
	for name in table.clone(Config.Models) do Config.Models[name] = nil end
	local Rules = require(Shared.CodeRules)
	local Formulas = require(Shared.Formulas)
	local Locale = require(Shared.Locale)
	Locale.Set("pt")
	-- o porco de agora no mapa publicado, sem o banco que saiu do lugar dele
	local map = Workspace:WaitForChild("Map")
	local old = map:FindFirstChild("BaraoToucinho", true)
	if old then old:Destroy() end
	local a = math.rad(C.Place.Angle)
	local spotOf = Vector3.new(math.cos(a), 0, math.sin(a)) * C.Place.Radius
	for _, bench in map.PlazaDecor:GetChildren() do
		if bench.Name == "Bench" and ((bench:GetPivot().Position - spotOf) * Vector3.new(1, 0, 1)).Magnitude < 3 then bench:Destroy() end
	end
	buildNode(TREE, map)
	local pig = map.BaraoToucinho
	local foot = pig.Anchor
	local frame = foot.CFrame
	r.at = { frame.Position.X, frame.Position.Y, frame.Position.Z, frame.LookVector.X, frame.LookVector.Z }

	-- o servidor
	local Registry = require(GameFolder.Registry)
	local told, saves, signs, logged = {}, 0, 0, {}
	local profiles = {}
	for _, p in all do profiles[p] = { CanSave = true, Data = { Tutorial = Config.Tutorial.Steps + 1, Farm = 5, Weapons = { Soco = 1 }, Code = { Day = 0, Tries = {}, Won = false, Total = 0, Marks = 0 } } } end
	Registry.Data = { Get = function(p) return profiles[p] end, Save = function() saves += 1 return true end }
	Registry.Remotes = {
		DailyCode = serverRemote, NotifyAll = function(key, args) table.insert(told, key .. ":" .. tostring(args.name) .. ":" .. tostring(args.n)) end, NotifyPlayer = function(_, key) table.insert(told, key) end,
		Event = { FireClient = function(_, p, kind, data) if p == me then event:Fire(kind, data) end end },
	}
	local DailyCode, CodeGame = nil, nil
	Registry.Economy = { AddWallet = function(p, amount) p.wallet += amount end, Push = function(p) if p == me and CodeGame then CodeGame.SetSnapshot(DailyCode.State(me)) end end }
	Registry.Plots = { SetSignAttributes = function() signs += 1 end }
	Registry.Analytics = { Log = function(_, name, value) table.insert(logged, name .. value) end }
	local carrying = false
	Registry.Carry = { IsCarrying = function() return carrying end }
	Registry.RateLimit = require(GameFolder.RateLimit)
	require(GameFolder.Models).Init()
	Registry.NoteRain = require(GameFolder.NoteRain)
	Registry.NoteRain.Init()
	Registry.DiscordInfo = require(GameFolder.DiscordInfo)
	DailyCode = require(GameFolder.DailyCode)
	Registry.DailyCode = DailyCode
	Registry.DiscordInfo.Init()
	local today = Rules.Day(os.time())
	local CODE = "3715" -- Pombo, Mascara, Coxinha, Chave
	cloud.data[Rules.Key(today)] = { Code = CODE, Opened = 1283 }
	cloud.data[Rules.Key(today + 1)] = { Code = "6482", Opened = 0 }
	cloud.data[Rules.Key(today + 2)] = { Code = "8152", Opened = 40 }
	DailyCode.Init()
	task.wait(0.3)
	local prompt = foot.PromptPoint:FindFirstChild("CodePrompt")
	r.prompt = { prompt ~= nil, prompt and prompt.HoldDuration, prompt and prompt:GetAttribute("For"), prompt and prompt:GetAttribute("ActionKey"), prompt and prompt.MaxActivationDistance }
	r.store = { cloud.names.SenhaDoDia_v1 == true, cloud.reads }
	r.discord = { cloud.names.DiscordInfo == true, HttpService:JSONEncode(cloud.data.hoje or {}), Rules.OfDay(20815) }

	local function put(p, x, z, y) p.Character:PivotTo(frame * CFrame.new(x, (y or 0) + 3, z) * CFrame.Angles(0, math.pi, 0)) end
	local function waitFor(test, seconds)
		local t0 = os.clock()
		while not test() do
			if os.clock() - t0 > seconds then return false, os.clock() - t0 end
			task.wait()
		end
		return true, os.clock() - t0
	end
	put(me, 0, -5.4)
	put(friend, 1.2, -9)

	-- os quadros, com a câmera do jogador atrás dele
	local CAMERA = Enum.RenderPriority.Camera.Value
	pump = RealRun.Heartbeat:Connect(function(dt)
		local list = {}
		for _, s in steps do table.insert(list, s) end
		table.sort(list, function(x, y) return x.p < y.p end)
		for _, s in list do if s.p < CAMERA then s.fn(dt) end end
		local root = me.Character and me.Character:FindFirstChild("HumanoidRootPart")
		if root and camera.CameraType ~= Enum.CameraType.Scriptable then
			local focus = root.Position + Vector3.new(0, 1.5, 0)
			camera.CFrame = CFrame.lookAt(focus - root.CFrame.LookVector * 12 + Vector3.new(0, 4, 0), focus)
			camera.FieldOfView = 70
		end
		for _, s in list do if s.p >= CAMERA then s.fn(dt) end end
		render:Fire(dt)
		beat:Fire(dt)
	end)

	local Client = makeFolder(ReplicatedStorage, "ClientCheck", CLIENT_SOURCES)
	local UIKit = require(Client.UIKit)
	local view = Vector2.new(812, 375)
	UIKit.viewport = function() return view end
	local realButton, realBare = UIKit.button, UIKit.bare
	UIKit.button = function(props, text, fn) local b, t = realButton(props, text, fn) press[b] = fn return b, t end
	UIKit.bare = function(props, text, fn) local b, t = realBare(props, text, fn) press[b] = fn return b, t end
	require(Client.Skin).Enable()
	local FX = require(Client.FX)
	local sounds = {}
	FX.Sound = function(name, _, volume, speed) table.insert(sounds, { name, speed or 1, volume or 1 }) return nil end
	local puffs = 0
	local realPuff = FX.Puff
	FX.Puff = function(...) puffs += 1 return realPuff(...) end
	require(Client.NoteRain).Start()
	local Cutscenes = require(Client.Cutscenes)
	local Pig = require(Client.CodePig)
	CodeGame = require(Client.CodeGame)
	me:SetAttribute("Tutorial", Config.Tutorial.Steps + 1)
	local toasts = {}
	CodeGame.SetSnapshot(DailyCode.State(me))
	CodeGame.Start(function(text) table.insert(toasts, text) end)
	r.ready = { waitFor(Pig.Ready, 5) }
	task.wait(0.2)
	local hud = Instance.new("ScreenGui") -- a tela do jogo por baixo: some e volta
	hud.Name, hud.Parent = "AvenidaHud", me.Gui

	-- as peças dele, paradas: a volta tem de ser exata
	local home = {}
	for _, d in pig:GetDescendants() do if d:IsA("BasePart") then home[d] = d.CFrame end end
	local function astray() -- quanto a peça mais longe do lugar está longe (studs, e o maior giro em graus)
		local far, turned = 0, 0
		for d, cf in home do
			far = math.max(far, (d.Position - cf.Position).Magnitude)
			local _, angle = (cf:ToObjectSpace(d.CFrame)):ToAxisAngle()
			turned = math.max(turned, math.deg(angle))
		end
		return { far, turned }
	end
	local function of(label) for d in home do if d.Name == label then return d end end return nil end
	local function moved(label) local d = of(label) local _, angle = home[d]:ToObjectSpace(d.CFrame):ToAxisAngle() return (d.Position - home[d].Position).Magnitude + math.deg(angle) / 40 end
	local plate = pig.PlacaTexto.Gui
	local function plaque() return { plate.Title.Visible, plate.Wait.Visible, plate.Wait.Text, plate.New.Visible } end
	local function windows()
		local list = {}
		for i = 1, C.Slots do
			local part = FX.Folder():FindFirstChild("CodeWindow" .. i)
			local card = part.Gui.Card
			local at = frame:PointToObjectSpace(part.Position)
			list[i] = { card:FindFirstChild("Sign") ~= nil, card.Ask.Visible, card.BackgroundColor3:ToHex(), at.X, at.Y, at.Z, card:FindFirstChild("Check") ~= nil }
		end
		return list
	end
	r.idle = { plaque(), windows() }

	local function gui() return me.Gui:FindFirstChild("AvenidaCode") end
	local function code() return gui() and gui():FindFirstChild("Code") end
	local function tap(name) local b = code():FindFirstChild(name, true) task.spawn(press[b]) end -- como no jogo: cada toque é uma thread
	local function text(name) local o = code() and code():FindFirstChild(name, true) return if o and o.Visible then o.Text else nil end
	local function free() return camera.CameraType ~= Enum.CameraType.Scriptable and not Cutscenes.Busy() and hud.Enabled and me:GetAttribute("HandsBusy") == nil and T.ProximityPromptService.Enabled == true
		and T.GuiService.TouchControlsEnabled == true and binds.AvenidaCodeKeys == nil and gui() == nil end
	local function rows() local n = 0 for i = 1, C.Tries do if code().History["Row" .. i .. "_1"]:FindFirstChild("Sign") then n += 1 end end return n end
	local function busy() return code() and code().Bottom.Try:FindFirstChildWhichIsA("TextLabel") and code().Bottom.Try:GetAttribute("Busy") == true end
	local function guess(list) for _, n in list do tap("Key" .. n) end tap("Try") end
	local function set(w, h, kind)
		view = Vector2.new(w, h)
		T.UserInputService.TouchEnabled, T.UserInputService.KeyboardEnabled = kind == "touch", kind ~= "touch"
		keyKind = if kind == "touch" then Enum.UserInputType.Touch else Enum.UserInputType.Keyboard
		inputChanged:Fire(keyKind)
	end
	-- a câmera no quadro do porco: de onde olha, e em que parte da tela cai um ponto dele
	local function onScreen(point)
		local p = camera.CFrame:PointToObjectSpace(frame * point)
		local half = math.tan(math.rad(camera.FieldOfView / 2))
		return { 0.5 + p.X / (-p.Z * half * view.X / view.Y) / 2, 0.5 - p.Y / (-p.Z * half) / 2 }
	end
	-- as fotos: a árvore das telas (e, embaixo dela, o que as quatro janelas mostram), a câmera e as peças soltas (moedas, bochechas) no quadro do porco
	out.shots = {}
	out.puff = C.Puff
	out.place = { frame:GetComponents() }
	local function thin(n, k) -- o contorno das janelas é do SurfaceGui: encolhe com elas
		if n.class == "UIStroke" then n.w *= k end
		for _, c in n.children or {} do thin(c, k) end
		return n
	end
	local function shot(name, act, t)
		local guis = {}
		for _, g in me.Gui:GetChildren() do if g:IsA("ScreenGui") and g.Enabled then table.insert(guis, g) end end
		table.sort(guis, function(x, y) return x.DisplayOrder < y.DisplayOrder end)
		local tree = { class = "ScreenGui", name = "Tela", children = {} }
		local belly = { class = "Frame", name = "Barriga", pos = { 0, 0, 0, 0 }, size = { 1, 0, 1, 0 }, z = 1, children = {} }
		for i = 1, C.Slots do
			local glass = FX.Folder():FindFirstChild("CodeWindow" .. i) -- (na cena, ela balança com a barriga)
			local half, card = glass.Size.X / 2, glass.Gui.Card
			local a_, b_ = onScreen(frame:PointToObjectSpace((glass.CFrame * CFrame.new(half, half, 0)).Position)), onScreen(frame:PointToObjectSpace((glass.CFrame * CFrame.new(-half, -half, 0)).Position))
			table.insert(belly.children, { class = "Frame", name = "Janela" .. i, pos = { a_[1], 0, a_[2], 0 }, size = { b_[1] - a_[1], 0, b_[2] - a_[2], 0 }, z = 1,
				children = { thin(round(dump(card)), (b_[2] - a_[2]) * view.Y / (half * 240)) } })
		end
		table.insert(tree.children, belly)
		for i, g in guis do table.insert(tree.children, { class = "Frame", name = g.Name, pos = { 0, 0, 0, 0 }, size = { 1, 0, 1, 0 }, z = i + 1, children = round(dump(g)).children or {} }) end
		local function solids(from, most)
			local rows = {}
			for _, d in if from then from:GetDescendants() else {} do
				if d:IsA("BasePart") and d.Transparency < 1 and d.LocalTransparencyModifier < 1 and #rows < most then
					local mesh = d:FindFirstChildOfClass("SpecialMesh")
					local kind = if mesh and mesh.MeshType == Enum.MeshType.Sphere then 6 elseif d:IsA("Part") and d.Shape == Enum.PartType.Cylinder then 2 elseif d:IsA("Part") and d.Shape == Enum.PartType.Ball then 0 else 1
					table.insert(rows, { kind, { frame:ToObjectSpace(d.CFrame):GetComponents() }, { d.Size.X, d.Size.Y, d.Size.Z }, tonumber(d.Color:ToHex(), 16), d.Material.Name, d.Transparency })
				end
			end
			return round(rows)
		end
		local rel = frame:ToObjectSpace(camera.CFrame)
		out.shots[name] = { w = view.X, h = view.Y, lang = "pt", tree = tree, cam = { rel:GetComponents() }, fov = camera.FieldOfView, act = act, t = t, loose = solids(FX.Folder(), 60), coins = solids(Workspace:FindFirstChild("AvenidaNoteRain"), 160), pig = solids(pig, 140), pose = if act then Rules.Pose(act, t, UIKit.lessMotion()) else nil,
			boom = if act == "Sneeze" then t - C.Scene.Atchim else nil }
	end

	-- 1) o botão do porco: a câmera chega na barriga, a tela do jogo sai e as mãos ficam ocupadas
	T.ProximityPromptService.PromptTriggered:Fire(prompt, friend)
	task.wait(0.1)
	r.notMe = gui() == nil
	T.ProximityPromptService.PromptTriggered:Fire(prompt, me)
	task.wait(C.View.Blend + 0.25)
	local eye = frame:PointToObjectSpace(camera.CFrame.Position)
	r.open = { gui() ~= nil, camera.CameraType == Enum.CameraType.Scriptable, hud.Enabled, me:GetAttribute("HandsBusy"), T.ProximityPromptService.Enabled, T.GuiService.TouchControlsEnabled, { eye.X, eye.Y, eye.Z },
		onScreen(Vector3.new(0, C.View.High, -1.95)), onScreen(Vector3.new(0, C.View.Low, -1.95)), onScreen(Vector3.new(C.Windows[1], 3, -1.95)), onScreen(Vector3.new(C.Windows[4], 3, -1.95)) }
	r.hidden = { me.Character.Head.LocalTransparencyModifier, friend.Character.Head.LocalTransparencyModifier }
	local lamp = nil -- o poste atrás dele
	for _, item in map.PlazaDecor:GetChildren() do
		local at = item:IsA("Model") and item:FindFirstChild("Anchor") and frame:PointToObjectSpace(item.Anchor.Position)
		if at and math.abs(at.X) < 2 and at.Z > 3 and at.Z < 8 then lamp = item end
	end
	local function lampSeen() local most = nil for _, d in if lamp then lamp:GetDescendants() else {} do if d:IsA("BasePart") then most = math.min(most or 1, d.LocalTransparencyModifier) end end return most end
	r.lamp = { lampSeen() }
	r.hint = text("Text")
	r.cinema = {}
	local film = me.Gui:FindFirstChild("AvenidaCinema")
	for _, name in { "BarTop", "BarBottom", "Skip" } do local o = film and film:FindFirstChild(name) table.insert(r.cinema, film ~= nil and (o == nil or not o.Visible)) end
	-- 2) as teclas: escolher, tirar, apagar; TENTAR sem as quatro não pede nada
	tap("Key1") tap("Key2") tap("Key1") tap("Key3") tap("Tap2")
	task.wait(0.05)
	r.typed = { code().Bottom.Tray.Slot1:FindFirstChild("Sign") ~= nil, code().Bottom.Tray.Slot2:FindFirstChild("Sign") ~= nil, windows() }
	tap("Try")
	r.tooFew = { asks, text("Text") }
	tap("Erase") tap("Erase")
	-- 3) o primeiro palpite: as quatro viram uma por uma, e ele ri
	local t0 = os.clock()
	table.clear(sounds)
	guess({ 1, 2, 3, 4 })
	task.wait(0.05)
	r.waiting = { busy(), asks }
	tap("Key5")
	local laughed, widest = waitFor(function() return moved("Barriga") > 0.05 end, 4), 0
	r.laughAt = os.clock() - t0
	for _ = 1, 20 do task.wait() widest = math.max(widest, moved("Barriga"), moved("OrelhaE")) end
	r.laugh = { laughed, widest, rows(), windows(), busy() == true, code().Bottom.Key1.Known.Visible, code().Bottom.Key2.Known.Visible, text("Chances") }
	r.pitch = {}
	for _, s in sounds do if s[1] == "Grab_Comum" and s[3] > 0.5 then table.insert(r.pitch, s[2]) end end -- (as teclas soam mais baixo)
	-- as teclas já valem no meio da risada; ela acaba e ele volta ao lugar, certinho
	tap("Key5") tap("Key1")
	r.early = { code().Bottom.Tray.Slot1:FindFirstChild("Sign") ~= nil }
	local function settled() -- (parado, ele pisca de vez em quando: espera um instante em que tudo está no lugar)
		local at = nil
		waitFor(function() at = astray() return at[1] < 1e-3 and at[2] < 0.1 end, 6) -- (num servidor lento a risada acaba bem depois)
		return at
	end
	r.home1 = settled()
	r.secret = { DailyCode.State(me).Code == nil, #DailyCode.State(me).Tries }
	tap("Key6") tap("Key3") tap("Try")
	waitFor(function() return rows() == 2 end, 4)
	task.wait(C.Scene.Laugh + 0.3)
	tap("Key3") tap("Key7")
	task.wait(0.1)
	shot("jogo_celular")
	-- 4) sair andando no meio e voltar: os palpites continuam lá
	local real = me.Character.Humanoid
	local legs = Instance.new("Humanoid")
	r.leftBefore = gui() ~= nil
	tap("Close")
	r.closed = { waitFor(free, 2) }
	task.wait(0.4)
	r.lamp[2] = lampSeen()
	r.shown = { me.Character.Head.LocalTransparencyModifier, friend.Character.Head.LocalTransparencyModifier, windows(), plaque() }
	T.ProximityPromptService.PromptTriggered:Fire(prompt, me)
	task.wait(0.2)
	r.back = { gui() ~= nil, rows(), text("Chances") }
	-- o mesmo palpite: não gasta
	guess({ 1, 2, 3, 4 })
	waitFor(function() return not busy() end, 3)
	r.same = { text("Text"), rows(), #profiles[me].Data.Code.Tries }
	-- a rede caiu: a tela avisa e as teclas voltam
	mute = true
	Config.DailyCode.UI.Wait = 0.8
	tap("Try")
	waitFor(function() return not busy() end, 3)
	r.mute = { text("Text"), #profiles[me].Data.Code.Tries }
	mute = false
	Config.DailyCode.UI.Wait = 8
	for _ = 1, 4 do tap("Erase") end
	-- 5) abriu na terceira: o espirro, as moedas e o cartão
	table.clear(sounds)
	local wallet = me.wallet
	guess({ 3, 7, 1, 5 })
	waitFor(function() return code().Skip.Visible end, 4)
	local start = os.clock()
	r.stage = { code().Bottom.Visible, code().History.Visible, code().Skip.Visible, code().Close.Visible }
	local peakHat, peakCheek, boomAt, lurch, low, word, slow = 0, 0, nil, 0, 0, false, 0
	local shots = { [0.75] = "treme", [1.42] = "segura", [1.9] = "atchim", [2.5] = "chuva" }
	while os.clock() - start < 3.6 and code() and code().Skip.Visible do
		task.wait()
		local t = os.clock() - start
		peakHat = math.max(peakHat, of("Cartola").Position.Y - home[of("Cartola")].Position.Y)
		low = math.min(low, of("Cartola").Position.Y - home[of("Cartola")].Position.Y)
		lurch = math.max(lurch, moved("Focinho"))
		for _, d in FX.Folder():GetChildren() do if d.Name == "CodeCheek" and d.Transparency < 1 then peakCheek = math.max(peakCheek, d.Size.X) end end
		if not boomAt and puffs > 0 then boomAt = t end
		for at, name in shots do if t >= at and not out.shots[name .. "_celular"] then local s0 = os.clock() shot(name .. "_celular", "Sneeze", t) slow = math.max(slow, os.clock() - s0) end end
		word = word or gui():FindFirstChild("Atchim") ~= nil
	end
	r.sneeze = { os.clock() - start, peakHat, low, peakCheek, boomAt or -1, lurch, word, slow }
	task.wait(1)
	r.home2 = settled()
	r.card = { text("How"), text("Money"), text("Total"), text("Left"), text("Fresh"), code().Card:FindFirstChild("World") and code().Card.World.Text, code().Card.Done:FindFirstChildWhichIsA("TextLabel").Text, code().Card:FindFirstChild("Square3_4") ~= nil, code().Card:FindFirstChild("Square4_1") == nil, code().Card:FindFirstChild("Sign", true) == nil, windows() }
	r.cardAt = { onScreen(Vector3.new(0, 3, -1.95)), onScreen(Vector3.new(2.6, 3, -1.95)) }
	shot("cartao_celular")
	tap("Done")
	r.done = { waitFor(free, 2) }
	-- as moedas: só as dele, na frente do porco, fora das flores; passando por elas o dinheiro entra uma vez só
	local income = Formulas.FarmIncome(5)
	local coins = {}
	for _, d in FX.Folder():GetDescendants() do if d:IsA("Model") and d:FindFirstAncestorWhichIsA("Folder") and string.match(d.Name, "^Coin") then table.insert(coins, d) end end
	local prize = Rules.Money(C.Minutes[3], income, require(Shared.MissionRules).Zone(profiles[me].Data.Weapons))
	r.prize = { profiles[me].Data.Code.Won, profiles[me].Data.Code.Total, prize, me.wallet - wallet }
	local before = os.clock()
	while os.clock() - before < 14 do
		-- uma passada em espiral pela frente dele
		local k = (os.clock() - before) / 14
		local ang, far = k * math.pi * 14, 1 + 10 * k
		put(me, math.sin(ang) * far, -C.Rain.Ahead + math.cos(ang) * far)
		task.wait()
	end
	r.paid = { me.wallet - wallet, saves, #told, told[1], logged[1] }
	r.again = { DailyCode.State(me).Code, DailyCode.State(me).World, DailyCode.State(me).Total }
	put(me, 0, -5.4)
	task.wait(0.2)
	r.over = { plaque(), windows() }
	T.ProximityPromptService.PromptTriggered:Fire(prompt, me)
	task.wait(1.2)
	r.reopen = { code() and code():FindFirstChild("Card") ~= nil, text("Money"), code() and code().Card.Done:FindFirstChildWhichIsA("TextLabel").Text }
	-- 6) meia-noite com o cartão aberto: fecha, e a senha é outra
	tap("Done")
	waitFor(free, 2)
	T.Shift = Rules.Left(os.time()) + 5
	DailyCode.System.Turn()
	task.wait(0.4)
	r.newDay = { plaque(), DailyCode.State(me).Over, DailyCode.State(me).Total, #DailyCode.State(me).Tries }
	r.discord[4] = HttpService:JSONEncode(cloud.data.hoje or {})

	-- 7) no computador, com o teclado: por pouco (engole seco), e depois perde nas seis
	set(1280, 720, "keys")
	T.ProximityPromptService.PromptTriggered:Fire(prompt, me)
	task.wait(C.View.Blend + 0.2)
	local function key(k) binds.AvenidaCodeKeys(nil, Enum.UserInputState.Begin, { KeyCode = Enum.KeyCode[k] }) end
	r.numbers = code().Bottom.Key1.Number.Visible
	key("One") key("Six") key("Backspace") key("Backspace") key("Six") key("Four") key("Eight") key("Three") key("Return")
	waitFor(function() return rows() == 1 end, 4)
	task.wait(0.25)
	local lids = 0
	for _ = 1, 15 do task.wait() lids = math.max(lids, moved("OlhoE")) end
	local wet = false
	for _, d in FX.Folder():GetChildren() do if d.Name == "CodeSweat" and d.Transparency < 1 then wet = true end end
	r.near = { lids, wet, code().Bottom.Tray.Slot1:FindFirstChild("Sign") ~= nil, code().Bottom.Tray.Slot4:FindFirstChild("Sign") ~= nil }
	shot("quase_pc", "Gulp", 0.5)
	task.wait(0.8)
	for _ = 1, 4 do key("Backspace") end
	for i, g in { "1234", "5678", "2468", "1357" } do
		for ch in string.gmatch(g, ".") do key(({ "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight" })[tonumber(ch)]) end
		key("Return")
		waitFor(function() return rows() == i + 1 end, 4)
		task.wait(1.2)
		for _ = 1, 4 do key("Backspace") end
		task.wait(0.3)
	end
	r.last = { text("Chances"), rows() }
	key("Six") key("Four")
	task.wait(0.1)
	shot("jogo_pc")
	key("Two") key("One") key("Return")
	r.lostCard = { waitFor(function() return code() and code():FindFirstChild("Card") ~= nil end, 6) }
	task.wait(1.1)
	r.lost = { text("How"), text("Was"), text("Money"), text("Total"), windows(), code().Card.Story.Code1:FindFirstChild("Sign") ~= nil }
	shot("perdeu_pc")
	key("Return")
	r.keyClose = { waitFor(free, 2) }
	r.lostSave = { profiles[me].Data.Code.Total, profiles[me].Data.Code.Won, profiles[me].Data.Code.Marks }

	-- 8) em pé, com menos movimento; na véspera de um marco (o 7º cofre: o porquinho de bronze); de primeira
	T.Shift += 86400
	DailyCode.System.Turn()
	profiles[me].Data.Code.Total, profiles[me].Data.Code.Marks = 6, 1
	me:SetAttribute("LessMotion", true)
	set(390, 844, "touch")
	CodeGame.SetSnapshot(DailyCode.State(me))
	put(me, 0, -5.4)
	task.wait(0.3)
	T.ProximityPromptService.PromptTriggered:Fire(prompt, me)
	task.wait(0.4)
	r.tall = { onScreen(Vector3.new(0, C.View.High, -1.95)), onScreen(Vector3.new(0, C.View.Low, -1.95)) }
	guess({ 1, 2, 3, 4 })
	waitFor(function() return rows() == 1 end, 4)
	task.wait(1.2)
	tap("Key8") tap("Key1")
	task.wait(0.1)
	shot("jogo_empe")
	for _ = 1, 4 do tap("Erase") end
	guess({ 8, 1, 5, 2 })
	waitFor(function() return code().Skip.Visible end, 4)
	task.wait(0.3)
	local shaken = moved("Corpo")
	task.spawn(press[code().Skip])
	r.skip = { waitFor(function() return code() and code():FindFirstChild("Card") ~= nil end, 0.5) }
	task.wait(0.2)
	r.calm = { shaken, settled() }
	r.gift = { code().Card.Story:FindFirstChild("Mark") ~= nil, code().Card.Story.Mark.Text.Text, text("Pig"), signs, profiles[me].Data.Code.Marks }
	shot("cartao_empe")
	set(812, 375, "touch")
	code().Parent:Destroy() -- (o tamanho mudou: a tela de verdade se refaz; aqui, abre outra)
	CodeGame.Close()
	waitFor(function() return camera.CameraType ~= Enum.CameraType.Scriptable end, 2)
	me:SetAttribute("LessMotion", nil)
	T.ProximityPromptService.PromptTriggered:Fire(prompt, me)
	task.wait(1.3)
	shot("marco_celular")
	-- 9) uma pancada no meio devolve tudo; e quem não pode nem abre
	me.Character:SetAttribute("Knocked", true)
	r.knocked = { waitFor(free, 2) }
	me.Character:SetAttribute("Knocked", nil)
	task.wait(0.3)
	r.refused = {}
	for i, case in { function() me:SetAttribute("Tutorial", 1) end, function() me.Character:SetAttribute("Carrying", 500) end, function() me:SetAttribute("Chased", true) end } do
		case()
		T.ProximityPromptService.PromptTriggered:Fire(prompt, me)
		task.wait(0.05)
		r.refused[i] = { gui() == nil, toasts[#toasts] }
		me:SetAttribute("Tutorial", Config.Tutorial.Steps + 1) me.Character:SetAttribute("Carrying", nil) me:SetAttribute("Chased", nil)
	end
	put(me, 0, -40)
	r.far = serverRemote.OnServerInvoke(me, Rules.Day(os.time() + T.Shift), { 1, 2, 3, 4 }).Why
	put(me, 0, -5.4)

	-- 9b) um dia da conta da data (é como o jogo está desde 28/12/2026): outra senha gravada por engano não vale, e o placar e o recado do Discord seguem
	T.Shift += 86400
	local lawDay = Rules.Day(os.time() + T.Shift)
	C.From = lawDay
	cloud.data[Rules.Key(lawDay)] = { Code = if Rules.OfDay(lawDay) == "1234" then "4321" else "1234", Opened = 7 }
	DailyCode.System.Turn()
	task.wait(0.4)
	local kept = cloud.data[Rules.Key(lawDay)]
	r.law = { kept.Code == Rules.OfDay(lawDay), kept.Opened, (cloud.data.hoje or {}).senhaNumeros == Rules.OfDay(lawDay), DailyCode.State(me).Over }
	C.From = nil

	-- 10) o modelo do Blender chega depois (Game/Swaps): as peças novas mexem, o pedestal não
	T.Shift += 86400
	cloud.down = true
	DailyCode.System.Turn()
	task.wait(0.3)
	local models = ReplicatedStorage:FindFirstChild("Models3D") or Instance.new("Folder")
	models.Name, models.Parent = "Models3D", ReplicatedStorage
	local m = Instance.new("Model")
	m.Name = "BaraoToucinho"
	for _, row in PIG_PARTS do
		local p = Instance.new("Part")
		p.Name, p.Anchored, p.Size, p.CFrame, p.Parent = row[1], true, Vector3.one * 0.4, CFrame.new(row[2], row[3], row[4]), m
	end
	m.Parent = models
	Registry.Swaps = require(GameFolder.Swaps)
	pcall(Registry.Swaps.Init)
	r.swapped = { waitFor(function() return pig:GetAttribute("Swapped") ~= nil end, 6) }
	task.wait(0.5)
	home = {}
	for _, d in pig:GetDescendants() do if d:IsA("BasePart") then home[d] = d.CFrame end end
	Pig.Hold("Sneeze", 1.75)
	local parts = {}
	for d, cf in home do
		local label = string.match(d.Name, "^(%a+%d?)_") or d.Name
		local _, angle = cf:ToObjectSpace(d.CFrame):ToAxisAngle()
		local go = (d.Position - cf.Position).Magnitude + math.deg(angle) / 40
		parts[label] = math.max(parts[label] or 0, go)
		if d.Name == "Corpo_1F2A56" then r.pedestal = go end
	end
	r.model = parts
	Pig.Rest()
	Pig.Act("Laugh")
	task.wait(1.1)
	r.home3 = settled()
	r.warned = {}
	Pig.Rest()

	-- 11) os porquinhos em cima do cofre da casa: nada, a coleção começando, tudo, e o modelo do Blender no lugar das peças
	local Layout = require(Shared.HomeLayout)
	local plot = Workspace:WaitForChild("Plots"):WaitForChild("Plot1")
	local before = plot:GetAttribute("CodePig")
	plot:SetAttribute("CodePig", nil)
	require(Client.CodeHome).Start()
	local function shelf()
		local list, hall = {}, Workspace:FindFirstChild("AvenidaCodeHome")
		for _, one in if hall then hall:GetChildren() else {} do
			local low, high, color, front, count = math.huge, -math.huge, nil, nil, 0
			for _, d in one:GetDescendants() do
				if d:IsA("BasePart") then
					local at = T.HomeFrame:PointToObjectSpace(d.Position)
					local half = if d.Shape == Enum.PartType.Cylinder then d.Size.X / 2 else d.Size.Y / 2
					low, high, count = math.min(low, at.Y - half), math.max(high, at.Y + half), count + 1
					if string.match(d.Name, "^Corpo") then color = d.Color:ToHex() end
					if string.match(d.Name, "^Claro") or string.match(d.Name, "^Focinho") then front = at.Z - T.HomeFrame:PointToObjectSpace(one:GetPivot().Position).Z end
				end
			end
			list[one.Name] = { low - Layout.Pigs[one.Name].Y, high - low, color, front, count }
		end
		return if hall then list else "sem pasta"
	end
	local function hex(c) return Color3.fromRGB(c[1], c[2], c[3]):ToHex() end
	T.HomeChanged:Fire(1, true)
	task.wait(0.1)
	r.pigs = { next(shelf()) == nil }
	plot:SetAttribute("CodePig", "Bronze")
	task.wait(0.1)
	r.pigs[2] = shelf()
	plot:SetAttribute("CodePig", "Ouro")
	local small = Instance.new("Model")
	small.Name = "Porquinho"
	for _, row in { { "Corpo_FFC634_Metal", 0, 0.9, 0, 1.7 }, { "Focinho_E9A0B4", 0, 1.1, -0.5, 0.2 }, { "Pivot", 0, 0, 0, 0.05 } } do
		local part = Instance.new("Part")
		part.Name, part.Anchored, part.Size, part.CFrame, part.Parent = row[1], true, Vector3.one * row[5], CFrame.new(5, 5, 5) * CFrame.new(row[2], row[3], row[4]), small
	end
	small.Parent = models
	T.HomeChanged:Fire(1, false)
	task.wait(0.1)
	r.pigs[3] = shelf()
	T.HomeChanged:Fire(1, true)
	task.wait(0.1)
	r.pigs[4] = shelf()
	r.pigs[5] = { hex(C.Pigs.Bronze), hex(C.Pigs.Prata), hex(C.Pigs.Ouro), hex(C.Pigs.Shadow) }
	T.HomeChanged:Fire(1, false)
	plot:SetAttribute("CodePig", before)

	-- 12) estão roubando a casa dela com a senha aberta: a tela sai da frente, e o alarme de verdade (o Alarm, o ScreenTurn e a sirene) aparece
	T.Shift += 86400
	cloud.down = false
	cloud.data[Rules.Key(Rules.Day(os.time() + T.Shift))] = { Code = CODE, Opened = 0 }
	DailyCode.System.Turn()
	task.wait(0.4)
	CodeGame.SetSnapshot(DailyCode.State(me))
	local Alarm = require(Client.Alarm)
	T.Alarm = Alarm
	local notes = Instance.new("ScreenGui") -- a tela dos avisos, onde a faixa mora: a senha a esconde
	notes.Name, notes.Parent = "AvenidaToasts", me.Gui
	Alarm.Start(notes)
	put(me, 0, -5.4)
	CodeGame.Open()
	task.wait(3)
	local function seen() return notes.AlarmBanner.Visible and notes.Enabled end
	r.robbed = { gui() ~= nil, notes.Enabled, seen() }
	plot:SetAttribute("Robber", friend.UserId)
	robbery:Fire(true, friend.Name, 1, { Id = friend.UserId, Horn = true })
	local _, left = waitFor(function() return gui() == nil end, 4)
	local _, shown = waitFor(seen, 4)
	task.wait(0.3)
	r.robbed[4], r.robbed[5], r.robbed[6], r.robbed[7] = left, left + shown, seen(), free()
	plot:SetAttribute("Robber", nil)
	robbery:Fire(false)
	task.wait(0.5)
	r.robbed[8] = seen()
end, debug.traceback)
if pump then pump:Disconnect() end
if not ok then out.err = tostring(err) end
Workspace.CurrentCamera = oldCamera
return answer_(out)
"""


def check(result):
    lines, bad = [], 0
    data = result["r"]

    def row(good, text):
        nonlocal bad
        lines.append(("ok     " if good else "FALHOU ") + text)
        bad += not good

    def get(name, default=None):
        return data.get(name, default)

    def pick(name, n):
        v = get(name) or []
        return list(v) + [None] * (n - len(v))

    def near(a, b, eps=0.02):
        return isinstance(a, (int, float)) and abs(a - b) <= eps

    row("err" not in result, "o roteiro foi até o fim" + ("" if "err" not in result else ": " + str(result.get("err"))[:900]))
    row(get("broke") is None, f"o servidor respondeu a todos os palpites sem erro {get('broke') or ''}")
    row(pick("store", 1)[0] is True, f"o servidor pede o DataStore da senha pelo nome certo (de mentira aqui: {get('store')})")
    disc = pick("discord", 4)
    first, second = (json.loads(x) if isinstance(x, str) and x.startswith("{") else {} for x in (disc[1], disc[3]))
    row(disc[0] is True and first.get("senha") == "Pombo, Máscara, Coxinha, Chave" and first.get("senhaNumeros") == "3715" and re.match(r"20\d\d-\d\d-\d\d$", str(first.get("dia"))),
        f"o recado do Discord sai no DiscordInfo, chave hoje, com a senha que vale: {disc[1]}")
    row(re.match(r"20\d\d-\d\d-\d\dT\d\d:[03]2:30-03:00$", str(first.get("proximoDelegado"))) and first.get("delegadoCadaMinutos") == 30, "e com a próxima vinda do Delegado Robô")
    row(second.get("senhaNumeros") == "6482" and second.get("diaNumero") == first.get("diaNumero", 0) + 1, f"na virada do dia o recado muda sozinho: {disc[3]}")
    row(disc[2] == "3471", f"a conta da data dá a mesma senha que o robô do Discord calcula ({disc[2]})")
    law = pick("law", 4)
    row(law[0] is True and law[1] == 7, f"num dia da conta, a senha errada que estava gravada vira a da data, e o placar fica ({law})")
    row(law[2] is True and law[3] is False, "e o recado do Discord leva a da data")
    p = pick("prompt", 5)
    row(p[0] is True and near(p[1], 0.3) and p[2] == "All" and p[3] == "PROMPT_CODE", f"o botão TENTAR A SENHA: segurar 0,3 s, para todos ({p})")
    row(pick("ready", 1)[0] is True, "o porco acorda na tela")
    idle = pick("idle", 2)
    row(bool(idle[0]) and idle[0][0] is True and idle[0][1] is False and idle[0][3] is True and all(w[0] is False and w[1] is True for w in idle[1] or []), f"quem ainda não jogou vê SENHA DO DIA, o ! e quatro interrogações ({idle[0]})")
    row(get("notMe") is True, "o botão de outra pessoa não abre a minha tela")
    o = pick("open", 11)
    row(o[:3] == [True, True, False] and o[3] is True and o[4] is False and o[5] is False, f"abriu: a câmera é da tela, o resto sai, as mãos e os botões do mundo param ({o[:6]})")
    eye = o[6] or [9, 9, 9]
    row(near(eye[0], 0, 0.05) and eye[2] < -8 and 1 < eye[1] < 5, f"a câmera para na frente da barriga ({eye})")
    row(all(isinstance(v, list) for v in o[7:11]) and o[7][1] >= 0 and o[8][1] <= 0.65 and 0.2 < o[9][0] < o[10][0] < 0.8, f"no celular ele cabe inteiro em cima das teclas, e as janelas vão da esquerda para a direita ({o[7:11]})")
    row(get("hidden") == [1, 1], f"o boneco dela e quem está na frente somem só na tela ({get('hidden')})")
    row(get("lamp") == [1, 0], f"o poste que nasceria do chapéu some enquanto a tela está aberta, e volta ({get('lamp')})")
    row(get("cinema") == [True, True, True], "sem as faixas pretas nem o PULAR da cena de câmera")
    t = pick("typed", 3)
    row(t[0] is True and t[1] is False and t[2] and t[2][0][0] is True and t[2][1][1] is True, f"tocar escolhe, tocar de novo tira, e a barriga mostra junto ({t[:2]})")
    row(pick("tooFew", 2)[0] == 0, f"TENTAR sem as quatro não pede nada ao servidor ({get('tooFew')})")
    row(get("waiting") == [True, 1], f"esperando a resposta, os botões descansam ({get('waiting')})")
    la = pick("laugh", 8)
    row(la[0] is True and (la[1] or 0) > 0.08 and la[2] == 1 and la[4] is False, f"errou: as quatro viram, ele ri e as teclas já valem ({la[:3]}, {round(get('laughAt') or 0, 2)} s depois do toque)")
    row(la[5] is True and la[6] is False and la[7] == "5 TENTATIVAS", f"a tecla do que tem na senha ganha a cor, e a conta desce ({la[5:]})")
    pitch = get("pitch") or []
    row(len(pitch) == 4 and all(a < b for a, b in zip(pitch, pitch[1:])), f"um som para cada janela, sempre subindo ({pitch})")
    row(pick("early", 1)[0] is True, "dá para escolher no meio da risada")
    for name, what in (("home1", "da risada"), ("home2", "do espirro"), ("home3", "da risada com o modelo do Blender")):
        h = pick(name, 2)
        row(near(h[0], 0, 0.002) and near(h[1], 0, 0.1), f"depois {what}, cada peça volta exatamente ao lugar ({h})")
    row(get("secret") == [True, 1], f"a senha não vai para a tela antes do fim ({get('secret')})")
    row(pick("closed", 1)[0] is True, "o X devolve a câmera, as telas, as mãos e os botões do mundo")
    s = pick("shown", 4)
    row(s[:2] == [0, 0] and all(w[1] is True for w in s[2] or [[0, 0]]), f"todo mundo volta a aparecer e a barriga volta às interrogações ({s[:2]})")
    row(pick("back", 3)[:2] == [True, 2], f"voltou: os dois palpites continuam lá ({get('back')})")
    sm = pick("same", 3)
    row(sm[0] == "ESSA VOCÊ JÁ TENTOU!" and sm[1:] == [2, 2], f"o mesmo palpite não gasta tentativa ({sm})")
    row(pick("mute", 2) == ["NÃO DEU: TENTE DE NOVO!", 2], f"sem resposta do servidor: avisa e devolve as teclas ({get('mute')})")
    row(get("stage") == [False, False, True, False], f"no espirro some tudo, menos o PULAR ({get('stage')})")
    sn = pick("sneeze", 8)
    row(near(sn[0], 3, 0.25) and 2 < (sn[1] or 0) < 3.4 and (sn[2] or 0) > -0.12 and (sn[3] or 0) > 1.4, f"o espirro dura 3 s, a cartola voa e a bochecha enche ({sn})")
    row(near(sn[4], 1.55, 0.12) and sn[6] is True, f"o ATCHIM sai na hora ({sn[4]})")
    c = pick("card", 11)
    row(c[0] == "ABRI EM 3" and c[1] and c[1].startswith("+$") and c[2] == "1" and c[3] == "FALTAM 2 PARA O PRÓXIMO PRÊMIO" and str(c[4]).startswith("SENHA NOVA EM") and c[5] == "HOJE, 1.284 LADRÕES ABRIRAM" and c[6] == "PEGAR AS MOEDAS", f"o cartão do dia ({c[:7]})")
    row(c[7] is True and c[8] is True and c[9] is True, "as três fileiras de quadradinhos, sem os desenhos")
    row(bool(c[10]) and all(w[0] is False and w[1] is False and w[2] == GREEN and w[6] is True for w in c[10]), "e na barriga, quatro certos verdes: a foto do cartão não conta a senha")
    at = pick("cardAt", 2)
    row(bool(at[0]) and at[0][0] < 0.36, f"o porco vai para o lado do cartão ({at})")
    row(pick("done", 1)[0] is True and pick("reopen", 3)[0] is True and pick("reopen", 3)[1] is None and pick("reopen", 3)[2] == "ATÉ AMANHÃ", f"quem volta no mesmo dia vê o cartão de novo ({get('reopen')})")
    pr, paid = pick("prize", 4), pick("paid", 5)
    row(pr[0] is True and pr[1] == 1 and paid[0] == pr[2] and (paid[0] or 0) > 0, f"as moedas pagam o prêmio inteiro, uma vez só (prêmio {pr[2]}, entrou {paid[0]})")
    row(paid[3] == "CODE_FAST:Lu:3" and (paid[1] or 0) >= 1 and str(paid[4]).endswith("3"), f"salvou, avisou o servidor (abriu em 3) e contou ({paid[1:]})")
    row(pick("again", 3) == ["3715", 1284, 1], f"depois do fim o State traz a senha e o mundo ({get('again')})")
    ov = pick("over", 2)
    row(bool(ov[0]) and ov[0][0] is False and ov[0][1] is True and str(ov[0][2]).startswith("SENHA NOVA EM") and ov[0][3] is False, f"a plaquinha de quem já jogou é o relógio ({ov[0]})")
    row(bool(ov[1]) and all(w[0] is True and w[2] == GREEN and w[6] is False for w in ov[1]), "sem o cartão na tela, a senha volta à barriga (só na tela dela)")
    nd = pick("newDay", 4)
    row(bool(nd[0]) and nd[0][3] is True and nd[1] is False and nd[2] == 1 and nd[3] == 0, f"meia-noite: tudo de novo, e o total fica ({nd})")
    row(get("numbers") is True, "no computador as teclas têm número")
    n = pick("near", 4)
    row((n[0] or 0) > 0.3 and n[1] is True and n[2] is True and n[3] is False, f"por pouco: arregala, sua, e o que ficou verde continua no lugar ({n})")
    row(pick("last", 2) == ["ÚLTIMA TENTATIVA!", 5], f"a última tentativa avisa ({get('last')})")
    lo = pick("lost", 6)
    row(pick("lostCard", 1)[0] is True and lo[0] == "HOJE ELE VENCEU" and lo[1] == "A SENHA ERA" and lo[2] and lo[3] == "1" and lo[5] is True and all(w[0] for w in lo[4] or [[False]]), f"perdeu: a senha aparece no cartão e na barriga, com o consolo ({lo[:4]})")
    row(pick("keyClose", 1)[0] is True and get("lostSave") == [1, False, 0], f"o Enter fecha; perder não zera nada ({get('lostSave')})")
    ta = pick("tall", 2)
    row(bool(ta[0]) and ta[0][1] > 0.05 and ta[1][1] < 0.68, f"em pé ele também cabe ({ta})")
    row(pick("skip", 1)[0] is True, f"o PULAR leva direto ao cartão ({get('skip')})")
    ca = pick("calm", 2)
    row(near(ca[0], 0, 0.02), f"com menos movimento o corpo não treme ({ca})")
    g = pick("gift", 5)
    row(g[0] is True and g[1] == "7 COFRES ABERTOS!" and g[2] == "PORQUINHO DE BRONZE\nNO SEU SALÃO" and (g[3] or 0) >= 1 and g[4] == 2, f"o marco dos 7: o porquinho de bronze ({g})")
    row(pick("knocked", 1)[0] is True, "uma pancada no meio devolve tudo")
    re_ = pick("refused", 3)
    row(all(bool(v) and v[0] is True and v[1] for v in re_), f"no tutorial, com malote ou perseguido, nem abre, e diz por quê ({re_})")
    row(get("far") == "CODE_NO_FAR", f"de longe o servidor recusa ({get('far')})")
    row(pick("swapped", 1)[0] is True, "o modelo do Blender entra no lugar das peças")
    mo = get("model") or {}
    still = [k for k in ("Barriga", "OrelhaE", "OrelhaD", "OlhoE", "OlhoD", "Focinho", "Cartola", "Rabo") if mo.get(k, 0) < 0.02]
    row(not still and near(get("pedestal"), 0, 0.001) and near(mo.get("Placa"), 0, 0.001), f"no modelo todas as peças do contrato mexem, e o pedestal e a plaquinha ficam (paradas: {still}; pedestal {get('pedestal')})")
    h = pick("pigs", 5)
    tint = h[4] or [None] * 4
    a, b = h[1] if isinstance(h[1], dict) else {}, h[3] if isinstance(h[3], dict) else {}
    row(h[0] is True and h[2] == "sem pasta", "o salão sem porquinho não tem nada em cima do cofre, e fora do salão tudo some")
    row(sorted(a) == ["Bronze", "Ouro", "Prata"] and [a[n][2] for n in ("Bronze", "Prata", "Ouro")] == [tint[0], tint[3], tint[3]], f"com o de bronze, os outros dois são sombra ({ {n: v[2] for n, v in a.items()} })")
    row(bool(a) and all(near(v[0], 0, 0.03) and 1.8 < v[1] < 2.6 and (v[3] or 0) > 0.3 and v[4] == 16 for v in a.values()), f"em peças: em pé no tampo, virados para a porta ({a})")
    row(sorted(b) == ["Bronze", "Ouro", "Prata"] and [b[n][2] for n in ("Bronze", "Prata", "Ouro")] == tint[:3] and all(near(v[0], 0.05, 0.05) and (v[3] or 0) > 0.3 and v[4] == 2 for v in b.values()), f"com o de ouro, os três na cor deles, no modelo do Blender ({b})")
    rb = pick("robbed", 8)
    row(rb[:3] == [True, False, False] and (rb[3] or 9) < 0.3 and (rb[4] or 9) <= 1.2 and rb[5] is True and rb[6] is True and rb[7] is False,
        f"estão roubando a casa dela: a senha sai em {round(rb[3] or 9, 2)} s, a faixa aparece em {round(rb[4] or 9, 2)} s, e tudo volta ({rb})")
    noise = [m["text"][:260] for m in result.get("logs", []) if re.search(r"DailyCode|DiscordInfo|Code(Game|Pig|Screen|Sign|Rules|Home)|\[Alarm\]|HomeSiren|ClientCheck|\[FX\]|Cutscenes|NoteRain", m["text"]) and "de mentira" not in m["text"]]
    row(not noise, f"nenhum erro nem aviso dos nossos módulos {noise[:4] if noise else ''}")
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
    result = game_check.run_one("da senha do dia", script, "240s")
    if result is None:
        return 1
    if "--dump" in sys.argv:
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False)
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
