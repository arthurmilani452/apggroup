#!/usr/bin/env python3
"""
Confere os andares por dentro da base (Game/Floors, com o elevador no Game/Home e o roubo no Game/Invasion) num servidor do Roblox de verdade (Open Cloud): as salas
invisíveis no lugar certo, o elevador que leva e traz, o dono que recolhe, o ladrão que leva um andar e entrega, os limites, a porta que fecha, a base que sobe de nível e
ninguém preso nem perdido.

    python3 avenida/tools/smoke/andares_check.py               # com os andares ligados
    python3 avenida/tools/smoke/andares_check.py --desligado   # confere que FloorBook.On = false volta à casa de antes
    python3 avenida/tools/smoke/andares_check.py --script      # só imprime o script Luau que seria enviado

Usa os jogadores falsos, o "apertar o botão" e o "andar" do casa_check.py (os módulos são os de verdade, nos terrenos do lugar publicado; nada é publicado nem gravado). A
FÍSICA NÃO RODA na Luau Execution, e não há tela: a porta correndo, a viagem, a câmera, o monte e o celular ficam para a conferência no jogo (e para o floors_tela_spec).
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import casa_check  # noqa: E402
import game_check  # noqa: E402

casa_check.WANTED = casa_check.WANTED + ("Floors",)


def shared_sources(on):
    out = []
    for name, text in game_check.modules(game_check.SHARED):
        if name == "FloorBook" and not on:
            if text.count("\tOn = true,") != 1:
                raise SystemExit("FloorBook.On não achado (atualize o andares_check.py)")
            text = text.replace("\tOn = true,", "\tOn = false,")
        out.append((name, text))
    return out


START = r"""
	local Book, F, FL, LR = require(Shared.FloorBook), require(Shared.FloorRules), require(Shared.FloorLayout), require(Shared.LevelRules)
	local Floors = Registry.Floors
	Inv.OpenFor = 14
	local seen = {}
	Registry.Remotes.Alarm = { FireClient = function(_, who, on, name, index, info) table.insert(seen, { who = who.Name, on = on, name = name, floor = info and info.Floor }) end }
	local plain = fake
	local function join(name, farm, over)
		local all = { Farm = farm, House = LR.Gives(farm).House, Decoders = { Comum = 9, Raro = 9, Epico = 9 }, Stats = { Delivered = 5, ShopsRobbed = { Eletronicos = true } } }
		for k, v in over or {} do all[k] = v end
		local p = plain(name, all)
		p.profile.CanSave = true
		return p
	end
	local function now() return math.floor(Workspace:GetServerTimeNow()) end
	local function room(i, floor) return Workspace.Homes["Home" .. i]:FindFirstChild("Floor" .. floor) end
	local function button(i, floor, point, name) local m = room(i, floor) local p = m and m:FindFirstChild(point) return p and p:FindFirstChild(name) end
	local function floorFrame(i, floor) return hallOf(i) * CFrame.new(0, F.Up(floor), FL.Z) end
	local function toLift(p, i, floor)
		local to = F.Out(floor, 0)
		if floor > 1 then return walk(p, hallOf(i), { 7, FL.Z - 6 }) or walk(p, hallOf(i), { to[1], to[2] }) or "livre" end
		return walk(p, hallOf(i), { 0, -16.2 }) or walk(p, hallOf(i), { -19.1, -16.2 }) or walk(p, hallOf(i), { to[1], to[2] }) or "livre"
	end
	local function ride(p, i, to) -- da porta do elevador em que está
		local from = Home.FloorOf(p) or 1
		task.wait(0.7)
		if not sees(p, button(i, from, "LiftPoint", "LiftPrompt")) then return "não vê o botão" end
		local ok, why = Home.Ride(p, to)
		if not ok then return "recusou " .. tostring(why) end
		waitFor(function() return (Home.FloorOf(p) or 1) == to end, 4)
		return if (Home.FloorOf(p) or 1) == to and (p.attrs.HomeFloor or 1) == to and p.attrs.HomeIn == i then "foi" else "não chegou"
	end
	local function toPile(p, i, floor) return walk(p, floorFrame(i, floor), { 0, -8 }) or walk(p, floorFrame(i, floor), { 0, -10.6 }) or "livre" end
"""

ON = START + r"""
	-- 1) base de madeira: nem elevador nem andar. Subiu para a Pedra, o Ferro e o Diamante: nascem, invisíveis, no lugar
	local ana = join("Ana", 2)
	local a = Plots.Assign(ana)
	local d = ana.profile.Data
	r.wood = { room(a, 1) == nil, Workspace.Homes["Home" .. a]:GetAttribute("Floors") or 1, Floors.TopOf(a), Plots.Models()[a]:GetAttribute("Floors") }
	r.tops = {}
	for _, level in { 4, 7, 30, 1, 7 } do
		d.Farm = level
		LR.Raise(d)
		Plots.Rebuild(ana)
		local list = {}
		for floor = 1, 9 do table.insert(list, if room(a, floor) then floor else nil) end
		table.insert(r.tops, { level, Floors.TopOf(a), list, #(d.Floors.Since) })
	end
	local wrong, strangers, most = {}, {}, 0
	for floor = 1, 3 do
		local n = 0
		for _, part in room(a, floor):GetDescendants() do
			if part:IsA("BasePart") then
				n += 1
				local solid = part.Name ~= "LiftPoint" and part.Name ~= "PilePoint"
				if not part.Anchored or part.Transparency < 1 or part.CanTouch or part.CastShadow or part.CanCollide ~= solid then table.insert(wrong, part:GetFullName()) end
			end
		end
		most = math.max(most, n)
		if floor > 1 then -- nada do mapa, do salão ou do andar vizinho entra nesta sala, nem por perto
			local R0, params = FL.Room, OverlapParams.new()
			params.FilterType, params.FilterDescendantsInstances = Enum.RaycastFilterType.Exclude, { room(a, floor) }
			for _, part in Workspace:GetPartBoundsInBox(floorFrame(a, floor) * CFrame.new(0, R0.H / 2, (R0.Z0 + R0.Z1) / 2), Vector3.new(R0.X1 - R0.X0 + 8, R0.H + 30, R0.Z1 - R0.Z0 + 14), params) do
				if part ~= Workspace.Terrain then table.insert(strangers, part:GetFullName()) end
			end
		end
	end
	r.solid = { wrong, strangers, most }
	-- a porta do elevador do salão não encosta em nenhum corpo das quatro casas, e da entrada até ela se anda
	scenes()
	r.lift = {}
	goIn(ana, a, "EnterPrompt")
	for house = 2, 4 do
		d.House = house
		Plots.Rebuild(ana)
		local at0 = L.Lift
		local params = OverlapParams.new()
		params.FilterType, params.FilterDescendantsInstances, params.RespectCanCollide = Enum.RaycastFilterType.Exclude, { room(a, 1), ana.Character }, true
		local hit = {}
		for _, part in Workspace:GetPartBoundsInBox(hallOf(a) * CFrame.new(at0.X, 0, at0.Z) * CFrame.Angles(0, math.rad(at0.Yaw), 0) * CFrame.new(0, FL.Lift.H / 2 + 0.2, FL.Lift.D / 2 - 0.1), Vector3.new(FL.Lift.W, FL.Lift.H, FL.Lift.D - 0.3), params) do table.insert(hit, part.Name) end
		pivot(ana, hallOf(a) * CFrame.new(0, standing(ana), -5))
		table.insert(r.lift, { #hit, hit[1] or "nada", toLift(ana, a, 1), walk(ana, hallOf(a), { -19.1, -16.2 }) or walk(ana, hallOf(a), { 0, -16.2 }) or walk(ana, hallOf(a), { 0, -30 }) or "livre" })
	end

	-- 2) o dono sobe, recolhe e desce
	task.wait(0.8)
	r.farRide = { (Home.Ride(ana, 3)), ana.attrs.HomeFloor == nil } -- do meio do salão não
	local text = Plots.Models()[a]:GetAttribute("Floors")
	d.Floors = { Since = { now() - Book.Full * 2, now() - Book.Full / 2 } }
	toLift(ana, a, 1)
	r.badRide = { (select(2, Home.Ride(ana, 4))), (select(2, Home.Ride(ana, 0))) }
	r.up = { ride(ana, a, 3), Plots.IsInside(ana, Plots.Models()[a], true), F.Where(table.unpack(at(ana, hallOf(a)))), rootOf(ana).CFrame.LookVector:Dot(-floorFrame(a, 3).ZVector) }
	r.upFeet = { footing(ana, rootOf(ana).CFrame) }
	r.toPile = toPile(ana, a, 3)
	local take, wallet = button(a, 3, "PilePoint", "TakePrompt"), d.Wallet
	r.take = { press(ana, take), d.Wallet - wallet, F.Own(7, 3, 0.5), sees(ana, button(a, 3, "PilePoint", "StealPrompt")) }
	wallet = d.Wallet
	r.again = { press(ana, take), d.Wallet - wallet, noted("Ana FLOOR_EMPTY") }
	r.half = { press(ana, take, 0.4), d.Wallet - wallet } -- soltou antes
	r.trick = { Home.Leave(ana, a), ana.attrs.HomeFloor } -- o SAIR do salão, pedido de lá de cima
	force(ana, Workspace.Homes["Home" .. a].Exit.LeavePrompt)
	task.wait(1)
	r.trick[3] = ana.attrs.HomeFloor
	r.back = { toLift(ana, a, 3), ride(ana, a, 2) }
	r.back[3] = toPile(ana, a, 2)
	wallet = d.Wallet
	press(ana, button(a, 2, "PilePoint", "TakePrompt"))
	r.back[4], r.back[5] = d.Wallet - wallet, F.Own(7, 2, 1)
	toLift(ana, a, 2)
	r.down = { ride(ana, a, 1), walk(ana, hallOf(a), { -19.1, -16.2 }) or walk(ana, hallOf(a), { 0, -16.2 }) or walk(ana, hallOf(a), { 0, -1.3 }) or "livre", waitFor(function() return ana.attrs.HomeIn == nil end, 3) }
	r.sign = { text ~= nil, #string.split(Plots.Models()[a]:GetAttribute("Floors"), ",") }

	-- 3) os ladrões: casa sem pistão. Cada um leva um andar só, dois por invasão, e o do cofre não soma
	local beto, caio, duda = join("Beto", 5), join("Caio", 12), join("Duda", 1, { Stats = { Delivered = 5, ShopsRobbed = {} } })
	local b = Plots.Assign(beto)
	Plots.Assign(caio)
	Plots.Assign(duda)
	d.Vault, d.Pistons = 5000, { Ferro = 0, Aco = 0, Blindado = 0 }
	d.Farm = 11
	LR.Raise(d)
	Plots.Rebuild(ana)
	d.Floors = { Since = { now() - Book.Full * 2, now() - Book.Full * 2, now() - Book.Full * 2 } }
	r.raidIn = { goIn(beto, a, "RaidPrompt") }
	r.raidUp = { toLift(beto, a, 1), ride(beto, a, 2), toPile(beto, a, 2) }
	task.wait(0.4)
	local tell = seen[#seen]
	r.alarm = tell and { tell.who, tell.on, tell.name, tell.floor } -- a faixa do dono diz o andar
	r.raidIn[2], r.raidIn[3] = goIn(caio, a, "RaidPrompt"), goIn(duda, a, "RaidPrompt")
	r.ownerSees = sees(beto, button(a, 2, "PilePoint", "TakePrompt"))
	local steal = button(a, 2, "PilePoint", "StealPrompt")
	r.hold = { steal.HoldDuration, F.Hold(2) }
	r.letGo = { press(beto, steal, 0.3), Carry.IsCarrying(beto), F.Fill(d.Floors, 2, now()) }
	task.wait(0.3)
	r.steal = { press(beto, steal), Carry.IsCarrying(beto), beto.Character:GetAttribute("Carrying"), F.Fill(d.Floors, 2, now()) }
	local m = Carry.Get(beto) or {}
	r.bag = { m.Kind, m.Floor, m.Amount, F.Bag(2, 4, 1).Amount, LR.Bag(m, 5), LR.Bag(m, 30) == LR.Bag({ Kind = "shop", Amount = m.Amount }, 30) }
	local sack = beto.Character:FindFirstChild("MaloteBack")
	local tone, dyed = F.Ore(2).Tone[1], 0
	for _, part in if sack then sack:GetDescendants() else {} do
		if part:IsA("BasePart") and part.Color == Color3.fromRGB(tone[1], tone[2], tone[3]) then dyed += 1 end
	end
	r.dyed = dyed
	r.told = { noted("Ana FLOOR_ROBBED"), noted("Beto YOU_STOLE"), Invasion.VaultLocked(ana) }
	-- o segundo leva o do Aço; o terceiro bate no limite, e o cofre ainda serve para ele
	r.second = { toLift(caio, a, 1), ride(caio, a, 4), toPile(caio, a, 4), press(caio, button(a, 4, "PilePoint", "StealPrompt")), Carry.IsCarrying(caio) }
	r.third = { toLift(duda, a, 1), ride(duda, a, 3), toPile(duda, a, 3), press(duda, button(a, 3, "PilePoint", "StealPrompt")), Carry.IsCarrying(duda), noted("Duda FLOOR_LIMIT"), F.Fill(d.Floors, 3, now()) }
	-- o primeiro desce com ele, sai pela porta e entrega uma vez
	r.wayDown = { toLift(beto, a, 2), ride(beto, a, 1), walk(beto, hallOf(a), { -19.1, -16.2 }) or walk(beto, hallOf(a), { 0, -16.2 }) or walk(beto, hallOf(a), { 0, -1.3 }) or "livre", Carry.IsCarrying(beto) }
	waitFor(function() return beto.attrs.HomeIn == nil end, 3)
	task.wait(0.4)
	r.outside = { beto.attrs.HomeIn == nil, Carry.IsCarrying(beto) }
	-- a porta fecha com os outros dois lá em cima: rua, e o malote do que levava fica (o monte volta)
	r.shut = waitFor(function() return d.ProtectedUntil > Workspace:GetServerTimeNow() end, Inv.OpenFor + 4)
	if Carry.IsCarrying(beto) then
		Carry.Get(beto).PickedAt -= 120
		local before = beto.profile.Data.Wallet
		pivot(beto, baseOf(b) * CFrame.new(0, 0.6 + standing(beto), 24))
		waitFor(function() return not Carry.IsCarrying(beto) end, 2)
		task.wait(0.4)
		r.paid = { beto.profile.Data.Wallet - before, LR.Bag(m, 5), Carry.IsCarrying(beto), (beto.profile.Data.Stats or {}).Invasions }
	end
	-- (sem pistão a porta nunca tranca: quem está lá em cima fica; então, com um pistão, a mesma cena até a porta fechar)
	r.stillUp = { caio.attrs.HomeFloor, Carry.IsCarrying(caio), duda.attrs.HomeFloor }
	d.Pistons = { Ferro = 1, Aco = 0, Blindado = 0 }
	Plots.Rebuild(ana)
	task.wait(0.8)
	r.late = { caio.attrs.HomeIn == nil and caio.attrs.HomeFloor == nil, isFront(at(caio, baseOf(a))), Carry.IsCarrying(caio), noted("Caio FLOOR_LATE"), F.Fill(d.Floors, 4, now()) > 0.98, noted("Ana FLOOR_BACK"), duda.attrs.HomeIn == nil,
		F.Fill(d.Floors, 2, now()) }

	-- 4) o malote caído lá em cima fica no piso do andar; o dono pega e volta para o monte. E o que ninguém pega volta sozinho
	d.Pistons, d.ProtectedUntil = { Ferro = 0, Aco = 0, Blindado = 0 }, 0
	Invasion.OnVacate(a) -- esquece a proteção guardada no estado do terreno
	Plots.Rebuild(ana)
	Config.Carry.DropTime = 9
	d.Floors.Since[2] = now() - Book.Full * 2
	task.wait(1.1)
	goIn(caio, a, "RaidPrompt")
	r.dropIn = { toLift(caio, a, 1), ride(caio, a, 3), toPile(caio, a, 3), press(caio, button(a, 3, "PilePoint", "StealPrompt")), Carry.IsCarrying(caio) }
	caio.Character:SetAttribute("Knocked", true)
	waitFor(function() return bagOnFloor("invasion") ~= nil end, 2)
	local bag = bagOnFloor("invasion")
	r.dropAt = bag and F.Where((function() local v = hallOf(a):PointToObjectSpace(bag:GetPivot().Position) return v.X, v.Y, v.Z end)())
	r.dropLow = bag and floorFrame(a, 3):PointToObjectSpace(bag:GetPivot().Position).Y
	goIn(ana, a, "EnterPrompt")
	r.ownerUp = { toLift(ana, a, 1), ride(ana, a, 3), toPile(ana, a, 3) }
	r.pick = { press(ana, bag and bag:FindFirstChildWhichIsA("ProximityPrompt", true)), F.Fill(d.Floors, 3, now()) > 0.98, bagOnFloor("invasion") == nil }
	caio.Character:SetAttribute("Knocked", false)

	-- 5) a base sobe de nível com gente lá em cima: ninguém sai do lugar, e o andar novo nasce vazio
	local spot = rootOf(ana).Position
	d.Farm = 15
	LR.Raise(d)
	Plots.Rebuild(ana)
	task.wait(0.3)
	r.grew = { ana.attrs.HomeFloor, (rootOf(ana).Position - spot).Magnitude < 0.1, room(a, 5) ~= nil, F.Fill(d.Floors, 5, now()), F.Fill(d.Floors, 3, now()) > 0.98, room(a, 5) and button(a, 5, "PilePoint", "StealPrompt") ~= nil }
	-- atravessou o piso; renasceu; apareceu lá sem o elevador
	pivot(ana, floorFrame(a, 3) * CFrame.new(0, -9, -10))
	r.fall = { waitFor(function() return ana.attrs.HomeIn == nil and ana.attrs.HomeFloor == nil end, 2), isFront(at(ana, baseOf(a))) }
	task.wait(C.Settle + 0.2)
	goIn(ana, a, "EnterPrompt")
	toLift(ana, a, 1)
	r.reborn = { ride(ana, a, 2) }
	Plots.TeleportHome(ana)
	r.reborn[2], r.reborn[3] = waitFor(function() return ana.attrs.HomeIn == nil and ana.attrs.HomeFloor == nil end, 2), math.abs(at(ana, baseOf(a))[3] - 24) < 1
	task.wait(C.Settle + 0.1)
	pivot(duda, floorFrame(a, 4) * CFrame.new(0, standing(duda), -10))
	r.sneak = waitFor(function() return isFront(at(duda, baseOf(a))) end, 1.5)

	-- 6) o dono sai do jogo: quem está lá em cima vai para a rua com o que pegou, e as salas vão embora
	task.wait(1.2)
	goIn(duda, a, "RaidPrompt")
	r.leftIn = { toLift(duda, a, 1), ride(duda, a, 2) }
	for _, name in { "Carry", "Combat", "Invasion", "Home" } do
		if Registry[name].OnPlayerRemoving then Registry[name].OnPlayerRemoving(ana) end
	end
	table.remove(people, table.find(people, ana))
	ana.Parent = nil
	Plots.Release(ana)
	task.wait(0.4)
	r.left = { duda.attrs.HomeIn == nil and duda.attrs.HomeFloor == nil, room(a, 1) == nil and room(a, 2) == nil, Floors.TopOf(a), Plots.Models()[a]:GetAttribute("Floors") == nil }
"""

OFF = START + r"""
	local ana = join("Ana", 30, { Floors = { Since = { 5, 6, 7 } } })
	local a = Plots.Assign(ana)
	r.off = { room(a, 1) == nil and room(a, 2) == nil, Floors.TopOf(a), Plots.Models()[a]:GetAttribute("Floors") == nil, Floors.State(ana) == nil, #ana.profile.Data.Floors.Since }
	goIn(ana, a, "EnterPrompt")
	local to = F.Out(1, 0)
	r.offWalk = { walk(ana, hallOf(a), { 0, -16.2 }) or walk(ana, hallOf(a), { -19.1, -16.2 }) or walk(ana, hallOf(a), { to[1], to[2] }) or walk(ana, hallOf(a), { -24.4, to[2] }) or "livre", Home.Ride(ana, 2), ana.attrs.HomeFloor == nil }
"""


def build_script(on=True):
    names = ", ".join(json.dumps(s) for s in casa_check.systems())
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(shared_sources(on)),
        "local GAME_SOURCES = " + game_check.lua_list(casa_check.game_sources()),
        f"local SYSTEMS = {{ {names} }}",
        casa_check.HOOK, game_check.default_data(), casa_check.HEAD, casa_check.BODY, ON if on else OFF, casa_check.TAIL,
    ])


def check(result, on):
    lines, bad = [], 0
    get = result["r"].get

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    def near(a, b, eps=0.05):
        return isinstance(a, (int, float)) and isinstance(b, (int, float)) and abs(a - b) <= eps

    row(all(i["ok"] for i in result["inits"]), f"os sistemas ligam ({[i for i in result['inits'] if not i['ok']] or len(result['inits'])})")
    row(not get("err"), f"a conferência roda até o fim {get('err') or ''}")
    if not on:
        row((get("off") or [])[:4] == [True, 1, True, True] and get("off")[4] == 3, f"desligado: nem elevador, nem salas, nem monte, e o save de quem já tinha fica como está ({get('off')})")
        row(get("offWalk") == ["livre", False, True], f"o canto do elevador é chão, e ninguém sobe ({get('offWalk')})")
    else:
        row(get("wood") == [True, 1, 1, ""], f"na madeira não há elevador ({get('wood')})")
        row(get("tops") == [[4, 2, [1, 2], 1], [7, 3, [1, 2, 3], 2], [30, 8, [1, 2, 3, 4, 5, 6, 7, 8], 7], [1, 1, [], 0], [7, 3, [1, 2, 3], 2]] or get("tops") == [[4, 2, [1, 2], 1], [7, 3, [1, 2, 3], 2], [30, 8, [1, 2, 3, 4, 5, 6, 7, 8], 7], [1, 1, {}, 0], [7, 3, [1, 2, 3], 2]],
            f"os andares nascem e somem com o nível: um por minério, com o relógio de cada um ({get('tops')})")
        s = get("solid") or [["?"], ["?"], 99]
        row(not s[0] and s[2] <= 16, f"só colisão invisível, parada e sem toque, até {s[2]} peças por andar {(s[0] or [])[:4]}")
        row(not s[1], f"nada do mapa, do salão ou do andar vizinho entra nas salas {(s[1] or [])[:5]}")
        x = get("lift") or []
        row(len(x) == 3 and all(v[0] == 0 and v[2] == "livre" and v[3] == "livre" for v in x), f"nas casas 2, 3 e 4 o elevador não encosta em nada e se anda até ele ({x})")
        row(get("farRide") == [False, True] and get("badRide") == ["LIFT_NONE", "LIFT_NONE"], f"do meio do salão, ou para um andar que não existe, não vai ({get('farRide')}, {get('badRide')})")
        u = get("up") or [0] * 4
        row(u[:3] == ["foi", True, 3] and u[3] > 0.999, f"sobe: está no Ferro, dentro da base, olhando o monte ({u})")
        g = get("upFeet") or [9]
        row(near(g[0], 0.05, 0.1) and len(g) == 1, f"com o chão embaixo e nada no corpo ({g})")
        k = get("take") or [False, 0, 1, True]
        row(get("toPile") == "livre" and k[0] and near(k[1], k[2], k[2] * 0.02 + 1) and k[1] > 0 and k[3] is False, f"o dono recolhe o que tem, e não vê o botão do ladrão ({get('toPile')}, {k})")
        row((get("again") or [])[1:] == [0, True] and (get("half") or [0, 1])[1] == 0, f"a segunda vez não paga, e soltar antes também não ({get('again')}, {get('half')})")
        row(get("trick") == [False, 3, 3], f"lá de cima o SAIR do salão não vale ({get('trick')})")
        b = get("back") or [0] * 5
        row(b[:3] == ["livre", "foi", "livre"] and near(b[3], b[4], 1), f"de um andar direto a outro, e recolhe lá também ({b})")
        row(get("down") == ["foi", "livre", True], f"desce e sai pela porta da rua ({get('down')})")
        row(get("sign") == [True, 2], f"o terreno conta os relógios para as telas ({get('sign')})")
        row(get("raidIn") == [True, True, True] and get("raidUp") == ["livre", "foi", "livre"], f"o ladrão entra e sobe pelo mesmo elevador ({get('raidIn')}, {get('raidUp')})")
        row(get("alarm") == ["Ana", True, "Beto", 2], f"o alarme do dono diz em que andar ele está ({get('alarm')})")
        h = get("hold") or [0, 1]
        row(near(h[0], h[1], 0.001) and h[0] > 3 and get("ownerSees") is False, f"ele segura mais que no cofre, e não vê o botão do dono ({h})")
        q = get("letGo") or [0, True, 0]
        row(q[1] is False and q[2] == 1, f"soltar antes não rouba ({q})")
        q = get("steal") or [False, False, 0, 1]
        row(q[0] and q[1] and (q[2] or 0) > 0 and q[3] < 0.01, f"segurar leva o monte ({q})")
        q = get("bag") or [0] * 6
        row(q[0] == "invasion" and q[1] == 2 and q[2] == q[3] and q[4] == (get("steal") or [0, 0, -1])[2] and q[5] is True, f"num malote de invasão, na escala de quem leva ({q})")
        row((get("dyed") or 0) >= 1, f"o saco tem a cor do minério ({get('dyed')} peças)")
        row(get("told") == [True, True, True], f"os dois são avisados, e o dono não esvazia o resto ({get('told')})")
        row(get("second") == ["livre", "foi", "livre", True, True], f"outro ladrão leva outro andar ({get('second')})")
        q = get("third") or [0] * 7
        row(q[:3] == ["livre", "foi", "livre"] and q[4] is False and q[5] and q[6] == 1, f"o terceiro não: dois andares por invasão ({q})")
        row(get("wayDown") == ["livre", "foi", "livre", True] and get("outside") == [True, True], f"ele tem de descer e sair pela porta com o malote ({get('wayDown')}, {get('outside')})")
        q = get("paid") or [0, 1, True, 0]
        row(get("shut") and q[0] == q[1] and q[0] > 0 and q[2] is False and q[3] == 1, f"a entrega paga uma vez, o que valia para ele, e a base fica protegida ({q})")
        q = get("late") or [0] * 8
        row(q[:2] == [True, True] and q[2] is False and q[3] and q[4] and q[5] and q[6], f"a porta trancou com eles lá em cima: rua, sem o malote, e o monte volta ({get('stillUp')}, {q})")
        row(near(q[7], 0, 0.02), f"o que foi entregue não volta ({q[7]})")
        row(get("dropIn") == ["livre", "foi", "livre", True, True] and get("dropAt") == 3 and 0.3 < (get("dropLow") or 0) < 2.5, f"derrubado no andar: o malote cai no piso dele ({get('dropIn')}, {get('dropAt')}, {get('dropLow')})")
        row(get("ownerUp") == ["livre", "foi", "livre"] and get("pick") == [True, True, True], f"o dono sobe, pega, e o monte volta ({get('ownerUp')}, {get('pick')})")
        q = get("grew") or [0] * 6
        row(q[0] == 3 and q[1] and q[2] and q[3] < 0.01 and q[4] and q[5], f"a base sobe de nível com ela lá em cima: nem sente, e o andar novo nasce vazio ({q})")
        row(get("fall") == [True, True], f"atravessou o piso do andar: frente da porta ({get('fall')})")
        row(get("reborn") == ["foi", True, True], f"renasceu ({get('reborn')})")
        row(get("sneak"), "quem aparece num andar sem o elevador vai para a rua")
        row(get("leftIn") == ["livre", "foi"] and get("left") == [True, True, 1, True], f"o dono saiu do jogo: rua, e as salas vão embora ({get('leftIn')}, {get('left')})")
    errors = [q["text"][:240] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Home|Floors|Plots|Invasion|Carry|Economy|Combat|PlotBuilder)\]", q["text"])]
    row(not errors, f"nenhum erro na Saída {errors[:4] if errors else ''}")
    return lines, bad


def main():
    on = "--desligado" not in sys.argv
    script = build_script(on)
    if "--script" in sys.argv:
        print(script)
        return 0
    result = game_check.run_one("dos andares por dentro" if on else "da casa sem os andares", script, "280s")
    if result is None:
        return 1
    lines, bad = check(result, on)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
