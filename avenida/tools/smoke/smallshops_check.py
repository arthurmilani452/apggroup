#!/usr/bin/env python3
"""
Confere as lojinhas (todas as do Config.SmallShops, as duas de cada zona e a Moeda Forte) num servidor do Roblox de verdade (Open Cloud, Luau Execution).

    python3 avenida/tools/smoke/smallshops_check.py            # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/smallshops_check.py --script   # só imprime o script Luau que seria enviado

O molde do museum_check: os módulos de verdade de avenida/src no lugar dos do lugar publicado, as lojinhas montadas pelo gerador de agora
(builder/small_shops.py) e jogadores falsos (tabela com UserId e um corpo R15 ancorado). O roubo corre inteiro pelo código do jogo: o
começo, o soltar e o fim do E (as funções que os prompts do Shops e do Loot chamam), o alarme, o malote, o estoque da rodada, a espera, a
entrega e a Police (que loja está com alarme). Em cada uma: o caixa roubado até a entrega, todos os itens da vitrine levados, o caixa que esgota e
fecha a loja, e a rodada que vira e abre de novo. Quantas lojas, quantos itens, o preço e a espera saem do Config e do gerador. O Triggered de um prompt não se dispara de script: o roteiro ganha uma porta para essas três
funções, só no texto enviado (CHECK_DOOR). Não exercitado aqui: o toque num botão de verdade e a tela de um jogador.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import museum_check  # noqa: E402

WANTED = ("Models", "Swaps", "Carry", "ShopStock", "Loot", "Shops", "Chase", "Police")
ALWAYS = ("Registry", "Remotes", "Data", "RateLimit")
CHECK_DOOR = {
    "Shops": "Shops.Check = { Began = onHoldBegan, Ended = onHoldEnded, Triggered = onTriggered, Stations = stations }",
    "Loot": "Loot.Check = { Began = onHoldBegan, Ended = onHoldEnded, Triggered = onTriggered, Items = items }",
}


def game_sources():
    texts = dict(game_check.modules(game_check.GAME))
    seen, pending = set(), list(WANTED) + list(ALWAYS)
    while pending:
        name = pending.pop()
        if name not in seen:
            seen.add(name)
            pending.extend(game_check.game_requires(texts[name]))
    for name, door in CHECK_DOOR.items():
        end = f"\nreturn {name}\n"
        if texts[name].count(end) != 1:
            raise SystemExit(f"Game/{name}.luau não termina em return {name} (atualize o smallshops_check.py)")
        texts[name] = texts[name].replace(end, f"\n{door}\n{end}")
    return [(n, t) for n, t in sorted(texts.items()) if n in seen]


def small_tree():
    """A pasta SmallShops com todas as lojinhas, montada agora pelo gerador: Inst."""
    sys.path.insert(0, os.path.join(game_check.AVENIDA, "builder"))
    import small_shops
    from rbxlx import Inst

    folder = Inst("Folder", "SmallShops")
    for sid in small_shops.SHOPS:
        folder.add(small_shops.build_shop(sid))
    return folder


def small_models():
    sys.path.insert(0, os.path.join(game_check.AVENIDA, "builder"))
    import small_shops

    return sorted(small_shops.max_triangles())


def build_script():
    order = [s for s in game_check.systems() if s in WANTED]
    if set(order) != set(WANTED):
        raise SystemExit("o Main.server.luau não liga todos os sistemas das lojinhas")
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(game_sources()),
        "local SYSTEMS = { " + ", ".join(json.dumps(s) for s in order) + " }",
        "local SMALL_MODELS = { " + ", ".join(json.dumps(s) for s in small_models()) + " }",
        "local TREE = " + game_check.lua_inst(small_tree()),
        museum_check.HEAD.replace('Workspace:FindFirstChild("BigHeists") }', 'Workspace:FindFirstChild("SmallShops") }'),
        museum_check.build_node_source(), BODY,
    ])


BODY = r"""
buildNode(TREE, Workspace)
local Config = require(Shared.Config)
Config.Loot.Shine.Ouro.Chance, Config.Loot.Shine.ArcoIris.Chance = 0, 0 -- sem sorte aqui: o preço esperado é o normal (o sorteio é do dourados_check)
-- só os modelos das lojinhas que já têm número (o models_check confere todos)
local only = { Malote = true, Caixa = true }
for _, name in SMALL_MODELS do
	only[name] = true
end
r.modelsWithId = 0
for name, id in table.clone(Config.Models) do
	if not only[name] then
		Config.Models[name] = nil
	elseif name ~= "Malote" and name ~= "Caixa" and type(id) == "number" and id > 0 then
		r.modelsWithId += 1
	end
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
local Carry, Shops, Loot, ShopStock = Registry.Carry, Registry.Shops, Registry.Loot, Registry.ShopStock
local LootRules = require(Shared.LootRules)
local IDS = {}
for id in Config.SmallShops do
	table.insert(IDS, id)
end
table.sort(IDS)
local small = Workspace.SmallShops
local function near(a, b) return math.abs(a - b) < 1e-3 end -- o HoldDuration guarda menos casas que o número do Config

-- 0) cada lojinha montada: o prompt do caixa, o estoque e os três itens
r.setup = {}
for _, id in IDS do
	local def, model = Config.SmallShops[id], small:FindFirstChild(id)
	local prompt = model.Register:FindFirstChild("Prompt")
	local grabs, bad = 0, 0
	for _, item in model.LootItems:GetChildren() do
		local g = item.Anchor:FindFirstChild("GrabPrompt")
		if g and near(g.HoldDuration, LootRules.Hold(item:GetAttribute("Rarity"))) and g.MaxActivationDistance == Config.SmallShop.PromptDistance
			and g:GetAttribute("ObjectKey") == "ITEM_" .. item:GetAttribute("Item") and item:GetAttribute("Rarity") ~= "Lendario" and g.Enabled then
			grabs += 1
		else
			bad += 1
		end
	end
	r.setup[id] = {
		prompt = prompt ~= nil and prompt:GetAttribute("ActionKey") == "PROMPT_ROB" and prompt:GetAttribute("ObjectKey") == "SHOP_" .. id
			and prompt:GetAttribute("For") == "All" and near(prompt.HoldDuration, def.Hold) and prompt.MaxActivationDistance == Config.SmallShop.PromptDistance,
		stock = model:GetAttribute("Stock"), closed = model:GetAttribute("Closed"), grabs = grabs, bad = bad,
	}
end
-- o que se espera de cada uma, do Config
r.want = {}
for _, id in IDS do
	local def = Config.SmallShops[id]
	r.want[id] = { money = def.Money, reopen = def.Reopen, stock = Config.SmallShop.PerRound }
end
r.bigStock = {}
for id, def in Config.Shops do
	local model = Workspace.Shops:FindFirstChild(id)
	if def.Enabled and model then r.bigStock[id] = model:GetAttribute("Stock") end
end

-- o caminho: da calçada até o caixa, na largura de quem passa, só o caixa e o balcão
r.way = {}
for _, id in IDS do
	local model = small[id]
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { model }
	local reg, street = model.Register.Position, model.FrontDoor.Center.Position
	local dir = Vector3.new(0, 0, if reg.Z > 0 then 1 else -1)
	for _, dx in { -3, 0, 3 } do
		for _, y in { 1, 3, 5 } do
			local from = Vector3.new(reg.X + dx, y, street.Z - dir.Z * 2)
			local hit = Workspace:Raycast(from, dir * (math.abs(reg.Z - from.Z) - 2.2), params)
			if hit then r.way[id] = hit.Instance:GetFullName() end
		end
	end
end

-- daqui em diante, gravadores no lugar dos remotes, do save e da carteira
local events, notes = {}, {}
local noop = { Connect = function() return { Disconnect = function() end } end }
Registry.Remotes = {
	Event = { FireClient = function(_, who, kind, data) table.insert(events, { who = who, kind = kind, data = data }) end },
	Effect = { FireClient = function() end, FireAllClients = function() end },
	NotifyPlayer = function(who, key) table.insert(notes, { who = who, key = key }) end, NotifyAll = function() end,
}
Registry.Data = { Get = function(p) return p.profile end }
Registry.Economy = { AddWallet = function(p, n) p.wallet += n end, AddVault = function(_, n) return n end, Push = function(p) p.pushes += 1 end }
Registry.Plots = { Of = function(p) return p.plot end, IsInside = function() return true end, Rebuild = function() end }
Registry.Analytics, Registry.Tutorial, Registry.Zipline = nil, nil, nil

local nextId = -24400000
local function fake(at)
	nextId -= 1
	local rig = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	rig.Name, rig.Parent = "SmallShopsCheck", Workspace
	rig.HumanoidRootPart.Anchored = true
	rig:PivotTo(CFrame.new(at))
	-- save antigo: sem a tabela ShopsRobbed
	local data = { Treadmill = { Tier = 1, Level = 80, Bar = 0 }, Stats = { Robberies = 0, Delivered = 0 }, Weapons = {}, Blueprints = {}, Decoders = {}, Pistons = {}, Parts = 0 }
	return { Name = "SmallShopsCheck", UserId = nextId, Parent = Players, Character = rig, CharacterRemoving = noop, pushes = 0, wallet = 0,
		profile = { Data = data }, GetAttribute = function() return nil end, SetAttribute = function() end }
end
local function last(kind, who)
	for i = #events, 1, -1 do
		if events[i].kind == kind and events[i].who == who then return events[i].data end
	end
	return nil
end
local function note(who)
	for i = #notes, 1, -1 do
		if notes[i].who == who then return notes[i].key end
	end
	return nil
end
local function inward(id) return if small[id].Register.Position.Z > 0 then 1 else -1 end
local function atRegister(id, away) -- na frente do balcão, a `away` studs do caixa, do lado da porta
	local p = small[id].Register.Position
	return Vector3.new(p.X, p.Y, p.Z - inward(id) * (away or 4))
end
local function station(id) return Shops.Check.Stations[id] end
local function itemOf(id, rarity)
	for _, item in Loot.Check.Items do
		if item.shopId == id and item.rarity == rarity then return item end
	end
	return nil
end
-- segura o caixa até o fim, como o prompt faz: devolve o jogador
local function rob(id, who)
	local p = who or fake(atRegister(id))
	Shops.Check.Began(station(id), p)
	if Shops.Holder(id) ~= p then return p, false end
	task.wait(Config.SmallShops[id].Hold + 0.05)
	Shops.Check.Triggered(station(id), p)
	return p, true
end
local function deliver(p)
	p.plot = {}
	task.wait(Config.Carry.CheckEvery * 6 + 0.5)
end

local ok, err = pcall(function()
	-- 1) o roubo completo de cada lojinha, até a entrega (todas ao mesmo tempo, um jogador em cada)
	r.full = {}
	local robbers = {}
	local pending = #IDS
	for _, id in IDS do
		task.spawn(function()
			local row = {}
			r.full[id] = row
			local okOne, errOne = pcall(function()
				local def, model = Config.SmallShops[id], small[id]
				local p = fake(atRegister(id))
				robbers[id] = p
				Shops.Check.Began(station(id), p)
				row.began = Shops.Holder(id) == p and model.Register:GetAttribute("HeldBy") == p.UserId
				row.alarm = Shops.AlarmOn(id) and model.Alarm.Light.Enabled
				task.wait(def.Hold + 0.05)
				Shops.Check.Triggered(station(id), p)
				local m = Carry.Get(p)
				row.bag = m ~= nil and m.Kind == "shop" and m.ShopId == id and m.Amount == def.Money and Shops.Holder(id) == nil
				row.back = p.Character:FindFirstChild("MaloteBack") ~= nil
				row.robbed = last("Robbed", p)
				row.stock = model:GetAttribute("Stock")
				row.closedFor = Shops.ClosedFor(p, id)
				Shops.Check.Began(station(id), p) -- de novo, já com o malote e na espera
				row.again = Shops.Holder(id) == nil
				deliver(p)
				row.paid = p.wallet
				row.delivered = last("Delivered", p)
				row.stats = p.profile.Data.Stats
				row.parts = p.profile.Data.Parts
				local rare = 0
				for name, n in p.profile.Data.Decoders do
					if name ~= "Comum" then rare += n end
				end
				row.rare = rare
				row.empty = Carry.Get(p) == nil
				task.wait(1)
				row.once = p.wallet
			end)
			if not okOne then row.err = tostring(errOne) end
			pending -= 1
		end)
	end
	repeat task.wait(0.1) until pending == 0

	-- 2) os itens: todos os de cada lojinha, cada um por uma pessoa, até a entrega
	r.items = {}
	pending = 0
	local function grab(id, rarity)
		pending += 1
		task.spawn(function()
			local row = {}
			r.items[id .. rarity] = row
			local okOne, errOne = pcall(function()
				local item = itemOf(id, rarity)
				local p = fake(item.host.Position + Vector3.new(0, 0, -inward(id) * 4))
				Loot.Check.Began(item, p)
				row.held = item.model:GetAttribute("HeldBy") == p.UserId
				row.alarm = Shops.AlarmOn(id)
				task.wait(LootRules.Hold(rarity) + 0.05)
				Loot.Check.Triggered(item, p)
				local m = Carry.Get(p)
				row.want = LootRules.Value(Config.SmallShops[id].Money, rarity)
				row.bag = m ~= nil and m.Kind == "loot" and m.Amount == row.want and m.ShopId == id and m.Item == item.name
				row.gone = item.model:GetAttribute("Taken") == true and not item.prompt.Enabled
				row.back = p.Character:FindFirstChild("MaloteBack") ~= nil
				local late = fake(item.host.Position + Vector3.new(0, 0, -inward(id) * 4))
				Loot.Check.Began(item, late)
				row.late = item.model:GetAttribute("HeldBy") == 0 and note(late) == "LOOT_TAKEN"
				deliver(p)
				row.paid = p.wallet
			end)
			if not okOne then row.err = tostring(errOne) end
			pending -= 1
		end)
	end
	for _, item in Loot.Check.Items do
		if Config.SmallShops[item.shopId] then grab(item.shopId, item.rarity) end
	end
	repeat task.wait(0.1) until pending == 0

	-- 3) as recusas do servidor, na Sorveteria (o estoque dela não pode mexer)
	local sid = "Sorveteria"
	local before = small[sid]:GetAttribute("Stock")
	local c = {}
	r.refuse = c
	local far = fake(atRegister(sid, Config.SmallShop.PromptDistance + Config.Robbery.DistanceSlack + 1))
	Shops.Check.Began(station(sid), far)
	c.far = Shops.Holder(sid) == nil
	local quick = fake(atRegister(sid))
	Shops.Check.Began(station(sid), quick)
	Shops.Check.Triggered(station(sid), quick) -- sem segurar o tempo
	c.quick = Carry.Get(quick) == nil and Shops.Holder(sid) == nil
	local walker = fake(atRegister(sid))
	Shops.Check.Began(station(sid), walker)
	task.wait(Config.SmallShops[sid].Hold + 0.05)
	walker.Character:PivotTo(CFrame.new(atRegister(sid, 40)))
	Shops.Check.Triggered(station(sid), walker) -- segurou, mas já foi embora
	c.walked = Carry.Get(walker) == nil
	local first, other = fake(atRegister(sid)), fake(atRegister(sid, 5))
	Shops.Check.Began(station(sid), first)
	Shops.Check.Began(station(sid), other)
	c.one = Shops.Holder(sid) == first
	Shops.Check.Triggered(station(sid), other)
	c.oneBag = Carry.Get(other) == nil
	Shops.Check.Ended(station(sid), first)
	c.let = Shops.Holder(sid) == nil
	local full = fake(atRegister(sid))
	Carry.Give(full, { Kind = "shop", Amount = 60, ShopId = "Pastelaria" })
	Shops.Check.Began(station(sid), full)
	c.full = Shops.Holder(sid) == nil and note(full) == "ROB_CARRYING"
	local down = fake(atRegister(sid))
	down.Character:SetAttribute("Knocked", true)
	Shops.Check.Began(station(sid), down)
	c.down = Shops.Holder(sid) == nil and note(down) == "ROB_KNOCKED"
	local nobody = fake(atRegister(sid))
	Shops.Check.Triggered(station(sid), nobody) -- o fim sem o começo
	c.nobody = Carry.Get(nobody) == nil
	c.stock = small[sid]:GetAttribute("Stock") == before

	-- 4) quem roubou espera: já entregou e ainda tem estoque, mas a Relojoaria só abre para ele depois dos 120 s
	local waiter = robbers.Relojoaria
	Shops.Check.Began(station("Relojoaria"), waiter)
	r.wait = { left = Shops.ClosedFor(waiter, "Relojoaria"), blocked = Shops.Holder("Relojoaria") == nil, note = note(waiter),
		stock = small.Relojoaria:GetAttribute("Stock") }

	-- 5) a polícia enxerga o alarme da lojinha e corre para a porta dela
	local cop = fake(atRegister("Brinquedos"))
	Shops.StartAlarm("Brinquedos")
	Registry.Police.Source = function() return { cop } end -- alguém na zona: ela acorda
	local t0 = os.clock()
	local goal = small.Brinquedos.FrontDoor.Center.Position
	repeat
		task.wait(0.2)
		for _, o in if Workspace:FindFirstChild("Police") then Workspace.Police:GetChildren() else {} do
			local hum = o:FindFirstChildOfClass("Humanoid")
			if hum and ((hum.WalkToPoint - goal) * Vector3.new(1, 0, 1)).Magnitude < 8 then r.police = true end
		end
	until r.police or os.clock() - t0 > 12

	-- 6) o estoque: em cada lojinha, outra pessoa leva o que sobrou do caixa, a loja fecha e a próxima acha a placa FECHADA
	r.empty = {}
	pending = #IDS
	for _, id in IDS do
		task.spawn(function()
			local row = {}
			r.empty[id] = row
			local okOne, errOne = pcall(function()
				local model = small[id]
				local sign = model.FechadoSign
				row.before = { model:GetAttribute("Stock"), model:GetAttribute("Closed"), sign.Transparency }
				local second, went = rob(id)
				row.went, row.bag = went, Carry.Get(second) ~= nil
				row.stock, row.closed, row.register = model:GetAttribute("Stock"), model:GetAttribute("Closed"), model.Register:GetAttribute("Closed")
				row.sign, row.gui = sign.Transparency, sign:FindFirstChildWhichIsA("SurfaceGui").Enabled
				local third, wentThird = rob(id)
				row.third = { wentThird, Carry.Get(third) ~= nil, note(third) }
			end)
			if not okOne then row.err = tostring(errOne) end
			pending -= 1
		end)
	end
	repeat task.wait(0.1) until pending == 0
	r.neighbour = Workspace.Shops.Pastelaria:GetAttribute("Stock") -- as lojas grandes nem percebem

	-- 7) a rodada vira (o relógio é o mesmo das lojas): em todas, caixa cheio, placa apagada e itens de volta
	Config.ShopStock.Round = 97
	ShopStock.Round()
	task.wait(0.2)
	r.round, r.back = {}, 0
	for _, id in IDS do
		local model = small[id]
		r.round[id] = { stock = model:GetAttribute("Stock"), closed = model:GetAttribute("Closed"), sign = model.FechadoSign.Transparency, items = 0 }
	end
	for _, item in Loot.Check.Items do
		local row = r.round[item.shopId]
		if row and item.prompt.Enabled and item.model:GetAttribute("Taken") == false then row.items += 1 end
	end
	-- e o caixa que tinha fechado volta a dar o malote, a quem já esperou
	local again, wentAgain = rob("Padaria")
	r.reopened = wentAgain and Carry.Get(again) ~= nil
end)
r.err = if ok then false else tostring(err)

-- os modelos do Blender que já têm número, no lugar dos blocos
r.swapped = 0
for _, d in small:GetDescendants() do
	if d.Name == "Model3D" then r.swapped += 1 end
end
return HttpService:JSONEncode(out)
"""

def shop_items():
    """{lojinha: quantos itens o gerador põe nela}."""
    sys.path.insert(0, os.path.join(game_check.AVENIDA, "builder"))
    import small_shops

    return {sid: len(spec["items"]) for sid, spec in small_shops.SHOPS.items()}


def check(result):
    lines, bad = [], 0

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    r = result["r"]
    broken = [f"{i['name']}: {i['err']}" for i in result["inits"] if not i["ok"]]
    row(not broken, f"os {len(result['inits'])} sistemas ligam {broken or ''}")
    row(not r.get("err"), f"a cena inteira correu {r.get('err') or ''}")
    slots, want = shop_items(), r.get("want") or {}
    row(set(want) == set(slots), f"as {len(slots)} lojinhas do mapa são as do Config {sorted(set(want) ^ set(slots)) or ''}")
    s = r.get("setup") or {}
    off = {k: s.get(k) for k in slots if not s.get(k) or not (s[k].get("prompt") is True and s[k].get("stock") == want[k]["stock"] and s[k].get("closed") is False
                                                          and s[k].get("grabs") == slots[k] and s[k].get("bad") == 0)}
    row(not off, f"as {len(slots)} lojinhas têm o E do caixa (7 studs), os roubos da rodada e os {sum(slots.values())} itens com o E deles {off or ''}")
    big = r.get("bigStock") or {}
    row(len(big) == 5 and set(big.values()) == {3}, f"as cinco lojas grandes seguem com 3 roubos por rodada ({big})")
    row(not r.get("way"), f"o caminho da calçada ao caixa está livre {r.get('way') or ''}")
    full = r.get("full") or {}
    for sid in slots:
        money, reopen = want[sid]["money"], want[sid]["reopen"]
        f = full.get(sid) or {}
        d, rb, st = f.get("delivered") or {}, f.get("robbed") or {}, f.get("stats") or {}
        ok = (not f.get("err") and f.get("began") is True and f.get("alarm") is True and f.get("bag") is True and f.get("back") is True
              and rb.get("shopId") == sid and rb.get("first") is True and f.get("stock") == want[sid]["stock"] - 1 and reopen - 2 <= (f.get("closedFor") or 0) <= reopen
              and f.get("again") is True and f.get("paid") == money and f.get("once") == money and d.get("amount") == money and d.get("origin") == sid
              and st.get("Robberies") == 1 and st.get("ShopsRobbed") == {sid: True} and f.get("rare") == 0 and f.get("empty") is True)
        row(ok, f"{sid}: segura o caixa, toca o alarme, leva o malote e a entrega paga ${money} uma vez só" + ("" if ok else f" {f}"))
    empty = r.get("empty") or {}
    off = {}
    for sid in slots:
        e = empty.get(sid) or {}
        if not (not e.get("err") and e.get("before") == [1, False, 1] and e.get("went") is True and e.get("bag") is True and e.get("stock") == 0 and e.get("closed") is True
                and e.get("register") is True and e.get("sign") == 0 and e.get("gui") is True):
            off[sid] = e
    row(not off, f"o segundo roubo esgota o caixa, fecha a loja e acende a placa FECHADA, nas {len(slots)} {off or ''}")
    off = {sid: (empty.get(sid) or {}).get("third") for sid in slots if (empty.get(sid) or {}).get("third") != [False, False, "SHOP_FECHADA"]}
    row(not off and r.get("neighbour") == 3, f"a terceira pessoa acha a loja fechada, e a Pastelaria continua cheia {off or ''}(Pastelaria {r.get('neighbour')})")
    items = r.get("items") or {}
    wrong = {k: v for k, v in items.items() if v.get("err") or not (v.get("held") is True and v.get("alarm") is True and v.get("bag") is True
             and v.get("gone") is True and v.get("back") is True and v.get("late") is True and v.get("paid") == v.get("want"))}
    row(len(items) == sum(slots.values()) and not wrong, f"os itens: {len(items)} de {sum(slots.values())} pegos até a entrega, somem da vitrine e quem chega depois é recusado {wrong or ''}")
    c = r.get("refuse") or {}
    names = {"far": "de longe", "quick": "sem segurar o tempo", "walked": "longe na hora do fim", "one": "dois no mesmo caixa", "oneBag": "o segundo do caixa não leva",
             "let": "soltar libera o caixa", "full": "com malote nas costas", "down": "nocauteado", "nobody": "o fim sem o começo", "stock": "nada disso gasta o estoque"}
    lost = [text for k, text in names.items() if c.get(k) is not True]
    row(not lost, f"o servidor recusa: {', '.join(names.values())} {('FALTOU ' + str(lost)) if lost else ''}")
    w = r.get("wait") or {}
    row(w.get("blocked") is True and w.get("note") == "SHOP_CLOSED" and w.get("stock") == 1 and 60 <= (w.get("left") or 0) < 120, f"quem roubou espera para roubar a mesma lojinha ({w})")
    row(r.get("police") is True, "a polícia corre para a porta da lojinha quando o alarme toca")
    turned = r.get("round") or {}
    off = {k: turned.get(k) for k in slots if turned.get(k) != {"stock": want[k]["stock"], "closed": False, "sign": 1, "items": slots[k]}}
    row(not off, f"na virada da rodada os {len(slots)} caixas enchem, as lojas abrem e os {sum(slots.values())} itens voltam {off or ''}")
    row(r.get("reopened") is True, "e a Padaria, que tinha fechado, volta a dar o malote")
    if r.get("modelsWithId"):
        row(r.get("swapped") >= r["modelsWithId"], f"os modelos 3D com número entram no lugar dos blocos ({r.get('swapped')} trocas, {r['modelsWithId']} modelos)")
    else:
        lines.append("info   nenhum modelo 3D das lojinhas tem número ainda: conferido com a versão em blocos")
    errors = [q for q in result["logs"] if re.search(r"\[(Shops|ShopStock|Loot|Carry|Swaps|Models|Police|Chase)\]", q["text"]) or q["kind"] == "MessageError"]
    row(not errors, f"o Output fica sem erro nem aviso do jogo {[q['text'][:160] for q in errors[:4]]}")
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
    result = game_check.run_one("das lojinhas", script, "180s")
    if result is None:
        return 1
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} linhas certas, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
