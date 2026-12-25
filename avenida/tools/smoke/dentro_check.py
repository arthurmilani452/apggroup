#!/usr/bin/env python3
"""
Confere o teto de velocidade dentro das lojas e da casa (Config.Indoors, Game/Indoors) num servidor do Roblox de verdade (Open Cloud).

    python3 avenida/tools/smoke/dentro_check.py            # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/dentro_check.py --script   # só imprime o script Luau que seria enviado

O mesmo molde do police_check: os módulos de verdade, com um jogador falso (Character R15 ancorado) levado à mão para dentro e para a porta de
cada loja do mapa publicado. A FÍSICA NÃO RODA: o que se confere é a velocidade que o servidor manda, não a freada do boneco.
"""
import json
import sys

import game_check
import luau_exec  # noqa: F401  (o game_check usa)
import police_check

WANTED = police_check.WANTED + ("Indoors",)


def game_sources():
    texts = dict(game_check.modules(game_check.GAME))
    seen, pending = set(), list(WANTED) + list(police_check.ALWAYS)
    while pending:
        name = pending.pop()
        if name in seen:
            continue
        seen.add(name)
        pending.extend(game_check.game_requires(texts[name]))
    return [(n, t) for n, t in sorted(texts.items()) if n in seen]


def systems():
    order = [s for s in game_check.systems() if s in WANTED]
    if set(order) != set(WANTED):
        raise SystemExit("o Main.server.luau não liga mais todos os sistemas (atualize o dentro_check.py)")
    return order


HEAD, _ = police_check.BODY.split("-- 1) os policiais nascem em threads")

BODY = r"""
local Indoors, Economy = Registry.Indoors, Registry.Economy
local I = Config.Indoors
local noop = { Connect = function() return { Disconnect = function() end } end }
local rec = { FireClient = function() end, FireAllClients = function() end }
Registry.Remotes = { Effect = rec, Alarm = rec, Notify = rec, State = rec, Event = rec, NotifyPlayer = function() end, NotifyAll = function() end }
Registry.Data = { Get = function(p) return p.profile end }
Economy.Push = function() end
Registry.Plots = { IsInside = function() return false end, Of = function() return nil end, IndexOf = function() return nil end, Models = function() return {} end }
PO.Source = function() return {} end -- a polícia não entra na cena

local nextId = -26262600
local function fake(name, level)
	local rig = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	rig.Name, rig.Parent = name, Workspace
	rig.HumanoidRootPart.Anchored = true
	rig:SetAttribute("Stamina", 100)
	rig:SetAttribute("MaxStamina", 100)
	local a = { Tutorial = 6 }
	nextId -= 1
	return { Name = name, UserId = nextId, Parent = Players, Character = rig, CharacterRemoving = noop, attrs = a,
		profile = { Data = { Treadmill = { Level = level } } },
		GetAttribute = function(_, k) return a[k] end, SetAttribute = function(_, k, v) a[k] = v end }
end
local ok, err = pcall(function()
	local who = fake("Dentro_A", 80)
	local root, hum = who.Character.HumanoidRootPart, who.Character.Humanoid
	local function put(pos, v)
		who.Character:PivotTo(CFrame.new(pos))
		root.AssemblyLinearVelocity = v or Vector3.zero
		Indoors.See(who)
		return hum.WalkSpeed
	end
	local boxes = Indoors.Boxes()
	r.boxes, r.doors = #boxes, 0
	Economy.RefreshSpeed(who)
	local street = Vector3.new(700, 4, 0)
	r.street = put(street)
	r.base = who.Character:GetAttribute("BaseWalkSpeed")
	r.inside, r.entering, r.along, r.home, r.wrong = 0, 0, 0, 0, {}
	for i, box in boxes do
		local mid = Vector3.new((box.X1 + box.X2) / 2, (box.Y1 + box.Y2) / 2, (box.Z1 + box.Z2) / 2)
		if put(mid) == I.Top then r.inside += 1 else table.insert(r.wrong, { i, "dentro", hum.WalkSpeed }) end
		if box.DoorX and box.DoorZ then
			r.doors += 1
			-- na calçada, na frente da porta: a normal da fachada é a do lado mais perto da porta
			local dz = if math.abs(box.DoorZ - box.Z1) < math.abs(box.DoorZ - box.Z2) then -1 else 1
			local front = Vector3.new(box.DoorX, 4, (if dz < 0 then box.Z1 else box.Z2) + dz * 12)
			if put(front, Vector3.new(0, 0, -dz * 72)) == I.Top then r.entering += 1 else table.insert(r.wrong, { i, "entrando", hum.WalkSpeed }) end
			if put(front, Vector3.new(72, 0, 0)) == 72 then r.along += 1 else table.insert(r.wrong, { i, "passando", hum.WalkSpeed }) end
			if put(street) == 72 then r.home += 1 else table.insert(r.wrong, { i, "na rua", hum.WalkSpeed }) end
		end
	end
	-- o malote, dentro e fora: 75% do nível 80 é 54, e lá dentro o teto dele é 48
	local shop = boxes[1]
	local mid = Vector3.new((shop.X1 + shop.X2) / 2, (shop.Y1 + shop.Y2) / 2, (shop.Z1 + shop.Z2) / 2)
	put(mid)
	Carry.Give(who, { Kind = "shop", Amount = 300, ShopId = "Pastelaria" })
	Indoors.See(who)
	r.bagIn = hum.WalkSpeed
	r.bagOut = put(street)
	r.bagStill = Carry.IsCarrying(who)
	Carry.OnPlayerRemoving(who)
	Indoors.See(who)
	-- fugindo de mãos vazias, o teto é o do malote
	who.attrs.Chased = true
	r.chased = put(mid)
	who.attrs.Chased = nil
	-- dentro de casa
	who.attrs.HomeIn = 1
	r.house = put(street)
	who.attrs.HomeIn = nil
	r.houseOut = put(street)
	-- quem não treinou nem sente: 24 lá dentro e na rua
	local slow = fake("Dentro_B", 0)
	Economy.RefreshSpeed(slow)
	slow.Character:PivotTo(CFrame.new(mid))
	Indoors.See(slow)
	r.newIn = slow.Character.Humanoid.WalkSpeed
	-- o laço de verdade passa por todo mundo sem erro
	Indoors.Step()
	for _, p in { who, slow } do p.Parent = nil p.Character:Destroy() end
end)
r.err = if ok then false else tostring(err)
logConn:Disconnect()
return HttpService:JSONEncode(out)
"""


def build_script():
    names = ", ".join(json.dumps(s) for s in systems())
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(game_sources()),
        f"local SYSTEMS = {{ {names} }}",
        HEAD + BODY,
    ])


def check(result):
    lines, bad = [], 0

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok    " if ok else "FALHOU ") + text)

    base = result["base"]
    row(base["ok"], f"Registry, Remotes, Data e RateLimit carregam ({base['err'] or 'sem erro'})")
    if not base["ok"]:
        return lines, bad
    broken = [f"{i['name']}: {i['err']}" for i in result["inits"] if not i["ok"]]
    row(not broken, f"os {len(result['inits'])} sistemas ligam (Init sem erro) {broken or ''}")
    r = result["r"]
    row(r.get("err") is False, f"a cena terminou ({r.get('err')})")
    n, doors = r.get("boxes") or 0, r.get("doors") or 0
    row(n >= 12 and doors >= 10, f"o servidor mediu {n} lojas do mapa publicado, {doors} com porta")
    row(r.get("street") == 72 and r.get("base") == 72, f"na rua, no nível 80, corre a 72 ({r.get('street')}), 240 km/h")
    row(r.get("inside") == n, f"dentro de cada uma o teto é 40 ({r.get('inside')} de {n}) {r.get('wrong') or ''}")
    row(r.get("entering") == doors, f"a 12 studs da porta e indo para ela, já começa a frear ({r.get('entering')} de {doors})")
    row(r.get("along") == doors, f"no mesmo lugar, correndo pela calçada, não freia ({r.get('along')} de {doors})")
    row(r.get("home") == doors, f"de volta à rua a velocidade volta inteira ({r.get('home')} de {doors})")
    row(r.get("bagIn") == 48 and r.get("bagOut") == 54 and r.get("bagStill") is True, f"com o malote, 48 lá dentro e 54 na rua ({r.get('bagIn')}, {r.get('bagOut')})")
    row(r.get("chased") == 48, f"com a polícia atrás, lá dentro, 48 ({r.get('chased')})")
    row(r.get("house") == 40 and r.get("houseOut") == 72, f"dentro de casa, 40; saiu, 72 ({r.get('house')}, {r.get('houseOut')})")
    row(r.get("newIn") == 24, f"quem ainda não treinou nem sente: 24 lá dentro ({r.get('newIn')})")
    ours = ("[Indoors]", "[Carry]", "[Economy]", "[Police]", "[Loot]", "[Shops]")
    errors = [x for x in result["logs"] if x["kind"] == "MessageError" or any(t in x["text"] for t in ours)]
    row(not errors, f"o Output fica sem erro nem aviso do jogo ({len(result['logs'])} linhas, {len(errors)} do jogo) "
        + "; ".join(f"{x['kind']}: {x['text'][:160]}" for x in errors[:4]))
    return lines, bad


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    size = len(script.encode("utf-8"))
    print(f"info  script da conferência do teto nas lojas: {size} bytes de {game_check.SIZE_LIMIT}")
    if size > game_check.SIZE_LIMIT:
        print("FALHOU acima do limite do Open Cloud")
        return 1
    result = game_check.run_one("do teto nas lojas", script, "120s")
    if result is None:
        return 1
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"\n{sum(1 for x in lines if x.startswith('ok'))} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
