#!/usr/bin/env python3
"""
Confere a VINGANÇA (Config.Revenge) e a NOTA RÁPIDA (Config.UI.Rate) num servidor do Roblox de verdade (Open Cloud, Luau Execution), em duas corridas.

    python3 avenida/tools/smoke/vinganca_check.py                  # as duas
    python3 avenida/tools/smoke/vinganca_check.py --servidor       # invasões de verdade: Invasion, Carry, Revenge, Home, Plots e Economy
    python3 avenida/tools/smoke/vinganca_check.py --tela           # o cartaz, o portão, o carimbo no malote, a entrada, o mural, a entrega e a nota
    python3 avenida/tools/smoke/vinganca_check.py --dump <a.json>  # também grava a árvore das telas, para o estudo de composição
    python3 avenida/tools/smoke/vinganca_check.py --script         # só escreve os scripts

O jogador é uma tabela e o Data é um gravador: nenhum DataStore é tocado. Não exercitado: como fica na tela, o som, a rede entre a tela e o servidor
e um celular de verdade.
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

EXTRA_SYSTEMS = ("Revenge",)
CLIENTS = ("RevengeFX", "DeliveryCard", "PhonePanel", "RouteGuide", "Wayfinder", "RateCard", "FeedbackPanel", "StoreOffer")


def server_script():
    casa_check.WANTED = casa_check.WANTED + tuple(s for s in EXTRA_SYSTEMS if s not in casa_check.WANTED)
    names = ", ".join(json.dumps(s) for s in casa_check.systems())
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(casa_check.game_sources()),
        f"local SYSTEMS = {{ {names} }}",
        casa_check.HOOK, game_check.default_data(), casa_check.HEAD, casa_check.BODY, SERVER, casa_check.TAIL,
    ])


SERVER = r"""
	machines() scenes()
	local V, Formulas = Config.Revenge, require(Shared.Formulas)
	local sent, got, asked = {}, {}, {}
	Registry.Remotes.State = { FireClient = function(_, who, snapshot) sent[who] = snapshot end }
	Registry.Remotes.Event = { FireClient = function(_, who, kind, data) if kind == "Delivered" then got[who.Name] = data elseif kind == "Wanted" then table.insert(asked, { who = who.Name, data = data }) end end }
	local ana, beto, caio = fake("Ana", { House = 1, Farm = 6 }), fake("Beto", { House = 1, Farm = 6 }), fake("Caio", { House = 1, Farm = 1 })
	local a, b, c = Plots.Assign(ana), Plots.Assign(beto), Plots.Assign(caio)
	for _, p in { ana, beto, caio } do p.profile.CanSave, p.profile.Final, p.profile.Data.Vault = true, false, 500 end
	r.farm = Formulas.FarmIncome(6)
	Inv.OpenFor, Inv.ProtectAfterSteal = 7, 2 -- só neste teste: a casa roubada fecha e volta a valer logo
	local function shielded(p) return p.profile.Data.ProtectedUntil > Workspace:GetServerTimeNow() end
	-- a casa pronta para outra invasão: a de antes fechou (cada um rouba uma vez por abertura), e a proteção de depois do roubo passou
	local function fill(p, robbed)
		if robbed then waitFor(function() return shielded(p) end, Inv.OpenFor + 4) end
		waitFor(function() return not shielded(p) end, 16)
		p.profile.Data.Vault = 500
		task.wait(0.4)
	end
	local function raid(p, i) -- entra na casa sem pistão, vai até o cofre e segura
		if not goIn(p, i, "RaidPrompt") then return "não entrou" end
		local stuck = walk(p, hallOf(i), { 0, -35.4 })
		if stuck then return stuck end
		task.wait(0.3)
		press(p, vaultPrompt(i, "StealPrompt"))
		return Carry.IsCarrying(p)
	end
	local function bring(p, i)
		walk(p, hallOf(Home.InsideOf(p) or i), { 0, -1.3 })
		waitFor(function() return p.attrs.HomeIn == nil end, 3)
		task.wait(0.4)
		if Carry.Get(p) then Carry.Get(p).PickedAt -= 120 end
		pivot(p, baseOf(i) * CFrame.new(0, 0.6 + standing(p), 24))
		return waitFor(function() return not Carry.IsCarrying(p) end, 4)
	end
	local function out(p) walk(p, hallOf(Home.InsideOf(p) or 1), { 0, -1.3 }) waitFor(function() return p.attrs.HomeIn == nil end, 3) task.wait(0.5) end
	local function marks(p) local list = {} for _, one in (p.profile.Data.Revenge or { List = {} }).List do table.insert(list, one.Name .. " " .. math.floor(one.Took)) end return table.concat(list, ", ") end

	-- 1) o Beto invade a Ana: ela fica com o nome dele no save, o cartaz sai, e o aviso chega a ele depois
	r.raid1 = raid(beto, a)
	local bag = Carry.Get(beto)
	r.stole = { bag and bag.Amount, bag and bag.Revenge == nil, beto.Character:GetAttribute("Juros") == nil }
	r.marked = { marks(ana), #asked, asked[1] and asked[1].who, asked[1] and asked[1].data.id == beto.UserId, asked[1] and asked[1].data.took, asked[1] and asked[1].data.count }
	r.state = sent[ana] and sent[ana].Revenge
	r.warned = { noted("Beto REVENGE_WARN") }
	r.home1 = bring(beto, b)
	r.plain = { got.Beto and got.Beto.amount, got.Beto and got.Beto.revenge == nil }
	task.wait(3)
	r.warned[2] = noted("Beto REVENGE_WARN")

	-- 2) a Ana invade de volta: o normal no malote e o extra à parte. A polícia pega: perde os dois, e a marca continua
	fill(beto)
	r.raid2 = raid(ana, b)
	bag = Carry.Get(ana)
	r.extra = bag and { bag.Amount, bag.Revenge and bag.Revenge.Extra, bag.Revenge and bag.Revenge.For == ana.UserId, bag.Revenge and bag.Revenge.Id == beto.UserId, ana.Character:GetAttribute("Juros") }
	out(ana)
	local purse = ana.profile.Data.Wallet
	Carry.Drop(ana, "police")
	task.wait(0.3)
	r.police = { Carry.IsCarrying(ana), math.floor(ana.profile.Data.Wallet - purse), marks(ana), ana.Character:GetAttribute("Juros") == nil, Plots.Models()[b]:GetAttribute("Juros") == nil }

	-- 3) de novo: ela cai na rua, o Caio pega o malote dela: leva só o normal, sem carimbo
	Inv.ProtectAfterSteal = 12
	waitFor(function() return shielded(beto) end, Inv.OpenFor + 4)
	r.shut = { shielded(beto), raid(ana, b) == false, shielded(beto), marks(ana) } -- a proteção depois do roubo vale para a vingança também
	Inv.ProtectAfterSteal = 2
	out(ana)
	fill(beto, true)
	r.raid3 = raid(ana, b)
	out(ana)
	task.wait(0.3)
	r.fell = { Carry.IsCarrying(ana), Carry.Get(ana) and Carry.Get(ana).Amount }
	Carry.Drop(ana, "knocked")
	waitFor(function() return bagOnFloor("invasion") ~= nil end, 2)
	bag = bagOnFloor("invasion")
	pivot(caio, CFrame.new(bag:GetPivot().Position + Vector3.new(0, 2.6, 2)))
	press(caio, bag:FindFirstChildWhichIsA("ProximityPrompt", true))
	r.other = { Carry.IsCarrying(caio), caio.Character:GetAttribute("Juros") == nil }
	purse = caio.profile.Data.Wallet
	Carry.Get(caio).PickedAt -= 120
	pivot(caio, baseOf(c) * CFrame.new(0, 0.6 + standing(caio), 24))
	waitFor(function() return not Carry.IsCarrying(caio) end, 4)
	r.other[3], r.other[4] = math.floor(caio.profile.Data.Wallet - purse), marks(ana)
	r.other[5] = require(Shared.LevelRules).Stolen(r.fell[2] or 0, 6, 1) -- o normal para ele: o malote vale na escala da base de quem ENTREGA (a dele é nível 1; a roubada, 6)

	-- 4) agora sim: em casa, o normal mais a metade, uma vez só; o carimbo no portão do Beto, e ele sai da lista
	fill(beto, true)
	r.raid4 = raid(ana, b)
	bag = Carry.Get(ana)
	r.last = bag and { bag.Amount, bag.Revenge and bag.Revenge.Extra }
	local record = bag
	purse = ana.profile.Data.Wallet
	r.home4 = bring(ana, a)
	r.paid = { math.floor(ana.profile.Data.Wallet - purse), got.Ana and got.Ana.amount, got.Ana and got.Ana.revenge, marks(ana), ana.profile.Data.Revenge.Count, ana.profile.Data.Revenge.Today }
	r.done = record and record.Revenge and record.Revenge.Done
	local seal = Plots.Models()[b]:GetAttribute("Juros")
	r.seal = { seal, seal and require(Shared.RevengeRules).Sealed(seal, Workspace:GetServerTimeNow() + V.GateStay - 5), seal and require(Shared.RevengeRules).Sealed(seal, Workspace:GetServerTimeNow() + V.GateStay + 5) }
	r.again = Registry.Revenge.OnDelivered(ana, record) == nil

	-- 5) o mesmo dia: ele rouba de novo e ela volta lá. A marca existe, mas não promete nem paga
	fill(ana, true)
	local calls = #asked
	r.raid5 = raid(beto, a)
	bring(beto, b)
	r.quiet = { #asked - calls, marks(ana), sent[ana].Revenge.List[1] and sent[ana].Revenge.List[1].From > os.time() }
	fill(beto, true)
	r.raid6 = raid(ana, b)
	bag = Carry.Get(ana)
	r.sameDay = { bag and bag.Amount, bag and bag.Revenge == nil }
	purse = ana.profile.Data.Wallet
	bring(ana, a)
	r.sameDay[3] = math.floor(ana.profile.Data.Wallet - purse)
	-- 6) saiu do servidor: o portão da base dele fica limpo, e a marca dela continua no save
	Registry.Revenge.OnPlayerRemoving(beto)
	r.left = { Plots.Models()[b]:GetAttribute("Juros") == nil, marks(ana) }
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
    took = (get("stole") or [0])[0] or 0
    row(get("raid1") is True and took > 0 and get("stole")[1:] == [True, True], f"o Beto leva ${took} do cofre da Ana: malote comum, sem carimbo ({get('raid1')}, {get('stole')})")
    row(get("marked") == [f"Beto {took}", 1, "Ana", True, took, 0], f"a Ana fica com o nome dele no save, e o cartaz vai para a tela dela ({get('marked')})")
    s = (get("state") or {}).get("List") or [{}]
    row(s[0].get("Name") == "Beto" and s[0].get("Took") == took, f"a marca chega no State na mesma hora ({get('state')})")
    row(get("warned") == [False, True], f"o Beto só é avisado depois: FULANO QUER VINGANÇA! ({get('warned')})")
    row(get("home1") is True and get("plain") == [took, True], f"a entrega dele paga o normal ({get('plain')})")
    x = get("extra") or [0, 0]
    row(get("raid2") is True and x[1] == min(x[0] // 2, took, 8 * (get("farm") or 0)) and x[2:] == [True, True, 1], f"a Ana invade de volta: ${x[0]} no malote e metade à parte, ${x[1]}, com o carimbo de madeira ({get('raid2')}, {x})")
    row(get("police") == [False, 0, f"Beto {took}", True, True], f"a polícia pegou: não entra nada, e a marca continua ({get('police')})")
    row(get("shut") == [True, True, True, f"Beto {took}"], f"a proteção de depois do roubo vale para a vingança também ({get('shut')})")
    f, o = get("fell") or [False, 0], get("other") or [0] * 5
    row(get("raid3") is True and f[0] is True and o[:4] == [True, True, o[4], f"Beto {took}"] and 0 < o[4] < f[1], f"o malote dela nas costas do Caio vale só o normal, e a marca continua ({get('raid3')}, {f}, {o})")
    p, t = get("paid") or [0] * 6, get("last") or [0, 0]
    row(get("raid4") is True and t[1] > 0 and p[0] == t[0] + t[1] and p[1] == t[0], f"em casa: ${t[0]} do malote mais ${t[1]} de juros ({get('raid4')}, {p[:2]})")
    row((p[2] or {}).get("Extra") == t[1] and (p[2] or {}).get("New") is True and (p[2] or {}).get("Name") == "Beto" and get("done") is True, f"o aviso da entrega leva a linha da vingança ({p[2]})")
    row(p[3] == "" and p[4:] == [1, 1], f"ele sai da lista, e a conta anda ({p[3:]})")
    e = get("seal") or [None] * 3
    row(bool(e[0]) and e[1] == 1 and len(e) < 3, f"o carimbo fica 10 minutos no portão dele ({e})")
    row(get("again") is True, "o mesmo malote não paga duas vezes")
    q = get("quiet") or [1, "", False]
    row(get("raid5") is True and q[0] == 0 and q[1].startswith("Beto ") and q[2] is True, f"no mesmo dia ele rouba de novo: a marca fica, sem promessa na tela ({get('raid5')}, {get('quiet')})")
    y = get("sameDay") or [0, False, 1]
    row(get("raid6") is True and y[0] > 0 and y[1] is True and y[2] == y[0], f"e invadir ele de novo hoje paga só o normal ({get('raid6')}, {get('sameDay')})")
    row(get("left") == [True, q[1]], f"ele saiu: o portão fica limpo para o próximo dono, e a marca continua no save ({get('left')})")
    errors = [q["text"][:240] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Home|Plots|Revenge|Carry|Economy|Invasion|PlotBuilder)\]", q["text"])]
    row(not errors, f"nenhum erro na Saída {errors[:4] if errors else ''}")
    return lines, bad[0]


def client_source(name, plain=casa_cena_check.client_source):
    """O texto de um módulo da tela, com os dublês: os remotos da vingança e da nota são os do teste."""
    text = plain(name)
    if name == "PanelKit":
        text = screens_check.swap(text, 'ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Buy") :: RemoteFunction', "_G.Tela.Buy :: any", name)
    if name in ("RevengeFX", "RateCard"):
        text = text.replace('ReplicatedStorage:WaitForChild("Remotes")', "_G.Tela.Remotes")
    return text


def screen_script():
    names = tuple(n for n in CLIENTS if os.path.exists(os.path.join(screens_check.CLIENT, n + ".luau")))
    casa_cena_check.CLIENTS = screens_check.with_needs(casa_cena_check.CLIENTS + names)
    casa_cena_check.client_source = client_source
    _, game, clients = casa_cena_check.sources()
    shared = [(n, casa_cena_check.slim(t)) for n, t in screens_check.shared_sources()]
    tools = screens_check.PRELUDE
    tools = tools[tools.index("local images = {}"):tools.index("local panels = playerGui.AvenidaPanels")]
    tools = screens_check.swap(tools, 'local model = o:FindFirstChildOfClass("Model")', 'local model = o:FindFirstChildWhichIsA("Model")', "PRELUDE")  # o retrato mora num WorldModel
    tools = screens_check.swap(tools, "n.color, n.w, n.mode, n.on = hex(o.Color), o.Thickness, o.ApplyStrokeMode.Name,", "n.color, n.w, n.mode, n.alpha, n.on = hex(o.Color), o.Thickness, o.ApplyStrokeMode.Name, 1 - o.Transparency,", "PRELUDE")  # a marca de café é um anel quase invisível
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(shared),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list(clients),
        "local WANTED = { " + ", ".join(f'"{n}"' for n in casa_cena_check.MODELS) + " }",
        casa_cena_check.stand_ins(), museum_check.HEAD, casa_cena_check.STAGE,
        "local prompts = _G.Tela.ProximityPromptService\nfor _, name in { 'PromptTriggered', 'PromptButtonHoldBegan', 'PromptButtonHoldEnded', 'PromptShown', 'PromptHidden' } do prompts[name] = signal() end\n_G.Tela.ContextActionService = { BindActionAtPriority = function() end, BindAction = function() end, UnbindAction = function() end }",
        "local remotes = {} for _, name in { 'State', 'Event', 'Notify', 'Rate' } do remotes[name] = { OnClientEvent = signal(), FireServer = function(_, ...) table.insert(remotes.sent, { name, ... }) end } end remotes.sent = {}\n_G.Tela.Remotes = { WaitForChild = function(_, name) return remotes[name] end, FindFirstChild = function(_, name) return remotes[name] end }",
        casa_cena_check.PALCO, "local AssetIds = require(Shared.AssetIds)\nlocal Locale = require(Shared.Locale)", tools, SCREEN,
    ])


SCREEN = r"""
local V, LOOK = Config.Revenge, Config.RevengeLook
local PanelKit, RouteGuide = require(Client.PanelKit), require(Client.RouteGuide)
local FX_, World, Revenge, Phone, Card = require(Client.FX), require(Client.RevengeWorld), require(Client.RevengeFX), require(Client.PhonePanel), require(Client.DeliveryCard)
local BodyAnim = require(Client.BodyAnim)
PanelKit.Init(playerGui, function() end)
out.shots = {}
local function now() return Workspace:GetServerTimeNow() end
local function shot(name, from) out.shots[name] = { w = view.X, h = view.Y, lang = Locale.Language(), tree = round(dump(from)) } end
local function display(w, h, touch) -- o tamanho da tela, e se é de toque (o celular) ou não (o computador)
	view = Vector2.new(w, h)
	local input = _G.Tela.UserInputService
	input.TouchEnabled, input.KeyboardEnabled, input.MouseEnabled = touch, not touch, not touch
end
local function sheet(name, part) -- a folha escrita de uma peça do mundo, do tamanho dela em pixels
	out.shots[name] = { w = part.Size.X * part.Paint.PixelsPerStud, h = part.Size.Y * part.Paint.PixelsPerStud, lang = Locale.Language(), tree = round(dump(part.Paint)) }
end
local function hard(folder) local n, bad_ = 0, 0 for _, d in folder:GetDescendants() do if d:IsA("BasePart") then n += 1 if d.CanCollide or d.CanTouch or d.CanQuery then bad_ += 1 end end end return { n, bad_ } end
for i in plots do plots[i]:SetAttribute("Index", i) end
plots[1]:SetAttribute("OwnerName", "Ana") plots[2]:SetAttribute("OwnerName", "Mr Binho")
player:SetAttribute("Tutorial", 99)
friend.Character:PivotTo(base(2) * CFrame.new(3, FLOOR + standing, 26))
local function put_(over) -- o State: o Mr Binho roubou a pessoa agora há pouco
	local one = { Id = 2, Name = "Mr Binho", Took = 3400, Until = now() + 86000, From = now() - 10 }
	for k, v in over or {} do one[k] = v end
	remotes.State.OnClientEvent:Fire({ Revenge = { Count = 3, List = { one } } })
	task.wait(LOOK.Every * 2 + 0.1)
end
local function front(i, x, y, z) -- a câmera na rua, na frente do portão da base i
	local gate = plots[i].Anchors.Gate.WorldCFrame
	put(gate * CFrame.new(x or 0, standing + 0.3, z or 22) * CFrame.Angles(0, 0, 0))
	camera.CFrame = CFrame.lookAt((gate * CFrame.new(x or 0, y or 6, (z or 22) + 12)).Position, (gate * CFrame.new(0, 4, 0)).Position)
	task.wait(LOOK.Every * 2 + 0.1)
end
local function folderOf(name) return FX_.Folder():FindFirstChild(name) end
task.spawn(Revenge.Start)
task.wait(0.2)

-- 1) sem marca, nada no mundo; o cartaz espera a TV velha sair e a tela ficar livre
run("cartaz", function()
	front(2)
	r.limpo = folderOf("RevengePoster") == nil and playerGui:FindFirstChild("SceneWanted") == nil and RouteGuide.Marked() == nil
	local tv = Instance.new("ScreenGui")
	tv.Name, tv.Parent = "SceneVaultCam", playerGui
	local data = { id = 2, name = "Mr Binho", took = 3400, count = 3 }
	task.spawn(function() remotes.Event.OnClientEvent:Fire("Wanted", data) end)
	task.wait(0.9)
	r.espera = playerGui:FindFirstChild("SceneWanted") == nil
	tv:Destroy()
	r.caiu = untilTrue(function() return playerGui:FindFirstChild("SceneWanted") ~= nil end, 1)
	local gui, t0 = playerGui.SceneWanted, os.clock()
	local board = gui.Board
	r.cai = { board.Position.Y.Scale < 0, board.Nail1.Visible, board.Nail2.Visible }
	task.wait(1.1)
	r.pregado = { math.abs(board.Position.Y.Scale - 0.5) < 0.01, board.Nail1.Visible, board.Nail2.Visible, math.abs(board.Rotation - LOOK.Card.Tilt) < 1.2 }
	r.textos = { board.Paper.Title.Text, board.Paper.Who.Text, board.Paper.Took.Text, board.Paper.Pays.Text, board.Paper.Next.Text, board.Paper.Extra.Text.Text }
	r.retrato = board.Paper.Photo.Portrait.ClassName
	r.botao = board:FindFirstChild("Go") ~= nil
	shot("cartaz-celular", gui)
	r.sai = { untilTrue(function() return playerGui:FindFirstChild("SceneWanted") == nil end, 4), math.floor((os.clock() - t0) * 10) / 10 }
	r.sobra = playerGui:FindFirstChild("SceneWanted") == nil
end)
-- 2) um toque fora fecha; no cartaz não; o botão marca a rota até o portão dele
run("toque", function()
	local data = { id = 2, name = "Mr Binho", took = 3400, count = 4 }
	local function touch(x, y) _G.Tela.UserInputService.InputBegan:Fire({ UserInputType = Enum.UserInputType.Touch, KeyCode = Enum.KeyCode.Unknown, Position = Vector3.new(x, y, 0) }) end
	Revenge.Show(data)
	r.dois = Revenge.Show(data) -- um de cada vez
	touch(-9000, -9000)
	r.cedo = playerGui.SceneWanted.Board.Paper.Next.Text
	task.wait(LOOK.Card.Grace + 0.1)
	r.aberto = untilTrue(function() return playerGui:FindFirstChild("SceneWanted") ~= nil end, 0.1)
	local board = playerGui.SceneWanted.Board
	touch(board.AbsolutePosition.X + board.AbsoluteSize.X / 2, board.AbsolutePosition.Y + board.AbsoluteSize.Y / 2)
	task.wait(0.05)
	r.dentro = board.AbsoluteSize.X > 0 and playerGui:FindFirstChild("SceneWanted") ~= nil
	touch(-9000, -9000)
	r.fora = untilTrue(function() return playerGui:FindFirstChild("SceneWanted") == nil end, 0.6)
	put_()
	Revenge.Show(data)
	press[playerGui.SceneWanted.Board.Go]()
	r.rota = { RouteGuide.Marked(), RouteGuide.Name("Plot2"), Wayfinder.Find("Plot2") == plots[2].Anchors.Gate }
	task.wait(0.6)
	r.rota[4] = RouteGuide.Marked()
	-- ele saiu do servidor: o cartaz sem botão, e a rota se apaga
	plots[2]:SetAttribute("Owner", nil)
	task.wait(LOOK.Every * 2 + 0.1)
	r.rota[5] = RouteGuide.Marked() == nil
	Revenge.Show({ id = 77, name = "Quem saiu", took = 10, count = 60 })
	board = playerGui.SceneWanted.Board
	r.semBase = { board:FindFirstChild("Go") == nil, board.Paper.Photo.Portrait.ClassName, board.Paper:FindFirstChild("Next") == nil }
	Revenge.Close()
	r.fechou = playerGui:FindFirstChild("SceneWanted") == nil
	plots[2]:SetAttribute("Owner", 2)
	-- ocupado: com malote ele espera a vez, e com menos movimento aparece parado
	me:SetAttribute("Carrying", 50)
	task.spawn(function() remotes.Event.OnClientEvent:Fire("Wanted", data) end)
	task.wait(1)
	r.ocupado = playerGui:FindFirstChild("SceneWanted") == nil
	me:SetAttribute("Carrying", nil)
	r.livre = untilTrue(function() return playerGui:FindFirstChild("SceneWanted") ~= nil end, 1)
	Revenge.Close()
	player:SetAttribute("LessMotion", true)
	Revenge.Show(data)
	r.calmo = { playerGui.SceneWanted.Board.Position.Y.Scale == 0.5, playerGui.SceneWanted.Board.Nail2.Visible }
	Revenge.Close()
	player:SetAttribute("LessMotion", nil)
	display(1280, 720, false)
	Revenge.Show(data)
	task.wait(1.1)
	shot("cartaz-pc", playerGui.SceneWanted)
	Revenge.Close()
	display(812, 375, true)
end)
-- 3) o portão do marcado: o papel pregado, só para quem quer vingança; e a marca, para todos. Nos quatro níveis de cerca
run("portao", function()
	put_()
	front(2)
	local poster = folderOf("RevengePoster")
	r.papel = poster and hard(poster)
	local gate = plots[2].Anchors.Gate.WorldCFrame
	r.niveis = {}
	for level, ore in require(Shared.LevelBook).Ores do -- o muro de cada minério
		plots[2].Built:Destroy()
		local built = Builder.Build(plots[2], 2, { House = 2, Fence = level, Farm = ore.From, Pistons = HOUSES[2].Pistons, Vault = 1000, Treadmill = 0 })
		built.Parent = plots[2]
		plots[2]:SetAttribute("Juros", "3|" .. math.floor(now() + 600))
		task.wait(LOOK.Every * 2 + 0.1)
		poster = folderOf("RevengePoster")
		local seal = folderOf("RevengeSeal")
		local a = poster and gate:ToObjectSpace(poster.Pane.CFrame)
		local b = seal and gate:ToObjectSpace(seal.Pane.CFrame)
		-- o papel encosta em alguma coisa da cerca? E ninguém tapa a frente dele (de 0,3 a 6 studs para a rua)
		local params = OverlapParams.new()
		params.FilterType, params.FilterDescendantsInstances = Enum.RaycastFilterType.Exclude, { FX_.Folder() }
		local function around(pane) -- o que há logo atrás e na frente da folha
			local behind = Workspace:GetPartBoundsInBox(pane.CFrame * CFrame.new(0, 0, 0.55), Vector3.new(1.6, 2, 0.5), params)
			local before = Workspace:GetPartBoundsInBox(pane.CFrame * CFrame.new(0, 0, -3.1), Vector3.new(1.6, 2, 5.4), params)
			local names = {}
			for _, d in before do if d ~= Workspace.Terrain and d.Transparency < 0.9 then table.insert(names, d.Name) end end
			return #behind > 0, table.concat(names, ",") -- (o que aparece do muro só chega com o modelo: quem mede nele é o tests/test_vinganca_modelos.py)
		end
		local pb, pf = around(poster.Pane)
		local sb, sf = around(seal.Pane)
		table.insert(r.niveis, { level = level, x = a.X, y = a.Y, z = a.Z, sx = b.X, sy = b.Y, sz = b.Z, rua = a.LookVector.Z, atras = { pb, sb }, frente = { pf, sf }, estaca = poster:FindFirstChild("Stake") ~= nil,
			texto = { poster.Pane.Paint.Title.Text, poster.Pane.Paint.Who.Text, poster.Pane.Paint.Pays.Text, seal.Pane.Paint.Text.Text }, luz = poster.Pane.Paint.LightInfluence })
	end
	sheet("folha-cartaz", folderOf("RevengePoster").Pane)
	sheet("folha-marca", folderOf("RevengeSeal").Pane)
	local dyed = folderOf("RevengeSeal").MarcaCarimbo:FindFirstChild("Tinta")
	r.ouro = dyed and dyed.Color == Color3.fromRGB(255, 200, 61)
	r.retratoPerto = folderOf("RevengePoster").Pane.Paint.Photo:FindFirstChild("Portrait") ~= nil
	-- longe: nada; de novo perto: volta. Venceu: sai o papel, fica a marca; passou a hora da marca: some
	camera.CFrame = camera.CFrame + Vector3.new(0, 400, 0)
	zoom = 12.5
	put(gate * CFrame.new(0, 200, 300))
	task.wait(LOOK.Every * 2 + 0.2)
	r.longe = folderOf("RevengePoster") == nil and folderOf("RevengeSeal") == nil
	front(2)
	r.volta = folderOf("RevengePoster") ~= nil and folderOf("RevengeSeal") ~= nil
	local stop = counter()
	task.wait(1.2)
	r.parado = stop()
	put_({ From = now() + 500 })
	r.pagou = folderOf("RevengePoster") == nil and folderOf("RevengeSeal") ~= nil
	plots[2]:SetAttribute("Juros", "3|" .. math.floor(now() - 1))
	task.wait(LOOK.Every * 2 + 0.1)
	r.acabou = folderOf("RevengeSeal") == nil
end)
-- 4) o carimbo no malote: bate, some e deixa o recado colado, que vai embora com o malote
run("malote", function()
	put_()
	front(2)
	local bag = Instance.new("Model")
	bag.Name = "MaloteBack"
	local sack = Instance.new("Part")
	sack.Name, sack.Size, sack.CanCollide, sack.Massless = "Sack", Vector3.new(2, 2.2, 1.4), false, true
	sack.CFrame = me.UpperTorso.CFrame * CFrame.new(0, 0, 1.4)
	local weld = Instance.new("WeldConstraint")
	weld.Part0, weld.Part1, weld.Parent = me.UpperTorso, sack, sack
	sack.Parent, bag.PrimaryPart, bag.Parent = bag, sack, me
	local seen, closest = false, 99
	watch = function()
		local rig = folderOf("CarimboGigante")
		if rig then
			seen = true
			local sole = rig:FindFirstChild("Sola")
			if sole then closest = math.min(closest, (sole.Position - (sack.CFrame * CFrame.new(0, -LOOK.Slam.Drop, 0.7)).Position).Magnitude) end
		end
	end
	me:SetAttribute("Juros", 2)
	r.bateu = untilTrue(function() return bag:FindFirstChild("JurosCard") ~= nil end, 2)
	task.wait(0.7)
	watch = nil
	local card = bag.JurosCard
	sheet("folha-malote", card)
	r.carimbo = { seen, math.floor(closest * 100) / 100, folderOf("CarimboGigante") == nil }
	r.recado = { card.Paint.Text.Text, card.Massless, card.Anchored, card.CanCollide, (me.UpperTorso.CFrame:PointToObjectSpace(card.Position)).Z > 1.9, card.CFrame.LookVector:Dot(me.UpperTorso.CFrame.ZVector) > 0.99 }
	r.cabe = { math.floor(card.Size.X * 100) / 100, sack.Size.X }
	-- a pessoa anda: o recado vai junto
	local rel = sack.CFrame:ToObjectSpace(card.CFrame)
	me:PivotTo(me:GetPivot() * CFrame.new(4, 0, -7))
	task.wait(0.2)
	r.junto = (sack.CFrame:ToObjectSpace(card.CFrame).Position - rel.Position).Magnitude < 0.05
	me:SetAttribute("Juros", nil)
	bag:Destroy()
	task.wait(LOOK.Every * 2)
	-- menos movimento: só o recado
	player:SetAttribute("LessMotion", true)
	local bag2, sack2 = Instance.new("Model"), sack:Clone()
	bag2.Name = "MaloteBack"
	sack2:ClearAllChildren()
	sack2.Anchored, sack2.CFrame, sack2.Parent, bag2.PrimaryPart, bag2.Parent = true, me.UpperTorso.CFrame * CFrame.new(0, 0, 1.4), bag2, sack2, me
	seen = false
	watch = function() seen = seen or folderOf("CarimboGigante") ~= nil end
	me:SetAttribute("Juros", 4)
	task.wait(LOOK.Every * 2 + 0.3)
	watch = nil
	r.semBatida = { seen, bag2:FindFirstChild("JurosCard") ~= nil }
	me:SetAttribute("Juros", nil)
	bag2:Destroy()
	player:SetAttribute("LessMotion", nil)
end)
-- 5) entrou na casa do marcado: estala os dedos, uma vez; na de outra pessoa, nada
run("entrada", function()
	put_()
	local played = {}
	local real = BodyAnim.Play
	BodyAnim.Play = function(who, clip, ...) table.insert(played, clip) return real(who, clip, ...) end
	player:SetAttribute("HomeIn", 1)
	task.wait(0.6)
	r.outraCasa = table.find(played, "Estalo") == nil
	player:SetAttribute("HomeIn", nil)
	task.wait(0.2)
	put(hall(2) * CFrame.new(0, standing, L.Enter[2]))
	player:SetAttribute("HomeIn", 2)
	r.estala = untilTrue(function() return table.find(played, "Estalo") ~= nil end, 3)
	task.wait(0.36)
	r.braco = 0 -- (sem física aqui para levar o corpo: a conta é a da junta que a tela escreveu)
	for _, j in me:GetDescendants() do
		if (j:IsA("Motor6D") or j:IsA("AnimationConstraint")) and j.Name == "RightShoulder" then
			local _, turn = j.Transform:ToAxisAngle()
			r.braco = math.floor(math.deg(math.abs(turn)))
		end
	end
	task.wait(1.2)
	r.vezes = #played
	BodyAnim.Play = real
	player:SetAttribute("HomeIn", nil)
	front(2)
end)
-- 6) o mural e a entrega
run("mural", function()
	put_()
	RouteGuide.Update({ Tutorial = 99 }) -- (o tutorial já acabou: senão o mural só explica)
	view = Vector2.new(812, 375)
	Phone.Show("Heists")
	task.wait(1.4)
	local tiles = playerGui.AvenidaPanels:FindFirstChild("Tiles", true)
	local list = {} -- com alguém marcado o mapa abre na praça, e o cartão dele é o primeiro dela
	for _, one in tiles:GetChildren() do if one:IsA("GuiButton") and one.Visible then table.insert(list, { one.Name, one.Position.Y.Offset, one.Position.X.Offset }) end end
	table.sort(list, function(x, y) return if x[2] == y[2] then x[3] < y[3] else x[2] < y[2] end)
	local first = tiles:FindFirstChild("Plot2")
	r.mural = { list[1] and list[1][1], #list, first and first.Tag.Visible, first and first.Tag.TagText.Text, first and first.Shot.Took:FindFirstChild("Text").Text, first and first.Title.Text, first and first.Shot:FindFirstChild("Portrait") ~= nil, tiles.JunkShop.Visible }
	r.altura = list[#list] and list[#list][2]
	shot("mural-celular", playerGui.AvenidaPanels)
	press[first]()
	r.muralRota = RouteGuide.Marked()
	RouteGuide.Mark(nil)
	PanelKit.CloseCurrent()
	task.wait(0.6)
	put_({ From = now() + 500 })
	Phone.Show("Heists")
	task.wait(1.4)
	tiles = playerGui.AvenidaPanels:FindFirstChild("Tiles", true)
	press[tiles.Map.Zone0]() -- a praça, a mesma de antes
	task.wait(0.6)
	local n, low = 0, 0
	for _, one in tiles:GetChildren() do if one:IsA("GuiButton") and one.Visible then n += 1 low = math.max(low, one.Position.Y.Offset) end end
	r.muralSem = { n, tiles:FindFirstChild("Plot2") == nil, low }
	PanelKit.CloseCurrent()
	task.wait(0.6)
end)
run("entrega", function()
	local host = Instance.new("ScreenGui")
	host.Name, host.Parent = "FakeColumn", playerGui
	local column = Instance.new("Frame")
	column.Name, column.BackgroundTransparency, column.Size, column.Position, column.AnchorPoint, column.Parent = "Column", 1, UDim2.fromOffset(640, 400), UDim2.new(0.5, 0, 0, 100), Vector2.new(0.5, 0), host
	UIKit.autoScale(column)
	Card.Show(column, 1, { amount = 200, drops = {}, revenge = { Extra = 100, Count = 5, Stamp = 2, New = true, Name = "Mr Binho" }, trophy = { item = "Coroa", have = 3, all = 12 } }, function(n) return tostring(math.floor(n)) end)
	task.wait(1.4)
	local card = column.Delivery
	r.linha = { card.Revenge.Paid.Text, card.Revenge.Next.Text, card.Revenge.Ring.Tier.Text, card:FindFirstChild("Shelf") ~= nil, card.Size.Y.Offset }
	shot("entrega-celular", host)
	Card.Show(column, 1, { amount = 200, drops = {}, revenge = { Extra = 100, Count = 6, Stamp = 2, New = false } }, function(n) return tostring(math.floor(n)) end)
	task.wait(1.2)
	r.linha2 = column.Delivery.Revenge.Next.Text
	Card.Show(column, 1, { amount = 200, drops = {} }, function(n) return tostring(math.floor(n)) end)
	task.wait(1)
	r.semLinha = column:FindFirstChild("Delivery") ~= nil and column.Delivery:FindFirstChild("Revenge") == nil
	host:Destroy()
end)
-- 7) a nota rápida: espera a tela ficar livre, avisa que apareceu, some sozinha, e a nota baixa oferece o painel com ela marcada
local Rate, RATE = require(Client.RateCard), Config.UI.Rate
run("nota", function()
	put(base(1) * CFrame.new(0, FLOOR + standing, 60))
	camera.CameraType = Enum.CameraType.Custom
	local function card() return playerGui:FindFirstChild("AvenidaRate") end
	local function said(what) local n = 0 for _, one in remotes.sent do if one[1] == "Rate" and one[2] == what then n += 1 end end return n end
	local function last() local one = remotes.sent[#remotes.sent] return one and one[1] == "Rate" and { one[2], one[3] } or nil end
	local host = Instance.new("ScreenGui")
	host.Name, host.Parent = "FakeColumn", playerGui
	local column = Instance.new("Frame")
	column.Name, column.BackgroundTransparency, column.Size, column.Parent = "Column", 1, UDim2.fromOffset(640, 400), host
	UIKit.autoScale(column)
	Rate.Start(column)
	r.notaNao = { Rate.Delivered({ amount = 10 }), Rate.Delivered({ amount = 10, rate = false }), card() == nil }
	-- espera o cartão da entrega sair
	view = Vector2.new(812, 375)
	Card.Show(column, 1, { amount = 200, drops = {} }, function(n) return tostring(math.floor(n)) end)
	r.notaSim = { Rate.Delivered({ amount = 10, rate = true }), Rate.Delivered({ amount = 10, rate = true }) }
	task.wait(1.6)
	r.notaEspera = { card() == nil, said("Seen") }
	local gone = untilTrue(function() return column:FindFirstChild("Delivery") == nil end, 8)
	local came = untilTrue(function() return card() ~= nil end, 4)
	r.notaVeio = { gone, came, said("Seen") }
	task.wait(1)
	r.notaTexto = card().Rate.Title.Text
	local screen = require(Client.Hud).Screen()
	r.notaTela = { screen.W, screen.H, screen.Scale, card().Rate.Position.X.Offset, card().Rate.Position.Y.Offset, card().Rate.Size.X.Offset * screen.Scale, card().Rate.Size.Y.Offset * screen.Scale }
	shot("nota-celular", card())
	-- a oferta da loja espera a nota sair
	press[card().Rate.Stars.Star5]()
	task.wait(0.35)
	r.notaCinco = { last(), said("Stars") }
	press[card().Rate.Stars.Star1]() -- a segunda batida não vale
	task.wait(0.75)
	r.notaValeu = { card().Rate.Title.Text, card().Rate:FindFirstChild("More") == nil, said("Stars") }
	shot("nota-valeu", card())
	r.notaFoi = untilTrue(function() return card() == nil end, 3)
	-- nota baixa: O QUE FALTA?
	Rate.Show()
	task.wait(0.8)
	press[card().Rate.Stars.Star2]()
	task.wait(1.1)
	r.notaFalta = { last(), card().Rate:FindFirstChild("More") ~= nil and card().Rate.More:FindFirstChildWhichIsA("TextLabel", true).Text, card().Rate:FindFirstChild("Stars") == nil }
	shot("nota-falta", card())
	press[card().Rate.More]()
	task.wait(1)
	local panel = playerGui.AvenidaPanels
	local lit = 0
	for i = 1, 5 do
		local star = panel:FindFirstChild("Star" .. i, true)
		if star and star.Picture.ImageTransparency == 0 then lit += 1 end -- a apagada é só a sombra da estrela na prateleira
	end
	r.notaPainel = { card() == nil, #panel:GetChildren() > 0, lit }
	shot("nota-painel", panel)
	PanelKit.CloseCurrent()
	task.wait(0.6)
	-- ninguém tocou: some sozinha em 12 s, e sai na hora se a polícia começa a perseguir
	local t = os.clock()
	Rate.Show()
	r.notaSozinha = { untilTrue(function() return card() == nil end, 16), math.floor((os.clock() - t) * 10) / 10 }
	Rate.Show()
	task.wait(0.8)
	player:SetAttribute("Chased", true)
	r.notaFuga = untilTrue(function() return card() == nil end, 1)
	r.notaPreso = { Rate.Delivered({ amount = 10, rate = true }) }
	task.wait(1.2)
	r.notaPreso[2] = card() == nil
	player:SetAttribute("Chased", nil)
	r.notaPreso[3] = untilTrue(function() return card() ~= nil end, 3)
	Rate.Close()
	task.wait(0.5)
	me:SetAttribute("Carrying", 1)
	Rate.Show()
	r.notaMalote = untilTrue(function() return card() == nil end, 1)
	me:SetAttribute("Carrying", nil)
	player:SetAttribute("LessMotion", true)
	Rate.Show()
	r.notaCalma = card().Rate.Position == UDim2.fromOffset(r.notaTela[4], r.notaTela[5])
	Rate.Close()
	r.notaCalma2 = card() == nil
	player:SetAttribute("LessMotion", nil)
	display(1280, 720, false)
	Rate.Show()
	task.wait(1)
	local wide = card().Rate
	r.notaPc = { math.floor(wide.AbsolutePosition.X), math.floor(wide.AbsolutePosition.Y), math.floor(wide.AbsoluteSize.X), math.floor(wide.AbsoluteSize.Y) }
	shot("nota-pc", card())
	Rate.Close()
	display(812, 375, true)
	host:Destroy()
end)
beat:Disconnect()
return answer_(out)
"""


def check_screen(result):
    lines, bad, row = rows("tela")
    get = result["r"].get
    errs = {k: v for k, v in result["r"].items() if k.startswith("erro_")}
    row(not errs, f"tudo roda sem erro {errs or ''}")
    row(get("limpo") is True and get("espera") is True and get("caiu") is True, f"sem marca não há nada; o cartaz espera a TV velha sair ({get('limpo')}, {get('espera')}, {get('caiu')})")
    row(get("cai") == [True, False, False] and get("pregado") == [True, True, True, True], f"cai de cima, e os dois pregos batem ({get('cai')}, {get('pregado')})")
    row(get("textos") == ["PROCURADO", "Mr Binho", "LEVOU $3.400", "VINGANÇA: 24 HORAS, PAGA +50%", "FALTAM 2 PARA O CARIMBO DE FERRO", "+50%"], f"os textos ({get('textos')})")
    row(get("retrato") == "ViewportFrame" and get("botao") is True, f"o retrato é o boneco de verdade, e tem o IR ATRÁS ({get('retrato')})")
    s = get("sai") or [False, 0]
    row(s[0] is True and 2.8 <= s[1] <= 3.5 and get("sobra") is True, f"sai sozinho, menos de 3 s depois de pregado ({s})")
    row(get("dois") is False and get("cedo") == "FALTA 1 PARA O CARIMBO DE FERRO" and get("aberto") is True, f"um de cada vez, e um toque sem querer na queda não fecha ({get('dois')}, {get('cedo')})")
    row(get("dentro") is True and get("fora") is True, f"o toque no cartaz não fecha; fora dele, fecha ({get('dentro')}, {get('fora')})")
    row(get("rota") == ["Plot2", "Base de Mr Binho", True, "Plot2", True], f"IR ATRÁS marca a rota até o portão dele, e ela se apaga se ele sai ({get('rota')})")
    row(get("semBase") == [True, "ImageLabel", True] and get("fechou") is True, f"fora do servidor: a foto do Roblox, sem botão; e no último carimbo não promete outro ({get('semBase')})")
    row(get("ocupado") is True and get("livre") is True and get("calmo") == [True, True], f"com malote espera a vez; menos movimento: parado ({get('ocupado')}, {get('livre')}, {get('calmo')})")
    p = get("papel") or [0, 9]
    row(p[0] > 5 and p[1] == 0, f"o cartaz do portão não segura ninguém ({p})")
    levels = get("niveis") or []
    row(len(levels) == 8 and all(v["x"] - 1.18 >= 4.3 and v["sx"] + 1.15 <= -4.3 for v in levels), f"o cartaz e a marca ficam fora do vão do portão ({[(v['x'], v['sx']) for v in levels]})")
    row(all(v["rua"] > 0.99 and v["luz"] == 1 for v in levels), "viram para a rua, sem brilho próprio")
    row(all(v["atras"] == [True, True] and not v["estaca"] for v in levels), f"pregados no muro de cada minério: toda base tem um, e a estaca não aparece ({[(v['atras'], v['estaca']) for v in levels]})")
    row(all(v["frente"] == ["", ""] for v in levels), f"nada tapa os dois de quem vem da rua ({[v['frente'] for v in levels]})")
    row(bool(levels) and levels[0]["texto"] == ["PROCURADO", "Mr Binho", "+50%", "DEVOLVIDO COM JUROS"], f"os textos do portão ({levels and levels[0]['texto']})")
    row(get("ouro") is True and get("retratoPerto") is True, f"a tinta na cor do carimbo, e o retrato de perto ({get('ouro')}, {get('retratoPerto')})")
    row(get("longe") is True and get("volta") is True and get("parado") in ({}, []), f"de longe não existe, de perto volta, e parado nada nasce ({get('longe')}, {get('volta')}, {get('parado')})")
    row(get("pagou") is True and get("acabou") is True, f"já pagou hoje: sai o cartaz e fica a marca; dez minutos depois ela some ({get('pagou')}, {get('acabou')})")
    c = get("carimbo") or [False, 9, False]
    row(get("bateu") is True and c[0] is True and c[1] < 0.6 and c[2] is True, f"o carimbo encosta no malote e vai embora ({get('bateu')}, {c})")
    row(get("recado") == ["COM JUROS!", True, False, False, True, True] and get("junto") is True, f"o recado fica colado, virado para trás, e anda junto ({get('recado')}, {get('junto')})")
    k = get("cabe") or [9, 0]
    row(0.5 * k[1] <= k[0] <= k[1], f"o recado cabe na largura do malote ({k})")
    row(get("semBatida") == [False, True], f"menos movimento: só o recado ({get('semBatida')})")
    row(get("outraCasa") is True and get("estala") is True and get("vezes") == 1 and (get("braco") or 0) > 45, f"estala os dedos só na casa do marcado, uma vez ({get('outraCasa')}, {get('estala')}, {get('vezes')}, braço a {get('braco')}°)")
    m, n = get("mural") or [None] * 8, get("muralSem") or [0, False, 0]
    row(m[0] == "Plot2" and m[2] is True and m[3] == "+50%" and m[4] == "LEVOU $3.400" and m[5] == "BASE DE MR BINHO" and m[6] is True, f"o cartão do marcado é o primeiro da praça ({m})")
    row(get("altura") == n[2] and n[1] is True and m[1] == n[0] + 1, f"a praça não cresce: {m[1]} cartões com ele, {n[0]} sem, na mesma fila ({get('altura')} e {n[2]} px)")
    row(get("muralRota") == "Plot2", f"tocar nela marca a rota ({get('muralRota')})")
    row(get("linha") == ["VINGANÇA +$100", "CARIMBO DE FERRO!", "5", True, get("linha") and get("linha")[4]] and get("linha2") == "FALTAM 9 PARA O CARIMBO DE OURO" and get("semLinha") is True, f"a tábua da vingança na entrega, junto com a da estante ({get('linha')}, {get('linha2')})")
    row(get("notaNao") == [False, False, True] and get("notaSim") == [True, False], f"a nota só vem quando o servidor diz que é a hora, uma de cada vez ({get('notaNao')}, {get('notaSim')})")
    row(get("notaEspera") == [True, 0] and get("notaVeio") == [True, True, 1] and get("notaTexto") == "TÁ GOSTANDO?", f"espera o cartão da entrega sair, e só então avisa que apareceu ({get('notaEspera')}, {get('notaVeio')}, {get('notaTexto')})")
    x = get("notaTela") or [812, 375, 1, 0, 0, 0, 0]
    row(x[3] >= 0 and x[4] >= 0 and x[4] + x[6] <= x[1] and x[3] + x[5] <= x[0] / 2 - 20 * x[2], f"cabe na tela do celular, do lado do boneco ({x})")
    x = get("notaPc") or [0, 0, 0, 0]
    row(x[0] >= 640 + 200 and x[1] >= 360 and x[0] + x[2] <= 1280 and x[1] + x[3] <= 720 - 100, f"no computador fica embaixo à direita, em cima dos botões da fuga ({x})")
    row(get("notaCinco") == [["Stars", 5], 1] and get("notaValeu") == ["VALEU!", True, 1] and get("notaFoi") is True, f"5 estrelas: manda uma vez só, VALEU!, e some ({get('notaCinco')}, {get('notaValeu')}, {get('notaFoi')})")
    row(get("notaFalta") == [["Stars", 2], "O QUE FALTA?", True] and get("notaPainel") == [True, True, 2], f"2 estrelas: O QUE FALTA? abre o painel da opinião com a nota marcada ({get('notaFalta')}, {get('notaPainel')})")
    z = get("notaSozinha") or [False, 0]
    row(z[0] is True and 11.5 <= z[1] <= 13.2, f"ninguém tocou: some sozinha em 12 s ({z})")
    row(get("notaFuga") is True and get("notaMalote") is True and get("notaPreso") == [True, True, True], f"sai na hora se começa perseguição ou roubo, e espera acabar para entrar ({get('notaFuga')}, {get('notaMalote')}, {get('notaPreso')})")
    row(get("notaCalma") is True and get("notaCalma2") is True, f"menos movimento: aparece e some no lugar, sem deslizar ({get('notaCalma')}, {get('notaCalma2')})")
    errors = [q["text"][:240] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(RevengeFX|RateCard|FX|PhonePanel|DeliveryCard)\]", q["text"])]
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
