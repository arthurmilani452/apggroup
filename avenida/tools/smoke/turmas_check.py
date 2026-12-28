#!/usr/bin/env python3
"""
Confere os POLICIAIS E OS SEGURANÇAS FEITOS NO BLENDER (CraftedBody, GuardBody, Guards, Police, GuardLife, StaffDoor) num servidor do Roblox de verdade (Open Cloud,
Luau Execution): o corpo que o servidor monta, a vida dele na tela e o reforço que sai da porta das câmeras e entra de volta.

    python3 avenida/tools/smoke/turmas_check.py                   # as três partes ao mesmo tempo
    python3 avenida/tools/smoke/turmas_check.py --parte=lojas     # só uma: lojas (os seguranças e o reforço), policia, ou reserva (eles não andam: o corpo de antes volta)
    python3 avenida/tools/smoke/turmas_check.py --parte=lojas --script   # só escreve o script
    python3 avenida/tools/smoke/turmas_check.py --parte=policia --tropa   # a tropa nova (Config.TroopLook, as patentes) e a onça (Config.BeastLook) no lugar dos policiais de antes
    python3 avenida/tools/smoke/turmas_check.py --com=police_moves_check   # roda outra conferência (police_check, police_moves_check ou guardas_check) com os bonecos novos no
                                                                           # lugar dos de antes

Os sistemas são os do jogo, no mapa publicado, com a porta do gerador de agora. Os jogadores são tabelas (nenhum DataStore é tocado) e a tela de uma pessoa anda junto, com
os módulos de verdade. Os modelos que ainda não têm número entram como dublês: uma caixa no lugar de cada peça. A FÍSICA NÃO RODA na Luau Execution: quem leva cada um até
onde o Humanoid dele quer ir é o motor do passo.py (na velocidade que o servidor pediu, e para nas paredes), menos na parte reserva, em que ninguém sai do lugar de propósito.
Não exercitado aqui: andar com a física de verdade (é para isso que serve a reserva), como fica na tela e o som.
"""
import importlib
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import cenas_check  # noqa: E402
import game_check  # noqa: E402
import passo  # noqa: E402
import police_check  # noqa: E402
import screens_check  # noqa: E402

WANTED = ("Analytics", "Economy", "Carry", "ShopStock", "Loot", "Shops", "ShopDoors", "Combat", "Guards", "Chase", "Police")
CREWS = ("Policiais.py", "SegurancasLoja.py", "SegurancasElite.py", "SegurancasCasa.py")
TROOP = ("Policia2.py", "Onca.py")  # com --tropa (ou --com=... --tropa): entram também os dublês da tropa nova e da onça
BEAST = "Onca"
MODELS = os.path.join(game_check.AVENIDA, "art", "blender", "out", "models.json")
CLIENT_FAKES = ("Critters", "HomeInside", "HomeScene", "ZoneLight")
SCREEN = ("PanelKit", "Skin", "Cutscenes", "GuardLife", "StaffDoor", "PoliceFX", "WeaponFX")
CLEAN = 'Workspace:FindFirstChild("Drops") }'
CONFIG = "local P = Config.Police\n"
LOADED = "local Config = require(Shared.Config)\n"


def swap(text, old, new, where):
    if text.count(old) != 1:
        raise SystemExit(f"{where}: {text.count(old)} vezes {old!r} (atualize o turmas_check.py)")
    return text.replace(old, new)


def stand_ins():
    """O corpo de todo mundo, o que é só de cada um e a porta: o nome e o meio de cada peça (models.json)."""
    with open(MODELS, encoding="utf-8") as f:
        crews = (*CREWS, *TROOP) if "--tropa" in sys.argv else CREWS
        rows = [m for m in json.load(f) if m["script"] in crews or m["name"] in ("PedCorpo", "PortaReforco")]
    return "{\n" + "".join("\t%s = { %s },\n" % (m["name"], ", ".join('{ "%s", %g, %g, %g }' % (part, *at) for part, at in sorted(m["part_centers"].items())))
                           for m in rows) + "}"


def door():
    """A porta da sala das câmeras (a âncora com as peças em blocos), montada agora pelo gerador."""
    sys.path.insert(0, os.path.join(game_check.AVENIDA, "builder"))
    import common
    import shops

    state = common.RNG.getstate()
    try:
        common.reseed(300 + list(common.SHOPS).index("Eletronicos"))
        return game_check.lua_inst(shops.build_shop("Eletronicos").find("PortaReforco"))
    finally:
        common.RNG.setstate(state)


def client_sources():
    names, pending = [], [*SCREEN, *CLIENT_FAKES]
    while pending:
        name = pending.pop(0)
        if name not in names and os.path.exists(os.path.join(screens_check.CLIENT, name + ".luau")):
            names.append(name)
            if name not in CLIENT_FAKES:
                pending += re.findall(r'require\(script\.Parent:WaitForChild\("(\w+)"\)\)', screens_check.client_source(name))
    return [(n, (cenas_check if n in CLIENT_FAKES else screens_check).client_source(n)) for n in names]


def world():
    text = cenas_check.WORLD
    for old, new in (('{ "Map", "Plots", "Guards", "Pedestrians" }', "{}"), ("local Scenes = require(Client.Scenes)\n", ""), ("require(GameFolder.Models).Init()\n", ""),
                     ("for name in table.clone(Config.Models) do Config.Models[name] = nil end\n", "")):
        text = screens_check.swap(text, old, new, "WORLD")
    return text


def game_sources():
    police_check.WANTED = WANTED
    texts = dict(game_check.modules(game_check.GAME))
    sources = dict(police_check.game_sources())
    sources["Swaps"] = texts["Swaps"]
    guards = sources["Guards"]
    if guards.count("Players:GetPlayers()") < 4:
        raise SystemExit("o Guards.luau não pergunta mais quem está no jogo do mesmo jeito (atualize o turmas_check.py)")
    sources["Guards"] = guards.replace("Players:GetPlayers()", "_G.People()")
    return sorted(sources.items())


def server_script(part):
    sources = game_sources()
    names = ", ".join(json.dumps(s) for s in police_check.systems())
    head = police_check.BODY[:police_check.BODY.index("-- 1) os policiais nascem em threads")]
    head = swap(head, CLEAN, CLEAN[:-2] + ', Workspace:FindFirstChild("Guards") }', "a limpeza do police_check")
    head = swap(head, CONFIG, CONFIG + TWEAK + f"\nlocal PART = {json.dumps(part)}\nif PART == \"reserva\" then Config.GuardLook.Trial.For = 2 end\n", "o Config do police_check")
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(sources),
        f"local SYSTEMS = {{ {names} }}",
        "local CLIENT_SOURCES = " + game_check.lua_list(client_sources()),
        PREP.replace("--STAND-INS--", stand_ins()), "local DOOR = " + door(), DOOR_IN, head, passo.LUA, COMMON.replace("--WORLD--", world()), PARTS[part], END,
    ])


# antes de os sistemas ligarem: os dublês no lugar em que o servidor procura os modelos (sozinho: serve para outras conferências também)
PREP = r"""
do
	local ServerStorage = game:GetService("ServerStorage")
	local shelf = ServerStorage:FindFirstChild("Models3D") or Instance.new("Folder")
	shelf.Name, shelf.Parent = "Models3D", ServerStorage
	for name, list in --STAND-INS-- do
		local old = shelf:FindFirstChild(name)
		if old then old:Destroy() end
		local m = Instance.new("Model")
		m.Name = name
		table.insert(list, { "Pivot", 0, 0, 0 })
		for _, row in list do
			local p = Instance.new("Part")
			p.Name, p.Size, p.CFrame, p.Anchored = row[1], Vector3.new(0.3, 0.3, 0.3), CFrame.new(20 + row[2], 900 + row[3], -30 + row[4]), true
			p.CanCollide, p.CanQuery, p.CanTouch, p.Parent = false, false, false, m
		end
		m.Parent = shelf
	end
end
"""

# a loja publicada ainda não tem a porta: entra a do gerador
DOOR_IN = r"""
do
	local function enumItem(current, value)
		for _, item in current.EnumType:GetEnumItems() do if item.Value == value then return item end end
		return current
	end
	local function buildNode(node, parent)
		local inst = Instance.new(node.class)
		inst.Name = node.name
		for key, value in node.props do inst[key] = if type(value) == "table" and value.token then enumItem(inst[key], value.token) else value end
		for key, value in node.attributes do inst:SetAttribute(key, value) end
		for _, child in node.children do buildNode(child, inst) end
		inst.Parent = parent
		return inst
	end
	local shop = workspace:WaitForChild("Shops"):WaitForChild("Eletronicos")
	local old = shop:FindFirstChild("PortaReforco")
	if old then old:Destroy() end
	buildNode(DOOR, shop)
end
"""

# só neste teste: caem por menos tempo e passeiam mais
TWEAK = r"""
local people = {}
_G.People = function() return people end
Config.GuardAI.DownTime, P.DownTime = 6, 6
Config.GuardAI.PatrolPause = { 0.2, 0.8 }
"""

COMMON = r"""
local ServerStorage = game:GetService("ServerStorage")
local RunService = game:GetService("RunService")
local AI, Crew = Config.GuardAI, require(Shared.Crew)
local BodyClips = require(Shared.BodyClips)
local Guards, Shops = Registry.Guards, Registry.Shops
local screen = nil
local told = {}
local noop = { Connect = function() return { Disconnect = function() end } end }
local function quiet() end
local rec = { FireClient = quiet, FireAllClients = quiet }
Registry.Remotes = {
	Event = { FireClient = quiet, FireAllClients = function(_, kind, data) if screen and kind == "PoliceMove" then screen.Police.On(data) end end },
	Effect = { FireClient = quiet, FireAllClients = function(_, name, at, extra)
		told[name] = (told[name] or 0) + 1
		if screen then screen.FX.Play(name, at, extra) end
	end },
	Alarm = rec, Notify = rec, State = rec, NotifyPlayer = quiet, NotifyAll = quiet,
}
Registry.Analytics = { Log = quiet }
Registry.Economy = { AddVault = function(_, n) return n end, AddWallet = quiet, Push = quiet, RefreshSpeed = quiet }
PO.Source = function() return people end

local serial = 0
local function fake(name, at, bag)
	serial += 1
	local rig = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	rig.Name, rig.Parent = name, Workspace
	rig.HumanoidRootPart.Anchored = true
	rig:SetAttribute("Stamina", 1e6)
	rig:PivotTo(CFrame.new(at))
	local a = { Tutorial = 6 }
	local p = { Name = name, UserId = -24244000 - serial, Parent = Players, Character = rig, CharacterRemoving = noop, attrs = a,
		GetAttribute = function(_, k) return a[k] end, SetAttribute = function(_, k, v) a[k] = v end }
	if bag then Carry.Give(p, { Kind = "shop", Amount = bag, ShopId = "Pastelaria" }) end
	table.insert(people, p)
	return p
end
local function leave(p)
	local i = table.find(people, p)
	if i then table.remove(people, i) end
	p.Parent = nil
	PO.OnPlayerRemoving(p)
	Guards.OnPlayerRemoving(p)
	p.Character:Destroy()
end
local function put(p, pos) p.Character:PivotTo(CFrame.new(pos)) end

local function all(where)
	local res = {}
	local folder = Workspace:FindFirstChild(where)
	for _, m in if folder then folder:GetChildren() else {} do
		if m:IsA("Model") and m:GetAttribute("IsGuard") == true and m.PrimaryPart then table.insert(res, m) end
	end
	table.sort(res, function(a, b) return a.Name < b.Name end)
	return res
end
local function everyone()
	local res = all("Guards")
	for _, m in all("Police") do table.insert(res, m) end
	return res
end

-- quantos têm de nascer: os postos das lojas e as zonas da polícia
r.posts, r.beats = 0, 0
for _, shop in Workspace.Shops:GetChildren() do
	local posts = shop:FindFirstChild("GuardPosts")
	for _, post in if posts then posts:GetChildren() else {} do if type(post:GetAttribute("Kind")) == "string" then r.posts += 1 end end
end
for _, n in P.PerZone do r.beats += n end
r.born = waitFor(function() return #all("Guards") >= r.posts and #all("Police") >= r.beats end, 25)
r.count = { #all("Guards"), #all("Police") }

-- o corpo que saiu
local ray = RaycastParams.new()
ray.FilterType, ray.RespectCanCollide = Enum.RaycastFilterType.Exclude, true
local rest = {} -- a altura do meio de cada pé, em pé, contada do chão (a peça de dublê não tem o tamanho do sapato: vale o meio)
local function ground(m) return m.PrimaryPart.Position.Y - m.PrimaryPart.Size.Y / 2 - m.Humanoid.HipHeight end
local function measure(m)
	local root, h = m.PrimaryPart, m:FindFirstChildOfClass("Humanoid")
	local person, look = Crew.Find(Config, m:GetAttribute("Body"))
	local row = { name = m.Name, kind = m:GetAttribute("Who") or m:GetAttribute("Kind"), body = m:GetAttribute("Body"), outfit = m:GetAttribute("Outfit"), look = look, crew = person and person.Kind,
		rig = h and h.RigType.Name, hip = h and h.HipHeight, animator = h ~= nil and h:FindFirstChildOfClass("Animator") ~= nil, alive = h ~= nil and h.Health > 0, joints = 0, wear = 0, bad = {}, limbs = 0,
		whole = m:GetAttribute("Whole"), pieces = #m:GetDescendants(), rank = m:GetAttribute("Dress"), zone = m:GetAttribute("Zone") }
	local wear = m:FindFirstChild("Wear")
	for _, d in m:GetDescendants() do
		if d:IsA("Motor6D") or d:IsA("AnimationConstraint") then
			row.joints += 1
		elseif d:IsA("BasePart") then
			local solid = d == root
			if d.Anchored then table.insert(row.bad, d.Name .. " presa") end
			-- (o Humanoid liga a colisão da cabeça e do tronco de todo R15, o do Roblox também)
			local own = d.Parent == m and (d.Name == "UpperTorso" or d.Name == "LowerTorso" or d.Name == "Head")
			if (d.CanCollide ~= solid and not own) or d.CanTouch ~= solid then table.insert(row.bad, d.Name .. " esbarra") end
			if d.Massless == solid then table.insert(row.bad, d.Name .. " massa") end
			if d.CanQuery ~= (d.Parent == m) then table.insert(row.bad, d.Name .. " tiro") end
			if wear and d.Parent == wear then
				row.wear += 1
				local w = d:FindFirstChildWhichIsA("JointInstance")
				if not (w and w.Part0 and w.Part0.Parent == m and w.Part1 == d) then table.insert(row.bad, d.Name .. " solta") end
			end
		end
	end
	for _, name in { "Head", "UpperTorso", "LowerTorso", "LeftUpperArm", "LeftLowerArm", "LeftHand", "RightUpperArm", "RightLowerArm", "RightHand",
		"LeftUpperLeg", "LeftLowerLeg", "LeftFoot", "RightUpperLeg", "RightLowerLeg", "RightFoot" } do
		if m:FindFirstChild(name) and m[name]:IsA("BasePart") then row.limbs += 1 end
	end
	ray.FilterDescendantsInstances = everyone()
	local hit = Workspace:Raycast(root.Position, Vector3.new(0, -20, 0), ray)
	row.floor = hit and hit.Position.Y - ground(m)
	if m:FindFirstChild("LeftFoot") then
		rest[m] = {}
		for _, name in if look == "BeastLook" then { "LeftFoot", "RightFoot", "LeftHand", "RightHand" } else { "LeftFoot", "RightFoot" } do -- (a onça anda nas quatro)
			rest[m][name] = m[name].Position.Y - ground(m)
		end
	end
	return row
end
r.bodies = {}
for _, m in everyone() do table.insert(r.bodies, measure(m)) end

-- o motor: cada um solto anda para onde o Humanoid dele quer ir (a física não roda aqui)
local motor = PART ~= "reserva"
local posts, strays = {}, {} -- de onde cada um saiu, e quem foi visto longe demais dali (o primeiro quadro)
for _, m in everyone() do posts[m] = m.PrimaryPart.Position end
r.strays = strays
RunService.Heartbeat:Connect(function(dt)
	local bodies = { Workspace:FindFirstChild("Guards"), Workspace:FindFirstChild("Police") } -- (ninguém segura ninguém)
	for _, p in people do table.insert(bodies, p.Character) end
	Step.Ignore(bodies)
	for _, m in if motor then everyone() else {} do
		local root, h = m.PrimaryPart, m:FindFirstChildOfClass("Humanoid")
		local post = posts[m]
		if post and not strays[m.Name] and ((root.Position - post) * Vector3.new(1, 0, 1)).Magnitude > (if m.Parent.Name == "Guards" then Config.GuardAI.LeashRadius + 40 else 1e6) then
			local marks = {}
			for k, v in m:GetAttributes() do marks[k] = tostring(v) end
			strays[m.Name] = { at = tostring(root.Position), post = tostring(post), to = h and tostring(h.WalkToPoint), speed = h and h.WalkSpeed, dt = dt, marks = marks, last = strays["_" .. m.Name] }
		end
		strays["_" .. m.Name] = tostring(root.Position) .. " a " .. tostring(h and h.WalkSpeed) .. " para " .. tostring(h and h.WalkToPoint)
		if h and not root.Anchored then Step.Walk(root, h, dt) end
	end
end)

-- a tela de uma pessoa, na mesma sessão
screen = (function()
	local GameFolder = ServerScriptService.Game
	local r = {}
--WORLD--
	return { Client = Client, camera = camera, player = player, sounds = sounds, joints = bodyNow, FX = FX, BodyAnim = BodyAnim }
end)()
screen.Police = require(screen.Client.PoliceFX)
local WeaponFX = require(screen.Client.WeaponFX)
screen.FX.Weapon = WeaponFX.On
Config.BodyAnim.Far = 5000 -- (só no teste: as cinco lojas e a avenida inteira de uma vez)
Config.StaffDoor.Far = 5000
local BodyAnim, Life = screen.BodyAnim, require(screen.Client.GuardLife)
-- o que cada um tocou, e quanto custa cada quadro
local played, over, swapped = {}, {}, nil
local realPlay = BodyAnim.Play
BodyAnim.Play = function(model, name, opts)
	swapped = nil
	local stop = realPlay(model, name, opts)
	local life = Life.Lives[model]
	if life and stop then
		local id, own = life.Person.Id, swapped or name
		played[id] = played[id] or {}
		played[id][own] = (played[id][own] or 0) + 1
		local clip = BodyClips.Get(own)
		if clip and not clip.Looped then
			over[model] = { name = string.sub(own, #life.Clips.Name(id, "") + 1), till = os.clock() + (tonumber(opts and opts.seconds) or clip.Length) + 0.25 }
		end
	end
	return stop
end
local cost = { frames = 0, life = 0, worst = 0 }
local realStep = Life.Step
Life.Step = function(dt)
	local t0 = os.clock()
	realStep(dt)
	local ms = (os.clock() - t0) * 1000
	cost.frames += 1 cost.life += ms cost.worst = math.max(cost.worst, ms)
end
local Tela = _G.Tela
local pre = Tela.RunService.PreSimulation
local bodyCost = { sum = 0, worst = 0 }
local realConnect = pre.Connect
pre.Connect = function(self, fn)
	return realConnect(self, function(...)
		local t0 = os.clock()
		fn(...)
		local ms = (os.clock() - t0) * 1000
		if not r.ready then r.first = math.max(r.first or 0, ms) end
		bodyCost.sum += ms bodyCost.worst = math.max(bodyCost.worst, ms)
	end)
end
task.spawn(BodyAnim.Start)
task.spawn(screen.Police.Start)
local t0 = os.clock()
task.spawn(function()
	Life.Start()
	local Cook = require(screen.Client.ClipCook)
	repeat task.wait() until not Cook.Busy()
	r.ready = os.clock() - t0
end)
waitFor(function() return r.ready ~= nil end, 60)
do
	local swap = BodyAnim.Swap
	BodyAnim.Swap = function(model, asked, given)
		local name, opts = swap(model, asked, given)
		swapped = name or swapped
		return name, opts
	end
end
cost.life, cost.worst, cost.frames, bodyCost.sum, bodyCost.worst = 0, 0, 0, 0, 0 -- (a entrada, com as contas sendo feitas, foi julgada pelo r.first)
screen.camera.CameraType = Enum.CameraType.Custom
screen.camera.CFrame = CFrame.lookAt(Vector3.new(700, 60, 0), Vector3.new(700, 0, -60))
do -- os clipes de cada um
	r.clips = {}
	for _, name in Crew.Looks do
		local clips = require(Shared[Crew.Clips[name]])
		for _, person in Config[name].People do
			local missing = {}
			for kind in clips.Kinds do
				local clip = BodyClips.Get(clips.Name(person.Id, kind))
				if not clip or clip.Make then table.insert(missing, kind) end
			end
			r.clips[person.Id] = missing
		end
	end
end

-- quadro a quadro: o jeito de cada um, a altura do pé e a cara
local states, watch = {}, {}
local frameNo = 0
-- um jeito entra enquanto o outro sai, misturando as duas poses: enquanto dura a passagem, o momento leva o nome dos dois ("Run>Walk")
local PASS = 0
for _, name in Crew.Looks do
	local clips = require(Shared[Crew.Clips[name]])
	for _, person in Config[name].People do
		for kind in clips.Kinds do
			local clip = BodyClips.Get(clips.Name(person.Id, kind))
			if clip then PASS = math.max(PASS, clip.In or 0, clip.Out or 0) end
		end
	end
end
r.pass = PASS
local turned = {} -- o momento de agora de cada um, o de antes e desde quando
local function momentOf(life)
	local m = life.Model
	if tonumber(m:GetAttribute("Leave")) then return "leave" end
	if life.Down then return if os.clock() - life.Since < 0.75 then "fall" else "sat" end
	if m:GetAttribute("Arrive") then return "arrive" end
	if m:GetAttribute("Act") then return "act" .. tostring(m:GetAttribute("Act")) end
	if m:GetAttribute("Back") then return "back" end
	if m:GetAttribute("Gloat") then return "gloat" end
	local top = over[m]
	if top and os.clock() < top.till then return "+" .. top.name end
	return life.Kind or "none"
end
local function labelOf(life)
	local turn = turned[life.Model]
	return if turn and turn.from and os.clock() - turn.at < PASS + 0.05 then turn.from .. ">" .. turn.now else momentOf(life)
end
local function shown(m, labels)
	local n = 0
	local wear = m:FindFirstChild("Wear")
	for _, p in if wear and labels then wear:GetChildren() else {} do
		if table.find(labels, p.Name) and p.Transparency < 1 then n += 1 end
	end
	return n
end
RunService.Heartbeat:Connect(function()
	frameNo += 1
	local k = 0
	for m, life in Life.Lives do
		k += 1
		local fn, turn, now = watch[m], turned[m], momentOf(life)
		if not turn or turn.now ~= now then turned[m] = { now = now, from = turn and turn.now, at = os.clock() } end
		if fn then
			local ok, err = pcall(fn, life)
			if not ok then r.watchErr = tostring(err) end
		end
		if (frameNo + k) % 6 ~= 0 or not m.Parent then continue end
		local label = labelOf(life)
		local s = states[label]
		if not s then
			s = { n = 0, low = 99, high = -99, paw = 99, who = {}, angry = 0, calm = 0, both = 0, speed = 0, lit = 0, dark = 0, odd = 0 }
			states[label] = s
		end
		s.n += 1
		s.who[life.Person.Id] = true
		s.speed = math.max(s.speed, life.Speed)
		local now, was = screen.joints(m), rest[m]
		if was and now.LeftFoot and now.RightFoot then
			local floor, foot, paw = ground(m), math.huge, math.huge -- (paw = as patas da frente da onça)
			for name, y in was do
				local up = now[name].Position.Y - floor - y
				if string.find(name, "Foot", 1, true) then foot = math.min(foot, up) else paw = math.min(paw, up) end
			end
			local low = math.min(foot, paw) -- o que está mais perto do chão: é ele que diz se o corpo flutua
			if low > s.high then s.top = life.Person.Id end
			if foot < s.low then s.deep = life.Person.Id end
			s.low, s.high, s.paw = math.min(s.low, foot), math.max(s.high, low), math.min(s.paw, paw)
		end
		if life.Lights and #life.Lights.Rows > 0 then -- a tropa nova: a peça que acende está em Neon?
			local neon = false
			for _, lamp in life.Lights.Rows do neon = neon or (lamp.Material ~= Enum.Material.Neon and lamp.Part.Material == Enum.Material.Neon) end -- (a faixa do colete fica acesa sempre: não conta)
			s.lit += if neon then 1 else 0
			s.dark += if neon then 0 else 1
			s.odd += if neon ~= (life.Chasing and not life.Down) then 1 else 0
		end
		if not life.Person.Angry then continue end -- (a onça tem uma cara só)
		local angry, calm = shown(m, life.Person.Angry), shown(m, life.Person.Calm)
		s.angry += if angry > 0 then 1 else 0
		s.calm += if calm > 0 then 1 else 0
		s.both += if (angry > 0) == (calm > 0) then 1 else 0
	end
end)
local function byBody(id)
	for _, m in everyone() do if m:GetAttribute("Body") == id then return m end end
	return nil
end
local function till(fn, secs) return waitFor(fn, secs) end

-- a surra: cai, senta, levanta e volta a pé. Devolve o que se viu
local function beat(m, who)
	local row = { full = m:GetAttribute("MaxHealth"), body = m:GetAttribute("Body") }
	local home = m.PrimaryPart.Position
	Combat.DamageGuard(m, 1, who)
	task.wait(0.35)
	local t0 = os.clock()
	Combat.DamageGuard(m, 1e6, who)
	row.down = m:GetAttribute("Knocked") == true and m.PrimaryPart.Anchored
	row.back = till(function() return m:GetAttribute("Back") == true end, 5)
	row.sat = os.clock() - t0
	row.free = not m.PrimaryPart.Anchored
	row.again = Combat.DamageGuard(m, 5, who) -- (ainda fora da briga)
	row.up = till(function() return m:GetAttribute("Knocked") ~= true end, 8)
	row.whole = os.clock() - t0
	row.health = m:GetAttribute("Health")
	row.moved = ((m.PrimaryPart.Position - home) * Vector3.new(1, 0, 1)).Magnitude
	return row
end
r.first = r.first or 0
local ok, err = pcall(function()
"""

LOJAS = r"""
	-- 1) o passeio: ninguém por perto
	task.wait(7)

	-- 2) cada loja com o ladrão dela, todas ao mesmo tempo
	local function guardsOf(id)
		local res = {}
		for _, m in all("Guards") do if m:GetAttribute("ShopId") == id and not m:GetAttribute("Extra") then table.insert(res, m) end end
		return res
	end
	r.shops = {}
	local pending = 0
	for _, id in { "Pastelaria", "Quiosque", "Posto", "Joalheria" } do
		pending += 1
		task.spawn(function()
			local row = { id = id }
			r.shops[id] = row
			local good, bad = pcall(function()
				local list = guardsOf(id)
				row.n = #list
				local first = list[1].PrimaryPart
				local register = Workspace.Shops[id].Register.Position
				local toward = (register - first.Position) * Vector3.new(1, 0, 1)
				-- a uns 9 studs dele, na direção do caixa; se ali é um móvel, ou tem um no meio, o lado livre mais perto disso
				local spot = first.Position + (if toward.Magnitude > 9 then toward.Unit * 9 else toward * 0.6)
				for _, turn in { 0, 30, -30, 60, -60, 90, -90, 120, -120, 150, -150, 180 } do
					local way = CFrame.Angles(0, math.rad(turn), 0):VectorToWorldSpace(spot - first.Position)
					local free = true
					for k = 1, 6 do
						local p = first.Position + way * (k / 6)
						free = free and Step.Free(p.X, p.Y, p.Z)
					end
					if free then
						spot = first.Position + way
						break
					end
				end
				local who = fake("Ladrao_" .. id, spot)
				Shops.StartAlarm(id)
				if id == "Pastelaria" then
					task.wait(4)
					row.chasing = list[1]:GetAttribute("Chasing") == true
				else
					row.chasing = till(function() return list[1]:GetAttribute("Chasing") == true end, 3)
					task.wait(1)
					row.hits = who.Character:GetAttribute("Stamina")
					row.hit = till(function() return who.Character:GetAttribute("Stamina") < 1e6 end, 6)
					task.wait(2.6) -- (o segundo golpe, do outro jeito)
					if id == "Quiosque" then put(who, first.Position) end -- (cai bem embaixo dele: não há para onde virar)
					who.Character:SetAttribute("Stamina", 1)
					row.gloat = till(function() for _, m in list do if m:GetAttribute("Gloat") == true then return true end end return false end, 5)
					who.Character:SetAttribute("Knocked", nil)
					who.Character:SetAttribute("Stamina", 1e6)
					-- foge em volta dele, sempre um pouco à frente, e some: ele bufa
					local t0, angle = os.clock(), 0
					while os.clock() - t0 < 5.5 do
						angle += task.wait() * 1.1
						put(who, first.Position + Vector3.new(math.cos(angle) * 16, 0, math.sin(angle) * 16))
					end
				end
				put(who, Vector3.new(0, 3, 300))
				row.tired = id == "Pastelaria" or till(function() for _, m in list do if m:GetAttribute("Tired") == true then return true end end return false end, 2)
				task.wait(1.8)
				put(who, first.Position + Vector3.new(4, 0, 0))
				row.beat = {}
				for k, m in list do row.beat[k] = beat(m, if id == "Pastelaria" then who else nil) end
				leave(who)
			end)
			if not good then row.err = string.sub(tostring(bad), 1, 300) end
			pending -= 1
		end)
	end

	-- 3) a loja de eletrônicos: a porta (com o modelo no lugar dos blocos), a câmera vê, o reforço sai, bate, apanha e volta para dentro
	do
		local shop = Workspace.Shops.Eletronicos
		local anchor, door = shop.PortaReforco, shop.BackDoor
		local clone = require(ServerScriptService.Game.Swaps).Apply(anchor, ServerStorage.Models3D.PortaReforco)
		local leaf = clone and clone:FindFirstChild("Folha")
		local z = {}
		r.door = z
		z.swapped = clone ~= nil and leaf ~= nil and leaf:IsA("Model")
		local gone = 0
		for _, d in anchor:GetChildren() do if d:IsA("BasePart") and d.Name ~= "Anchor" and d.Transparency < 1 then gone += 1 end end
		z.blocks = gone
		local restCF = leaf and leaf:GetPivot()
		z.hinge = restCF and (restCF.Position - anchor.Anchor.CFrame:PointToWorldSpace(Vector3.new(2.3, 0, -0.34))).Magnitude
		z.turn, z.lit, z.frames = 0, 0, 0
		local lamp = clone and clone:FindFirstChild("Luz", true)
		for _, d in if clone then clone:GetDescendants() else {} do if d:IsA("BasePart") and string.sub(d.Name, 1, 3) == "Luz" then lamp = d break end end
		local link = RunService.Heartbeat:Connect(function()
			if not leaf then return end
			local _, y = restCF:ToObjectSpace(leaf:GetPivot()):ToOrientation()
			z.turn = math.max(z.turn, math.abs(math.deg(y)))
			z.frames += 1
			if lamp and lamp.Material == Enum.Material.Neon then z.lit += 1 end
		end)
		-- o caminho desenhado de cada reforço, contado da porta (z = quanto para dentro da loja; atrás da parede, negativo)
		local wall = anchor.Anchor.Position
		local inward = anchor.Anchor.CFrame.LookVector
		r.extras = {}
		local followed = {}
		local function follow(m)
			if followed[m] then return end
			followed[m] = true
			local row = { name = m.Name, path = {}, jump = 0, veil = 0, body = m:GetAttribute("Body") }
			table.insert(r.extras, row)
			local last = nil
			watch[m] = function(life)
				if not (m.Parent and m.PrimaryPart) then return end
				local torso = screen.joints(m).LowerTorso
				if not torso then return end
				local at = (torso.Position - wall):Dot(inward)
				local hidden = m.LowerTorso.LocalTransparencyModifier > 0.5
				row.veil += if hidden then 1 else 0
				if last and not hidden then row.jump = math.max(row.jump, math.abs(at - last)) end
				if not hidden then
					row.first = row.first or at
					row.last = at
				end
				last = if hidden then nil else at
				if #row.path < 400 then table.insert(row.path, { math.floor((os.clock() - t0) * 100) / 100, math.floor(at * 100) / 100, labelOf(life) }) end
			end
		end
		Workspace.Guards.ChildAdded:Connect(function(m) if m:GetAttribute("Extra") == true then follow(m) end end) -- desde que nasce
		local list = guardsOf("Eletronicos")
		z.n = #list
		local register = shop.Register.Position
		local first = list[1].PrimaryPart
		local side = (first.Position - register) * Vector3.new(1, 0, 1)
		local floor = first.Position.Y
		local place = nil
		for step = 0, 95 do
			local a, far = math.rad(step % 24 * 15), 5 + step // 24 * 4
			local at = Vector3.new(register.X + math.cos(a) * far, floor, register.Z + math.sin(a) * far)
			for _, cam in shop.Cameras:GetChildren() do
				local from = cam.Position + cam.CFrame.LookVector * 1.3
				ray.FilterDescendantsInstances = { Workspace.Guards, shop.Cameras }
				if (at - from).Magnitude < Config.Cameras.Range - 4 and (at - from).Unit:Dot(cam.CFrame.LookVector) > math.cos(math.rad(Config.Cameras.Cone / 2 - 6)) and not Workspace:Raycast(from, at - from, ray) then
					place = place or at
				end
			end
		end
		z.place = place ~= nil
		local who = fake("Ladrao_Eletronicos", place or Vector3.new(register.X, floor, register.Z) + side.Unit * 6)
		Shops.StartAlarm("Eletronicos")
		local function extras()
			local res = {}
			for _, m in all("Guards") do if m:GetAttribute("Extra") == true then table.insert(res, m) end end
			return res
		end
		z.called = till(function() return #extras() > 0 end, 12)
		local one = extras()[1]
		if one then
			z.away = ((one.PrimaryPart.Position - who.Character.HumanoidRootPart.Position) * Vector3.new(1, 0, 1)).Magnitude
			z.arrive = one:GetAttribute("Arrive") == true
			z.spot = (one.PrimaryPart.Position - wall):Dot(inward)
			z.look = one.PrimaryPart.CFrame.LookVector:Dot(inward)
			z.told = told.BackDoor
			z.walks = till(function() return one:GetAttribute("Arrive") == nil end, 3)
			z.chases = till(function() return one:GetAttribute("Chasing") == true end, 5)
			task.wait(2.5)
			-- apanha: cai, levanta e vai embora pela porta
			z.two = till(function() return #extras() > 1 end, 6)
			local other = nil
			for _, m in extras() do if m ~= one then other = m end end
			Combat.DamageGuard(one, 1e6, nil)
			z.down = one:GetAttribute("Knocked") == true
			z.leave = till(function() return tonumber(one:GetAttribute("Leave")) ~= nil end, 25)
			z.left = one:GetAttribute("Leave")
			z.outTold = told.BackDoor
			z.gone = till(function() return one.Parent == nil end, 8)
			-- o alarme acabou: o outro também vai
			leave(who)
			z.quiet = till(function() return not Shops.AlarmOn("Eletronicos") end, Config.Alarm.Duration + 2)
			z.empty = till(function() return #extras() == 0 end, 25)
			z.other = other ~= nil
		else
			leave(who)
		end
		local shut = till(function() local _, y = restCF:ToObjectSpace(leaf:GetPivot()):ToOrientation() return math.abs(math.deg(y)) < 0.5 end, 6)
		task.wait(3.2)
		z.shut = shut and (lamp == nil or lamp.Material ~= Enum.Material.Neon)
		link:Disconnect()
		z.beat = {}
		for k, m in list do z.beat[k] = beat(m, nil) end
	end
	till(function() return pending == 0 end, 60)
	r.pending = pending

	-- 4) a casca de banana
	local slip = {}
	r.slip = slip
	for _, m in guardsOf("Quiosque") do
		slip.ok = Guards.Slip(m, 2.6)
		BodyAnim.Play(m, "Slip", { seconds = 2.6 })
		task.wait(0.6)
		slip.anchored = m.PrimaryPart.Anchored
		slip.up = till(function() return not m.PrimaryPart.Anchored end, 4)
		break
	end
	task.wait(1)
"""

POLICIA = r"""
	-- 1) a ronda: um pedestre de cada zona acorda os dela, sem nada nas costas
	local walkers = {}
	for zone in P.PerZone do
		local x = Config.Map.AvenueStartX + Config.Map.ZoneLength * (zone - 0.5)
		table.insert(walkers, fake("Povo" .. zone, Vector3.new(x, 3.2, 60)))
	end
	task.wait(8)

	-- 2) atrás de alguém com o saco, um em cada zona
	r.chase = {}
	local pending = 0
	local list = all("Police")
	local taken = {}
	for _, m in list do
		local id = m:GetAttribute("Body")
		if id == nil or taken[id] then continue end
		taken[id] = true
		pending += 1
		task.spawn(function()
			local row = { body = id, zone = m:GetAttribute("Zone") }
			r.chase[id] = row
			local good, bad = pcall(function()
				local root = m.PrimaryPart
				local who = fake("Fuga_" .. id, root.Position + Vector3.new(24, 0, 0), 300)
				row.chasing = till(function() return m:GetAttribute("Chasing") == true end, 8)
				task.wait(0.8)
				local t0 = os.clock()
				row.hit = till(function() -- chega perto dele por conta própria: assim o cassetete vem antes do bote
					if m:GetAttribute("Act") == nil and not root.Anchored then put(who, root.Position + root.CFrame.LookVector * 5) end
					return who.Character:GetAttribute("Stamina") < 1e6
				end, 12)
				row.after = os.clock() - t0
				task.wait(1.6)
				who.Character:SetAttribute("Stamina", 1)
				row.gloat = till(function()
					if m:GetAttribute("Act") == nil and not root.Anchored and who.Character:GetAttribute("Knocked") ~= true then put(who, root.Position + root.CFrame.LookVector * 5) end
					return m:GetAttribute("Gloat") == true
				end, 16)
				task.wait(1.2)
				leave(who)
				till(function() return m:GetAttribute("Act") == nil and not root.Anchored end, 6)
				task.wait(1)
				-- 3) o bote, o cerco e o bufar: a decisão é do police_moves_check; aqui, o corpo de cada um em cada momento
				for _, act in { { "Ready", 0.45 }, { "Fly", 0.5 }, { "Down", 2 }, { "Brace", 1.2 }, { "Pant", 1.6 } } do
					m:SetAttribute("ActTime", act[2])
					m:SetAttribute("Act", act[1])
					m:SetAttribute("ActAt", Workspace:GetServerTimeNow()) -- (é a mudança dele que a tela ouve)
					task.wait(act[2])
				end
				m:SetAttribute("Act", nil)
				m:SetAttribute("ActAt", Workspace:GetServerTimeNow())
				task.wait(0.8)
				row.beat = beat(m, nil)
			end)
			if not good then row.err = string.sub(tostring(bad), 1, 300) end
			pending -= 1
		end)
	end
	till(function() return pending == 0 end, 90)
	r.pending = pending
	for _, w in walkers do leave(w) end
	task.wait(1)
"""

RESERVA = r"""
	-- ninguém sai do lugar: em pouco tempo o servidor desiste dos bonecos novos e refaz cada um no corpo de antes
	local x = Config.Map.AvenueStartX + Config.Map.ZoneLength * 2.5
	local walker = fake("Povo", Vector3.new(x, 3.2, 60))
	local function old()
		local n = 0
		for _, m in everyone() do if m:GetAttribute("Body") == nil and m:FindFirstChildOfClass("Humanoid") then n += 1 end end
		return n
	end
	r.fell = till(function() return old() >= r.posts + r.beats and #everyone() == r.posts + r.beats end, 60)
	r.after = {}
	for _, m in everyone() do
		local h = m:FindFirstChildOfClass("Humanoid")
		local wear = m:FindFirstChild("Uniform")
		table.insert(r.after, { name = m.Name, body = m:GetAttribute("Body"), rig = m:FindFirstChild("UpperTorso") ~= nil, hip = h.HipHeight, dressed = wear ~= nil and #wear:GetChildren() > 0, kind = m:GetAttribute("Kind") })
	end
	task.wait(1)
	r.lives = 0
	for _ in Life.Lives do r.lives += 1 end
	-- e a porta em blocos (sem o modelo) também abre e fecha
	local anchor = Workspace.Shops.Eletronicos.PortaReforco
	local leaf = anchor:FindFirstChild("Folha")
	local restCF = leaf.CFrame
	local z = { turn = 0 }
	r.block = z
	screen.FX.Play("BackDoor", Workspace.Shops.Eletronicos.BackDoor, nil)
	local t0 = os.clock()
	while os.clock() - t0 < 2.6 do
		task.wait()
		local _, y = restCF:ToObjectSpace(leaf.CFrame):ToOrientation()
		z.turn = math.max(z.turn, math.abs(math.deg(y)))
	end
	z.back = (leaf.Position - restCF.Position).Magnitude
	z.hinge = true
	leave(walker)
"""

END = r"""
end)
if not ok then r.err = string.sub(tostring(err), 1, 500) end
for _, s in states do
	local list = {}
	for id in s.who do table.insert(list, id) end
	table.sort(list)
	s.who = list
end
r.states, r.played, r.cost, r.bodyCost = states, played, cost, bodyCost
r.told, r.sounds = told, #screen.sounds
r.end_ = { #all("Guards"), #all("Police") }
r.dead = 0
r.short = {} -- a tela espera por tantas peças (Whole): quem perdesse uma pelo caminho a faria esperar à toa
for _, m in everyone() do
	local h, want = m:FindFirstChildOfClass("Humanoid"), m:GetAttribute("Whole")
	if h and h.Health <= 0 then r.dead += 1 end
	if want and #m:GetDescendants() < want then table.insert(r.short, m.Name) end
end
logConn:Disconnect()
return HttpService:JSONEncode(out)
"""

PARTS = {"lojas": LOJAS, "policia": POLICIA, "reserva": RESERVA}

# por jeito: a folga da sola (studs, contada de como o pé fica em pé). Caindo, sentado, no bote e comemorando, o corpo faz o que quer
KINDS = {"Pasteleiro": {"SwingA", "SwingB", "Tired", "Gloat"}}  # quem não tem o quê: ele não briga, e o grito, o pânico e a porta são de um só
ONLY = {"Panic": "Pasteleiro", "Shout": "Pasteleiro", "Arrive": "Plantao"}
# (é a altura do tornozelo mais baixo: na ponta do pé ele sobe, e o levantar, que toca já na volta ao posto, acaba num pulinho)
FEET = {"Idle": (-0.2, 0.5), "Walk": (-0.35, 0.8), "Run": (-0.5, 1.2), "Tired": (-0.25, 0.45), "back": (-0.5, 1.0), "arrive": (-0.6, 1.0), "leave": (-0.5, 0.6), "actPant": (-0.3, 0.6), "actBrace": (-0.35, 0.8)}
PAW = -0.6  # a pata da frente da onça na passagem (0,4 s no máximo): ao levantar de uma pose e já sair andando, ela roça o chão. Nos momentos inteiros vale o FEET, como o pé
NAMES = {"Pasteleiro": "Seg", "SalvaVidas": "Seg", "Posto": "Seg", "Eletronicos": "Eli", "Joalheria": "Eli"}


def ranks():
    """A patente de cada zona e o lugar da onça, como estão no Config.TroopLook e no Config.BeastLook."""
    with open(os.path.join(game_check.SHARED, "Config.luau"), encoding="utf-8") as f:
        text = f.read()
    troop, beast = (re.search(rf"^Config\.{n} = \{{\n.*?^\}}\n", text, re.M | re.S).group(0) for n in ("TroopLook", "BeastLook"))
    zones = dict(enumerate(re.findall(r'"(\w+)"', re.search(r"Zones = \{(.*?)\}", troop).group(1)), 1))
    return zones, {int(a): int(b) for a, b in re.findall(r"\[(\d)\] = (\d)", re.search(r"Zones = \{(.*?)\}", beast).group(1))}


def check(result, which):
    lines, bad = [], [0]
    troop = "--tropa" in sys.argv
    r = result.get("r") or {}
    get = r.get

    def row(ok, text):
        bad[0] += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    row(not result.get("base", {}).get("err") and all(i["ok"] for i in result["inits"]), f"os sistemas ligam ({[i for i in result['inits'] if not i['ok']] or len(result['inits'])})")
    row(not get("err") and not get("watchErr"), f"a conferência roda até o fim {get('err') or get('watchErr') or ''}")
    row(get("born") is True, f"nasceram todos: {get('count')} de {get('posts')} seguranças e {get('beats')} policiais")
    bodies = get("bodies") or []
    beasts = [b for b in bodies if troop and b.get("body") == BEAST]
    row(bodies and all(b.get("body") and (b in beasts or b.get("crew") == b["kind"]) for b in bodies), f"cada um no boneco novo dele ({ {b['name']: b.get('body') for b in bodies} })")
    joints = {id(b): 18 if b in beasts else 15 for b in bodies}  # (a onça tem a mandíbula e os dois pedaços do rabo a mais)
    row(all(b.get("rig") == "R15" and b.get("limbs") == 15 and b.get("joints") == joints[id(b)] and b.get("alive") and b.get("animator") for b in bodies),
        f"quinze membros e quinze juntas, e o Humanoid vivo ({[(b['name'], b.get('rig'), b.get('limbs'), b.get('joints')) for b in bodies if b.get('limbs') != 15 or b.get('joints') != joints[id(b)]] or len(bodies)})")
    if troop:
        zones, where = ranks()
        cops = [b for b in bodies if b["name"].startswith("Officer")]
        row(all(b.get("rank") == (BEAST if b in beasts else zones.get(b.get("zone"))) for b in cops), f"a patente da zona de cada um ({ {b['name']: b.get('rank') for b in cops} })")
        row(sorted(b["name"] for b in beasts) == sorted(f"Officer_{z}_{n}" for z, n in where.items()), f"uma onça só em cada zona dela, no lugar de um dos dois ({sorted(b['name'] for b in beasts)})")
    row(all(not b.get("bad") for b in bodies), f"só a raiz esbarra e pesa; a roupa não recebe tiro, e nada está solto ({[(b['name'], b['bad'][:4]) for b in bodies if b.get('bad')] or 'nenhuma peça errada'})")
    row(all(0 < (b.get("wear") or 0) <= (40 if b in beasts else 40 if b.get("rank") else 24) for b in bodies), f"as peças de cada um: { {b['body']: b.get('wear') for b in bodies if b.get('body')} }")
    row(all(b.get("whole") and b["pieces"] >= b["whole"] for b in bodies) and not get("short"),
        f"a tela sabe quantas peças esperar de cada um, e ninguém tem menos que isso ({[(b['name'], b.get('whole'), b.get('pieces')) for b in bodies if (b.get('whole') or 9e9) > b.get('pieces', 0)] or sorted({b['whole'] for b in bodies})}, {get('short') or 'nem no fim'})")
    row(all(b.get("floor") is not None and abs(b["floor"]) < 0.06 for b in bodies), f"a sola no chão de onde nasceu ({[(b['name'], b.get('floor')) for b in bodies if b.get('floor') is None or abs(b['floor']) >= 0.06] or 'todas'})")
    lack = {who: [k for k in kinds if k not in KINDS.get(who, ()) and ONLY.get(k, who) == who] for who, kinds in (get("clips") or {"?": ["?"]}).items()}
    row(not any(lack.values()), f"todos os jeitos de cada um existem e estão prontos ({ {k: v for k, v in lack.items() if v} or len(lack) })")
    row((get("first") or 0) < 14, f"na entrada, nenhum quadro engasga por causa das contas (o pior: {get('first') or 0:.1f} ms)")
    row((get("ready") or 99) < 40, f"as contas dos clipes ficam prontas em {get('ready') or 0:.1f} s, aos poucos")
    states, played = get("states") or {}, get("played") or {}

    def seen(kinds, ids, text):
        missing = {}
        for ident in ids:
            names = " ".join(k for k, n in (played.get(ident) or {}).items() if n)
            lack = [k for k in kinds if not re.search(rf"{k}\b", names)]
            if lack:
                missing[ident] = lack
        row(not missing, f"{text} {missing or ''}")

    def beaten(rows, text):
        wrong = [b for b in rows if not (b.get("down") and b.get("back") and b.get("free") and b.get("again") is False and b.get("up") and b.get("health") == b.get("full") and 2.0 < b.get("sat", 0) < 3.8 and b.get("whole", 0) < 7.5)]
        row(rows and not wrong, f"{text} ({wrong or [(b['body'], round(b['sat'], 1), round(b['whole'], 1), round(b['moved'], 1)) for b in rows]})")

    if which == "reserva":
        after = get("after") or []
        row(get("fell") is True, f"não andaram: o servidor refaz os {len(after)} no corpo de antes")
        row(after and all(a.get("rig") and a.get("dressed") for a in after) and sorted(a["name"] for a in after) == sorted(b["name"] for b in bodies), f"todos de volta, com o uniforme ({[a for a in after if not (a.get('rig') and a.get('dressed'))] or len(after)})")
        row(get("lives") == 0, f"e a tela larga os que saíram ({get('lives')})")
        block = get("block") or {}
        row(80 < block.get("turn", 0) < 125 and block.get("back", 9) < 0.02, f"a porta em blocos também abre e fecha ({block})")
        warns = [q["text"] for q in result["logs"] if "não saíram do lugar" in q["text"]]
        row(len(warns) == 1, f"avisa uma vez na Saída ({len(warns)})")
    else:
        ids = sorted({b["body"] for b in bodies if b.get("body") and (b["name"].startswith("Officer") == (which == "policia"))})
        seen(["Idle", "Walk"], ids, "parados e andando, cada um do jeito dele")
        fighters = [i for i in ids if i != "Pasteleiro"]
        seen(["Alert", "Run"], fighters, "o susto e a corrida")
        who = [i for i, clips in played.items() if any(k.endswith("SwingA") for k in clips)]
        row(len(who) >= (7 if which == "lojas" else 5), f"o golpe da arma de cada um ({sorted(who)})")
        who = [i for i, clips in played.items() if any(k.endswith("Gloat") for k in clips)]
        row(len(who) >= 2, f"quem derruba comemora ({sorted(who)}; quem derruba muda de uma vez para outra)")
        seen(["Hit", "Fall", "Up"], ids, "a pancada, o tombo e o levantar")
        feet = {k: (round(v["low"], 2), round(v["high"], 2), v.get("deep"), v.get("top")) for k, v in states.items() if v["high"] > -99}
        slack = {k: [FEET[part] for part in k.split(">") if part in FEET] for k in feet if k.split(">")[-1] in FEET}  # na passagem de um momento para outro valem as duas poses
        wrong = {k: feet[k] for k, v in slack.items() if not (min(lo for lo, _ in v) <= feet[k][0] and feet[k][1] <= max(hi for _, hi in v))}
        paws = {k: round(states[k]["paw"], 2) for k in slack if states[k]["paw"] < 99}
        wrong.update({k + " (pata da frente)": v for k, v in paws.items() if v < (PAW if ">" in k else slack[k][0][0])})
        row(not wrong, f"o pé não afunda nem flutua {wrong or feet}{'' if wrong or not paws else f'; as patas da frente da onça: {paws}'}")
        if troop:
            lamps = {k: (v.get("lit", 0), v.get("dark", 0)) for k, v in states.items() if v.get("lit", 0) + v.get("dark", 0)}
            odd, lit, total = sum(v.get("odd", 0) for v in states.values()), sum(v[0] for v in lamps.values()), sum(map(sum, lamps.values()))
            if which == "lojas":  # aqui ninguém leva saco: eles só correm até a porta da loja do alarme, sem ver ladrão nenhum
                row(lit == 0 and odd == 0 and lamps.get("Run", (0, 0))[1] > 20, f"quem só corre para o alarme, sem ver o ladrão, fica com o olho e a sirene apagados ({odd} de {total} fora da hora; acesos e apagados: {lamps})")
            else:
                row(lit > 40 and lit < total and odd <= 0.01 * total and not any(v[0] for k, v in lamps.items() if k.split(">")[-1] in ("sat", "back")),
                    f"o olho e a sirene acendem em quem corre atrás do ladrão, e só nele ({odd} de {total} fora da hora; acesos e apagados: {lamps})")
        faces = {k: (v["angry"], v["calm"], v["both"], v["n"]) for k, v in states.items()}
        row(all(v["both"] <= max(2, 0.03 * v["n"]) for v in states.values()), f"uma sobrancelha de cada vez, a de bravo ou a de sempre ({faces})")
        chasers = {key: sum(v[key] for k, v in states.items() if k.split(">")[-1] == "Run") for key in ("angry", "n")}
        row(chasers.get("angry", 0) > 5 and all(v["angry"] == 0 for k, v in states.items() if k.split(">")[-1] in ("fall", "sat", "back", "leave")), f"correndo atrás de alguém a cara é de bravo; no chão, não ({chasers.get('angry')} de {chasers.get('n')})")
        n = max(1, (get("cost") or {}).get("frames", 1))
        life, body = (get("cost") or {}).get("life", 0) / n, (get("bodyCost") or {}).get("sum", 0) / n
        row(life + body < 4.0, f"desenhar todos ao mesmo tempo custa {life:.2f} + {body:.2f} ms por quadro (o pior: {(get('cost') or {}).get('worst', 0):.1f} + {(get('bodyCost') or {}).get('worst', 0):.1f} ms, em {n} quadros)")
        away = {k: v for k, v in (get("strays") or {}).items() if not k.startswith("_")}
        row(not away, f"ninguém vai além da guia do posto {away or ''}")
        row(get("dead") == 0 and get("pending") == 0, f"ninguém morreu nem ficou para trás ({get('dead')}, {get('pending')})")
    if which == "lojas":
        shops = get("shops") or {}
        row(len(shops) == 4 and not any(s.get("err") for s in shops.values()), f"as lojas ({ {k: s.get('err') for k, s in shops.items() if s.get('err')} or list(shops)})")
        row(all(s.get("chasing") is (k != "Pastelaria") for k, s in shops.items()), f"com o alarme, vão atrás (o pasteleiro só grita) ({ {k: s.get('chasing') for k, s in shops.items()} })")
        row(all(s.get("hit") and s.get("gloat") and s.get("tired") for k, s in shops.items() if k != "Pastelaria"), f"batem, comemoram quem caiu e bufam quando perdem ({ {k: (s.get('hit'), s.get('gloat'), s.get('tired')) for k, s in shops.items()} })")
        seen(["Shout"], ["Pasteleiro"], "o grito do pasteleiro")
        beaten([b for s in shops.values() for b in s.get("beat") or []], "apanham: caem, sentam, levantam e voltam a pé, fora da briga até o fim")
        z = get("door") or {}
        row(z.get("swapped") is True and z.get("blocks") == 0 and z.get("hinge") is not None and z["hinge"] < 0.02, f"a porta: o modelo no lugar dos blocos, com a folha na dobradiça ({z.get('swapped')}, {z.get('blocks')}, {z.get('hinge')})")
        row(z.get("called") is True and z.get("arrive") is True and z.get("told", 0) >= 1 and (z.get("look") or 0) > 0.99, f"a câmera vê e o reforço sai em frente à porta, de costas para ela ({z.get('place')}, {z.get('called')}, {z.get('arrive')}, {z.get('spot')}, {z.get('look')})")
        row(z.get("walks") is True and z.get("chases") is True, f"acorda e vai atrás de quem a câmera viu, a {z.get('away') or 0:.0f} studs dali ({z.get('walks')}, {z.get('chases')})")
        row(95 < z.get("turn", 0) < 125 and z.get("lit", 0) > 10 and z.get("shut") is True, f"a folha escancara {z.get('turn', 0):.0f} graus com a luz piscando ({z.get('lit')} de {z.get('frames')} quadros) e fecha ({z.get('shut')})")
        extras = get("extras") or []
        row(extras and all(e.get("body") == "Plantao" and (e.get("first") if e.get("first") is not None else 9) < 1.4 for e in extras), f"é o Seu Plantão, e aparece do lado de dentro da parede ({[(e['name'], e.get('body'), e.get('first'), e.get('veil')) for e in extras]})")
        row(extras and all(e.get("jump", 9) < 1.4 for e in extras), f"sem pular de um quadro para o outro ({[round(e.get('jump', 9), 2) for e in extras]})")
        row(z.get("down") is True and z.get("leave") is True and z.get("gone") is True and extras and extras[0].get("last", 9) < 1.2, f"apanhou: vai embora a pé e some lá dentro ({z.get('leave')}, faltavam {z.get('left')}, {z.get('gone')}, {[e.get('last') for e in extras]})")
        row(z.get("empty") is True, f"acabou o alarme: o outro também vai ({z.get('two')}, {z.get('quiet')}, {z.get('empty')})")
        beaten(z.get("beat") or [], "os três da loja de eletrônicos também apanham e voltam")
        slip = get("slip") or {}
        row(slip.get("ok") is True and slip.get("anchored") is True and slip.get("up") is True, f"escorrega na casca de banana e levanta ({slip})")
        row({"arrive", "leave", "fall", "sat", "back", "gloat", "Tired"} <= set(states), f"os momentos vistos: {sorted(states)}")
    elif which == "policia":
        chase = get("chase") or {}
        row(len(chase) == (6 if troop else 5) and not any(s.get("err") for s in chase.values()), f"os cinco{' e a onça' if troop else ''} ({ {k: s.get('err') for k, s in chase.items() if s.get('err')} or sorted(chase)})")
        row(all(s.get("chasing") and s.get("hit") for s in chase.values()), f"vão atrás e batem; às vezes quem derruba é o colega da zona ({ {k: (s.get('chasing'), s.get('hit'), s.get('gloat'), round(s.get('after', 0), 1)) for k, s in chase.items()} })")
        seen(["Ready", "Fly", "Down", "Brace", "Pant"], ids, "o bote, o cerco e o bufar, cada um do jeito dele")
        beaten([s["beat"] for s in chase.values() if s.get("beat")], "apanham: caem, sentam, levantam e voltam a pé, fora da briga até o fim")
        row({"actReady", "actFly", "actDown", "actBrace", "actPant", "fall", "sat", "back", "gloat"} <= set(states), f"os momentos vistos: {sorted(states)}")
    errors = [q["text"][:240] for q in result["logs"] if (q["kind"] == "MessageError" or re.search(r"\[(Guards|GuardBody|GuardLife|Police|BodyAnim|Combat|Shops|ShopDoors|Chase|StaffDoor|WeaponFX|KnockFX)\]", q["text"])) and not re.search("não saíram do lugar|sumiu: refazendo no posto", q["text"] if which == "reserva" else "")]
    row(not errors, f"nenhum erro na Saída {errors[:4] if errors else ''}")
    return lines, bad[0]


def with_crews(name):
    """Outra conferência, com os dublês dos bonecos novos no lugar em que o servidor os procura: é o mesmo julgamento, com o corpo novo."""
    other = importlib.import_module(name)
    script = getattr(other, "build_script", None) or other.server_script
    script = script()
    at = script.rfind(LOADED)  # a última: a da conferência (antes dela só há os módulos do jogo, em texto)
    if at < 0:
        raise SystemExit(f"o {name} não carrega mais o Config do mesmo jeito (atualize o turmas_check.py)")
    at += len(LOADED)
    # (neste servidor ninguém anda, porque não há física: sem isto a prova deles desistiria dos corpos novos no meio da conferência)
    script = PREP.replace("--STAND-INS--", stand_ins()) + script[:at] + "Config.GuardLook.Trial.For = 1e9\n" + script[at:]
    result = game_check.run_one(f"do {name} com os bonecos novos", script, "280s")
    if result is None:
        return 1
    lines, bad = other.check(result)
    print("\n".join(lines))
    print(f"\n{sum(1 for x in lines if x.startswith('ok'))} ok, {bad} falharam")
    return 1 if bad else 0


def main():
    other = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--com=")), None)
    if other:
        return with_crews(other)
    chosen = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--parte=")), None)
    if "--script" in sys.argv:
        print(server_script(chosen or "lojas"))
        return 0
    parts = [chosen] if chosen else list(PARTS)
    scripts = [server_script(p) for p in parts]
    with ThreadPoolExecutor(len(parts)) as pool:
        results = list(pool.map(lambda a: game_check.run_one("das turmas: " + a[0], a[1], "280s"), zip(parts, scripts)))
    good = bad = 0
    for part, result in zip(parts, results):
        print(f"-- {part}")
        if result is None:
            bad += 1
            continue
        if "--dump" in sys.argv:
            with open(sys.argv[sys.argv.index("--dump") + 1] + f".{part}.json", "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=1)
        lines, wrong = check(result, part)
        print("\n".join(lines))
        good, bad = good + len(lines) - wrong, bad + wrong
    print(f"\n{good} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
