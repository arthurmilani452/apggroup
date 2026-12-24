#!/usr/bin/env python3
"""
Confere o hacker da vitrine do Lendário (Config.Hacker) de ponta a ponta num servidor do Roblox de verdade, no mapa publicado: o Loot e o Hacker
(servidor), o HackGame e o HackScreen (o aparelho), o VaultLock (a tranca) e a cena ao vivo (RobberyFX, RobStage, RobCase, RobberyScene) de
avenida/src ligados um no outro. A tranca (VaultLock) é montada pelo gerador.

    python3 avenida/tools/smoke/hacker_check.py                 # confere
    python3 avenida/tools/smoke/hacker_check.py --dump <a.json> # também grava as telas, para desenhar as fotos
    python3 avenida/tools/smoke/hacker_check.py --script        # só escreve o script

Dublês: os jogadores (os do roubo_check), o malote, o alarme e o "roubou" das lojas; o toque no HACKEAR chama o Hacker.Begin. O boneco não anda
sozinho: a posição dele é posta pelo teste. Quem "joga" responde pela conta do HackRules, como uma pessoa que acerta. Só no teste, o Lendário sai
em todas as lojas. Não exercitado: o dedo num botão, um celular, o som ouvido e a rede de verdade entre a tela e o servidor.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import museum_check  # noqa: E402
import roubo_check  # noqa: E402
import screens_check  # noqa: E402

MODULES = roubo_check.MODULES + ("MuseumScreen", "HackScreen", "HackGame")
GAME = ("Registry", "RateLimit", "Loot", "Hacker")


def locks():
    """A tranca de cada loja, montada agora pelo gerador: {ShopId: Inst}."""
    sys.path.insert(0, os.path.join(game_check.AVENIDA, "builder"))
    import common
    import interiors
    import shops

    state, out = common.RNG.getstate(), {}
    try:
        for k, sid in enumerate(common.SHOPS):
            if sid in interiors.VAULT_LOCKS:
                common.reseed(300 + k)
                out[sid] = shops.build_shop(sid).find("VaultLock")
    finally:
        common.RNG.setstate(state)
    return out


def client_source(name):
    text = roubo_check.client_source(name)
    if name == "HackGame":
        text = screens_check.swap(text, 'ReplicatedStorage:WaitForChild("Remotes")', "(_G.Tela.Remotes :: any)", name)
    if name == "HackScreen":  # no servidor a tela não tem tamanho de verdade: vale o da conferência
        text = screens_check.swap(text, "if gui.AbsoluteSize.X > 0 then gui.AbsoluteSize else UI.viewport()", "UI.viewport()", name)
    return text


def dumper():
    """O desenho da tela em JSON: o mesmo código do screens_check."""
    text = game_check.read(os.path.join(HERE, "screens_check.py"))
    return text[text.index("local images = {}\nfor name, id in AssetIds"):text.index("local panels = playerGui.AvenidaPanels")]


def build_script():
    return "\n".join([
        "local REAL = true",
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list([(n, t) for n, t in game_check.modules(game_check.GAME) if n in GAME]),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, client_source(n)) for n in MODULES]),
        "local LOCKS = {\n" + "".join(f"\t[{json.dumps(sid)}] = {game_check.lua_inst(lock)},\n" for sid, lock in locks().items()) + "}",
        "local DUMP = " + ("true" if "--dump" in sys.argv else "false"),
        roubo_check.caixa(), roubo_check.itens(), museum_check.HEAD, museum_check.build_node_source(), roubo_check.HEAD,
        BODY.replace("--@DUMPER", dumper()), roubo_check.TAIL,
    ])


BODY = r"""
local ok, err = xpcall(function()
	local H, Rules, Locale, Tela = Config.Hacker, require(Shared.HackRules), require(Shared.Locale), _G.Tela
	Config.Sounds.MaxDistance = 5000
	for id, node in LOCKS do
		for _, old in { "VaultLock", "DoorLock" } do
			local was = Workspace.Shops[id]:FindFirstChild(old)
			if was then was:Destroy() end
		end
		buildNode(node, Workspace.Shops[id])
	end
	-- os modelos dos itens: uma caixa do tamanho do desenho de cada um, com a peça Pivot na origem
	local models = ReplicatedStorage:FindFirstChild("Models3D") or Instance.new("Folder")
	models.Name, models.Parent = "Models3D", ReplicatedStorage
	for _, row in ITENS do
		local m = Instance.new("Model")
		local box, pivot = Instance.new("Part"), Instance.new("Part")
		box.Name, box.Size, box.CFrame, box.Parent = "Corpo", Vector3.new(row[5], row[6], row[7]), CFrame.new(row[2], row[3], row[4]), m
		pivot.Name, pivot.Size, pivot.Parent = "Pivot", Vector3.one * 0.1, m
		m.Name, m.Parent = row[1], models
	end

	-- o servidor de verdade, com dublês em volta
	local mine, pal = people[1], people[2]
	for _, p in people do p.Parent = true end
	local gave, alarms, told, events, eventFn, robbed = {}, {}, {}, {}, nil, 0
	local Hacker, Loot
	Config.Loot.LegendaryChance = 1 -- só no teste: sai em todas
	Config.Loot.Shine.Ouro.Chance, Config.Loot.Shine.ArcoIris.Chance = 0, 0 -- só no teste: nenhum nasce dourado (pagaria 2,5 ou 6 vezes), para conferir o preço
	local Registry = require(GameFolder.Registry)
	Registry.RateLimit = require(GameFolder.RateLimit)
	Registry.ShopStock = { Round = function() return 77 end, OnRound = function() end }
	Registry.Carry = { IsCarrying = function(p) return (tonumber(p.Character:GetAttribute("Carrying")) or 0) > 0 end,
		Give = function(p, what) table.insert(gave, { p.UserId, what.ShopId, what.Rarity, what.Amount }) p.Character:SetAttribute("Carrying", what.Amount) return true end }
	Registry.Shops = { StartAlarm = function(id) alarms[id] = (alarms[id] or 0) + 1 end,
		Robbed = function(p, id) robbed += 1 if p == mine then RobberyFX.Robbed(id, title) end end }
	Registry.Remotes = { HackKey = { OnServerEvent = signal() }, NotifyPlayer = function(p, key) table.insert(told, p.UserId .. " " .. key) end, NotifyAll = function() end,
		Event = { FireClient = function(_, p, kind, data)
			events[p] = events[p] or {}
			table.insert(events[p], { kind, data })
			if p == mine and eventFn then eventFn(kind, data) end
		end } }
	Loot, Hacker = require(GameFolder.Loot), require(GameFolder.Hacker)
	Registry.Loot, Registry.Hacker = Loot, Hacker
	Loot.Init() Hacker.Init()

	-- a tela
	local binds = {}
	PPS.Enabled = true
	Tela.RunService.PreRender = Tela.RunService.RenderStepped
	Tela.UserInputService.LastInputTypeChanged = signal()
	Tela.ContextActionService.BindActionAtPriority = function(_, name, fn) binds[name] = fn end
	Tela.ContextActionService.UnbindAction = function(_, name) binds[name] = nil end
	Tela.Remotes = { WaitForChild = function(self, name) return self[name] end,
		HackKey = { FireServer = function(_, id, step, a, b) Hacker.Answer(mine, id, step, a, b) end },
		Event = { OnClientEvent = { Connect = function(_, fn) eventFn = fn end } } }
	local size = Vector2.new(1280, 720)
	UIKit.viewport = function() return size end
	local hud = Instance.new("ScreenGui") hud.Name = "AvenidaHud" hud.Parent = playerGui
	view(CFrame.new(0, 50, 0))
	Filter.Start()
	PromptUI.Start(Filter.SetStyle)
	require(Client.BodyAnim).Start()
	local HackGame, VaultLock = require(Client.HackGame), require(Client.VaultLock)
	VaultLock.Start()
	RobberyFX.Start()
	HackGame.Start()
	task.wait(0.4)

	local function clock() return Workspace:GetServerTimeNow() end
	local vaults = {}
	for _, v in Loot.Vaults() do vaults[v.ShopId] = v end
	local function last(p, kind) for i = #(events[p] or {}), 1, -1 do if events[p][i][1] == kind then return events[p][i][2] end end return nil end
	local function gui() return playerGui:FindFirstChild("AvenidaHacker") end
	local function said() return gui() and gui().Hacker.Lcd.Say.Text end
	local function look(id) -- a tranca, como está na tela
		local row = { on = {}, pins = 0, parts = 0, panel = "" }
		for part in VaultLock.Views()[id].parts do
			local kind, n = string.match(part.Name, "^(%a+)(%d*)")
			row.parts += 1
			if kind == "Luz" then row.on[tonumber(n)] = part.Color:ToHex() .. (if part.Material == Enum.Material.Neon then "" else " off")
			elseif kind == "Pin" and part.LocalTransparencyModifier == 0 then row.pins += 1
			elseif kind == "Painel" then row.panel = part.Color:ToHex() .. (if part.Material == Enum.Material.Neon then "" else " off") end
		end
		return row
	end
	local function put(p, id, far, turn) -- de pé, de frente para a vitrine, a `far` studs do meio dela
		local anchor, m = vaults[id].Model.Anchor, p.Character
		local side = CFrame.Angles(0, math.rad(turn or 0), 0) * Vector3.new(0, 0, if anchor.Position.Z > 0 then -1 else 1)
		local at = anchor.Position + side * far
		local params = RaycastParams.new()
		params.FilterDescendantsInstances = { place }
		local floor = Workspace:Raycast(at + Vector3.new(0, 1, 0), Vector3.new(0, -12, 0), params)
		local y = (if floor then floor.Position.Y else at.Y - 4) + m.HumanoidRootPart.Size.Y / 2 + m.Humanoid.HipHeight
		m:PivotTo(CFrame.lookAt(Vector3.new(at.X, y, at.Z), Vector3.new(at.X, y, at.Z) - side))
		return m.HumanoidRootPart.CFrame
	end
	-- joga a rodada `data`: certo, ou errado de propósito no primeiro passo. press manda a resposta
	local function answers(data, press, wrong)
		local round = { Kind = data.kind, Level = data.level, Start = data.start, Stop = data.stop, Seconds = data.seconds, Total = data.total, Order = data.order }
		if data.kind == "Dial" then
			for step = 1, if wrong then 1 else data.total do
				local half = H.Dial.Band[data.level] / 2
				until_(6, function()
					local off = math.abs(Rules.Pointer(round, clock()) - data.bands[step])
					return clock() > data.start + 0.05 and (if wrong then off > half * 1.6 else off < half * 0.4)
				end)
				press(step, 1, clock())
				task.wait(H.Dial.Gap + 0.05)
			end
		elseif data.kind == "Lights" then
			until_(6, function() return clock() > Rules.ShownAt(round) + 0.1 end)
			for step, pad in data.order do press(step, if wrong then pad % 4 + 1 else pad) if wrong then break end task.wait(0.12) end
		else
			until_(3, function() return clock() > data.start + 0.05 end)
			for i, kind in data.top do
				local to = table.find(data.bottom, kind)
				press(i, if wrong then to % #data.bottom + 1 else to, nil, i)
				if wrong then break end
				task.wait(0.12)
			end
		end
	end
	-- pela tela: duas vezes no mesmo instante (no celular, o botão e a área de toque dele podem avisar do mesmo dedo); vale uma
	local function byScreen(_, n) HackGame.Key(n) HackGame.Key(n) end
	local function byPal(data) -- o amigo está noutro aparelho: a resposta dele vai direto para o servidor
		return function(step, n, t, wire) if data.kind == "Wires" then Hacker.Answer(pal, data.id, step, wire, n) else Hacker.Answer(pal, data.id, step, t or n) end end
	end
	local done = {}
	local function nextRound(p, limit) -- a rodada que ainda não foi jogada
		until_(limit or 6, function() local d = last(p, "HackRound") return d ~= nil and not done[d.id] end)
		local d = last(p, "HackRound")
		if d and not done[d.id] then done[d.id] = true return d end
		return nil
	end

	-- 1) as cinco trancas: vermelhas com o item lá, apagadas sem ele, e o botão curto
	r.look, r.prompt = {}, {}
	for id in H.Shops do
		r.look[id] = look(id)
		local prompt = vaults[id].Model.Anchor.GrabPrompt
		r.prompt[id] = { prompt.ActionText, prompt.HoldDuration, prompt.Enabled }
	end
	vaults.Quiosque.Model:SetAttribute("Absent", true)
	r.absent = look("Quiosque")
	vaults.Quiosque.Model:SetAttribute("Absent", false)

	-- 2) o meu, na Pastelaria: a primeira trava certa, a segunda errada e depois certa
	local handle, weld = Instance.new("Part"), Instance.new("Weld") -- um chapéu, para o susto do choque (preso como o Roblox prende)
	handle.Name, handle.Size, handle.CanCollide, handle.Parent = "Handle", Vector3.one * 0.6, false, me
	weld.Name, weld.Part0, weld.Part1, weld.C0, weld.C1, weld.Parent = "AccessoryWeld", handle, me.Head, CFrame.new(0, -0.3, 0), CFrame.new(0, 0.6, 0), handle
	local rest = weld.C1
	local home = put(mine, "Pastelaria", 5)
	local behind = CFrame.lookAt(home * Vector3.new(2, 4, 9), home.Position)
	view(behind)
	local far, hop, seen, ropes, tool = 0, 0, {}, 0, 0
	local function watch(stage)
		if not stage then return end
		if not stage.old then far = math.max(far, gap(stage)) end
		hop = math.max(hop, weld.C1.Position.Y - rest.Position.Y)
		local phase = RobStage.Clock(stage, os.clock())
		if seen[#seen] ~= phase then table.insert(seen, phase) end
		ropes = math.max(ropes, folderCount("RobRope"))
		if stage.prop then tool = math.max(tool, #stage.prop:GetChildren()) end
	end
	local spy = RealRun.Heartbeat:Connect(function() watch(stages[1]) end)
	local began = clock()
	Hacker.Begin(mine, vaults.Pastelaria)
	r.open = { gui() ~= nil, mine:GetAttribute("HandsBusy") == true, PPS.Enabled == false, binds.AvenidaHackKeys ~= nil, vaults.Pastelaria.Model:GetAttribute("HeldBy") == 1, said() }
	r.started = until_(1.5, function() return #stages > 0 end)
	local s = stages[1]
	task.wait(0.6)
	local plug = nil
	for part in VaultLock.Views().Pastelaria.parts do if string.match(part.Name, "^Tomada") then plug = s.frame:PointToObjectSpace(part.Position) end end
	r.film = { act = s.act.Style, filmed = s.filmed == true, camera = camera.CameraType.Name, hud = hud.Enabled, device = gui().Enabled, order = gui().DisplayOrder, plug = plug and { plug.X, plug.Y, plug.Z }, still = (me.HumanoidRootPart.Position - home.Position).Magnitude }
	local first = nextRound(mine)
	r.first = { first.first, first.lock, first.locks }
	answers(first, byScreen)
	task.wait(0.15)
	r.pop = { popped = vaults.Pastelaria.Model:GetAttribute("Popped"), part = RobStage.Clock(s, os.clock()), look = look("Pastelaria"), alarm = alarms.Pastelaria or 0, said = said() }
	local second = nextRound(mine)
	answers(second, byScreen, true)
	task.wait(0.15)
	r.shock = { popped = vaults.Pastelaria.Model:GetAttribute("Popped"), part = RobStage.Clock(s, os.clock()), alarm = alarms.Pastelaria, said = said(), hop = hop, filmed = s.filmed == true }
	task.wait(1.3)
	r.retry = said()
	local third = nextRound(mine)
	r.again = third and { third.lock, third.id ~= second.id }
	r.hatBack = (weld.C1.Position - rest.Position).Magnitude
	answers(third, byScreen)
	r.opened = until_(1, function() return s.finished ~= nil end)
	r.took = clock() - began
	r.gave, r.robbed = table.clone(gave), robbed
	r.after = { held = vaults.Pastelaria.Model:GetAttribute("HeldBy"), alarm = alarms.Pastelaria, busy = mine:GetAttribute("HandsBusy"), prompts = PPS.Enabled, keys = binds.AvenidaHackKeys == nil, said = said() }
	local t0 = os.clock()
	r.closed = until_(3, function() return gui() == nil end) and os.clock() - t0
	r.rang = until_(5, function() return alarms.Pastelaria == 2 end) and { os.clock() - t0, RobStage.Clock(s, os.clock()) }
	r.over = until_(8, function() return s.over end)
	r.seen, r.gap, r.ropes, r.tool = seen, far, ropes, tool
	task.wait(S.Out + 0.3)
	local gone = 1
	for _, d in vaults.Pastelaria.Model:GetDescendants() do if d:IsA("BasePart") and d.Name ~= "Anchor" and d.Name ~= "ItemLight" then gone = math.min(gone, d.Transparency) end end
	r.done = { camera = camera.CameraType.Name, eye = (camera.CFrame.Position - behind.Position).Magnitude, hud = hud.Enabled, left = folderCount("Rob"), titles = #titles, taken = vaults.Pastelaria.Model:GetAttribute("Taken"), gone = gone, look = look("Pastelaria"), still = (me.HumanoidRootPart.Position - home.Position).Magnitude }
	me:SetAttribute("Carrying", 0)
	r.done.straight = idle(me)
	Hacker.Begin(mine, vaults.Pastelaria) -- o item já foi: não começa de novo
	r.twice = { vaults.Pastelaria.Model:GetAttribute("HeldBy"), told[#told], #gave }

	-- 3) um amigo no Posto, visto da minha tela: a cena dele sem câmera; eu não entro junto; ele vai embora e as travas fecham de novo
	table.clear(stages)
	H.ResetAfter = 1.2 -- só no teste
	home = put(mine, "Posto", 9, 90)
	put(pal, "Posto", 5)
	view(CFrame.lookAt(home * Vector3.new(2, 4, 9), home.Position))
	task.wait(1.1) -- (o Filter olha a cada segundo)
	Hacker.Begin(pal, vaults.Posto)
	until_(2, function() return #stages > 0 end)
	task.wait(0.3)
	local theirs = stages[1]
	r.pal = { on = theirs ~= nil, act = theirs and theirs.act.Style, filmed = theirs and theirs.filmed == true, mine = theirs and theirs.mine, prompt = vaults.Posto.Model.Anchor.GrabPrompt.Enabled, camera = camera.CameraType.Name, gui = gui() == nil }
	Hacker.Begin(mine, vaults.Posto)
	r.busy = { told[#told], gui() == nil, vaults.Posto.Model:GetAttribute("HeldBy") }
	local data = nextRound(pal)
	answers(data, byPal(data))
	task.wait(0.15)
	r.palPop = { vaults.Posto.Model:GetAttribute("Popped"), RobStage.Clock(theirs, os.clock()), look("Posto") }
	pal.Character:PivotTo(pal.Character:GetPivot() + Vector3.new(0, 0, 60))
	r.palLeft = until_(1.5, function() return vaults.Posto.Model:GetAttribute("HeldBy") == 0 end) and { told[#told], alarms.Posto or 0, until_(2, function() return theirs.over end) }
	r.closes = until_(4, function() return vaults.Posto.Model:GetAttribute("Popped") == 0 end) and look("Posto")
	r.palPrompt = vaults.Posto.Model.Anchor.GrabPrompt.Enabled

	-- 4) menos movimento e gráficos leves, nos Eletrônicos: sem câmera, o desafio inteiro funciona
	table.clear(stages) table.clear(gave)
	mine:SetAttribute("LessMotion", true) mine:SetAttribute("LowGfx", true)
	home = put(mine, "Eletronicos", 5)
	view(CFrame.lookAt(home * Vector3.new(2, 4, 9), home.Position))
	cost, frames, worst = 0, 0, 0
	local function openAll(id) -- sem errar, do toque até a vitrine abrir
		local t1 = clock()
		Hacker.Begin(mine, vaults[id])
		for _ = 1, H.Shops[id].Locks do
			local round = nextRound(mine, 8)
			if not round then return -1 end
			answers(round, byScreen)
		end
		until_(1, function() return #gave > 0 end)
		return clock() - t1
	end
	r.calm = { openAll("Eletronicos"), stages[1] and stages[1].filmed == true, camera.CameraType.Name, table.clone(gave), alarms.Eletronicos }
	r.cost = { cost / math.max(1, frames) * 1000, worst * 1000, frames }
	until_(8, function() return (stages[1] == nil or stages[1].over) and alarms.Eletronicos end)
	r.calm[5] = alarms.Eletronicos
	mine:SetAttribute("LessMotion", nil) mine:SetAttribute("LowGfx", nil)
	me:SetAttribute("Carrying", 0)
	idle(me)

	-- 5) Joalheria: fechar no X não toca alarme; com malote não começa; tonto larga; depois as quatro travas sem errar, com a câmera
	table.clear(stages) table.clear(gave)
	home = put(mine, "Joalheria", 5)
	view(CFrame.lookAt(home * Vector3.new(2, 4, 9), home.Position))
	Hacker.Begin(mine, vaults.Joalheria)
	task.wait(1)
	Hacker.Answer(mine, 0, "stop")
	r.stop = { vaults.Joalheria.Model:GetAttribute("HeldBy"), alarms.Joalheria or 0, until_(1, function() return gui() == nil end), until_(2, function() return stages[1].over end) }
	me:SetAttribute("Carrying", 5)
	Hacker.Begin(mine, vaults.Joalheria)
	r.bag = { vaults.Joalheria.Model:GetAttribute("HeldBy"), told[#told] }
	me:SetAttribute("Carrying", 0)
	task.wait(S.Out + 0.5)
	Hacker.Begin(mine, vaults.Joalheria)
	task.wait(0.8)
	me:SetAttribute("Knocked", true)
	r.knocked = until_(1, function() return vaults.Joalheria.Model:GetAttribute("HeldBy") == 0 end) and until_(1, function() return gui() == nil end)
	me:SetAttribute("Knocked", nil)
	task.wait(1)
	for _, e in events[mine] do if e[1] == "HackRound" then done[e[2].id] = true end end
	table.clear(stages)
	local all = openAll("Joalheria")
	r.joia = { all, table.clone(gave), alarms.Joalheria or 0, stages[1] and stages[1].filmed == true }
	until_(8, function() return (stages[1] == nil or stages[1].over) and alarms.Joalheria end)
	r.joiaRang = alarms.Joalheria
	r.joiaLook = look("Joalheria")
	me:SetAttribute("Carrying", 0)

	-- 5b) o segurança, no Quiosque. Longe: tudo segue, com a câmera. Perto: a câmera volta para a pessoa, o aparelho avisa e o desafio continua
	H.ResetAfter = 45
	table.clear(stages) table.clear(gave)
	home = put(mine, "Quiosque", 5)
	behind = CFrame.lookAt(home * Vector3.new(2, 4, 9), home.Position)
	view(behind)
	task.wait(0.4)
	local kiosk = vaults.Quiosque.Model
	local guards, guard, chest = Instance.new("Folder"), Instance.new("Model"), Instance.new("Part")
	guards.Name = "Guards"
	chest.Name, chest.Anchored, chest.CanCollide, chest.CanQuery, chest.Parent = "HumanoidRootPart", true, false, false, guard
	guard.PrimaryPart = chest
	guard:SetAttribute("Chasing", true)
	guard.Parent, guards.Parent = guards, Workspace
	local function away(studs) guard:PivotTo(CFrame.new(me.HumanoidRootPart.Position + Vector3.new(0, 0, studs))) end
	local function warned() local g = gui() return g ~= nil and g.Hacker.Note.Visible and g.Hacker.Note.Tip.Text == Locale.T("HACK_RUN") end
	mine:SetAttribute("Chased", true)
	away(S.Danger + 6)
	Hacker.Begin(mine, vaults.Quiosque)
	until_(2, function() return #stages > 0 end)
	task.wait(0.7)
	local g = stages[1]
	r.guardFar = { g.filmed == true, camera.CameraType.Name, warned() }
	away(S.Danger - 4)
	task.wait(S.Out + 0.5)
	r.guardNear = { g.filmed == true, camera.CameraType.Name, hud.Enabled, warned(), g.leaving == nil and not g.over, kiosk:GetAttribute("HeldBy") }
	local q = nextRound(mine)
	answers(q, byScreen)
	task.wait(0.15)
	r.guardPop = { kiosk:GetAttribute("Popped"), alarms.Quiosque or 0 }
	me.Humanoid:Move(Vector3.zAxis)
	task.wait(0.1)
	me.Humanoid:Move(Vector3.zero)
	task.wait(0.35)
	r.nudge = { gui() ~= nil, kiosk:GetAttribute("HeldBy") }
	me:SetAttribute("LastHit", clock()) -- ele acertou a pessoa
	r.hit = { until_(1, function() return kiosk:GetAttribute("HeldBy") == 0 end), until_(1, function() return gui() == nil end), told[#told], kiosk:GetAttribute("Popped"), alarms.Quiosque or 0, until_(2, function() return g.over end), mine:GetAttribute("HandsBusy") == nil }
	-- despistou e voltou: continua na trava que faltava; e andar larga na hora
	away(300)
	task.wait(0.6)
	table.clear(stages)
	Hacker.Begin(mine, vaults.Quiosque)
	q = nextRound(mine)
	until_(1, function() return #stages > 0 end)
	task.wait(0.4)
	r.resume = q and q.lock
	me.Humanoid:Move(Vector3.zAxis)
	local t2 = os.clock()
	r.walk = { until_(1, function() return kiosk:GetAttribute("HeldBy") == 0 end), 0, mine:GetAttribute("HandsBusy") == nil, PPS.Enabled, binds.AvenidaHackKeys == nil, until_(0.6, function() return not me.HumanoidRootPart.Anchored end), alarms.Quiosque or 0 }
	r.walk[2] = os.clock() - t2
	me.Humanoid:Move(Vector3.zero)
	task.wait(1)
	-- ele do lado quando a pessoa começa: sem câmera; foi embora: a abertura passa na câmera
	table.clear(stages)
	put(mine, "Quiosque", 5)
	view(behind)
	away(S.Danger - 4)
	Hacker.Begin(mine, vaults.Quiosque)
	q = nextRound(mine)
	until_(1, function() return #stages > 0 end)
	task.wait(0.5)
	r.finale = { stages[1].filmed == true }
	away(300)
	task.wait(0.3)
	r.finale[2] = stages[1].filmed == true
	answers(q, byScreen)
	until_(1, function() return stages[1].filmed == true end)
	r.finale[3], r.finale[4], r.finale[5] = stages[1].filmed == true, camera.CameraType.Name, #gave
	until_(8, function() return stages[1].over end)
	guards:Destroy()
	mine:SetAttribute("Chased", nil)
	me:SetAttribute("Carrying", 0)
	spy:Disconnect()
	task.wait(S.Out + 0.3)
	r.left = folderCount("Rob")

	-- 6) em pé o aparelho sobe, para não cobrir o direcional nem o pulo; deitado, fica embaixo
	local HackScreen = require(Client.HackScreen)
	r.sits = {}
	for _, z in { { "celular", 750, 381 }, { "empe", 390, 844 }, { "tablet_empe", 1032, 1375 }, { "pc", 1280, 720 } } do
		size = Vector2.new(z[2], z[3])
		local holder = Instance.new("ScreenGui")
		holder.Parent = playerGui
		local root = HackScreen.Build(holder, function() end, function() end).Root
		local scale = root:FindFirstChildOfClass("UIScale")
		r.sits[z[1]] = { -root.Position.Y.Offset, root.Size.X.Offset * scale.Scale, root.Size.Y.Offset * scale.Scale }
		holder:Destroy()
	end

	-- 7) as telas, nos seis tamanhos: o que o HackScreen desenha, com rodadas de verdade
	if DUMP then
		local Rng, AssetIds, TextService = require(Shared.Rng), require(Shared.AssetIds), game:GetService("TextService")
--@DUMPER
		out.shots = {}
		local function build(at, lang, name, kind, lock, count, popped, fn)
			size = Vector2.new(at[1], at[2])
			Locale.Set(lang)
			local holder = Instance.new("ScreenGui")
			holder.Name, holder.Parent = "AvenidaHacker", playerGui
			local s2 = HackScreen.Build(holder, function() end, function() end)
			local data = Rules.View(Rules.New(kind, lock, Rng.new(7 + lock), 0, 0))
			data.lock, data.locks, data.first = lock, count, lock == 1
			s2.SetKeys(if at[3] then "touch" else "keyboard")
			s2.SetRound(data)
			s2.SetLocks(count, popped)
			fn(s2, data)
			task.wait(0.45)
			for _, d in holder:GetDescendants() do if d:IsA("UIScale") and d.Parent ~= s2.Root then d.Scale = 1 end end
			out.shots[name] = { w = at[1], h = at[2], lang = lang, tree = round(dump(holder)) }
			holder:Destroy()
		end
		local T = Locale.T
		for _, z in { { "celular", 750, 381, "pt", true }, { "celular_en", 750, 381, "en", true }, { "pc", 1280, 720, "pt", false }, { "empe", 390, 844, "pt", true }, { "tablet", 1375, 1032, "pt", true }, { "tablet_empe", 1032, 1375, "pt", true }, { "grande", 1920, 1080, "en", false } } do
			local at, lang = { z[2], z[3], z[5] }, z[4]
			build(at, lang, z[1] .. "_dial", "Dial", 2, 3, 1, function(q, d) q.Say(T("HACK_DIAL")) q.SetPointer(d.bands[1]) q.SetTime(0.72) end)
			build(at, lang, z[1] .. "_lights", "Lights", 2, 3, 1, function(q, d) q.Say(T("HACK_LIGHTS_SHOW")) q.Flash(d.order[2]) q.SetTime(1) end)
			build(at, lang, z[1] .. "_wires", "Wires", 4, 4, 3, function(q, d) q.Say(T("HACK_WIRES")) q.Link(1, table.find(d.bottom, d.top[1])) q.Link(2, table.find(d.bottom, d.top[2])) q.Pick(3) q.SetTime(0.5) end)
			build(at, lang, z[1] .. "_erro", "Dial", 2, 2, 1, function(q) q.Say(T("HACK_WRONG"), "bad") q.SetPointer(0.1) q.Hit(1) q.SetTime(0.3) end)
			build(at, lang, z[1] .. "_livre", "Wires", 4, 4, 4, function(q, d) q.Say(T("HACK_OPEN"), "good") for i, k in d.top do q.Link(i, table.find(d.bottom, k)) end q.Pick(nil) end)
			build(at, lang, z[1] .. "_primeira", "Lights", 1, 2, 0, function(q) q.Say(T("HACK_PLUG")) q.Flash(nil) end)
			build(at, lang, z[1] .. "_perigo", "Dial", 2, 3, 1, function(q) q.Say(T("HACK_DIAL")) q.SetPointer(0.35) q.SetTime(0.6) q.Warn(true) end)
		end
		Locale.Set("pt")
	end
"""


def check(result):
    lines, bad = [], 0
    get = result["r"].get

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    red, green, off = "ff3e38", "46ff78", "60545c off"
    want = {"Pastelaria": 2, "Quiosque": 2, "Posto": 3, "Eletronicos": 3, "Joalheria": 4}
    row(not get("err"), f"o hacker roda inteiro sem erro {get('err') or ''}")
    start = get("look") or {}
    row({k: len(v["on"]) for k, v in start.items()} == want and all(set(v["on"]) == {red} and v["panel"] == red and v["pins"] == want[k] for k, v in start.items()), f"cinco trancas com 2, 2, 3, 3 e 4 travas fechadas e lâmpadas vermelhas ({ {k: v['parts'] for k, v in start.items()} } peças na versão sem modelo)")
    row(set((get("absent") or {}).get("on", [])) == {off} and get("absent")["panel"] == off, f"sem o Lendário, tudo apagado ({get('absent')})")
    row(all(v == ["Hackear", 0, True] for v in (get("prompt") or {"": 0}).values()), f"o botão é um toque: {get('prompt')}")
    row(get("open") == [True] * 5 + ["PLUGANDO..."], f"tocou: o aparelho abre, a barra das armas e os outros botões saem, as teclas são dele e a vitrine fica com a pessoa ({get('open')})")
    film = get("film") or {}
    row(get("started") is True and film.get("act") == "Vault" and film.get("filmed") is True and film.get("camera") == "Scriptable" and film.get("hud") is False and film.get("device") is True and film.get("order", 0) > 25, f"a cena começa com a câmera; o resto da tela sai e o aparelho fica por cima das faixas ({film})")
    plug = film.get("plug") or [9, 9, 9]
    row(abs(plug[0]) < 0.1 and plug[2] < -2.4 and film.get("still", 9) < 0.01, f"a tomada fica virada para o ladrão, e ele não sai do lugar de verdade ({plug})")
    pop = get("pop") or {}
    row(get("first") == [True, 1, 2] and pop.get("popped") == 1 and pop.get("part") == "Pop" and pop.get("alarm") == 0 and pop["look"]["on"] == [green, red] and pop["look"]["pins"] == 1 and pop.get("said") == "SÓ FALTA UMA!", f"primeira trava: estoura na cena, o pregador voa, a lâmpada fica verde, sem alarme ({pop})")
    shock = get("shock") or {}
    row(shock.get("popped") == 1 and shock.get("part") == "Shock" and shock.get("alarm") == 1 and shock.get("said") == "LEVOU CHOQUE!" and shock.get("filmed") is True, f"errou: choque na cena, um alarme, e a trava que já foi continua aberta ({shock})")
    row(shock.get("hop", 0) > 0.4 and (get("hatBack") or 0) < 0.001, f"o chapéu pula {shock.get('hop', 0):.2f} studs no choque e volta para o lugar exato")
    row(str(get("retry")).startswith("DE NOVO EM") and get("again") == [2, True], f"conta e traz outra rodada da mesma trava ({get('retry')}, {get('again')})")
    row(get("opened") is True and get("gave") == [[1, "Pastelaria", "Lendario", 720]] and get("robbed") == 1, f"abriu: o item é entregue uma vez, pelo preço de sempre ({get('gave')})")
    after = get("after") or {}
    row(after.get("held") == 0 and after.get("alarm") == 1 and "busy" not in after and after.get("prompts") is True and after.get("keys") is True and after.get("said") == "ABRIU! É NOSSO!" and (get("closed") or 9) < 1.3, f"abriu, ainda em silêncio: tudo volta para a pessoa e o aparelho some em {get('closed')} s ({after})")
    rang = get("rang") or [9, ""]
    row(2.8 < rang[0] < 4 and rang[1] in ("Grab", "Leave"), f"o alarme da abertura toca {rang[0]:.1f} s depois, com o item já na mão dele ({rang[1]})")
    order = get("seen") or []
    row(order[:1] == ["Enter"] and "Work" in order and "Pop" in order and "Shock" in order and order[-3:] == ["Last", "Grab", "Leave"] and get("over") is True, f"a cena inteira, ao vivo: {' > '.join(order)}")
    row((get("gap") or 9) < 0.06 and (get("ropes") or 0) >= 7 and (get("tool") or 0) > 8, f"as mãos no lugar (erro de {get('gap') or 9:.3f}), o fio pendurado ({get('ropes')} pedaços) e o aparelho na mão ({get('tool')} peças)")
    done = get("done") or {}
    row(done.get("camera") == "Custom" and done.get("eye", 9) < 0.1 and done.get("hud") is True and done.get("left") == 0 and done.get("titles") == 1 and done.get("straight") is True and done.get("still", 9) < 0.01, f"no fim a câmera, a tela e o corpo voltam, com um ASSALTO! só e sem sobrar peça ({done})")
    row(done.get("taken") is True and done.get("gone") == 1 and done["look"]["on"] == [green, green] and done["look"]["pins"] == 0, "o item saiu da vitrine, e a tranca fica aberta, verde, até a rodada seguinte")
    row(get("twice") == [0, "1 LOOT_TAKEN", 1], f"o mesmo item não sai duas vezes ({get('twice')})")
    pal = get("pal") or {}
    row(pal.get("on") is True and pal.get("act") == "Vault" and pal.get("filmed") is False and pal.get("mine") is False and pal.get("camera") == "Custom" and pal.get("gui") is True and pal.get("prompt") is False, f"o amigo mexendo: eu vejo o boneco dele fazer tudo, sem câmera e sem o botão ({pal})")
    row(get("busy") == ["1 HACK_BUSY", True, 2], f"um hacker por vitrine ({get('busy')})")
    palpop = get("palPop") or [0, "", {"on": []}]
    row(palpop[0] == 1 and palpop[1] == "Pop" and palpop[2]["on"] == [green, red, red], f"a trava dele estoura na minha tela também ({palpop[:2]})")
    row(get("palLeft") == ["2 HACK_AWAY", 0, True], f"ele foi embora: perde o sinal, sem alarme, e a cena acaba ({get('palLeft')})")
    row(bool(get("closes")) and get("closes")["on"] == [red] * 3 and get("closes")["pins"] == 3 and get("palPrompt") is True, f"sem ninguém mexendo as travas fecham de novo e o botão volta ({get('closes')})")
    calm = get("calm") or [-1, True, "", [], 0]
    row(calm[0] > 0 and calm[1] is False and calm[2] == "Custom" and calm[3] == [[1, "Eletronicos", "Lendario", 96000]] and calm[4] == 1, f"menos movimento e gráficos leves: sem câmera, o desafio inteiro em {calm[0]:.1f} s ({calm[3]})")
    cost = get("cost") or [99, 99, 0]
    row(cost[0] < 1.2, f"o que custa a cena: {cost[0]:.3f} ms por quadro (o pior, {cost[1]:.1f} ms, em {cost[2]} quadros)")
    row(get("stop") == [0, 0, True, True], f"fechou no X: a vitrine fica livre, sem alarme ({get('stop')})")
    row(get("bag") == [0, "1 ROB_CARRYING"], f"com malote na mão não começa ({get('bag')})")
    row(get("knocked") is True, "tonto larga o aparelho")
    joia = get("joia") or [-1, [], 0, False]
    row(joia[0] > 0 and joia[1] == [[1, "Joalheria", "Lendario", 480000]] and joia[2] == 0 and get("joiaRang") == 1 and joia[3] is True, f"Joalheria: quatro travas sem errar em {joia[0]:.1f} s em silêncio, e um alarme só, depois de abrir ({joia[1]})")
    row(get("guardFar") == [True, "Scriptable", False], f"segurança atrás, longe: a câmera e o desafio seguem ({get('guardFar')})")
    row(get("guardNear") == [False, "Custom", True, True, True, 1], f"chegou perto: a câmera volta para a pessoa, o aparelho avisa em vermelho e o desafio continua ({get('guardNear')})")
    row(get("guardPop") == [1, 0] and get("nudge") == [True, 1], f"com ele perto dá para acertar, em silêncio, e um toque de 0,1 s no direcional não larga ({get('guardPop')}, {get('nudge')})")
    row(get("hit") == [True, True, "1 HACK_HURT", 1, 0, True, True], f"levou uma pancada: larga tudo, sem alarme, e a trava que já soltou espera ({get('hit')})")
    walk = get("walk") or [False, 9]
    row(get("resume") == 2 and walk[0] is True and walk[1] < 0.9 and walk[2:] == [True, True, True, True, 0], f"voltou: continua na trava 2; andou: larga em {walk[1]:.2f} s e está livre para fugir ({walk})")
    row(get("finale") == [False, False, True, "Scriptable", 1], f"começou com ele perto, sem câmera; ele foi embora: a abertura passa na câmera ({get('finale')})")
    row(get("left") == 0, f"nada sobra no mapa ({get('left')})")
    sits, clear = get("sits") or {}, {}
    for name, (width, height) in {"celular": (750, 381), "empe": (390, 844), "tablet_empe": (1032, 1375)}.items():
        up, wide, _ = sits.get(name) or (0, 9999, 0)
        jump, top = (70, 90) if min(width, height) <= 500 else (120, 210)  # o botão de pular do Roblox: tamanho e altura do topo dele
        clear[name] = wide <= width and ((width + wide) / 2 <= width - jump * 1.5 + 10 or up >= top)
    row(len(clear) == 3 and all(clear.values()) and sits["pc"][0] == sits["celular"][0], f"o aparelho cabe na tela e não cobre o pulo, deitado e em pé ({sits})")
    noise = [m["text"][:220] for m in result.get("logs", []) if m["kind"] == "MessageError" or re.search(r"VaultLock|Hack|Rob|Loot|ClientCheck|\[FX\]", m["text"])]
    row(not noise, f"nenhum erro nem aviso dos nossos módulos {noise[:4] if noise else ''}")
    return lines, bad


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    result = game_check.run_one("do hacker da vitrine", script, "240s")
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
