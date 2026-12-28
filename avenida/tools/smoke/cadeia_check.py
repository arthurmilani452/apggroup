#!/usr/bin/env python3
"""
Confere a DELEGACIA DA AVENIDA (Config.Jail) num servidor do Roblox de verdade (Open Cloud), com o código de avenida/src.

    python3 avenida/tools/smoke/cadeia_check.py                 # confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/cadeia_check.py --dump ui.json  # também grava a árvore das telas (a foto de estudo é desenhada dela)
    python3 avenida/tools/smoke/cadeia_check.py --cru r.json    # guarda a resposta inteira do servidor
    python3 avenida/tools/smoke/cadeia_check.py --script        # só escreve o script

De ponta a ponta: o Game/Jail com o Carry, o Combat, o Escape e o Economy de verdade de um lado, e a tela (JailScene, JailScreen, Cutscenes, BodyAnim) do
outro, com um corpo R15 e um relógio de mentira. A pessoa leva cada tipo de malote, a polícia derruba, e ela escapa (com e sem erro), não consegue, desiste,
sai do jogo ou troca de corpo: em cada fim o dinheiro tem de estar num lugar só, e a tela tem de devolver a câmera, a luz, os botões e o corpo.
Não exercitado: o dedo num botão, o som e o desenho na tela de um aparelho de verdade. Nenhum dado de jogador é lido nem gravado.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import cenas_check  # noqa: E402
import game_check  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402

GAME = ("Analytics", "Economy", "Carry", "Combat", "Escape", "Jail")
OURS = ("Jail", "Cutscenes", "MugShot", "MalaModel")


def game_sources():
    """Os módulos da cadeia e tudo que eles pedem."""
    texts = dict(game_check.modules(game_check.GAME))
    seen, pending = set(), list(GAME) + ["Registry", "Pace"]
    while pending:
        name = pending.pop()
        if name not in seen:
            seen.add(name)
            pending.extend(game_check.game_requires(texts[name]))
    texts["Jail"] = screens_check.swap(texts["Jail"], "random = Random.new()", "random = Random.new(411)", "Jail")  # o mesmo sorteio em toda conferência
    return [(n, t) for n, t in sorted(texts.items()) if n in seen]


def client_source(name):
    text = screens_check.client_source(name)
    if name == "JailScene":
        text = screens_check.swap(text, 'ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Jail") :: RemoteEvent', "_G.Tela.Jail :: any", name)
    return text


DUMP = "local press = setmetatable({}, { __mode = \"k\" })\nlocal TextService = game:GetService(\"TextService\")\nlocal AssetIds = require(Shared.AssetIds)\n" + cenas_check._tree() + "\nout.shots = {}\n"


def build_script():
    main = game_check.read(game_check.MAIN)
    assert '"Jail"' in main, "o Main.server.luau não liga o Jail"
    names = screens_check.with_needs(("JailScene",))
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(game_sources()),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, client_source(n)) for n in names]),
        "local SHOTS = " + ("true" if "--dump" in sys.argv else "false"),
        game_check.default_data(),
        museum_check.HEAD.replace(', Workspace:FindFirstChild("BigHeists")', ""), DUMP, BODY, "return answer_(out)",
    ])


BODY = r"""
local ok, err = xpcall(function()
	local Config, JR, JA = require(Shared.Config), require(Shared.JailRules), require(Shared.JailActs)
	local J = Config.Jail
	local Lighting = game:GetService("Lighting")
	for name in table.clone(Config.Models) do Config.Models[name] = nil end -- as peças simples
	for _, name in { "Map", "Plots", "Shops", "Pedestrians" } do -- o lugar publicado sai da frente (só nesta sessão de teste)
		local old = Workspace:FindFirstChild(name)
		if old then old.Parent = nil end
	end
	-- a rua: um chão e três bueiros
	local map, sewers = Instance.new("Folder"), Instance.new("Folder")
	map.Name, sewers.Name, sewers.Parent, map.Parent = "Map", "Sewers", map, Workspace
	local floor = Instance.new("Part")
	floor.Name, floor.Anchored, floor.Size, floor.Position, floor.Parent = "Chao", true, Vector3.new(900, 1, 300), Vector3.new(300, -0.5, 0), map
	for i, x in { 40, 210, 380 } do
		local rim = Instance.new("Part")
		rim.Name, rim.Anchored, rim.Size, rim.Position, rim.Parent = "Bueiro" .. i, true, Vector3.new(4, 0.2, 4), Vector3.new(x, 0.1, 30), sewers
	end

	---------------------------------------------------------------------
	-- o servidor
	---------------------------------------------------------------------
	local clock = 1000
	local people, notes, logs, sent, everyone = {}, {}, {}, {}, {}
	local Registry = require(GameFolder.Registry)
	local rec = { FireClient = function() end, FireAllClients = function() end }
	local wire = { hear = nil, fn = nil } -- o fio entre o servidor e a tela
	Registry.Remotes = { Effect = rec, Alarm = rec, Notify = rec, State = rec,
		Event = { FireAllClients = function(_, kind, data) table.insert(everyone, { kind = kind, data = data }) end, FireClient = function(_, who, kind, data) table.insert(sent, { who = who, kind = kind, data = data }) end },
		Jail = { FireClient = function(_, who, kind, data)
			table.insert(sent, { who = who, kind = "Jail." .. kind, data = data })
			if wire.hear and who == wire.who then wire.hear(kind, data) end
		end, OnServerEvent = { Connect = function(_, fn) wire.fn = fn end } },
		NotifyPlayer = function(who, key) table.insert(notes, { who = who, key = key }) end, NotifyAll = function() end }
	Registry.Data = { Get = function(p) return p.profile end }
	Registry.RateLimit = { Allow = function() return true end }
	local lot = Instance.new("Model") -- a base dela, perto do segundo bueiro
	lot.WorldPivot, lot.Parent = CFrame.new(230, 0, 60), map
	Registry.Plots = { Of = function(p) return if p.plot then lot else nil end, Models = function() return {} end, OwnerOf = function() return nil end, HolderOf = function() return nil end, IsInside = function() return false end, IndexOf = function() return nil end }
	Registry.Ranking = { Earned = function() end }
	Registry.Store = { SpeedTimes = function() return 1 end, Has = function() return false end }
	local restored = {}
	Registry.Loot = { Restore = function(shop, slot, round) table.insert(restored, shop .. "/" .. slot .. "/" .. round) return true end }
	for _, name in { "Economy", "Carry", "Combat", "Escape", "Jail" } do
		Registry[name] = require(GameFolder[name])
	end
	local Economy, Carry, Combat, Escape, Jail = Registry.Economy, Registry.Carry, Registry.Combat, Registry.Escape, Registry.Jail
	Registry.Analytics = { Log = function(p, event, value, fields) table.insert(logs, { p = p, event = event, value = value, fields = fields }) end }
	Economy.Push = function() end
	Carry.PlayerOf = function(id) for _, p in people do if p.UserId == id and p.Parent then return p end end return nil end
	Jail.Now = function() return clock end
	Jail.Init()
	local want = "Dig" -- o desafio da vez
	JR.Pick = function() return want end

	local bones = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	local lastId = 700
	local function bodyAt(name, x)
		local body = bones:Clone()
		body.Name, body.Parent = name, Workspace
		body.HumanoidRootPart.Anchored = true
		body:PivotTo(CFrame.new(x, 3, 0) * CFrame.Angles(0, 1, 0))
		for k, v in { Stamina = 100, MaxStamina = 100, Knocked = false, Carrying = 0 } do body:SetAttribute(k, v) end
		return body
	end
	local function signal()
		local s = { list = {}, waiting = {} }
		function s:Connect(fn) local key = {} s.list[key] = fn return { Disconnect = function() s.list[key] = nil end } end
		s.Once = s.Connect
		function s:Fire(...) local asleep = s.waiting s.waiting = {} for _, fn in table.clone(s.list) do fn(...) end for _, thread in asleep do task.spawn(thread, ...) end end
		function s:Wait() table.insert(s.waiting, coroutine.running()) return coroutine.yield() end
		return s
	end
	local function person(name, x)
		lastId += 1
		local data = defaultData()
		data.Tutorial = Config.Tutorial.Steps + 1
		data.Stats.Delivered = 5
		local attrs = Instance.new("Folder")
		local p = { Name = name, DisplayName = name, UserId = lastId, Parent = Players, Character = bodyAt(name, x), CharacterRemoving = signal(), CharacterAdded = signal(), profile = { Data = data }, plot = true,
			GetAttribute = function(_, k) return attrs:GetAttribute(k) end, SetAttribute = function(_, k, v) attrs:SetAttribute(k, v) end,
			GetAttributeChangedSignal = function(_, k) return attrs:GetAttributeChangedSignal(k) end }
		table.insert(people, p)
		return p
	end
	local ana, vic = person("Ana", 100), person("Vic", 160)
	r.save = { ana.profile.Data.Jail.Escapes, ana.profile.Data.Jail.Tries, ana.profile.Data.Jail.Last }

	---------------------------------------------------------------------
	-- a tela dela
	---------------------------------------------------------------------
	local gui = Instance.new("Folder")
	gui.Name, gui.Parent = "TelaDaAna", game:GetService("StarterGui")
	ana.WaitForChild = function(_, name) return gui end
	ana.FindFirstChild = function(_, name) return if name == "PlayerGui" then gui else nil end
	ana.FindFirstChildOfClass = function(_, class) return if class == "PlayerGui" then gui else nil end
	local camera = Instance.new("Camera")
	camera.CameraType, camera.Parent = Enum.CameraType.Custom, Workspace
	Workspace.CurrentCamera = camera
	local STREET = CFrame.lookAt(Vector3.new(110, 9, 12), Vector3.new(100, 4, 0))
	camera.CFrame, camera.FieldOfView = STREET, 70
	local steps, binds, sounds = {}, {}, {}
	local hands = Enum.UserInputType.Touch
	local input = { TouchEnabled = true, KeyboardEnabled = false, MouseEnabled = false, GamepadEnabled = false, InputBegan = signal(), InputEnded = signal(), InputChanged = signal(), LastInputTypeChanged = signal(),
		GetFocusedTextBox = function() return nil end, GetLastInputType = function() return hands end, GetPropertyChangedSignal = function() return signal() end }
	local quiet = signal()
	_G.Tela = {
		Players = { LocalPlayer = ana, GetPlayers = function() return table.clone(people) end, PlayerAdded = signal(), PlayerRemoving = signal(),
			GetPlayerFromCharacter = function(_, m) for _, q in people do if q.Character == m then return q end end return nil end,
			GetPlayerByUserId = function(_, id) return Carry.PlayerOf(id) end },
		GuiService = { ReducedMotionEnabled = false, SelectedObject = nil, TouchControlsEnabled = true, GetGuiInset = function() return Vector2.new(0, 58) end, IsTenFootInterface = function() return false end, GetPropertyChangedSignal = function() return signal() end },
		UserInputService = input,
		RunService = { RenderStepped = signal(), Heartbeat = signal(), PreSimulation = signal(), PreRender = signal(), IsClient = function() return true end,
			BindToRenderStep = function(_, name, order, fn) steps[name] = { order, fn } end, UnbindFromRenderStep = function(_, name) steps[name] = nil end },
		ContextActionService = { BindActionAtPriority = function(_, name, fn, _, _, ...) binds[name] = { fn, { ... } } end, BindAction = function(_, name, fn) binds[name] = { fn, {} } end, UnbindAction = function(_, name) binds[name] = nil end },
		ProximityPromptService = { Enabled = true, PromptTriggered = signal(), PromptButtonHoldBegan = quiet, PromptButtonHoldEnded = quiet, PromptShown = quiet, PromptHidden = quiet },
		StarterGui = { SetCoreGuiEnabled = function() end },
		Buy = { InvokeServer = function() return true end }, Zone = 0,
		Jail = { OnClientEvent = { Connect = function(_, fn) wire.hear = fn end }, FireServer = function(_, ...) wire.fn(ana, ...) end },
	}
	wire.who = ana
	local M = makeFolder(ReplicatedStorage, "Tela", CLIENT_SOURCES)
	local UIKit = require(M.UIKit)
	local view = Vector2.new(812, 375)
	UIKit.viewport = function() return view end
	local realButton = UIKit.button
	UIKit.button = function(props, text, fn)
		local b, t = realButton(props, text, fn)
		press[b] = fn
		return b, t
	end
	local toasts = {}
	require(M.Skin).Enable()
	require(M.PanelKit).Init(gui, function(text) table.insert(toasts, text) end)
	require(Shared.Locale).Set("pt")
	local FX, BodyAnim, Cutscenes, Scene, ZoneLight = require(M.FX), require(M.BodyAnim), require(M.Cutscenes), require(M.JailScene), require(M.ZoneLight)
	FX.Sound = function(name) table.insert(sounds, name) end
	local hud = Instance.new("ScreenGui") -- a tela do jogo por baixo
	hud.Name, hud.Parent = "AvenidaHud", gui
	Scene.Now = function() return clock end
	Scene.Start()

	-- a luz da rua, para ver se volta igual
	local function lightNow()
		local list = {}
		for _, pair in { { Lighting, { "Ambient", "OutdoorAmbient", "Brightness", "ColorShift_Top" } }, { Lighting:FindFirstChildWhichIsA("Atmosphere"), { "Density", "Haze", "Color" } },
			{ Lighting:FindFirstChildWhichIsA("ColorCorrectionEffect"), { "TintColor", "Saturation", "Contrast" } }, { Lighting:FindFirstChildWhichIsA("BloomEffect"), { "Intensity" } } } do
			for _, key in if pair[1] then pair[2] else {} do table.insert(list, tostring((pair[1] :: any)[key])) end
		end
		return table.concat(list, "|")
	end

	-- um quadro do jogo: o servidor, a mão e a tela
	local DT = 1 / 30
	local frames, worst, spent = 0, 0, 0
	local function frame(hand)
		clock += DT
		Jail.Step(clock)
		if hand then hand() end
		local t0 = os.clock()
		local order = {}
		for _, step in steps do table.insert(order, step) end
		table.sort(order, function(a, b) return a[1] < b[1] end)
		for _, step in order do step[2](DT) end
		_G.Tela.RunService.RenderStepped:Fire(DT)
		_G.Tela.RunService.PreSimulation:Fire(DT)
		local took = os.clock() - t0
		frames, spent, worst = frames + 1, spent + took, math.max(worst, took)
	end

	---------------------------------------------------------------------
	-- as mãos: quem joga olha só o que a tela mostra (o estado do JailRules)
	---------------------------------------------------------------------
	local game_ = nil :: any -- { round, start, taps }
	local function last(kind) for i = #sent, 1, -1 do if sent[i].who == ana and sent[i].kind == kind then return sent[i].data end end return nil end
	local function told(kind) local n = 0 for _, e in sent do if e.who == ana and e.kind == kind then n += 1 end end return n end
	local function touch(down)
		local at = clock - game_.start
		if JR.Accept(game_.round, game_.taps, at, down, at) then table.insert(game_.taps, { At = at, Down = down }) end
		Scene.Press(down)
	end
	local function player_(sloppy, top) -- sloppy = erra uma vez antes de jogar direito; top = até onde deixa o barulho subir
		local lastTap, erred = -1, not sloppy
		return function()
			local t = clock - game_.start
			if t < 2 * DT or t > game_.round.Seconds then return end -- o botão só vale depois que o relógio da tela anda
			local s = JR.Play(game_.round, game_.taps, t)
			if s.Won then return end
			erred = erred or s.Errors > 0
			local kind = game_.round.Kind
			if kind == "Dig" then
				if s.Ring and (t >= s.Ring.To - DT / 2 or (not erred and t > s.Ring.From + 0.2)) then touch(true) end
			elseif kind == "Saw" then
				if t >= s.Stuck and t - lastTap >= 0.09 and (s.Noise + J.Saw.Up * J.Saw.Grain[2] < (top or 0.98) or not erred) then lastTap = t touch(true) end
			else
				local tap = game_.taps[#game_.taps]
				local down = tap ~= nil and tap.Down
				local hold = (s.Eye == "Shut" or not erred) and not s.Caught
				if down and not s.Holding then touch(false) elseif hold ~= down then touch(hold) end
			end
		end
	end

	-- prende: o malote nas costas, a pancada da polícia
	local function arrest(bag, over)
		ana.profile.Data.Jail.Tries = over and over.tries or 3
		ana.profile.Data.Jail.Escapes = over and over.escapes or ana.profile.Data.Jail.Escapes
		if ana.Character:GetAttribute("Knocked") == true then Combat.Rise(ana) end
		Escape.Reveal(ana) -- o sumiço da vez passada não conta nesta
		ana.Character.HumanoidRootPart.Anchored = true
		ana.Character:PivotTo(CFrame.new(100, 3, 0) * CFrame.Angles(0, 1, 0))
		local gave = Carry.Give(ana, bag)
		sent, everyone, notes, sounds = {}, {}, {}, {}
		Combat.Knock(ana, "police")
		local data = last("Jail.In")
		if data then game_ = { round = JR.New(data.Kind, data.Seed, data.Easy, data.Seconds), start = data.Start, taps = {} } end
		return gave and data ~= nil and Jail.IsJailed(ana) and not Carry.IsCarrying(ana)
	end
	local function until_(done, hand, limit)
		local left = (limit or 40) / DT
		while left > 0 and not done() do
			frame(hand)
			left -= 1
			if left % 60 == 0 then task.wait() end
		end
		return left > 0
	end
	local function free() return not Jail.IsJailed(ana) end
	local function drops() local n = 0 for _, d in Workspace:GetDescendants() do if d.Name == "DroppedMalote" or (d:IsA("Model") and d:GetAttribute("DroppedMalote")) then n += 1 end end local f = Workspace:FindFirstChild("Drops") return n + (if f then #f:GetChildren() else 0) end
	local function bagOf(p) local m = Carry.Get(p) return m and { Kind = m.Kind, Amount = m.Amount, Escaped = m.Escaped == true, Mala = m.Mala, Item = m.Item, Plain = m.Plain == true, ShopId = m.ShopId } or nil end
	-- a tela voltou inteira?
	local street = lightNow()
	local function tidyScreen()
		local bad = {}
		if Scene.Busy() then table.insert(bad, "a cena continua") end
		if camera.CameraType ~= Enum.CameraType.Custom then table.insert(bad, "a câmera " .. camera.CameraType.Name) end
		if lightNow() ~= street then table.insert(bad, "a luz " .. lightNow() .. " era " .. street) end
		if math.abs(Lighting.ClockTime - ZoneLight.CycleClock()) > 0.05 then table.insert(bad, "a hora do dia") end
		if next(binds) then table.insert(bad, "a tecla presa") end
		if not _G.Tela.GuiService.TouchControlsEnabled or not _G.Tela.ProximityPromptService.Enabled then table.insert(bad, "os controles") end
		if ana:GetAttribute("HandsBusy") ~= nil then table.insert(bad, "as mãos") end
		if BodyAnim.Taken(ana.Character) then table.insert(bad, "o corpo") end
		if not hud.Enabled then table.insert(bad, "o HUD") end
		if gui:FindFirstChild("AvenidaCadeia") then table.insert(bad, "os botões") end
		if Cutscenes.Busy() then table.insert(bad, "o cinema") end
		for name in steps do if string.find(name, "Cadeia") then table.insert(bad, name) end end
		return if #bad == 0 then true else table.concat(bad, ", ")
	end
	local function settle() -- os últimos quadros da câmera
		for _ = 1, 40 do frame() end
		task.wait(0.4)
		frame()
	end
	local function where() local p = ana.Character.HumanoidRootPart.Position return { math.round(p.X), math.round(p.Y), math.round(p.Z) } end

	---------------------------------------------------------------------
	-- 1) cada desafio, com cada malote e cada fim
	---------------------------------------------------------------------
	local BAGS = {
		cofre = function() vic.profile.Data.Vault, vic.profile.Data.Wallet = 500, 0 return { Kind = "invasion", Amount = 1000, VictimId = vic.UserId } end,
		vitrine = function() return { Kind = "loot", Amount = 901, ShopId = "Pastelaria", Item = "Coxinha", Rarity = "Raro", Slot = 2, Round = 7 } end,
		loja = function() return { Kind = "shop", Amount = 600, ShopId = "Pastelaria" } end,
		mala = function() return { Kind = "shop", Amount = 600, ShopId = "Pastelaria", Mala = "Rara", MalaFor = ana.UserId, PickedAt = os.clock() } end,
	}
	local ENDS = {
		limpa = function() return until_(free, player_(false)) end,
		escapou = function() return until_(free, player_(true)) end,
		falhou = function() return until_(free, nil) end,
		desistiu = function() until_(function() return clock > game_.start + 2 end) Scene.Quit() return until_(free, nil) end,
		solta = function() until_(function() return clock > game_.start + 1 end) return Jail.Free(ana) and until_(free, nil) end,
	}
	r.cases = {}
	for _, case in { { "Dig", "cofre", "limpa" }, { "Dig", "vitrine", "escapou" }, { "Dig", "loja", "falhou" }, { "Saw", "cofre", "escapou" }, { "Saw", "mala", "limpa" }, { "Saw", "vitrine", "desistiu" },
		{ "Key", "loja", "limpa" }, { "Key", "cofre", "falhou" }, { "Key", "mala", "escapou" }, { "Key", "vitrine", "solta" }, { "Dig", "mala", "desistiu" } } do
		want = case[1]
		restored, logs = {}, {}
		Carry.OnPlayerRemoving(ana)
		ana.Character:SetAttribute("Carrying", 0)
		local before = ana.profile.Data.Jail.Escapes
		local row = { kind = case[1], bag = case[2], how = case[3], jailed = arrest(BAGS[case[2]](), { escapes = before }) }
		row.seize = { knocked = ana.Character:GetAttribute("Knocked") == true, flag = ana.Character:GetAttribute("Jailed") == true, jail = last("Knocked") and last("Knocked").jail == true, carry = ana.Character:GetAttribute("Carrying") }
		local lit = false
		row.ended = ENDS[case[3]]()
		row.bagNow, row.vault, row.restored, row.drops = bagOf(ana), vic.profile.Data.Vault + vic.profile.Data.Wallet, restored, drops()
		row.escapes = ana.profile.Data.Jail.Escapes - before
		row.at, row.flag, row.knocked, row.anchored = where(), ana.Character:GetAttribute("Jailed"), ana.Character:GetAttribute("Knocked"), ana.Character.HumanoidRootPart.Anchored
		row.hidden = Escape.StateOf(ana) == true
		row.log = {}
		for _, one in logs do if one.event == J.Event then table.insert(row.log, one.value .. ":" .. tostring(one.fields.how)) end end
		local mine = JR.Play(game_.round, game_.taps, game_.round.Seconds)
		row.mine = { won = mine.Won, errors = mine.Errors, count = mine.Count, taps = #game_.taps, easy = game_.round.Easy }
		row.fixes, row.rise = told("Jail.Fix"), 0
		for _, e in everyone do if e.kind == "EscapeAnim" and e.data.Kind == "SewerOut" then row.rise += 1 end end
		settle()
		row.screen = tidyScreen()
		row.sounds = #sounds
		row.toast = toasts[#toasts]
		table.insert(r.cases, row)
	end

	-- 2) o malote que já veio de uma fuga não prende de novo: aí é como sempre
	want = "Dig"
	Carry.OnPlayerRemoving(ana)
	arrest(BAGS.cofre())
	until_(free, player_(false))
	settle()
	sent = {}
	Combat.Knock(ana, "police")
	r.again = { jailed = Jail.IsJailed(ana), told = told("Jail.In"), bag = bagOf(ana), vault = vic.profile.Data.Vault + vic.profile.Data.Wallet, jail = last("Knocked").jail == nil }

	-- 3) saiu do jogo no meio; a vítima fora do servidor; o corpo trocado no meio
	arrest(BAGS.cofre())
	until_(function() return clock > game_.start + 3 end, player_(false))
	Carry.OnPlayerRemoving(ana) Jail.OnPlayerRemoving(ana)
	r.left = { jailed = Jail.IsJailed(ana), vault = vic.profile.Data.Vault + vic.profile.Data.Wallet, bag = bagOf(ana) }
	until_(function() return false end, nil, 1)
	arrest(BAGS.cofre())
	vic.Parent = nil
	until_(free, player_(false))
	r.gone = { bag = bagOf(ana), vault = vic.profile.Data.Vault + vic.profile.Data.Wallet }
	vic.Parent = Players
	settle()
	Carry.OnPlayerRemoving(ana)
	arrest(BAGS.cofre())
	until_(function() return clock > game_.start + 2 end, player_(false))
	local old = ana.Character
	ana.Character = bodyAt("Ana2", 100)
	until_(free, nil, 5)
	settle()
	old:Destroy()
	r.swapped = { jailed = Jail.IsJailed(ana), bag = bagOf(ana), vault = vic.profile.Data.Vault + vic.profile.Data.Wallet, screen = tidyScreen(), flag = ana.Character:GetAttribute("Jailed") }

	-- 4) toques que ninguém dá: o servidor recusa e nada anda
	want = "Saw"
	arrest(BAGS.loja())
	until_(function() return clock > game_.start + 1 end)
	local id = last("Jail.In").Id
	local now = clock - game_.start
	for _, at in { 0 / 0, now + 5, -1, "1", 1e9 } do wire.fn(ana, "Tap", id, at, true) end
	for k = 0, 40 do wire.fn(ana, "Tap", id, now - 0.4 + k * 0.01, true) end
	r.cheat = { fixes = told("Jail.Fix"), jailed = Jail.IsJailed(ana) }
	wire.fn(ana, "Tap", id + 1, now, true)
	wire.fn(ana, "Ganhei", id)
	r.cheat.still = Jail.IsJailed(ana)
	Scene.Quit()
	until_(free, nil)
	settle()

	-- 5) quem não vai preso: o segurança da loja, a pessoa no tutorial
	Carry.OnPlayerRemoving(ana)
	Combat.Rise(ana)
	Carry.Give(ana, BAGS.loja())
	sent = {}
	Combat.Knock(ana, "guard")
	r.guard = { jailed = Jail.IsJailed(ana), told = told("Jail.In") }
	Combat.Rise(ana)
	ana.profile.Data.Stats.Delivered = 0
	Carry.Give(ana, BAGS.loja())
	Combat.Knock(ana, "police")
	r.learning = { jailed = Jail.IsJailed(ana), told = told("Jail.In") }
	ana.profile.Data.Stats.Delivered = 5
	Combat.Rise(ana)

	-- 6) menos movimento e gráficos leves, com a colher de diamante: a mesma cena até o fim
	ana:SetAttribute("LessMotion", true) ana:SetAttribute("LowGfx", true)
	want = "Key"
	arrest(BAGS.loja(), { escapes = 41 })
	r.calm = { until_(free, player_(true)), bagOf(ana) }
	settle()
	r.calm[3] = tidyScreen()
	ana:SetAttribute("LessMotion", nil) ana:SetAttribute("LowGfx", nil)
	r.frames = { n = frames, mean = spent / frames * 1000, worst = worst * 1000 }

	-- 6b) a quinta fuga: a Colher de Ferro nasce na hora
	want = "Dig"
	table.clear(toasts)
	Carry.OnPlayerRemoving(ana)
	for _ = 1, 50 do if gui:FindFirstChild("SceneFuga") then task.wait(0.1) end end -- os letreiros de antes já saíram
	arrest(BAGS.loja(), { escapes = 4 })
	r.spoon = { ended = until_(free, player_(false)), escapes = ana.profile.Data.Jail.Escapes }
	do
		local paper = 0
		for _, d in gui:GetDescendants() do
			if d.Name == "Next" and d:IsA("TextLabel") then r.spoon.next = d.Text end
			if d:IsA("Frame") and d:FindFirstAncestor("SceneFuga") then paper += 1 end
		end
		r.spoon.paper = paper
		settle()
		r.spoon.screen = tidyScreen()
		task.wait(2.4)
		r.spoon.toast = table.concat(toasts, " / ")
	end

	-- 7) a cela desmonta sozinha
	Carry.OnPlayerRemoving(ana)
	task.wait(J.Fold + 0.5)
	r.folders = 0
	for _, d in Workspace:GetChildren() do if d.Name == "CadeiaCena" then r.folders += 1 end end

	-- 8) as fotos: a tela de cada desafio no celular e no computador
	if SHOTS then
		for _, size in { { "cel", 812, 375, Enum.UserInputType.Touch }, { "pc", 1280, 720, Enum.UserInputType.Keyboard } } do
			view, hands = Vector2.new(size[2], size[3]), size[4]
			local ear = 0
			for _, one in {
				{ "Dig", function(s, t) return s.Count >= 3 and s.Ring ~= nil and s.Ring.To - t < 0.45 and s.Ring.To - t > 0.2 end, 3, 3 }, -- o anel fechando
				{ "Saw", function(s) return s.Count >= 1 and s.Part > 0.4 and s.Noise > 0.35 and s.Noise < 0.6 end, 12, 3 },
				{ "Key", function(s, t) if s.Eye ~= "Ear" then ear = t end return s.Reach > 0.3 and t - ear > 0.3 end, 6, 0 }, -- a orelha em pé
			} do
				want = one[1]
				Carry.OnPlayerRemoving(ana)
				arrest({ Kind = "shop", Amount = 2480, ShopId = "Pastelaria" }, { escapes = one[3], tries = one[4] })
				until_(function() local t = clock - game_.start return t > 0 and one[2](JR.Play(game_.round, game_.taps, t), t) end, player_(false, 0.62), 14)
				task.wait(0.5)
				frame()
				local g = gui.AvenidaCadeia
				out.shots[size[1] .. "_" .. one[1]] = { w = size[2], h = size[3], lang = "pt", tree = round(dump(g)), t = clock - game_.start, seed = game_.round.Seed, taps = game_.taps, seconds = game_.round.Seconds, escapes = one[3], easy = game_.round.Easy }
				until_(function() return ana.Character:GetAttribute("Jailed") ~= true or last("Jail.Rise") ~= nil end, player_(false))
				task.wait(0.5)
				frame()
				local word = gui:FindFirstChild("SceneFuga")
				if word then out.shots[size[1] .. "_Fuga" .. one[1]] = { w = size[2], h = size[3], lang = "pt", tree = round(dump(word)) } end
				until_(free, nil)
				settle()
			end
		end
	end
	r.done = true
end, function(e) return tostring(e) .. "\n" .. debug.traceback() end)
if not ok then r.error = err end
"""


def check(result):
    r, lines, bad = result["r"], [], 0

    def row(ok, text):
        nonlocal bad
        lines.append(("ok    " if ok else "FALHOU ") + text)
        bad += 0 if ok else 1

    if r.get("error"):
        row(False, "a conferência parou: " + r["error"])
    row(r.get("save") == [0, 0, ""], f"save novo: Jail = Escapes 0, Tries 0, Last vazio ({r.get('save')})")
    home = [210, 30]  # o bueiro mais perto da base
    for c in r.get("cases", []):
        name = f"{c['kind']} / {c['bag']} / {c['how']}"
        won = c["how"] in ("limpa", "escapou", "solta")
        s = c["seize"]
        row(c["jailed"] and s["knocked"] and s["flag"] and s["jail"] and s["carry"] == 0, f"{name}: a polícia derrubou, o malote ficou apreendido e a pessoa foi para a cela")
        total = {"cofre": 1000, "vitrine": 901, "loja": 600, "mala": 600}[c["bag"]]
        mine = int(total * (0.6 if c["how"] == "limpa" else 0.5))
        bag = c.get("bagNow")
        if won:
            good = bag and abs(bag["Amount"] - mine) <= 1 and bag["Escaped"] and (bag.get("Mala") == ("Rara" if c["bag"] == "mala" else None)) and not (c["bag"] == "vitrine" and (bag["Kind"] != "shop" or bag.get("Item") or not bag["Plain"]))
            row(bool(good), f"{name}: saiu com {mine} de {total} nas costas ({bag})")
            if c["bag"] == "cofre":
                row(bag and c["vault"] == 500 + 1000 - bag["Amount"], f"{name}: o resto voltou para o cofre da vítima ({c['vault']})")
        else:
            row(bag is None, f"{name}: ficou sem o malote ({bag})")
            if c["bag"] == "cofre":
                row(c["vault"] == 1500, f"{name}: o cofre da vítima voltou inteiro ({c['vault']})")
        if c["bag"] == "vitrine":
            row(c["restored"] == ["Pastelaria/2/7"], f"{name}: o item voltou para a vitrine uma vez só ({c['restored']})")
        row(c["drops"] == 0, f"{name}: nenhum malote no chão ({c['drops']})")
        row(c["escapes"] == (1 if c["how"] in ("limpa", "escapou") else 0), f"{name}: contou {c['escapes']} fuga")
        row(c["ended"] and not c.get("flag") and c.get("knocked") is not True and not c["anchored"], f"{name}: acabou solta e em pé")
        at = c["at"]
        row(([at[0], at[2]] == home) if won else (at[0] == 100 and at[2] == 0), f"{name}: voltou no lugar certo ({at})")
        row(c["hidden"] == won, f"{name}: 6 s sem a polícia ver só para quem fugiu ({c['hidden']})")
        row(c["rise"] == (1 if won else 0), f"{name}: a tampa do bueiro pula para quem está perto ({c['rise']})")
        how = {"limpa": "1:clean", "escapou": "1:escaped", "solta": "1:bail", "falhou": "0:failed", "desistiu": "0:quit"}[c["how"]]
        row(c["log"] == [how], f"{name}: um registro só ({c['log']})")
        row(c["fixes"] == 0, f"{name}: nenhum toque honesto recusado ({c['fixes']})")
        row(c["screen"] is True, f"{name}: a tela devolveu tudo ({c['screen']})")
        row(c["sounds"] > 3, f"{name}: {c['sounds']} sons pedidos ({c.get('mine')})")
    row(len(r.get("cases", [])) == 11, f"{len(r.get('cases', []))} casos de ponta a ponta")
    a = r.get("again") or {}
    row(a.get("jailed") is False and a.get("told") == 0 and not a.get("bag") and a.get("vault") == 1500 and a.get("jail"), f"malote de fuga não prende de novo: volta inteiro para a vítima ({a})")
    v = r.get("left") or {}
    row(v.get("jailed") is False and v.get("vault") == 1500 and not v.get("bag"), f"saiu do jogo no meio: a vítima recebe tudo ({v})")
    g = r.get("gone") or {}
    row(bool(g.get("bag")) and g["bag"]["Amount"] == 600 and g.get("vault") == 500, f"a vítima fora do servidor: a parte dela se perde, nada é criado ({g})")
    w = r.get("swapped") or {}
    row(w.get("jailed") is False and not w.get("bag") and w.get("vault") == 1500 and w.get("screen") is True and not w.get("flag"), f"corpo trocado no meio: tudo volta para a vítima e a tela solta ({w})")
    c = r.get("cheat") or {}
    row(c.get("fixes", 0) >= 30 and c.get("jailed") and c.get("still"), f"toques impossíveis recusados ({c})")
    row(r.get("guard") == {"jailed": False, "told": 0} and r.get("learning") == {"jailed": False, "told": 0}, f"segurança de loja e quem ainda não entregou nada: não vão presos ({r.get('guard')}, {r.get('learning')})")
    k = (r.get("calm") or []) + [None, None, None]
    row(k[0] is True and bool(k[1]) and k[2] is True, f"menos movimento e gráficos leves: a mesma fuga ({k})")
    n = r.get("spoon") or {}
    row(n.get("ended") is True and n.get("escapes") == 5 and "FERRO" in (n.get("toast") or "") and "10" in (n.get("next") or "") and n.get("paper", 0) > 20 and n.get("screen") is True,
        f"a quinta fuga dá a Colher de Ferro, com confete e o próximo prêmio à vista ({n})")
    row(r.get("folders") == 0, f"a cela desmontou sozinha ({r.get('folders')} sobraram)")
    f = r.get("frames") or {}
    row(bool(f) and f["mean"] < 8, f"a tela gasta {f.get('mean', 0):.2f} ms por quadro (pior {f.get('worst', 0):.1f}, montando a cela), em {f.get('n')} quadros")
    logs = [x for x in result["logs"] if x["kind"] == "MessageError" or any(t in x["text"] for t in OURS)]
    row(not logs, f"Output sem erro ({len(result['logs'])} linhas) " + " | ".join(x["text"][:300] for x in logs[:8]))
    row(r.get("done") is True, "chegou até o fim")
    return lines, bad


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    lines, over = game_check.sized([("da cadeia", script)])
    print("\n".join(lines))
    if over:
        return 1
    result = game_check.run_one("da cadeia", script, "240s")
    if result is None:
        return 1
    if "--dump" in sys.argv:
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump({"shots": result.get("shots") or {}}, f, ensure_ascii=False)
    if "--cru" in sys.argv:  # a resposta inteira, para procurar um erro
        with open(sys.argv[sys.argv.index("--cru") + 1], "w", encoding="utf-8") as f:
            json.dump({"r": result["r"], "logs": result["logs"]}, f, ensure_ascii=False, indent=1)
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
