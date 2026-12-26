#!/usr/bin/env python3
"""
A arma rara aparecendo (StarterPlayerScripts/RareScene) nos quintais de verdade, e as oito armas na mão, num servidor do Roblox.

    python3 avenida/tools/smoke/raras_check.py                  # confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/raras_check.py --dump <a.json>  # também grava os lugares, os que servem e os que não servem

É em casa que o malote é entregue: em cada chão dos sete terrenos (construídos pelo PlotBuilder, do vazio ao completo) onde uma pessoa cabe de pé, pede um lugar
para a cena. Onde ela diz que cabe, olha quadro a quadro: a câmera não fica dentro de nada e nada tapa a arma. Depois toca quatro cenas inteiras, e monta as oito
armas. Os módulos são os de avenida/src; o jogador, o quadro de desenho e a câmera são dublês. O malote é o modelo de verdade; as armas também, assim que tiverem
número no Roblox (até lá, é a comum da arma: a conferência diz quantas já têm). Não exercitado: como fica na tela, o som e um celular de verdade.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import pombo_check  # noqa: E402

KEEP = ("Malote",) + tuple("Rara" + name for name in ("Pastel", "Picole", "Brasa", "Cabra", "Galaxia", "Cuco", "Arara", "Porco"))

BODY = r"""
local Scene, Acts, Rules = require(Client.RareScene), require(Shared.RareActs), require(Shared.ArmRules)
local List = Config.RareArms.List
part("lugares", function(o)
	local dice = Random.new(11)
	o.people, o.found, o.time, o.worst, o.bad, o.none, o.plots = 0, 0, 0, 0, {}, {}, {}
	local last = os.clock()
	for i, plot in Workspace.Plots:GetChildren() do
		local base = plot.Anchors.CFrame -- a frente (+Z) para a praça
		local mine = { 0, 0, 0 }
		o.plots[i] = mine
		for x = -26, 26, 4 do
			for z = -4, 38, 4 do
				local at = base * Vector3.new(x, 0, z)
				local y = stand(at.X, at.Z)
				if y then
					o.people += 1
					mine[1] += 1
					local n = o.people % #List + 1
					me:PivotTo(CFrame.new(at.X, y + 3, at.Z) * CFrame.Angles(0, dice:NextNumber(0, 2 * math.pi), 0))
					local t0 = os.clock()
					local frame, side = Scene.Pick(n, root)
					local took = (os.clock() - t0) * 1000
					o.time += took
					o.worst = math.max(o.worst, took)
					if not frame then
						table.insert(o.none, { i, x, z })
					else
						o.found += 1
						mine[2] += 1
						local first = nil
						for t = 0.033, Acts.Length(n), 0.1 do -- entre os instantes em que a cena olha
							local eye, aim = Acts.Cam(n, t, side)
							local from = frame * eye
							local inside = near(from, 0.3)
							local wall = if inside then nil else between(from, frame * aim) or between(from, frame * Vector3.new(0, 1.6, 0))
							if (inside or wall) and not first then
								first = { if inside then "olho" else "linha", i, x, z, n, math.round(t * 10) / 10, where(inside or wall) }
							end
						end
						if first then
							mine[3] += 1
							if #o.bad < 40 then table.insert(o.bad, first) end
						end
					end
				end
				if os.clock() - last > 0.2 then task.wait() last = os.clock() end
			end
		end
	end
end)
part("cena", function(o)
	local kit = _G.Tela
	o.plays = {}
	for i, n in { 1, 4, 5, 8 } do
		local base = Workspace.Plots:GetChildren()[i + 1].Anchors.CFrame
		for z = 26, 6, -4 do -- o primeiro lugar do quintal onde ela cabe
			local at = base * Vector3.new(6, 0, z)
			local y = stand(at.X, at.Z)
			if y then
				me:PivotTo(CFrame.new(at.X, y + 3, at.Z))
				if Scene.Pick(n, root) then break end
			end
		end
		attributes:SetAttribute("LowGfx", i == 3 or nil)
		local before, done, frames, most = fxCount("RareScene"), 0, 0, 0
		slowest = 0
		local ok = Scene.Play(n, function() done += 1 end)
		local again = Scene.Play(1)
		local t0, name, held = os.clock(), nil, nil
		while Scene.Busy() and os.clock() - t0 < 9 do
			local folder = Workspace:FindFirstChild(Config.FX.Folder)
			local at = folder and folder:FindFirstChild("RareScene")
			if at then
				frames += 1
				most = math.max(most, #at:GetDescendants())
			end
			local title = playerGui:FindFirstChild("ArmTitle", true)
			if title and not name then name = { (title:FindFirstChild("Name") :: any).Text, math.round((os.clock() - t0) * 100) / 100 } end
			task.wait()
		end
		local took = os.clock() - t0
		task.wait(1)
		table.insert(o.plays, { n = n, ok = ok, again = again, done = done, left = fxCount("RareScene") - before, took = math.round(took * 100) / 100, want = math.round(Acts.Length(n) * 100) / 100, frames = frames,
			most = most, name = name, title = playerGui:FindFirstChild("ArmTitle", true) ~= nil, touch = kit.GuiService.TouchControlsEnabled ~= false, prompts = kit.ProximityPromptService.Enabled ~= false,
			turn = me.Humanoid.AutoRotate, slowest = math.round(slowest * 10000) / 10 })
	end
end)
part("na mao", function(o)
	local WeaponBuilder = require(Shared.WeaponBuilder)
	o.arms = {}
	for n, def in List do
		local usual = WeaponBuilder.Weapon(def.Weapon)
		local model, handle = WeaponBuilder.Weapon(def.Weapon, def.Model)
		local loose, anchored, solid, held = 0, 0, 0, {}
		for _, w in model:GetDescendants() do
			if w:IsA("WeldConstraint") or w:IsA("JointInstance") then held[w.Part0 or w], held[w.Part1 or w] = true, true end
		end
		for _, p in model:GetDescendants() do
			if p:IsA("BasePart") then
				anchored += if p.Anchored then 1 else 0
				solid += if p.CanCollide then 1 else 0
				if p ~= handle and not held[p] then loose += 1 end
			end
		end
		o.arms[n] = { id = def.Id, there = (tonumber(Config.Models[def.Model]) or 0) > 0, handle = handle ~= nil and handle.Name == "Handle" and handle.Parent == model, loose = loose, anchored = anchored, solid = solid,
			parts = #model:GetChildren(), usual = #usual:GetChildren(), long = math.round(model:GetExtentsSize().Magnitude * 10) / 10 }
		model:Destroy() usual:Destroy()
	end
end)
"""


def check(result):
    lines, bad = [], 0

    def row(ok, text):
        nonlocal bad
        bad += not ok
        lines.append(("ok     " if ok else "FALHOU ") + text)

    a, b, c = (result["r"].get(k) or {} for k in ("lugares", "cena", "na mao"))
    row(not a.get("err"), f"anda pelos quintais sem erro {a.get('err') or ''}")
    people, found = a.get("people") or 0, a.get("found") or 0
    row(people > 250, f"lugares dos quintais onde uma pessoa cabe de pé: {people}")
    row(found > 0.8 * people, f"a cena cabe em {found} deles ({100 * found / max(1, people):.0f}%); nos outros sai só o cartão")
    for i, (n, ok, wrong) in enumerate(a.get("plots") or [], 1):
        row(ok > 0.6 * n, f"  terreno {i}: {ok} de {n} (com defeito: {wrong})")
    row(not a.get("bad"), "onde ela cabe, a câmera vê tudo")
    for q in (a.get("bad") or [])[:14]:
        lines.append(f"         {q[0]} no terreno {q[1]} ({q[2]}, {q[3]}), arma {q[4]}, {q[5]} s: {q[6]}")
    row(a.get("time", 1e9) / max(1, people) < 6 and a.get("worst", 1e9) < 60, f"procurar o lugar leva {a.get('time', 0) / max(1, people):.2f} ms (o pior: {a.get('worst', 0):.1f} ms)")
    row(not b.get("err"), f"a cena toca sem erro {b.get('err') or ''}")
    plays = b.get("plays") or []
    row(len(plays) == 4 and all(p["ok"] and not p["again"] and p["done"] == 1 and p["left"] == 0 and p["touch"] and p["prompts"] and p["turn"] and not p["title"] for p in plays),
        f"quatro armas aparecem inteiras: o fim vem uma vez, e nada fica para trás ({plays})")
    row(all(abs(p["took"] - p["want"]) < 0.8 for p in plays), f"cada uma no tempo dela ({[(p['took'], p['want']) for p in plays]})")
    row(len(plays) == 4 and all(p.get("name") for p in plays), f"o nome aparece ({[p.get('name') for p in plays]})")
    row(not c.get("err"), f"as oito se montam sem erro {c.get('err') or ''}")
    arms = c.get("arms") or []
    row(len(arms) == 8 and all(q["handle"] and q["loose"] == 0 and q["anchored"] == 0 and q["solid"] == 0 for q in arms), f"presas na mão, sem peça solta, parada ou que esbarre ({arms})")
    ready = [q["id"] for q in arms if q["there"]]
    lines.append(f"        modelos com número no Roblox: {len(ready)} de 8")
    errors = [q["text"][:240] for q in result["logs"] if q["kind"] == "MessageError" or "[RareScene]" in q["text"]]
    row(not errors, f"nenhum erro na Saída {errors[:4] if errors else ''}")
    return lines, bad


def main():
    script = pombo_check.build("RareScene", BODY, KEEP)
    if "--script" in sys.argv:
        print(script)
        return 0
    result = game_check.run_one("das armas raras", script, "180s")
    if result is None:
        return 1
    if "--dump" in sys.argv:
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False)
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"\n{sum(1 for x in lines if x.startswith('ok'))} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
