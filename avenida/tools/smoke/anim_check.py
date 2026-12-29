#!/usr/bin/env python3
"""
Confere as animações do corpo, os efeitos da fuga e as duas cenas curtas num servidor do Roblox de verdade.

    python3 avenida/tools/smoke/anim_check.py     # sozinho; o screens_check.py também roda esta parte, no fim dele

Os módulos são os de avenida/src, num boneco R15 e num R6 criados pelo Roblox; os avisos da fuga são os do contrato, mandados daqui. O que só
existe na tela de um jogador (o jogador, o quadro de física e o de desenho, a câmera) entra como dublê. Não exercitado: como fica na tela,
a animação padrão de andar por baixo, o som e um celular de verdade.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402

MODULES = ("UISound", "Skin", "UIKit", "Toy", "PanelKit", "LootTag", "Juice", "BodyAnim", "ClipCook", "FX", "Alarm", "SkateFX", "EscapeFX", "ZoneLight", "NightLights", "Opening", "CopLights", "Cutscenes")


def clip_count():
    """Quantos clipes o jogo promete: um lugar de ID para cada um em Config.Animations (antes da tabela Guard, que é do Roblox)."""
    text = game_check.read(os.path.join(game_check.SHARED, "Config.luau"))
    return len(re.findall(r'(\w+) = "', text.split("Config.Animations = {", 1)[1].split("\n\tGuard = {", 1)[0]))


def build_script():
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = {}",
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, screens_check.client_source(n)) for n in MODULES]),
        museum_check.HEAD, BODY,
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
	function s:Wait() local thread = coroutine.running() local c c = s:Connect(function() c.Disconnect() task.spawn(thread) end) return coroutine.yield() end
	function s:Count() local n = 0 for _ in s.list do n += 1 end return n end
	return s
end
local RealRun = game:GetService("RunService")
local playerGui = Instance.new("Folder")
playerGui.Name, playerGui.Parent = "FakePlayerGui", game:GetService("StarterGui")
local attributes = Instance.new("Folder")
local stage = Instance.new("Folder")
stage.Name, stage.Parent = "AnimStage", Workspace
local floor = Instance.new("Part")
floor.Name, floor.Size, floor.Anchored, floor.CFrame, floor.Parent = "Floor", Vector3.new(400, 1, 400), true, CFrame.new(0, 899.5, 0), stage
local function rig(kind, at)
	local m = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType[kind])
	m.Parent = stage
	m.HumanoidRootPart.Anchored = true
	local feet = m.HumanoidRootPart.Size.Y / 2 + m.Humanoid.HipHeight
	if kind == "R6" then feet = 3 end
	m:PivotTo(CFrame.new(at + Vector3.new(0, feet, 0)))
	return m
end
local HOME = Vector3.new(0, 900, 0)
local me, other, cop = rig("R15", HOME), rig("R6", HOME + Vector3.new(12, 0, 0)), rig("R15", HOME + Vector3.new(-12, 0, 0))
local function fakePlayer(id, body)
	return { Character = body, UserId = id, CharacterAdded = signal(), CharacterRemoving = signal(),
		GetAttribute = function(_, k) return if id == 1 then attributes:GetAttribute(k) else nil end,
		SetAttribute = function(_, k, v) attributes:SetAttribute(k, v) end,
		GetAttributeChangedSignal = function(_, k) return attributes:GetAttributeChangedSignal(k) end,
		WaitForChild = function() return playerGui end, FindFirstChild = function() return playerGui end }
end
local player, friend = fakePlayer(1, me), fakePlayer(2, other)
local frame, pre = signal(), signal()
_G.Tela = {
	Players = { LocalPlayer = player, GetPlayers = function() return { player, friend } end, PlayerAdded = signal(), PlayerRemoving = signal(),
		GetPlayerFromCharacter = function(_, m) return if m == me then player elseif m == other then friend else nil end,
		GetPlayerByUserId = function(_, id) return if id == 1 then player elseif id == 2 then friend else nil end },
	GuiService = { ReducedMotionEnabled = false, GetGuiInset = function() return Vector2.new(0, 58) end, IsTenFootInterface = function() return false end,
		GetPropertyChangedSignal = function() return signal() end },
	UserInputService = { TouchEnabled = true, KeyboardEnabled = false, MouseEnabled = false, GamepadEnabled = false, PreferredInput = Enum.PreferredInput.Touch, InputBegan = signal(), InputEnded = signal(), InputChanged = signal(),
		GetLastInputType = function() return Enum.UserInputType.Touch end, GetPropertyChangedSignal = function() return signal() end },
	RunService = { RenderStepped = frame, PreSimulation = pre, Heartbeat = RealRun.Heartbeat, IsClient = function() return true end, BindToRenderStep = function() end, UnbindFromRenderStep = function() end },
	ProximityPromptService = { Enabled = true },
}
local pump = RealRun.Heartbeat:Connect(function(dt) pre:Fire(dt) frame:Fire(dt) end)
local oldCamera = Workspace.CurrentCamera
local camera = Instance.new("Camera")
camera.Parent = stage
Workspace.CurrentCamera = camera
camera = Workspace.CurrentCamera
r.camera = camera ~= nil

local Client = makeFolder(ReplicatedStorage, "ClientCheck", CLIENT_SOURCES)
require(Shared.Locale).Set("pt")
local Config = require(Shared.Config)
local BodyClips = require(Shared.BodyClips)
local UIKit = require(Client.UIKit)
local press = setmetatable({}, { __mode = "k" })
local realButton = UIKit.button
UIKit.button = function(props, text, fn)
	local b, t = realButton(props, text, fn)
	press[b] = fn
	return b, t
end
local BodyAnim = require(Client.BodyAnim)
local FX = require(Client.FX)
local EscapeFX = require(Client.EscapeFX)
local Cutscenes = require(Client.Cutscenes)
EscapeFX.Scenes = Cutscenes

local function joints(m)
	local list = {}
	for _, d in m:GetDescendants() do
		if d:IsA("Motor6D") or d:IsA("AnimationConstraint") then list[d.Name] = d end
	end
	return list
end
-- quanto as juntas estão fora do lugar (graus somados, e studs)
local function bent(m)
	local sum = 0
	for _, j in joints(m) do
		local _, angle = j.Transform:ToAxisAngle()
		sum += math.deg(math.abs(angle)) + j.Transform.Position.Magnitude * 10
	end
	return sum
end
-- o retrato das juntas, e o quanto dois retratos diferem (graus somados)
local function shot(m)
	local list = {}
	for _, j in joints(m) do list[j.Name] = j.Transform end
	return list
end
local function apart(a, b)
	local sum = 0
	for name, t in a do
		local _, angle = (t:Inverse() * (b[name] or t)):ToAxisAngle()
		sum += math.deg(math.abs(angle))
	end
	return sum
end
local function fxCount(name)
	local f = Workspace:FindFirstChild(Config.FX.Folder)
	local n = 0
	for _, d in if f then f:GetChildren() else {} do if name == nil or d.Name == name then n += 1 end end
	return n
end
local function particles()
	local f, n = Workspace:FindFirstChild(Config.FX.Folder), 0
	for _, d in if f then f:GetDescendants() else {} do if d:IsA("ParticleEmitter") then n += 1 end end
	return n
end
local function look(cf) camera.CameraType = Enum.CameraType.Custom camera.CFrame = cf end

local ok, err = xpcall(function()
	look(CFrame.lookAt(HOME + Vector3.new(0, 8, 14), HOME + Vector3.new(0, 3, 0)))
	BodyAnim.Start()
	EscapeFX.Start()
	task.wait(0.2)
	r.rest0 = bent(me) + bent(other) + bent(cop)

	-- 1) cada clipe no R15 e no R6: mexe, e no fim devolve as juntas
	r.still, r.stuck, r.clips = {}, {}, 0
	local starts = {}
	for name, clip in BodyClips.Clips do
		r.clips += 1
		for kind, m in { R15 = cop, R6 = other } do
			local copy = rig(kind, HOME + Vector3.new(r.clips * 4 - 82, 0, if kind == "R15" then -30 else -40))
			local stop = BodyAnim.Play(copy, name)
			table.insert(starts, { name = name .. " " .. kind, model = copy, stop = stop, clip = clip, top = 0 })
		end
	end
	local t0 = os.clock()
	while os.clock() - t0 < 3.8 do -- a mais comprida (a pose do VIP) tem 3,4 s
		for _, s in starts do s.top = math.max(s.top, bent(s.model)) end
		if os.clock() - t0 > 2 then
			for _, s in starts do if s.clip.Looped and s.stop then s.stop() s.stop = nil end end
		end
		task.wait()
	end
	for _, s in starts do
		if s.top < 25 then table.insert(r.still, s.name) end
		if bent(s.model) > 0.5 then table.insert(r.stuck, s.name) end
	end
	-- 2) um boneco que some no meio, e nenhum quadro sobrando
	BodyAnim.Play(starts[1].model, "Punch") BodyAnim.Play(starts[2].model, "Dizzy")
	task.wait(0.05)
	for _, s in starts do s.model:Destroy() end
	task.wait(0.3)
	r.connections = pre:Count()

	-- 3) soco por cima do malote; o nocaute para tudo e põe a tontura; e volta ao normal
	me:SetAttribute("Carrying", 500)
	task.wait(0.4)
	r.carry = bent(me)
	local carrying = shot(me)
	BodyAnim.Play(me, "Punch")
	task.wait(0.15)
	r.punchOver = apart(carrying, shot(me))
	task.wait(0.6)
	r.carryBack = apart(carrying, shot(me))
	me:SetAttribute("Knocked", true)
	task.wait(0.4)
	r.dizzy = bent(me)
	r.noPunch = BodyAnim.Play(me, "Punch") == nil
	me:SetAttribute("Knocked", nil) me:SetAttribute("Carrying", 0)
	task.wait(0.6)
	r.calm = bent(me)

	-- 4) a fuga: cada aviso do contrato
	local place = Instance.new("Part")
	place.Name, place.Anchored, place.Transparency, place.CanCollide, place.CanQuery, place.Size, place.CFrame = "Hideout_1", true, 1, false, false, Vector3.one, CFrame.new(HOME + Vector3.new(6, 2, 6))
	place:SetAttribute("Kind", "Lixeira")
	place.Parent = stage
	local anchor = Instance.new("Model")
	anchor.Name = "Lixeira"
	anchor:SetAttribute("Model3D", "LixeiraEsconde")
	local bin = Instance.new("Model")
	bin.Name = "Model3D"
	local tub = Instance.new("Part")
	tub.Anchored, tub.Size, tub.CFrame, tub.Parent = true, Vector3.new(2, 3, 2), CFrame.new(HOME + Vector3.new(6, 1.5, 6)), bin
	local lid = Instance.new("Part")
	lid.Name, lid.Anchored, lid.Size, lid.CFrame, lid.Parent = "Lid_4E566A", true, Vector3.new(1.4, 0.2, 1.3), CFrame.new(HOME + Vector3.new(6, 1.25, 6)), bin
	bin.WorldPivot = CFrame.new(HOME + Vector3.new(6, 0, 6))
	bin:ScaleTo(2.2) -- o tamanho dela no mapa (props.BIN_HIDE): o gonzo da tampa acompanha
	bin.Parent = anchor anchor.Parent = stage
	local binAt, lidAt = tub.CFrame, lid.CFrame
	-- quantos graus a tampa abriu, e quanto o gonzo dela saiu do lugar
	local function lidOpen()
		local hinge = bin.WorldPivot:PointToWorldSpace(Vector3.new(table.unpack(Config.FX.Escape.HideShake.Lid.Hinge)) * 2.2)
		local _, turn = (lidAt:Inverse() * lid.CFrame):ToAxisAngle()
		return { math.deg(math.abs(turn)), (lid.CFrame * lidAt:PointToObjectSpace(hinge) - hinge).Magnitude, lid.CFrame.Y - lidAt.Y }
	end
	local function send(kind, extra)
		local data = { Kind = kind, UserId = 1, Model = me, At = me.HumanoidRootPart.Position }
		for k, v in extra or {} do data[k] = v end
		EscapeFX.On(data)
	end

	send("Smoke", { Seconds = 2 })
	task.wait(0.1)
	r.smokeArm = bent(me)
	task.wait(1.1)
	local cloud = Workspace[Config.FX.Folder]:FindFirstChild("Smoke")
	r.balls = cloud and #cloud:GetChildren()
	if cloud then
		local box, size = cloud:GetBoundingBox()
		r.cloud = { size.X, size.Y, size.Z, box.Position.Y - size.Y / 2 - HOME.Y }
		local round = true
		for _, b in cloud:GetChildren() do round = round and b.Shape == Enum.PartType.Ball and not b.CanCollide and not b.CanQuery and not b.CanTouch end
		r.round = round
	end
	task.wait(1.2)
	r.smokeGone = fxCount("Smoke") == 0

	send("Banana", { At = HOME })
	task.wait(0.2)
	r.banana = bent(me)
	EscapeFX.On({ Kind = "Slip", Model = cop, At = HOME + Vector3.new(-12, 0, 0), Seconds = 1.2 })
	task.wait(0.6)
	r.slip = bent(cop)
	r.slipLow = math.huge
	for _, p in cop:GetDescendants() do if p:IsA("BasePart") and p.Transparency < 1 then r.slipLow = math.min(r.slipLow, p.Position.Y - HOME.Y) end end
	task.wait(1.2)
	r.slipBack = bent(cop)

	-- o skate embaixo dele, soldado como o servidor faz (Game/Escape.mount), com as medidas do modelo do Blender
	local SkateRules = require(Shared.SkateRules)
	local hrp = me.HumanoidRootPart
	me.Humanoid.HipHeight += 1
	me:PivotTo(me:GetPivot() + Vector3.yAxis)
	local skate = Instance.new("Model")
	skate.Name = "Skate"
	local function piece(name, size, at)
		local p, w = Instance.new("Part"), Instance.new("Weld")
		p.Name, p.Size, p.CanCollide, p.CanQuery, p.CanTouch, p.Massless = name, size, false, false, false, true
		p.CFrame = CFrame.new(HOME + at)
		w.Part0, w.Part1, w.C0, w.Parent = hrp, p, hrp.CFrame:ToObjectSpace(p.CFrame), p
		p.Parent = skate
		return w
	end
	local plank = piece("Prancha_F4FBFF", Vector3.new(1.32, 0.5, 4.6), Vector3.new(0, 0.9, 0))
	local wheel = piece("Roda_5FB8FF", Vector3.new(0.44, 0.44, 0.44), Vector3.new(0.45, 0.22, 1.35))
	piece("Roda_5FB8FF", Vector3.new(0.44, 0.44, 0.44), Vector3.new(-0.45, 0.22, -1.35))
	skate.Parent = me
	local plankAt, wheelAt = plank.C0, wheel.C0
	local links, board = BodyAnim.Links(me, SkateRules.Joints), SkateRules.Board(Vector3.new(0, HOME.Y - hrp.Position.Y, 0), plank.Part1.Size, 0)
	-- onde está a sola (vista da raiz), pelo encaixe e pelo Transform das juntas, e o quanto ela passa da lixa (+) ou entra nela (-)
	local function sole(side)
		local list, cf = joints(me), CFrame.identity
		for _, n in { "Root", side .. "Hip", side .. "Knee", side .. "Ankle" } do cf *= links[n].C0 * list[n].Transform * links[n].C1:Inverse() end
		return cf * CFrame.new(0, -me[side .. "Foot"].Size.Y / 2, 0)
	end
	local function gap(side)
		local at = (plank.C0 * plankAt:Inverse() * CFrame.new(board.At)):Inverse() * sole(side)
		return at.Y - SkateRules.Top(board, at.Z)
	end
	local function turned(weld, base)
		local _, angle = (weld.C0 * base:Inverse()):ToAxisAngle()
		return math.deg(math.abs(angle))
	end
	-- anda de mentira: a raiz fica no lugar e só a velocidade muda
	local function go(seconds, speed, each)
		local t1 = os.clock()
		while os.clock() - t1 < seconds do
			hrp.AssemblyLinearVelocity = hrp.CFrame.LookVector * speed
			task.wait()
			each()
		end
	end
	r.skRoll, r.skGap, r.skStep, r.skFloor, r.skPuffs, r.skFlip, r.skBrake = { 9, -9 }, 0, { 9, -9 }, 9, 0, 0, 0
	do -- quanto custa a conta de um quadro de uma pessoa (neste servidor; um celular é bem mais lento)
		local rider = SkateRules.New()
		local rolling = { Speed = 24, Turn = 0.5, Rise = 0, Ground = true, Height = 0, Gravity = 196.2, Carry = false, Still = false }
		local rigged = SkateRules.Rig(links, board, links.RightAnkle.C1.Position.Y + me.RightFoot.Size.Y / 2)
		local t1 = os.clock()
		for _ = 1, 600 do
			SkateRules.Step(rider, rolling, 1 / 60, "Classico", Config.FX.Escape.Skate)
			SkateRules.Solve(rigged, rider)
		end
		r.skCost = (os.clock() - t1) / 600 * 1e6
	end

	me:SetAttribute("Skate", true)
	send("SkateOn")
	task.wait(1.1)
	r.ride = bent(me)
	go(1.4, 0, function() -- parado: a prancha rola e o pé direito fica no chão
		local z = plank.C0.Z - plankAt.Z
		r.skRoll = { math.min(r.skRoll[1], z), math.max(r.skRoll[2], z) }
		r.skGap = math.max(r.skGap, math.abs(gap("Left")))
		r.skFloor = math.min(r.skFloor, sole("Right").Y - board.At.Y)
	end)
	r.skStand = sole("Right").Y - board.At.Y
	go(3.4, 24, function() -- a arrancada e a remada: o pé direito varre o chão e o esquerdo não sai da prancha
		local z = sole("Right").Z
		r.skStep = { math.min(r.skStep[1], z), math.max(r.skStep[2], z) }
		r.skGap = math.max(r.skGap, math.abs(gap("Left")))
		r.skFloor = math.min(r.skFloor, sole("Right").Y - board.At.Y)
		r.skPuffs = math.max(r.skPuffs, fxCount("FxPuff"))
	end)
	local trail = me.HumanoidRootPart:FindFirstChildOfClass("Trail")
	r.trail = trail ~= nil
	local before = joints(me).Root or joints(me).LowerTorso
	local straight = before and before.Transform
	for _ = 1, 20 do hrp.CFrame *= CFrame.Angles(0, 0.09, 0) hrp.AssemblyLinearVelocity = hrp.CFrame.LookVector * 24 task.wait() end
	r.lean = before and math.deg(select(2, (straight:Inverse() * before.Transform):ToAxisAngle()))
	go(0.4, 24, function() end)
	-- um pulo comum: a manobra do skate de sempre (a prancha roda), e depois a freada (o nariz sobe) e a prancha de volta ao lugar
	local base, y, v = hrp.CFrame, 0, 50
	local ribbon = hrp:FindFirstChildWhichIsA("Trail")
	r.skInk = { ribbon ~= nil and ribbon.Enabled }
	while v > -50 do
		local dt = task.wait()
		v -= Workspace.Gravity * dt
		y = math.max(0, y + v * dt)
		hrp.CFrame = base + Vector3.new(0, y, 0)
		hrp.AssemblyLinearVelocity = base.LookVector * 24 + Vector3.new(0, v, 0)
		r.skFlip = math.max(r.skFlip, turned(wheel, wheelAt))
		if y > 3 then r.skInk[2] = ribbon ~= nil and ribbon.Enabled end
	end
	hrp.CFrame = base
	go(1, 24, function() end)
	r.skInk[3] = ribbon ~= nil and ribbon.Enabled
	go(0.35, 0, function() r.skBrake = math.max(r.skBrake, turned(plank, plankAt)) end)
	-- o estilo da loja de Robux: o rastro novo no lugar do velho, com as cores e as faíscas dele; e o de sempre de volta
	local function trails()
		local n, last = 0, nil
		for _, d in me.HumanoidRootPart:GetChildren() do if d:IsA("Trail") then n += 1 last = d end end
		local sparks = 0
		for _, d in me.HumanoidRootPart:GetDescendants() do if d:IsA("ParticleEmitter") then sparks += 1 end end
		return { n, last and #last.Color.Keypoints, last and "#" .. string.upper(last.Color.Keypoints[1].Value:ToHex()), sparks }
	end
	r.plainTrail = trails()
	me:SetAttribute("SkateStyle", "ArcoIris") task.wait(0.1)
	r.rainbow = trails()
	me:SetAttribute("SkateStyle", "Fogo") task.wait(0.1)
	r.fire = trails()
	me:SetAttribute("SkateStyle", "Inventado") task.wait(0.1)
	r.oddStyle = trails()
	me:SetAttribute("SkateStyle", "Fogo") task.wait(0.1)
	send("SkateFall", { Seconds = 3 }) me:SetAttribute("Skate", nil)
	r.skBack = math.max((plank.C0.Position - plankAt.Position).Magnitude, (wheel.C0.Position - wheelAt.Position).Magnitude)
	skate:Destroy()
	me.Humanoid.HipHeight -= 1
	me:PivotTo(me:GetPivot() - Vector3.yAxis)
	task.wait(0.4)
	r.fall = bent(me)
	r.trailOff = me.HumanoidRootPart:FindFirstChildOfClass("Trail") == nil and trails()[4] == 0
	me:SetAttribute("SkateStyle", nil)
	task.wait(1.6)
	r.fallBack = bent(me)

	-- a pose do VIP e um foguete da festa
	local quiet = fxCount()
	FX.Play("VipPose", me) FX.Play("Firework", HOME + Vector3.new(0, 50, 0), { outer = "#FF5AA0", inner = "#FFCE3D" })
	task.wait(1.05)
	r.partyParts = fxCount() - quiet
	FX.Play("Firework", HOME, nil) FX.Play("VipPose", nil)
	task.wait(3.2)
	r.partyClean = fxCount() - quiet

	-- uma arma na mão, com o cabo de código escondido pelo modelo do Blender (o WeaponBuilder faz assim)
	local arm = Instance.new("Model") arm.Name = "Arma" arm.Parent = me
	local grip = Instance.new("Part") grip.Name = "Handle" grip.Transparency = 1 grip.Parent = arm
	local shown = Instance.new("Model") shown.Name = "Model3D" shown.Parent = arm
	local skin = Instance.new("Part") skin.Name = "Pele" skin.Transparency = 1 skin.Parent = shown
	send("HideIn", { At = place.Position, Place = place, Seconds = 20 })
	local ghost = Workspace[Config.FX.Folder]:FindFirstChild("EscapeGhost")
	local held = ghost and ghost:FindFirstChild("Arma")
	r.ghostArm = held ~= nil and held.Handle.Transparency == 1 and held.Model3D.Pele.Transparency == 0
	arm:Destroy()
	r.ghost = ghost ~= nil and #ghost:GetChildren() > 5 and ghost:FindFirstChildWhichIsA("LuaSourceContainer", true) == nil
	task.wait(0.3)
	r.ghostPose = ghost and ghost.Parent and bent(ghost)
	r.lidUp = lidOpen()
	task.wait(0.35)
	r.shook = (tub.CFrame.Position - binAt.Position).Magnitude + select(2, (binAt:Inverse() * tub.CFrame):ToAxisAngle()) > 1e-3
	task.wait(1)
	r.binBack = (tub.CFrame.Position - binAt.Position).Magnitude < 1e-3
	r.lidDown = lidOpen()[1]
	r.ghostGone = fxCount("EscapeGhost") == 0
	send("HideOut", { Place = place })
	task.wait(0.3)
	r.hideOut = bent(me)
	task.wait(0.8)

	-- 5) o bueiro: a cena dura a viagem, escurece, abre na saída e devolve a câmera
	local entry, exit = HOME + Vector3.new(0, 0, 0), HOME + Vector3.new(120, 0, 0)
	local home = me.HumanoidRootPart.CFrame
	look(CFrame.lookAt(home.Position + Vector3.new(0, 5, 14), home.Position))
	local startCF = camera.CFrame
	send("SewerIn", { At = entry, To = exit, Seconds = 2 })
	task.wait(0.1)
	r.scriptable = camera.CameraType == Enum.CameraType.Scriptable
	r.lid = fxCount("SewerLid") == 1 and fxCount("SewerHole") == 1
	r.bars = playerGui:FindFirstChild("AvenidaCinema") ~= nil and playerGui.AvenidaCinema:FindFirstChild("BarTop") ~= nil and playerGui.AvenidaCinema:FindFirstChild("Skip") ~= nil
	task.wait(0.9)
	me.HumanoidRootPart.CFrame = home + (exit - entry)
	local tunnel = playerGui.AvenidaCinema.Tunnel
	r.dark = tunnel.BackgroundTransparency
	r.rings = 0
	for _, d in tunnel:GetChildren() do if d:IsA("Frame") and d.Visible then r.rings += 1 end end
	local t1 = os.clock()
	while camera.CameraType == Enum.CameraType.Scriptable and os.clock() - t1 < 4 do r.lastCF = camera.CFrame task.wait() end
	r.sceneTime = os.clock() - t1 + 1
	r.landing = (r.lastCF.Position - (startCF.Position + (exit - entry))).Magnitude
	r.lastCF = nil
	send("SewerOut", { At = exit })
	task.wait(0.2)
	r.sewerUp = bent(me)
	task.wait(1.6)
	me.HumanoidRootPart.CFrame = home

	-- pular, nocaute no meio, nocaute antes, e o jogador que não chega
	look(startCF)
	r.sewerRuns = Cutscenes.Sewer(entry, exit, 2)
	task.wait(0.3)
	press[playerGui.AvenidaCinema.Skip]()
	task.wait(0.1)
	r.skip = camera.CameraType == Enum.CameraType.Custom
	task.wait(0.6)
	Cutscenes.Sewer(entry, exit, 2)
	task.wait(0.3)
	me:SetAttribute("Knocked", true)
	task.wait(0.1)
	r.knockStops = camera.CameraType == Enum.CameraType.Custom
	r.knockBlocks = Cutscenes.Sewer(entry, exit, 2) == false and Cutscenes.Escaped() == false
	me:SetAttribute("Knocked", nil)
	task.wait(0.6)
	Cutscenes.Sewer(entry, exit, 0.6)
	t1 = os.clock()
	task.wait(0.1)
	while camera.CameraType == Enum.CameraType.Scriptable and os.clock() - t1 < 6 do task.wait() end
	r.lost = os.clock() - t1
	task.wait(0.6)

	-- o caminho de câmera do dono
	local paths = Instance.new("Folder")
	paths.Name, paths.Parent = "CameraPaths", ReplicatedStorage
	local mine = Instance.new("Folder")
	mine.Name, mine.Parent = "Escaped", paths
	for _, n in { 0, 30, 60 } do
		local v = Instance.new("CFrameValue")
		v.Name, v.Value, v.Parent = tostring(n), CFrame.new(0, 50, n), mine
	end
	look(startCF)
	r.pathRuns = Cutscenes.Escaped()
	task.wait(0.6)
	r.pathY = camera.CFrame.Position.Y - HOME.Y
	r.banner = playerGui:FindFirstChild("AvenidaBanner") and playerGui.AvenidaBanner:FindFirstChildWhichIsA("TextLabel", true).Text
	task.wait(1.2)
	paths:Destroy()
	-- sem o caminho dele: a nossa câmera se afasta e volta
	look(startCF)
	send("Escaped")
	local far = 0
	t1 = os.clock()
	task.wait(0.05)
	while camera.CameraType == Enum.CameraType.Scriptable and os.clock() - t1 < 4 do far = math.max(far, (camera.CFrame.Position - startCF.Position).Magnitude) r.endGap = (camera.CFrame.Position - startCF.Position).Magnitude task.wait() end
	r.pull, r.escapedTime = far, os.clock() - t1
	task.wait(0.6)
	attributes:SetAttribute("Chased", true)
	r.chasedBlocks = Cutscenes.Escaped() == false
	r.chasedSewer = Cutscenes.Sewer(entry, exit, 0.6)
	task.wait(2.6)
	attributes:SetAttribute("Chased", nil)

	-- 6) gráficos baixos e menos movimento
	attributes:SetAttribute("LowGfx", true)
	send("Smoke", { Seconds = 1.2 })
	task.wait(0.7)
	cloud = Workspace[Config.FX.Folder]:FindFirstChild("Smoke")
	r.lowBalls = cloud and #cloud:GetChildren()
	me:SetAttribute("Skate", true)
	for _, kind in { "Slip", "SkateOn", "HideIn", "HideOut", "SewerOut" } do send(kind, { Place = place, Seconds = 1 }) end
	r.lowGhost = fxCount("EscapeGhost")
	r.lowParticles = particles()
	r.lowTrail = me.HumanoidRootPart:FindFirstChildOfClass("Trail") ~= nil
	me:SetAttribute("Skate", nil)
	r.lowEscaped = Cutscenes.Escaped() == true and camera.CameraType == Enum.CameraType.Custom and playerGui:FindFirstChild("AvenidaBanner") ~= nil
	task.wait(2)
	attributes:SetAttribute("LowGfx", nil)
	attributes:SetAttribute("LessMotion", true)
	look(startCF)
	send("HideIn", { At = place.Position, Place = place })
	task.wait(0.15)
	r.calmLid = lidOpen()[1]
	r.calmBin = (tub.CFrame.Position - binAt.Position).Magnitude < 1e-3
	task.wait(1) -- o pulo inteiro e a tampa batendo
	r.calmBin = r.calmBin and (tub.CFrame.Position - binAt.Position).Magnitude < 1e-3
	r.calmShut = lidOpen()[1]
	Cutscenes.Sewer(entry, exit, 0.6)
	task.wait(0.1)
	r.calmCamera = (camera.CFrame.Position - startCF.Position).Magnitude
	r.calmRings = 0
	for _, d in playerGui.AvenidaCinema.Tunnel:GetChildren() do if d:IsA("Frame") then r.calmRings += 1 end end
	task.wait(2.4)
	attributes:SetAttribute("LessMotion", nil)

	-- 7) aviso torto: sem boneco, sem peça, sem lugar, número doido, tipo que não existe
	for _, kind in { "Smoke", "Banana", "Slip", "SkateOn", "SkateOff", "SkateFall", "HideIn", "HideOut", "SewerIn", "SewerOut", "Escaped", "Nada" } do
		EscapeFX.On({ Kind = kind, At = HOME })
		EscapeFX.On({ Kind = kind, At = HOME, Seconds = 0 / 0, UserId = 99 })
		EscapeFX.On({ Kind = kind })
	end
	EscapeFX.On(nil) EscapeFX.On(7) EscapeFX.On({ Kind = 3 })
	-- longe da câmera, a fuga dos outros não é desenhada
	task.wait(8.5) -- a peça invisível de cada som fica 8 s (FX.Sound)
	r.left = fxCount()
	EscapeFX.On({ Kind = "Smoke", UserId = 2, Model = other, At = HOME + Vector3.new(900, 0, 0) })
	r.farSkipped = fxCount() == r.left
	task.wait(0.2)
	r.gui = #playerGui:GetChildren()
	r.finalBent = bent(me) + bent(other) + bent(cop)
	r.connectionsEnd = pre:Count()
	r.cameraEnd = camera.CameraType.Name
end, function(e) return tostring(e) .. " " .. debug.traceback() end)
r.err = if ok then false else tostring(err)
pump:Disconnect()
if oldCamera then Workspace.CurrentCamera = oldCamera end
playerGui:Destroy() stage:Destroy() Client:Destroy()
return HttpService:JSONEncode(out)
"""


def check(result):
    lines, bad = [], 0

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + "animações: " + text)

    r = result["r"]
    get = r.get

    def num(key, default=-1.0):
        v = get(key)
        return v if isinstance(v, (int, float)) else default

    row(not get("err"), f"tudo roda sem erro {get('err') or ''}")
    row(get("clips") == clip_count() and not get("still") and not get("stuck"), f"os {get('clips')} clipes mexem no R15 e no R6 e devolvem as juntas (parados: {get('still')}, tortos no fim: {get('stuck')})")
    row(get("connections") == 0 and get("connectionsEnd") == 0, f"boneco que some no meio não deixa nada ligado ({get('connections')}, {get('connectionsEnd')})")
    row(num("carry") > 25 and num("punchOver") > 25 and 0 <= num("carryBack") < 25, f"o soco toca por cima do malote e a pose do malote volta ({num('carry'):.0f}, {num('punchOver'):.0f}, {num('carryBack'):.1f})")
    row(num("dizzy") > 25 and get("noPunch") is True and 0 <= num("calm") < 1, f"nocaute: tontura, sem soco, e volta ao normal ({num('dizzy'):.0f}, {num('calm'):.2f})")
    cloud = get("cloud") or [0, 0, 0, 0]
    row(num("smokeArm") > 25 and get("balls") == 16 and get("round") is True and 18 <= cloud[0] <= 27 and 8 <= cloud[1] <= 17 and get("smokeGone") is True,
        f"fumaça: joga, vira nuvem de {get('balls')} bolas ({cloud[0]:.0f} de largura, {cloud[1]:.0f} de altura) e some")
    row(num("banana") > 25 and num("slip") > 60 and num("slipLow") > -0.2 and 0 <= num("slipBack") < 1, f"casca: larga; o policial cai de costas sem afundar no chão e levanta ({num('slip'):.0f}, {num('slipLow'):.2f}, {num('slipBack'):.2f})")
    row(num("ride") > 25 and get("trail") is True and num("lean") > 3 and get("trailOff") is True and num("fall") > 40 and 0 <= num("fallBack") < 1,
        f"skate: anda com o risco atrás, tomba na curva ({num('lean'):.0f} graus), cai no golpe e levanta")
    roll, step = get("skRoll") or [0, 0], get("skStep") or [0, 0]
    row(roll[1] - roll[0] > 0.3 and step[1] - step[0] > 2 and num("skPuffs") >= 1 and num("skFlip") > 90 and num("skBrake") > 5 and 0 <= num("skBack") < 1e-4
        and get("skInk") == [True, False, True],
        f"skate vivo: parado a prancha rola {roll[1] - roll[0]:.1f} studs, a remada varre {step[1] - step[0]:.1f} com poeira, a manobra roda {num('skFlip'):.0f} graus sem riscar o ar, a freada empina {num('skBrake'):.0f} e a prancha volta ao lugar")
    row(0 <= num("skGap") < 0.05 and -0.08 < num("skFloor", -9) and abs(num("skStand", 9)) < 0.1 and 0 < num("skCost") < 1000,
        f"o pé não fura nem flutua: na lixa até {num('skGap'):.3f} stud, no chão {num('skStand', 9):.3f} e nunca abaixo de {num('skFloor', -9):.3f}; a conta leva {num('skCost'):.0f} microssegundos por quadro")
    row(get("plainTrail") == [1, 2, "#FF5AA0", 0] and get("rainbow") == [1, 6, "#FF3B4E", 0] and get("fire") == [1, 3, "#FFE45C", 1] and get("oddStyle") == [1, 2, "#FF5AA0", 0],
        f"o rastro segue o estilo do skate, um por vez; estilo inventado vira o de sempre ({get('plainTrail')}, {get('rainbow')}, {get('fire')}, {get('oddStyle')})")
    row((get("partyParts") or 0) >= 4 and (get("partyClean") or 0) <= 0, f"o foguete da festa e o brilho da pose aparecem e somem ({get('partyParts')} peças, sobraram {get('partyClean')})")
    row(get("ghost") is True and get("ghostArm") is True and num("ghostPose") > 25 and get("ghostGone") is True and get("shook") is True and get("binBack") is True and num("hideOut") > 25,
        "esconderijo: a cópia pula dentro e some, a lixeira treme e volta ao lugar")
    lid = get("lidUp") or [0, 99, 0]
    row(lid[0] > 60 and lid[1] < 0.02 and lid[2] > 0.4 and 0 <= num("lidDown") < 0.1,
        f"a tampa da lixeira abre no gonzo quando ele pula ({lid[0]:.0f} graus, sobe {lid[2]:.1f}) e fecha certinho ({num('lidDown'):.2f})")
    row(get("scriptable") is True and get("bars") is True and get("lid") is True and num("dark") < 0.05 and num("rings") >= 7,
        f"bueiro: faixas, botão Pular, tampa que desliza e túnel escuro ({num('rings'):.0f} anéis e gotas)")
    row(1.7 <= num("sceneTime") <= 2.5 and 0 <= num("landing") < 3 and num("sewerUp") > 25, f"a cena dura a viagem ({num('sceneTime'):.2f} s), termina com a câmera de jogo na saída (a {num('landing'):.2f}) e ele sai pulando")
    row(get("sewerRuns") is True and get("skip") is True and get("knockStops") is True and get("knockBlocks") is True and 0.5 <= num("lost") <= 2.6,
        f"Pular, nocaute no meio e viagem que não chega devolvem a câmera ({num('lost'):.2f} s); com nocaute nem começa")
    row(get("pathRuns") is True and num("pathY") > 35 and get("banner") == "ESCAPOU!", f"o caminho de câmera do dono manda na cena ({num('pathY'):.0f}), com o letreiro {get('banner')}")
    row(num("pull") > 4 and 0 <= num("endGap") < 1 and 1.2 <= num("escapedTime") <= 2 and get("chasedBlocks") is True and get("chasedSewer") is True,
        f"ESCAPOU!: a câmera se afasta {num('pull'):.0f} studs e volta sem pulo ({num('endGap'):.2f}); perseguido, só o bueiro tem cena")
    row(get("lowBalls") == 7 and get("lowGhost") == 0 and get("lowParticles") == 0 and get("lowTrail") is False and get("lowEscaped") is True,
        f"gráficos baixos: nuvem de {get('lowBalls')} bolas, sem cópia, partícula nem risco, e só o letreiro")
    row(get("calmBin") is True and num("calmLid") > 40 and 0 <= num("calmShut") < 0.1 and 0 <= num("calmCamera") < 0.1 and get("calmRings") == 0,
        f"menos movimento: nada treme (só a tampa abre, {num('calmLid'):.0f} graus, e fecha, {num('calmShut'):.2f}), e o bueiro só escurece e abre")
    row(num("left", 99) == 0 and get("farSkipped") is True and get("gui") == 0 and 0 <= num("finalBent") < 1 and get("cameraEnd") == "Custom",
        f"aviso torto não quebra e nada sobra (efeitos {get('left')}, telas {get('gui')}, juntas {num('finalBent'):.2f})")
    noise = [q for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(FX|EscapeFX|BodyAnim|Cutscenes|ClientMain)", q["text"])]
    row(not noise, f"o Output fica sem erro nem aviso {[q['text'][:200] for q in noise[:4]]}")
    return lines, bad


def run():
    result = game_check.run_one("das animações", build_script(), "180s")
    if result is None:
        return ["FALHOU animações: a corrida não completou"], 1
    return check(result)


def main():
    if "--script" in sys.argv:
        print(build_script())
        return 0
    lines, bad = run()
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
