#!/usr/bin/env python3
"""
Confere o cofre da noite num servidor do Roblox de verdade (Open Cloud, Luau Execution), em duas corridas.

    python3 avenida/tools/smoke/noite_check.py                # as duas
    python3 avenida/tools/smoke/noite_check.py --servidor     # só o servidor: Economy e NightVault de verdade, com o save de mentira
    python3 avenida/tools/smoke/noite_check.py --tela         # só a tela: o cartão em seis telas, a fila dos cartões, o botão e o X
    python3 avenida/tools/smoke/noite_check.py --dump <a.json>  # também grava a árvore das telas, para o estudo de composição
    python3 avenida/tools/smoke/noite_check.py --script       # só escreve os scripts

O jogador é uma tabela e o Data é um gravador: nenhum DataStore é tocado. Não exercitado: um dedo de verdade, o som e a rede entre a tela e o
servidor.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402

GAME = ("Economy", "NightVault", "Bonus")


def game_sources():
    texts = dict(game_check.modules(game_check.GAME))
    seen, pending = set(), list(GAME) + ["Registry", "RateLimit"]
    while pending:
        name = pending.pop()
        if name not in seen:
            seen.add(name)
            pending.extend(game_check.game_requires(texts[name]))
    return [(n, t) for n, t in sorted(texts.items()) if n in seen]


def server_script():
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(game_sources()),
        game_check.default_data(), museum_check.HEAD, SERVER,
    ])


SERVER = r"""
local ok, err = xpcall(function()
	local Config, Formulas, Rules = require(Shared.Config), require(Shared.Formulas), require(Shared.NightRules)
	local Registry = require(GameFolder.Registry)
	local sent, saved, logs, earned = {}, {}, {}, 0
	local quiet = { FireClient = function() end, FireAllClients = function() end }
	Registry.Remotes = { Effect = quiet, Event = quiet, NotifyPlayer = function() end, NightVault = {},
		State = { FireClient = function(_, p, snapshot) sent[p] = snapshot end } }
	Registry.Data = { Get = function(p) return p.profile end, Save = function(p)
		-- como o Data de verdade: a foto do save é tirada antes de qualquer espera
		table.insert(saved, { Wallet = p.profile.Data.Wallet, Night = p.profile.Data.Night.Money })
		task.wait(0.1)
	end }
	Registry.RateLimit = require(GameFolder.RateLimit)
	Registry.Analytics = { Log = function(_, name, value, fields) table.insert(logs, name .. "=" .. value .. " " .. fields.horas .. "h") end }
	Registry.Ranking = { Earned = function(_, amount) earned += amount end, Changed = function() end }
	Registry.Bonus = require(GameFolder.Bonus)
	Registry.Economy = require(GameFolder.Economy)
	Registry.NightVault = require(GameFolder.NightVault)
	Registry.NightVault.Init()
	local ask = Registry.Remotes.NightVault.OnServerInvoke
	local count = 0
	local function person(over)
		count += 1
		local data = defaultData()
		for k, v in over do data[k] = v end
		return { UserId = 700 + count, Name = "P" .. count, Parent = Players, Character = nil, profile = { Data = data, CanSave = true, Final = false } }
	end
	local HOUR = 3600
	-- quem chega: { cofre da base, cofre da noite, horas contadas, o que a tela recebeu }
	local function arrive(over)
		local p = person(over)
		Registry.Economy.OnLoaded(p)
		local d = p.profile.Data
		local night = (sent[p] or {}).Night
		return p, { math.floor(d.Vault), d.Night.Money, math.floor(d.Night.Away / 360 + 0.5) / 10, night and night.Money or 0 }
	end
	local now = os.time()
	local function ago(hours) return now - math.floor(hours * HOUR) end

	-- 1) a noite inteira, por nível da máquina: 24 minutos dela, e o cofre da base enche como antes
	r.nights, r.want = {}, {}
	for _, level in { 1, 3, 6, 10 } do
		local _, seen = arrive({ Farm = level, House = 2, LastSeen = ago(11) })
		table.insert(r.nights, seen)
		table.insert(r.want, { math.floor(Formulas.VaultCap(2, level)), math.floor(Formulas.FarmIncome(level) * 24 * 60) })
	end
	-- 2) fora por pouco tempo, muito tempo, e com o relógio estranho
	local income = Formulas.FarmIncome(3)
	local cap = Formulas.VaultCap(2, 3)
	local _, short = arrive({ Farm = 3, House = 2, LastSeen = ago(0.25) })
	local _, year = arrive({ Farm = 3, House = 2, LastSeen = ago(24 * 365) })
	local _, future = arrive({ Farm = 3, House = 2, LastSeen = now + 9999, Vault = 50 })
	local _, never = arrive({ Farm = 3, House = 2, LastSeen = 0, Wallet = 70 })
	local _, broken = arrive({ Farm = 3, House = 2, LastSeen = "ontem", Night = { Money = 0 / 0, Away = -5 } })
	local _, two = arrive({ Farm = 3, House = 2, LastSeen = ago(2), Vault = cap })
	r.short, r.year, r.future, r.never, r.broken, r.two = short, year, future, never, broken, two
	r.full, r.twoWant = math.floor(income * 24 * 60), math.floor(income * Config.NightVault.Share * 2 * HOUR)
	-- quem não pegou ontem: soma, sem passar de uma noite
	local _, kept = arrive({ Farm = 3, House = 2, LastSeen = ago(3), Vault = cap, Night = { Money = r.full - 100, Away = 7 * HOUR } })
	r.kept = kept
	-- o save antigo, sem o campo
	local _, old = arrive({ Farm = 3, House = 2, LastSeen = ago(9), Night = nil })
	r.old = old

	-- 3) pegar: vinte pedidos juntos, um pagamento; a gravação sai com os dois lados certos
	local rich = arrive({ Farm = 6, House = 3, LastSeen = ago(10), Wallet = 1000 })
	task.wait(1.1)
	saved, logs, earned = {}, {}, 0
	local amount = rich.profile.Data.Night.Money
	local good = 0
	for _ = 1, 20 do
		task.spawn(function() if ask(rich) then good += 1 end end)
	end
	task.wait(0.6)
	r.claim = { good = good, wallet = rich.profile.Data.Wallet - 1000 - amount, left = rich.profile.Data.Night.Money, saves = saved, logs = logs, earned = earned - amount, state = sent[rich].Night == nil, amount = amount }
	task.wait(1.1)
	r.again = { ask(rich) }
	-- 4) quem não pode ser pago agora não perde nada
	local locked = arrive({ Farm = 3, House = 2, LastSeen = ago(9) })
	local hold = locked.profile.Data.Night.Money
	locked.profile.CanSave = false
	local a = ask(locked)
	locked.profile.CanSave, locked.profile.Final = true, true
	task.wait(1.1)
	local b = ask(locked)
	r.locked = { a, b, hold > 0 and locked.profile.Data.Night.Money == hold, locked.profile.Data.Wallet }
	-- 5) o passe de dinheiro 2x, que o Roblox só confirma depois da entrada: a noite inteira vale em dobro
	saved, logs = {}, {}
	local double = arrive({ Farm = 3, House = 2, LastSeen = ago(9) })
	local plain, before = sent[double].Night.Money, double.profile.Data.Wallet
	Registry.Bonus.Add("Passes", function(p, kind) return if p == double and kind == "Farm" then 2 else 1 end)
	task.wait(1.1)
	Registry.Economy.Push(double)
	task.wait(0.6)
	local shown = sent[double].Night.Money
	local _, got = ask(double)
	r.pass = { plain, shown, got, double.profile.Data.Wallet - before, double.profile.Data.Night.Money }
	-- 6) o cofre da base continua sendo o único que o invasor alcança
	r.stealable = Formulas.StealAmount and math.floor(Formulas.StealAmount(locked.profile.Data.Vault, 1)) <= locked.profile.Data.Vault
end, function(e) return debug.traceback(tostring(e), 2) end)
r.err = if ok then nil else tostring(err)
task.wait(0.2)
return HttpService:JSONEncode(out)
"""


SCREEN = r"""
local ok, err = xpcall(function()
	local Night = require(Client.NightCard)
	local Turn = require(Client.ScreenTurn)
	local V = Config.NightVault
	-- a noite inteira da máquina 6 e 3,8 horas da 2: a renda vem do Config, que pode mudar
	local Formulas = require(Shared.Formulas)
	local FULL = math.floor(Formulas.FarmIncome(6) * 24 * 60)
	local SHORT = math.floor(Formulas.FarmIncome(2) * 24 * 60 * 3.8 / 8)
	Locale.Set("pt")
	r.full = "$" .. PanelKit.Full(FULL)
	local asks, pay = 0, function() return true, FULL end
	_G.Tela.NightVault = { InvokeServer = function() asks += 1 return pay() end }
	local function night(over) return snapshot(over or { Farm = 6, House = 3, Night = { Money = FULL, Away = 8 * 3600 } }) end
	-- cada cartão é uma entrada nova no jogo: o módulo em folha
	local visits = 0
	local function visit()
		visits += 1
		local copy = Client.NightCard:Clone()
		copy.Parent = Client
		return require(copy)
	end
	local function card() return find("NightCard") end
	local function words(name) local o = find(name) return o and o.Text end
	local function label(name) local b = find(name) local t = b and b:FindFirstChildOfClass("TextLabel") return t and t.Text end
	local function wait(seconds, test)
		local limit = os.clock() + seconds
		while os.clock() < limit and not test() do task.wait() end
		return test()
	end

	Locale.Set("pt")
	player:SetAttribute("Tutorial", 6)
	-- 1) sem dinheiro no cofre não há cartão
	Night.SetSnapshot(snapshot())
	Night.SetSnapshot(night({ Night = { Money = 0, Away = 0 } }))
	task.wait(V.Breath + 0.5)
	r.none = card() == nil
	-- 2) espera o título, a cena e o painel aberto; abre só depois de a tela ficar livre por um respiro
	local title = Instance.new("ScreenGui")
	title.Name, title.Parent = "AvenidaTitle", playerGui
	Night.SetSnapshot(night())
	task.wait(V.Breath + 0.5)
	r.waitsTitle = card() == nil
	title:Destroy()
	body:SetAttribute("Carrying", 900)
	task.wait(V.Breath + 0.5)
	r.waitsLoot = card() == nil
	body:SetAttribute("Carrying", 0)
	local free = os.clock()
	r.opened = wait(6, function() return card() ~= nil end)
	r.breath = os.clock() - free
	-- 3) a noite passa: o dinheiro conta, as horas enchem, as notas voam, e o botão só vem no fim
	r.first = { words("Amount"), words("Time"), find("Primary") == nil }
	local flying, mid, moons = 0, nil, {}
	wait(V.Show + 2, function()
		local n = 0
		for _, o in card():GetDescendants() do if o.Name == "Note" and o.Visible then n += 1 end end
		flying = math.max(flying, n)
		local moon = find("Moon")
		if moon and moon.Visible then table.insert(moons, moon.Position.X.Scale) end
		if not mid and #moons > 0 and moons[#moons] > 0.5 then mid = words("Amount") end
		return find("Primary") ~= nil
	end)
	r.flying, r.mid = flying, mid
	r.moon = #moons > 10 and moons[#moons] - moons[1] > 0.7
	r.last = { words("Amount"), words("Time"), label("Primary"), words("Away"), words("Title") }
	-- 4) o botão pede uma vez, a festa acontece, e o cartão sai sozinho
	pay = function() task.wait(0.2) return true, FULL end
	for _ = 1, 8 do task.spawn(tap, "Primary") end
	task.wait(0.35)
	r.asks = asks
	r.confetti = 0
	for _, o in playerGui:GetDescendants() do if o:IsA("Frame") and o.ZIndex == 50 then r.confetti += 1 end end
	r.closes = wait(3, function() return card() == nil end)
	task.wait(0.4)
	r.after = { asks, #toasts }
	r.onceOnly = (function() Night.SetSnapshot(night()) task.wait(V.Breath + 0.6) return card() == nil end)()
	-- 5) a recusa do servidor não some com o dinheiro: o botão volta
	asks, pay = 0, function() return false end
	local again = visit()
	again.SetSnapshot(night())
	wait(8, function() return find("Primary") ~= nil end)
	tap("Primary") task.wait(0.2)
	r.refused = { asks, find("Primary") ~= nil and find("Primary"):GetAttribute("Busy") == nil, card() ~= nil }
	pay = function() return true, FULL end
	tap("Primary") task.wait(0.1)
	r.retry = asks
	wait(3, function() return card() == nil end)
	settle()
	-- 6) o X antes de amanhecer também pega, e um aviso diz quanto
	asks = 0
	table.clear(toasts)
	local early = visit()
	early.SetSnapshot(night())
	wait(6, function() return card() ~= nil end)
	task.wait(0.8)
	PanelKit.CloseCurrent()
	settle()
	r.x = { asks, toasts[1], card() == nil, next(binds) == nil }
	-- 7) dois cartões querendo abrir: primeiro a noite, depois os carimbos
	local order = {}
	asks = 0
	local pair = visit()
	local busy = Instance.new("ScreenGui")
	busy.Name, busy.Parent = "AvenidaCinema", playerGui
	task.spawn(function() -- como o cartão dos carimbos espera a vez dele (Missions): 1,5 s com a tela livre
		local calm = 0
		while calm < 1.5 do
			task.wait(0.25)
			calm = if Turn.Free() then calm + 0.25 else 0
		end
		table.insert(order, "carimbos")
		PanelKit.Shell({ Name = "Stamps", Width = 400, Height = 300, Title = "X" })
	end)
	pair.SetSnapshot(night())
	task.wait(0.4)
	busy:Destroy()
	wait(6, function() return card() ~= nil end)
	table.insert(order, "noite")
	r.both = find("Stamps") == nil
	task.wait(1.2)
	r.stillOne = find("Stamps") == nil
	PanelKit.CloseCurrent()
	wait(4, function() return find("Stamps") ~= nil end)
	r.order = table.concat(order, " ")
	PanelKit.CloseCurrent()
	settle()
	-- 8) menos movimento: nasce no fim, e o Enter e o controle pegam
	player:SetAttribute("LessMotion", true)
	_G.Tela.UserInputService.PreferredInput = Enum.PreferredInput.Gamepad
	asks = 0
	local calm = visit()
	calm.SetSnapshot(night())
	wait(6, function() return card() ~= nil end)
	r.calm = { words("Amount"), find("Primary") ~= nil, _G.Tela.GuiService.SelectedObject == find("Primary") }
	binds.AvenidaNightTake(nil, Enum.UserInputState.Begin)
	task.wait(0.1)
	r.enter = asks
	wait(3, function() return card() == nil end)
	_G.Tela.UserInputService.PreferredInput = Enum.PreferredInput.Touch
	settle()

	-- 9) as fotos: o cartão pronto em cada tela; o botão e o cartão cabem
	out.fit = {}
	local VIEWS = { pc = { 1280, 720, "pt" }, pc_en = { 1280, 720, "en" }, celular = { 750, 381, "pt" }, celular_en = { 750, 381, "en" }, empe = { 390, 844, "pt" }, empe_en = { 390, 844, "en" }, tablet = { 1375, 1032, "pt" } }
	for name, v in VIEWS do
		view = Vector2.new(v[1], v[2])
		Locale.Set(v[3])
		local one = visit()
		one.SetSnapshot(night(if name == "celular" then { Farm = 2, House = 1, Night = { Money = SHORT, Away = 3.8 * 3600 } } else nil))
		wait(6, function() return find("Primary") ~= nil end)
		shot(name)
		local b, panel = find("Primary"), find("NightCard")
		out.fit[name] = { b.Size.X.Offset, b.Size.Y.Offset, find("Time").Text, find("Amount").Text }
		PanelKit.CloseCurrent()
		settle()
	end
	-- 10) no meio da noite (só para a foto): a lua no alto e as notas voando
	player:SetAttribute("LessMotion", nil)
	view = Vector2.new(1280, 720)
	Locale.Set("pt")
	local film = visit()
	film.SetSnapshot(night())
	wait(8, function() return find("Night") ~= nil and find("Stage") ~= nil and find("Stage"):FindFirstChildOfClass("NumberValue") ~= nil and find("Stage"):FindFirstChildOfClass("NumberValue").Value > 0.42 end)
	shot("pc_noite")
	PanelKit.CloseCurrent()
	settle()
	r.left = #panels:GetChildren()
	r.binds = next(binds) == nil
end, function(e) return debug.traceback(tostring(e), 2) end)
r.err = if ok then nil else tostring(err)
task.wait(0.2)
return HttpService:JSONEncode(out)
"""


def rows(title):
    lines, bad = [], [0]

    def row(ok, text):
        bad[0] += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + f"{title}: " + text)

    return lines, bad, row


def near(a, b, slack=2):
    return a is not None and b is not None and abs(a - b) <= slack


def check_server(result):
    lines, bad, row = rows("servidor")
    r = result["r"]
    get = r.get
    row(not get("err"), f"tudo roda sem erro {get('err') or ''}")
    nights, want = get("nights") or [], get("want") or []
    row(len(nights) == 4 and all(near(n[0], w[0]) and near(n[1], w[1]) and n[2] == 8 and n[3] == n[1] for n, w in zip(nights, want)),
        f"onze horas fora: o cofre da base cheio como antes e, à parte, 24 minutos da máquina ({[n[:3] for n in nights]})")
    row((get("short") or [1, 1])[1] == 0 and get("short")[3] == 0, f"quinze minutos fora não viram cartão ({get('short')})")
    row((get("year") or [0, 0])[1:3] == [get("full"), 8], f"um ano fora paga uma noite, não mil ({get('year')})")
    row((get("future") or [0, 9])[:2] == [50, 0] and (get("never") or [9, 9])[1] == 0 and (get("broken") or [9, 9])[1] == 0,
        f"relógio para trás, save sem data ou estragado: nada a mais e nada a menos ({get('future')}, {get('never')}, {get('broken')})")
    row(near((get("two") or [0, 0])[1], get("twoWant"), 8), f"duas horas fora com o cofre já cheio: a parte de duas horas ({get('two')} de {get('twoWant')})")
    row((get("kept") or [0, 0])[1] == get("full"), f"quem não pegou ontem soma até uma noite inteira, sem perder ({get('kept')} de {get('full')})")
    row((get("old") or [0, 0])[1] == get("full"), f"save antigo, sem o campo, abre e já junta ({get('old')})")
    c = get("claim") or {}
    row(c.get("good") == 1 and c.get("wallet") == 0 and c.get("left") == 0 and c.get("earned") == 0 and c.get("state") is True,
        f"vinte pedidos juntos pagam uma vez, ${c.get('amount')}, e o cartão some do State ({c.get('good')} pagos, sobra {c.get('wallet')})")
    saves = c.get("saves") or []
    row(len(saves) == 1 and saves[0]["Night"] == 0 and saves[0]["Wallet"] == 1000 + (c.get("amount") or -1), f"a gravação sai com a carteira paga e o cofre da noite zerado, juntos ({saves})")
    row(c.get("logs") == [f"cofre_da_noite={c.get('amount')} 8h"], f"a estatística anota uma vez ({c.get('logs')})")
    row((get("again") or [True])[0] is False, "pedir de novo não paga")
    row(get("locked") == [False, False, True, 0], f"save só de leitura ou saindo: não paga e não perde ({get('locked')})")
    p = get("pass") or [0, 0, 0, 0, 1]
    row(p[0] > 0 and p[1] == p[2] == p[3] == 2 * p[0] and p[4] == 0, f"o passe de dinheiro 2x confirmado depois da entrada vale para a noite inteira, uma vez ({p})")
    row(get("stealable") is True, "quem invade continua mexendo só no cofre da base")
    row(not result["logs"], f"o Output fica sem erro nem aviso {result['logs'][:3]}")
    return lines, bad[0]


def check_screen(result):
    lines, bad, row = rows("tela")
    r = result["r"]
    get = r.get
    row(not get("err"), f"tudo monta sem erro {get('err') or ''}")
    paid = f"+{get('full')}"
    row(get("none") is True, "sem dinheiro no cofre da noite não há cartão")
    row(get("waitsTitle") is True and get("waitsLoot") is True and get("opened") is True and 0.7 <= (get("breath") or 0) <= 1.8,
        f"espera a cena de abertura e o malote na mão; abre {get('breath') or 0:.1f} s depois de a tela ficar livre")
    row(get("first") == ["+$0", "Plantão do Caramelo: 0min", True], f"começa do zero, sem botão ({get('first')})")
    row((get("flying") or 0) >= 1 and get("moon") is True and get("mid") not in (None, "+$0", paid), f"a lua atravessa, as notas voam ({get('flying')} juntas) e o dinheiro conta ({get('mid')} no meio da noite)")
    row(get("last") == [paid, "Deu 8h! O Caramelo bateu o ponto", "PASSA PRA CÁ!", "Enquanto você roncava...", "COFRE DA NOITE"], f"termina no valor, com o botão ({get('last')})")
    row(get("asks") == 1 and (get("confetti") or 0) >= 20 and get("closes") is True and get("after") == [1, 0], f"oito toques, um pedido, confete, e fecha sozinho ({get('asks')}, {get('confetti')} papéis, {get('after')})")
    row(get("onceOnly") is True, "uma vez por entrada no jogo")
    row(get("refused") == [1, True, True] and get("retry") == 2, f"recusado, o cartão fica e o botão volta a valer ({get('refused')}, {get('retry')})")
    row(get("x") == [1, f"O Caramelo guardou {get('full')} para você", True, True], f"fechar no X também pega, e um aviso diz quanto ({get('x')})")
    row(get("both") is True and get("stillOne") is True and get("order") == "noite carimbos", f"dois cartões na fila: um de cada vez, a noite primeiro ({get('order')})")
    row(get("calm") == [paid, True, True] and get("enter") == 1, f"menos movimento: nasce pronto; o controle nasce no botão e o Enter pega ({get('calm')})")
    fit = result.get("fit") or {}
    row(len(fit) == 7 and fit.get("celular", [0, 0, ""])[2] == "Plantão do Caramelo: 3h 48min" and fit.get("pc_en", [0, 0, ""])[2] == "8h done! Caramelo clocked out", f"as sete telas ({ {k: v[2:] for k, v in fit.items()} })")
    row(get("left") == 0 and get("binds") is True, "nada sobra na tela")
    shots = result.get("shots") or {}
    pieces, tight = screens_check.skin_fit(shots)  # em cada foto: a janela, a faixa, o X, o quadro da noite, a barra das horas e o botão
    row(len(shots) == 8 and pieces >= 6 * len(shots) and not tight, f"as bordas do kit cabem em tudo ({pieces} peças em {len(shots)} fotos; apertadas: {tight[:6]})")
    row(not result["logs"], f"o Output fica sem erro nem aviso {result['logs'][:3]}")
    return lines, bad[0]


def main():
    parts = [("do servidor", server_script, check_server, "--servidor"), ("da tela", lambda: screens_check.build_script(SCREEN), check_screen, "--tela")]
    only = [p for p in parts if p[3] in sys.argv] or parts
    if "--script" in sys.argv:
        for _, script, _, _ in only:
            print(script())
        return 0
    lines, bad = [], 0
    for name, script, judge, _ in only:
        one = game_check.run_one(name, script(), "180s")
        if one is None:
            return 1
        more, worse = judge(one)
        lines, bad = lines + more, bad + worse
        if one.get("shots") and "--dump" in sys.argv:
            with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
                json.dump(one, f, ensure_ascii=False)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
