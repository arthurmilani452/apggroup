#!/usr/bin/env python3
"""
Confere a FICHA LIMPA (o renascer, Config.Rebirth) num servidor do Roblox de verdade (Open Cloud, Luau Execution), em três corridas.

    python3 avenida/tools/smoke/renascer_check.py                  # as três
    python3 avenida/tools/smoke/renascer_check.py --servidor       # Rebirth, Bonus, Plots e PlotBuilder de verdade: a troca inteira, a base nova
    python3 avenida/tools/smoke/renascer_check.py --mundo          # GoldLook: as peças no boneco, a fantasia, o esconderijo, o carimbo gigante
    python3 avenida/tools/smoke/renascer_check.py --tela           # a ficha em sete telas, segurar o carimbo, a festa e o botão da BASE
    python3 avenida/tools/smoke/renascer_check.py --dump <a.json>  # também grava a árvore das telas, para o estudo de composição
    python3 avenida/tools/smoke/renascer_check.py --script         # só escreve os scripts

A ficha limpa vai ligada SÓ nesta sessão (no jogo, Config.Rebirth.Enabled = false). O jogador é uma tabela e o Data é um gravador: nenhum DataStore é
tocado; a troca com o Data de verdade em cima de um DataStore de mentira está no tests/rebirth_spec.luau.
Não exercitado: o desenho dos modelos no Roblox, o som, a foto da pessoa (rbxthumb) e um celular de verdade.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import estante_check  # noqa: E402
import game_check  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402

GAME = ("Rebirth", "Bonus", "Plots", "PlotBuilder")
MODELS = os.path.join(os.path.dirname(game_check.SRC), "art", "blender", "out", "models.json")


def server_script():
    texts = dict(game_check.modules(game_check.GAME))
    seen, pending = set(), list(GAME) + ["Registry"]
    while pending:
        name = pending.pop()
        if name not in seen:
            seen.add(name)
            pending.extend(game_check.game_requires(texts[name]))
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list([(n, t) for n, t in sorted(texts.items()) if n in seen]),
        game_check.default_data(), museum_check.HEAD, SERVER,
    ])


def gold_models():
    """GOLD = {modelo = {{nome, x, y, z}}}: as peças de cada modelo de ouro, no lugar delas (só o nome e o centro)."""
    with open(MODELS, encoding="utf-8") as f:
        rows = [r for r in json.load(f) if r["name"].startswith("Ouro")]
    one = lambda r: ", ".join(f'{{ "{n}", {x}, {y}, {z} }}' for n, (x, y, z) in r["part_centers"].items())  # noqa: E731
    return "local GOLD: any = { " + ", ".join(f'{r["name"]} = {{ {one(r)} }}' for r in rows) + " }"


def client_source(name):
    text = screens_check.client_source(name)
    if name == "GoldLook":
        text = screens_check.swap(text, 'require(script.Parent:WaitForChild("FX"))', "_G.Tela.FX", name)
        text = screens_check.swap(text, 'require(script.Parent:WaitForChild("Juice"))', "_G.Tela.Juice", name)
    return text


def world_script():
    game = [(n, t) for n, t in game_check.modules(game_check.GAME) if n in ("Models", "Registry")]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, client_source(n)) for n in ("UISound", "Skin", "UIKit", "Toy", "Juice", "PanelKit", "PanelBits", "ArmPhoto", "JunkShop", "ShineFX", "PrizeWords", "HaulTag", "DeliveryCard", "FriendPanel", "GoldLook")]),
        "local ICONS_WITHOUT_ID = {}", "local WEAPONS = {}", gold_models(), museum_check.HEAD, screens_check.PRELUDE, WORLD,
    ])


SERVER = r"""
local ok, err = xpcall(function()
	local Config = require(Shared.Config)
	local R = Config.Rebirth
	r.off = R.Enabled == false
	R.Enabled = true
	local Rules = require(Shared.RebirthRules)
	local Registry = require(GameFolder.Registry)
	local saves, news, given, pushes, logs = 0, {}, 0, 0, {}
	Registry.Data = { Get = function(p) return p.profile end, Default = defaultData, Save = function() saves += 1 task.wait(0.05) end }
	Registry.RateLimit = { Allow = function() return true end }
	Registry.Remotes = { Rebirth = {}, NotifyAll = function(key, args) table.insert(news, key .. " " .. args.name .. " " .. args.n) end }
	Registry.Combat = { GiveWeapons = function(p) given = 0 for _ in p.profile.Data.Weapons do given += 1 end end }
	Registry.Economy = { Push = function() pushes += 1 end, AttachPrompts = function() end }
	Registry.Analytics = { Log = function(_, name, value) table.insert(logs, name .. "=" .. value) end }
	Registry.Bonus = require(GameFolder.Bonus)
	Registry.Plots = require(GameFolder.Plots)
	Registry.Rebirth = require(GameFolder.Rebirth)
	Registry.Plots.Init()
	Registry.Rebirth.Init()
	local ask = Registry.Remotes.Rebirth.OnServerInvoke
	local attributes = Instance.new("Folder")
	local body = Instance.new("Model")
	local root = Instance.new("Part")
	root.Name, root.Size, root.Anchored, root.Parent = "HumanoidRootPart", Vector3.new(2, 2, 1), true, body
	body.PrimaryPart, body.Parent = root, workspace
	local data = defaultData()
	local top = { Farm = R.Need.Farm, Wallet = R.Price[1] + 777, Vault = 5000, Night = { Money = 40, Away = 100 }, Weapons = { Soco = 1, Chinelo = 3, Pistola = 1 }, Pistons = { Titanio = 2 } }
	for k, v in top do data[k] = v end
	require(Shared.LevelRules).Raise(data) -- a casa, o muro e a esteira do último nível
	data.Trophies = { Items = { Coxinha = 1 }, Paid = {} }
	local tier = data.Treadmill and data.Treadmill.Tier
	data.Stats = data.Stats or {}
	local p = {
		UserId = 901, Name = "Bia", DisplayName = "Bia", Parent = Players, Character = body, profile = { Data = data, CanSave = true, Final = false },
		SetAttribute = function(_, k, v) attributes:SetAttribute(k, v) end, GetAttribute = function(_, k) return attributes:GetAttribute(k) end,
	}
	Registry.Plots.Assign(p)
	Registry.Rebirth.OnLoaded(p)
	r.none = attributes:GetAttribute("Rebirths") == nil and Registry.Bonus.Of(p, "Rob") == 1
	local plot = Registry.Plots.Of(p)
	local home = plot.Anchors.CFrame
	local function parts() local n = 0 for _, d in plot.Built:GetDescendants() do if d:IsA("BasePart") then n += 1 end end return n end
	local big, old = parts(), plot.Built
	-- 1) de fora da base, com roubo na mão, sem começo, solto cedo: nada muda
	root.CFrame = home * CFrame.new(0, 3, 400)
	r.far = { ask(p, "Start") }
	root.CFrame = home * CFrame.new(0, 4, 20)
	body:SetAttribute("Carrying", 1)
	r.carry = { ask(p, "Start") }
	body:SetAttribute("Carrying", nil)
	r.loose = { ask(p, "Stamp") }
	r.odd = { ask(p, "Zerar") }
	local first = { ask(p, "Start") }
	task.wait(0.4)
	r.early = { first[1], ask(p, "Stamp") }
	r.same = data.House == 4 and data.Farm == R.Need.Farm and data.Wallet == R.Price[1] + 777 and plot.Built == old and saves == 0 and #news == 0
	-- 2) segurou até o fim: a ficha nova inteira, a base pequena, a pessoa na frente dela, as armas, o ouro e o bônus
	r.start = { ask(p, "Start") }
	task.wait(R.Hold)
	r.done = { ask(p, "Stamp") }
	local locks = 0
	for _, n in data.Pistons do locks += n end
	r.fresh = { data.House, data.Fence, data.Farm, data.Wallet, data.Vault, data.Night.Money, locks, given }
	r.kept = data.Trophies.Items.Coxinha == 1 and (data.Treadmill == nil or data.Treadmill.Tier == tier)
	r.count = { data.Rebirth.Count, data.Rebirth.Left, attributes:GetAttribute("Rebirths") }
	r.base = { big, parts(), plot.Built ~= old }
	local spawn = plot.Anchors.Spawn.WorldPosition
	r.home = (root.Position - spawn).Magnitude
	r.bonus = { Registry.Bonus.Of(p, "Rob"), Registry.Bonus.Of(p, "Farm"), Registry.Bonus.Pay(p, "Rob", 100) }
	task.wait(0.2)
	r.after = { saves, table.concat(news, " | "), pushes, table.concat(logs, " ") }
	-- 3) de novo, na hora: falta tudo outra vez
	r.again = { ask(p, "Start") }
	-- 4) a última: vira lenda, e não tem mais
	for k, v in top do data[k] = v end
	data.Weapons = { Soco = 1 }
	data.Rebirth.Count = R.Max - 1
	data.Wallet = R.Price[R.Max]
	ask(p, "Start")
	task.wait(R.Hold)
	r.last = { ask(p, "Stamp") }
	r.legend = { news[#news], attributes:GetAttribute("Rebirths"), Registry.Bonus.Of(p, "Farm") }
	for k, v in top do data[k] = v end
	data.Wallet = 1e9
	r.max = { ask(p, "Start") }
	-- 5) desligada: nem o bônus, nem a tela, nem o pedido
	R.Enabled = false
	r.disabled = { Registry.Rebirth.State(p) == nil, Registry.Bonus.Of(p, "Rob"), ask(p, "Start") }
	Registry.Rebirth.OnLoaded(p)
	r.plain = attributes:GetAttribute("Rebirths") == nil
	Registry.Plots.Release(p)
	body:Destroy()
end, function(e) return debug.traceback(tostring(e), 2) end)
r.err = if ok then nil else tostring(err)
task.wait(0.2)
return HttpService:JSONEncode(out)
"""

WORLD = r"""
local ok, err = xpcall(function()
	local R = Config.Rebirth
	local L = R.Look
	Locale.Set("pt")
	local sounds, puffs, shakes, withModels = {}, 0, 0, true
	local store = Instance.new("Folder")
	store.Name, store.Parent = "Enfeites", workspace
	_G.Tela.Juice = { Shake = function() shakes += 1 end }
	_G.Tela.FX = {
		Sound = function(name) table.insert(sounds, name) end,
		Puff = function(_, kind) assert(kind.Texture and kind.Life and kind.Count and kind.Spread, "o sopro sem receita") puffs += 1 end,
		Folder = function() return store end,
		Block = function(parent, size, color) local p = Instance.new("Part") p.Anchored, p.CanCollide, p.Size, p.Color, p.Parent = true, false, size, Color3.fromRGB(table.unpack(color)), parent return p end,
		Prop = function(name)
			if not withModels then return nil end
			local m = Instance.new("Model")
			m.Name = name
			for _, row in GOLD[name] do
				local p = Instance.new("Part")
				p.Name, p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.Size = row[1], true, false, false, false, Vector3.one * 0.2
				p.CFrame, p.Transparency, p.Parent = CFrame.new(row[2], row[3], row[4]), if row[1] == "Pivot" then 1 else 0, m
			end
			m.WorldPivot = CFrame.identity
			return m
		end,
	}
	-- um boneco de blocos: o R15 (com a escala que se quiser) ou o antigo
	local R15 = { HumanoidRootPart = { 2, 2, 1, 0 }, UpperTorso = { 2, 1.6, 1, 0.2 }, LowerTorso = { 2, 0.4, 1, -0.8 }, Head = { 1.2, 1.2, 1.2, 1.6 }, LeftFoot = { 1, 0.3, 1, -2.85, -0.5 }, RightFoot = { 1, 0.3, 1, -2.85, 0.5 } }
	local ROLD = { HumanoidRootPart = { 2, 2, 1, 0 }, Torso = { 2, 2, 1, 0 }, Head = { 2, 1, 1, 1.5 }, ["Left Leg"] = { 1, 2, 1, -2, -0.5 }, ["Right Leg"] = { 1, 2, 1, -2, 0.5 } }
	local list = {}
	local function person(id, at, count, limbs, k)
		local attributes_, body_ = Instance.new("Folder"), Instance.new("Model")
		body_.Name = "Boneco" .. id
		for name, row in limbs or R15 do
			local part = Instance.new("Part")
			part.Name, part.Anchored, part.Size = name, true, Vector3.new(row[1], row[2], row[3]) * (k or 1)
			part.CFrame, part.Parent = at * CFrame.new((row[5] or 0) * (k or 1), row[4] * (k or 1), 0), body_
		end
		local human = Instance.new("Humanoid")
		human.HipHeight, human.Parent = 2, body_
		body_.Parent = workspace
		local who
		who = { UserId = id, Name = "P" .. id, DisplayName = "P" .. id, Character = body_, GetAttribute = function(_, key) return attributes_:GetAttribute(key) end, SetAttribute = function(_, key, v) attributes_:SetAttribute(key, v) end }
		who:SetAttribute("Rebirths", if count > 0 then count else nil)
		table.insert(list, who)
		return who
	end
	_G.Tela.Players.GetPlayers = function() return list end
	body:Destroy()
	local base = CFrame.new(0, 10, 0)
	local eye = Vector3.new(0, 14, 24)
	player.FindFirstChildOfClass = function() return playerGui end
	local camera = Instance.new("Camera")
	workspace.CurrentCamera = camera
	camera.CFrame = CFrame.lookAt(eye, base.Position)
	R.Enabled = true
	local Gold = require(Client.GoldLook)
	local function folder(who) return who.Character:FindFirstChild("OuroFicha") end
	local function pieces(who) local n, set = 0, {} for _, p in folder(who):GetChildren() do n += 1 set[p.Name] = true end return n, set end
	local want = {}
	for i = 1, R.Max do want[i] = (want[i - 1] or 0) for _, spec in R.Pieces[i] do want[i] += #GOLD[spec.Model] - 1 end end

	-- 1) uma peça a mais por vez, soldada, sem pesar nem bater em nada
	local people = {}
	for i = 0, R.Max do people[i] = person(100 + i, base * CFrame.new(i * 5 - 12, 0, 0), i) end
	Gold.Scan(eye)
	r.none = folder(people[0]) == nil
	r.pieces = {}
	r.free, r.near = true, true
	for i = 1, R.Max do
		r.pieces[i] = pieces(people[i]) == want[i]
		for _, p in folder(people[i]):GetChildren() do
			local weld = p:FindFirstChildOfClass("Weld")
			if p.Anchored or p.CanCollide or p.CanQuery or p.CanTouch or not p.Massless or not weld or weld.Part1 ~= p then r.free = false end
			if weld and (weld.C0.Position).Magnitude > 2.4 then r.near = false end
		end
	end
	-- o lugar de cada uma: o ponto da peça no membro (o centro do modelo cai a menos de meio stud dele), e o caramelo no ombro esquerdo
	local legend = people[R.Max]
	local where = {}
	for _, p in folder(legend):GetChildren() do local w = p:FindFirstChildOfClass("Weld") where[w.Part0.Name] = (where[w.Part0.Name] or 0) + 1 if p.Name == "Cao_FFC53D_Metal" then r.dog = { w.Part0.Name, w.C0.X, w.C0.Y } end end
	r.where = where
	r.first = folder(legend)
	Gold.Scan(eye)
	r.steady = folder(legend) == r.first and r.first ~= nil
	r.first = nil
	r.shine = folder(legend):FindFirstChild("Brilho", true) ~= nil

	-- 2) some com o membro (esconderijo) e volta
	for _, d in legend.Character:GetDescendants() do if d:IsA("BasePart") then d.Transparency = 1 end end
	legend.Character.Head.Transparency = 0
	task.wait()
	local glass, chain = 1, 1
	for _, p in folder(legend):GetChildren() do local part = p:FindFirstChildOfClass("Weld").Part0.Name if part == "Head" then glass = math.min(glass, p.Transparency) elseif part == "UpperTorso" then chain = math.min(chain, p.Transparency) end end
	r.hides = { glass, chain }
	for _, d in legend.Character:GetChildren() do if d:IsA("BasePart") then d.Transparency = 0 end end
	task.wait()
	chain = 1
	for _, p in folder(legend):GetChildren() do if p:FindFirstChildOfClass("Weld").Part0.Name == "UpperTorso" then chain = math.min(chain, p.Transparency) end end
	r.back = chain
	-- 3) a fantasia da loja: a peça dela vence na cabeça, na cintura e no pé; o cordão e o cachorro ficam; sem ela, tudo volta
	local costume = Instance.new("Folder")
	costume.Name = "Fantasia"
	for _, name in { "Head", "UpperTorso", "LowerTorso", "LeftFoot", "RightFoot" } do
		local p, w = Instance.new("Part"), Instance.new("Weld")
		p.Anchored, p.CanCollide = false, false
		w.Part0, w.Part1, w.Parent, p.Parent = legend.Character[name], p, p, costume
	end
	costume.Parent = legend.Character
	Gold.Scan(eye)
	where = {}
	for _, p in folder(legend):GetChildren() do where[p:FindFirstChildOfClass("Weld").Part0.Name] = true end
	r.costume = where
	costume:Destroy()
	Gold.Scan(eye)
	r.undressed = pieces(legend) == want[R.Max]
	-- 4) o boneco grande e o antigo
	local giant, old = person(201, base * CFrame.new(0, 0, -8), 5, R15, 1.5), person(202, base * CFrame.new(6, 0, -8), 5, ROLD)
	Gold.Scan(eye)
	local far = 0
	for _, p in folder(giant):GetChildren() do far = math.max(far, p:FindFirstChildOfClass("Weld").C0.Position.Magnitude) end
	r.giant = { pieces(giant) == want[R.Max], far }
	r.old = pieces(old) == want[R.Max]
	-- 5) longe não; no máximo Max; celular fraco: LowMax; quem sai some
	Gold.Scan(eye + Vector3.new(0, 0, 500))
	local n = 0
	for _, who in list do if folder(who) then n += 1 end end
	r.far = n
	for i = 1, 6 do person(300 + i, base * CFrame.new(i * 3, 0, -20), 1) end
	Gold.Scan(eye)
	n = 0
	for _, who in list do if folder(who) then n += 1 end end
	player:SetAttribute("LowGfx", true)
	Gold.Scan(eye)
	local m = 0
	for _, who in list do if folder(who) then m += 1 end end
	player:SetAttribute("LowGfx", nil)
	r.limit = { n, m }
	-- 6) sem os modelos: as formas simples, uma por peça
	withModels = false
	for _, who in list do who.Character:Destroy() end
	table.clear(list)
	local plain = person(401, base, 5)
	Gold.Scan(eye)
	r.plain = pieces(plain)
	withModels = true

	-- 7) alguém limpa a ficha: o carimbo cai, a peça aparece com ele em baixo, o FICHA LIMPA fica no chão, e tudo some
	table.clear(sounds) puffs = 0
	local lucky = person(402, base * CFrame.new(6, 0, 0), 1)
	Gold.Scan(eye)
	r.before = pieces(lucky) == want[1]
	local start = os.clock()
	lucky:SetAttribute("Rebirths", 2)
	Gold.Scan(eye)
	r.waits = pieces(lucky) == want[1]
	local high, low, seen, dressedAt, inkAt = -1e9, 1e9, false, nil, nil
	local floor = lucky.Character.HumanoidRootPart.Position.Y - 3
	local S = L.Stamp
	while os.clock() - start < S.Settle + S.Fall + S.Stay + S.Rise + 1 do
		local stamp = store:FindFirstChild("OuroCarimbo")
		if stamp then
			seen = true
			local y = stamp:GetPivot().Position.Y - floor
			high, low = math.max(high, y), math.min(low, y)
			r.scale = stamp:GetScale()
		end
		if not dressedAt and pieces(lucky) == want[2] then dressedAt = os.clock() - start end
		if not inkAt and store:FindFirstChild("FichaLimpa") then inkAt = os.clock() - start r.ink = store.FichaLimpa.Ink.Mark.Text.Text end
		task.wait()
	end
	r.drop = { seen, high, low, dressedAt or -1, inkAt or -1, store:FindFirstChild("OuroCarimbo") == nil }
	r.time = S.Settle + S.Fall
	r.party = { table.concat(sounds, " "), puffs, shakes }
	task.wait(S.Print)
	r.clean = #store:GetChildren()
	-- 8) menos movimento: nada cai, a peça aparece
	player:SetAttribute("LessMotion", true)
	table.clear(sounds)
	lucky:SetAttribute("Rebirths", 3)
	Gold.Scan(eye)
	task.wait(S.Settle + 0.3)
	r.calm = pieces(lucky) == want[3] and #store:GetChildren() == 0 and #sounds == 0
	player:SetAttribute("LessMotion", nil)
	-- 9) na própria tela: primeiro a festa do painel, depois o carimbo no mundo
	player.Character = lucky.Character
	list[2] = player
	player:SetAttribute("Rebirths", 3)
	Gold.Scan(eye)
	Gold.Scan(eye)
	local panel = Instance.new("Frame")
	panel.Name, panel.Parent = "RebirthPanel", playerGui
	player:SetAttribute("Rebirths", 4)
	Gold.Scan(eye)
	task.wait(1)
	r.holds = store:FindFirstChild("OuroCarimbo") == nil and pieces(player) == want[3]
	panel:Destroy()
	task.wait(S.Settle + S.Fall + 0.4)
	r.mine = pieces(player) == want[4] and store:FindFirstChild("OuroCarimbo") ~= nil
	-- 10) desligada: nada, nem para quem tem o atributo
	task.wait(S.Stay + S.Rise)
	R.Enabled = false
	Gold.Scan(eye)
	r.off = folder(plain) == nil and folder(player) == nil
end, function(e) return debug.traceback(tostring(e), 2) end)
r.err = if ok then nil else tostring(err)
task.wait(0.2)
return HttpService:JSONEncode(out)
"""

SCREEN = r"""
local ok, err = xpcall(function()
	local R = Config.Rebirth
	R.Enabled = true
	local Panel, Rules, Trophies = require(Client.RebirthPanel), require(Shared.RebirthRules), require(Shared.TrophyRules)
	local items = {}
	for _, one in Trophies.List do if one.Zone <= 3 then items[one.Item] = 1 end end
	local relics = Trophies.Encode(items)
	local function state(count, over)
		local s = snapshot({ House = 4, Fence = 8, Farm = R.Need.Farm, Wallet = (R.Price[count + 1] or 0) + 250000, Rebirth = { Count = count }, Trophies = relics })
		for k, v in over or {} do s[k] = v end
		return s
	end
	local missing = state(0, { Farm = 7, Wallet = 420000 })
	local asks, reply = {}, function() return true end
	_G.Tela.Rebirth = { InvokeServer = function(_, what) table.insert(asks, what) return reply(what) end }
	local function closed() return find("RebirthPanelScrim") == nil end
	local function text(name) local o = find(name) return o and o.Text end
	Locale.Set("pt")

	-- 1) desligada, o painel da BASE é o de hoje; ligada, ganha o carimbo, que abre a ficha
	local Base = require(Client.BasePanel)
	Base.Open(snapshot())
	task.wait(0.3)
	r.hidden = find("Rebirth") == nil
	Panel.Open(snapshot())
	r.nothing = closed()
	PanelKit.CloseCurrent()
	settle()
	Base.Open(state(0))
	task.wait(0.3)
	r.button = find("Rebirth") ~= nil and find("Rebirth").Size.X.Offset
	tap("Rebirth")
	settle()
	r.opened = not closed()
	-- 2) o que vai, o que fica e o que ganha
	local function names(card) local t = {} for _, c in find(card):GetChildren() do if c:FindFirstChild("Name", false) and c:FindFirstChild("Name"):IsA("TextLabel") then table.insert(t, c.Name) end end table.sort(t) return table.concat(t, " ") end
	r.lists = { names("Lose"), names("Keep") }
	r.gain = { find("Gain").Piece.Text, find("Gain").Times.Text, find("Foot").Note.Text, find("Foot").Bar.Visible, find("Farm").Parent.Name }
	r.crossed = #(function() local t = {} for _, d in find("Lose"):GetDescendants() do if d.Name == "Pen" then table.insert(t, d) end end return t end)()
	-- 3) encostou e soltou: desiste, sem carimbar
	table.clear(toasts)
	task.spawn(Panel.Hold, true)
	task.wait(0.5)
	local bar = find("Foot").Bar
	r.filling = { bar.Word.Text, bar.Room.Fill.Size.X.Scale }
	Panel.Hold(false)
	r.dropped = { table.concat(asks, " "), toasts[1], bar.Word.Text, bar.Room.Fill.Visible }
	task.wait(R.Hold)
	r.dropped[5] = table.concat(asks, " ")
	-- 4) o servidor não deixa começar
	table.clear(asks) table.clear(toasts)
	reply = function() return false, "REBIRTH_CARRY" end
	task.spawn(Panel.Hold, true)
	task.wait(0.4)
	r.refused = { table.concat(asks, " "), toasts[1], bar.Word.Text }
	-- 5) recusou no fim: volta ao começo e dá para tentar de novo
	table.clear(asks) table.clear(toasts)
	reply = function(what) return what == "Start", if what == "Start" then nil else "REBIRTH_HOLD" end
	task.spawn(Panel.Hold, true)
	task.wait(R.Hold + 0.3)
	r.late = { table.concat(asks, " "), toasts[1], not closed(), bar.Word.Text }
	-- 6) com o Enter, até o fim: um carimbo só, a festa e fecha sozinha
	table.clear(asks) table.clear(toasts)
	reply = function(what) return true, nil, if what == "Stamp" then 1 else nil end
	view = Vector2.new(1280, 720)
	local function wait(name) -- a foto demora: espera a coisa, não o relógio
		local limit = os.clock() + 6
		while os.clock() < limit do
			local o = find(name)
			if o and o.Visible then return o end
			task.wait()
		end
		return nil
	end
	task.spawn(binds.AvenidaRebirthHold, nil, Enum.UserInputState.Begin) -- no jogo cada tecla já vem numa linha só dela
	task.wait(R.Hold * 0.7)
	shot("pc_segurando")
	r.mark = wait("Ink") ~= nil -- a marca de tinta do carimbo na folha
	shot("pc_carimbo")
	task.wait(0.5) -- o carimbo já subiu: a marca sozinha na folha
	shot("pc_carimbado")
	local prize = wait("Prize")
	r.prize = prize and { prize.Piece.Text, prize.Times.Text }
	task.wait(0.35)
	shot("pc_premio")
	task.spawn(Panel.Hold, true)
	task.wait(3)
	r.once = { table.concat(asks, " "), closed(), binds.AvenidaRebirthHold == nil }
	settle()
	-- 7) falta coisa: sem barra, com o que falta; a compra feita com a ficha aberta aparece na hora
	table.clear(asks)
	Panel.Open(missing)
	settle()
	task.spawn(Panel.Hold, true)
	task.wait(0.2)
	local foot = find("Foot")
	r.missing = { foot.Note.Text, foot.Bar.Visible, foot:FindFirstChild("House") == nil and foot:FindFirstChild("Fence") == nil, foot.Farm.Text.Text, foot.Wallet.Text.Text, #asks }
	Panel.Update(state(0))
	r.became = { foot.Note.Text, foot.Bar.Visible, foot.Farm.Visible }
	PanelKit.CloseCurrent()
	settle()
	Panel.Update(state(0))
	-- 8) a lenda: só a glória
	Panel.Open(state(R.Max))
	settle()
	r.legend = { find("Gain").Piece.Text, find("Gain").Times.Text, find("Foot").Visible, find("Lose").Visible, #asks }
	PanelKit.CloseCurrent()
	settle()
	-- 9) as fotos
	local VIEWS = { pc = { 1280, 720, "pt" }, pc_en = { 1280, 720, "en" }, celular = { 750, 381, "pt" }, celular_en = { 750, 381, "en" }, empe = { 390, 844, "pt" }, empe_en = { 390, 844, "en" }, tablet = { 1375, 1032, "pt" } }
	out.fit = {}
	for name, v in VIEWS do
		view = Vector2.new(v[1], v[2])
		Locale.Set(v[3])
		for _, one in { { "falta", missing }, { "pronta", state(if name == "tablet" then 3 else 0) }, { "lenda", state(R.Max) } } do
			if one[1] == "pronta" or string.find(name, "_en") == nil and (one[1] == "falta" or name == "pc" or name == "empe") then
				Panel.Open(one[2])
				task.wait(1.3)
				shot(name .. "_" .. one[1])
				if one[1] == "pronta" then
					local f = find("Foot").Bar
					out.fit[name] = { f.Size.X.Offset, f.Size.Y.Offset, find("Money").Size.X.Offset, find("Gain").Size.X.Offset, find("Gain").Size.Y.Offset }
				end
				PanelKit.CloseCurrent()
				settle()
			end
		end
	end
	Locale.Set("pt")
	for _, s in { { "base", 1280, 720 }, { "celular_base", 750, 381 }, { "empe_base", 390, 844 } } do
		view = Vector2.new(s[2], s[3])
		Base.Open(state(0))
		task.wait(0.9)
		shot(s[1])
		PanelKit.CloseCurrent()
		settle()
	end
	r.left = #panels:GetChildren()
end, function(e) return debug.traceback(tostring(e), 2) end)
r.err = if ok then nil else tostring(err)
task.wait(0.2)
return HttpService:JSONEncode(out)
"""


def check_server(result):
    lines, bad, row = estante_check.rows("servidor")
    r = result["r"]
    get = r.get
    row(not get("err"), f"tudo roda sem erro {get('err') or ''}")
    row(get("off") is True, "no jogo ela está DESLIGADA (só esta sessão ligou)")
    row(get("none") is True, "quem nunca limpou não tem ouro nem bônus")
    row(get("far") == [False, "GO_HOME"] and get("carry") == [False, "REBIRTH_CARRY"] and get("loose") == [False, "REBIRTH_HOLD"] and get("odd") == [False, "REBIRTH_NOT_NOW"],
        f"de fora da base, com malote, sem segurar ou com pedido estranho: não ({get('far')}, {get('carry')}, {get('loose')}, {get('odd')})")
    row(get("early") == [True, False, "REBIRTH_HOLD"] and get("same") is True, f"soltou cedo: nada mudou no save, na base nem no Output ({get('early')})")
    row(get("start") == [True] and get("done") == [True, None, 1], f"segurou os 2 s: carimbou ({get('done')})")
    fresh = get("fresh") or []
    row(fresh == [1, 0, 1, 0, 0, 0, 0, 1], f"casa 1, sem cercado, máquina 1, dinheiro, cofre e cofre da noite vazios, nenhuma trava e só o soco ({fresh})")
    row(get("kept") is True, "a estante e a esteira ficam")
    row((get("count") or [0])[0] == 1 and (get("count") or [0, 0, 0])[2] == 1, f"a conta, o que ficou para trás (ranking) e o atributo que todos veem ({get('count')})")
    b = get("base") or [0, 0, False]
    row(b[1] < b[0] and b[2] is True and (get("home") if get("home") is not None else 99) < 8, f"a base foi refeita ({b[0]} para {b[1]} peças) e a pessoa está na frente dela (a {round(get('home') or 99, 1)} studs da entrada)")
    row(get("bonus") == [1.25, 1.25, 125], f"rende 1,25x no roubo e na máquina ({get('bonus')})")
    after = get("after") or []
    row(after[:1] == [1] and after[1] == "REBIRTH_NEWS Bia 1" and after[2] >= 1 and after[3] == "ficha_limpa=1", f"grava uma vez, avisa o servidor inteiro, manda o State e conta no Analytics ({after})")
    row((get("again") or [True])[0] is False, f"logo em seguida: falta tudo de novo ({get('again')})")
    row(get("last") == [True, None, 5] and get("legend") == ["REBIRTH_NEWS_LAST Bia 5", 5, 2.25] and get("max") == [False, "REBIRTH_MAX"], f"a quinta vira lenda, 2,25x, e acabou ({get('legend')}, {get('max')})")
    row(get("disabled") == [True, 1, False, "REBIRTH_OFF"] and get("plain") is True, f"desligada: sem bônus, sem tela, sem pedido e sem ouro ({get('disabled')})")
    row(not result["logs"], f"o Output fica sem erro nem aviso {result['logs'][:3]}")
    return lines, bad[0]


def check_world(result):
    lines, bad, row = estante_check.rows("mundo")
    r = result["r"]
    get = r.get
    row(not get("err"), f"tudo roda sem erro {get('err') or ''}")
    row(get("none") is True and get("pieces") == [True] * 5, f"uma peça a mais por vez; quem não limpou não tem nada ({get('pieces')})")
    row(get("free") is True and get("near") is True, "soldadas no boneco, sem peso, sem bater nem atrapalhar clique")
    where = get("where") or {}
    row(set(where) == {"UpperTorso", "LowerTorso", "Head", "LeftFoot", "RightFoot"}, f"cada uma no membro dela ({where})")
    dog = get("dog") or ["", 0, 0]
    row(dog[0] == "UpperTorso" and -1.5 < dog[1] < -0.6 and dog[2] > 0.8, f"o caramelo sentado no ombro esquerdo ({dog})")
    row(get("steady") is True and get("shine") is True, "não refaz à toa; o brilho está lá")
    row(get("hides") == [0, 1] and get("back") == 0, f"escondida no bueiro, o ouro some junto com cada membro e volta ({get('hides')})")
    c = get("costume") or {}
    row(set(c) == {"UpperTorso"} and get("undressed") is True, f"com fantasia da loja só ficam o cordão e o caramelo; sem ela, tudo volta ({sorted(c)})")
    giant = get("giant") or [False, 0]
    row(giant[0] is True and 1.2 < giant[1] < 3.8 and get("old") is True, f"cresce com o boneco grande e serve no boneco antigo ({giant})")
    row(get("far") == 0 and get("limit") == [8, 3], f"longe, nada; no máximo 8 de uma vez e 3 com gráficos leves ({get('limit')})")
    row(get("plain") == 16, f"sem os modelos, formas simples ({get('plain')} peças)")
    row(get("before") is True and get("waits") is True, "a peça nova espera o carimbo")
    d = get("drop") or [False, 0, 9, 9, 9, False]
    row(d[0] is True and d[1] > 45 and abs(d[2]) < 0.6 and abs(d[3] - (get("time") or 0)) < 0.35 and abs(d[4] - d[3]) < 0.25 and d[5] is True and abs((get("scale") or 0) - 3.4) < 0.01,
        f"o carimbo gigante cai de {round(d[1])} studs até o chão, a peça aparece no baque ({round(d[3], 2)} s) e ele vai embora")
    row(get("ink") == "FICHA LIMPA" and get("clean") == 0, "o FICHA LIMPA fica carimbado no chão e depois some")
    party = get("party") or ["", 0, 0]
    row(party[0] == "Hit_Guard Legendary" and party[1] == 7 and party[2] == 1, f"baque, poeira, tremida e brilho ({party})")
    row(get("calm") is True, "menos movimento: nada cai, a peça só aparece")
    row(get("holds") is True and get("mine") is True, "na própria tela o carimbo espera a festa do painel acabar")
    row(get("off") is True, "desligada: ninguém tem ouro, nem com o atributo")
    row(not result["logs"], f"o Output fica sem erro nem aviso {result['logs'][:3]}")
    return lines, bad[0]


def check_screen(result):
    lines, bad, row = estante_check.rows("tela")
    r = result["r"]
    get = r.get
    row(not get("err"), f"tudo monta sem erro {get('err') or ''}")
    row(get("hidden") is True and get("nothing") is True, "desligada, o painel da BASE é o de hoje e a ficha não abre")
    row(get("button") == 84 and get("opened") is True, f"ligada, o carimbo no telhado da BASE abre a ficha ({get('button')} px)")
    row(get("lists") == ["Farm Fence House Money Pistons Weapons", "Missions Ranking Robux Shelf Treadmill"] and get("crossed") == 12, f"o que vai (riscado) e o que fica ({get('lists')})")
    gain = get("gain") or []
    row(gain[:4] == ["CORDÃO DO PASTEL", "DINHEIRO x1,25", "Taxa do cartório: $1M", True], f"o que ganha e quanto custa ({gain})")
    f = get("filling") or ["", 0]
    row(f[0] == "NÃO SOLTA!" and 0.15 < f[1] < 0.45, f"segurando, a barra enche ({f})")
    row(get("dropped") == ["Start", "Segura até o carimbo bater!", "SEGURA PRA CARIMBAR", False, "Start"], f"soltou antes: desiste, sem carimbar ({get('dropped')})")
    row(get("refused") == ["Start", "Entrega o malote primeiro!", "SEGURA PRA CARIMBAR"], f"o servidor não deixou começar: para na hora e diz por quê ({get('refused')})")
    row(get("late") == ["Start Stamp", "Segura até o carimbo bater!", True, "SEGURA PRA CARIMBAR"], f"recusado no fim: volta ao começo ({get('late')})")
    row(get("mark") is True and get("prize") == ["CORDÃO DO PASTEL", "DINHEIRO x1,25"] and get("once") == ["Start Stamp", True, True], f"até o fim, com o Enter: um carimbo só, a festa e fecha sozinha ({get('prize')}, {get('once')})")
    m = get("missing") or []
    row(m == ["Antes, tudo no máximo:", False, True, "7/30", "$420K/$1M", 0], f"falta coisa: mostra quanto (a base num número só), e segurar não faz nada ({m})")
    row(get("became") == ["Taxa do cartório: $1M", True, False], f"comprou o que faltava com a ficha aberta: a barra aparece ({get('became')})")
    row(get("legend") == ["LENDA DA AVENIDA", "DINHEIRO x2,25", False, False, 0], f"a lenda: só a glória ({get('legend')})")
    fit = result.get("fit") or {}
    row(len(fit) == 7 and all(v[0] >= 300 and v[1] >= 70 and v[2] >= 44 and v[4] >= 100 for v in fit.values()), f"as sete telas: a barra do tamanho do dedo ({fit})")
    row(get("left") == 0, "nada sobra na tela")
    sliced, tight = screens_check.skin_fit(result.get("shots") or {})
    row(sliced > 60 and not tight, f"as bordas do kit cabem em tudo ({sliced} imagens; apertadas: {tight[:6]})")
    row(not result["logs"], f"o Output fica sem erro nem aviso {result['logs'][:3]}")
    return lines, bad[0]


def main():
    parts = [("do servidor", server_script, check_server, "--servidor"), ("do mundo", world_script, check_world, "--mundo"),
             ("da tela", lambda: screens_check.build_script(SCREEN), check_screen, "--tela")]
    return estante_check.run(parts)


if __name__ == "__main__":
    sys.exit(main())
