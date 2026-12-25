#!/usr/bin/env python3
"""
Confere as QUADRILHAS num servidor do Roblox de verdade (Open Cloud, Luau Execution).

    python3 avenida/tools/smoke/quadrilha_check.py              # tudo (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/quadrilha_check.py --telas      # só as telas (com --dump <a.json> guarda as árvores, para desenhar o estudo)
    python3 avenida/tools/smoke/quadrilha_check.py --script     # só imprime o script Luau que seria enviado

Telas: o mesmo motor do screens_check, com o Game/Gangs de verdade do outro lado: cada botão da tela faz o pedido ao servidor, e a tela mostra o que ele
responde. As pessoas e os DataStores são os de mentira do tests/gang_server_spec.luau: NENHUM DataStore de verdade é aberto.
Não exercitado aqui: o dedo de uma pessoa, o som, duas máquinas de verdade ao mesmo tempo e o DataStore do Roblox.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402

SPEC = os.path.join(game_check.TESTS, "gang_server_spec.luau")
MODULES = ("Skin", "UIKit", "PanelKit", "JunkShop", "DeliveryCard", "PhonePanel", "MissionBoard", "Hud", "ScreenTurn", "SettingsPanel", "GangBadge", "GangPanel")  # os cinco primeiros são do motor do screens_check
GAME = ("Gangs", "Models", "Registry")


def fakes():
    """A nuvem, a máquina e as pessoas de mentira, do jeito que o spec do Lune usa: um dublê só para os dois."""
    with open(SPEC, encoding="utf-8") as f:
        text = f.read()
    cut = lambda a, b: text[text.index(a):text.index(b)]  # noqa: E731
    return cut("\tlocal MONDAY = ", "\tlocal Shared = setmetatable") + cut("\tlocal function deep(v: any): any", "\t-- 1) montar")


def client_source(name):
    text = screens_check.client_source(name)
    if name == "GangPanel":
        text = screens_check.swap(text, 'ReplicatedStorage:WaitForChild("Remotes")', "(_G.Tela.Remotes :: any)", name)
    return text


def build_script(body):
    game = [(n, t) for n, t in game_check.modules(game_check.GAME) if n in GAME]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, client_source(n)) for n in screens_check.with_needs(MODULES)]),
        "local ICONS_WITHOUT_ID = { " + ", ".join(f'"{n}"' for n in screens_check.icons_without_id()) + " }",
        "local WEAPONS = {" + ", ".join(f'"{w}"' for w in screens_check.WEAPONS) + "}",
        museum_check.HEAD, screens_check.PRELUDE, body.replace("--FAKES--", fakes()),
    ])


TELAS = r"""
local ok, err = pcall(function()
	Locale.Set("pt")
	player:SetAttribute("LessMotion", true)
	r.wrong = {}
	local t = {
		eq = function(got, want, why) if got ~= want then table.insert(r.wrong, why) end end,
		check = function(good, why) if not good then table.insert(r.wrong, why) end end,
	}
	local Formulas, Rules, Gangs = require(Shared.Formulas), require(Shared.GangRules), require(GameFolder.Gangs)
	local C = Config.Gang
--FAKES--
	local Phone, Panel, Hud, Settings = require(Client.PhonePanel), require(Client.GangPanel), require(Client.Hud), require(Client.SettingsPanel)
	local c = cloud()
	local s = server(c)
	local me: any = nil
	local events, sent = signal(), 0
	local function deliver() -- o que o servidor mandou para mim, na ordem
		while sent < #s.sent do
			sent += 1
			local e = s.sent[sent]
			if e.p == me then events:Fire(e.kind, e.data) end
		end
	end
	local asked = {}
	_G.Tela.Remotes.WaitForChild = function(_, name)
		if name == "Gangs" then
			return { InvokeServer = function(_, action, ...)
				table.insert(asked, action)
				local got = table.pack(s.sys.Ask(me, action, ...))
				deliver()
				return table.unpack(got, 1, got.n)
			end }
		end
		return { FireServer = function() end, OnClientEvent = if name == "Event" then events else signal() }
	end
	local function person(id, name, over)
		local p = s.join(id, over)
		p.DisplayName = name
		p.GetAttribute = function(_, key) local mark = s.marks[id] return if mark and key == "Gang" then string.match(mark, "^[^|]+") else nil end
		return p
	end
	_G.Tela.Players.GetPlayers = function()
		local list = {}
		for _, p in s.players do table.insert(list, if p == me then player else p) end
		return list
	end

	-- a tela por trás: o painel do jogo e a coluna dos avisos, como no ClientMain
	local VIEWS = { pc = Vector2.new(1280, 720), cel = Vector2.new(812, 375), pe = Vector2.new(390, 844) }
	local hudGui = Instance.new("ScreenGui")
	hudGui.Name, hudGui.Parent = "AvenidaHud", playerGui
	for k, v in { MaxStamina = 120, Stamina = 98 } do body:SetAttribute(k, v) end
	player.CharacterAdded = signal()
	Hud.Mount(hudGui)
	task.wait(0.3)
	local T = Config.UI.Toast
	local host: any = nil
	local function screen(name)
		view = VIEWS[name]
		_G.Tela.UserInputService.TouchEnabled = name ~= "pc"
		for _, o in { hudGui.Left, hudGui.Stats, hudGui.Stamina, hudGui.Right } do UIKit.autoScale(o) end
		Hud.Place()
		if host then
			host.Position = UDim2.new(0.5, 0, 0, math.max(Hud.CenterTop(), UIKit.TOP_INSET + T.Margin))
			UIKit.autoScale(host)
		end
	end
	host = UIKit.create("Frame", { Name = "Toasts", AnchorPoint = Vector2.new(0.5, 0), BackgroundTransparency = 1, Size = UDim2.fromOffset(T.Width, (T.Height + T.Gap) * T.Max), Parent = hudGui }, {
		UIKit.create("UIListLayout", { Padding = UDim.new(0, T.Gap), SortOrder = Enum.SortOrder.LayoutOrder, HorizontalAlignment = Enum.HorizontalAlignment.Center }),
	})
	screen("cel")
	Hud.Update(snapshot({ Wallet = 8420 }))
	local function hudShot(name) out.shots[name] = { w = view.X, h = view.Y, lang = Locale.Language(), tree = round(dump(hudGui)) } end
	local MISSIONS = { Left = 18720, Kit = "wait", List = { { Kind = "Vitrine", Goal = 2, Have = 1, Paid = false, Money = 900 }, { Kind = "Caixas", Goal = 3, Have = 3, Paid = true, Money = 900, Icon = "posto" }, { Kind = "Fuga", Goal = 1, Have = 0, Paid = false, Money = 900 } } }
	Phone.Update(snapshot({ Missions = MISSIONS }))
	local order = 0
	me = person(1, "Bia_Relampago", { Stats = { Delivered = 1 } })
	Panel.Start({ Host = host, Order = function() order += 1 return order end })
	task.wait(0.1)

	local function text(name) local o = find(name) if not o then return nil end local l = if o:IsA("TextLabel") then o else o:FindFirstChildWhichIsA("TextLabel") return l and l.Text end
	local function yes() -- o botão que confirma, na pergunta aberta (o da direita)
		local dialog = find("ConfirmDialog")
		for _, o in if dialog then dialog:GetDescendants() else {} do if o:IsA("TextButton") and o.AnchorPoint == Vector2.new(1, 0) then return o end end
		return nil
	end
	local function open(size, lang)
		screen(size)
		Locale.Set(lang or "pt")
		if panels:FindFirstChild("PhoneScrim") then Phone.Toggle() settle() end
		Phone.Show("Gang")
		task.wait(0.25)
	end
	local function close() Phone.Toggle() settle() Locale.Set("pt") end
	local function photo(size, name, lang) open(size, lang) shot(name) close() end

	-- 1) quem ainda não fez três entregas vê quantas faltam; depois pode montar
	Panel.On("GangState", s.sys.State(me))
	open("cel")
	r.tabs = 0
	for _, o in panels.PhoneScrim.Phone.Tabs:GetChildren() do if o:IsA("TextButton") then r.tabs += 1 end end
	r.need = { text("Need"), find("Primary") == nil }
	shot("cel_falta")
	close()
	me.profile.Data.Stats.Delivered = 3
	Panel.On("GangState", s.sys.State(me))
	for _, size in { "cel", "pc", "pe" } do photo(size, size .. "_montar") end
	photo("cel", "x_cel_montar_en", "en")
	photo("pe", "x_pe_montar_en", "en")

	-- 2) as escolhas mudam a bandeira na hora, e o botão monta o bando de verdade
	open("cel")
	local before = text("Name")
	local first = text("First")
	tap("FirstNext")
	r.wheel = { first ~= text("First"), before ~= text("Name") }
	tap("FirstBack")
	r.wheelBack = text("Name") == before
	for _ = 1, 40 do if string.find(text("First"), "BONDE") then break end tap("FirstNext") end
	for _ = 1, 40 do if string.find(text("Second"), "PASTEL") then break end tap("SecondNext") end
	tap("Emblem1")
	tap("Color1")
	r.name = text("Name")
	shot("cel_escolhido")
	tap("Primary")
	task.wait(0.3)
	r.made = { me.profile.Data.Gang.Id ~= "", Panel.State().Look, find("Seat1") ~= nil and find("Seat6") ~= nil, text("Name") }
	shot("cel_novo")

	-- 3) chamar quem está no servidor
	tap("Primary")
	task.wait(0.1)
	r.nobody = { text("None"), find("Friend") ~= nil }
	shot("cel_ninguem")
	tap("Return")
	local NAMES = { "Duda", "Téo_Fujão", "ninaflash", "Caio", "ZecaDoPastel_BR", "Lia" }
	local gang_ = {}
	for i, name in NAMES do gang_[i] = person(i + 1, name) end
	tap("Primary")
	task.wait(0.1)
	r.list = 0
	for _, o in find("People"):GetChildren() do if o:IsA("Frame") then r.list += 1 end end
	press[find("Person1"):FindFirstChild("Call", true)]()
	task.wait(0.1)
	r.called = { s.count(gang_[1], "GangInvite"), find("Person1"):FindFirstChild("Call", true):FindFirstChildWhichIsA("TextLabel").Text }
	press[find("Person1"):FindFirstChild("Call", true)]()
	r.calledOnce = s.count(gang_[1], "GangInvite")
	shot("cel_chamar")
	close()
	photo("pe", "pe_chamar_fechado")
	for i = 1, 5 do
		if i > 1 then s.sys.Ask(me, "Invite", gang_[i].UserId) end
		t.check((s.sys.Ask(gang_[i], "Answer", true)), "entrou " .. NAMES[i])
	end
	deliver()

	-- 4) o bando cheio, com pontos: 46 + 31 + 22 + 12 + 7 + 0 = 118, a 32 do terceiro baú
	local function points(p, n) for _ = 1, n do s.sys.Score(p, "Shop", 1) end end
	points(me, 46) points(gang_[1], 31) points(gang_[2], 22) points(gang_[3], 12) points(gang_[4], 7)
	s.tick(70)
	s.leave(gang_[3])
	s.tick(70)
	deliver()
	local st = Panel.State()
	r.state = { st.Points, st.Mine, st.Took, #st.Members, st.Place or 0 }
	for _, size in { "cel", "pc", "pe" } do photo(size, size .. "_bando") end
	photo("cel", "x_cel_bando_en", "en")
	photo("pe", "x_pe_bando_en", "en")
	open("cel")
	r.left = text("Left")
	r.goal = { find("Goal3") ~= nil and find("Goal3").Text, find("Goal1") == nil, text("Worth1"), text("Worth3") }
	r.noCall = find("Primary") == nil -- o bando está cheio
	-- ninguém mexe: a página não é refeita à toa debaixo do dedo
	local seat1 = find("Seat1")
	c.now += 30
	Panel.On("GangState", s.sys.State(me))
	r.calm = find("Seat1") == seat1

	-- 5) tirar alguém, com a pergunta
	press[find("Seat6")]()
	task.wait(0.1)
	shot("cel_tirar")
	r.ask = yes() ~= nil
	press[yes()]()
	task.wait(0.3)
	r.kicked = #Panel.State().Members
	close()

	-- 6) sair; o convite de outro bando chega num cartão, na vez dele
	open("cel")
	tap("Leave")
	task.wait(0.1)
	shot("cel_sair")
	press[yes()]()
	task.wait(0.3)
	r.out = { Panel.State().Id == nil, find("First") ~= nil }
	close()
	local other = gang_[6]
	t.check((s.sys.Ask(other, "Create", "Primos", "Capivara", "Capivara", 4)), "o outro bando")
	body:SetAttribute("Carrying", 900) -- com o malote na mão ele espera
	c.now += 60
	r.invite = { s.sys.Ask(other, "Invite", 1) }
	deliver()
	task.wait(0.7)
	r.waits = host:FindFirstChild("GangCall") == nil
	body:SetAttribute("Carrying", nil)
	task.wait(0.8)
	r.card = host:FindFirstChild("GangCall") ~= nil
	for _, size in { "cel", "pc", "pe" } do screen(size) task.wait(0.1) hudShot(size .. "_convite") end
	screen("cel")
	press[host.GangCall.Yes]()
	task.wait(0.4)
	r.joined = { Panel.State().Look, host:FindFirstChild("GangCall") == nil, Panel.State().Boss }
	photo("cel", "cel_membro")

	-- 7) o botão dos Ajustes guarda no servidor
	screen("cel")
	Settings.Open()
	task.wait(0.3)
	shot("cel_ajustes")
	press[find("SETTINGS_GANG").Switch]()
	task.wait(0.2)
	r.off = me.profile.Data.Gang.NoInvite
	press[find("SETTINGS_GANG").Switch]()
	task.wait(0.2)
	r.on = me.profile.Data.Gang.NoInvite == false
	PanelKit.CloseCurrent()
	settle()

	-- 8) o servidor fora do ar: o pedido avisa e a tela continua
	open("cel")
	c.down = true
	tap("Leave")
	task.wait(0.1)
	press[yes()]()
	task.wait(0.3)
	r.down = { toasts[#toasts], Panel.State().Id ~= nil, find("Seat1") ~= nil }
	c.down = false
	close()
	-- 9) um estado torto não derruba a tela
	r.junk = pcall(function()
		for _, data in { nil, 7, {}, { Id = "x" }, { Id = "x", Look = "???", Members = {} } } do Panel.On("GangState", data) Panel.On("GangInvite", data) Panel.On("GangNear", data) end
	end)
	r.asked = table.concat(asked, " ")
end)
if not ok then out.fatal = tostring(err) end
return answer_(out)
"""


def check_telas(result):
    r = result["r"]
    lines, bad = [], 0

    def row(ok, text, got=None):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok    " if ok else "FALHOU ") + text + ("" if ok else f" (veio {json.dumps(got, ensure_ascii=False)[:500]})"))

    row(not result.get("fatal"), "o roteiro das telas foi até o fim", result.get("fatal"))
    row(r.get("wrong") == [] or r.get("wrong") == {}, "o servidor de mentira e o de verdade falam a mesma língua", r.get("wrong"))
    row(r.get("tabs") == 3, "o mural tem três placas: golpes, missões e quadrilha", r.get("tabs"))
    row(r.get("need") == ["Faça mais 2 entregas para montar o seu", True], "antes da terceira entrega a tela diz quantas faltam, sem botão que não funciona", r.get("need"))
    row(r.get("wheel") == [True, True] and r.get("wheelBack") is True, "as setas trocam a palavra e o nome na bandeira, para um lado e para o outro", [r.get("wheel"), r.get("wheelBack")])
    row(r.get("name") == "BONDE DO PASTEL", "o nome é montado com as duas palavras", r.get("name"))
    row(r.get("made") == [True, "Bonde,Pastel,Pombo,1", True, "BONDE DO PASTEL"], "MONTAR O BANDO cria no servidor e a página vira a do bando, com os seis lugares", r.get("made"))
    row((r.get("nobody") or [None, None])[1] is True, "sem ninguém no servidor, a lista oferece convidar um amigo", r.get("nobody"))
    row(r.get("list") == 6 and r.get("called") == [1, "CHAMADO!"] and r.get("calledOnce") == 1, "CHAMAR manda um convite só, e o botão vira CHAMADO", [r.get("list"), r.get("called"), r.get("calledOnce")])
    row(r.get("state") == [118, 46, 2, 6, 1], "os pontos do bando, os meus, os baús que peguei, os seis e o lugar no placar", r.get("state"))
    row(r.get("left") == "FALTAM 32 PONTOS PARA O BAÚ", "embaixo da barra, quanto falta para o próximo baú", r.get("left"))
    row(bool(r.get("goal")) and r["goal"][0] == "150" and r["goal"][1] is True, "a meta aparece no baú fechado; o aberto já não tem", r.get("goal"))
    row(r.get("noCall") is True, "bando cheio não tem CHAMAR", r.get("noCall"))
    row(r.get("calm") is True, "o relógio anda sem refazer a página debaixo do dedo", r.get("calm"))
    row(r.get("ask") is True and r.get("kicked") == 5, "tirar alguém pergunta antes", [r.get("ask"), r.get("kicked")])
    row(r.get("out") == [True, True], "SAIR volta para a página de montar", r.get("out"))
    row(r.get("waits") is True and r.get("card") is True, "o convite espera a pessoa largar o malote, e aí aparece", [r.get("waits"), r.get("card"), r.get("invite")])
    row(r.get("joined") == ["Primos,Capivara,Capivara,4", True, False], "ACEITAR entra no bando e o cartão some", r.get("joined"))
    row(r.get("off") is True and r.get("on") is True, "a chave dos Ajustes desliga e liga os convites no servidor", [r.get("off"), r.get("on")])
    row((r.get("down") or [None, None, None])[1:] == [True, True], "com o DataStore fora do ar o pedido avisa e a tela continua", r.get("down"))
    row(r.get("junk") is True, "um estado torto não derruba a tela", r.get("junk"))
    errors = [q["text"] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Gang|PhonePanel|MissionBoard|PanelKit|ClientMain)", q["text"])]
    row(not errors, "o Output fica sem erro nem aviso nosso", errors)
    return lines, bad


PARTS = {"telas": (TELAS, check_telas)}


def main():
    wanted = [p for p in PARTS if f"--{p}" in sys.argv] or list(PARTS)
    lines, bad = [], 0
    for part in wanted:
        body, judge = PARTS[part]
        script = build_script(body)
        if "--script" in sys.argv:
            print(script)
            continue
        size, over = game_check.sized([(f"das quadrilhas ({part})", script)])
        print("\n".join(size))
        if over:
            return 1
        result = game_check.run_one(f"das quadrilhas ({part})", script, "200s")
        if result is None:
            return 1
        if "--dump" in sys.argv and result.get("shots"):
            with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
                json.dump({"shots": result["shots"]}, f, ensure_ascii=False)
        more, worse = judge(result)
        lines, bad = lines + more, bad + worse
    if "--script" in sys.argv:
        return 0
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
