#!/usr/bin/env python3
"""
Confere o RESETAR VOLTA PARA A BASE (Game/Reset, Config.Reset) num servidor do Roblox de verdade (Open Cloud, Luau Execution).

    python3 avenida/tools/smoke/reset_check.py            # confere
    python3 avenida/tools/smoke/reset_check.py --script   # só escreve o script Luau que seria enviado

Os terrenos, a economia, o malote, a invasão e a casa são os do jogo, no mapa publicado; os jogadores são de mentira (uma tabela com um corpo R15) e
nenhum DataStore é tocado. O LoadCharacter é um dublê que faz o que o do Roblox faz: apaga o corpo e põe o novo no RespawnLocation, se ele estiver
ligado; senão, no SpawnLocation da praça. Confere o ponto de nascer de cada um dos sete terrenos, o malote que fica na rua, quem estava dentro da
casa dos outros, quem está preso, o respiro e o corpo que o Roblox leva para a praça depois de nascer.
Não exercitado: o botão do menu do Roblox, o LoadCharacter com um jogador de verdade, a tela e um celular.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import casa_check  # noqa: E402
import game_check  # noqa: E402

casa_check.WANTED = casa_check.WANTED + ("Reset",)


def script():
    names = ", ".join(json.dumps(s) for s in casa_check.systems())
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(casa_check.game_sources()),
        f"local SYSTEMS = {{ {names} }}",
        casa_check.HOOK, game_check.default_data(), casa_check.HEAD, REMOTE, casa_check.BODY, RESET, casa_check.TAIL,
    ])


REMOTE = r"""
r.remote = ReplicatedStorage.Remotes:FindFirstChild("Reset") ~= nil and ReplicatedStorage.Remotes.Reset.ClassName
"""

RESET = r"""
	machines() scenes()
	Inv.OpenFor = 200 -- só neste teste: a casa roubada fica aberta até o fim
	local Reset, C_ = Registry.Reset, Config.Reset
	local plaza = Workspace:FindFirstChild("Spawn", true)
	r.plaza = plaza and plaza.ClassName
	local loads, seen, lost = {}, {}, {} -- quantas vezes cada um nasceu; como estava o ponto de nascer na hora; quem o Roblox leva para a praça
	local function born(p)
		p.LoadCharacter = function(self)
			loads[self.Name] = (loads[self.Name] or 0) + 1
			local spot = self.RespawnLocation
			local on = spot ~= nil and spot.Enabled
			seen[self.Name] = { spot ~= nil, on, on and spot:IsDescendantOf(Plots.Models()[Plots.IndexOf(self)]) }
			local old = self.Character
			self.Character = body(self.Name)
			old:Destroy()
			pivot(self, (if on and not lost[self.Name] then spot.CFrame else plaza.CFrame) * CFrame.new(0, standing(self) + 0.1, 0))
		end
		return p
	end
	local function home(p) local i = Plots.IndexOf(p) return i ~= nil and Plots.IsInside(p, Plots.Models()[i], true) end
	local function count_(key) local n = 0 for _, k in notes do if k == key then n += 1 end end return n end

	-- 1) o ponto de nascer dos sete terrenos: só dela, ligado só na hora, no chão e com espaço para o corpo
	local crowd = {}
	r.spots, r.props = {}, {}
	for n = 1, Config.Map.PlotCount do
		local p = born(fake("Gente" .. n, { House = (n - 1) % 4 + 1, Farm = 3 }))
		table.insert(crowd, p)
		Plots.Assign(p)
		pivot(p, plaza.CFrame * CFrame.new(60, 3, 0))
		local done = Reset.Ask(p)
		local plot = Plots.Models()[Plots.IndexOf(p)]
		local spot = plot:FindFirstChild("HomeSpawn")
		local drop, inside_ = footing(p, spot.CFrame * CFrame.new(0, standing(p) + 0.1, 0))
		table.insert(r.spots, { done, home(p), seen[p.Name], math.floor(drop * 100) / 100, inside_ or false })
		table.insert(r.props, { spot.ClassName, spot.Enabled, spot.Neutral, spot.Duration, spot.Transparency, spot.CanCollide or spot.CanTouch or spot.CanQuery, spot.Anchored, #plot:GetChildren() })
	end
	-- de novo, depois do respiro: o mesmo ponto, sem criar outro
	local one = crowd[1]
	local before = #Plots.Models()[Plots.IndexOf(one)]:GetChildren()
	local again, why = Reset.Ask(one)
	r.rest = { again, why, count_("Gente1 RESET_WAIT"), loads.Gente1 }
	C_.Rest = 0.2 -- só neste teste
	Reset.OnPlayerRemoving(one)
	Reset.Ask(one)
	r.twice = { loads.Gente1, #Plots.Models()[Plots.IndexOf(one)]:GetChildren() - before, home(one) }
	for _, p in crowd do -- libera os terrenos para o resto
		Plots.Release(p)
		p.Character:Destroy()
		table.remove(people, table.find(people, p))
	end

	-- 2) com o malote na mão, na rua: ele fica no chão onde a pessoa estava, com o valor inteiro, e ela volta sem ele
	local ana, beto, caio = born(fake("Ana", { House = 2, Farm = 6 })), born(fake("Beto", { House = 1 })), born(fake("Caio", { House = 1 }))
	local a = Plots.Assign(ana)
	Plots.Assign(beto) Plots.Assign(caio)
	for _, p in people do p.profile.CanSave, p.profile.Final = true, false end
	ana.profile.Data.Vault = 4000
	goIn(beto, a, "RaidPrompt")
	walk(beto, hallOf(a), { 0, -35.4 })
	press(beto, vaultPrompt(a, "StealPrompt"))
	local had, whole = Carry.IsCarrying(beto), ana.profile.Data.Vault * Inv.StealCut / (1 - Inv.StealCut) -- o que levou, pela conta do que ficou no cofre
	walk(beto, hallOf(a), { 0, -1.3 })
	waitFor(function() return beto.attrs.HomeIn == nil end, 3)
	task.wait(0.5)
	local street = baseOf(a) * CFrame.new(0, Config.PlotLook.FloorTop + standing(beto), 46)
	pivot(beto, street)
	task.wait(0.3)
	local wallet, vault = beto.profile.Data.Wallet, beto.profile.Data.Vault
	local done = Reset.Ask(beto)
	local bag = waitFor(function() return bagOnFloor("invasion") ~= nil end, 2) and bagOnFloor("invasion")
	local where = bag and bag:GetPivot().Position
	r.bag = { had, done, bag ~= nil and math.abs(bag:GetAttribute("Amount") / whole - 1) < 0.03, where and math.floor(((where - street.Position) * Vector3.new(1, 0, 1)).Magnitude * 10) / 10 or 99, Carry.IsCarrying(beto), home(beto),
		beto.profile.Data.Wallet - wallet, beto.profile.Data.Vault - vault, count_("Beto RESET_BAG") }

	-- 3) dentro da casa dos outros: volta para a dele, e a casa fica sem ninguém
	goIn(caio, a, "RaidPrompt")
	local was = caio.attrs.HomeIn
	waitFor(function() return Plots.Models()[a]:GetAttribute("Robber") == caio.UserId end, 2)
	local robber = Plots.Models()[a]:GetAttribute("Robber") == caio.UserId
	r.guest = { was == a, robber, (Reset.Ask(caio)), caio.attrs.HomeIn == nil, Home.InsideOf(caio) == nil, home(caio), count_("Caio RESET_BAG") }
	r.guest2 = waitFor(function() return Plots.Models()[a]:GetAttribute("Robber") == nil end, 2)

	-- 4) preso: recusado, e nada é desfeito
	Registry.Jail = { IsJailed = function(p) return p == caio end }
	goIn(caio, a, "RaidPrompt")
	local n = loads.Caio
	task.wait(0.4)
	local ok_, key = Reset.Ask(caio)
	r.jail = { ok_, key, loads.Caio == n, caio.attrs.HomeIn == a, count_("Caio RESET_JAILED") }
	Registry.Jail = nil

	-- 5) o Roblox leva o corpo novo para a praça: o próprio pedido o devolve; e, se for depois, a vigia do corpo que nasceu
	lost.Ana = true
	pivot(ana, street)
	r.plaza1 = { (Reset.Ask(ana)), home(ana) }
	lost.Ana = nil
	task.spawn(Reset.Born, ana, ana.Character)
	task.wait(0.25)
	pivot(ana, plaza.CFrame * CFrame.new(0, standing(ana) + 0.1, 0))
	r.plaza2 = { home(ana), waitFor(function() return home(ana) end, 0.6) }
	task.wait(C_.Hold)
	pivot(ana, plaza.CFrame * CFrame.new(0, standing(ana) + 0.1, 0)) -- passado o Hold, quem anda até a praça fica na praça
	task.wait(0.4)
	r.plaza3 = home(ana)

	-- 6) quem ainda não tem terreno nasce na praça, sem erro
	local davi = born(fake("Davi", { House = 1 }))
	pivot(davi, street)
	r.none = { (Reset.Ask(davi)), Plots.IndexOf(davi) == nil, seen.Davi, math.floor((rootOf(davi).Position - plaza.Position).Magnitude) }
"""


def check(result):
    lines, bad = [], 0

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    get = result["r"].get
    row(all(i["ok"] for i in result["inits"]), f"os sistemas ligam ({[i for i in result['inits'] if not i['ok']] or len(result['inits'])})")
    row(not get("err"), f"tudo roda sem erro {get('err') or ''}")
    row(get("remote") == "RemoteEvent" and get("plaza") == "SpawnLocation", f"o remoto do pedido existe, e a praça tem o ponto de nascer dela ({get('remote')}, {get('plaza')})")
    s = get("spots") or []
    row(len(s) == 7 and all(x[0] is True and x[1] is True for x in s), f"os sete voltam para dentro do cercado deles ({[x[:2] for x in s]})")
    row(len(s) == 7 and all(x[2] == [True, True, True] for x in s), "o corpo novo já nasce lá: o ponto é o do terreno da pessoa e está ligado na hora")
    row(len(s) == 7 and all(-0.2 <= x[3] <= 0.6 and x[4] is False for x in s), f"no chão, e sem nada no lugar do corpo ({[x[3:] for x in s]})")
    p = get("props") or []
    row(len(p) == 7 and all(x[:7] == ["SpawnLocation", False, True, 0, 1, False, True] for x in p), f"o ponto fica desligado, invisível e não segura ninguém ({p[:1]})")
    row(get("rest") == [False, "RESET_WAIT", 1, 1], f"de novo no mesmo segundo: recusado com aviso ({get('rest')})")
    row(get("twice") == [2, 0, True], f"depois do respiro vale, e usa o mesmo ponto ({get('twice')})")
    b = get("bag") or [False] * 9
    row(b[0] is True and b[1] is True and b[2] is True and b[3] <= 6, f"com o malote: ele cai onde a pessoa estava, com o valor inteiro ({b[:4]})")
    row(b[4:] == [False, True, 0, 0, 1], f"e ela volta sem ele, sem ganhar nada, com o aviso ({b[4:]})")
    row(get("guest") == [True, True, True, True, True, True, 0] and get("guest2") is True, f"dentro da casa dos outros: volta para a dela, e o alarme de lá acaba ({get('guest')}, {get('guest2')})")
    row(get("jail") == [False, "RESET_JAILED", True, True, 1], f"preso: recusado com aviso, e nada muda ({get('jail')})")
    row(get("plaza1") == [True, True], f"o Roblox pôs o corpo na praça: o pedido o leva para casa ({get('plaza1')})")
    row(get("plaza2") == [False, True], f"e, se for depois de nascer, a vigia leva ({get('plaza2')})")
    row(get("plaza3") is False, "passado o primeiro segundo, quem vai à praça fica na praça")
    n = get("none") or [None] * 4
    row(n[:3] == [True, True, [False, False, False]] and n[3] <= 8, f"sem terreno: nasce na praça, sem erro ({n})")
    errors = [q["text"][:240] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Reset|Home|Plots|Carry|Economy|Invasion)\]", q["text"])]
    row(not errors, f"nenhum erro na Saída {errors[:4] if errors else ''}")
    return lines, bad


def main():
    if "--script" in sys.argv:
        print(script())
        return 0
    result = game_check.run_one("do resetar", script(), "240s")
    if result is None:
        return 1
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
