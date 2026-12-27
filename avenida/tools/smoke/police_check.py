#!/usr/bin/env python3
"""
Confere a polícia (parte C) num servidor do Roblox de verdade (Open Cloud, Luau Execution), Task 6.

    python3 avenida/tools/smoke/police_check.py            # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/police_check.py --script   # só imprime o script Luau que seria enviado

Monta UM script, no molde do guards_check: os ModuleScripts de verdade de avenida/src (o Shared inteiro e só os módulos do
Game que a polícia precisa, achados pelo game_requires do game_check) no lugar dos do lugar publicado, e liga só os
sistemas da polícia na ordem do Main (Analytics, Economy, Carry, ShopStock, Loot, Shops, ShopDoors, Combat, Chase, Police).
O lugar publicado (v11) ainda não tem os policiais: o Police.Init os cria agora, nas pistas de Map.Walkways, como no jogo.

Os jogadores são falsos (tabela com UserId, Character R15 ancorado, atributos e CharacterRemoving), entregues à IA pela
Police.Source (o mesmo ponto de entrada do game_check). O Remotes vira um gravador depois do Init (ninguém para receber).
A FÍSICA NÃO RODA na Luau Execution: ninguém anda de verdade. Então as conferências de "perseguir" e "desistir" são
DECISÕES do laço da IA (atributo Chasing, o Chased do Chase, o Humanoid.WalkToPoint), e o policial só chega ao carregador
porque o check põe o carregador (PivotTo) ao lado dele. O que corre de verdade, pelo código do jogo: o golpe do policial
(Combat.DamagePlayer com "police"), o nocaute, o Carry.Drop que recupera o malote, o aviso e o log, o tempo de queda do
policial, e ele levantando e apontando de volta para o posto (o atributo Back).
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import luau_exec  # noqa: E402

# os sistemas que a polícia usa, na ordem em que o Main os liga (lida do próprio Main)
WANTED = ("Analytics", "Economy", "Carry", "ShopStock", "Loot", "Shops", "ShopDoors", "Combat", "Chase", "Police")
ALWAYS = ("Registry", "Remotes", "Data", "RateLimit")  # o que o Main carrega antes dos sistemas


def game_sources():
    """[(nome, texto)] dos módulos do Game: WANTED + ALWAYS e tudo que eles requerem (game_requires)."""
    texts = dict(game_check.modules(game_check.GAME))
    seen, pending = set(), list(WANTED) + list(ALWAYS)
    while pending:
        name = pending.pop()
        if name in seen:
            continue
        if name not in texts:
            raise SystemExit(f"Game/{name}.luau não existe (atualize o police_check.py)")
        seen.add(name)
        pending.extend(game_check.game_requires(texts[name]))
    return [(n, t) for n, t in sorted(texts.items()) if n in seen]


def systems():
    order = [s for s in game_check.systems() if s in WANTED]
    if set(order) != set(WANTED):
        raise SystemExit("o Main.server.luau não liga mais todos os sistemas da polícia (atualize o police_check.py)")
    return order


def build_script():
    names = ", ".join(json.dumps(s) for s in systems())
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(game_sources()),
        f"local SYSTEMS = {{ {names} }}",
        BODY,
    ])


BODY = r"""
local HttpService = game:GetService("HttpService")
local LogService = game:GetService("LogService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")
local Workspace = game:GetService("Workspace")

local out = { inits = {}, logs = {}, r = {} }
local r = out.r
local logConn = LogService.MessageOut:Connect(function(message, kind)
	if kind == Enum.MessageType.MessageError or kind == Enum.MessageType.MessageWarning then
		table.insert(out.logs, { kind = kind.Name, text = string.sub(message, 1, 400) })
	end
end)

-- servidor reaproveitado: limpa o que o jogo cria
for _, inst in { ReplicatedStorage:FindFirstChild("Remotes"), Workspace:FindFirstChild("Police"), Workspace:FindFirstChild("Drops") } do
	inst:Destroy()
end
for _, old in { ReplicatedStorage:FindFirstChild("Shared"), ServerScriptService:FindFirstChild("Game") } do
	old:Destroy()
end
local function makeFolder(parent, name, list)
	local folder = Instance.new("Folder")
	folder.Name = name
	for _, item in list do
		local m = Instance.new("ModuleScript")
		m.Name = item[1]
		m.Source = item[2]
		m.Parent = folder
	end
	folder.Parent = parent
	return folder
end
local Shared = makeFolder(ReplicatedStorage, "Shared", SHARED_SOURCES)
local GameFolder = makeFolder(ServerScriptService, "Game", GAME_SOURCES)

local Config = require(Shared.Config)
local PR = require(Shared.PoliceRules)
local P = Config.Police
out.downTime = P.DownTime
out.giveUp = P.GiveUpAfter
local Registry
local okBase, errBase = pcall(function()
	require(Shared.Locale)
	require(Shared.Formulas)
	Registry = require(GameFolder.Registry)
	Registry.Remotes = require(GameFolder.Remotes)
	Registry.Data = require(GameFolder.Data)
	Registry.RateLimit = require(GameFolder.RateLimit)
end)
out.base = { ok = okBase, err = if okBase then false else tostring(errBase) }
if not okBase then
	logConn:Disconnect()
	return HttpService:JSONEncode(out)
end
for _, name in SYSTEMS do
	local ok, err = pcall(function()
		Registry[name] = require(GameFolder[name])
		Registry[name].Init()
	end)
	table.insert(out.inits, { name = name, ok = ok, err = if ok then false else tostring(err) })
end
local PO, Carry, Combat = Registry.Police, Registry.Carry, Registry.Combat

local function waitFor(fn, secs)
	local t = os.clock()
	while not fn() and os.clock() - t < secs do task.wait(0.1) end
	return fn()
end

-- 1) os policiais nascem em threads (o corpo R15 é pedido ao Roblox)
local folder = Workspace:FindFirstChild("Police")
local function list()
	local res = {}
	for _, m in if folder then folder:GetChildren() else {} do
		if m:IsA("Model") and m:GetAttribute("IsPolice") == true then table.insert(res, m) end
	end
	return res
end
local want = 0
for _, n in P.PerZone do want += n end
r.want = math.min(want, P.Max)
waitFor(function() return #list() >= r.want end, 20)
local zones, unsafe, bad, spawnAt = {}, 0, 0, {}
for _, m in list() do
	local k = tostring(m:GetAttribute("Zone"))
	zones[k] = (zones[k] or 0) + 1
	local root = m:FindFirstChild("HumanoidRootPart")
	if root then
		spawnAt[m] = root.Position
		if PR.Safe(root.Position.X, root.Position.Z) then unsafe += 1 end
	end
	if m:GetAttribute("IsGuard") ~= true or m:GetAttribute("Kind") ~= "Policial" then bad += 1 end
end
r.total, r.zones, r.unsafe, r.bad = #list(), zones, unsafe, bad
r.perZone = {}
for zone, n in P.PerZone do r.perZone[tostring(zone)] = n end

-- nada de Remotes de verdade a partir daqui: um gravador (avisos e logs do Carry)
local noop = { Connect = function() return { Disconnect = function() end } end }
local rec = { FireClient = function() end, FireAllClients = function() end }
local notes, logs, vault = {}, {}, 0
Registry.Remotes = { Event = rec, Effect = rec, Alarm = rec, Notify = rec, State = rec,
	NotifyPlayer = function(_, key) table.insert(notes, key) end, NotifyAll = function() end }
Registry.Analytics = { Log = function(_, ev, v) table.insert(logs, { ev = ev, v = v }) end }
Registry.Economy = { AddVault = function(_, n) vault += n return n end, AddWallet = function() end, Push = function() end }

local function fake(name, id, tutorial, carrying)
	local ok, rig = pcall(function()
		return Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	end)
	if not ok then error("sem corpo R15: " .. tostring(rig)) end
	rig.Name, rig.Parent = name, Workspace
	rig.HumanoidRootPart.Anchored = true
	rig:SetAttribute("Stamina", 10) -- um golpe do policial derruba
	local a = { Tutorial = tutorial }
	local p = { Name = name, UserId = id, Parent = Players, Character = rig, CharacterRemoving = noop, attrs = a,
		GetAttribute = function(_, k) return a[k] end, SetAttribute = function(_, k, v) a[k] = v end }
	if carrying then
		r.wantGave = (r.wantGave or 0) + 1
		r.gave = (r.gave or 0) + (if (Carry.Give(p, { Kind = "shop", Amount = carrying, ShopId = "Pastelaria" })) then 1 else 0)
	end
	return p
end
local function pivot(p, pos) p.Character:PivotTo(CFrame.new(pos)) end
local function drops() local d = Workspace:FindFirstChild("Drops") return if d then #d:GetChildren() else 0 end

local officer
for _, m in list() do
	if m:GetAttribute("Zone") == 3 and not officer then officer = m end
end
r.hasOfficer = officer ~= nil
if officer and PO then
	local root = officer.HumanoidRootPart
	local home = root.CFrame
	local errs0 = #out.logs
	local ok, err = pcall(function()
		local spot, spot2
		for _, d in { Vector3.new(30, 0, 0), Vector3.new(-30, 0, 0), Vector3.new(0, 0, 30), Vector3.new(0, 0, -30) } do
			local c = root.Position + d
			if PR.ZoneAt(c.X, c.Z) == 3 and not PR.Safe(c.X, c.Z) then
				if not spot then spot = c elseif not spot2 then spot2 = c end
			end
		end
		r.spot = spot ~= nil
		local near = root.Position + home.LookVector * 3
		local function chasing() return officer:GetAttribute("Chasing") == true or officer:GetAttribute("Gloat") == true end -- (quem já está ao alcance cai no primeiro golpe, e o corpo novo comemora)

		-- 2) carregador a 30 studs: perseguido (decisão da IA)
		local who = fake("PoliceCheck_Carregador", -24242501, 6, 300)
		PO.Source = function() return { who } end
		pivot(who, spot)
		r.chasing = waitFor(chasing, 5)
		task.wait(0.4)
		r.chased = who.attrs.Chased == true
		r.carrying = Carry.IsCarrying(who)
		-- o policial não só "escolhe": a decisão de andar aponta para o carregador, na velocidade de perseguição da zona
		r.walkTo = (officer.Humanoid.WalkToPoint - spot).Magnitude
		r.walkSpeed, r.wantSpeed = officer.Humanoid.WalkSpeed, PR.Speed(3)

		-- 3) ele chega ao lado: bate e nocauteia (Combat.DamagePlayer(..., "police"))
		local floor0 = drops()
		notes, logs = {}, {}
		pivot(who, near)
		r.knocked = waitFor(function() return who.Character:GetAttribute("Knocked") == true end, 8)
		r.stamina = who.Character:GetAttribute("Stamina")
		-- 4) o malote voltou: nada carregado, nada no chão, o aviso e o log
		task.wait(0.3)
		r.after = { carrying = Carry.IsCarrying(who), attr = who.Character:GetAttribute("Carrying"), floor = drops() - floor0,
			note = notes[#notes], log = logs[1] }
		-- nocauteado, ele não é mais perseguido
		r.released = waitFor(function() return not chasing() and who.attrs.Chased ~= true end, 3)
		PO.Source = nil
		who.Character:Destroy()
		who.Parent = nil
		PO.OnPlayerRemoving(who)
		officer:PivotTo(home)
		task.wait(0.5)

		-- 5) praça: o policial persegue, e quando o carregador entra na praça ele desiste e não entra
		local plaza = fake("PoliceCheck_Praca", -24242502, 6, 300)
		PO.Source = function() return { plaza } end
		pivot(plaza, spot)
		r.plazaPre = waitFor(chasing, 5)
		officer:PivotTo(home + Vector3.new(0, 0, if home.Z > 0 then -8 else 8)) -- fora da pista
		pivot(plaza, Vector3.new(0, spot.Y, 0))
		task.wait(3)
		r.plazaGaveUp = not chasing()
		r.plazaChased = plaza.attrs.Chased ~= true
		-- sem jogador perto (a praça é da zona 1) a zona 3 dorme: o ramo do sono manda o policial de volta ao posto (moveToward(post))
		r.backPost = (officer.Humanoid.WalkToPoint - spawnAt[officer]).Magnitude
		officer:PivotTo(home)

		-- 6) tutorial: com malote, a 3 studs, não é seguido; o mesmo jogador, com o tutorial feito, é (controle)
		pivot(plaza, near)
		plaza.attrs.Tutorial = 1
		task.wait(P.WakeCheck + 1.5)
		r.tutorialIgnored = not chasing() and plaza.attrs.Chased ~= true
		plaza.attrs.Tutorial = 6
		r.tutorialControl = waitFor(chasing, 5)

		-- 7) o alvo some no meio da perseguição: volta para a patrulha, sem erro (um carregador novo, de fôlego grande: o
		-- policial do controle acima já nocauteou o anterior)
		plaza.Character:Destroy()
		plaza.Parent = nil
		PO.OnPlayerRemoving(plaza)
		local gone = fake("PoliceCheck_Some", -24242503, 6, 300)
		gone.Character:SetAttribute("Stamina", 1e6)
		officer:PivotTo(home)
		PO.Source = function() return { gone } end
		pivot(gone, near)
		r.preVanish = waitFor(chasing, 5)
		gone.Parent = nil
		r.vanished = waitFor(function() return not chasing() end, 3) and gone.attrs.Chased ~= true
		gone.Parent = Players
		if not Carry.IsCarrying(gone) then -- o Carry larga o malote de quem sai do jogo: volta com um novo
			Carry.Give(gone, { Kind = "shop", Amount = 300, ShopId = "Pastelaria" })
		end
		r.rechased = waitFor(chasing, 5)
		-- ele sai de verdade: fora do Source e sem Parent, e só então o OnPlayerRemoving; vale agora e depois de vários passos da IA
		PO.Source = function() return {} end
		gone.Parent = nil
		PO.OnPlayerRemoving(gone)
		local nowOff = not chasing() and gone.attrs.Chased ~= true
		task.wait(1.2)
		r.removed = nowOff and not chasing() and gone.attrs.Chased ~= true
		PO.Source = nil
		gone.Character:Destroy()
		gone.Parent = nil

		-- 7b) o golpe na espera: entre um golpe e outro ele não fica parado, segue o alvo na velocidade de perseguição
		officer:PivotTo(home)
		task.wait(0.3)
		local keep = fake("PoliceCheck_Fuga", -24242504, 6, 300)
		keep.Character:SetAttribute("Stamina", 1e6)
		PO.Source = function() return { keep } end
		local keepAt = root.Position + home.LookVector * 4 -- dentro do alcance (4,5) e fora dos 2 studs em que o moveToward para
		pivot(keep, keepAt)
		r.cdSwung = waitFor(function() return keep.Character:GetAttribute("Stamina") < 1e6 end, 5)
		local after1 = keep.Character:GetAttribute("Stamina")
		task.wait(0.6) -- 3 passos da IA, bem dentro dos 1,2 s de espera
		r.cdStill = keep.Character:GetAttribute("Stamina") == after1 -- ainda não bateu de novo: está na espera
		r.cdToTarget = (officer.Humanoid.WalkToPoint - keepAt).Magnitude
		r.cdToSelf = (officer.Humanoid.WalkToPoint - root.Position).Magnitude
		r.cdSpeed = officer.Humanoid.WalkSpeed
		PO.Source = nil
		keep.Character:Destroy()
		keep.Parent = nil
		PO.OnPlayerRemoving(keep)

		-- 7c) golpe de quem ele não pode perseguir (na praça) não renova a paciência: desiste no tempo de sempre (GiveUpAfter)
		officer:PivotTo(home)
		task.wait(0.3)
		local victim = fake("PoliceCheck_Alvo", -24242505, 6, 300)
		local hitter = fake("PoliceCheck_Agressor", -24242506, 6, nil)
		PO.Source = function() return { victim, hitter } end
		pivot(victim, spot)
		pivot(hitter, Vector3.new(0, spot.Y, 0))
		r.hitPre = waitFor(chasing, 5)
		local tHit = os.clock()
		while chasing() and os.clock() - tHit < P.GiveUpAfter + 4 do
			PO.OnHit(officer, hitter)
			task.wait(2)
		end
		r.hitGaveUp = not chasing()
		r.hitSecs = os.clock() - tHit
		PO.Source = nil
		for _, f in { victim, hitter } do
			f.Character:Destroy()
			f.Parent = nil
			PO.OnPlayerRemoving(f)
		end

		-- 7d) controle: golpe de quem ele pode perseguir (na zona, sem malote) troca o alvo para o agressor
		officer:PivotTo(home)
		task.wait(0.3)
		local first = fake("PoliceCheck_Primeiro", -24242507, 6, 300)
		local swing = fake("PoliceCheck_Bate", -24242508, 6, nil)
		PO.Source = function() return { first, swing } end
		pivot(first, spot)
		pivot(swing, spot2 or spot)
		r.swapPre = waitFor(chasing, 5)
		PO.OnHit(officer, swing)
		-- o destino muda na hora; logo depois pode vir o primeiro passo do caminho calculado (a 8 studs dele: aqui o corpo não anda, e a IA o
		-- acha travado). Por isso vale o mais perto do agressor nesse tempo, e não a leitura do fim
		local tHitBy = os.clock()
		r.swapTo = 1e9
		while os.clock() - tHitBy < 0.6 do
			task.wait()
			r.swapTo = math.min(r.swapTo, (officer.Humanoid.WalkToPoint - (spot2 or spot)).Magnitude)
		end
		r.swapFirst = (officer.Humanoid.WalkToPoint - spot).Magnitude
		PO.Source = nil
		for _, f in { first, swing } do
			f.Character:Destroy()
			f.Parent = nil
			PO.OnPlayerRemoving(f)
		end

		-- 7e) volta para a PRÓPRIA pista: depois de perseguir do outro lado da rua, o ponto de volta é da pista de casa
		local mirror = Vector3.new(root.Position.X, root.Position.Y, -home.Z)
		r.mirrorZone = PR.ZoneAt(mirror.X, mirror.Z)
		r.homeZ = home.Z
		officer:PivotTo(CFrame.new(mirror))
		task.wait(0.3)
		local runner = fake("PoliceCheck_Corre", -24242509, 6, 300)
		local idle = fake("PoliceCheck_Parado", -24242510, 6, nil) -- mantém a zona acordada
		pivot(idle, spot)
		PO.Source = function() return { runner, idle } end
		pivot(runner, mirror + Vector3.new(3, 0, 0))
		r.laneChase = waitFor(chasing, 5)
		waitFor(function() return officer:GetAttribute("Gloat") ~= true end, 3)
		PO.Source = function() return { idle } end
		task.wait(0.8)
		r.laneZ = officer.Humanoid.WalkToPoint.Z
		PO.Source = nil
		for _, f in { runner, idle } do
			f.Character:Destroy()
			f.Parent = nil
			PO.OnPlayerRemoving(f)
		end
		officer:PivotTo(home)
		task.wait(0.3)

		-- 7f) o Chased não fica velho: um passo da IA que dá erro antes do report não deixa o último conjunto da polícia
		local stale = fake("PoliceCheck_Preso", -24242511, 6, 300)
		pivot(stale, spot)
		PO.Source = function() return { stale } end
		r.staleChased = waitFor(function() return stale.attrs.Chased == true end, 5)
		PO.Source = function() error("police_check: erro de propósito") end
		task.wait(0.8)
		r.staleCleared = stale.attrs.Chased ~= true
		PO.Source = nil
		stale.Character:Destroy()
		stale.Parent = nil
		PO.OnPlayerRemoving(stale)

		-- 7g) policial perdido volta: caiu do mundo, foi parar longe da zona (arremessado) ou o modelo sumiu
		PO.Source = nil
		officer:PivotTo(home + Vector3.new(0, -300, 0))
		r.fellBack = waitFor(function() return (root.Position - spawnAt[officer]).Magnitude < 3 end, 3)
		officer:PivotTo(CFrame.new(0, home.Y, 0)) -- a praça: nunca é lugar de policial
		r.flungBack = waitFor(function() return (root.Position - spawnAt[officer]).Magnitude < 3 end, 3)
		r.lostFree = not root.Anchored
		local other
		for _, m in list() do
			if m:GetAttribute("Zone") == 3 and m ~= officer then other = m end
		end
		if other then
			local otherName = other.Name
			other:Destroy()
			r.rebuilt = waitFor(function()
				local m = folder:FindFirstChild(otherName)
				return m ~= nil and m ~= other and #list() >= r.want and m:GetAttribute("Health") == P.Health[m:GetAttribute("Zone")]
			end, 15)
			local m = folder:FindFirstChild(otherName)
			r.rebuiltAtPost = m ~= nil and m:FindFirstChild("HumanoidRootPart") ~= nil and (m.HumanoidRootPart.Position - spawnAt[other]).Magnitude < 4
			r.rebuiltTotal = #list()
		end
		officer:PivotTo(home)
		task.wait(0.3)

		-- 8) o policial nocauteado: senta tonto, levanta (Back) e vai a pé para o posto; vale de novo em DownTime s (aqui, sem física, ele não sai do lugar)
		officer:PivotTo(home + Vector3.new(0, 0, if home.Z > 0 then -10 else 10))
		task.wait(0.3)
		local hit = Combat.DamageGuard(officer, 1000, nil)
		local t1 = os.clock()
		r.officerKnocked = hit and officer:GetAttribute("Knocked") == true and root.Anchored
		r.officerBack = waitFor(function() return officer:GetAttribute("Back") == true end, P.DownTime) and { os.clock() - t1 } or nil
		task.wait(Config.GuardAI.Back.Up + 0.6)
		r.backWalks = { not root.Anchored, officer:GetAttribute("Knocked") == true, (officer.Humanoid.WalkToPoint - spawnAt[officer]).Magnitude, officer.Humanoid.WalkSpeed }
		r.officerWake = waitFor(function() return officer:GetAttribute("Knocked") == false end, P.DownTime + 8)
		r.downSeconds = os.clock() - t1
		r.atPost = (root.Position - spawnAt[officer]).Magnitude
		r.healthBack = officer:GetAttribute("Health") == P.Health[officer:GetAttribute("Zone")]
		r.free = not root.Anchored
	end)
	r.err = if ok then false else tostring(err)
	task.wait(0.5)
end
logConn:Disconnect()
return HttpService:JSONEncode(out)
""".replace("local Config = require(Shared.Config)\n", "local Config = require(Shared.Config)\n" + game_check.ONLY_LOADED, 1)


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
    row(not broken, f"os {len(result['inits'])} sistemas da polícia ligam (Init sem erro) {broken or ''}")
    r = result["r"]
    zones = r.get("zones") or {}
    want = r.get("perZone") or {}
    row(r.get("total") == r.get("want") == sum(want.values()) and zones == want and "1" not in zones,
        f"os {r.get('want')} policiais existem (por zona, {want}) e nenhum na zona 1 (total {r.get('total')}, zonas {zones})")
    row(r.get("unsafe") == 0 and r.get("bad") == 0 and r.get("total", 0) > 0,
        f"nenhum nasce na praça ou numa base, e todos são IsGuard/IsPolice Kind Policial (em lugar seguro {r.get('unsafe')}, "
        f"fora do molde {r.get('bad')})")
    if not (r.get("hasOfficer") and r.get("spot")) or r.get("err"):
        row(False, f"a cena do check não montou (policial da zona 3 {r.get('hasOfficer')}, ponto a 30 studs {r.get('spot')}, "
            f"erro {r.get('err')})")
    else:
        row(r.get("gave") == r.get("wantGave") and r.get("gave", 0) >= 3 and r.get("carrying") is True,
            f"os carregadores falsos pegam o malote de verdade (Carry.Give {r.get('gave')}/{r.get('wantGave')}, carregando {r.get('carrying')})")
        row(r.get("chasing") is True and r.get("chased") is True and r.get("walkTo", 99) < 3
            and r.get("walkSpeed") == r.get("wantSpeed") == 27,
            f"[decisão] um carregador falso a 30 studs é perseguido: Chasing {r.get('chasing')}, Chased dele {r.get('chased')}, "
            f"WalkToPoint a {round(r.get('walkTo', 99), 1)} studs dele, WalkSpeed {r.get('walkSpeed')} (zona 3: {r.get('wantSpeed')})")
        row(r.get("knocked") is True and r.get("stamina") == 0,
            f"o policial bate e nocauteia o carregador ao lado dele (Knocked {r.get('knocked')}, fôlego {r.get('stamina')})")
        a = r.get("after") or {}
        row(a.get("carrying") is False and not a.get("attr") and a.get("floor") == 0 and a.get("note") == "POLICE_RECOVERED"
            and (a.get("log") or {}).get("ev") == "policia_recuperou" and (a.get("log") or {}).get("v") == 300,
            f"o malote é recuperado: nada carregado, nada no chão, o aviso POLICE_RECOVERED e o log policia_recuperou de 300 "
            f"(carregando {a.get('carrying')}, atributo {a.get('attr')}, no chão {a.get('floor')}, aviso {a.get('note')}, "
            f"log {a.get('log')})")
        row(r.get("released") is True, f"[decisão] nocauteado, o carregador deixa de ser perseguido (Chasing e Chased desligam: {r.get('released')})")
        row(r.get("plazaPre") is True and r.get("plazaGaveUp") is True and r.get("plazaChased") is True
            and r.get("backPost", 99) < 2.5,
            f"[decisão] carregador na praça não é seguido: antes o policial persegue ({r.get('plazaPre')}), na praça ele desiste "
            f"({r.get('plazaGaveUp')}), o Chased some ({r.get('plazaChased')}) e, com a zona dormindo, ele aponta de volta para o posto "
            f"(WalkToPoint a {round(r.get('backPost', 99), 1)} studs do posto: ramo do sono, moveToward(post)). "
            "Não exercitado: entrar na praça andando (sem física)")
        row(r.get("tutorialIgnored") is True and r.get("tutorialControl") is True,
            f"[decisão] jogador do tutorial com malote ao lado do policial não é seguido ({r.get('tutorialIgnored')}), e o mesmo "
            f"jogador com o tutorial feito é, no mesmo lugar (controle {r.get('tutorialControl')})")
        row(r.get("preVanish") is True and r.get("vanished") is True and r.get("rechased") is True and r.get("removed") is True,
            f"[decisão] o alvo que some (sem aviso e com o OnPlayerRemoving) solta Chasing e Chased (perseguia antes {r.get('preVanish')}, sem aviso {r.get('vanished')}, "
            f"voltou a perseguir {r.get('rechased')}, saiu {r.get('removed')})")
        row(r.get("cdSwung") is True and r.get("cdStill") is True and r.get("cdToTarget", 99) < 2 and r.get("cdToSelf", 0) > 2
            and r.get("cdSpeed") == r.get("wantSpeed"),
            f"[decisão] depois de um golpe, na espera do próximo, o policial segue o alvo e não fica parado: bateu {r.get('cdSwung')}, "
            f"ainda na espera {r.get('cdStill')}, WalkToPoint a {round(r.get('cdToTarget', 99), 1)} studs do alvo e a "
            f"{round(r.get('cdToSelf', 0), 1)} dele mesmo, WalkSpeed {r.get('cdSpeed')} (perseguição da zona: {r.get('wantSpeed')})")
        row(r.get("hitPre") is True and r.get("hitGaveUp") is True and r.get("hitSecs", 99) <= result["giveUp"] + 3,
            f"[decisão] golpes de quem ele não pode perseguir (na praça) não renovam a paciência: perseguia ({r.get('hitPre')}) e "
            f"desistiu do carregador ({r.get('hitGaveUp')}) em {round(r.get('hitSecs') or 0, 1)} s (GiveUpAfter {result['giveUp']})")
        row(r.get("swapPre") is True and r.get("swapTo", 99) < 3 and r.get("swapFirst", 0) > 10,
            f"[decisão] golpe de quem ele pode perseguir troca o alvo para o agressor (perseguia {r.get('swapPre')}, WalkToPoint a "
            f"{round(r.get('swapTo', 99), 1)} studs do agressor e a {round(r.get('swapFirst', 0), 1)} do carregador de antes)")
        lz = r.get("laneZ")
        row(r.get("mirrorZone") == 3 and r.get("laneChase") is True and lz is not None
            and (lz > 0) == (r.get("homeZ", 0) > 0) and abs(lz - r.get("homeZ", 0)) < 12,
            f"[decisão] depois de perseguir do outro lado da rua, ele volta para a pista de casa e não para a mais perto "
            f"(zona do outro lado {r.get('mirrorZone')}, perseguiu {r.get('laneChase')}, Z de casa {round(r.get('homeZ', 0), 1)}, "
            f"Z do ponto de volta {None if lz is None else round(lz, 1)})")
        row(r.get("staleChased") is True and r.get("staleCleared") is True,
            f"[decisão] um passo da IA que dá erro antes do report não deixa o Chased velho (perseguido antes {r.get('staleChased')}, "
            f"solto depois do erro {r.get('staleCleared')})")
        row(r.get("fellBack") is True and r.get("flungBack") is True and r.get("lostFree") is True
            and r.get("rebuilt") is True and r.get("rebuiltAtPost") is True and r.get("rebuiltTotal") == r.get("want"),
            f"policial perdido volta: caiu do mundo e voltou ao posto ({r.get('fellBack')}), arremessado para a praça e voltou "
            f"({r.get('flungBack')}), solto ({r.get('lostFree')}); modelo apagado é refeito no posto ({r.get('rebuilt')}, no posto "
            f"{r.get('rebuiltAtPost')}, {r.get('rebuiltTotal')} policiais)")
        back, walks = (r.get("officerBack") or [99])[0], r.get("backWalks") or [False, False, 99, 0]
        row(4 < back < result["downTime"] * 0.6 and walks[0] is True and walks[1] is True and walks[2] < 2.5 and 5 < walks[3] < 17,
            f"o policial nocauteado senta tonto, levanta aos {round(back, 1)} s e vai a pé para o posto, ainda fora da briga (solto {walks[0]}, nocauteado {walks[1]}, "
            f"anda para {round(walks[2], 1)} studs do posto a {round(walks[3], 1)} studs/s)")
        row(r.get("officerKnocked") is True and r.get("officerWake") is True and r.get("healthBack") is True and r.get("free") is True
            and abs((r.get("downSeconds") or 0) - result["downTime"]) <= 3 and r.get("atPost", 99) < 11,
            f"e vale de novo em DownTime s ({result['downTime']}), de pé e com a vida cheia, sem pular para o posto "
            f"(caiu {r.get('officerKnocked')}, levou {round(r.get('downSeconds') or 0, 1)} s, a {round(r.get('atPost') or 0, 2)} studs do posto, "
            f"vida {r.get('healthBack')}, solto {r.get('free')})")
    errors = [l for l in result["logs"] if not any(t in l["text"] for t in ("erro de prop", "volta ao posto", "refazendo no posto"))  # o erro de propósito (7f) e os avisos do policial perdido (7g)
              and (l["kind"] == "MessageError" or any(t in l["text"] for t in ("[Police]", "[Chase]", "[Combat]", "[Carry]", "[Loot]")))]
    row(not errors, f"o Output fica sem erro nem aviso do jogo ({len(result['logs'])} linhas de erro/aviso, {len(errors)} do jogo) "
        + "; ".join(f"{l['kind']}: {l['text'][:160]}" for l in errors[:4]))
    return lines, bad


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    size = len(script.encode("utf-8"))
    print(f"info  script da conferência da polícia: {size} bytes de {game_check.SIZE_LIMIT} (limite do Open Cloud: 1048576)")
    if size > game_check.SIZE_LIMIT:
        print(f"FALHOU o script tem {size} bytes, acima de {game_check.SIZE_LIMIT}: o Open Cloud o recusaria (limite 1 MiB)")
        return 1
    result = game_check.run_one("da polícia", script, "240s")
    if result is None:
        return 1
    lines, bad = check(result)
    print("\n".join(lines))
    ok = sum(1 for x in lines if x.startswith("ok"))
    print(f"\n{ok} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
