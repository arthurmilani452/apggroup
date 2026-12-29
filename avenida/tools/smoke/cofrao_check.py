#!/usr/bin/env python3
"""
Confere o golpe do Banco Cofrão (zona 6) num servidor do Roblox de verdade (Open Cloud, Luau Execution).

    python3 avenida/tools/smoke/cofrao_check.py            # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/cofrao_check.py --script   # só imprime o script Luau que seria enviado

O molde do museum_check: os módulos de verdade de avenida/src no lugar dos do lugar publicado, o Banco montado pelo gerador de agora
(builder/cofrao.py), longe do mapa e em cima de um chão só dele (a zona 6 ainda não abriu), e jogadores falsos (tabela com UserId e um corpo R15
ancorado) entregues pelo Cofrao.Source. O golpe corre inteiro pelo código do jogo: Cofrao.Begin e Cofrao.Ask (o que o prompt e o remoto chamam),
Shops (alarme, Robbed), Carry (malote, peso, entrega e pagamento), Guards com o corpo dos robôs (GuardBody, CofraoRobo) e Escape (o par de bueiros).
Junto com quem pode levar dinheiro vão uma conta recém-criada e uma pessoa sem a arma do golpe: ajudam a furar e não levam nada, nem do chão. (O
Triggered de um prompt não se dispara de script: o roteiro ganha uma porta para o "Pegar" do malote caído.) Os modelos do miolo são de mentira,
uma peça por rótulo: aqui interessa por onde eles passam (do ServerStorage para as telas quando o golpe começa, e de volta quando ele acaba).
A furadeira, a cena, o cofre e a porta correm no tempo de verdade; só a espera de reabrir é adiantada (o relógio que o Cofrao.Step recebe).
A FÍSICA NÃO RODA: os robôs "perseguem" pelo estado da IA, e o voo do tubo é a conta do CofraoRules.Launch (tests/cofrao_spec). As telas ficam
no cofrao_ui_check.py.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "builder"))

import game_check  # noqa: E402
import museum_check  # noqa: E402

WANTED = ("Models", "Swaps", "Carry", "ShopStock", "Shops", "Combat", "Chase", "Guards", "Escape", "Cofrao")
ALWAYS = ("Registry", "Remotes", "Data", "RateLimit")
FAR = 3000.0  # onde a sessão monta o Banco: longe do mapa publicado, mas à mesma distância da rua e com o mesmo giro que ele tem na avenida


def game_sources():
    texts = dict(game_check.modules(game_check.GAME))
    seen, pending = set(), list(WANTED) + list(ALWAYS)
    while pending:
        name = pending.pop()
        if name not in seen:
            seen.add(name)
            pending.extend(game_check.game_requires(texts[name]))
    pick = "prompt.Triggered:Connect(function(who: Player)\n\t\tonPickup(d, who)\n\tend)"
    if texts["Carry"].count(pick) != 1:
        raise SystemExit("o Carry não liga mais o Pegar do malote caído como antes (atualize o cofrao_check.py)")
    texts["Carry"] = texts["Carry"].replace(pick, "_G.Pick[model] = function(who)\n\t\tonPickup(d, who)\n\tend")
    return [(n, t) for n, t in sorted(texts.items()) if n in seen]


def bank_tree():
    """O Banco do gerador e o chão da zona embaixo dele, na pasta que o jogo procura."""
    import cofrao
    import common
    from rbxlx import Inst
    folder = Inst("Folder", "BigHeists")
    _, y, z, ry = cofrao.door_place()
    folder.add(cofrao.build(FAR, y, z, ry))
    ground = common.box("Ground", FAR, y + cofrao.PLAZA - 0.5, z, 300.0, 1.0, 300.0, (120, 120, 120))
    folder.add(ground)
    return folder


def build_script():
    order = [s for s in game_check.systems() if s in WANTED]
    if set(order) != set(WANTED):
        raise SystemExit("o Main.server.luau não liga todos os sistemas do Banco")
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(game_sources()),
        "local SYSTEMS = { " + ", ".join(json.dumps(s) for s in order) + " }",
        "local TREE = " + game_check.lua_inst(bank_tree()),
        museum_check.HEAD, museum_check.build_node_source(), BODY,
    ])


BODY = r"""
_G.Pick = {} -- o "Pegar" de cada malote caído
buildNode(TREE, Workspace)
local Config = require(Shared.Config)
local C, B = Config.Cofrao, Config.BigHeists.Cofrao
for name in table.clone(Config.Models) do -- só o malote (o models_check confere todos)
	if name ~= "Malote" then Config.Models[name] = nil end
end
-- o miolo do Blender, onde o Models o deixa
local store = game:GetService("ServerStorage"):FindFirstChild("Models3D")
if store then store:Destroy() end
store = Instance.new("Folder")
store.Name, store.Parent = "Models3D", game:GetService("ServerStorage")
local function template(name, ...)
	local m = Instance.new("Model")
	m.Name = name
	for i, label in { "Pivot", ... } do
		local p = Instance.new("Part")
		p.Name, p.Anchored, p.Size, p.CFrame, p.Parent = label, true, Vector3.one, CFrame.new(0, i - 1, 0), m
	end
	m.Parent = store
end
template("CofraoSala", "Gaveta_B0BAC8")
template("CofraoRelogio", "Aro_FFC440", "Ponteiro_E23A3E")
template("CofraoMontanha", "Monte1_FFC440", "Monte4_FFC440")
template("CofraoFuradeira", "Casco_F07C28", "Broca_B0BAC8")
template("CofraoPilhaNota", "Monte1_58B068", "Monte3_58B068")
template("CofraoRoboPe", "Chinelo_22A05C")
-- os que estão com as telas agora
local function lent()
	local list = {}
	for _, m in ReplicatedStorage.Models3D:GetChildren() do if string.match(m.Name, "^Cofrao") then table.insert(list, m.Name) end end
	table.sort(list)
	return list
end
local Registry = require(GameFolder.Registry)
Registry.Remotes = require(GameFolder.Remotes)
Registry.Data = require(GameFolder.Data)
Registry.RateLimit = require(GameFolder.RateLimit)
for _, name in SYSTEMS do
	local ok, err = pcall(function()
		Registry[name] = require(GameFolder[name])
		Registry[name].Init()
	end)
	table.insert(out.inits, { name = name, ok = ok, err = if ok then false else tostring(err) })
end
local Cofrao, Carry, Shops, Combat, Escape, Guards = Registry.Cofrao, Registry.Carry, Registry.Shops, Registry.Combat, Registry.Escape, Registry.Guards
local R = require(Shared.CofraoRules)
local N = require(Shared.NoteRules)
local model = Workspace.BigHeists.Cofrao
local register, frame = model.Register, model.Frame.CFrame
local function state(name) return model:GetAttribute(name) end
local function clock() return Workspace:GetServerTimeNow() end
local function waitFor(fn, seconds)
	local t0 = os.clock()
	while os.clock() - t0 < seconds do
		if fn() then return true, os.clock() - t0 end
		task.wait(0.05)
	end
	return fn() == true, os.clock() - t0
end

local prompt = register:FindFirstChild("Prompt")
r.prompt = prompt ~= nil and prompt:IsA("ProximityPrompt") and prompt:GetAttribute("ActionKey") == "PROMPT_COFRAO" and prompt:GetAttribute("For") == "All"
	and math.abs(prompt.HoldDuration - B.Hold) < 0.01 and prompt.MaxActivationDistance == B.PromptDistance and register:GetAttribute("Closed") == false
r.remote = ReplicatedStorage.Remotes:FindFirstChild("Cofrao") ~= nil and ReplicatedStorage.Remotes.Cofrao:IsA("RemoteEvent")
r.first = { state("State"), state("Progress"), state("Heat"), model.DoorBlock.CanCollide, model.DoorLeaf.CanCollide }

-- gravadores no lugar dos remotes, do save e da carteira
local events, notes, wallet, sirens, spits, logs = {}, {}, {}, 0, 0, {}
local noop = { Connect = function() return { Disconnect = function() end } end }
Registry.Remotes = {
	Event = { FireClient = function(_, who, kind, data) table.insert(events, { who = who, kind = kind, data = data }) end, FireAllClients = function() end },
	Effect = { FireClient = function() end, FireAllClients = function(_, name) if name == "Siren" then sirens += 1 elseif name == "CofraoSpit" then spits += 1 end end },
	NotifyPlayer = function(who, key, args) table.insert(notes, { who = who, key = key, args = args }) end, NotifyAll = function() end,
}
Registry.Data = { Get = function(p) return p.profile end }
Registry.Economy = { AddWallet = function(p, n) wallet[p] = (wallet[p] or 0) + n end, AddVault = function(_, n) return n end, Push = function() end, RefreshSpeed = function() end }
Registry.Plots = { Of = function(p) return p.plot end, IsInside = function(p, plot) return p.plot ~= nil and p.plot == plot end, Rebuild = function() end, IndexOf = function() return nil end }
Registry.Analytics = { Log = function(who, name, value) table.insert(logs, { who = who, name = name, value = value }) end, OnRegisterStarted = function() end }
Registry.Tutorial, Registry.Zipline, Registry.Bonus = nil, nil, nil

local crowd = {}
Cofrao.Source = function() return crowd end
local nextId = -24600000
local function rigAt(name, x, z, y)
	local rig = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	rig.Name, rig.Parent = name, Workspace
	rig.HumanoidRootPart.Anchored = true
	rig:SetAttribute("Stamina", 100)
	rig:SetAttribute("MaxStamina", 100)
	rig:PivotTo(frame * CFrame.new(x, (y or 0) + 3, z))
	return rig
end
local function fake(name, x, z, y, weapons)
	nextId -= 1
	local attrs = {}
	-- quem não diz as armas é alguém que já pode levar dinheiro do Banco: tutorial terminado e a arma que o golpe pede
	local data = { Treadmill = { Tier = 1, Level = 80, Bar = 0 }, Tutorial = Config.Tutorial.Steps + 1, Stats = { Robberies = 0, Delivered = 0 }, Weapons = weapons or { Soco = 1, [B.Weapon] = 1 }, Blueprints = {}, Decoders = {}, Pistons = {}, Parts = 0 }
	local p = { Name = name, UserId = nextId, Parent = Players, Character = rigAt(name, x, z, y), CharacterRemoving = noop, attrs = attrs, profile = { Data = data },
		GetAttribute = function(_, k) return attrs[k] end, SetAttribute = function(_, k, v) attrs[k] = v end }
	table.insert(crowd, p)
	return p
end
local function put(p, x, z, y) p.Character:PivotTo(frame * CFrame.new(x, (y or 0) + 3, z)) end
local function where(p) return frame:PointToObjectSpace(p.Character.HumanoidRootPart.Position) end
local function gone(p)
	Cofrao.OnPlayerRemoving(p)
	Escape.OnPlayerRemoving(p)
	Carry.OnPlayerRemoving(p)
	local i = table.find(crowd, p)
	if i then table.remove(crowd, i) end
	p.Parent = nil
	p.Character:Destroy()
end
local function noted(p, key)
	local n = 0
	for _, note in notes do if note.who == p and note.key == key then n += 1 end end
	return n
end
local function told(p, kind)
	for i = #events, 1, -1 do if events[i].who == p and events[i].kind == kind then return events[i].data end end
	return nil
end
local function hunted(p) return table.find(Cofrao.Prey(), p) ~= nil end
-- um raio só no Banco, no quadro dele: o nome da peça, ou nil
local function ray(x1, y1, z1, x2, y2, z2)
	local params = RaycastParams.new()
	params.FilterType, params.FilterDescendantsInstances = Enum.RaycastFilterType.Include, { model }
	params.RespectCanCollide = true
	local a, b = frame * Vector3.new(x1, y1, z1), frame * Vector3.new(x2, y2, z2)
	local hit = Workspace:Raycast(a, b - a, params)
	return if hit then hit.Instance.Name else nil
end
local function robot(i) return Workspace.Guards:FindFirstChild("Cofrao_Post" .. i) end
local function mood(bot)
	local list = {}
	for _, face in bot.Uniform.Screen.Face:GetChildren() do if face:IsA("GuiObject") and face.Visible then table.insert(list, face.Name) end end
	return table.concat(list, "+")
end

local ok, err = pcall(function()
	-- 0) os dois robôs, de pé, com o corpo de caixa eletrônico e a cara de plantão
	r.bots = waitFor(function() return robot(1) ~= nil and robot(2) ~= nil end, 25)
	r.looks = {}
	for i = 1, 2 do
		local bot = robot(i)
		local shown = 0
		for _, d in bot:GetChildren() do if d:IsA("BasePart") and d.Transparency < 1 then shown += 1 end end
		local at = frame:PointToObjectSpace(bot.HumanoidRootPart.Position)
		local look = frame:VectorToObjectSpace(bot.HumanoidRootPart.CFrame.LookVector)
		r.looks[i] = { mood = mood(bot), parts = #bot.Uniform:GetChildren(), shown = shown, x = at.X, y = at.Y, z = at.Z, look = look.Z,
			health = bot:GetAttribute("Health") }
	end
	r.feet = {}
	for i = 1, 2 do
		local n = 0
		for _, d in robot(i).Uniform:GetDescendants() do if d.Name == "Chinelo_22A05C" then n += 1 end end
		r.feet[i] = n
	end
	r.lent = { lent() }
	r.shut = { ray(0, 8, 20, 0, 8, 50), ray(4, 3, 20, 4, 3, 50), ray(0, 3, -20, 0, 3, 25) } -- o vão fechado; a porta da frente livre

	-- 1) começar: de longe, tonto e com malote não; perto, sim
	local a, b, c = fake("Cofrao_A", 0, 10), fake("Cofrao_B", -6, 24), fake("Cofrao_C", 20, 12)
	r.empty = #Cofrao.Prey()
	Cofrao.Begin(a)
	r.far = state("State") == "Ready"
	put(a, 1, 24)
	a.Character:SetAttribute("Knocked", true)
	Cofrao.Begin(a)
	a.Character:SetAttribute("Knocked", false)
	r.dizzy = state("State") == "Ready" and noted(a, "ROB_KNOCKED") == 1
	Carry.Give(a, { Kind = "shop", Amount = 60, ShopId = "Pastelaria" })
	Cofrao.Begin(a)
	r.busy = state("State") == "Ready" and noted(a, "ROB_CARRYING") == 1
	Carry.OnPlayerRemoving(a)
	for _, d in Workspace.Drops:GetChildren() do d:Destroy() end
	put(b, 0, 5) -- por enquanto, longe
	task.wait(1.1) -- o limite de pedidos enche de novo
	Cofrao.Begin(a)
	local t0 = os.clock()
	r.lent[2] = lent()
	template("CofraoPilhaOuro", "Monte1_FFC440") -- um asset que demorou
	r.began = { state("State"), state("Crew"), register:GetAttribute("Closed"), math.abs(state("Rate") - 1 / C.Drill.Seconds) < 1e-6 }
	Cofrao.Begin(b)
	Cofrao.Ask(a, "Cool") -- ainda no verde: não muda nada
	r.cold = state("Heat")

	task.wait(0.3)
	r.lent[3] = lent()
	r.swapped = {}
	for _, name in { "VaultRoom", "Clock", "Mountain" } do table.insert(r.swapped, model[name]:GetAttribute("Swapped") == true and model[name]:FindFirstChild("Model3D") ~= nil) end

	-- 2) os robôs: só quem fura, ou carrega
	r.notice = { hunted(a) }
	r.angry = waitFor(function() return robot(1):GetAttribute("Chasing") == true or robot(2):GetAttribute("Chasing") == true end, 4)
	r.notice[2], r.notice[3], r.notice[4] = hunted(a), hunted(b), hunted(c)
	Carry.Give(c, { Kind = "shop", Amount = 60, ShopId = "Pastelaria" })
	task.wait(0.2)
	r.notice[5] = hunted(c)
	put(c, 0, -20) -- na praça eles não vão
	task.wait(0.2)
	r.notice[6] = hunted(c)
	local mad = if robot(1):GetAttribute("Chasing") == true then robot(1) else robot(2)
	r.mad = mood(mad)
	mad:PivotTo(frame * CFrame.new(1, 3, 21))
	r.hurt = waitFor(function() return (tonumber(a.Character:GetAttribute("Stamina")) or 100) < 100 end, 4)
	r.stamina = a.Character:GetAttribute("Stamina")
	-- três tacadas de alumínio
	r.hits = 0
	while mad:GetAttribute("Knocked") ~= true and r.hits < 9 do
		Combat.DamageGuard(mad, Config.Weapons.TacoAluminio.Damage, nil)
		r.hits += 1
	end
	r.denied = mood(mad)
	local tDown = os.clock()
	task.spawn(function()
		waitFor(function() return mad:GetAttribute("Knocked") ~= true end, 20)
		r.downSecs = os.clock() - tDown
	end)

	-- 3) ajudar: mais uma pessoa na porta, uma vez e meia
	local before = state("Rate")
	put(b, -6, 24)
	task.wait(0.35)
	r.help = { state("Crew"), state("Rate") / before }
	-- a conta recém-criada e quem não tem a arma também furam, e já ouvem o que vai faltar lá dentro
	local new, bare = fake("Cofrao_Nova", 3, 21, nil, { Soco = 1 }), fake("Cofrao_SemArma", 5, 24, nil, { Soco = 1, PeDeCabra = 1, Estilingue = 1 })
	new.profile.Data.Tutorial = 0
	task.wait(0.35)
	r.helpers = { state("Crew"), state("Rate") / before, noted(new, "COFRAO_TUTORIAL"), noted(bare, "COFRAO_WEAPON"), noted(a, "COFRAO_WEAPON") + noted(b, "COFRAO_WEAPON") }
	put(new, 0, 6) put(bare, -20, 10)
	task.wait(0.25)
	-- 4) esfriar: só quem está na porta, e do amarelo em diante
	waitFor(function() local _, heat = R.At({ Stamp = state("Stamp"), Progress = 0, Rate = 0, Heat = state("Heat"), Warm = state("Warm") }, clock()) return heat >= 0.62 end, 8)
	Cofrao.Ask(c, "Cool")
	r.coolFar = state("Heat") > 0.3
	Cofrao.Ask(b, "Cool")
	r.cool = { state("Heat"), state("Stall") }
	-- 5) deixar ferver: engasga 3 s e volta do zero
	r.boiled, r.boilSecs = waitFor(function() return state("Stall") > clock() end, 9)
	local stuck = state("Progress")
	local tStall = os.clock()
	r.stallRate = state("Rate")
	Cofrao.Ask(a, "Cool") -- fervendo, o botão não vale
	r.stallCool = state("Stall") > clock()
	waitFor(function() return state("Rate") > 0 end, 5)
	r.stallSecs, r.stallKept = os.clock() - tStall, math.abs(state("Progress") - stuck) < 0.02
	-- 6) todos saem: para, e continua de onde estava
	put(a, 0, 5) put(b, 3, 5)
	task.wait(0.4)
	local kept = state("Progress")
	r.alone = { state("Rate"), noted(a, "COFRAO_ALONE"), noted(b, "COFRAO_ALONE") }
	task.wait(1)
	put(a, 1, 24) put(b, -6, 24)
	task.wait(0.3)
	r.back = { state("Rate") > 0, state("Progress") - kept }

	-- 7) a porta
	waitFor(function()
		if state("State") ~= "Drilling" then return true end
		Cofrao.Ask(a, "Cool")
		task.wait(0.1)
		return false
	end, 25)
	local tOpening = os.clock()
	r.drillSecs = tOpening - t0
	r.opening = { state("State"), sirens, Shops.AlarmOn("Cofrao"), model.Alarm.Light.Enabled, model.DoorBlock.CanCollide }
	task.wait(0.2)
	r.calm = #Cofrao.Prey() -- na cena ninguém apanha
	waitFor(function() return state("State") == "Open" end, 6)
	local tOpen = os.clock()
	r.sceneSecs = tOpen - tOpening
	task.wait(0.15)
	r.open = { model.DoorBlock.CanCollide, model.DoorLeaf.CanCollide, ray(0, 4, 20, 0, 4, 50) == nil, a.attrs.CofraoMask, register:GetAttribute("Closed") }
	r.lent[4] = lent()

	-- 8) as pilhas: A passa por todas
	local sizes = {}
	local function bagSize(p) local bag = p.Character:FindFirstChild("MaloteBack") return if bag then bag:GetExtentsSize().Magnitude else 0 end
	r.steps = {}
	for i, pile in C.Piles do
		put(a, pile[2], pile[3])
		waitFor(function() return N.Has(a.attrs.CofraoMask, i) end, 0.6)
		if i == 1 then
			local m = Carry.Get(a)
			r.one = m and { m.Amount, m.Kind, m.ShopId, a.Character:GetAttribute("Carrying") }
			sizes[1] = bagSize(a)
		end
	end
	sizes[2] = bagSize(a)
	local m = Carry.Get(a)
	r.all = { m and m.Amount, a.Character:GetAttribute("Carrying"), a.attrs.CofraoMask == 2 ^ #C.Piles - 1, R.Total(a.attrs.CofraoMask) }
	r.sizes = sizes
	r.robbed = told(a, "Robbed")
	local heists = 0
	for _, e in events do if e.who == a and e.kind == "Robbed" then heists += 1 end end
	r.heists = heists
	-- B pede pela tela: a até 6,5 studs vale (a folga da rede); mais longe, não; de novo, também não
	put(b, 0, 36)
	task.wait(0.15)
	local p1 = C.Piles[1]
	put(b, p1[2] + 7.2, p1[3]) Cofrao.Ask(b, "Grab", 1)
	r.askFar = Carry.Get(b) == nil
	put(b, p1[2] + 6.2, p1[3]) Cofrao.Ask(b, "Grab", 1) Cofrao.Ask(b, "Grab", 1)
	r.ask = Carry.Get(b) and Carry.Get(b).Amount
	for _, junk in { "1", 0, 15, 1.5, 0 / 0, -1, 1e9, {} } do Cofrao.Ask(b, "Grab", junk) end
	Cofrao.Ask(b, "Nada", 1) Cofrao.Ask(b, nil, nil) Cofrao.Ask(b, 7, 7)
	r.junk = Carry.Get(b) and Carry.Get(b).Amount
	-- C já leva outro malote: não pega, e ouve isso uma vez só
	put(c, C.Piles[8][2], C.Piles[8][3])
	task.wait(0.35)
	put(c, C.Piles[9][2], C.Piles[9][3])
	task.wait(0.35)
	r.other = { Carry.Get(c) and Carry.Get(c).Amount, noted(c, "ROB_CARRYING"), c.attrs.CofraoMask }
	put(c, 0, 12)
	-- de carona: a conta nova e quem não tem a arma passam por cima das pilhas e pedem pela tela. Nada, e nenhum aviso a mais
	for k = 3, 5 do
		put(new, C.Piles[k][2], C.Piles[k][3]) put(bare, C.Piles[k + 5][2], C.Piles[k + 5][3])
		task.wait(0.15)
		Cofrao.Ask(new, "Grab", k) Cofrao.Ask(bare, "Grab", k + 5)
	end
	r.barred = { bags = Carry.IsCarrying(new) or Carry.IsCarrying(bare), masks = { new.attrs.CofraoMask, bare.attrs.CofraoMask }, why = { new.attrs.CofraoBarred, bare.attrs.CofraoBarred },
		free = a.attrs.CofraoBarred == nil and b.attrs.CofraoBarred == nil, notes = { noted(new, "COFRAO_TUTORIAL"), noted(bare, "COFRAO_WEAPON") },
		counted = told(new, "Robbed") ~= nil or told(bare, "Robbed") ~= nil or (new.attrs.CofraoMask or 0) + (bare.attrs.CofraoMask or 0) > 0 }
	-- um malote caído lá dentro: quem não pode levar pilha também não leva o que outra pessoa derrubou
	local lost = fake("Cofrao_Perdido", C.Piles[10][2], C.Piles[10][3])
	waitFor(function() return Carry.IsCarrying(lost) end, 1)
	Carry.Drop(lost, "knocked")
	r.lostIn = #Workspace.Drops:GetChildren()
	gone(lost)
	local fallen = Workspace.Drops:GetChildren()[1]
	put(new, C.Piles[10][2] + 1, C.Piles[10][3]) put(bare, C.Piles[10][2] - 1, C.Piles[10][3])
	_G.Pick[fallen](new)
	_G.Pick[fallen](bare)
	r.floor = { fallen.Parent ~= nil, Carry.IsCarrying(new) or Carry.IsCarrying(bare), noted(new, "COFRAO_TUTORIAL"), noted(bare, "COFRAO_WEAPON") }
	put(new, 0, 6) put(bare, -20, 10)

	-- 9) o tempo acaba com A e B lá dentro: o tubo cospe os dois, com o malote
	put(a, -14, 58) put(b, 3, 33)
	waitFor(function() return state("State") == "Closing" end, 14)
	local tClosing = os.clock()
	r.openSecs = tClosing - tOpen
	r.closing = { model.DoorBlock.CanCollide, model.DoorLeaf.CanCollide }
	waitFor(function() return told(a, "CofraoTube") ~= nil and told(b, "CofraoTube") ~= nil end, 2)
	r.tube = { told(a, "CofraoTube"), told(b, "CofraoTube") }
	r.inTube = { where(a).Y, where(b).Y }
	waitFor(function() return told(a, "CofraoSpit") ~= nil and told(b, "CofraoSpit") ~= nil end, 5)
	r.out = {}
	for i, p in { a, b } do
		local at, spit = where(p), told(p, "CofraoSpit")
		local v = spit and frame:VectorToObjectSpace(spit.Velocity)
		r.out[i] = { x = at.X, y = at.Y, z = at.Z, free = not p.Character.HumanoidRootPart.Anchored, bag = Carry.Get(p) and Carry.Get(p).Amount, vy = v and v.Y, vz = v and v.Z,
			note = noted(p, "COFRAO_TUBE") }
		p.Character.HumanoidRootPart.Anchored = true
	end
	r.spits = spits
	r.outside = where(c).Z -- quem estava no saguão não foi levado
	r.path = { ray(C.Tube.Out[1], C.Tube.Out[2], C.Tube.Out[3] - 1, C.Tube.Land[1], 2, C.Tube.Land[3]) == nil }
	waitFor(function() return state("State") == "Closed" end, 5)
	r.closed = { state("State"), register:GetAttribute("ReopenAt") - clock(), register:GetAttribute("Closed") }
	task.wait(0.15)
	r.lent[5] = lent()
	task.wait(1.2)
	r.lostOut = {}
	for _, d in Workspace.Drops:GetChildren() do table.insert(r.lostOut, frame:PointToObjectSpace(d:GetPivot().Position).Z) end
	-- na praça, quem tem a arma pega o malote que caiu; a conta nova continua sem poder
	local rest = Workspace.Drops:GetChildren()[1]
	if rest then
		local at = frame:PointToObjectSpace(rest:GetPivot().Position)
		put(new, at.X + 1, at.Z, C.Plaza)
		_G.Pick[rest](new)
		local armed = fake("Cofrao_Armado", at.X - 1, at.Z, C.Plaza)
		_G.Pick[rest](armed)
		local m = Carry.Get(armed)
		r.rest = { Carry.IsCarrying(new), if m then m.Amount else 0, if m then m.ShopId else "", rest.Parent == nil }
		gone(armed)
	end
	gone(new) gone(bare)
	r.logs = {}
	for _, l in logs do if l.name == C.Event then table.insert(r.logs, l.value) end end
	Cofrao.Begin(c)
	r.closedNote = noted(c, "COFRAO_CLOSED")
	-- quem dá um jeito de estar lá dentro com a porta trancada sai também
	put(b, 0, 50)
	waitFor(function() return where(b).Z < 0 end, 4)
	r.net = where(b).Z
	b.Character.HumanoidRootPart.Anchored = true

	-- 10) a entrega paga uma vez só
	r.before = wallet[a] or 0
	a.plot = {}
	task.wait(Config.Carry.CheckEvery * 6 + 0.5)
	r.paid = wallet[a]
	r.delivered = told(a, "Delivered")
	r.stats = a.profile.Data.Stats
	r.parts = a.profile.Data.Parts
	r.left = Carry.Get(a) == nil
	gone(a) gone(b) gone(c)
	for _, d in Workspace.Drops:GetChildren() do d:Destroy() end

	-- 11) o relógio de reabrir
	local untilAt = state("Until")
	Cofrao.Step(untilAt - 1)
	r.still = state("State")
	Cofrao.Step(untilAt + 0.05)
	r.reopened = { state("State"), register:GetAttribute("Closed"), register:GetAttribute("ReopenAt") }

	-- 12) o bueiro: sem o pé de cabra não; com ele, sai na salinha, e os robôs demoram a perceber
	local street, room = model.Sewers.Street, model.Sewers.Room
	r.street = C.Sewer.Street
	local s = fake("Cofrao_S", C.Sewer.Street[1], C.Sewer.Street[3] - 2, C.Plaza)
	r.noBar = { select(2, Escape.Enter(s, street)), noted(s, "COFRAO_CROWBAR") }
	s.profile.Data.Weapons = { PeDeCabra = 1 }
	r.bar = Escape.Enter(s, street)
	r.barName = s.attrs.HidePlace == nil -- na viagem a tela não mostra o SAIR
	r.barSecs = select(2, waitFor(function() return not Escape.IsHidden(s) end, 4))
	local inRoom = where(s)
	r.room = { inRoom.X, inRoom.Y, inRoom.Z, R.InRoom(inRoom.X, inRoom.Y, inRoom.Z) }
	s.Character.HumanoidRootPart.Anchored = true
	r.barWait = select(2, Escape.Enter(s, room))
	put(s, -26, 26) task.wait(0.15)
	put(s, -3, 25.5) task.wait(0.15)
	C.Drill.Alone = 1.5
	C.Drill.Seconds = 400 -- esta furadeira não chega ao fim
	Cofrao.Begin(s)
	local tSneak = os.clock()
	task.wait(1.5)
	r.sneak = { state("State"), hunted(s) }
	r.lent[6] = lent()
	waitFor(function() Cofrao.Ask(s, "Cool") task.wait(0.15) return hunted(s) end, 12)
	r.sneakSecs = os.clock() - tSneak
	-- 13) saiu do jogo no meio, e ninguém voltou: a furadeira vai embora
	gone(s)
	r.reset = waitFor(function() return state("State") == "Ready" end, 4)
	r.resetOpen = register:GetAttribute("Closed") == false
	task.wait(0.15)
	r.lent[7] = lent() -- o golpe que acabou no meio
	r.kept = { #store:GetChildren(), 0 }
	for _, d in model:GetDescendants() do if d.Name == "Model3D" then r.kept[2] += 1 end end
	-- a saída pelo bueiro de dentro é livre
	local f = fake("Cofrao_F", C.Sewer.Room[1], C.Sewer.Room[3] + 2)
	r.free = Escape.Enter(f, room)
	waitFor(function() return not Escape.IsHidden(f) end, 4)
	r.freeAt = { where(f).X, where(f).Y, where(f).Z }
	f.Character.HumanoidRootPart.Anchored = true
	-- 14) caiu (o corpo sumiu) furando, e nasceu de novo no meio do tubo
	put(f, 2, 25)
	Cofrao.Begin(f)
	r.fall = { state("State"), state("Crew") }
	f.Character:Destroy()
	r.fallReset = waitFor(function() return state("State") == "Ready" end, 5)
	f.Character = rigAt("Cofrao_F2", 0, 50)
	waitFor(function() return told(f, "CofraoTube") ~= nil end, 2)
	f.Character:Destroy()
	f.Character = rigAt("Cofrao_F3", 0, -30)
	task.wait(2.2)
	r.reborn = where(f).Z -- o corpo novo fica onde nasceu
	gone(f)
	task.wait(0.3)
	r.quiet = { #Cofrao.Prey(), state("State") }
end)
r.err = if ok then false else tostring(err)
return HttpService:JSONEncode(out)
"""


def check(result):
    lines, bad = [], 0
    from_config = game_check.read(os.path.join(game_check.SHARED, "Config.luau"))
    block = from_config[from_config.index("Config.BigHeists.Cofrao = {"):]

    def num(name):
        return float(re.search(rf"\b{name} = (-?[\d.]+)", block).group(1))

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    def near(value, want, slack):
        return isinstance(value, (int, float)) and abs(value - want) <= slack

    r = result["r"]
    full, reopen = num("Full"), num("Reopen")
    drill, down, scene, opened, stall, boil, sneak = num("Seconds"), num("Down"), num("Scene"), num("Open"), num("Stall"), num("Boil"), num("Sneak")
    broken = [f"{i['name']}: {i['err']}" for i in result["inits"] if not i["ok"]]
    row(not broken, f"os {len(result['inits'])} sistemas ligam {broken or ''}")
    row(not r.get("err"), f"a cena inteira correu {r.get('err') or ''}")
    row(r.get("prompt") is True and r.get("remote") is True, f"a porta tem o prompt e existe o remoto Cofrao ({r.get('prompt')}, {r.get('remote')})")
    row(r.get("first") == ["Ready", 0, 0, True, False], f"o Banco começa livre, com o vão fechado ({r.get('first')})")
    looks = r.get("looks") or [{}, {}]
    row(r.get("bots") is True and all(k.get("mood") == "Calm" and k.get("parts", 0) > 30 and k.get("shown") == 0 for k in looks),
        f"os dois robôs têm o corpo de caixa eletrônico, sem o boneco aparecendo, e a cara de plantão ({looks})")
    row(all(abs(abs(k.get("x", 0)) - 11) < 0.5 and abs(k.get("z", 0) - 13) < 0.5 and 2 < k.get("y", 0) < 4 and k.get("look", 1) < -0.9 for k in looks),
        "cada um no seu posto, no piso do saguão, olhando para quem entra")
    row(r.get("feet") == [2, 2], f"os robôs vestem a peça do Blender que está no servidor ({r.get('feet')})")
    shut = r.get("shut") or []
    row(shut[:2] == ["DoorBlock", "DoorBlock"] and len(shut) == 2, f"fechada, a porta redonda segura; a da frente é livre ({shut})")
    row(r.get("empty") == 0 and r.get("far") is True and r.get("dizzy") is True and r.get("busy") is True, f"não começa de longe, tonto nem com malote ({r.get('far')}, {r.get('dizzy')}, {r.get('busy')})")
    row(r.get("began") == ["Drilling", 1, True, True], f"segurar na porta põe a furadeira e o prompt some ({r.get('began')})")
    ln = (r.get("lent") or []) + [None] * 7
    five = ["CofraoFuradeira", "CofraoMontanha", "CofraoPilhaNota", "CofraoRelogio", "CofraoSala"]
    six = sorted(five + ["CofraoPilhaOuro"])
    row(ln[0] in ([], {}) and ln[1] == five and ln[2] == six, f"sem golpe o miolo do Blender fica no servidor; começou, vai para as telas já com a furadeira, e o que atrasou vai atrás ({ln[:3]})")
    row(r.get("swapped") == [True, True, True], f"e o cofre, o relógio e a montanha de blocos viram os de verdade ({r.get('swapped')})")
    row(ln[3] == six and ln[4] in ([], {}) and ln[5] == six and ln[6] in ([], {}) and r.get("kept") == [7, 3],
        f"fechou, as cópias saem; no golpe seguinte voltam, e o que acaba no meio também não deixa nenhuma ({ln[3:7]}, {r.get('kept')})")
    row(near(r.get("cold"), 0, 0.2), f"ESFRIAR no verde não atrapalha ({r.get('cold')})")
    row(r.get("notice") == [False, True, False, False, True, False],
        f"os robôs percebem quem fura, não ligam para quem só passeia, e pegam quem carrega no saguão, não na praça ({r.get('notice')})")
    row(r.get("angry") is True and r.get("mad") == "Angry", f"perseguindo, a tela fica brava ({r.get('mad')})")
    row(r.get("hurt") is True and r.get("stamina") == 100 - num("Damage"), f"o golpe do robô tira fôlego ({r.get('stamina')})")
    row(r.get("hits") == 3 and r.get("denied") == "Denied", f"três tacadas de alumínio e a tela diz cartão recusado ({r.get('hits')}, {r.get('denied')})")
    row(near(r.get("downSecs"), down, 1.0), f"ele reinicia em {down:g} s ({r.get('downSecs')})")
    h = r.get("help") or [0, 0]
    row(h[0] == 2 and near(h[1], 1.5, 0.01), f"mais uma pessoa na porta: uma vez e meia ({h})")
    row(r.get("helpers") == [4, 2.5, 1, 1, 0], f"a conta recém-criada e quem não tem a arma também furam, e ouvem uma vez o que vai faltar ({r.get('helpers')})")
    row(r.get("coolFar") is True and near((r.get("cool") or [1])[0], 0, 0.02), f"ESFRIAR vale para quem está na porta, e só ({r.get('coolFar')}, {r.get('cool')})")
    row(r.get("boiled") is True and near(r.get("boilSecs"), boil + 0.25, 0.5) and r.get("stallRate") == 0 and r.get("stallCool") is True,
        f"sem esfriar ela ferve em {boil:g} s e engasga ({r.get('boilSecs')})")
    row(near(r.get("stallSecs"), stall, 0.4) and r.get("stallKept") is True, f"o engasgo dura {stall:g} s e não perde o que já furou ({r.get('stallSecs')})")
    row(r.get("alone") == [0, 1, 1], f"sem ninguém ela para e avisa quem saiu ({r.get('alone')})")
    k = r.get("back") or [False, 1]
    row(k[0] is True and 0 <= k[1] < 0.05, f"voltando, continua de onde estava ({k})")
    row(13 < r.get("drillSecs", 0) < drill + 8, f"furou em {r.get('drillSecs')} s, com ajuda, uma fervida e um sumiço")
    row(r.get("opening") == ["Opening", 1, True, True, True] and r.get("calm") == 0, f"a porta começa a abrir: alarme e sirene, e na cena ninguém apanha ({r.get('opening')}, {r.get('calm')})")
    row(near(r.get("sceneSecs"), scene, 0.3), f"a cena da porta dura {scene:g} s ({r.get('sceneSecs')})")
    row(r.get("open") == [False, True, True, 0, True], f"aberta: o vão livre, a folha virou parede, as pilhas de cada um no lugar ({r.get('open')})")
    row(r.get("one") == [30000, "shop", "Cofrao", 30000], f"a primeira pilha vira malote ({r.get('one')})")
    row(r.get("all") == [full, full, True, full], f"as 14 somam o golpe cheio no mesmo malote ({r.get('all')})")
    s = r.get("sizes") or [1, 1]
    row(s[1] > 1.35 * s[0] > 0, f"o malote cresce ({s})")
    row(r.get("heists") == 1 and (r.get("robbed") or {}).get("shopId") == "Cofrao", f"conta um golpe só ({r.get('heists')}, {r.get('robbed')})")
    row(r.get("askFar") is True and r.get("ask") == 30000 and r.get("junk") == 30000, f"pedido da tela: de perto vale uma vez; de longe ou torto, nada ({r.get('askFar')}, {r.get('ask')}, {r.get('junk')})")
    row(r.get("other") == [60, 1, 0], f"com outro malote nas costas não pega, e é avisado uma vez ({r.get('other')})")
    x = r.get("barred") or {}
    row(x.get("bags") is False and x.get("counted") is False and x.get("masks") == [0, 0] and x.get("why") == ["COFRAO_TUTORIAL", "COFRAO_WEAPON"] and x.get("free") is True and x.get("notes") == [1, 1],
        f"mas não levam pilha nenhuma de carona, nem ouvem de novo ({x})")
    row(r.get("floor") == [True, False, 2, 2], f"nem o malote do Banco que outra pessoa derrubou: ele fica no chão e o aviso diz o que falta ({r.get('floor')})")
    row(r.get("rest") == [False, 42000, "Cofrao", True] or r.get("rest") == [False, 30000, "Cofrao", True], f"quem tem a arma pega o que caiu, e leva o que ele valia ({r.get('rest')})")
    row(near(r.get("openSecs"), opened, 0.4) and r.get("closing") == [True, False], f"o cofre fecha em {opened:g} s ({r.get('openSecs')}, {r.get('closing')})")
    t = r.get("tube") or [{}, {}]
    secs = sorted((q or {}).get("Seconds", 0) for q in t)
    row(near(secs[0], 1.6, 0.01) and near(secs[1], 1.95, 0.01) and all(y > 7 for y in r.get("inTube") or [0]), f"quem ficou vai para dentro do tubo, um depois do outro ({secs}, {r.get('inTube')})")
    o = r.get("out") or [{}]
    row(len(o) == 2 and all(near(q.get("x"), 33, 0.6) and q.get("z", 0) < -2 and near(q.get("y"), 8, 0.6) and q.get("free") is True and q.get("note") == 1 and (q.get("vy") or 0) > 20 and (q.get("vz") or 0) < -20 for q in o)
        and r.get("spits") == 2, f"e sai solto pela boca da fachada, para a praça ({o})")
    row(sorted(q.get("bag") or 0 for q in o) == [30000, full] and r.get("path") == [True], "com o malote inteiro, sem nada no caminho do voo")
    row(near(r.get("outside"), 12, 0.6), f"quem estava no saguão fica onde estava ({r.get('outside')})")
    cl = r.get("closed") or [0, 0, 0]
    row(cl[0] == "Closed" and near(cl[1], reopen, 1) and cl[2] is True and r.get("closedNote") == 1, f"trancado: reabre em {reopen:g} s, na placa, no celular e no aviso ({cl})")
    row(r.get("lostIn") == 1 and len(r.get("lostOut") or []) == 1 and r["lostOut"][0] < -10, f"o malote caído lá dentro vai para a praça ({r.get('lostIn')}, {r.get('lostOut')})")
    row(near(r.get("net"), -2.8, 0.5), f"ninguém fica preso: quem aparece lá dentro com a porta trancada sai pelo tubo ({r.get('net')})")
    row(sorted(r.get("logs") or []) == [1, 1, 14] or sorted(r.get("logs") or []) == [1, 14], f"o Analytics recebe quantas pilhas cada um levou ({r.get('logs')})")
    d = r.get("delivered") or {}
    st = r.get("stats") or {}
    row(r.get("before") == 0 and r.get("paid") == full and d.get("amount") == full and d.get("origin") == "Cofrao" and r.get("left") is True and st.get("Robberies") == 1
        and st.get("ShopsRobbed") == {"Cofrao": True} and r.get("parts", 0) >= 8, f"a entrega paga $600.000 uma vez só ({r.get('paid')}, {st}, peças {r.get('parts')})")
    row(r.get("still") == "Closed" and r.get("reopened") == ["Ready", False, 0], f"o relógio de reabrir ({r.get('still')}, {r.get('reopened')})")
    row(r.get("noBar") == ["COFRAO_CROWBAR", 1], f"sem o pé de cabra o bueiro diz do que precisa ({r.get('noBar')})")
    rm = r.get("room") or [0, 0, 0, False]
    row(r.get("bar") is True and r.get("barName") is True and rm[3] is True and near(rm[1], 3, 0.6) and near(r.get("barSecs"), 2, 0.4), f"com ele, sai na salinha em 2 s ({rm}, {r.get('barSecs')})")
    row(r.get("barWait") == "HIDE_WAIT", f"e respira antes de outra viagem ({r.get('barWait')})")
    row(r.get("sneak") == ["Drilling", False] and near(r.get("sneakSecs"), sneak, 0.7), f"quem veio pelo bueiro só é percebido depois de {sneak:g} s ({r.get('sneak')}, {r.get('sneakSecs')})")
    row(r.get("reset") is True and r.get("resetOpen") is True, "saiu do jogo furando: a furadeira espera, vai embora e a porta fica livre")
    fr = r.get("freeAt") or [0, 0, 0]
    want = r.get("street") or [0, 0, 0]
    row(r.get("free") is True and near(fr[0], want[0], 0.6) and near(fr[1], want[1] + 3, 0.6) and near(fr[2], want[2], 0.6), f"de dentro para a rua é livre ({fr})")
    row(r.get("fall") == ["Drilling", 1] and r.get("fallReset") is True and near(r.get("reborn"), -30, 0.6), f"cair furando, ou nascer de novo no meio do tubo, não prende nada ({r.get('fall')}, {r.get('reborn')})")
    row(r.get("quiet") == [0, "Ready"], f"no fim, tudo limpo ({r.get('quiet')})")
    errors = [q for q in result["logs"] if re.search(r"\[(Cofrao|CofraoRobo|Shops|Carry|Swaps|Models|Guards|GuardBody|Escape|Combat)\]", q["text"]) or q["kind"] == "MessageError"]
    row(not errors, f"o Output fica sem erro nem aviso do jogo {[q['text'][:200] for q in errors[:4]]}")
    return lines, bad


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    size = len(script.encode("utf-8"))
    print(f"info  script: {size} bytes de {game_check.SIZE_LIMIT}")
    if size > game_check.SIZE_LIMIT:
        print("FALHOU o script passa do limite do Open Cloud")
        return 1
    result = game_check.run_one("do Banco", script, "180s")
    if result is None:
        return 1
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
