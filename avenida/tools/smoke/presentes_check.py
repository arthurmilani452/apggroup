#!/usr/bin/env python3
"""
Confere os PRESENTES por tempo de jogo (Config.Gifts) e os VISUAIS RAROS do cachorro (Config.HomeGuards.Dog.Looks) num servidor do Roblox de verdade
(Open Cloud, Luau Execution).

    python3 avenida/tools/smoke/presentes_check.py              # as duas partes (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/presentes_check.py --servidor   # só o servidor
    python3 avenida/tools/smoke/presentes_check.py --telas      # só as telas (com --dump <a.json> guarda as árvores para desenhar)
    python3 avenida/tools/smoke/presentes_check.py --servidor --script   # só imprime o script Luau que seria enviado

Servidor: os sistemas de verdade (Economy, Plots, HomeGuards, Gifts...); o jogador é uma tabela, o tempo jogado é o que o teste disser e o Data é um
gravador: nenhum DataStore é tocado. Telas: o mesmo motor do screens_check, com o armário do correio, o botão da lateral e a galeria dos visuais.
Não exercitado aqui: a cena do pombo e a transformação do cachorro (têm os seus testes no Lune), o som, o toque de uma pessoa e o save de verdade.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import casa_check  # noqa: E402
import game_check  # noqa: E402
import guardas_check  # noqa: E402
import screens_check  # noqa: E402

SERVER = r"""
	machines() scenes()
	local Gifts, HG = Registry.Gifts, Registry.HomeGuards
	local GR, Formulas, HttpService = require(Shared.GiftRules), require(Shared.Formulas), game:GetService("HttpService")
	local G, DOG = Config.Gifts, Config.HomeGuards.Dog
	local played, states, sent, saves = {}, {}, {}, 0
	HG.PlayerList = function() return people end
	Registry.Data.PlayTimeNow = function(p) return played[p] or 0 end
	Registry.Data.Save = function() saves += 1 end
	Registry.Remotes.State = { FireClient = function(_, who, state) states[who.Name] = state end }
	Registry.Remotes.Event = { FireClient = function(_, who, kind, data) table.insert(sent, { who.Name, kind, data }) end }
	local function join(name, seconds, over)
		local p = fake(name, over)
		played[p] = seconds
		Plots.Assign(p)
		p.profile.CanSave, p.profile.Final = true, false
		Gifts.OnLoaded(p)
		return p
	end
	-- o pedido da tela (a taxa é de Rate por segundo)
	local function take(p, k)
		task.wait(1 / G.Rate + 0.03)
		local ok, got = Gifts.Take(p, k)
		return ok, got
	end
	local function state(p) Economy.Push(p) task.wait(0.4) return states[p.Name] end
	local folder = ReplicatedStorage:FindFirstChild("Remotes")
	r.remote = folder and folder:FindFirstChild("Gifts") and folder.Gifts.ClassName

	-- 1) no tutorial o relógio já corre, mas ninguém pega nada
	local nino = join("Nino", 5000, { Tutorial = 3 })
	played[nino] += 300
	r.child = { state(nino).Gifts == nil, (take(nino, 1)) }
	nino.profile.Data.Tutorial = Config.Tutorial.Steps + 1
	local s = state(nino).Gifts
	r.grown = s and { os.time() - s.Since, s.Got, s.Count, s.Turn > os.time(), (take(nino, 1)), (take(nino, 2)), (take(nino, 3)) }

	-- 2) a hora de cada um, o prêmio certo, uma vez só
	local ana = join("Ana", 1000, { Tutorial = 6, Farm = 5, House = 2, Wallet = 1e6 })
	local d = ana.profile.Data
	local income = Formulas.FarmIncome(5)
	r.income = { income, state(ana).Gifts.Income }
	played[ana] = 1000 + G.List[1].At - G.Grace - 1
	r.early = (take(ana, 1))
	played[ana] = 1000 + G.List[1].At
	local wallet = d.Wallet
	local ok1, got1 = take(ana, 1)
	r.first = { ok1, d.Wallet - wallet, got1 and got1.k, got1 and got1.items[1].kind, got1 and got1.items[1].amount }
	r.again = { (take(ana, 1)), d.Wallet - wallet }
	r.bad = 0
	for _, k in { 0, 13, -1, 1.5, 0 / 0, math.huge, "2", {}, true } do if take(ana, k) then r.bad += 1 end end
	if take(ana, nil) then r.bad += 1 end
	played[ana] = 1000 + G.List[2].At
	local smoke, banana, yes = d.Escape.Smoke, d.Escape.Banana, 0
	task.wait(1)
	for _ = 1, 3 do task.spawn(function() if Gifts.Take(ana, 2) then yes += 1 end end) end
	task.wait(0.2)
	r.twice = { yes, d.Escape.Smoke - smoke, d.Escape.Banana - banana }

	-- 3) o dia inteiro: a conta de tudo o que veio
	played[ana] = 1000 + G.List[#G.List].At
	wallet, banana = d.Wallet, d.Escape.Banana
	local parts, comum, raro, all = d.Parts, d.Decoders.Comum, d.Decoders.Raro, 0
	for k = 3, #G.List do if take(ana, k) then all += 1 end end
	r.day = { all, (d.Wallet - wallet) / income, d.Escape.Banana - banana, d.Parts - parts, d.Decoders.Comum - comum, d.Decoders.Raro - raro, d.Looks.Cookies }
	s = state(ana).Gifts
	r.full = { s.Got == bit32.lshift(1, #G.List) - 1, s.Count }

	-- 4) virou o dia: o que estava pronto e ninguém pegou entra sozinho, e a conta do dia recomeça
	d.Gifts.Day -= 1
	d.Gifts.Got -= 1 + 8 -- o 1 e o 4 ficaram lá
	d.Gifts.Count -= 2
	wallet = d.Wallet
	Gifts.OnLoaded(ana)
	Gifts.OnLoaded(ana)
	s = state(ana).Gifts
	r.late = { (d.Wallet - wallet) / income, s.Got, s.Count, os.time() - s.Since, (take(ana, 1)) }

	-- 5) o visual raro: só com cachorro, com biscoito, e a força continua a do nível
	local a = Plots.IndexOf(ana)
	local function body_() return Workspace.HomeGuards:FindFirstChild("Cao" .. a) end
	-- (deu certo?, "" ou o motivo, os biscoitos que sobraram, o que o cachorro está vestindo um passo dele depois)
	local function look(kind) local ok, why = HG.Look(ana, kind) task.wait(DOG.Tick * 2.5) return { ok, why or "", d.Looks.Cookies, body_() and body_():GetAttribute("Skin") or 0 } end
	d.Looks.Cookies = 4
	r.nodog = look("Cristal")
	pivot(ana, baseOf(a) * CFrame.new(0, 0.1 + standing(ana), 20))
	r.bought = (Economy.Purchase(ana, "Dog"))
	waitFor(function() return body_() ~= nil end, 2)
	r.plain = { body_():GetAttribute("Skin") or 0, body_():GetAttribute("Turn") == nil }
	r.short = look("Anjo")
	r.odd = { look(5), look("Inventado"), look(nil) }
	saves = 0
	r.crystal = look("Cristal")
	r.turned = { Workspace:GetServerTimeNow() - (body_():GetAttribute("Turn") or 0), saves }
	r.same = look("Cristal")
	r.usual = look("")
	r.back = look("Cristal")
	r.free = saves
	r.strength = { body_():GetAttribute("MaxHealth"), DOG.Levels[1].Health }
	local turn = body_():GetAttribute("Turn")
	r.second = (Economy.Purchase(ana, "Dog"))
	task.wait(0.4)
	r.bigger = { body_():GetAttribute("Level"), body_():GetAttribute("Skin"), body_():GetAttribute("MaxHealth"), DOG.Levels[2].Health, body_():GetAttribute("Turn") == turn }
	local seen = state(ana).Looks
	r.seen = seen and { seen.Cookies, seen.On, seen.Own.Cristal }
	r.json = pcall(function() return HttpService:JSONEncode({ d.Gifts, d.Looks }) end)
	Plots.Release(ana)
"""

TELAS = r"""
local ok, err = pcall(function()
	Locale.Set("pt")
	player:SetAttribute("LessMotion", true)
	local G = Config.Gifts
	local What = require(Shared.GiftRules).What
	local asked, reply, scenes = {}, { ok = true }, 0
	_G.Tela.Gifts = { InvokeServer = function(_, k) table.insert(asked, k) task.wait(0.1) return reply.ok, if reply.ok then { k = k, items = What(k, 100) } else nil end }
	_G.Tela.HomeGuards = { InvokeServer = function(_, what, kind) table.insert(asked, what .. " " .. kind) return reply.ok, reply.why end }
	_G.Tela.GiftScene = { Play = function() scenes += 1 return false end }
	local Hud, Gifts, Panel, Guards = require(Client.Hud), require(Client.Gifts), require(Client.GiftPanel), require(Client.GuardPanel)
	local hudGui = Instance.new("ScreenGui")
	hudGui.Name, hudGui.Parent = "AvenidaHud", playerGui
	player.CharacterAdded = signal()
	Hud.Mount(hudGui)
	local host = UIKit.create("Frame", { Name = "Toasts", Size = UDim2.fromOffset(400, 200), BackgroundTransparency = 1, Parent = hudGui })
	local gallery = 0
	Gifts.Start({ Host = host, Order = function() return 1 end, Gallery = function() gallery += 1 end })
	local now = function() return Workspace:GetServerTimeNow() end
	local function snap(played, got, looks) return snapshot({ Gifts = { Since = now() - played, Got = got, Turn = now() + 9e4, Income = 100, Count = 5 }, Looks = looks or { Cookies = 4, Own = {}, On = "" }, Guards = { Dog = 1, Guard = 0, Name = 1, Out = 0 } }) end
	local VIEWS = { pc = Vector2.new(1280, 720), celular = Vector2.new(750, 381), empe = Vector2.new(390, 844), iphone = Vector2.new(832, 440), tablet = Vector2.new(1180, 820), tv = Vector2.new(1920, 1080) }
	local function screen(name)
		view = VIEWS[name]
		_G.Tela.UserInputService.TouchEnabled = name ~= "pc" and name ~= "tv"
	end
	-- o botão: escondido no tutorial, depois com o tempo, e com o número quando há o que pegar
	local function view() return Hud.GiftView() or { Text = "", Ready = 0 } end -- o que o ladrilho PRESENTES do MENU mostra
	local function count() return Hud.Waiting().Gifts or 0 end -- e o número da bolinha dele
	Gifts.SetSnapshot(snapshot({ Tutorial = 3 })) task.wait(0.4)
	r.hidden = Hud.GiftView() == nil
	Gifts.SetSnapshot(snap(60, 0)) task.wait(0.6)
	r.counting = { Hud.GiftView() ~= nil, view().Text, count() > 0 }
	Gifts.SetSnapshot(snap(1000, 1)) task.wait(0.6)
	r.ready = { count() > 0, tostring(count()) }
	-- o armário nos seis tamanhos e nas duas línguas
	for _, case in { { "pc", 1000, 1 }, { "celular", 1000, 1 }, { "empe", 1000, 1 }, { "iphone", 4000, 3 }, { "tablet", 10, 0 }, { "tv", 4000, 4095 }, { "celular", 4000, 4095 }, { "empe", 100, 0 } } do
		for _, lang in { "pt", "en" } do
			screen(case[1])
			Locale.Set(lang)
			Gifts.SetSnapshot(snap(case[2], case[3]))
			Gifts.Open()
			task.wait(0.35)
			shot("presentes_" .. case[1] .. "_" .. case[2] .. "_" .. lang)
			Panel.Close()
			settle()
		end
	end
	Locale.Set("pt")
	-- pegar: dois toques, um pedido; o recado e o carimbo; recusado, volta
	screen("pc")
	Gifts.SetSnapshot(snap(1000, 1)) Gifts.Open() task.wait(0.3)
	r.cells = { find("Gift1").Stamp.Visible, find("Gift2").Go.Visible, find("Gift12").Go.Visible }
	table.clear(asked)
	local before = #toasts
	press[find("Gift2")]() press[find("Gift2")]() press[find("Gift12")]()
	task.wait(1.6)
	r.took = { #asked, asked[1], scenes, #toasts - before, find("Gift2").Stamp.Visible }
	reply.ok = false
	press[find("Gift3")]() task.wait(0.4)
	r.refused = { #toasts - before, find("Gift3").Go.Visible }
	reply.ok = true
	press[find("Gallery")]() task.wait(0.2)
	r.gallery = gallery
	Panel.Close() settle()
	-- três toques depressa: vão os três, um de cada vez
	table.clear(asked)
	Gifts.SetSnapshot(snap(1000, 1)) Gifts.Open() task.wait(0.3)
	press[find("Gift2")]() press[find("Gift3")]() press[find("Gift4")]()
	task.wait(0.9)
	r.line = table.clone(asked)
	Panel.Close() settle()
	-- o State chega antes da resposta, como no servidor de verdade, e com os movimentos ligados: estoura, e no fim só o carimbo, sem raios girando atrás
	player:SetAttribute("LessMotion", false)
	local plain = _G.Tela.Gifts.InvokeServer
	_G.Tela.Gifts.InvokeServer = function(_, k)
		Gifts.SetSnapshot(snap(1000, 3))
		return true, { k = k, items = What(k, 100) }
	end
	Gifts.SetSnapshot(snap(1000, 1)) Gifts.Open() task.wait(0.8)
	local cell = find("Gift2")
	local rays = cell:FindFirstChild("Rays", true)
	press[cell]() task.wait(0.6)
	r.burst = { rays.Visible, cell.Stamp.Visible }
	task.wait(1.6)
	local turned = rays.Rotation
	task.wait(0.3)
	r.after = { rays.Visible, cell.Stamp.Visible, rays.Rotation == turned }
	-- sacudido duas vezes, com a tela virando no meio: a embalagem volta ao lugar
	local pack = find("Gift9").Pack
	press[find("Gift9")]() task.wait(0.6)
	screen("empe") panels.Parent:SetAttribute("Virou", true) task.wait(0.6)
	local home = pack.Position
	press[find("Gift9")]() task.wait(0.6)
	r.shake = { pack.Position == home, tostring(home), tostring(pack.Position) }
	screen("pc")
	Panel.Close() settle()
	_G.Tela.Gifts.InvokeServer = plain
	player:SetAttribute("LessMotion", true)
	-- a cena do pombo: só no último que esperava e na caixa dourada; com outros esperando, abre ali mesmo no armário
	local function flies(played, got, k)
		Gifts.SetSnapshot(snap(played, got)) Gifts.Open() task.wait(0.3)
		local was = scenes
		press[find("Gift" .. k)]() task.wait(0.6)
		Panel.Close() settle()
		return scenes - was
	end
	r.flies = { flies(130, 0, 1), flies(4000, 0, 12), flies(4000, 0, 5) }
	-- a galeria dos visuais
	for _, case in { { "pc", {}, "" }, { "celular", { Cristal = true }, "Cristal" }, { "empe", { Cristal = true, Anjo = true }, "" } } do
		for _, lang in { "pt", "en" } do
			screen(case[1])
			Locale.Set(lang)
			Guards.Open(snap(1000, 1, { Cookies = 9, Own = case[2], On = case[3] }), "Looks")
			task.wait(0.35)
			shot("visuais_" .. case[1] .. "_" .. lang)
			PanelKit.CloseCurrent()
			settle()
		end
	end
	Locale.Set("pt")
	screen("pc")
	Guards.Open(snap(1000, 1, { Cookies = 9, Own = {}, On = "" }), "Looks") task.wait(0.3)
	table.clear(asked)
	press[find("Pick1")]() task.wait(0.4)
	r.pick = asked[1]
	PanelKit.CloseCurrent() settle()
	r.left = 0
	for _, c in panels:GetChildren() do if c:IsA("GuiObject") then r.left += 1 end end
	hudGui:Destroy()
end)
if not ok then r.err = tostring(err) end
playerGui:Destroy() Client:Destroy()
return answer_(out)
"""


def build_servidor():
    casa_check.WANTED = tuple(casa_check.WANTED) + tuple(s for s in ("Gifts",) if s not in casa_check.WANTED)
    guardas_check.SERVER = SERVER
    return guardas_check.server_script()


def build_telas():
    screens_check.MODULES = screens_check.with_needs(("PanelKit", "JunkShop", "DeliveryCard", "Gifts", "GiftPanel", "GuardPanel"))
    return screens_check.build_script(TELAS)


def rows(title):
    lines = []

    def row(ok, text):
        lines.append((bool(ok), f"{'ok    ' if ok else 'FALHOU'} {title}: {text}"))

    return lines, row


def check_servidor(result):
    lines, row = rows("servidor")
    get = result["r"].get
    row(all(i["ok"] for i in result["inits"]), f"os sistemas ligam ({[i for i in result['inits'] if not i['ok']] or len(result['inits'])})")
    row(not get("err"), f"a conferência roda até o fim {get('err') or ''}")
    row(get("remote") == "RemoteFunction", f"o pedido existe ({get('remote')})")
    row(get("child") == [True, False], f"no tutorial a tela não sabe dos presentes e nada se pega ({get('child')})")
    grown = get("grown") or [0] * 7
    row(298 <= grown[0] <= 304 and grown[1:] == [0, 0, True, True, True, False], f"acabou o tutorial: o tempo já valia, dois esperando e o terceiro ainda não ({grown})")
    income = (get("income") or [0, 1])
    row(income[0] == income[1] and income[0] > 0, f"a renda que a tela mostra é a do servidor ({income})")
    row(get("early") is False and get("first") == [True, 30 * income[0], 1, "Money", 30 * income[0]], f"dois segundos antes não; na hora paga 30 s de renda ({get('early')}, {get('first')})")
    row(get("again") == [False, 30 * income[0]] and get("bad") == 0, f"o segundo pedido e os números tortos não valem ({get('again')}, {get('bad')})")
    row(get("twice") == [1, 1, 1], f"três pedidos juntos, um prêmio ({get('twice')})")
    row(get("day") == [10, 330, 2, 10, 1, 1, 4], f"o dia inteiro: dinheiro, bananas, peças, decodificadores e biscoitos na conta ({get('day')})")
    row(get("full") == [True, 12], f"os doze marcados ({get('full')})")
    late = get("late") or [0] * 5
    row(late[:3] == [70, 0, 12] and 0 <= late[3] <= 3 and late[4] is False, f"virou o dia: os dois esquecidos entram uma vez e o relógio recomeça ({late})")
    row(get("nodog") == [False, "LOOK_NODOG", 4, 0], f"sem cachorro não gasta biscoito ({get('nodog')})")
    row(get("bought") is True and get("plain") == [0, True], f"o cachorro chega com o jeito do nível ({get('plain')})")
    row(get("short") == [False, "LOOK_SHORT", 4, 0], f"faltou biscoito ({get('short')})")
    row(get("odd") == [[False, "BUY_ERROR", 4, 0]] * 3, f"pedido torto não vale ({get('odd')})")
    turned = get("turned") or [9, 0]
    row(get("crystal") == [True, "", 1, 6] and 0 <= turned[0] < 1 and turned[1] == 1, f"o de cristal: cobra 3, grava e o cachorro troca na hora ({get('crystal')}, {turned})")
    row(get("same") == [False, "", 1, 6] and get("usual") == [True, "", 1, 0] and get("back") == [True, "", 1, 6] and get("free") == 1,
        f"trocar o que já é dele é de graça ({get('same')}, {get('usual')}, {get('back')}, {get('free')})")
    strength = get("strength") or [0, 1]
    row(strength[0] == strength[1], f"a força continua a do nível ({strength})")
    bigger = get("bigger") or [0] * 5
    row(get("second") is True and bigger[0] == 2 and bigger[1] == 6 and bigger[2] == bigger[3] and bigger[4] is True, f"subiu de nível, continua vestido ({bigger})")
    row(get("seen") == [1, "Cristal", True] and get("json") is True, f"a tela sabe o que é dele, e o save cabe em JSON ({get('seen')})")
    errors = [q["text"][:240] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Gifts|HomeGuards|Plots|Economy|PlotBuilder)\]", q["text"])]
    row(not errors, f"nenhum erro na Saída {errors[:4] if errors else ''}")
    return lines


def check_telas(result):
    lines, row = rows("telas")
    get = result["r"].get
    row(not get("err"), f"tudo monta sem erro {get('err') or ''}")
    counting = get("counting") or [None] * 3
    row(get("hidden") is True and counting[0] is True and re.fullmatch(r"\d:\d\d", counting[1] or "") and counting[2] is False, f"o ladrilho dos presentes só tem o que dizer depois do tutorial: o tempo ({counting})")
    row(get("ready") == [True, "5"], f"com o número dos que esperam ({get('ready')})")
    row(get("cells") == [True, True, False], f"pego, pronto e contando ({get('cells')})")
    row(get("took") == [1, 2, 0, 1, True], f"dois toques, um pedido, um recado e o carimbo, sem sair do armário ({get('took')})")
    row(get("line") == [2, 3, 4], f"três toques depressa, três presentes, um de cada vez ({get('line')})")
    row(get("burst") == [True, False] and get("after") == [False, True, True], f"o State antes da resposta: estoura, e no fim só o carimbo ({get('burst')}, {get('after')})")
    row((get("shake") or [False])[0], f"a embalagem sacudida volta ao lugar, também com o celular virado ({get('shake')})")
    row(get("flies") == [1, 1, 0], f"o pombo entrega o último que esperava e a caixa dourada ({get('flies')})")
    row(get("refused") == [2, True], f"recusado, avisa e o botão volta ({get('refused')})")
    row(get("gallery") == 1 and get("pick") == "Look Cristal", f"a porta da galeria e o pedido do visual ({get('gallery')}, {get('pick')})")
    row(get("left") == 0, f"nada sobra na tela ({get('left')})")
    shots = result.get("shots") or {}
    sliced, tight = screens_check.skin_fit(shots)
    row(len(shots) == 22 and sliced > 100 and not tight, f"as bordas do kit cabem em tudo ({len(shots)} telas, {sliced} imagens; apertadas: {tight[:6]})")
    errors = [q["text"][:200] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Gifts|PanelKit|Hud|Models)\]", q["text"])]
    row(not errors, f"o Output fica sem erro nem aviso {errors[:4]}")
    return lines


def main():
    both = "--servidor" not in sys.argv and "--telas" not in sys.argv
    parts = []
    if both or "--servidor" in sys.argv:
        parts.append(("dos presentes (servidor)", build_servidor, check_servidor))
    if both or "--telas" in sys.argv:
        parts.append(("dos presentes (telas)", build_telas, check_telas))
    bad = total = 0
    for name, build, judge in parts:
        script = build()
        if "--script" in sys.argv:
            print(script)
            continue
        one = game_check.run_one(name, script, "180s")
        if one is None:
            return 1
        if "--dump" in sys.argv and one.get("shots"):
            with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
                json.dump(one, f, ensure_ascii=False)
        for ok, text in judge(one):
            print(text)
            total += 1
            bad += not ok
    if "--script" not in sys.argv:
        print(f"\n{total - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
