#!/usr/bin/env python3
"""
Confere a ficha limpa com a casa por dentro, num servidor do Roblox de verdade (Open Cloud): a pessoa segura o carimbo DENTRO do salão, a casa volta
ao nível 1, ela sai para a rua sem ficar presa, entra de novo, e a estante e as redomas continuam com o que ela roubou. Usa o mundo do casa_check
(jogadores falsos; a física, as cenas e a tela não rodam aqui).

    python3 avenida/tools/smoke/renascer_salao_check.py            # confere
    python3 avenida/tools/smoke/renascer_salao_check.py --script   # só imprime o script Luau que seria enviado
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import casa_check as c  # noqa: E402
import game_check  # noqa: E402

c.WANTED = c.WANTED + ("Bonus", "Trophies", "Rebirth")
ON = r"""
	local RB, TR = Config.Rebirth, require(Shared.TrophyRules)
	RB.Enabled = true -- só neste teste
	local saves = 0
	Registry.Data.Default, Registry.Data.Save = defaultData, function() saves += 1 end
	Registry.RateLimit = { Allow = function() return true end }
	Registry.Combat.GiveWeapons = function() end
	Registry.Analytics = { Log = function() end } -- o serviço de verdade não aceita jogador falso
	local items = {}
	for _, id in { "Coxinha", "Coroa", "DiamanteGigante" } do items[id] = 1 end
	local ana = fake("Ana", { House = RB.Need.House, Fence = RB.Need.Fence, Farm = RB.Need.Farm, Wallet = RB.Price[1] + 777, Vault = 500, Night = { Money = 40, Away = 100 },
		Pistons = { Ferro = 1, Aco = 0, Blindado = 0 }, Trophies = { Items = items, Paid = {} } })
	ana.profile.CanSave, ana.profile.Final = true, false
	local a = Plots.Assign(ana)
	Registry.Rebirth.OnLoaded(ana)
	local hall = Workspace.Homes["Home" .. a]
	local function shelf() local s = builtOf(a):FindFirstChild("Shelf") local x = s and s:FindFirstChild("Anchor") if not x then return nil end local v = hallOf(a):PointToObjectSpace(x.Position) return { v.X, v.Y, v.Z } end
	local function pieces() local n = 0 for _, d in builtOf(a):GetDescendants() do if d:IsA("BasePart") then n += 1 end end return n end
	r.before = { hall:GetAttribute("Level"), shelf(), pieces() }
	r.goIn = goIn(ana, a, "EnterPrompt")
	-- anda até o meio do salão, que muda de tamanho de móvel quando a casa volta ao nível 1
	r.walk = walk(ana, hallOf(a), { 0, -20 }) or "andou"
	r.where = at(ana, hallOf(a))
	r.start = { Registry.Rebirth.Start(ana) }
	task.wait(RB.Hold)
	r.stamp = { Registry.Rebirth.Stamp(ana) }
	r.data = { ana.profile.Data.House, ana.profile.Data.Farm, ana.profile.Data.Wallet, ana.profile.Data.Rebirth.Count }
	r.kept = HttpService:JSONEncode(ana.profile.Data.Trophies)
	r.out = waitFor(function() return Home.InsideOf(ana) == nil and ana.attrs.HomeIn == nil end, 4)
	task.wait(0.6)
	local spawn = Plots.Models()[a].Anchors.Spawn.WorldPosition
	r.street = (rootOf(ana).Position - spawn).Magnitude
	local gap, stuck = footing(ana, rootOf(ana).CFrame)
	r.free = { gap, stuck or "nada" }
	r.after = { hall:GetAttribute("Level"), shelf(), pieces() }
	r.outSignals = count(ana, "out")
	r.back = goIn(ana, a, "EnterPrompt")
	r.backWalk = walk(ana, hallOf(a), { 0, -12 }) or "andou"
	local text = Plots.Models()[a]:GetAttribute("Trophies")
	local top = {}
	for _, t in TR.Top(text, 3) do table.insert(top, t.Trophy.Item) end
	r.top = top
	r.rebirths, r.saves = ana.attrs.Rebirths, saves
	r.bonus = { Registry.Bonus.Of(ana, "Rob"), Registry.Bonus.Of(ana, "Farm") }
"""
names = ", ".join(json.dumps(s) for s in c.systems())
script = "\n".join(["local SHARED_SOURCES = " + game_check.lua_list(c.shared_sources(True)), "local GAME_SOURCES = " + game_check.lua_list(c.game_sources()),
    f"local SYSTEMS = {{ {names} }}", c.HOOK, game_check.default_data(), c.HEAD, c.BODY, ON, c.TAIL])
if "--script" in sys.argv:
    print(script)
    sys.exit(0)


def main():
    res = game_check.run_one("do renascer no salão", script, "120s")
    if res is None:
        return 1
    r, bad = res["r"], 0
    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        print(("ok     " if ok else "FALHOU ") + text)
    g = r.get
    row(not g("err"), f"tudo roda sem erro {g('err') or ''}")
    row(all(i["ok"] for i in res["inits"]), f"os sistemas ligam {[i for i in res['inits'] if not i['ok']]}")
    row((g("before") or [0])[0] == 4, f"casa 4 antes; a estante no salão em {(g('before') or [0, 0])[1]}")
    row(g("goIn") is True and g("walk") == "andou", f"o dono entra e anda no salão ({g('goIn')}, {g('walk')}, {g('where')})")
    row((g("start") or [0])[0] is True and (g("stamp") or [0])[0] is True, f"segura o carimbo dentro do salão e vale ({g('start')}, {g('stamp')})")
    row((g("data") or [])[:2] == [1, 1] and (g("data") or [0, 0, 0, 0])[3] == 1, f"a ficha nova: casa, máquina, carteira, vezes = {g('data')}")
    row("Coxinha" in (g("kept") or ""), f"a estante fica ({g('kept')})")
    row(g("out") is True and g("street", 99) < 6, f"a pessoa sai para a rua, na frente da base nova ({g('street')} studs do lugar de nascer)")
    row((g("free") or [9, ""])[1] == "nada" and abs((g("free") or [9])[0]) < 1.5, f"em pé e solta ({g('free')})")
    row((g("after") or [0])[0] == 1 and (g("after") or [0, 0])[1] is not None, f"o salão volta ao nível 1, com a estante no lugar ({g('after')})")
    row(g("back") is True and g("backWalk") == "andou", f"entra de novo na casa pequena e anda ({g('back')}, {g('backWalk')})")
    row(g("top") == ["DiamanteGigante", "Coroa", "Coxinha"], f"as redomas acham os mais valiosos ({g('top')})")
    row(g("rebirths") == 1 and g("saves") == 1 and g("bonus") == [1.25, 1.25], f"o ouro, uma gravação e o bônus ({g('rebirths')}, {g('saves')}, {g('bonus')})")
    row(not [l for l in res["logs"] if "HTTP" not in l["text"]], f"sem erro nem aviso ({[l['text'][:160] for l in res['logs']][:4]})")
    print(f"\n{14 - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":  # importar este arquivo (os testes de tamanho importam todos) não roda nada no servidor do Roblox
    sys.exit(main())
