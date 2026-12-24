#!/usr/bin/env python3
"""
Confere as portas trancadas por pistões (Config.Hacker) de ponta a ponta num servidor do Roblox de verdade, no mapa publicado: o Hacker e o
ShopDoors (servidor) e o HackGame, o HackScreen e o LockFX (tela) de avenida/src ligados um no outro. A tranca (DoorLock) é montada pelo gerador.

    python3 avenida/tools/smoke/hacker_check.py                 # confere
    python3 avenida/tools/smoke/hacker_check.py --dump <a.json> # também grava as telas, para desenhar as fotos
    python3 avenida/tools/smoke/hacker_check.py --script        # só escreve o script

Dublês: dois jogadores (atributos e PlayerGui), o save, o malote e o alarme das lojas; o toque no E da porta chama a função que o ShopDoors
ligou. O boneco não anda sozinho: a posição dele é posta pelo teste. Quem "joga" responde pela conta do HackRules, como uma pessoa que acerta.
Não exercitado: o dedo num botão, um celular, o som ouvido e a rede de verdade entre a tela e o servidor.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402

MODULES = ("UISound", "Skin", "UIKit", "Toy", "Juice", "BodyAnim", "FX", "PromptFilter", "MuseumScreen", "HackScreen", "HackGame", "LockFX")


def locks():
    """A tranca de cada loja, montada agora pelo gerador: {ShopId: Inst}."""
    sys.path.insert(0, os.path.join(game_check.AVENIDA, "builder"))
    import common
    import doorlock
    import shops

    state, out = common.RNG.getstate(), {}
    try:
        for k, sid in enumerate(common.SHOPS):
            if sid in doorlock.LOCKS:
                common.reseed(300 + k)
                out[sid] = shops.build_shop(sid).find("DoorLock")
    finally:
        common.RNG.setstate(state)
    return out


def client_source(name):
    text = screens_check.client_source(name)
    if name == "HackGame":
        text = screens_check.swap(text, 'ReplicatedStorage:WaitForChild("Remotes")', "(_G.Tela.Remotes :: any)", name)
        text = screens_check.swap(text, 'game:GetService("StarterGui")', "(_G.Tela.StarterGui :: any)", name)
    return text


def game_sources():
    out = []
    for name, text in game_check.modules(game_check.GAME):
        if name in ("ShopDoors", "Hacker"):
            text = screens_check.swap(text, 'game:GetService("Players")', "(_G.Servidor.Players :: any)", name)
        if name == "ShopDoors":
            text = screens_check.swap(text, "door.prompt.Triggered:Connect(function(player: Player)", "_G.Servidor.Prompt(id, function(player: any)", name)
        if name in ("ShopDoors", "Hacker", "Registry", "RateLimit"):
            out.append((name, text))
    return out


def dumper():
    """O desenho da tela em JSON: o mesmo código do screens_check."""
    text = game_check.read(os.path.join(HERE, "screens_check.py"))
    return text[text.index("local images = {}\nfor name, id in AssetIds"):text.index("local panels = playerGui.AvenidaPanels")]


def build_script():
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(game_sources()),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, client_source(n)) for n in MODULES]),
        "local LOCKS = {\n" + "".join(f"\t[{json.dumps(sid)}] = {game_check.lua_inst(lock)},\n" for sid, lock in locks().items()) + "}",
        "local DUMP = " + ("true" if "--dump" in sys.argv else "false"),
        museum_check.HEAD, museum_check.build_node_source(), BODY.replace("--@DUMPER", dumper()),
    ])


BODY = r"""
local function signal()
	local s = { list = {} }
	function s:Connect(fn)
		local key = {}
		s.list[key] = fn
		return { Disconnect = function() s.list[key] = nil end }
	end
	s.Once = s.Connect
	function s:Fire(...) for _, fn in table.clone(s.list) do fn(...) end end
	function s:Count() local n = 0 for _ in s.list do n += 1 end return n end
	return s
end
local RealRun = game:GetService("RunService")
local TextService = game:GetService("TextService")
local playerGui = Instance.new("Folder")
playerGui.Name, playerGui.Parent = "FakePlayerGui", game:GetService("StarterGui")
local place = Instance.new("Folder")
place.Name, place.Parent = "HackerStage", Workspace
local function fakePlayer(name, id)
	local body = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	body.Name = name
	body.HumanoidRootPart.Anchored = true
	body.Parent = place
	local attributes = Instance.new("Folder")
	return {
		Character = body, UserId = id, Name = name, Parent = true, CharacterAdded = signal(), CharacterRemoving = signal(), Bag = false,
		GetAttribute = function(_, k) return attributes:GetAttribute(k) end,
		SetAttribute = function(_, k, v) attributes:SetAttribute(k, v) end,
		GetAttributeChangedSignal = function(_, k) return attributes:GetAttributeChangedSignal(k) end,
		WaitForChild = function() return playerGui end, FindFirstChild = function() return playerGui end, FindFirstChildOfClass = function() return playerGui end,
	}
end
local me, friend = fakePlayer("Ladrao", 1), fakePlayer("Amigo", 2)
local pre, sim, press = signal(), signal(), {}
local sent, binds, core = {}, {}, { on = true }
local HackGame, Hacker
local eventFn = nil
_G.Tela = {
	Players = { LocalPlayer = me, GetPlayers = function() return { me, friend } end, PlayerAdded = signal(), PlayerRemoving = signal(), GetPlayerFromCharacter = function(_, c) return if c == me.Character then me else nil end },
	GuiService = { ReducedMotionEnabled = false, GetGuiInset = function() return Vector2.new(0, 58) end, IsTenFootInterface = function() return false end, GetPropertyChangedSignal = function() return signal() end },
	UserInputService = { TouchEnabled = true, KeyboardEnabled = false, MouseEnabled = false, GamepadEnabled = false, PreferredInput = Enum.PreferredInput.Touch, InputBegan = signal(), InputEnded = signal(), InputChanged = signal(), LastInputTypeChanged = signal(),
		GetLastInputType = function() return Enum.UserInputType.Touch end, GetPropertyChangedSignal = function() return signal() end, GetFocusedTextBox = function() return nil end },
	RunService = { Heartbeat = RealRun.Heartbeat, RenderStepped = pre, PreRender = pre, PreSimulation = sim, IsClient = function() return true end, BindToRenderStep = function() end, UnbindFromRenderStep = function() end },
	ContextActionService = { BindActionAtPriority = function(_, name, fn) binds[name] = fn end, BindAction = function(_, name, fn) binds[name] = fn end, UnbindAction = function(_, name) binds[name] = nil end },
	ProximityPromptService = { Enabled = true, PromptTriggered = signal(), PromptButtonHoldBegan = signal(), PromptButtonHoldEnded = signal() },
	StarterGui = { GetCoreGuiEnabled = function() return core.on end, SetCoreGuiEnabled = function(_, _, on) core.on = on end },
	Remotes = { WaitForChild = function(self, name) return self[name] end,
		HackKey = { FireServer = function(_, id, step, a, b) table.insert(sent, { id, step }) Hacker.Answer(me, id, step, a, b) end },
		Event = { OnClientEvent = { Connect = function(_, fn) eventFn = fn end } } },
}
local prompts = {}
_G.Servidor = { Players = { GetPlayers = function() return { me, friend } end, PlayerAdded = signal(), PlayerRemoving = signal() }, Prompt = function(id, fn) prompts[id] = fn end }
local oldCamera = Workspace.CurrentCamera
local camera = Instance.new("Camera")
camera.Parent = place
Workspace.CurrentCamera = camera

local pump
local ok, err = xpcall(function()
	for id, node in LOCKS do
		local old = Workspace.Shops[id]:FindFirstChild("DoorLock")
		if old then old:Destroy() end
		buildNode(node, Workspace.Shops[id])
	end
	local Client = makeFolder(ReplicatedStorage, "ClientCheck", CLIENT_SOURCES)
	local Config, Rules, Locale, AssetIds = require(Shared.Config), require(Shared.HackRules), require(Shared.Locale), require(Shared.AssetIds)
	local H = Config.Hacker
	Locale.Set("pt")
	require(Client.Skin).Enable()
	local UIKit, FX, PromptFilter = require(Client.UIKit), require(Client.FX), require(Client.PromptFilter)
	local view = Vector2.new(1280, 720)
	UIKit.viewport = function() return view end
	local realButton = UIKit.button
	UIKit.button = function(props, text, fn) local b, t = realButton(props, text, fn) press[b] = true return b, t end
	local heard, puffs = {}, 0
	local realSound, realPuff = FX.Sound, FX.Puff
	FX.Sound = function(name, ...) table.insert(heard, name) return realSound(name, ...) end
	FX.Puff = function(...) puffs += 1 return realPuff(...) end
	local function heardOf(name) local n = 0 for _, h in heard do if h == name then n += 1 end end return n end

	-- o servidor de verdade, com dublês em volta
	local alarms, told, events = {}, {}, { [me] = {}, [friend] = {} }
	local robbed = {}
	local Registry = require(GameFolder.Registry)
	Registry.Data = { Get = function() return { Data = { Stats = { ShopsRobbed = robbed } } } end }
	Registry.Carry = { IsCarrying = function(p) return p.Bag end }
	Registry.Shops = { StartAlarm = function(id) alarms[id] = (alarms[id] or 0) + 1 end }
	Registry.RateLimit = require(GameFolder.RateLimit)
	Registry.Remotes = { HackKey = { OnServerEvent = signal() }, NotifyPlayer = function(p, key) table.insert(told, p.Name .. " " .. key) end,
		Event = { FireClient = function(_, p, kind, data) table.insert(events[p], { kind, data }) if p == me and eventFn then eventFn(kind, data) end end } }
	local ShopDoors = require(GameFolder.ShopDoors)
	Hacker = require(GameFolder.Hacker)
	Registry.ShopDoors, Registry.Hacker = ShopDoors, Hacker
	ShopDoors.Init()
	Hacker.Init()
	local clock = function() return Workspace:GetServerTimeNow() end

	-- quem fica onde: (u de lado, w para a rua)
	local function centerOf(id) return Workspace.Shops[id].FrontDoor.Center end
	local function put(p, id, u, w)
		local c = centerOf(id)
		local at = c.Position + c.CFrame.RightVector * u + c.CFrame.LookVector * w
		p.Character.HumanoidRootPart.CFrame = CFrame.lookAt(at, at - c.CFrame.LookVector)
	end
	local function lock(id) return Workspace.Shops[id]:GetAttribute("Lock"), Workspace.Shops[id]:GetAttribute("LockOpen") end
	local function until_(limit, fn) local t0 = os.clock() while not fn() do if os.clock() - t0 > limit then return false end task.wait() end return true end
	put(me, "Posto", 0, 40) put(friend, "Posto", 0, 60)

	-- um caixa e uma vitrine de mentira em cada loja: o servidor de verdade é quem põe os prompts, e aqui ele não roda
	local register = {}
	for id in H.Shops do
		local part = Instance.new("Part")
		part.Anchored, part.Transparency, part.CanCollide, part.CFrame = true, 1, false, centerOf(id).CFrame * CFrame.new(0, 0, 30)
		part:SetAttribute("ShopId", id)
		local prompt = Instance.new("ProximityPrompt")
		prompt:SetAttribute("For", "All") prompt:SetAttribute("ActionKey", "PROMPT_ROB")
		prompt.Parent = part
		part.Parent = Workspace.Shops[id]
		local item = Instance.new("Model")
		item.Name = "LootItem"
		local box = part:Clone()
		box:SetAttribute("ShopId", nil)
		box.Parent = item
		item.Parent = Workspace.Shops[id]
		register[id] = { prompt, box:FindFirstChildOfClass("ProximityPrompt") }
	end
	PromptFilter.Start()
	require(Client.BodyAnim).Start()
	HackGame = require(Client.HackGame)
	HackGame.Start()
	local LockFX = require(Client.LockFX)
	task.spawn(LockFX.Start)
	local cost, frames, worst = 0, 0, 0
	local since = 0
	pump = RealRun.Heartbeat:Connect(function(dt)
		since += dt
		if since >= H.Tick then since = 0 Hacker.Step(clock()) end
		local c = centerOf("Posto")
		camera.CFrame = me.Character.HumanoidRootPart.CFrame * CFrame.new(0, 5, 14)
		local t0 = os.clock()
		LockFX.Step(0)
		local spent = os.clock() - t0
		cost += spent frames += 1 worst = math.max(worst, spent)
		pre:Fire(dt) sim:Fire(dt)
	end)
	task.wait(0.4)

	-- 1) trancadas: as peças, a luz, a placa, o E da porta, o caixa escondido e a parede de quem está fora
	r.start = {}
	for id, def in H.Shops do
		local v = LockFX.Views()[id]
		local shop = Workspace.Shops[id]
		local row = { pistons = v and #v.pistons or 0, pieces = {}, lights = {}, lock = lock(id) }
		for k, p in v.pistons do
			row.pieces[k], row.lights[k] = #p.pieces, if p.lights[1] then p.lights[1].Color:ToHex() .. " " .. p.lights[1].Material.Name else "-"
			local d = p.foot - v.center.Position
			row.foot = math.max(row.foot or 0, math.abs(d:Dot(v.side)))
		end
		local card = shop.DoorLock.Card.Gui
		row.card = card.Big.Text .. " / " .. card.Small.Text
		row.hand = card.Big.Font == Enum.Font.PermanentMarker and card.Small.Font == Enum.Font.PermanentMarker
		row.door = shop.FrontDoor.Center.DoorPrompt.ActionText
		row.hidden = register[id][1].Enabled == false and register[id][2].Enabled == false
		row.mine, row.wall = shop:GetAttribute("LockedForMe") == true, v.wall.CanCollide and not v.wall.CanQuery and v.wall.Transparency == 1
		-- uma grade de raios da rua para dentro, na altura do boneco: com a parede desta tela não passa nenhum
		v.wall.CanQuery = true
		local params = RaycastParams.new()
		params.FilterType, params.FilterDescendantsInstances = Enum.RaycastFilterType.Include, { v.wall, shop }
		params.RespectCanCollide = true
		row.through, row.rays = 0, 0
		for u = -8, 8, 0.5 do
			for y = 0.6, 11.4, 0.9 do
				local from = Vector3.new(v.center.Position.X, shop.DoorLock.Look.Anchor.Position.Y + y, v.center.Position.Z) + v.side * u + v.out * 12
				row.rays += 1
				if not Workspace:Raycast(from, -v.out * 12.5, params) then row.through += 1 end
			end
		end
		v.wall.CanQuery = false
		r.start[id] = row
	end
	r.free = Workspace.Shops.Pastelaria.FrontDoor.Center.DoorPrompt.ActionText
	-- as paredes e o teto do mapa publicado: raios de fora para dentro só passam pelo vão da porta
	r.shell = {}
	for id in H.Shops do
		local c, shop = centerOf(id), Workspace.Shops[id]
		local base, side, out_ = c.Position, c.CFrame.RightVector, c.CFrame.LookVector
		local floor = shop.DoorLock.Look.Anchor.Position.Y
		local params = RaycastParams.new()
		params.FilterType, params.FilterDescendantsInstances, params.RespectCanCollide = Enum.RaycastFilterType.Include, { shop }, true
		local holes, rays = {}, 0
		local function ray(u, y, w, du, dy, dw)
			rays += 1
			local from = Vector3.new(base.X, floor + y, base.Z) + side * u + out_ * w
			if not Workspace:Raycast(from, side * du + Vector3.new(0, dy, 0) + out_ * dw, params) then table.insert(holes, ("%d,%d,%d"):format(u, y, w)) end
		end
		for y = 1, 15, 2 do
			for u = -43, 43, 2 do
				if math.abs(u) > 8.5 or y > 12 then ray(u, y, 6, 0, 0, -11) end
				ray(u, y, -78, 0, 0, 11)
			end
			for w = -70, -3, 2 do ray(-50, y, w, 14, 0, 0) ray(50, y, w, -14, 0, 0) end
		end
		for u = -41, 41, 3 do for w = -70, -3, 3 do ray(u, 60, w, 0, -58, 0) end end
		r.shell[id] = { rays, #holes, table.concat(holes, " ", 1, math.min(#holes, 6)) }
	end

	-- 2) uma pessoa que acerta: a rodada vem do servidor e a resposta sai pela tela
	local function last(p, kind) for i = #events[p], 1, -1 do if events[p][i][1] == kind then return events[p][i][2], i end end return nil, 0 end
	local played = {}
	local function play(data) -- vence a rodada `data` pela tela
		played[data.id] = true
		local round = { Kind = data.kind, Level = data.level, Start = data.start, Stop = data.stop, Seconds = data.seconds, Total = data.total }
		local t0 = clock()
		if data.kind == "Dial" then
			for step = 1, data.total do
				local half = H.Dial.Band[data.level] / 2
				until_(6, function() return clock() > data.start + 0.05 and math.abs(Rules.Pointer(round, clock()) - data.bands[step]) < half * 0.4 end)
				HackGame.Key(1)
				task.wait(H.Dial.Gap + 0.05)
			end
		elseif data.kind == "Lights" then
			until_(6, function() return clock() > Rules.ShownAt(round) + 0.1 end)
			-- duas vezes no mesmo instante: no celular, o botão e a área de toque dele podem avisar do mesmo dedo; vale uma
			for _, pad in data.order do HackGame.Key(pad) HackGame.Key(pad) task.wait(0.12) end
		else
			until_(3, function() return clock() > data.start + 0.05 end)
			for i, kind in data.top do HackGame.Key(table.find(data.bottom, kind)) task.wait(0.12) end
		end
		return clock() - t0
	end
	local function openAll(id) -- da calçada até a porta abrir
		local t0, rounds = clock(), {}
		until_(60, function()
			local data = last(me, "HackRound")
			if data and data.shop == id and not played[data.id] then table.insert(rounds, play(data)) end
			return select(2, lock(id)) > 0
		end)
		return clock() - t0, rounds
	end
	local function gui() return playerGui:FindFirstChild("AvenidaHacker") end
	local function heightOf(id, k) local p = LockFX.Views()[id].pistons[k].pieces[1] return p.part.Position.Y - p.rest.Position.Y end

	-- Posto: o E da porta trancada começa o desafio
	put(me, "Posto", 0, 5)
	task.wait(0.1)
	prompts.Posto(me)
	r.opens = gui() ~= nil and core.on == false and _G.Tela.ProximityPromptService.Enabled == false and binds.AvenidaHackKeys ~= nil
	r.busy = { lock("Posto") }
	r.hacking = me.Character:GetAttribute("Hacking")
	task.wait(0.35)
	local first = last(me, "HackRound")
	r.first = { first.first, first.seconds, first.percent, gui().Hacker.Note.Visible }
	r.blink = LockFX.Views().Posto.pistons[1].lights[1].Color:ToHex()
	r.cardBusy = Workspace.Shops.Posto.DoorLock.Card.Gui.Big.Text
	local tool = me.Character.LeftHand:FindFirstChild("Gambiarra")
	r.tool = tool and #tool:GetDescendants() or 0
	local arm = me.Character:FindFirstChild("LeftElbow", true)
	r.arm = arm and math.deg(select(1, arm.Transform:ToEulerAnglesXYZ())) or 0
	local seconds, rounds = openAll("Posto")
	r.posto = { seconds, rounds }
	r.downs = {}
	for _, e in events[me] do if e[1] == "HackDown" then table.insert(r.downs, e[2].percent) end end
	r.open = { lock("Posto") }
	task.wait(0.9)
	r.sunk = { heightOf("Posto", 1), heightOf("Posto", 2) }
	r.sounds = { heardOf("Pistons"), heardOf(Config.FX.Door.In.Name), heardOf("LevelUp"), puffs }
	r.unlocked = { Workspace.Shops.Posto:GetAttribute("LockedForMe") == nil, LockFX.Views().Posto.wall.CanCollide == false, register.Posto[1].Enabled, register.Posto[2].Enabled }
	r.leaves = Workspace.Shops.Posto.FrontDoor.Leaf1.Panel.CanCollide == false and Workspace.Shops.Posto.FrontDoor.Center.DoorPrompt.Enabled == false
	put(friend, "Posto", 0, -3)
	task.wait(0.1)
	prompts.Posto(friend) -- lá de dentro, alguém tenta fechar a porta de todo mundo
	task.wait(0.6)
	r.stays = Workspace.Shops.Posto.FrontDoor.Leaf1.Panel.CanCollide == false and Registry.ShopDoors.IsOpen("Posto")
	r.cardOpen = Workspace.Shops.Posto.DoorLock.Card.Gui.Big.Text .. " / " .. Workspace.Shops.Posto.DoorLock.Card.Gui.Small.Text
	r.may = { Hacker.MayRob(me, "Posto"), Hacker.MayRob(friend, "Posto"), Hacker.Prize(me, "Posto", 1500), Hacker.Prize(friend, "Posto", 1500) }
	Hacker.Spend(me, "Posto")
	r.spent = Hacker.Prize(me, "Posto", 1500)
	r.closes = until_(4, function() return gui() == nil end) and core.on and _G.Tela.ProximityPromptService.Enabled and binds.AvenidaHackKeys == nil and me.Character:GetAttribute("Hacking") == nil
	task.wait(0.3)
	r.green = LockFX.Views().Posto.pistons[1].lights[1].Color:ToHex()
	r.toolGone = me.Character.LeftHand:FindFirstChild("Gambiarra") == nil

	-- 3) Eletrônicos: dois amigos ao mesmo tempo, um pistão cada; o amigo erra e toca o alarme, eu desço o meu e termino
	put(me, "Eletronicos", -2, 5) put(friend, "Eletronicos", 2, 5)
	task.wait(0.1)
	Hacker.Begin(me, "Eletronicos") Hacker.Begin(friend, "Eletronicos")
	r.two = lock("Eletronicos")
	local theirs = last(friend, "HackRound")
	r.pistons = { last(me, "HackRound").piston, theirs.piston }
	until_(6, function() return clock() > theirs.stop - theirs.seconds + 0.05 end)
	Hacker.Answer(friend, theirs.id, 1, theirs.order[1] % 4 + 1, nil) -- a luz errada
	r.friendFail = last(friend, "HackFail")
	r.alarm = alarms.Eletronicos or 0
	r.after = lock("Eletronicos")
	Hacker.Answer(friend, 0, "stop")
	r.friendLeft = friend.Character:GetAttribute("Hacking") == nil
	-- eu também erro uma vez: a tela avisa, conta e traz outra rodada; o que já desceu fica
	local mine = last(me, "HackRound")
	play(mine)
	until_(4, function() local d = last(me, "HackRound") return d.id ~= mine.id end)
	local second = last(me, "HackRound")
	played[second.id] = true
	until_(6, function() return clock() > second.stop - second.seconds + 0.15 end)
	HackGame.Key(second.order[1] % 4 + 1)
	task.wait(0.2)
	r.wrong = { gui().Hacker.Lcd.Say.Text, lock("Eletronicos"), alarms.Eletronicos }
	task.wait(1.4)
	r.count = gui().Hacker.Lcd.Say.Text
	local tried = until_(H.Retry + 1, function() return last(me, "HackRound").id ~= second.id end)
	r.retry = tried
	r.kept = lock("Eletronicos")
	local s2, rounds2 = openAll("Eletronicos")
	r.eletro = { s2, rounds2, Hacker.Prize(me, "Eletronicos", 8000) }
	until_(4, function() return gui() == nil end)

	-- 4) Joalheria: quatro pistões; fechar no X devolve o pistão e não toca alarme
	put(friend, "Joalheria", 0, 60)
	put(me, "Joalheria", 0, 5)
	task.wait(0.1)
	Hacker.Begin(me, "Joalheria")
	task.wait(0.3)
	HackGame.On("HackEnd", { reason = "stop" }) -- a tela fecha
	Hacker.Answer(me, 0, "stop") -- e avisa o servidor
	r.stop = { lock("Joalheria"), alarms.Joalheria or 0, me.Character:GetAttribute("Hacking") == nil }
	until_(2, function() return gui() == nil end)
	task.wait(0.3)
	Hacker.Begin(me, "Joalheria")
	-- longe demais: perde o sinal, sem alarme
	put(me, "Joalheria", 0, 20)
	r.away = until_(1, function() return me.Character:GetAttribute("Hacking") == nil end) and { lock("Joalheria"), alarms.Joalheria or 0, told[#told] }
	until_(2, function() return gui() == nil end)
	-- com malote não começa
	put(me, "Joalheria", 0, 5)
	me.Bag = true
	Hacker.Begin(me, "Joalheria")
	r.bag = { me.Character:GetAttribute("Hacking") == nil, told[#told] }
	me.Bag = false
	task.wait(0.3)
	H.Open = 14 -- só no teste: a porta aberta por menos tempo
	Hacker.Begin(me, "Joalheria")
	local s3, rounds3 = openAll("Joalheria")
	r.joia = { s3, rounds3, Hacker.Prize(me, "Joalheria", 40000), alarms.Joalheria or 0 }
	until_(4, function() return gui() == nil end)

	-- 5) tranca de novo: quem está dentro fica, sai quando quiser e do lado de fora volta a parede; quem aparece lá dentro volta para a calçada
	put(me, "Joalheria", 0, -20)
	put(friend, "Joalheria", 0, 30)
	local v = LockFX.Views().Joalheria
	r.warned = until_(H.Open, function() return table.find(told, "Ladrao HACK_CLOSING") ~= nil end) and v.card and v.big.Text
	until_(H.Warn + 2, function() return select(2, lock("Joalheria")) == 0 end)
	r.relocked = { lock("Joalheria") }
	task.wait(1.6)
	r.up = { heightOf("Joalheria", 1), heightOf("Joalheria", 4), v.pistons[1].lights[1].Color:ToHex() }
	r.inside = { v.shop:GetAttribute("LockedForMe") == nil, v.wall.CanCollide == false, Hacker.MayRob(me, "Joalheria"), Hacker.MayRob(friend, "Joalheria"), v.shop.FrontDoor.Center.DoorPrompt.Enabled }
	r.panel = v.shop.FrontDoor.Leaf1.Panel.CanCollide
	-- o desenho da tranca troca com gente lá dentro (como quando o modelo chega): a pessoa continua podendo sair
	Instance.new("Folder", v.look)
	LockFX.Scan()
	v = LockFX.Views().Joalheria
	task.wait(0.1)
	r.rebuilt = v.shop:GetAttribute("LockedForMe") == nil and v.wall.CanCollide == false and v.wall.Parent ~= nil
	put(me, "Joalheria", 0, -3)
	task.wait(0.25)
	prompts.Joalheria(me) -- o E por dentro: abre
	task.wait(0.6)
	r.exit = v.shop.FrontDoor.Leaf1.Panel.CanCollide == false and me.Character:GetAttribute("Hacking") == nil
	put(me, "Joalheria", 0, 1) task.wait(0.25)
	r.middle = v.wall.CanCollide == false
	put(me, "Joalheria", 0, 9) task.wait(0.35)
	r.outside = { v.shop:GetAttribute("LockedForMe") == true, v.wall.CanCollide, Hacker.MayRob(me, "Joalheria") }
	r.shuts = until_(4, function() return v.shop.FrontDoor.Leaf1.Panel.CanCollide end)
	put(friend, "Joalheria", 10, -30) -- atravessou a parede
	r.thrown = until_(H.LockGrace + 1.5, function()
		local d = friend.Character.HumanoidRootPart.Position - v.center.Position
		return d:Dot(v.out) > 5
	end)

	-- 6) gráficos leves e menos movimento: direto para o fim
	local quiet = puffs
	me:SetAttribute("LessMotion", true)
	Workspace.Shops.Posto:SetAttribute("Lock", "20") Workspace.Shops.Posto:SetAttribute("LockOpen", 0)
	task.wait()
	put(me, "Posto", 0, 6)
	task.wait(0.1)
	r.calm = { heightOf("Posto", 1), heightOf("Posto", 2), puffs - quiet }
	me:SetAttribute("LessMotion", nil)
	Workspace.Shops.Posto:SetAttribute("Closed", true)
	task.wait(0.1)
	r.closed = Workspace.Shops.Posto.DoorLock.Card.Transparency == 1 and Workspace.Shops.Posto.DoorLock.Card.Gui.Enabled == false
	Workspace.Shops.Posto:SetAttribute("Closed", nil)
	r.cost = { cost / math.max(frames, 1) * 1000, worst * 1000, frames }
	r.sent = #sent

	-- 7) as telas, nos seis tamanhos: o que o HackScreen desenha, com rodadas de verdade
	if DUMP then
		pump:Disconnect()
		local HackScreen, Rng = require(Client.HackScreen), require(Shared.Rng)
--@DUMPER
		out.shots = {}
		local function build(size, lang, name, kind, level, pistons, state, fn)
			view = Vector2.new(size[1], size[2])
			Locale.Set(lang)
			local holder = Instance.new("ScreenGui")
			holder.Name, holder.Parent = "AvenidaHacker", playerGui
			local s = HackScreen.Build(holder, function() end, function() end)
			local data = Rules.View(Rules.New(kind, level, Rng.new(7 + level), 0, 0))
			data.piston, data.pistons, data.first = level, pistons, level == 1
			s.SetKeys(if size[3] then "touch" else "keyboard")
			s.SetRound(data)
			s.SetPistons(pistons, level, state)
			fn(s, data)
			task.wait(0.45)
			for _, d in holder:GetDescendants() do if d:IsA("UIScale") and d.Parent ~= s.Root then d.Scale = 1 end end
			out.shots[name] = { w = size[1], h = size[2], lang = lang, tree = round(dump(holder)) }
			holder:Destroy()
		end
		local T = Locale.T
		for _, z in { { "celular", 750, 381, "pt", true }, { "celular_en", 750, 381, "en", true }, { "pc", 1280, 720, "pt", false }, { "empe", 390, 844, "pt", true }, { "tablet", 1375, 1032, "pt", true }, { "grande", 1920, 1080, "en", false } } do
			local size, lang = { z[2], z[3], z[5] }, z[4]
			build(size, lang, z[1] .. "_dial", "Dial", 1, 2, "10", function(s, d) s.Say(T("HACK_DIAL")) s.SetPointer(d.bands[1]) s.SetTime(0.72) end)
			build(size, lang, z[1] .. "_lights", "Lights", 2, 3, "210", function(s, d) s.Say(T("HACK_LIGHTS_SHOW")) s.Flash(d.order[2]) s.SetTime(1) end)
			build(size, lang, z[1] .. "_wires", "Wires", 4, 4, "2221", function(s, d) s.Say(T("HACK_WIRES")) s.Link(1, table.find(d.bottom, d.top[1])) s.Link(2, table.find(d.bottom, d.top[2])) s.Pick(3) s.SetTime(0.5) end)
			build(size, lang, z[1] .. "_erro", "Dial", 2, 2, "20", function(s) s.Say(T("HACK_WRONG"), "bad") s.SetPointer(0.1) s.Hit(1) s.SetTime(0.3) end)
			build(size, lang, z[1] .. "_livre", "Wires", 4, 4, "2222", function(s, d) s.Say(T("HACK_PRIZE", { n = 28 }), "good") for i, k in d.top do s.Link(i, table.find(d.bottom, k)) end s.Pick(nil) s.SetPistons(4, 0, "2222") end)
			build(size, lang, z[1] .. "_primeira", "Lights", 1, 3, "100", function(s) s.Say(T("HACK_LIGHTS")) s.Flash(nil) end)
		end
		Locale.Set("pt")
	end
	Client:Destroy()
end, function(e) return tostring(e) .. " " .. debug.traceback() end)
r.err = if ok then false else tostring(err)
if pump then pump:Disconnect() end
if oldCamera then Workspace.CurrentCamera = oldCamera end
playerGui:Destroy() place:Destroy()
return HttpService:JSONEncode(out)
"""


def check(result):
    lines, bad = [], 0
    get = result["r"].get

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    row(not get("err"), f"a tranca roda inteira sem erro {get('err') or ''}")
    start = get("start") or {}
    row({k: v["pistons"] for k, v in start.items()} == {"Posto": 2, "Eletronicos": 3, "Joalheria": 4}, f"2, 3 e 4 pistões ({ {k: v['pieces'] for k, v in start.items()} } peças)")
    row(start and all(v["lock"] == "0" * v["pistons"] and all(x == "ff3e38 Neon" for x in v["lights"]) and v["foot"] < 7 for v in start.values()), "todos em pé, com a luz vermelha acesa, dentro do vão")
    row(start and all(v["card"].startswith("Trancado! / ") for v in start.values()) and len({v["card"] for v in start.values()}) == 3 and all(v["hand"] for v in start.values()), f"cada placa com o seu recado, na letra de canetão ({[v['card'] for v in start.values()]})")
    row(start and all(v["door"] == "Fazer gambiarra" and v["hidden"] and v["mine"] for v in start.values()) and get("free") == "Abrir", f"o E da porta vira \"Fazer gambiarra\" e o caixa e as vitrines somem; a loja sem tranca continua \"{get('free')}\"")
    row(start and all(v["wall"] and v["through"] == 0 for v in start.values()), f"de fora ninguém passa entre os pistões ({[(v['rays'], v['through']) for v in start.values()]} raios, furos)")
    shell = get("shell") or {}
    row(len(shell) == 3 and all(v[1] == 0 for v in shell.values()), f"paredes, fundo e teto fechados: só o vão da porta entra ({shell})")
    row(get("opens") and get("busy") == ["10", 0] and get("hacking") == "Posto", f"o E da porta abre o aparelho e ocupa o primeiro pistão ({get('busy')})")
    row(get("first") == [True, 16, 0, True], f"na primeira vez, 6 s a mais e a dica ({get('first')})")
    row(get("blink", "")[:2] not in ("ff3e38",) and get("cardBusy") == "Ei!", f"a luz pisca amarela e a placa reclama ({get('blink')}, {get('cardBusy')})")
    row((get("tool") or 0) > 10 and 60 < (get("arm") or 0) < 110, f"o ladrão segura a gambiarra na frente do peito ({get('tool')} peças, cotovelo {get('arm')} graus)")
    row(get("posto") and len(get("posto")[1]) == 2 and get("downs")[:2] == [10, 20], f"Posto aberto em {get('posto') and get('posto')[0]} s, um pistão por vez ({get('posto') and get('posto')[1]}), bônus {get('downs')}")
    row(get("open") and get("open")[0] == "22" and get("open")[1] > 0 and all(abs(y + 7.3) < 0.01 for y in get("sunk") or [0]), f"os pistões somem no chão ({get('sunk')})")
    sounds = get("sounds") or [0, 0, 0, 0]
    row(sounds[0] >= 2 and sounds[1] >= 2 and sounds[2] == 1 and sounds[3] >= 8 and get("green") == "46ff78", f"som, vapor e faísca em cada um, a luz fica verde ({sounds}, {get('green')})")
    row(get("unlocked") == [True, True, True, True] and get("leaves"), f"aberta para quem passar: sem parede, caixa e vitrine de volta, folhas abertas ({get('unlocked')})")
    row(get("stays"), "aberta, ninguém fecha antes da hora, nem por dentro")
    row(str(get("cardOpen")).startswith("Liberou! / tranca em 1:"), f"a placa conta o tempo ({get('cardOpen')})")
    row(get("may") == [True, True, 1800, 1500] and get("spent") == 1500, f"quem baixou os dois leva $1.800, quem só entrou leva o de sempre, e o bônus vale um malote ({get('may')}, depois {get('spent')})")
    row(get("closes") and get("toolGone"), "o aparelho some e devolve a mochila, os botões e as teclas")
    row(get("two") == "110" and get("pistons") == [1, 2], f"dois amigos, um pistão cada ({get('two')}, {get('pistons')})")
    fail = get("friendFail") or {}
    row(fail.get("reason") == "wrong" and fail.get("retry", 0) > 0 and get("alarm") == 1 and get("after") == "100" and get("friendLeft"), f"o amigo errou: alarme, o pistão dele fica livre e o meu continua ({get('after')})")
    row(get("wrong") == ["DEU RUIM!", "200", 2] and str(get("count")).startswith("DE NOVO EM"), f"errei: a tela avisa, o alarme toca e conta para a próxima; o que desceu fica ({get('wrong')}, {get('count')})")
    row(get("retry") and get("kept") == "210", f"outra rodada sozinha, no mesmo pistão ({get('kept')})")
    row(get("eletro") and get("eletro")[2] == 9920, f"Eletrônicos aberta ({get('eletro')})")
    row(get("stop") == ["0000", 0, True], f"fechou no X: o pistão fica livre, sem alarme ({get('stop')})")
    row(get("away") == ["0000", 0, "Ladrao HACK_AWAY"], f"longe, perde o sinal sem alarme ({get('away')})")
    row(get("bag") == [True, "Ladrao ROB_CARRYING"], f"com malote na mão não começa ({get('bag')})")
    row(get("joia") and get("joia")[2:] == [51200, 0] and len(get("joia")[1]) == 4, f"Joalheria aberta sem errar ({get('joia')})")
    row(get("warned") == "Corre!" and get("relocked") == ["0000", 0] and all(abs(y) < 0.01 for y in (get("up") or [9])[:2]) and get("up")[2] == "ff3e38", f"avisa e tranca de novo; os quatro sobem ({get('up')})")
    row(get("inside") == [True, True, True, False, True] and get("panel") is True, f"quem ficou dentro continua valendo, e o E da porta volta ({get('inside')})")
    row(get("exit") and get("middle") and get("outside") == [True, True, False] and get("shuts"), f"ele abre por dentro, passa e, na rua, a loja está trancada para ele ({get('outside')})")
    row(get("rebuilt"), "o modelo chegou no lugar das peças com gente lá dentro: ela continua podendo sair")
    row(get("thrown"), "quem atravessou a parede volta para a calçada")
    calm = get("calm") or [9, 9, 9]
    row(abs(calm[0] + 7.3) < 0.01 and abs(calm[1]) < 0.01 and calm[2] == 0, f"menos movimento: direto para o fim, sem partícula ({calm})")
    row(get("closed"), "loja FECHADA: a placa de papelão some e fica só a vermelha")
    cost = get("cost") or [99, 99, 0]
    row(cost[0] < 0.6, f"o que custa: {cost[0]:.3f} ms por quadro (o pior, {cost[1]:.1f} ms, em {cost[2]} quadros)")
    noise = [m["text"][:220] for m in result.get("logs", []) if m["kind"] == "MessageError" or re.search(r"LockFX|Hack|ShopDoors|ClientCheck|\[FX\]", m["text"])]
    row(not noise, f"nenhum erro nem aviso dos nossos módulos {noise[:4] if noise else ''}")
    return lines, bad


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    result = game_check.run_one("das portas trancadas", script, "180s")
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
