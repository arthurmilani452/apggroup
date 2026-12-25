#!/usr/bin/env python3
"""
Confere a perseguição com emoção (o bote, o cerco, a viatura e a tela de quem foge) num servidor do Roblox de verdade.

    python3 avenida/tools/smoke/police_moves_check.py                   # o servidor: bote, cerco, viatura (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/police_moves_check.py --tela            # a tela: beirada, sirene, câmera, coração, balões e a viatura andando
    python3 avenida/tools/smoke/police_moves_check.py --tela --dump <a.json>   # e grava a árvore das telas, para desenhar o estudo

O servidor: os módulos de verdade, no mapa publicado, com os sistemas que o police_check liga (o molde é dele). A física não roda na Luau
Execution, então o MOTOR do check leva cada policial pela reta do Humanoid.WalkToPoint na WalkSpeed dele, e as pessoas falsas correm por
conta. Decisões, tempos, raios (parede, carro parado) e a escolha do lugar da viatura são os do jogo. Não exercitado: o empurrão da física
no bote, um jogador de verdade no celular, o som e o desenho 3D. A chance de escapar é medida na simulação (tests/policefuga_spec.luau).
"""
import json
import os
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import police_check  # noqa: E402

PLACE = os.path.join(os.path.dirname(game_check.SRC), "place", "AvenidaDoAssalto.rbxlx")


def swap(text, old, new):
    if text.count(old) != 1:
        raise SystemExit(f"o molde não tem mais {old[:60]!r} uma vez só (atualize o police_moves_check.py)")
    return text.replace(old, new)


def parked():
    """O posto e a caixa de cada viatura do lugar MONTADO (place/): a conferência põe no mapa publicado, que pode ser o de antes."""
    root = ET.parse(PLACE).getroot()
    kids = lambda i: {k.find("Properties/*[@name='Name']").text: k for k in i.findall("Item")}
    prop = lambda i, name: next(p for p in i.find("Properties") if p.get("name").lower() == name)
    xyz = lambda e, keys: ", ".join(e.find(k).text for k in keys)
    police = kids(kids(root)["Workspace"])["Police"]
    turn = ("X", "Y", "Z", *(f"R{i}{j}" for i in range(3) for j in range(3)))
    rows = []
    for name, item in sorted(kids(police).items()):
        part = kids(item)["Hitbox"] if name.startswith("Viatura_") else item
        rows.append(f'["{name}"] = {{ CFrame.new({xyz(prop(part, "cframe"), turn)}), Vector3.new({xyz(prop(part, "size"), "XYZ")}) }}')
    return """
for name, spot in { %s } do
	local item = workspace:FindFirstChild("Police") and workspace.Police:FindFirstChild(name)
	local part = item and (item:FindFirstChild("Hitbox") or item)
	if part and part:IsA("BasePart") then
		part.CFrame, part.Size = spot[1], spot[2]
	end
end
""" % ", ".join(rows)


def build_script():
    names = ", ".join(json.dumps(s) for s in police_check.systems())
    head = police_check.BODY[:police_check.BODY.index("-- 1) os policiais nascem em threads")]
    head = swap(head, ', Workspace:FindFirstChild("Police"), ', ", ")  # aqui o posto e a viatura do mapa ficam
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(police_check.game_sources()),
        f"local SYSTEMS = {{ {names} }}",
        parked(), head, BODY,
    ])


BODY = r"""
local PM = require(Shared.PoliceMoves)
local Strings = require(Shared.Strings)
local Car = require(GameFolder.PoliceCar)
local folder = Workspace:FindFirstChild("Police")
local D, V = P.Dive, P.Car
local function list(zone)
	local res = {}
	for _, m in if folder then folder:GetChildren() else {} do
		if m:IsA("Model") and m:GetAttribute("IsPolice") == true and (zone == nil or m:GetAttribute("Zone") == zone) then table.insert(res, m) end
	end
	table.sort(res, function(a, b) return a.Name < b.Name end)
	return res
end
r.want = 0
for _, n in P.PerZone do r.want += n end -- a zona do Banco trouxe mais dois
waitFor(function() return #list() >= r.want end, 20)
r.total = #list()

-- 1) cada um com o seu jeito
r.who, r.crewOk = {}, true
for _, m in list() do
	local zone, who = m:GetAttribute("Zone"), m:GetAttribute("Who")
	r.who[tostring(zone)] = (r.who[tostring(zone)] or "") .. " " .. tostring(who)
	if Config.GuardLook.Kinds[who] == nil or not table.find(P.Crew[zone] or {}, who) then r.crewOk = false end
end

local noop = { Connect = function() return { Disconnect = function() end } end }
local says = {}
local rec = { FireClient = function() end, FireAllClients = function(_, kind, data)
	if kind == "PoliceMove" and data.Move == "Mood" then table.insert(says, { kind = data.Kind, at = os.clock(), model = data.Model }) end
end }
Registry.Remotes = { Event = rec, Effect = rec, Alarm = rec, Notify = rec, State = rec, NotifyPlayer = function() end, NotifyAll = function() end }
Registry.Analytics = { Log = function() end }
Registry.Economy = { AddVault = function(_, n) return n end, AddWallet = function() end, Push = function() end, RefreshSpeed = function() end }

local people = {}
PO.Source = function() return people end
local serial = 0
local function fake(name, at, bag, tutorial)
	serial += 1
	local rig = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	rig.Name, rig.Parent = name, Workspace
	rig.HumanoidRootPart.Anchored = true
	rig:SetAttribute("Stamina", 1e6)
	rig:PivotTo(CFrame.new(at))
	local a = { Tutorial = tutorial or 6 }
	local p = { Name = name, UserId = -24243000 - serial, Parent = Players, Character = rig, CharacterRemoving = noop, attrs = a,
		GetAttribute = function(_, k) return a[k] end, SetAttribute = function(_, k, v) a[k] = v end }
	if bag then Carry.Give(p, bag) end
	table.insert(people, p)
	return p
end
local function leave(p)
	local i = table.find(people, p)
	if i then table.remove(people, i) end
	p.Parent = nil
	PO.OnPlayerRemoving(p)
	p.Character:Destroy()
end
local function put(p, pos) p.Character:PivotTo(CFrame.new(pos)) end
local function posOf(p) return p.Character.HumanoidRootPart.Position end

-- o motor: cada policial solto anda para o WalkToPoint na velocidade dele (a física não roda aqui)
local dt, running = 0, true
task.spawn(function()
	while running do
		dt = task.wait()
		for _, m in list() do
			local root, hum = m:FindFirstChild("HumanoidRootPart"), m:FindFirstChildOfClass("Humanoid")
			if root and hum and not root.Anchored then
				local d = hum.WalkToPoint - root.Position
				d = Vector3.new(d.X, 0, d.Z)
				if hum.WalkToPoint.Magnitude > 1 and d.Magnitude > 0.3 then
					local go = d.Unit * math.min(d.Magnitude, hum.WalkSpeed * dt)
					local at = root.Position + go
					root.CFrame = CFrame.lookAt(at, at + d.Unit)
				end
			end
		end
	end
end)

local ray = RaycastParams.new()
ray.FilterType = Enum.RaycastFilterType.Exclude
local function clear(a, b, skip)
	ray.FilterDescendantsInstances = { folder, skip }
	return Workspace:Raycast(a, b - a, ray) == nil
end

-- um X da avenida: a `d` studs do começo da zona ou, negativo, do fim dela (o tamanho da rua é o do Config.Map)
local function zoneX(zone, d)
	local x0 = Config.Map.AvenueStartX + Config.Map.ZoneLength * (zone - 1)
	return if d >= 0 then x0 + d else x0 + Config.Map.ZoneLength + d
end
local EDGE = math.floor(Config.Map.AvenueWidth / 2 + 10) -- |z| de onde as calçadas acabam, na frente das lojas

---------------------------------------------------------------------
-- 2) o bote, na zona 2 (um policial só)
---------------------------------------------------------------------
local function dives()
	local z = {}
	r.dive = z
	local m = list(2)[1]
	local root = m.HumanoidRootPart
	local gap = (D.Fly[1] + D.Fly[2]) / 2 * (D.Speed - P.Speed[2]) -- no meio da distância de onde ele se joga
	local who = fake("Bote", root.Position + Vector3.new(gap, 0, 0), { Kind = "shop", Amount = 300, ShopId = "Pastelaria" })
	-- a pessoa anda na frente dele, em linha reta pela rua, até ele se jogar
	local function until_(what, secs, each)
		local t = os.clock()
		while m:GetAttribute("Act") ~= what and os.clock() - t < secs do
			if each then each() end
			task.wait()
		end
		return m:GetAttribute("Act") == what
	end
	local function flee()
		local p = posOf(who)
		local x = p.X - P.Speed[2] * dt
		if x < zoneX(2, 17) then x = zoneX(2, -20) root.CFrame = CFrame.new(x + gap, root.Position.Y, 0) end
		put(who, Vector3.new(x, root.Position.Y, 0))
	end
	-- até o aviso, sempre a `gap` studs dele. Ele leva até 0,2 s (um passo da IA) para sair correndo: se ela já fosse na frente nesse tempo, a
	-- distância passava do alcance do bote (Config.Police.Dive.Fly); com os dois na mesma velocidade ele nunca se jogava, e isto falhava às vezes
	local function lead()
		local x = root.Position.X - gap
		if x < zoneX(2, 17) then x = zoneX(2, -20) root.CFrame = CFrame.new(x + gap, root.Position.Y, 0) end
		put(who, Vector3.new(x, root.Position.Y, 0))
	end
	root.CFrame = CFrame.new(zoneX(2, -15), root.Position.Y, 0)
	put(who, Vector3.new(zoneX(2, -15) - gap, root.Position.Y, 0))
	local t0 = os.clock()
	z.ready = until_("Ready", 12, lead)
	z.after = os.clock() - t0
	z.readyFor = m:GetAttribute("ActFor") == who.UserId
	local tReady = os.clock()
	z.fly = until_("Fly", 2, flee)
	z.warn = os.clock() - tReady
	z.flySpeed = m.Humanoid.WalkSpeed
	-- seguiu reto: pega
	z.down = until_("Down", 2, flee)
	z.trip = who.Character:GetAttribute("Pace")
	z.up = m:GetAttribute("ActTime")
	z.anchored = root.Anchored
	z.keeps = Carry.IsCarrying(who) and who.Character:GetAttribute("Knocked") ~= true
	z.breath = who.Character:GetAttribute("Stamina") -- o bote não tira fôlego
	task.wait(0.25)
	z.chased = who.attrs.Chased == true -- no chão, mas a perseguição continua
	task.wait(D.Trip.Time)
	z.tripEnds = who.Character:GetAttribute("Pace") == nil
	-- vira na hora do voo: ele cai de cara
	local function again()
		root.CFrame = CFrame.new(zoneX(2, -15), root.Position.Y, 0)
		put(who, Vector3.new(zoneX(2, -15) - gap, root.Position.Y, 0))
		return until_("Ready", 14, lead) and until_("Fly", 2, flee)
	end
	z.fly2 = again()
	local side = 0
	z.down2 = until_("Down", 2, function() side = math.min(6, side + P.Speed[2] * dt) flee() local p = posOf(who) put(who, Vector3.new(p.X, p.Y, side)) end)
	z.miss = m:GetAttribute("ActTime")
	z.almost = who.Character:GetAttribute("Pace")
	local tDown = os.clock()
	local hits = who.Character:GetAttribute("Stamina")
	-- enquanto ele está no chão ninguém bate (de pé de novo, com ela ali do lado, o cassetete dele alcança)
	z.quiet = true
	waitFor(function()
		if root.Anchored and who.Character:GetAttribute("Stamina") ~= hits then z.quiet = false end
		return not root.Anchored
	end, 4)
	z.lay = os.clock() - tDown
	-- pula na hora: passa por cima
	z.fly3 = again()
	z.down3 = until_("Down", 2, function() flee() put(who, posOf(who) + Vector3.new(0, 3, 0)) end)
	z.jump = who.Character:GetAttribute("Pace")
	-- desistiu: mãos no joelho
	root.CFrame = CFrame.new(zoneX(2, -15), root.Position.Y, 0)
	waitFor(function() return not root.Anchored end, 4)
	local t = os.clock()
	while m:GetAttribute("Act") ~= "Pant" and os.clock() - t < P.GiveUpAfter + 6 do
		root.CFrame = CFrame.new(zoneX(2, -15), root.Position.Y, 0) -- não sai do lugar: ela fica sempre longe
		put(who, Vector3.new(zoneX(2, -45), root.Position.Y, 0))
		task.wait(0.05)
	end
	z.pant = m:GetAttribute("Act") == "Pant"
	leave(who)
	z.pantEnds = waitFor(function() return m:GetAttribute("Act") == nil end, P.Pant + 2)
end

---------------------------------------------------------------------
-- 3) o cerco e a viatura, na zona 3 (dois policiais, uma fuga comprida)
---------------------------------------------------------------------
local function siege()
	local z = { dives = 0, two = 0, ahead = 0, both = 0, behind = 0, lead = 0 }
	r.siege = z
	local a, b = list(3)[1], list(3)[2]
	local y = a.HumanoidRootPart.Position.Y
	a.HumanoidRootPart.CFrame = CFrame.new(zoneX(3, -14), y, 3)
	b.HumanoidRootPart.CFrame = CFrame.new(zoneX(3, -15), y, -8)
	local who = fake("Cerco", Vector3.new(zoneX(3, -23), y, 0), { Kind = "shop", Amount = 300, ShopId = "Pastelaria" })
	local car = folder:FindFirstChild("Viatura_3")
	local box = car and car:FindFirstChild("Hitbox")
	z.car = box ~= nil
	local home = box and box.CFrame
	local speed, dir, x = P.Speed[3], -1, zoneX(3, -23)
	local t0, seen = nil, {}
	local start = os.clock()
	while os.clock() - start < 42 do
		task.wait()
		x += dir * speed * dt
		if x < zoneX(3, 17) then dir = 1 elseif x > zoneX(3, -15) then dir = -1 end
		put(who, Vector3.new(x, y, 0))
		if who.attrs.Chased and not t0 then t0 = os.clock() end
		-- os papéis
		local acts = 0
		for _, m in { a, b } do
			local act = m:GetAttribute("Act")
			if act == "Ready" or act == "Fly" then acts += 1 end
			local turn = m:GetAttribute("ActAt")
			if act == "Ready" and seen[m] ~= turn then seen[m] = turn z.dives += 1 end
		end
		z.two = math.max(z.two, acts)
		if a:GetAttribute("Target") == who.UserId and b:GetAttribute("Target") == who.UserId and a:GetAttribute("Act") == nil and b:GetAttribute("Act") == nil then
			z.both += 1
			local ga, gb = a.Humanoid.WalkToPoint, b.Humanoid.WalkToPoint
			local here = Vector3.new(x, y, 0)
			local da, db = (ga - here).Magnitude, (gb - here).Magnitude
			if math.min(da, db) < 6 then z.lead += 1 end
			local other = if da > db then ga else gb
			if (other.X - x) * dir > 3 then z.ahead += 1 end
			if math.max(da, db) < 3 then z.behind += 1 end -- os dois na mesma linha: o que era antes
		end
		-- a viatura
		if car and car:GetAttribute("RideAt") and not z.called then
			z.called = os.clock() - (t0 or start)
			z.spot = { car:GetAttribute("RideX"), car:GetAttribute("RideZ"), car:GetAttribute("RideYaw") }
			z.front = (z.spot[1] - x) * dir
		end
		if z.called and not z.stayed then
			local phase = Car.State(3)
			if phase == "go" and box.CanCollide then z.runsOver = true end
			if phase == "stay" and box.CanCollide then
				z.stayed = os.clock()
				z.at = { box.Position.X, box.Position.Z }
				-- a passagem: quantos studs da rua e da calçada cabem uma pessoa naquele ponto
				local params = OverlapParams.new()
				params.FilterType = Enum.RaycastFilterType.Exclude
				params.FilterDescendantsInstances = { who.Character, a, b }
				z.free, z.wide = 0, 2 * EDGE + 1
				for side = -EDGE, EDGE do
					local ok = true
					for _, part in Workspace:GetPartBoundsInBox(CFrame.new(box.Position.X, y + 0.4, side), Vector3.new(2, 4, 2), params) do
						if part.CanCollide then ok = false end
					end
					if ok then z.free += 1 end
				end
				z.hood = box.Size.Y
			end
		end
		if z.stayed and not z.left and Car.State(3) == "back" then z.left = os.clock() - z.stayed end
		if z.left and Car.State(3) == "home" and box.CanCollide then
			z.back = (box.CFrame.Position - home.Position).Magnitude < 0.01
			break
		end
	end
	z.stayed = z.stayed ~= nil
	z.still = who.attrs.Chased == true
	leave(who)
	-- quem fecha a zona não fica com ninguém: os alvos somem da tela
	z.freed = waitFor(function() return a:GetAttribute("Target") == nil and b:GetAttribute("Target") == nil end, 3)
end

---------------------------------------------------------------------
-- 4) malote valioso, na zona 4: a viatura vem logo, e não fecha em cima de ninguém
---------------------------------------------------------------------
local function rich()
	local z = {}
	r.rich = z
	local a = list(4)[1]
	local y = a.HumanoidRootPart.Position.Y
	a.HumanoidRootPart.CFrame = CFrame.new(zoneX(4, -7), y, 3)
	local who = fake("Rico", Vector3.new(zoneX(4, -19), y, 0), { Kind = "loot", Amount = 900, ShopId = "Eletronicos", Item = "Teste", Rarity = "Lendario" })
	z.carrying = Carry.IsCarrying(who)
	local car = folder:FindFirstChild("Viatura_4")
	local x, dir, t0 = zoneX(4, -19), -1, nil
	local start = os.clock()
	while os.clock() - start < 26 and not (car and car:GetAttribute("RideAt")) do
		task.wait()
		x += dir * P.Speed[4] * dt
		if x < zoneX(4, 15) then dir = 1 elseif x > zoneX(4, -13) then dir = -1 end
		put(who, Vector3.new(x, y, 0))
		if who.attrs.Chased and not t0 then t0 = os.clock() end
	end
	z.called = car ~= nil and car:GetAttribute("RideAt") ~= nil and os.clock() - (t0 or start)
	if z.called then
		-- parada bem onde ela vai ficar: a viatura chega e não fecha enquanto houver alguém ali
		local sx, sz = car:GetAttribute("RideX"), car:GetAttribute("RideZ")
		put(who, Vector3.new(sx, y, sz))
		waitFor(function() return Car.State(4) == "stay" end, 6)
		task.wait(0.8)
		local _, box = Car.State(4)
		z.soft = Car.State(4) == "stay" and box.CanCollide == false
		put(who, Vector3.new(sx, y, sz + (if sz > 0 then -14 else 14)))
		z.shut = waitFor(function() return box.CanCollide end, 2)
	end
	leave(who)
end

---------------------------------------------------------------------
-- 5) o tutorial, na zona 5: ninguém olha para ele
---------------------------------------------------------------------
local function tutorial()
	local z = { quiet = true }
	r.tutorial = z
	local a = list(5)[1]
	local at = a.HumanoidRootPart.Position
	local who = fake("Tutorial", at + Vector3.new(-9, 0, 0), { Kind = "shop", Amount = 300, ShopId = "Pastelaria" }, 1)
	local start = os.clock()
	while os.clock() - start < 20 do
		task.wait(0.1)
		if who.attrs.Chased or a:GetAttribute("Target") or who.Character:GetAttribute("Pace") then z.quiet = false end
	end
	leave(who)
end

-- 6) onde a viatura consegue parar: anda por cada zona e conta em quantos pontos da rua ela acha um lugar (o caminho todo livre)
r.spots, r.last = {}, Config.Map.ActiveZones
for zone = 2, r.last do
	local car = folder:FindFirstChild("Viatura_" .. zone)
	local good, all, worst = 0, 0, nil
	if car then
		local park = { X = car:GetAttribute("ParkX"), Z = car:GetAttribute("ParkZ"), Yaw = car:GetAttribute("ParkYaw") }
		for x = zoneX(zone, 70), zoneX(zone, -10), 15 do
			for _, line in { -P.Car.Mid, 0, P.Car.Mid } do -- no meio de cada mão e no meio da rua
				all += 1
				local spots = PM.CarSpots(park, { X = x, Z = line, VX = -P.Speed[zone], VZ = 0 }, zone)
				local ok = false
				for k, spot in spots do
					if k > 5 then break end
					if Car.Fits(zone, spot) then ok = true break end
				end
				if ok then good += 1 else worst = { x, line, #spots } end
			end
		end
	end
	r.spots[tostring(zone)] = { good = good, all = all, worst = worst, park = car ~= nil }
end

local jobs, done = { dives = dives, siege = siege, rich = rich, tutorial = tutorial }, 0
r.errs = {}
for name, fn in jobs do
	task.spawn(function()
		local ok, err = xpcall(fn, function(e) return tostring(e) .. " " .. debug.traceback() end)
		if not ok then table.insert(r.errs, name .. ": " .. string.sub(err, 1, 400)) end
		done += 1
	end)
end
waitFor(function() return done >= 4 end, 110)
r.done = done
running = false
r.says, r.badSays, r.tooClose = #says, {}, 0
local lastBy = {}
for _, s in says do
	if Config.Mood.Icons[s.kind] == nil then table.insert(r.badSays, tostring(s.kind)) end
	if lastBy[s.model] and s.at - lastBy[s.model] < P.MoodGap - 0.3 and s.kind ~= P.Moods.Quit then r.tooClose += 1 end -- (a de quem desiste vem na hora)
	lastBy[s.model] = s.at
end
PO.Source = nil
logConn:Disconnect()
return HttpService:JSONEncode(out)
"""


def check(result):
    lines, bad = [], 0

    def row(ok, text):
        nonlocal bad
        bad += not ok
        lines.append(("ok    " if ok else "FALHOU ") + text)

    r = result["r"]
    broken = [i for i in result["inits"] if not i["ok"]]
    row(result["base"]["ok"] and not broken, f"os módulos ligam ({len(result['inits'])} sistemas, com problema: {broken or 'nenhum'})")
    row(r.get("done") == 4 and not r.get("errs"), f"as quatro cenas chegaram ao fim ({r.get('done')}, erros: {r.get('errs') or 'nenhum'})")
    row(r.get("total") == r.get("want") and r.get("crewOk") is True, f"os {r.get('want')} policiais, cada um com o seu jeito: {r.get('who')}")

    def n(v, digits=2):
        return round(v, digits) if isinstance(v, (int, float)) and not isinstance(v, bool) else v

    z = r.get("dive") or {}
    row(z.get("ready") is True and z.get("readyFor") is True and 0.4 <= (z.get("after") or 0) <= 12,
        f"o bote só vem depois de um tempo de perseguição (avisou {n(z.get('after'))} s depois, olhando para quem foge: {z.get('readyFor')})")
    row(z.get("fly") is True and 0.4 <= (z.get("warn") or 0) <= 0.75 and z.get("flySpeed") == 75,
        f"o aviso dura {n(z.get('warn'))} s e só então ele se joga (a {n(z.get('flySpeed'))} studs/s)")
    row(z.get("down") is True and z.get("trip") == 0.35 and z.get("up") == 0.7 and z.get("anchored") is True,
        f"seguiu reto: pega, a pessoa tropeça (velocidade x {z.get('trip')}) e ele levanta logo ({z.get('up')} s)")
    row(z.get("keeps") is True and z.get("breath") == 1e6 and z.get("tripEnds") is True and z.get("chased") is True,
        f"o bote não tira o malote ({z.get('keeps')}) nem fôlego ({z.get('breath')}), o tropeço passa ({z.get('tripEnds')}) e, com ele no chão, a perseguição continua ({z.get('chased')})")
    row(z.get("fly2") is True and z.get("down2") is True and z.get("miss") == 2 and z.get("almost") == 1.25 and 1.8 <= (z.get("lay") or 0) <= 2.6 and z.get("quiet") is True,
        f"virou na hora: ele cai de cara ({n(z.get('lay'))} s no chão, sem bater em ninguém: {z.get('quiet')}) e quem escapou por pouco ganha um arranque (x {z.get('almost')})")
    row(z.get("fly3") is True and z.get("down3") is True and z.get("jump") == 1.25, f"pulou na hora: ele passa por baixo (x {z.get('jump')})")
    row(z.get("pant") is True and z.get("pantEnds") is True, f"quem desiste para bufando ({z.get('pant')}) e depois volta à ronda ({z.get('pantEnds')})")

    z = r.get("siege") or {}
    both = max(1, z.get("both") or 0)
    row((z.get("both") or 0) > 60 and z.get("ahead", 0) / both > 0.5 and z.get("lead", 0) / both > 0.8 and z.get("behind", 0) / both < 0.35,
        f"o cerco: com os dois atrás da mesma pessoa, um vai nela ({round(100 * z.get('lead', 0) / both)}% do tempo) e o outro corre para a frente dela "
        f"({round(100 * z.get('ahead', 0) / both)}%); os dois na mesma linha só em {round(100 * z.get('behind', 0) / both)}%")
    row(z.get("dives", 0) >= 1 and z.get("two") == 1, f"nunca dois botes juntos na mesma pessoa ({z.get('dives')} botes, no máximo {z.get('two')} por vez)")
    row(z.get("car") is True and 6.5 <= (z.get("called") or 0) <= 22 and (z.get("front") or 0) >= 48,
        f"perseguição comprida chama a viatura do posto ({n(z.get('called'), 1)} s depois, {n(z.get('front'), 0)} studs na frente de quem foge, em {[n(v, 1) for v in z.get('spot') or []]})")
    row(z.get("stayed") is True and not z.get("runsOver") and 9 <= (z.get("left") or 0) <= 11.5 and z.get("back") is True,
        f"ela não atropela (colidiu andando: {z.get('runsOver') or False}), fecha por {n(z.get('left'), 1)} s e volta exatamente para a vaga ({z.get('back')})")
    row((z.get("free") or 0) >= 14 and (z.get("hood") or 9) < 4, f"sobra passagem: {z.get('free')} dos {z.get('wide')} studs da rua e das calçadas, e o capô tem {n(z.get('hood'))} studs de altura")
    row(z.get("freed") is True, f"quem saiu do jogo solta os dois ({z.get('freed')})")

    z = r.get("rich") or {}
    row(z.get("carrying") is True and 2.5 <= (z.get("called") or 0) <= 16, f"malote valioso chama a viatura mais cedo ({n(z.get('called'), 1)} s)")
    row(z.get("soft") is True and z.get("shut") is True, f"com alguém bem no lugar, ela não fecha em cima da pessoa ({z.get('soft')}); saiu, fechou ({z.get('shut')})")
    row((r.get("tutorial") or {}).get("quiet") is True, "quem está no tutorial não é perseguido, não leva bote nem viatura")
    spots = r.get("spots") or {}
    row(all((spots.get(str(k)) or {}).get("park") and spots[str(k)]["good"] / max(1, spots[str(k)]["all"]) >= 0.6 for k in range(2, int(r.get("last") or 6) + 1)),
        "a viatura acha lugar livre no mapa de verdade: " + ", ".join(f"zona {k}: {s['good']} de {s['all']}" for k, s in sorted(spots.items())))
    row((r.get("says") or 0) >= 5 and not r.get("badSays") and r.get("tooClose") == 0,
        f"a cara dos policiais: {r.get('says')} desenhinhos, todos conhecidos (errados: {r.get('badSays') or 'nenhum'}), com o respiro de cada um ({r.get('tooClose')} colados), nenhum texto")
    errors = [x for x in result["logs"] if x["kind"] == "MessageError" or any(t in x["text"] for t in ("[Police]", "[Chase]", "[Combat]", "[Carry]", "[Pace]"))]
    row(not errors, f"o Output fica sem erro nem aviso do jogo ({len(result['logs'])} linhas, {len(errors)} do jogo) " + "; ".join(x["text"][:200] for x in errors[:4]))
    return lines, bad


def main():
    script, name, judge = build_script(), "da perseguição", check
    if "--tela" in sys.argv:
        import police_screen
        script, name, judge = police_screen.build_script(), "da tela de quem foge", police_screen.check
    if "--script" in sys.argv:
        print(script)
        return 0
    size = len(script.encode("utf-8"))
    print(f"info  script {name}: {size} bytes de {game_check.SIZE_LIMIT} (limite do Open Cloud: 1048576)")
    if size > game_check.SIZE_LIMIT:
        print("FALHOU o script passa do limite do Open Cloud")
        return 1
    result = game_check.run_one(name, script, "240s")
    if result is None:
        return 1
    if "--dump" in sys.argv:
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump({"shots": result.pop("shots", {})}, f)
    if "--cru" in sys.argv:
        print(json.dumps(result.get("r"), ensure_ascii=False, indent=1))
    lines, bad = judge(result)
    print("\n".join(lines))
    print(f"\n{sum(1 for x in lines if x.startswith('ok'))} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
