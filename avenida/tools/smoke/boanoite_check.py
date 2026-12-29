#!/usr/bin/env python3
"""
Confere o BOA NOITE, LADRÃO (Shared/BedtimeBook) num servidor do Roblox de verdade (Open Cloud, Luau Execution), em duas corridas.

    python3 avenida/tools/smoke/boanoite_check.py                # as duas
    python3 avenida/tools/smoke/boanoite_check.py --servidor     # o dia de cada um, o cartão, e se o cofre da noite entrega mesmo o que ele prometeu
    python3 avenida/tools/smoke/boanoite_check.py --cena         # a cena num corpo R15, no salão de verdade: da rua, de dentro de casa, com o PULAR e com perigo no meio
    python3 avenida/tools/smoke/boanoite_check.py --script       # só escreve os scripts

O jogador é uma tabela e o Data é um gravador: nenhum DataStore é tocado. Não exercitado: como fica na tela (a prévia é a tools/preview/boanoite.py), o som, o dedo de verdade, a
rede entre a tela e o servidor, oito horas passando no relógio (as horas do save é que andam) e um celular de verdade.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import casa_cena_check  # noqa: E402
import casa_check  # noqa: E402
import game_check  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402

SYSTEMS = ("Bonus", "NightVault", "Ranking", "Missions", "Malas", "Tomorrow", "Gifts", "Bedtime")
PROPS = ("Malote", "PilhaGrana1", "PilhaGrana2", "PilhaGrana3")


def server_script():
    casa_check.WANTED = casa_check.WANTED + tuple(s for s in SYSTEMS if s not in casa_check.WANTED)
    names = ", ".join(json.dumps(s) for s in casa_check.systems())
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(casa_check.game_sources()),
        f"local SYSTEMS = {{ {names} }}",
        casa_check.HOOK, game_check.default_data(), casa_check.HEAD, casa_check.BODY, SERVER, casa_check.TAIL,
    ])


SERVER = r"""
	local Bedtime, Night, Book, MiR = Registry.Bedtime, Registry.NightVault, require(Shared.BedtimeBook), require(Shared.MissionRules)
	local HOUR = 3600
	local logs = {}
	Registry.Data.Save = function() end
	Registry.Remotes.State = { FireClient = function() end }
	Registry.Remotes.Event = { FireClient = function() end }
	Registry.Analytics = { Log = function(_, name, value, fields) table.insert(logs, name .. " " .. tostring(value) .. " " .. tostring(fields and fields.passo)) end }
	local function guest(name, over)
		nextId -= 1
		local a = { Tutorial = Config.Tutorial.Steps + 1 }
		local p = { Name = name, DisplayName = name, UserId = nextId, Parent = Players, Character = body(name), CharacterRemoving = noop, attrs = a,
			GetAttribute = function(_, k) return a[k] end, SetAttribute = function(_, k, v) a[k] = v end, profile = { Data = defaultData(), CanSave = true, Final = false } }
		p.profile.Data.Tutorial = Config.Tutorial.Steps + 1
		for k, v in over do p.profile.Data[k] = if v == "nil" then nil else v end
		table.insert(people, p)
		return p
	end
	local function put(p, cf)
		local from = rootOf(p).Position
		pivot(p, cf)
		Carry.Shift(p, rootOf(p).Position - from)
	end
	local function heist(p, i)
		task.wait(0.3)
		put(p, CFrame.new(0, 3.2, -60))
		local before = p.profile.Data.Stats.Delivered
		if not Carry.Give(p, { Kind = "shop", Amount = 60, ShopId = require(Shared.ShopBook).InZone(1) }) then return false end
		task.wait(0.4)
		put(p, baseOf(i) * CFrame.new(0, standing(p) + 0.4, 22))
		return waitFor(function() return p.profile.Data.Stats.Delivered > before end, 5)
	end
	local function line(info, id) for _, one in info and info.Lines or {} do if one.Id == id then return one end end return nil end
	r.wired = { Bedtime ~= nil, Config.Home.On == true, Book.On, Book.Double }

	-- 1) o dia: um save de antes desta novidade, dois roubos, e o cartão com a conta certa
	local ana = guest("Ana", { House = 1, Farm = 3, Wallet = 100, Today = "nil" })
	ana.profile.Data.Stats.Delivered = 30
	local a = Plots.Assign(ana)
	local d = ana.profile.Data
	Bedtime.OnLoaded(ana)
	Economy.OnLoaded(ana)
	r.start = { d.Today and d.Today.Day == MiR.Day(Config.Missions, os.time()), d.Today and d.Today.Delivered }
	local earned = d.Week.Earned
	r.heists = { heist(ana, a), heist(ana, a) }
	task.wait(1.1)
	local info = Bedtime.Open(ana)
	r.card = info and { info.Runs, info.Money, d.Week.Earned - (d.Today.Key == d.Week.Key and d.Today.Earned or 0), info.From, info.To, info.Size, info.Hours, line(info, "Double") ~= nil }
	r.lines = {}
	for _, one in info and info.Lines or {} do table.insert(r.lines, one.Id) end
	-- apertar não paga: a carteira, o cofre e a noite ficam iguais
	local before = { d.Wallet, d.Night.Money, d.Stats.Delivered }
	for _ = 1, 5 do task.wait(1.05) Bedtime.Open(ana) end
	r.free = { before[1] == d.Wallet, before[2] == d.Night.Money, before[3] == d.Stats.Delivered }
	r.rate = { Bedtime.Open(ana) ~= nil, Bedtime.Open(ana) ~= nil } -- a segunda no mesmo segundo não passa
	r.ask = { Bedtime.Ask(ana) }

	-- 2) a promessa do cofre da noite: sai agora, dorme oito horas e volta
	r.night = {}
	for n, v in { { Farm = 3, Vault = 0 }, { Farm = 8, Vault = 0.5 }, { Farm = 14, Vault = 1, Night = { Money = 50, Away = 600 } } } do
		local p = guest("Dorme" .. n, { House = 2, Farm = v.Farm, Wallet = 0, Night = v.Night or { Money = 0, Away = 0 }, Vault = 0 })
		Plots.Assign(p)
		Bedtime.OnLoaded(p)
		Economy.OnLoaded(p)
		local pd = p.profile.Data
		pd.Vault = math.floor(Economy.Snapshot(p).VaultCap * v.Vault)
		task.wait(1.1)
		local promise = line(Bedtime.Open(p), "Night")
		-- oito horas depois, com o save como ficou na saída: outra entrada (no Roblox, outro objeto de jogador), o mesmo perfil
		pd.LastSeen = os.time() - Book.Hours * HOUR
		local q = guest("Volta" .. n, {})
		q.profile = p.profile
		Bedtime.OnLoaded(q)
		Economy.OnLoaded(q)
		local wallet = pd.Wallet
		task.wait(1.1)
		local ok_, got = Night.Claim(q)
		r.night[n] = { promise and promise.Money, ok_, got, pd.Wallet - wallet }
	end

	-- 3) quem dorme com a mala trancada; e o save que não grava
	local beto = guest("Beto", { House = 1, Farm = 2, Malas = { List = { { Slot = 1, Kind = "Epica", Ready = os.time() + 9 * HOUR }, { Slot = 2, Kind = "Rara", Ready = os.time() + 3 * HOUR } }, Dry = 0, Given = 2, Found = {} } })
	Plots.Assign(beto)
	Bedtime.OnLoaded(beto)
	Economy.OnLoaded(beto)
	task.wait(1.1)
	local one = line(Bedtime.Open(beto), "Mala")
	r.mala = one and { one.Kind, math.abs(one.At - os.time() - 3 * HOUR) < 5 }
	beto.profile.CanSave = false
	task.wait(1.1)
	r.locked = { Bedtime.Open(beto) == nil, Bedtime.Ask(beto) }
	-- 4) dormiu ontem e voltou hoje
	d.Today.Day -= 1
	Bedtime.OnLoaded(ana)
	r.back = { d.Today.Slept, d.Today.Asked, d.Today.Delivered == d.Stats.Delivered }
	r.logs = logs
"""


def rows(title):
    lines, bad = [], [0]

    def row(ok, text):
        bad[0] += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + f"{title}: " + text)

    return lines, bad, row


def check_server(result):
    lines, bad, row = rows("servidor")
    get = result["r"].get
    row(all(i["ok"] for i in result["inits"]), f"os sistemas ligam ({[i for i in result['inits'] if not i['ok']] or len(result['inits'])})")
    row(not get("err"), f"tudo roda sem erro {get('err') or ''}")
    row(get("wired") == [True, True, True, True], f"o boa noite está ligado no Main, com a casa por dentro, e a linha do dobro também ({get('wired')})")
    row(get("start") == [True, 30], f"um save antigo ganha o dia de hoje, com a conta partindo de onde estava ({get('start')})")
    c = get("card") or [0] * 8
    row(get("heists") == [True, True] and c[0] == 2 and c[1] == c[2] and c[1] > 0, f"dois roubos de verdade: o cartão diz {c[0]} e ${c[1]} (o ranking somou ${c[2]})")
    row(c[3] <= c[4] and 1 <= c[5] <= 4 and c[6] == 8 and c[7], f"o prédio {c[3]} -> {c[4]}, a cama {c[5]}, {c[6]} h, com a linha do dobro")
    row(1 <= len(get("lines") or []) <= 3, f"as linhas do amanhã: {get('lines')}")
    row(get("free") == [True, True, True], f"cinco boas noites não pagam nada ({get('free')})")
    row(get("rate") == [False, False] or get("rate") == [True, False], f"no máximo uma por segundo ({get('rate')})")
    row(get("ask") == [False], f"sem 25 minutos, sem convite ({get('ask')})")
    for n, v in enumerate(get("night") or [], 1):
        v = (v + [None] * 4)[:4]
        if v[0] is None:
            row(not v[2], f"casa {n}: o cartão não prometeu nada, e o cofre da noite não tinha nada ({v})")
        else:
            row(v[1] is True and v[3] is not None and v[3] >= v[0] and v[3] <= v[0] * 1.02 + 2, f"casa {n}: prometeu ${v[0]} e, oito horas depois, pagou ${v[3]}")
    row(len(get("night") or []) == 3, "as três casas dormiram")
    row(get("mala") == ["Rara", True], f"a mala que abre primeiro, na hora dela ({get('mala')})")
    row(get("locked") == [True, False], f"save que não grava: nem cartão nem convite ({get('locked')})")
    row(get("back") == [False, False, True], f"no dia seguinte a conta recomeça ({get('back')})")
    logs = get("logs") or []
    row([x for x in logs if x.startswith("boa_noite 2 viu")] == ["boa_noite 2 viu"] and "boa_noite 1 voltou" in logs, f"o Analytics conta uma vez por dia, e a volta ({[x for x in logs if 'boa' in x]})")
    errors = [q["text"][:240] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Bedtime|Economy|NightVault|Main)\]", q["text"])]
    row(not errors, f"nenhum erro na Saída {errors[:4] if errors else ''}")
    return lines, bad[0]


# ------------------------------------------------------------------------------------------------------------------ a cena

def world_source(name, plain=casa_cena_check.client_source):
    """O texto de um módulo da tela, com os dublês: o "servidor" é o do teste."""
    text = plain(name)
    if name == "PanelKit":
        text = screens_check.swap(text, 'ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Buy") :: RemoteFunction', "_G.Tela.Buy :: any", name)
    if name == "Bedtime":
        text = screens_check.swap(text, '(ReplicatedStorage:WaitForChild("Remotes"):FindFirstChild("Bedtime") :: RemoteFunction):InvokeServer(what)', "_G.Tela.Bedtime(what)", name)
    if name == "RateCard":
        text = screens_check.swap(text, 'ReplicatedStorage:WaitForChild("Remotes")', "(_G.Tela.Remotes :: any)", name)
    return text


def scene_script():
    casa_cena_check.CLIENTS = screens_check.with_needs(casa_cena_check.CLIENTS + ("Bedtime",))
    casa_cena_check.client_source = world_source
    _, game, clients = casa_cena_check.sources()
    shared = [(n, casa_cena_check.slim(t)) for n, t in screens_check.shared_sources()]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(shared),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list(clients),
        "local WANTED = { " + ", ".join(f'"{n}"' for n in casa_cena_check.MODELS + PROPS) + " }",
        casa_cena_check.stand_ins(), museum_check.HEAD, casa_cena_check.STAGE,
        "local prompts = _G.Tela.ProximityPromptService\nfor _, name in { 'PromptTriggered', 'PromptButtonHoldBegan', 'PromptButtonHoldEnded', 'PromptShown', 'PromptHidden' } do prompts[name] = signal() end\n_G.Tela.ContextActionService = { BindActionAtPriority = function() end, BindAction = function() end, UnbindAction = function() end }",
        casa_cena_check.PALCO, SCENE,
    ])


SCENE = r"""
local Book, Acts = require(Shared.BedtimeBook), require(Shared.BedtimeActs)
local PanelKit = require(Client.PanelKit)
local toasts = {}
PanelKit.Init(playerGui, function(text) table.insert(toasts, text) end)
local Bed, BedScene = require(Client.Bedtime), require(Client.BedtimeScene)
player:SetAttribute("Tutorial", Config.Tutorial.Steps + 1)
me:SetAttribute("Plot", 1)
local floors = {}
for i = 1, 2 do
	local slab = Instance.new("Part")
	slab.Name, slab.Anchored, slab.Size, slab.CFrame, slab.Parent = "Slab", true, Vector3.new(60, 2, 54), hall(i) * CFrame.new(0, -1, -22), Workspace
	floors[i] = slab
end
-- um chapéu e um cabelo grande, como o avatar de quem joga
for _, v in { { "Boné", Enum.AccessoryType.Hat, Vector3.new(1.4, 0.6, 1.6) }, { "Cabelo", Enum.AccessoryType.Hair, Vector3.new(1.9, 1.4, 1.8) } } do
	local one, handle, weld = Instance.new("Accessory"), Instance.new("Part"), Instance.new("Weld")
	one.Name, one.AccessoryType, handle.Name, handle.Size, handle.CanCollide, handle.Massless = v[1], v[2], "Handle", v[3], false, true
	handle.CFrame, handle.Parent = me.Head.CFrame * CFrame.new(0, 0.5, 0), one
	weld.Part0, weld.Part1, weld.C0, weld.Parent = me.Head, handle, CFrame.new(0, 0.5, 0), handle
	one.Parent = me
end
local asked = 0
_G.Tela.Bedtime = function(what)
	asked += 1
	task.wait(0.15)
	local now = Workspace:GetServerTimeNow()
	return { Runs = 4, Money = 3200, From = 2, To = 3, Size = 4, Hours = 8, Lines = { { Id = "Mala", Kind = "Epica", At = now + 30000 }, { Id = "Night", Money = 900 }, { Id = "Code", At = now + 9000 } } }
end
local function rig() for _, d in Workspace:GetDescendants() do if d.Name == "BedtimeRig" then return d end end return nil end
local function card() return playerGui:FindFirstChild("AvenidaBoaNoite") end
local function cinema() return playerGui:FindFirstChild("AvenidaCinema") end
local function names(folder) local list = {} for _, d in folder:GetChildren() do list[d.Name] = (list[d.Name] or 0) + 1 end return list end
local function loose(folder) local n = {} for _, d in folder:GetDescendants() do if d:IsA("BasePart") and (d.CanCollide or d.CanTouch or d.CanQuery or not d.Anchored) then table.insert(n, d.Parent.Name .. "." .. d.Name) end end return n end
local function clear() -- tudo voltou?
	return { rig() == nil, card() == nil, not Cutscenes.Busy(), not BedScene.Busy(), camera.CameraType == Enum.CameraType.Custom, playerGui.AvenidaHud.Enabled, playerGui:FindFirstChild("BedtimeLids") == nil, _G.Tela.ProximityPromptService.Enabled }
end
local function seen() local worst = 1 for _, d in me:GetDescendants() do if d:IsA("BasePart") and d.Name ~= "HumanoidRootPart" then worst = math.min(worst, d.LocalTransparencyModifier) end end return worst end

local function scene(name, home, how)
	run(name, function()
		local got = {}
		r[name] = got
		if home then put(hall(1) * CFrame.new(6, standing, -10)) player:SetAttribute("HomeIn", 1) task.wait(1.2) else street(1) put(base(1) * CFrame.new(0, FLOOR + standing, 30)) task.wait(1) end
		root.Anchored = false
		task.wait(0.4)
		local light, start, look = lightNow(), root.Position, camera.CFrame.LookVector
		local low, head, jump, last, shot = 99, {}, 0, nil, {}
		watch = function(dt)
			if camera.CameraType ~= Enum.CameraType.Scriptable or not rig() then last = nil return end
			local at = hall(1):PointToObjectSpace(camera.CFrame.Position)
			low = math.min(low, at.X - L.Room.X0, L.Room.X1 - at.X, at.Z - L.Room.Z0, L.Room.Z1 - at.Z, at.Y, L.Room.H - at.Y)
			if last then jump = math.max(jump, (camera.CFrame.Position - last).Magnitude / math.max(dt, 1 / 240)) end
			last = camera.CFrame.Position
		end
		local t0 = os.clock()
		task.spawn(Bed.Open)
		if how == "cedo" then
			untilTrue(function() return cinema() ~= nil and cinema():FindFirstChild("Skip") ~= nil end, 3)
			press[cinema().Skip]()
		elseif how ~= "parado" then
			got.quarto = untilTrue(function() return rig() ~= nil end, 4)
			got.antes = card() == nil
			task.wait(2)
			local folder = rig()
			local statue = folder:FindFirstChild("Statue")
			got.pecas, got.soltas = names(folder), loose(folder)
			got.chapeu, got.cabelo = statue:FindFirstChild("Boné") == nil, statue:FindFirstChild("Cabelo") ~= nil
			got.sentado = hall(1):PointToObjectSpace(statue.Head.Position).Y
			got.corpo = seen() -- 1 = o de verdade não aparece no quarto
			if how == "pula" then
				press[cinema().Skip]()
			elseif how then
				how()
			end
		end
		if type(how) ~= "function" then
			got.cartao = untilTrue(function() return card() ~= nil end, 14)
			got.demorou = os.clock() - t0
			task.wait(1.4)
			local folder = rig()
			got.deitado = hall(1):PointToObjectSpace(folder.Statue.Head.Position).Y
			got.escuro = apart(light, lightNow())[1]
			-- a cabeça dele na tela, em partes da largura e da altura: fora do cartão
			local rel, tall = camera.CFrame:PointToObjectSpace(folder.Statue.Head.Position), math.tan(math.rad(camera.FieldOfView / 2))
			got.naTela = { 0.5 + rel.X / -rel.Z / (2 * tall * camera.ViewportSize.X / math.max(1, camera.ViewportSize.Y)), 0.5 - rel.Y / -rel.Z / (2 * tall) }
			got.hud = playerGui.AvenidaHud.Enabled
			if how == nil then
				task.wait(17) -- mais que o prazo do salão emprestado
				got.ficou = rig() ~= nil and card() ~= nil and Inside.Shown(1)
				local stop = counter()
				task.wait(2)
				got.nasce = stop()
			end
			press[card().Card.Go]()
		end
		got.fim = untilTrue(function() return not BedScene.Busy() and card() == nil end, 3)
		task.wait(1)
		watch = nil
		got.limpo, got.luz, got.andou = clear(), apart(light, lightNow()), (root.Position - start).Magnitude
		got.olhar, got.dentro, got.salto, got.avisos = camera.CFrame.LookVector:Dot(look), low, jump, #toasts
		got.volta = seen() == 1 or seen()
		got.salao = Inside.Shown(1)
	end)
end
scene("rua", false, nil)
scene("casa", true, "pula")
scene("cedo", false, "cedo")
scene("perseguido", false, function() player:SetAttribute("Chased", true) task.wait(0.6) player:SetAttribute("Chased", nil) end)
scene("apanhou", true, function() me.Humanoid.Health -= 20 end)
player:SetAttribute("LessMotion", true)
task.wait(0.2)
scene("parado", false, "parado")
player:SetAttribute("LessMotion", nil)
run("visita", function() -- na casa dos outros, um aviso e nada mais
	put(hall(2) * CFrame.new(0, standing, L.Enter[2]))
	player:SetAttribute("HomeIn", 2)
	task.wait(1)
	local before = asked
	toasts = {}
	Bed.Open()
	r.visita = { asked == before, rig() == nil, #toasts, toasts[1] }
end)
beat:Disconnect()
Workspace.CurrentCamera = oldCamera
task.wait(0.2)
return HttpService:JSONEncode(out)
"""


def check_scene(result):
    lines, bad, row = rows("cena")
    r = result["r"]
    for name in ("rua", "casa", "cedo", "perseguido", "apanhou", "parado", "visita"):
        row(f"erro_{name}" not in r, f"{name}: roda sem erro {r.get('erro_' + name, '')}")
    for name in ("rua", "casa", "cedo", "parado"):
        g = r.get(name) or {}
        row(g.get("cartao") is True and g.get("fim") is True, f"{name}: o cartão vem em {g.get('demorou', 0):.1f} s, e fecha")
        x, y = g.get("naTela") or (9, 9)
        row(g.get("deitado", 0) > 1.4 and g.get("escuro", 0) > 0.05, f"{name}: ele dorme em cima do dinheiro (cabeça a {g.get('deitado', 0):.2f}) e a noite caiu ({g.get('escuro')})")
        row(0 < x < 1 and 0.1 < y < 0.8 and g.get("hud") is False, f"{name}: a cabeça dele aparece na tela ({x:.2f}, {y:.2f}), sem o HUD por cima")
    for name in ("rua", "casa"):
        g = r.get(name) or {}
        p = g.get("pecas") or {}
        row(all(p.get(k) == 1 for k in ("Statue", "CamaGrana", "CobertaLadrao", "ToucaDormir", "TapaOlho", "Malote")), f"{name}: o boneco, a cama, a coberta, a touca, o tapa-olho e o saco ({p})")
        row(g.get("soltas") is not None and not [x for x in g["soltas"] if not x.startswith("Statue.")], f"{name}: nada colide nem cai, fora o tronco e a cabeça da cópia, que o Humanoid liga ({g.get('soltas')})")
        row(g.get("chapeu") and g.get("cabelo"), f"{name}: a touca no lugar do boné; o cabelo fica")
        row(g.get("sentado", 0) > g.get("deitado", 9) + 0.8, f"{name}: de sentado ({g.get('sentado', 0):.2f}) a deitado ({g.get('deitado', 0):.2f})")
    g = r.get("rua") or {}
    row(g.get("ficou") is True, f"o salão emprestado fica enquanto o cartão está aberto ({g.get('ficou')})")
    born = {k: v for k, v in (g.get("nasce") or {}).items()}
    row(sum(born.values()) <= 14, f"parado no cartão, quase nada nasce por segundo ({born})")
    row((r.get("casa") or {}).get("corpo") == 1, f"dentro de casa, o corpo de verdade não aparece no quarto ({(r.get('casa') or {}).get('corpo')})")
    for name in ("rua", "casa", "cedo", "perseguido", "apanhou", "parado"):
        g = r.get(name) or {}
        row(g.get("fim") is True and all(g.get("limpo") or [False]), f"{name}: no fim, tudo volta ({g.get('limpo')})")
        row((g.get("luz") or [9])[0] < 0.03 and g.get("andou", 9) < 1.5, f"{name}: a luz de antes ({g.get('luz')}), e o corpo no lugar ({g.get('andou', 9):.2f})")
        row(g.get("olhar", 0) > 0.97, f"{name}: a câmera olha para onde olhava ({g.get('olhar', 0):.3f})")
        row(g.get("dentro", -1) > 0, f"{name}: a câmera nunca atravessa parede ({g.get('dentro', -1):.2f})")
        row(g.get("salao") is (name in ("casa", "apanhou")), f"{name}: o salão {'fica' if name in ('casa', 'apanhou') else 'sai da tela'} ({g.get('salao')})")
    row(r.get("visita", [])[:3] == [True, True, 1], f"na casa dos outros: só o aviso ({r.get('visita')})")
    errors = [q["text"][:240] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Bedtime|BedtimeScene|HomeInside|Cutscenes)\]", q["text"])]
    row(not errors, f"nenhum erro na Saída {errors[:4] if errors else ''}")
    return lines, bad[0]


def main():
    parts = [("do servidor", server_script, check_server, "--servidor"), ("da cena", scene_script, check_scene, "--cena")]
    only = [p for p in parts if p[3] in sys.argv] or parts
    if "--script" in sys.argv:
        for _, script, _, _ in only:
            print(script())
        return 0
    lines, bad = [], 0
    for name, script, judge, _ in only:
        text = script()
        sizes, over = game_check.sized([(name, text)])
        print("\n".join(sizes))
        if over:
            print(f"FALHOU a corrida {name} passa do tamanho que o Open Cloud aceita")
            return 1
        one = game_check.run_one(name, text, "240s")
        if one is None:
            return 1
        if "--cru" in sys.argv:
            print(json.dumps(one.get("r"), ensure_ascii=False)[:6000])
        more, worse = judge(one)
        lines, bad = lines + more, bad + worse
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
