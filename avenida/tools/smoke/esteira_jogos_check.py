#!/usr/bin/env python3
"""
Confere os mini-jogos da esteira (PULA! e PEGA!) num servidor do Roblox de verdade: a tela (TreadmillGames, com a TreadmillRun junto) e o juiz do
servidor (TreadmillReferee), os dois do avenida/src, com um "jogador" que toca na hora certa, no teclado, no botão de pular, no dedo e na alavanca.

    python3 avenida/tools/smoke/esteira_jogos_check.py

O tempo é de mentira (cada quadro vale 1/30 s, para um jogo de 11 s caber em poucos segundos), e também são dublês: o jogador, a câmera do
Roblox (as duas que existem: a que fica onde está e a que segue o boneco, a do celular), os quadros, a esteira empurrando o boneco, o FX e o
BodyAnim (aqui só se anota o que foi pedido). Não exercitado: o personagem de verdade, a rede, as animações, o som, e um celular na mão.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import esteira_check  # noqa: E402
import game_check  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402

MODULES = esteira_check.MODULES + ("TreadmillGames",)
MODELS = ("Cone", "CascaBanana", "Cachorro", "NotaChao", "ItemCoxinha")


def client_source(name):
    text = esteira_check.client_source(name, games=True)
    if name in ("TreadmillRun", "TreadmillGames"):
        text = text.replace("os.clock()", "_G.Tela.Clock()")
    if name == "TreadmillGames":
        for old, new in (
            ('require(script.Parent:WaitForChild("FX"))', "_G.Tela.FX"),
            ('require(script.Parent:WaitForChild("BodyAnim"))', "_G.Tela.BodyAnim"),
            ('require(script.Parent:WaitForChild("Hud"))', "_G.Tela.Hud :: any"),
            ('ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("TreadmillPlay", 20) :: any', "_G.Tela.PlayRemote :: any"),
            ("workspace:GetServerTimeNow()", "_G.Tela.Clock()"),
            ("task.wait(0.1)", "_G.Tela.Wait()"),
            ("humanoid.MoveDirection", "_G.Tela.Move"),
        ):
            text = screens_check.swap(text, old, new, name)
        text = text.replace("workspace.CurrentCamera", "(_G.Tela.Camera :: any)")
    return text


BODY = r"""
local Play, Rules = require(Shared.TreadmillPlay), require(Shared.TreadmillRules)
local ok, err = pcall(function()
	local P, V, T = Config.TreadmillPlay, Config.FX.TreadmillPlay, Config.PlotLook.Treadmill
	local TELA = _G.Tela
	Locale.Set("pt")
	local B = T.Belt
	local function treadmill(where, owner, at)
		where:SetAttribute("Owner", owner)
		local built = Instance.new("Folder")
		built.Name, built.Parent = "Built", where
		local m = Instance.new("Model")
		m.Name = "Treadmill"
		m:SetAttribute("Level", 4) m:SetAttribute("Tier", 1) m:SetAttribute("Bar", 0)
		local belt = Instance.new("Part")
		belt.Name, belt.Anchored, belt.Size = "Belt", true, Vector3.new(B.X1 - B.X0, B.Top, B.Half * 2)
		belt.CFrame, belt.Parent = at * CFrame.new((B.X0 + B.X1) / 2, B.Top / 2, 0), m
		m.Parent = built
		return m, belt
	end
	-- lá em cima, longe do mapa de verdade, com o chão (terreno) dois studs mais baixo que o pé da esteira: ela mora do lado de fora, num palco
	Workspace.Terrain:FillBlock(CFrame.new(20, 392, 30), Vector3.new(120, 16, 120), Enum.Material.Grass)
	task.wait(0.3) -- o terreno novo só aparece para as linhas depois de um quadro, e com a altura dele (não a do bloco)
	local dirt = Workspace:Raycast(Vector3.new(20, 480, 30), Vector3.new(0, -200, 0))
	local DOWN = 2
	local HIGH = (if dirt then dirt.Position.Y else 0) + DOWN
	local frame = CFrame.new(20, HIGH, 30) * CFrame.Angles(0, math.rad(50), 0)
	local mine, belt = treadmill(plot, 1, frame)
	local other = Instance.new("Folder")
	other.Name, other.Parent = "Plot2", plots
	local there = CFrame.new(-20, HIGH, 30)
	local theirs = treadmill(other, 2, there)
	local neighbourBody = body:Clone()
	Instance.new("Humanoid").Parent = neighbourBody
	local coat = Instance.new("Part") -- largo e que colide, para a linha da câmera bater nele
	coat.Name, coat.Anchored, coat.Size, coat.Parent = "UpperTorso", true, Vector3.new(4, 5, 4), neighbourBody
	local function stranger(at) for _, d in neighbourBody:GetChildren() do if d:IsA("BasePart") then d.CFrame = at end end end
	local HOME = there * CFrame.new(2.5, B.Top + 3, 0)
	stranger(HOME)
	neighbourBody.Parent = Workspace
	local neighbour = { Character = neighbourBody, UserId = 2 }
	TELA.Players.GetPlayerByUserId = function(_, id) return if id == 1 then player elseif id == 2 then neighbour else nil end
	TELA.Players.GetPlayers = function() return { player, neighbour } end
	local function wall(side)
		local p = Instance.new("Part")
		p.Name, p.Anchored, p.Size, p.CFrame, p.Parent = "Muro", true, Vector3.new(30, 24, 1), frame * CFrame.new(3, 10, 5 * side), Workspace
		return p
	end

	-- o corpo: em cima da lona, o que a esteira empurra e o que ele anda
	local humanoid = Instance.new("Humanoid")
	humanoid.Parent = body
	local head = Instance.new("Part")
	head.Name, head.Anchored, head.Size, head.Parent = "Head", true, Vector3.new(1.2, 1.2, 1.2), body
	local STAND = HIGH + B.Top + 3
	root.CFrame = CFrame.new(-60, STAND, -60)

	-- os dublês da tela
	local now, told, sent, sounds, clips, puffs, tossed = 5000, {}, {}, {}, {}, 0, {}
	local waiting, lines = {}, {}
	local Referee = require(GameFolder.TreadmillReferee)
	Referee.Now = function() return now end
	TELA.Clock = function() return now end
	TELA.Wait = function() table.insert(waiting, coroutine.running()) coroutine.yield() end
	TELA.Move = Vector3.zero
	TELA.RunRemote = { FireServer = function(_, on) table.insert(told, on) end }
	TELA.PlayRemote = { FireServer = function(_, id, at, value) table.insert(sent, { id = id, at = at, value = value, now = now }) table.insert(lines, { now + 0.12, id, at, value }) end }
	local steps = {}
	TELA.RunService.PreSimulation, TELA.RunService.PreRender = signal(), signal()
	TELA.RunService.BindToRenderStep = function(_, name, at, fn) steps[name] = { at = at, fn = fn } end
	TELA.RunService.UnbindFromRenderStep = function(_, name) steps[name] = nil end
	TELA.UserInputService.JumpRequest = signal()
	TELA.UserInputService.IsMouseButtonPressed = function() return TELA.Right == true end
	TELA.UserInputService.MouseBehavior = Enum.MouseBehavior.Default
	local ZOOM = 12.5
	local camera = { CameraType = Enum.CameraType.Custom, FieldOfView = 70, ViewportSize = Vector2.new(1280, 720), CFrame = CFrame.new(), Focus = CFrame.new() }
	TELA.Camera = camera
	local fxFolder = Instance.new("Folder")
	fxFolder.Name, fxFolder.Parent = "FXCheck", Workspace
	TELA.FX = {
		Folder = function() return fxFolder end, Sound = function(name) table.insert(sounds, name) end, Play = function() end, Puff = function() puffs += 1 end,
		Block = function(parent, size, rgb, shape)
			local p = Instance.new("Part")
			p.Anchored, p.CanCollide, p.Size, p.Color, p.Shape, p.Parent = true, false, size, Color3.fromRGB(rgb[1], rgb[2], rgb[3]), shape or Enum.PartType.Block, parent
			return p
		end,
		Prop = function(name)
			local from = not TELA.NoModels and ReplicatedStorage.Models3D:FindFirstChild(name)
			return if from then from:Clone() else nil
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
		return { W = w, H = h, Touch = TELA.Phone == true, Scale = math.clamp(math.min(w / S.RefW, h / S.RefH), S.Min, S.Max), Inset = Config.UI.TopInset, Menu = 3, Small = 2, Dock = dock.Y, DockW = dock.X }
	end, Dock = function() end }
	local overGui = {}
	playerGui:SetAttribute("Fake", true)
	player.FindFirstChildOfClass = function(_, class) return if class == "PlayerGui" then { GetGuiObjectsAtPosition = function() return overGui end } elseif class == "Backpack" then bag else nil end

	local screen = Instance.new("ScreenGui")
	screen.Name, screen.Parent = "Avenida", playerGui
	local Run, Games = require(Client.TreadmillRun), require(Client.TreadmillGames)
	task.spawn(Run.Start, screen)
	task.spawn(Games.Start, screen)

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
	local count, tick, gain, running = 0, 0, 0, false
	local autoRun, bot = true, nil
	local function onBelt() local at = belt.CFrame:PointToObjectSpace(root.Position) return math.abs(at.X) < belt.Size.X / 2 and math.abs(at.Z) < belt.Size.Z / 2 end
	local function step1()
		local dt = 1 / 30
		now += dt
		count += 1
		if bot then bot() end
		-- a rede: 0,12 s
		while lines[1] and lines[1][1] <= now do
			local l = table.remove(lines, 1)
			Referee.OnPress(player, l[2], l[3], l[4])
		end
		local order = {}
		for name, s in steps do table.insert(order, s) end
		table.insert(order, { at = Enum.RenderPriority.Camera.Value, fn = robloxCamera })
		table.sort(order, function(a, b) return a.at < b.at end)
		for _, s in order do s.fn(dt) end
		if humanoid.Jump then TELA.Jumped = (TELA.Jumped or 0) + 1 humanoid.Jump = false end
		TELA.RunService.PreSimulation:Fire(dt)
		if onBelt() then
			root.CFrame = CFrame.new(root.Position + (belt.AssemblyLinearVelocity * Vector3.new(1, 0, 1) + TELA.Move * humanoid.WalkSpeed) * dt) * root.CFrame.Rotation
		end
		head.CFrame = root.CFrame * CFrame.new(0, 1.6, 0)
		TELA.RunService.PreRender:Fire(dt)
		if count % 3 == 0 then
			local list = waiting
			waiting = {}
			for _, co in list do task.spawn(co) end
		end
		tick += dt
		if tick >= Config.Treadmill.CheckEvery then
			tick = 0
			gain += Referee.Step(player, mine, autoRun and onBelt(), false)
		end
		if count % 25 == 0 then task.wait() end
	end
	local function frames(n) for _ = 1, n do step1() end end
	local function call() return Play.Decode(mine:GetAttribute("Game")) end
	local function waitGame(limit) for _ = 1, limit * 30 do if call() then return call() end step1() end return nil end
	local function folderOf() return fxFolder:FindFirstChild("TreadmillGame") end
	local function clipCount(name, who) local n = 0 for _, c in clips do if c.name == name and c.who == (who or body) then n += 1 end end return n end
	local function reset() table.clear(clips) table.clear(sent) table.clear(sounds) table.clear(told) table.clear(tossed) gain, puffs, TELA.Jumped = 0, 0, 0 end
	local function eyeSide() return if frame:PointToObjectSpace(camera.CFrame.Position).Z >= 0 then 1 else -1 end -- de que lado da lona está a câmera
	local function dogs() -- até onde o caramelo desce quando vai embora
		for _, d in fxFolder:GetDescendants() do
			if d.Name == "CoisaCaramelo" and d:IsA("Model") then r.dog = math.min(r.dog or 99, d:GetPivot().Position.Y - HIGH) end
		end
	end
	local function angle(a, b) return math.deg(math.acos(math.clamp(a:Dot(b), -1, 1))) end
	r.texts = {}
	local function written() -- todo texto solto no ar em volta de quem corre: nenhum (o placar é feito de peças)
		for _, where in { body, fxFolder } do
			for _, d in where:GetDescendants() do
				if d:IsA("BillboardGui") and d.Enabled and not table.find(r.texts, d.Name) then table.insert(r.texts, d.Name) end
			end
		end
	end
	local function touchAt(x, y) return { UserInputType = Enum.UserInputType.Touch, KeyCode = Enum.KeyCode.Unknown, Position = Vector3.new(x, y, 0) } end
	local UIS = TELA.UserInputService

	-- 1) subiu: corre sozinho; o primeiro jogo vem uns 12 s depois, e é o PULA!
	local START = CFrame.lookAt(Vector3.zero, (frame:VectorToWorldSpace(Vector3.new(0.3, -0.35, 0.9))).Unit) -- olhando de frente e de lado, longe do lugar do jogo
	camera.CFrame = START
	root.CFrame = belt.CFrame * CFrame.new(1, belt.Size.Y / 2 + 3, 0.5)
	frames(20)
	reset()
	stranger(frame * CFrame.new(3.8, 8.1, -3.6)) -- o vizinho bem na linha entre o meio da cena e o lugar da câmera
	local began = now
	local game1 = waitGame(20)
	r.first = game1 and { kind = game1.Kind, after = now - began }

	-- 2) PULA! perfeito, um toque de cada jeito
	local seen, middle = {}, nil
	local done = {}
	local function jumpBot(g, info)
		local ways = { "tecla", "botao", "dedo", "mouse", "tecla", "dedo" }
		return function()
			local t = now - info.Start
			for n, item in g.Items do
				if not done[n] and t >= item.At - 0.25 then
					done[n] = true
					local way = ways[n]
					if way == "tecla" then UIS.JumpRequest:Fire() elseif way == "botao" then humanoid.Jump = true
					elseif way == "dedo" then local i = touchAt(700, 300) UIS.InputBegan:Fire(i, false) UIS.InputEnded:Fire(i, false)
					else UIS.InputBegan:Fire({ UserInputType = Enum.UserInputType.MouseButton1, KeyCode = Enum.KeyCode.Unknown, Position = Vector3.new(600, 300, 0) }, false) end
				end
			end
		end
	end
	local function watch(g, info)
		-- cada coisa na hora de cada quicada: o pé dela encosta na lona, e o tamanho
		local folder = folderOf()
		if not folder then return end
		for n, item in g.Items do
			local way = Play.Way(now - info.Start, item, g.RunX)
			for _, thing in folder:GetChildren() do
				if thing.Name == "Coisa" .. item.Thing and way.S > 0.86 and way.S < 1 and not seen[item.Thing] then
					local cf, size = thing:GetBoundingBox()
					local low, high, wide = math.huge, -math.huge, 0
					for _, p in thing:GetDescendants() do
						if p:IsA("BasePart") then
							for _, sx in { -1, 1 } do for _, sy in { -1, 1 } do for _, sz in { -1, 1 } do
								local c = frame:PointToObjectSpace((p.CFrame * CFrame.new(p.Size.X / 2 * sx, p.Size.Y / 2 * sy, p.Size.Z / 2 * sz)).Position)
								low, high, wide = math.min(low, c.Y - B.Top), math.max(high, c.Y - B.Top), math.max(wide, math.abs(c.Z))
							end end end
						end
					end
					local parts = 0
					for _, p in thing:GetDescendants() do if p:IsA("BasePart") then parts += 1 end end
					seen[item.Thing] = { low = low - way.Y, high = high - way.Y, wide = wide, parts = parts, y = way.Y }
				end
			end
		end
	end
	local function play(info, makeBot, before)
		local g = Play.Make(info.Kind, info.Seed)
		done = {}
		local act = makeBot and makeBot(g, info)
		local most = 0
		bot = function()
			if act then act() end
			watch(g, info)
			if before then before(now - info.Start, g) end
			local f = folderOf()
			if f then local n = 0 for _, d in f:GetDescendants() do if d:IsA("BasePart") then n += 1 end end most = math.max(most, n) end
		end
		while call() and call().Id == info.Id do step1() end
		bot = nil
		return g, most
	end
	local words, views, offs = {}, {}, 0
	local function note(t, g)
		local f = folderOf()
		if not f then return end
		written()
		local letters, plate = 0, f:FindFirstChild("Placar")
		if plate and t > 1.2 and t < g.Last then -- mora na esteira, sempre no mesmo lugar, e olha para quem joga
			local at, spot = plate:GetPivot(), Play.Spot(g.Kind, 1280 / 720).Board
			words.away = math.max(words.away or 0, (frame:PointToObjectSpace(at.Position) - Vector3.new(spot[1], B.Top + spot[2], 0)).Magnitude)
			words.face = math.min(words.face or 1, at.ZVector:Dot((camera.CFrame.Position - at.Position).Unit))
		end
		for _, d in f:GetChildren() do
			if d.Name == "Letra" or d.Name == "Placar" then
				letters += if d.Name == "Letra" then 1 else 0
				-- cabe na tela? 1 = na beirada (só com a câmera já no lugar)
				if t > 1.2 and t < g.Length - 0.4 then
					for _, part in d:GetChildren() do
						local at = camera.CFrame:PointToObjectSpace(part.Position)
						local half = math.tan(math.rad(camera.FieldOfView) / 2) * -at.Z
						words.edge = math.max(words.edge or 0, math.abs(at.Y) / half, math.abs(at.X) / (half * camera.ViewportSize.X / camera.ViewportSize.Y))
					end
				end
			end
		end
		if f:FindFirstChild("Luz") then words.lamp = true end
		if t > 0.35 and t < 0.6 then words.start = math.max(words.start or 0, letters) end
		if t > g.Last + 1.2 and t < g.Last + 1.5 then words.last = math.max(words.last or 0, letters) end
		if t > P.Beat * 3 + 0.7 and t < g.Last then words.middle = math.max(words.middle or 0, letters) end
		if t > g.Items[1].At - P.Fly and t < g.Last then
			local back = frame:VectorToObjectSpace(-camera.CFrame.LookVector)
			local view = Play.View(g.Kind, ZOOM, 1, 1280 / 720)
			local yaw, lift = math.deg(math.atan2(back.Z, back.X)), math.deg(math.asin(back.Y))
			views.off = math.max(views.off or 0, math.abs(math.abs(yaw) - view.Yaw), math.abs(lift + view.Pitch)) -- de qualquer um dos lados
			views.yaw = yaw
			views.lens = camera.FieldOfView
			views.x = math.max(views.x or -99, frame:PointToObjectSpace(camera.CFrame.Position).X)
		end
	end
	local crowd = {}
	local function meet(t, g) -- o vizinho para do lado da câmera, depois do outro lado, e volta: fica ali até o fim
		note(t, g)
		dogs()
		if t > 3 then
			stranger(frame * CFrame.new(3, STAND - HIGH, if t >= 5 and t < 7 then 5 else -4))
			if t > 3.2 and t < 5 then crowd.near = coat.LocalTransparencyModifier elseif t > 5.2 and t < 7 then crowd.far = coat.LocalTransparencyModifier elseif t > 7.2 and t < g.Last then crowd.again = coat.LocalTransparencyModifier end
			Referee.OnPress(neighbour, game1.Id, now, 0) -- e tenta jogar no meu jogo
		end
	end
	if game1 then
		local g, most = play(game1, jumpBot, meet)
		r.hop = { gain = gain, sent = #sent, hops = clipCount("BeltHop"), trips = clipCount("BeltTrip"), cheers = clipCount("Escaped"), most = most, left = not table.find(told, false), jumped = TELA.Jumped,
			sounds = table.concat(sounds, ","), id = sent[1] and sent[1].id == game1.Id, late = 0 }
		for i, s in sent do r.hop.late = math.max(r.hop.late, math.abs((s.at - game1.Start) - (g.Items[i].At - 0.25))) end
		r.hop.words, r.hop.view = table.clone(words), table.clone(views)
		frames(75)
		r.hop.clean = folderOf() == nil and next(steps) == nil
		r.hop.back, r.hop.lens = angle(camera.CFrame.LookVector, START.LookVector), camera.FieldOfView
		r.hop.tip = screen:FindFirstChild("TreadmillTip") ~= nil and screen.TreadmillTip.Visible == false
		crowd.after = coat.LocalTransparencyModifier
		r.crowd = crowd
	end
	stranger(HOME)

	-- 3) PEGA! perfeito: tecla, toque num lado, arrasto e alavanca; com a câmera que segue o boneco
	reset() table.clear(words) table.clear(views)
	follow, own = true, camera.CFrame.LookVector
	began = now
	local game2 = waitGame(45)
	r.gap = game1 and game2 and game2.Start - game1.Start
	local wanted, lane, turn = nil, 0, 0
	local function side(dir) -- a faixa para +Z: de que lado da tela ela está agora?
		local right = camera.CFrame.RightVector:Dot(frame:VectorToWorldSpace(Vector3.zAxis))
		return if right > 0 then dir else -dir
	end
	local held = 0
	local function catchBot(g, info)
		return function()
			local t = now - info.Start
			if held > 0 then held -= 1 if held == 0 then TELA.Move = Vector3.zero end end
			for n, item in g.Items do
				if not done[n] and not item.Bad and t >= item.At - 0.32 then
					done[n] = true
					if item.Lane ~= lane then
						local dir = math.sign(item.Lane - lane)
						lane += dir
						turn += 1
						local s = side(dir)
						local way = turn % 4
						if way == 1 then binds["AvenidaEsteiraFaixa"](nil, Enum.UserInputState.Begin, { KeyCode = if s < 0 then Enum.KeyCode.A else Enum.KeyCode.D })
						elseif way == 2 then local i = touchAt(camera.ViewportSize.X * (0.5 + 0.3 * s), 300) UIS.InputBegan:Fire(i, false) UIS.InputEnded:Fire(i, false)
						elseif way == 3 then local i = touchAt(camera.ViewportSize.X / 2, 300) UIS.InputBegan:Fire(i, false) i.Position += Vector3.new(60 * s, 5, 0) UIS.InputChanged:Fire(i, false) UIS.InputEnded:Fire(i, false)
						else TELA.Move = frame:VectorToWorldSpace(Vector3.new(0, 0, dir)) held = 4 end
					end
				end
				-- na hora em que ela chega, onde está o corpo?
				if not item.Bad and t >= item.At and t < item.At + 1 / 30 then
					local z = frame:PointToObjectSpace(root.Position).Z
					offs = math.max(offs, math.abs(z - item.Lane * P.Catch.Lane))
				end
			end
		end
	end
	if game2 then
		local g, most = play(game2, catchBot, note)
		r.catch = { gain = gain, kind = game2.Kind, trips = clipCount("BeltTrip"), cheers = clipCount("Escaped"), turns = turn, sides = clipCount("BeltLeft") + clipCount("BeltRight"), grabs = clipCount("BeltGrab"),
			most = most, off = offs, left = not table.find(told, false), words = table.clone(words), view = table.clone(views), sounds = table.concat(sounds, ",") }
		frames(75)
		r.catch.clean = folderOf() == nil and next(steps) == nil
		r.catch.back, r.catch.lens = angle(camera.CFrame.LookVector, own), camera.FieldOfView
	end
	r.seen = seen

	-- 4) ninguém toca, e agora num celular deitado: seis tropeços, nada de prêmio, e a corrida continua; a faixa de pedestre fica em cima da barra
	-- da esteira e do dinheiro, e o placar não tapa a cabeça dele
	-- e tem um muro do lado em que a câmera da pessoa está
	reset() follow = false
	camera.ViewportSize, TELA.Phone = Vector2.new(844, 390), true
	local from = eyeSide()
	local fence = wall(from)
	local game3 = waitGame(45)
	local function spot(at) -- na tela, de 0 a 1 (de cima para baixo) e o lado, na mesma medida
		local p = camera.CFrame:PointToObjectSpace(at)
		local whole = 2 * math.tan(math.rad(camera.FieldOfView) / 2) * -p.Z
		return 0.5 - p.Y / whole, p.X / whole
	end
	if game3 then
		local pile = require(Shared.HudLayout).Of(TELA.Hud.Screen(Vector2.new(Config.FX.Treadmill.Bar.W, Config.FX.Treadmill.Bar.H))).Breath
		r.phone = { ledge = (pile.Y + pile.H) / 390, low = 0, cover = 9, letters = 0 }
		play(game3, nil, function(t, g)
			written()
			dogs()
			if t > 3 and t < g.Last then r.walled = { from = from, at = eyeSide(), lens = camera.FieldOfView } end
			local f = folderOf()
			if not f or t < 1 or t > g.Last then return end
			local high, wide = spot(head.Position)
			for _, d in f:GetChildren() do
				if d.Name == "Faixa" then
					r.phone.low = math.max(r.phone.low, (spot(d.Position)))
				elseif d.Name == "Letra" or d.Name == "Placar" then
					r.phone.letters += 1
					for _, part in d:GetChildren() do
						local y, x = spot(part.Position)
						r.phone.cover = math.min(r.phone.cover, math.max(math.abs(y - high), math.abs(x - wide)))
					end
				end
			end
		end)
		r.miss = { gain = gain, trips = clipCount("BeltTrip"), cheers = clipCount("Escaped"), running = not table.find(told, false) }
	end
	fence:Destroy()
	camera.ViewportSize, TELA.Phone = Vector2.new(1280, 720), nil
	frames(75)

	-- 5) no meio do jogo a pessoa gira a câmera: ela é dela na hora, sem tranco
	reset()
	local game4 = waitGame(45)
	if game4 then
		local jump, was, free = 0, nil, nil
		play(game4, nil, function(t)
			if t > 3 and t < 3.4 then TELA.Right, TELA.Pan = true, math.rad(3) UIS.InputChanged:Fire({ UserInputType = Enum.UserInputType.MouseMovement, KeyCode = Enum.KeyCode.Unknown, Position = Vector3.new(5, 0, 0) }, false)
			else TELA.Right, TELA.Pan = false, nil end
			if was and t > 2.9 and t < 5 then jump = math.max(jump, angle(was, camera.CFrame.LookVector)) end
			was = camera.CFrame.LookVector
			if t > 4 and not free then free = was end
			if t > 4 and t < 9 then r.panned = math.max(r.panned or 0, angle(free, was)) end
		end)
		r.panJump = jump
	end
	frames(75)
	r.panLens = camera.FieldOfView

	-- 6) puxou para trás no meio: a lona solta e o jogo some; desceu, o juiz apaga o dele. Num beco, com muro dos dois lados, a câmera é a da pessoa
	reset()
	local alley = { wall(1), wall(-1) }
	local game5 = waitGame(45)
	if game5 then
		local before = camera.CFrame.LookVector
		frames(90)
		r.alley = { kind = game5.Kind, moved = angle(before, camera.CFrame.LookVector), lens = camera.FieldOfView }
		local look = camera.CFrame.LookVector * Vector3.new(1, 0, 1)
		TELA.Move = -look.Unit
		frames(20)
		r.quit = { gone = folderOf() == nil, off = table.find(told, false) ~= nil }
		TELA.Move = Vector3.zero
		root.CFrame = CFrame.new(-60, STAND, -60)
		frames(45)
		r.quit.over, r.quit.lens, r.quit.gain = call() == nil, camera.FieldOfView, gain
	end
	for _, p in alley do p:Destroy() end

	-- 7) o jogo do vizinho: a tela mostra, com o pulo dele, sem mexer na câmera nem nos toques daqui
	reset()
	root.CFrame = CFrame.new(-40, STAND, 10) -- a uns 28 studs da esteira dele
	frames(3)
	theirs:SetAttribute("Game", Play.Encode(900, "Hop", 77, now + P.Lead))
	local start9 = now + P.Lead
	local g9 = Play.Make("Hop", 77)
	frames(6)
	r.near = { shown = folderOf() ~= nil, alone = next(steps) == nil }
	for n, item in g9.Items do
		while now < start9 + item.At - 0.25 do step1() end
		theirs:SetAttribute("Act", string.format("%d;0;%.3f", n, now))
	end
	frames(100)
	written()
	r.near.hops, r.near.trips, r.near.cheers, r.near.sounds = clipCount("BeltHop", neighbourBody), clipCount("BeltTrip", neighbourBody), clipCount("Escaped", neighbourBody), #sounds
	theirs:SetAttribute("Game", nil)
	frames(10)
	r.near.clean = folderOf() == nil

	-- 8) sem os modelos do Blender, com "Menos movimento" e "Gráficos leves", em inglês, com o celular em pé
	Locale.Set("en")
	attributes:SetAttribute("LessMotion", true) attributes:SetAttribute("LowGfx", true)
	TELA.NoModels, camera.ViewportSize = true, Vector2.new(390, 844)
	reset()
	root.CFrame = belt.CFrame * CFrame.new(1, belt.Size.Y / 2 + 3, 0)
	local game6 = waitGame(60)
	if game6 then
		local before = camera.CFrame.LookVector
		local moved = 0
		local _, most = play(game6, if game6.Kind == "Hop" then jumpBot else function(g, info) lane = 0 return catchBot(g, info) end, function() moved = math.max(moved, angle(before, camera.CFrame.LookVector)) end)
		r.light = { gain = gain, moved = moved, most = most, cheers = clipCount("Escaped"), kind = game6.Kind }
	end
	frames(60)

	-- 9) a base refeita no meio do jogo: some tudo, sem erro
	attributes:SetAttribute("LessMotion", nil) attributes:SetAttribute("LowGfx", nil)
	reset()
	local game7 = waitGame(60)
	if game7 then
		frames(100)
		mine:Destroy()
		frames(20)
		r.rebuilt = folderOf() == nil and steps["AvenidaEsteiraPulo"] == nil
		frames(60)
		r.rebuiltLens = camera.FieldOfView
	end
end)
if not ok then r.err = tostring(err) end
return HttpService:JSONEncode(out)
"""


def build():
    game = [(n, t) for n, t in game_check.modules(game_check.GAME) if n in ("Models", "Registry", "TreadmillReferee")]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, client_source(n)) for n in MODULES]),
        "local ICONS_WITHOUT_ID = { " + ", ".join(f'"{n}"' for n in screens_check.icons_without_id()) + " }",
        "local WEAPONS = {" + ", ".join(f'"{w}"' for w in screens_check.WEAPONS + MODELS) + "}",
        museum_check.HEAD, screens_check.PRELUDE, BODY,
    ])


def check(result):
    lines, bad = [], 0
    r = result["r"]

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    def of(name):
        return r.get(name) or {}

    row(not r.get("err"), f"os dois jogos rodam sem erro {r.get('err') or ''}")
    first = of("first")
    row(first.get("kind") == "Hop" and 11 < (first.get("after") or 0) < 14, f"o primeiro é o PULA!, uns 12 s depois de subir ({first})")
    hop, catch = of("hop"), of("catch")
    row(abs((hop.get("gain") or 0) - 3.5) < 1e-6 and hop.get("sent") == 6 and hop.get("id"), f"PULA!: seis toques (tecla, botão, dedo e mouse) valem os seis no juiz: {hop.get('gain')} s de corrida, {hop.get('sent')} toques")
    row((hop.get("late") or 9) < 0.05, f"cada toque vai com a hora em que foi feito (até {hop.get('late')} s)")
    row(hop.get("hops") == 6 and hop.get("trips") == 0 and hop.get("cheers") == 1, f"o boneco pula seis vezes, não tropeça e comemora ({hop.get('hops')}, {hop.get('trips')}, {hop.get('cheers')})")
    row(hop.get("left") and hop.get("jumped") == 0, f"pular no jogo não tira ele da esteira ({hop.get('jumped')} pulos de verdade)")
    words = hop.get("words") or {}
    row((words.get("start") or 0) >= 6 and (words.get("last") or 0) >= 8 and words.get("middle") == 3 and words.get("lamp"), f"o placar em 3D: PULA! e 3 no começo, a conta (3/6) no meio, PERFEITO! no fim ({words})")
    row(all((w.get("away") if w.get("away") is not None else 9) < 0.1 and (w.get("face") or 0) > 0.99 for w in (words, catch.get("words") or {})), f"ele mora na esteira, sempre no mesmo lugar, e olha para quem joga ({words.get('away')}, {words.get('face')})")
    row(r.get("texts") in ([], {}), f"em volta de quem corre, nenhum texto solto no ar ({r.get('texts')})")
    crowd = of("crowd")
    row(crowd.get("near") == 0.75 and crowd.get("again") == 0.75 and crowd.get("far") == 0 and crowd.get("after") == 0,
        f"gente parada na frente da câmera fica quase transparente só na minha tela, e volta no fim; do outro lado, ninguém muda ({crowd})")
    walled, alley = of("walled"), of("alley")
    row(walled.get("at") and walled["at"] == -walled["from"] and walled["lens"] < 66, f"com um muro do lado da câmera, ela vai para o outro ({walled})")
    row(alley.get("kind") == "Hop" and alley["moved"] < 0.1 and abs(alley["lens"] - 70) < 0.01, f"num beco ela fica com a pessoa ({alley})")
    floors = r.get("floors") or [99, 99]
    row(abs(floors[0] + 1.8) < 0.4 and abs(floors[1] + 1.8) < 0.4 and -2.6 < (r.get("dog") or 0) < -1.4,
        f"o que voa e o caramelo vão até o chão de verdade, 2 studs abaixo do pé da esteira ({floors}, {r.get('dog')})")
    row((words.get("edge") or 9) < 0.95 and ((catch.get("words") or {}).get("edge") or 9) < 0.95, f"o placar cabe na tela (1 = a beirada): {words.get('edge')} e {(catch.get('words') or {}).get('edge')}")
    for name, g in (("PULA!", hop), ("PEGA!", catch)):
        view = g.get("view") or {}
        row((view.get("off") if view.get("off") is not None else 99) < 3 and (view.get("lens") or 70) < 60, f"{name}: a câmera chega no lugar antes da primeira coisa e fica ({view})")
        row(g.get("clean") and (g.get("back") if g.get("back") is not None else 99) < 1 and abs((g.get("lens") or 0) - 70) < 0.01, f"{name}: no fim some tudo e a câmera volta para onde estava ({g.get('back')} graus, lente {g.get('lens')})")
        row((g.get("most") or 0) < 420, f"{name}: no máximo {g.get('most')} peças de uma vez")
    row(35 <= (r.get("gap") or 0) <= 41, f"de um jogo ao outro: {r.get('gap')} s")
    row(catch.get("kind") == "Catch" and abs((catch.get("gain") or 0) - 3.5) < 1e-6 and catch.get("trips") == 0 and catch.get("cheers") == 1,
        f"PEGA!: tecla, toque, arrasto e alavanca, {catch.get('turns')} trocas de faixa, pega tudo e desvia dos boletos ({catch.get('gain')} s)")
    row(catch.get("sides") == catch.get("turns") and (catch.get("grabs") or 0) >= 5 and catch.get("left"), f"o boneco vai para o lado certo e pega ({catch.get('sides')} passos, {catch.get('grabs')} pegadas), sem sair da esteira")
    row((catch.get("off") if catch.get("off") is not None else 9) < 0.8, f"na hora de cada coisa o corpo está na faixa (longe do meio dela no máximo {catch.get('off')} stud)")
    seen = of("seen")
    for thing in ("Cone", "Chinelo", "Banana", "Caramelo"):
        s = seen.get(thing)
        sunk = {"Caramelo": -1, "Chinelo": -0.45}.get(thing, -0.25)  # o caramelo dorme de barriga na lona (as patas ficam para dentro); o chinelo ainda está empinando
        row(bool(s) and sunk < s["low"] < 0.35 and 0.5 < s["high"] < 2.6 and s["wide"] < 2.6, f"{thing}: na lona, sem afundar nem flutuar ({ {k: round(v, 2) for k, v in s.items()} if s else s})")
    for thing in ("Nota", "Coxinha", "Moeda", "Boleto"):
        s = seen.get(thing)
        row(bool(s) and s["low"] > -0.2 and s["high"] < 4.6 and s["wide"] < 3, f"{thing}: dentro da faixa e na altura da mão ({ {k: round(v, 2) for k, v in s.items()} if s else s})")
    phone = of("phone")
    row(phone.get("letters") and phone["low"] <= phone["ledge"] + 0.01 and phone["cover"] > 0.07,
        f"celular deitado: a faixa de pedestre em cima da barra e do dinheiro, e o placar longe da cabeça dele ({ {k: round(v, 3) for k, v in phone.items()} })")
    miss = of("miss")
    row(miss.get("gain") == 0 and miss.get("trips") == 6 and miss.get("cheers") == 0 and miss.get("running"), f"sem tocar: seis tropeços, nenhum prêmio, e continua correndo ({miss.get('trips')})")
    row((r.get("panJump") if r.get("panJump") is not None else 99) < 12 and (r.get("panned") if r.get("panned") is not None else 99) < 0.5 and abs((r.get("panLens") or 0) - 70) < 0.01,
        f"girou a câmera no meio: fica com a pessoa, sem tranco (maior passo {r.get('panJump')} graus, depois parada {r.get('panned')}, lente {r.get('panLens')})")
    q = of("quit")
    row(q.get("gone") and q.get("off") and q.get("over") and abs((q.get("lens") or 0) - 70) < 0.01, f"puxar para trás sai do jogo e da esteira ({q})")
    near = of("near")
    row(near.get("shown") and near.get("alone") and near.get("hops") == 6 and near.get("trips") == 0 and near.get("cheers") == 1 and near.get("sounds") == 0 and near.get("clean"),
        f"o do vizinho aparece com o boneco dele, sem mexer em nada daqui ({near})")
    light = of("light")
    row(abs((light.get("gain") or 0) - 3.5) < 1e-6 and (light.get("moved") if light.get("moved") is not None else 99) < 0.1 and light.get("cheers") == 1,
        f"com menos movimento, gráficos leves, sem os modelos e com o celular em pé: joga igual, e a câmera não se mexe ({light})")
    row(r.get("rebuilt") and abs((r.get("rebuiltLens") or 0) - 70) < 0.01, "a esteira some no meio do jogo: tudo vai junto, sem erro")
    errors = [q["text"][:220] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[Treadmill", q["text"])]
    row(not errors, f"nenhum erro na Saída {errors[:3] if errors else ''}")
    return lines, bad


def main():
    script = build()
    if "--script" in sys.argv:
        print(script)
        return 0
    result = game_check.run_one("dos jogos da esteira", script, "240s")
    if result is None:
        return 1
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
