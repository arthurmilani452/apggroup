#!/usr/bin/env python3
"""
Confere a esteira na tela de quem corre, num servidor do Roblox de verdade: a barra de baixo, a placa de melhorar o treino, as luzes e
setas da lona, as peças que se mexem, nada escrito em volta de quem corre, o letreiro de nível novo, o nome e as cores do modelo que entrou de
verdade (o do guardião só com ele) e o silêncio dela (nenhum som contínuo, nem os passos do Roblox de quem corre).

    python3 avenida/tools/smoke/esteira_check.py                  # confere
    python3 avenida/tools/smoke/esteira_check.py --dump ui.json   # também grava a árvore de cada tela (o estudo de composição usa)

Os módulos são os de avenida/src (TreadmillRun, TreadmillFX e SoundFX), com o que só existe na tela de um jogador (o jogador, a câmera, o quadro
de desenho, para onde ele anda, o remoto) como dublê. Não exercitado: o personagem de verdade parado em cima da lona, a animação de
correr, o som, e como fica num celular de verdade. Os mini-jogos: esteira_jogos_check.py.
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

MODULES = ("UISound", "Skin", "UIKit", "Toy", "Juice", "PanelKit", "JunkShop", "ShineFX", "DeliveryCard", "FriendPanel", "TreadmillFX", "BaseSign", "TreadmillRun", "SoundFX")


def client_source(name, games=False):
    text = screens_check.client_source(name)
    if name in ("TreadmillFX", "TreadmillRun", "BaseSign", "SoundFX"):
        text = screens_check.swap(text, 'require(script.Parent:WaitForChild("FX"))', "_G.Tela.FX", name)
    if name == "TreadmillFX":
        text = screens_check.swap(text, "workspace.CurrentCamera", "_G.Tela.Camera", name)
    if name == "TreadmillRun":  # o Hud de verdade (quem abre o lugar da barra) é do screens_check
        text = screens_check.swap(text, 'require(script.Parent:WaitForChild("Hud"))', "_G.Tela.Hud :: any", name)
        text = screens_check.swap(text, 'ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("TreadmillRun", 20) :: any', "_G.Tela.RunRemote :: any", name)
        text = screens_check.swap(text, "humanoid.MoveDirection", "_G.Tela.Move", name)
        if not games:  # os mini-jogos têm a conferência deles (esteira_jogos_check.py)
            text = screens_check.swap(text, 'require(script.Parent:WaitForChild("TreadmillGames"))', "{ Hold = function() return false end, Busy = function() return false end } :: any", name)
    return text


BODY = r"""
local Rules, Look = require(Shared.TreadmillRules), require(Shared.TreadmillLook)
local ok, err = pcall(function()
	local S, T = Config.FX.Treadmill, Config.PlotLook.Treadmill
	Locale.Set("pt")
	-- a base do jogador, com a esteira no lugar, na altura e no giro do palco do lado de fora do muro, e a de um vizinho
	local function treadmill(where, owner, at, level, tier)
		where:SetAttribute("Owner", owner)
		local built = Instance.new("Folder")
		built.Name, built.Parent = "Built", where
		local m = Instance.new("Model")
		m.Name = "Treadmill"
		m:SetAttribute("Level", level) m:SetAttribute("Tier", tier) m:SetAttribute("Bar", 0)
		local B = T.Belt
		local belt = Instance.new("Part")
		belt.Name, belt.Anchored, belt.Size = "Belt", true, Vector3.new(B.X1 - B.X0, B.Top, B.Half * 2)
		belt.CFrame, belt.Parent = at * CFrame.new((B.X0 + B.X1) / 2, B.Top / 2, 0), m
		m.Parent = built
		return m, belt
	end
	local frame = CFrame.new(T.At[1], T.Up, T.At[2]) * CFrame.Angles(0, math.rad(T.Yaw), 0)
	local mine, belt = treadmill(plot, 1, frame, 4, 1)
	local other = Instance.new("Folder")
	other.Name, other.Parent = "Plot2", plots
	local theirs = treadmill(other, 2, CFrame.new(-30, 0, 30), 60, 3)
	theirs:SetAttribute("Skin", "EsteiraGuarda" .. Look.Stage(60)) -- a do vizinho já tem o guardião; a minha, ainda não
	-- o modelo da esteira de agora: só as peças que se mexem importam aqui
	local function skin(stage, kinds, model3D)
		for _, c in mine:GetChildren() do if c:GetAttribute("Stage") then c:Destroy() end end
		local m = Instance.new("Model")
		m.Name = "Esteira" .. stage
		m:SetAttribute("Stage", stage)
		if model3D then m:SetAttribute("Model3D", model3D .. stage) end
		mine:SetAttribute("Skin", (model3D or "Esteira") .. stage) -- como o servidor: o modelo que entrou (PlotBuilder)
		for i, kind in kinds do
			local p = Instance.new("Part")
			p.Name, p.Anchored, p.Size, p.CFrame, p.Parent = kind .. "_FF0000_Neon", true, Vector3.one, frame * CFrame.new(-8, 4 + i, 1.5), m
			if kind == "Palpebra" then p.Transparency = 1 end -- como o servidor entrega: de olho aberto
		end
		m.Parent = mine
		return m
	end
	skin(1, { "PiscaA", "PiscaB" })

	local told = {}
	_G.Tela.Move = Vector3.zero
	_G.Tela.RunRemote = { FireServer = function(_, on) table.insert(told, on) end }
	_G.Tela.RunService.PreSimulation, _G.Tela.RunService.PreRender = signal(), signal()
	_G.Tela.Camera = { CFrame = CFrame.new(20, 12, 10) }
	local fxFolder = Instance.new("Folder")
	fxFolder.Name, fxFolder.Parent = "FXCheck", Workspace
	local sounds, loops, loudest = {}, {}, 0
	local asked, bursts = {}, 0
	_G.Tela.FX = {
		Folder = function() return fxFolder end, Sound = function(name, _, volume) table.insert(sounds, name) loudest = math.max(loudest, volume or 1) end, Play = function() end,
		Loop = function(name, parent) table.insert(loops, name) return Instance.new("Sound", parent) end,
		Template = function(name) table.insert(asked, name) return false end, Puff = function() bursts += 1 end,
	}
	local humanoid = Instance.new("Humanoid")
	humanoid.Parent = body
	local onBelt = belt.CFrame * CFrame.new(0.8, belt.Size.Y / 2 + 3, 0.5) -- de lado para o painel, fora do meio
	local away = CFrame.new(-60, 5, -60)
	root.CFrame = away
	local leap = signal()
	_G.Tela.UserInputService.JumpRequest = leap
	local docked = nil
	_G.Tela.Hud = {
		Screen = function(dock) return { W = 1280, H = 720, Touch = false, Scale = UIKit.currentScale(), Inset = 58, Dock = dock.Y, DockW = dock.X } end,
		Dock = function(_, size) docked = size end,
	}

	-- os passos do Roblox (o laço "Running" na raiz de cada boneco): os da pessoa e os do vizinho, que corre na dele o tempo todo
	local function steps(at)
		local s = Instance.new("Sound")
		s.Name, s.Looped, s.Volume, s.Parent = "Running", true, 0.65, at
		return s
	end
	local neighbour, theirRoot = Instance.new("Model"), Instance.new("Part")
	theirRoot.Name, theirRoot.Anchored, theirRoot.Parent, neighbour.Parent = "HumanoidRootPart", true, neighbour, Workspace
	local mySteps, theirSteps = steps(root), steps(theirRoot)
	theirs:SetAttribute("Running", true)
	_G.Tela.Players.GetPlayerByUserId = function(_, id) return if id == 1 then player else { UserId = id, Character = neighbour } end
	for _, name in { "Shops", "SmallShops" } do
		if not Workspace:FindFirstChild(name) then Instance.new("Folder", Workspace).Name = name end
	end

	local screen = Instance.new("ScreenGui")
	screen.Name, screen.Parent = "Avenida", playerGui
	local Run, Fx = require(Client.TreadmillRun), require(Client.TreadmillFX)
	task.spawn(require(Client.SoundFX).Start)
	task.spawn(Fx.Start)
	task.spawn(Run.Start, screen)
	local ahead = -belt.CFrame.RightVector -- para o painel
	local function frames(n) for _ = 1, n do _G.Tela.RunService.PreSimulation:Fire(1 / 60) _G.Tela.RunService.PreRender:Fire(1 / 60) task.wait() end end
	local function look(name, gui, w, h) out.shots[name] = { w = w, h = h, lang = Locale.Language(), tree = round(dump(gui)) } end
	local function turned() return math.deg(root.CFrame.LookVector:Angle(ahead)) end
	frames(20)
	task.wait(0.3)
	local bar = screen:FindFirstChild("TreadmillBar")
	r.quiet = #told == 0 and bar ~= nil and bar.Visible == false and humanoid.AutoRotate

	-- 1) subiu nela sem segurar nada: já corre sozinho, vira para o painel e vai para o meio; a barra aparece e diz como sair
	root.CFrame = onBelt
	r.sideways = turned()
	frames(2)
	r.auto = told[1] == true
	frames(40)
	task.wait(0.25)
	r.turned, r.holds = turned(), humanoid.AutoRotate == false
	local pull = belt.CFrame:VectorToObjectSpace(belt.AssemblyLinearVelocity)
	r.pull = pull.X < -0.5 and pull.Z < -0.5 and math.abs(pull.Y) < 1e-3
	r.bar = bar.Visible and docked ~= nil and docked.X == S.Bar.W and attributes:GetAttribute("HandsBusy") == true
	r.tip, r.title, r.level, r.speed, r.next = bar.Goal.Text, bar.Title.Text, bar.Medal.Level.Text, bar.Speed.Text, bar.After.Text
	-- nenhum texto da barra em cima de outro
	r.crossed = {}
	local list = {}
	for _, c in bar:GetChildren() do if c:IsA("TextLabel") or c.Name == "Rail" or c.Name == "Icon" then table.insert(list, c) end end
	for i, a in list do
		local ap, as = a.Position, a.Size
		if ap.X.Offset < 0 or ap.Y.Offset < 0 or ap.X.Offset + as.X.Offset > S.Bar.W or ap.Y.Offset + as.Y.Offset > S.Bar.H then table.insert(r.crossed, a.Name .. " fora") end
		for k = i + 1, #list do
			local bp, bs = list[k].Position, list[k].Size
			if ap.X.Offset < bp.X.Offset + bs.X.Offset and bp.X.Offset < ap.X.Offset + as.X.Offset and ap.Y.Offset < bp.Y.Offset + bs.Y.Offset and bp.Y.Offset < ap.Y.Offset + as.Y.Offset then
				table.insert(r.crossed, a.Name .. " x " .. list[k].Name)
			end
		end
	end
	look("barra_subiu", screen, 1280, 720)

	-- 2) a placa: só na própria base; sem dinheiro não chama
	local function sign() return fxFolder:FindFirstChild("TreadmillSign") end
	local function face() return playerGui:FindFirstChild("TreadmillSign") end
	r.signs = 0
	for _, c in fxFolder:GetChildren() do if c.Name == "TreadmillSign" then r.signs += 1 end end
	local alert = sign():FindFirstChild("Alert", true)
	Run.Update(snapshot({ Wallet = 10 }))
	r.poor = alert.Enabled == false and face().Buy.BackgroundColor3 == UIKit.Colors.Track
	Run.Update(snapshot({ Wallet = 1e9 }))
	r.rich = alert.Enabled == false and face().Buy.BackgroundColor3 == UIKit.Colors.Buy -- correndo, só o botão verde
	r.sign, r.gain, r.price = face().Title.Text, face().Gain.Text, face().Buy:FindFirstChildOfClass("TextLabel").Text
	r.wantPrice = PanelKit.Money(Rules.TierPrice(2))
	look("placa", face(), 300, 186)
	-- comprar: o State novo chega antes da resposta, e o preço no botão é o da próxima
	answer = function() Run.Update(snapshot({ Wallet = 1e9, Treadmill = { Tier = 2, Level = 4, Bar = 10 } })) return true end
	press[face().Buy]()
	r.bought = #calls == 1 and calls[1][1] == "Treadmill"
	r.after, r.wantAfter = face().Buy:FindFirstChildOfClass("TextLabel").Text, PanelKit.Money(Rules.TierPrice(3))
	mine:SetAttribute("Tier", 2)

	-- 3) empurrando para o painel: corre igual, parado no lugar; avisa o servidor. Em volta dele, nada escrito
	_G.Tela.Move = ahead
	frames(30)
	task.wait(0.25)
	r.told = not table.find(told, false)
	local push = belt.AssemblyLinearVelocity
	r.push = push:Dot(-ahead) > humanoid.WalkSpeed * 0.7 and math.abs(push.Y) < 1e-3
	task.wait(S.LeaveTip.Time) -- (e o "-$" da compra lá de cima, que é da compra, já sumiu)
	r.loose = {}
	for _, where in { body, fxFolder } do
		for _, d in where:GetDescendants() do
			if d:IsA("BillboardGui") and d.Enabled and d.Name ~= "TreadmillTag" then table.insert(r.loose, d:GetFullName()) end
		end
	end
	r.goal = bar.Goal.Text
	mine:SetAttribute("Bar", Rules.Need(4) * 0.6)
	task.wait(0.55)
	r.fill = bar.Rail.Room.Fill.Size.X.Scale
	r.points = bar.Rail.Points.Text
	look("barra_correndo", screen, 1280, 720)
	local more = #told
	task.wait(S.Refresh) frames(3)
	r.repeats = #told > more
	r.hushed = mySteps.Volume == 0 and theirSteps.Volume == 0

	-- 4) as luzes, as setas e a etiqueta (a do vizinho também)
	local views, lit = 0, {}
	for _, v in fxFolder:GetChildren() do if v.Name == "TreadmillView" then views += 1 end end
	r.views = views
	local function viewOf(name)
		for _, v in fxFolder:GetChildren() do
			local t = v.Name == "TreadmillView" and v.Shine:FindFirstChild("TreadmillTag")
			if t and t:FindFirstChild("Name_").Text == name then return v end
		end
		return nil
	end
	local v = viewOf(Locale.T("TREAD_OLD_1"))
	local function count(view, name, neon) local n = 0 for _, p in view:GetChildren() do if p.Name == name and (not neon or p.Material == Enum.Material.Neon) then n += 1 end end return n end
	r.lamps, r.lit, r.wantLit = count(v, "Lamp"), count(v, "Lamp", true), Look.Lit(4) * (count(v, "Lamp") / S.Lamps)
	r.arrows = count(v, "Arrow")
	r.tag, r.wantTag = v.Shine.TreadmillTag.Step.Text, "+" .. Look.StepPoints(Rules.Rate(2)) .. "/passo"
	r.tagOff = v.Shine.TreadmillTag.Enabled == false
	local beside = viewOf(Locale.T("TREAD_NAME_" .. Look.Stage(60)))
	r.tagTheirs = beside ~= nil and beside.Shine.TreadmillTag.Enabled
	r.neighbour = viewOf(Locale.T("TREAD_NAME_" .. Look.Stage(60))) ~= nil
	local arrow = v:FindFirstChild("Arrow")
	local was = arrow.Position
	frames(4)
	r.rolls = (arrow.Position - was).Magnitude > 0.05
	look("etiqueta", v.Shine.TreadmillTag, S.Tag.W, S.Tag.H)

	-- 5) nível novo, e depois uma esteira nova
	mine:SetAttribute("Level", 5) mine:SetAttribute("Bar", 0)
	Run.Level({ level = 5, speed = Rules.Speed(5), from = Rules.Speed(4) })
	task.wait(0.4)
	r.up, r.upSpeed = screen.TreadmillUp:FindFirstChild("Text").Text, screen.TreadmillUp.Speed.Text
	look("nivel", screen, 1280, 720)
	task.wait(S.UpTime + 0.5)
	r.upGone = screen:FindFirstChild("TreadmillUp") == nil
	local level = Config.Treadmill.Stages[5].Level
	mine:SetAttribute("Level", level)
	local spinner = skin(5, { "Gira", "Fogo", "Sobe" }) -- o guardião não veio: entrou a de antes, e tudo na tela diz o nome dela
	Run.Level({ level = level, speed = Rules.Speed(level), from = Rules.Speed(level - 1), stage = 5, skin = mine:GetAttribute("Skin") })
	task.wait(0.5)
	r.new, r.newSub = screen.TreadmillUp:FindFirstChild("Text").Text, screen.TreadmillUp.Speed.Text
	look("esteira_nova", screen, 1280, 720)
	r.sounds = table.concat(sounds, ",")
	v = viewOf(Locale.T("TREAD_OLD_5"))
	r.renamed = v ~= nil and viewOf(Locale.T("TREAD_NAME_5")) == nil
	-- a barra promete a próxima com o nome do modelo que ela vai ter
	mine:SetAttribute("NextSkin", "EsteiraNova6") task.wait(0.3) -- a barra se refaz a cada 0,2 s
	r.nextOld = bar.Goal.Text
	mine:SetAttribute("NextSkin", "EsteiraGuarda6") task.wait(0.3)
	r.nextNew = bar.Goal.Text
	local gira, fogo, sobe = spinner:FindFirstChild("Gira_FF0000_Neon"), spinner:FindFirstChild("Fogo_FF0000_Neon"), spinner:FindFirstChild("Sobe_FF0000_Neon")
	local g, s = gira.Position, sobe.Position
	frames(12)
	local axis = (frame * CFrame.new(S.Move.Axis[5], 0, 0)).Position
	local function ray(p) return (Vector3.new(p.X, 0, p.Z) - Vector3.new(axis.X, 0, axis.Z)).Magnitude end
	r.spins = (gira.Position - g).Magnitude > 0.05 and math.abs(ray(gira.Position) - ray(g)) < 0.05 and math.abs(gira.Position.Y - g.Y) < 0.01
	r.bobs = math.abs(sobe.Position.Y - s.Y) > 0.005
	r.burns = fogo.Transparency < 0.6
	r.asked, r.bursts = table.concat(asked, ","), bursts
	task.wait(S.NewTime)

	-- 5b) as esteiras refeitas e as do guardião, uma por uma (de mentira: só as peças que mexem): cada peça mexe com ela parada, e mais com alguém
	-- correndo; partículas e peças soltas em volta; e o efeito do dono (VFX/Esteira_<nome>) entra no lugar das nossas
	r.remade, r.remadeBad, r.named, r.misnamed = 0, {}, 0, {}
	local function remade(stage, kind3D)
		local kinds = {}
		for kind, row in (if kind3D == "EsteiraGuarda" then S.Guard else S.New)[stage].Movers do if row.At then table.insert(kinds, kind) end end
		local model = skin(stage, kinds, kind3D)
		local parts = model:GetChildren()
		task.wait(S.Scan + 0.1)
		local extra
		for _, view in fxFolder:GetChildren() do extra = extra or view:FindFirstChild("Extra") end
		-- passa a festa de subir de nível (ela inteira se agita) e o pulo de cada peça nova até o lugar da vez: só daí em diante ela está parada mesmo
		for _ = 1, 60 do _G.Tela.RunService.PreRender:Fire(0.1) end
		-- quanto cada peça anda e gira em `n` quadros: a soma dos passos (medir a distância da saída engana com a que gira, que volta para perto dela)
		local function moved(n)
			local walked, last = {}, {}
			for i, p in parts do walked[i], last[i] = 0, p.CFrame end
			for _ = 1, n do
				frames(1)
				for i, p in parts do
					local was, now = last[i], p.CFrame
					walked[i] += (now.Position - was.Position).Magnitude + (now.LookVector - was.LookVector).Magnitude + (now.UpVector - was.UpVector).Magnitude
					last[i] = now
				end
			end
			return walked
		end
		return parts, extra, moved
	end
	local function rates(extra) local sum = 0 for _, d in extra:GetDescendants() do if d:IsA("ParticleEmitter") then sum += d.Rate end end return sum end
	local all = {}
	for stage, row in S.New do table.insert(all, { stage, row, "EsteiraNova" }) end
	for stage, row in S.Guard do table.insert(all, { stage, row, "EsteiraGuarda" }) end
	for _, one in all do
		local stage, new = one[1], one[2]
		root.CFrame = away
		frames(3)
		local parts, extra, moved = remade(stage, one[3])
		if not extra then
			table.insert(r.remadeBad, one[3] .. stage .. " sem efeito")
			continue
		end
		local calm, calmRate = moved(70), rates(extra)
		root.CFrame = onBelt
		frames(30)
		task.wait(S.Scan + 0.1)
		local run, runRate = moved(70), rates(extra)
		-- a etiqueta em cima dela, a barra, as setas e as luzes: o nome e as cores do modelo que entrou, não os do nível
		local row = Config.Treadmill.Stages[stage]
		local guard = one[3] == "EsteiraGuarda"
		local name, tones = Locale.T((if guard then "TREAD_NAME_" else "TREAD_OLD_") .. stage), if guard then row else row.Old or row
		local on, back = Color3.fromRGB(table.unpack(tones.Color)), Color3.fromRGB(table.unpack(tones.Belt))
		local label = v.Shine.TreadmillTag:FindFirstChild("Name_")
		r.named += 1
		if label.Text ~= name or label.TextColor3 ~= on or bar.Title.Text ~= UIKit.upper(name) or bar.Title.TextColor3 ~= on or v:FindFirstChild("Arrow").Color ~= back then
			table.insert(r.misnamed, one[3] .. stage .. " (" .. label.Text .. " | " .. bar.Title.Text .. ")")
		end
		for i, p in parts do
			if calm[i] < 0.02 then table.insert(r.remadeBad, one[3] .. stage .. " " .. p.Name .. " parada") end
			local times = run[i] / math.max(calm[i], 1e-6)
			r.least = math.min(r.least or times, times)
			if times < 1.2 then table.insert(r.remadeBad, string.format("%s%d %s menos viva correndo (%.2f vezes)", one[3], stage, p.Name, times)) end
			r.remade += 1
		end
		if not (runRate > calmRate) then table.insert(r.remadeBad, one[3] .. stage .. " partículas " .. calmRate .. " > " .. runRate) end
		local loose, seen = 0, 0
		for _, p in extra:GetChildren() do if p.Name ~= "Puff" then loose += 1 if p.Transparency < 1 then seen += 1 end end end
		local want = 0
		for _, row in new.Loose do want += row.N end
		if loose ~= want or (want > 0 and seen == 0) then table.insert(r.remadeBad, one[3] .. stage .. " soltas " .. loose .. "/" .. seen .. " de " .. want) end
	end
	-- 5c) o olho do guardião: aberto quase sempre, fecha por um instante; a ponta acesa do cervo respira sem apagar; com menos movimento, olho aberto
	root.CFrame = away
	local deer = skin(12, { "Palpebra", "Ponta" }, "EsteiraGuarda")
	local lid, tip = deer:FindFirstChild("Palpebra_FF0000_Neon"), deer:FindFirstChild("Ponta_FF0000_Neon")
	task.wait(S.Scan + 0.1)
	local shut, dim, total = 0, 0, 900
	for _ = 1, total do
		_G.Tela.RunService.PreRender:Fire(1 / 60)
		shut += if lid.Transparency < 0.5 then 1 else 0
		dim = math.max(dim, tip.Transparency)
	end
	r.shut, r.dim = shut / total, dim
	attributes:SetAttribute("LessMotion", true)
	task.wait(S.Scan + 0.1)
	r.stare = true
	for _ = 1, 300 do
		_G.Tela.RunService.PreRender:Fire(1 / 60)
		if lid.Transparency < 1 then r.stare = false end
	end
	attributes:SetAttribute("LessMotion", nil)
	task.wait(S.Scan + 0.1)

	local shelf = game:GetService("ReplicatedStorage")
	local vfx = shelf:FindFirstChild("VFX") or Instance.new("Folder")
	vfx.Name, vfx.Parent = "VFX", shelf
	local own = Instance.new("Model")
	own.Name = S.New[5].Effect
	local middle = Instance.new("Part")
	middle.Name, middle.Size, middle.Transparency, middle.Parent = "Meio", Vector3.one, 1, own
	own.PrimaryPart = middle
	Instance.new("ParticleEmitter").Parent = middle
	own.Parent = vfx
	root.CFrame = away
	frames(3)
	local _, extra = remade(5, "EsteiraNova")
	local mark = extra and extra:FindFirstChild(own.Name)
	local emitter = mark and mark:FindFirstChildWhichIsA("ParticleEmitter", true)
	r.ownIdle = emitter ~= nil and emitter.Enabled == false and extra:FindFirstChild("Puff") == nil and (mark.Meio.Position - frame.Position).Magnitude < 0.01
	root.CFrame = onBelt
	frames(3)
	task.wait(S.Scan + 0.1)
	r.ownRuns = emitter ~= nil and emitter.Enabled
	own:Destroy()
	spinner = skin(5, { "Gira", "Fogo", "Sobe" })
	fogo = spinner:FindFirstChild("Fogo_FF0000_Neon")
	task.wait(S.Scan + 0.1)
	frames(3)

	-- 6) andando de lado ou para trás a lona solta, o servidor sabe e o boneco gira livre; soltou ainda em cima, corre de novo
	local sideways = belt.CFrame.LookVector
	_G.Tela.Move = sideways
	frames(3)
	r.stops = told[#told] == false and belt.AssemblyLinearVelocity.Magnitude < 1e-3 and humanoid.AutoRotate
	task.wait(S.Scan + 0.1) frames(2)
	r.fireOff = fogo.Transparency == 1
	r.hint = bar.Goal.Text
	_G.Tela.Move = -ahead
	frames(3)
	r.back = told[#told] == false
	r.stepsBack = math.abs(mySteps.Volume - 0.65) < 1e-3 and theirSteps.Volume == 0 -- desceu: os passos dele voltam na hora; os do vizinho, que continua, não
	_G.Tela.Move = Vector3.zero
	frames(3)
	r.again = told[#told] == true
	-- pular sai: um pulo para o lado, e ela não pega de novo sozinha; empurrou para a frente, pega
	leap:Fire()
	frames(2)
	local fly = belt.CFrame:VectorToObjectSpace(root.AssemblyLinearVelocity)
	r.hop = told[#told] == false and math.abs(fly.Z) > S.Hop.Speed * 0.9 and math.abs(fly.X) < 0.1
	r.hopSide = fly.Z
	frames(40)
	r.stays = told[#told] == false
	_G.Tela.Move = ahead
	frames(3)
	r.recalls = told[#told] == true
	leap:Fire()
	frames(3)
	_G.Tela.Move = Vector3.zero
	root.CFrame = away
	frames(3)
	task.wait(0.3)
	r.hidden = bar.Visible == false and docked == nil and attributes:GetAttribute("HandsBusy") == nil
	Run.Update(snapshot({ Wallet = 1e15, Treadmill = { Tier = 2, Level = 4, Bar = 10 } }))
	r.tagBack, r.alertBack = v.Shine.TreadmillTag.Enabled, alert.Enabled
	-- atravessar de lado não prende; cair em cima e voltar depois de pular, corre
	local before = #told
	_G.Tela.Move = sideways
	root.CFrame = onBelt
	frames(10)
	r.crosses = #told == before
	root.CFrame = away
	_G.Tela.Move = Vector3.zero
	frames(3)
	root.CFrame = onBelt * CFrame.new(0, 4, 0)
	frames(5)
	r.air = #told == before
	root.CFrame = onBelt
	frames(3)
	r.returns = told[#told] == true
	root.CFrame = away
	frames(3)

	-- 7) no fim: nível máximo e treino máximo, em inglês, com "Menos movimento" e "Gráficos leves"
	Locale.Set("en")
	attributes:SetAttribute("LessMotion", true) attributes:SetAttribute("LowGfx", true)
	root.CFrame = onBelt
	local top = Rules.TierPrice(2) and 2 or 1
	while Rules.TierPrice(top + 1) do top += 1 end
	local last = 0
	while Rules.Need(last) do last += 1 end
	mine:SetAttribute("Level", last) mine:SetAttribute("Tier", top)
	skin(#Config.Treadmill.Stages, { "Fogo", "Sobe" }, "EsteiraGuarda") -- a última, com o guardião
	Run.Update(snapshot({ Wallet = 1e12, Treadmill = { Tier = top, Level = last, Bar = 0 } }))
	frames(20)
	task.wait(0.3)
	r.topTip = bar.Goal.Text
	r.last, r.topTitle, r.topSpeed, r.topGoal = last, bar.Title.Text .. " " .. bar.Medal.Level.Text, bar.Speed.Text .. " " .. bar.After.Text, bar.Goal.Text
	r.topSign = face().Title.Text
	r.topButton = face().Buy.Visible
	look("barra_maximo", screen, 1280, 720)
	Run.Level({ level = last, speed = Rules.Speed(last), from = Rules.Speed(last - 1), stage = #Config.Treadmill.Stages, skin = mine:GetAttribute("Skin") })
	task.wait(0.4)
	r.topNew = screen.TreadmillUp:FindFirstChild("Text").Text

	-- 8) a base some (outra casa, o dono saiu): a placa e as luzes vão junto, sem erro
	attributes:SetAttribute("LowGfx", false) -- com "Gráficos leves" a do vizinho, longe, também apaga
	task.wait(0.3)
	mine:Destroy()
	frames(3)
	task.wait(0.5)
	r.gone = sign() == nil and face() == nil
	r.left = 0
	for _, c in fxFolder:GetChildren() do if c.Name == "TreadmillView" then r.left += 1 end end

	-- 9) o silêncio: em toda a conferência ninguém pediu um laço, e não sobrou som repetindo em lugar nenhum (fora os passos do Roblox, mudos)
	r.loops, r.loudest, r.looped = table.concat(loops, ","), loudest, 0
	for _, where in { Workspace, game:GetService("SoundService"), playerGui } do
		for _, d in where:GetDescendants() do
			if d:IsA("Sound") and d.Looped and d.Name ~= "Running" then r.looped += 1 end
		end
	end
	theirs:SetAttribute("Running", false)
	task.wait(0.8)
	r.theirsBack = math.abs(theirSteps.Volume - 0.65) < 1e-3
end)
if not ok then r.err = tostring(err) end
return HttpService:JSONEncode(out)
"""


def build():
    game = [(n, t) for n, t in game_check.modules(game_check.GAME) if n in ("Models", "Registry")]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, client_source(n)) for n in dict.fromkeys(("PanelBits", *MODULES))]),
        "local ICONS_WITHOUT_ID = { " + ", ".join(f'"{n}"' for n in screens_check.icons_without_id()) + " }",
        "local WEAPONS = {" + ", ".join(f'"{w}"' for w in screens_check.WEAPONS) + "}",
        museum_check.HEAD, screens_check.PRELUDE, BODY,
    ])


def check(result):
    lines, bad = [], 0
    get = result["r"].get

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    row(not get("err"), f"a esteira roda na tela sem erro {get('err') or ''}")
    row(get("quiet"), "fora dela: nada de barra, nem aviso ao servidor")
    row(get("auto") and get("bar"), "subiu sem segurar nada: já corre, o servidor é avisado e a barra aparece")
    row((get("sideways") or 0) > 60 and (get("turned") or 99) < 3 and get("holds"), f"o boneco vira sozinho para o painel (de {get('sideways') or 0:.0f} para {get('turned') or 0:.1f} graus)")
    row(get("pull"), "e a lona leva ele para o meio")
    row(get("tip") == "PULE PARA SAIR" and get("title") == "ESTEIRA VELHA" and get("level") == "4" and get("speed") == "88 km/h" and get("next") == "> 90",
        f"a barra diz como sair ({get('title')} | {get('level')} | {get('speed')} | {get('next')} | {get('tip')})")
    row(not get("crossed"), f"nada na barra em cima de outra coisa {get('crossed') or ''}")
    row(get("signs") == 1, f"uma placa só, a da própria base ({get('signs')})")
    row(get("poor") and get("rich"), "a placa só chama quando o dinheiro dá: verde e, com ele fora da esteira, com o !")
    row(get("sign") == "MELHORAR TREINO" and get("price") == get("wantPrice"), f"a placa diz o que faz e quanto custa ({get('sign')} | {get('gain')} | {get('price')})")
    row(get("bought") and get("after") == get("wantAfter"), f"comprar pela placa manda a mesma compra do painel, e o preço vira o da próxima ({get('after')}, esperado {get('wantAfter')})")
    row(get("told") and get("repeats"), "empurrando para o painel corre igual, e o servidor é avisado de novo a cada segundo")
    row(get("push"), "a lona anula o passo: ele corre parado")
    row(get("loose") in ([], {}) and get("tagOff") and get("tagTheirs") and get("tagBack") and get("alertBack"), f"correndo, nada escrito em volta dele: nem +N, nem o ! da placa, nem a etiqueta da própria esteira, que voltam quando ele sai (a do vizinho fica) ({get('loose')}, {get('tagOff')}, {get('tagTheirs')}, {get('tagBack')}, {get('alertBack')})")
    row(0.55 < (get("fill") or 0) < 0.65 and "/" in str(get("points")), f"a barra enche até onde o servidor diz ({get('fill')}, {get('points')})")
    row("NÍVEL 6" in str(get("goal")), f"correndo, a barra conta qual é a próxima esteira ({get('goal')})")
    row(get("views") == 2 and get("neighbour"), f"a do vizinho também ganha luzes e nome ({get('views')})")
    row(get("lamps") and get("lit") == get("wantLit"), f"as luzes acesas são as do nível ({get('lit')} de {get('lamps')}, esperado {get('wantLit')})")
    row(get("arrows") == 10 and get("rolls"), "as setas da lona rolam")
    row(get("tag") and get("tag") == get("wantTag"), f"a etiqueta diz quanto treina ({get('tag')}, esperado {get('wantTag')})")
    row(get("up") == "+2 km/h" and get("upGone"), f"o letreiro de nível aparece e some ({get('up')} | {get('upSpeed')})")
    row(get("new") == "ESTEIRA NEON!" and "Esteira nova" in str(get("newSub")) and get("renamed"), f"a esteira nova tem o letreiro dela; sem o guardião, com o nome de antes ({get('new')} | {get('newSub')})")
    row(get("named") == 30 and not get("misnamed"), f"nas trinta, a etiqueta, a barra, as setas e as luzes têm o nome e as cores do modelo que entrou ({get('named')}) {get('misnamed') or ''}")
    row("ESTEIRA DA VIATURA" in str(get("nextOld")) and "ARARA" in str(get("nextNew")), f"a barra promete a próxima com o nome do modelo que vem ({get('nextOld')} | {get('nextNew')})")
    row(get("sounds") == "LevelUp,Legendary", f"os sons pedidos ({get('sounds')})")
    row(get("loops") == "" and get("looped") == 0 and 0 < (get("loudest") or 9) <= 0.5,
        f"a esteira não faz barulho: nenhum som contínuo, nem o dela nem o do vizinho, e os toques são baixos ({get('loops') or 'nenhum laço'}, {get('looped')} repetindo, o mais alto {get('loudest')})")
    row(get("hushed") and get("stepsBack") and get("theirsBack"), f"os passos do Roblox ficam mudos em cima dela, os dele e os do vizinho, e voltam na descida ({get('hushed')}, {get('stepsBack')}, {get('theirsBack')})")
    row(get("spins") and get("bobs") and get("burns"), f"as peças se mexem: gira no eixo {get('spins')}, sobe {get('bobs')}, fogo {get('burns')}")
    row(get("asked") == "EsteiraNivel,EsteiraTroca" and (get("bursts") or 0) >= 6, f"subir de nível: primeiro o efeito do dono, se existir, e senão o nosso ({get('asked')}, {get('bursts')} punhados)")
    row((get("remade") or 0) >= 15 and not get("remadeBad"), f"nas esteiras refeitas e nas do guardião cada peça mexe parada, e mais correndo ({get('remade')} peças; a que menos muda, {get('least') or 0:.1f} vezes) {get('remadeBad') or ''}")
    row(0.02 < (get("shut") or 0) < 0.12 and 0.4 < (get("dim") or 0) < 0.7 and get("stare"),
        f"o guardião pisca (fechado {100 * (get('shut') or 0):.0f}% do tempo), a galhada respira (some até {get('dim') or 0:.2f}) e com menos movimento o olho fica aberto")
    row(get("ownIdle") and get("ownRuns"), "o efeito do dono entra no lugar do nosso, no meio da esteira, e só liga com alguém correndo")
    row(get("stops") and get("back") and get("fireOff"), "andando para o lado ou para trás a lona solta, o fogo apaga e o servidor é avisado")
    row(get("again") and get("hint") == "SOLTE O CONTROLE E CORRA!", f"soltou ainda em cima, corre de novo ({get('hint')})")
    row(get("hop"), f"pular sai da esteira, com um pulo para o lado ({get('hopSide')})")
    row(get("stays") and get("recalls"), "depois do pulo ela só pega de novo se empurrar para a frente")
    row(get("crosses") and get("air"), "quem atravessa de lado, ou passa por cima no ar, não é agarrado")
    row(get("returns"), "saiu e voltou: corre sozinho de novo")
    row(get("hidden"), "fora da esteira a barra some")
    row(get("last") == 80 and "AVENUE DRAGON" in str(get("topTitle")) and get("topGoal") == "TOP SPEED!", f"no nível máximo, em inglês ({get('topTitle')} | {get('topSpeed')} | {get('topGoal')})")
    row(get("topSign") == "TRAINING MAXED OUT" and get("topButton") is False, "no máximo a placa não vende mais nada")
    row(get("topNew") == "AVENUE DRAGON!", "com menos movimento o letreiro também aparece")
    row(get("gone") and get("left") == 1, f"sem a esteira, a placa e as luzes dela somem (sobra a do vizinho: {get('left')})")
    errors = [q["text"][:220] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[Treadmill", q["text"])]
    row(not errors, f"nenhum erro na Saída {errors[:3] if errors else ''}")
    return lines, bad


def main():
    script = build()
    if "--script" in sys.argv:
        print(script)
        return 0
    result = game_check.run_one("da esteira", script, "240s")  # são trinta esteiras, uma por uma
    if result is None:
        return 1
    lines, bad = check(result)
    if "--dump" in sys.argv:
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump({"shots": result.get("shots", {})}, f, ensure_ascii=False)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
