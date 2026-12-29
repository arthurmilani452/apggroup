#!/usr/bin/env python3
"""
Confere o ALARME DA CASA ROUBADA (Config.HomeAlarm) num servidor do Roblox de verdade (Open Cloud, Luau Execution), em duas corridas.

    python3 avenida/tools/smoke/alarme_check.py                  # as duas
    python3 avenida/tools/smoke/alarme_check.py --servidor       # roubos de verdade: Invasion, Home, Carry, Plots e Economy, com jogadores falsos
    python3 avenida/tools/smoke/alarme_check.py --tela           # a buzina e o toque baixo, a sirene nos quatro telhados, a faixa e a beirada da tela do dono
    python3 avenida/tools/smoke/alarme_check.py --dump <a.json>  # também grava a árvore da tela do dono, para o estudo de composição
    python3 avenida/tools/smoke/alarme_check.py --script         # só escreve os scripts

O jogador é uma tabela e o Data é um gravador: nenhum DataStore é tocado. Não exercitado: o som no ouvido, como fica na tela, a rede entre a tela e o
servidor e um celular de verdade.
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

CLIENTS = ("HomeSiren", "PanelKit", "ScreenTurn", "Hud")


def server_script():
    names = ", ".join(json.dumps(s) for s in casa_check.systems())
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(casa_check.game_sources()),
        f"local SYSTEMS = {{ {names} }}",
        casa_check.HOOK, game_check.default_data(), casa_check.HEAD, casa_check.BODY, SERVER, casa_check.TAIL,
    ])


SERVER = r"""
	machines() scenes()
	local H = Config.HomeAlarm
	Inv.OpenFor, Inv.ProtectAfterSteal = 10, 1 -- só neste teste: a casa roubada fecha logo, e a proteção acaba logo
	local sent = {} -- o que chega na tela do dono
	Registry.Remotes.Alarm = { FireClient = function(_, who, on, name, index, info)
		table.insert(sent, { who = who.Name, on = on, name = name, plot = index, id = info and info.Id, horn = info and info.Horn, at = os.clock() })
	end }
	local ana, beto, caio, davi = fake("Ana", { House = 2, Farm = 6 }), fake("Beto", { House = 1 }), fake("Caio", { House = 1 }), fake("Davi", { House = 1 })
	local a = Plots.Assign(ana)
	for _, p in { beto, caio, davi } do Plots.Assign(p) end
	for _, p in people do p.profile.CanSave, p.profile.Final = true, false end
	local function plot() return Plots.Models()[a] end
	local function now_() local p = plot() return { p:GetAttribute("Robber") or 0, p:GetAttribute("Horn") or 0, p:GetAttribute("Alarm") == true } end
	local function out(p) walk(p, hallOf(a), { 0, -1.3 }) waitFor(function() return p.attrs.HomeIn == nil end, 3) task.wait(0.6) end
	local function last() local s = sent[#sent] return s and { s.who, s.on, s.name or false, s.plot or 0, s.id or 0, s.horn == true, #sent } end
	r.ids = { Beto = beto.UserId, Caio = caio.UserId, Davi = davi.UserId, a = a }

	-- 1) cofre vazio: entrar não toca nada
	ana.profile.Data.Vault = 0
	ana.profile.Data.Farm = 0
	Economy.OnLoaded(ana)
	ana.profile.Data.Vault = 0
	r.in0 = goIn(davi, a, "RaidPrompt")
	task.wait(0.8)
	r.empty = { now_(), #sent, ana.profile.Data.Vault }
	out(davi)

	-- 2) a dona em casa: nada
	ana.profile.Data.Vault = 4000
	r.own = goIn(ana, a, "EnterPrompt")
	task.wait(0.6)
	r.home = { now_(), #sent }
	out(ana)

	-- 3) o Beto entra: a buzina, a foto e o nome dele
	pivot(beto, baseOf(a) * CFrame.new(0, Config.PlotLook.FloorTop + standing(beto), 3))
	local t0
	task.spawn(function() waitFor(function() return beto.attrs.HomeIn == a end, 6) t0 = os.clock() end)
	r.in1 = goIn(beto, a, "RaidPrompt")
	waitFor(function() return now_()[2] > 0 end, 2)
	r.enter = { now_(), last(), t0 and sent[1] and math.floor((sent[1].at - t0) * 100) / 100 }
	task.wait(1)
	r.once = { now_(), #sent } -- parado lá dentro não toca de novo

	-- 4) pega a mala: toca de novo; e sai com ela: a foto some, e a faixa fica até a casa fechar
	r.walk = walk(beto, hallOf(a), { 0, -35.4 }) or "livre"
	task.wait(math.max(0, 1.2 - (os.clock() - (sent[1] and sent[1].at or 0))))
	r.steal = press(beto, vaultPrompt(a, "StealPrompt"))
	r.bag = Carry.IsCarrying(beto)
	r.grab = { now_(), last() }
	local grabbed = os.clock()
	task.wait(0.6)
	r.still = now_() -- com a mala na mão e ainda lá dentro: continua sendo o ladrão
	out(beto)
	r.left = now_()
	waitFor(function() return sent[#sent].on == false end, Inv.OpenFor + 5)
	r.off = { now_(), sent[#sent].on, math.floor((os.clock() - grabbed) * 10) / 10 }

	-- 5) o teto: duas buzinas de entrada por minuto; a da mala sempre tem a dela
	task.wait(1.5) -- a proteção de depois do roubo
	Inv.OpenFor = 200
	r.in2 = goIn(caio, a, "RaidPrompt")
	waitFor(function() return now_()[1] == caio.UserId end, 2)
	r.cap = { now_(), last() }
	r.walk2 = walk(caio, hallOf(a), { 0, -35.4 }) or "livre"
	task.wait(0.3)
	press(caio, vaultPrompt(a, "StealPrompt"))
	r.cap2 = { now_(), last(), Carry.IsCarrying(caio) }
	r.in3 = goIn(davi, a, "RaidPrompt")
	waitFor(function() return now_()[1] == davi.UserId end, 2)
	r.cap3 = { now_(), last() }

	-- 6) a dona sai do jogo com gente lá dentro: o terreno fica limpo para o próximo
	Invasion.OnPlayerRemoving(ana)
	Plots.Release(ana)
	task.wait(0.6)
	local p = plot()
	r.gone = { p:GetAttribute("Robber") == nil, p:GetAttribute("Alarm") ~= true, davi.attrs.HomeIn == nil }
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
    who = get("ids") or {}
    row(all(i["ok"] for i in result["inits"]), f"os sistemas ligam ({[i for i in result['inits'] if not i['ok']] or len(result['inits'])})")
    row(not get("err"), f"tudo roda sem erro {get('err') or ''}")
    e = get("empty") or [[1, 1, True], 1]
    row(get("in0") is True and e[0][:2] == [0, 0] and e[1] == 0, f"cofre vazio: ninguém rouba nada, nada toca ({e})")
    h = get("home") or [[1, 1, True], 1]
    row(get("own") is True and h[0][:2] == [0, 0] and h[1] == 0, f"a dona em casa: nada toca ({h})")
    n = get("enter") or [[0, 0, False], [], 9]
    row(get("in1") is True and n[0] == [who.get("Beto"), 1, True], f"o Beto entra: o terreno diz quem é, e a buzina conta 1 ({n[0]})")
    row(n[1][:6] == ["Ana", True, "Beto", who.get("a"), who.get("Beto"), True], f"a dona recebe o nome, o terreno, a foto e a buzina ({n[1]})")
    row(isinstance(n[2], (int, float)) and n[2] <= 0.6, f"no segundo em que ele entra ({n[2]} s)")
    o = get("once") or [[0, 9, False], 9]
    row(o == [[who.get("Beto"), 1, True], 1], f"parado lá dentro, não toca de novo ({o})")
    g = get("grab") or [[0, 0, False], []]
    row(get("walk") == "livre" and get("steal") is True and get("bag") is True and g[0] == [who.get("Beto"), 2, True] and g[1][2] == "Beto" and g[1][5] is True, f"pega a mala: a buzina toca de novo ({g})")
    row(get("still") == [who.get("Beto"), 2, True], f"com a mala na mão e ainda lá dentro, continua sendo o ladrão ({get('still')})")
    row((get("left") or [1, 0, False])[0] == 0 and (get("left") or [1, 0, False])[2] is True, f"saiu: a foto sai do terreno, e a faixa ainda fica ({get('left')})")
    f = get("off") or [[0, 0, True], True, 99]
    row(f[0][2] is False and f[1] is False and 9 <= f[2] <= 12, f"a casa fechou (10 s neste teste): a faixa desliga ({f})")
    c = get("cap") or [[0, 9, False], []]
    row(get("in2") is True and c[0] == [who.get("Caio"), 2, True] and c[1][2] == "Caio" and c[1][5] is False, f"o Caio entra no mesmo minuto: a faixa com a foto dele, sem buzina ({c})")
    c = get("cap2") or [[0, 9, False], [], False]
    row(get("walk2") == "livre" and c[2] is True and c[0] == [who.get("Caio"), 3, True] and c[1][5] is True, f"e pegar a mala toca: a dela é guardada ({c})")
    c = get("cap3") or [[0, 9, False], []]
    row(get("in3") is True and c[0][:2] == [who.get("Davi"), 3] and c[1][5] is False, f"a quarta do minuto não toca ({c})")
    row(get("gone") == [True, True, True], f"a dona saiu do jogo: o terreno fica limpo, e quem estava lá vai para a rua ({get('gone')})")
    errors = [q["text"][:240] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Home|Plots|Carry|Economy|Invasion|PlotBuilder)\]", q["text"])]
    row(not errors, f"nenhum erro na Saída {errors[:4] if errors else ''}")
    return lines, bad[0]


def client_source(name, plain=casa_cena_check.client_source):
    """O texto de um módulo da tela, com os dublês: o remoto do alarme é o do teste."""
    text = plain(name)
    if name == "PanelKit":
        text = screens_check.swap(text, 'ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Buy") :: RemoteFunction', "_G.Tela.Buy :: any", name)
    if name == "Alarm":
        text = screens_check.swap(text, 'ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Alarm") :: RemoteEvent', "_G.Tela.Alarme :: any", name)
    return text


def screen_script():
    casa_cena_check.CLIENTS = screens_check.with_needs(casa_cena_check.CLIENTS + CLIENTS)
    casa_cena_check.client_source = client_source
    _, game, clients = casa_cena_check.sources()
    shared = [(n, casa_cena_check.slim(t)) for n, t in screens_check.shared_sources()]
    tools = screens_check.PRELUDE
    tools = tools[tools.index("local images = {}"):tools.index("local panels = playerGui.AvenidaPanels")]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(shared),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list(clients),
        "local WANTED = { " + ", ".join(f'"{n}"' for n in casa_cena_check.MODELS) + " }",
        casa_cena_check.stand_ins(), museum_check.HEAD, casa_cena_check.STAGE,
        "local prompts = _G.Tela.ProximityPromptService\nfor _, name in { 'PromptTriggered', 'PromptButtonHoldBegan', 'PromptButtonHoldEnded', 'PromptShown', 'PromptHidden' } do prompts[name] = signal() end\n_G.Tela.ContextActionService = { BindActionAtPriority = function() end, BindAction = function() end, UnbindAction = function() end }\n_G.Tela.Alarme = { OnClientEvent = signal() }",
        casa_cena_check.PALCO, "local AssetIds = require(Shared.AssetIds)\nlocal Locale = require(Shared.Locale)", tools, SCREEN,
    ])


SCREEN = r"""
local H, S = Config.HomeAlarm, Config.Sounds
local FX_, Siren, Alarm, Edge, PanelKit = require(Client.FX), require(Client.HomeSiren), require(Client.Alarm), require(Client.ShopAlarmEdge), require(Client.PanelKit)
local Busy = require(Client.ScreenTurn)
PanelKit.Init(playerGui, function() end)
out.shots = {}
local function shot(name, from) out.shots[name] = { w = view.X, h = view.Y, lang = Locale.Language(), tree = round(dump(from)) } end
local function display(w, h, touch)
	view = Vector2.new(w, h)
	local input = _G.Tela.UserInputService
	input.TouchEnabled, input.KeyboardEnabled, input.MouseEnabled = touch, not touch, not touch
end
local function rig() return FX_.Folder():FindFirstChild("HomeSiren") end
local function sounds(where) -- os sons do alarme num lugar: { nome, volume, tocando, em laço, dentro de quê }
	local list = {}
	for _, d in where:GetDescendants() do
		if d:IsA("Sound") and (d.Name == "HomeHorn" or d.Name == "HomeLow") then table.insert(list, { d.Name, math.floor(d.Volume * 100 + 0.5) / 100, d.Playing, d.Looped, d.Parent.Name, d.SoundId ~= "", d.RollOffMaxDistance }) end
	end
	return list
end
local function all() local list = sounds(Workspace) for _, one in sounds(SoundService) do table.insert(list, one) end return list end
local function rob(i, id) plots[i]:SetAttribute("Robber", id) end
local function horn(i) plots[i]:SetAttribute("Horn", (plots[i]:GetAttribute("Horn") or 0) + 1) end
local function quiet_(i) rob(i, nil) return untilTrue(function() return rig() == nil and #all() == 0 end, H.After + 3) end
local hud = playerGui.AvenidaHud
for i in plots do plots[i]:SetAttribute("Index", i) end
player:SetAttribute("Tutorial", 99)
put(base(2) * CFrame.new(3, FLOOR + standing, 40))
display(812, 375, true)
r.volume = { S.Volume, H.Volume, H.Low, S.MaxDistance }
local shift
Alarm.Start(hud, function(on, height) shift = if on then height else 0 end)
Edge.Start()
task.wait(0.3)

-- 1) a rua: a casa do outro está sendo roubada; o som vem do telhado dela
run("rua", function()
	r.antes = { rig() == nil, #all() }
	rob(2, 77) horn(2)
	r.nasce = untilTrue(function() return rig() ~= nil end, 1)
	task.wait(H.Siren.Rise + 0.2)
	r.buzina = all()
	local m = rig()
	local parts, solid, shadow = 0, 0, 0
	for _, d in m:GetDescendants() do if d:IsA("BasePart") then parts += 1 if d.CanCollide or d.CanTouch or d.CanQuery or not d.Anchored then solid += 1 end if d.CastShadow then shadow += 1 end end end
	local lights, beams = {}, {}
	for _, d in m:GetDescendants() do
		if d:IsA("PointLight") then table.insert(lights, { d.Range, math.floor(d.Brightness * 100) / 100, d.Parent.Name }) end
		if d:IsA("Beam") then table.insert(beams, { d.Width0, d.Width1, d.Attachment0 ~= nil and d.Attachment1 ~= nil, (d.Attachment1.WorldPosition - d.Attachment0.WorldPosition).Magnitude }) end
	end
	r.pecas = { parts, solid, shadow }
	r.luzes, r.fachos = lights, beams
	-- gira e pisca, sem nunca passar de 3 piscadas por segundo
	local low_, high, turn, last_, ups, rising, t0 = 9, 0, 0, m.Mirror.CFrame.LookVector, 0, false, os.clock()
	watch = function()
		local b = m.Lens:FindFirstChildOfClass("PointLight")
		if not b then return end
		if b.Brightness > high then high = b.Brightness end
		low_ = math.min(low_, b.Brightness)
		local up = b.Brightness > H.Siren.Light[2] * 0.6
		if up and not rising then ups += 1 end
		rising = up
		turn += math.deg(math.acos(math.clamp(m.Mirror.CFrame.LookVector:Dot(last_), -1, 1)))
		last_ = m.Mirror.CFrame.LookVector
	end
	task.wait(2)
	watch = nil
	local took = os.clock() - t0
	r.gira = { math.floor(turn / took), math.floor(ups / took * 10) / 10, math.floor(low_ * 10) / 10, math.floor(high * 10) / 10 }
	-- depois da buzina, o toque baixo, enquanto o ladrão está lá
	r.baixo = untilTrue(function() local s = all() return s[1] ~= nil and s[1][1] == "HomeLow" end, 3)
	task.wait(H.Fade + 0.2)
	r.baixo2 = all()
	-- o caso de sempre: ele demora lá dentro mais que os After s da buzina, e sai com o toque baixo no meio
	task.wait(H.After - H.Horn)
	r.ainda = { #all(), rig() ~= nil }
	rob(2, nil)
	task.wait(H.Fade + 0.4)
	r.calou = { #all(), rig() == nil }
	-- entrou e saiu logo: a buzina vai até o fim, a sirene também
	rob(2, 77) horn(2)
	task.wait(0.8)
	rob(2, nil)
	task.wait(1)
	r.rapido = { #all(), rig() ~= nil }
	r.sumiu = untilTrue(function() return rig() == nil and #all() == 0 end, H.After + 2)
	local stop = counter()
	task.wait(1)
	r.parado = stop()
end)

-- 2) dentro da casa roubada (o ladrão): na cara dele, mais baixo que na rua; saiu, o som passa a vir da casa
run("ladrao", function()
	player:SetAttribute("HomeIn", 2)
	rob(2, 1) horn(2)
	untilTrue(function() return #all() > 0 end, 1)
	task.wait(0.1)
	r.dentro = all()
	player:SetAttribute("HomeIn", nil)
	task.wait(0.15)
	r.saiu = all()
	r.fim2 = quiet_(2)
end)

-- 3) a sirene em pé nos telhados de verdade: o pé entra no telhado, o vidro fica em cima, nos quatro níveis
run("telhados", function()
	r.telhados = {}
	r.coroa = {}
	local dispute = Instance.new("Folder") -- quem diz em que telhado a coroa da avenida está (Game/Crown)
	dispute.Name = "Dispute"
	dispute.Parent = game:GetService("ReplicatedStorage")
	game:GetService("Debris"):AddItem(dispute, 200)
	for house = 1, 4 do
		plots[2].Built:Destroy()
		local built = Builder.Build(plots[2], 2, { House = house, Fence = 0, Farm = 1, Pistons = HOUSES[2].Pistons, Vault = 1000, Treadmill = 0 })
		built.Parent = plots[2]
		rob(2, 77) horn(2)
		untilTrue(function() return rig() ~= nil end, 1)
		task.wait(H.Siren.Rise + 0.25)
		local m = rig()
		local base_, ring = m.Base, m.Ring
		-- o ponto mais alto da casa (o modelo por cima dos blocos), só do pedaço perto do meio: sem a chaminé
		local top, who = -1e9, "nada"
		local skin = built:FindFirstChild("Casa" .. house, true)
		for _, d in built:GetDescendants() do
			if d:IsA("BasePart") and d.Transparency < 1 and not d:IsDescendantOf(m) then
				local rel = d.CFrame:PointToObjectSpace(ring.Position)
				if math.abs(rel.X) <= d.Size.X / 2 + 0.1 and math.abs(rel.Z) <= d.Size.Z / 2 + 0.1 then
					local y = d.Position.Y + (math.abs(d.CFrame.RightVector.Y) * d.Size.X + math.abs(d.CFrame.UpVector.Y) * d.Size.Y + math.abs(d.CFrame.LookVector.Y) * d.Size.Z) / 2
					if y > top then top, who = y, d.ClassName .. " " .. d.Name .. " " .. tostring(d.Size) end
				end
			end
		end
		local ends = {}
		for _, one in { base_, ring } do -- cilindros em pé: a altura é o tamanho X
			table.insert(ends, one.Position.Y - one.Size.X / 2)
			table.insert(ends, one.Position.Y + one.Size.X / 2)
		end
		-- e a altura do telhado bem embaixo do aro, por um raio (a caixa de um modelo inteiro inclui o que é mais alto noutro canto)
		local rays = RaycastParams.new()
		rays.FilterType, rays.FilterDescendantsInstances = Enum.RaycastFilterType.Include, { built }
		for _, d in built:GetDescendants() do if d:IsA("BasePart") and d.Transparency < 1 then d.CanQuery = true end end
		task.wait(0.1)
		local hit = Workspace:Raycast(ring.Position + Vector3.new(0, 30, 0), Vector3.new(0, -60, 0), rays)
		table.insert(r.telhados, { house = house, model = skin ~= nil, who = who, y = math.floor(ring.Position.Y * 10) / 10, ray = hit and { math.floor((ends[3] - hit.Position.Y) * 100) / 100, math.floor((hit.Position.Y - ends[1]) * 100) / 100, hit.Instance.Name } or false, top = math.floor((top - ends[1]) * 100) / 100, ring = math.floor((ends[3] - top) * 100) / 100, dome = math.floor((m.Dome.Position.Y - top) * 100) / 100,
			front = m.Mirror ~= nil and (base(2):VectorToObjectSpace((m.Base.Position - built.Door.Position)).Z) })
		-- a coroa pousa nesta casa no meio do alarme: a sirene vai para a frente dela, no telhado. Folga = até o aro (5,28 vezes o tamanho), na altura em que
		-- a cúpula passa do pé da coroa; pé = quanto a beirada de baixo da base entra no telhado; aba = quanto falta para o beiral
		dispute:SetAttribute("Crown", 2)
		untilTrue(function() return rig() ~= nil and rig() ~= m end, 1)
		task.wait(H.Siren.Rise + 0.25)
		local new = rig()
		local anchors, seat = plots[2].Anchors, Config.Crown.Seat[house]
		local place = anchors.CFrame * CFrame.new(anchors.Door.Position.X, seat[1] - Config.CrownLook.Bob[1], anchors.Door.Position.Z + seat[2])
		local gap = math.huge
		for _, name in { "Dome", "Lens", "Ring", "Lip", "Pear" } do
			for _, d in new:GetChildren() do
				if d.Name == name then
					local at, stands = place:PointToObjectSpace(d.Position), name == "Lens" or name == "Ring"
					local radius = if stands then d.Size.Y / 2 else math.max(d.Size.X, d.Size.Y) / 2
					if at.Y + (if stands then d.Size.X / 2 else radius) > 0 then
						local wide = if stands then radius else math.sqrt(math.max(0, radius ^ 2 - math.min(0, at.Y) ^ 2))
						gap = math.min(gap, (at * Vector3.new(1, 0, 1)).Magnitude - wide - 5.28 * seat[3])
					end
				end
			end
		end
		local front = anchors.CFrame:VectorToWorldSpace(Vector3.new(0, 0, 1))
		local edge = Workspace:Raycast(new.Base.Position + front * (new.Base.Size.Y / 2) + Vector3.new(0, 30, 0), Vector3.new(0, -60, 0), rays)
		local lip = Workspace:Raycast(new.Ring.Position + front * (new.Ring.Size.Y / 2 + 0.2) + Vector3.new(0, 30, 0), Vector3.new(0, -60, 0), rays)
		table.insert(r.coroa, { gap = math.floor(math.min(gap, 99) * 100) / 100, foot = edge and math.floor((edge.Position.Y - (new.Base.Position.Y - new.Base.Size.X / 2)) * 100) / 100,
			under = lip and math.floor((new.Ring.Position.Y - lip.Position.Y) * 100) / 100, horns = #all(), rigs = #FX_.Folder():GetChildren() })
		dispute:SetAttribute("Crown", 0)
		rob(2, nil)
		-- a casa nova no meio do alarme: a sirene não fica no telhado velho (o terreno foi refeito: outro Built)
		if house < 4 then r.fimTelhado = (r.fimTelhado or 0) + (if quiet_(2) then 1 else 0) end
	end
	rob(2, 77) horn(2)
	task.wait(H.Siren.Rise + 0.3)
	plots[2].Built:Destroy()
	local built = Builder.Build(plots[2], 2, { House = 1, Fence = 0, Farm = 1, Pistons = HOUSES[2].Pistons, Vault = 1000, Treadmill = 0 })
	built.Parent = plots[2]
	local high, one = rig() and rig().Base.Position.Y, all()
	r.mudou = { untilTrue(function() return rig() ~= nil and rig().Base.Position.Y < (high or 0) - 5 end, 2), math.floor((high or 0) * 10) / 10, rig() and math.floor(rig().Base.Position.Y * 10) / 10, #one, #all() }
	r.fim3 = quiet_(2)
	-- da Pedra em diante a base é o prédio: a sirene pousa em cima da portaria, só a cúpula; a coroa fica lá no alto e não a tira do lugar
	r.portaria = {}
	for _, level in { 4, 10, 30 } do
		plots[2]:SetAttribute("BaseLevel", level)
		plots[2].Built:Destroy()
		local tower = Builder.Build(plots[2], 2, { House = 1, Fence = 0, Farm = level, Pistons = HOUSES[2].Pistons, Vault = 1000, Treadmill = 0 })
		tower.Parent = plots[2]
		rob(2, 77) horn(2)
		untilTrue(function() return rig() ~= nil end, 1)
		task.wait(H.Siren.Rise + 0.25)
		local m = rig()
		local rays = RaycastParams.new()
		rays.FilterType, rays.FilterDescendantsInstances = Enum.RaycastFilterType.Include, { tower }
		local worst, foot = -9, 9 -- (em cinco pontos da beirada do aro: a portaria inteira embaixo dele)
		for _, off in { { 0, 0 }, { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } } do
			local half = m.Ring.Size.Y / 2 * 0.95
			local hit = Workspace:Raycast((plots[2].Anchors.CFrame.Rotation + m.Ring.Position) * Vector3.new(off[1] * half, 30, off[2] * half), Vector3.new(0, -60, 0), rays)
			local y = if hit then hit.Position.Y else -99
			worst, foot = math.max(worst, m.Ring.Position.Y - m.Ring.Size.X / 2 - y), math.min(foot, y - (m.Base.Position.Y - m.Base.Size.X / 2))
		end
		local at = plots[2].Anchors.CFrame:PointToObjectSpace(m.Base.Position)
		dispute:SetAttribute("Crown", 2)
		task.wait(H.Siren.Rise + 0.4)
		local now = rig()
		table.insert(r.portaria, { level, math.floor(foot * 100) / 100, math.floor(worst * 100) / 100, m:FindFirstChild("Lip") ~= nil, now ~= nil and (plots[2].Anchors.CFrame:PointToObjectSpace(now.Base.Position) - at).Magnitude < 0.05, #all() })
		dispute:SetAttribute("Crown", 0)
		rob(2, nil)
		quiet_(2)
	end
	plots[2]:SetAttribute("BaseLevel", nil) -- e o barraco de volta, para as próximas partes
	plots[2].Built:Destroy()
	Builder.Build(plots[2], 2, { House = 1, Fence = 0, Farm = 1, Pistons = HOUSES[2].Pistons, Vault = 1000, Treadmill = 0 }).Parent = plots[2]
	dispute:Destroy()
end)

-- 4) menos movimento: acesa e parada. Gráficos leves: só a peça
run("calma", function()
	player:SetAttribute("LessMotion", true)
	rob(2, 77) horn(2)
	untilTrue(function() return rig() ~= nil end, 1)
	task.wait(0.2)
	local m = rig()
	local function pose() local list = {} for _, d in m:GetDescendants() do if d:IsA("BasePart") then table.insert(list, d.CFrame) elseif d:IsA("PointLight") then table.insert(list, d.Brightness) end end return list end
	local one = pose()
	task.wait(0.5)
	local same = true
	for i, v in pose() do same = same and v == one[i] end
	r.parada = { same, m.Lens:FindFirstChildOfClass("PointLight") ~= nil }
	player:SetAttribute("LessMotion", nil)
	r.fim4 = quiet_(2)
	player:SetAttribute("LowGfx", true)
	rob(2, 77) horn(2)
	untilTrue(function() return rig() ~= nil end, 1)
	task.wait(0.2)
	r.leve = { rig():FindFirstChildWhichIsA("PointLight", true) == nil and rig():FindFirstChildWhichIsA("Beam", true) == nil, #all() }
	player:SetAttribute("LowGfx", nil)
	r.fim5 = quiet_(2)
	-- o "Som de fundo" desligado nos Ajustes: a buzina à metade, e nada do toque baixo
	player:SetAttribute("AmbienceOff", true)
	rob(2, 77) horn(2)
	untilTrue(function() return #all() > 0 end, 1)
	task.wait(0.1)
	r.semFundo = all()
	task.wait(H.Horn + 0.6)
	r.semFundo2 = #all()
	player:SetAttribute("AmbienceOff", nil)
	r.fim6 = quiet_(2)
end)

-- 5) o dono, longe de casa: a faixa com a foto, a beirada, a seta, e o som sem lugar (de qualquer canto da avenida)
run("dono", function()
	put(base(1) * CFrame.new(300, FLOOR + standing, 200))
	rob(1, 77) horn(1)
	task.wait(0.3)
	r.sozinha = { #all(), rig() ~= nil } -- a tela não toca nada antes de o Alarm mandar (ele sabe esperar uma cena)
	_G.Tela.Alarme.OnClientEvent:Fire(true, "Pedro_Ligeiro", 1, { Id = 77, Horn = true })
	task.wait(0.35)
	local banner = hud.AlarmBanner
	r.donoSom = all()
	r.faixa = { banner.Visible, banner.Robbery.Title.Text, banner.Robbery.Who.Text, banner.Robbery.Face.Photo.Image, banner.Size.X.Offset, banner.Size.Y.Offset, shift }
	local gui = playerGui:FindFirstChild("AvenidaAlarmEdge")
	r.beirada = { gui ~= nil and gui.Enabled }
	r.seta = me.HumanoidRootPart:FindFirstChild("AlarmBeam", true) ~= nil and me.HumanoidRootPart:FindFirstChild("AlarmBeam", true).Attachment1:IsDescendantOf(plots[1])
	r.folga = {}
	for _, label in { banner.Robbery.Title, banner.Robbery.Who } do table.insert(r.folga, { label.TextFits, label.AbsoluteSize.X > 0 }) end
	shot("faixa-celular", hud)
	-- chegou em casa: a seta some
	player:SetAttribute("HomeIn", 1)
	task.wait(0.1)
	r.emCasa = me.HumanoidRootPart:FindFirstChild("AlarmBeam", true) == nil
	player:SetAttribute("HomeIn", nil)
	task.wait(0.1)
	r.volta = me.HumanoidRootPart:FindFirstChild("AlarmBeam", true) ~= nil
	rob(1, nil)
	local left = os.clock()
	r.apagou = untilTrue(function() return gui.Enabled == false end, 3) and math.floor((os.clock() - left) * 10) / 10 -- até 1 s de tolerância, e some aos poucos
	_G.Tela.Alarme.OnClientEvent:Fire(false)
	task.wait(0.1)
	r.acabou = { banner.Visible, shift }
	r.fim7 = quiet_(1)
	-- a porta sendo mexida, sem ninguém lá dentro: a faixa de sempre
	_G.Tela.Alarme.OnClientEvent:Fire(true, "Pedro_Ligeiro", 1)
	task.wait(0.2)
	r.deSempre = { banner.Visible, banner:FindFirstChild("Robbery") == nil, banner:FindFirstChildOfClass("TextLabel").Text, banner.Size.X.Offset, #all() }
	_G.Tela.Alarme.OnClientEvent:Fire(false)
end)

-- 6) no meio de uma cena do dono nada aparece nem toca; acabou e o ladrão continua lá: agora sim
run("cena", function()
	local real, busy = Busy.Busy, true
	Busy.Busy = function() return { Cinema = busy } end
	rob(1, 77) horn(1)
	_G.Tela.Alarme.OnClientEvent:Fire(true, "Pedro_Ligeiro", 1, { Id = 77, Horn = true })
	task.wait(1.2)
	r.naCena = { hud.AlarmBanner.Visible, #all(), Alarm.IsActive() }
	busy = false
	r.depois = untilTrue(function() return hud.AlarmBanner.Visible and #all() > 0 end, 1.5)
	Busy.Busy = real
	_G.Tela.Alarme.OnClientEvent:Fire(false)
	r.fim8 = quiet_(1)
end)
beat:Disconnect()
return answer_(out)
"""


def check_screen(result):
    lines, bad, row = rows("tela")
    get = result["r"].get
    errs = {k: v for k, v in result["r"].items() if k.startswith("erro_")}
    row(not errs, f"tudo roda sem erro {errs or ''}")
    volume, horn, low, far = get("volume") or [0, {}, {}, 0]

    def near(a, b):
        return isinstance(a, (int, float)) and abs(a - b) < 0.02

    row(get("antes") == [True, 0] and get("nasce") is True, f"sem roubo não há nada; com ele, a sirene sobe ({get('antes')}, {get('nasce')})")
    b = (get("buzina") or [[None] * 7])
    row(len(b) == 1 and b[0][0] == "HomeHorn" and near(b[0][1], volume * horn["Near"]) and b[0][2:4] == [True, False] and b[0][4] == "Anchors" and b[0][5] is True and b[0][6] == far, f"na rua a buzina vem da casa ({b})")
    p = get("pecas") or [0, 9, 9]
    row(12 <= p[0] <= 24 and p[1] == 0, f"a sirene são {p[0]} peças, e nenhuma segura ninguém ({p})")
    row([x[2] for x in get("luzes") or []].count("DoorGlow") == 1 and len(get("luzes") or []) == 2 and len(get("fachos") or []) == 2 and all(x[2] is True and near(x[3], x[3]) for x in get("fachos")), f"duas luzes (o farol e a frente da casa) e dois fachos ({get('luzes')}, {get('fachos')})")
    g = get("gira") or [0, 9, 9, 0]
    row(200 <= g[0] <= 380 and 0.9 <= g[1] <= 3 and g[2] < 1 and g[3] > 2.5, f"gira {g[0]} graus por segundo e pisca {g[1]} vezes por segundo, de {g[2]} a {g[3]}")
    q = get("baixo2") or [[None] * 7]
    row(get("baixo") is True and len(q) == 1 and q[0][0] == "HomeLow" and near(q[0][1], volume * low["Near"] * 0.8) or (len(q) == 1 and near(q[0][1], volume * low["Near"])), f"depois da buzina, o toque baixo ({q})")
    row(get("ainda") == [1, True] and get("calou") == [0, True], f"o ladrão demorou e saiu: o toque e a sirene acabam ({get('ainda')}, {get('calou')})")
    row(get("rapido") == [1, True] and get("sumiu") is True and get("parado") in ({}, []), f"entrou e saiu logo: a buzina vai até o fim, e depois nada fica rodando ({get('rapido')}, {get('sumiu')}, {get('parado')})")
    d = get("dentro") or [[None] * 7]
    row(len(d) == 1 and near(d[0][1], volume * horn["Inside"]) and d[0][4] == "SoundService", f"o ladrão escuta na cara, mais baixo que na rua ({d})")
    d = get("saiu") or [[None] * 7]
    row(len(d) == 1 and d[0][4] == "Anchors" and get("fim2") is True, f"saiu da casa: o mesmo som passa a vir dela ({d})")
    t = get("telhados") or []
    row(len(t) == 4 and all(x["model"] for x in t), f"os quatro telhados são os modelos de verdade ({[x.get('model') for x in t]})")
    row(len(t) == 4 and all(x["ray"] and x["ray"][1] >= 0.3 for x in t), f"o pé da sirene entra no telhado ({[x['ray'] for x in t]} studs)")
    row(len(t) == 4 and all(x["ray"] and -0.2 <= x["ray"][0] <= 1.2 and x["dome"] > 1 for x in t), f"e o aro e o vidro ficam em cima dele, sem voar ({[(x['ray'] and x['ray'][0], x['dome'], x['who'], x['y']) for x in t]})")
    c = get("coroa") or []
    row(len(c) == 4 and all(x["gap"] > 0.2 for x in c), f"com a coroa em cima da casa, a sirene nasce na frente dela, sem entrar no aro (folga de {[x['gap'] for x in c]} studs)")
    row(len(c) == 4 and all((x.get("foot") or -9) > 0.1 and (x.get("under") or 9) < 3 and x["horns"] == 1 for x in c), f"e continua plantada no telhado, com um som só ({c})")
    p = get("portaria") or []
    row(len(p) == 3 and all(x[1] > 0.05 and 0 <= x[2] < 1.5 and x[3] is False and x[4] is True and x[5] == 1 for x in p), f"no prédio (níveis 4, 10 e 30) ela pousa em cima da portaria, sem sobrar da beirada nem as cornetas no ar, com a coroa ou sem ({p})")
    m = get("mudou") or [False, 0, 0, 0, 0]
    row(m[0] is True and m[3:] == [1, 1] and get("fim3") is True, f"comprou casa nova no meio: a sirene vai para o telhado novo e a buzina segue ({m})")
    row(get("parada") == [True, True] and get("fim4") is True, f"menos movimento: acesa e parada ({get('parada')})")
    row(get("leve") == [True, 1] and get("fim5") is True, f"gráficos leves: só a peça e o som ({get('leve')})")
    s = get("semFundo") or [[None] * 7]
    row(len(s) == 1 and near(s[0][1], volume * horn["Near"] * 0.5) and get("semFundo2") == 0 and get("fim6") is True, f"som de fundo desligado: a buzina à metade, sem o toque baixo ({s}, {get('semFundo2')})")
    row(get("sozinha") == [0, True], f"a tela do dono não toca nada sozinha: quem manda é o Alarm ({get('sozinha')})")
    d = get("donoSom") or [[None] * 7]
    row(len(d) == 1 and d[0][0] == "HomeHorn" and near(d[0][1], volume * horn["Owner"]) and d[0][4] == "SoundService", f"o dono escuta de qualquer lugar da avenida ({d})")
    f = get("faixa") or [None] * 7
    row(f[:3] == [True, "ESTÃO ROUBANDO SUA CASA!", "É Pedro_Ligeiro! Corre para casa!"] and "id=77" in str(f[3]), f"a faixa, com o nome e a foto de quem é ({f})")
    row(f[4:] == [560, 70, 78], f"os outros avisos descem a altura dela ({f[4:]})")
    row(all(x[0] is True for x in get("folga") or [[False]]), f"os dois textos cabem no celular ({get('folga')})")
    row(get("beirada") == [True] and get("seta") is True, f"a beirada vermelha acende, e a seta vai até a casa ({get('beirada')}, {get('seta')})")
    row(get("emCasa") is True and get("volta") is True, f"dentro de casa a seta some; na rua ela volta ({get('emCasa')}, {get('volta')})")
    row(isinstance(get("apagou"), (int, float)) and get("apagou") is not False and get("acabou") == [False, 0] and get("fim7") is True, f"o ladrão saiu e o servidor desligou: apaga tudo ({get('apagou')}, {get('acabou')})")
    o = get("deSempre") or [None] * 5
    row(o[:2] == [True, True] and o[2] == "Pedro_Ligeiro está invadindo sua casa!" and o[3:] == [520, 0], f"só mexendo na porta: a faixa de sempre, sem buzina ({o})")
    row(get("naCena") == [False, 0, False] and get("depois") is True and get("fim8") is True, f"no meio de uma cena não aparece nem toca; acabou, toca ({get('naCena')}, {get('depois')})")
    errors = [q["text"][:240] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(HomeSiren|Alarm|ShopAlarmEdge|FX)\]", q["text"])]
    row(not errors, f"nenhum erro na Saída {errors[:4] if errors else ''}")
    return lines, bad[0]


def main():
    parts = [("do servidor", server_script, check_server, "--servidor"), ("da tela", screen_script, check_screen, "--tela")]
    only = [p for p in parts if p[3] in sys.argv] or parts
    if "--script" in sys.argv:
        for _, script, _, _ in only:
            print(script())
        return 0
    lines, bad = [], 0
    for name, script, judge, _ in only:
        one = game_check.run_one(name, script(), "240s")
        if one is None:
            return 1
        if "--dump" in sys.argv:
            with open(sys.argv[sys.argv.index("--dump") + 1] + ("" if one.get("shots") else ".servidor"), "w", encoding="utf-8") as f:
                json.dump(one, f, ensure_ascii=False)
        more, worse = judge(one)
        lines, bad = lines + more, bad + worse
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
