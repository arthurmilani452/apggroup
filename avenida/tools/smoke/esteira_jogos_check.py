#!/usr/bin/env python3
"""
Confere os seis mini-jogos da esteira e o quadro deles num servidor do Roblox de verdade, o caminho inteiro: a tela (TreadmillPicker, TreadmillGames,
TreadmillStage, TreadmillParts e TreadmillRun) e o servidor (Treadmill e TreadmillReferee), todos do avenida/src, com um "jogador" que clica no quadro
e joga certinho no mouse, no dedo, no teclado e no controle, e um vizinho que joga na esteira dele ao mesmo tempo.

    python3 avenida/tools/smoke/esteira_jogos_check.py                      # confere
    python3 avenida/tools/smoke/esteira_jogos_check.py --dump volta.json    # também grava a resposta inteira

O tempo é de mentira (cada quadro vale 1/30 s, para um jogo de 30 s caber em poucos segundos), e também são dublês: os dois jogadores e o save deles, a
rede (0,12 s de ida), a câmera do Roblox (as duas que existem: a que fica onde está e a que segue o boneco, a do celular), os quadros, a esteira
empurrando o boneco, o FX e o BodyAnim (aqui só se anota o que foi pedido). Não exercitado: o personagem de verdade, a rede de verdade, as animações, o
som, e um celular na mão.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import esteira_check  # noqa: E402
import game_check  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402

MODULES = ("PanelBits", *esteira_check.MODULES, "TreadmillCamera", "TreadmillParts", "TreadmillStage", "TreadmillGames", "TreadmillPicker")
KINDS = ("Hop", "Catch", "Laser", "Safe", "Slap", "Stack")
NAMES = dict(Hop="PULA!", Catch="PEGA!", Laser="LASER!", Safe="COFRE!", Slap="CHINELADA!", Stack="PILHA!")


def models():
    """Os modelos do Blender que os jogos e o quadro usam (os que ainda têm ID 0 ficam nas nossas peças)."""
    toys = game_check.read(os.path.join(game_check.SHARED, "TreadmillToys.luau"))
    return sorted(set(re.findall(r'Model = "(\w+)"', toys)) | {"QuadroJogos"})


def client_source(name):
    text, swap = esteira_check.client_source(name, games=True), screens_check.swap
    ours = name in ("TreadmillParts", "TreadmillStage", "TreadmillGames", "TreadmillPicker")
    if ours or name == "TreadmillRun":
        text = text.replace("os.clock()", "_G.Tela.Clock()")
    if ours:
        text = swap(text, 'require(script.Parent:WaitForChild("FX"))', "_G.Tela.FX", name)
        text = text.replace("workspace.CurrentCamera", "(_G.Tela.Camera :: any)")
    if name in ("TreadmillStage", "TreadmillGames"):
        text = swap(text, 'require(script.Parent:WaitForChild("BodyAnim"))', "_G.Tela.BodyAnim", name)
    if name in ("TreadmillPicker", "TreadmillGames"):
        text = swap(text, 'require(script.Parent:WaitForChild("Hud"))', "_G.Tela.Hud :: any", name)
    if name == "TreadmillRun":  # a volta que procura a lona, no mesmo relógio
        text = swap(text, "task.wait(0.2)", "_G.Tela.Wait()", name)
    if name == "TreadmillGames":
        for old, new in (
            ('ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("TreadmillPlay", 20) :: any', "_G.Tela.PlayRemote :: any"),
            ("workspace:GetServerTimeNow()", "_G.Tela.Clock()"),
            ("task.wait(0.1)", "_G.Tela.Wait()"),
            ("humanoid.MoveDirection", "_G.Tela.Move"),
        ):
            text = swap(text, old, new, name)
    if name == "TreadmillPicker":
        text = swap(text, 'ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("TreadmillPick", 20) :: any', "_G.Tela.PickRemote :: any", name)
        text = swap(text, "task.wait(NEAR.Scan)", "_G.Tela.Wait()", name)
    return text


def server_sources():
    """O servidor da esteira e tudo o que ele pede, com o relógio de mentira."""
    texts = dict(game_check.modules(game_check.GAME))
    used, pending = set(), ["Models", "Registry", "RateLimit", "Treadmill"]
    while pending:
        name = pending.pop()
        if name not in used:
            used.add(name)
            pending.extend(game_check.game_requires(texts[name]))
    for name in ("Treadmill", "RateLimit"):
        texts[name] = texts[name].replace("os.clock()", "_G.Tela.Clock()")
    texts["TreadmillReferee"] = screens_check.swap(texts["TreadmillReferee"], "Workspace:GetServerTimeNow()", "_G.Tela.Clock()", "TreadmillReferee")
    return [(n, t) for n, t in sorted(texts.items()) if n in used]


BODY = r"""
local Play, Menu, Sets, Toys = require(Shared.TreadmillPlay), require(Shared.TreadmillMenu), require(Shared.TreadmillSets), require(Shared.TreadmillToys)
local Bot = require(makeFolder(ReplicatedStorage, "BotCheck", { { "Bot", BOT } }).Bot)(Play)
local ok, err = pcall(function()
	local P, V, M, T = Config.TreadmillPlay, Config.FX.TreadmillPlay, Config.FX.TreadmillMenu, Config.PlotLook.Treadmill
	local TELA = _G.Tela
	local function at(where) TELA.At = where end
	at("a montagem")
	Locale.Set("pt")
	local B = T.Belt
	local function treadmill(where, owner, cf)
		where:SetAttribute("Owner", owner)
		local built = where:FindFirstChild("Built") or Instance.new("Folder")
		built.Name, built.Parent = "Built", where
		local m = Instance.new("Model")
		m.Name = "Treadmill"
		local belt = Instance.new("Part")
		belt.Name, belt.Anchored, belt.Size = "Belt", true, Vector3.new(B.X1 - B.X0, B.Top, B.Half * 2)
		belt.CFrame, belt.Parent = cf * CFrame.new((B.X0 + B.X1) / 2, B.Top / 2, 0), m
		m.Parent = built
		return m, belt
	end
	-- lá em cima, longe do mapa de verdade, com o chão (terreno) dois studs mais baixo que o pé da esteira: ela mora do lado de fora, num palco
	Workspace.Terrain:FillBlock(CFrame.new(20, 392, 30), Vector3.new(160, 16, 160), Enum.Material.Grass)
	task.wait(0.3) -- o terreno novo só aparece para as linhas depois de um quadro, e com a altura dele (não a do bloco)
	local dirt = Workspace:Raycast(Vector3.new(20, 480, 30), Vector3.new(0, -200, 0))
	local DOWN = 2
	local HIGH = (if dirt then dirt.Position.Y else 0) + DOWN
	local frame = CFrame.new(20, HIGH, 30) * CFrame.Angles(0, math.rad(50), 0)
	local mine, belt = treadmill(plot, 1, frame)
	local other = Instance.new("Folder")
	other.Name, other.Parent = "Plot2", plots
	local there = CFrame.new(-26, HIGH, 30)
	local theirs, theirBelt = treadmill(other, 2, there)

	-- os corpos: as quinze peças do boneco, para o raio-x do LASER! e a chinela na mão
	local LIMBS = {
		UpperTorso = { 2, 1.6, 1, 0, 0.4, 0 }, LowerTorso = { 2, 0.5, 1, 0, -0.7, 0 }, Head = { 1.2, 1.2, 1.2, 0, 1.6, 0 },
		LeftUpperArm = { 1, 1.2, 1, -1.5, 0.6, 0 }, LeftLowerArm = { 1, 1, 1, -1.5, -0.3, 0 }, LeftHand = { 1, 0.4, 1, -1.5, -1, 0 },
		RightUpperArm = { 1, 1.2, 1, 1.5, 0.6, 0 }, RightLowerArm = { 1, 1, 1, 1.5, -0.3, 0 }, RightHand = { 1, 0.4, 1, 1.5, -1, 0 },
		LeftUpperLeg = { 1, 1.2, 1, -0.5, -1.4, 0 }, LeftLowerLeg = { 1, 1, 1, -0.5, -2.2, 0 }, LeftFoot = { 1, 0.4, 1, -0.5, -2.8, 0 },
		RightUpperLeg = { 1, 1.2, 1, 0.5, -1.4, 0 }, RightLowerLeg = { 1, 1, 1, 0.5, -2.2, 0 }, RightFoot = { 1, 0.4, 1, 0.5, -2.8, 0 },
	}
	local function limbs(who)
		for name, l in LIMBS do
			local p = Instance.new("Part")
			p.Name, p.Anchored, p.CanCollide, p.Size, p.Parent = name, true, false, Vector3.new(l[1], l[2], l[3]), who
		end
		local humanoid = Instance.new("Humanoid")
		humanoid.Parent = who
		return humanoid
	end
	local function pose(who)
		local base = who.HumanoidRootPart.CFrame
		for name, l in LIMBS do who[name].CFrame = base * CFrame.new(l[4], l[5], l[6]) end
	end
	local neighbourBody = body:Clone()
	local humanoid, rivalHumanoid = limbs(body), limbs(neighbourBody)
	local coat = neighbourBody.UpperTorso -- largo e que colide, para a linha da câmera bater nele
	coat.CanCollide, coat.Size = true, Vector3.new(4, 5, 4)
	local function stranger(cf) neighbourBody.HumanoidRootPart.CFrame = cf pose(neighbourBody) end
	local STAND = HIGH + B.Top + 3
	local HOME = there * CFrame.new(0.4, B.Top + 3, 0)
	stranger(HOME)
	neighbourBody.Parent = Workspace
	local mouse = { Icon = "" }
	player.Name, player.GetMouse = "Bia", function() return mouse end
	local neighbour = { Character = neighbourBody, UserId = 2, Name = "Vizinho", DisplayName = "Vizinho" }
	TELA.Players.GetPlayerByUserId = function(_, id) return if id == 1 then player elseif id == 2 then neighbour else nil end
	TELA.Players.GetPlayers = function() return { player, neighbour } end
	local function wall(side, near)
		local p = Instance.new("Part")
		p.Name, p.Anchored, p.Size, p.CFrame, p.Parent = "Muro", true, Vector3.new(30, 24, 1), frame * CFrame.new(3, 10, (near or 5) * side), Workspace
		return p
	end
	local AWAY = CFrame.new(-90, STAND, -60)
	root.CFrame = AWAY

	-- os dublês da tela
	local now, told, sent, picks, sounds, clips, puffs, tossed, loops = 5000, {}, {}, {}, {}, {}, 0, {}, 0
	local waiting, lines = {}, {}
	TELA.Clock = function() return now end
	TELA.Wait = function() table.insert(waiting, coroutine.running()) coroutine.yield() end
	TELA.Move = Vector3.zero
	local steps = {}
	TELA.RunService.PreSimulation, TELA.RunService.PreRender = signal(), signal()
	TELA.RunService.BindToRenderStep = function(_, name, order, fn) steps[name] = { at = order, fn = fn } end
	TELA.RunService.UnbindFromRenderStep = function(_, name) steps[name] = nil end
	local UIS, INSET = TELA.UserInputService, 58
	TELA.Last, TELA.MouseAt = Enum.UserInputType.MouseMovement, Vector2.new(-50, -50)
	UIS.JumpRequest = signal()
	UIS.MouseEnabled = true
	UIS.IsMouseButtonPressed = function() return TELA.Right == true end
	UIS.MouseBehavior = Enum.MouseBehavior.Default
	UIS.GetLastInputType = function() return TELA.Last end
	UIS.GetMouseLocation = function() return TELA.MouseAt + Vector2.new(0, INSET) end
	local ZOOM = 12.5
	local camera = { CameraType = Enum.CameraType.Custom, FieldOfView = 70, ViewportSize = Vector2.new(1280, 720), CFrame = CFrame.new(), Focus = CFrame.new() }
	function camera:WorldToScreenPoint(p) -- sem a faixa de cima do Roblox, como a de verdade
		local a, size = self.CFrame:PointToObjectSpace(p), self.ViewportSize
		local k = size.Y / 2 / math.tan(math.rad(self.FieldOfView) / 2) / math.max(0.01, -a.Z)
		return Vector3.new(size.X / 2 + a.X * k, size.Y / 2 - a.Y * k - INSET, -a.Z), true
	end
	function camera:ScreenPointToRay(x, y)
		local size, half = self.ViewportSize, math.tan(math.rad(self.FieldOfView) / 2)
		local way = Vector3.new((x - size.X / 2) / (size.Y / 2) * half, -(y + INSET - size.Y / 2) / (size.Y / 2) * half, -1)
		return { Origin = self.CFrame.Position, Direction = self.CFrame:VectorToWorldSpace(way).Unit }
	end
	TELA.Camera = camera
	local fxFolder = Instance.new("Folder")
	fxFolder.Name, fxFolder.Parent = "FXCheck", Workspace
	-- um modelo "do Blender" de mentira, com as nossas peças e os nomes de lá (o rótulo antes do _), o pivô no meio da caixa e a peça Pivot na origem
	local function double(name)
		local model = Instance.new("Model")
		model.Name = name
		local function add(row, label)
			local p = Instance.new("Part")
			p.Name, p.Anchored, p.CanCollide, p.CanQuery, p.Size = label .. "_FF0000", true, false, false, Vector3.new(row.Size[1], row.Size[2], row.Size[3])
			p.CFrame, p.Parent = CFrame.new(row.At[1], row.At[2], row.At[3]) * CFrame.Angles(0, math.rad(row.At[5] or 0), 0) * CFrame.Angles(math.rad(row.At[4] or 0), 0, math.rad(row.At[6] or 0)), model
		end
		if name == M.Model then
			for _, row in Menu.Rows() do add(row, row.Part) end
			for n, kind in Menu.Kinds do local right, up = Menu.Spot(n) add({ Size = { 1.2, 1.2, 0.5 }, At = { -right, up, -0.3 } }, kind) end
		else
			for thing, m in Toys.Models do
				if m.Model == name then for _, row in Toys.Rows(thing) do add(row, m.Only or "Peca") end end
			end
		end
		add({ Size = { 0.1, 0.1, 0.1 }, At = { 0, 0, 0 } }, "Pivot")
		model:FindFirstChild("Pivot_FF0000").Name = "Pivot"
		model:PivotTo(CFrame.new(3, 40, 2))
		return model
	end
	TELA.FX = {
		Folder = function() return fxFolder end, Play = function() end, Puff = function() puffs += 1 end, Loop = function() loops += 1 return nil end,
		Sound = function(name, _, volume) table.insert(sounds, { name = name, volume = volume or 1, at = now }) end,
		Block = function(parent, size, rgb, shape)
			local p = Instance.new("Part")
			p.Anchored, p.CanCollide, p.CanQuery, p.Size, p.Color, p.Shape, p.Parent = true, false, false, size, Color3.fromRGB(rgb[1], rgb[2], rgb[3]), shape or Enum.PartType.Block, parent
			return p
		end,
		Prop = function(name)
			if TELA.Doubles and (string.find(name, "^Jogo") or name == M.Model) then return double(name) end
			local from = not TELA.NoModels and ReplicatedStorage.Models3D:FindFirstChild(name)
			return if from then from:Clone() else nil
		end,
		Made = function(name)
			local model = TELA.FX.Prop(name)
			local pivot = model and model:FindFirstChild("Pivot", true)
			if model and pivot then
				model.PrimaryPart, model.WorldPivot = nil, pivot.CFrame
				pivot:Destroy()
			end
			return model
		end,
		Toss = function(thing, _, _, _, _, floor)
			table.insert(tossed, thing.Name)
			r.floors = r.floors or { 99, -99 }
			r.floors[1], r.floors[2] = math.min(r.floors[1], floor - HIGH), math.max(r.floors[2], floor - HIGH)
			thing:Destroy()
		end,
	}
	TELA.BodyAnim = { Play = function(who, name) table.insert(clips, { who = who, name = name, at = now }) return function() end end }
	TELA.Hud = { Screen = function(dock)
		local w, h, S = camera.ViewportSize.X, camera.ViewportSize.Y, Config.UI.Scale
		return { W = w, H = h, Touch = TELA.Phone == true, Scale = math.clamp(math.min(w / S.RefW, h / S.RefH), S.Min, S.Max), Inset = Config.UI.TopInset, Dock = dock.Y, DockW = dock.X }
	end, Dock = function() end }
	local screen = Instance.new("ScreenGui")
	screen.Name, screen.Parent = "Avenida", playerGui
	local stick = Instance.new("Frame")
	stick.Name = "DynamicThumbstickFrame"
	-- o que está embaixo do dedo: a área do direcional (os 40% da esquerda) e, nos jogos que pedem, o botão invisível nosso (o resto)
	local function covers(x, y)
		local list, shield = {}, screen:FindFirstChild("TreadmillShield")
		if TELA.Phone and x < 0.4 * camera.ViewportSize.X and y > camera.ViewportSize.Y / 3 then table.insert(list, stick) end
		if shield and shield.Visible and x >= 0.4 * camera.ViewportSize.X then table.insert(list, shield) end
		return list, #list > 0 and list[#list] == shield
	end
	player.FindFirstChildOfClass = function(_, class)
		return if class == "PlayerGui" then { GetGuiObjectsAtPosition = function(_, x, y) return (covers(x, y)) end, FindFirstChild = function() return nil end } elseif class == "Backpack" then bag else nil
	end

	-- o servidor: o de verdade, com o save, a base e os avisos de mentira
	local Registry, Referee, Treadmill = require(GameFolder.Registry), require(GameFolder.TreadmillReferee), require(GameFolder.Treadmill)
	local function save() return { CanSave = true, Final = false, Data = defaultData() } end
	local saves, notes, logged, pushes = { [player] = save(), [neighbour] = save() }, {}, {}, 0
	local plotOf = { [player] = plot, [neighbour] = other }
	local function remoteEvent() return { OnServerEvent = signal() } end
	Registry.Data = { Get = function(who) return saves[who] end }
	Registry.Plots = { Of = function(who) return plotOf[who] end }
	Registry.RateLimit = require(GameFolder.RateLimit)
	Registry.Economy = { Push = function() pushes += 1 end, applyMovement = function() end }
	Registry.Analytics = { Log = function(who, event, value, fields) table.insert(logged, { who = who.Name, event = event, value = value, jogo = fields.jogo, medalha = fields.medalha, veio = fields.veio }) end }
	Registry.Remotes = {
		TreadmillRun = remoteEvent(), TreadmillPlay = remoteEvent(), TreadmillPick = remoteEvent(), Event = { FireClient = function() end },
		NotifyPlayer = function(who, key) table.insert(notes, who.Name .. ":" .. key) end,
	}
	local gains = { [player] = 0, [neighbour] = 0 }
	local judgeStep = Referee.Step
	Referee.Step = function(who, ...) -- quanto o juiz mandou somar na barra
		local won = judgeStep(who, ...)
		gains[who] += won
		return won
	end
	Treadmill.Init()
	Treadmill.OnPlot(player)
	Treadmill.OnPlot(neighbour)
	local function send(name, ...) -- a rede: 0,12 s de ida
		local args = table.pack(...)
		table.insert(lines, { now + 0.12, function() Registry.Remotes[name].OnServerEvent:Fire(table.unpack(args, 1, args.n)) end })
	end
	TELA.RunRemote = { FireServer = function(_, on) table.insert(told, on) send("TreadmillRun", player, on) end }
	TELA.PlayRemote = { FireServer = function(_, id, when, value) table.insert(sent, { id = id, at = when, value = value }) send("TreadmillPlay", player, id, when, value) end }
	TELA.PickRemote = { FireServer = function(_, kind) table.insert(picks, kind) send("TreadmillPick", player, kind) end }

	at("as telas ligando")
	local Run, Games, Picker = require(Client.TreadmillRun), require(Client.TreadmillGames), require(Client.TreadmillPicker)
	task.spawn(Run.Start, screen)
	task.spawn(Games.Start, screen)
	task.spawn(Picker.Start)

	-- a câmera do Roblox: continua da direção que encontra (a do computador) ou desfaz o giro dos outros (a que segue o boneco, a do celular)
	local follow, own = false, nil
	local function robloxCamera()
		local look = camera.CFrame.LookVector
		if follow then look = own or look end
		if TELA.Pan then
			look = CFrame.Angles(0, TELA.Pan, 0) * look
			if follow then own = look end
		end
		local focus = root.Position + Vector3.new(0, 1.5, 0)
		camera.Focus = CFrame.new(focus)
		camera.CFrame = CFrame.lookAt(focus - look * ZOOM, focus)
	end
	local count, tick, eachFrame = 0, 0, nil
	local function onBelt() local a = belt.CFrame:PointToObjectSpace(root.Position) return math.abs(a.X) < belt.Size.X / 2 and math.abs(a.Z) < belt.Size.Z / 2 and a.Y > 0 end

	-- o vizinho: corre e joga certinho, com a hora exata de cada toque
	local rival = { on = false, told = 0, id = 0, late = 0 }
	local function rivalStep()
		if not rival.on then return end
		if now - rival.told > 0.7 then
			rival.told = now
			send("TreadmillRun", neighbour, true)
		end
		local info = Play.Decode(theirs:GetAttribute("Game"))
		if info and info.Id ~= rival.id then rival.id, rival.game, rival.presses, rival.start = info.Id, Play.Make(info.Kind, info.Seed), {}, info.Start end
		while info and not rival.idle do
			local p = Bot.Next(rival.game, rival.presses)
			if not p or rival.start + p.T > now then break end
			table.insert(rival.presses, { T = p.T, V = p.V })
			send("TreadmillPlay", neighbour, info.Id, rival.start + p.T, p.V)
		end
	end

	local function step1(target)
		local dt = 1 / 30
		now = target or now + dt
		count += 1
		rivalStep()
		while lines[1] and lines[1][1] <= now do table.remove(lines, 1)[2]() end
		local order = {}
		for _, s in steps do table.insert(order, s) end
		table.insert(order, { at = Enum.RenderPriority.Camera.Value, fn = robloxCamera })
		table.sort(order, function(a, b) return a.at < b.at end)
		for _, s in order do s.fn(dt) end
		if humanoid.Jump then TELA.Jumped = (TELA.Jumped or 0) + 1 humanoid.Jump = false end
		TELA.RunService.PreSimulation:Fire(dt)
		if onBelt() then
			root.CFrame = CFrame.new(root.Position + (belt.AssemblyLinearVelocity * Vector3.new(1, 0, 1) + TELA.Move * humanoid.WalkSpeed) * dt) * root.CFrame.Rotation
		end
		pose(body)
		TELA.RunService.PreRender:Fire(dt)
		if count % 3 == 0 then
			local list = waiting
			waiting = {}
			for _, co in list do task.spawn(co) end
		end
		tick += dt
		if tick >= Config.Treadmill.CheckEvery then
			Treadmill.Step(player, tick)
			Treadmill.Step(neighbour, tick)
			tick = 0
		end
		if eachFrame then eachFrame() end
		if count % 40 == 0 then task.wait() end
	end
	local function frames(n) for _ = 1, n do step1() end end
	local function call(model) return Play.Decode((model or mine):GetAttribute("Game")) end
	local function waitGame(limit, model) for _ = 1, limit * 30 do if call(model) then return call(model) end step1() end return nil end
	local function waitOver(limit, model) for _ = 1, limit * 30 do if not call(model) then return true end step1() end return false end
	local function named(name) local n = 0 for _, d in fxFolder:GetChildren() do if d.Name == name then n += 1 end end return n end
	local function folderOf() return fxFolder:FindFirstChild("TreadmillGame") end
	local function clipCount(name, who) local n = 0 for _, c in clips do if c.name == name and c.who == (who or body) then n += 1 end end return n end
	local function reset() table.clear(clips) table.clear(sent) table.clear(picks) table.clear(sounds) table.clear(told) table.clear(tossed) gains[player], gains[neighbour], puffs, TELA.Jumped = 0, 0, 0, 0 end
	local function eyeSide() return if frame:PointToObjectSpace(camera.CFrame.Position).Z >= 0 then 1 else -1 end -- de que lado da lona está a câmera
	local function angle(a, b) return math.deg(math.acos(math.clamp(a:Dot(b), -1, 1))) end
	local function count2(where) local n = 0 for _, d in where:GetDescendants() do if d:IsA("BasePart") then n += 1 end end return n end
	r.texts = {}
	local function written() -- todo texto solto no ar em volta de quem corre: nenhum (o placar é feito de peças)
		for _, where in { body, fxFolder } do
			for _, d in where:GetDescendants() do
				if d:IsA("BillboardGui") and d.Enabled and not table.find(r.texts, d.Name) then table.insert(r.texts, d.Name) end
			end
		end
	end
	local BEHIND = CFrame.lookAt(Vector3.zero, frame:VectorToWorldSpace(Vector3.new(-math.cos(math.rad(17)), -math.sin(math.rad(17)), 0))) -- a câmera de sempre de quem corre
	local ONBELT = belt.CFrame * CFrame.new(0, belt.Size.Y / 2 + 3, 0)
	local function sit() root.CFrame, camera.CFrame, own = ONBELT, BEHIND, BEHIND.LookVector end
	local function window(w, h, phone) camera.ViewportSize, TELA.Phone = Vector2.new(w, h), phone or nil end

	-- o quadro na tela: o meio e o tamanho de cada botão, medidos nas peças que estão no mundo (as nossas ou as do modelo de verdade: Quadro_<cor>)
	local function plateOf(m)
		for _, p in m:GetDescendants() do if p:IsA("BasePart") and (p.Name == "Quadro" or string.find(p.Name, "^Quadro_")) then return p end end
		return nil
	end
	local function board(of)
		local best, near = nil, 40
		for _, m in fxFolder:GetChildren() do
			if m.Name == "TreadmillMenu" then
				local plate = plateOf(m)
				local far = if plate then (plate.Position - of.Position).Magnitude else 99
				if far < near then best, near = m, far end
			end
		end
		return best
	end
	local function rings(m) -- os seis aros, na ordem dos botões (de cima para baixo e da esquerda para a direita de quem olha)
		local plate = plateOf(m)
		local list = {}
		for _, p in m:GetDescendants() do
			if p:IsA("BasePart") and string.find(p.Name, "^Aro") and p.Size.Y > 0.17 * math.max(plate.Size.X, plate.Size.Y, plate.Size.Z) and p.Transparency < 0.5 then
				local a = plate.CFrame:PointToObjectSpace(p.Position)
				table.insert(list, { part = p, x = -a.X, y = a.Y })
			end
		end
		table.sort(list, function(a, b) return if math.abs(a.y - b.y) > 0.5 then a.y > b.y else a.x < b.x end)
		return list
	end
	local function spot(ring) -- (x, y) do meio e o menor lado, em pixels
		local p, low, high = ring.part, Vector2.new(1e5, 1e5), Vector2.new(-1e5, -1e5)
		local deep = p.Size.Z < p.Size.X -- o aro do modelo é fino no Z; o nosso, um cilindro, no X
		for i = 0, 23 do
			local a = i / 24 * 2 * math.pi
			local u, v = math.sin(a) * p.Size.Y / 2, math.cos(a) / 2
			local s = camera:WorldToScreenPoint(p.CFrame * (if deep then Vector3.new(v * p.Size.X, u, 0) else Vector3.new(0, u, v * p.Size.Z)))
			low, high = low:Min(Vector2.new(s.X, s.Y)), high:Max(Vector2.new(s.X, s.Y))
		end
		local mid = (low + high) / 2
		return mid.X, mid.Y, math.min(high.X - low.X, high.Y - low.Y), low, high
	end

	-- as mãos
	local function finger(x, y, dx) -- um toque; com dx, um arrasto
		TELA.Last = Enum.UserInputType.Touch
		local _, ours = covers(x, y)
		local i = { UserInputType = Enum.UserInputType.Touch, KeyCode = Enum.KeyCode.Unknown, UserInputState = Enum.UserInputState.Begin, Position = Vector3.new(x, y, 0) }
		UIS.InputBegan:Fire(i, ours)
		if dx then
			i.UserInputState, i.Position = Enum.UserInputState.Change, Vector3.new(x + dx, y + 4, 0)
			UIS.InputChanged:Fire(i, ours)
		end
		i.UserInputState = Enum.UserInputState.End
		UIS.InputEnded:Fire(i, ours)
	end
	local function click(x, y)
		TELA.Last, TELA.MouseAt = Enum.UserInputType.MouseButton1, Vector2.new(x, y)
		local i = { UserInputType = Enum.UserInputType.MouseButton1, KeyCode = Enum.KeyCode.Unknown, UserInputState = Enum.UserInputState.Begin, Position = Vector3.new(x, y, 0) }
		UIS.InputBegan:Fire(i, false)
		UIS.InputEnded:Fire(i, false)
	end
	local function key(code)
		TELA.Last = Enum.UserInputType.Keyboard
		local fn = binds["AvenidaEsteiraTeclas"]
		if fn then
			fn(nil, Enum.UserInputState.Begin, { KeyCode = code })
			fn(nil, Enum.UserInputState.End, { KeyCode = code })
		end
	end
	local function space() TELA.Last = Enum.UserInputType.Keyboard UIS.JumpRequest:Fire() end
	local function button(name, code) TELA.Last = Enum.UserInputType.Gamepad1 if binds[name] then binds[name](nil, Enum.UserInputState.Begin, { KeyCode = code }) return true end return false end

	-- escolhe um jogo no quadro: com o mouse, com o dedo ou com o controle
	local order = {}
	for n, kind in Menu.Kinds do order[kind] = n end
	r.picks = {}
	local function pick(kind, way)
		at("escolher " .. kind .. " (" .. way .. ")")
		local n, m, began = order[kind], board(belt), now
		local list = if m then rings(m) else {}
		local row = { kind = kind, way = way, rings = #list, ground = not onBelt(), rising = 0 }
		if way == "mouse" then TELA.Last, TELA.MouseAt = Enum.UserInputType.MouseMovement, Vector2.new(-50, -50) frames(8) end -- o do clique de antes pode ter ficado em cima dele
		while list[n] and row.rising < 60 do -- o quadro ainda subindo do jogo de antes: quem clica espera ele chegar
			local was = list[n].part.Position
			step1()
			if (list[n].part.Position - was).Magnitude < 1e-3 then break end
			row.rising += 1
		end
		table.insert(r.picks, row)
		if #list ~= 6 then return nil, row end
		local x, y, size = spot(list[n])
		row.px, row.x, row.y = size, x, y
		if way == "mouse" then
			TELA.Last, TELA.MouseAt = Enum.UserInputType.MouseMovement, Vector2.new(x, y)
			local before = list[n].part.Position
			frames(8)
			row.hand = mouse.Icon ~= ""
			row.up = (list[n].part.Position - before).Magnitude
			click(x, y)
		elseif way == "dedo" then
			finger(x, y)
		else -- o controle: os lados chamam, o alto e o baixo andam, A aperta
			TELA.Last = Enum.UserInputType.Gamepad1
			frames(6)
			row.woke = button("TreadmillPickerMove", Enum.KeyCode.DPadRight)
			frames(6)
			for _ = 2, (n - 1) % 3 + 1 do button("TreadmillPickerMove", Enum.KeyCode.DPadRight) frames(2) end
			if n > 3 then button("TreadmillPickerMove", Enum.KeyCode.DPadDown) frames(2) end
			button("TreadmillPickerPress", Enum.KeyCode.ButtonA)
		end
		local rest = list[n].part.Position
		for _ = 1, 5 do step1() row.dip = math.max(row.dip or 0, (list[n].part.Position - rest).Magnitude) end
		local info = waitGame(4)
		row.got, row.wait = info and info.Kind, info and now - began
		return info, row
	end

	-- joga um jogo inteiro, certinho, cada toque de um jeito
	local turn = 0
	local function hands(kind, value, show, lane)
		local w, h = camera.ViewportSize.X, camera.ViewportSize.Y
		turn += 1
		local way = turn % 4
		if kind == "Hop" or kind == "Safe" or kind == "Stack" then
			if way == 0 then space() elseif way == 1 then TELA.Last = Enum.UserInputType.Touch humanoid.Jump = true elseif way == 2 then finger(w * 0.3, h * 0.55) else click(w * 0.6, h * 0.45) end
		elseif kind == "Laser" then
			if way == 0 then key(if value > 0 then Enum.KeyCode.W else Enum.KeyCode.S) elseif way == 1 then finger(w * 0.2, if value > 0 then h * 0.35 else h * 0.7)
			elseif way == 2 then finger(w * 0.75, if value > 0 then h * 0.2 else h * 0.65) else click(w * 0.5, if value > 0 then h * 0.25 else h * 0.6) end
		elseif kind == "Slap" then
			local x, z = Sets.Hole(value)
			local p = camera:WorldToScreenPoint(frame * Vector3.new(x, V.Head * 0.6, z))
			if way % 2 == 0 then finger(p.X, p.Y) else click(p.X, p.Y) end
		else -- PEGA!: a faixa do lado, na direção em que ela está na tela
			local right = camera.CFrame.RightVector:Dot(frame:VectorToWorldSpace(Vector3.zAxis))
			local s = if right > 0 then value else -value
			if way == 0 then key(if s < 0 then Enum.KeyCode.A else Enum.KeyCode.D) elseif way == 1 then finger(w * (0.5 + 0.3 * s), h * 0.5) elseif way == 2 then finger(w * 0.6, h * 0.5, 60 * s)
			else TELA.Move = frame:VectorToWorldSpace(Vector3.new(0, 0, value)) end
		end
	end
	local function playAll(info, o)
		o = o or {}
		local g, presses, soon = Play.Make(info.Kind, info.Seed), {}, {}
		at("jogar " .. info.Kind)
		local seen = { most = 0, edge = 0, off = 0, letters = 0, clean = true, lens = 0, body = 0 }
		local nextPress = Bot.Next(g, presses)
		local free = 0
		while call() and call().Id == info.Id do
			local target = now + 1 / 30
			while true do
				local due = soon[1]
				if due and due[1] <= target then
					now = math.max(now, due[1])
					table.remove(soon, 1)
					due[2]()
				elseif nextPress and not o.idle and info.Start + nextPress.T <= target and not due then
					now = math.max(now, info.Start + nextPress.T)
					local last = presses[#presses]
					local lane = if last then last.V else 0
					if info.Kind == "Catch" then
						-- duas faixas de uma vez: um passo e, logo depois, o outro
						local dir = math.sign(nextPress.V - lane)
						hands("Catch", dir)
						table.insert(presses, { T = now - info.Start, V = lane + dir })
						free = now + 0.1
						table.insert(soon, { free, function() TELA.Move = Vector3.zero end })
					else
						hands(info.Kind, nextPress.V)
						table.insert(presses, { T = now - info.Start, V = nextPress.V })
					end
					nextPress = Bot.Next(g, presses)
				else
					break
				end
			end
			step1(target)
			local t, f = now - info.Start, folderOf()
			if f then
				seen.most = math.max(seen.most, count2(f))
				if t > 1.6 and t < math.max(g.Last, if info.Kind == "Stack" then 12 else 0) then -- na PILHA!, também com a pilha crescida
					local plate = f:FindFirstChild("Placar")
					for _, d in f:GetChildren() do
						if d.Name == "Letra" or d.Name == "Placar" then
							for _, part in d:GetChildren() do
								local s = camera:WorldToScreenPoint(part.Position)
								local size = camera.ViewportSize
								local ex, ey = math.abs(s.X / size.X * 2 - 1), math.abs((s.Y + INSET) / size.Y * 2 - 1)
								if math.max(ex, ey) > seen.edge then seen.edge, seen.where = math.max(ex, ey), string.format("%s t %.1f x %.2f y %.2f lente %.0f", d.Name, t, s.X / size.X, (s.Y + INSET) / size.Y, camera.FieldOfView) end
							end
						end
					end
					seen.placar = plate ~= nil
					seen.lens = math.max(seen.lens, camera.FieldOfView)
				end
			end
			if o.watch then o.watch(t, g) end
			if t > 60 then break end
		end
		TELA.Move = Vector3.zero
		seen.presses = #presses
		seen.game = g
		return seen
	end
	local function summary(kind, who, seen)
		local toys = Play.DecodeToys((if who == player then mine else theirs):GetAttribute("Toys"))
		return { kind = kind, gain = gains[who], best = toys.Best[kind], medal = toys.Medal[kind], crown = toys.Crown, need = Play.Full and Play.Full(kind) or nil, cheers = clipCount("Escaped", if who == player then body else neighbourBody),
			trips = clipCount("BeltTrip"), sent = #sent, presses = seen and seen.presses, most = seen and seen.most, edge = seen and seen.edge, where = seen and seen.where, lens = seen and seen.lens, placar = seen and seen.placar, left = not table.find(told, false), jumped = TELA.Jumped, sounds = #sounds }
	end
	local function decoders(who) local d = saves[who].Data.Decoders return { d.Comum, d.Raro, d.Epico } end

	-- 1) de longe, os dois quadros já estão lá, um por base; em cada tela os seis botões do meu têm o tamanho do dedo
	at("os quadros")
	window(1280, 720)
	camera.CFrame = BEHIND
	root.CFrame = frame * CFrame.new(18, 3, 2)
	frames(40)
	r.boards = { count = named("TreadmillMenu"), mine = board(belt) and count2(board(belt)), theirs = board(theirBelt) and count2(board(theirBelt)) }
	r.sizes = {}
	sit()
	for _, size in { { 1280, 720 }, { 812, 375, true }, { 390, 844, true }, { 667, 375, true }, { 1920, 1080 } } do
		window(size[1], size[2], size[3])
		frames(45)
		local m = board(belt)
		local row = { w = size[1], h = size[2], least = 999, inside = true }
		for _, ring in if m then rings(m) else {} do
			local _, _, px, low, high = spot(ring)
			row.least = math.min(row.least, px)
			row.inside = row.inside and low.X >= 0 and low.Y >= -INSET and high.X <= size[1] and high.Y <= size[2] - INSET
			row.n = (row.n or 0) + 1
		end
		table.insert(r.sizes, row)
	end

	-- a coroa só entra no mundo com os seis ouros (a peça se chama Coroa nos blocos e Coroa_<cor> no modelo)
	local function crowned()
		for _, d in board(belt) and board(belt):GetDescendants() or {} do if string.match(d.Name, "^%a+") == "Coroa" then return true end end
		return false
	end
	r.early = crowned()
	-- com as peças de verdade (as que têm ID): em cada quadro do jogo, a coisa é a do modelo, com o tamanho e no lugar em que as nossas ficariam (menos o
	-- ponteiro do cofre: o nosso é só a seta, o de verdade traz também o miolo); a cara que
	-- sai do bueiro é a da regra, no bueiro dela e olhando para a câmera; e a chinela está na mão de quem joga
	local parts = require(Client.TreadmillParts)
	r.real = { used = {}, blocks = {}, wrong = {}, faces = 0, blind = 0, hand = 0, loose = 0, sizes = {} }
	local EYES = { Bigode = "FCFAF4", Coxinha = "FCFAF4", Lurdinha = "FCFAF4", Novato = "FCFAF4", Magrela = "FCFAF4", Caramelo = "FFF8EC" }
	local function wrong(text) if not table.find(r.real.wrong, text) and #r.real.wrong < 12 then table.insert(r.real.wrong, text) end end
	for thing, spec in Toys.Models do
		if string.find(spec.Model, "^Jogo") and thing ~= "JogoPonteiro" and ReplicatedStorage.Models3D:FindFirstChild(spec.Model) then
			local a, _, k = parts.Make(thing)
			a:ScaleTo(k)
			a:PivotTo(CFrame.identity)
			local b = parts.FromRows(Toys.Rows(thing))
			local ac, as = a:GetBoundingBox()
			local bc, bs = b:GetBoundingBox()
			local least = math.min(as.X / bs.X, as.Y / bs.Y)
			local most = math.max(as.X / bs.X, as.Y / bs.Y)
			table.insert(r.real.sizes, { thing, least, most, (ac.Position - bc.Position).Magnitude, math.max(as.X, as.Y, as.Z) })
			a:Destroy()
			b:Destroy()
		end
	end
	local function real(info)
		return function(t, g)
			local f = folderOf()
			if not f then return end
			for _, m in f:GetChildren() do
				local n = tonumber(string.match(m.Name, "^cara(%d+)$"))
				if m:IsA("Model") and n and g.Items[n] and info.Kind == "Slap" then
					local item = g.Items[n]
					local who = Toys.Models[if item.Bad then "CaraCaramelo" else item.Thing].Only
					local eyes, low = nil, m:GetPivot()
					for _, d in m:GetDescendants() do
						if d:IsA("MeshPart") then
							local label = string.match(d.Name, "^(%a+)_")
							if label ~= who then wrong(`{d.Name} no lugar de {who}`) end
							if d.Name == who .. "_" .. EYES[who] then eyes = d end
						elseif d:IsA("BasePart") then
							r.real.blocks.Slap = true
						end
					end
					if eyes then
						r.real.faces += 1
						local flat = Vector3.new(1, 0, 1)
						local look, way = low.LookVector * flat, (camera.CFrame.Position - low.Position) * flat
						local ahead = -low:PointToObjectSpace(eyes.Position).Z -- os olhos na frente do modelo (o tombo da pancada gira em volta do olhar)
						local far = angle(look.Unit, way.Unit)
						r.real.far = math.max(r.real.far or 0, far)
						r.real.ahead = math.min(r.real.ahead or 9, ahead)
						if ahead < 0.03 or far > 72 then r.real.blind += 1 end
						local x, z = Sets.Hole(item.Lane)
						local at2 = frame:PointToObjectSpace(low.Position)
						if math.abs(at2.X - x) > 0.3 or math.abs(at2.Z - z) > 0.3 then wrong(string.format("%s fora do bueiro %d (%.1f, %.1f)", who, item.Lane, at2.X, at2.Z)) end
					end
				elseif m.Name == "namao" then
					r.real.hand += 1
					if (m:GetPivot().Position - body.RightHand.Position).Magnitude > 1.6 then r.real.loose += 1 end
				end
				for _, d in m:GetDescendants() do if d:IsA("MeshPart") then r.real.used[info.Kind] = (r.real.used[info.Kind] or 0) + 1 break end end
			end
		end
	end

	-- 2) os seis, um depois do outro, cada um escolhido de um jeito e jogado certinho; o vizinho parado do lado
	r.six, r.starts = {}, {}
	local how = { Hop = { "mouse", 1280, 720 }, Catch = { "dedo", 812, 375, true }, Laser = { "dedo", 390, 844, true }, Safe = { "controle", 1280, 720 }, Slap = { "dedo", 812, 375, true }, Stack = { "mouse", 1920, 1080 } }
	r.decoders = { before = decoders(player) }
	for _, kind in Menu.Kinds do
		local h = how[kind]
		if call() then waitOver(40) end -- um jogo que veio sozinho no meio da troca de tela
		window(h[2], h[3], h[4])
		sit()
		frames(60)
		reset()
		local info = pick(kind, h[1])
		if info then
			local rect = #r.picks
			local was = {} -- o que já estava no mundo antes do jogo (o quadro e a placa da própria esteira)
			for _, m in fxFolder:GetChildren() do was[m] = true end
			local seen = playAll(info, { watch = real(info) })
			frames(20)
			local row = summary(info.Kind, player, seen)
			row.start = info.Start
			table.insert(r.six, row)
			frames(70)
			row.clean = folderOf() == nil and next(steps) == nil
			row.over = {} -- o que ficou no mundo e não estava lá antes
			for _, m in fxFolder:GetChildren() do if not was[m] and #row.over < 6 then table.insert(row.over, m.Name) end end
			row.back = camera.FieldOfView
			row.board = board(belt) ~= nil
			local list = if board(belt) then rings(board(belt)) else {}
			row.gold = list[order[kind]] and list[order[kind]].part.Color:ToHex()
			written()
			local loud, long = 0, {}
			for _, s in sounds do loud = math.max(loud, s.volume) if not table.find(long, s.name) then table.insert(long, s.name) end end
			row.loud, row.names = loud, table.concat(long, ",")
		end
	end
	r.decoders.after = decoders(player)
	r.notes, r.logged = table.clone(notes), table.clone(logged)
	r.save = saves[player].Data.Toys
	r.crown = crowned()
	r.loops = loops

	-- 3) de novo um que já é ouro: nada de prêmio outra vez; e logo depois do que pagou, vale só pela brincadeira
	at("o ouro de novo")
	table.clear(notes)
	window(1280, 720)
	sit()
	frames(30)
	reset()
	local again = pick("Safe", "mouse")
	if again then
		local seen = playAll(again)
		frames(20)
		r.again = summary("Safe", player, seen)
		r.again.decoders, r.again.notes, r.again.start = decoders(player), #notes, again.Start
	end
	frames(70)

	-- 4) do lado da lona: o toque no quadro sobe o boneco e começa; de longe, nada; o quadro do vizinho só balança
	at("subir pelo quadro")
	reset()
	window(812, 375, true)
	frames(20)
	root.CFrame = frame * CFrame.new(2.5, 3, -5.6)
	camera.CFrame, own = BEHIND, BEHIND.LookVector
	frames(60)
	do
		root.Anchored = false -- solto, como o de verdade: preso, ele iria andando
		local info, row = pick("Slap", "dedo")
		root.Anchored = true
		r.climb = { got = info and info.Kind, on = onBelt(), sent = #picks, wait = row.wait, ground = row.ground, px = row.px }
		-- 5) e no meio do jogo ele pula fora: acaba na hora, sem medalha nova e sem prender nada
		if info then
			frames(150)
			root.CFrame = frame * CFrame.new(2, 3, 9)
			local left = now
			waitOver(5)
			r.leave = { after = now - left, over = call() == nil }
			frames(75)
			r.leave.clean = folderOf() == nil and next(steps) == nil
			r.leave.board = board(belt) ~= nil
			r.leave.lens = camera.FieldOfView
		end
	end
	at("de longe")
	reset()
	root.CFrame = frame * CFrame.new(26, 3, 3)
	camera.CFrame, own = BEHIND, BEHIND.LookVector
	frames(60)
	do
		local list = if board(belt) then rings(board(belt)) else {}
		if list[1] then local x, y = spot(list[1]) finger(x, y) end
		frames(30)
		r.far = { rings = #list, sent = #picks, sounds = #sounds, game = call() ~= nil }
		-- e a mensagem direta de quem burla: longe, caído, jogo que não existe
		for _, bad in { "Hop", "Hack", 5, {}, false } do send("TreadmillPick", player, bad) frames(25) end
		r.far.cheat = call() ~= nil
		root.CFrame = ONBELT
		humanoid.Health = 0
		frames(5)
		send("TreadmillPick", player, "Hop")
		frames(20)
		r.far.dead = call() ~= nil
		humanoid.Health = 100
		for _, bad in { "Hack", 5, {}, "hop", false } do send("TreadmillPick", player, bad) frames(25) end
		r.far.bad = call() ~= nil
	end
	at("o quadro do vizinho")
	reset()
	window(1280, 720)
	root.CFrame = there * CFrame.new(6, 3, 1)
	camera.CFrame = CFrame.lookAt(Vector3.zero, Vector3.new(-math.cos(math.rad(12)), -math.sin(math.rad(12)), 0.25))
	own = camera.CFrame.LookVector
	frames(60)
	do
		local list = if board(theirBelt) then rings(board(theirBelt)) else {}
		r.guest = { rings = #list, shake = 0 }
		if list[2] then
			local x, y = spot(list[2])
			local before = list[2].part.Position
			click(x, y)
			for _ = 1, 12 do step1() r.guest.shake = math.max(r.guest.shake, (list[2].part.Position - before).Magnitude) end
		end
		r.guest.sent, r.guest.sounds, r.guest.game = #picks, if sounds[1] then sounds[1].name else "", call(theirs) ~= nil
	end

	-- 6) toques de quem burla: atrasado, adiantado, de outro jogo, de outra pessoa, que não é número, em rajada e o mesmo duas vezes
	at("os toques inválidos")
	reset()
	sit()
	frames(40)
	do
		local info = call() or pick("Hop", "mouse")
		if info then
			local function acts() return #Play.DecodePresses(mine:GetAttribute("Act")) end
			local function press(who, id, when, value) Registry.Remotes.TreadmillPlay.OnServerEvent:Fire(who, id, when, value) end
			frames(140)
			for _, bad in { { player, info.Id, now - P.Lag - 0.2, 0 }, { player, info.Id, now + P.Ahead + 0.2, 0 }, { player, info.Id + 1, now, 0 }, { player, info.Id - 1, now, 0 }, { player, info.Id, 0 / 0, 0 },
				{ player, info.Id, "agora", 0 }, { player, tostring(info.Id), now, 0 }, { player, info.Id, now, 0 / 0 }, { player, info.Id, now, 99 }, { player, info.Id, now, "x" }, { player, nil, nil, nil }, { neighbour, info.Id, now, 0 } } do
				press(bad[1], bad[2], bad[3], bad[4])
				frames(4)
			end
			r.bad = { kind = info.Kind, wrong = acts() }
			local value = if info.Kind == "Laser" then 1 elseif info.Kind == "Slap" then 2 elseif info.Kind == "Catch" then 1 else 0
			local when = now
			for _ = 1, 5 do press(player, info.Id, when, value) end
			r.bad.twice = acts()
			for i = 1, 60 do press(player, info.Id, now + i * 1e-4, value) end
			r.bad.burst = acts()
			waitOver(40)
		end
	end
	frames(70)

	-- 7) dois ao mesmo tempo: eu no COFRE!, o vizinho na PILHA!; cada um ganha o seu, e a minha tela mostra os dois
	at("dois ao mesmo tempo")
	reset()
	table.clear(notes)
	saves[player], saves[neighbour] = save(), save()
	Referee.Forget(player) -- como quem saiu do jogo e entrou de novo: o primeiro dele já paga
	stranger(HOME)
	rival.on = true
	sit()
	frames(45)
	do
		local both, most = 0, 0
		send("TreadmillPick", neighbour, "Stack")
		local info = pick("Safe", "mouse")
		if info then
			local seen = playAll(info, { watch = function() both = math.max(both, named("TreadmillGame")) end })
			waitOver(40, theirs)
			frames(30)
			r.two = { mine = summary("Safe", player, seen), theirs = summary("Stack", neighbour), both = both, notes = table.concat(notes, " "), decoders = { decoders(player), decoders(neighbour) } }
		end
	end
	frames(80)
	-- 8) só o jogo do vizinho, comigo do lado: aparece aqui, com o boneco dele, sem som, sem mexer na câmera nem nos toques
	at("o jogo do vizinho")
	root.CFrame = there * CFrame.new(8, 3, 6)
	camera.CFrame = CFrame.lookAt(Vector3.zero, Vector3.new(-1, -0.3, -0.4))
	own = camera.CFrame.LookVector
	if call(theirs) then waitOver(45, theirs) end
	frames(30)
	reset()
	r.near = {}
	for _, kind in { "Slap", "Laser", "Hop" } do
		send("TreadmillPick", neighbour, kind)
		local info = waitGame(3, theirs)
		local look, shown, moved, alone, most = camera.CFrame.LookVector, false, 0, true, 0
		while info and call(theirs) and call(theirs).Id == info.Id do
			step1()
			shown = shown or folderOf() ~= nil
			moved = math.max(moved, angle(look, camera.CFrame.LookVector))
			alone = alone and next(steps) == nil
			if folderOf() then most = math.max(most, count2(folderOf())) end
		end
		frames(60)
		local row = summary(kind, neighbour)
		row.shown, row.moved, row.alone, row.most, row.clean, row.quiet = shown, moved, alone, most, folderOf() == nil, #sounds == 0
		table.insert(r.near, row)
		reset()
	end
	-- 9) no nível máximo e com o save que não pode gravar: joga, mas não paga
	at("o nível máximo e o save preso")
	do
		local full = save()
		full.Data.Treadmill.Level = 9999
		saves[neighbour] = full
		frames(30)
		send("TreadmillPick", neighbour, "Safe")
		waitGame(3, theirs)
		waitOver(45, theirs)
		frames(10)
		r.top = summary("Safe", neighbour)
		r.top.decoders = decoders(neighbour)
		reset()
		saves[neighbour] = save()
		saves[neighbour].CanSave = false
		frames(30)
		send("TreadmillPick", neighbour, "Safe")
		waitGame(3, theirs)
		waitOver(45, theirs)
		frames(10)
		r.stuck = { toys = saves[neighbour].Data.Toys, decoders = decoders(neighbour) }
		saves[neighbour] = save()
	end
	rival.on = false

	-- 10) escolheu e não tocou em nada: vai embora sozinho, sem prêmio e sem medalha
	at("ninguém tocou")
	sit()
	frames(45)
	if call() then waitOver(45) end
	frames(60)
	reset()
	saves[player] = save()
	do
		local info = pick("Laser", "mouse")
		if info then
			playAll(info, { idle = true })
			r.idle = { lasted = now - info.Start, gain = gains[player], best = saves[player].Data.Toys.Best.Laser, cheers = clipCount("Escaped"), running = not table.find(told, false) }
			frames(75)
		end
	end
	-- 11) sozinhos: vem um a cada 35 a 40 s, nunca o mesmo duas vezes seguidas (aqui ninguém toca neles)
	at("os que vêm sozinhos")
	r.alone = {}
	for _ = 1, 4 do
		local info = waitGame(60)
		if not info then break end
		table.insert(r.alone, { kind = info.Kind, start = info.Start })
		waitOver(45)
	end
	frames(60)

	-- 12) gente parada na frente da câmera; muro do lado; beco; a pessoa gira a câmera; puxa para trás
	at("a câmera")
	local START = CFrame.lookAt(Vector3.zero, (frame:VectorToWorldSpace(Vector3.new(0.3, -0.35, 0.9))).Unit) -- olhando de frente e de lado, longe do lugar do jogo
	local function fromSide() sit() camera.CFrame, own = START, START.LookVector frames(6) end
	local function start(kind) -- o pedido direto: a câmera está virada para longe do quadro
		if call() then waitOver(45) frames(45) end
		fromSide()
		send("TreadmillPick", player, kind)
		return waitGame(3)
	end
	reset()
	do
		local info, crowd, view = start("Hop"), {}, {}
		if info then
			playAll(info, { watch = function(t, g)
				written()
				if t > 3 then
					stranger(frame * CFrame.new(3, STAND - HIGH, if t >= 5 and t < 7 then 5 else -4))
					if t > 3.2 and t < 5 then crowd.near = coat.LocalTransparencyModifier elseif t > 5.2 and t < 7 then crowd.far = coat.LocalTransparencyModifier elseif t > 7.2 and t < g.Last then crowd.again = coat.LocalTransparencyModifier end
				end
				if t > g.Items[1].At - P.Fly and t < g.Last then
					local back, seat = frame:VectorToObjectSpace(-camera.CFrame.LookVector), Play.View("Hop", ZOOM, 1, 1280 / 720)
					view.off = math.max(view.off or 0, math.abs(math.abs(math.deg(math.atan2(back.Z, back.X))) - seat.Yaw), math.abs(math.deg(math.asin(back.Y)) + seat.Pitch))
				end
			end })
			frames(75)
			crowd.after = coat.LocalTransparencyModifier
			r.crowd, view.back, view.lens = crowd, angle(camera.CFrame.LookVector, START.LookVector), camera.FieldOfView
			r.view = view
		end
	end
	stranger(HOME)
	do
		fromSide()
		local from = eyeSide()
		local fence = wall(from)
		local info = start("Catch")
		if info then
			playAll(info, { idle = true, watch = function(t) if t > 3 and t < 8 then r.walled = { from = from, at = eyeSide(), lens = camera.FieldOfView } end end })
		end
		fence:Destroy()
		frames(60)
	end
	do
		local info, jump, was, free = start("Hop"), 0, nil, nil
		if info then
			playAll(info, { idle = true, watch = function(t)
				if t > 3 and t < 3.4 then TELA.Right, TELA.Pan = true, math.rad(3) UIS.InputChanged:Fire({ UserInputType = Enum.UserInputType.MouseMovement, KeyCode = Enum.KeyCode.Unknown, Position = Vector3.new(5, 0, 0) }, false)
				else TELA.Right, TELA.Pan = false, nil end
				if was and t > 2.9 and t < 5 then jump = math.max(jump, angle(was, camera.CFrame.LookVector)) end
				was = camera.CFrame.LookVector
				if t > 4 and not free then free = was end
				if t > 4 and t < 8.5 then r.panned = math.max(r.panned or 0, angle(free, was)) end
			end })
			r.panJump = jump
			frames(75)
			r.panLens = camera.FieldOfView
		end
	end
	do -- num beco largo a câmera ainda cabe: chega mais perto e fica entre os muros
		local alley = { wall(1, 6.5), wall(-1, 6.5) }
		local info = start("Hop")
		if info then
			playAll(info, { idle = true, watch = function(t)
				if t > 3 and t < 6 then
					local eye = frame:PointToObjectSpace(camera.CFrame.Position)
					r.lane = { side = math.max(if r.lane then r.lane.side else 0, math.abs(eye.Z)), lens = camera.FieldOfView, far = (camera.CFrame.Position - root.Position).Magnitude }
				end
			end })
		end
		for _, p in alley do p:Destroy() end
		frames(60)
	end
	do
		local alley = { wall(1, 3.4), wall(-1, 3.4) }
		local info = start("Hop")
		if info then
			local before = camera.CFrame.LookVector
			frames(90)
			r.alley = { moved = angle(before, camera.CFrame.LookVector), lens = camera.FieldOfView }
			local look = camera.CFrame.LookVector * Vector3.new(1, 0, 1)
			TELA.Move = -look.Unit
			frames(20)
			r.quit = { gone = folderOf() == nil, off = table.find(told, false) ~= nil }
			TELA.Move = Vector3.zero
			root.CFrame = AWAY
			frames(45)
			r.quit.over, r.quit.lens = call() == nil, camera.FieldOfView
		end
		for _, p in alley do p:Destroy() end
	end

	-- 12b) a placa de melhorar desce no palco durante o jogo e sobe no fim (com "Menos movimento" ela vai direto: o Tween anda no relógio
	-- de verdade); e a corrida da avenida, que leva a pessoa no meio do jogo, solta a câmera no mesmo quadro
	at("a placa e a corrida")
	attributes:SetAttribute("LessMotion", true)
	do
		local board3 = fxFolder:FindFirstChild("TreadmillSign", true)
		local function high() local top = -1e5 for _, p in board3:GetDescendants() do if p:IsA("BasePart") then top = math.max(top, frame:PointToObjectSpace(p.Position).Y + p.Size.Y / 2) end end return top end
		sit()
		frames(30)
		task.wait(0.6) -- o Tween de um jogo de antes ainda pode estar andando no relógio de verdade
		r.sign = { found = board3 ~= nil }
		if board3 then
			r.sign.before = high()
			local info = start("Catch")
			if info then
				playAll(info, { idle = true, watch = function(t) if t > 2 and t < 6 then r.sign.during = math.max(r.sign.during or -99, high()) end end })
				waitOver(20)
				frames(60)
				r.sign.after = high()
			end
		end
	end
	attributes:SetAttribute("LessMotion", nil)
	do
		local info = start("Hop")
		if info then
			while now - info.Start < 4 do step1() end
			r.race = { held = camera.FieldOfView }
			attributes:SetAttribute("Racing", true)
			task.wait() -- o aviso do atributo pode chegar no fim do quadro
			r.race.lens, r.race.bound = camera.FieldOfView, steps["AvenidaEsteiraCamera"] ~= nil
			root.CFrame = AWAY
			frames(30)
			r.race.after, r.race.gone = camera.FieldOfView, folderOf() == nil
			attributes:SetAttribute("Racing", nil)
			waitOver(20)
			frames(30)
		end
	end

	-- 13) com "Menos movimento" e "Gráficos leves", em inglês, no celular em pé; e com os modelos do Blender no lugar das nossas peças
	at("leve")
	Locale.Set("en")
	attributes:SetAttribute("LessMotion", true) attributes:SetAttribute("LowGfx", true)
	TELA.NoModels = true
	window(390, 844, true)
	saves[player] = save()
	sit()
	frames(60)
	if call() then waitOver(45) frames(60) end
	reset()
	do
		local info = pick("Hop", "dedo")
		if info then
			local before, moved = camera.CFrame.LookVector, 0
			local seen = playAll(info, { watch = function() moved = math.max(moved, angle(before, camera.CFrame.LookVector)) end })
			frames(20)
			r.light = summary("Hop", player, seen)
			r.light.moved = moved
		end
	end
	attributes:SetAttribute("LessMotion", nil) attributes:SetAttribute("LowGfx", nil)
	TELA.NoModels = nil
	Locale.Set("pt")
	at("os modelos")
	TELA.Doubles = true
	window(1280, 720)
	-- a base refeita: a esteira some e volta (o quadro também), agora com os modelos
	local function rebuilt()
		mine:Destroy()
		frames(20)
		mine, belt = treadmill(plot, 1, frame)
		Treadmill.OnPlot(player)
		sit()
		frames(60)
	end
	frames(40)
	rebuilt()
	local HEADS = {} -- quem sai do bueiro é a semente que escolhe: vale qualquer cabeça do modelo
	for _, spec in Toys.Models do if spec.Model == "JogoCabecas" then HEADS[spec.Only] = true end end
	r.dressed = { rings = board(belt) and #rings(board(belt)), named = board(belt) ~= nil and board(belt):FindFirstChild("Quadro_FF0000") ~= nil, games = {} }
	for _, kind in { "Slap", "Stack", "Safe", "Laser" } do
		if call() then waitOver(45) frames(60) end
		reset()
		local info = pick(kind, "mouse")
		if info then
			local heads = 0
			local seen = playAll(info, { watch = function()
				local f = folderOf()
				for _, d in if f and kind == "Slap" then f:GetDescendants() else {} do if d:IsA("BasePart") and HEADS[string.match(d.Name, "^(%a+)_") or ""] then heads += 1 end end
			end })
			frames(20)
			local row = summary(kind, player, seen)
			row.heads = heads
			table.insert(r.dressed.games, row)
			frames(70)
		end
	end
	-- 14) a base refeita no meio do jogo: some tudo, sem erro, e o quadro volta
	at("a base refeita")
	reset()
	do
		local info = pick("Stack", "mouse")
		if info then
			frames(150)
			mine:Destroy()
			frames(20)
			r.rebuilt = { gone = folderOf() == nil and steps["AvenidaEsteiraPulo"] == nil and board(belt) == nil }
			frames(60)
			r.rebuilt.lens = camera.FieldOfView
			mine, belt = treadmill(plot, 1, frame)
			Treadmill.OnPlot(player)
			sit()
			frames(60)
			r.rebuilt.back = board(belt) ~= nil and #rings(board(belt))
		end
	end
	r.frames, r.left = count, named("TreadmillGame")
end)
if not ok then r.err = tostring(err) .. " (em: " .. tostring(_G.Tela.At) .. ")" end
return HttpService:JSONEncode(out)
"""


def build():
    game = server_sources()
    names = ", ".join(f'"{w}"' for w in (*screens_check.WEAPONS, *models()))
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, client_source(n)) for n in dict.fromkeys(("PanelBits", *MODULES))]),
        "local BOT = " + game_check.long_string(game_check.read(os.path.join(game_check.TESTS, "treadmill_bot.luau"))),
        "local ICONS_WITHOUT_ID = { " + ", ".join(f'"{n}"' for n in screens_check.icons_without_id()) + " }",
        "local WEAPONS = {" + names + "}",
        game_check.default_data(),
        museum_check.HEAD, screens_check.PRELUDE, BODY,
    ])


def check(result):
    lines, bad = [], 0
    r = result["r"]
    FULL = 3.5  # Config.TreadmillPlay: Hit + Perfect

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    def of(name):
        return r.get(name) or {}

    def near(a, b, by=1e-6):
        return a is not None and abs(a - b) <= by

    row(not r.get("err"), f"o caminho inteiro roda sem erro {r.get('err') or ''}")
    boards = of("boards")
    row(boards.get("count") == 2 and boards.get("mine"), f"cada base com o quadro dela, à vista de quem passa ({boards})")
    sizes = r.get("sizes") or []
    row(len(sizes) == 5 and all(s.get("n") == 6 and s["least"] >= 44 and s["inside"] for s in sizes),
        "correndo, os seis botões cabem na tela e têm pelo menos 44 px: " + ", ".join(f"{s['w']}x{s['h']} {s['least']:.0f} px" for s in sizes))
    picks = {(p["kind"], p["way"]): p for p in reversed(r.get("picks") or [])}
    row(len(picks) >= 6 and all(p.get("got") == p["kind"] for p in r["picks"]), f"os {len(r.get('picks') or [])} toques no quadro começam o jogo do botão: " + ("" if all(p.get("got") == p["kind"] for p in r["picks"]) else str([p for p in r["picks"] if p.get("got") != p["kind"]])) + " o jogo dele: " + ", ".join(f"{NAMES[k]} no {w} em {p.get('wait') or 0:.1f} s" for (k, w), p in picks.items()))
    row(all((p.get("dip") or 0) > 0.05 for p in picks.values()), f"o botão afunda ({min((p.get('dip') or 0) for p in picks.values()) if picks else None} stud no mínimo)")
    row(all(p.get("hand") and p.get("up", 0) > 0.03 for (k, w), p in picks.items() if w == "mouse"), "o mouse em cima: o botão sai um pouco e o cursor vira a mãozinha (" + ", ".join(f"{NAMES[k]} {p.get('up', 0):.2f}{'' if p.get('hand') else ' sem mãozinha'}{' (esperou %d quadros)' % p['rising'] if p.get('rising') else ''}" for (k, w), p in picks.items() if w == "mouse") + ")")
    six = {g["kind"]: g for g in r.get("six") or []}
    row(set(six) == set(KINDS), f"os seis jogados ({sorted(six)})")
    real = of("real")
    sizes3d = real.get("sizes") or []
    if sizes3d:
        odd = [f"{n} {a:.2f} a {b:.2f} vezes, {far:.2f} para o lado" for n, a, b, far, big in sizes3d if a < 0.65 or b > 1.65 or far > 0.25 * big]
        row(not odd, f"as {len(sizes3d)} peças de verdade no tamanho e no lugar das que elas trocam ({odd or 'todas'})")
        row(real.get("faces", 0) > 60 and not real.get("blind") and not real.get("wrong"), f"a cara certa sai do bueiro da regra, olhando para a câmera (vista {real.get('faces')} vezes, {real.get('blind')} de costas, no máximo {real.get('far') or 0:.0f} graus de lado, olhos {real.get('ahead') or 0:.2f} à frente, {real.get('wrong') or 'nenhuma trocada'})")
        row(real.get("hand", 0) > 60 and not real.get("loose"), f"a chinela fica na mão de quem joga ({real.get('hand')} quadros, {real.get('loose')} fora da mão)")
        row(all((real.get("used") or {}).get(k) for k in KINDS), f"os seis usam as peças do modelo ({real.get('used')})")
    else:
        lines.append("--     sem as peças de verdade nesta versão: o jogo mostrou as de blocos")
    row(all(not g.get("over") for g in six.values()), f"nada sobra no mundo quando o jogo acaba ({ {NAMES[k]: g['over'] for k, g in six.items() if g.get('over')} or 'nada' })")
    for kind in KINDS:
        g = six.get(kind) or {}
        row(g.get("medal") == 3 and g.get("cheers") == 1 and g.get("trips") == 0 and g.get("left") and g.get("jumped") == 0,
            f"{NAMES[kind]}: jogado certinho com tudo o que é jeito de tocar dá o ouro (recorde {g.get('best')}, {g.get('sent')} toques, medalha {g.get('medal')}, tropeços {g.get('trips')}, comemorou {g.get('cheers')})")
        row(g.get("clean") and near(g.get("back"), 70, 0.01) and g.get("board") and g.get("placar") and (g.get("edge") or 9) < 0.97 and (g.get("most") or 0) < 700,
            f"{NAMES[kind]}: placar inteiro na tela ({g.get('edge') or 0:.2f} de 1: {g.get('where')}), {g.get('most')} peças no máximo, e no fim some tudo, a câmera volta e o quadro também")
    starts, last, paid = [six[k] for k in KINDS if k in six], None, []
    for g in starts:
        gap = None if last is None else g["start"] - last
        should = None if gap is not None and 35 <= gap <= 40 else (gap is None or gap > 40)
        paid.append((NAMES[g["kind"]], round(g["gain"], 2), None if gap is None else round(gap, 1), should is None or near(g["gain"], FULL if should else 0)))
        if g["gain"] > 0:
            last = g["start"]
    row(bool(paid) and all(p[3] for p in paid) and paid[0][1] == FULL, "só paga corrida quem já passou da hora (jogo, segundos a mais, tempo desde o último que pagou): " + "; ".join(f"{a} {b} {c}" for a, b, c, _ in paid))
    dec = of("decoders")
    before, after = dec.get("before") or [0, 0, 0], dec.get("after") or [0, 0, 0]
    row([a - b for a, b in zip(after, before)] == [0, 6, 1], f"o prêmio: um decodificador raro por jogo e, com os seis, um épico ({before} -> {after})")
    notes = r.get("notes") or []
    row(notes.count("Bia:TREAD_GOLD_PRIZE") == 6 and notes.count("Bia:TREAD_CROWN_PRIZE") == 1 and r.get("crown") and r.get("early") is False,
        f"um aviso para cada, e a coroa no quadro só depois do sexto ouro ({len(notes)} avisos, coroa antes {r.get('early')}, depois {r.get('crown')})")
    toys = r.get("save") or {}
    row(sorted((toys.get("Gold") or {})) == sorted((*KINDS, "All")) and all(isinstance(v, int) or float(v).is_integer() for v in (toys.get("Best") or {}).values()), f"no save: {toys}")
    logged = [x for x in r.get("logged") or [] if x["veio"] == "quadro"]
    row(len(logged) >= 6 and all(x["event"] == "minijogo" and x["medalha"] == "ouro" for x in logged), f"o registro de cada jogo ({logged[:2]})")
    row(r.get("loops") == 0 and all((g.get("loud") or 0) <= 0.75 for g in six.values()), f"nenhum som contínuo; os toques são baixos (o mais alto {max([g.get('loud') or 0 for g in six.values()] or [0])}): " + " | ".join(f"{NAMES[k]} {six[k].get('names')}" for k in KINDS if k in six))
    row(r.get("texts") in ([], {}), f"em volta de quem corre, nenhum texto solto no ar ({r.get('texts')})")
    again = of("again")
    row(again.get("medal") == 3 and again.get("decoders") == after and again.get("notes") == 0, f"ouro de novo no mesmo jogo não dá outro prêmio ({again.get('decoders')}, {again.get('notes')} avisos)")
    climb, leave = of("climb"), of("leave")
    row(climb.get("got") == "Slap" and climb.get("on") and climb.get("ground") and climb.get("sent") == 1, f"do lado da lona: o toque no quadro sobe o boneco e o jogo começa ({climb})")
    row(leave.get("over") and leave.get("clean") and leave.get("board") and (leave.get("after") or 9) < 2 and near(leave.get("lens"), 70, 0.01), f"saiu da esteira no meio: o jogo acaba, tudo some e o quadro volta ({leave})")
    far = of("far")
    row(far.get("rings") == 6 and far.get("sent") == 0 and not far.get("game") and not far.get("cheat") and not far.get("dead") and not far.get("bad"),
        f"de longe o botão não faz nada; e o servidor recusa quem está longe, quem caiu e jogo que não existe ({far})")
    guest = of("guest")
    row(guest.get("rings") == 6 and guest.get("sent") == 0 and guest.get("shake", 0) > 0.03 and guest.get("sounds") == "UiDeny" and not guest.get("game"), f"o quadro do vizinho só balança ({guest})")
    wrong = of("bad")
    row(wrong.get("wrong") == 0 and wrong.get("twice") == 1 and (wrong.get("burst") or 99) <= 2, f"toque atrasado, adiantado, de outro jogo, de outra pessoa ou sem sentido não vale; repetido vale uma vez ({wrong})")
    two = of("two")
    a, b = two.get("mine") or {}, two.get("theirs") or {}
    row(a.get("medal") == 3 and b.get("medal") == 3 and near(a.get("gain"), FULL) and near(b.get("gain"), FULL) and two.get("both") == 2 and two.get("decoders") == [[0, 1, 0], [0, 1, 0]],
        f"dois ao mesmo tempo: cada um com o jogo, a medalha e o prêmio dele ({a.get('gain')}, {b.get('gain')}, {two.get('decoders')}), e a tela mostra os dois")
    for g in r.get("near") or [{}]:
        row(g.get("shown") and g.get("alone") and g.get("quiet") and g.get("clean") and (g.get("moved") if g.get("moved") is not None else 9) < 0.1 and g.get("medal") == 3 and g.get("cheers") == 1,
            f"o do vizinho ({NAMES.get(g.get('kind'))}) aparece aqui sem som e sem mexer na câmera nem nos toques ({g})")
    top, stuck = of("top"), of("stuck")
    row(top.get("gain") == 0 and top.get("medal") == 3 and top.get("decoders") == [0, 1, 0], f"no nível máximo a barra não ganha nada, e a medalha vale ({top.get('gain')}, {top.get('medal')})")
    row(not ((stuck.get("toys") or {}).get("Gold") or {}) and stuck.get("decoders") == [0, 0, 0], f"save que não pode gravar: sem prêmio ({stuck})")
    idle = of("idle")
    row(8 < (idle.get("lasted") or 0) < 12 and idle.get("gain") == 0 and not idle.get("best") and idle.get("cheers") == 0 and idle.get("running"), f"ninguém tocou em nada: vai embora sozinho e ele continua correndo ({idle})")
    alone = r.get("alone") or []
    gaps = [round(b["start"] - a["start"], 1) for a, b in zip(alone, alone[1:])]
    row(len(alone) == 4 and all(35 <= g <= 41 for g in gaps) and all(a["kind"] != b["kind"] for a, b in zip(alone, alone[1:])), f"sozinhos, um a cada {gaps} s e nunca o mesmo duas vezes seguidas ({[a['kind'] for a in alone]})")
    crowd = of("crowd")
    row(crowd.get("near") == 0.75 and crowd.get("again") == 0.75 and crowd.get("far") == 0 and crowd.get("after") == 0,
        f"gente parada na frente da câmera fica quase transparente só na minha tela, e volta no fim; do outro lado, ninguém muda ({crowd})")
    view = of("view")
    row((view.get("off") if view.get("off") is not None else 99) < 3 and (view.get("back") if view.get("back") is not None else 99) < 1 and near(view.get("lens"), 70, 0.01), f"a câmera chega no lugar antes da primeira coisa, fica, e no fim volta para onde estava ({view})")
    walled, alley = of("walled"), of("alley")
    row(walled.get("at") and walled["at"] == -walled["from"] and walled["lens"] < 66, f"com um muro do lado da câmera, ela vai para o outro ({walled})")
    lane = of("lane")
    row(0 < (lane.get("side") or 0) < 6 - 0.3 and (lane.get("far") or 0) > 6 and lane["lens"] < 66, f"num beco largo ela chega mais perto e fica entre os muros ({lane})")
    row((alley.get("moved") if alley.get("moved") is not None else 9) < 0.1 and near(alley.get("lens"), 70, 0.01), f"num beco apertado ela fica com a pessoa ({alley})")
    row((r.get("panJump") if r.get("panJump") is not None else 99) < 12 and (r.get("panned") if r.get("panned") is not None else 99) < 0.5 and near(r.get("panLens"), 70, 0.01),
        f"girou a câmera no meio: fica com a pessoa, sem tranco (maior passo {r.get('panJump')} graus, depois parada {r.get('panned')}, lente {r.get('panLens')})")
    q = of("quit")
    row(q.get("gone") and q.get("off") and q.get("over") and near(q.get("lens"), 70, 0.01), f"puxar para trás sai do jogo e da esteira ({q})")
    sign, race = of("sign"), of("race")
    row(sign.get("before", 0) > 3 and sign.get("during", 9) < 0.8 and near(sign.get("after"), sign.get("before", 0), 0.01), f"durante o jogo a placa de melhorar desce no palco, e no fim volta para a altura dela ({sign})")
    row(near(race.get("held"), 42, 1.5) and near(race.get("lens"), 70, 0.01) and not race.get("bound") and near(race.get("after"), 70, 0.01) and race.get("gone"), f"a corrida leva a pessoa no meio do jogo: a câmera solta na hora e o jogo some ({race})")
    floors = r.get("floors") or [99, 99]
    row(abs(floors[0] + 1.8) < 0.4 and floors[1] < 0.6, f"o que voa cai até o chão de verdade, 2 studs abaixo do pé da esteira ({floors})")
    light = of("light")
    row(near(light.get("gain"), FULL) and (light.get("moved") if light.get("moved") is not None else 99) < 0.1 and light.get("medal") == 3, f"com menos movimento, gráficos leves, sem os modelos e com o celular em pé: joga igual, e a câmera não se mexe ({light})")
    dressed = of("dressed")
    row(dressed.get("rings") == 6 and dressed.get("named") and len(dressed.get("games") or []) == 4 and all(g["medal"] == 3 for g in dressed["games"]) and any(g.get("heads") for g in dressed["games"]),
        f"com os modelos do Blender no lugar das nossas peças (dublês com os nomes de lá), tudo joga igual ({[(g['kind'], g['medal'], g['most'], g.get('heads')) for g in dressed.get('games') or []]}, {dressed.get('rings')} aros, {dressed.get('named')})")
    rebuilt = of("rebuilt")
    row(rebuilt.get("gone") and near(rebuilt.get("lens"), 70, 0.01) and rebuilt.get("back") == 6 and r.get("left") == 0, f"a base refeita no meio do jogo: some tudo junto, sem erro, e o quadro volta ({rebuilt}, {r.get('frames')} quadros)")
    errors = [q["text"][:220] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[Treadmill", q["text"])]
    row(not errors, f"nenhum erro na Saída {errors[:3] if errors else ''}")
    return lines, bad


def main():
    script = build()
    if "--script" in sys.argv:
        print(script)
        return 0
    result = game_check.run_one("dos jogos da esteira", script, "280s")
    if result is None:
        return 1
    if "--dump" in sys.argv:  # a resposta inteira, para procurar um erro
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=1)
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
