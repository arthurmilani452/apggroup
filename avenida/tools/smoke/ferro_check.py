#!/usr/bin/env python3
"""
Confere a cena de entrar no Ferro-Velho e o gambá que vende lá (Config.JunkShop, JunkScene) num servidor do Roblox de verdade (Open Cloud).

    python3 avenida/tools/smoke/ferro_check.py                  # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/ferro_check.py --dump <a.json>  # também grava o painel com o gambá em quatro telas, para desenhar
    python3 avenida/tools/smoke/ferro_check.py --cru <r.json>   # guarda a resposta inteira do servidor
    python3 avenida/tools/smoke/ferro_check.py --script         # só escreve o script

O código é o de avenida/src: a loja (JunkShop), a cena, a luz, o clima, o som e o kit da tela, com um corpo R15 do Roblox. O ônibus, a loja por dentro e
o gambá entram como caixas com os mesmos rótulos e medidas do desenho (a malha só existe no jogo depois do envio). O que só existe na tela de um
jogador (o quadro, a câmera de sempre, o controle, o botão E) é dublê, e o "servidor" da compra é o teste. Não exercitado: como fica na tela, o som, o
dedo num botão e um celular de verdade. Nenhum dado de jogador é lido nem gravado.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import casa_cena_check  # noqa: E402
import cenas_check  # noqa: E402
import game_check  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402

SIZES = (("pc", 1280, 720), ("celular", 812, 375), ("empe", 375, 812), ("tv", 1920, 1080))


def client_source(name):
    text = screens_check.client_source(name)
    if name == "JunkScene":  # o controle é o do teste, e o teste pode esquecer que a cena já passou
        text = screens_check.swap(text, "r.Humanoid.MoveDirection.Magnitude", "_G.Tela.Push", name)
        text = screens_check.swap(text, "\nreturn JunkScene", "\nfunction JunkScene.Forget() seen = false end\nfunction JunkScene.Peek() return { run = run, stage = stage, figure = figure, vendor = vendor } end\nreturn JunkScene", name)
    return text


def shared_sources(clients):
    """Só o que a tela pede do Shared, e o que esses pedem: tudo junto passa do tamanho que o Open Cloud aceita."""
    shared = dict(screens_check.shared_sources())
    seen, pending = set(), set().union(*(casa_cena_check.needs(t) for _, t in clients)) | {"Config", "Locale", "AssetIds", "JunkSceneRules"}
    while pending:
        name = pending.pop()
        if name in shared and name not in seen:
            seen.add(name)
            pending |= casa_cena_check.needs(shared[name])
    return [(n, casa_cena_check.slim(shared[n])) for n in sorted(seen)]


DUMP = "local press = setmetatable({}, { __mode = \"k\" })\nlocal TextService = game:GetService(\"TextService\")\nlocal AssetIds = require(Shared.AssetIds)\n" + cenas_check._tree() + "\nout.shots = {}\n"


def build_script():
    clients = [(n, client_source(n)) for n in screens_check.with_needs(("JunkScene",))]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(shared_sources(clients)),
        "local GAME_SOURCES = {}",
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, casa_cena_check.slim(t)) for n, t in clients]),
        "local SHOTS = " + ("true" if "--dump" in sys.argv else "false"),
        "local SIZES = { " + ", ".join(f'{{ "{n}", {w}, {h} }}' for n, w, h in SIZES) + " }",
        museum_check.HEAD.replace(', Workspace:FindFirstChild("BigHeists")', ""), DUMP, BODY, "return answer_(out)",
    ])


BODY = r"""
local ok, err = xpcall(function()
	local Config, Rules = require(Shared.Config), require(Shared.JunkSceneRules)
	local C, Lighting = Config.JunkShop, game:GetService("Lighting")
	for name in table.clone(Config.Models) do Config.Models[name] = nil end
	for _, name in { "Map", "Plots", "Shops", "Pedestrians" } do -- o lugar publicado sai da frente (só nesta sessão de teste)
		local old = Workspace:FindFirstChild(name)
		if old then old.Parent = nil end
	end

	---------------------------------------------------------------------
	-- os modelos em caixas: o rótulo, o tamanho e o meio de cada peça, como no desenho
	---------------------------------------------------------------------
	local BOXES = {
		OnibusSucata = { { "Onibus_FFEFD0", { 15.5, 8, 7 }, { -0.85, 5, -3.45 } }, { "PortaA_FFC531", { 1.29, 6.34, 0.356 }, { -6.215, 4.14, 0.478 } }, { "PortaB_FFC531", { 1.29, 6.34, 0.356 }, { -4.885, 4.14, 0.478 } },
			{ "Degrau_7C88A4_Metal", { 2.4, 0.55, 1.2 }, { -5.55, 0.275, 0.95 } } },
		GambaSucata = { { "Corpo_9A92AC", { 1.766, 2.98, 1.544 }, { 0, 1.49, -0.097 } }, { "Cabeca_FFF3E2", { 2.689, 2.095, 2.53 }, { 0.086, 3.708, -0.487 } }, { "Oculos_E2A334", { 1.94, 1.081, 0.944 }, { 0, 4.213, -0.394 } },
			{ "BracoE_9A92AC", { 0.6, 1.4, 0.6 }, { 0.8, 2.05, 0 } }, { "BracoE_2FA9A2", { 0.7, 0.75, 0.7 }, { 0.98, 1.09, -0.25 } }, { "BracoD_9A92AC", { 0.6, 1.4, 0.6 }, { -0.8, 2.05, 0 } },
			{ "BracoD_2FA9A2", { 0.7, 0.75, 0.7 }, { -0.98, 1.09, -0.25 } }, { "Rabo_F79AA6", { 2.201, 3.426, 0.865 }, { -1.032, 2.228, 0.629 } } },
		LojaSucata = { { "Parede_FFEFD0", { 16, 5.3, 12.5 }, { 0, 5.85, 1.25 } }, { "Saia_2FA9A2", { 16, 3.5, 12.5 }, { 0, 2.15, 1.25 } }, { "Teto_FFF6E2", { 16, 1.6, 12.5 }, { 0, 7.7, 1.25 } }, { "Chao_3B4064", { 16, 0.1, 12.5 }, { 0, 0, 1.25 } },
			{ "CatracaPe_E8433F", { 11.38, 3.16, 3.51 }, { 0.73, 2.2, 0.305 } }, { "Catraca_D3DBE8_Metal", { 3.481, 1.447, 3.088 }, { -4.433, 2, 1.061 } }, { "Tampo_E0A565", { 7.5, 0.3, 2.04 }, { 3, 3.05, -0.6 } },
			{ "Lampadas_FFE8A0_Neon", { 15.334, 0.786, 0.388 }, { 0, 7.713, -1.294 } }, { "Luz_FFE8A0_Neon", { 5.7, 1.16, 0.3 }, { 3, 2, 0.24 } }, { "PegaMao_20243A", { 0.26, 0.85, 0.26 }, { -4.4, 7.455, 1.1 } }, { "PegaMao_FFC531", { 0.81, 0.81, 0.15 }, { -4.4, 6.73, 1.1 } },
			{ "Arma1_2FB457", { 1.565, 2.928, 0.736 }, { -0.809, 5.803, -4.106 } }, { "Arma2_E0A565", { 1.117, 3.474, 0.84 }, { 0.456, 5.831, -4.38 } }, { "Arma3_E8433F", { 1.105, 3.059, 0.288 }, { 1.483, 6, -4.38 } },
			{ "Arma4_B06F3A", { 1.398, 2.507, 0.727 }, { 4.614, 6.599, -4.248 } }, { "Arma5_D3DBE8_Metal", { 0.951, 3.406, 0.751 }, { 5.398, 5.877, -4.38 } }, { "Arma6_3E8EE6", { 2.238, 2.115, 0.6 }, { 7.296, 5.379, -4.386 } } },
	}
	BOXES.GambaSucataPerto = BOXES.GambaSucata -- o mesmo boneco, mais redondo: os mesmos rótulos e a mesma caixa
	local function boxes(name, pivot)
		local model = Instance.new("Model")
		model.Name = name
		for _, b in BOXES[name] do
			local part = Instance.new("Part")
			part.Name, part.Anchored, part.CanCollide, part.Size, part.CFrame, part.Parent = b[1], true, false, Vector3.new(table.unpack(b[2])), CFrame.new(table.unpack(b[3])), model
			part.Color = Color3.fromHex(string.match(b[1], "_(%x+)"))
			if string.find(b[1], "Neon") then part.Material = Enum.Material.Neon end
		end
		if pivot then
			local at = Instance.new("Part")
			at.Name, at.Anchored, at.Size, at.CFrame, at.Transparency, at.Parent = "Pivot", true, Vector3.new(0.1, 0.1, 0.1), CFrame.identity, 1, model
		end
		return model
	end
	local store = Instance.new("Folder")
	store.Name, store.Parent = "Models3D", ReplicatedStorage
	local room3d, seller3d, near3d = boxes("LojaSucata", true), boxes("GambaSucata", true), boxes("GambaSucataPerto", true)
	room3d.Parent, seller3d.Parent, near3d.Parent = store, store, store

	-- a praça: o chão, o Ferro-Velho com o balcão, o ônibus na âncora e o vendedor na dele
	local TOP = 1
	local BUS = CFrame.new(-16.3, TOP, -73.75) -- o lugar dele no mapa (JUNK no builder/plaza.py)
	local map = Instance.new("Folder")
	map.Name, map.Parent = "Map", Workspace
	local floor = Instance.new("Part")
	floor.Name, floor.Anchored, floor.Size, floor.CFrame, floor.Parent = "Chao", true, Vector3.new(400, 1, 400), CFrame.new(0, TOP - 0.5, 0), map
	local function anchor(name, at, model, parent)
		local one = Instance.new("Model")
		one.Name = name
		local spot = Instance.new("Part")
		spot.Name, spot.Anchored, spot.Transparency, spot.CanCollide, spot.Size, spot.CFrame, spot.Parent = "Anchor", true, 1, false, Vector3.one, at, one
		model.Name = "Model3D"
		for _, d in model:GetDescendants() do if d:IsA("BasePart") then d.CFrame = at * d.CFrame end end
		model.Parent, one.Parent = one, parent
		return one
	end
	local shopModel = anchor("JunkShop", BUS, boxes("OnibusSucata"), map)
	local counter = Instance.new("Part")
	counter.Name, counter.Anchored, counter.Size, counter.CFrame, counter.Parent = "Counter", true, Vector3.new(10, 3.2, 2.4), BUS * CFrame.new(1.6, 1.6, 1.5), shopModel
	local point = Instance.new("Attachment")
	point.Name, point.CFrame, point.Parent = "PromptPoint", CFrame.new(-1.6, 2.6, 1.4), counter
	local VENDOR = BUS * CFrame.new(3.2, 1.2, -1.4) * CFrame.Angles(0, math.pi, 0)
	local vendorAt = anchor("Vendor", VENDOR, boxes("GambaSucata"), shopModel)
	local prompt = { GetAttribute = function(_, k) return if k == "ObjectKey" then "PROMPT_JUNKSHOP" else nil end, Parent = point }

	---------------------------------------------------------------------
	-- a tela
	---------------------------------------------------------------------
	local function signal()
		local s = { list = {} }
		function s:Connect(fn) local key = {} s.list[key] = fn return { Disconnect = function() s.list[key] = nil end } end
		s.Once = s.Connect
		function s:Fire(...) for _, fn in table.clone(s.list) do fn(...) end end
		function s:Wait() local thread = coroutine.running() local c c = s:Connect(function() c.Disconnect() task.spawn(thread) end) return coroutine.yield() end
		function s:Count() local n = 0 for _ in s.list do n += 1 end return n end
		return s
	end
	local RealRun = game:GetService("RunService")
	local gui = Instance.new("Folder")
	gui.Name, gui.Parent = "TelaDaAna", game:GetService("StarterGui")
	local bones = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	local me, root, human, standing
	local bag = Instance.new("Folder")
	local player
	local function newBody()
		local body = bones:Clone()
		body.Name, body.Parent = "Ana", Workspace
		body.HumanoidRootPart.Anchored = true
		me, root, human = body, body.HumanoidRootPart, body.Humanoid
		standing = human.HipHeight + root.Size.Y / 2
		if player then player.Character = body end
	end
	newBody()
	local attributes = Instance.new("Folder")
	player = { Character = me, UserId = 1, Name = "Ana", DisplayName = "Ana", Parent = true, CameraMaxZoomDistance = 128, CameraMinZoomDistance = 0.5, CharacterAdded = signal(), CharacterRemoving = signal(),
		GetAttribute = function(_, k) return attributes:GetAttribute(k) end, SetAttribute = function(_, k, v) attributes:SetAttribute(k, v) end,
		GetAttributeChangedSignal = function(_, k) return attributes:GetAttributeChangedSignal(k) end,
		WaitForChild = function(_, name) return if name == "Backpack" then bag else gui end, FindFirstChild = function(_, name) return if name == "Backpack" then bag else gui end,
		FindFirstChildOfClass = function(_, class) return if class == "Backpack" then bag else gui end }
	local frame, pre = signal(), signal()
	local bound, sounds, calls, toasts = {}, {}, {}, {}
	local answer = function() return true end
	local function bind(_, name, prio, fn) table.insert(bound, { name = name, prio = prio, fn = fn }) table.sort(bound, function(a, b) return a.prio < b.prio end) end
	_G.Tela = {
		Push = 0, Zone = 3, Eye = function() return nil end, Alarm = { IsActive = function() return false end }, FX = { Play = function() end, Sound = function() end },
		Players = { LocalPlayer = player, GetPlayers = function() return { player } end, PlayerAdded = signal(), PlayerRemoving = signal(), GetPlayerFromCharacter = function(_, m) return if m == me then player else nil end,
			GetPlayerByUserId = function(_, id) return if id == 1 then player else nil end },
		GuiService = { ReducedMotionEnabled = false, SelectedObject = nil, TouchControlsEnabled = true, GetGuiInset = function() return Vector2.new(0, 58) end, IsTenFootInterface = function() return false end, GetPropertyChangedSignal = function() return signal() end },
		UserInputService = { TouchEnabled = true, KeyboardEnabled = false, MouseEnabled = false, GamepadEnabled = false, PreferredInput = Enum.PreferredInput.Touch, InputBegan = signal(), InputEnded = signal(), InputChanged = signal(),
			GetFocusedTextBox = function() return nil end, GetLastInputType = function() return Enum.UserInputType.Touch end, GetPropertyChangedSignal = function() return signal() end },
		RunService = { RenderStepped = frame, PreRender = frame, PreSimulation = pre, Heartbeat = RealRun.Heartbeat, IsClient = function() return true end, BindToRenderStep = bind,
			UnbindFromRenderStep = function(_, name) for i = #bound, 1, -1 do if bound[i].name == name then table.remove(bound, i) end end end },
		ContextActionService = { BindActionAtPriority = function() end, BindAction = function() end, UnbindAction = function() end },
		ProximityPromptService = { Enabled = true, PromptTriggered = signal(), PromptButtonHoldBegan = signal(), PromptButtonHoldEnded = signal(), PromptShown = signal(), PromptHidden = signal() },
		StarterGui = { SetCoreGuiEnabled = function() end },
		Buy = { InvokeServer = function(_, kind, id) table.insert(calls, { kind, id }) return answer(kind, id) end },
	}
	local camera = Instance.new("Camera")
	camera.Parent = Workspace
	Workspace.CurrentCamera = camera
	camera = Workspace.CurrentCamera
	camera.CameraType, camera.FieldOfView = Enum.CameraType.Custom, 70
	local function put(x, z, yaw) me:PivotTo(BUS * CFrame.new(x, standing, z) * CFrame.Angles(0, math.rad(yaw or 0), 0)) end
	put(0.4, 6.5)
	camera.CFrame = CFrame.lookAt(root.Position + Vector3.new(3, 5, 11), root.Position)
	for _, name in { "AvenidaHud", "AvenidaTutorial", "AvenidaRoute", "AvenidaPrompts" } do -- as telas do jogo que a cena esconde e devolve (a seta e o aviso do tutorial também)
		local one = Instance.new("ScreenGui")
		one.Name, one.Parent = name, gui
	end

	local M = makeFolder(ReplicatedStorage, "Tela", CLIENT_SOURCES)
	local view = Vector2.new(1280, 720)
	local UIKit, Locale = require(M.UIKit), require(Shared.Locale)
	UIKit.viewport = function() return view end
	local realButton = UIKit.button
	UIKit.button = function(props, text, fn) local b, t = realButton(props, text, fn) press[b] = fn return b, t end
	Locale.Set("pt")
	require(M.Skin).Enable()
	local PanelKit, Cutscenes, FX, Alarm, JunkShop, Scene, SceneKit = require(M.PanelKit), require(M.Cutscenes), require(M.FX), require(M.Alarm), require(M.JunkShop), require(M.JunkScene), require(M.SceneKit)
	PanelKit.Init(gui, function(text) table.insert(toasts, text) end)
	local realSound, realPlay, played = FX.Sound, FX.Play, {}
	FX.Sound = function(name, ...) table.insert(sounds, name) return realSound(name, ...) end
	FX.Play = function(name, at, extra) table.insert(played, { name, typeof(at) }) return realPlay(name, at, extra) end
	local cheers = 0
	local Cheer = require(M.Cheer)
	local realCheer = Cheer.Play
	Cheer.Play = function(...) cheers += 1 return realCheer(...) end

	local watch = nil
	local spent, frames, worst = 0, 0, 0
	RealRun.Heartbeat:Connect(function(dt)
		local t0 = os.clock()
		pre:Fire(dt)
		for _, one in table.clone(bound) do if one.prio <= 200 then one.fn(dt) end end
		if camera.CameraType == Enum.CameraType.Custom then -- a câmera de sempre: atrás da pessoa, para onde já olhava
			local head = root.Position + Vector3.new(0, 1.5, 0)
			camera.CFrame = CFrame.lookAt(head - camera.CFrame.LookVector * 12.5, head)
		end
		for _, one in table.clone(bound) do if one.prio > 200 then one.fn(dt) end end
		frame:Fire(dt)
		local took = os.clock() - t0
		spent, frames, worst = spent + took, frames + 1, math.max(worst, took)
		if watch then watch(dt) end
	end)

	---------------------------------------------------------------------
	-- medir
	---------------------------------------------------------------------
	local function untilTrue(fn, limit) local t0 = os.clock() while not fn() and os.clock() - t0 < limit do task.wait() end return fn() and true or false end
	local function find(name) return gui:FindFirstChild(name, true) end
	local function round3(v) return math.round(v * 1000) / 1000 end
	local LIGHTS = { Lighting = { "Ambient", "OutdoorAmbient", "Brightness", "ColorShift_Top" }, Atmosphere = { "Density", "Haze", "Glare", "Offset", "Color", "Decay" }, ColorCorrectionEffect = { "TintColor", "Saturation", "Contrast", "Brightness" }, BloomEffect = { "Intensity" } }
	for class in LIGHTS do if class ~= "Lighting" and not Lighting:FindFirstChildWhichIsA(class) then Instance.new(class).Parent = Lighting end end
	local function lightNow()
		local list = {}
		for class, keys in LIGHTS do
			local one = if class == "Lighting" then Lighting else Lighting:FindFirstChildWhichIsA(class)
			for _, key in keys do
				local v = (one :: any)[key]
				list[class .. "." .. key] = if typeof(v) == "Color3" then v:ToHex() else round3(v)
			end
		end
		return list
	end
	local function piece(folder, label) for _, d in folder:GetDescendants() do if d:IsA("BasePart") and string.match(d.Name, "^[^_]+") == label then return d end end return nil end
	local bus3d, vendor3d = shopModel.Model3D, vendorAt.Model3D
	local leafA, leafB = piece(bus3d, "PortaA"), piece(bus3d, "PortaB")
	local restA, restB = leafA.CFrame, leafB.CFrame
	local rests = {}
	for _, d in vendor3d:GetDescendants() do if d:IsA("BasePart") then rests[d] = d.CFrame end end
	local face = piece(vendor3d, "Cabeca")
	local function yaw(part, rest) local _, y = rest:ToObjectSpace(part.CFrame):ToEulerAnglesYXZ() return math.deg(y) end
	local function hidden() local n = 0 for _, d in me:GetDescendants() do if d:IsA("BasePart") and d.LocalTransparencyModifier > 0 then n += 1 end end return n end
	local function shadows() local n = 0 for _, d in me:GetDescendants() do if d:IsA("BasePart") and d.CastShadow then n += 1 end end return n end
	local function set() return Workspace:FindFirstChild("AvenidaSucata") end
	local before, shade0 = nil, shadows()
	-- tudo o que ficou fora do lugar depois da cena
	local function leftovers()
		local bad = {}
		if Scene.Now() then table.insert(bad, "a cena: " .. Scene.Now()) end
		for _, one in bound do if string.find(one.name, "Sucata") then table.insert(bad, one.name) end end
		if set() then table.insert(bad, "o cenário no mundo") end
		if find("Statue") or Workspace:FindFirstChild("Statue", true) then table.insert(bad, "a cópia") end
		if hidden() > 0 or shadows() ~= shade0 then table.insert(bad, "o corpo " .. hidden() .. " " .. shadows()) end
		if camera.CameraType ~= Enum.CameraType.Custom or math.abs(camera.FieldOfView - 70) > 0.01 then table.insert(bad, "a câmera " .. camera.CameraType.Name .. " " .. camera.FieldOfView) end
		if (camera.CFrame.Position - root.Position).Magnitude > 16 then table.insert(bad, "a câmera longe: " .. math.floor((camera.CFrame.Position - root.Position).Magnitude)) end
		for key, v in lightNow() do if before[key] ~= v then table.insert(bad, "a luz " .. key .. " " .. tostring(before[key]) .. " > " .. tostring(v)) end end
		if (leafA.Position - restA.Position).Magnitude > 0.001 or (leafB.Position - restB.Position).Magnitude > 0.001 then table.insert(bad, "a porta") end
		for _, one in gui:GetChildren() do
			if one:IsA("ScreenGui") and string.sub(one.Name, 1, 7) == "Avenida" and not one.Enabled then table.insert(bad, one.Name .. " apagada") end
		end
		for _, name in { "AvenidaCinema", "AvenidaSucataClarao" } do if gui:FindFirstChild(name) then table.insert(bad, name) end end
		return if #bad == 0 then "nada" else table.concat(bad, "; ")
	end
	local function snapshot(over)
		local s = { Wallet = 8000, Vault = 1250, VaultCap = 20000, Income = 32, House = 2, Fence = 1, Farm = 3, Treadmill = { Tier = 1, Level = 4, Bar = 10 }, Stamina = 2, Pistons = { Ferro = 1 }, Decoders = { Comum = 3, Raro = 1 }, Parts = 14,
			Blueprints = {}, Weapons = { Soco = 1, Chinelo = 2, TacoMadeira = 1 }, Escape = { Smoke = 2, Banana = 0, Skate = false }, Security = 3, ProtectedUntil = 0, ShieldLeft = 0, Cooldowns = {}, Tutorial = 6, PlotIndex = 1 }
		for k, v in over or {} do s[k] = v end
		return s
	end
	local latest: any = snapshot()
	local function pressE() _G.Tela.ProximityPromptService.PromptTriggered:Fire(prompt, player) end
	local function opened() return find("JunkShopScrim") ~= nil end
	-- aperta E e anota tudo até o painel abrir; `act` faz alguma coisa no meio
	local function enter(act)
		table.clear(sounds)
		local rec = { out = 0, inside = 0, hid = 0, fold = 0, skip = false, tap = false, screens = 0, lights = 0, worst = 0, bodies = 0, gate = 0, duck = 0, seller = {} }
		local t0, last = os.clock(), nil
		watch = function()
			local peek = Scene.Peek()
			if not peek.run then return end
			local screen = gui:FindFirstChild("AvenidaCinema")
			if screen and Scene.Now() == "Film" then
				rec.skip = rec.skip or screen:FindFirstChildWhichIsA("TextButton", true) ~= nil
				for _, name in { "AvenidaHud", "AvenidaTutorial", "AvenidaRoute" } do if gui[name].Enabled then rec.screens += 1 end end
			end
			local room = peek.stage and peek.stage.Frame
			local at = if room then room:PointToObjectSpace(camera.CFrame.Position) else Vector3.zero
			local home = at.Magnitude < 30
			if Scene.Now() == "Film" then
				if home then rec.inside += 1 else rec.out += 1 end
				if last ~= nil and last == home then
					rec.worst = math.max(rec.worst, (camera.CFrame.Position - rec.eye).Magnitude)
				end
				last, rec.eye = home, camera.CFrame.Position
				if hidden() > 0 then rec.hid += 1 end
				if not home and math.abs(yaw(leafA, restA)) > rec.fold then rec.fold = math.abs(yaw(leafA, restA)) end
				if not home then rec.duck = math.min(rec.duck, face.Position.Y - rests[face].Y) end
				local folder = set()
				if folder then
					for _, d in folder:GetDescendants() do if d:IsA("PointLight") and d.Enabled then rec.lights += 1 end end
					local arm = piece(folder.LojaSucata, "CatracaPe") and piece(folder.LojaSucata, "Catraca")
					if arm and home then -- da rua ninguém vê a loja por dentro: ela ainda está como saiu do desenho
						rec.arm = rec.arm or arm.CFrame.LookVector
						rec.gate = math.max(rec.gate, math.deg(math.acos(math.clamp(rec.arm:Dot(arm.CFrame.LookVector), -1, 1))))
					end
					local head = piece(peek.stage.Seller.Model, "Cabeca")
					if home then table.insert(rec.seller, math.round(room:PointToObjectSpace(head.Position).Y * 100) / 100) end
					if folder:FindFirstChild("Statue") then rec.bodies += 1 end
				end
			end
		end
		pressE()
		if act then task.spawn(act, rec) end
		untilTrue(opened, 3.6)
		rec.took = os.clock() - t0
		watch = nil
		rec.open, rec.now, rec.steel, rec.sounds, rec.eye = opened(), Scene.Now(), find("Steel") ~= nil, table.clone(sounds), nil
		return rec
	end
	local function close() JunkShop.Close() task.wait(0.75) end
	local function small(rec) return { took = round3(rec.took), out = rec.out, inside = rec.inside, hid = rec.hid, fold = math.round(rec.fold), now = rec.now, open = rec.open, steel = rec.steel, skip = rec.skip, screens = rec.screens, lights = rec.lights, bodies = rec.bodies, duck = round3(rec.duck), gate = round3(rec.gate), worst = round3(rec.worst) } end
	local function run(name, fn) local ok_, err_ = xpcall(fn, function(e) return tostring(e) .. " " .. debug.traceback() end) if not ok_ then r["erro_" .. name] = string.sub(err_, 1, 600) end watch = nil _G.Tela.Push = 0 if opened() then pcall(close) end end

	JunkShop.Update(latest)
	JunkShop.Start(function() if latest then JunkShop.Open(latest) end end)
	local idle = frame:Count()

	-- 1) longe não custa nada; perto, a loja por dentro fica pronta, fora do mundo
	run("perto", function()
		put(0, 120)
		Scene.Start()
		task.wait(0.6)
		r.longe = { Scene.Peek().stage == nil, Scene.Peek().vendor == nil, frame:Count() - idle }
		put(0.4, 6.5)
		r.perto = untilTrue(function() return Scene.Peek().stage ~= nil end, 2)
		local s = Scene.Peek().stage
		local n, solid = 0, 0
		for _, d in s.Folder:GetDescendants() do if d:IsA("BasePart") then n += 1 if d.CanCollide or d.CanTouch or d.CanQuery then solid += 1 end end end
		r.pronta = { s.Folder.Parent == nil, n, solid, round3((s.Frame.Position - BUS.Position).Y) }
		task.wait(0.3)
		before = lightNow()
	end)

	-- 2) a primeira vez: a porta, a cópia, a catraca, o gambá, o painel com o cenário atrás; fechou, tudo volta
	run("primeira", function()
		local made = {}
		local link = Workspace.DescendantAdded:Connect(function(d) made[d.Name] = (made[d.Name] or 0) + 1 end)
		local own = camera.CFrame
		local rec = enter()
		link:Disconnect()
		local function arms() -- onde estão os braços do gambá de dentro
			local rig, sum = Scene.Peek().stage.Seller, Vector3.zero
			for i, d in rig.Parts do if string.find(rig.Labels[i], "Braco") then sum += d.Position end end
			return sum
		end
		local wide = arms()
		r.primeira = small(rec)
		r.sons = rec.sounds
		local low, high = 99, -99
		for _, y in rec.seller do low, high = math.min(low, y), math.max(high, y) end
		r.pulo = { low, high, rec.seller[#rec.seller] }
		r.efeito = played[1]
		task.wait(0.6) -- as tarjas da cena acabam de sair
		local s = Scene.Peek()
		local want = Rules.Frame("First", math.huge, s.run.Where)
		r.atras = { round3((camera.CFrame.Position - (s.stage.Frame * want.Camera).Position).Magnitude), round3(camera.FieldOfView - want.Fov), camera.CameraType.Name, hidden(), set() ~= nil, gui.AvenidaHud.Enabled, gui.AvenidaTutorial.Enabled, gui.AvenidaRoute.Enabled, gui.AvenidaPrompts.Enabled,
			gui:FindFirstChild("AvenidaCinema") == nil, round3((leafA.Position - restA.Position).Magnitude) }
		r.luz = lightNow()["Lighting.Ambient"] ~= before["Lighting.Ambient"]
		-- parado atrás do painel: nada nasce, nada anda
		local count = 0
		local stay = Workspace.DescendantAdded:Connect(function() count += 1 end)
		local eye = camera.CFrame.Position
		local moved = 0
		local rest = arms()
		watch = function() moved = math.max(moved, (camera.CFrame.Position - eye).Magnitude, (arms() - rest).Magnitude) end
		task.wait(0.6)
		watch = nil
		stay:Disconnect()
		r.parado = { count, round3(moved) }
		r.apoiou = round3((rest - wide).Magnitude)
		JunkShop.Close()
		r.clarao = gui:FindFirstChild("AvenidaSucataClarao") ~= nil
		task.wait(0.75)
		r.fechou = leftovers()
		r.deVolta = round3(face.Position.Y - rests[face].Y)
		r.voltou = round3(math.deg(math.acos(math.clamp(own.LookVector:Dot(camera.CFrame.LookVector), -1, 1))))
	end)

	-- 3) as outras vezes: só lá dentro, rapidinho
	run("outra", function()
		local rec = enter()
		r.outra = small(rec)
		r.outraGamba = { rec.seller[1], rec.seller[#rec.seller] }
		close()
		r.outraFim = leftovers()
	end)

	-- 4) sair no meio: o PULAR, tocar fora, o E de novo, empurrar o controle, andar
	local ways = {
		pular = function() task.wait(0.4) for b, fn in press do if b.Name == "Skip" and b:IsDescendantOf(gui) then fn() end end end,
		tocar = function() task.wait(1.4) Scene.Peek().run.Skip = true end,
		denovo = function() task.wait(0.4) pressE() end,
		controle = function() task.wait(0.3) _G.Tela.Push = 1 end,
		andar = function() task.wait(0.4) put(0.4, 15) end,
	}
	r.sair = {}
	for name, act in ways do
		run(name, function()
			Scene.Forget()
			put(0.4, 6.5)
			local rec = enter(act)
			local tap = nil
			local screen = gui:FindFirstChild("AvenidaCinema")
			for _, d in if screen then screen:GetChildren() else {} do if d:IsA("GuiButton") and d.Visible then tap = d.Name end end
			local one = { rec.took, rec.now, rec.open, rec.steel, hidden(), tap or "livre" }
			put(0.4, 6.5)
			close()
			table.insert(one, leftovers())
			r.sair[name] = one
		end)
	end
	-- segurar o controle desde antes não pula: ele chegou andando
	run("andando", function()
		Scene.Forget()
		_G.Tela.Push = 1
		r.andando = small(enter())
		_G.Tela.Push = 0
		close()
	end)

	-- 5) o que manda a loja abrir direto
	r.direto = {}
	local function direct(name, on, off)
		run("direto_" .. name, function()
			Scene.Forget()
			on()
			local rec = enter()
			r.direto[name] = { round3(rec.took), rec.now or "nada", rec.open, rec.steel, rec.out + rec.inside }
			off()
			close()
			table.insert(r.direto[name], leftovers())
		end)
	end
	direct("perseguido", function() player:SetAttribute("Chased", true) end, function() player:SetAttribute("Chased", nil) end)
	direct("corrida", function() player:SetAttribute("Racing", true) end, function() player:SetAttribute("Racing", nil) end)
	direct("nochao", function() me:SetAttribute("Knocked", true) end, function() me:SetAttribute("Knocked", nil) end)
	direct("skate", function() me:SetAttribute("Skate", true) end, function() me:SetAttribute("Skate", nil) end)
	local alarm = Alarm.IsActive
	direct("alarme", function() Alarm.IsActive = function() return true end end, function() Alarm.IsActive = alarm end)
	direct("semloja", function() room3d.Parent = nil end, function() room3d.Parent = store end)

	-- quem faz o gambá de perto, na cena e no painel: sem nenhum modelo, o boneco de peças; só o do mapa, ele; chegou o redondo, o redondo
	r.elenco = {}
	for _, case in { { "pecas", false, false }, { "leve", false, true }, { "redondo", true, true } } do
		run("elenco_" .. case[1], function()
			near3d.Parent, seller3d.Parent = if case[2] then store else nil, if case[3] then store else nil
			Scene.Forget()
			local rec = enter()
			local p = Scene.Peek()
			r.elenco[case[1]] = { p.stage.Seller.Name, #p.stage.Seller.Parts, p.figure.Rig.Name, #p.figure.Rig.Parts, rec.now, round3(rec.took), rec.seller[#rec.seller] }
			close()
			table.insert(r.elenco[case[1]], leftovers())
		end)
	end
	near3d.Parent, seller3d.Parent = store, store

	-- 6) a perseguição começa no meio, ou com o painel aberto; e outra cena passa por cima
	run("nomeio", function()
		Scene.Forget()
		local rec = enter(function() task.wait(0.5) player:SetAttribute("Chased", true) end)
		r.nomeio = { round3(rec.took), rec.now or "nada", rec.open }
		player:SetAttribute("Chased", nil)
		close()
		table.insert(r.nomeio, leftovers())
		enter()
		task.wait(0.3)
		player:SetAttribute("Chased", true)
		task.wait(0.5)
		r.painel = { Scene.Now() or "nada", opened(), leftovers() }
		player:SetAttribute("Chased", nil)
		close()
		-- outra cena (a loja nova que abriu, por exemplo)
		enter()
		task.wait(0.2)
		local shown, done = CFrame.new(0, 60, 0), false
		local t0, seen, worst_ = os.clock(), 0, 0
		watch = function() if camera.CameraType == Enum.CameraType.Scriptable then seen += 1 worst_ = math.max(worst_, (camera.CFrame.Position - shown.Position).Magnitude) end end
		local on = Cutscenes.Film(function() return if os.clock() - t0 < 0.8 then shown else nil end, { blend = 0, done = function() done = true end })
		task.wait(1.4)
		watch = nil
		r.outraCena = { on, seen > 10, round3(worst_), done, Scene.Now() or "nada", opened() }
		close()
		table.insert(r.outraCena, leftovers())
	end)

	-- 7) morrer na cena e com o painel aberto; e trocar de corpo
	run("morte", function()
		Scene.Forget()
		local t0 = os.clock()
		pressE()
		task.wait(0.5)
		human.Health = 0
		task.wait(1)
		r.morte = { opened(), Scene.Now() or "nada", hidden() }
		me:Destroy()
		newBody()
		put(0.4, 6.5)
		player.CharacterAdded:Fire(me)
		task.wait(0.4)
		table.insert(r.morte, leftovers())
		enter()
		task.wait(0.3)
		player.CharacterRemoving:Fire(me)
		me:Destroy()
		newBody()
		put(0.4, 6.5)
		task.wait(0.5)
		r.trocou = { Scene.Now() or "nada" }
		close()
		table.insert(r.trocou, leftovers())
	end)

	-- 8) menos movimento: um clarão e o cenário parado. Gráficos leves: nenhuma luz
	run("calmo", function()
		Scene.Forget()
		player:SetAttribute("LessMotion", true)
		player:SetAttribute("LessMotionManual", true)
		task.wait(0.3)
		local rec = enter()
		r.calmo = small(rec)
		close()
		r.calmoFim = leftovers()
		player:SetAttribute("LessMotion", false)
		Scene.Forget()
		player:SetAttribute("LowGfx", true)
		rec = enter()
		r.leve = small(rec)
		close()
		r.leveFim = leftovers()
		player:SetAttribute("LowGfx", nil)
	end)

	-- 9) o painel não abriu (os dados ainda não chegaram): ninguém fica preso no cenário
	run("semdados", function()
		local keep = latest
		latest = nil
		pressE()
		task.wait(1.2)
		r.semdados = { opened(), leftovers() }
		latest = keep
	end)

	-- 10) a compra: a joinha, a arma nova no alto; sem dinheiro, os ombros
	run("compra", function()
		local tool = Instance.new("Tool")
		tool.Name = "PeDeCabra"
		tool:SetAttribute("WeaponId", "PeDeCabra")
		tool.RequiresHandle = false
		tool.Parent = bag
		latest = snapshot({ Wallet = 60000, Blueprints = { PeDeCabra = true } })
		JunkShop.Update(latest)
		enter()
		task.wait(0.8) -- o painel abre olhando a peça escolhida; depois ele fica à vontade
		local fig = Scene.Peek().figure
		local moods = { fig ~= nil and fig.Mood }
		local card = find("Card")
		r.escolhida = card and card.Title.Text
		press[find("Primary")]()
		task.wait(0.3)
		table.insert(moods, Scene.Peek().figure.Mood)
		local function thumb() local f = Scene.Peek().figure return { f.Glove.Transparency, (f.Fist.Parts[1].Position.Y < 50) } end
		r.joinha = { thumb() }
		latest = snapshot({ Wallet = 10, Blueprints = { PeDeCabra = true }, Weapons = { Soco = 1, Chinelo = 2, TacoMadeira = 1, PeDeCabra = 1 } })
		JunkShop.Update(latest)
		task.wait(2)
		r.joinha[2] = thumb()
		press[find("Primary")]()
		task.wait(0.1)
		table.insert(moods, Scene.Peek().figure.Mood)
		press[find("Taco" .. "Madeira")]()
		task.wait(0.05)
		table.insert(moods, Scene.Peek().figure.Mood)
		r.jeitos, r.pedidos = moods, #calls
		cheers = 0
		JunkShop.Close()
		task.wait(0.5)
		r.arma = { tool.Parent == me, cheers }
		local v = Scene.Peek().vendor
		r.tchau = v ~= nil and v.Hello ~= nil and os.clock() - v.Hello < 0.7
		task.wait(1.4)
		r.compraFim = leftovers()
		tool:Destroy()
		latest = snapshot()
		JunkShop.Update(latest)
	end)

	-- 11) a lição da primeira arma: a câmera e o corpo viram para o próximo lugar, e a loja fecha sozinha depois da compra. Fora da lição, tudo como sempre
	run("licao", function()
		put(0.4, 6.5)
		task.wait(0.2)
		local held = root.Anchored
		root.Anchored = false -- (preso, ele não é de quem joga: a tela não vira o corpo)
		local flat = Vector3.new(1, 0, 1)
		local ahead = (root.CFrame.LookVector * flat).Unit
		local goal = root.Position - ahead * 26 -- nas costas dela
		local function look(dir) camera.CFrame = CFrame.lookAt(root.Position + Vector3.new(0, 1.5, 0) - dir * 12.5, root.Position + Vector3.new(0, 1.5, 0)) end
		local function off(cf) -- a quantos graus do lugar isso está olhando
			return math.round(math.deg(math.acos(math.clamp((cf.LookVector * flat).Unit:Dot(((goal - root.Position) * flat).Unit), -1, 1))))
		end
		local function state() return { off(camera.CFrame), off(root.CFrame) } end
		look(ahead)
		task.wait(0.1)
		r.viraNada = { Cutscenes.Face(), state() } -- sem lição ninguém mexe na câmera
		Cutscenes.Toward = function() return goal end
		r.viraAntes = state()
		local at = root.Position
		r.vira = { Cutscenes.Face() }
		task.wait(0.9)
		r.vira[2], r.vira[3], r.vira[4] = state(), round3((root.Position - at).Magnitude), #bound -- o lugar dela não muda, e os passos da câmera saem
		r.vira[5] = Cutscenes.Face() -- já está na vista
		-- a cena que acaba na lição, com e sem o pedido de olhar para lá
		local function scene(lead)
			put(0.4, 6.5)
			look(ahead)
			task.wait(0.1)
			local t0 = os.clock()
			Cutscenes.Film(function() return if os.clock() - t0 < 0.4 then CFrame.new(root.Position + Vector3.new(0, 30, 0)) else nil end, { blend = 0, out = 0.2, lead = lead })
			task.wait(1.5)
			return state()
		end
		r.cena = { scene(true), scene(nil) }
		Cutscenes.Toward = function() return nil end -- já chegou: volta para onde olhava
		r.cena[3] = scene(true)
		Cutscenes.Toward = function() error("de propósito") end
		r.cena[4] = scene(true)
		Cutscenes.Toward = nil
		root.Anchored = held
		put(0.4, 6.5)
		camera.CFrame = CFrame.lookAt(root.Position + Vector3.new(3, 5, 11), root.Position)

		-- comprar o Chinelo com os $100 da primeira entrega
		local lesson = true
		JunkShop.Lesson = function() return lesson end
		local function visit(wallet)
			latest = snapshot({ Wallet = wallet, Weapons = { Soco = 1 }, Tutorial = 5 })
			JunkShop.Update(latest)
			enter()
			task.wait(0.4)
			local rect = JunkShop.BuyRect()
			local title = find("Card").Title.Text
			return rect ~= nil, title
		end
		r.semDinheiro = { visit(99) }
		close()
		r.licao = { visit(100) }
		local n = #calls
		press[find("Primary")]()
		table.insert(r.licao, #calls - n)
		task.wait(1)
		table.insert(r.licao, opened())
		task.wait(1.6)
		table.insert(r.licao, opened())
		table.insert(r.licao, leftovers())
		table.insert(r.licao, JunkShop.BuyRect() == nil)
		-- comprou e foi olhar outra peça: fica aberta. E fora da lição ela nunca fecha sozinha
		visit(100)
		press[find("Primary")]()
		task.wait(0.4)
		press[find("Taco" .. "Madeira")]()
		task.wait(2.2)
		r.ficou = { opened() }
		close()
		lesson = false
		visit(100)
		press[find("Primary")]()
		task.wait(2.4)
		table.insert(r.ficou, opened())
		close()
		JunkShop.Lesson = nil
		latest = snapshot()
		JunkShop.Update(latest)
	end)

	-- no celular em pé: o gambá de braços abertos e o PULAR, os dois inteiros na tela, um longe do outro (em pontos)
	run("empe", function()
		view = Vector2.new(375, 812)
		Scene.Forget()
		enter(function()
			task.wait(2.5)
			local lo, hi = Vector2.new(9999, 9999), Vector2.new(-9999, -9999)
			local k = view.Y / 2 / math.tan(math.rad(camera.FieldOfView / 2))
			for _, part in Scene.Peek().stage.Seller.Parts do
				for i = 0, 7 do
					local q = camera.CFrame:PointToObjectSpace(part.CFrame * (part.Size / 2 * Vector3.new(if i % 2 == 0 then 1 else -1, if i // 2 % 2 == 0 then 1 else -1, if i // 4 == 0 then 1 else -1)))
					local at = view / 2 + Vector2.new(q.X, -q.Y) / -q.Z * k
					lo, hi = lo:Min(at), hi:Max(at)
				end
			end
			local cinema = gui:FindFirstChild("AvenidaCinema")
			local skip, bar = cinema:FindFirstChild("Skip", true), cinema:FindFirstChild("BarTop", true)
			local size = Vector2.new(skip.Size.X.Offset, skip.Size.Y.Offset) * skip:FindFirstChildWhichIsA("UIScale").Scale
			local foot = Vector2.new(view.X * skip.Position.X.Scale + skip.Position.X.Offset, view.Y * skip.Position.Y.Scale + skip.Position.Y.Offset) + size * (Vector2.one - skip.AnchorPoint)
			r.empe = { math.round(lo.X), math.round(lo.Y), math.round(hi.X), math.round(hi.Y), math.round(foot.X - size.X), math.round(foot.Y - size.Y), math.round(foot.X), math.round(foot.Y), math.round(bar.Size.Y.Scale * view.Y) }
			if SHOTS then out.shots.cena = { w = view.X, h = view.Y, lang = "pt", tree = round(dump(cinema)) } end
		end)
		close()
		view = Vector2.new(1280, 720)
	end)

	-- 11) no canto do painel: cabe no computador e no celular deitado, não aparece em pé; vivo, e some com o painel
	r.canto = {}
	for _, s in SIZES do
		run("canto_" .. s[1], function()
			view = Vector2.new(s[2], s[3])
			local rec = enter()
			task.wait(0.5)
			local f = Scene.Peek().figure
			local panel = find("JunkShopScrim"):FindFirstChildWhichIsA("Frame")
			local scale = UIKit.currentScale()
			local v = f and f.View
			local one = { f ~= nil and v.Visible }
			if v and v.Visible then
				local pw, ph = panel.Size.X.Offset * scale, panel.Size.Y.Offset * scale
				local left, foot = view.X / 2 - pw / 2, view.Y / 2 + ph / 2 -- o painel fica no meio da tela
				local x1, y1 = left + v.Position.X.Offset * scale, foot + v.Position.Y.Offset * scale
				one = { true, math.round(x1 - v.Size.X.Offset * scale), math.round(y1 - v.Size.Y.Offset * scale), math.round(x1), math.round(y1), math.round(left), math.round(foot), panel.AnchorPoint.X, panel.Position.X.Scale, panel.Position.Y.Scale }
				local head, arm = nil, nil
				for _, d in v:GetDescendants() do if d:IsA("BasePart") then if string.find(d.Name, "^Cabeca") then head = d end end end
				local from, far = head.CFrame, 0
				press[find("Pistola")]()
				for _ = 1, 20 do task.wait() far = math.max(far, math.deg(select(2, from:ToObjectSpace(head.CFrame):ToAxisAngle()))) end
				table.insert(one, math.round(far))
			end
			r.canto[s[1]] = one
			if SHOTS then
				task.wait(0.8)
				out.shots[s[1]] = { w = view.X, h = view.Y, lang = "pt", tree = round(dump(gui:FindFirstChild("AvenidaPanels"))), figure = if f and v.Visible then { mood = f.Mood, yaw = f.Yaw, pitch = f.Pitch } else nil }
			end
			close()
			one[#one + 1] = Scene.Peek().figure == nil
		end)
	end
	view = Vector2.new(1280, 720)

	-- 12) o gambá do mapa: vira a cabeça para a pessoa, acena para quem chega, e longe fica em repouso
	run("vendedor", function()
		local face = nil
		for d in rests do if string.find(d.Name, "^Cabeca") then face = d end end
		local function off(x, z) -- o ângulo entre a frente do rosto e a pessoa, no chão (graus)
			put(x, z)
			task.wait(1.6)
			local to = (root.Position - face.Position) * Vector3.new(1, 0, 1)
			local look = face.CFrame.LookVector * Vector3.new(1, 0, 1)
			return math.round(math.deg(math.acos(math.clamp(to.Unit:Dot(look.Unit), -1, 1))))
		end
		r.olha = { off(3, 14), off(-7, 12), off(12, 10) }
		-- chegou ao balcão: um braço sobe
		put(3, 24)
		task.wait(0.6)
		local top = -math.huge
		local arm = {}
		for d in rests do if string.find(d.Name, "^Braco") then table.insert(arm, d) end end
		put(2, 6.5)
		local t0 = os.clock()
		while os.clock() - t0 < 1.6 do task.wait() for _, a in arm do top = math.max(top, (a.Position - rests[a].Position).Y) end end
		r.acena = round3(top)
		local busy = frame:Count()
		put(0, 100)
		task.wait(0.7)
		local moved = 0
		for d, cf in rests do moved = math.max(moved, (d.Position - cf.Position).Magnitude) end
		r.repouso = { round3(moved), busy - frame:Count(), Scene.Peek().vendor == nil, Scene.Peek().stage == nil }
		player:SetAttribute("LessMotion", true)
		put(2, 6.5)
		task.wait(0.7)
		r.repousoCalmo = Scene.Peek().vendor == nil
		player:SetAttribute("LessMotion", false)
	end)

	-- 13) dez vezes: nada se acumula, e a conta por quadro
	run("dez", function()
		put(0.4, 6.5)
		task.wait(0.6)
		enter() close()
		local function count() local n = 0 for _, place in { Workspace, gui } do n += #place:GetDescendants() end return n end
		local a, links = count(), frame:Count()
		spent, frames, worst = 0, 0, 0
		for _ = 1, 10 do enter() task.wait(0.05) close() end
		task.wait(1)
		r.dez = { count() - a, frame:Count() - links, leftovers() }
		r.conta = { round3(spent / frames * 1000), round3(worst * 1000), frames }
	end)
	r.avisos = toasts
end, function(e) return tostring(e) .. "\n" .. debug.traceback() end)
if not ok then r.err = string.sub(tostring(err), 1, 1500) end
"""


def check(result):
    lines, bad = [], 0
    r = result["r"]

    def row(good, text):
        nonlocal bad
        bad += 0 if good else 1
        lines.append(("ok     " if good else "FALHOU ") + text)

    get = r.get
    errors = {k: v for k, v in r.items() if k.startswith("erro_")}
    row(not get("err") and not errors, f"tudo roda sem erro {get('err') or ''} {errors or ''}")
    row(get("longe") == [True, True, 0], f"longe do balcão nada é montado e nada roda por quadro ({get('longe')})")
    p = get("pronta") or [False, 0, 1, 0]
    row(get("perto") is True and p[0] is True and p[1] > 20 and p[2] == 0, f"perto, a loja por dentro fica pronta fora do mundo e não encosta em ninguém ({p})")
    a = get("primeira") or {}
    row(a.get("open") is True and 2.75 <= a.get("took", 9) <= 3.0, f"a primeira vez: do E ao painel em menos de 3 s ({a.get('took')} s)")
    row(a.get("out", 0) > 20 and a.get("inside", 0) > 60 and a.get("fold", 0) > 60, f"a rua e lá dentro, com a porta dobrando ({a.get('out')} e {a.get('inside')} quadros, {a.get('fold')} graus)")
    row(0 < a.get("hid", 0) <= a.get("out", 0) + 1 and a.get("bodies", 0) >= a.get("inside", 1), f"o corpo some só na rua, e a cópia faz a cena ({a.get('hid')} quadros)")
    row(120 <= a.get("gate", 0) <= 127.5, f"a catraca gira um terço de volta e balança um pouco no fim ({a.get('gate')} graus)")
    row(a.get("duck", 0) < -3.5 and abs(get("deVolta") or 9) < 0.2, f"no mapa ele se esconde atrás do balcão enquanto a pessoa entra, e depois volta ({a.get('duck')}, {get('deVolta')})")
    j = get("pulo") or [9, 0, 0]
    row(j[0] < 2 and j[1] > 4.6 and j[2] > 4.6, f"o gambá sai de trás do balcão e fica em pé (a cabeça: {j})")
    row(a.get("skip") is True and a.get("screens") == 0 and a.get("steel") is False and a.get("now") == "Hold", f"tem PULAR, as outras telas saem, e a porta de aço não repete a entrada ({a})")
    sons = get("sons") or []
    row(4 <= len(sons) <= 9 and "UiEquip" in sons, f"os sons da porta e da catraca ({sons})")
    row((get("efeito") or [""])[0] == "LojaEntrar" and get("efeito")[1] == "Vector3", f"o efeito com nome, para o dono pôr o dele ({get('efeito')})")
    b = get("atras") or [9] * 11
    row(b[0] < 0.01 and abs(b[1]) < 0.01 and b[2] == "Custom" and b[3] == 0 and b[4] is True, f"com o painel aberto o cenário fica atrás, parado, e o corpo de volta ({b[:5]})")
    row(b[5:8] == [True, True, True] and b[8] is False and b[9] is True and b[10] == 0, f"as telas de volta (a seta e o aviso do tutorial também), o botão E guardado, a porta fechada ({b[5:]})")
    row(get("luz") is True and get("parado") == [0, 0], f"a luz quente lá dentro; parado, nada nasce nem anda ({get('parado')})")
    row((get("apoiou") or 0) > 0.8, f"o painel abriu: o gambá baixa os braços e se apoia no balcão ({get('apoiou')})")
    row(get("clarao") is True and get("fechou") == "nada" and (get("voltou") or 0) < 1, f"fechou: um clarão, e tudo no lugar ({get('fechou')}; a câmera a {get('voltou')} graus de antes)")
    o = get("outra") or {}
    row(o.get("open") is True and 0.5 <= o.get("took", 9) <= 0.72 and o.get("out") == 0 and o.get("hid") == 0 and o.get("now") == "Hold", f"as outras vezes: só lá dentro, em até 0,7 s ({o})")
    row((get("outraGamba") or [0])[0] > 4.6 and get("outraFim") == "nada", f"o gambá já está em pé ({get('outraGamba')}; sobrou: {get('outraFim')})")
    ways = get("sair") or {}
    limit = {"pular": 0.55, "tocar": 1.55, "denovo": 0.55, "controle": 0.7, "andar": 0.55}
    for name, top in limit.items():
        w = ways.get(name) or [9, None, False, True, 1, "?", "?"]
        row(w[0] <= top and w[1] == "Hold" and w[2] is True and w[3] is False and w[4] == 0 and w[5] == "livre" and w[6] == "nada", f"sair no meio ({name}): o painel abre na hora e nada fica preso ({w})")
    n = get("andando") or {}
    row(n.get("took", 0) > 2.7, f"quem chegou andando não pula sem querer ({n.get('took')} s)")
    d = get("direto") or {}
    for name in ("perseguido", "corrida", "nochao", "skate", "alarme", "semloja"):
        w = d.get(name) or [9]
        row(w[0] < 0.1 and w[1:3] == ["nada", True] and w[4] == 0 and w[5] == "nada", f"a loja abre direto ({name}): {w}")
    e = get("elenco") or {}
    for name, model, least in (("redondo", "GambaSucataPerto", 6), ("leve", "GambaSucata", 6), ("pecas", "GambaPecas", 25)):
        w = e.get(name) or ["?", 0, "?", 0, None, 9, 0, "?"]
        row(w[0] == model and w[2] == model and w[1] >= least and w[3] == w[1] and w[4] == "Hold" and 2.75 <= w[5] <= 3.05 and w[6] > 4.6 and w[7] == "nada", f"o gambá de perto ({name}): na cena e no painel é o {model} ({w})")
    row(get("nomeio") is not None and get("nomeio")[0] < 0.7 and get("nomeio")[1:] == ["nada", True, "nada"], f"a polícia chegou no meio: a cena acaba e o painel abre sem cenário ({get('nomeio')})")
    row(get("painel") == ["nada", True, "nada"], f"a polícia chegou com o painel aberto: a rua volta e o painel fica ({get('painel')})")
    row(get("outraCena") == [True, True, 0, True, "nada", True, "nada"], f"outra cena passa por cima sem briga de câmera ({get('outraCena')})")
    row(get("morte") == [False, "nada", 0, "nada"] and get("trocou") == ["nada", "nada"], f"morreu ou trocou de corpo: tudo volta ({get('morte')}, {get('trocou')})")
    c = get("calmo") or {}
    row(c.get("open") is True and c.get("took", 9) <= 0.4 and c.get("worst") == 0 and c.get("out") == 0 and get("calmoFim") == "nada", f"menos movimento: um clarão e o cenário parado ({c}; {get('calmoFim')})")
    v = get("leve") or {}
    row(v.get("lights") == 0 and a.get("lights", 0) > 0 and 2.75 <= v.get("took", 9) <= 3.05 and get("leveFim") == "nada", f"gráficos leves: a cena sem luz a mais ({v.get('lights')} contra {a.get('lights')}; {get('leveFim')})")
    row(get("semdados") == [False, "nada"], f"o painel não abriu: ninguém fica preso ({get('semdados')})")
    row(get("jeitos") == ["Idle", "Bought", "Short", "Pick"] and get("pedidos") == 1, f"comprou, joinha; sem dinheiro, os ombros; escolheu, olha ({get('jeitos')}, {get('pedidos')} pedido)")
    row(get("joinha") == [[1, True], [0, False]], f"a joinha é um punho fechado, e depois a luva volta ({get('joinha')})")
    row(get("arma") == [True, 1] and get("compraFim") == "nada", f"fechou depois de comprar: a arma nova no alto ({get('arma')}; {get('compraFim')})")
    turned = get("vira") or [None, [180, 180], 9, 9, None]
    row((get("viraNada") or [None])[0] is False and (get("viraAntes") or [0])[0] > 150, f"fora da lição a câmera fica como está ({get('viraNada')}, {get('viraAntes')})")
    row(turned[0] is True and max(turned[1]) <= 3 and turned[2] < 0.05 and turned[4] is False, f"na lição a câmera e o corpo viram para o próximo lugar, sem sair do chão, uma vez ({turned})")
    ends = get("cena") or [[180, 180], [0, 0], [0, 0], [0, 0]]
    row(max(ends[0]) <= 3 and all(e[0] > 150 for e in ends[1:]), f"a cena da lição acaba olhando para lá; sem o pedido, já chegando ou com erro, para onde ela olhava ({ends})")
    row(get("semDinheiro") == [False, get("licao")[1]] if get("licao") else False, f"com $99 a seta não vai ao botão ({get('semDinheiro')})")
    row((get("licao") or [])[2:] == [1, True, False, "nada", True] and get("licao")[0] is True, f"com os $100 da primeira entrega ela compra, vê o carimbo e a loja fecha sozinha ({get('licao')})")
    row(get("ficou") == [True, True], f"foi olhar outra peça, ou não é a lição: a loja fica aberta ({get('ficou')})")
    row(get("tchau") is True, "quem comprou ganha um tchau do gambá do mapa")
    z = get("empe") or [-1] * 9
    row(z[0] >= 0 and z[2] <= 375 and z[1] >= z[8] and z[3] <= z[5] and z[4] >= 0 and z[6] <= 375 and z[7] <= 812 and z[7] - z[5] >= 44,
        f"no celular em pé o gambá e o PULAR aparecem inteiros, um longe do outro (gambá {z[:4]}, PULAR {z[4:8]}, tarja {z[8]})")
    k = get("canto") or {}
    for name, w, h in SIZES:
        s = k.get(name) or [None]
        if name == "empe":
            row(s[0] is False and s[-1] is True, f"em pé não cabe, e ele não aparece ({s})")
        else:
            fits = s[0] is True and s[1] >= 0 and s[2] >= 0 and s[4] <= h and s[3] - s[5] <= 24 and s[7:10] == [0.5, 0.5, 0.5]
            row(fits and 3 < s[10] < 60 and s[-1] is True, f"no canto do painel, {name} {w}x{h}: na tela, sem cobrir nada, e olha a peça nova ({s})")
    row(all(x <= 12 for x in get("olha") or [99]), f"no mapa ele vira o rosto para a pessoa ({get('olha')} graus de erro)")
    row((get("acena") or 0) > 0.5, f"acena para quem chega ({get('acena')})")
    row(get("repouso") is not None and get("repouso")[0] == 0 and get("repouso")[1] >= 1 and get("repouso")[2:] == [True, True] and get("repousoCalmo") is True, f"longe ele para, e nada roda ({get('repouso')}; menos movimento: {get('repousoCalmo')})")
    t = get("dez") or [9, 9, "?"]
    row(abs(t[0]) <= 2 and t[1] == 0 and t[2] == "nada", f"dez vezes: nada se acumula ({t})")
    m = get("conta") or [9, 99, 0]
    row(m[0] < 2, f"a conta por quadro: {m[0]} ms em média, {m[1]} ms no pior, em {m[2]} quadros")
    errors = [q["text"][:240] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(JunkScene|JunkShop|Cutscenes|PanelKit|FX|Cheer|SceneKit)\]", q["text"])]
    errors = [e for e in errors if "Toward falhou" not in str(e)]  # o de propósito, da lição
    row(not errors, f"nenhum erro na Saída {errors[:6] if errors else ''}")
    return lines, bad


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    result = game_check.run_one("do Ferro-Velho", script, "240s")
    if result is None:
        return 1
    if "--cru" in sys.argv:
        with open(sys.argv[sys.argv.index("--cru") + 1], "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False)
    if "--dump" in sys.argv:
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump(result["shots"], f, ensure_ascii=False)
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
