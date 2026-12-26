#!/usr/bin/env python3
"""
A entrega do presente (StarterPlayerScripts/GiftScene) no mapa de verdade, num servidor do Roblox.

    python3 avenida/tools/smoke/pombo_check.py                    # confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/pombo_check.py --dump <a.json>    # também grava os lugares, os que servem e os que não servem

Anda pelo mapa publicado, com os sete terrenos construídos pelo PlotBuilder, e em cada chão onde uma pessoa cabe de pé pede um lugar para a cena. Onde a cena diz
que cabe, olha quadro a quadro: a câmera não fica dentro de nada, nada tapa o pacote, e o pombo não atravessa parede, toldo nem galho. Depois toca a cena inteira.
Os módulos são os de avenida/src; o jogador, o quadro de desenho e a câmera são dublês. Não exercitado: como fica na tela, o som e um celular de verdade.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import cenas_check  # noqa: E402
import game_check  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402

GAME = ("Models", "Registry", "PlotBuilder")


def client_source(name):
    text = cenas_check.client_source(name)
    if name == "GiftScene":
        text = screens_check.swap(text, "\nreturn GiftScene", "\nGiftScene.Pick, GiftScene.Flight = pick, flightOf\nreturn GiftScene", name)
    if name == "RareScene":
        text = screens_check.swap(text, "\nreturn RareScene", "\nRareScene.Pick = pick\nreturn RareScene", name)
    if name == "StageSpot":
        # sem a física, o servidor do teste não sabe em que chão ela pisa, e o corpo dela é preso
        text = screens_check.swap(text, "humanoid.SeatPart or root.Anchored or humanoid.FloorMaterial == Enum.Material.Air or humanoid.FloorMaterial == Enum.Material.Water", "humanoid.SeatPart", name)
    return text


CLEAR = "for name in table.clone(Config.Models) do Config.Models[name] = nil end"


def build(scene="GiftScene", body=None, keep=()):
    """O mapa publicado com os sete terrenos de avenida/src, a cena pedida e as ferramentas de olhar em volta (TOOLS). body: o que conferir;
    keep: os modelos que vêm do Roblox de verdade (os outros ficam nas caixas, que é o que a cena usa sem eles)."""
    game = [(n, t) for n, t in game_check.modules(game_check.GAME) if n in GAME]
    names = list(screens_check.with_needs(("PanelKit", scene)))
    names += [n for n in ("Pedestrians", "Critters", "HomeInside", "HomeScene") if n not in names]
    world = screens_check.swap(cenas_check.WORLD, '{ "Map", "Plots", "Guards", "Pedestrians" }', '{ "Guards", "Pedestrians" }', "WORLD")
    world = screens_check.swap(world, "local Scenes = require(Client.Scenes)\n", "", "WORLD")
    kept = "local KEEP = { " + ", ".join(f"{name} = true" for name in keep) + " }\n"
    world = screens_check.swap(world, CLEAR, kept + CLEAR.replace("do Config", "do if not KEEP[name] then Config").replace("= nil end", "= nil end end"), "WORLD")
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, client_source(n)) for n in names]),
        museum_check.HEAD, world, TOOLS, body or BODY, "return HttpService:JSONEncode(out)",
    ])


TOOLS = r"""
local Builder = require(GameFolder.PlotBuilder)
for i, plot in Workspace.Plots:GetChildren() do -- os terrenos, do vazio ao completo
	local level = math.min(4, i)
	plot:SetAttribute("Owner", 1)
	Builder.Build(plot, i, { House = level, Fence = math.min(3, i - 1), Farm = math.min(10, i * 2), Pistons = {}, Treadmill = { Tier = math.min(15, i * 2), Level = 0, Bar = 0 } }).Parent = plot
end
local root = me.HumanoidRootPart
thief:PivotTo(CFrame.new(0, 3000, 0))
local seen = RaycastParams.new()
seen.FilterType, seen.FilterDescendantsInstances = Enum.RaycastFilterType.Exclude, { me, thief, stage }
local touch = OverlapParams.new()
touch.FilterType, touch.FilterDescendantsInstances = Enum.RaycastFilterType.Exclude, { me, thief, stage }
touch.RespectCanCollide = false
local function shown(p) return p.Transparency < 0.95 end
local ball = Instance.new("Part") -- para a peça que não é uma caixa: a forma de verdade, não a caixa em volta dela
ball.Shape, ball.Anchored, ball.CanCollide, ball.Transparency, ball.Parent = Enum.PartType.Ball, true, false, 1, stage
-- o que se vê a menos de r deste ponto
local function near(at, r)
	for _, p in Workspace:GetPartBoundsInRadius(at, r, touch) do
		if shown(p) then
			local lp = p.CFrame:PointToObjectSpace(at) -- a caixa da peça, não a esfera em volta dela
			local d = (lp - Vector3.new(math.clamp(lp.X, -p.Size.X / 2, p.Size.X / 2), math.clamp(lp.Y, -p.Size.Y / 2, p.Size.Y / 2), math.clamp(lp.Z, -p.Size.Z / 2, p.Size.Z / 2))).Magnitude
			if d < r and not (p:IsA("Part") and p.Shape == Enum.PartType.Block) then
				ball.Size, ball.CFrame = Vector3.one * 2 * r, CFrame.new(at)
				if not table.find(Workspace:GetPartsInPart(ball, touch), p) then d = r end
			end
			if d < r then return p end
		end
	end
	return nil
end
local function between(a, b)
	local from, skip = a, {}
	for _ = 1, 10 do
		local hit = Workspace:Raycast(from, b - from, seen)
		if not hit then break end
		if shown(hit.Instance) then return hit.Instance end
		table.insert(skip, hit.Instance)
		from = hit.Position + (b - from).Unit * 0.05
		if (b - from).Magnitude < 0.1 then break end
	end
	return nil
end
local body = OverlapParams.new()
body.FilterType, body.FilterDescendantsInstances = Enum.RaycastFilterType.Exclude, { me, thief, stage }
body.RespectCanCollide = true
-- a altura do chão, se uma pessoa cabe de pé aqui
local function stand(x, z)
	local hit = Workspace:Raycast(Vector3.new(x, 5.5, z), Vector3.new(0, -9, 0), seen)
	if not hit or not hit.Instance.CanCollide or hit.Material == Enum.Material.Water or hit.Normal.Y < 0.9 then return nil end
	local y = hit.Position.Y
	if #Workspace:GetPartBoundsInBox(CFrame.new(x, y + 3, z), Vector3.new(2.4, 5, 2.4), body) > 0 then return nil end
	return y
end
local function where(p) return if p then p:GetFullName():sub(11) else "" end
"""


BODY = r"""
local Scene, Acts, Look = require(Client.GiftScene), require(Shared.GiftActs), require(Shared.GiftLook)
part("lugares", function(o)
	local dice = Random.new(7)
	o.people, o.found, o.pass, o.time, o.worst, o.bad, o.none, o.areas = 0, 0, 0, 0, 0, {}, {}, {}
	local kinds = { eye = 0, line = 0, bird = 0 }
	o.kinds = kinds
	local last = os.clock()
	local function visit(area, x, z)
		local y = stand(x, z)
		if not y then return end
		o.people += 1
		local a = o.areas[area] or { 0, 0, 0 }
		o.areas[area] = a
		a[1] += 1
		local n = o.people % #Look.Packs + 1
		me:PivotTo(CFrame.new(x, y + 3, z) * CFrame.Angles(0, dice:NextNumber(0, 2 * math.pi), 0))
		local t0 = os.clock()
		local frame, side, pass = Scene.Pick(n, root)
		local took = (os.clock() - t0) * 1000
		o.time += took
		o.worst = math.max(o.worst, took)
		if not frame then
			if #o.none < 400 then table.insert(o.none, { math.round(x), math.round(z), area }) end
			return
		end
		o.found += 1
		o.pass += if pass then 1 else 0
		a[2] += 1
		local first = nil
		local middle = frame * Vector3.new(0, Look.Packs[n].Top * 0.6, 0)
		for t = 0, Acts.Length(n), 0.1 do
			local eye, aim = Acts.Cam(n, t, side)
			local from = frame * eye
			local inside = near(from, 0.3)
			local wall = if inside then nil else between(from, middle) or between(from, frame * aim)
			local row = Acts.At(n, t, side)
			local hit = if row.Bird and (pass or t <= Scene.Flight(n, side).Away) then near((frame * row.Bird.At) * Vector3.new(0, 0.9, 0), 0.7) else nil
			if hit and (hit.Position.Y + hit.Size.Y / 2 < frame.Position.Y + 0.6) then hit = nil end -- o chão
			local kind = if inside then "eye" elseif wall then "line" elseif hit then "bird" else nil
			if kind and not first then
				first = { kind, math.round(x), math.round(z), n, math.round(t * 10) / 10, where(inside or wall or hit), table.find(Acts.Stages, side), area, { frame:GetComponents() } }
			end
		end
		if first then
			kinds[first[1]] += 1
			a[3] += 1
			if #o.bad < 60 then table.insert(o.bad, first) end
		end
		if os.clock() - last > 0.2 then task.wait() last = os.clock() end
	end
	for x = -230, 40, 13 do -- a praça e os terrenos
		for z = -230, 230, 13 do visit(if math.sqrt(x * x + z * z) < 95 then "praca" else "bases", x, z) end
	end
	for x = 47, 1960, 17 do -- a avenida, as calçadas, as portas e os fundos das lojas
		for z = -120, 120, 12 do visit(`zona {math.clamp((x - 45) // 240 + 1, 1, 8)}`, x, z) end
	end
end)
part("cena", function(o)
	local kit = _G.Tela
	o.plays = {}
	-- a praça, um terreno e a calçada: a cena inteira
	for i, spot in { { 0, 60, 1 }, { -80, 100, 12 }, { 160, 20, 5 } } do
		local y = nil
		local x, z = spot[1], spot[2]
		for r = 0, 60, 4 do -- o primeiro lugar por perto onde ela cabe
			for a = 0, 330, 30 do
				local px, pz = x + r * math.cos(math.rad(a)), z + r * math.sin(math.rad(a))
				y = stand(px, pz)
				if y then
					me:PivotTo(CFrame.new(px, y + 3, pz))
					if Scene.Pick(spot[3], root) then x, z = px, pz break end
					y = nil
				end
			end
			if y then break end
		end
		attributes:SetAttribute("LowGfx", i == 3 or nil)
		local before, done, frames, most = fxCount("GiftScene"), 0, 0, 0
		slowest = 0
		local items = if spot[3] == 12 then { { kind = "Cookie", amount = 2 }, { kind = "Decoder", amount = 1, id = "Raro" } } else { { kind = "Money", amount = 500 } }
		local ok = Scene.Play(spot[3], items, function() done += 1 end)
		local again = Scene.Play(1, items)
		local t0, picture = os.clock(), false
		local low = 1e9
		while Scene.Busy() and os.clock() - t0 < 9 do
			local folder = Workspace:FindFirstChild(Config.FX.Folder)
			local at = folder and folder:FindFirstChild("GiftScene")
			if at then
				frames += 1
				most = math.max(most, #at:GetDescendants())
				local gui = at:FindFirstChild("GiftPrize", true)
				picture = picture or (gui ~= nil and gui.Enabled)
			end
			low = math.min(low, camera.CFrame.Y - (y or 0))
			task.wait()
		end
		local took = os.clock() - t0
		task.wait(1)
		table.insert(o.plays, { ok = ok, again = again, done = done, left = fxCount("GiftScene") - before, took = math.round(took * 100) / 100, frames = frames, most = most, picture = picture,
			touch = kit.GuiService.TouchControlsEnabled ~= false, prompts = kit.ProximityPromptService.Enabled ~= false, turn = me.Humanoid.AutoRotate, slowest = math.round(slowest * 10000) / 10, low = math.round(low * 10) / 10, x = math.round(x), z = math.round(z), y = y })
	end
end)
"""


def check(result):
    lines, bad = [], 0

    def row(ok, text):
        nonlocal bad
        bad += not ok
        lines.append(("ok     " if ok else "FALHOU ") + text)

    a, b = result["r"].get("lugares") or {}, result["r"].get("cena") or {}
    row(not a.get("err"), f"anda pelo mapa sem erro {a.get('err') or ''}")
    people, found = a.get("people") or 0, a.get("found") or 0
    row(people > 700, f"lugares onde uma pessoa cabe de pé: {people}")
    row(found > 0.6 * people, f"a cena cabe em {found} deles ({100 * found / max(1, people):.0f}%); nos outros o presente abre no próprio armário")
    row(a.get("pass", 0) > 0.6 * found, f"e em {a.get('pass')} ele ainda passa torto lá atrás no fim")
    for area, (n, ok, wrong) in sorted((a.get("areas") or {}).items()):
        row(ok > 0.3 * n, f"  {area}: {ok} de {n} (com defeito: {wrong})")
    row(not a.get("bad"), f"onde ela cabe, a câmera vê tudo e o pombo não atravessa nada (defeitos: {a.get('kinds')})")
    for q in (a.get("bad") or [])[:14]:
        lines.append(f"         {q[0]} em ({q[1]}, {q[2]}) {q[7]}, presente {q[3]}, lado {q[6]}, {q[4]} s: {q[5]}")
    row(a.get("time", 1e9) / max(1, people) < 6 and a.get("worst", 1e9) < 60, f"procurar o lugar leva {a.get('time', 0) / max(1, people):.2f} ms (o pior: {a.get('worst', 0):.1f} ms)")
    row(not b.get("err"), f"a cena toca sem erro {b.get('err') or ''}")
    plays = b.get("plays") or []
    row(len(plays) == 3 and all(p["ok"] and not p["again"] and p["done"] == 1 and p["left"] == 0 and p["touch"] and p["prompts"] and p["turn"] and p["picture"] for p in plays),
        f"três entregas inteiras: o prêmio aparece, o fim vem uma vez, e nada fica para trás ({plays})")
    row(all(4.8 <= p["took"] <= 6.5 for p in plays), f"cada uma dura cinco segundos ({[p['took'] for p in plays]})")
    errors = [q["text"][:240] for q in result["logs"] if q["kind"] == "MessageError" or "[GiftScene]" in q["text"] or "[Models]" in q["text"]]
    row(not errors, f"nenhum erro na Saída {errors[:4] if errors else ''}")
    return lines, bad


def main():
    script = build()
    if "--script" in sys.argv:
        print(script)
        return 0
    result = game_check.run_one("da entrega do presente", script, "180s")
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
