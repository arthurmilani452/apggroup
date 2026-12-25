#!/usr/bin/env python3
"""
Confere o túnel da casa (Config.Tunnel) num servidor do Roblox de verdade (Open Cloud, Luau Execution), em três corridas.

    python3 avenida/tools/smoke/tunel_check.py                  # as três
    python3 avenida/tools/smoke/tunel_check.py --servidor       # a obra, a cobrança, a viagem e as recusas: Home, Plots, Escape, Carry e Economy de verdade
    python3 avenida/tools/smoke/tunel_check.py --mundo          # o alçapão vivo e a cena da viagem, num corpo R15
    python3 avenida/tools/smoke/tunel_check.py --tela           # o mapa das linhas em sete telas, a linha do cartão da noite e o "!" da Base
    python3 avenida/tools/smoke/tunel_check.py --dump <a.json>  # também grava a árvore das telas, para o estudo de composição
    python3 avenida/tools/smoke/tunel_check.py --script         # só escreve os scripts

O jogador é uma tabela e o Data é um gravador: nenhum DataStore é tocado. Não exercitado: como fica na tela, o som, a física do corpo andando, a
rede entre a tela e o servidor e um celular de verdade.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import screens_check  # noqa: E402

REMOTE = 'ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Tunnel", 20) :: any'


def rows(title):
    lines, bad = [], [0]

    def row(ok, text):
        bad[0] += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + f"{title}: " + text)

    return lines, bad, row


# ------------------------------------------------------------------ a tela

def screen_script():
    screens_check.MODULES = screens_check.with_needs(screens_check.MODULES + ("Malas", "Tunnel"))
    plain = screens_check.client_source
    swap = screens_check.swap

    def source(name):
        text = plain(name)
        if name == "MalaScene":  # aqui ninguém abre mala
            text = swap(text, "ReplicatedStorage.Remotes.Malas:InvokeServer(slot)", "_G.Tela.Malas(slot)", name)
        if name == "Tunnel":  # quem cobra e leva é o servidor: aqui, o do teste
            text = swap(text, REMOTE, "_G.Tela.Tunnel :: any", name)
        return text

    screens_check.client_source = source
    # a forma de cada bloco do quadro 3D (a bola, o cilindro) também vai na árvore, para o estudo desenhar o Doutor Tatu
    screens_check.PRELUDE = swap(screens_check.PRELUDE, 'mesh = d:IsA("MeshPart")', 'mesh = d:IsA("MeshPart"), shape = d:FindFirstChildOfClass("SpecialMesh") and d:FindFirstChildOfClass("SpecialMesh").MeshType.Name or d:IsA("Part") and d.Shape.Name or nil', "screens_check")
    screens_check.PRELUDE = swap(screens_check.PRELUDE, 'local model = o:FindFirstChildOfClass("Model")', 'local model = o:FindFirstChildWhichIsA("Model", true)', "screens_check")
    return screens_check.build_script(SCREEN)


SCREEN = r"""
local ok, err = xpcall(function()
	_G.Tela.RunService.PreRender, _G.Tela.RunService.PreSimulation = step, signal()
	images[""] = nil
	local Rules, Map, Tunnel, Malas = require(Shared.TunnelRules), require(Client.TunnelMap), require(Client.Tunnel), require(Client.Malas)
	local C = Config.Tunnel
	local asked, reply = {}, function() return true, nil end
	_G.Tela.Tunnel = { InvokeServer = function(_, what, stop) table.insert(asked, { what, stop }) return reply(what, stop) end }
	local SAVES = { 3, 14, 23, 31, 41, 48 }
	local function now() return Workspace:GetServerTimeNow() end
	local function line(level, digging, over)
		local s = snapshot({ House = 3, Wallet = 900000, Tunnel = { Level = level, Digging = digging, Saves = SAVES } })
		for k, v in over or {} do s[k] = v end
		return s
	end
	local function text(name) local o = find(name) return if o then (if o:IsA("TextLabel") then o.Text else o:FindFirstChildOfClass("TextLabel").Text) else nil end
	local acts, went, dug, closed = nil, {}, {}, {}
	local digAnswer = function() return true end
	acts = { Ride = function(n) table.insert(went, n) end, Dig = function(n) table.insert(dug, n) return digAnswer() end, Closed = function(leaving) table.insert(closed, leaving) end }
	Locale.Set("pt")

	-- 1) sem nenhuma parada: só a próxima, com o preço, o tempo e o que ela poupa
	Map.Open(line(0, 0, { Wallet = 1000 }), acts)
	settle()
	r.zero = { find("Go") == nil, text("Head"), find("Next").Stop.Text, find("Next").Saves.Text, text("Primary"), find("Next").More.Text }
	tap("Primary")
	r.poor = { #dug, toasts[#toasts] }
	tap("Stop3")
	r.order = toasts[#toasts]
	-- 2) com dinheiro: cavar uma vez, mesmo com dez toques; e o State igual não refaz o mapa
	Map.Update(line(0, 0))
	r.rich = find("Next").More.Text
	digAnswer = function() task.wait(0.3) return true end
	local button = find("Primary")
	for _ = 1, 10 do task.spawn(press[button]) end
	task.wait(0.5)
	r.once = #dug
	Map.Update(line(0, math.floor(now() + C.Stops[1].Time)))
	r.digging = { find("Next").Head.Text, find("Next").Left.Text, find("Primary") == nil, find("Tatu") ~= nil }
	PanelKit.CloseCurrent()
	settle()
	-- 3) o State que chega a toda hora (a moeda da máquina) não refaz nada; a obra que acaba com o mapa aberto abre a parada
	local done = math.floor(now() + 2)
	Map.Open(line(1, done), acts)
	local keep = find("Board")
	Map.Update(line(1, done, { Wallet = 900001 }))
	r.same = keep == find("Board")
	r.before = { find("Go").Stop.Text, find("Next").Head.Text }
	task.wait(4.5)
	r.after = { find("Go").Stop.Text, find("Next").Head.Text, find("Next").Stop.Text }
	-- 4) escolher o destino e viajar: fecha o mapa, pede a parada certa, uma vez, e diz que saiu para viajar
	tap("Stop1")
	r.pick = { find("Go").Stop.Text, find("Go").Saves.Text }
	Map.Update(line(1, done, { Tunnel = { Level = 1, Digging = done, Saves = SAVES, Wait = 1.6 } }))
	tap("Primary")
	r.wait = { #went, toasts[#toasts] }
	task.wait(2)
	r.ready = text("Primary")
	local n = #closed
	tap("Primary")
	settle()
	r.went = { #went, went[1], Map.Shown(), closed[#closed], #closed - n }
	Map.Open(line(2, 0), acts)
	settle()
	find("CloseButton")
	press[find("CloseButton")]()
	settle()
	r.closed = closed[#closed]
	-- 5) a linha completa
	Map.Open(line(6, 0), acts)
	settle()
	r.full = { find("Next") == nil, find("Full").Title.Text, find("Go").Stop.Text }
	PanelKit.CloseCurrent()
	settle()

	-- 6) as fotos
	local VIEWS = { pc = { 1280, 720, "pt" }, pc_en = { 1280, 720, "en" }, celular = { 812, 375, "pt" }, celular_en = { 812, 375, "en" }, mini = { 667, 375, "pt" }, empe = { 390, 844, "pt" }, empe_en = { 390, 844, "en" }, tablet = { 1024, 768, "pt" } }
	local STATES = {
		zero = { line(0, 0) }, meio = { line(3, 0, { Wallet = 7.4e6 }) }, pobre = { line(3, 0) }, cavando = { line(2, 0) }, nova = { line(3, 0, { Wallet = 7.4e6 }), 3 }, cheia = { line(6, 0) }, cinco = { line(5, 0, { Wallet = 9e7 }) },
	}
	for name, v in VIEWS do
		view = Vector2.new(v[1], v[2])
		Locale.Set(v[3])
		for what, s in STATES do
			if what == "meio" or what == "cavando" or v[3] == "pt" and name ~= "tablet" and name ~= "mini" then
				if what == "cavando" then s[1].Tunnel.Digging = math.floor(now() + C.Stops[3].Time * 0.42) end
				Map.Open(s[1], acts, s[2])
				task.wait(0.7)
				shot(name .. "_" .. what)
				PanelKit.CloseCurrent()
				settle()
			end
		end
	end

	-- 7) a linha no cartão do cofre da noite: a do túnel sozinha, e com a mala do Zé
	local formulas, MR = require(Shared.Formulas), require(Shared.MalaRules)
	_G.Tela.NightVault = { InvokeServer = function() return true, 1 end }
	player:SetAttribute("Tutorial", 6)
	player:SetAttribute("LessMotion", true)
	plot:SetAttribute("Owner", 1)
	r.note = {}
	for name, v in { pc_noite = VIEWS.pc, celular_noite = VIEWS.celular, empe_noite = VIEWS.empe, celular_juntas = VIEWS.celular, celular_mala = VIEWS.celular } do
		view = Vector2.new(v[1], v[2])
		Locale.Set("pt")
		local bag = string.find(name, "juntas") or string.find(name, "mala")
		plot:SetAttribute("Malas", MR.Encode({ List = if bag then { { Slot = 1, Kind = "Rara", Ready = math.floor(now() - 60) } } else {}, Dry = 0, Given = 2, Found = {} }))
		local copy = Client.NightCard:Clone()
		copy.Parent = Client
		local one = require(copy)
		local s = line(1, if name == "celular_mala" then 0 else math.floor(now() - 90), { Farm = 6, Night = { Money = math.floor(formulas.FarmIncome(6) * 1440), Away = 8 * 3600 } })
		Tunnel.SetSnapshot(s)
		one.Extra = function() return Tunnel.NightNote(Malas.NightNote) end
		one.SetSnapshot(s)
		local limit = os.clock() + 8
		while os.clock() < limit and not find("Primary") do task.wait() end
		local list = {}
		for _, d in panels:GetDescendants() do if d:IsA("TextLabel") and (d.Name == "TunnelText" or d.Name == "MalaText") then table.insert(list, d.Name .. ": " .. d.Text) end end
		r.note[name] = list
		shot(name)
		PanelKit.CloseCurrent()
		settle()
	end
	player:SetAttribute("LessMotion", nil)
	-- 8) o "!" no botão da Base: aceso pela mala OU pelo túnel, e um não apaga o do outro
	view = Vector2.new(1280, 720)
	r.hud = { pcall(function()
		local Hud = require(Client.Hud)
		for k, v in { MaxStamina = 100, Stamina = 100, BaseWalkSpeed = 20.8 } do body:SetAttribute(k, v) end
		player.CharacterAdded = signal()
		local hudGui = Instance.new("ScreenGui")
		hudGui.Name, hudGui.Parent = "AvenidaHud", playerGui
		Hud.Mount(hudGui)
		Hud.Update(snapshot({ Wallet = 5 }))
		task.wait(0.2)
		local badge = hudGui.Left.Base:FindFirstChild("Badge", true)
		r.badge = { badge.Visible }
		Hud.News(true, "Tunnel") table.insert(r.badge, badge.Visible)
		Hud.News(true) table.insert(r.badge, badge.Visible)
		Hud.News(false) table.insert(r.badge, badge.Visible)
		Hud.News(false, "Tunnel") table.insert(r.badge, badge.Visible)
	end) }
	r.left = #panels:GetChildren()
end, function(e) return debug.traceback(tostring(e), 2) end)
r.err = if ok then nil else tostring(err)
task.wait(0.2)
return answer_(out)
"""


def check_screen(result):
    lines, bad, row = rows("tela")
    get = result["r"].get
    row(not get("err"), f"o mapa monta em tudo, sem erro {get('err') or ''}")
    row(get("zero") == [True, "PRÓXIMA PARADA", "BAIRRO", "CHEGA 3 s ANTES", "CAVAR $150K", "FALTAM $149K"] and get("rich") == "OBRA DE 5 min", f"sem nenhuma parada: a próxima, o preço, o que ela poupa e quanto falta (ou o tempo da obra) ({get('zero')}, {get('rich')})")
    row((get("poor") or [9])[0] == 0 and get("order") == "Uma parada de cada vez, na ordem da linha", f"sem dinheiro nada é pedido; uma parada lá da frente diz que é uma de cada vez ({get('poor')}, {get('order')})")
    row(get("once") == 1, f"dez toques no CAVAR, um pedido ({get('once')})")
    d = get("digging") or [None] * 4
    row(d[0] == "CAVANDO" and re.fullmatch(r"(5:00|4:5\d)", str(d[1])) is not None and d[2:] == [True, True], f"cavando: a barra com o tempo, sem botão, e o Doutor Tatu na linha ({d})")
    row(get("same") is True, "o State que chega a toda hora não refaz o mapa")
    row(get("before") == ["BAIRRO", "CAVANDO"] and (get("after") or [0, 0, 0])[1:] == ["PRÓXIMA PARADA", "DESERTO"], f"a obra acaba com o mapa aberto: a parada abre e a próxima aparece ({get('before')} -> {get('after')})")
    row(get("pick") == ["BAIRRO", "CHEGA 3 s ANTES"], f"tocar numa parada aberta escolhe o destino ({get('pick')})")
    row((get("wait") or [9])[0] == 0 and "O carrinho está voltando" in str((get("wait") or [0, ""])[1]) and get("ready") == "VIAJAR!", f"na espera o botão conta, e depois volta ({get('wait')}, {get('ready')})")
    row(get("went") == [1, 1, False, True, 1] and get("closed") is False, f"VIAJAR! fecha o mapa e pede a parada escolhida, uma vez; o X fecha sem viajar ({get('went')}, {get('closed')})")
    row(get("full") == [True, "LINHA COMPLETA", "CENTRO FINANCEIRO"], f"com as seis, a linha completa ({get('full')})")
    note = get("note") or {}
    row(note.get("pc_noite") == ["TunnelText: O Doutor Tatu terminou: PRAIA!"] and note.get("celular_juntas") == ["MalaText: O Zé e o Doutor Tatu terminaram!"] and note.get("celular_mala") == ["MalaText: O Zé destrancou: MALA RARA!"], f"a linha no cartão da noite: a do túnel, a das duas juntas e a da mala ({note})")
    row((get("hud") or [False])[0] is True and get("badge") == [False, True, True, True, False], f"o ! da Base: um aviso não apaga o do outro ({get('hud')}, {get('badge')})")
    row(get("left") == 0, f"nada sobra na tela ({get('left')})")
    sliced, tight = screens_check.skin_fit(result.get("shots") or {})
    row(sliced > 60 and not tight, f"as bordas do kit cabem em tudo ({sliced} imagens; apertadas: {tight[:6]})")
    row(not result["logs"], f"o Output fica sem erro nem aviso {result['logs'][:3]}")
    return lines, bad[0]


def main():
    parts = [("da tela", screen_script, check_screen, "--tela")]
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
