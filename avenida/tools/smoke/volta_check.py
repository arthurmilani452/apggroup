#!/usr/bin/env python3
"""
Confere a VOLTA A PÉ (NP4, NP6) no mapa de verdade (Open Cloud, Luau Execution): quem é derrubado dentro de uma loja sai dela andando, e o segurança volta ao posto.

    python3 avenida/tools/smoke/volta_check.py            # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/volta_check.py --lentos   # e mostra por onde foi quem demorou mais de 20 s
    python3 avenida/tools/smoke/volta_check.py --script   # só imprime o script

O Police, o Guards e o ShopDoors são os do jogo, no mapa publicado, e o caminho é o do PathfindingService do Roblox. O teste põe cada policial (quatro por zona, só aqui) num
lugar de uma loja da zona dele aonde uma pessoa chega a pé, com a porta da frente fechada, e o derruba; e cada segurança, num lugar longe do posto. A FÍSICA NÃO RODA na Luau
Execution: quem leva cada um até onde o Humanoid dele quer ir é o motor do passo.py, que para nas paredes. Cinco rodadas: derrubados com gente na zona, derrubados com a rua
vazia (a zona dormindo), só os policiais, sem derrubar (o que perdeu a pessoa lá dentro), um policial em cada quina de vitrine das lojinhas (de onde o Roblox pode dizer que
não há saída), e um policial que segue alguém até os fundos da Relojoaria, por uma passagem em que um corpo cabe e o PathfindingService acha que não (tem de voltar andando).
O nocaute dura o do jogo (20 s).
Não exercitado aqui: a física de verdade (degrau, quina, empurrão) e o reforço da câmera (é do turmas_check).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import passo  # noqa: E402
import police_check  # noqa: E402

WANTED = ("Analytics", "Economy", "Carry", "ShopStock", "Loot", "Shops", "ShopDoors", "Combat", "Guards", "Chase", "Police")
CLEAN = 'Workspace:FindFirstChild("Drops") }'
CONFIG = "local P = Config.Police\n"
LEAP = 6  # de um quadro a outro, mais que isto (studs) não é andar
SLOW = 20  # (--lentos) mostra por onde foi quem demorou mais que isto (s)


def build_script():
    police_check.WANTED = WANTED
    names = ", ".join(json.dumps(s) for s in police_check.systems())
    head = police_check.BODY[:police_check.BODY.index("-- 1) os policiais nascem em threads")]
    for old, new in ((CLEAN, CLEAN[:-2] + ', Workspace:FindFirstChild("Guards") }'), (CONFIG, CONFIG + "for zone in P.PerZone do P.PerZone[zone] = 4 end\nP.Max = 20\n")):
        if head.count(old) != 1:
            raise SystemExit(f"o police_check mudou: {old!r} (atualize o volta_check.py)")
        head = head.replace(old, new)
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(police_check.game_sources()),
        f"local SYSTEMS = {{ {names} }}",
        head, passo.LUA, BODY,
    ])


BODY = r"""
local PathfindingService = game:GetService("PathfindingService")
local RunService = game:GetService("RunService")
local AI, Guards, Doors = Config.GuardAI, Registry.Guards, Registry.ShopDoors
local ShopBook = require(Shared.ShopBook)
local STREET = P.Cut.Street
local function quiet() end
local rec = { FireClient = quiet, FireAllClients = quiet }
Registry.Remotes = { Event = rec, Effect = rec, Alarm = rec, Notify = rec, State = rec, NotifyPlayer = quiet, NotifyAll = quiet }
Registry.Analytics = { Log = quiet }
Registry.Economy = { AddVault = function(_, n) return n end, AddWallet = quiet, Push = quiet, RefreshSpeed = quiet }
local crowd = {}
PO.Source = function() return crowd end

local function all(where)
	local list = {}
	for _, m in Workspace[where]:GetChildren() do
		if m:IsA("Model") and m:GetAttribute("IsGuard") == true and m.PrimaryPart then table.insert(list, m) end
	end
	table.sort(list, function(a, b) return a.Name < b.Name end)
	return list
end
local posts = 0
for _, shop in Workspace.Shops:GetChildren() do posts += if shop:FindFirstChild("GuardPosts") then #shop.GuardPosts:GetChildren() else 0 end
waitFor(function() return #all("Police") >= 20 and #all("Guards") >= posts end, 40)
r.count = { #all("Police"), #all("Guards"), posts }
Step.Ignore({ Workspace.Police, Workspace.Guards })
local function flat(v) return Vector3.new(v.X, 0, v.Z) end

-- os lugares de cada loja aonde se chega a pé: em grade, com chão, sem nada em cima, e com caminho até a rua
local function walkable(from, to)
	local path = PathfindingService:CreatePath({ AgentRadius = AI.AgentRadius, AgentHeight = AI.AgentHeight, AgentCanJump = false, WaypointSpacing = 8 })
	local ok = pcall(function() path:ComputeAsync(from, to) end)
	return ok and path.Status == Enum.PathStatus.Success
end
local ray = RaycastParams.new()
ray.FilterType, ray.RespectCanCollide = Enum.RaycastFilterType.Exclude, true
ray.FilterDescendantsInstances = { Workspace.Police, Workspace.Guards }
local spots, asked, busy = {}, 0, 0 -- zona -> os lugares, uma loja de cada vez
r.shops = {}
for _, name in ShopBook.FOLDERS do
	local place = Workspace:FindFirstChild(name)
	for _, shop in if place then place:GetChildren() else {} do
		local register, id = shop:FindFirstChild("Register"), shop:GetAttribute("ShopId")
		if not register or type(id) ~= "string" then continue end
		local c = register.Position
		local zone, side = PR.ZoneAt(c.X, c.Z), math.sign(c.Z)
		if not P.PerZone[zone] and not shop:FindFirstChild("GuardPosts") then continue end -- (a Pastelaria não tem polícia, mas tem o segurança)
		local row = { id = id, zone = zone, door = name == "Shops" and shop:FindFirstChild("FrontDoor") ~= nil, tried = 0, list = {} }
		table.insert(r.shops, row)
		for _, dx in { 0, -26, 26, -13, 13, -36, 36 } do
			for _, z in { math.abs(c.Z) - 9, 96, 45, math.abs(c.Z) + 10, 80 } do
				if z < STREET + 5 then continue end
				busy += 1
				task.spawn(function()
					local x = c.X + dx
					-- (de baixo do teto: o raio nasce na altura de uma pessoa)
					local floor = Workspace:Raycast(Vector3.new(x, 5, z * side), Vector3.new(0, -8, 0), ray)
					local inside = Workspace:Raycast(Vector3.new(x, 5, z * side), Vector3.new(0, 60, 0), ray) ~= nil -- tem teto: é dentro da loja, não o quintal
					if floor and inside and Step.Free(x, floor.Position.Y + 3.2, z * side) then
						row.tried += 1
						local at = Vector3.new(x, floor.Position.Y + 3.2, z * side)
						if walkable(at, Vector3.new(x, 3.4, 29 * side)) then table.insert(row.list, at) end
					end
					busy -= 1
				end)
			end
		end
	end
end
waitFor(function() return busy == 0 end, 60)
for _, row in r.shops do
	spots[row.zone] = spots[row.zone] or {}
	table.sort(row.list, function(a, b) return (a.X * 7 + a.Z * 13) % 11 < (b.X * 7 + b.Z * 13) % 11 end) -- (espalhados)
	row.n = #row.list
end
for zone, list in spots do -- uma de cada loja por vez
	for k = 1, 40 do
		for _, row in r.shops do
			if row.zone == zone and row.list[k] then table.insert(list, { id = row.id, at = row.list[k] }) end
		end
	end
end

-- as quinas da vitrine de cada lojinha, encostado na parede e no peitoril: a malha do Roblox tem ali, em algumas, um bolsão de onde só se entra (Route: o caminho ao contrário)
local corners = {}
r.corners = 0
for _, shop in Workspace.SmallShops:GetChildren() do
	local hall, front, id = shop:FindFirstChild("Hall"), shop:FindFirstChild("Fachada"), shop:GetAttribute("ShopId")
	local sill = front and front:FindFirstChild("Sill")
	local zone = if sill then PR.ZoneAt(sill.Position.X, sill.Position.Z) else 0
	if not hall or not sill or not P.PerZone[zone] then continue end
	corners[zone] = corners[zone] or {}
	for _, name in { "WallL", "WallR" } do
		local wall, c = hall[name], shop.Register.Position
		local dx, dz = math.sign(c.X - wall.Position.X), math.sign(c.Z)
		local at = Vector3.new(wall.Position.X + dx * (wall.Size.X / 2 + 1.05), 3.4, sill.Position.Z + dz * (sill.Size.Z / 2 + 1.05))
		if Step.Free(at.X, at.Y, at.Z) and not Step.Free(at.X - dx * 0.2, at.Y, at.Z) and not Step.Free(at.X, at.Y, at.Z - dz * 0.2) then
			table.insert(corners[zone], { id = id, at = at })
			r.corners += 1
		end
	end
end

local home = {} -- o posto de cada segurança
for _, m in all("Guards") do home[m] = m.PrimaryPart.Position end

-- quem está sendo visto: o maior salto entre dois quadros e quando saiu da loja (ou chegou ao posto)
local seen = {}
RunService.Heartbeat:Connect(function(dt)
	for _, m in all("Police") do if not m.PrimaryPart.Anchored then Step.Walk(m.PrimaryPart, m.Humanoid, dt) end end
	for _, m in all("Guards") do if not m.PrimaryPart.Anchored then Step.Walk(m.PrimaryPart, m.Humanoid, dt) end end
end)
RunService.Heartbeat:Connect(function()
	for m, s in seen do
		if not m.PrimaryPart then continue end
		local at = flat(m.PrimaryPart.Position)
		if not s.done then
			s.leap = math.max(s.leap, (at - s.last).Magnitude)
			if s.home and (at - s.home).Magnitude < 3.2 or not s.home and math.abs(at.Z) <= STREET then
				s.done = os.clock() - s.t0
			elseif os.clock() - s.noted >= 2 then
				s.noted = os.clock()
				local to = m.Humanoid.WalkToPoint
				table.insert(s.trail, ("%.1f,%.1f>%.1f,%.1f"):format(at.X, at.Z, to.X, to.Z))
				if #s.trail == 9 then -- (parado? o que há em volta, e o caminho que o Roblox dá dali)
					local near = {}
					for _, part in Workspace:GetPartBoundsInBox(CFrame.new(m.PrimaryPart.Position), Vector3.new(8, 2.4, 8), s.look) do
						local b = part.CFrame:VectorToWorldSpace(part.Size)
						table.insert(near, ("%s x %.1f..%.1f z %.1f..%.1f"):format(part.Parent.Name .. "/" .. part.Name, part.Position.X - math.abs(b.X) / 2, part.Position.X + math.abs(b.X) / 2,
							part.Position.Z - math.abs(b.Z) / 2, part.Position.Z + math.abs(b.Z) / 2))
					end
					s.near = near
					task.spawn(function()
						local path = PathfindingService:CreatePath({ AgentRadius = AI.AgentRadius, AgentHeight = AI.AgentHeight, AgentCanJump = true, WaypointSpacing = 8 })
						path:ComputeAsync(m.PrimaryPart.Position, Vector3.new(at.X, 3.4, 29 * math.sign(at.Z)))
						local list = {}
						for _, w in path:GetWaypoints() do table.insert(list, ("%.1f,%.1f%s"):format(w.Position.X, w.Position.Z, if w.Action == Enum.PathWaypointAction.Jump then "J" else "")) end
						s.way = path.Status.Name .. " " .. table.concat(list, " ")
					end)
				end
			end
		end
		s.last = at
	end
end)
local pushes, realPush = {}, Doors.PushFor
Doors.PushFor = function(id, from)
	local wait = realPush(id, from)
	if wait > 0 then pushes[id] = (pushes[id] or 0) + 1 end
	return wait
end
r.pushes = pushes

local function place(m, at, goal)
	m.PrimaryPart.CFrame = CFrame.new(at)
	m.PrimaryPart.AssemblyLinearVelocity = Vector3.zero
	local look = OverlapParams.new()
	look.FilterType, look.RespectCanCollide, look.FilterDescendantsInstances = Enum.RaycastFilterType.Exclude, true, { Workspace.Police, Workspace.Guards }
	seen[m] = { last = flat(at), leap = 0, t0 = os.clock(), noted = os.clock(), trail = {}, home = goal and flat(goal), look = look }
end
local function shut() -- as portas fechadas
	for _, row in r.shops do if row.door and Doors.IsOpen(row.id) then Doors.Toggle(row.id) end end
	task.wait(Config.ShopDoors.Swing + 0.3)
end
local function people(on)
	for _, p in crowd do p.Character:Destroy() end
	table.clear(crowd)
	for _, zone in if on then { 2, 4, 6 } else {} do
		local rig = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
		rig.Name, rig.Parent = "Povo" .. zone, Workspace
		rig.HumanoidRootPart.Anchored = true
		rig:PivotTo(CFrame.new(Config.Map.AvenueStartX + Config.Map.ZoneLength * (zone - 0.5), 3.4, 0))
		local a = { Tutorial = 6 }
		table.insert(crowd, { Name = rig.Name, UserId = -24250000 - zone, Parent = Players, Character = rig, CharacterRemoving = rec,
			GetAttribute = function(_, k) return a[k] end, SetAttribute = function(_, k, v) a[k] = v end })
	end
	local list = { Workspace.Police, Workspace.Guards }
	for _, p in crowd do table.insert(list, p.Character) end
	Step.Ignore(list)
	ray.FilterDescendantsInstances = list
end

local turn = {} -- zona -> o próximo lugar
r.rounds = {}
local ok, err = pcall(function()
	for _, round in { { name = "derrubados, com gente na zona", crowd = true, knock = true, guards = true }, { name = "derrubados, com a rua vazia", crowd = false, knock = true, guards = true },
		{ name = "perderam a pessoa lá dentro", crowd = true, knock = false, guards = false },
		{ name = "encostados na quina da vitrine", crowd = true, knock = false, guards = false, corners = true } } do
		local row = { name = round.name, cops = {}, guards = {}, before = table.clone(pushes) }
		table.insert(r.rounds, row)
		people(round.crowd)
		task.wait(P.WakeCheck + 0.5)
		shut()
		table.clear(seen)
		local list, nth = {}, {}
		for _, m in all("Police") do
			local zone = m:GetAttribute("Zone")
			local mine = spots[zone] or {}
			turn[zone] = (turn[zone] or 0) % math.max(#mine, 1) + 1
			nth[zone] = (nth[zone] or 0) + 1
			local spot = if round.corners then (corners[zone] or {})[nth[zone]] else mine[turn[zone]]
			if not spot then continue end
			place(m, spot.at)
			table.insert(list, { m = m, id = spot.id, at = spot.at, kind = "cops" })
			if round.knock then m:SetAttribute("Health", 0) PO.OnHit(m, nil) end
		end
		if round.guards then
			for k, m in all("Guards") do
				local shop = m:GetAttribute("ShopId")
				local far = nil
				for _, one in r.shops do
					if one.id ~= shop then continue end
					local options = {}
					for _, at in one.list do if (flat(at) - flat(home[m])).Magnitude > 12 and (flat(at) - flat(home[m])).Magnitude < 58 then table.insert(options, at) end end
					far = options[(k * 3 + #r.rounds * 5) % math.max(#options, 1) + 1]
				end
				if not far then continue end
				place(m, far, home[m])
				table.insert(list, { m = m, id = shop, at = far, kind = "guards" })
				m:SetAttribute("Health", 0)
				Guards.OnHit(m, nil)
			end
		end
		local t0 = os.clock()
		waitFor(function()
			for _, one in list do if not (seen[one.m] and seen[one.m].done) then return false end end
			return true
		end, P.DownTime + P.Astray + 8)
		row.took = os.clock() - t0
		if round.knock then task.wait(math.max(0, P.DownTime + 0.6 - (os.clock() - t0))) end
		for _, one in list do
			local s = seen[one.m]
			local at = one.m.PrimaryPart.Position
			table.insert(row[one.kind], { who = one.m.Name, id = one.id, from = { math.floor(one.at.X), math.floor(one.at.Z) }, done = s.done, leap = s.leap, at = { math.floor(at.X), math.floor(at.Z) },
				knocked = one.m:GetAttribute("Knocked"), trail = s.trail, near = s.near, way = s.way })
		end
		row.after = table.clone(pushes)
	end

	-- atrás de alguém até os fundos da Relojoaria
	people(true)
	shut()
	table.clear(seen)
	Registry.Combat.DamagePlayer = function() return true end
	local m, c = Workspace.Police.Officer_5_1, Workspace.SmallShops.Relojoaria.Register.Position
	local ways = {}
	for _, way in { { 0, 28 }, { 0, 43 }, { -6.5, 43.5 }, { -14.6, 43.5 }, { -14.6, 53 }, { -7, 58.5 }, { 0, 62 } } do table.insert(ways, Vector3.new(c.X + way[1], 3.4, way[2] * math.sign(c.Z))) end
	place(m, ways[1])
	seen[m] = nil
	local rig = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	rig.Name, rig.Parent = "Fuga", Workspace
	rig.HumanoidRootPart.Anchored = true
	rig:SetAttribute("Carrying", 900)
	rig:PivotTo(CFrame.new(ways[1] + Vector3.new(8, 0, 0)))
	local marks = { Tutorial = 6 }
	table.insert(crowd, { Name = "Fuga", UserId = -24260000, Parent = Players, Character = rig, CharacterRemoving = rec,
		GetAttribute = function(_, k) return marks[k] end, SetAttribute = function(_, k, v) marks[k] = v end })
	local list = { Workspace.Police, Workspace.Guards }
	for _, p in crowd do table.insert(list, p.Character) end
	Step.Ignore(list)
	local deep = { chased = waitFor(function() return m:GetAttribute("Chasing") == true end, 6) }
	r.deep = deep
	for k = 2, #ways do
		local at = rig:GetPivot().Position
		while (ways[k] - at).Magnitude > 0.2 do -- devagar: ele vem colado
			at += (ways[k] - at).Unit * math.min((ways[k] - at).Magnitude, 7 * RunService.Heartbeat:Wait())
			rig:PivotTo(CFrame.new(at))
		end
	end
	task.wait(1)
	local from = m.PrimaryPart.Position
	deep.from = { math.floor(from.X), math.floor(from.Z) }
	deep.close = (flat(from) - flat(ways[#ways])).Magnitude
	deep.blind = not walkable(from, Vector3.new(c.X, 3.4, 29 * math.sign(c.Z)))
	table.remove(crowd)
	rig:Destroy()
	place(m, from)
	waitFor(function() return seen[m].done ~= nil end, P.Astray + 5)
	deep.done, deep.leap, deep.trail = seen[m].done, seen[m].leap, seen[m].trail
end)
if not ok then out.fail = tostring(err) end
for _, row in r.shops do row.list = nil end
logConn:Disconnect()
return HttpService:JSONEncode(out)
"""


def check(res):
    lines, bad = [], 0

    def row(good, text):
        nonlocal bad
        bad += 0 if good else 1
        lines.append(("ok    " if good else "FALHOU ") + text)

    r = res["r"]
    broken = [i["name"] for i in res["inits"] if not i["ok"]]
    row(res["base"]["ok"] and not broken, f"os sistemas ligam ({', '.join(broken) or 'todos'})")
    row(r["count"][0] == 20 and r["count"][1] == r["count"][2], f"{r['count'][0]} policiais e {r['count'][1]} seguranças no mapa ({r['count'][2]} postos)")
    shops = {s["id"]: s for s in r["shops"]}
    row(all(s["n"] >= 2 for s in shops.values()), "lugares de cada loja com caminho até a rua: " + ", ".join(f"{s['id']} (z{s['zone']}) {s['n']} de {s['tried']}" for s in shops.values()))
    row(r["corners"] == 18, f"{r['corners']} quinas de vitrine nas lojinhas com polícia (18: duas em cada uma das nove)")
    row("fail" not in res, "as rodadas foram até o fim" + (f": {res.get('fail')}" if "fail" in res else ""))
    for one in r["rounds"]:
        for kind, what in (("cops", "policiais"), ("guards", "seguranças")):
            rows = one[kind]
            if not rows:
                continue
            lost = [x for x in rows if not x.get("done")]
            flew = [x for x in rows if x.get("done") and x["leap"] >= LEAP]
            slowest = max((x["done"] for x in rows if x.get("done")), default=0)
            goal = "saíram da loja andando" if kind == "cops" else "voltaram ao posto andando"
            row(not lost and not flew, f"{one['name']}: {len(rows) - len(lost) - len(flew)} de {len(rows)} {what} {goal}, em {len({x['id'] for x in rows})} lojas (o mais demorado, {slowest:.0f} s)")
            slow = [x for x in rows if x.get("done") and x["leap"] < LEAP and x["done"] > SLOW] if "--lentos" in sys.argv else []
            for x in lost + flew + slow:
                trail = " ".join((x.get("trail") or [])[:14])
                lines.append(f"       {x['who']} em {x['id']} {tuple(x['from'])}: " + (f"aos {x['done']:.0f} s, maior passo {x['leap']:.0f}" if x.get("done") else f"ficou em {tuple(x['at'])}") + f"; {trail}")
                lines.append(f"           em volta: {'; '.join(x.get('near') or [])}")
                lines.append(f"           o caminho dali: {x.get('way')}")
        if one["cops"] and one["cops"][0].get("knocked") is not None:
            row(all(x["knocked"] is False for x in one["cops"] + one["guards"]), f"{one['name']}: todos voltam a valer no fim do tempo")
        with_door = {x["id"] for x in one["cops"] if shops[x["id"]]["door"]}
        before, after = (dict(one[k]) if isinstance(one.get(k), dict) else {} for k in ("before", "after"))  # (tabela vazia vem como lista)
        pushed = {k for k, v in after.items() if v > before.get(k, 0)}
        row(with_door <= pushed, f"{one['name']}: a porta fechada é empurrada por dentro ({', '.join(sorted(pushed & with_door))}" + (f"; faltou {', '.join(sorted(with_door - pushed))}" if with_door - pushed else "") + ")")
    deep = r.get("deep") or {}
    row(deep.get("chased") and deep.get("close", 99) < 6 and deep.get("blind"), f"atrás de alguém até os fundos da Relojoaria: chegou a {deep.get('close', -1):.0f} studs dele, em {deep.get('from')}, de onde o Roblox não acha saída")
    row(deep.get("done") and deep["leap"] < LEAP, f"atrás de alguém até os fundos da Relojoaria: volta de lá andando ({deep.get('done') or -1:.0f} s, maior passo {deep.get('leap', -1):.1f})"
        + ("" if deep.get("done") and deep["leap"] < LEAP else "; " + " ".join(deep.get("trail") or [])))
    noise = [m for m in res["logs"] if "Animation" not in m["text"]]
    row(not noise, "nenhum erro nem aviso" + (": " + json.dumps(noise[:4], ensure_ascii=False)[:600] if noise else ""))
    return lines, bad


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    lines, over = game_check.sized([("da volta a pé", script)])
    print("\n".join(lines))
    if over:
        return 1
    result = game_check.run_one("da volta a pé", script, "290s")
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
