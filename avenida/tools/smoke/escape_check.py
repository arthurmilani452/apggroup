#!/usr/bin/env python3
"""
Confere a fuga (fumaça, casca de banana, skate, esconderijos e bueiros) num servidor do Roblox de verdade (Open Cloud).

    python3 avenida/tools/smoke/escape_check.py            # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/escape_check.py --script   # só imprime o script Luau que seria enviado

O mesmo molde do police_check: os módulos de verdade da polícia mais o Guards e o Escape, jogadores falsos (Character R15 ancorado)
entregues à IA pela Police.Source, e gravadores no lugar dos Remotes e do save. Os esconderijos e os bueiros são peças postas
pelo próprio check perto de um policial (as do mapa são conferidas no tests/test_hideouts.py). A FÍSICA NÃO RODA: "larga", "volta a
perseguir" e "escorrega" são o estado do laço da IA; andar de skate e a queda não são vistos aqui.
"""
import json
import sys

import game_check
import luau_exec  # noqa: F401  (o game_check usa)
import police_check

WANTED = police_check.WANTED + ("Guards", "Escape")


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
        raise SystemExit("o Main.server.luau não liga mais todos os sistemas da fuga (atualize o escape_check.py)")
    return order


HEAD, _ = police_check.BODY.split("-- 1) os policiais nascem em threads")
HEAD = HEAD.replace('Workspace:FindFirstChild("Drops") }', 'Workspace:FindFirstChild("Drops"), Workspace:FindFirstChild("Guards") }')

BODY = r"""
local Escape, Guards, Economy = Registry.Escape, Registry.Guards, Registry.Economy
local E = Config.Escape
local events, notes, logs = {}, {}, {}
local noop = { Connect = function() return { Disconnect = function() end } end }
local rec = { FireClient = function() end, FireAllClients = function() end }
Registry.Remotes = { Effect = rec, Alarm = rec, Notify = rec, State = rec,
	Event = { FireClient = function() end, FireAllClients = function(_, kind, data) if kind == "EscapeAnim" then table.insert(events, data) end end },
	NotifyPlayer = function(_, key) table.insert(notes, key) end, NotifyAll = function() end }
Registry.Analytics = { Log = function(_, ev, v, f) table.insert(logs, { ev = ev, item = f and f.item }) end }
Registry.Data = { Get = function(p) return p.profile end }
Economy.Push = function() end
local base = false -- o jogador está numa base? (o Plots de mentira)
Registry.Plots = { IsInside = function() return base end, Of = function() return nil end, IndexOf = function() return nil end, Models = function() return {} end }
local released = false
local realShops = Registry.Shops
local shopsRelease = realShops.Release
realShops.Release = function(p) local had = released released = false return shopsRelease(p) or had end

local nextId = -25252500
local function fake(name, carrying, own)
	local rig = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	rig.Name, rig.Parent = name, Workspace
	rig.HumanoidRootPart.Anchored = true
	rig:SetAttribute("Stamina", 1e6)
	rig:SetAttribute("MaxStamina", 1e6)
	local a = { Tutorial = 6 }
	nextId -= 1
	local p = { Name = name, UserId = nextId, Parent = Players, Character = rig, CharacterRemoving = noop, attrs = a,
		profile = { Data = { Escape = own or { Smoke = 3, Banana = 3, Skate = true }, Treadmill = { Level = 0 } } },
		GetAttribute = function(_, k) return a[k] end, SetAttribute = function(_, k, v) a[k] = v end }
	if carrying then Carry.Give(p, { Kind = "shop", Amount = carrying, ShopId = "Pastelaria" }) end
	return p
end
local function pivot(p, pos) p.Character:PivotTo(CFrame.new(pos)) end
local function drop(p)
	PO.Source = nil
	PO.OnPlayerRemoving(p)
	Escape.OnPlayerRemoving(p)
	Carry.OnPlayerRemoving(p)
	p.Parent = nil
	p.Character:Destroy()
end
local function count(kind) local n = 0 for _, e in events do if e.Kind == kind then n += 1 end end return n end
local function noted(key) return table.find(notes, key) ~= nil end
local function peels() return #Workspace.Escape.Bananas:GetChildren() end

local folder = Workspace:FindFirstChild("Police")
local officer
waitFor(function()
	for _, m in folder:GetChildren() do
		if m:GetAttribute("IsPolice") == true and m:GetAttribute("Zone") == 3 then officer = m end
	end
	return officer ~= nil
end, 20)
r.hasOfficer = officer ~= nil
local ok, err = pcall(function()
	local root = officer.HumanoidRootPart
	local home = root.CFrame
	local dir = if PR.ZoneAt(home.X + 40, home.Z) == 3 then 1 else -1
	local function at(studs) return root.Position + Vector3.new(dir * studs, 0, 0) end
	local function chasing() return officer:GetAttribute("Chasing") == true end
	-- sempre o mesmo policial na cena: os outros da zona saem de perto (nocauteados pelo check)
	for _, m in folder:GetChildren() do
		if m:GetAttribute("IsPolice") == true and m ~= officer then Combat.DamageGuard(m, 1e6, nil) end
	end

	-- 1) fumaça
	local who = fake("Fuga_A", 300)
	PO.Source = function() return { who } end
	pivot(who, at(30))
	r.smokePre = waitFor(chasing, 5)
	task.wait(0.4)
	r.smokeChased = who.attrs.Chased == true
	released = true
	local t0 = os.clock()
	r.smokeOk = Escape.Use(who, "Smoke")
	r.smokeLeft = who.profile.Data.Escape.Smoke
	r.smokeOff = not chasing() and who.attrs.Chased ~= true
	r.smokeCancel = noted("ESCAPE_ROB_CANCEL")
	r.smokeEvent = count("Smoke") == 1 and events[#events].UserId == who.UserId
	r.smokeKept = Carry.IsCarrying(who)
	local again = false
	pivot(who, at(6))
	while os.clock() - t0 < E.Smoke.Cloud + E.Smoke.After - 0.6 do
		again = again or chasing()
		task.wait(0.2)
	end
	r.smokeAgain = again
	-- 2) rastro frio: de longe não, de perto sim
	pivot(who, at(E.Cold.Radius + 6))
	while os.clock() - t0 < E.Smoke.Cloud + E.Smoke.After + 1.5 do task.wait(0.1) end
	r.coldFar = not chasing()
	pivot(who, at(E.Cold.Radius - 3))
	r.coldNear = waitFor(chasing, 2)

	-- 3) recusas
	who.profile.Data.Escape.Smoke = 0
	r.none = select(2, Escape.Use(who, "Smoke"))
	who.Character:SetAttribute("Knocked", true)
	r.knockedUse = select(2, Escape.Use(who, "Banana"))
	who.Character:SetAttribute("Knocked", false)
	r.unknown = Escape.Use(who, "Hide") == false and Escape.Request(who, 7) == false
	local fast = {}
	for _ = 1, E.UseRate + 2 do table.insert(fast, (select(2, Escape.Request(who, "Smoke")))) end
	r.tooFast = fast[#fast] == "TOO_FAST" and fast[1] == "ESCAPE_NONE"
	drop(who)
	officer:PivotTo(home)
	task.wait(0.4)

	-- 4) casca: o policial cai, a casca some, ele levanta e volta a perseguir
	who = fake("Fuga_B", 300)
	PO.Source = function() return { who } end
	pivot(who, at(24))
	r.peelPre = waitFor(chasing, 5)
	pivot(who, at(12))
	r.peelOk = Escape.Use(who, "Banana")
	r.peelCount, r.peelLeft = peels(), who.profile.Data.Escape.Banana
	pivot(who, at(26))
	task.wait(0.3)
	r.peelIdle = peels() == 1 and not root.Anchored -- longe dela, nada acontece
	local peelAt = Workspace.Escape.Bananas:GetChildren()[1]:GetPivot().Position
	local side = home.RightVector
	officer:PivotTo(CFrame.new(peelAt.X, home.Y, peelAt.Z) + side * 5)
	task.wait(0.25)
	officer:PivotTo(CFrame.new(peelAt.X, home.Y, peelAt.Z) - side * 5) -- passou por cima entre dois passos do laço
	r.slipped = waitFor(function() return root.Anchored and officer:GetAttribute("Knocked") ~= true end, 1)
	local tSlip = os.clock()
	r.peelGone, r.slipEvent = peels() == 0, count("Slip") == 1 and events[#events].Model == officer
	r.slipUp = waitFor(function() return not root.Anchored end, 5)
	r.slipSecs = os.clock() - tSlip
	r.slipChase = waitFor(chasing, 3)
	-- limite, praça e sair do jogo
	officer:PivotTo(home)
	who.profile.Data.Escape.Banana = 3
	pivot(who, at(40))
	Escape.Use(who, "Banana") Escape.Use(who, "Banana")
	r.peelLimit = select(2, Escape.Use(who, "Banana"))
	r.peelKept = who.profile.Data.Escape.Banana
	pivot(who, Vector3.new(0, home.Y, 0))
	r.peelPlaza = select(2, Escape.Use(who, "Banana"))
	r.peelTwo = peels()
	drop(who)
	r.peelLeftGame = peels()

	-- 5) skate: a velocidade com e sem malote, o golpe, o nocaute e a base
	who = fake("Fuga_C", nil)
	pivot(who, at(60))
	local hum = who.Character.Humanoid
	Economy.RefreshSpeed(who)
	local hip = hum.HipHeight
	r.skBase = hum.WalkSpeed
	-- o estilo da loja de Robux: quem não tem o passe anda no de sempre; quem tem troca até andando
	local style = "Classico"
	local pass = false -- o passe Skate
	Registry.Store = { StyleOf = function() return style end, Has = function(_, key) return pass and key == "Skate" end }
	local function deck(label)
		for _, d in who.Character.Skate:GetDescendants() do if d:IsA("BasePart") and string.match(d.Name, "^" .. label .. "_") then return string.upper(d.Color:ToHex()) end end
		return nil
	end
	r.skOn = Escape.Use(who, "Skate")
	r.skPlain = { deck("Prancha"), who.Character:GetAttribute("SkateStyle") }
	style = "Ouro"
	Escape.Restyle(who, "Ouro")
	r.skGold = { deck("Prancha"), who.Character:GetAttribute("SkateStyle") }
	style = "Classico"
	Escape.Restyle(who, "Classico")
	r.skBackToPlain = deck("Prancha") == r.skPlain[1]
	r.skSpeed, r.skModel, r.skLift = hum.WalkSpeed, who.Character:FindFirstChild("Skate") ~= nil, hum.HipHeight - hip
	Carry.Give(who, { Kind = "shop", Amount = 300, ShopId = "Pastelaria" })
	r.skCarry = hum.WalkSpeed
	Combat.DamagePlayer(who, 1, nil)
	r.skHit, r.skHitModel = hum.WalkSpeed, who.Character:FindFirstChild("Skate") == nil
	r.skFell = noted("SKATE_FELL") and count("SkateFall") == 1
	r.skBack = waitFor(function() return who.Character:FindFirstChild("Skate") ~= nil end, E.Skate.FallTime + 2)
	r.skBackSpeed = hum.WalkSpeed
	Escape.Use(who, "Skate")
	r.skOffSpeed, r.skHip = hum.WalkSpeed, math.abs(hum.HipHeight - hip) < 0.001
	base = true
	r.skHome = select(2, Escape.Use(who, "Skate"))
	base = false
	Escape.Use(who, "Skate")
	base = true
	r.skEnter = waitFor(function() return not Escape.OnSkate(who) end, 2)
	base = false
	Escape.Use(who, "Skate")
	Combat.DamagePlayer(who, 1e9, nil)
	r.skKnock = not Escape.OnSkate(who) and who.Character:FindFirstChild("Skate") == nil
	who.profile.Data.Escape.Skate = false
	who.Character:SetAttribute("Knocked", false)
	r.skNone = select(2, Escape.Use(who, "Skate"))
	pass = true -- quem tem o passe da loja anda sem ter comprado o do Ferro-Velho, e isso não vai para o save
	task.wait(0.4)
	r.skPass = Escape.Use(who, "Skate") == true and Escape.OnSkate(who) and Escape.Owned(who).Skate == true and who.profile.Data.Escape.Skate == false
	drop(who)

	-- 6) esconderijo
	E.Hide.Max = 4
	local function place(name, pos, zone, kind)
		local p = Instance.new("Part")
		p.Name, p.Anchored, p.CanCollide, p.CanQuery, p.Transparency, p.Size = name, true, false, false, 1, Vector3.new(1, 1, 1)
		p.Position = pos
		p:SetAttribute("Zone", zone)
		p:SetAttribute("Kind", kind)
		local prompt = Instance.new("ProximityPrompt")
		prompt.MaxActivationDistance = 8
		prompt.Parent = p
		p.Parent = Workspace
		return p
	end
	officer:PivotTo(home)
	task.wait(0.3)
	local bin = place("HideTest", at(30), 3, "Lixeira")
	Escape.AddPlace(bin, "hide")
	who = fake("Fuga_D", 300)
	local other = fake("Fuga_E", nil)
	PO.Source = function() return { who, other } end
	pivot(other, at(90))
	pivot(who, at(32))
	r.hidePre = waitFor(chasing, 5)
	officer:PivotTo(CFrame.new(at(30 - 5)))
	r.hideSeen = select(2, Escape.Enter(who, bin))
	officer:PivotTo(home)
	pivot(who, at(60))
	r.hideFar = Escape.Enter(who, bin) == false
	pivot(who, at(32))
	task.wait(0.4)
	r.hideOk = Escape.Enter(who, bin)
	local tHide = os.clock()
	r.hideOff = not chasing() and who.attrs.Chased ~= true
	local seen = 0
	for _, d in who.Character:GetDescendants() do
		if (d:IsA("BasePart") or d:IsA("Decal")) and d.Transparency < 1 then seen += 1 end
	end
	r.hideParts = seen
	r.hideAt = (who.Character.HumanoidRootPart.Position - Vector3.new(bin.Position.X, who.Character.HumanoidRootPart.Position.Y, bin.Position.Z)).Magnitude
	r.hideHit = Combat.DamagePlayer(who, 10, nil)
	pivot(other, at(31))
	r.hideBusy = select(2, Escape.Enter(other, bin))
	pivot(other, at(90))
	r.hideItem = select(2, Escape.Use(who, "Smoke"))
	r.hideCarry = Carry.IsCarrying(who)
	local caught = false
	while Escape.IsHidden(who) and os.clock() - tHide < 8 do
		caught = caught or chasing()
		task.wait(0.1)
	end
	r.hideSecs, r.hideCaught = os.clock() - tHide, caught
	r.hideBack = who.Character.Head.Transparency < 1 and who.Character.HumanoidRootPart.Transparency == 1 and not who.Character.HumanoidRootPart.Anchored
	who.Character.HumanoidRootPart.Anchored = true
	r.hideKept = Carry.IsCarrying(who)
	r.hideGrace = (Escape.StateOf(who)) == true
	r.hideWait = select(2, Escape.Enter(who, bin))
	pivot(other, at(31))
	r.hideFree = Escape.Enter(other, bin)
	Escape.OnPlayerRemoving(other)
	r.hideLeft = other.Character.Head.Transparency < 1 and not Escape.IsHidden(other)
	drop(other)
	drop(who)

	-- 7) bueiro: sai pelo outro, com o malote, e o antitrapaça da entrega não conta o pulo
	-- (numa zona só deles: o mapa publicado tem os bueiros de verdade na zona 3)
	local s1, s2 = place("Sewer_a", at(30), 99), place("Sewer_b", at(30 + 70), 99)
	Escape.AddPlace(s1, "sewer")
	Escape.AddPlace(s2, "sewer")
	who = fake("Fuga_F", 300)
	PO.Source = function() return { who } end
	pivot(who, at(31))
	waitFor(chasing, 5)
	local pick = Carry.Get(who).PickPos
	r.sewerOk = Escape.Enter(who, s1)
	r.sewerIn = Escape.IsHidden(who) and count("SewerIn") == 1 and (events[#events - 0].To - s2.Position).Magnitude < 1
	r.sewerMid = Escape.Use(who, "Leave") == false
	r.sewerDone = waitFor(function() return not Escape.IsHidden(who) end, E.Sewer.Travel + 2)
	local out2 = who.Character.HumanoidRootPart.Position
	r.sewerAt = (Vector3.new(out2.X, 0, out2.Z) - Vector3.new(s2.Position.X, 0, s2.Position.Z)).Magnitude
	who.Character.HumanoidRootPart.Anchored = true
	task.wait(0.6)
	r.sewerCarry = Carry.IsCarrying(who)
	local now = Carry.Get(who)
	r.sewerShift = if now then (now.PickPos - pick).Magnitude else -1
	r.sewerVanish = (Escape.StateOf(who)) == true
	r.sewerWait = select(2, Escape.Enter(who, s2))
	r.sewerLogs = 0
	for _, l in logs do if l.ev == Config.Analytics.Hide then r.sewerLogs += 1 end end

	-- 8) escapou: fumaça com alguém atrás e EscapedAfter s sem perseguição
	pivot(who, at(24))
	task.wait(E.Hide.Grace + 0.3)
	pivot(who, at(10))
	r.escPre = waitFor(function() return who.attrs.Chased == true end, 5)
	who.profile.Data.Escape.Smoke = 1
	Escape.Use(who, "Smoke")
	pivot(who, Vector3.new(0, home.Y, 0))
	local before = count("Escaped")
	r.escaped = waitFor(function() return count("Escaped") > before end, E.EscapedAfter + 4)
	r.escapedLog = false
	for _, l in logs do if l.ev == Config.Analytics.Escaped then r.escapedLog = true end end
	-- 9) começar um roubo acaba com o sumiço
	who.profile.Data.Escape.Smoke = 1
	Escape.Use(who, "Smoke")
	local v1 = Escape.StateOf(who)
	Escape.Reveal(who)
	r.reveal = v1 == true and Escape.StateOf(who) == false
	drop(who)

	-- 10) segurança: escorrega e levanta
	local guard
	waitFor(function()
		for _, b in Guards.Bodies() do if not b.Harmless and not b.Down then guard = b end end
		return guard ~= nil
	end, 15)
	r.guardSlip = guard ~= nil and Guards.Slip(guard.Model, 1) and guard.Root.Anchored and not Guards.Slip(guard.Model, 1)
	r.guardUp = guard ~= nil and waitFor(function() return not guard.Root.Anchored end, 3)

	-- 11) os do mapa publicado, um por um: entra em cada um; o bueiro leva a outro da mesma zona, no nível da rua
	local map = Workspace:FindFirstChild("Map")
	r.mapHide, r.mapSewer, r.mapBad = 0, 0, {}
	PO.Source = function() return {} end
	for name in { Hideouts = true, Sewers = true } do
		local list = map and map:FindFirstChild(name)
		for _, part in if list then list:GetChildren() else {} do
			local p = fake("Fuga_M", nil)
			pivot(p, part.Position + Vector3.new(2, 3, 0))
			local before = #events
			local ok, why = Escape.Enter(p, part)
			local good = ok == true
			if good and name == "Sewers" then
				local to = events[#events].To
				local out = nil
				for _, other in list:GetChildren() do
					if #events > before and (other.Position - to).Magnitude < 1 then out = other end
				end
				good = out ~= nil and out ~= part and out:GetAttribute("Zone") == part:GetAttribute("Zone")
			end
			if good then
				if name == "Sewers" then r.mapSewer += 1 else r.mapHide += 1 end
			else
				table.insert(r.mapBad, part.Name .. " " .. tostring(why))
			end
			drop(p)
		end
		r["map" .. name] = if list then #list:GetChildren() else 0
	end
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


ROWS = [  # (texto, {campo: valor esperado, ou uma função que diz se o valor serve})
    ("[decisão] fumaça: perseguido antes, o policial larga na hora e, a 6 studs dele, não escolhe de novo enquanto some",
     dict(smokePre=True, smokeChased=True, smokeOk=True, smokeOff=True, smokeAgain=False, smokeKept=True)),
    ("a fumaça gasta 1, avisa a tela (EscapeAnim Smoke) e solta o roubo que ele segurava",
     dict(smokeLeft=2, smokeEvent=True, smokeCancel=True)),
    ("[decisão] rastro frio: a 28 studs não é escolhido, a 19 é", dict(coldFar=True, coldNear=True)),
    ("sem fumaça recusa ESCAPE_NONE, tonto recusa ESCAPE_KNOCKED, pedido estranho é ignorado e o pedido rápido demais é recusado",
     dict(none="ESCAPE_NONE", knockedUse="ESCAPE_KNOCKED", unknown=True, tooFast=True)),
    ("casca: fica 1 no chão, longe dela nada acontece e o policial que passa por cima (entre dois passos) escorrega",
     dict(peelPre=True, peelOk=True, peelCount=1, peelLeft=2, peelIdle=True, slipped=True, peelGone=True, slipEvent=True)),
    ("[decisão] o policial levanta em 2 s e volta a perseguir", dict(slipUp=True, slipSecs=lambda v: 1.5 <= v <= 3.2, slipChase=True)),
    ("a terceira casca no chão recusa BANANA_LIMIT sem gastar, na praça BANANA_NOT_HERE, e as cascas somem quando o dono sai",
     dict(peelLimit="BANANA_LIMIT", peelKept=1, peelPlaza="BANANA_NOT_HERE", peelTwo=2, peelLeftGame=0)),
    ("skate: 24 vira 33, com o malote 24,75, e ao guardar volta a 18 com a altura de antes",
     dict(skBase=24, skOn=True, skSpeed=33, skModel=True, skLift=lambda v: 0 < v < 3, skCarry=24.75, skOffSpeed=18, skHip=True)),
    ("o skate tem as cores do estilo de cada um, e troca com ele andando",
     dict(skPlain=["FF6A5A", "Classico"], skGold=["C98A12", "Ouro"], skBackToPlain=True)),
    ("um golpe derruba do skate (18 com o malote) e em 3 s ele volta (24,75)",
     dict(skHit=18, skHitModel=True, skFell=True, skBack=True, skBackSpeed=24.75)),
    ("skate não liga na base, desliga ao entrar nela e no nocaute, sem comprar recusa SKATE_NONE e com o passe da loja liga",
     dict(skHome="SKATE_NOT_HERE", skEnter=True, skKnock=True, skNone="SKATE_NONE", skPass=True)),
    ("esconderijo: com o policial a 5 studs recusa HIDE_SEEN, de longe (60 studs) nada acontece",
     dict(hidePre=True, hideSeen="HIDE_SEEN", hideFar=True)),
    ("[decisão] escondido: o policial larga, nenhuma peça do corpo aparece, ninguém o acerta e ele não é achado até sair",
     dict(hideOk=True, hideOff=True, hideParts=0, hideAt=lambda v: v < 0.1, hideHit=False, hideCaught=False, hideCarry=True)),
    ("outro jogador recebe HIDE_BUSY e lá dentro não se usa item (ESCAPE_HIDDEN)", dict(hideBusy="HIDE_BUSY", hideItem="ESCAPE_HIDDEN")),
    ("sai sozinho no tempo (4 s neste check), solto, com o corpo e o malote de volta e a folga sem ser visto",
     dict(hideSecs=lambda v: 3.8 <= v <= 5, hideBack=True, hideKept=True, hideGrace=True)),
    ("o mesmo esconderijo pede espera (HIDE_WAIT) para ele, está livre para outro, e quem sai do jogo escondido o libera",
     dict(hideWait="HIDE_WAIT", hideFree=True, hideLeft=True)),
    ("bueiro: some, ninguém desce no meio, sai pelo outro bueiro da zona e segue sumido por um instante",
     dict(sewerOk=True, sewerIn=True, sewerMid=True, sewerDone=True, sewerAt=lambda v: v < 1, sewerVanish=True)),
    ("o malote não cai com o pulo do bueiro, a distância da entrega não conta os 70 studs e o bueiro pede espera",
     dict(sewerCarry=True, sewerShift=lambda v: 60 < v < 80, sewerWait="HIDE_WAIT", sewerLogs=3)),
    ("no mapa publicado, dá para entrar nos 29 esconderijos (com os da zona do Banco) e cada um dos 10 bueiros leva a outro da mesma zona",
     dict(mapHide=29, mapSewer=10, mapBad=lambda v: v in ([], {}))),
    ("[decisão] 15 s sem ninguém atrás depois da fumaça contam como fuga (EscapeAnim Escaped e o registro)",
     dict(escPre=True, escaped=True, escapedLog=True)),
    ("começar um roubo ou bater acaba com o sumiço (Reveal)", dict(reveal=True)),
    ("o segurança também escorrega, uma queda por vez, e levanta", dict(guardSlip=True, guardUp=True)),
]
OURS = ("[Escape]", "[Police]", "[Guards]", "[Chase]", "[Combat]", "[Carry]", "[Loot]", "[Economy]")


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
    if not r.get("hasOfficer") or r.get("err"):
        row(False, f"a cena do check não terminou (policial da zona 3 {r.get('hasOfficer')}, erro {r.get('err')})")
    for text, wants in ROWS:
        wrong = {k: r.get(k) for k, want in wants.items()
                 if not (want(r[k]) if callable(want) and r.get(k) is not None else r.get(k) == want)}
        row(not wrong, text + (f" (errado: {wrong})" if wrong else ""))
    errors = [x for x in result["logs"] if x["kind"] == "MessageError" or any(t in x["text"] for t in OURS)]
    row(not errors, f"o Output fica sem erro nem aviso do jogo ({len(result['logs'])} linhas, {len(errors)} do jogo) "
        + "; ".join(f"{x['kind']}: {x['text'][:160]}" for x in errors[:4]))
    return lines, bad


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    size = len(script.encode("utf-8"))
    print(f"info  script da conferência da fuga: {size} bytes de {game_check.SIZE_LIMIT}")
    if size > game_check.SIZE_LIMIT:
        print("FALHOU acima do limite do Open Cloud")
        return 1
    result = game_check.run_one("da fuga", script, "280s")
    if result is None:
        return 1
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"\n{sum(1 for x in lines if x.startswith('ok'))} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
