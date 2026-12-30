#!/usr/bin/env python3
"""
Confere os 30 NÍVEIS DA BASE (Shared/LevelBook, LevelRules) num servidor do Roblox de verdade (Open Cloud, Luau Execution).

    python3 avenida/tools/smoke/niveis_check.py            # sai com 1 se algo falhar
    python3 avenida/tools/smoke/niveis_check.py --script   # só escreve o script

Os sistemas de verdade (Economy, Plots, Carry, Invasion, Treasures): o botão que sobe tudo junto, a base que cresce do 1 ao 30 (casa, prédio, muro, portão), o save de quem já
jogava, o roubo, o cofre do vizinho e os tesouros na escala de quem entrega, e os números gigantes no save e no placar. Os jogadores são tabelas e o Data é um gravador:
nenhum DataStore é tocado. Não exercitado: o desenho dos modelos, a festa na tela, o dedo e um celular de verdade.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import casa_check  # noqa: E402
import game_check  # noqa: E402

EXTRA_SYSTEMS = ("Bonus", "Trophies", "Treasures")

SERVER = r"""
	machines() scenes()
	local Book, Rules, Ranking, Format = require(Shared.LevelBook), require(Shared.LevelRules), require(Shared.RankingRules), require(Shared.Format)
	local Purchase = require(Shared.PurchaseRules)
	local states, sent, told = {}, {}, {}
	Registry.Tutorial = { Step = function(p) return p.profile.Data.Tutorial end, OnRobbed = function() end, OnDelivered = function() end, OnEvent = function() end }
	Registry.Remotes.State = { FireClient = function(_, who, state) states[who.Name] = state end }
	Registry.Remotes.Event = { FireClient = function(_, who, kind, data) table.insert(sent, { who = who.Name, kind = kind, data = data }) end }
	Registry.Remotes.Alarm = { FireClient = function() end }
	Registry.Remotes.NotifyPlayer = function(who, key, args) table.insert(told, who.Name .. " " .. key .. " " .. tostring(args and args.amount or "")) end
	Registry.Data.PlayTimeNow = function() return 5000 end
	if type(Registry.Remotes.Buy) ~= "table" or Registry.Remotes.Buy.OnServerInvoke == nil then -- o casa_check liga o Economy sem o pedido de compra
		Registry.Remotes.Buy = {}
		Registry.RateLimit = Registry.RateLimit or { Allow = function() return true end }
		Economy.Init()
	end
	r.opened = Book.Open -- (sem abrir nada à força: o que se compra aqui é o que o jogo vende)
	local function join(name, over)
		local p = fake(name, over)
		p.UserId = 9e9 + #people
		p.profile.CanSave, p.profile.Final = true, false
		p.CharacterAdded = noop
		Economy.OnLoaded(p)
		Plots.Assign(p)
		return p
	end
	local function builtOf(p) return Plots.Of(p):FindFirstChild("Built") end
	local function home(p) pivot(p, baseOf(Plots.IndexOf(p)) * CFrame.new(0, 0.1 + standing(p), 20)) end
	local function last(who, kind) for k = #sent, 1, -1 do if sent[k].who == who.Name and sent[k].kind == kind then return sent[k].data end end return nil end
	local function deliver(p, m)
		home(p)
		if not Carry.Give(p, m) then return "não pegou" end
		local seen = p.Character:GetAttribute("Carrying")
		waitFor(function() return not Carry.IsCarrying(p) end, 3)
		return (last(p, "Delivered") or {}).amount, seen
	end

	-- 1) o botão: do 1 ao 30, um nível por vez, e a base acompanha
	local ana = join("Ana", { Tutorial = 6, House = 1, Fence = 1, Farm = 1, Wallet = 0, Treadmill = { Tier = 1, Level = 0, Bar = 0 } })
	home(ana)
	task.wait(0.2)
	r.poor = { Registry.Remotes.Buy.OnServerInvoke(ana, "Level") }
	r.old = {}
	for _, kind in { "House", "Fence", "Farm", "Treadmill" } do table.insert(r.old, tostring(select(2, Registry.Remotes.Buy.OnServerInvoke(ana, kind)))) task.wait(0.25) end
	r.levels, r.bad = {}, {}
	local from = os.clock()
	local function look(level)
		local built = builtOf(ana)
		local ore, index, step = Rules.Ore(level)
		local tower, floors = built:FindFirstChild("Tower"), Rules.Floors(level)
		local gate, fence = built:FindFirstChild("Gate"), built:FindFirstChild("Fence")
		local base, high, back, wide = baseOf(Plots.IndexOf(ana)), 0, 0, 0
		for _, d in if tower then tower:GetDescendants() else {} do
			if d:IsA("BasePart") and (d.Name == "Body" or d.Name == "Annex") then
				local at = base:PointToObjectSpace(d.Position)
				high, back, wide = math.max(high, at.Y + d.Size.Y / 2), math.min(back, at.Z - d.Size.Z / 2), math.max(wide, math.abs(at.X) + d.Size.X / 2)
				if not d.CanCollide then table.insert(r.bad, level .. ": " .. d.Name .. " não segura") end
			end
		end
		if (if tower then #tower:GetChildren() else 0) ~= #floors then table.insert(r.bad, level .. ": andares") end
		if not gate or gate:GetAttribute("Level") ~= index or math.abs(gate.Size.Y - ore.High) > 0.01 then table.insert(r.bad, level .. ": portão") end
		if not fence or not fence:FindFirstChild("FenceFrontL") or not fence.FenceFrontL.CanCollide then table.insert(r.bad, level .. ": muro") end
		if back < -64 or wide > 15.1 then table.insert(r.bad, level .. ": saiu do lugar") end
		if Plots.Of(ana):GetAttribute("BaseLevel") ~= level then table.insert(r.bad, level .. ": BaseLevel") end
		return { level, ana.profile.Data.House, ana.profile.Data.Fence, ana.profile.Data.Treadmill.Tier, #floors, math.floor(high + 0.5) }
	end
	table.insert(r.levels, look(1))
	for level = 2, 30 do
		ana.profile.Data.Wallet = Config.Farm.Costs[level] + 7
		task.wait(0.21) -- o limite de pedidos do Buy
		local ok, why = Registry.Remotes.Buy.OnServerInvoke(ana, "Level")
		if not ok then table.insert(r.bad, level .. ": " .. tostring(why)) end
		local life = 100 + 10 * (level - 1) -- a vida sobe com a base, e enche na hora
		if ana.Character:GetAttribute("MaxStamina") ~= life or ana.Character:GetAttribute("Stamina") ~= life then table.insert(r.bad, level .. ": vida " .. tostring(ana.Character:GetAttribute("MaxStamina"))) end
		if level < 17 and ana.profile.Data.Wallet ~= 7 then table.insert(r.bad, level .. ": troco " .. ana.profile.Data.Wallet) end
		table.insert(r.levels, look(level))
	end
	r.time = math.floor((os.clock() - from) * 1000 / 29 - 210)
	ana.profile.Data.Wallet = 1e22
	task.wait(0.25)
	r.top = { Registry.Remotes.Buy.OnServerInvoke(ana, "Level") }
	r.bought = { (last(ana, "Bought") or {}).kind, ana.Character:FindFirstChildOfClass("Humanoid") and math.floor(ana.Character:FindFirstChildOfClass("Humanoid").WalkSpeed * 100 + 0.5) / 100 }
	task.wait(0.5)
	r.state = { states.Ana.Farm, states.Ana.Income, states.Ana.VaultCap }
	-- o que tem preço de loja acompanha a base (LevelRules.Price): no 30, o fôlego cobra o preço do 30, e nem um centavo a menos serve
	do
		local data, price = ana.profile.Data, Rules.Price(800, 30)
		local wallet = data.Wallet
		task.wait(0.25)
		data.Wallet = price * 0.99
		local short = tostring(select(2, Registry.Remotes.Buy.OnServerInvoke(ana, "Stamina")))
		task.wait(0.25)
		data.Wallet = price * 3
		local ok = Registry.Remotes.Buy.OnServerInvoke(ana, "Stamina")
		r.stamina = { short, ok, (price * 3 - data.Wallet) / price, data.Stamina, price / Config.Farm.Income[30], 800 / Config.Farm.Income[10] }
		data.Wallet = wallet
	end

	-- 2) o que se rouba vale na escala de quem entrega; e o cofre do outro, os mesmos segundos da máquina
	local bia = join("Bia", { Tutorial = 6, House = 1, Farm = 1, Wallet = 0 })
	r.shop = { { deliver(ana, { Kind = "shop", ShopId = "Pastelaria", Amount = 60 }) }, { deliver(bia, { Kind = "shop", ShopId = "Pastelaria", Amount = 60 }) }, Rules.Loot(30) }
	r.vault = { { deliver(bia, { Kind = "invasion", Amount = Config.Farm.Income[30] * 100, Level = 30, VictimId = 1 }) }, { deliver(ana, { Kind = "invasion", Amount = 200, Level = 1, VictimId = 1 }) } }
	-- os tesouros rendem a mesma parte da base
	r.treasures = { Registry.Treasures.Income(ana), Registry.Treasures.Income(bia), Rules.Scale(30) }

	-- 3) o save de quem já jogava, pelo Data de verdade
	local function migrated(over)
		local data = defaultData()
		for k, v in over do data[k] = v end
		Rules.Migrate(data) Rules.Raise(data)
		return { data.Farm, data.House, data.Fence, data.Treadmill.Tier, data.Levels }
	end
	r.saves = { migrated({}), migrated({ House = 4, Fence = 3, Farm = 3 }), migrated({ House = 2, Farm = 6 }), migrated({ House = 4, Fence = 3, Farm = 10, Treadmill = { Tier = 5, Level = 80, Bar = 0 } }) }

	-- 4) os números gigantes: no save, no texto e no placar
	r.json = pcall(function()
		local back = HttpService:JSONDecode(HttpService:JSONEncode({ Wallet = 1e21, Vault = 8.8e16 * 1200 }))
		assert(back.Wallet == 1e21 and math.abs(back.Vault / (8.8e16 * 1200) - 1) < 1e-12)
	end)
	r.text = { Format.Short(1e21), Format.Short(8.8e16), Format.Number(1246875, 0, "."), Format.Number(2.5e12), Format.Short(-1.5e18) }
	r.board = { pcall(function() return Ranking.Unpack(Ranking.Pack(1e21)) / 1e21 end) }
	local stat = Instance.new("IntValue")
	stat.Value = math.min(1e21, 9e18)
	r.stat = stat.Value > 8e18
"""


def build():
    casa_check.WANTED = tuple(casa_check.WANTED) + tuple(s for s in EXTRA_SYSTEMS if s not in casa_check.WANTED)
    names = ", ".join(json.dumps(s) for s in casa_check.systems())
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(casa_check.game_sources()),
        f"local SYSTEMS = {{ {names} }}",
        casa_check.HOOK, game_check.default_data(), casa_check.HEAD, casa_check.BODY, SERVER, casa_check.TAIL,
    ])


def near(a, b):
    return isinstance(a, (int, float)) and abs(a / b - 1) < 1e-6


def check(result):
    bad = [0, 0]

    def row(ok, text):
        bad[0 if ok else 1] += 1
        print(("ok     " if ok else "FALHOU ") + text)

    g = result["r"].get
    row(all(i["ok"] for i in result["inits"]), f"os sistemas ligam ({[i for i in result['inits'] if not i['ok']] or len(result['inits'])})")
    row(not g("err"), f"a conferência roda até o fim {g('err') or ''}")
    row(g("poor") == [False, "NO_MONEY"], f"sem dinheiro não sobe ({g('poor')})")
    row(g("old") == ["NOT_FOR_SALE"] * 4, f"casa, cercado, máquina e esteira não se vendem mais separadas ({g('old')})")
    levels = g("levels") or []
    row(len(levels) == 30 and [n[0] for n in levels] == list(range(1, 31)), f"do 1 ao 30, um por vez ({len(levels)})")
    row(g("bad") == [], f"em cada nível: os andares, o portão, o muro, o lugar, a vida (100 a 390 sem treino) e o troco ({g('bad')})")
    by = {n[0]: n[1:] for n in levels}
    row([by.get(n) for n in (1, 2, 3, 4, 7, 11, 30)] == [[1, 1, 1, 0, 0], [1, 1, 1, 1, 8], [1, 1, 1, 1, 16], [2, 2, 1, 1, 16], [3, 3, 2, 2, 35], [4, 4, 4, 3, 60], [4, 8, 5, 7, 176]],
        f"casa, muro, esteira, pavimentos e altura do prédio ({[by.get(n) for n in (1, 2, 3, 4, 7, 11, 30)]})")
    tall = [by[n][4] for n in range(3, 31) if n in by]  # (o 4 troca o andar de madeira pelos dois de pedra, da mesma altura; daí em diante todo nível cresce)
    row(len(tall) == 28 and tall[1] >= tall[0] and all(b - a >= 5 for a, b in zip(tall[1:], tall[2:])), f"o prédio cresce em todo nível ({tall})")
    print(f"       refazer a base: {g('time')} ms em média")
    row(g("top") == [False, "MAX_LEVEL"], f"no 30 acabou ({g('top')})")
    row((g("bought") or [""])[0] == "Level" and (g("bought") or [0, 0])[1] == 27, f"a tela é avisada, e as pernas ganham 3 studs/s ({g('bought')})")
    s = g("state") or [0, 0, 0]
    row(s[0] == 30 and s[1] >= 8.8e16 and near(s[2], s[1] * 20 * 60), f"a tela recebe o nível, a renda e o cofre de 20 minutos ({s})")
    shop = g("shop") or [[0, 0], [0, 0], 1]
    row(near(shop[0][0], 60 * shop[2]) and near(shop[0][1], 60 * shop[2]) and shop[1] == [60, 60], f"o mesmo caixa: no 30 vale {shop[0]}, no 1 vale {shop[1]}")
    v = g("vault") or [[0], [0]]
    row(v[0][0] == 200 and near(v[1][0], 8.8e18), f"o cofre do outro: 100 segundos da máquina de quem leva ({v})")
    t = g("treasures") or [0, 0, 1]
    row(t[1] == 1 and near(t[0], t[2]), f"a coxinha de ouro rende na escala da base ({t})")
    row(g("saves") == [[1, 1, 1, 1, 1], [8, 4, 3, 3, 1], [6, 2, 2, 2, 1], g("saves")[3] if g("saves") else None] and g("saves")[3][0] >= 10 and g("saves")[3][3] == 5,
        f"quem já jogava: o que gastou virou nível, e nada baixou ({g('saves')})")
    row(g("json") is True, f"o save aceita um sextilhão ({g('json')})")
    row(g("text") == ["1Sx", "88Qa", "1.246.875", "2.5T", "-1.5Qi"], f"os textos ({g('text')})")
    row((g("board") or [False])[0] is True and near(g("board")[1], 1) and g("stat") is True, f"o placar guarda e devolve um sextilhão ({g('board')}, {g('stat')})")
    b = g("stamina") or [0] * 6
    row(b[:2] == ["NO_MONEY", True] and near(b[2], 1) and b[3] == 1 and abs(b[4] / b[5] - 1) < 0.06, f"no 30 o fôlego custa os mesmos segundos da máquina que no 10 ({b})")
    row(g("opened") == 30, f"os 30 níveis estão à venda ({g('opened')})")
    return bad


def main():
    script = build()
    if "--script" in sys.argv:
        print(script)
        return 0
    result = game_check.run_one("dos níveis", script, "180s")
    good, wrong = check(result) if result else (0, 1)
    print(f"\n{good} ok, {wrong} falharam")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
