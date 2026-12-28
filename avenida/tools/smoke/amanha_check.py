#!/usr/bin/env python3
"""
Confere o AMANHÃ (Config.Tomorrow) num servidor do Roblox de verdade (Open Cloud, Luau Execution), em duas corridas.

    python3 avenida/tools/smoke/amanha_check.py                  # as duas
    python3 avenida/tools/smoke/amanha_check.py --servidor       # a mala da terceira entrega, a hora dela, os dias, e a volta com tudo esperando
    python3 avenida/tools/smoke/amanha_check.py --tela           # o cartão da mala, o bilhete, a faixa do mural e a chegada em fila
    python3 avenida/tools/smoke/amanha_check.py --dump <a.json>  # também grava a árvore das telas, para o estudo de composição
    python3 avenida/tools/smoke/amanha_check.py --script         # só escreve os scripts

O jogador é uma tabela e o Data é um gravador: nenhum DataStore é tocado. Não exercitado: o dedo de verdade, o som, a rede entre a tela e o servidor,
um dia inteiro passando no relógio (as horas do save é que andam) e um celular de verdade.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import casa_check  # noqa: E402
import game_check  # noqa: E402
import screens_check  # noqa: E402

SYSTEMS = ("Bonus", "NightVault", "Missions", "Malas", "Tomorrow")
SCREENS = ("JunkShop", "DeliveryCard", "WeaponBar", "AttackInput", "NextPrize", "NextSources", "Tomorrow", "NightCard", "Missions", "Malas", "Natal")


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
	local Malas, Tomorrow, T = Registry.Malas, Registry.Tomorrow, Config.Tomorrow
	local MR, TR, MiR, Formulas, Book = require(Shared.MalaRules), require(Shared.TomorrowRules), require(Shared.MissionRules), require(Shared.Formulas), require(Shared.ShopBook)
	local HOUR, DAY = 3600, 86400
	local sent, saves, got, logs = {}, {}, {}, {}
	Registry.Remotes.State = { FireClient = function(_, who, snapshot) sent[who] = snapshot end }
	Registry.Remotes.Event = { FireClient = function(_, who, kind, data) if kind == "Delivered" then table.insert(got, data) end end }
	Registry.Data.Save = function(p) -- como o Data de verdade: a foto do save é tirada antes de qualquer espera
		table.insert(saves, { p.profile.Data.Tomorrow.Mala, #p.profile.Data.Malas.List })
		task.wait(0.1)
	end
	Registry.Analytics = { Log = function(_, name, value) table.insert(logs, name .. " " .. tostring(value)) end }
	local today = MiR.Day(Config.Missions, os.time())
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
	local function enter(p) -- como o Main: o amanhã antes da Economy, que troca o LastSeen; e o State que a tela recebe
		Tomorrow.OnPlayerRemoving(p)
		Tomorrow.OnLoaded(p)
		Economy.OnLoaded(p) -- (na segunda entrada da mesma pessoa ela não refaz nada: aqui só interessa o dia)
		Registry.Missions.OnLoaded(p)
		task.wait(1.1) -- o Push segue o limite dele
		Economy.Push(p)
		waitFor(function() return sent[p] ~= nil and sent[p].Tomorrow ~= nil end, 2)
		return sent[p] or {}
	end
	local function put(p, cf) -- o jogo leva a pessoa: a conta do teleporte recomeça dali
		local from = rootOf(p).Position
		pivot(p, cf)
		Carry.Shift(p, rootOf(p).Position - from)
	end
	local function heist(p, i, place) -- um roubo inteiro, da rua até o terreno; devolve o aviso da entrega
		task.wait(0.3)
		put(p, CFrame.new(0, 3.2, -60))
		local before = #got
		if not Carry.Give(p, { Kind = "shop", Amount = 60, ShopId = place }) then return "sem malote" end
		task.wait(0.4)
		put(p, baseOf(i) * CFrame.new(0, standing(p) + 0.4, 22))
		waitFor(function() return #got > before end, 5)
		return got[#got]
	end
	local function case(p) for _, one in MR.Clean(p.profile.Data.Malas).List do if one.Kind == T.Kind then return one end end return nil end
	local function bench(p, i) goIn(p, i, "EnterPrompt") put(p, hallOf(i) * CFrame.new(-5.2, standing(p), -6.3)) end
	local function open(p, slot) task.wait(0.4) return { Malas.Open(p, slot) } end
	r.wired = { Registry.Tomorrow ~= nil, Config.Home.On == true }

	-- 1) quem nunca jogou: o primeiro dia não é volta, e o State já diz o que vem amanhã
	local ana = guest("Ana", { House = 1, Farm = 2, Wallet = 100 })
	local a = Plots.Assign(ana)
	local plot, d = Plots.Models()[a], ana.profile.Data
	local s = enter(ana)
	r.first = { s.Tomorrow.Days, s.Tomorrow.Back, s.Tomorrow.Gift and s.Tomorrow.Gift.Kind, #(s.Tomorrow.Gift or { Items = {} }).Items, s.Tomorrow.Night > 0, s.Tomorrow.Turn - os.time() > 0 and s.Tomorrow.Turn - os.time() <= DAY }
	-- as três primeiras entregas da vida: a mala vem na terceira, depois das duas de sempre
	r.three = {}
	for n = 1, 4 do
		local start = os.time()
		local one = heist(ana, a, Book.InZone(n % 2 + 1))
		table.insert(r.three, if type(one) ~= "table" then tostring(one) elseif one.tomorrow then one.tomorrow else "nada")
		if one.tomorrow then
			r.when = { math.abs(one.tomorrow.Ready - TR.Ready(start)) <= 6, (one.tomorrow.Ready - start) / HOUR, MiR.Day(Config.Missions, one.tomorrow.Ready) - today }
			task.wait(0.3)
			r.saved = { saves[#saves], #d.Malas.List }
		end
	end
	local mine = case(ana)
	r.kept = mine and { mine.Slot, mine.Find, plot:GetAttribute("Malas") == MR.Encode(d.Malas), d.Tomorrow.Mala }
	local seen
	for _, one in MR.Decode(plot:GetAttribute("Malas")).List do if one.Kind == T.Kind then seen = one end end
	r.seen = seen and { seen.Find, seen.Ready == mine.Ready } -- o que a tela de quem está na casa lê
	-- 2) saiu e voltou no mesmo dia: não é volta, e a mala não vem de novo
	s = enter(ana)
	r.same = { s.Tomorrow.Days, s.Tomorrow.Back }
	local again = heist(ana, a, Book.InZone(3))
	r.once = { type(again) == "table" and again.tomorrow == nil, d.Tomorrow.Mala }

	-- 3) a hora certa: antes não abre; na hora, um prêmio só, o que ela mostrava
	bench(ana, a)
	mine = case(ana)
	local slot = mine.Slot
	r.early = open(ana, slot)
	local worth = sent[ana].Malas and sent[ana].Malas.Worth and sent[ana].Malas.Worth[T.Kind]
	mine.Ready = os.time() - 1 -- (o Clean devolve a mesma lista? se não, muda a do save)
	for _, one in d.Malas.List do if one.Kind == T.Kind then one.Ready = os.time() - 1 end end
	task.wait(1.2)
	local wallet, good, prize = d.Wallet, 0, nil
	for _ = 1, 12 do
		task.spawn(function() local ok_, one = Malas.Open(ana, slot) if ok_ then good += 1 prize = one end end)
	end
	task.wait(0.5)
	r.open = { good, prize and prize.Find, prize and prize.Money, worth, math.floor(Formulas.FarmIncome(d.Farm) * 8 * 60), prize and d.Wallet - wallet - prize.Money - (prize.Extra or 0), case(ana) == nil }
	r.found = d.Malas.Found

	-- 4) quem já joga há tempo, com a bancada cheia: a mala fica com o Zé e desce quando vaga um lugar, com a mesma hora
	local function full(first) return { List = { { Slot = 1, Kind = "Comum", Ready = first }, { Slot = 2, Kind = "Rara", Ready = os.time() + 5000 }, { Slot = 3, Kind = "Epica", Ready = os.time() + 9000 } }, Dry = 0, Given = 9, Found = {} } end
	local beto = guest("Beto", { House = 1, Farm = 5, Wallet = 100, LastSeen = os.time() - 3 * DAY, Tomorrow = "nil", Malas = full(os.time() - 5) })
	beto.profile.Data.Stats.Delivered = 340
	local b = Plots.Assign(beto)
	s = enter(beto)
	r.veteran = { s.Tomorrow.Days, s.Tomorrow.Back }
	local one = heist(beto, b, Book.InZone(2))
	r.held = { type(one) == "table" and one.tomorrow and one.tomorrow.Slot, #beto.profile.Data.Malas.List }
	local hour = case(beto) and case(beto).Ready
	bench(beto, b)
	r.zero = open(beto, 0)[1]
	r.down = { open(beto, 1)[1], case(beto) and case(beto).Slot, case(beto) and case(beto).Ready == hour, #beto.profile.Data.Malas.List }

	-- 5) a volta com tudo esperando: o cofre da noite, o carimbo (que começa quando o Natal acaba), a mala pronta. Faltar um mês não tira nada
	Config.Natal.Until = os.time() - 1
	local caio = guest("Caio", { House = 2, Farm = 4, Wallet = 100, LastSeen = os.time() - 20 * HOUR, Tomorrow = { Mala = true, Days = 6, Last = today - 1 }, Card = { Day = today - 1, Stamp = 3 },
		Malas = { List = { { Slot = 1, Kind = T.Kind, Ready = os.time() - 60, Find = "PatoReal" } }, Dry = 0, Given = 3, Found = {} } })
	caio.profile.Data.Stats.Delivered = 12
	Plots.Assign(caio)
	s = enter(caio)
	r.after = s.Tomorrow.Gift and s.Tomorrow.Gift.Kind -- e o presente de amanhã passa a ser o carimbo
	r.back = { s.Tomorrow.Days, s.Tomorrow.Back, s.Night and s.Night.Money > 0, type(s.Card) == "table" and s.Card.Stamp, MR.Decode(Plots.Models()[Plots.IndexOf(caio)]:GetAttribute("Malas")).List[1].Find }
	s = enter(caio)
	r.backTwice = { s.Tomorrow.Days, s.Tomorrow.Back }
	caio.profile.Data.Tomorrow.Last = today - 40
	s = enter(caio)
	r.month = { s.Tomorrow.Days, s.Tomorrow.Back }
	-- 6) o save que não grava: não conta dia nem dá a mala
	local duda = guest("Duda", { House = 1, Farm = 1, LastSeen = os.time() - 2 * DAY, Tomorrow = { Mala = false, Days = 2, Last = today - 2 } })
	duda.profile.Data.Stats.Delivered = 20
	duda.profile.CanSave = false
	Tomorrow.OnLoaded(duda)
	r.locked = { duda.profile.Data.Tomorrow.Days, Tomorrow.OnDelivered(duda) == nil, Tomorrow.State(duda) == nil, duda.profile.Data.Tomorrow.Mala }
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
    row(get("wired") == [True, True], f"o amanhã está ligado no Main, e a casa por dentro também ({get('wired')})")
    f = get("first") or [0] * 6
    row(f[0] == 1 and f[1] is False and f[2] in ("Natal", "Carimbo") and f[3] > 0 and f[4:] == [True, True], f"o primeiro dia não é volta, e o State diz o presente, a noite e a virada ({f})")
    three = get("three") or [None] * 4
    gift = three[2] if isinstance(three[2], dict) else {}
    full = (get("saved") or [None, 0])[1]  # a primeira entrega às vezes traz uma mala comum, a segunda sempre: a do amanhã vai para o lugar seguinte
    row(three[:2] == ["nada", "nada"] and three[3:] == ["nada"] and gift.get("Kind") == "Amanha" and gift.get("Slot") == full and full in (2, 3) and gift.get("Find"), f"só a terceira entrega da vida traz a mala do amanhã, no lugar que sobrou na bancada ({three})")
    w = get("when") or [False, 0, 9]
    row(w[0] is True and 11.9 <= w[1] <= 24.1 and w[2] in (0, 1), f"abre 12 h depois, no dia seguinte ({w})")
    row(get("saved") == [[True, full], full], f"a mala e a marca de que já ganhou vão na mesma gravação ({get('saved')})")
    k = get("kept") or [0, None, False, False]
    row(k[0] == full and k[1] == gift.get("Find") and k[2:] == [True, True] and get("seen") == [k[1], True], f"o achado e a hora ficam escritos no save, e a bancada de quem olha mostra os mesmos ({k}, {get('seen')})")
    row(get("same") == [1, False] and get("once") == [True, True], f"sair e voltar no mesmo dia não é volta, e a mala é uma vez na vida ({get('same')}, {get('once')})")
    row(get("early") == [False, "MALA_WAIT"], f"antes da hora não abre ({get('early')})")
    o = get("open") or [0] * 7
    row(o[0] == 1 and o[1] == k[1] and o[2] == o[3] == o[4] and o[5] == 0 and o[6] is True and (get("found") or {}).get(k[1]) is True, f"na hora, doze pedidos juntos dão um prêmio: 8 minutos da máquina e o achado que ela mostrava ({o})")
    row(get("veteran") == [2, True], f"quem já jogava antes de o contador existir volta no dia 2 ({get('veteran')})")
    row(get("held") == [0, 4] and get("zero") is False, f"com a bancada cheia ela fica com o Zé, e da mão dele não abre ({get('held')}, {get('zero')})")
    row(get("down") == [True, 1, True, 3], f"vagou um lugar: ela desce, com a mesma hora ({get('down')})")
    b = get("back") or [0] * 5
    row(b == [7, True, True, 3, "PatoReal"] and get("after") == "Carimbo", f"no dia seguinte chega tudo junto: a noite, o carimbo e a mala pronta, no dia 7 ({b}, {get('after')})")
    row(get("backTwice") == [7, False] and get("month") == [8, True], f"a volta é uma vez por dia, e faltar quarenta dias não zera nada ({get('backTwice')}, {get('month')})")
    row(get("locked") == [2, True, True, False], f"save que não grava: não conta e não dá ({get('locked')})")
    log = get("logs") or []
    row(log.count("mala_do_amanha 1") == 2 and [x for x in log if x.startswith("voltou")] == ["voltou 2", "voltou 7", "voltou 8"], f"os dois eventos para o painel do Roblox ({log})")
    errors = [q["text"][:240] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Home|Plots|Malas|Tomorrow|Missions|NightVault|Carry|Economy|Combat|PlotBuilder)\]", q["text"])]
    row(not errors, f"nenhum erro na Saída {errors[:4] if errors else ''}")
    return lines, bad[0]


def screen_script():
    plain = screens_check.client_source

    def source(name):
        text = plain(name)
        if name == "MalaScene":  # quem abre é o servidor: aqui ninguém abre
            text = screens_check.swap(text, "ReplicatedStorage.Remotes.Malas:InvokeServer(slot)", "_G.Tela.Malas(slot)", name)
        if name == "RateCard":
            text = screens_check.swap(text, 'ReplicatedStorage:WaitForChild("Remotes")', "(_G.Tela.Remotes :: any)", name)
        if name == "TomorrowCard":  # o toque no cartão: aqui, a função que ele recebeu
            text = screens_check.swap(text, "frame.Activated:Connect(function()", "_G.Tela.Tap(frame, function()", name)
        return text

    screens_check.client_source = source
    screens_check.MODULES = screens_check.with_needs(SCREENS)
    # o desenho das peças da mala em blocos: a forma de cada uma vai junto
    return screens_check.swap(screens_check.build_script(SCREEN), 'mesh = d:IsA("MeshPart"),', 'mesh = d:IsA("MeshPart"), shape = _G.Tela.Shape(d),', "screens_check")


SCREEN = r"""
_G.Tela.Tap = function(o, fn) press[o] = fn end
_G.Tela.Shape = function(d)
	local mesh = d:FindFirstChildOfClass("SpecialMesh")
	return if mesh then mesh.MeshType.Name elseif d:IsA("Part") then d.Shape.Name else nil
end
_G.Tela.Remotes.FindFirstChild = function() return nil end
_G.Tela.RunService.PreRender, _G.Tela.RunService.PreSimulation = step, signal()
images[""] = nil
local ok, err = xpcall(function()
	local T, U = Config.Tomorrow, Config.UI.Tomorrow
	local Rules, MR, MiR, Formulas, Strings = require(Shared.TomorrowRules), require(Shared.MalaRules), require(Shared.MissionRules), require(Shared.Formulas), require(Shared.Strings)
	local now = function() return Workspace:GetServerTimeNow() end
	local income = Formulas.FarmIncome(3)
	player.CharacterAdded, player.CharacterRemoving = signal(), signal()
	for k, v in { PlayerAdded = signal(), PlayerRemoving = signal(), GetPlayers = function() return { player } end } do _G.Tela.Players[k] = v end
	for k, v in { BaseWalkSpeed = 24, MaxStamina = 100, Stamina = 100 } do body:SetAttribute(k, v) end
	player:SetAttribute("Tutorial", Config.Tutorial.Steps + 1)
	plot:SetAttribute("Owner", player.UserId)
	Workspace:SetAttribute("Natal", true)
	Config.Natal.Until = now() + 12 * 86400 -- (o mês do Natal pode já ter passado quando isto roda)
	local input = _G.Tela.UserInputService
	local VIEWS = { pc = { 1280, 720, false }, monitor = { 1920, 1080, false }, celular = { 812, 375, true }, empe = { 375, 812, true }, pequeno = { 667, 375, true } }

	---------------------------------------------------------------------
	-- uma entrada no jogo: todos os módulos em folha, ligados como no ClientMain
	---------------------------------------------------------------------
	local W, made = nil, 0
	local function enter(size, lang)
		if W then W.send({}) W.Next.Unmount() task.wait(0.4) end -- (no jogo quem tira o bilhete da tela é o MENU, ao fechar)
		playerGui:ClearAllChildren()
		view = Vector2.new(VIEWS[size][1], VIEWS[size][2])
		Locale.Set(lang or "pt")
		local mine, touch = table.clone(input), VIEWS[size][3]
		mine.TouchEnabled, mine.KeyboardEnabled, mine.MouseEnabled = touch, not touch, not touch
		mine.PreferredInput = if touch then Enum.PreferredInput.Touch else Enum.PreferredInput.KeyboardAndMouse
		_G.Tela.UserInputService = mine
		made += 1
		local M = makeFolder(ReplicatedStorage, "Tela" .. made, CLIENT_SOURCES)
		local kit = require(M.UIKit)
		kit.viewport = function() return view end
		local simple = kit.button
		kit.button = function(props, text, fn)
			local b, t = simple(props, text, fn)
			press[b] = fn
			return b, t
		end
		require(M.Skin).Enable()
		local w = { M = M, Size = size, toasts = {}, opened = {} }
		require(M.PanelKit).Init(playerGui, function(text) table.insert(w.toasts, text) end)
		local gui, notes = Instance.new("ScreenGui"), Instance.new("ScreenGui")
		gui.Name, gui.Parent, notes.Name, notes.DisplayOrder, notes.Parent = "AvenidaHud", playerGui, "AvenidaToasts", 5, playerGui
		local column = kit.create("Frame", { Name = "Toasts", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 72), Size = UDim2.fromOffset(440, 200), BackgroundTransparency = 1, Parent = notes },
			{ kit.create("UIListLayout", { Padding = UDim.new(0, 6), HorizontalAlignment = Enum.HorizontalAlignment.Center, SortOrder = Enum.SortOrder.LayoutOrder }) })
		kit.autoScale(column)
		local Hud = require(M.Hud)
		Hud.Mount(gui)
		require(M.WeaponBar).Start(gui)
		require(M.AttackInput).Start(gui)
		require(M.RouteGuide).Start(function() end)
		require(M.RouteGuide).SetTop(Hud.CenterTop())
		local Night, Missions, Malas, Natal, Phone, Next, Tomorrow = require(M.NightCard), require(M.Missions), require(M.Malas), require(M.Natal), require(M.PhonePanel), require(M.NextPrize), require(M.Tomorrow)
		Night.Extra = Malas.NightNote
		require(M.RateCard).Start(column)
		Tomorrow.Wire({ Night = Night, Stamp = Missions, Mala = Malas, Noel = Natal, Board = require(M.MissionBoard) })
		local count = 0
		local function order() count += 1 return count end
		task.spawn(Natal.Start, { Host = column, Order = order })
		Missions.Start({ Host = column, Order = order, Open = function() Phone.Show("Missions") end })
		task.spawn(Malas.Start, function() end)
		w.gui, w.column, w.Tomorrow, w.Phone, w.Panel, w.Next, w.Missions = gui, column, Tomorrow, Phone, require(M.PanelKit), Next, Missions
		w.send = function(s) -- como o ClientMain: o amanhã antes dos que se abrem sozinhos
			w.state = s
			Tomorrow.SetSnapshot(s) Natal.SetSnapshot(s) Night.SetSnapshot(s) Missions.SetSnapshot(s) Malas.SetSnapshot(s)
			if s.Farm then Hud.Update(s) Phone.Update(s) Next.Update(s) require(M.RouteGuide).Update(s) end
		end
		W = w
		return w
	end
	local function wake(menu) -- menu: com o MENU aberto o tempo todo; é lá que mora o bilhete do próximo prêmio, e ele só anda na tela
		require(W.M.NextSources).Start(W.Next) W.Next.Start({ Open = function(which) table.insert(W.opened, which) end }) W.Next.Update(W.state)
		if menu and not W.menu then
			W.menu = Instance.new("Frame")
			W.menu.Visible, W.menu.Parent = false, W.gui
			W.Next.Mount(W.menu, 300, 110)
		end
	end

	---------------------------------------------------------------------
	-- as ferramentas
	---------------------------------------------------------------------
	local function gui() return playerGui:FindFirstChild("AvenidaAmanha") end
	local function card() local g = gui() return g and g:FindFirstChildWhichIsA("TextButton") end
	local function wait(seconds, test) local limit = os.clock() + seconds while os.clock() < limit and not test() do task.wait(0.05) end return test() end
	local function words(o)
		local list = {}
		for _, d in if o then o:GetDescendants() else {} do if d:IsA("TextLabel") and d.Text ~= "" then table.insert(list, d.Text) end end
		return list
	end
	local function photo(name) -- tudo o que está na tela, na ordem em que o Roblox desenha
		_G.Tela.At = "a foto " .. name
		local list = {}
		for _, g in playerGui:GetChildren() do if g:IsA("ScreenGui") and g.Enabled then table.insert(list, g) end end
		table.sort(list, function(a, b) return a.DisplayOrder < b.DisplayOrder end)
		local tree = { class = "Folder", name = name, children = {} }
		for i, g in list do for _, child in round(dump(g)).children or {} do child.z = (child.z or 1) + i * 100 table.insert(tree.children, child) end end
		out.shots[name] = { w = view.X, h = view.Y, lang = Locale.Language(), tree = tree }
	end
	local function place(o) -- onde uma peça fica na tela, em pixels, e a escala dela
		if not o:IsA("GuiObject") then return { 0, 0, view.X, view.Y }, 1 end
		local at, k = place(o.Parent)
		local own = o:FindFirstChildOfClass("UIScale")
		local mul, w, h = if own then own.Scale else 1, at[3] - at[1], at[4] - at[2]
		local sx, sy = (o.Size.X.Scale * w + o.Size.X.Offset * k) * mul, (o.Size.Y.Scale * h + o.Size.Y.Offset * k) * mul
		local x = at[1] + o.Position.X.Scale * w + o.Position.X.Offset * k - o.AnchorPoint.X * sx
		local y = at[2] + o.Position.Y.Scale * h + o.Position.Y.Offset * k - o.AnchorPoint.Y * sy
		return { x, y, x + sx, y + sy }, k * mul
	end
	r.room = {}
	local function room(name) -- o cartão inteiro na tela, e o que da tela do jogo ele cobre
		local a, k = place(card())
		local hits = {}
		local others = { velocidade = W.gui.Stats.Speed, dinheiro = W.gui.Stats.Wallet }
		for _, b in W.gui.Left:GetChildren() do if b:IsA("GuiObject") and b.Visible then others[b.Name] = b end end
		for who, o in others do
			local b = place(o)
			if a[1] < b[3] - 0.5 and b[1] < a[3] - 0.5 and a[2] < b[4] - 0.5 and b[2] < a[4] - 0.5 then table.insert(hits, who) end
		end
		for _, d in card():GetDescendants() do -- um texto sem lugar encolhe até sumir
			if d:IsA("TextLabel") and d.Text ~= "" and d.Name ~= "X" then
				local b, scale = place(d)
				if b[3] - b[1] < math.min(4, utf8.len(d.Text) or 4) * 12 * scale or b[1] < a[1] - 1 or b[3] > a[3] + 1 then table.insert(hits, "texto " .. d.Text) end
			end
		end
		table.insert(r.room, { name, a[1] >= 0 and a[2] >= 0 and a[3] <= view.X and a[4] <= view.Y, hits, math.floor(a[4] - a[2]), math.floor((a[3] - a[1])) })
	end
	local function malas(list) plot:SetAttribute("Malas", MR.Encode(MR.Clean({ List = list, Given = 3 }))) end
	local function mine(ready, slot) return { Slot = slot or 1, Kind = "Amanha", Ready = math.floor(ready), Find = "PatoReal" } end
	local function mission(kind, goal, have, paid) return { Kind = kind, Goal = goal, Have = have, Paid = paid or false, Money = 480 } end
	local function state(over) -- quem já acabou o tutorial, num dia de Natal
		local s = snapshot({ Farm = 3, House = 1, Tutorial = Config.Tutorial.Steps + 1, Delivered = 3, Wallet = 640, Weapons = { Soco = 1, Chinelo = 1 }, Missions = { Left = 5 * 3600, Kit = "wait", List = { mission("Vitrine", 2, 1), mission("Dinheiro", 3000, 1200), mission("Caixas", 3, 3, true) } },
			Natal = { Count = 1, Ready = false, NextAt = MiR.NextAt(Config.Missions, now()) },
			Tomorrow = { Days = 1, Back = false, Gift = Rules.Gift(Config, { Natal = { Count = 1 } }, now(), income), Night = Formulas.FarmIncome(3) * 24 * 60, Turn = MiR.NextAt(Config.Missions, now()) } })
		for k, v in over or {} do s[k] = if v == "nil" then nil else v end
		return s
	end

	---------------------------------------------------------------------
	-- 1) ganhou a mala do amanhã
	---------------------------------------------------------------------
	_G.Tela.At = "a mala do amanhã"
	local ready = Rules.Ready(now())
	malas({ mine(ready) })
	enter("pc")
	W.send(state())
	wake()
	r.common = { W.Tomorrow.Delivered({ amount = 60 }), W.Tomorrow.Note(), card() == nil } -- uma entrega qualquer, no começo do jogo: nada
	local gift = { amount = 60, tomorrow = { Kind = "Amanha", Slot = 1, Ready = ready, Find = "PatoReal" } }
	body:SetAttribute("Carrying", 300)
	r.gift = { W.Tomorrow.Delivered(gift) }
	task.wait(1.6)
	r.gift[2] = card() == nil -- com outro malote na mão, espera
	body:SetAttribute("Carrying", nil)
	r.gift[3] = wait(4, function() return card() ~= nil end)
	T.Note.After = 0
	r.gift[4] = W.Tomorrow.Note() == false -- um cartão por vez: o bilhete fica para outra entrega
	task.wait(0.8)
	r.giftWords = words(card())
	room("mala pc")
	photo("mala_pc")
	player:SetAttribute("Chased", true) -- a polícia veio antes de dar tempo de ler: sai na hora, e volta depois
	r.gift[5] = wait(1.5, function() return card() == nil end)
	task.wait(0.5)
	player:SetAttribute("Chased", nil)
	r.gift[6] = wait(4, function() return card() ~= nil end)
	task.wait(0.6)
	press[card()]()
	r.gift[7] = wait(1.5, function() return card() == nil end)
	task.wait(1.6)
	r.gift[8] = card() == nil -- fechou com o dedo: não volta

	---------------------------------------------------------------------
	-- 2) o bilhete: uma vez por entrada, 5 segundos, e sai sozinho
	---------------------------------------------------------------------
	_G.Tela.At = "o bilhete"
	T.Note.After = 240
	r.note = { W.Tomorrow.Note() } -- cedo demais
	T.Note.After = 0
	r.apart = { W.Tomorrow.Note() == false } -- o cartão da mala do amanhã saiu agora há pouco: no minuto seguinte, não
	T.Note.Apart = 3 -- só aqui: a conferência não espera o minuto inteiro
	task.wait(3)
	local shop, offer = Instance.new("ScreenGui"), Instance.new("Frame") -- uma oferta da loja na tela (a de verdade, no loja_check)
	shop.Name, offer.Name, offer.Parent, shop.Parent = "AvenidaOffer", "Offer", shop, playerGui
	r.note[2] = W.Tomorrow.Note()
	task.wait(1.6)
	r.apart[2] = card() == nil -- junto com ela, não
	offer:Destroy()
	require(W.M.ScreenTurn).Left("AvenidaOffer")
	task.wait(1.8)
	r.apart[3] = card() == nil -- nem logo atrás
	r.note[3] = wait(6, function() return card() ~= nil end)
	local born = os.clock()
	task.wait(0.8)
	r.noteWords = words(card())
	room("bilhete pc")
	photo("bilhete_pc")
	r.note[4] = W.Next.Now() == nil -- o bilhete do próximo prêmio mora dentro do MENU: aqui fora ele não briga com ninguém
	r.note[5] = wait(8, function() return card() == nil end)
	r.stay = os.clock() - born
	r.note[6] = W.Tomorrow.Note() == false -- de novo, na mesma entrada: não
	-- a nota rápida: não vem logo atrás do bilhete, e ele também não entra junto com ela nem logo depois
	local function rate() return playerGui:FindFirstChild("AvenidaRate") end
	r.apart[4] = require(W.M.RateCard).Delivered({ amount = 900, rate = true }) == false
	task.wait(3)
	r.note[7] = card() == nil
	r.apart[5] = rate() == nil and require(W.M.RateCard).Delivered({ amount = 900, rate = true }) and wait(4, function() return rate() ~= nil end)
	require(W.M.RateCard).Close()
	wait(2, function() return rate() == nil end)
	enter("pc")
	W.send(state())
	require(W.M.RateCard).Show()
	r.apart[6] = W.Tomorrow.Note()
	task.wait(1.6)
	r.apart[7] = card() == nil and rate() ~= nil
	require(W.M.RateCard).Close()
	wait(2, function() return rate() == nil end)
	task.wait(1.4)
	r.apart[8] = card() == nil
	r.apart[9] = wait(6, function() return card() ~= nil end)
	-- a mala do amanhã que chega com o bilhete na tela espera ele sair, e a que chega com ele ainda esperando passa na frente: nunca os dois juntos
	local stay, read = T.Gift.Stay, T.Gift.Read
	T.Gift.Stay, T.Gift.Read = 1, 0.5
	local function cards() -- o que está na tela agora, com os nomes
		local names = {}
		for _, g in playerGui:GetChildren() do if g.Name == "AvenidaAmanha" then for _, c in g:GetChildren() do if c:IsA("TextButton") then table.insert(names, c.Name) end end end end
		return table.concat(names, "+")
	end
	local function film(seconds, over) -- o que passou pela tela, em ordem, até o `over` dizer que chega
		local seen, till = {}, os.clock() + seconds
		repeat
			task.wait(0.05)
			local names = cards()
			if names ~= "" and seen[#seen] ~= names then table.insert(seen, names) end
		until os.clock() >= till or over(seen[#seen], names == "")
		return table.concat(seen, " > ")
	end
	W.Tomorrow.Delivered(gift)
	r.film = { film(12, function(last) return last == "Case" end) }
	enter("pc")
	W.send(state())
	T.Note.Apart = 1
	body:SetAttribute("Carrying", 300) -- já saiu para o próximo assalto
	r.film[2] = W.Tomorrow.Note()
	task.wait(0.5)
	W.Tomorrow.Delivered(gift)
	body:SetAttribute("Carrying", nil)
	-- ela vem e vai (um aviso de quem acabou de entrar pode tirá-la um instante: ela volta); na entrega seguinte, agora sim, ele
	r.film[3] = film(30, function(last, empty) return last == "Case" and empty and W.Tomorrow.Note() end)
	r.film[4] = film(15, function(last) return last == "Note" end)
	T.Gift.Stay, T.Gift.Read = stay, read
	T.Note.Apart = 0 -- daqui em diante as telas vêm uma atrás da outra

	---------------------------------------------------------------------
	-- 3) as outras telas: o cartão da mala, o bilhete e a faixa do mural
	---------------------------------------------------------------------
	r.strip = {}
	local full = T.Note.Stay
	for _, v in { { "celular", "pt" }, { "empe", "pt" }, { "pequeno", "pt" }, { "celular", "en" }, { "pc", "en" }, { "empe", "en" } } do
		local name = v[1] .. (if v[2] == "en" then "_en" else "")
		_G.Tela.At = "a tela " .. name
		enter(v[1], v[2])
		W.send(state())
		if v[1] ~= "pequeno" then wake() end
		W.Tomorrow.Delivered(gift)
		wait(4, function() return card() ~= nil end)
		task.wait(0.6)
		room("mala " .. name)
		photo("mala_" .. name)
		press[card()]()
		wait(2, function() return card() == nil end)
		task.wait(0.3)
		T.Note.Stay = 2
		W.Tomorrow.Note()
		wait(4, function() return card() ~= nil end)
		task.wait(0.6)
		room("bilhete " .. name)
		if v[2] == "en" then r["words" .. v[1]] = words(card()) end
		photo("bilhete_" .. name)
		wait(4, function() return card() == nil end)
		T.Note.Stay = full
		W.Phone.Show("Missions")
		task.wait(0.6)
		local bar, week = playerGui.AvenidaPanels:FindFirstChild("Tomorrow", true), playerGui.AvenidaPanels:FindFirstChild("Days", true)
		if bar then
			local a = place(bar)
			table.insert(r.strip, { name, a[1] >= 0 and a[4] <= view.Y + 0.5, math.floor(view.Y - a[4]), words(bar) })
		elseif week then -- onde ela não cabe embaixo da janela, quem conta o amanhã é a folhinha dele, na fila dos dias
			table.insert(r.strip, { name, table.find(words(week), Locale.T("TOMORROW_TITLE")) ~= nil, "folhinha", words(week) })
		end
		photo("quadro_" .. name)
		W.Panel.CloseCurrent()
		settle()
	end
	enter("monitor") -- (na tela de 720 de altura não sobra lugar embaixo da janela)
	W.send(state())
	W.Phone.Show("Missions")
	task.wait(0.6)
	photo("quadro_pc")
	local bar = playerGui.AvenidaPanels:FindFirstChild("Tomorrow", true)
	r.stripPc = words(bar)
	if W.Phone.Show then W.Phone.Show("Heists") end -- a outra aba leva a faixa embora
	task.wait(0.4)
	r.stripGone = playerGui.AvenidaPanels:FindFirstChild("Tomorrow", true) == nil
	W.Panel.CloseCurrent()
	settle()

	---------------------------------------------------------------------
	-- 4) a volta com tudo ligado ao mesmo tempo
	---------------------------------------------------------------------
	_G.Tela.At = "a volta"
	T.Back.Gap, T.Back.Wait = 4, 8 -- só aqui: a conferência não espera os 75 s
	malas({ mine(now() - 60) })
	local claimed = {}
	_G.Tela.NightVault = { InvokeServer = function()
		table.insert(claimed, "Night")
		task.defer(function() W.send(table.clone(W.state)) end)
		W.state.Night = nil
		return true, 9000
	end }
	_G.Tela.Missions = { InvokeServer = function(_, which)
		table.insert(claimed, tostring(which))
		W.state.Card = nil
		task.defer(function() W.send(table.clone(W.state)) end)
		return true, { items = { { kind = "Money", amount = 240 } } }
	end }
	local function everything(over)
		local s = state({ Natal = { Count = 1, Ready = true }, Night = { Money = math.floor(Formulas.FarmIncome(3) * 24 * 60), Away = 8 * 3600 }, Card = { Stamp = 3, Income = income } })
		s.Tomorrow.Days, s.Tomorrow.Back = 7, true
		for k, v in over or {} do s[k] = if v == "nil" then nil else v end
		return s
	end
	local function up() -- o que está na tela agora
		local list = {}
		if panels.Parent == nil then panels = playerGui.AvenidaPanels end
		local open = playerGui.AvenidaPanels
		for id, name in { Night = "NightCard", Stamp = "DayCard" } do if open:FindFirstChild(name, true) then table.insert(list, id) end end
		if W.column:FindFirstChild("NatalCall") then table.insert(list, "Noel") end
		if W.column:FindFirstChild("MissionCall") then table.insert(list, "Aviso") end
		if card() then table.insert(list, card().Name) end
		return list
	end
	local function line() local t = W.menu and W.menu:FindFirstChild("Ticket") return if t and t.Text.Text ~= "" then t.Text.Text else nil end
	enter("pc")
	W.Phone.Wanted = function() return { Id = 77, Name = "Zeca", Took = 900, Plot = 2 } end
	wake()
	W.send(everything())
	wake(true)
	W.Missions.On("MissionLate", { items = { { kind = "Money", amount = 480 } } })
	r.apart[10] = W.Tomorrow.Note() == false -- na volta, os prêmios primeiro
	local began, saw, open, together, said, shut = os.clock(), {}, {}, {}, {}, 0
	local toasted = false
	while os.clock() - began < 62 do
		local list = up()
		if #list > 1 then together[table.concat(list, "+")] = true end
		for _, id in list do
			if not open[id] then
				open[id] = os.clock()
				local title = playerGui.AvenidaPanels:FindFirstChild("Title", true)
				table.insert(saw, { id, math.floor((os.clock() - began) * 10) / 10, if (id == "Night" or id == "Stamp") and title then title.Text else "", if shut > 0 then math.floor((os.clock() - shut) * 10) / 10 else 0 })
				if id == "Night" or id == "Stamp" then
					task.wait(1)
					local leaf = playerGui.AvenidaPanels:FindFirstChild("Days", true)
					saw[#saw][5] = if leaf and leaf:FindFirstChild("Number") then leaf.Number.Text else "sem folha"
				end
			end
		end
		for id, at in open do
			if at and (id == "Night" or id == "Stamp") and os.clock() - at > 2.5 then
				if id == "Night" and r.nightShot == nil then
					wait(8, function() return playerGui.AvenidaPanels:FindFirstChild("Primary", true) ~= nil end)
					r.nightShot = words(playerGui.AvenidaPanels:FindFirstChild("MalaNote", true))
					photo("volta_noite_pc")
				elseif id == "Stamp" then
					photo("volta_carimbo_pc")
				end
				W.Panel.CloseCurrent()
				wait(4, function() return not table.find(up(), id) end)
				open[id], shut = false, os.clock()
			end
		end
		if #W.toasts > 0 and not toasted then
			for _, t in W.toasts do if string.find(t, "mala", 1, true) or string.find(t, "Mala", 1, true) or string.find(t, "MALA", 1, true) then toasted = true end end
		end
		local say = line()
		if say and said[#said] ~= say then table.insert(said, say) end
		task.wait(0.1)
	end
	r.saw, r.claimed, r.said, r.toasts = saw, claimed, said, W.toasts
	r.together = {}
	for k in together do table.insert(r.together, k) end

	---------------------------------------------------------------------
	-- 5) a volta de quem não tem o cofre nem o carimbo: o cartão pequeno, com a mala, com o Noel ou só o dia; e o dia comum, sem nada disso
	---------------------------------------------------------------------
	T.Back.Hello = 3
	r.hello = {}
	for _, v in { { "pc", "pt", "mala" }, { "celular", "pt", "mala" }, { "empe", "pt", "noel" }, { "celular", "en", "noel" }, { "pc", "pt", "so" }, { "pc", "pt", "comum" } } do
		local name = "volta_" .. v[3] .. "_" .. v[1] .. (if v[2] == "en" then "_en" else "")
		_G.Tela.At = name
		malas(if v[3] == "mala" then { mine(now() - 60) } else {})
		enter(v[1], v[2])
		local s = everything({ Night = "nil", Card = "nil" })
		s.Natal = if v[3] == "noel" or v[3] == "mala" then { Count = 1, Ready = true } else { Count = 1, Ready = false, NextAt = now() + 9000 }
		s.Tomorrow.Back = v[3] ~= "comum"
		W.send(s)
		wake()
		local came = wait(3, function() return card() ~= nil end)
		task.wait(0.7)
		local calls = W.column:FindFirstChild("NatalCall") ~= nil
		local text = words(card())
		if came then room(name) photo(name) end
		if v[3] == "noel" then
			wait(5, function() return card() == nil end)
			task.wait(T.Back.Gap + 1.5)
			calls = calls or W.column:FindFirstChild("NatalCall") ~= nil
			wake(true) -- a linha do próximo prêmio saiu da tela e virou o bilhete do MENU: a pessoa o abre
			local t0 = os.clock()
			while line() == nil and os.clock() - t0 < 2 do task.wait(0.1) end
			text[#text + 1] = line() or "sem linha"
		end
		table.insert(r.hello, { name, came, text, calls })
	end
	W.send({})
	-- 6) em inglês, nenhuma palavra em português nos cartões
	local pt = {}
	for key, text in Strings.pt do if string.find(key, "^TOMORROW_") or string.find(key, "^BACK_") or key == "MALA_NAME_Amanha" then pt[string.upper((string.gsub(text, "{.-}", "")))] = Strings.en[key] ~= text end end
	r.mixed = {}
	for _, key in { "wordspc", "wordscelular", "wordsempe" } do
		for _, text in r[key] or {} do
			for p in pt do if #p > 4 and pt[p] and string.find(string.upper(text), p, 1, true) then table.insert(r.mixed, text) end end
		end
	end
end, function(e) return debug.traceback(tostring(e), 2) end)
r.err = if ok then nil else tostring(err)
r.at = _G.Tela.At
task.wait(0.2)
return answer_(out)
"""


def check_screen(result):
    lines, bad, row = rows("tela")
    get = result["r"].get
    row(not get("err"), f"tudo roda sem erro {(str(get('err')) + ' em ' + str(get('at'))) if get('err') else ''}")
    row(get("common") == [False, False, True], f"uma entrega qualquer no começo do jogo não mostra nada ({get('common')})")
    row(get("gift") == [True] * 8, f"a mala do amanhã: espera a mão livre, aparece sozinha, sai na perseguição e volta, fecha no toque e não volta ({get('gift')})")
    w = " | ".join(get("giftWords") or [])
    row("MALA DO AMANHÃ" in w and "Pato" in w and re.search(r"ABRE (HOJE|AMANHÃ), \d+:\d\d", w), f"ela diz o que tem dentro e a hora ({w})")
    row(get("note") == [False, True, True, True, True, True, True], f"o bilhete: cedo não, depois uma vez só, e a linha do próximo prêmio dá lugar ({get('note')})")
    row(4.4 <= (get("stay") or 0) <= 6.2, f"fica 5 segundos e sai sozinho ({get('stay')})")
    row(get("apart") == [True] * 10, f"e não encosta em outro cartão: nem no minuto depois da mala do amanhã, nem junto ou logo atrás da oferta da loja e da nota rápida, nem na frente dos prêmios da volta ({get('apart')})")
    row(get("film") == ["Note > Case", True, "Case", "Note"], f"a mala do amanhã e o bilhete nunca estão juntos: com ele na tela ela espera; com ele na fila ela passa na frente, e ele fica para a próxima entrega ({get('film')})")
    n = get("noteWords") or []
    row(n[:1] == ["AMANHÃ"] and len(n) == 7, f"no máximo três coisas, cada uma com o resto dela ({n})")
    strip = get("strip") or []
    row(len(strip) == 6 and all(s[1] for s in strip) and [s[0] for s in strip if s[2] != "folhinha"] == ["empe", "empe_en"],
        f"o amanhã está no quadro de missões nas seis telas: em pé, na faixa do pé; deitado, na folhinha dele ({strip})")
    row(get("stripPc") == ["AMANHÃ", "$1.440", get("stripPc")[2], "até $11.520"] and re.fullmatch(r"(HOJE, )?\d+:\d\d", get("stripPc")[2]) if len(get("stripPc") or []) == 4 else False, f"e diz tudo em três números ({get('stripPc')})")
    row(len(get("stripPc") or []) == 4 and get("stripGone") is True, f"no computador também, e a outra aba a leva embora ({get('stripPc')}, {get('stripGone')})")
    places = get("room") or []
    # no celular estreito não há lugar entre os botões e o boneco: o cartão para em cima da LOJA, e só dela, que sai enquanto ele está ali (Hud.refreshDoors: pede a
    # posição que só uma tela de verdade calcula, e quem confere que ela sai e volta é o menu_tela_spec). O MENU, o dinheiro e a velocidade, nunca
    covered = [p for p in places if not p[1] or (p[2] and not (p[2] == ["Store"] and p[0].endswith("pequeno")))]
    row(len(places) >= 19 and not covered, f"os cartões cabem inteiros, com os textos, e não cobrem o MENU, o dinheiro nem a velocidade; a LOJA só cede o lugar no celular estreito ({covered or len(places)})")
    saw = get("saw") or []
    order = [s[0] for s in saw if s[0] != "Aviso"]
    row(order[:2] == ["Night", "Stamp"] and order[2:] == ["Noel"], f"com tudo ligado: a noite, o carimbo e o Noel, nessa ordem ({saw})")
    row(bool(saw) and saw[0][2] == "VOCÊ VOLTOU!" and saw[0][4] == "7", f"o primeiro diz VOCÊ VOLTOU! e o dia na folhinha ({saw[:1]})")
    late = [s for s in saw if s[0] in ("Stamp", "Noel")]
    row(all(s[3] >= 3.8 for s in late), f"com um respiro entre um e outro ({[(s[0], s[3]) for s in late]})")
    row(not get("together"), f"nunca dois ao mesmo tempo ({get('together')})")
    row(bool(get("nightShot")) and get("claimed") == ["Night", "Card"], f"a mala pronta vai numa linha do cartão da noite, e cada um pagou uma vez ({get('nightShot')}, {get('claimed')})")
    said = get("said") or []
    at = [next((i for i, x in enumerate(said) if w in x), 99) for w in ("CARIMBO", "MALA DO AMANHÃ", "NOEL", "VINGANÇA")]
    row(at == sorted(at) and at[-1] < 99, f"entre eles, o bilhete do próximo prêmio, no MENU, leva ao resto, na mesma ordem ({said})")
    hello = {h[0]: h for h in get("hello") or []}
    row(len(hello) == 6 and all(h[1] == (k != "volta_comum_pc") for k, h in hello.items()), f"sem o cofre nem o carimbo, um cartão pequeno; num dia comum, nenhum ({list(hello.values())})")
    row(all(not h[3] for k, h in hello.items()), "e o aviso do Noel não repete o que o cartão já disse")
    noel = hello.get("volta_noel_empe") or [0, 0, [""]]
    row("NOEL" in noel[2][-1].upper() or "PRESENTE" in noel[2][-1].upper(), f"o bilhete do próximo prêmio, no MENU, lembra do presente ({noel[2][-1:]})")
    row(not get("mixed"), f"em inglês, nada em português ({get('mixed')})")
    sliced, tight = screens_check.skin_fit(result.get("shots") or {})
    row(sliced > 20 and not tight, f"as bordas do kit cabem em tudo ({sliced} imagens; apertadas: {tight[:6]})")
    row(not result["logs"], f"o Output fica sem erro nem aviso {result['logs'][:4]}")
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
        text = script()
        sizes, over = game_check.sized([(name, text)])
        print("\n".join(sizes))
        if over:
            print(f"FALHOU a corrida {name} passa do tamanho que o Open Cloud aceita")
            return 1
        one = game_check.run_one(name, text, "240s")
        if one is None:
            return 1
        if one.get("shots") and "--dump" in sys.argv:
            with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
                json.dump(one, f, ensure_ascii=False)
        more, worse = judge(one)
        lines, bad = lines + more, bad + worse
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
