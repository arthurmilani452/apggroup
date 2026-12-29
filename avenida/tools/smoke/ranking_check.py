#!/usr/bin/env python3
"""
Confere os painéis de líderes (os mais ricos, os ladrões da semana e o tempo de jogo) num servidor do Roblox de verdade (Open Cloud, Luau Execution).

    python3 avenida/tools/smoke/ranking_check.py            # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/ranking_check.py --script   # só imprime o script Luau que seria enviado

O molde do museum_check: os módulos de verdade de avenida/src no lugar dos do lugar publicado e jogadores falsos (tabela com UserId e um
corpo), e os quatro painéis montados pelo gerador de agora. O dinheiro anda pelo código do jogo (Economy, Carry) e o Top 10 vai e volta pelo OrderedDataStore do Roblox, sempre nos stores
com "_check" no fim do nome (nunca os de verdade); no fim as linhas da conferência são apagadas. A tela dos painéis é o RankingBoards de
verdade, rodado na sessão, e no fim o peso de tudo com sete pessoas. Não exercitado aqui: a lista de jogadores desenhada pelo Roblox (a sessão não tem
jogador), o desenho dos painéis na tela, a linha VOCÊ (tests/lideres_tela_spec) e o tempo das voltas de gravar e ler. As quadrilhas: quadrilha_check.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import museum_check  # noqa: E402

BOARDS = os.path.join(game_check.AVENIDA, "src", "StarterPlayer", "StarterPlayerScripts", "RankingBoards.luau")
WANTED = ("Economy", "Ranking", "Carry")
ALWAYS = ("Registry", "Remotes", "Data", "RateLimit")


def game_sources():
    texts = dict(game_check.modules(game_check.GAME))
    seen, pending = set(), list(WANTED) + list(ALWAYS)
    while pending:
        name = pending.pop()
        if name not in seen:
            seen.add(name)
            pending.extend(game_check.game_requires(texts[name]))
    return [(n, t) for n, t in sorted(texts.items()) if n in seen]


def boards_tree():
    """A pasta Ranking (os quatro painéis), montada agora pelo gerador: Inst."""
    sys.path.insert(0, os.path.join(game_check.AVENIDA, "builder"))
    import ranking

    return ranking.build()


def build_script():
    order = [s for s in game_check.systems() if s in WANTED]
    if set(order) != set(WANTED):
        raise SystemExit("o Main.server.luau não liga todos os sistemas do ranking")
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(game_sources()),
        "local SYSTEMS = { " + ", ".join(json.dumps(s) for s in order) + " }",
        "local TREE = " + game_check.lua_inst(boards_tree()),
        "local BOARDS_SOURCE = " + game_check.long_string(game_check.read(BOARDS)),
        game_check.default_data(),
        museum_check.HEAD, museum_check.build_node_source(), BODY,
    ])


BODY = r"""
do
	local old = ReplicatedStorage:FindFirstChild("Ranking")
	if old then old:Destroy() end
end
local map = Workspace:FindFirstChild("Map") or Instance.new("Model")
map.Name, map.Parent = "Map", Workspace
if map:FindFirstChild("Ranking") then map.Ranking:Destroy() end
local boards = buildNode(TREE, map)
local boardsModule = Instance.new("ModuleScript")
boardsModule.Name, boardsModule.Source, boardsModule.Parent = "RankingBoards", BOARDS_SOURCE, ServerScriptService
local RankingBoards = require(boardsModule)
local Config = require(Shared.Config)
local Rules = require(Shared.RankingRules)
local Statue = require(GameFolder.RankingStatue)
local realOutfit = Statue.Outfit
Statue.Outfit = function() error("roupa de mentira da conferência") end
local C = Config.Ranking
for name in table.clone(Config.Models) do Config.Models[name] = nil end

-- gravadores no lugar dos remotes, do save e dos terrenos
local notes = {}
local quiet = { FireClient = function() end, FireAllClients = function() end }
local Registry = require(GameFolder.Registry)
Registry.Remotes = { Event = quiet, Effect = quiet, State = quiet, Buy = {},
	NotifyPlayer = function() end, NotifyAll = function(key, args) table.insert(notes, key .. ":" .. tostring(args.name)) end }
Registry.Data = { Get = function(p) return p.profile end, PlayTimeNow = function(p) return p.played or 0 end }
Registry.RateLimit = { Allow = function() return true end }
Registry.Plots = { Of = function(p) return p.plot end, IsInside = function() return true end, IndexOf = function() return 1 end, Rebuild = function() end, SetSignAttributes = function() end }
local events = {}
Registry.Analytics = { Log = function(p, name) table.insert(events, name .. ":" .. p.UserId) end }

local online, holders = {}, Instance.new("Folder")
holders.Parent = ServerScriptService
for _, name in SYSTEMS do
	local ok, err = pcall(function()
		local system = require(GameFolder[name])
		Registry[name] = system
		if name == "Ranking" then
			system.StoreSuffix = "_check" -- nunca o store de verdade
			system.Source = function() return online end
			system.StatParent = function(p) return p.Holder end
		end
		system.Init()
	end)
	table.insert(out.inits, { name = name, ok = ok, err = if ok then false else tostring(err) })
end
local Ranking, Economy, Carry = Registry.Ranking, Registry.Economy, Registry.Carry
local folder = ReplicatedStorage:FindFirstChild("Ranking")
r.folder = folder ~= nil

local noop = { Connect = function() return { Disconnect = function() end } end }
local function fake(id, name)
	local p = { Name = name, DisplayName = "Apelido de " .. name, UserId = id, Parent = Players, CharacterRemoving = noop, plot = Instance.new("Model"),
		profile = { Data = defaultData(), CanSave = true }, Holder = Instance.new("Folder"),
		GetAttribute = function() return nil end, SetAttribute = function() end }
	p.Holder.Name, p.Holder.Parent = name, holders
	return p
end
local function stat(p)
	local list = p.Holder:FindFirstChild("leaderstats")
	local v = list and list:FindFirstChild(C.StatName)
	return if v and v:IsA("IntValue") then v.Value else -1
end
local function board(name)
	local text = folder:GetAttribute(name)
	return if type(text) == "string" then HttpService:JSONDecode(text) else nil
end
local function has(name, id)
	for i, row in board(name) or {} do
		if row.Id == id then return i, row end
	end
	return nil
end
-- o OrderedDataStore leva um instante para mostrar o que acabou de ser gravado: lê de novo até a condição valer
local function readUntil(fn)
	for _ = 1, 8 do
		Ranking.ReadAll()
		if fn() then return true end
		task.wait(1.5)
	end
	return false
end

-- o que a tela de um painel mostra
local function shown(name)
	local gui = boards[name].Screen:FindFirstChildOfClass("SurfaceGui")
	local list = {}
	for i = 1, 10 do
		local line = gui.Paper[(if i <= 3 then "Card" else "Row") .. i]
		if line.PlayerName.Text ~= "" then table.insert(list, i .. " " .. line.PlayerName.Text .. " " .. line.Value.Text) end
	end
	local sign = boards[name].Header:FindFirstChildOfClass("SurfaceGui")
	return { rows = list, status = if gui.Status.Visible then gui.Status.Text else "", font = sign.Title.Font.Name, title = sign.Title.Text, sibling = gui.ZIndexBehavior.Name, face = gui.Face.Name,
		size = { gui.Paper.AbsoluteSize.X, gui.Paper.AbsoluteSize.Y }, canvas = { gui.AbsoluteSize.X, gui.AbsoluteSize.Y }, turns = gui.Paper.Turns.Text, count = #gui:GetDescendants() }
end
-- o boneco em cima do painel: medidas a partir do ponto Statue
local function doll()
	local model = boards:FindFirstChild("Statue")
	if not model then return nil end
	local spot = boards.Board_Now.Anchor.Statue.WorldCFrame
	local info = { loose = 0, parts = 0, scripts = 0, crown = model:FindFirstChild("Crown") ~= nil, human = model:FindFirstChildOfClass("Humanoid") ~= nil, count = 0 }
	for _, c in boards:GetChildren() do if c.Name == "Statue" then info.count += 1 end end
	local low, top = math.huge, -math.huge
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			info.parts += 1
			if not d.Anchored or d.CanCollide or d.CanTouch or d.CanQuery then
				info.loose += 1
				info.which = (info.which or "") .. d.Name .. (if d.Anchored then "" else " solta") .. (if d.CanCollide then " colide " else " ")
			end
			if d.Transparency < 1 then
				local cf, h = d.CFrame, d.Size / 2
				local y = math.abs(cf.RightVector.Y) * h.X + math.abs(cf.UpVector.Y) * h.Y + math.abs(cf.LookVector.Y) * h.Z
				low, top = math.min(low, cf.Y - y), math.max(top, cf.Y + y)
			end
		elseif d:IsA("LuaSourceContainer") then
			info.scripts += 1
		end
	end
	local head = model:FindFirstChild("Head")
	local at = spot:PointToObjectSpace(head.Position)
	info.low, info.top, info.x, info.z, info.head = low - spot.Y, top - spot.Y, at.X, at.Z, at.Y
	info.facing = head.CFrame.LookVector:Dot(spot.LookVector)
	local crown = model:FindFirstChild("Crown")
	if crown then
		local box = crown:GetBoundingBox()
		info.crownUp, info.crownOff = box.Y - head.Position.Y, (Vector3.new(box.X, 0, box.Z) - Vector3.new(head.Position.X, 0, head.Position.Z)).Magnitude
		info.crownModel = crown:FindFirstChild("DeMentira", true) ~= nil
	end
	return info
end
local function waitDoll(fn)
	local t0 = os.clock()
	while os.clock() - t0 < 25 do
		local d = doll()
		if d and fn(d) then return d end
		task.wait(0.2)
	end
	return doll()
end

local ANA, BIA, CAIO = -24250001, -24250002, -24250003
local week = Rules.WeekKey(os.time(), C.UtcOffset)
local realOpen = Ranking.Open
local function wipe()
	for _, id in { ANA, BIA, CAIO, 1 } do
		for _, name in { C.NowStore, C.ThievesPrefix .. week, C.TimeStore } do
			pcall(function() realOpen(name):RemoveAsync(tostring(id)) end)
		end
	end
end

local ok, err = pcall(function()
	wipe()
	task.wait(1)
	local read = folder:GetAttribute("Now") -- a primeira leitura do servidor pode já ter chegado
	folder:SetAttribute("Now", nil)
	RankingBoards.Start()
	task.wait(0.2)
	r.loading = shown("Board_Now")
	folder:SetAttribute("Now", "[]")
	task.wait(0.2)
	r.empty = shown("Board_Now")
	folder:SetAttribute("Now", "isto não é uma lista")
	task.wait(0.2)
	r.garbage = shown("Board_Now")
	folder:SetAttribute("Now", read)
	-- 1) a lista do canto e o que conta como ganho, pelo caminho do jogo
	local ana = fake(ANA, "AnaCheck")
	ana.profile.Data.Vault = 40.5
	Economy.OnLoaded(ana)
	r.statStart = stat(ana)
	Economy.AddWallet(ana, 9e12) -- valor de sobra para ficar no Top da conferência
	r.statMoney = stat(ana)
	r.notEarned = ana.profile.Data.Week.Earned -- AddWallet sozinho não é ganho (é usado também na devolução)
	local before = ana.profile.Data.Wallet
	Economy.Collect(ana)
	r.collect = { moved = ana.profile.Data.Wallet - before, earned = ana.profile.Data.Week.Earned, stat = stat(ana) }
	-- entrega de um malote de verdade, com corpo
	local rig = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	rig.Name, rig.Parent = "RankingCheck", Workspace
	rig.HumanoidRootPart.Anchored = true
	ana.Character = rig
	Carry.Give(ana, { Kind = "loot", Amount = 750, ShopId = "Pastelaria", Item = "Coxinha", Rarity = "Raro" })
	local t0 = os.clock()
	while Carry.IsCarrying(ana) and os.clock() - t0 < 5 do task.wait(0.1) end
	r.delivery = { done = not Carry.IsCarrying(ana), earned = ana.profile.Data.Week.Earned, key = ana.profile.Data.Week.Key == week, heists = ana.profile.Data.Week.Heists }
	rig:Destroy()
	ana.Character = nil
	-- comprar gasta, mas não desconta do ganho
	before = ana.profile.Data.Wallet
	local bought, why = Registry.Remotes.Buy.OnServerInvoke(ana, "Level")
	task.wait(0.4)
	r.buy = { ok = bought, why = why, spent = before - ana.profile.Data.Wallet, earned = ana.profile.Data.Week.Earned,
		stat = stat(ana) == math.floor(ana.profile.Data.Wallet + ana.profile.Data.Vault) }
	-- semana virou: chave velha no save
	local bia = fake(BIA, "BiaCheck")
	bia.profile.Data.Week = { Key = "2020-01", Earned = 9e9, Heists = 900 }
	Ranking.Earned(bia, 321)
	r.turnHeists = bia.profile.Data.Week.Heists
	for _ = 1, 4 do Ranking.Heist(bia) end
	r.turn = bia.profile.Data.Week
	-- a renda da base conta sozinha (o laço do Economy, de segundo em segundo)
	local e0 = bia.profile.Data.Week.Earned
	Economy.OnLoaded(bia)
	task.wait(Config.Economy.FarmTick * 2.5)
	r.farm = bia.profile.Data.Week.Earned - e0

	-- 2) gravar e ler de verdade (stores "_check"). Primeira leitura: ninguém é avisado
	task.wait(1)
	Ranking.ReadAll()
	r.first = board("Now") ~= nil and board("Thieves") ~= nil and board("Time") ~= nil and type(folder:GetAttribute("UpdatedAt")) == "number"
	table.clear(notes)
	online = { ana, bia }
	bia.profile.Data.Wallet = 8e12
	ana.played, bia.played = 7384, 95000
	Ranking.WriteAll()
	online = {} -- o que aparece agora veio mesmo do DataStore, e não de quem está no servidor
	r.read = readUntil(function() return has("Now", ANA) and has("Now", BIA) and has("Thieves", ANA) and has("Thieves", BIA) and has("Time", ANA) and has("Time", BIA) end)
	r.stored = { realOpen(C.TimeStore):GetAsync(tostring(ANA)), realOpen(C.ThievesPrefix .. week):GetAsync(tostring(BIA)) }
	online = { ana, bia }
	Ranking.Live()
	local place, row = has("Now", ANA)
	local _, heistRow = has("Thieves", ANA)
	r.row = row and { place = place, name = row.Name, value = row.Value, want = math.floor(ana.profile.Data.Wallet + ana.profile.Data.Vault), heists = heistRow and heistRow.Value }
	task.wait(0.5)
	r.screens = { now = shown("Board_Now"), thieves = shown("Board_Thieves"), time = shown("Board_Time"), gangs = shown("Board_Gangs"), want = Rules.Short((has("Now", ANA) and row.Value) or 0) }
	-- ao vivo: sem uma chamada de DataStore, a ordem e os valores mudam na hora, e só o que mudou é publicado
	local calls = 0
	Ranking.Open = function(name) calls += 1 return realOpen(name) end
	local texts = { folder:GetAttribute("Thieves"), folder:GetAttribute("Time") }
	bia.profile.Data.Wallet = 9.5e12
	Ranking.Live()
	task.wait(0.3)
	r.live = { calls = calls, first = has("Now", BIA), rows = shown("Board_Now").rows, still = folder:GetAttribute("Thieves") == texts[1] and folder:GetAttribute("Time") == texts[2],
		here = HttpService:JSONDecode(folder:GetAttribute("Here"))[tostring(BIA)] }
	bia.profile.Data.Wallet = 8e12
	Ranking.Live()
	Ranking.Open = realOpen
	Statue.Set(ANA)
	r.simple = waitDoll(function() return true end) -- sem roupa: a do AnaCheck (uma conta que não existe) deu erro
	table.sort(notes)
	table.sort(events)
	r.notes, r.events = table.concat(notes, " "), table.concat(events, " ")
	table.clear(notes)
	Ranking.ReadAll()
	r.again = #notes

	-- 3) DataStore falhando: nada quebra e o painel fica como estava
	local keep, at = folder:GetAttribute("Now"), folder:GetAttribute("UpdatedAt")
	Ranking.Open = function() error("502: falha de mentira da conferência") end
	bia.profile.Data.Wallet += 5
	Economy.Push(bia)
	local good, bad = pcall(function() Ranking.WriteAll() Ranking.ReadAll() end)
	r.failing = { ok = good, err = if good then false else tostring(bad), same = folder:GetAttribute("Now") == keep and folder:GetAttribute("UpdatedAt") == at,
		stat = stat(bia) == math.floor(bia.profile.Data.Wallet + bia.profile.Data.Vault) }
	Ranking.Open = realOpen

	-- 4) saiu antes da gravação
	online = { ana }
	bia.profile.Data.Wallet = 7e12
	local want = math.floor(bia.profile.Data.Wallet + bia.profile.Data.Vault)
	local clock = os.clock()
	Ranking.OnPlayerRemoving(bia)
	r.leaveFast = os.clock() - clock
	Ranking.OnPlayerRemoving(bia)
	task.wait(3)
	r.left = { got = realOpen(C.NowStore):GetAsync(tostring(BIA)), want = want }

	-- a riqueza dos últimos níveis não cabe num inteiro do placar: vai comprimida e volta igual, em primeiro
	bia.profile.Data.Wallet = 3.4e21
	online = { bia }
	Ranking.WriteAll()
	online = {}
	r.huge = { ok = readUntil(function()
		local at, row = has("Now", BIA)
		return at == 1 and math.abs(row.Value / 3.4e21 - 1) < 1e-6
	end), kept = tostring(realOpen(C.NowStore):GetAsync(tostring(BIA))) }
	task.wait(0.3)
	r.huge.shown = shown("Board_Now").rows[1]
	pcall(function() realOpen(C.NowStore):RemoveAsync(tostring(BIA)) end)

	-- 5) save que não carregou não vai para o ranking
	local caio = fake(CAIO, "CaioCheck")
	caio.profile.CanSave = false
	caio.profile.Data.Wallet = 6e12
	online = { caio }
	Ranking.WriteAll()
	Ranking.OnPlayerRemoving(caio)
	task.wait(1.5)
	r.noSave = realOpen(C.NowStore):GetAsync(tostring(CAIO)) == nil

	-- 6) alguém de fora do servidor: o nome público vem do Roblox (a conta 1 é a oficial "Roblox")
	realOpen(C.NowStore):SetAsync("1", 9100000000000)
	readUntil(function() return has("Now", 1) end)
	local first, other = has("Now", 1)
	r.other = other and { place = first, name = other.Name }

	-- 7) o boneco: a roupa que nunca chega não segura nada; a de verdade entra; troca com o primeiro; sem ninguém, some
	task.wait(0.5)
	Statue.Set(nil)
	r.nobody = doll() == nil
	Config.Ranking.Statue.Timeout = 1
	Statue.Outfit = function() task.wait(30) error("tarde demais") end
	local t1 = os.clock()
	Statue.Set(2)
	r.setFast = os.clock() - t1
	r.slow = waitDoll(function(d) return not d.human end)
	Config.Ranking.Statue.Timeout = 20
	Statue.Outfit = realOutfit
	local template = Instance.new("Model") -- o modelo Coroa, de mentira: a peça Pivot embaixo e o corpo dela
	template.Name = "Coroa"
	for name, y in { Pivot = 0, DeMentira = 0.5 } do
		local p = Instance.new("Part")
		p.Name, p.Size, p.CFrame, p.Parent = name, if name == "Pivot" then Vector3.one * 0.1 else Vector3.new(1.4, 1, 1.4), CFrame.new(5, 7 + y, 9), template
	end
	local models = ReplicatedStorage:FindFirstChild("Models3D") or Instance.new("Folder")
	models.Name, models.Parent = "Models3D", ReplicatedStorage
	template.Parent = models
	Statue.Set(1)
	waitDoll(function(d) return d.human end)
	task.wait(3) -- o Humanoid liga a colisão do tronco quando entra no mundo: a do boneco tem de ficar desligada
	r.dressed = doll()
	Statue.Set(nil)
	r.gone = doll() == nil

	-- 8) o peso, com sete pessoas no servidor: a volta ao vivo do servidor, uma novidade na tela e o que vai pela rede
	Statue.Set = function() end
	local crowd = {}
	for i = 1, 7 do
		local p = fake(-24250100 - i, "Gente" .. i .. "Check")
		p.profile.Data.Wallet, p.played = 1e6 * i, 3600 * i
		p.profile.Data.Week = { Key = week, Earned = 0, Heists = 10 * i }
		crowd[i] = p
	end
	online = crowd
	Ranking.Live()
	local rounds = 200
	local t2 = os.clock()
	for k = 1, rounds do
		crowd[k % 7 + 1].profile.Data.Wallet += 5e6 -- toda volta alguém passa alguém
		Ranking.Live()
	end
	local moving = (os.clock() - t2) / rounds
	t2 = os.clock()
	for _ = 1, rounds do Ranking.Live() end
	local quietly = (os.clock() - t2) / rounds
	task.wait(0.5)
	t2 = os.clock()
	local spare = boards.Board_Now.Screen:Clone()
	spare.Gui.Paper:Destroy()
	local view = RankingBoards.Open(spare, "Board_Now")
	local build = os.clock() - t2
	local list = {}
	for i = 1, 10 do list[i] = { Id = i, Name = "Nome" .. i, Value = 1e6 * (11 - i), Mine = false } end
	view.Show(list, nil)
	t2 = os.clock()
	for k = 1, rounds do
		list[1], list[2] = list[2], list[1]
		list[5].Value += k
		view.Show(list, nil)
	end
	r.weight = { live = moving * 1000, idle = quietly * 1000, build = build * 1000, show = (os.clock() - t2) / rounds * 1000,
		bytes = #(folder:GetAttribute("Now") or "") + #(folder:GetAttribute("Thieves") or "") + #(folder:GetAttribute("Time") or "") + #(folder:GetAttribute("Here") or "") }
	online = {}
end)
r.err = if ok then false else tostring(err)
online = {}
wipe()
holders:Destroy()
return HttpService:JSONEncode(out)
"""


def check(result):
    lines, bad = [], 0

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    r = result["r"]
    broken = [f"{i['name']}: {i['err']}" for i in result["inits"] if not i["ok"]]
    row(not broken, f"os {len(result['inits'])} sistemas ligam {broken or ''}")
    row(not r.get("err"), f"a conferência inteira correu {r.get('err') or ''}")
    row(r.get("folder") is True, "ReplicatedStorage.Ranking existe")
    row(r.get("statStart") == 40 and r.get("statMoney") == 9e12 + 40, f"a coluna da lista de jogadores = carteira + cofre e muda com o dinheiro ({r.get('statStart')}, {r.get('statMoney')})")
    c = r.get("collect") or {}
    row(r.get("notEarned") == 0 and c.get("moved") == 40 and c.get("earned") == 0 and c.get("stat") == 9e12 + 40,
        f"recolher o cofre não é ganho, e a lista não muda ({c})")
    d = r.get("delivery") or {}
    row(d.get("done") is True and d.get("key") is True and 750 <= (d.get("earned") or 0) <= 770 and d.get("heists") == 1,
        f"a entrega soma no ganho e conta um roubo na semana ({d})")
    b = r.get("buy") or {}
    row(b.get("ok") is True and (b.get("spent") or 0) > 0 and (b.get("earned") or 0) >= (d.get("earned") or 1e18) and b.get("stat") is True,
        f"comprar gasta da lista do canto, mas não diminui o ganho da semana ({b})")
    t = r.get("turn") or {}
    row(re.fullmatch(r"\d{4}-\d\d", t.get("Key") or "") is not None and t.get("Key") != "2020-01" and 321 <= (t.get("Earned") or 0) < 750, f"semana virou: zera e conta só na nova ({t})")
    row(r.get("turnHeists") == 0 and t.get("Heists") == 4, f"e os roubos dela também ({r.get('turnHeists')}, {t.get('Heists')})")
    row((r.get("farm") or 0) >= 1, f"a renda da base conta como ganho ({r.get('farm')})")
    row(r.get("first") is True, "a primeira leitura publica as três listas e a hora")
    m = r.get("row") or {}
    row(r.get("read") is True and m.get("name") == "AnaCheck" and 0 <= (m.get("want") or 0) - (m.get("value") or 0) <= 60 and m.get("heists") == 1 and r.get("stored") == [7384, 4],
        f"grava e lê no OrderedDataStore de conferência: o jogador aparece no Top com o nome e o valor certos (want é o de agora: a base rendeu enquanto isso) ({m}, {r.get('stored')})")
    row(r.get("notes") == "" and r.get("again") == 0 and "top10" not in (r.get("events") or ""),
        f"lista com lugar sobrando: ninguém é avisado que entrou (com ela cheia: ranking_server_spec) ({r.get('notes')}; {r.get('events')})")
    v = r.get("live") or {}
    row(v.get("calls") == 0 and v.get("first") == 1 and (v.get("rows") or [""])[0].startswith("1 BiaCheck $9.5T") and v.get("still") is True and (v.get("here") or {}).get("Time") == 95000,
        f"ao vivo: quem passou sobe na hora, na lista e na tela, sem falar com o DataStore, e os painéis que não mudaram ficam quietos ({v})")
    f = r.get("failing") or {}
    row(f.get("ok") is True and f.get("same") is True and f.get("stat") is True, f"ranking com DataStore falhando: nada quebra e o painel fica como estava ({f})")
    g = r.get("left") or {}
    row(g.get("got") is not None and g.get("got") == g.get("want") and (r.get("leaveFast") or 9) < 0.05, f"saiu e gravou, sem segurar a saída ({g}, {r.get('leaveFast')} s)")
    h = r.get("huge") or {}
    row(h.get("ok") is True and h.get("shown") == "1 BiaCheck $3.4Sx", f"três sextilhões e pouco, num OrderedDataStore de verdade: em primeiro, com o valor certo ({h})")
    row(r.get("noSave") is True, "save que não carregou não entra no ranking")
    o = r.get("other") or {}
    row(o.get("name") == "Roblox", f"quem está em outro servidor aparece com o nome público da conta ({o})")
    sc = r.get("screens") or {}
    now, wk, tm = sc.get("now") or {}, sc.get("thieves") or {}, sc.get("time") or {}
    row((r.get("loading") or {}).get("status") == "Loading..." and not (r.get("loading") or {}).get("rows") and (r.get("empty") or {}).get("status") == "Nobody yet. Be the first!"
        and (r.get("garbage") or {}).get("status") == "Loading...", f"painel sem leitura diz que está carregando; lista vazia chama o primeiro ({r.get('loading')})")
    row((now.get("rows") or [""])[0] == "1 AnaCheck " + str(sc.get("want")).replace(",", ".") and len(now["rows"]) >= 2 and now["rows"][1].startswith("2 BiaCheck $") and now.get("status") == ""
        and wk.get("rows") == ["1 BiaCheck 4", "2 AnaCheck 1"] and tm.get("rows") == ["1 BiaCheck 26h 23min", "2 AnaCheck 2h 03min"], f"painel recebe as linhas ({now.get('rows')}; {wk.get('rows')}; {tm.get('rows')})")
    row(re.match(r"resets in \d+[dhm]", wk.get("turns") or "") is not None and now.get("turns") == "", f"o dos ladrões diz quando a semana vira ({wk.get('turns')})")
    row(all((b.get("face"), b.get("sibling"), b.get("font")) == ("Front", "Sibling", "LuckiestGuy") for b in (now, wk, tm)), f"a tela do painel é a da frente ({now.get('face')}, {now.get('font')})")
    row(now.get("canvas") == [930, 720] and now.get("size") == [930, 720], f"a tela tem a medida em que o RankingBoards desenha ({now.get('canvas')}, {now.get('count')} objetos)")
    w = r.get("weight") or {}
    row(0 < (w.get("live") or 0) < 2 and (w.get("idle") or 9) < 1 and (w.get("show") or 9) < 2 and (w.get("bytes") or 1e9) < 4000,
        "o peso com 7 pessoas: " + ", ".join(f"{k} {round(x, 3)}" for k, x in w.items()) + " (ms por volta; bytes de todas as listas juntas)")

    def stands(d):
        return bool(d) and d["count"] == 1 and d["loose"] == 0 and d["scripts"] == 0 and d["crown"] and abs(d["low"]) < 0.1 and 7 < d["top"] < 10.5 \
            and abs(d["x"]) < 0.4 and abs(d["z"]) < 0.6 and d["facing"] > 0.95 and d["crownUp"] > 0.3 and d["crownOff"] < 0.25

    row(stands(r.get("simple")) and not r["simple"]["human"], f"boneco do primeiro sem roupa: o simples, de coroa, em pé em cima do painel ({r.get('simple')})")
    row(r.get("nobody") is True and r.get("gone") is True, "ninguém no Top: sem boneco")
    row(stands(r.get("slow")) and not r["slow"]["human"] and (r.get("setFast") or 9) < 0.05, f"roupa que não chega: o pedido volta na hora ({r.get('setFast')} s) e entra o simples")
    row(stands(r.get("dressed")) and r["dressed"]["human"] and r["dressed"]["crownModel"], f"o primeiro com a roupa da conta (a conta 1) e a coroa do modelo ({r.get('dressed')})")
    errors = [q for q in result["logs"] if (q["kind"] == "MessageError" or re.search(r"\[(Ranking|RankingStatue|Economy|Carry)\]", q["text"])) and "de mentira" not in q["text"]]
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
    result = game_check.run_one("do ranking", script, "180s")
    if result is None:
        return 1
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
