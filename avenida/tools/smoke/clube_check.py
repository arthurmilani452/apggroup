#!/usr/bin/env python3
"""
Confere a COMUNIDADE e o LIKE (Config.Club) num servidor do Roblox de verdade (Open Cloud, Luau Execution).

    python3 avenida/tools/smoke/clube_check.py              # as duas partes ao mesmo tempo (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/clube_check.py --servidor   # só o servidor
    python3 avenida/tools/smoke/clube_check.py --telas      # só as telas (com --dump <a.json> guarda as árvores para desenhar)
    python3 avenida/tools/smoke/clube_check.py --servidor --script   # só imprime o script Luau que seria enviado

Servidor: primeiro pergunta ao motor (ReflectionService) se cada função do grupo existe com esse nome e esses argumentos, e ao Roblox se o grupo do Config é o do
estúdio e o que ele responde de uma conta que não é dele. Depois, os sistemas de verdade (Economy, Plots, Bonus, Carry, Feedback e Club) com malotes entregues no
terreno de cada um: o bônus só nas lojas, o prêmio uma vez, a mentira, a hora da pergunta e a vez de cada cartãozinho. Os jogadores são tabelas (quem responde se cada
um é do grupo é o teste, com uma guarda para o servidor e outra para a tela, como no Roblox) e o Data é um gravador: nenhum DataStore é tocado.
Telas: o mesmo motor do screens_check, com a faixa da janela PRESENTES nos três jeitos e os dois cartões, em seis tamanhos e nas duas línguas.
Não exercitado aqui: a janela de entrar no grupo (só existe na tela de uma pessoa de verdade), alguém entrando de verdade, o dedo, o som e o save de verdade.
"""
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import casa_check  # noqa: E402
import game_check  # noqa: E402
import screens_check  # noqa: E402

EXTRA_SYSTEMS = ("Bonus", "Feedback", "Club")
SIZES = ("pc", "celular", "empe", "iphone", "tablet", "tv")


def patched(name, text):
    """A porta que só o teste usa: o pedido da tela, que num RemoteFunction não dá para chamar de fora."""
    if name == "Club":
        text = screens_check.swap(text, "\tRegistry.Remotes.Club.OnServerInvoke = function(", "\tClub.Call = function(", name)
        text = screens_check.swap(text, "\t\treturn call(player, extra)\n\tend\n", "\t\treturn call(player, extra)\n\tend\n\tRegistry.Remotes.Club.OnServerInvoke = Club.Call\n", name)
    return text


def build_servidor():
    casa_check.WANTED = tuple(casa_check.WANTED) + tuple(s for s in EXTRA_SYSTEMS if s not in casa_check.WANTED)
    names = ", ".join(json.dumps(s) for s in casa_check.systems())
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list([(n, patched(n, t)) for n, t in casa_check.game_sources()]),
        f"local SYSTEMS = {{ {names} }}",
        casa_check.HOOK, game_check.default_data(), casa_check.HEAD, casa_check.BODY, SERVER, casa_check.TAIL,
    ])


SERVER = r"""
	machines() scenes()
	local Club, C = Registry.Club, Config.Club
	local states, sent, logs, played = {}, {}, {}, {}
	Registry.Tutorial = { Step = function(p) return p.profile.Data.Tutorial end, OnRobbed = function() end, OnDelivered = function() end }
	Registry.Remotes.State = { FireClient = function(_, who, state) states[who.Name] = state end }
	Registry.Remotes.Event = { FireClient = function(_, who, kind, data) table.insert(sent, { who = who.Name, kind = kind, data = data }) end }
	Registry.Analytics.Log = function(who, name, value, fields) table.insert(logs, { who.Name, name, value, fields and fields.cartao or "" }) end
	Registry.Data.PlayTimeNow = function(p) return played[p] or 5000 end

	-- 0) o motor tem cada função que o jogo chama, com esses argumentos; e o grupo é o do estúdio
	local Reflection, GroupService = game:GetService("ReflectionService"), game:GetService("GroupService")
	local function method(class, name)
		for _, m in Reflection:GetMethodsOfClass(class) do
			if m.Name == name then
				local list = {}
				for _, q in m.Parameters do table.insert(list, q.Name) end
				return table.concat(list, " ")
			end
		end
		return "não existe"
	end
	local function event(class, name)
		for _, e in Reflection:GetEventsOfClass(class) do if e.Name == name then return true end end
		return false
	end
	r.engine = { mine = method("Player", "IsInGroupAsync"), role = method("GroupService", "GetRolesInGroupAsync"), join = method("GroupService", "PromptJoinAsync") }
	r.tap = select(2, pcall(event, "UserInputService", "TouchTapInWorld"))
	local status = {}
	for _, one in Enum.GroupMembershipStatus:GetEnumItems() do table.insert(status, one.Name) end
	table.sort(status)
	r.status = table.concat(status, " ")
	local fine, info = pcall(GroupService.GetGroupInfoAsync, GroupService, C.Group)
	r.group = { fine, fine and info.Name or tostring(info) }
	local asked, roles = pcall(GroupService.GetRolesInGroupAsync, GroupService, 1, C.Group) -- a conta "Roblox": pública, e não é do estúdio
	r.roles = { asked, if asked then type(roles) == "table" and type(roles.IsMember) or type(roles) else tostring(roles), asked and roles.IsMember }
	local remotes = ReplicatedStorage:FindFirstChild("Remotes")
	r.remote = remotes and remotes:FindFirstChild("Club") and remotes.Club.ClassName
	r.default = defaultData().Club

	-- uma pessoa. member = já é do grupo. O Roblox dela guarda uma resposta por lado
	local function join(name, over, member)
		local p = fake(name, over)
		p.UserId = 9e9 + #people
		p.profile.CanSave, p.profile.Final = true, false
		p.Member, p.Asks = member == true, 0
		p.IsInGroupAsync = function(self, id)
			self.Asks += 1
			if id ~= C.Group then error("grupo errado") end
			task.wait(0.1)
			if self.Kept == nil then self.Kept = self.Member end
			return self.Kept
		end
		p.CharacterAdded = noop
		Plots.Assign(p)
		return p
	end
	local function call(p, ...) task.wait(1 / C.UseRate + 0.03) return Club.Call(p, ...) end
	local function state(p) Economy.Push(p) task.wait(0.3) return states[p.Name] end
	local function cookies(p) return (p.profile.Data.Looks or {}).Cookies or 0 end
	local function last(who, kind) for k = #sent, 1, -1 do if sent[k].who == who.Name and sent[k].kind == kind then return sent[k].data end end return nil end
	local function deliver(p, amount, kind, from) -- um malote já no terreno dele. Devolve quanto entrou e o cartão que veio no aviso
		pivot(p, baseOf(Plots.IndexOf(p)) * CFrame.new(0, 0.1 + standing(p), 20))
		local wallet = p.profile.Data.Wallet
		local gave = Carry.Give(p, if kind == "invasion" then { Kind = "invasion", Amount = amount, VictimId = from } else { Kind = "shop", ShopId = "Padaria", Amount = amount })
		if not gave then return -1, "não pegou" end
		waitFor(function() return not Carry.IsCarrying(p) end, 3)
		local told = last(p, "Delivered") or {}
		return p.profile.Data.Wallet - wallet, told.club or (told.rate and "Rate") or ""
	end
	local grown = { Tutorial = 6, House = 1, Wallet = 1000, Rated = 2 }

	-- 1) quem não é do grupo: a tela conta, o servidor não pergunta nada; o convite vem na segunda entrega boa, uma vez
	local ana = join("Ana", grown)
	call(ana, "Out")
	r.out = { state(ana).Club, { deliver(ana, 100) }, { deliver(ana, 100) } }
	r.unasked = ana.Asks
	call(ana, "Seen", "Club")
	r.shown = { ana.profile.Data.Club.Asked, { deliver(ana, 500) }, ana.Asks }
	-- entrou pela janela do jogo: a primeira pergunta do servidor é agora
	ana.Member = true
	local ok_, got = call(ana, "Take", true)
	r.joined = { ok_, got and got.cookies, cookies(ana), ana.profile.Data.Club.Paid, ana.Asks }
	r.after = { state(ana).Club, { deliver(ana, 100) } }
	r.raid = (deliver(ana, 100, "invasion", 1)) -- do cofre dos outros, sem bônus
	local again, zero = call(ana, "Take", true)
	r.once = { again, zero and zero.cookies, cookies(ana) }

	-- 2) já era do grupo: só o lembrete de curtir; o prêmio espera ela pegar
	local beto = join("Beto", grown, true)
	r.member = { call(beto, "Member"), cookies(beto), state(beto).Club, { deliver(beto, 100) } }
	call(beto, "Seen", "Like")
	r.liked = { beto.profile.Data.Club.Liked, beto.profile.Data.Club.Asked, { deliver(beto, 300) } }
	-- três pedidos juntos, um prêmio
	local paid = 0
	for _ = 1, 3 do
		task.spawn(function()
			local _, prize = Club.Call(beto, "Take", false)
			paid += if type(prize) == "table" then prize.cookies else 0
		end)
	end
	task.wait(1)
	r.together = { paid, cookies(beto) }
	-- saiu do grupo: na próxima visita o bônus acaba
	Club.OnPlayerRemoving(beto)
	beto.Member, beto.Kept = false, nil
	call(beto, "Out")
	r.gone = { state(beto).Club, (deliver(beto, 100)), cookies(beto) }

	-- 3) a mentira: as duas guardas respondem não (a segunda é a do Roblox de verdade), e insistir não pergunta de novo
	local caio = join("Caio", grown)
	local lied, why_ = call(caio, "Take", true)
	r.lie = { lied, why_, cookies(caio), caio.profile.Data.Club.Paid, caio.Asks }
	for _ = 1, 20 do Club.Call(caio, "Take", true) end
	r.insist = { cookies(caio), caio.Asks, (deliver(caio, 100)) }
	local odd = 0
	for _, what in { "Pay", "", 5, true } do if call(caio, what, what) ~= nil then odd += 1 end end
	r.odd = odd

	-- 4) quem é novo: o primeiro convite da vida vem antes da nota rápida, que espera; no segundo, a visita é da nota. E na lição não há nada
	local davi = join("Davi", { Tutorial = 6, House = 1, Wallet = 1000, Rated = 0 })
	played[davi] = 120 -- dois minutos de jogo: a nota rápida só vem com seis
	call(davi, "Out")
	r.first = { select(2, deliver(davi, 100)), select(2, deliver(davi, 100)) }
	call(davi, "Seen", "Club")
	table.insert(r.first, (select(2, deliver(davi, 100))))
	local lia = join("Lia", { Tutorial = 6, House = 1, Wallet = 1000, Rated = 0, Club = { Paid = false, Asked = 1, Liked = 0 } })
	call(lia, "Out")
	r.rate = { select(2, deliver(lia, 100)), select(2, deliver(lia, 100)), select(2, deliver(lia, 100)) }
	local eva = join("Eva", { Tutorial = 3, House = 1, Wallet = 1000, Rated = 2 }, true)
	r.lesson = { call(eva, "Take", true), cookies(eva), state(eva).Club == nil, select(2, deliver(eva, 100)) }
	-- um save que não grava
	local nina = join("Nina", grown, true)
	nina.profile.CanSave = false
	r.locked = { (call(nina, "Take", true)), cookies(nina) }
	r.logs = logs
	r.json = pcall(function() return HttpService:JSONEncode({ ana.profile.Data, beto.profile.Data }) end)
"""

TELAS = r"""
_G.Tela.Remotes.FindFirstChild = function() return nil end
_G.Tela.UserInputService.TouchTapInWorld = signal()
_G.Tela.GiftScene = { Play = function() return false end }
local ok, err = pcall(function()
	Locale.Set("pt")
	player:SetAttribute("LessMotion", true)
	local U, STATUS = require(Shared.ClubLook).Card, Enum.GroupMembershipStatus
	local member, click, prompts, asked, reply = false, STATUS.Joined, 0, {}, { true, { cookies = 3 } }
	player.IsInGroupAsync = function(_, id) return id == Config.Club.Group and member end
	_G.Tela.GroupService = { PromptJoinAsync = function(_, id) prompts += if id == Config.Club.Group then 1 else 100 task.wait(0.3) return click end }
	_G.Tela.Club = { InvokeServer = function(_, what, extra)
		table.insert(asked, what .. (if extra ~= nil then " " .. tostring(extra) else ""))
		task.wait(0.1)
		if what == "Member" then return true end
		if what == "Take" then return table.unpack(reply) end
		return nil
	end }
	_G.Tela.Gifts = { InvokeServer = function() return false end }
	_G.Tela.HomeGuards = { InvokeServer = function() return false end }
	local Hud, Club, Card, Rate, Gifts, Panel = require(Client.Hud), require(Client.Club), require(Client.ClubCard), require(Client.RateCard), require(Client.Gifts), require(Client.GiftPanel)
	local hudGui = Instance.new("ScreenGui")
	hudGui.Name, hudGui.Parent = "AvenidaHud", playerGui
	player.CharacterAdded = signal()
	Hud.Mount(hudGui)
	local host = UIKit.create("Frame", { Name = "Toasts", Size = UDim2.fromOffset(400, 200), BackgroundTransparency = 1, Parent = hudGui })
	Rate.Start(host)
	Gifts.Start({ Host = host, Order = function() return 1 end, Gallery = function() end })
	local now = function() return Workspace:GetServerTimeNow() end
	local function send(club)
		local s = snapshot({ Club = club, Gifts = { Since = now() - 1000, Got = 1, Turn = now() + 9e4, Income = 100, Count = 5 }, Looks = { Cookies = 2, Own = {}, On = "" } })
		Hud.Update(s) Club.SetSnapshot(s) Gifts.SetSnapshot(s)
	end
	local VIEWS = { pc = Vector2.new(1280, 720), celular = Vector2.new(844, 390), empe = Vector2.new(390, 844), iphone = Vector2.new(832, 440), tablet = Vector2.new(1180, 820), tv = Vector2.new(1920, 1080) }
	local function screen(name)
		view = VIEWS[name]
		_G.Tela.UserInputService.TouchEnabled = name ~= "pc" and name ~= "tv"
	end
	local function card() local home = playerGui:FindFirstChild(Card.Name) return home and home:FindFirstChildWhichIsA("Frame") end
	local function strip() return find("GiftPanel").Body:FindFirstChild("Club") end
	local function words(b) return b:FindFirstChildOfClass("TextLabel").Text end
	-- a letra de cada texto à vista, em pixels da tela, e o que passa da peça que o segura
	local small, outside = {}, {}
	local function read(name, piece)
		local air = Vector2.one * 16 * UIKit.currentScale() -- o X e a figurinha saem um pouco da beirada de propósito
		local a, b = piece.AbsolutePosition - air, piece.AbsolutePosition + piece.AbsoluteSize + air
		for _, d in piece:GetDescendants() do
			if d:IsA("GuiObject") and d.AbsoluteSize.X > 0 then
				local up, seen = d, true
				while up ~= piece do seen = seen and (not up:IsA("GuiObject") or up.Visible) up = up.Parent end
				if seen and d.Name ~= "TouchArea" and d.Rotation == 0 and (d.AbsolutePosition.X < a.X or d.AbsolutePosition.Y < a.Y or d.AbsolutePosition.X + d.AbsoluteSize.X > b.X or d.AbsolutePosition.Y + d.AbsoluteSize.Y > b.Y) then
					table.insert(outside, name .. " " .. d.Name)
				end
				if seen and d:IsA("TextLabel") and d.Text ~= "" then
					local lines = if d.TextWrapped and d.Name == "Say" then 2 else 1
					local size = d.TextBounds.Y / lines
					if not d.TextFits or size < 10.5 then table.insert(small, name .. " " .. d.Name .. " " .. math.floor(size * 10) / 10) end
				end
			end
		end
	end

	-- 1) a tela olha primeiro e conta: não é do grupo
	screen("pc")
	Club.Start({ Host = host })
	send({ Member = false, Paid = false })
	task.wait(1)
	r.look = { table.concat(asked, ","), Club.Mine() == false, Hud.Waiting().Gifts or 0 }
	-- 2) a faixa nos três jeitos, nos seis tamanhos e nas duas línguas
	local cells = {}
	for _, case in { { "entrar", false, false }, { "pegar", true, false }, { "recebido", true, true } } do
		for _, size in { "pc", "celular", "empe", "iphone", "tablet", "tv" } do
			for _, lang in { "pt", "en" } do
				screen(size)
				Locale.Set(lang)
				send({ Member = case[2], Paid = case[3] })
				Gifts.Open()
				task.wait(0.3)
				local name = "faixa_" .. case[1] .. "_" .. size .. "_" .. lang
				read(name, strip())
				if lang == "pt" and case[1] == "entrar" then table.insert(cells, math.floor(find("Gift12").Size.Y.Offset)) end
				if size == "pc" or size == "celular" or size == "empe" then shot(name) end
				Panel.Close()
				settle()
			end
		end
	end
	r.cells = cells
	Locale.Set("pt")
	screen("pc")
	send({ Member = true, Paid = false })
	r.bell = Hud.Waiting().Gifts or 0
	send({ Member = false, Paid = false })
	r.noBell = Hud.Waiting().Gifts or 0
	-- 3) fechou a janela sem entrar: nada. Entrou: dois toques, uma janela, um pedido, o recado e o carimbo
	Gifts.Open() task.wait(0.3)
	table.clear(asked)
	click = STATUS.None
	local before = #toasts
	press[strip().Go]() task.wait(0.6)
	r.closed = { prompts, #asked, #toasts - before, words(strip().Go) }
	click = STATUS.Joined
	press[strip().Go]() press[strip().Go]() task.wait(0.8)
	r.entered = { prompts, table.concat(asked, ","), #toasts - before, toasts[#toasts], strip().Go.Visible, strip().Stamp.Visible, strip().Seal.Visible }
	Panel.Close() settle()

	-- 4) os dois cartões, nos seis tamanhos e nas duas línguas: inteiros, pequenos e com a letra que se lê
	local big = {}
	for _, kind in { "Club", "Like" } do
		for _, size in { "pc", "celular", "empe", "iphone", "tablet", "tv" } do
			for _, lang in { "pt", "en" } do
				screen(size)
				Locale.Set(lang)
				Card.Show(kind)
				task.wait(0.15)
				local one, name = card(), "cartao_" .. kind .. "_" .. size .. "_" .. lang
				local x, y, s = one.Position.X.Offset, one.Position.Y.Offset, one.AbsoluteSize
				local over = 13 * UIKit.currentScale() -- o X
				if x < 0 or y < over or x + s.X + over > view.X or y + s.Y > view.Y or s.X * s.Y > view.X * view.Y * 0.12 then table.insert(big, name .. " " .. tostring(s)) end
				read(name, one)
				if size == "pc" or size == "celular" then out.shots[name] = { w = view.X, h = view.Y, lang = lang, tree = round(dump(playerGui[Card.Name])) } end
				Card.Close()
				task.wait(0.05)
			end
		end
	end
	r.big, r.small, r.outside = table.concat(big, " | "), table.concat(small, " | "), table.concat(outside, " | ")
	Locale.Set("pt")
	screen("celular")
	-- 5) os jeitos de sair: o X, um toque fora (depois de dar tempo de ler), sozinho, e uma janela aberta
	local function open(kind) Card.Show(kind) task.wait(U.Arm + 0.1) return card() end
	table.clear(asked)
	press[open("Like"):FindFirstChild("Cross", true)]() task.wait(0.1)
	r.cross = card() == nil
	open("Like")
	_G.Tela.UserInputService.TouchTapInWorld:Fire(Vector2.new(400, 200), false)
	local early = card() ~= nil
	task.wait(U.Read)
	_G.Tela.UserInputService.TouchTapInWorld:Fire(Vector2.new(400, 200), false) task.wait(0.1)
	r.tapped = { early, card() == nil }
	local stay = U.Stay
	U.Stay = 1
	open("Like") task.wait(1)
	r.alone = card() == nil
	U.Stay = stay
	open("Like")
	send({ Member = true, Paid = true }) Gifts.Open() task.wait(0.6)
	r.covered = card() == nil
	Panel.Close() settle()
	local seen = {}
	for _, one in asked do seen[one] = (seen[one] or 0) + 1 end
	r.seen = seen
	-- o BELEZA!: fecha, e mais nada
	table.clear(asked)
	before = #toasts
	local was = prompts
	press[open("Like"):FindFirstChild("Go", true)]() task.wait(0.4)
	r.ok = { card() == nil, prompts - was, #toasts - before, table.concat(asked, ",") }
	-- 6) a vez dele: com o respiro depois de outro cartãozinho, e quem é do grupo nunca vê o convite
	local Turn, note = require(Client.ScreenTurn), Config.Tomorrow.Note
	local apart = note.Apart
	Turn.Left("AvenidaRate")
	r.resting = Card.Delivered({ amount = 100, club = "Like" })
	note.Apart = 0
	r.turn = { Card.Delivered({ amount = 100, club = "Club" }), Card.Delivered({ amount = 100 }), Card.Delivered({ amount = 100, club = "Outro" }), Card.Delivered({ amount = 100, club = "Like" }) }
	task.wait(U.Settle + 0.8)
	r.came = { card() ~= nil and card().Name, Rate.Free("AvenidaRate"), Rate.Free("AvenidaAmanha") }
	Card.Close()
	note.Apart = apart
	task.wait(0.2)
	r.left = playerGui:FindFirstChild(Card.Name) == nil
	for _, c in panels:GetChildren() do if c:IsA("GuiObject") then r.left = false end end
	hudGui:Destroy()
end)
if not ok then r.err = tostring(err) end
playerGui:Destroy() Client:Destroy()
return answer_(out)
"""


def client_source(name, usual=screens_check.client_source):
    text = usual(name)
    if name in ("Club", "ClubCard"):  # quem confere e paga é o servidor: aqui, o do teste
        old = 'ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Club", 20) :: any'
        text = screens_check.swap(text, old, "_G.Tela.Club :: any", name)
    if name == "Club":  # a janela do grupo só existe na tela de uma pessoa
        text = screens_check.swap(text, 'game:GetService("GroupService")', "(setmetatable({}, { __index = function(_, k) return _G.Tela.GroupService[k] end }) :: any)", name)
    if name == "RateCard":
        text = screens_check.swap(text, 'ReplicatedStorage:WaitForChild("Remotes")', "(_G.Tela.Remotes :: any)", name)
    return text


def build_telas():
    screens_check.client_source = client_source
    screens_check.MODULES = screens_check.with_needs(("PanelKit", "JunkShop", "DeliveryCard", "Gifts", "GiftPanel", "ClubCard"))
    return screens_check.build_script(TELAS)


def judge(result):
    lines = []

    def row(ok, text):
        lines.append((bool(ok), text))

    return result["r"].get, row, lines


def check_servidor(result):
    get, row, lines = judge(result)
    row(all(i["ok"] for i in result["inits"]), f"os sistemas ligam ({[i for i in result['inits'] if not i['ok']] or len(result['inits'])})")
    row(not get("err"), f"a conferência roda até o fim {get('err') or ''}")
    row(get("engine") == {"mine": "groupId", "role": "userId groupId", "join": "groupId"}, f"o motor tem as três funções do grupo, com esses argumentos ({get('engine')})")
    row(get("status") == "AlreadyMember JoinRequestPending Joined None" and get("tap") is True, f"e as respostas da janela e o toque no mundo ({get('status')}, {get('tap')})")
    row(get("group") == [True, "Critter Club Studios"], f"o número do Config é o do grupo do estúdio ({get('group')})")
    row(get("roles") == [True, "boolean", False], f"a segunda chance responde de verdade, e de uma conta de fora diz que não ({get('roles')})")
    row(get("remote") == "RemoteFunction" and get("default") == {"Paid": False, "Asked": 0, "Liked": 0}, f"o pedido e o campo do save ({get('remote')}, {get('default')})")
    row(get("out") == [{"Member": False, "Paid": False}, [100, ""], [100, "Club"]], f"de fora do grupo: sem bônus, e o convite na segunda entrega boa ({get('out')})")
    row(get("unasked") == 0 and get("shown") == [1, [500, ""], 0], f"apareceu uma vez, e o servidor não perguntou nada até aqui ({get('unasked')}, {get('shown')})")
    row(get("joined") == [True, 3, 3, True, 1], f"entrou: a primeira pergunta do servidor, três biscoitos e a marca no save ({get('joined')})")
    row(get("after") == [{"Member": True, "Paid": True}, [105, ""]], f"e as lojas rendem 5% a mais ({get('after')})")
    row(get("raid") == 100, f"do cofre de outro jogador, sem bônus ({get('raid')})")
    row(get("once") == [True, 0, 3], f"o segundo pedido não paga ({get('once')})")
    row(get("member") == [True, 0, {"Member": True, "Paid": False}, [105, "Like"]], f"já era do grupo: o bônus na hora, o prêmio esperando, e só o lembrete de curtir ({get('member')})")
    row(get("liked") == [1, 0, [315, ""]], f"um cartão por visita ({get('liked')})")
    row(get("together") == [3, 3], f"três pedidos juntos, um prêmio ({get('together')})")
    row(get("gone") == [{"Member": False, "Paid": True}, 100, 3], f"saiu do grupo: na outra visita, sem bônus ({get('gone')})")
    row(get("lie") == [False, "CLUB_LATER", 0, False, 1] and get("insist") == [0, 1, 100], f"mentiu e insistiu: nada, e uma pergunta só ({get('lie')}, {get('insist')})")
    row(get("odd") == 0, f"pedido que não existe não faz nada ({get('odd')})")
    row(get("first") == ["", "Club", ""], f"quem é novo vê um cartão só na visita ({get('first')})")
    row(get("rate") == ["Rate", "Rate", "Rate"], f"já viu o convite uma vez: na visita da nota rápida, só ela ({get('rate')})")
    row(get("lesson") == [False, "CLUB_LATER", 0, True, ""] or get("lesson") == [False, 0, True, ""], f"na lição, nada ({get('lesson')})")
    row(get("locked") == [False, 0], f"o save que não grava não recebe ({get('locked')})")
    want = [["Ana", "comunidade_cartao", 1, "comunidade"], ["Ana", "comunidade_entrou", 1, ""], ["Beto", "comunidade_cartao", 1, "curtir"], ["Davi", "comunidade_cartao", 1, "comunidade"]]
    mine = [q for q in get("logs") or [] if str(q[1]).startswith("comunidade")]
    row(mine == want, f"os registros: cada cartão que apareceu e quem entrou pelo jogo ({mine})")
    row(get("json") is True, "o save cabe em JSON")
    errors = [q["text"][:240] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Club|Feedback|Bonus|Carry|Economy|Plots|Analytics)\]", q["text"])]
    row(not errors, f"nenhum erro na Saída {errors[:4] if errors else ''}")
    return lines


def check_telas(result):
    get, row, lines = judge(result)
    row(not get("err"), f"tudo monta sem erro {get('err') or ''}")
    row(get("look") == ["Out", True, 5], f"a tela olha e conta ao servidor; a bolinha é só a do pombo ({get('look')})")
    row(get("bell") == 6 and get("noBell") == 5, f"a bolinha a mais só para quem é e não pegou ({get('bell')}, {get('noBell')})")
    cells = get("cells") or [0]
    row(len(cells) == len(SIZES) and min(cells) >= 120, f"a faixa não espreme os presentes ({cells})")
    row(get("closed") == [1, 0, 0, "ENTRAR"], f"fechou a janela: nenhum aviso, nenhum pedido ({get('closed')})")
    entered = get("entered") or [0] * 7
    row(entered[:3] == [2, "Take true", 1] and entered[4:] == [False, True, True], f"entrou: uma janela, um pedido, o recado, o carimbo e o selo ({entered})")
    row(get("big") == "", f"os cartões inteiros na tela e pequenos ({get('big')})")
    row(get("small") == "", f"toda letra se lê e cabe ({get('small')})")
    row(get("outside") == "", f"nada passa do cartão nem da faixa ({get('outside')})")
    row(get("cross") is True and get("tapped") == [True, True] and get("alone") is True and get("covered") is True,
        f"sai no X, no toque fora, sozinho e com uma janela ({get('cross')}, {get('tapped')}, {get('alone')}, {get('covered')})")
    row((get("seen") or {}).get("Seen Like") == 4, f"cada vez que aparece o servidor fica sabendo ({get('seen')})")
    row(get("ok") == [True, 0, 0, "Seen Like"], f"o BELEZA! só fecha ({get('ok')})")
    row(get("resting") is False and get("turn") == [False, False, False, True], f"o respiro, e quem é do grupo não vê o convite ({get('resting')}, {get('turn')})")
    row(get("came") == ["Like", False, False], f"com ele na tela, os outros cartõezinhos esperam ({get('came')})")
    row(get("left") is True, f"nada fica na tela ({get('left')})")
    shots = result.get("shots") or {}
    sliced, tight = screens_check.skin_fit(shots)
    row(len(shots) == 26 and sliced > 100 and not tight, f"as bordas do kit cabem em tudo ({len(shots)} telas, {sliced} imagens; apertadas: {tight[:6]})")
    errors = [q["text"][:200] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Club|Gifts|PanelKit|Hud|Models)\]", q["text"])]
    row(not errors, f"o Output fica sem erro nem aviso {errors[:4]}")
    return lines


def main():
    parts = {"servidor": (build_servidor, check_servidor), "telas": (build_telas, check_telas)}
    chosen = [n for n in parts if "--" + n in sys.argv] or list(parts)
    scripts = {n: parts[n][0]() for n in chosen}
    if "--script" in sys.argv:
        print("\n".join(scripts.values()))
        return 0
    with ThreadPoolExecutor(len(chosen)) as pool:
        results = dict(zip(chosen, pool.map(lambda n: game_check.run_one(f"da comunidade ({n})", scripts[n], "180s"), chosen)))
    if "--dump" in sys.argv and results.get("telas"):
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump(results["telas"], f, ensure_ascii=False)
    total = bad = 0
    for name in chosen:
        print("--", name)
        for ok, text in parts[name][1](results[name]) if results[name] else [(False, "o Roblox não respondeu")]:
            print("ok     " + text if ok else "FALHOU " + text)
            total, bad = total + 1, bad + (not ok)
    print(f"\n{total - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
