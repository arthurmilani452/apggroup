#!/usr/bin/env python3
"""
Confere os LADRÕES RIVAIS (Config.Rivals) num servidor do Roblox de verdade (Open Cloud, Luau Execution): as trilhas no mapa com a colisão de verdade, as casas vagas,
o roubo da loja, a queda e o saco no chão, a tentativa numa casa (o cachorro, o segurança, o roubo e a volta com o bônus) e a mudança quando chega gente.

    python3 avenida/tools/smoke/rivais_check.py                  # roda as três partes ao mesmo tempo e julga
    python3 avenida/tools/smoke/rivais_check.py --parte=roubo    # só uma: roubo (as trilhas e a loja), casa (a tentativa na casa de alguém) ou gente (a mudança e os corpos)
    python3 avenida/tools/smoke/rivais_check.py --parte=roubo --script   # só escreve o script

Os sistemas são os do jogo (Shops, ShopDoors, Economy, Plots, Home, Invasion, Carry, Combat, Guards, HomeGuards, PedestrianBodies e Rivals), no mapa publicado com as
trilhas do gerador de agora (as do lugar montado). Os jogadores são tabelas e o Data é um gravador: nenhum DataStore é tocado. Só para o teste, eles descansam pouco. Não
exercitado aqui: a tela (rivais_tela_check e o tests/rival_tela_spec), o som, e a rede entre a tela e o servidor.
"""
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import casa_check  # noqa: E402
import game_check  # noqa: E402

EXTRA_SYSTEMS = ("ShopStock", "Shops", "ShopDoors", "Guards", "HomeGuards", "Rivals")
CLEAN = 'Workspace:FindFirstChild("Homes") }'
PLACE = os.path.join(game_check.AVENIDA, "place", "AvenidaDoAssalto.rbxlx")


def trails():
    """O texto do Map.Trilhas do lugar montado (builder/trilhas.py)."""
    with open(PLACE, encoding="utf-8") as f:
        text = f.read()
    k = text.index('<string name="Name">Trilhas</string>')
    m = re.search(r'<string name="Value">([^<]*)</string>', text[text.rindex("<Item", 0, k):k + 200000])
    return m.group(1)


def server_script(part):
    casa_check.WANTED = tuple(casa_check.WANTED) + tuple(s for s in EXTRA_SYSTEMS if s not in casa_check.WANTED)
    names = ", ".join(json.dumps(s) for s in casa_check.systems())
    if casa_check.HEAD.count(CLEAN) != 1:
        raise SystemExit("a limpeza do casa_check mudou (atualize o rivais_check.py)")
    old = ", ".join(f'Workspace:FindFirstChild("{n}")' for n in ("HomeGuards", "Guards", "Rivals"))
    head = casa_check.HEAD.replace(CLEAN, CLEAN[:-2] + f', {old}, ReplicatedStorage:FindFirstChild("RivalBodies"), ReplicatedStorage:FindFirstChild("PedestrianBodies") }}')
    own = {n: t for n, t in game_check.modules(game_check.GAME) if n in ("PedestrianBodies", "ShopDoors")}  # o ShopDoors não precisa do gancho dos botões
    sources = [(n, own.pop(n, t)) for n, t in casa_check.game_sources()] + list(own.items())
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(sources),
        f"local SYSTEMS = {{ {names} }}",
        "local TRAILS = [==[" + trails() + "]==]",
        MAP, casa_check.HOOK, game_check.default_data(), head, casa_check.BODY, COMMON, PARTS[part], casa_check.TAIL,
    ])


# o mapa publicado ainda não tem as trilhas: entram as do gerador de agora, antes de os sistemas ligarem
MAP = r"""
do
	local map = workspace:WaitForChild("Map")
	local value = map:FindFirstChild("Trilhas") or Instance.new("StringValue")
	value.Name, value.Value, value.Parent = "Trilhas", TRAILS, map
end
"""

COMMON = r"""
	machines() scenes()
	local C, Rules, RV, HG, Shops = Config.Rivals, require(Shared.RivalRules), Registry.Rivals, Registry.HomeGuards, Registry.Shops
	local ShopBook = require(Shared.ShopBook)
	RV.PlayerList = function() return people end
	HG.PlayerList = function() return people end
	Registry.Tutorial = { Step = function(p) return p.attrs.Tutorial end, OnRobbed = function() end, OnDelivered = function() end }
	Registry.Analytics = { Log = function(_, name, value) table.insert(events, { kind = "log " .. name, amount = value }) end }
	-- só neste teste: quase não descansam, e ninguém bate por sorte
	C.Settle, C.Rest, C.Won = { 0.3, 0.4 }, { 0.6, 0.7 }, { 0.6, 0.7 }
	C.Tell = 0.5
	local system = RV.System()
	r.system = system ~= nil and Workspace:FindFirstChild("Rivals") ~= nil
	local function box(k) return Workspace.Rivals:FindFirstChild("Rival_" .. C.People[k].Id) end
	local function kind(k) local actor = system.Actor(k) return actor and actor.Kind end
	local function till(k, what, most, each) return waitFor(function() if each then each() end return kind(k) == what end, most) end
	local function join(name, over)
		local p = fake(name, over)
		p.profile.CanSave, p.profile.Final = true, false
		return p, Plots.Assign(p)
	end
	-- bate até ele cair (uma pancada leve por vez, no ritmo de quem bate)
	local function fell(k, who)
		local blows = 0
		while kind(k) ~= "down" and blows < 9 do
			blows += 1
			Combat.DamageGuard(box(k), 8, who)
			if kind(k) == "smoke" then till(k, "haul", 3) end
			task.wait(C.Stagger.Time + 0.1)
		end
		return blows
	end
"""

ROUBO = r"""
	-- 1) as trilhas: chão embaixo, e nada sólido no caminho além das portas das lojas (que ele empurra)
	do
		local lines, ground, wall, points, worst = Rules.Read(TRAILS), {}, {}, 0, 0
		local solid, ray = OverlapParams.new(), RaycastParams.new()
		solid.RespectCanCollide, ray.RespectCanCollide = true, true
		local doors = {}
		for name, line in lines do
			for i = 2, #line do
				local a, b = Vector3.new(line[i - 1][1], line[i - 1][2], line[i - 1][3]), Vector3.new(line[i][1], line[i][2], line[i][3])
				local n = math.max(1, math.ceil((b - a).Magnitude / 1.5))
				for k = 1, n do
					local p = a:Lerp(b, k / n)
					points += 1
					local hit = Workspace:Raycast(p + Vector3.new(0, 2.4, 0), Vector3.new(0, -5, 0), ray)
					local gap = if hit then p.Y - hit.Position.Y else 99
					worst = math.max(worst, math.abs(gap))
					if math.abs(gap) > 0.75 and #ground < 12 then
						table.insert(ground, ("%s %.1f, %.1f, %.1f: %.2f %s"):format(name, p.X, p.Y, p.Z, gap, hit and hit.Instance:GetFullName() or ""))
					end
					for _, part in Workspace:GetPartBoundsInBox(CFrame.new(p + Vector3.new(0, 3.2, 0)), Vector3.new(1.5, 2.6, 1.5), solid) do
						local full = part:GetFullName()
						if string.find(full, "Porta") or string.find(full, "Door") or string.find(full, "Folha") then
							doors[full] = true
						elseif #wall < 12 then
							table.insert(wall, ("%s %.1f, %.1f, %.1f: %s"):format(name, p.X, p.Y, p.Z, full))
						end
					end
				end
			end
			if points % 40 == 0 then task.wait() end
		end
		local n, d = 0, 0
		for _ in lines do n += 1 end
		for _ in doors do d += 1 end
		r.trails = { n, points, worst, d }
		r.ground, r.wall = ground, wall
	end

	-- 2) na lição a praça é só da pessoa; depois os três se mudam para as últimas casas
	local ana, a = join("Ana", { House = 2, Fence = 1, Farm = 5, Vault = 0, Wallet = 1000 })
	ana.attrs.Tutorial = 3
	pivot(ana, CFrame.new(150, 0.2 + standing(ana), 4))
	task.wait(1.2)
	r.lesson = #Workspace.Rivals:GetChildren()
	ana.attrs.Tutorial = 6
	r.three = waitFor(function() return #Workspace.Rivals:GetChildren() == 3 end, 4)
	r.homes = {}
	for k, who in C.People do
		local actor, model = system.Actor(k), Workspace.Rivals:FindFirstChild("Rival_" .. who.Id)
		local plot = actor and Plots.Models()[actor.Home]
		local root = model and model.PrimaryPart
		local built = plot and builtOf(actor.Home)
		table.insert(r.homes, { actor and actor.Home or 0, plot and plot:GetAttribute("Owner") or 0, plot and plot:GetAttribute("Rival") or "", built ~= nil and built:FindFirstChild("Den") ~= nil,
			built ~= nil and built:FindFirstChild("Treadmill") == nil, model ~= nil and model:GetAttribute("IsGuard") == true,
			root ~= nil and not root.CanCollide and root.CanQuery and root.Anchored and root.Transparency == 1 })
	end

	-- 3) a volta de um deles: o chão embaixo da caixa, a porta que abre, o alarme, e o saco
	local first = nil
	r.jog = waitFor(function() for k = 1, 3 do if kind(k) == "jog" then first = k return true end end return false end, 6)
	first = first or 1
	r.robber = first
	r.grab = till(first, "grab", 30)
	assert(system.Actor(first), "nenhum rival apareceu")
	local shop = system.Actor(first).Shop
	local def = ShopBook.Find(shop)
	r.shop = { shop, def.Zone, (box(first).PrimaryPart.Position - Vector3.new(Config.Map.AvenueStartX + def.Start, 3, box(first).PrimaryPart.Position.Z)).Magnitude < 60 }
	r.haul = till(first, "haul", 9)
	r.alarm = Shops.AlarmOn(shop)
	local worth = math.floor(def.Money * C.People[first].Bag)
	r.leg = box(first):GetAttribute("Leg")
	r.running = { system.Actor(first).V, Rules.Flee(C.People[first], nil), system.Actor(first).Bag.Amount == worth }

	-- 4) apanha até cair: uma pancada não basta; o saco cai no chão, e quem pega entrega em casa
	task.wait(0.4)
	r.fell = { fell(first, ana), C.People[first].Health, kind(first), box(first):GetAttribute("Knocked"), noted("Ana RIVAL_FELL") }
	local bag = bagOnFloor("shop")
	r.bag = bag ~= nil
	if bag then
		local at = bag:GetPivot().Position
		local hit = Workspace:Raycast(at + Vector3.new(0, 1, 0), Vector3.new(0, -8, 0), rayParams)
		r.bagAt = { (at - box(first).PrimaryPart.Position).Magnitude, hit and at.Y - hit.Position.Y }
		pivot(ana, CFrame.new(at + Vector3.new(0, standing(ana), 2)))
		ana.Character:SetAttribute("BaseWalkSpeed", 900) -- a entrega aceita quem corre muito: o teste não anda, pula
		local prompt = bag:FindFirstChildWhichIsA("ProximityPrompt", true)
		force(ana, prompt)
		task.wait(0.2)
		local m = Carry.Get(ana)
		r.picked = m and { m.Kind, m.Amount, m.Rival == C.People[first].Id, m.VictimId == nil }
		local before = ana.profile.Data.Vault + ana.profile.Data.Wallet
		pivot(ana, baseOf(a) * CFrame.new(0, 0.2 + standing(ana), 20))
		r.paid = { waitFor(function() return not Carry.IsCarrying(ana) end, 5), math.floor(ana.profile.Data.Vault + ana.profile.Data.Wallet - before), worth }
	end
	r.worth = worth
	r.goesHome = till(first, "rest", 40)
"""

CASA = r"""
	local ana, a = join("Ana", { House = 2, Fence = 1, Farm = 5, Vault = 0, Wallet = 1000 })
	-- 5) a casa dela: o cachorro, o segurança, e o roubo que volta com o bônus
	local data = ana.profile.Data
	data.Vault, data.Guards = 1e6, { Dog = 3, Guard = 1, Name = 1, Out = 0 }
	Plots.Rebuild(ana)
	HG.OnPlot(ana)
	pivot(ana, CFrame.new(0, 0.2 + standing(ana), 0))
	ana.Character:SetAttribute("BaseWalkSpeed", 24)
	C.Raid.Every, C.Raid.After, C.Rest = { 600, 600 }, 600, { 3, 3.2 }
	local function due(dog, guard)
		C.Raid.Dog, C.Raid.Guard = dog, guard
		system.Due(ana.UserId)
		local who = nil
		waitFor(function()
			for k = 1, 3 do local actor = system.Actor(k) if actor and string.find(actor.Key, "casa:") == 1 and actor.Kind ~= "rest" then who = k return true end end
			return false
		end, 40)
		return who
	end
	local one = due({ 1, 0 }, { 0, 0 })
	r.dogWho = one
	if one then
		local seen = {}
		r.bitten = till(one, "bitten", 40, function()
			local dog = Workspace.HomeGuards:FindFirstChild("Cao" .. a)
			local prey = dog and dog:GetAttribute("Prey")
			if prey then seen[prey] = true end
		end)
		r.prey = seen[C.People[one].User] == true
		r.dogGap = (function()
			local dog = Workspace.HomeGuards:FindFirstChild("Cao" .. a)
			return dog and ((dog.PrimaryPart.Position - box(one).PrimaryPart.Position) * Vector3.new(1, 0, 1)).Magnitude
		end)()
		r.dogTold = { noted("Ana RIVAL_DOG"), Rules.Pry(0) }
		till(one, "rest", 40)
	end
	local two = due({ 0, 0 }, { 1, 0 })
	r.guardWho = two
	if two then
		local top, dogs = 0, 0
		r.thrown = till(two, "thrown", 50, function() dogs += if kind(two) == "bitten" then 1 else 0 end)
		r.down = { till(two, "down", 3), noted("Ana RIVAL_GUARD"), dogs, #alarms }
		local spot = baseOf(a):PointToObjectSpace(box(two).PrimaryPart.Position)
		r.outside = { spot.X, spot.Y, spot.Z }
		till(two, "rest", 40)
	end
	local three = due({ 0, 0 }, { 0, 0 })
	r.thiefWho = three
	if three then
		local had = data.Vault
		r.stole = { till(three, "haul", 50), had - data.Vault, Rules.Loot(had, require(Shared.Formulas).FarmIncome(5)), noted("Ana RIVAL_STOLE") }
		r.legHouse = box(three):GetAttribute("Leg")
		task.wait(0.4)
		fell(three, ana)
		local floor = bagOnFloor("invasion")
		if floor then
			pivot(ana, CFrame.new(floor:GetPivot().Position + Vector3.new(0, standing(ana), 2)))
			task.wait(0.6)
			local before = data.Vault + data.Wallet
			force(ana, floor:FindFirstChildWhichIsA("ProximityPrompt", true))
			task.wait(0.3)
			r.back = { math.floor(data.Vault + data.Wallet - before), Carry.IsCarrying(ana), noted("Ana RIVAL_BACK") }
		end
	end

"""

GENTE = r"""
	-- 6) o servidor encheu: cada um que chega ganha a casa na hora, e no fim a praça é das pessoas
	join("Ana", { House = 2 })
	r.three = waitFor(function() return #Workspace.Rivals:GetChildren() == 3 end, 4)
	r.crowd = {}
	for _, name in { "Beto", "Caio", "Davi", "Edu", "Fabi", "Gil" } do
		local _, index = join(name, { House = 1 })
		table.insert(r.crowd, index ~= nil)
	end
	r.empty = waitFor(function() return #Workspace.Rivals:GetChildren() == 0 end, 5)
	r.owners = {}
	for i, plot in Plots.Models() do r.owners[i] = plot:GetAttribute("Owner") ~= nil and plot:GetAttribute("Rival") == nil end

	-- 7) os corpos: o servidor monta os três (aqui a reserva, enquanto os modelos não foram enviados)
	local People = Config.PedestrianLook.People
	for i = #People, 2, -1 do table.remove(People, i) end
	Config.Pedestrians.Outfits = 1
	Config.PedestrianLook.ModelWait = 0.5
	require(ServerScriptService.Game.PedestrianBodies).Init()
	local folder
	r.published = waitFor(function()
		folder = ReplicatedStorage:FindFirstChild("RivalBodies")
		return folder ~= nil and folder:GetAttribute("Ready") == true
	end, 30)
	r.bodies = {}
	for _, body in if folder then folder:GetChildren() else {} do
		local hand, wear, loose = body:FindFirstChild("RightHand"), body:FindFirstChild("Wear"), 0
		for _, p in body:GetDescendants() do if p:IsA("BasePart") and (p.CanCollide or p.CanQuery or p.CanTouch) then loose += 1 end end
		table.insert(r.bodies, { body:GetAttribute("Outfit"), body:GetAttribute("Person"), body:GetAttribute("HipHeight"), hand ~= nil, wear and #wear:GetChildren(), loose })
	end
"""


PARTS = {"roubo": ROUBO, "casa": CASA, "gente": GENTE}


def check(result, which):
    lines, bad = [], [0]
    get = result["r"].get

    def row(ok, text):
        bad[0] += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    def part(name, n, default=None):
        value = get(name)
        return value[n] if isinstance(value, list) and len(value) > n and value[n] is not None else default

    row(all(i["ok"] for i in result["inits"]), f"os sistemas ligam ({[i for i in result['inits'] if not i['ok']] or len(result['inits'])})")
    row(not get("err"), f"a conferência roda até o fim {get('err') or ''}")
    row(get("system") is True, "o Rivals liga e cria a pasta dele")
    if which == "roubo":
        row(part("trails", 0, 0) >= 38 and part("trails", 1, 0) > 3000 and not get("ground"), f"as {part('trails', 0)} trilhas têm chão embaixo ({get('trails')}) {get('ground') or ''}")
        row(not get("wall"), f"nada sólido no caminho, fora as portas {get('wall') or ''}")
        row(get("lesson") == 0 and get("three") is True, f"na lição ninguém; depois os três ({get('lesson')}, {get('three')})")
        homes = get("homes") or []
        row(len(homes) == 3 and [h[:3] for h in homes] == [[7, 0, "MaoLeve"], [6, 0, "Fumaca"], [5, 0, "Pantufa"]] and all(h[3] is True and h[4] is True for h in homes),
            f"moram nas três últimas casas vagas, com o canto deles e sem esteira ({homes})")
        row(len(homes) == 3 and all(h[5] is True and h[6] is True for h in homes), "a caixa de cada um dá para acertar e não segura ninguém")
        row(get("jog") is True and get("grab") is True and part("shop", 2) is True, f"o rival {get('robber')} sai e chega numa loja ({get('shop')})")
        row(get("haul") is True and get("alarm") is True, f"foge, e o alarme da loja toca ({get('leg')})")
        row(part("running", 0, 0) < 0 and part("running", 2) is True, f"corre para casa com o saco que vale {get('worth')} ({get('running')})")
        row(part("fell", 2) == "down" and part("fell", 3) is True and part("fell", 4) is True and part("fell", 0, 0) >= part("fell", 1, 9), f"cai com as pancadas dele ({get('fell')})")
        row(get("bag") is True and part("bagAt", 0, 99) < 14 and abs(part("bagAt", 1, 99)) < 2, f"o saco cai perto dele, no chão ({get('bagAt')})")
        row(get("picked") == ["shop", get("worth"), True, True], f"a pessoa pega o saco dele ({get('picked')})")
        row(part("paid", 0) is True and part("paid", 1, 0) >= (get("worth") or 1), f"e entrega em casa ({get('paid')})")
        row(get("goesHome") is True, "ele volta para casa")
    elif which == "casa":
        row(get("dogWho") is not None and get("bitten") is True and get("prey") is True and part("dogTold", 0) is True and (get("dogGap") or 99) < 8,
            f"o cachorro da casa corre atrás dele e morde ({get('dogWho')}, {get('bitten')}, {get('prey')}, {get('dogGap')})")
        spot = get("outside") or [9, 9, 99]
        row(get("thrown") is True and part("down", 0) is True and part("down", 1) is True and part("down", 2) == 0 and spot[2] > 2,
            f"o segurança joga pela porta ({get('thrown')}, {get('down')}, {spot})")
        row(part("stole", 0) is True and part("stole", 1, 0) > 0 and abs(part("stole", 1, 0) - part("stole", 2, -9)) < 1 and part("stole", 3) is True,
            f"sem os dois, leva a parte dele do cofre ({get('stole')})")
        row("|casa" in (get("legHouse") or ""), f"o saco diz de quem é ({get('legHouse')})")
        row(part("back", 0, 0) >= part("stole", 1, 1e9) * 1.19 and part("back", 1) is False and part("back", 2) is True, f"tomou de volta: tudo, e mais 20% ({get('back')})")
    else:
        row(get("three") is True and get("crowd") == [True] * 6 and get("empty") is True and all((get("owners") or [False])),
            f"chegou gente: a casa é da pessoa na hora, e eles vão embora ({get('three')}, {get('crowd')}, {get('empty')}, {get('owners')})")
        bodies = get("bodies") or []
        row(get("published") is True and sorted(b[1] for b in bodies) == ["Fumaca", "MaoLeve", "Pantufa"] and all(b[2] and b[3] is True and b[4] and b[5] == 0 for b in bodies),
            f"os três corpos no ReplicatedStorage ({bodies})")
    errors = [q["text"][:240] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Rivals|Home|HomeGuards|Guards|Plots|Carry|Combat|Economy|Invasion|PlotBuilder|Shops|ShopDoors|PedestrianBodies)\]", q["text"])]
    row(not errors, f"nenhum erro na Saída {errors[:4] if errors else ''}")
    return lines, bad[0]


def main():
    chosen = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--parte=")), None)
    if "--script" in sys.argv:
        print(server_script(chosen or "roubo"))
        return 0
    parts = [chosen] if chosen else list(PARTS)
    scripts = [server_script(p) for p in parts]
    with ThreadPoolExecutor(len(parts)) as pool:
        results = list(pool.map(lambda a: game_check.run_one("dos rivais: " + a[0], a[1], "280s"), zip(parts, scripts)))
    good = bad = 0
    for part, result in zip(parts, results):
        print(f"-- {part}")
        if result is None:
            bad += 1
            continue
        if "--dump" in sys.argv:
            with open(sys.argv[sys.argv.index("--dump") + 1] + f".{part}.json", "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=1)
        lines, wrong = check(result, part)
        print("\n".join(lines))
        good, bad = good + len(lines) - wrong, bad + wrong
    print(f"\n{good} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
