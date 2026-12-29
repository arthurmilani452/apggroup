#!/usr/bin/env python3
"""
Confere os GUARDAS DA CASA (Config.HomeGuards) num servidor do Roblox de verdade (Open Cloud, Luau Execution): a compra, o cachorro no quintal, o segurança
no salão e o ladrão jogado para a calçada, com os sistemas do jogo (Economy, Plots, Home, Invasion, Carry, Combat, Guards e HomeGuards).

    python3 avenida/tools/smoke/guardas_check.py            # roda e julga
    python3 avenida/tools/smoke/guardas_check.py --script   # só escreve o script

O jogador é uma tabela e o Data é um gravador: nenhum DataStore é tocado. Não exercitado: como fica na tela (HomeDogs, HomeKeeper, HomeToss e GuardPanel
têm os seus testes no Lune), o som, a rede entre a tela e o servidor e um celular de verdade. Aqui não há física: o segurança vai em linha reta para onde a
IA o mandou (Humanoid.WalkToPoint), na velocidade dele.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import casa_check  # noqa: E402
import game_check  # noqa: E402

EXTRA_SYSTEMS = ("Guards", "HomeGuards")
CLEAN = 'Workspace:FindFirstChild("Homes") }'
BUY = "Registry.Remotes.Buy.OnServerInvoke = function("
SIGNAL = 'if name == "Home" then'  # o gravador dos avisos à tela: aqui também os da porta da rua, por dentro (HomeDoor)


def game_sources():
    out = []
    for name, text in casa_check.game_sources():
        if name == "Economy":  # um RemoteFunction não deixa ler a função do servidor: guarda a compra para o check chamar
            if text.count(BUY) != 1:
                raise SystemExit("a compra do Economy mudou (atualize o guardas_check.py)")
            text = text.replace(BUY, "Economy.Purchase = handleBuy\n\t" + BUY)
        out.append((name, text))
    return out


def server_script():
    casa_check.WANTED = tuple(casa_check.WANTED) + tuple(s for s in EXTRA_SYSTEMS if s not in casa_check.WANTED)
    names = ", ".join(json.dumps(s) for s in casa_check.systems())
    if casa_check.HEAD.count(CLEAN) != 1:
        raise SystemExit("a limpeza do casa_check mudou (atualize o guardas_check.py)")
    if casa_check.BODY.count(SIGNAL) != 1:
        raise SystemExit("o gravador de avisos do casa_check mudou (atualize o guardas_check.py)")
    doors = 'if name == "HomeDoor" then _G.Doors = _G.Doors or {} table.insert(_G.Doors, { at = os.clock(), out = extra.out }) end ' + SIGNAL
    head = casa_check.HEAD.replace(CLEAN, CLEAN[:-2] + ', Workspace:FindFirstChild("HomeGuards"), Workspace:FindFirstChild("Guards") }')
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(game_sources()),
        f"local SYSTEMS = {{ {names} }}",
        casa_check.HOOK, game_check.default_data(), head, casa_check.BODY.replace(SIGNAL, doors), SERVER, casa_check.TAIL,
    ])


SERVER = r"""
	machines() scenes()
	local G, Rules, HG = Config.HomeGuards, require(Shared.HomeGuardRules), Registry.HomeGuards
	HG.PlayerList = function() return people end
	-- só neste teste: eles levantam logo, e o malote caído volta logo
	G.Dog.Down, Config.Guards.CasaZe.Down, Config.Carry.DropTime = 4, 8, 6
	local ana, beto, caio = fake("Ana", { House = 2, Wallet = 1e6 }), fake("Beto", { House = 1, Wallet = 1e4 }), fake("Caio", { House = 1, Wallet = 100 })
	local a, _, c = Plots.Assign(ana), Plots.Assign(beto), Plots.Assign(caio)
	for _, p in { ana, beto, caio } do p.profile.CanSave, p.profile.Final = true, false end
	local function save(p) return Rules.Clean(p.profile.Data.Guards) end
	local function dogBody() return Workspace.HomeGuards:FindFirstChild("Cao" .. a) end
	local function state() local d = dogBody() return d and d:GetAttribute("State") end
	local function keeper() for _, m in Workspace.Guards:GetChildren() do if m:GetAttribute("HomeGuard") == a then return m end end return nil end
	local function yardAt(p, x, z, i) pivot(p, baseOf(i or a) * CFrame.new(x, 0.1 + standing(p), z)) end
	local function stamina(p, v) if v then p.Character:SetAttribute("Stamina", v) end return p.Character:GetAttribute("Stamina") end
	local function buy(p, kind)
		local before = p.profile.Data.Wallet
		local ok, why = Economy.Purchase(p, kind)
		return { ok == true, before - p.profile.Data.Wallet, save(p)[kind], why }
	end
	local function beat(model, who, done)
		local blows = 0
		while not done() and blows < 9 do blows += 1 Combat.DamageGuard(model, Config.Weapons.Chinelo.Damage, who) task.wait(0.15) end
		return blows
	end

	-- 1) a compra: em casa, em ordem, com o preço do servidor; de longe ou sem dinheiro nada muda
	r.kennel0 = { builtOf(a).Kennel:GetAttribute("Level"), dogBody() == nil }
	yardAt(caio, 0, 20, c)
	r.poor = buy(caio, "Dog")
	yardAt(ana, 0, 90)
	r.away = buy(ana, "Dog")
	yardAt(ana, 0, 20)
	r.dog1 = buy(ana, "Dog")
	r.keep1 = buy(ana, "Guard")
	task.wait(0.4)
	local rig = dogBody()
	r.kennel1 = { builtOf(a).Kennel:GetAttribute("Level"), rig ~= nil, rig and rig:GetAttribute("IsGuard"), rig and rig:GetAttribute("Level"), rig and rig.PrimaryPart.CanCollide, state() }

	-- 2) nome e carinho: só o dono, de perto, e só nome da lista
	r.named = { (HG.Rename(ana, 2)), (HG.Rename(ana, 999)), (HG.Rename(ana, "x")), (HG.Rename(beto, 1)), save(ana).Name }
	local rx, rz = Rules.Rest()
	yardAt(ana, 0, 44)
	r.petFar = (HG.Pet(ana))
	yardAt(ana, rx - 2.4, rz)
	r.petNear = (HG.Pet(ana))
	task.wait(0.3)
	r.petting = state()
	yardAt(ana, 0, 20)
	task.wait(G.Dog.Pet.Seconds + 0.5)
	r.owner = { state(), ana.attrs.Chased ~= true }
	yardAt(ana, 0, 60)

	-- 3) o ladrão no quintal: rosna, corre, morde; na rua não
	stamina(beto, 100)
	yardAt(beto, 0, 22)
	local t0 = os.clock()
	r.warn = { waitFor(function() return state() == "warn" end, 1.5), os.clock() - t0 }
	r.chase = { waitFor(function() return state() == "chase" end, 2), os.clock() - t0, stamina(beto) }
	r.chased = waitFor(function() return beto.attrs.Chased == true end, 1)
	r.bite = { waitFor(function() return stamina(beto) < 100 end, 3), stamina(beto), state(), beto.Character:GetAttribute("Pace") }
	yardAt(beto, 0, 46)
	stamina(beto, 100)
	task.wait(1.6)
	r.street = { stamina(beto), state() }
	r.backHome = waitFor(function() return state() == "home" or state() == "sleep" end, 9)
	r.calm = waitFor(function() return beto.attrs.Chased ~= true end, 2)

	-- 4) bater nele: o dono não consegue; o ladrão derruba, e ele levanta com a vida cheia
	yardAt(ana, rx - 3, rz)
	r.spared = { Combat.DamageGuard(dogBody(), 10, ana) == true, dogBody():GetAttribute("Health") }
	yardAt(ana, 0, 60)
	r.fell = { beat(dogBody(), beto, function() return state() == "down" end), state(), dogBody():GetAttribute("Knocked") }
	r.up = { waitFor(function() return state() ~= "down" end, G.Dog.Down + 2), dogBody():GetAttribute("Health") }

	-- 5) o segurança só existe com gente lá dentro; com o dono ele nem acorda
	r.alone = keeper() == nil
	r.anaIn = goIn(ana, a, "EnterPrompt")
	r.born = { waitFor(function() return keeper() ~= nil end, 3), keeper() and keeper():GetAttribute("Kind"), keeper() and keeper():GetAttribute("Level") }
	walk(ana, hallOf(a), { 3, -26 })
	stamina(ana, 100)
	task.wait(2)
	r.friend = { stamina(ana), keeper() ~= nil and keeper():GetAttribute("Awake") ~= true, Combat.DamageGuard(keeper(), 10, ana) == true }
	walk(ana, hallOf(a), { 0, -1.3 })
	waitFor(function() return ana.attrs.HomeIn == nil end, 3)
	yardAt(ana, 0, 60)
	r.gone = waitFor(function() return keeper() == nil end, G.Guard.Linger + 4)

	-- 6) o ladrão derruba o cachorro na entrada, entra, derruba o segurança e pega o malote
	G.Dog.Down = 90
	yardAt(beto, 0, 46)
	beat(dogBody(), beto, function() return state() == "down" end)
	ana.profile.Data.Vault, ana.profile.Data.ProtectedUntil = 500, 0
	r.raid = goIn(beto, a, "RaidPrompt")
	waitFor(function() return keeper() ~= nil end, 3)
	r.asleep = keeper() ~= nil and keeper():GetAttribute("Awake") ~= true
	stamina(beto, 100)
	r.near = walk(beto, hallOf(a), { 3, -25 }) or "livre"
	r.keeperFell = { beat(keeper(), beto, function() return keeper():GetAttribute("Knocked") == true end), keeper():GetAttribute("Knocked") }
	r.toVault = walk(beto, hallOf(a), { 0, -35.4 }) or "livre"
	press(beto, vaultPrompt(a, "StealPrompt"))
	r.stole = { Carry.IsCarrying(beto), ana.profile.Data.Vault }

	-- 7) mas demora: ele levanta, acorda, bate e joga para a calçada. O servidor da conferência não tem física: as pernas dele são estas
	local legs = true
	task.spawn(function()
		while legs do
			local dt = task.wait()
			for _, k in Workspace.Guards:GetChildren() do
				local root, humanoid = k:FindFirstChild("HumanoidRootPart"), k:FindFirstChildOfClass("Humanoid")
				local way = if root and humanoid and not root.Anchored and humanoid.WalkToPoint ~= Vector3.zero then (humanoid.WalkToPoint - root.Position) * Vector3.new(1, 0, 1) else Vector3.zero
				if way.Magnitude > 0.3 then
					k:PivotTo(CFrame.lookAlong(k:GetPivot().Position + way.Unit * math.min(way.Magnitude, humanoid.WalkSpeed * dt), way.Unit))
				end
			end
		end
	end)
	r.awake = { waitFor(function() return keeper() and keeper():GetAttribute("Knocked") ~= true and keeper():GetAttribute("Awake") == true end, 14), keeper() and keeper():GetAttribute("Health") }
	stamina(beto, 30)
	r.knocked = waitFor(function() return beto.Character:GetAttribute("Knocked") == true end, 12)
	local t1 = os.clock()
	r.over = { beto.Character:GetAttribute("Tossed") == a, keeper() and keeper():GetAttribute("Gloat") == true, inside(beto, a), bagOnFloor("invasion") ~= nil }
	r.out = { waitFor(function() return beto.attrs.HomeIn == nil end, 3), os.clock() - t1 }
	task.wait(0.3)
	r.landed = { at(beto, baseOf(a)), beto.Character:GetAttribute("Knocked"), beto.Character:GetAttribute("Tossed") == nil, Carry.IsCarrying(beto) }
	local toss = nil
	for _, s in signals do if s.e and s.e.step == "toss" then toss = s.e end end
	r.signal = toss and { toss.plot == a, toss.raid, toss.by == beto.UserId, toss.time }
	r.told = { noted("Ana GUARD_THREW"), save(ana).Out }
	r.back = { waitFor(function() return ana.profile.Data.Vault >= 499 end, Config.Carry.DropTime + 4), ana.profile.Data.Vault }
	r.left = waitFor(function() return keeper() == nil end, G.Guard.Linger + 5)

	-- 8) trocar de segurança com o dono no salão: o de antes vai embora pela porta da rua, e só depois o novo entra por ela e anda até o posto
	r.swapIn = goIn(ana, a, "EnterPrompt")
	waitFor(function() return keeper() ~= nil end, 3)
	walk(ana, hallOf(a), { -5, -20 })
	task.wait(G.Guard.Door.After + 0.3)
	local old, t2, X = keeper(), os.clock(), Config.GuardAI.Extra
	local function where(m) local v = hallOf(a):PointToObjectSpace(m:GetPivot().Position) return { math.round(v.X * 10) / 10, math.round(v.Z * 10) / 10 } end
	local function since() return math.round((os.clock() - t2) * 100) / 100 end
	r.swapFrom = { old and old:GetAttribute("Kind"), old and where(old) }
	_G.Doors = {}
	r.keep2 = buy(ana, "Guard")
	if old then
		r.oldLeaves = { waitFor(function() return old:GetAttribute("Leave") ~= nil end, 8), since(), where(old), old:GetAttribute("HomeGuard") == nil, old:GetAttribute("Leave") }
		r.oldGone = { waitFor(function() return old.Parent == nil end, 5), since() }
	end
	r.newComes = { waitFor(function() return keeper() ~= nil and keeper() ~= old end, 8), since() }
	local new = keeper()
	if new then
		r.newAt = { new:GetAttribute("Kind"), where(new), new:GetAttribute("Arrive") == true }
		r.newWalks = { waitFor(function() return new:GetAttribute("Arrive") == nil end, 3), since() }
		r.newPost = { waitFor(function() local v = where(new) return (v[1] - G.Guard.Post.X) ^ 2 + (v[2] - G.Guard.Post.Z) ^ 2 < 2.2 ^ 2 end, 8), since(), where(new) }
		task.wait(0.8)
		r.newLooks = math.round(hallOf(a):VectorToObjectSpace(new:GetPivot().LookVector).Z * 100) / 100
	end
	r.doors = {}
	for _, d in _G.Doors do table.insert(r.doors, { math.round((d.at - t2) * 100) / 100, d.out }) end
	r.swapCount = 0
	for _, m in Workspace.Guards:GetChildren() do if (m:GetPivot().Position - hallOf(a).Position).Magnitude < 60 then r.swapCount += 1 end end
	legs = false
	walk(ana, hallOf(a), { 0, -1.3 })
	waitFor(function() return ana.attrs.HomeIn == nil end, 3)

	-- 9) subir de nível troca o cachorro (e ele chega de pé); quem sai do servidor leva os dele
	yardAt(ana, 0, 20)
	r.dog2 = buy(ana, "Dog")
	task.wait(0.4)
	r.bigger = { builtOf(a).Kennel:GetAttribute("Level"), dogBody() and dogBody():GetAttribute("Level"), dogBody() and dogBody():GetAttribute("MaxHealth"), state() ~= "down" }
	Plots.Release(ana)
	task.wait(0.5)
	r.empty = { dogBody() == nil, keeper() == nil }
"""


def check(result):
    lines, bad = [], [0]
    get = result["r"].get

    def row(ok, text):
        bad[0] += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    def part(name, n, default=None):  # a parte n de uma resposta (a lista vem mais curta quando a conferência parou antes)
        value = get(name)
        return value[n] if isinstance(value, list) and len(value) > n else default

    row(all(i["ok"] for i in result["inits"]), f"os sistemas ligam ({[i for i in result['inits'] if not i['ok']] or len(result['inits'])})")
    row(not get("err"), f"a conferência roda até o fim {get('err') or ''}")
    row(get("kennel0") == [0, True], f"sem cachorro, a casinha espera vazia ({get('kennel0')})")
    row((get("poor") or [])[:3] == [False, 0, 0] and (get("away") or [])[:3] == [False, 0, 0], f"sem dinheiro ou longe de casa não compra ({get('poor')}, {get('away')})")
    row((get("dog1") or [])[:3] == [True, 2500, 1] and (get("keep1") or [])[:3] == [True, 8000, 1], f"o Caramelo e o Seu Zé, pelo preço do servidor ({get('dog1')}, {get('keep1')})")
    row((get("kennel1") or [])[:5] == [1, True, True, 1, False] and part("kennel1", 5) in ("home", "sleep"), f"a casinha muda e o alvo dele entra no quintal, sem segurar ninguém ({get('kennel1')})")
    row(get("named") == [True, False, False, False, 2], f"o nome sai da lista, e só o dono muda ({get('named')})")
    row(get("petFar") is False and get("petNear") is True and get("petting") == "pet", f"carinho só de perto ({get('petFar')}, {get('petNear')}, {get('petting')})")
    row(part("owner", 0) in ("home", "sleep", "back") and part("owner", 1) is True, f"o dono anda no quintal sem susto ({get('owner')})")
    row(part("warn", 0) is True and part("chase", 0) is True and part("chase", 1, 0) - part("warn", 1, 9) >= 0.7 and part("chase", 2) == 100,
        f"rosna quase um segundo antes de correr ({get('warn')}, {get('chase')})")
    row(get("chased") is True, "quem foge dele conta como perseguido")
    row(part("bite", 0) is True and 85 <= part("bite", 1, 0) < 100 and part("bite", 3, 1) < 1, f"a mordida tira o fôlego do nível e segura a pessoa ({get('bite')})")
    row(part("street", 0, 0) >= 100 and part("street", 1) not in ("chase", "hold"), f"na rua ele não vai ({get('street')})")
    row(get("backHome") is True and get("calm") is True, f"volta para a casinha e a perseguição acaba ({get('backHome')}, {get('calm')})")
    row(get("spared") == [False, 52], f"o dono não consegue bater nele ({get('spared')})")
    row(get("fell") == [3, "down", True] and get("up") == [True, 52], f"cai com três pancadas e volta com a vida cheia ({get('fell')}, {get('up')})")
    row(get("alone") is True and get("anaIn") is True and get("born") == [True, "CasaZe", 1], f"o segurança só aparece quando entra alguém ({get('alone')}, {get('born')})")
    row(get("friend") == [100, True, False] and get("gone") is True, f"com o dono ele nem acorda, e some depois ({get('friend')}, {get('gone')})")
    row(get("raid") is True and get("asleep") is True and get("near") == "livre" and get("toVault") == "livre",
        f"cochila enquanto o ladrão está longe ({get('raid')}, {get('asleep')}, {get('near')}, {get('toVault')})")
    row(get("keeperFell") == [4, True], f"cai com quatro pancadas ({get('keeperFell')})")
    row(part("stole", 0) is True and part("stole", 1, 500) < 499, f"quem passa por ele leva o malote ({get('stole')})")
    row(part("awake", 0) is True and part("awake", 1) == 66 and get("knocked") is True, f"levanta com a vida cheia, acorda e derruba ({get('awake')}, {get('knocked')})")
    row(get("over") == [True, True, True, True], f"fica por cima de quem caiu, com o malote no chão da sala ({get('over')})")
    row(part("out", 0) is True and 0.6 <= part("out", 1, 0) <= 1.6, f"0,9 s depois a pessoa está fora ({get('out')})")
    spot = part("landed", 0) or [9, 9, 9]
    row(abs(spot[0]) < 2 and 40 < spot[2] < 47 and (get("landed") or [])[1:] == [True, True, False], f"tonta na calçada, sem o malote ({get('landed')})")
    row((get("signal") or [])[:3] == [True, True, True], f"todo mundo recebe o voo ({get('signal')})")
    row(get("told") == [True, 1], f"o dono fica sabendo e a conta anda ({get('told')})")
    row(part("back", 0) is True and get("left") is True, f"o malote volta sozinho para o cofre e o segurança some ({get('back')}, {get('left')})")
    row(get("swapIn") is True and part("swapFrom", 0) == "CasaZe" and (get("keep2") or [])[:3] == [True, 80000, 2], f"o dono troca de segurança lá dentro ({get('swapFrom')}, {get('keep2')})")
    gone = part("oldLeaves", 2) or [9, 99]
    row(part("oldLeaves", 0) is True and abs(gone[0]) < 1.5 and -7.5 < gone[1] < -3 and part("oldLeaves", 3) is True and part("oldGone", 0) is True and part("oldGone", 1, 99) < 5,
        f"o de antes vai até a porta da rua e some por ela ({get('oldLeaves')}, {get('oldGone')})")
    born = part("newAt", 1) or [9, 99]
    row(part("newComes", 0) is True and part("newAt", 0) == "CasaNeide" and abs(born[0]) < 0.5 and abs(born[1] + 3) < 0.6 and part("newAt", 2) is True,
        f"o novo nasce em frente à porta, chegando ({get('newComes')}, {get('newAt')})")
    row(part("newPost", 0) is True and part("newPost", 1, 99) - part("newComes", 1, 0) < 6 and (get("newLooks") or 0) > 0.9 and get("swapCount") == 1,
        f"anda até o posto e fica olhando para a porta ({get('newWalks')}, {get('newPost')}, {get('newLooks')}, {get('swapCount')} no salão)")
    doors = get("doors") or []
    row([d[1] if len(d) > 1 else None for d in doors] == [True, False] and doors[0][0] < doors[1][0], f"a porta abre duas vezes: ele sai, o outro entra ({doors})")
    row((get("dog2") or [])[:3] == [True, 30000, 2] and get("bigger") == [2, 2, 74, True], f"o nível 2 troca a casinha e o cachorro ({get('dog2')}, {get('bigger')})")
    row(get("empty") == [True, True], f"quem sai leva os guardas ({get('empty')})")
    errors = [q["text"][:240] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Home|HomeGuards|Guards|Plots|Carry|Combat|Economy|Invasion|PlotBuilder)\]", q["text"])]
    row(not errors, f"nenhum erro na Saída {errors[:4] if errors else ''}")
    return lines, bad[0]


def main():
    if "--script" in sys.argv:
        print(server_script())
        return 0
    result = game_check.run_one("dos guardas", server_script(), "240s")
    if result is None:
        return 1
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
