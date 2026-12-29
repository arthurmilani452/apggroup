#!/usr/bin/env python3
"""
Confere o PAINEL DO DONO (Game/Admin, NameTag, Store; AdminPanel, AdminNote, MenuPanel) num servidor do Roblox de verdade (Open Cloud, Luau Execution).

    python3 avenida/tools/smoke/adm_check.py                 # as duas partes ao mesmo tempo (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/adm_check.py --servidor      # só o servidor
    python3 avenida/tools/smoke/adm_check.py --tela          # só a tela
    python3 avenida/tools/smoke/adm_check.py --dump <a.json> # também grava a árvore das telas, com a largura de cada texto medida pelo Roblox
    python3 avenida/tools/smoke/adm_check.py --script        # só escreve os scripts

NADA AQUI BANE, AVISA NEM GRAVA DE VERDADE: o jogo está no ar com crianças jogando. Os serviços Players, MessagingService, DataStoreService, TextService, GroupService e
MarketplaceService que o Admin e o Store recebem são dublês que só anotam (o script nem é enviado se sobrar um pedido ao serviço de verdade no fonte deles). Os jogadores são
tabelas; o corpo do selo é um R15 criado pelo Roblox. Do Roblox de verdade são só três leituras: se o banimento está ligado no lugar, de quem é a conta do dono e quem é o
dono do grupo. Não exercitado: um banimento de verdade, o filtro de verdade (ele pede a pessoa no servidor), a entrega entre servidores, o dedo e um celular de verdade.
"""
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402

GAME = ("Admin", "NameTag", "Registry", "Store", "StoreGifts")
FAKES = ("Players", "MessagingService", "DataStoreService", "TextService", "GroupService", "MarketplaceService")
ALLOWED = {"ReplicatedStorage", "Workspace"}  # o que os dois podem pedir ao Roblox de verdade
TELA = ("UISound", "Skin", "UIKit", "Toy", "Juice", "PanelKit", "PanelBits", "JunkShop", "DeliveryCard", "ScreenTurn", "MenuPanel", "AdminPanel", "AdminNote")


def game_sources():
    texts, out = dict(game_check.modules(game_check.GAME)), []
    for name in GAME:
        text = texts[name]
        for service in FAKES:
            text = text.replace(f'game:GetService("{service}")', f"(_G.Falso.{service} :: any)")
        left = set(re.findall(r'GetService\(\s*"(\w+)"', text)) - ALLOWED
        if left or re.search(r"GetService\((?!\s*\")", text):
            raise SystemExit(f"{name}.luau ainda fala com o Roblox de verdade ({left}): o adm_check não roda assim")
        out.append((name, text))
    return out


def owner_id():
    return int(re.search(r"^local OWNER = (\d+)", game_check.read(os.path.join(game_check.GAME, "Admin.luau")), re.M).group(1))


def server_script():
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(game_sources()),
        f"local OWNER = {owner_id()}", museum_check.HEAD, SERVER,
    ])


def client_source(name):
    text = screens_check.client_source(name)
    if name == "AdminPanel":
        text = screens_check.swap(text, 'ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Admin")', "_G.Tela.Admin", name)
    if name == "AdminNote":
        text = screens_check.swap(text, 'ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Event")', "_G.Tela.Event", name)
    return text


def screen_script():
    game = [(n, t) for n, t in game_check.modules(game_check.GAME) if n in ("Models", "Registry")]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list([(n, game_check.slim(t)) for n, t in screens_check.shared_sources()]),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, game_check.slim(client_source(n))) for n in screens_check.with_needs(TELA)]),
        "local ICONS_WITHOUT_ID = { " + ", ".join(f'"{n}"' for n in screens_check.icons_without_id()) + " }",
        "local WEAPONS = {" + ", ".join(f'"{w}"' for w in screens_check.WEAPONS) + "}",
        museum_check.HEAD, screens_check.PRELUDE, SCREEN,
    ])


SERVER = r"""
local ok, err = xpcall(function()
	local Config = require(Shared.Config)
	local A, TOP = require(Shared.AdminRules).Numbers, 4242
	-- as três leituras do Roblox de verdade
	r.banning = { pcall(function() return (Players :: any).BanningEnabled end) }
	r.account = { pcall(function() return Players:GetUserIdFromNameAsync("smurfzada27") end) }
	r.group = { pcall(function() return game:GetService("GroupService"):GetGroupInfoAsync(Config.Club.Group).Owner.Id end) }
	r.group[2] = if r.group[1] then { Owner = r.group[2] == OWNER, Id = type(r.group[2]) == "number" and r.group[2] > 0 } else tostring(r.group[2])

	local function signal()
		local s = { list = {} }
		function s:Connect(fn) table.insert(s.list, fn) return { Disconnect = function() end } end
		function s:Fire(...) for _, fn in s.list do task.spawn(fn, ...) end end
		return s
	end
	local people, bans, unbans, sent, disk, heard, owns = {}, {}, {}, {}, {}, nil, {}
	local down = {}
	local function broken(what) if down[what] then error(what .. " fora do ar") end end
	local added = signal()
	_G.Falso = {
		Players = {
			PlayerAdded = added, GetPlayers = function() return people end,
			GetPlayerByUserId = function(_, id) for _, p in people do if p.UserId == id then return p end end return nil end,
			GetUserIdFromNameAsync = function(_, name) task.wait() if name == "Longe_1" then return 77 end error("essa conta não existe") end,
			GetNameFromUserIdAsync = function() return "Longe_1" end,
			BanAsync = function(_, config) task.wait() broken("ban") table.insert(bans, config) end,
			UnbanAsync = function(_, config) task.wait() broken("ban") table.insert(unbans, config) end,
		},
		MessagingService = {
			SubscribeAsync = function(_, topic, fn) task.wait() r.topic = topic heard = fn return { Disconnect = function() end } end,
			PublishAsync = function(_, topic, data) task.wait() broken("messages") table.insert(sent, { topic, HttpService:JSONEncode(data) }) end,
		},
		DataStoreService = { GetDataStore = function(_, name) r.store = name return {
			GetAsync = function(_, key) task.wait() broken("store") return disk[key] end,
			SetAsync = function(_, key, value) task.wait() broken("store") disk[key] = value end,
			RemoveAsync = function(_, key) task.wait() broken("store") disk[key] = nil end,
		} end },
		TextService = { FilterStringAsync = function(_, text, id, context)
			task.wait()
			broken("filter")
			assert(id == OWNER and context == Enum.TextFilterContext.PublicChat, "o filtro recebeu outra coisa")
			return { GetNonChatStringForBroadcastAsync = function() return (string.gsub(text, "feio", "####")) end }
		end },
		GroupService = { GetGroupInfoAsync = function(_, id) assert(id == Config.Club.Group) broken("group") return { Owner = { Id = TOP } } end },
		MarketplaceService = { UserOwnsGamePassAsync = function(_, id, pass) task.wait() return owns[id] == true and pass == Config.Store.Items.Vip.Id end, GetPassOwnershipAsync = function() return { Owned = false } end,
			PromptGamePassPurchaseFinished = signal(), PromptProductPurchaseFinished = signal() },
	}
	local Registry = require(GameFolder.Registry)
	local told, shown, replies, asked = {}, {}, {}, signal()
	local profiles = {}
	Registry.Data = { Get = function(p) return profiles[p] end, Save = function() r.saved = true return true end }
	Registry.RateLimit = { Allow = function() return true end }
	Registry.Economy = { Push = function() end, TopUp = function() end, RefreshSpeed = function() end }
	Registry.Remotes = {
		Store = {}, Admin = { OnServerEvent = asked, FireClient = function(_, who, kind, ...) table.insert(replies, { who.Name, kind, ... }) end },
		Event = { FireAllClients = function(_, kind, data) if kind == "OwnerSay" then table.insert(shown, data.Text) end end, FireClient = function() end },
		NotifyPlayer = function(who, key) table.insert(told, who.Name .. " " .. key) end,
	}
	local function body(name)
		local rig = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
		rig.Name, rig.HumanoidRootPart.Anchored, rig.Parent = name, true, Workspace
		return rig
	end
	local function join(id, name)
		local marks = {}
		local p = { UserId = id, Name = name, DisplayName = name, LocaleId = "pt-br", Parent = Players, Character = body(name), CharacterAdded = signal(), marks = marks,
			GetAttribute = function(_, k) return marks[k] end, SetAttribute = function(_, k, v) marks[k] = v end }
		p.Kick = function(_, text) p.kicked = text end
		profiles[p] = { Data = {}, CanSave = true, Final = false }
		table.insert(people, p)
		added:Fire(p)
		Registry.Store.OnLoaded(p)
		Registry.Admin.OnLoaded(p)
		return p
	end
	Registry.Store, Registry.Admin = require(GameFolder.Store), require(GameFolder.Admin)
	Registry.Admin.Warn = function() end
	Registry.Store.Init()
	Registry.Admin.Init()
	task.wait(0.2)

	local function tag(p)
		local gui = p.Character:FindFirstChild("NameTag")
		local human = p.Character:FindFirstChildOfClass("Humanoid")
		return { gui and gui:GetAttribute("Kind") or "nenhum", human.DisplayDistanceType.Name, gui ~= nil and gui:FindFirstChild("Seal", true) ~= nil, gui and (gui:FindFirstChild("Name", true) :: any).Text or "" }
	end
	local ze = join(5, "Ze")
	local dono = join(OWNER, "Dono")
	task.wait(0.4)
	r.marks = { dono.marks.GameOwner, dono.marks.OwnerSeal, ze.marks.GameOwner == nil and ze.marks.OwnerSeal == nil }
	r.tags = { tag(dono), tag(ze) }
	-- o nome fica em cima da cabeça, com o que houver nela; e o Roblox troca a cabeça quando o visual acaba de carregar
	do
		local HeadTop = require(game:GetService("ReplicatedStorage").Shared.HeadTop)
		local gui, head = dono.Character.NameTag, dono.Character.Head
		local over = gui.StudsOffsetWorldSpace.Y - HeadTop.Of(dono.Character, head, 9)
		local fresh = head:Clone()
		head:Destroy()
		fresh.Parent = dono.Character
		task.wait(0.1)
		r.over = { math.floor(over * 100 + 0.5) / 100, gui.SizeOffset.Y, gui.Adornee == fresh, gui.Adornee ~= nil and gui.Adornee.Parent == dono.Character }
	end
	-- a tela do dono pede, o servidor responde só a ele
	local function ask(who, ...)
		table.clear(replies)
		asked:Fire(who, ...)
		local limit = os.clock() + 3
		while os.clock() < limit do
			local last = replies[#replies]
			if last and last[2] == "Done" then return { last[3], last[4] } end
			if last and (...) == "Look" then return { last[2] } end
			if who ~= dono and os.clock() > limit - 2.6 then break end
			task.wait()
		end
		return { #replies }
	end
	r.stranger = {}
	for _, call in { { "Look" }, { "Say", "All", "oi" }, { "Ban", OWNER, "Forever", "Rude" }, { "Kick", OWNER }, { "Vip", 5, true }, { "Seal", false } } do table.insert(r.stranger, ask(ze, table.unpack(call))[1]) end
	r.quiet = { #shown, #sent, #bans, dono.kicked == nil, next(disk) == nil }
	r.look = ask(dono, "Look")
	for _, row in replies do if row[2] == "State" then r.state = { #row[3].People, row[3].Seal, pcall(function() return HttpService:JSONEncode(row[3]) end) } end end
	r.say = { ask(dono, "Say", "Here", "Oi, gente!"), ask(dono, "Say", "All", "Evento hoje!"), shown[1], shown[2], sent[1] }
	task.wait(A.SayEvery + 0.1)
	r.cut = ask(dono, "Say", "Here", "seu feio")
	down.filter = true
	r.filter = ask(dono, "Say", "Here", "oi")
	down.filter = nil
	r.unsaid = #shown
	heard({ Data = { Kind = "Say", Text = "de outro servidor", From = "outro" } })
	heard({ Data = { Kind = "Say", Text = "o eco do daqui", From = game.JobId } })
	r.other = { shown[3], #shown }
	-- o VIP de presente
	r.vip = { ask(dono, "Vip", 5, true), ze.marks.Vip, tag(ze), Registry.Store.Has(ze, "Vip"), told[#told], disk["5"] and disk["5"].By == OWNER }
	r.novip = { ask(dono, "Vip", 5, false), ze.marks.Vip == nil, tag(ze), Registry.Store.Has(ze, "Vip"), told[#told], disk["5"] == nil }
	owns[6] = true
	local bia = join(6, "Bia")
	task.wait(0.3)
	r.paid = { Registry.Store.Whose(bia, "Vip"), ask(dono, "Look"), ask(dono, "Vip", 6, true), ask(dono, "Vip", 6, false), Registry.Store.Has(bia, "Vip"), tag(bia) }
	disk["8"] = { By = OWNER, At = 1 }
	local leo = join(8, "Leo")
	task.wait(0.3)
	r.gift = { Registry.Store.Whose(leo, "Vip"), leo.marks.Vip }
	r.find = { ask(dono, "Find", "Ninguem"), ask(dono, "Find", "@Longe_1") }
	r.far = { ask(dono, "Vip", 77, true), sent[#sent][2] }
	-- o banimento (o dublê anota o pedido)
	r.self = ask(dono, "Ban", OWNER, "Day", "Rude")
	r.ban = { ask(dono, "Ban", 77, "Forever", "Talk"), bans[1] }
	down.ban = true
	r.bandown = ask(dono, "Ban", 77, "Hour", "Talk")
	down.ban = nil
	r.unban = { ask(dono, "Unban", 77), unbans[1] }
	r.kick = { ask(dono, "Kick", 5), ze.kicked }
	-- o selo desligado: volta o nome comum (o dono não tem VIP)
	r.seal = { ask(dono, "Seal", false), dono.marks.OwnerSeal == nil, dono.marks.GameOwner, tag(dono), disk.Selo and disk.Selo.On }
	r.sealon = { ask(dono, "Seal", true), tag(dono) }
	r.untouched = { r.saved == nil, #bans }
end, function(e) return tostring(e) .. "\n" .. debug.traceback() end)
if not ok then r.err = err end
return HttpService:JSONEncode(out)
"""

SCREEN = r"""
local ok, err = xpcall(function()
	local asked = {}
	_G.Tela.Admin = { FireServer = function(_, ...) table.insert(asked, table.concat({ ... } :: any, " ")) end, OnClientEvent = signal() }
	_G.Tela.Event = { OnClientEvent = signal() }
	_G.Tela.Players.PlayerAdded, _G.Tela.Players.PlayerRemoving = signal(), signal()
	local pump = game:GetService("RunService").Heartbeat:Connect(function(dt) step:Fire(dt) end)
	local Panel, Note, Menu, Hud = require(Client.AdminPanel), require(Client.AdminNote), require(Client.MenuPanel), require(Client.Hud)
	local function answer(...) _G.Tela.Admin.OnClientEvent:Fire(...) end
	local now = os.time()
	local people = {
		{ Id = 1, Name = "Dono_do_Jogo", Display = "Seu Nome", Here = true, Safe = true }, { Id = 2, Name = "Tio_Pombo22", Display = "Tio Pombo", Here = true, Safe = false, Vip = "Given" },
		{ Id = 3, Name = "Dona_Gata_Laranja_20", Display = "Dona Gata Laranja 20", Here = true, Safe = false, Vip = "Paid" }, { Id = 4, Name = "Leo_da_Praia", Display = "Léo", Here = true, Safe = false },
		{ Id = 5, Name = "CapivaraTurbo2016x", Display = "CapivaraTurbo", Here = true, Safe = false }, { Id = 6, Name = "Bia_Relampago", Display = "Bia Relâmpago", Here = true, Safe = false },
	}
	local long = "Oi, gente! Vou reiniciar o servidor em 5 minutos, guardem o malote em casa. Obrigado por jogar com a gente, até já já!"
	local log = {
		{ What = "All", At = now - 60, Text = "Hoje às 19h tem evento novo na praça! Quem vem?" }, { What = "Vip", At = now - 400, Name = "Tio_Pombo22" }, { What = "Ban", At = now - 900, Name = "Fulano_Exemplo", Span = "Day", Why = "Rude" },
		{ What = "Kick", At = now - 1500, Name = "Leo_da_Praia" }, { What = "Unban", At = now - 3000, Name = "Ciclano_Exemplo" }, { What = "Here", At = now - 4000, Text = long },
	}
	player.SetAttribute(player, "LessMotion", true) player.SetAttribute(player, "LessMotionManual", true)
	Panel.Start()
	Panel.Open()
	r.stranger = { find("Admin") == nil, #asked }
	-- o MENU: o botão só na tela do dono
	Hud.On.Owner = Panel.Open
	Locale.Set("pt")
	for _, name in require(Shared.MenuRules).Tiles do Hud.On[name] = function() end end
	player:SetAttribute("Tutorial", 99)
	local human = Instance.new("Humanoid") human.Parent = body
	Menu.Update(snapshot({}))
	Menu.Open() task.wait(0.3)
	r.menuStranger = { Menu.IsOpen(), find("Owner") == nil }
	Menu.Close() task.wait(0.3)
	player:SetAttribute("GameOwner", true)
	Menu.Open() task.wait(0.3)
	r.menuOwner = find("Owner") ~= nil
	view = Vector2.new(812, 375) Menu.Close() task.wait(0.3) Menu.Open() task.wait(0.3)
	shot("menu_812")
	press[find("Owner")]() task.wait(0.4)
	r.opens = { find("Admin") ~= nil, asked[#asked] }
	Panel.Open() -- já aberta: nada
	panels.AdminScrim:Destroy()
	PanelKit.CloseCurrent()
	task.wait(0.3)
	r.shots = 0
	for _, lang in { "pt", "en" } do
		Locale.Set(lang)
		for _, size in { { 1280, 720 }, { 812, 375 }, { 390, 844 } } do
			view = Vector2.new(size[1], size[2])
			workspace.CurrentCamera = workspace.CurrentCamera
			local function look(name) task.wait(0.12) shot(name .. "_" .. size[1] .. (if lang == "en" then "_en" else "")) r.shots += 1 end
			Panel.Open()
			answer("State", { People = people, Log = log, Seal = true })
			answer("Done", true)
			find("Paper").Text.Text = log[1].Text
			look("recado")
			tap("TabPeople") look("pessoas")
			tap("Person2") look("dado")
			tap("Back")
			answer("Person", { Id = 9, Name = "Fulano_Exemplo", Display = "Fulano_Exemplo", Here = false, Safe = false }) look("fora")
			tap("Back") tap("Person1") look("protegida")
			tap("Back") tap("Person4") tap("Ban") tap("SpanDay") tap("WhyRude") look("banir")
			local before = #asked
			tap("Ban")
			local first = #asked - before
			task.wait(0.5) tap("Ban")
			r.twice = { first, asked[#asked] }
			answer("Done", true, "ADM_BAN_DONE", { name = "Leo_da_Praia" })
			tap("TabLog") look("registro")
			tap("CloseButton") task.wait(0.2)
		end
	end
	r.toast = toasts[#toasts]
	-- o recado: na coluna dos avisos, sem botão nenhum, esperando a janela fechar
	Locale.Set("pt")
	local gui = Instance.new("ScreenGui") gui.Name, gui.Parent = "AvenidaToasts", playerGui
	local column = Instance.new("Frame") column.Name, column.Size, column.BackgroundTransparency, column.Parent = "Toasts", UDim2.fromOffset(440, 10), 1, gui
	column.AnchorPoint, column.Position = Vector2.new(0.5, 0), UDim2.new(0.5, 0, 0, 66)
	local list = Instance.new("UIListLayout") list.HorizontalAlignment, list.Parent = Enum.HorizontalAlignment.Center, column
	UIKit.autoScale(column)
	Note.Start({ Host = column, Order = function() return 1 end })
	Panel.Open() task.wait(0.2)
	_G.Tela.Event.OnClientEvent:Fire("OwnerSay", { Text = long })
	task.wait(1)
	r.waits = column:FindFirstChild("OwnerNote") == nil
	PanelKit.CloseCurrent() task.wait(0.8)
	local note = column:FindFirstChild("OwnerNote")
	r.note = { note ~= nil, note and note:FindFirstChildWhichIsA("GuiButton", true) == nil, note and note.Card.Text.Text == long }
	task.wait(require(Shared.AdminRules).Numbers.Note.Stay[2] + 1)
	r.gone = column:FindFirstChild("OwnerNote") == nil
	r.lines = {}
	for _, size in { { 1280, 720 }, { 812, 375 }, { 390, 844 } } do
		view = Vector2.new(size[1], size[2])
		UIKit.autoScale(column)
		local box = Note.Build(column, long)
		local text = box.Card.Text
		local need = TextService:GetTextSize(long, text.TextSize, text.Font, Vector2.new(text.Size.X.Offset, 1e4)).Y
		table.insert(r.lines, { size[1], math.floor(need), math.floor(box.Card.Size.Y.Offset + text.Size.Y.Offset), box.Size.X.Offset })
		out.shots["aviso_" .. size[1]] = { w = view.X, h = view.Y, lang = "pt", tree = round(dump(gui)) }
		box:Destroy()
	end
	pump:Disconnect()
end, function(e) return tostring(e) .. "\n" .. debug.traceback() end)
if not ok then r.err = err end
return answer_(out)
"""


def rows(tests):
    bad = [0, 0]
    for ok, text in tests:
        bad[0 if ok else 1] += 1
        print(("ok     " if ok else "FALHOU ") + text)
    return bad


def check_server(result):
    g = result["r"].get
    if g("err"):
        return rows([(False, f"servidor: a conferência roda até o fim ({g('err')})")])
    vip, novip = g("vip"), g("novip")
    ban = (g("ban") or [None, {}])[1] or {}
    return rows([
        (g("banning") == [True, True], f"o banimento está ligado no lugar publicado ({g('banning')})"),
        (g("account") == [True, owner_id()], f"o número do Admin é o da conta do dono ({g('account')[0]})"),
        (g("group")[0] and g("group")[1] == {"Owner": False, "Id": True}, f"o Roblox diz quem é o dono do grupo, e não é a mesma conta ({g('group')})"),
        (g("topic") == "AdmRecado" and g("store") == "AdmVip_v1", f"o canal e a DataStore ({g('topic')}, {g('store')})"),
        (g("marks") == [True, True, True], f"só o dono ganha o painel e o selo ({g('marks')})"),
        (g("tags") == [["Owner", "None", True, "Dono"], ["Plain", "None", False, "Ze"]], f"o selo num corpo de verdade; os outros só com o nome ({g('tags')})"),
        (g("over") == [0.35, 0.5, True, True], f"o pé da etiqueta acima da cabeça, e presa na cabeça nova quando o Roblox troca ({g('over')})"),
        (g("stranger") == [0] * 6 and g("quiet") == [0, 0, 0, True, True], f"quem não é o dono: silêncio, e nada acontece ({g('stranger')}, {g('quiet')})"),
        (g("look") == ["State"] and g("state")[:3] == [2, True, True], f"o painel recebe as pessoas, e a resposta cabe num remoto ({g('state')[:3]})"),
        (g("say")[0] == [True, "ADM_SAY_DONE"] and g("say")[1] == [True, "ADM_SAY_DONE"] and g("say")[2:4] == ["Oi, gente!", "Evento hoje!"], f"o recado sai ({g('say')[:4]})"),
        (g("say")[4][0] == "AdmRecado" and json.loads(g("say")[4][1])["Text"] == "Evento hoje!" and len(g("say")[4][1]) < 1000, f"e vai para os outros servidores ({g('say')[4]})"),
        (g("cut") == [False, "ADM_FILTER_CUT"] and g("filter") == [False, "ADM_FILTER_DOWN"] and g("unsaid") == 2, f"o filtro cortou ou caiu: não sai ({g('cut')}, {g('filter')})"),
        (g("other") == ["de outro servidor", 3], f"o dos outros aparece, o eco do daqui não ({g('other')})"),
        (vip[0] == [True, "ADM_VIP_DONE"] and vip[1] is True and vip[2] == ["Vip", "None", True, "Ze"] and vip[3] and vip[4] == "Ze ADM_VIP_GOT" and vip[5], f"o VIP de presente vale na hora, com o nome dourado ({vip})"),
        (novip[0] == [True, "ADM_NOVIP_DONE"] and novip[1] and novip[2] == ["Plain", "None", False, "Ze"] and not novip[3] and novip[4] == "Ze ADM_VIP_OVER" and novip[5], f"tirou: volta o nome comum ({novip})"),
        (g("paid")[0] == "Paid" and g("paid")[4] is True and g("paid")[5][0] == "Vip", f"quem comprou continua com o dele ({g('paid')})"),
        (g("gift") == ["Given", True], f"o presente guardado chega na entrada ({g('gift')})"),
        (g("find") == [[False, "ADM_NAME_NONE"], [True]], f"achar pelo nome ({g('find')})"),
        (g("far")[0] == [True, "ADM_VIP_DONE"] and '"Kind":"Vip"' in g("far")[1], f"VIP para quem está em outro servidor ({g('far')})"),
        (g("self") == [False, "ADM_SELF"], f"o dono não bane a si mesmo ({g('self')})"),
        (g("ban")[0] == [True, "ADM_BAN_DONE"] and ban.get("UserIds") == [77] and ban.get("Duration") == -1 and ban.get("ApplyToUniverse") is True and " / " in ban.get("DisplayReason", ""), f"o pedido de banimento (dublê): {ban}"),
        (g("bandown") == [False, "ADM_BAN_DOWN"], f"o Roblox recusou: o dono sabe ({g('bandown')})"),
        (g("unban")[0] == [True, "ADM_UNBAN_DONE"] and g("unban")[1] == {"UserIds": [77], "ApplyToUniverse": True}, f"tirar o banimento ({g('unban')})"),
        (g("kick")[0] == [True, "ADM_KICK_DONE"] and "dono do jogo" in (g("kick")[1] or ""), f"expulsar, com um texto educado ({g('kick')})"),
        (g("seal") == [[True], True, True, ["Plain", "None", False, "Dono"], False], f"o selo desligado some, e o painel continua ({g('seal')})"),
        (g("sealon") == [[True], ["Owner", "None", True, "Dono"]], f"e volta ({g('sealon')})"),
        (g("untouched") == [True, 1], f"nenhum save foi tocado ({g('untouched')})"),
        (not [x for x in result["logs"] if "Admin" in x["text"] or "NameTag" in x["text"] or "Store" in x["text"]], f"nenhum erro no Output ({result['logs'][:3]})"),
    ])


def sizes(node, scale=1.0, out=None):
    """(texto, tamanho em pixels da tela) de cada texto da árvore, com a mesma conta do estudo de composição: a letra que cabe na caixa."""
    out = [] if out is None else out
    for child in node.get("children") or []:
        if child.get("class") == "UIScale":
            scale *= child.get("scale", 1)
    if node.get("m") and node.get("visible", True) and not node.get("scaled"):
        out.append((node["text"], node.get("textSize", 0) * scale))
    for child in node.get("children") or []:
        sizes(child, scale, out)
    return out


def check_screen(result):
    g = result["r"].get
    if g("err"):
        return rows([(False, f"tela: a conferência roda até o fim ({g('err')})")])
    small = sorted({(t[:24], round(px, 1)) for shot in result["shots"].values() for t, px in sizes(shot["tree"]) if 0 < px < 11.9})
    return rows([
        (g("stranger") == [True, 0], f"quem não é o dono não abre a janela ({g('stranger')})"),
        (g("menuStranger") == [True, True] and g("menuOwner") is True, f"o botão DONO só no MENU dele ({g('menuStranger')}, {g('menuOwner')})"),
        (g("opens") == [True, "Look"], f"o botão abre o painel, e ele pergunta ao servidor ({g('opens')})"),
        (g("shots") == 42, f"as sete telas em três tamanhos e nas duas línguas ({g('shots')})"),
        (g("twice") == [0, "Ban 4 Day Rude"], f"banir pede dois toques ({g('twice')})"),
        (g("toast") == "Banned: Leo_da_Praia", f"o aviso da resposta ({g('toast')})"),
        (not small, f"nenhuma letra menor que 12 px ({small[:6]})"),
        (g("waits") is True and g("note") == [True, True, True] and g("gone") is True, f"o recado espera a janela fechar, não tem botão e some sozinho ({g('waits')}, {g('note')}, {g('gone')})"),
        (all(need <= room and wide * 0.55 <= 390 or w > 1000 for w, need, room, wide in g("lines") or [[0, 9, 0, 0]]) and all(need <= room for _, need, room, _ in g("lines")), f"as 120 letras cabem no cartão, com a medida do Roblox ({g('lines')})"),
        (not [x for x in result["logs"] if x["kind"] == "MessageError"], f"nenhum erro no Output ({[x for x in result['logs'] if x['kind'] == 'MessageError'][:3]})"),
    ])


def main():
    parts = []
    if "--tela" not in sys.argv:
        parts.append(("do servidor", server_script(), check_server))
    if "--servidor" not in sys.argv:
        parts.append(("da tela", screen_script(), check_screen))
    if "--script" in sys.argv:
        print("\n\n-- ======== a outra parte ========\n\n".join(p[1] for p in parts))
        return 0
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda p: game_check.run_one(p[0], p[1], "180s"), parts))
    good, wrong = 0, 0
    for (name, _, check), result in zip(parts, results):
        print(f"\n--- {name}")
        a, b = check(result) if result else (0, 1)
        good, wrong = good + a, wrong + b
        if result and result.get("shots") and "--dump" in sys.argv:
            with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False)
    print(f"\n{good} ok, {wrong} falharam")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
