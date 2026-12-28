#!/usr/bin/env python3
"""
Confere o que se sente correndo (SpeedFeel e Lens, com o Hud, a perseguição e a festa de nível da TreadmillRun) num servidor do Roblox de
verdade: a câmera que abre, o vento da beirada, a inclinada do corpo num boneco R15, a poeirinha do pé, o empurrãozinho de cada nível, a vez das
cenas, "menos movimento", "gráficos leves" e quanto custa cada quadro. E o passo (Stride): as pernas com teto e o efeito do pé de cada 10 níveis.

    python3 avenida/tools/smoke/veloz_check.py                  # confere
    python3 avenida/tools/smoke/veloz_check.py --dump ui.json   # também grava as telas (o vento e o "+2 km/h" por cima do HUD)

Dublês: o jogador, o relógio (os quadros são batidos na mão, 60 por segundo), o chão debaixo do pé e a velocidade (aqui não há física: ela é posta no
corpo). Não exercitado: a física, a rede, o som, e como fica num celular de verdade.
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

MODULES = screens_check.with_needs(("SpeedFeel", "ChaseScreen", "TreadmillRun", "JunkShop", "DeliveryCard", "Stride"))


def client_source(name):
    if name == "TreadmillRun":
        return esteira_check.client_source(name)
    text = screens_check.client_source(name)
    if name == "SpeedFeel":
        for need in ("FX", "Cutscenes"):
            text = screens_check.swap(text, f'require(script.Parent:WaitForChild("{need}"))', f"_G.Tela.{need}", name)
        text = screens_check.swap(text, "humanoid.FloorMaterial", "_G.Tela.Floor", name)
    if name in ("SpeedFeel", "BodyAnim"):
        text = text.replace("os.clock()", "_G.Tela.Clock()")
    return text


def build_script():
    game = [(n, t) for n, t in game_check.modules(game_check.GAME) if n in ("Models", "Registry")]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, client_source(n)) for n in MODULES]),
        "local ICONS_WITHOUT_ID = { " + ", ".join(f'"{n}"' for n in screens_check.icons_without_id()) + " }",
        "local WEAPONS = {" + ", ".join(f'"{w}"' for w in screens_check.WEAPONS) + "}",
        museum_check.HEAD, screens_check.PRELUDE, BODY,
    ])


BODY = r"""
local Rules, SpeedLook, HudLayout = require(Shared.TreadmillRules), require(Shared.SpeedLook), require(Shared.HudLayout)
local S = Config.FX.Speed
-- o relógio e os quadros
local clock, pre = 100, signal()
_G.Tela.Clock = function() return clock end
_G.Tela.RunService.PreSimulation, _G.Tela.RunService.PreRender = pre, signal()
_G.Tela.Players.GetPlayers = function() return {} end
_G.Tela.Players.PlayerAdded, _G.Tela.Players.PlayerRemoving = signal(), signal()
_G.Tela.UserInputService.JumpRequest = signal()
_G.Tela.RunRemote = { FireServer = function() end }
_G.Tela.Move = Vector3.zero
_G.Tela.Floor = Enum.Material.Asphalt
local busy, puffs, asked = false, {}, {}
_G.Tela.Cutscenes = { Busy = function() return busy end }
local fxFolder = Instance.new("Folder")
fxFolder.Name, fxFolder.Parent = "FXCheck", Workspace
_G.Tela.FX = {
	Folder = function() return fxFolder end, Sound = function() end, Play = function() end, Loop = function() end,
	Template = function(name) table.insert(asked, name) return false end, Puff = function(at, def) table.insert(puffs, { at = at, def = def }) end,
}
-- a câmera de verdade do Roblox (só a do teste)
local camera = Instance.new("Camera")
camera.Parent = Workspace
Workspace.CurrentCamera = camera
camera = Workspace.CurrentCamera
camera.FieldOfView = 70
-- o boneco: R15, com Humanoid, solto (a velocidade é posta nele; sem física ele não sai do lugar)
local me = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
me.Name, me.Parent = "Corredor", Workspace
me:PivotTo(CFrame.new(-60, 5, 0))
local hrp, humanoid = me.HumanoidRootPart, me:FindFirstChildOfClass("Humanoid")
camera.CFrame = CFrame.lookAt(hrp.Position + Vector3.new(0, 5, 14), hrp.Position)
player.Character = me
player.CharacterAdded, player.CharacterRemoving = signal(), signal()
local speed = 0
local function pace(v) speed = v humanoid.WalkSpeed = math.max(Config.Treadmill.Base, v) end
local cost, count, worst = 0, 0, 0
local function frame(dt)
	clock += dt
	hrp.AssemblyLinearVelocity = hrp.CFrame.LookVector * speed
	local t0 = os.clock()
	step:Fire(dt)
	pre:Fire(dt)
	local spent = os.clock() - t0
	cost += spent count += 1 worst = math.max(worst, spent)
end
local function frames(seconds, each)
	for k = 1, math.floor(seconds * 60 + 0.5) do
		frame(1 / 60)
		if each then each(k / 60) end
	end
end
-- o módulo confere a cada CHECK s de verdade se há o que desenhar: espera ele acordar antes de bater os quadros
local function wake() hrp.AssemblyLinearVelocity = hrp.CFrame.LookVector * speed task.wait(0.25) end
local function joint(name)
	for _, d in me:GetDescendants() do
		if d.Name == name and (d:IsA("Motor6D") or d:IsA("AnimationConstraint")) then return d end
	end
	return nil
end
local function pitch(name) local j = joint(name) return if j then math.deg((j.Transform:ToEulerAnglesXYZ())) else nil end

local ok, err = pcall(function()
	Locale.Set("pt")
	local Hud = require(Client.Hud)
	_G.Tela.Hud = Hud
	local hudGui = Instance.new("ScreenGui")
	hudGui.Name, hudGui.Parent = "AvenidaHud", playerGui
	for k, v in { MaxStamina = 100, Stamina = 100, BaseWalkSpeed = 72 } do me:SetAttribute(k, v) end
	player:SetAttribute("Tutorial", 6)
	Hud.Mount(hudGui)
	local top = Config.Treadmill.MaxLevel
	local function save(level) return snapshot({ Wallet = 1840000, Parts = 14, Treadmill = { Tier = 3, Level = level, Bar = 0 } }) end
	Hud.Update(save(top))
	local screen = Instance.new("ScreenGui")
	screen.Name, screen.Parent = "Avenida", playerGui
	local Feel, Run, Chase = require(Client.SpeedFeel), require(Client.TreadmillRun), require(Client.ChaseScreen)
	require(Client.BodyAnim)
	local base = step:Count()
	Feel.Update(save(top))
	task.spawn(Feel.Start)
	task.spawn(Run.Start, screen)
	task.wait(0.4)
	local wind = playerGui:FindFirstChild("AvenidaWind")
	local quietLoops = step:Count()
	local function shown() local n = 0 for _, c in wind:GetChildren() do if c.Visible and c.BackgroundTransparency < 0.97 then n += 1 end end return if wind.Enabled then n else 0 end
	-- cada risco: a ponta de dentro (0 no meio da tela, 1 na borda) e se entra mais de 1 px em algum lugar guardado (o risco é cortado bem na beirada dele)
	local function streaks()
		local near, over, list = 9, 0, 0
		local rects = SpeedLook.Keep(Hud.Screen())
		for _, c in wind:GetChildren() do
			if wind.Enabled and c.Visible and c.BackgroundTransparency < 0.97 then
				list += 1
				local at, a, long = Vector2.new(c.Position.X.Offset, c.Position.Y.Offset), math.rad(c.Rotation), c.Size.X.Offset
				local way = Vector2.new(math.cos(a), math.sin(a))
				for k = 0, 4 do
					local p = at + way * long * (k / 4 - 0.5)
					local rim = math.max(math.abs(p.X - view.X / 2) / (view.X / 2), math.abs(p.Y - view.Y / 2) / (view.Y / 2))
					near = math.min(near, rim)
					for i, q in rects do
						if p.X > q.X + 1 and p.X < q.X + q.W - 1 and p.Y > q.Y + 1 and p.Y < q.Y + q.H - 1 then
							over += 1
							r.where = ("lugar %d, %.1f px para dentro, risco de %.0f px no ângulo %.0f"):format(i, math.min(p.X - q.X, q.X + q.W - p.X, p.Y - q.Y, q.Y + q.H - p.Y), long, c.Rotation)
						end
					end
				end
			end
		end
		return near, over, list
	end

	-- 1) parado: nada roda e a câmera está no lugar
	r.rest = { quietLoops - base, camera.FieldOfView, wind ~= nil and wind.Enabled }
	r.taps = 0
	for _, d in wind:GetDescendants() do if d:IsA("GuiObject") and (d.Active or d:IsA("GuiButton")) then r.taps += 1 end end

	-- 2) sem treino, a 80 km/h: quase nada, e nenhum vento
	pace(24) wake() frames(1.2)
	r.slow = { camera.FieldOfView, shown(), pitch("Waist") }
	-- 3) no máximo da esteira, 240 km/h: a câmera abre macio até 84, o vento chega e o corpo inclina
	pace(0) frames(1.5)
	pace(72) wake()
	local rise, most = {}, 0
	frames(1.5, function(t)
		most = math.max(most, math.abs(camera.FieldOfView - (rise[#rise] or 70)))
		table.insert(rise, camera.FieldOfView)
	end)
	r.fast = { fov = camera.FieldOfView, half = rise[12], jump = most, streaks = shown(), waist = pitch("Waist"), root = pitch("Root"), neck = pitch("Neck") }
	local near, over = 9, 0
	frames(2, function() local a, b = streaks() near, over = math.min(near, a), over + b end)
	r.rim = { near, over }
	r.dust = { #puffs, table.concat(asked, ",") }
	-- cada zona de velocidade: quantos riscos
	r.steps = {}
	for _, level in { 3, 10, 30, 55, 80 } do
		pace(Rules.Speed(level)) frames(1)
		local sum = 0
		frames(1, function() sum += shown() end)
		table.insert(r.steps, { Rules.Shown(Rules.Speed(level)), math.floor(sum / 6 + 0.5) / 10, math.floor(camera.FieldOfView * 100) / 100 })
	end
	-- 4) com o turbo pago (o dobro): não passa disso
	pace(144) frames(1.5)
	r.turbo = { camera.FieldOfView, shown() }
	-- 5) uma cena toma a câmera no meio da corrida: ninguém briga, o vento some; depois volta
	pace(72) frames(1)
	busy = true
	camera.FieldOfView = 38
	frames(1)
	r.scene = { camera.FieldOfView, shown() }
	camera.FieldOfView, busy = 84, false
	frames(1.5)
	r.sceneBack = { camera.FieldOfView, shown() > 0 }
	-- 6) painel aberto e dentro de casa: sem vento, e a câmera continua
	player:SetAttribute("HomeIn", 1) frames(1)
	r.home = { shown(), camera.FieldOfView }
	player:SetAttribute("HomeIn", nil) frames(1)
	-- 7) dentro de uma loja e de uma lojinha do mapa publicado, e do Museu (o cabeçalho das conferências tira o dele do lugar: aqui, uma sala)
	r.shop = {}
	local big, museum, rooms, hall = Instance.new("Folder"), Instance.new("Model"), Instance.new("Folder"), Instance.new("Part")
	big.Name, museum.Name, rooms.Name = "BigHeists", "MuseuSol", "Rooms"
	hall.Anchored, hall.CanCollide, hall.Size, hall.CFrame = true, false, Vector3.new(40, 20, 40), CFrame.new(560, 12, -60)
	hall.Parent, rooms.Parent, museum.Parent, big.Parent = rooms, museum, big, Workspace
	for _, name in { "Shops", "SmallShops", "BigHeists" } do
		local shops, inside = Workspace:FindFirstChild(name), nil
		for _, shop in if shops then shops:GetChildren() else {} do
			if shop:FindFirstChild("Rooms") then inside = shop break end
		end
		if inside then
			local back = hrp.CFrame
			me:PivotTo(require(Client.ShopAlarmEdge).Box(inside).CFrame)
			frames(1)
			table.insert(r.shop, { inside.Name, shown() })
			me:PivotTo(back)
			frames(1)
		end
	end
	big:Destroy()
	-- 8) a perseguição e a corrida se somam
	local folder = Instance.new("Folder")
	folder.Name, folder.Parent = "Police", Workspace
	local cop = Instance.new("Model")
	local p = Instance.new("Part")
	p.Name, p.Anchored, p.CFrame, p.Parent = "HumanoidRootPart", true, hrp.CFrame * CFrame.new(0, 0, 9), cop
	cop.PrimaryPart = p
	cop:SetAttribute("IsPolice", true)
	cop.Parent = folder
	task.spawn(Chase.Start)
	task.wait(0.1)
	cop:SetAttribute("Target", 1)
	task.wait(0.35)
	frames(1.5)
	r.both = camera.FieldOfView
	cop:SetAttribute("Target", nil)
	task.wait(0.35)
	frames(1.5)
	r.alone = camera.FieldOfView
	-- 9) freou: tudo volta ao lugar, e nenhum laço fica
	puffs = {}
	pace(0)
	frames(0.3)
	r.easing = camera.FieldOfView
	frames(2)
	r.stop = { fov = camera.FieldOfView, loops = step:Count() - base, wind = wind.Enabled, waist = pitch("Waist"), dust = #puffs }
	-- 10) subiu de nível em cima da esteira (parado no lugar): o empurrãozinho, e o maior da esteira nova
	player:SetAttribute("Treading", true)
	local function push(stage)
		Feel.Level(stage)
		clock += 0.02
		wake()
		local hi, blown, last = 70, 0, 0
		frames(if stage == 4 then 0.6 else 2.4, function(t)
			hi, blown = math.max(hi, camera.FieldOfView), math.max(blown, shown())
			if camera.FieldOfView > 70.01 then last = t end
		end)
		return { hi, blown, last }
	end
	r.push, r.new = push(nil), push(5)
	r.pushEnd = { camera.FieldOfView, step:Count() - base }
	-- a cor do vento é a da esteira
	Feel.Update(save(Config.Treadmill.Stages[4].Level))
	push(4)
	local c = require(Shared.TreadmillLook).Tones(4).Color -- a do guardião só quando ele já está no jogo
	r.tint, r.tints = 0, 0
	for _, one in wind:GetChildren() do -- entre a cor dela e o branco: o matiz é o mesmo
		if one.Visible then
			local hue = one.BackgroundColor3:ToHSV()
			r.tints += 1
			if math.abs(hue - Color3.fromRGB(c[1], c[2], c[3]):ToHSV()) < 0.03 then r.tint += 1 end
		end
	end
	r.tintBase = Color3.fromRGB(c[1], c[2], c[3]):ToHex()
	frames(2)
	player:SetAttribute("Treading", nil)
	-- 11) menos movimento: câmera parada, sem vento nem inclinar, também no nível novo; gráficos leves: nada
	Feel.Update(save(top))
	player:SetAttribute("LessMotion", true)
	pace(72) wake() Feel.Level(5) frames(1.5)
	r.calm = { camera.FieldOfView, shown(), pitch("Waist") }
	player:SetAttribute("LessMotion", nil)
	frames(1)
	player:SetAttribute("LowGfx", true)
	frames(1)
	r.low = { camera.FieldOfView, shown(), pitch("Waist"), step:Count() - base }
	player:SetAttribute("LowGfx", nil)
	pace(0) wake() frames(2)
	-- 12) quanto custa um quadro com tudo ligado
	pace(72) wake() frames(1)
	cost, count, worst = 0, 0, 0
	frames(5)
	r.cost = { cost / count * 1e6, worst * 1e6 }

	-- 13) o passo: as pernas (uma corrida de verdade tocando no boneco, com o ritmo que o Roblox daria) e o efeito do pé
	pace(0) wake() frames(2)
	local Stride = require(Client.Stride)
	local other = Instance.new("Model") -- outra pessoa por perto, sem o Humanoid ainda: não atrapalha
	other.Name, other.Parent = "Nascendo", Workspace
	_G.Tela.Players.GetPlayers = function() return { player, { Character = other } } end
	local floor = Instance.new("Part")
	floor.Anchored, floor.Size, floor.CFrame, floor.Parent = true, Vector3.new(30, 1, 30), CFrame.new(hrp.Position - Vector3.new(0, humanoid.HipHeight + hrp.Size.Y / 2 + 0.5, 0)), Workspace
	local source = me:FindFirstChild("Animate")
	if not source then
		source = Instance.new("Folder")
		source.Name, source.Parent = "Animate", me
	end
	local run = source:FindFirstChild("run")
	if not run then
		run = Instance.new("Folder")
		run.Name, run.Parent = "run", source
		local a = Instance.new("Animation")
		a.Name, a.AnimationId, a.Parent = "RunAnim", "http://www.roblox.com/asset/?id=913376220", run
	end
	local track = humanoid:FindFirstChildOfClass("Animator"):LoadAnimation(run:FindFirstChildOfClass("Animation"))
	local function legs(v) -- o que o Roblox põe (velocidade × 1,25 / 16) e o que fica
		pace(v)
		track:AdjustSpeed(v * 1.25 / 16)
		Stride.Legs()
		return math.floor(track.Speed * 100 + 0.5) / 100
	end
	Stride.Step()
	track:Play()
	task.wait(0.1)
	r.legs = { legs(24), legs(48), legs(72), legs(144), track.IsPlaying }
	local function foot() -- quantos emissores no pé, qual, ligado
		local spot = hrp:FindFirstChild("Passo")
		local list, on = {}, 0
		for _, e in if spot then spot:GetChildren() else {} do
			table.insert(list, e)
			if e.Enabled then on += 1 end
		end
		return #list, on, if list[1] then list[1].Texture:match("([%w_]+)%.dds") or list[1].Name else "", if list[1] then list[1].Color.Keypoints[1].Value:ToHex() else ""
	end
	local function run_(v) hrp.AssemblyLinearVelocity = hrp.CFrame.LookVector * v Stride.Step() end
	r.feet = {}
	for _, level in { 0, 9, 10, 25, 30, 47, 50, 63, 70, 80 } do
		me:SetAttribute("SpeedLevel", level)
		run_(40)
		local n, on, what, color = foot()
		table.insert(r.feet, { level, n, on, what, color })
	end
	local function state(fn) fn() local _, on = foot() return on end
	r.quiet = {
		state(function() run_(0) end), -- parado
		state(function() floor.Parent = nil run_(40) end), -- no ar
		state(function() floor.Parent = Workspace me:SetAttribute("Skate", true) run_(40) end),
		state(function() me:SetAttribute("Skate", nil) me:SetAttribute("RunTrail", "Troco") run_(40) end),
		state(function() me:SetAttribute("RunTrail", nil) player:SetAttribute("LowGfx", true) run_(40) end),
		state(function() player:SetAttribute("LowGfx", nil) run_(40) end), -- volta
	}
	-- o do dono no lugar do nosso
	local vfx = ReplicatedStorage:FindFirstChild("VFX") or Instance.new("Folder")
	vfx.Name, vfx.Parent = "VFX", ReplicatedStorage
	local mine = Instance.new("Model")
	mine.Name = "Passo40"
	for k = 1, 5 do
		local e = Instance.new("ParticleEmitter")
		e.Name, e.Texture, e.Parent = "Dono" .. k, "rbxassetid://1", mine
	end
	mine.Parent = vfx
	me:SetAttribute("SpeedLevel", 40)
	run_(40)
	r.owner = { foot() }
	mine:Destroy()
	-- subiu para o 50 em cima da esteira, parado: sai um punhado na hora e fica ligado um instante
	run_(0)
	Stride.Burst(49)
	local _, no = foot()
	Stride.Burst(50)
	local n, on, what, color = foot()
	Stride.Step()
	local _, still = foot()
	me:SetAttribute("SpeedLevel", 50)
	task.wait(1.7)
	Stride.Step()
	local _, off = foot()
	r.burst = { no, n, on, what, color, still, off }
	local t0 = os.clock()
	for _ = 1, 200 do Stride.Step() end
	local each = os.clock() - t0
	t0 = os.clock()
	for _ = 1, 200 do Stride.Legs() end
	r.strideCost = { each / 200 * 1e6, (os.clock() - t0) / 200 * 1e6 }
	player.Character = nil
	Stride.Step()
	r.gone = hrp:FindFirstChild("Passo") == nil
	player.Character = me
	track:Stop(0)
	floor:Destroy() other:Destroy()
	_G.Tela.Players.GetPlayers = function() return {} end
	Stride.Step()

	-- 14) em cima da própria esteira de verdade: o corpo parado no lugar, a barra, o "+2 km/h" e o empurrão, tudo junto
	pace(0) wake() frames(2)
	plot:SetAttribute("Owner", 1)
	local built, mill, belt = Instance.new("Folder"), Instance.new("Model"), Instance.new("Part")
	local T = Config.PlotLook.Treadmill
	built.Name, mill.Name = "Built", "Treadmill"
	belt.Name, belt.Anchored, belt.Size = "Belt", true, Vector3.new(T.Belt.X1 - T.Belt.X0, T.Belt.Top, T.Belt.Half * 2)
	belt.CFrame = CFrame.new(-160, 0, 90) * CFrame.new((T.Belt.X0 + T.Belt.X1) / 2, T.Belt.Top / 2, 0)
	belt.Parent, mill.Parent, built.Parent = mill, built, plot
	local function treadmill(level) for k, v in { Level = level, Tier = 3, Bar = 0 } do mill:SetAttribute(k, v) end end
	treadmill(45)
	local street = hrp.CFrame
	local ahead = -belt.CFrame.RightVector
	local function mount() me:PivotTo(CFrame.lookAt(belt.Position + Vector3.new(0, belt.Size.Y / 2 + humanoid.HipHeight + hrp.Size.Y / 2, 0), belt.Position + ahead * 50 + Vector3.new(0, belt.Size.Y / 2 + humanoid.HipHeight + hrp.Size.Y / 2, 0))) end
	mount()
	task.wait(0.4) frames(0.3) task.wait(0.4) frames(0.3)
	local bar = screen:FindFirstChild("TreadmillBar")
	Feel.Update(save(45)) Hud.Update(save(45))
	local before = camera.FieldOfView
	Run.Level({ level = 45, speed = Rules.Speed(45), from = Rules.Speed(44) }) Feel.Level(nil)
	clock += 0.02 wake() frames(0.5)
	local up = screen:FindFirstChild("TreadmillUp")
	r.mill = { player:GetAttribute("Treading") == true, bar ~= nil and bar.Visible, before, camera.FieldOfView, shown(), up ~= nil and up:FindFirstChild("Speed") ~= nil and up.Speed.Text }
	frames(2.5)

	-- a festa de antes sai da tela (o letreiro e o confete), e o empurrão acaba
	local function clean()
		for _, c in screen:GetChildren() do if c.Name == "TreadmillUp" or c.Name == "Frame" then c:Destroy() end end
		clock += 3
	end
	clean()
	-- as telas: correndo a 240 km/h na rua; e, na esteira, o nível novo e a esteira nova com o empurrão
	local input = _G.Tela.UserInputService
	for _, s in { { "pc", 1280, 720, "pt" }, { "celular", 750, 381, "pt" }, { "iphone", 832, 440, "pt" }, { "empe", 390, 844, "pt" }, { "tablet", 1180, 820, "en" } } do
		view = Vector2.new(s[2], s[3])
		input.TouchEnabled, input.KeyboardEnabled = s[1] ~= "pc", s[1] == "pc"
		Locale.Set(s[4])
		for _, d in playerGui:GetDescendants() do if d:IsA("UIScale") and d.Parent:IsA("GuiObject") and d.Parent.Parent:IsA("ScreenGui") then UIKit.autoScale(d.Parent) end end
		for _, q in { { "correndo", 80 }, { "nivel", 45 }, { "esteira", Config.Treadmill.Stages[4].Level } } do
			local level = q[2]
			local v = Rules.Speed(level)
			me:SetAttribute("BaseWalkSpeed", v)
			Hud.Update(save(level)) Feel.Update(save(level)) Run.Update(save(level))
			treadmill(level)
			if q[1] == "correndo" then me:PivotTo(street) else mount() end
			pace(if q[1] == "correndo" then v else 0)
			task.wait(0.3) frames(0.1) Hud.Place() wake()
			if q[1] ~= "correndo" then
				local stage = if q[1] == "esteira" then 4 else nil
				Run.Level({ level = level, speed = v, from = Rules.Speed(level - 1), stage = stage })
				Feel.Level(stage)
				clock += 0.02
			end
			wake()
			task.wait(0.5) -- o letreiro entra e o número do canto termina de virar
			frames(0.45)
			local a, b, n = streaks()
			table.insert(r.rim, { s[1] .. "_" .. q[1], a, b, n })
			local tree = round(dump(hudGui))
			local clockGui = playerGui:FindFirstChild("AvenidaClock")
			for _, c in if clockGui then round(dump(clockGui)).children or {} else {} do table.insert(tree.children, c) end
			for _, c in round(dump(screen)).children or {} do table.insert(tree.children, c) end
			for _, c in round(dump(wind)).children or {} do table.insert(tree.children, 1, c) end
			out.shots[s[1] .. "_" .. q[1]] = { w = view.X, h = view.Y, lang = s[4], tree = tree, fov = camera.FieldOfView }
			clean()
		end
	end
	me:PivotTo(street)
	pace(0) wake() frames(2.5)
	r.last = { camera.FieldOfView, step:Count() - base }
end)
r.err = not ok and tostring(err)
return answer_(out)
"""


def check(result):
    lines, bad = [], 0

    def row(ok, text):
        nonlocal bad
        bad += not ok
        lines.append(("ok     " if ok else "FALHOU ") + text)

    r = result["r"]

    def f(v, d=2):
        return round(v, d) if isinstance(v, (int, float)) and not isinstance(v, bool) else v

    row(not r.get("err"), f"a corrida chegou ao fim ({r.get('err') or 'sem erro'})")
    a = r.get("rest") or [9, 0, True]
    row(a[0] == 0 and abs(a[1] - 70) < 0.01 and a[2] is False and r.get("taps") == 0, f"parado: nenhum laço ({a[0]}), câmera em {f(a[1])}, nada na tela e nada pega toque ({r.get('taps')})")
    a = r.get("slow") or [0, 9, 9]
    row(70 <= a[0] <= 71.5 and a[1] == 0 and abs(a[2] or 0) < 0.5, f"sem treino, a 80 km/h: câmera em {f(a[0])}, {a[1]} riscos, corpo reto ({f(a[2])} graus)")
    q = r.get("fast") or {}
    row(83 <= (q.get("fov") or 0) <= 85 and 71 < (q.get("half") or 0) < 84 and (q.get("jump") or 9) < 1.6, f"a 240 km/h a câmera abre até {f(q.get('fov'))}, macia (em 0,2 s, {f(q.get('half'))}; no maior passo, {f(q.get('jump'))} grau)")
    row((q.get("streaks") or 0) >= 4, f"e o vento chega ({q.get('streaks')} riscos na tela)")
    row(-9 < (q.get("waist") or 0) < -2 and (q.get("neck") or 0) > 2, f"o corpo inclina para a frente (cintura {f(q.get('waist'))}, raiz {f(q.get('root'))}) e a cabeça continua reta (pescoço {f(q.get('neck'))})")
    rim = r.get("rim") or [0, 9]
    row(rim[0] >= 0.63 and rim[1] == 0, f"nenhum risco no meio da tela (o mais de dentro a {f(rim[0])} da borda) nem atrás de botão ({rim[1]}{", " + r["where"] if r.get("where") else ""})")
    other = [x for x in rim[2:] if x[3] > 0]
    row(len(other) >= 12 and all(x[1] >= 0.63 and x[2] == 0 for x in other), f"em toda tela, com o vento na beirada e fora dos botões ({len(other)} fotos, o mais de dentro {f(min([x[1] for x in other] or [0]))})")
    d = r.get("dust") or [0, ""]
    row(d[0] == 3 and d[1] == "Arrancada,Freada,Arrancada", f"a poeirinha da arrancada e da freada: primeiro o efeito do dono, senão o nosso ({d[0]} punhados, pedidos {d[1]})")
    steps = r.get("steps") or []
    row(len(steps) == 5 and steps[0][1] == 0 and all(b[1] > a[1] and b[2] > a[2] for a, b in zip(steps[1:], steps[2:])), f"mais rápido, mais vento e mais aberta: {steps} (km/h, riscos, graus)")
    a = r.get("turbo") or [0, 0]
    row(83 <= a[0] <= 85, f"com o turbo pago não passa disso ({f(a[0])})")
    a, b = r.get("scene") or [0, 9], r.get("sceneBack") or [0, False]
    row(abs(a[0] - 38) < 0.01 and a[1] == 0 and 83 <= b[0] <= 85 and b[1] is True, f"uma cena manda na câmera ({f(a[0])}) e no vento ({a[1]}); depois a corrida volta ({f(b[0])})")
    a = r.get("home") or [9, 0]
    row(a[0] == 0, f"dentro de casa o vento some ({a[0]} riscos)")
    a = r.get("shop") or []
    row(len(a) == 3 and all(x[1] == 0 for x in a), f"dentro de uma loja, de uma lojinha e do Museu também ({a})")
    row(86 <= (r.get("both") or 0) <= 90.1 and 83 <= (r.get("alone") or 0) <= 85, f"a perseguição soma na corrida ({f(r.get('both'))}) e sai sozinha ({f(r.get('alone'))})")
    a = r.get("stop") or {}
    row(70 < (r.get("easing") or 0) < 84 and abs((a.get("fov") or 0) - 70) < 0.01 and a.get("wind") is False and abs(a.get("waist") or 0) < 0.3 and a.get("dust") == 1,
        f"freou: a câmera desce ({f(r.get('easing'))} em 0,3 s) até {f(a.get('fov'))}, o vento some, o corpo endireita ({f(a.get('waist'))}) e o pé levanta {a.get('dust')} poeirinha")
    a, b, c = r.get("push") or [0] * 3, r.get("new") or [0] * 3, r.get("pushEnd") or [0, 9]
    row(73.5 <= a[0] <= 75.5 and a[1] >= 3 and 1.2 <= a[2] <= 2.1, f"subiu de nível parado na esteira: a câmera dá um empurrãozinho ({f(a[0])}), com vento ({a[1]} riscos), por {f(a[2])} s")
    row(b[0] > a[0] + 2 and b[1] >= a[1], f"na esteira nova, um maior ({f(b[0])}, {b[1]} riscos)")
    row(abs(c[0] - 70) < 0.01, f"e a câmera volta certinho ({f(c[0])})")
    a = r.get("mill") or [False] * 6
    row(a[0] is True and a[1] is True and a[2] == 70 and 72.5 <= a[3] <= 75.5 and a[4] >= 3 and a[5] == "Nível 45: 170 km/h", f"em cima da própria esteira, tudo junto: a barra, a câmera ({f(a[2])} e depois {f(a[3])}), {a[4]} riscos e o letreiro ({a[5]})")
    row(r.get("tint", 0) >= 3 and r.get("tint") == r.get("tints"), f"o vento tem a cor da esteira ({r.get('tint')} de {r.get('tints')} riscos no tom de {r.get('tintBase')})")
    a = r.get("calm") or [0, 9, 9]
    row(abs(a[0] - 70) < 0.01 and a[1] == 0 and abs(a[2] or 0) < 0.3, f"menos movimento: câmera em {f(a[0])}, {a[1]} riscos, corpo reto ({f(a[2])})")
    a = r.get("low") or [0, 9, 9, 9]
    row(abs(a[0] - 70) < 0.01 and a[1] == 0 and abs(a[2] or 0) < 0.3, f"gráficos leves: nada além do número (câmera {f(a[0])}, {a[1]} riscos)")
    a = r.get("cost") or [1e9, 1e9]
    row(a[0] < 900, f"um quadro com tudo ligado custa {f(a[0], 0)} milionésimos de segundo (o pior, {f(a[1], 0)})")
    a = r.get("legs") or [0] * 5
    row(a[0] == 1.88 and a[0] < a[1] < a[2] and 2.8 <= a[2] <= 3.05 and a[3] <= 3.1, f"as pernas: a 24, {a[0]} (a conta do Roblox); a 48, {a[1]} (seria 3,75); a 72, {a[2]} (seria 5,63); com o turbo, {a[3]}")
    a = r.get("feet") or []
    row(len(a) == 10 and all(x[1] == 0 for x in a[:2]) and all(x[1] == 1 and x[2] == 1 for x in a[2:]) and len({(x[3], x[4]) for x in a[2:]}) == 8,
        f"o pé: nada até o 9, e um efeito diferente a cada 10 níveis, um emissor por pessoa ({[(x[0], x[3], x[4]) for x in a[2:]]})")
    a = r.get("quiet") or [9]
    row(a == [0, 0, 0, 0, 0, 1], f"parado, no ar, de skate, com o rastro da loja e com gráficos leves, nada; depois volta ({a})")
    a = r.get("owner") or [0]
    row(a[0] == 3 and a[1] == 3 and a[2] == "Dono1", f"o efeito do dono (Passo40) entra no lugar do nosso, até 3 emissores ({a[:3]})")
    a = r.get("burst") or [0] * 7
    row(a[0] == 0 and a[1:4] == [1, 1, "fire_main"] and a[5] == 1 and a[6] == 0, f"no nível 50, parado na esteira, o pé mostra o efeito novo na hora ({a[3]} {a[4]}) e depois apaga")
    a = r.get("strideCost") or [1e9, 1e9]
    row(a[0] < 400 and a[1] < 60, f"o passo custa {f(a[0], 0)} milionésimos a cada 0,1 s e as pernas {f(a[1], 1)} por quadro")
    row(r.get("gone") is True, "quem sai leva o efeito junto")
    a = r.get("last") or [0, 9]
    row(abs(a[0] - 70) < 0.01, f"no fim a câmera está no lugar ({f(a[0])})")
    errors = [x["text"][:260] for x in result["logs"] if x["kind"] == "MessageError" or re.search(r"\[(SpeedFeel|ChaseScreen|BodyAnim|Treadmill|Stride)", x["text"])]
    row(not errors, f"nenhum erro na Saída {errors[:4] if errors else ''}")
    return lines, bad


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    result = game_check.run_one("da corrida", script, "200s")
    if result is None:
        return 1
    if "--dump" in sys.argv:
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as out:
            json.dump({"shots": result.pop("shots", {})}, out, ensure_ascii=False)
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
