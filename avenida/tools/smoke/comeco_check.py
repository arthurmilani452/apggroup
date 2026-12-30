#!/usr/bin/env python3
"""
Confere o começo de quem é novo do começo ao fim (Config.Start) num servidor do Roblox de verdade, no mapa publicado: o Newcomer (servidor) e o
StartTrail (tela) de avenida/src ligados um no outro: um boneco R15 nasce na frente do caixa da Pastelaria e é levado pelo caminho até a base 4 (a mais longe),
a Config.Start.Speed. E o presente da primeira entrega (o Economy é um dublê: a conta do nível é a de verdade).

    python3 avenida/tools/smoke/comeco_check.py             # confere
    python3 avenida/tools/smoke/comeco_check.py --script    # só escreve o script

Dublês: o jogador (atributos e PlayerGui), o save e a carteira. O boneco não anda sozinho: a posição e a velocidade dele são postas a cada quadro.
A nota do Blender entra como quatro peças com os nomes e a caixa do modelo (models.json), pintadas pelo Models de verdade; sem ela, a nota de
peças. Não exercitado: como fica na tela, o som, um celular, e a rede entre a tela e o servidor.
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

MODULES = ("UISound", "Skin", "UIKit", "Toy", "Juice", "BodyAnim", "FX", "Wayfinder", "StartTrail")
MODELS = os.path.join(os.path.dirname(game_check.SRC), "art", "blender", "out", "models.json")


def nota():
    """A nota do Blender: o nome de cada peça e a caixa do modelo inteiro."""
    with open(MODELS, encoding="utf-8") as f:
        row = next(m for m in json.load(f) if m["name"] == "NotaChao")
    return "local NOTA: any = { Size = { %s }, Parts = { %s } }" % (", ".join(map(str, row["size"])), ", ".join(f'"{n}"' for n in row["parts"]))


def build_script():
    game = [(n, t) for n, t in game_check.modules(game_check.GAME) if n in ("Registry", "Models", "Newcomer", "Reset")]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, screens_check.client_source(n)) for n in MODULES]),
        nota(), museum_check.HEAD, BODY,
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
local playerGui = Instance.new("Folder")
playerGui.Name, playerGui.Parent = "FakePlayerGui", game:GetService("StarterGui")
local place = Instance.new("Folder")
place.Name, place.Parent = "ComecoStage", Workspace
local function rig()
	local m = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	m.HumanoidRootPart.Anchored = true
	m.Parent = place
	return m
end
local attributes = Instance.new("Folder")
local player = {
	Character = rig(), UserId = 1, Name = "Novo", Parent = true,
	GetAttribute = function(_, k) return attributes:GetAttribute(k) end,
	SetAttribute = function(_, k, v) attributes:SetAttribute(k, v) end,
	GetAttributeChangedSignal = function(_, k) return attributes:GetAttributeChangedSignal(k) end,
	WaitForChild = function() return playerGui end, FindFirstChild = function() return playerGui end, FindFirstChildOfClass = function() return playerGui end,
}
local beat = signal()
_G.Tela = {
	Players = { LocalPlayer = player, GetPlayers = function() return { player } end, PlayerAdded = signal(), PlayerRemoving = signal(), GetPlayerFromCharacter = function() return nil end },
	GuiService = { ReducedMotionEnabled = false, GetGuiInset = function() return Vector2.new(0, 58) end, IsTenFootInterface = function() return false end, GetPropertyChangedSignal = function() return signal() end },
	UserInputService = { TouchEnabled = true, KeyboardEnabled = false, MouseEnabled = false, GamepadEnabled = false, PreferredInput = Enum.PreferredInput.Touch, InputBegan = signal(), InputEnded = signal(), InputChanged = signal(),
		GetLastInputType = function() return Enum.UserInputType.Touch end, GetPropertyChangedSignal = function() return signal() end },
	RunService = { Heartbeat = beat, RenderStepped = signal(), PreRender = signal(), PreSimulation = signal(), IsClient = function() return true end, BindToRenderStep = function() end, UnbindFromRenderStep = function() end },
	ContextActionService = { BindAction = function() end, UnbindAction = function() end, BindActionAtPriority = function() end },
	ProximityPromptService = { PromptTriggered = signal(), PromptButtonHoldBegan = signal(), PromptButtonHoldEnded = signal() },
}
local oldCamera = Workspace.CurrentCamera
local camera = Instance.new("Camera")
camera.Parent = place
Workspace.CurrentCamera = camera

local pump
local ok, err = xpcall(function()
	local Client = makeFolder(ReplicatedStorage, "ClientCheck", CLIENT_SOURCES)
	local Config, Rules, RouteRules = require(Shared.Config), require(Shared.StartRules), require(Shared.RouteRules)
	local S, L = Config.Start, Config.Start.Look
	local UIKit, FX = require(Client.UIKit), require(Client.FX)
	UIKit.viewport = function() return Vector2.new(1280, 720) end
	local heard, puffs = {}, 0
	local realSound, realPuff = FX.Sound, FX.Puff
	FX.Sound = function(name, pos, volume, speed) table.insert(heard, { name, speed or 1 }) return realSound(name, pos, volume, speed) end
	FX.Puff = function(...) puffs += 1 return realPuff(...) end
	local Trail = require(Client.StartTrail)

	-- o servidor de verdade (Game/Newcomer), com o save e a carteira de mentira, e o terreno do mapa publicado
	local plot = Workspace.Plots.Plot4
	local data = { Tutorial = 1, Farm = 1, Stats = { Delivered = 0 }, Trail = 0 }
	local wallet, told = 0, {}
	local Registry = require(GameFolder.Registry)
	Registry.Data = { Get = function() return { Data = data } end }
	local atHome = true
	Registry.Plots = { Of = function() return plot end, IsInside = function() return atHome end }
	local granted = {}
	Registry.Economy = {
		AddWallet = function(_, v) wallet += v end, RefreshSpeed = function() end,
		Grant = function(_, wait) table.insert(granted, wait) return require(Shared.PurchaseRules).Grant(data) end,
	}
	Registry.Remotes = { NotifyPlayer = function(_, key) table.insert(told, key) end }
	local Newcomer = require(GameFolder.Newcomer)
	attributes:SetAttribute("Plot", 4)

	local spawn = plot.Anchors.Spawn.WorldPosition
	local shop = Workspace.Shops[Config.Tutorial.TargetShop]
	-- 0) ele nasce na loja: em pé no piso, livre, de frente para o caixa e já ao alcance do botão; o segundo boneco da visita nasce em casa
	do
		local body = player.Character.HumanoidRootPart
		local first = Newcomer.Birth(player)
		local register, me = shop:FindFirstChild("Register", true), body.CFrame
		local params = RaycastParams.new()
		params.FilterType, params.FilterDescendantsInstances, params.RespectCanCollide = Enum.RaycastFilterType.Exclude, { place }, true
		local floor = Workspace:Raycast(me.Position, Vector3.new(0, -8, 0), params)
		local around = OverlapParams.new()
		around.FilterType, around.FilterDescendantsInstances, around.RespectCanCollide = Enum.RaycastFilterType.Exclude, { place }, true
		local back = Workspace:Raycast(me.Position + Vector3.new(0, 2, 0), -me.LookVector * 40, params)
		r.birth = {
			first, Newcomer.Birth(player), (register.Position - me.Position).Magnitude, me.LookVector:Dot(((register.Position - me.Position) * Vector3.new(1, 0, 1)).Unit),
			floor and me.Position.Y - floor.Position.Y or -1, #Workspace:GetPartBoundsInBox(me * CFrame.new(0, 0.2, 0), Vector3.new(4, 5, 3), around), back and back.Distance or 40,
			Newcomer.FacesStreet(player),
		}
		r.reach = require(Shared.ShopBook).PromptDistance(Config.Tutorial.TargetShop)
		-- o Roblox leva todo corpo novo para o ponto da praça logo depois do CharacterAdded: a vigia do Reset, de verdade, o devolve à loja; e o segundo corpo, à base
		local plaza = Workspace:FindFirstChild("Spawn", true)
		local Reset = require(GameFolder.Reset)
		local homes = 0
		local before = { Remotes = Registry.Remotes, Plots = Registry.Plots, Newcomer = Registry.Newcomer }
		Registry.Newcomer = Newcomer
		Registry.Remotes = setmetatable({ Reset = { OnServerEvent = { Connect = function() end } } }, { __index = before.Remotes })
		Registry.Plots = setmetatable({ Of = function() return plot end, IsInside = function() return false end, TeleportHome = function() homes += 1 player.Character:PivotTo(CFrame.new(spawn)) return true end }, { __index = before.Plots or {} })
		local born = { X = me.Position.X, Z = me.Position.Z }
		local function away() local p = player.Character.HumanoidRootPart.Position return math.sqrt((p.X - born.X) ^ 2 + (p.Z - born.Z) ^ 2) end
		Reset.Init()
		local function swept()
			task.delay(0.05, function() player.Character:PivotTo(plaza.CFrame * CFrame.new(3, 3, 2)) end)
			Reset.Born(player, player.Character)
			return away()
		end
		r.plaza = { (plaza.Position - me.Position).Magnitude, swept(), homes }
		local again = Newcomer.Again
		Newcomer.Again = function() return false end -- como era
		table.insert(r.plaza, swept())
		table.insert(r.plaza, homes)
		Newcomer.Again = again
		Registry.Remotes, Registry.Plots, Registry.Newcomer = before.Remotes, before.Plots, before.Newcomer
		player.Character:PivotTo(me)
	end
	data.Tutorial = 3 -- roubou o caixa: hora de voltar para casa
	local from, home = (Rules.Born()), { X = spawn.X, Z = spawn.Z }
	local path = RouteRules.Path(from, home, RouteRules.AllDoors())
	local long = RouteRules.Length(path)
	local points = Rules.Trail(from, home)
	local function root() return player.Character.HumanoidRootPart end
	local function put(d, speed)
		local x, z, ux, uz = RouteRules.At(path, math.clamp(d, 0, long - 0.01))
		local dir = Vector3.new(ux, 0, uz)
		local at = Vector3.new(x, spawn.Y, z)
		root().CFrame = CFrame.lookAt(at, at + dir)
		root().AssemblyLinearVelocity = dir * (speed or 0)
	end
	put(0)

	-- o quadro: o servidor confere a cada Check, o boneco anda, a câmera vai atrás dele e a tela desenha
	local server, since, walk, gone = true, 0, false, 0
	local cost, frames, worst = 0, 0, 0
	pump = RealRun.Heartbeat:Connect(function(dt)
		since += dt
		if server and since >= S.Check then
			since = 0
			Newcomer.Step(player)
		end
		if walk then
			gone += S.Speed * dt
			put(gone, S.Speed)
			walk = gone < long - 6 -- ele para um pouco antes do meio do quintal
			if not walk then root().AssemblyLinearVelocity = Vector3.zero end
		end
		camera.CFrame = root().CFrame * CFrame.new(0, 5, 12)
		local t0 = os.clock()
		beat:Fire(dt)
		local spent = os.clock() - t0
		cost += spent frames += 1 worst = math.max(worst, spent)
	end)
	local function until_(limit, fn) local t0 = os.clock() while not fn() do if os.clock() - t0 > limit then return false end task.wait() end return true end
	local function trail() return Workspace:FindFirstChild("AvenidaStartTrail") end
	local function count()
		local n, glow, lit = 0, 0, 0
		for _, c in if trail() then trail():GetChildren() else {} do
			if c:IsA("Model") then n += 1 elseif c.Name == "Glow" then glow += 1 if c.Transparency < 0.99 then lit += 1 end end
		end
		return n, glow, lit
	end
	local function noteAt(i) -- a nota que está no lugar da i
		local best, far = nil, 1
		for _, c in trail():GetChildren() do
			local p = c:IsA("Model") and c:FindFirstChildWhichIsA("BasePart")
			local d = p and (Vector3.new(p.Position.X, 0, p.Position.Z) - Vector3.new(points[i].X, 0, points[i].Z)).Magnitude
			if d and d < far then best, far = c, d end
		end
		return best
	end
	local function longest(model) local m = 0 for _, p in model:GetChildren() do m = math.max(m, p.Size.X, p.Size.Y, p.Size.Z) end return m end
	local function streaks()
		local n, on = 0, 0
		for _, t in root():GetChildren() do if t:IsA("Trail") and t.Name == "TurboStreak" then n += 1 if t.Enabled then on += 1 end end end
		return n, on
	end
	local function ground(x, z)
		local params = RaycastParams.new()
		params.FilterType, params.FilterDescendantsInstances, params.RespectCanCollide = Enum.RaycastFilterType.Exclude, { place }, true
		local hit = Workspace:Raycast(Vector3.new(x, spawn.Y + L.Above, z), Vector3.new(0, -L.Above - 12, 0), params)
		return if hit then hit.Position.Y else nil
	end
	local function sum() local gui = playerGui:FindFirstChild("AvenidaStartSum") return gui, gui and gui:FindFirstChild("Text") end
	local function ready() return until_(4, function() return count() == S.Notes end) and task.wait(L.Pop + 0.15) ~= nil end

	-- 1) com a tela de título não há nada; ele aparece e elas acendem em onda
	local title = Instance.new("ScreenGui")
	title.Name, title.Parent = "AvenidaTitle", playerGui
	local idle = beat:Count()
	Trail.Start()
	task.wait(0.4)
	r.long, r.speed = long, S.Speed
	r.early = trail() == nil and Trail.Guiding() == false and select(1, streaks()) == 0
	r.attrs = { attributes:GetAttribute("Trail"), attributes:GetAttribute("Turbo") == true }
	attributes:SetAttribute("Landed", true)
	r.lights = until_(1, function() return trail() ~= nil end)
	task.wait(0.35)
	r.wave = (count())
	ready()
	r.all = { count() }
	r.guiding = Trail.Guiding()
	r.still = { streaks() }
	-- cada uma no lugar da conta, na altura certa e do tamanho certo
	r.place, r.high, r.size = 0, 0, { 99, 0 }
	for i, p in points do
		local note, floor = noteAt(i), ground(p.X, p.Z)
		if note and floor then
			r.place += 1
			local y = note:FindFirstChildWhichIsA("BasePart").Position.Y - floor
			if math.abs(y - L.Lift) <= L.Bob + 0.02 then r.high += 1 end
			local big = longest(note)
			r.size = { math.min(r.size[1], big), math.max(r.size[2], big) }
		end
	end
	r.pieces = #noteAt(1):GetChildren()
	local near = noteAt(1):FindFirstChildWhichIsA("BasePart")
	local was = near.CFrame
	task.wait(0.2)
	r.spins = math.deg(select(2, (was.Rotation:Inverse() * near.CFrame.Rotation):ToAxisAngle()))
	r.first = (Vector3.new(points[1].X - from.X, 0, points[1].Z - from.Z)).Magnitude

	-- 2) corre até em casa: pega as vinte, uma vez cada
	cost, frames, worst = 0, 0, 0
	local texts, mid = {}, nil
	local t0 = os.clock()
	walk = true
	while walk do
		task.wait()
		local gui, label = sum()
		if label and gui.Enabled and label.Text ~= texts[#texts] then table.insert(texts, label.Text) end
		if not mid and gone > long / 2 then
			local n, on = streaks()
			local ends = {}
			for _, a in root():GetChildren() do if a:IsA("Attachment") and a.Name == "TurboStreak" then table.insert(ends, a) end end
			local feet = root().Position.Y - root().Size.Y / 2 - player.Character.Humanoid.HipHeight
			local low, high = 99, -99
			for _, a in ends do low, high = math.min(low, a.WorldPosition.Y - feet), math.max(high, a.WorldPosition.Y - feet) end
			mid = { n = n, on = on, ends = #ends, low = low, high = high, guiding = Trail.Guiding(), adorned = gui and gui.Adornee == root(), up = gui and gui.StudsOffsetWorldSpace.Y }
		end
	end
	r.time = os.clock() - t0
	task.wait(L.Fly + S.Check + 0.15)
	local gui, label = sum()
	if label and gui.Enabled and label.Text ~= texts[#texts] then table.insert(texts, label.Text) end
	r.mid, r.texts, r.wallet, r.full = mid, texts, wallet, data.Trail == Rules.Full()
	r.left = { count() }
	r.sounds, r.puffs, r.rising = #heard, puffs, true
	for i, h in heard do if h[1] ~= "Grab_Comum" or (i > 1 and h[2] < heard[i - 1][2]) then r.rising = false end end
	r.tones = { heard[1] and heard[1][2], heard[#heard] and heard[#heard][2] }
	r.cost = { cost / math.max(frames, 1) * 1000, worst * 1000, frames }
	r.after = Trail.Guiding()
	task.wait(S.Sum.Hold + S.Sum.Fade + 0.2)
	r.sumGone = sum().Enabled == false

	-- 3) fora da volta para casa (aqui, o passo 2) o servidor recolhe as notas; e quem ainda tinha notas vê as que sobraram encolherem
	data.Tutorial = 2
	r.cleaned = until_(1.5, function() return trail() == nil end)
	local function again() -- só no teste: de volta à loja com as vinte no chão
		data.Tutorial, data.Trail, gone = 3, 0, 0
		put(0)
		until_(1, function() return trail() ~= nil end)
		return ready()
	end
	r.again = again()
	data.Tutorial = 2
	until_(0.6, function() return attributes:GetAttribute("Trail") == nil end)
	task.wait(L.Pop / 2)
	local shrinking = trail() and noteAt(1)
	r.shrinks = shrinking and longest(shrinking) or -1
	r.gone = until_(1, function() return trail() == nil end)

	-- 4) o servidor não confirmou: a nota volta; caído ou levado de um lugar a outro, nada é varrido
	again()
	server = false
	local before, w = #heard, wallet
	local function stand(i, off) local p = points[i] root().CFrame = CFrame.new(p.X + (off or 0), spawn.Y, p.Z) end
	stand(9)
	r.takes = until_(0.5, function() return #heard == before + 1 end)
	until_(1, function() return noteAt(9) == nil end)
	r.flown = noteAt(9) == nil
	put(0)
	task.wait(S.Wait + L.Pop + 0.4)
	r.back = noteAt(9) ~= nil and (count()) == S.Notes
	r.jumped = #heard - before -- só a 9
	player.Character:SetAttribute("Knocked", true)
	stand(4)
	server = true
	task.wait(0.5)
	r.knocked = { #heard - before, wallet - w }
	put(0)
	task.wait(0.3)
	player.Character:SetAttribute("Knocked", nil)

	-- 5) os riscos: parado apagam, com skate ou escondido também, e um boneco novo ganha os dele
	local function fast(on) root().AssemblyLinearVelocity = if on then Vector3.new(S.Speed, 0, 0) else Vector3.zero task.wait(0.1) return select(2, streaks()) end
	r.streak = { fast(true), fast(false) }
	player.Character:SetAttribute("Skate", true)
	table.insert(r.streak, fast(true))
	player.Character:SetAttribute("Skate", nil)
	player.Character:SetAttribute("Hidden", true)
	table.insert(r.streak, fast(true))
	player.Character:SetAttribute("Hidden", nil)
	local old = player.Character
	local fresh = rig()
	fresh:PivotTo(old:GetPivot())
	player.Character = fresh
	task.wait(0.15)
	local leftovers = 0
	for _, c in old.HumanoidRootPart:GetChildren() do if c.Name == "TurboStreak" then leftovers += 1 end end
	r.reborn = { (streaks()), leftovers }
	old:Destroy()

	-- 6) gráficos leves e menos movimento: sem brilho nem riscos, as notas paradas, de frente para quem vem
	data.Tutorial = 2
	until_(1.5, function() return trail() == nil end)
	attributes:SetAttribute("LowGfx", true)
	attributes:SetAttribute("LessMotion", true)
	r.lowReady = again()
	r.low = { count() }
	r.lowStreaks = (streaks())
	near = noteAt(2):FindFirstChildWhichIsA("BasePart")
	was = near.CFrame
	task.wait(0.25)
	local come = Vector3.new(points[1].X - points[3].X, 0, points[1].Z - points[3].Z).Unit
	r.faces = { (near.Position - was.Position).Magnitude, near.CFrame.LookVector:Dot(come), near.CFrame.LookVector.Y }
	local quiet = puffs
	stand(12) -- longe da loja: a volta conta como pulo de lugar e não varre as de lá
	task.wait(0.4)
	r.lowPuffs = puffs - quiet
	attributes:SetAttribute("LowGfx", nil)
	attributes:SetAttribute("LessMotion", nil)

	-- 7) quando a nota do Blender tiver ID: o servidor a carrega e pinta, e é ela que aparece
	data.Tutorial = 2
	until_(1.5, function() return trail() == nil end)
	local models = Instance.new("Folder")
	models.Name = "Models3D"
	local made = Instance.new("Model")
	made.Name = "NotaChao"
	for i, name in NOTA.Parts do
		local p = Instance.new("Part")
		p.Name, p.Anchored = name, true
		p.Size = Vector3.new(NOTA.Size[1], NOTA.Size[2], NOTA.Size[3]) * (if name:sub(1, 4) == "Nota" then 1 else 0.5)
		p.Parent = made
	end
	made.Parent = models
	require(GameFolder.Models).Prepare(made)
	models.Parent = ReplicatedStorage
	r.blenderReady = again()
	local note = noteAt(1)
	r.blender = {}
	for _, p in note:GetChildren() do table.insert(r.blender, { p.Name, p.Color:ToHex(), p.Material.Name, p.Size.X, p.CanCollide or p.CanQuery or p.CanTouch, p.Anchored }) end
	r.same = made:FindFirstChildWhichIsA("BasePart").Size.X -- o modelo guardado não muda
	models:Destroy()

	-- 8) a primeira entrega: o turbo e os riscos acabam na hora, e o laço da tela para sozinho
	r.gift = { Newcomer.Gift(player) or -1, data.Farm, Newcomer.Gift(player) or -1, #granted, granted[1] or -1 }
	data.Stats.Delivered, data.Tutorial = 1, 4
	r.turboOff = until_(0.6, function() return attributes:GetAttribute("Turbo") == nil end)
	task.wait(0.1)
	r.noStreaks = (streaks())
	attributes:SetAttribute("Loaded", true)
	attributes:SetAttribute("Tutorial", 4)
	r.stops = until_(5, function() return beat:Count() == idle end)
	r.clean = { trail() == nil, playerGui:FindFirstChild("AvenidaStartSum") == nil }
	-- o aviso: não por cima da compra da máquina (passo 4), nem em casa; só quando ele sai para a rua
	task.wait(S.EndDelay + 0.5)
	r.machine = #told
	data.Tutorial = 5
	task.wait(0.5)
	r.indoors = #told
	atHome = false
	r.told = until_(2, function() return told[1] ~= nil end) and told[1] or ""
	task.wait(0.5)
	r.tolds = #told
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

    row(not get("err"), f"o começo roda inteiro sem erro {get('err') or ''}")
    birth = get("birth") or [False, True, 99, 0, 0, 9, 0, False]
    back = get("plaza") or [0, 999, 9, 0, 0]
    row(back[0] > 100 and back[1] < 1 and back[2] == 0, f"o Roblox o leva para a praça, a {back[0]:.0f} studs: em um instante ele está de novo na frente do caixa ({back[1]:.1f} studs)")
    row(back[3] > 100 and back[4] == 1, f"(a prova vê o defeito de antes: sem o conserto ele acabava em casa, a {back[3]:.0f} studs da loja)")
    row(birth[0] is True and birth[1] is False and birth[7] is True, f"o primeiro boneco da visita nasce na loja; o segundo vai para casa ({birth[0]}, {birth[1]})")
    row(birth[2] + 0.3 < (get("reach") or 0) and birth[3] > 0.99, f"de frente para o caixa e já ao alcance do botão ({birth[2]:.1f} de {get('reach')} studs)")
    row(2.5 < birth[4] < 3.6 and birth[5] == 0 and birth[6] > 13, f"em pé no piso, sem encostar em nada e com espaço para a câmera ({birth[4]:.2f} do chão, {birth[5]} peças, {birth[6]:.0f} livres atrás)")
    row(get("gift") == [2, 2, -1, 1, 1], f"a primeira entrega dá um nível da base, uma vez só ({get('gift')})")
    row(get("early") and get("attrs") == [0, True], f"com a tela de título não há nota nem risco, e o servidor já ligou o turbo ({get('attrs')})")
    row(get("lights") and 0 < (get("wave") or 0) < 20, f"ele aparece e as notas acendem em onda ({get('wave')} depois de 0,35 s)")
    row(get("all") == [20, 20, 20], f"vinte notas, cada uma com a luz dela no chão ({get('all')})")
    row(get("place") == 20 and get("high") == 20, f"todas no lugar da conta e na altura certa ({get('place')}, {get('high')})")
    size = get("size") or [0, 0]
    row(abs(size[0] - 4.455) < 0.02 and abs(size[1] - 4.455) < 0.02 and get("pieces") == 4, f"sem o modelo enviado, a nota de peças, do tamanho certo ({size[0]:.2f} a {size[1]:.2f} studs, {get('pieces')} peças)")
    row(10 < (get("spins") or 0) < 45, f"elas giram ({get('spins')} graus em 0,2 s)")
    row(get("guiding") is True and get("still", [0, 1])[1] == 0, f"elas guiam no lugar das setas, e parado não há risco ({get('guiding')}, {get('still')})")
    row(abs((get("time") or 0) - ((get("long") or 0) - 6) / (get("speed") or 1)) < 0.6, f"do caixa até a base 4 em {get('time')} s correndo ({get('long')} studs)")
    texts = get("texts") or []
    row(get("wallet") == 40 and get("full") is True, f"o servidor pagou cada nota uma vez: ${get('wallet')}")
    row(texts and texts[-1] == "+$40" and texts == sorted(texts, key=lambda t: int(t[2:])), f"o número em cima da cabeça soma até o fim ({', '.join(texts)})")
    mid = get("mid") or {}
    row(mid.get("adorned") is True and mid.get("guiding") is True, "no meio do caminho o número segue o boneco e as notas ainda guiam")
    row(mid.get("n") == 2 and mid.get("on") == 2 and mid.get("ends") == 4 and 0.2 < mid.get("low", 0) and mid.get("high", 9) < 0.8, f"um risco em cada pé, rente ao chão ({mid.get('low')} a {mid.get('high')} studs)")
    row(get("sounds") == 20 and get("rising") is True and get("puffs") == 20, f"vinte sons, cada vez mais agudos ({get('tones')}), e vinte estrelinhas")
    row(get("left") == [0, 20, 0] and get("after") is False and get("sumGone") is True, f"no fim não sobra nota nem luz, e o número some ({get('left')})")
    cost = get("cost") or [99, 99, 0]
    row(cost[0] < 1, f"o que custa: {cost[0]:.2f} ms por quadro correndo (o pior quadro, {cost[1]:.1f} ms, em {cost[2]})")
    row(get("cleaned") is True and get("again") is True, "fora da volta para casa a pasta das notas some")
    row(0 < (get("shrinks") or -1) < 4 and get("gone") is True, f"as que sobraram encolhem antes de sumir ({get('shrinks')})")
    row(get("takes") and get("flown") and get("back") and get("jumped") == 1, f"nota que o servidor não confirmou volta para o chão; pulo de lugar não varre o caminho ({get('jumped')})")
    row(get("knocked") == [1, 0], f"caído ele não pega nem recebe ({get('knocked')})")
    row(get("streak") == [2, 0, 0, 0], f"os riscos: correndo, parado, de skate, escondido ({get('streak')})")
    row(get("reborn") == [2, 0], f"boneco novo ganha os riscos dele e no antigo não sobra nada ({get('reborn')})")
    faces = get("faces") or [9, 0, 0]
    row(get("lowReady") and get("low") == [20, 0, 0] and get("lowStreaks") == 0 and get("lowPuffs") == 0, f"gráficos leves: só as notas ({get('low')}, {get('lowStreaks')} riscos, {get('lowPuffs')} estrelinhas)")
    row(faces[0] < 0.001 and faces[1] > 0.85 and faces[2] > 0.1, f"menos movimento: paradas, de frente para quem vem e um pouco para cima ({faces})")
    parts = {p[0]: p[1:] for p in get("blender") or []}
    want = {n: [n.split("_")[1].lower(), "Neon" if n.endswith("_Neon") else "SmoothPlastic"] for n in ("Cifrao_96540E", "Moeda_FFC82C_Neon", "Moldura_CEF8BE_Neon", "Nota_4AC860")}
    row(get("blenderReady") and {n: [p[0].lower(), p[1]] for n, p in parts.items()} == want, f"com o modelo enviado, a nota do Blender, pintada pelo nome ({', '.join(sorted(parts))})")
    row(parts and abs(parts.get("Nota_4AC860", [0, 0, 0])[2] - 4.455) < 0.02 and all(p[3] is False and p[4] is True for p in parts.values()) and abs((get("same") or 0) - 1.65) < 0.01,
        "ela no mesmo tamanho da de peças, sem atrapalhar quem passa, e o modelo guardado não muda")
    row(get("turboOff") and get("noStreaks") == 0, "na primeira entrega o turbo e os riscos acabam na hora")
    row(get("stops") and get("clean") == [True, True], f"depois disso o laço da tela para e não sobra nada ({get('clean')})")
    row(get("machine") == 0 and get("indoors") == 0, f"o aviso do fim do turbo não vem por cima da compra da máquina nem dentro de casa ({get('machine')}, {get('indoors')})")
    row(get("told") == "START_TURBO_END" and get("tolds") == 1, f"ele vem uma vez, quando a pessoa sai para a rua ({get('told')})")
    noise = [m["text"][:220] for m in result.get("logs", []) if m["kind"] == "MessageError" or re.search(r"StartTrail|Newcomer|ClientCheck|\[FX\]", m["text"])]
    row(not noise, f"nenhum erro nem aviso dos nossos módulos {noise[:4] if noise else ''}")
    return lines, bad


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    result = game_check.run_one("do começo", script, "120s")
    if result is None:
        return 1
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
