#!/usr/bin/env python3
"""
Confere as telas e as cenas do Banco Cofrão num servidor do Roblox de verdade.

    python3 avenida/tools/smoke/cofrao_ui_check.py                 # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/cofrao_ui_check.py --script        # só escreve o script
    python3 avenida/tools/smoke/cofrao_ui_check.py --dump <a.json> # também grava a árvore das telas, para desenhar o estudo de composição

Os módulos são os de avenida/src: a tela inteira do golpe (CofraoWorld, CofraoGame, CofraoScreen, CofraoPiles, com o FX, as Cutscenes e o Hud, a barra
das armas e o botão de atacar em volta) ligada no Game/Cofrao do servidor, com o Banco montado pelo gerador de agora. Dois golpes correm inteiros:
  1) no celular, com o prédio em blocos: furar, o calor, o ESFRIAR, ferver, a cena da porta, as 14 pilhas, o tubo, o BANCO ABRE EM
  2) no computador, com menos movimento, gráficos leves e os modelos do Blender (peças de mentira com os nomes e os lugares do models.json) chegando
     atrasados ao ServerStorage: quem não pode levar nada, a arma comprada no meio, as camadas da pilha, o tubo sem cena
Dublês: os jogadores (um corpo R15), as teclas, os remotos, o malote e a câmera. Não exercitado: o dedo num botão, um celular de verdade, o som, a
física e a rede entre a tela e o servidor.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import cofrao_check  # noqa: E402
import game_check  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402

CLIENT = ("Hud", "WeaponBar", "AttackInput", "CofraoWorld", "CofraoGame")
SERVER = ("Registry", "Models", "Swaps", "Cofrao")
ART = ("CofraoPorta", "CofraoRelogio", "CofraoMontanha", "CofraoFuradeira", "CofraoPilhaNota", "CofraoPilhaMoeda", "CofraoPilhaOuro")


def arvore():
    """O gravador da árvore das telas é o do screens_check."""
    text = screens_check.PRELUDE
    return "\n".join(['local TextService = game:GetService("TextService")', "local press: any = setmetatable({}, { __mode = \"k\" })", "local AssetIds = require(Shared.AssetIds)",
                      "for _, name in ICONS_WITHOUT_ID do AssetIds[name] = \"estudo://\" .. name end",
                      text[text.index("local images = {}"):text.index("local panels = playerGui.AvenidaPanels")]])


def art():
    """As peças de cada modelo do Blender: o nome e o centro (models.json)."""
    with open(os.path.join(game_check.AVENIDA, "art", "blender", "out", "models.json"), encoding="utf-8") as f:
        rows = {r["name"]: r for r in json.load(f)}
    return "{ " + ", ".join(f"{name} = {{ " + ", ".join(f'{{ "{part}", {x}, {y}, {z} }}' for part, (x, y, z) in rows[name]["part_centers"].items()) + " }" for name in ART) + " }"


def client_source(name):
    remotes = 'ReplicatedStorage:WaitForChild("Remotes")'
    return screens_check.client_source(name).replace(remotes, "(_G.Tela.Remotes :: any)")


def build_script():
    players = 'game:GetService("Players")'
    server = [(n, t.replace(players, "(_G.Tela.Players :: any)")) for n, t in game_check.modules(game_check.GAME) if n in SERVER]
    client = [(n, client_source(n)) for n in screens_check.with_needs(CLIENT)]
    shared = screens_check.shared_used(*(t for _, t in client + server), museum_check.HEAD, arvore(), BODY)
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(shared),
        "local GAME_SOURCES = " + game_check.lua_list(server),
        "local CLIENT_SOURCES = " + game_check.lua_list(client),
        "local ICONS_WITHOUT_ID = { " + ", ".join(f'"{n}"' for n in screens_check.icons_without_id()) + " }",
        "local TREE = " + game_check.lua_inst(cofrao_check.bank_tree()),
        "local ART = " + art(),
        museum_check.HEAD, museum_check.build_node_source(), arvore(), BODY,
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
place.Name, place.Parent = "CofraoStage", Workspace
local all, byCharacter = {}, {}
local function person(id, name)
	local m = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	m.Name = name
	m.HumanoidRootPart.Anchored = true
	for k, v in { Stamina = 100, MaxStamina = 100, BaseWalkSpeed = 18.4 } do m:SetAttribute(k, v) end
	m.Parent = place
	local gui = Instance.new("Folder")
	gui.Name, gui.Parent = "Gui" .. name, game:GetService("StarterGui")
	local attributes, bag = Instance.new("Folder"), Instance.new("Folder")
	local p = {
		Character = m, UserId = id, Name = name, DisplayName = name, Parent = true, Gui = gui, Bag = bag, CharacterAdded = signal(), CharacterRemoving = signal(), ChildAdded = signal(),
		GetAttribute = function(_, k) return attributes:GetAttribute(k) end, SetAttribute = function(_, k, v) attributes:SetAttribute(k, v) end,
		GetAttributeChangedSignal = function(_, k) return attributes:GetAttributeChangedSignal(k) end,
		WaitForChild = function(_, n) return if n == "Backpack" then bag else gui end, FindFirstChild = function(_, n) return if n == "Backpack" then bag else gui end,
		FindFirstChildOfClass = function(_, class) return if class == "Backpack" then bag else gui end,
	}
	byCharacter[m] = p
	table.insert(all, p)
	return p
end
local me, friend = person(11, "Eu"), person(22, "Amigo")
local beat, render, effect, event = signal(), signal(), signal(), signal()
local binds, steps, keyKind = {}, {}, Enum.UserInputType.Touch
local inputChanged, serverAsk = signal(), signal()
local asked, mute = {}, false -- o que a tela pediu; mute = a rede caiu, o pedido não chega
_G.Tela = {
	Players = {
		LocalPlayer = me, GetPlayers = function() return table.clone(all) end, PlayerAdded = signal(), PlayerRemoving = signal(),
		GetPlayerFromCharacter = function(_, m) return byCharacter[m] end,
		GetPlayerByUserId = function(_, id) for _, p in all do if p.UserId == id then return p end end return nil end,
	},
	GuiService = { ReducedMotionEnabled = false, SelectedObject = nil, GetGuiInset = function() return Vector2.new(0, 58) end, IsTenFootInterface = function() return false end, GetPropertyChangedSignal = function() return signal() end },
	UserInputService = { TouchEnabled = true, KeyboardEnabled = false, MouseEnabled = false, GamepadEnabled = false, PreferredInput = Enum.PreferredInput.Touch, InputBegan = signal(), InputEnded = signal(), InputChanged = signal(),
		LastInputTypeChanged = inputChanged, GetFocusedTextBox = function() return nil end, GetLastInputType = function() return keyKind end, GetPropertyChangedSignal = function() return signal() end,
		GetImageForKeyCode = function() return "" end },
	RunService = { Heartbeat = beat, RenderStepped = render, PreRender = render, PreSimulation = signal(), IsClient = function() return true end, IsServer = function() return false end, IsStudio = function() return false end,
		BindToRenderStep = function(_, name, priority, fn) steps[name] = { p = priority, fn = fn } end, UnbindFromRenderStep = function(_, name) steps[name] = nil end },
	ContextActionService = { BindActionAtPriority = function(_, name, fn) binds[name] = fn end, BindAction = function(_, name, fn) binds[name] = fn end, UnbindAction = function(_, name) binds[name] = nil end },
	ProximityPromptService = { PromptTriggered = signal(), PromptButtonHoldBegan = signal(), PromptButtonHoldEnded = signal(), PromptShown = signal(), PromptHidden = signal() },
	StarterGui = { SetCoreGuiEnabled = function() end, SetCore = function() end },
	Remotes = { WaitForChild = function(_, name)
		return {
			OnClientEvent = if name == "Effect" then effect elseif name == "Event" then event else signal(),
			FireServer = function(_, ...)
				if name ~= "Cofrao" then return end
				table.insert(asked, { ... })
				if not mute then task.delay(0.12, function(...) serverAsk:Fire(me, ...) end, ...) end -- a rede demora
			end,
		}
	end },
}
local oldCamera = Workspace.CurrentCamera
local camera = Instance.new("Camera")
camera.Parent = place
Workspace.CurrentCamera = camera

local pump
local ok, err = xpcall(function()
	local Config = require(Shared.Config)
	local C, L, B = Config.Cofrao, Config.CofraoLook, Config.BigHeists.Cofrao
	B.Reopen = 276 -- (o CofraoRules lê quando nasce) a foto sai com 4:32
	for name in table.clone(Config.Models) do Config.Models[name] = nil end -- nenhum modelo de verdade: os daqui são de peças
	local Locale = require(Shared.Locale)
	Locale.Set("pt")
	local R = require(Shared.CofraoRules)
	local NoteRules = require(Shared.NoteRules)
	buildNode(TREE, Workspace)
	local bank = Workspace.BigHeists.Cofrao
	local frame = bank.Frame.CFrame
	local register = bank.Register
	local clock = function() return Workspace:GetServerTimeNow() end

	local function put(p, x, z, y, turn) p.Character:PivotTo(frame * CFrame.new(x, (y or 0) + 3, z) * CFrame.Angles(0, math.rad(turn or 180), 0)) end
	local function where(p) return frame:PointToObjectSpace(p.Character.HumanoidRootPart.Position) end
	local function waitFor(test, seconds)
		local t0 = os.clock()
		while not test() do
			if os.clock() - t0 > seconds then return false, os.clock() - t0 end
			task.wait()
		end
		return true, os.clock() - t0
	end
	local function walk(p, x, z, speed, each)
		local from = where(p)
		local goal = Vector3.new(x, from.Y, z)
		local secs, t0 = math.max((goal - from).Magnitude / (speed or 22), 1e-3), os.clock()
		while true do
			local k = math.min((os.clock() - t0) / secs, 1)
			local at = from:Lerp(goal, k)
			p.Character:PivotTo(frame * CFrame.lookAt(at, at + (goal - from).Unit))
			if each then each() end
			if k >= 1 then return end
			task.wait()
		end
	end
	put(me, 0, -90, C.Plaza)
	put(friend, 60, -90, C.Plaza)

	-- os quadros: o passo de antes da câmera, a câmera do jogador (atrás dele), o de depois, e os dois sinais
	local CAMERA = Enum.RenderPriority.Camera.Value
	pump = RealRun.Heartbeat:Connect(function(dt)
		local list = {}
		for _, s in steps do table.insert(list, s) end
		table.sort(list, function(a, b) return a.p < b.p end)
		for _, s in list do if s.p < CAMERA then s.fn(dt) end end
		local root = me.Character and me.Character:FindFirstChild("HumanoidRootPart")
		if root and camera.CameraType ~= Enum.CameraType.Scriptable then
			local look = root.CFrame.LookVector * Vector3.new(1, 0, 1)
			local focus = root.Position + Vector3.new(0, 1.5, 0)
			camera.CFrame = CFrame.lookAt(focus - (if look.Magnitude > 0.1 then look.Unit else Vector3.zAxis) * 13.5 + Vector3.new(0, 5, 0), focus)
		end
		for _, s in list do if s.p >= CAMERA then s.fn(dt) end end
		render:Fire(dt)
		beat:Fire(dt)
	end)

	-- a tela do jogo em volta: os botões da lateral, o dinheiro e a velocidade, as armas, o fôlego e o botão de atacar
	local Client = makeFolder(ReplicatedStorage, "ClientCheck", CLIENT_SOURCES)
	local UIKit = require(Client.UIKit)
	local view = Vector2.new(812, 375)
	UIKit.viewport = function() return view end
	local realButton = UIKit.button
	UIKit.button = function(props, text, fn)
		local b, t = realButton(props, text, fn)
		press[b] = fn
		return b, t
	end
	require(Client.Skin).Enable()
	local input = _G.Tela.UserInputService
	local Hud = require(Client.Hud)
	local snapshot = { Wallet = 1284000, Vault = 96000, VaultCap = 2000000, Income = 32, House = 6, Fence = 5, Farm = 5, Treadmill = { Tier = 3, Level = 80, Bar = 10 }, Stamina = 4,
		Pistons = {}, Decoders = {}, Parts = 14, Blueprints = {}, Weapons = { Soco = 1, Chinelo = 1, TacoMadeira = 1, PeDeCabra = 1, TacoAluminio = 1 },
		Escape = { Smoke = 0, Banana = 0, Skate = false }, Security = 3, ProtectedUntil = 0, ShieldLeft = 0, Cooldowns = {}, Tutorial = 9, PlotIndex = 1 }
	me:SetAttribute("Tutorial", 9)
	for _, id in { "Chinelo", "TacoMadeira", "PeDeCabra", "TacoAluminio" } do
		local tool = Instance.new("Tool")
		tool.Name = id
		tool:SetAttribute("WeaponId", id)
		tool.Parent = me.Bag
	end
	local hudGui = nil
	local function spot(o)
		local scale = o:FindFirstChildOfClass("UIScale")
		local k = if scale then scale.Scale else 1
		local w, h = o.Size.X.Offset * k, o.Size.Y.Offset * k
		local x, y = o.Position.X.Scale * view.X + o.Position.X.Offset - o.AnchorPoint.X * w, o.Position.Y.Scale * view.Y + o.Position.Y.Offset - o.AnchorPoint.Y * h
		return { math.floor(x), math.floor(y), math.ceil(x + w), math.ceil(y + h) }
	end
	-- monta a tela do jogo no tamanho pedido (as armas e o ataque leem o tamanho ao nascer)
	local function screen(w, h, pc)
		view = Vector2.new(w, h)
		input.TouchEnabled, input.KeyboardEnabled = not pc, pc == true
		keyKind = if pc then Enum.UserInputType.Keyboard else Enum.UserInputType.Touch
		inputChanged:Fire(keyKind)
		if hudGui then hudGui:Destroy() end
		for _, c in me.Gui:GetChildren() do if c.Name == "AvenidaClock" then c:Destroy() end end
		hudGui = Instance.new("ScreenGui")
		hudGui.Name, hudGui.Parent = "AvenidaHud", me.Gui
		Hud.Mount(hudGui)
		snapshot.Wallet += 100
		Hud.Update(snapshot)
		for _, name in { "WeaponBar", "AttackInput" } do
			local old = Client[name]
			local fresh = old:Clone()
			old.Parent, fresh.Parent = nil, Client
			require(fresh).Start(hudGui)
		end
		me.Character:SetAttribute("Stamina", 62)
		me.Character:SetAttribute("BaseWalkSpeed", if me.Character:GetAttribute("BaseWalkSpeed") == 46 then 48 else 46) -- a tela nova só escreve o que mudou
		task.wait(1)
		Hud.Place()
	end
	out.shots, r.spots = {}, {}
	local VIEWS = { "Drill", "Clock", "Rest" }
	local function shown() -- o que o Banco tem na tela agora
		local gui = me.Gui:FindFirstChild("AvenidaCofrao")
		local list = {}
		for _, name in VIEWS do
			local o = gui and gui.Enabled and gui:FindFirstChild(name)
			if o and o.Visible then table.insert(list, name) end
		end
		return table.concat(list, "+")
	end
	local FX = require(Client.FX)
	local function count(name)
		local n = 0
		for _, d in FX.Folder():GetChildren() do if d.Name == name and d:IsA("BasePart") and d.Transparency < 1 then n += 1 end end
		return n
	end
	local function has(name) return FX.Folder():FindFirstChild(name) ~= nil end
	-- uma foto: todas as telas ligadas, na ordem, o lugar de cada coisa e o que o mundo mostrava (a cena 3D se desenha de novo com isto)
	local function shot(name)
		local at = { w = view.X, h = view.Y, shown = shown() }
		for _, key in { "Left", "Stats", "Stamina", "WeaponBar", "AttackButton" } do
			local o = hudGui.Enabled and hudGui:FindFirstChild(key)
			if o and o.Visible then at[key] = spot(o) end
		end
		local gui = me.Gui:FindFirstChild("AvenidaCofrao")
		for _, key in VIEWS do
			local o = gui and gui.Enabled and gui:FindFirstChild(key)
			if o and o.Visible then at.plate = spot(o) end
		end
		r.spots[name] = at
		local guis = {}
		for _, g in me.Gui:GetChildren() do if g:IsA("ScreenGui") and g.Enabled then table.insert(guis, g) end end
		table.sort(guis, function(a, b) return a.DisplayOrder < b.DisplayOrder end)
		local tree = { class = "ScreenGui", name = "Tela", children = {} }
		for i, g in guis do
			table.insert(tree.children, { class = "Frame", name = g.Name, pos = { 0, 0, 0, 0 }, size = { 1, 0, 1, 0 }, z = i, children = round(dump(g)).children or {} })
		end
		-- as peças que a tela pôs no mundo (a placa da rua, as moedas, a brasa, os blocos), no quadro do prédio
		local world = {}
		for _, d in if me:GetAttribute("LowGfx") == true then {} else FX.Folder():GetDescendants() do
			if d:IsA("BasePart") and d.Transparency < 0.98 and #world < 500 then
				local item = { d.Name, if d:IsA("Part") then d.Shape.Name else "Block", d.Material.Name, d.Color:ToHex(), math.floor(d.Transparency * 100) / 100 }
				for _, v in { d.Size.X, d.Size.Y, d.Size.Z, frame:ToObjectSpace(d.CFrame):GetComponents() } do table.insert(item, math.floor(v * 1000 + 0.5) / 1000) end
				table.insert(world, item)
			end
		end
		local left = (bank:GetAttribute("Until") or 0) - clock()
		local rel = frame:ToObjectSpace(camera.CFrame)
		local m = where(me)
		out.shots[name] = { w = view.X, h = view.Y, lang = Locale.Language(), tree = tree, cam = { rel:GetComponents() }, fov = camera.FieldOfView, phase = bank:GetAttribute("State"), left = left,
			mask = me:GetAttribute("CofraoMask") or 0, me = { m.X, m.Y, m.Z }, world = world }
	end

	-- 1) a placa, em cada tamanho de tela
	local Screen = require(Client.CofraoScreen)
	for _, v in { { "pc", 1280, 720, true }, { "celular", 812, 375 }, { "empe", 390, 844 } } do
		screen(v[2], v[3], v[4])
		local gui = Instance.new("ScreenGui")
		gui.Name, gui.DisplayOrder, gui.Parent = "AvenidaCofrao", L.DisplayOrder, me.Gui
		local plate = Screen.Build(gui, function() end)
		plate.Place(Hud.Screen(), Hud.Ledge() - L.Plate.Gap * UIKit.currentScale())
		plate.Keys(if v[4] then "keyboard" else "touch")
		local function pose(name, which, ...)
			plate.Show(which)
			plate[which](...)
			task.wait(0.4)
			plate[which](...)
			shot(name .. "_" .. v[1])
		end
		pose("verde", "Drill", 13.4, 0.33, 0.3, 2, false)
		pose("fura", "Drill", 8.2, 0.59, 0.66, 2, false)
		pose("vermelho", "Drill", 5.1, 0.74, 0.92, 5, false)
		pose("ferveu", "Drill", 9.1, 0.62, 1, 1, true)
		pose("cofre", "Clock", 7.3, 12, 0b10100101)
		pose("pressa", "Clock", 2.4, 12, 0b10110111100101)
		pose("tudo", "Clock", 4.4, 12, 0b11111111111111)
		pose("falta", "Clock", 6.2, 12, 0, "COFRAO_WEAPON")
		local icon = plate.Views.Clock.NeedIcon
		local bat = icon.Image
		pose("novato", "Clock", 6.2, 12, 0, "COFRAO_TUTORIAL")
		r.icons = { bat == AssetIds.taco_aluminio, icon.Image == AssetIds.kit_i_cadeado }
		pose("descansa", "Rest", 272)
		gui:Destroy()
	end

	-- 2) o servidor de verdade do golpe, com os vizinhos dele de mentira
	local notes, toasts, sounds, effects, bags = {}, {}, {}, {}, {}
	local Registry = require(GameFolder.Registry)
	local function carry(p) p.Character:SetAttribute("Carrying", if bags[p] then bags[p].Amount else 0) return true end
	for name, stub in {
		Remotes = {
			Event = { FireClient = function(_, p, kind, data) if p == me then event:Fire(kind, data) end end },
			Effect = { FireAllClients = function(_, name, at, extra) table.insert(effects, name) FX.Play(name, at, extra) end },
			NotifyPlayer = function(p, key) if p == me then table.insert(notes, key) end end,
			Cofrao = { OnServerEvent = serverAsk },
		},
		Data = { Get = function(p) return p.profile end },
		Carry = {
			IsCarrying = function(p) return bags[p] ~= nil end, Get = function(p) return bags[p] end, Give = function(p, bag) bags[p] = bag return carry(p) end,
			Add = function(p, value, load) bags[p].Amount += value bags[p].Load = load return carry(p) end, Shift = function() end,
		},
		Shops = { Robbed = function() end, StartAlarm = function() end, AddAlarm = function() end },
		Escape = { IsHidden = function() return false end, Reveal = function() end, AddPair = function() end },
		Guards = { AddShop = function() end },
		RateLimit = { Allow = function() return true end },
	} do Registry[name] = stub end
	for _, p in all do p.profile = { Data = { Tutorial = Config.Tutorial.Steps + 1, Weapons = { Soco = 1, TacoAluminio = 1 }, Treadmill = { Tier = 3, Level = 80, Bar = 0 } } } end -- (o Cofrão pede 200 km/h: Config.SpeedGate)
	require(GameFolder.Models).Init()
	require(GameFolder.Swaps).Init()
	local server = require(GameFolder.Cofrao)
	server.Source = function() return all end
	server.Init()
	local store, lentTo = ServerStorage.Models3D, ReplicatedStorage.Models3D
	local function state(name) return bank:GetAttribute(name) end
	local function phase(name, seconds) return waitFor(function() return state("State") == name end, seconds) end
	-- o próximo passo do servidor com o relógio já no fim da fase
	local function hurry() server.Step(math.max(state("Until"), clock()) + 0.02) end

	-- as telas do golpe, ligadas como no ClientMain
	local realSound = FX.Sound
	FX.Sound = function(name, ...) table.insert(sounds, name) return realSound(name, ...) end
	local World, Game, Piles = require(Client.CofraoWorld), require(Client.CofraoGame), require(Client.CofraoPiles)
	screen(812, 375)
	put(me, 0, 10)
	me.Character.HumanoidRootPart.Anchored = false
	World.Start()
	Game.Start(function(text) table.insert(toasts, text) end)
	waitFor(function() return World.Bank() ~= nil and me.Gui:FindFirstChild("AvenidaCofrao") ~= nil end, 5)
	local gui = me.Gui.AvenidaCofrao
	local drill, glass = gui.Drill, gui.Clock
	task.wait(0.4)
	r.idle = { shown(), binds.AvenidaCofraoCool == nil, state("State") }

	-- as peças que se mexem
	local function pieces(anchor, label) -- na versão que estiver no mapa (blocos ou modelo)
		local group = (anchor:FindFirstChild("Model3D") or anchor):FindFirstChild(label, true)
		local list = {}
		for _, d in if group then group:GetDescendants() else {} do if d:IsA("BasePart") then table.insert(list, d) end end
		return list
	end
	local function turner(anchor, label, axis) -- quantos graus a peça já girou em volta do eixo, desde agora
		local at = anchor.Anchor.CFrame
		local part = pieces(anchor, label)[1]
		local home = at:ToObjectSpace(part.CFrame)
		return function()
			local turn = at:ToObjectSpace(part.CFrame) * home:Inverse()
			local x, y, z = turn:ToOrientation()
			return math.deg(if axis == "y" then y else z)
		end
	end
	local function bySize(x, y, z)
		for _, d in FX.Folder():GetChildren() do
			if d:IsA("BasePart") and (d.Size - Vector3.new(x, y, z)).Magnitude < 0.01 then return d end
		end
		return nil
	end
	local function between(a, b) return math.deg(select(2, (a.Rotation:Inverse() * b.Rotation):ToAxisAngle())) end
	local leaf, hand = turner(bank.Door, "Disco", "y"), turner(bank.Clock, "Ponteiro", "z")
	local hill = {}
	for k = 1, 4 do hill[k] = pieces(bank.Mountain, "Monte" .. k) end
	local function tiers() -- as camadas da montanha à mostra, de baixo para cima
		local text = ""
		for k = 1, 4 do
			local seen = false
			for _, part in hill[k] do if part.LocalTransparencyModifier < 1 then seen = true end end
			text ..= if seen then tostring(k) else "-"
		end
		return text
	end
	-- o porco do telhado engole a moeda de tempos em tempos: olhada por duas voltas, enquanto o roteiro anda
	-- (e, de perto, pisca: o branco dos olhos fica da cor da máscara; e abana as orelhas)
	local gold, coin = pieces(bank.Pig, "Moeda")[1], { math.huge, -math.huge }
	local white, ear, face = nil, pieces(bank.Pig, "Orelhas")[1], { 0, 0, 0 }
	for _, part in pieces(bank.Pig, "Olhos") do if part.Color.R > 0.9 then white = part end end
	local rest = ear.CFrame
	task.spawn(function()
		for _ = 1, 540 do
			coin[1], coin[2] = math.min(coin[1], gold.CFrame.Y), math.max(coin[2], gold.CFrame.Y)
			r.coin = coin[2] - coin[1]
			face[if white.Color.R > 0.9 then 1 else 2] += 1
			face[3] = math.max(face[3], between(rest, ear.CFrame))
			r.face = face
			task.wait(0.05)
		end
	end)
	local function cinema() return me.Gui:FindFirstChild("AvenidaCinema") end
	local function playing() -- a cena com a câmera, e as outras telas guardadas
		return { cinema() ~= nil, camera.CameraType == Enum.CameraType.Scriptable, hudGui.Enabled, gui.Enabled }
	end
	local function given() return camera.CameraType ~= Enum.CameraType.Scriptable and hudGui.Enabled and gui.Enabled end
	local function heatOf() return drill.Dial.Arm.Rotation / L.Drill.Sweep + 0.5 end

	-- 3) no celular, em blocos: a furadeira
	put(me, -3.6, 22.4)
	server.Begin(me)
	local seenDrill = select(2, waitFor(function() return shown() == "Drill" end, 2))
	r.began = { shown(), seenDrill, binds.AvenidaCofraoCool ~= nil, gui:GetAttribute("Playing") == true, drill.Word.Text, has("CofraoNose") and has("CofraoHot") and has("CofraoSolid"), bySize(0.4, 1.7, 0.4) ~= nil, drill.Cool:FindFirstChild("KeyHint") == nil }
	task.wait(0.5)
	press[drill.Cool]() -- no verde o botão nem pede
	task.wait(0.2)
	r.cold = { #asked, drill.Cool:GetAttribute("State") }
	local needle, blade = bySize(0.2, 0.9, 0.16), bySize(0.4, 1.7, 0.4)
	local n0, b0, first = needle.CFrame, blade.CFrame, { heatOf(), drill.Left.Text, state("Progress") }
	task.wait(0.1)
	r.spins = between(b0, blade.CFrame) > 3
	waitFor(function() return heatOf() >= 0.62 end, 5)
	r.warm = { first[1], heatOf(), first[2], drill.Left.Text, between(n0, needle.CFrame), drill.Cool:GetAttribute("State") or "azul" }
	r.help = table.find(toasts, Locale.T("COFRAO_HELP")) ~= nil
	-- ESFRIAR: a tela responde na hora, o servidor confirma, e o ponteiro não dá um pulo para trás
	press[drill.Cool]()
	task.wait(0.06)
	local dropped, high = heatOf(), 0
	local t0 = os.clock()
	while os.clock() - t0 < 1 do high = math.max(high, heatOf() - (os.clock() - t0) / C.Heat.Boil) task.wait() end
	r.cool = { #asked, asked[1] and asked[1][1], dropped, high, state("Heat"), table.find(sounds, "Smoke") ~= nil }
	-- a rede engoliu o pedido: o ponteiro volta a dizer a verdade. E a tecla vale o mesmo que o botão
	put(friend, 3.2, 22.6)
	waitFor(function() return heatOf() >= 0.55 end, 5)
	r.crew = { drill.Word.Text, state("Crew") }
	shot("fura")
	mute = true
	binds.AvenidaCofraoCool(nil, Enum.UserInputState.Begin)
	task.wait(0.15)
	local fell = heatOf()
	task.wait(0.8)
	r.lost = { fell, heatOf(), #asked }
	mute = false
	-- ferveu: o botão fica cinza, e não há o que pedir
	r.boiled = { waitFor(function() return drill.Word.Text == UIKit.upper(Locale.T("COFRAO_BOIL")) end, 6) }
	task.wait(0.15)
	press[drill.Cool]()
	r.boil = { drill.Cool:GetAttribute("State"), #asked, shown() }
	shot("ferveu")
	r.after = { waitFor(function() return drill.Word.Text ~= UIKit.upper(Locale.T("COFRAO_BOIL")) end, 4) }
	-- um passo além da porta não tira a placa; ir embora tira
	put(me, 0, 30 - C.Drill.Near - L.Stay + 0.4)
	task.wait(0.2)
	local stays = shown()
	put(me, 0, 12)
	task.wait(0.2)
	r.leave = { stays, shown(), binds.AvenidaCofraoCool == nil }
	put(me, -3.6, 22.4)
	-- esfriando sempre, ela chega ao fim
	local done = waitFor(function()
		if state("State") == "Drilling" and heatOf() >= 0.6 and drill.Cool:GetAttribute("State") == nil and os.clock() - t0 > 0.4 then
			t0 = os.clock()
			press[drill.Cool]()
		end
		return state("State") == "Opening"
	end, 25)
	r.done = done

	-- 4) a cena da porta
	r.scene = {}
	for i, wait in { 0.55, 1, 1.05 } do
		task.wait(wait)
		local eye = frame:PointToObjectSpace(camera.CFrame.Position)
		r.scene[i] = { playing = playing(), eye = { eye.X, eye.Y, eye.Z }, turn = leaf(), coins = count("CofraoCoin"), lamp = has("CofraoGold"), fov = camera.FieldOfView, left = state("Until") - clock(), shown = shown() }
		shot("porta" .. i)
	end
	phase("Open", 3)
	r.sceneEnd = { waitFor(given, 0.5) }
	task.wait(L.Scene.Out + 0.15)
	r.lens = camera.FieldOfView
	r.open = { shown(), leaf(), table.find(toasts, Locale.T("COFRAO_OPEN")) ~= nil, glass.Title.Text, tonumber(glass.Dial.Left.Text) }

	-- 5) as pilhas: some da minha tela na hora, de cima para baixo; o servidor confirma; a montanha baixa junto
	walk(me, 0, 34)
	local base = C.Piles[1]
	local corner = frame * Vector3.new(base[2], 0, base[3])
	local watched = {}
	for _, d in FX.Folder():GetChildren() do
		if d:IsA("BasePart") and ((d.Position - corner) * Vector3.new(1, 0, 1)).Magnitude < 1.6 and d.Position.Y - corner.Y < 4 and d.Name ~= "CofraoCoin" then
			table.insert(watched, { part = d, y = frame:PointToObjectSpace(d.Position).Y, at = d.Position })
		end
	end
	local begun, sizes = os.clock(), {}
	local function look() for _, w in watched do if not w.went and (w.part.Parent == nil or (w.part.Position - w.at).Magnitude > 0.02) then w.went = os.clock() - begun end end end
	r.pileParts = #watched
	local function route(list, each) for _, i in list do walk(me, C.Piles[i][2], C.Piles[i][3], 24, each) end end
	route({ 1 }, look)
	r.quick = { NoteRules.Has(Piles.Mask(), 1), glass.Dial.Left.Text }
	local lookUntil = os.clock() + 0.45
	while os.clock() < lookUntil do look() task.wait() end
	table.sort(watched, function(a, b) return a.y > b.y end)
	r.layers = {}
	for _, w in watched do table.insert(r.layers, { math.floor(w.y * 100) / 100, w.went and math.floor(w.went * 1000) / 1000 or -1, w.part.Parent == nil }) end
	r.tiers = { tiers() }
	route({ 2, 3, 4 }) task.wait(0.15) table.insert(r.tiers, tiers())
	r.sum = { glass.Sum.Text, me:GetAttribute("CofraoMask"), bags[me] and bags[me].Amount }
	shot("cofre")
	route({ 5, 6, 7 }) task.wait(0.1) table.insert(r.tiers, tiers())
	walk(me, 0, 55, 26)
	route({ 14, 13, 12, 11 }) task.wait(0.1) table.insert(r.tiers, tiers())
	r.hand = { hand(), state("Until") - clock() }
	route({ 10, 9, 8 }) task.wait(0.35) table.insert(r.tiers, tiers())
	r.full = { glass.Title.Text, glass.Sum.Text, me:GetAttribute("CofraoMask"), Piles.Mask(), bags[me] and bags[me].Amount, #asked }
	r.tickets = { table.find(sounds, "Grab_Comum") ~= nil, table.find(sounds, "Grab_Epico") ~= nil, table.find(sounds, "Legendary") ~= nil }
	waitFor(function() return state("Until") - clock() < 2.4 end, 12)
	shot("pressa")

	-- 6) ficou lá dentro: o tubo
	walk(me, 10, 50)
	phase("Closing", 4)
	r.ride = {}
	waitFor(function() return cinema() ~= nil end, 1)
	for i = 1, 3 do
		task.wait(0.42)
		local at, eye = where(me), frame:PointToObjectSpace(camera.CFrame.Position)
		r.ride[i] = { playing = playing(), at = { at.X, at.Y, at.Z }, eye = { eye.X, eye.Y, eye.Z } }
		if i == 2 then shot("tubo") end
	end
	r.spat = { waitFor(function() return me.Character.HumanoidRootPart.AssemblyLinearVelocity.Magnitude > 5 end, 2) }
	local v = frame:VectorToObjectSpace(me.Character.HumanoidRootPart.AssemblyLinearVelocity)
	r.flight = { v.X, v.Y, v.Z, me.Character.HumanoidRootPart.Anchored, table.find(effects, "CofraoSpit") ~= nil }
	task.wait(0.3)
	shot("cuspido")
	r.home = { waitFor(given, 2) }
	r.shut = { waitFor(function() return state("State") == "Closed" end, 3) }
	task.wait(0.2)
	r.closedDoor = leaf()
	-- 7) descansando: a placa, a da porta da rua, e mais nada para quem está longe
	put(me, 12, -20, C.Plaza)
	waitFor(function() return clock() >= state("Until") - 271.95 end, 6)
	task.wait(0.1)
	local pane = FX.Folder():FindFirstChild("Pane")
	r.rest = { shown(), gui.Rest.Title.Text, gui.Rest.Left.Text, pane and pane.Time.Title.Text, pane and pane.Time.Left.Text }
	shot("descansa")
	put(me, 0, -110, C.Plaza)
	task.wait(0.3)
	r.away = { shown(), has("Pane") }
	r.leftovers = has("CofraoCoin") or has("CofraoHot") or has("CofraoGold") or has("CofraoNose")
	hurry()
	task.wait(0.3)
	r.reopened = { state("State"), has("Pane"), tiers() }

	-- 8) no computador, com menos movimento e gráficos leves; os modelos do Blender atrasam; quem está ali não tem a arma
	bags[me] = nil
	carry(me)
	me:SetAttribute("LessMotion", true)
	me:SetAttribute("LowGfx", true)
	me.profile.Data.Weapons = { Soco = 1 }
	put(friend, 60, -90, C.Plaza)
	screen(1280, 720, true)
	C.Drill.Seconds = 5
	table.clear(asked) table.clear(notes)
	local function sculpt(name, parent)
		local m = Instance.new("Model")
		m.Name = name
		for _, row in { { "Pivot", 0, 0, 0 }, table.unpack(ART[name]) } do
			local p = Instance.new("Part")
			p.Name, p.Anchored, p.Size, p.CFrame, p.Parent = row[1], true, Vector3.one * 0.4, CFrame.new(row[2], row[3], row[4]), m
		end
		m.Parent = parent
	end
	put(me, -3.6, 22.4)
	server.Begin(me)
	waitFor(function() return shown() == "Drill" end, 2)
	task.wait(0.2)
	local blocky = bySize(0.4, 1.7, 0.4) ~= nil
	for name in ART do sculpt(name, if name == "CofraoPorta" then lentTo else store) end
	task.wait(0.7)
	local function made(name) -- quantas peças do modelo estão na pasta da tela
		local n = 0
		for _, row in ART[name] do if FX.Folder():FindFirstChild(row[1]) then n += 1 end end
		return { n, #ART[name] }
	end
	r.late = { blocky, bySize(0.4, 1.7, 0.4) == nil, made("CofraoFuradeira"), bank.Door:GetAttribute("Swapped") == true, bank.Clock:GetAttribute("Swapped") == true, bank.Mountain:GetAttribute("Swapped") == true }
	local bit = nil
	for _, d in FX.Folder():GetChildren() do if string.match(d.Name, "^Broca") and (not bit or (d.Position - FX.Folder().CofraoNose.Position).Magnitude > 0.1) then bit = d end end
	local bitAt = bit and bit.CFrame
	task.wait(0.08)
	r.artSpins = bit ~= nil and between(bitAt, bit.CFrame) > 3
	r.keys = { drill.Cool:FindFirstChild("KeyHint") ~= nil, me:GetAttribute("CofraoBarred"), table.concat(notes, ",") }
	waitFor(function() return heatOf() >= 0.55 end, 5)
	binds.AvenidaCofraoCool(nil, Enum.UserInputState.Begin)
	task.wait(0.3)
	r.key = { #asked, heatOf() }
	shot("fura_vivo_pc")
	leaf, hand = turner(bank.Door, "Disco", "y"), turner(bank.Clock, "Ponteiro", "z")
	local wheel = turner(bank.Door, "Volante", "z")
	phase("Opening", 8)
	task.wait(1.3)
	local wheeled = wheel()
	task.wait(1.2)
	r.plain = { cinema() == nil, given(), count("CofraoCoin"), has("CofraoGold"), shown(), leaf(), wheeled }
	phase("Open", 3)
	task.wait(0.4)
	r.artOpen = { leaf(), hand(), made("CofraoPilhaNota"), made("CofraoPilhaMoeda"), made("CofraoPilhaOuro") }
	-- sem a arma: a placa diz o que falta e a pilha nem sai do lugar
	r.need = { shown(), glass.Need.Visible, glass.Need.Text, glass.Sum.Visible, glass.Bag.Visible }
	shot("falta_vivo_pc")
	walk(me, 0, 35, 30)
	route({ 1 })
	task.wait(0.4)
	r.barred = { Piles.Mask(), me:GetAttribute("CofraoMask"), bags[me] == nil, #asked, table.concat(notes, ",") }
	-- comprou a arma no meio: a próxima já vem
	me.profile.Data.Weapons.TacoAluminio = 1
	route({ 3 })
	task.wait(0.35)
	r.bought = { me:GetAttribute("CofraoBarred") == nil, NoteRules.Has(me:GetAttribute("CofraoMask"), 3), glass.Need.Visible, glass.Sum.Text }
	-- as camadas do modelo: Monte3, Monte2, Monte1
	local four = frame * Vector3.new(C.Piles[4][2], 0, C.Piles[4][3])
	local tiersOf = {}
	for _, d in FX.Folder():GetChildren() do
		local layer = string.match(d.Name, "^Monte(%d)")
		if layer and ((d.Position - four) * Vector3.new(1, 0, 1)).Magnitude < 2 then table.insert(tiersOf, { part = d, layer = tonumber(layer), at = d.Position }) end
	end
	begun = os.clock()
	local function peek() for _, w in tiersOf do if not w.went and (w.part.Parent == nil or (w.part.Position - w.at).Magnitude > 0.02) then w.went = os.clock() - begun end end end
	walk(me, C.Piles[4][2], C.Piles[4][3], 24, peek)
	lookUntil = os.clock() + 0.45
	while os.clock() < lookUntil do peek() task.wait() end
	r.artLayers = {}
	for _, w in tiersOf do table.insert(r.artLayers, { w.layer, w.went and math.floor(w.went * 1000) / 1000 or -1 }) end
	shot("cofre_vivo_pc")
	-- e o tubo sem cena: escurece, e clareia já na praça
	phase("Closing", 13)
	local dark, black, scripted = false, 1, false
	t0 = os.clock()
	while os.clock() - t0 < 2.6 do
		local cover = gui:FindFirstChild("Dark")
		if cover then dark = true black = math.min(black, cover.BackgroundTransparency) end
		if camera.CameraType == Enum.CameraType.Scriptable or cinema() then scripted = true end
		task.wait()
	end
	r.dark = { dark, black, gui:FindFirstChild("Dark") == nil, scripted, where(me).Z, me.Character.HumanoidRootPart.Anchored }
	phase("Closed", 4)
	task.wait(0.2)
	local store_ = {}
	for _, m in lentTo:GetChildren() do table.insert(store_, m.Name) end
	r.lent = { table.concat(store_, ","), leaf() }

	-- 9) de volta ao celular: o PULAR, e a saída correndo com o malote
	hurry()
	me:SetAttribute("LessMotion", false)
	me:SetAttribute("LowGfx", false)
	bags[me] = nil
	carry(me)
	C.Drill.Seconds = 3
	screen(812, 375)
	put(me, -3.6, 22.4)
	server.Begin(me)
	phase("Opening", 6)
	waitFor(function() return cinema() ~= nil end, 1)
	task.wait(0.4)
	local skip = cinema() and cinema():FindFirstChild("Skip")
	local corner_ = skip and { skip.AnchorPoint.Y, skip.Position.Y.Scale } or {}
	if skip then press[skip]() end
	r.skip = { skip ~= nil, waitFor(given, 0.5) }
	r.skipAt = corner_
	phase("Open", 4)
	walk(me, 0, 35, 30)
	walk(me, 0, 52, 26)
	route({ 7, 5, 3, 1 }) -- o ouro primeiro
	walk(me, 0, 45, 26)
	route({ 12, 10, 8 })
	task.wait(0.3)
	r.pips = {}
	for i = 1, #C.Piles do r.pips[i] = glass["Pile" .. i].BackgroundColor3:ToHex() end
	waitFor(function() return state("Until") - clock() < 5.4 end, 9)
	walk(me, 0, 33, 26)
	walk(me, 0, 14, 22)
	r.run = { shown(), glass.Sum.Text, state("Until") - clock(), bags[me] and bags[me].Amount }
	shot("malote")
	walk(me, 0, -12, 22)
	r.street = { shown(), where(me).Z }
	shot("malote_rua")
	phase("Closing", 13)
	task.wait(0.4)
	r.safe = { cinema() == nil, where(me).Z, shown() }
	phase("Closed", 4)

	-- 10) quem só olha não vê cena nenhuma; o segundo PULAR; e daí em diante a cena da porta não vem mais
	bags[me] = nil
	carry(me)
	r.again = {}
	for i = 1, 3 do
		local who = if i == 1 then friend else me
		hurry()
		put(me, 0, 8)
		put(who, 3.2, 22.6)
		task.wait(0.1)
		server.Begin(who)
		task.wait(0.4)
		if i == 1 then r.watch = { shown(), has("CofraoNose") } end
		phase("Opening", 6)
		task.wait(0.35)
		local c = cinema()
		r.again[i] = c ~= nil
		if c then press[c.Skip]() waitFor(given, 0.5) end
		put(me, 0, 8)
		put(friend, 60, -90, C.Plaza)
		hurry()
		task.wait(0.15)
		if i == 1 then table.insert(r.watch, shown()) end
		hurry() hurry()
		task.wait(0.1)
	end
	r.stopped = state("State")

	-- 11) o servidor engoliu e nunca mais respondeu: a tela devolve a câmera e as telas sozinha
	put(me, 0, 6)
	event:Fire("CofraoTube", { Seconds = 1.6 })
	r.lone = { waitFor(function() return cinema() ~= nil end, 1) }
	r.back = { waitFor(given, 6) }
	table.sort(sounds)
	r.toasts, r.notes = toasts, notes
end, function(e) return tostring(e) .. " " .. debug.traceback() end)
r.err = if ok then false else tostring(err)
if pump then pump:Disconnect() end
if oldCamera then Workspace.CurrentCamera = oldCamera end
for _, p in all do p.Gui:Destroy() end
place:Destroy()
return answer_(out)
"""


def overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def check(result):
    lines, bad = [], 0
    r = result["r"]
    get = r.get
    text = game_check.read(os.path.join(game_check.SHARED, "Strings.luau"))
    pt = dict(re.findall(r'^\t\t(COFRAO_\w+) = "(.*)",$', text[:text.index('COFRAO_DOOR = "Vault door"')], re.M))

    def row(ok, what):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + what)

    def near(value, want, slack):
        return isinstance(value, (int, float)) and abs(value - want) <= slack

    def pick(name, n):  # uma lista de n itens, mesmo que o roteiro tenha parado antes
        value = get(name)
        value = value if isinstance(value, list) else []
        return value + [None] * (n - len(value))

    row(not get("err"), f"as telas do Banco rodam inteiras, em três golpes, sem erro {get('err') or ''}")

    # a placa: uma só, no pé da tela, sem encostar em nada do jogo
    spots = get("spots") or {}
    hits = [f"{name}: {k}" for name, s in spots.items() for k in ("Left", "Stats", "Stamina", "WeaponBar", "AttackButton") if s.get("plate") and s.get(k) and overlap(s["plate"], s[k])]
    row(len(spots) > 30 and not hits, f"em {len(spots)} fotos (computador, celular deitado e em pé) a placa não encosta em nada: nem no dinheiro e na velocidade, nem nas armas, no fôlego e no ATACAR {hits[:6]}")
    out = [name for name, s in spots.items() if s.get("plate") and not (s["plate"][0] >= 0 and s["plate"][2] <= s["w"] and s["plate"][1] > 0.55 * s["h"] and s["plate"][3] <= s["h"])]
    row(not out, f"e fica inteira na tela, no pé, longe do meio {out[:6]}")
    row(not [n for n, s in spots.items() if "+" in s.get("shown", "")], "nunca há duas contagens do Banco ao mesmo tempo")
    row(pick("icons", 2) == [True, True], f"quem não pode levar vê o desenho do que falta: o taco, ou o cadeado de quem ainda está no tutorial ({get('icons')})")

    row(8.5 < (get("coin") or 0) < 10.5, f"a moeda do porco do telhado cai na fenda e volta (andou {get('coin')})")
    face = pick("face", 3)
    row(2 <= (face[1] or 0) < (face[0] or 0) / 5 and 4 < (face[2] or 0) < 16, f"de perto ele pisca ({face[1]} de {(face[0] or 0) + (face[1] or 0)} olhadas de olho fechado) e abana as orelhas (até {face[2]} graus)")

    # furando, no celular, em blocos
    row(pick("idle", 3) == ["", True, "Ready"], f"com a porta livre não aparece nada ({get('idle')})")
    b = pick("began", 8)
    row(b[0] == "Drill" and (b[1] or 9) < 0.5 and b[2:] == [True, True, pt["COFRAO_DRILL"], True, True, True], f"a furadeira começou: a placa, a tecla e o tatuzão aparecem na hora ({b})")
    row(pick("cold", 2) == [0, "gray"], f"no verde o ESFRIAR está cinza e não pede nada ({get('cold')})")
    w = pick("warm", 6)
    row(get("spins") is True and (w[0] or 1) < 0.2 and (w[1] or 0) >= 0.6 and w[2] != w[3] and (w[4] or 0) > 70 and w[5] == "azul",
        f"a broca roda; o ponteiro da placa e o do modelo sobem com o calor, os segundos caem e o botão acende ({w})")
    c = pick("cool", 6)
    row(c[0] == 1 and c[1] == "Cool" and near(c[2], 0, 0.05) and near(c[3], 0, 0.06) and (c[4] if c[4] is not None else 1) < 0.2 and c[5] is True,
        f"ESFRIAR: o ponteiro cai na hora, com o vapor, o servidor confirma e ele não pula para trás ({c})")
    row(get("help") is True, "sozinho, com mais gente no servidor, a dica chama a turma")
    row(pick("crew", 2) == [pt["COFRAO_CREW"].replace("{n}", "1,5"), 2], f"chegou ajuda: 1,5x na barra ({get('crew')})")
    lost = pick("lost", 3)
    row((lost[0] if lost[0] is not None else 1) < 0.1 and (lost[1] or 0) > 0.6 and lost[2] == 2, f"a tecla vale como o botão; e se a rede engole o pedido, o ponteiro volta a dizer a verdade ({lost})")
    bo = pick("boil", 3)
    row(pick("boiled", 1)[0] is True and bo == ["gray", 2, "Drill"] and pick("after", 1)[0] is True, f"ferveu: o aviso, o botão cinza, e depois do engasgo ela volta a furar ({bo})")
    row(pick("leave", 3) == ["Drill", "", True], f"um passo além da porta não tira a placa; ir embora tira, e solta a tecla ({get('leave')})")
    row(get("done") is True, "esfriando na hora certa, ela chega ao fim")

    # a cena da porta
    s = [x if isinstance(x, dict) else {} for x in pick("scene", 3)]
    row(all(x.get("playing") == [True, True, False, False] and x.get("shown") == "" for x in s), f"a cena da porta: a câmera é dela e as outras telas saem ({[x.get('playing') for x in s]})")
    row(all(abs((x.get("eye") or [99])[0]) < 14 and 4 < (x.get("eye") or [0, 0])[1] < 11 and 8 < (x.get("eye") or [0, 0, 0])[2] < 20 for x in s), f"filmada de dentro do saguão ({[[round(q, 1) for q in x.get('eye') or []] for x in s]})")
    row(near(s[0].get("turn"), 0, 0.5) and -100 < (s[2].get("turn") or 0) < -40 and s[2].get("coins", 0) > 0 and s[2].get("lamp") is True and s[0].get("coins") == 0,
        f"as trancas primeiro; depois a porta gira, com a luz dourada e as moedas rolando ({[(round(x.get('turn') or 0, 1), x.get('coins'), x.get('lamp')) for x in s]})")
    o = pick("open", 5)
    row(pick("sceneEnd", 1)[0] is True and near(get("lens"), 70, 0.1), f"abriu, a câmera, a lente e as telas voltam ({get('sceneEnd')}, {get('lens')})")
    row(o[0] == "Clock" and near(o[1], -110, 0.6) and o[2] is True and o[3] == pt["COFRAO_CLOSING"] and o[4] in (11, 12), f"e começa o relógio: PORTA FECHANDO ({o})")

    # as pilhas
    layers = [x for x in pick("layers", 1) if isinstance(x, list)]
    top, low = [x[1] for x in layers if x[0] > 1], [x[1] for x in layers if x[0] < 0.4]
    row(bool(top) and bool(low) and min(top) > 0 and max(top) < min(low) and all(x[2] for x in layers), f"a pilha some de cima para baixo ({len(layers)} peças: o alto sai em {top[:1]} s, a base em {low[:1]} s)")
    row(pick("quick", 1)[0] is True, f"e some no instante em que a pessoa encosta ({get('quick')})")
    row(pick("tiers", 5) == ["1234", "123-", "12--", "1---", "----"], f"a montanha do fundo baixa junto ({get('tiers')})")
    su = pick("sum", 3)
    row(isinstance(su[0], str) and su[0] == f"${(su[2] or 0) // 1000}K" and su[2] and su[2] > 0, f"a placa soma o que já está no malote ({su})")
    f = pick("full", 6)
    row(f[:5] == [pt["COFRAO_FULL"], "$600K", 16383, 16383, 600000] and (f[5] or 0) > 2, f"as 14: VOCÊ LEVOU TUDO!, e o servidor conta o mesmo que a tela ({f})")
    row(pick("tickets", 3) == [True, True, True], "cada tipo de pilha tem o seu som, e a última também")
    h = pick("hand", 2)
    row(isinstance(h[0], (int, float)) and h[1] is not None and near(abs(h[0]) % 360, min(360 * (1 - h[1] / 12), 360 - 360 * (1 - h[1] / 12)), 8), f"o ponteiro do relógio do cofre anda com o tempo ({h})")

    # o tubo e o descanso
    ride = [x if isinstance(x, dict) else {} for x in pick("ride", 3)]
    row(all(x.get("playing") == [True, True, False, False] for x in ride) and all((x.get("at") or [0, 0, 0])[1] > 5 for x in ride[1:]) and (ride[2].get("at") or [0])[0] > (ride[0].get("at") or [99])[0],
        f"o tempo acabou: a pessoa viaja pelo cano, com a câmera junto ({[[round(q) for q in x.get('at') or []] for x in ride]})")
    fl = pick("flight", 5)
    row(pick("spat", 1)[0] is True and (fl[1] or 0) > 10 and (fl[2] or 0) < -20 and fl[3] is False and fl[4] is True, f"é cuspida para a praça, e o voo é da tela dela ({fl})")
    row(pick("home", 1)[0] is True and pick("shut", 1)[0] is True and near(get("closedDoor"), 0, 0.3), f"a câmera volta, e a porta está fechada ({get('home')}, {get('closedDoor')})")
    re_ = pick("rest", 5)
    row(re_ == ["Rest", pt["COFRAO_SIGN"], "4:32", pt["COFRAO_SIGN"], "4:32"], f"descansando: BANCO ABRE EM 4:32, na placa e na porta da rua ({re_})")
    row(pick("away", 2) == ["", True] and get("leftovers") is False, f"longe dali, só a placa da porta; nada fica para trás ({get('away')}, {get('leftovers')})")
    row(pick("reopened", 3) == ["Ready", False, "1234"], f"reabriu: a placa sai e a montanha está inteira ({get('reopened')})")

    # no computador, com os modelos do Blender
    la = pick("late", 6)
    row(la[:2] == [True, True] and isinstance(la[2], list) and la[2][0] == la[2][1] and la[3:] == [True, True, True] and get("artSpins") is True,
        f"o modelo que atrasa entra no lugar dos blocos, na furadeira que já está furando, e a broca dele roda ({la})")
    k = pick("keys", 3)
    row(k == [True, "COFRAO_WEAPON", "COFRAO_WEAPON"], f"no computador o botão mostra a tecla; quem não tem a arma é avisado já ali, uma vez ({k})")
    row(pick("key", 2)[0] == 1 and (pick("key", 2)[1] or 1) < 0.1, f"a tecla E esfria ({get('key')})")
    p = pick("plain", 7)
    row(p[0] is True and p[1] is True and p[2] == 0 and p[3] is False and p[4] == "" and -100 < (p[5] or 0) < -40 and abs(p[6]) > 0.5,  # (o volante dá voltas inteiras: o ângulo lido recomeça a cada uma)
        f"com menos movimento e gráficos leves: sem cena, sem moeda e sem luz; a porta de verdade abre, com o volante ({p})")
    a = pick("artOpen", 5)
    row(near(a[0], -110, 0.6) and 3 < abs(a[1] or 0) < 45 and all(isinstance(q, list) and q[0] == q[1] for q in a[2:]), f"a folha e o ponteiro do modelo se mexem, e as três pilhas são as do Blender ({a})")
    row(pick("need", 5) == ["Clock", True, pt["COFRAO_NEED"].replace("{what}", "Taco de Alumínio"), False, False], f"quem não pode levar nada lê o que falta ({get('need')})")
    row(pick("barred", 5) == [0, 0, True, 1, "COFRAO_WEAPON"], f"e a pilha nem sai do lugar ({get('barred')})")
    row(pick("bought", 3)[:3] == [True, True, False], f"comprou a arma no meio, a pilha seguinte já vem ({get('bought')})")
    al = [x for x in pick("artLayers", 1) if isinstance(x, list)]
    first = {n: min([x[1] for x in al if x[0] == n] or [-1]) for n in (3, 2, 1)}
    row(0 < first[3] < first[2] < first[1], f"a pilha do Blender sai Monte3, Monte2, Monte1 ({first})")
    d = pick("dark", 6)
    row(d[0] is True and near(d[1], 0, 0.05) and d[2] is True and d[3] is False and near(d[4], -2.8, 0.6) and d[5] is False, f"no tubo, a tela só escurece, e clareia com a pessoa solta na praça ({d})")
    le = pick("lent", 2)
    row(le[0] == "CofraoPorta" and near(le[1], 0, 0.3), f"acabou: as cópias do miolo saem e a porta do modelo fecha ({le})")

    # o PULAR, a fuga e os becos sem saída
    row(pick("skip", 2)[:2] == [True, True] and pick("skipAt", 2) == [0, 0], f"o PULAR, no alto da tela do celular, devolve tudo na hora ({get('skip')}, {get('skipAt')})")
    run = pick("run", 4)
    row(run[0] == "Clock" and run[1] == f"${(run[3] or 0) // 1000}K" and 0 < (run[2] or 0) < 6, f"saindo com o malote: a placa segue com o tempo e a soma ({run})")
    pips = pick("pips", 14)
    row(len(set(pips[:7])) == 2 and pips[0] not in pips[1:] and len(set(pips[7:14])) == 1 and pips[7] not in pips[:7],
        f"as pastilhas enchem da esquerda para a direita, na ordem e na cor do que a pessoa pegou: o ouro primeiro, seis de notas e as sete que faltam ({pips})")
    row(pick("street", 2)[0] == "Clock" and pick("safe", 3)[0] is True and near(pick("safe", 3)[1], -12, 0.5) and pick("safe", 3)[2] == "Rest", f"quem saiu a tempo não viaja no tubo ({get('street')}, {get('safe')})")
    row(pick("watch", 3) == ["", True, "Clock"] and pick("again", 3) == [False, True, False], f"quem só olha não vê cena; no segundo PULAR a cena da porta não vem mais ({get('watch')}, {get('again')})")
    row(pick("lone", 1)[0] is True and pick("back", 1)[0] is True, f"se o servidor sumir no meio do tubo, a tela devolve a câmera sozinha ({get('back')})")
    noise = [m["text"][:260] for m in result.get("logs", []) if m["kind"] == "MessageError" or re.search(r"Cofrao|ClientCheck|\[FX\]|Cutscenes", m["text"])]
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
    result = game_check.run_one("das telas do Banco", script, "240s")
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
