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
policial e a volta ao posto.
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
	rig:SetAttribute("Stamina", 10) -- um golpe do policial (Damage 12) derruba
	local a = { Tutorial = tutorial }
	local p = { Name = name, UserId = id, Parent = Players, Character = rig, CharacterRemoving = noop, attrs = a,
		GetAttribute = function(_, k) return a[k] end, SetAttribute = function(_, k, v) a[k] = v end }
	if carrying then
		r.gave = (r.gave or 0) + (if (Carry.Give(p, { Kind = "shop", Amount = carrying, ShopId = "Padaria" })) then 1 else 0)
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
		local spot
		for _, d in { Vector3.new(30, 0, 0), Vector3.new(-30, 0, 0), Vector3.new(0, 0, 30), Vector3.new(0, 0, -30) } do
			local c = root.Position + d
			if not spot and PR.ZoneAt(c.X, c.Z) == 3 and not PR.Safe(c.X, c.Z) then spot = c end
		end
		r.spot = spot ~= nil
		local near = root.Position + home.LookVector * 3
		local function chasing() return officer:GetAttribute("Chasing") == true end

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
			Carry.Give(gone, { Kind = "shop", Amount = 300, ShopId = "Padaria" })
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

		-- 8) o policial nocauteado volta em DownTime s no posto
		officer:PivotTo(home + Vector3.new(0, 0, if home.Z > 0 then -10 else 10))
		task.wait(0.3)
		local hit = Combat.DamageGuard(officer, 1000, nil)
		local t1 = os.clock()
		r.officerKnocked = hit and officer:GetAttribute("Knocked") == true and root.Anchored
		r.officerWake = waitFor(function() return officer:GetAttribute("Knocked") == false end, P.DownTime + 8)
		r.downSeconds = os.clock() - t1
		r.atPost = (root.Position - spawnAt[officer]).Magnitude
		r.healthBack = officer:GetAttribute("Health") == P.Health
		r.free = not root.Anchored
	end)
	r.err = if ok then false else tostring(err)
	task.wait(0.5)
end
logConn:Disconnect()
return HttpService:JSONEncode(out)
"""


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
    row(r.get("total") == r.get("want") == 7 and zones == {"2": 1, "3": 2, "4": 2, "5": 2} and "1" not in zones,
        f"os 7 policiais existem (zona 2: 1, 3: 2, 4: 2, 5: 2) e nenhum na zona 1 (total {r.get('total')}, zonas {zones})")
    row(r.get("unsafe") == 0 and r.get("bad") == 0 and r.get("total", 0) > 0,
        f"nenhum nasce na praça ou numa base, e todos são IsGuard/IsPolice Kind Policial (em lugar seguro {r.get('unsafe')}, "
        f"fora do molde {r.get('bad')})")
    if not (r.get("hasOfficer") and r.get("spot")) or r.get("err"):
        row(False, f"a cena do check não montou (policial da zona 3 {r.get('hasOfficer')}, ponto a 30 studs {r.get('spot')}, "
            f"erro {r.get('err')})")
    else:
        row(r.get("gave") == 3 and r.get("carrying") is True,
            f"os carregadores falsos pegam o malote de verdade (Carry.Give {r.get('gave')}/3, carregando {r.get('carrying')})")
        row(r.get("chasing") is True and r.get("chased") is True and r.get("walkTo", 99) < 3
            and r.get("walkSpeed") == r.get("wantSpeed") == 15,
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
        row(r.get("officerKnocked") is True and r.get("officerWake") is True and r.get("healthBack") is True and r.get("free") is True
            and abs((r.get("downSeconds") or 0) - result["downTime"]) <= 3 and r.get("atPost", 99) < 2,
            f"o policial nocauteado volta em DownTime s ({result['downTime']}) no posto, de pé e com a vida cheia "
            f"(caiu {r.get('officerKnocked')}, levou {round(r.get('downSeconds') or 0, 1)} s, a {round(r.get('atPost') or 0, 2)} studs do posto, "
            f"vida {r.get('healthBack')}, solto {r.get('free')})")
    errors = [l for l in result["logs"] if l["kind"] == "MessageError" or any(t in l["text"] for t in ("[Police]", "[Chase]", "[Combat]", "[Carry]", "[Loot]"))]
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
