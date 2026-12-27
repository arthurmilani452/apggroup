#!/usr/bin/env python3
"""
Confere a estante de troféus num servidor do Roblox de verdade (Open Cloud, Luau Execution), em três corridas.

    python3 avenida/tools/smoke/estante_check.py                  # as três
    python3 avenida/tools/smoke/estante_check.py --servidor       # Trophies, Plots e PlotBuilder de verdade: a estante de cada momento e o prêmio
    python3 avenida/tools/smoke/estante_check.py --mundo          # as miniaturas (TrophyShelf): o lugar, a sombra, o voo, os vizinhos, o celular fraco
    python3 avenida/tools/smoke/estante_check.py --tela           # a coleção em sete telas, o botão da BASE e a tábua do cartão da entrega
    python3 avenida/tools/smoke/estante_check.py --dump <a.json>  # também grava a árvore das telas, para o estudo de composição
    python3 avenida/tools/smoke/estante_check.py --script         # só escreve os scripts

O jogador é uma tabela e o Data é um gravador: nenhum DataStore é tocado. Os modelos são caixas com o tamanho e os nomes dos do Blender (models.json).
Não exercitado: o desenho dos modelos no Roblox, o som e um celular de verdade.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402

GAME = ("Trophies", "Plots", "PlotBuilder")
MODELS = os.path.join(os.path.dirname(game_check.SRC), "art", "blender", "out", "models.json")


def models():
    """BOXES = {modelo = {min, max}} de tudo que cabe na mão, e SHELF = {{nome, x, y, z}}: as peças da Estante."""
    with open(MODELS, encoding="utf-8") as f:
        rows = {r["name"]: r for r in json.load(f)}
    lua = lambda v: "{ " + ", ".join(f"{x:.3f}" for x in v) + " }"  # noqa: E731
    boxes = [f'["{n}"] = {{ {lua(r["min"])}, {lua(r["max"])} }}' for n, r in rows.items() if max(r["size"]) < 9 and not n.startswith(("Maquina", "Esteira"))]
    parts = [f'{{ "{n}", {x}, {y}, {z} }}' for n, (x, y, z) in rows["Estante"]["part_centers"].items()]
    return "local BOXES: any = { " + ", ".join(boxes) + " }\nlocal SHELF: any = { " + ", ".join(parts) + " }"


def game_sources():
    texts = dict(game_check.modules(game_check.GAME))
    seen, pending = set(), list(GAME) + ["Registry"]
    while pending:
        name = pending.pop()
        if name not in seen:
            seen.add(name)
            pending.extend(game_check.game_requires(texts[name]))
    return [(n, t) for n, t in sorted(texts.items()) if n in seen]


def server_script():
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(game_sources()),
        models(), game_check.default_data(), museum_check.HEAD, SERVER,
    ])


def client_source(name):
    text = screens_check.client_source(name)
    if name == "TrophyShelf":
        text = screens_check.swap(text, 'require(script.Parent:WaitForChild("FX"))', "_G.Tela.FX", name)
    return text


def world_script():
    game = [(n, t) for n, t in game_check.modules(game_check.GAME) if n in ("Models", "Registry")]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, client_source(n)) for n in ("UISound", "Skin", "UIKit", "Toy", "Juice", "PanelKit", "PanelBits", "JunkShop", "ShineFX", "DeliveryCard", "FriendPanel", "TrophyShelf")]),
        "local ICONS_WITHOUT_ID = {}", "local WEAPONS = {}", models(), museum_check.HEAD, screens_check.PRELUDE, WORLD,
    ])


SERVER = r"""
local ok, err = xpcall(function()
	local Config, Rules = require(Shared.Config), require(Shared.TrophyRules)
	local Registry = require(GameFolder.Registry)
	local T = Config.Trophies
	-- os modelos: só a Estante (caixinhas com os nomes das peças); o resto da base fica em blocos
	local store = Instance.new("Folder")
	store.Name = "Models3D"
	local old = ReplicatedStorage:FindFirstChild("Models3D")
	if old then old.Parent = nil end
	store.Parent = ReplicatedStorage
	local template = Instance.new("Model")
	template.Name = "Estante"
	for _, row in SHELF do
		local p = Instance.new("Part")
		p.Name, p.Size, p.Anchored, p.CFrame, p.Parent = row[1], Vector3.one * 0.2, true, CFrame.new(row[2], row[3], row[4]), template
	end
	template.Parent = store

	local saves, earned, logs = 0, 0, {}
	Registry.Data = { Get = function(p) return p.profile end, Save = function() saves += 1 task.wait(0.05) end }
	Registry.Analytics = { Log = function(_, name, value) table.insert(logs, name .. "=" .. value) end }
	Registry.Ranking = { Earned = function(_, amount) earned += amount end }
	Registry.Plots = require(GameFolder.Plots)
	Registry.Trophies = require(GameFolder.Trophies)
	Registry.Plots.Init()
	Registry.Trophies.Init()
	local count = 0
	local function person(over)
		count += 1
		local data = defaultData()
		for k, v in over or {} do data[k] = v end
		return { UserId = 700 + count, Name = "P" .. count, DisplayName = "P" .. count, Parent = Players, Character = nil, profile = { Data = data, CanSave = true, Final = false } }
	end
	local function shelfOf(p) return Registry.Plots.Of(p):FindFirstChild("Built"):FindFirstChild("Shelf") end
	local function labels(shelf)
		local set, list = {}, {}
		for _, d in shelf.Estante:GetDescendants() do
			if d:IsA("BasePart") then set[string.match(d.Name, "^[^_%.]+")] = true end
		end
		for name in set do if string.sub(name, 1, 5) ~= "Perto" then table.insert(list, name) end end
		table.sort(list)
		return table.concat(list, " ")
	end
	local function solids(shelf)
		local n, free = 0, true
		for _, d in shelf:GetDescendants() do
			if d:IsA("BasePart") then
				if d.Name == "Body" then n += 1 elseif d.CanCollide or d.CanQuery or d.CanTouch then free = false end
			end
		end
		return n == 1 and free
	end

	-- 1) quem começa: a estante de gambiarra, vazia, no lugar dela
	local p = person()
	Registry.Plots.Assign(p)
	local plot = Registry.Plots.Of(p)
	local built, first = plot.Built, shelfOf(p)
	r.empty = { labels(first), solids(first), first.Estante:GetAttribute("Stage"), plot:GetAttribute("Trophies") == string.rep("0", #Rules.List) }
	local base = plot.Anchors.CFrame
	-- no salão da casa por dentro: encostada na parede da esquerda, de frente para a sala; a caixa que segura quem anda não sai do lugar dela
	local Layout = require(Shared.HomeLayout)
	local hall = base * CFrame.new(0, Layout.Up, Layout.DoorZ)
	local function extents(shelf, frame) local body = shelf.Body local cf = frame:ToObjectSpace(body.CFrame) local p, a, b = cf.Position, cf:VectorToWorldSpace(Vector3.xAxis) * body.Size.X / 2, cf:VectorToWorldSpace(Vector3.zAxis) * body.Size.Z / 2
		local w, d = math.abs(a.X) + math.abs(b.X), math.abs(a.Z) + math.abs(b.Z) return { p.X - w, p.X + w, p.Z - d, p.Z + d } end
	r.at = { (hall:PointToObjectSpace(first.Anchor.Position) - Vector3.new(Layout.Shelf.X, 0, Layout.Shelf.Z)).Magnitude, (hall:VectorToObjectSpace(-first.Anchor.CFrame.LookVector) - Vector3.xAxis).Magnitude }
	r.body = extents(first, hall)
	r.room, r.clear = { Layout.Room.X0, Layout.Room.X1, Layout.Room.Z0, Layout.Room.Z1 }, Layout.Clear

	-- 2) a primeira zona, item por item: a base não é refeita; a prateleira só troca quando fecha, e paga uma vez
	local wallet = p.profile.Data.Wallet
	local zone = Rules.Zone(1)
	local kept = true
	for i, trophy in zone do
		local news = Registry.Trophies.OnDelivered(p, trophy.Item, nil)
		if i < #zone then
			kept = kept and shelfOf(p) == first and news.done == false and news.prize == 0 and news.have == i
		else
			r.last = news
		end
	end
	r.kept = kept and plot.Built == built
	r.swapped = shelfOf(p) ~= first and #built:GetChildren() > 5 and labels(shelfOf(p))
	r.one = #(function() local n = {} for _, c in built:GetChildren() do if c.Name == "Shelf" then table.insert(n, c) end end return n end)()
	r.paid = p.profile.Data.Wallet - wallet
	r.attr = plot:GetAttribute("Trophies")
	r.again = Registry.Trophies.OnDelivered(p, zone[1].Item, nil) == nil and Registry.Trophies.OnDelivered(p, "Malote", nil) == nil
	-- 3) o mesmo item, agora de ouro: troca o acabamento, sem outro prêmio
	local better = Registry.Trophies.OnDelivered(p, zone[2].Item, "Ouro")
	r.better = { better.better, better.finish, better.prize, string.sub(plot:GetAttribute("Trophies"), zone[2].Index, zone[2].Index) }
	r.goldPay = p.profile.Data.Wallet - wallet
	-- 4) tudo: os pés de ouro, e cada zona paga uma vez
	for _, trophy in Rules.List do r.fullNews = Registry.Trophies.OnDelivered(p, trophy.Item, "ArcoIris") or r.fullNews end
	r.all = { labels(shelfOf(p)), p.profile.Data.Wallet - wallet, earned }
	local sum = 0
	for _, prize in T.Prize do sum += prize end
	r.sum = sum
	for _, trophy in Rules.List do Registry.Trophies.OnDelivered(p, trophy.Item, "ArcoIris") end
	r.once = p.profile.Data.Wallet - wallet == sum
	task.wait(0.2)
	r.saves, r.logs = saves, #logs
	-- 5) o save que não grava e o antigo
	local q = person()
	q.profile.CanSave = false
	Registry.Plots.Assign(q)
	r.locked = Registry.Trophies.OnDelivered(q, zone[1].Item, nil) == nil and next(q.profile.Data.Trophies.Items) == nil
	-- 6) sem o modelo no grupo: as tábuas
	template.Parent = nil
	local w = person()
	Registry.Plots.Assign(w)
	local n = {}
	for _, c in shelfOf(w):GetChildren() do n[c.Name] = (n[c.Name] or 0) + 1 end
	r.plain = { n.Post, n.Plank, n.Riser, n.Panel, n.Sign, solids(shelfOf(w)) }
	-- a casa por dentro desligada: ao lado da porta, na rua; não pega a porta, a esteira nem o caminho do portão
	Config.Home.On = false
	local z = person()
	Registry.Plots.Assign(z)
	local street = Registry.Plots.Of(z).Anchors.CFrame
	r.street = { (street:PointToObjectSpace(shelfOf(z).Anchor.Position) - Vector3.new(T.At[1], 0, T.At[2])).Magnitude, extents(shelfOf(z), street) }
	Config.Home.On = true
	-- 7) quem sai leva a estante junto
	Registry.Plots.Release(p)
	r.gone = plot:GetAttribute("Trophies") == nil and plot:FindFirstChild("Built") == nil
	for _, one in { q, w, z } do Registry.Plots.Release(one) end
	store:Destroy()
end, function(e) return debug.traceback(tostring(e), 2) end)
r.err = if ok then nil else tostring(err)
task.wait(0.2)
return HttpService:JSONEncode(out)
"""

WORLD = r"""
local ok, err = xpcall(function()
	local Rules = require(Shared.TrophyRules)
	local T, All = Config.Trophies, #Rules.List
	Locale.Set("pt")
	player.FindFirstChildOfClass = function() return playerGui end
	step.Wait = function() return task.wait() end
	local puffs, sounds, missing = 0, {}, nil
	_G.Tela.FX = {
		Sound = function(name) table.insert(sounds, name) end,
		Puff = function(_, kind) assert(kind.Texture and kind.Life and kind.Count, "o sopro sem receita") puffs += 1 end,
		Prop = function(name)
			local box = BOXES[name]
			if not box or name == missing then return nil end
			local m = Instance.new("Model")
			local low, high = Vector3.new(table.unpack(box[1])), Vector3.new(table.unpack(box[2]))
			local p = Instance.new("Part")
			p.Name, p.Anchored, p.Size, p.CFrame, p.Color, p.Parent = "Corpo_E0A766", true, high - low, CFrame.new((low + high) / 2), Color3.fromRGB(224, 167, 102), m
			m.WorldPivot = CFrame.identity
			return m
		end,
	}
	local Fx = require(Client.TrophyShelf)
	local function items(fn) local t = {} for _, one in Rules.List do local v = fn(one) if v then t[one.Item] = v end end return Rules.Encode(t) end
	local function shelf(where, at, owner, name, text)
		where:SetAttribute("Owner", owner) where:SetAttribute("OwnerName", name) where:SetAttribute("Trophies", text)
		local old = where:FindFirstChild("Built")
		if old then old:Destroy() end
		local built, m = Instance.new("Folder"), Instance.new("Model")
		built.Name, m.Name = "Built", "Shelf"
		for n, cf in { Anchor = at, Board = at * CFrame.new(T.Board[1], T.Board[2], T.Board[3]) } do
			local q = Instance.new("Part")
			q.Name, q.Anchored, q.Transparency, q.Size, q.CFrame, q.Parent = n, true, 1, if n == "Board" then Vector3.new(T.Board[4], T.Board[5], 0.05) else Vector3.one * 0.2, cf, m
		end
		m.Parent = built
		built.Parent = where
		return m
	end
	Config.Home.On = false -- primeiro na rua, ao lado da porta; o salão vem no fim
	local frame = CFrame.new(40, 0, -20) * CFrame.Angles(0, math.rad(35), 0)
	local eye = (frame * CFrame.new(0, 5, 14)).Position
	local half = items(function(one) return if one.Zone <= 2 and one.Index % 2 == 0 then 1 elseif one.Zone == 3 then (one.Index % 3) + 1 else nil end)
	local mine = shelf(plot, frame, 1, "Bia", half)
	local function folder(m) return m:FindFirstChild("Trophies") end
	local function minis(m) local n, dark = 0, 0 local shade = Color3.fromRGB(table.unpack(T.Shade)) for _, c in folder(m):GetChildren() do if c:IsA("Model") then n += 1 if c.Corpo_E0A766.Color == shade then dark += 1 end end end return n, dark end

	-- 1) de longe nada; de perto as que tem e as que faltam, em sombra, com a placa
	Fx.Scan(eye + Vector3.new(500, 0, 0))
	r.far = folder(mine) == nil
	Fx.Scan(eye)
	r.near = { minis(mine) }
	r.have = Rules.Count(Rules.Decode(half))
	local gui = folder(mine).TrophyPlaque
	r.sign = { gui.Title.Text, gui.Count.Text, gui.Adornee == mine.Board, gui.Title.Font.Name }
	local lamp = mine.Board:FindFirstChildWhichIsA("PointLight", true)
	r.light = lamp ~= nil and lamp.Parent:IsA("Attachment") and (mine.Anchor.CFrame:PointToObjectSpace(lamp.Parent.WorldPosition) - Vector3.new(table.unpack(T.Light.At))).Magnitude < 0.05
	-- cada um no lugar: em pé no tampo (ou no degrau), dentro da tábua, sem encostar no vizinho
	local boxes, bad = {}, {}
	for _, one in Rules.List do
		local cf, size = folder(mine)[one.Item]:GetBoundingBox()
		local at = frame:ToObjectSpace(cf)
		local _, _, back = Rules.Spot(one)
		local floor = T.Tops[one.Zone] + (if back then T.Step else 0)
		if math.abs(at.Y - size.Y / 2 - floor) > 0.02 then table.insert(bad, one.Item .. " fora do tampo") end
		if math.abs(at.X) + size.X / 2 > 3.25 then table.insert(bad, one.Item .. " fora da largura") end
		if size.X > T.Mini[1] + 0.01 or size.Y > T.Mini[2] + 0.01 or size.Z > T.Mini[3] + 0.01 then table.insert(bad, one.Item .. " grande") end
		if size.X < 0.3 and size.Y < 0.6 then table.insert(bad, one.Item .. " miúdo demais") end
		for _, other in boxes do
			if other.zone == one.Zone and other.back == back and math.abs(other.x - at.X) < (other.w + size.X) / 2 - 0.02 then table.insert(bad, one.Item .. " encosta em " .. other.name) end
		end
		table.insert(boxes, { zone = one.Zone, back = back, x = at.X, w = size.X, name = one.Item })
	end
	r.bad = bad
	-- olhando para a rua: a frente do item (-Z) vira para +Z da estante, um tiquinho torta
	r.faces = frame:VectorToObjectSpace(folder(mine)[Rules.List[2].Item]:GetPivot().LookVector).Z > 0.95
	-- o acabamento: o ouro e o arco-íris das vitrines (ShineRules), este com outra cor a cada volta
	local gold, rainbow
	for _, one in Rules.Zone(3) do
		local f = (one.Index % 3) + 1
		if f == 2 then gold = one.Item elseif f == 3 then rainbow = one.Item end
	end
	local function skin(name) return folder(mine)[name].Corpo_E0A766 end
	r.gold = skin(gold).Reflectance > 0.1 and skin(gold).Color.R > skin(gold).Color.B
	local before = skin(rainbow).Color
	Fx.Scan(eye) Fx.Scan(eye)
	r.rainbow = before ~= skin(rainbow).Color

	-- 2) um novo: sai do dono, faz o arco e pousa no lugar; a cena de cinema segura o voo
	root.CFrame = frame * CFrame.new(0, 3, 30)
	local fresh = Rules.Zone(1)[1]
	local text = half
	local function add(one, v) text = string.sub(text, 1, one.Index - 1) .. v .. string.sub(text, one.Index + 1) plot:SetAttribute("Trophies", text) end
	local cinema = Instance.new("ScreenGui")
	cinema.Name, cinema.Parent = "AvenidaCinema", playerGui
	table.clear(sounds) puffs = 0
	add(fresh, "1")
	Fx.Scan(eye)
	task.wait(0.3)
	r.waits = folder(mine):FindFirstChild(fresh.Item) == nil and #sounds == 0
	cinema:Destroy()
	local high, from, last, big = 0, nil, nil, 0
	local limit = os.clock() + T.Fly + T.Land + 1.5
	while os.clock() < limit do
		local m = folder(mine):FindFirstChild(fresh.Item)
		if m then
			local at = m:GetPivot().Position
			from = from or at
			high, last, big = math.max(high, at.Y), at, math.max(big, m:GetScale())
		end
		task.wait()
	end
	local home = folder(mine)[fresh.Item]
	local x, z, back = Rules.Spot(fresh)
	local cf, size = home:GetBoundingBox()
	local spot = frame:ToObjectSpace(cf)
	r.flight = { (from - root.Position).Magnitude, high, big / home:GetScale(), math.abs(spot.X - x) < 0.05 and math.abs(spot.Y - size.Y / 2 - T.Tops[1] - (if back then T.Step else 0)) < 0.03 }
	r.party = table.concat(sounds, " ") .. " " .. puffs
	r.wantSound = "Throw Grab_" .. fresh.Rarity
	table.clear(sounds)
	Fx.Scan(eye)
	task.wait(0.2)
	r.quiet = #sounds == 0
	-- 3) a prateleira fecha: a estante é outra, e o último ainda chega voando (só ele)
	local rest = nil
	for _, one in Rules.Zone(1) do
		if string.sub(text, one.Index, one.Index) == "0" then rest = one add(one, "1") Fx.Scan(eye) end
	end
	task.wait(T.Fly + T.Land + 0.5)
	table.clear(sounds)
	add(rest, "0") Fx.Scan(eye) Fx.Scan(eye) -- falta um de novo, para fechar na estante nova
	text = string.sub(text, 1, rest.Index - 1) .. "1" .. string.sub(text, rest.Index + 1)
	mine = shelf(plot, frame, 1, "Bia", text)
	Fx.Scan(eye)
	task.wait(T.Fly + T.Land + 0.6)
	r.closing = { table.concat(sounds, " "), (minis(mine)) }

	-- 4) os vizinhos: até três de uma vez, sem sombras e com o nome do dono
	local others = {}
	for i = 2, 5 do
		local f = Instance.new("Folder")
		f.Name, f.Parent = "Plot" .. i, plots
		others[i] = shelf(f, frame * CFrame.new(0, 0, i * 6), i, "Zé" .. i, items(function(one) return if one.Zone == 1 then 1 else nil end))
	end
	Fx.Scan(eye)
	local open_ = 0
	for i, m in others do if folder(m) then open_ += 1 r.other = { minis(m) } r.otherSign = folder(m).TrophyPlaque.Title.Text .. " | " .. folder(m).TrophyPlaque.Count.Text end end
	r.open, r.ownFirst = open_ + (if folder(mine) then 1 else 0), folder(mine) ~= nil
	-- 5) o celular fraco: só a própria, sem sombras nem luz
	player:SetAttribute("LowGfx", true)
	Fx.Scan(eye + Vector3.new(500, 0, 0))
	Fx.Scan(eye)
	open_ = 0
	for _, m in others do if folder(m) then open_ += 1 end end
	r.low = { open_, folder(mine) ~= nil and minis(mine) or -1, Rules.Count(Rules.Decode(text)), mine.Board:FindFirstChildWhichIsA("PointLight", true) == nil }
	player:SetAttribute("LowGfx", nil)
	-- 6) menos movimento: aparece no lugar
	player:SetAttribute("LessMotion", true)
	table.clear(sounds)
	local calm = Rules.Zone(4)[1]
	Fx.Scan(eye)
	add(calm, "2")
	Fx.Scan(eye)
	r.calm = #sounds == 0 and folder(mine)[calm.Item].Corpo_E0A766.Reflectance > 0.1
	player:SetAttribute("LessMotion", nil)
	-- 7) um modelo que ainda não chegou não derruba nada: entra na volta seguinte
	missing = Rules.Zone(5)[1].Model
	Fx.Scan(eye + Vector3.new(500, 0, 0))
	Fx.Scan(eye)
	local held = folder(mine):FindFirstChild(Rules.Zone(5)[1].Item) == nil
	missing = nil
	Fx.Scan(eye)
	r.late = held and folder(mine):FindFirstChild(Rules.Zone(5)[1].Item) ~= nil
	-- 8) a base some: não sobra nada
	Fx.Scan(eye + Vector3.new(500, 0, 0))
	r.left = folder(mine) == nil and mine.Board:FindFirstChildWhichIsA("PointLight", true) == nil
	r.all = All
	-- 9) a casa por dentro: a estante no salão, lá em cima. Da rua nada se monta; o que ela entregou lá fora chega voando quando entra, um de cada vez
	Config.Home.On = true
	local Layout = require(Shared.HomeLayout)
	for _, m in others do m.Parent.Parent:Destroy() end
	local base = CFrame.new(-60, 2, 90) * CFrame.Angles(0, math.rad(20), 0)
	local home, near = Instance.new("Folder"), Instance.new("Folder")
	home.Name, near.Name = "Plot11", "Plot12"
	home.Parent, near.Parent = plots, plots
	plot:SetAttribute("Owner", 0)
	local function hallOf(where, cf, owner, name, text)
		local anchors = Instance.new("Part")
		anchors.Name, anchors.Anchored, anchors.Transparency, anchors.CFrame, anchors.Parent = "Anchors", true, 1, cf, where
		local x, y, z, yaw = Rules.At()
		return shelf(where, cf * CFrame.new(x, y, z) * CFrame.Angles(0, math.rad(yaw), 0), owner, name, text)
	end
	local first = items(function(one) return if one.Zone == 1 and one.Index <= 3 then 1 else nil end)
	local inside = hallOf(home, base, 1, "Bia", first)
	local next_ = hallOf(near, base * CFrame.new(70, 0, 0), 9, "Zé", first)
	local hall = base * CFrame.new(0, Layout.Up, Layout.DoorZ)
	local door, stand = (hall * CFrame.new(0, 6, -4)).Position, hall * CFrame.new(-10, 3, -20)
	Fx.Scan((base * CFrame.new(8, 6, 12)).Position)
	r.street = folder(inside) == nil and folder(next_) == nil
	local got = Rules.Zone(1)[5]
	local second = Rules.Zone(1)[6]
	home:SetAttribute("Trophies", items(function(one) return if one.Zone == 1 and (one.Index <= 3 or one.Index == got.Index or one.Index == second.Index) then 1 else nil end))
	Fx.Scan((base * CFrame.new(8, 6, 12)).Position)
	table.clear(sounds)
	root.CFrame = stand
	Fx.Scan(door)
	task.wait(T.Next * 0.5)
	local flying = {}
	for _, one in { got, second } do local m = folder(inside):FindFirstChild(one.Item) table.insert(flying, m and (m:GetPivot().Position - root.Position).Magnitude or -1) end
	r.hall = { folder(inside) ~= nil, folder(next_) == nil, flying }
	task.wait(T.Next + T.Fly + T.Land + 0.8)
	local count, dark = minis(inside)
	r.hallEnd = { count, dark, table.concat(sounds, " "), (function() local cf, size = folder(inside)[got.Item]:GetBoundingBox() return size.Y < 2 and (cf.Position - inside.Anchor.Position).Magnitude < 12 end)() }
	Fx.Scan((base * CFrame.new(8, 6, 12)).Position)
	r.hallLeft = folder(inside) == nil
end, function(e) return debug.traceback(tostring(e), 2) end)
r.err = if ok then nil else tostring(err)
task.wait(0.2)
return HttpService:JSONEncode(out)
"""

SCREEN = r"""
local ok, err = xpcall(function()
	local Rules, Panel = require(Shared.TrophyRules), require(Client.ShelfPanel)
	local All = #Rules.List
	local function items(fn) local t = {} for _, one in Rules.List do local v = fn(one) if v then t[one.Item] = v end end return Rules.Encode(t) end
	local some = items(function(one) return if one.Zone == 1 then (if one.Index == 4 then 2 elseif one.Index == 2 then 3 else 1) elseif one.Zone == 2 and one.Index % 2 == 0 then 1 else nil end)
	local full = items(function() return 1 end)
	local none = items(function() return nil end)
	local function text(name) local o = find(name) return o and (if o:IsA("TextLabel") then o.Text else o.Text.Text) end
	local function cells() local n = { have = 0, miss = 0, shops = 0, star = 0 } for _, d in panels:GetDescendants() do
		if d.Name == "Picture" and Rules.Of(d.Parent.Name) then local t = d.Parent.Tag.Text.Text if t == Locale.T("SHELF_MISSING") then n.miss += 1 else n.have += 1 end if d.Parent:FindFirstChild("Star") then n.star += 1 end end
		if d.Name == "Shop" then n.shops += 1 end end return n end
	Locale.Set("pt")
	-- 1) abre na primeira prateleira que falta; as abas contam; as figurinhas são as da zona, na ordem
	Panel.Open(snapshot({ Trophies = some }))
	settle()
	r.first = { text("Goal"), find("Goal").Total.Text, cells(), find("Zone1").Count.Text, find("Zone2").Count.Text }
	r.boards = 0
	for _, c in find("Zone1").Parent:GetChildren() do if string.sub(c.Name, 1, 5) == "Board" then r.boards += 1 end end
	-- 2) trocar de aba; um State igual não refaz; um novo refaz sem piscar
	tap("Zone1")
	settle()
	r.one = { text("Goal"), cells() }
	local keep = find("Board1")
	Panel.Update(snapshot({ Trophies = some, Wallet = 5 }))
	r.same = find("Board1") == keep
	Panel.Update(snapshot({ Trophies = full }))
	r.fresh = find("Board1") ~= keep and text("Goal")
	PanelKit.CloseCurrent()
	settle()
	Panel.Update(snapshot({ Trophies = some }))
	r.closed = find("Board1") == nil
	-- 3) pelo cartão da casa, no painel da BASE
	require(Client.BasePanel).Open(snapshot({ Trophies = some }))
	task.wait(0.8)
	press[find("RowHouse").Shelf]()
	settle()
	r.fromBase = find("ShelfPanelScrim") ~= nil and find("Board1") ~= nil
	PanelKit.CloseCurrent()
	settle()
	-- save antigo, sem o campo
	Panel.Open(snapshot())
	settle()
	r.old = cells().miss == #Rules.Zone(1) and text("Goal")
	PanelKit.CloseCurrent()
	settle()
	-- 4) as fotos
	local VIEWS = { pc = { 1280, 720, "pt" }, pc_en = { 1280, 720, "en" }, celular = { 750, 381, "pt" }, celular_en = { 750, 381, "en" }, empe = { 390, 844, "pt" }, empe_en = { 390, 844, "en" }, tablet = { 1375, 1032, "pt" } }
	out.fit = {}
	for name, v in VIEWS do
		view = Vector2.new(v[1], v[2])
		Locale.Set(v[3])
		for _, one in { { "falta", some, 2 }, { "pronta", some, 1 } } do
			if one[1] == "falta" or string.find(name, "_en") == nil then
				Panel.Open(snapshot({ Trophies = one[2] }), one[3])
				task.wait(1.2)
				shot(name .. "_" .. one[1])
				if one[1] == "falta" then
					local tab, cell = find("Zone1"), find("Shop").Parent
					out.fit[name] = { tab.Size.X.Offset, tab.Size.Y.Offset, cell.Size.Y.Offset, find("Goal").Text.Text }
				end
				PanelKit.CloseCurrent()
				settle()
			end
		end
	end
	view = Vector2.new(1280, 720)
	Locale.Set("pt")
	for z = 3, 5 do
		Panel.Open(snapshot({ Trophies = if z == 5 then full else some }), z)
		task.wait(1.2)
		shot("pc_zona" .. z)
		PanelKit.CloseCurrent()
		settle()
	end
	for _, s in { { "base", 1280, 720 }, { "celular_base", 750, 381 }, { "empe_base", 390, 844 } } do
		view = Vector2.new(s[2], s[3])
		require(Client.BasePanel).Open(snapshot({ Trophies = some }))
		task.wait(0.9)
		shot(s[1])
		PanelKit.CloseCurrent()
		settle()
	end
	-- 5) o cartão da entrega com a tábua: novo, trocado, prateleira fechada
	view = Vector2.new(1280, 720)
	local column = Instance.new("Frame")
	column.Position, column.Size, column.BackgroundTransparency, column.Parent = UDim2.fromOffset(0, 96), UDim2.new(1, 0, 1, -96), 1, panels
	local list = Instance.new("UIListLayout")
	list.HorizontalAlignment, list.Padding, list.Parent = Enum.HorizontalAlignment.Center, UDim.new(0, 8), column
	local function deliver(order, trophy)
		task.spawn(Card.Show, column, order, { amount = 90, base = 90, drops = {}, item = "Coxinha", rarity = "Raro", trophy = trophy }, function(n) return (string.gsub(PanelKit.Money(n), "%$", "")) end)
		task.wait(Config.UI.Delivery.Count + 0.6)
		local plank = column:FindFirstChild("Shelf", true)
		return plank and plank.Visible and plank:FindFirstChild("Text").Text
	end
	local card = function() return column:FindFirstChild("Delivery") end
	r.plank = { deliver(1, { item = "Coxinha", finish = 1, better = false, zone = 1, have = 3, all = 7, total = 3, prize = 0, done = false, full = false }) }
	r.tall = card().Size.Y.Offset
	out.shots.entrega = { w = 1280, h = 720, lang = "pt", tree = round(dump(panels)) }
	r.plank[2] = deliver(2, { item = "Coxinha", finish = 2, better = true, zone = 1, have = 3, all = 7, total = 3, prize = 0, done = false, full = false })
	r.plank[3] = deliver(3, { item = "Coxinha", finish = 1, better = false, zone = 1, have = 7, all = 7, total = 7, prize = 60, done = true, full = false })
	out.shots.entrega_fechada = { w = 1280, h = 720, lang = "pt", tree = round(dump(panels)) }
	r.none = { deliver(4, nil) == nil, card().Size.Y.Offset }
	column:Destroy()
	r.left = #panels:GetChildren()
	r.count = { #Rules.Zone(1), #Rules.Zone(2), All }
end, function(e) return debug.traceback(tostring(e), 2) end)
r.err = if ok then nil else tostring(err)
task.wait(0.2)
return HttpService:JSONEncode(out)
"""


def rows(title):
    lines, bad = [], [0]

    def row(ok, text):
        bad[0] += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + f"{title}: " + text)

    return lines, bad, row


def check_server(result):
    lines, bad, row = rows("servidor")
    r = result["r"]
    get = r.get
    row(not get("err"), f"tudo roda sem erro {get('err') or ''}")
    row(get("empty") == ["Base Luz Pobre1 Pobre2 Pobre3 Pobre4 Pobre5 Poste", True, 0, True], f"quem começa: a estante de gambiarra, vazia; só a caixa invisível segura quem anda ({get('empty')})")
    at, b, room = get("at") or [9, 9], get("body") or [-99, 99, -99, 99], get("room") or [0, 0, 0, 0]
    free = all(b[1] <= c["X0"] or b[0] >= c["X1"] or b[3] <= c["Z0"] or b[2] >= c["Z1"] for c in get("clear") or [])
    row(max(at) < 0.01 and room[0] - 0.7 <= b[0] and b[1] <= room[1] and room[2] <= b[2] and b[3] <= room[3] and free,
        f"no salão da casa por dentro, encostada na parede e de frente para a sala, sem entrar nos caminhos ({[round(x, 2) for x in b]})")
    off, s = get("street") or [9, [0, 0, 0, 9]]
    row(off < 0.01 and s[0] > 5.5 and s[1] < 14 and s[3] < 1, f"com a casa por dentro desligada, ao lado da porta, sem pegar a porta, a esteira nem o caminho ({[round(x, 2) for x in s]})")
    last = get("last") or {}
    row(get("kept") is True and last.get("done") is True and last.get("prize") == 60 and get("paid") == 60, f"item por item a estante só ganha miniatura; a prateleira cheia paga $60 ({last})")
    row(get("one") == 1 and get("swapped") == "Base Enfeite1 Luz Pobre2 Pobre3 Pobre4 Pobre5 Poste Rico1", f"a prateleira cheia fica chique e ganha o enfeite, sem refazer a base ({get('swapped')})")
    row(get("again") is True and get("better") == [True, 2, 0, "2"] and get("goldPay") == 60, f"repetido não conta; de ouro só troca o acabamento ({get('better')})")
    total = get("sum")
    row(get("all") == ["Base Enfeite1 Enfeite2 Enfeite3 Enfeite4 Enfeite5 Luz Ouro Rico1 Rico2 Rico3 Rico4 Rico5", total, total] and get("once") is True and (get("fullNews") or {}).get("full") is True,
        f"tudo: pés de ouro, e as cinco zonas pagam uma vez cada (${total})")
    row(get("saves") == 5, f"grava na hora de cada prêmio ({get('saves')} gravações, {get('logs')} eventos)")
    row(get("locked") is True, "save que não grava não guarda troféu nem paga")
    row(get("plain") == [4, 5, 5, 1, 2, True], f"sem o modelo, a estante de tábuas ({get('plain')})")
    row(get("gone") is True, "quem sai leva a estante")
    row(not result["logs"], f"o Output fica sem erro nem aviso {result['logs'][:3]}")
    return lines, bad[0]


def check_world(result):
    lines, bad, row = rows("mundo")
    r = result["r"]
    get = r.get
    row(not get("err"), f"tudo roda sem erro {get('err') or ''}")
    total = get("all") or 41
    row(get("far") is True and get("near") == [total, total - (get("have") or 0)], f"de longe nada; de perto as {get('have')} que tem e as {total - (get('have') or 0)} que faltam em sombra ({get('near')})")
    row(get("sign") == ["MINHAS RELÍQUIAS", f"{get('have')}/{total} · NÃO MEXER!", True, "PermanentMarker"] and get("light") is True, f"a placa escrita à mão, com a luz na frente das fileiras ({get('sign')})")
    row(get("bad") == [], f"cada miniatura em pé no lugar dela, na tábua, sem encostar na vizinha ({(get('bad') if get('bad') is not None else ['?'])[:8]})")
    row(get("faces") is True, "todas de frente para a rua")
    row(get("gold") is True and get("rainbow") is True, "a de ouro tem o ouro das vitrines e a de arco-íris vai mudando de cor")
    f = get("flight") or [99, 0, 0, False]
    row(get("waits") is True, "a cena de câmera da primeira entrega segura o voo")
    row(f[0] < 8 and f[1] > 9 and f[2] > 2 and f[3] is True, f"o troféu novo sai do dono, faz o arco e pousa no lugar ({[round(x, 2) if not isinstance(x, bool) else x for x in f]})")
    row((get("party") or "").startswith(get("wantSound") or "?") and get("party").endswith(" 1") and get("quiet") is True, f"um som para sair, um para chegar, um brilho, e uma vez só ({get('party')})")
    row((get("closing") or [""])[0] == "Throw Legendary" and get("closing")[1] == total, f"fechou a prateleira: a estante troca e só o último voa ({get('closing')})")
    row(get("open") == 3 and (get("other") or [0, 9])[1] == 0 and (get("other") or [0])[0] > 0 and get("ownFirst") is True and get("otherSign", "").startswith("RELÍQUIAS DE ZÉ"), f"no máximo três de uma vez; na dos outros, só o que eles têm ({get('open')}, {get('other')}, {get('otherSign')})")
    low = get("low") or [9, 0, 1, False]
    row(low[0] == 0 and low[1] == low[2] and low[3] is True, f"celular fraco: só a própria, sem sombras nem luz ({low})")
    row(get("calm") is True, "menos movimento: aparece no lugar, sem voo nem som")
    row(get("late") is True, "modelo que ainda não chegou entra na volta seguinte")
    row(get("left") is True, "indo embora, tudo sai")
    row(get("street") is True, "casa por dentro: da rua, nenhuma estante de salão é montada")
    hall = get("hall") or [False, False, []]
    row(hall[0] is True and hall[1] is True and hall[2] and all(d < 9 for d in hall[2] if d >= 0) and get("hallLeft") is True, f"dentro do salão, só a estante dele; saindo, ela some ({hall})")
    end = get("hallEnd") or [0, 0, "", False]
    row(end[0] == total and end[1] == total - 5 and end[2].count("Throw") == 2 and end[2].count("Grab_") == 2 and end[3] is True, f"o que entregou lá fora chega voando quando entra em casa, um de cada vez ({end})")
    row(not result["logs"], f"o Output fica sem erro nem aviso {result['logs'][:3]}")
    return lines, bad[0]


def check_screen(result):
    lines, bad, row = rows("tela")
    r = result["r"]
    get = r.get
    row(not get("err"), f"tudo monta sem erro {get('err') or ''}")
    zones = get("count") or [7, 7, 41]
    first = get("first") or ["", "", {}, "", ""]
    c = first[2]
    row(first[0] == "Fechou a prateleira, levou: $300 e o guarda-sol" and first[3] == f"{zones[0]}/{zones[0]}" and c.get("have", 0) + c.get("miss", 0) == zones[1] and c.get("shops") == 2 and get("boards") == 2,
        f"abre na primeira prateleira que falta, com o prêmio dela ({first})")
    one = get("one") or ["", {}]
    row(one[0] == "Prateleira fechada! Olha a pipa na estante" and one[1].get("have") == zones[0] and one[1].get("star") == 2, f"a aba da zona fechada; o de ouro e o de arco-íris com estrela ({one})")
    row(get("same") is True and get("fresh") == "Fechou TUDO! O Caramelo de ouro subiu na estante" and get("closed") is True, f"State igual não refaz; troféu novo refaz ({get('fresh')})")
    row(get("fromBase") is True, "o botão COLEÇÃO do cartão da casa abre a coleção")
    row(get("old") == "Fechou a prateleira, levou: $60 e a pipa", f"save antigo, sem o campo, abre com tudo em sombra ({get('old')})")
    fit = result.get("fit") or {}
    row(len(fit) == 7 and all(v[0] >= 44 and v[1] >= 45 and v[2] >= 90 for v in fit.values()), f"as sete telas: abas no tamanho do dedo ({ {k: v[:3] for k, v in fit.items()} })")
    row(get("plank") == [f"FOI PRA ESTANTE! 3/7", "TROCOU POR UM MAIS CHIQUE!", "PRATELEIRA FECHADA! +$60"], f"a tábua no cartão da entrega ({get('plank')})")
    none = get("none") or [False, 0]
    row(none[0] is True and none[1] < (get("tall") or 0), f"sem troféu novo o cartão é o de sempre ({none[1]} e {get('tall')} px de altura)")
    row(get("left") == 0, "nada sobra na tela")
    sliced, tight = screens_check.skin_fit(result.get("shots") or {})
    row(sliced > 60 and not tight, f"as bordas do kit cabem em tudo ({sliced} imagens; apertadas: {tight[:6]})")
    row(not result["logs"], f"o Output fica sem erro nem aviso {result['logs'][:3]}")
    return lines, bad[0]


def run(parts):
    """As corridas pedidas na linha de comando (ou todas): (nome, script, quem julga, a opção)."""
    only = [p for p in parts if p[3] in sys.argv] or parts
    if "--script" in sys.argv:
        for _, script, _, _ in only:
            print(script())
        return 0
    lines, bad = [], 0
    for name, script, judge, _ in only:
        one = game_check.run_one(name, script(), "180s")
        if one is None:
            return 1
        more, worse = judge(one)
        lines, bad = lines + more, bad + worse
        if one.get("shots") and "--dump" in sys.argv:
            with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
                json.dump(one, f, ensure_ascii=False)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


def main():
    return run([("do servidor", server_script, check_server, "--servidor"), ("do mundo", world_script, check_world, "--mundo"),
                ("da tela", lambda: screens_check.build_script(SCREEN), check_screen, "--tela")])


if __name__ == "__main__":
    sys.exit(main())
