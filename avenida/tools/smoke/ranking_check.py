#!/usr/bin/env python3
"""
Confere o ranking dos mais ricos num servidor do Roblox de verdade (Open Cloud, Luau Execution).

    python3 avenida/tools/smoke/ranking_check.py            # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/ranking_check.py --script   # só imprime o script Luau que seria enviado

O molde do museum_check: os módulos de verdade de avenida/src no lugar dos do lugar publicado e jogadores falsos (tabela com UserId e um
corpo). O dinheiro anda pelo código do jogo (Economy, Carry) e o Top 10 vai e volta pelo OrderedDataStore do Roblox, sempre nos stores
com "_check" no fim do nome (nunca os de verdade); no fim as linhas da conferência são apagadas. Não exercitado aqui: a lista de
jogadores desenhada pelo Roblox (a sessão não tem jogador) e o tempo das voltas de gravar e ler.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import museum_check  # noqa: E402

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


def build_script():
    order = [s for s in game_check.systems() if s in WANTED]
    if set(order) != set(WANTED):
        raise SystemExit("o Main.server.luau não liga todos os sistemas do ranking")
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(game_sources()),
        "local SYSTEMS = { " + ", ".join(json.dumps(s) for s in order) + " }",
        game_check.default_data(),
        museum_check.HEAD, BODY,
    ])


BODY = r"""
do
	local old = ReplicatedStorage:FindFirstChild("Ranking")
	if old then old:Destroy() end
end
local Config = require(Shared.Config)
local Rules = require(Shared.RankingRules)
local C = Config.Ranking
for name in table.clone(Config.Models) do Config.Models[name] = nil end

-- gravadores no lugar dos remotes, do save e dos terrenos
local notes = {}
local quiet = { FireClient = function() end, FireAllClients = function() end }
local Registry = require(GameFolder.Registry)
Registry.Remotes = { Event = quiet, Effect = quiet, State = quiet, Buy = {},
	NotifyPlayer = function() end, NotifyAll = function(key, args) table.insert(notes, key .. ":" .. tostring(args.name)) end }
Registry.Data = { Get = function(p) return p.profile end }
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
	local v = list and list:FindFirstChild("Dinheiro")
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

local ANA, BIA, CAIO = -24250001, -24250002, -24250003
local week = Rules.WeekKey(os.time(), C.UtcOffset)
local realOpen = Ranking.Open
local function wipe()
	for _, id in { ANA, BIA, CAIO, 1 } do
		for _, name in { C.NowStore, C.WeekPrefix .. week } do
			pcall(function() realOpen(name):RemoveAsync(tostring(id)) end)
		end
	end
end

local ok, err = pcall(function()
	wipe()
	task.wait(1)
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
	r.delivery = { done = not Carry.IsCarrying(ana), earned = ana.profile.Data.Week.Earned, key = ana.profile.Data.Week.Key == week }
	rig:Destroy()
	ana.Character = nil
	-- comprar gasta, mas não desconta do ganho
	before = ana.profile.Data.Wallet
	local bought, why = Registry.Remotes.Buy.OnServerInvoke(ana, "House")
	task.wait(0.4)
	r.buy = { ok = bought, why = why, spent = before - ana.profile.Data.Wallet, earned = ana.profile.Data.Week.Earned,
		stat = stat(ana) == math.floor(ana.profile.Data.Wallet + ana.profile.Data.Vault) }
	-- semana virou: chave velha no save
	local bia = fake(BIA, "BiaCheck")
	bia.profile.Data.Week = { Key = "2020-01", Earned = 9e9 }
	Ranking.Earned(bia, 321)
	r.turn = bia.profile.Data.Week
	-- a renda da base conta sozinha (o laço do Economy, de segundo em segundo)
	local e0 = bia.profile.Data.Week.Earned
	Economy.OnLoaded(bia)
	task.wait(Config.Economy.FarmTick * 2.5)
	r.farm = bia.profile.Data.Week.Earned - e0

	-- 2) gravar e ler de verdade (stores "_check"). Primeira leitura: ninguém é avisado
	task.wait(1)
	Ranking.ReadAll()
	r.first = board("Now") ~= nil and board("Week") ~= nil and type(folder:GetAttribute("UpdatedAt")) == "number"
	table.clear(notes)
	online = { ana, bia }
	bia.profile.Data.Wallet = 8e12
	Ranking.WriteAll()
	r.read = readUntil(function() return has("Now", ANA) and has("Now", BIA) and has("Week", ANA) and has("Week", BIA) end)
	local place, row = has("Now", ANA)
	local _, weekRow = has("Week", ANA)
	r.row = row and { place = place, name = row.Name, value = row.Value, want = math.floor(ana.profile.Data.Wallet + ana.profile.Data.Vault), week = weekRow and weekRow.Value }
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
    row(r.get("statStart") == 40 and r.get("statMoney") == 9e12 + 40, f"leaderstats.Dinheiro = carteira + cofre e muda com o dinheiro ({r.get('statStart')}, {r.get('statMoney')})")
    c = r.get("collect") or {}
    row(r.get("notEarned") == 0 and c.get("moved") == 40 and c.get("earned") == 0 and c.get("stat") == 9e12 + 40,
        f"recolher o cofre não é ganho, e a lista não muda ({c})")
    d = r.get("delivery") or {}
    row(d.get("done") is True and d.get("key") is True and 750 <= (d.get("earned") or 0) <= 770,
        f"a entrega soma no ganho da semana ({d})")
    b = r.get("buy") or {}
    row(b.get("ok") is True and (b.get("spent") or 0) > 0 and (b.get("earned") or 0) >= (d.get("earned") or 1e18) and b.get("stat") is True,
        f"comprar gasta da lista do canto, mas não diminui o ganho da semana ({b})")
    t = r.get("turn") or {}
    row(re.fullmatch(r"\d{4}-\d\d", t.get("Key") or "") is not None and t.get("Key") != "2020-01" and 321 <= (t.get("Earned") or 0) < 400, f"semana virou: zera e conta só na nova ({t})")
    row((r.get("farm") or 0) >= 1, f"a renda da base conta como ganho ({r.get('farm')})")
    row(r.get("first") is True, "a primeira leitura publica as duas listas e a hora")
    m = r.get("row") or {}
    row(r.get("read") is True and m.get("name") == "AnaCheck" and 0 <= (m.get("want") or 0) - (m.get("value") or 0) <= 60 and (m.get("week") or 0) >= 750,
        f"grava e lê no OrderedDataStore de conferência: o jogador aparece no Top com o nome e o valor certos (want é o de agora: a base rendeu enquanto isso) ({m})")
    row(r.get("notes") == "RANKING_ENTERED:AnaCheck RANKING_ENTERED:BiaCheck RANKING_ENTERED_WEEK:AnaCheck RANKING_ENTERED_WEEK:BiaCheck" and r.get("again") == 0
        and len(re.findall(r"top10_(?:geral|semana):", r.get("events") or "")) == 4,
        f"aviso só para quem entrou, uma vez, com o nome público ({r.get('notes')}; de novo: {r.get('again')})")
    f = r.get("failing") or {}
    row(f.get("ok") is True and f.get("same") is True and f.get("stat") is True, f"ranking com DataStore falhando: nada quebra e o painel fica como estava ({f})")
    g = r.get("left") or {}
    row(g.get("got") is not None and g.get("got") == g.get("want") and (r.get("leaveFast") or 9) < 0.05, f"saiu e gravou, sem segurar a saída ({g}, {r.get('leaveFast')} s)")
    row(r.get("noSave") is True, "save que não carregou não entra no ranking")
    o = r.get("other") or {}
    row(o.get("name") == "Roblox", f"quem está em outro servidor aparece com o nome público da conta ({o})")
    errors = [q for q in result["logs"] if (q["kind"] == "MessageError" or re.search(r"\[(Ranking|Economy|Carry)\]", q["text"])) and "falha de mentira" not in q["text"]]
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
