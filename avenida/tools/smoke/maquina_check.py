#!/usr/bin/env python3
"""
Confere a máquina de dinheiro na tela de quem joga, num servidor do Roblox de verdade: as notas saindo pela boca e caindo no monte, as peças
que se mexem, o nome e a renda em cima, a placa de melhorar, a chegada da máquina nova, o álbum de visuais e o miúdo que some de longe.

    python3 avenida/tools/smoke/maquina_check.py                  # confere
    python3 avenida/tools/smoke/maquina_check.py --dump ui.json   # também grava a árvore de cada tela (o estudo de composição usa)

A máquina aqui está no quintal, com Config.Home.On = false; dentro da casa é o maquina_casa_check. Os módulos são os de avenida/src (MintFX,
MintPanel, BaseSign, BaseNear), com o que só existe na tela de um jogador como dublê. O modelo de
cada máquina é um dublê com os nomes e os lugares das peças do modelo do Blender (models.json): a malha só existe depois do envio. Não
exercitado: o desenho de verdade no Roblox, o som, e como fica num celular de verdade.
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

MODULES = ("UISound", "Skin", "UIKit", "Toy", "Juice", "PanelKit", "JunkShop", "ShineFX", "DeliveryCard", "FriendPanel", "MintPanel", "Wayfinder", "RouteGuide", "ShelfPanel", "RebirthPanel", "GuardPanel", "BasePanel", "BaseSign", "BaseNear", "MintFX")
MODELS = os.path.join(os.path.dirname(game_check.SRC), "art", "blender", "out", "models.json")
STAGES = (1, 2, 3, 5, 10, 15)


def client_source(name):
    text = screens_check.client_source(name)
    if name in ("MintFX", "BaseSign"):
        text = screens_check.swap(text, 'require(script.Parent:WaitForChild("FX"))', "_G.Tela.FX", name)
    if name == "MintFX":  # o salão da casa: aqui não há
        text = screens_check.swap(text, 'require(script.Parent:WaitForChild("HomeInside"))', "_G.Tela.HomeInside", name)
    if name in ("MintFX", "BaseNear"):
        text = screens_check.swap(text, "workspace.CurrentCamera", "_G.Tela.Camera", name)
    return text


def machines():
    """{nível = {{nome, x, y, z}, ...}}: as peças que as telas procuram pelo nome, no lugar do desenho."""
    with open(MODELS, encoding="utf-8") as f:
        rows = {r["name"]: r for r in json.load(f)}
    out = []
    for n in STAGES:
        parts = [f'{{ "{name}", {x}, {y}, {z} }}' for name, (x, y, z) in rows[f"Maquina{n}"]["part_centers"].items()
                 if name.split("_")[0] in ("Nota", "Gira", "Sobe", "PiscaA", "PiscaB", "Perto")]
        out.append(f"[{n}] = {{ {', '.join(parts)} }}")
    return "local MACHINES: any = { " + ", ".join(out) + " }"


BODY = r"""
local Look, Formulas = require(Shared.MintLook), require(Shared.Formulas)
local ok, err = pcall(function()
	local S, STAGES = Config.FX.Mint, Config.PlotLook.Mint.Stages
	Config.Home.On = false -- a máquina no quintal, como sempre foi
	Locale.Set("pt")
	-- a máquina de uma base, como o PlotBuilder monta: o frame é o da peça Anchor, o modelo é o Stage
	local function wear(m, at, stage)
		for _, c in m:GetChildren() do if c:GetAttribute("Stage") then c:Destroy() end end
		local skin = Instance.new("Model")
		skin.Name = "Maquina" .. stage
		skin:SetAttribute("Stage", stage)
		for _, row in MACHINES[stage] do
			local p = Instance.new("Part")
			p.Name, p.Anchored, p.Size, p.CFrame = row[1], true, Vector3.one * 0.5, at * CFrame.new(row[2], row[3], row[4])
			p.Material = if string.find(row[1], "_Neon") then Enum.Material.Neon else Enum.Material.SmoothPlastic
			p.Parent = skin
		end
		skin.WorldPivot = at
		skin.Parent = m
		return skin
	end
	local function machine(where, owner, at, level, stage)
		where:SetAttribute("Owner", owner)
		local old = where:FindFirstChild("Built")
		if old then old:Destroy() end
		local built = Instance.new("Folder")
		built.Name = "Built"
		local m = Instance.new("Model")
		m.Name = "Mint"
		m:SetAttribute("Level", level)
		local anchor = Instance.new("Part")
		anchor.Name, anchor.Anchored, anchor.Transparency, anchor.CFrame, anchor.Parent = "Anchor", true, 1, at, m
		local skin = wear(m, at, stage or level)
		m.Parent = built
		built.Parent = where
		return m, skin
	end
	local frame = CFrame.new(20, 0, 30) * CFrame.Angles(0, math.rad(50), 0)
	local mine, skin = machine(plot, 1, frame, 1)
	local other = Instance.new("Folder")
	other.Name, other.Parent = "Plot2", plots
	local _, theirs = machine(other, 2, CFrame.new(-30, 0, 30), 5)

	_G.Tela.RunService.PreRender = signal()
	_G.Tela.Camera = { CFrame = CFrame.new(20, 12, 10) }
	local fxFolder = Instance.new("Folder")
	fxFolder.Name, fxFolder.Parent = "FXCheck", Workspace
	local sounds = {}
	_G.Tela.FX = { Folder = function() return fxFolder end, Sound = function(name) table.insert(sounds, name) end, Play = function() end }
	_G.Tela.HomeInside = { Shown = function() return false end, Changed = signal() }
	local Fx, Near, Panel = require(Client.MintFX), require(Client.BaseNear), require(Client.MintPanel)
	local function tick() _G.Tela.RunService.PreRender:Fire(1 / 60) task.wait() end
	local function during(seconds, fn) local from = os.clock() while os.clock() - from < seconds do tick() if fn then fn() end end end
	local function look(name, gui, w, h) out.shots[name] = { w = w, h = h, lang = Locale.Language(), tree = round(dump(gui)) } end
	local rich = snapshot({ Wallet = 1e9, Farm = 1, MintLook = 0, Delivered = 0, Vault = 10 })
	task.spawn(Fx.Start)
	Fx.Update(rich)
	during(0.3)

	-- 1) as duas máquinas ganham vida, com o nome e a renda
	local function viewsNow() local list = {} for _, v in fxFolder:GetChildren() do if v.Name == "MintView" then table.insert(list, v) end end return list end
	local function viewOf(name) for _, v in viewsNow() do if v.Shine.MintTag.Name_.Text == name then return v end end return nil end
	r.views = #viewsNow()
	local v = viewOf(Locale.T("MINT_NAME_1"))
	r.tag = v.Shine.MintTag.Name_.Text .. " " .. v.Shine.MintTag.Rate.Text
	r.wantTag = "CARIMBO +" .. PanelKit.Money(Formulas.FarmIncome(1)) .. "/s"
	r.neighbour = viewOf(Locale.T("MINT_NAME_5")) ~= nil

	-- 2) a nota sai pela boca, voa e cai no monte
	local row = STAGES[1]
	local slot, pile = frame * Vector3.new(table.unpack(row.Slot)), frame * Vector3.new(row.Pile[1], S.PileTop, row.Pile[2])
	local low, high, nearMouth, nearPile, most, pops = math.huge, -math.huge, math.huge, math.huge, 0, false
	during(Look.Every(1) * 2 + S.Fly + 0.3, function()
		local flying = 0
		for _, p in v:GetChildren() do
			if p.Name == "Bill" and p.Transparency < 1 then
				flying += 1
				low, high = math.min(low, p.Position.Y), math.max(high, p.Position.Y)
				nearMouth, nearPile = math.min(nearMouth, (p.Position - slot).Magnitude), math.min(nearPile, (p.Position - pile).Magnitude)
			end
		end
		most = math.max(most, flying)
		local pop = v.PopSpot.MintPop
		if pop.Enabled then pops = pop:FindFirstChild("Text").Text end
	end)
	r.fly = { low, high, nearMouth, nearPile, most }
	r.pop, r.wantPop = pops, "+" .. PanelKit.Money(Formulas.FarmIncome(1) * Look.Every(1))
	-- as peças que se mexem: a roda no eixo dela, a prensa sobe e desce
	local function part(model, start) for _, p in model:GetChildren() do if string.sub(p.Name, 1, #start) == start then return p end end return nil end
	local wheel, press_ = part(skin, "Gira_"), part(skin, "Sobe_")
	local top, bottom, home = -math.huge, math.huge, wheel.CFrame
	during(1.6, function() top, bottom = math.max(top, press_.Position.Y), math.min(bottom, press_.Position.Y) end)
	local turned = home:ToObjectSpace(wheel.CFrame)
	r.spins = select(2, turned:ToAxisAngle()) > 0.05
	r.bobs = top - bottom
	-- as luzes da outra se alternam: nunca as duas acesas
	local a, b = part(theirs, "PiscaA_"), part(theirs, "PiscaB_")
	r.blinks = { A = 0, B = 0, Both = 0 }
	during(1.3, function()
		local x, y = a.Material == Enum.Material.Neon, b.Material == Enum.Material.Neon
		if x and y then r.blinks.Both += 1 elseif x then r.blinks.A += 1 elseif y then r.blinks.B += 1 end
	end)

	-- 3) a placa: só a da própria base; sem dinheiro não chama; comprar é a mesma compra do painel
	local function face() return playerGui:FindFirstChild("MintSign") end
	r.signs = 0
	for _, c in fxFolder:GetChildren() do if c.Name == "MintSign" then r.signs += 1 end end
	local alert = fxFolder.MintSign:FindFirstChild("Alert", true)
	Fx.Update(snapshot({ Wallet = 1, Farm = 1, MintLook = 0, Delivered = 0, Vault = 10 }))
	r.poor = alert.Enabled == false and face().Buy.BackgroundColor3 == UIKit.Colors.Track
	Fx.Update(rich)
	r.rich = alert.Enabled == true and face().Buy.BackgroundColor3 == UIKit.Colors.Buy
	local function price() return face().Buy:FindFirstChildOfClass("TextLabel").Text end
	r.sign, r.price, r.wantPrice = face().Title.Text .. " | " .. face().Gain.Text, price(), PanelKit.Money(Formulas.UpgradeCost("Farm", 2))
	look("maquina_placa", face(), 360, 204)
	look("maquina_etiqueta", v.Shine.MintTag, S.Tag.W, S.Tag.H)
	answer = function() Fx.Update(snapshot({ Wallet = 1e9, Farm = 2, MintLook = 0, Delivered = 0, Vault = 10 })) return true end
	press[face().Buy]()
	r.bought = #calls == 1 and calls[1][1] == "Farm"
	r.after, r.wantAfter = price(), PanelKit.Money(Formulas.UpgradeCost("Farm", 3))

	-- 4) a base é refeita com a máquina nova: chega crescendo, com som e anel, e o nome muda
	mine, skin = machine(plot, 1, frame, 2)
	local small, ring = 1, false
	during(S.Grow + 0.5, function() small = math.min(small, skin:GetScale()) ring = ring or fxFolder:FindFirstChild("MintRing") ~= nil end)
	r.grow = { small, skin:GetScale() }
	r.party = table.concat(sounds, ",") .. (if ring then " anel" else "")
	r.renamed = viewOf(Locale.T("MINT_NAME_2")) ~= nil and viewOf(Locale.T("MINT_NAME_1")) == nil
	-- trocar só o visual: cresce, mas sem festa
	skin = wear(mine, frame, 3)
	small = 1
	during(S.Grow + 0.4, function() small = math.min(small, skin:GetScale()) end)
	r.swap = small < 0.9 and #sounds == 1 and viewOf(Locale.T("MINT_NAME_3")) ~= nil
	r.sameRate = viewOf(Locale.T("MINT_NAME_3")).Shine.MintTag.Rate.Text == "+" .. PanelKit.Money(Formulas.FarmIncome(2)) .. "/s"

	-- 5) cofre cheio: para de imprimir e avisa
	Fx.Update(snapshot({ Wallet = 1e9, Farm = 2, MintLook = 3, Delivered = 0, Vault = 20000, VaultCap = 20000 }))
	r.full = viewOf(Locale.T("MINT_NAME_3")).Shine.MintTag.Rate.Text
	during(S.Fly + S.Rest + S.Fade + 0.2)
	local out_ = 0
	for _, p in viewOf(Locale.T("MINT_NAME_3")):GetChildren() do if p.Name == "Bill" and p.Transparency < 1 then out_ += 1 end end
	r.fullBills = out_
	Fx.Update(rich)

	-- 6) ir embora e voltar cinco vezes: tudo no lugar do desenho (nada anda aos poucos)
	local note, light = part(skin, "Nota_"), part(theirs, "PiscaA_")
	local home2 = nil
	for _, row2 in MACHINES[3] do if row2[1] == note.Name then home2 = frame * Vector3.new(row2[2], row2[3], row2[4]) end end
	local worst = 0
	for _ = 1, 5 do
		during(0.33)
		_G.Tela.Camera = { CFrame = CFrame.new(900, 12, 10) }
		during(S.Scan + 0.1)
		worst = math.max(worst, (note.Position - home2).Magnitude, light.Transparency)
		_G.Tela.Camera = { CFrame = CFrame.new(20, 12, 10) }
		during(S.Scan + 0.1)
	end
	r.drift = worst
	r.back = #viewsNow()

	-- 7) o miúdo some de longe (cada tela), e volta de perto
	local tiny = part(theirs, "Perto_")
	local N = Config.FX.Near
	Near.Scan(Vector3.new(-30, 5, 30))
	local shown = tiny.LocalTransparencyModifier
	Near.Scan(Vector3.new(-30 - N.Far - N.Margin - 5, 5, 30))
	local gone = tiny.LocalTransparencyModifier
	Near.Scan(Vector3.new(-30 - N.Far + 5, 5, 30))
	r.near = { shown, gone, tiny.LocalTransparencyModifier, part(theirs, "Nota_").LocalTransparencyModifier }

	-- 8) o álbum: abre pela placa; a trancada não chama o servidor; usar chama; o painel da Base mostra a mesma máquina
	calls = {} ; table.clear(toasts)
	_G.Tela.Buy.InvokeServer = function(_, kind, id) table.insert(calls, { kind, id }) return true end
	local mid = snapshot({ Wallet = 5e4, Farm = 5, MintLook = 0, Delivered = 27, Vault = 10 })
	Fx.Update(mid)
	task.wait(M.BuyQuiet)
	press[face().Look]()
	task.wait(0.4)
	r.album = find("MintPanelScrim") ~= nil
	r.tiles, r.locked, r.using = 0, 0, ""
	for n in STAGES do
		local tile = find("Look" .. n)
		if tile then r.tiles += 1 end
		if tile.Need.Text ~= "" then r.locked += 1 end
		if tile.Tag.Visible then r.using ..= n .. " " end
	end
	local function stage() return find("Stage") end
	r.first = { stage().Title.Text, stage().Primary:FindFirstChildOfClass("TextLabel").Text }
	shot("maquina_album")
	press[find("Look9")]()
	r.shut = { stage().Title.Text, stage().Need.Text, stage().Primary:FindFirstChildOfClass("TextLabel").Text }
	press[stage().Primary]()
	r.refused = #calls == 0 and #toasts == 1 and toasts[1]
	shot("maquina_trancada")
	press[find("Look12")]()
	r.can = { stage().Title.Text, stage().Primary:FindFirstChildOfClass("TextLabel").Text }
	press[stage().Primary]()
	r.used = calls[1]
	r.usedTag = find("Look12").Tag.Visible and not find("Look5").Tag.Visible
	r.usedText = stage().Primary:FindFirstChildOfClass("TextLabel").Text
	task.wait(M.BuyQuiet)
	press[find("Look5")]() press[stage().Primary]() -- a do nível: volta a seguir o nível
	r.follow = calls[2]
	PanelKit.CloseCurrent()
	settle()
	for _, s in { { "celular_maquina_album", 750, 381, "pt" }, { "empe_maquina_album", 390, 844, "pt" }, { "en_maquina_album", 1280, 720, "en" } } do
		view = Vector2.new(s[2], s[3])
		Locale.Set(s[4])
		Panel.Open(mid)
		press[find("Look14")]()
		task.wait(0.7) -- as máquinas chegam uma por uma
		shot(s[1])
		PanelKit.CloseCurrent()
		settle()
	end
	Locale.Set("pt")
	for _, s in { { "maquina_base", 1280, 720 }, { "celular_maquina_base", 750, 381 }, { "empe_maquina_base", 390, 844 } } do
		view = Vector2.new(s[2], s[3])
		mid.MintLook = 12
		require(Client.BasePanel).Open(mid)
		task.wait(0.7) -- os cartões chegam um por um
		local card = find("RowFarm")
		if s[1] == "maquina_base" then
			r.baseLook = card.Picture.ImageRectOffset == Panel.Offset(12)
			press[card.Look]()
			settle()
			r.fromBase = find("MintPanelScrim") ~= nil
			PanelKit.CloseCurrent() settle()
			require(Client.BasePanel).Open(mid)
			task.wait(0.7)
		end
		shot(s[1])
		PanelKit.CloseCurrent()
		settle()
	end
	view = Vector2.new(1280, 720)

	-- 9) no máximo, em inglês e com "Menos movimento": a placa não vende, nada se mexe
	attributes:SetAttribute("LessMotion", true)
	Locale.Set("en")
	mine, skin = machine(plot, 1, frame, 10)
	Fx.Update(snapshot({ Wallet = 1e12, Farm = 10, MintLook = 0, Delivered = 0, Vault = 10 }))
	during(0.4)
	r.top = face().Title.Text .. " | " .. face().Gain.Text
	r.topButton, r.topLook = face().Buy.Visible, face().Look.AnchorPoint.X == 0.5
	look("maquina_placa_maximo", face(), 360, 204)
	local parts, moved = {}, 0
	for _, p in skin:GetChildren() do parts[p] = p.Position end
	during(1)
	for p, at in parts do moved = math.max(moved, (p.Position - at).Magnitude) end
	r.still = moved
	local bills = 0
	for _, p in viewOf(Locale.T("MINT_NAME_10")):GetChildren() do if p.Name == "Bill" and p.Transparency < 1 then bills += 1 end end
	r.stillBills = bills

	-- 10) a base some: a placa e as luzes vão junto
	plot.Built:Destroy()
	during(S.Scan + 0.15)
	r.gone = face() == nil and fxFolder:FindFirstChild("MintSign") == nil
	r.left = #viewsNow()
end)
if not ok then r.err = tostring(err) end
return HttpService:JSONEncode(out)
"""


def build():
    game = [(n, t) for n, t in game_check.modules(game_check.GAME) if n in ("Models", "Registry")]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, client_source(n)) for n in dict.fromkeys(("PanelBits", *MODULES))]),
        "local ICONS_WITHOUT_ID = { " + ", ".join(f'"{n}"' for n in screens_check.icons_without_id()) + " }",
        "local WEAPONS = {" + ", ".join(f'"{w}"' for w in screens_check.WEAPONS) + "}",
        machines(), museum_check.HEAD, screens_check.PRELUDE, BODY,
    ])


def check(result):
    lines, bad = [], 0
    get = result["r"].get

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    row(not get("err"), f"a máquina roda na tela sem erro {get('err') or ''}")
    row(get("views") == 2 and get("neighbour"), f"a da base e a do vizinho ganham vida ({get('views')})")
    row(get("tag") == get("wantTag"), f"em cima, o nome e quanto rende ({get('tag')}, esperado {get('wantTag')})")
    low, high, mouth, pile, most = get("fly") or [0, 0, 99, 99, 0]
    row(low > 0.5 and high < 9 and mouth < 1.2 and pile < 1 and most > 0, f"a nota sai da boca, voa e cai no monte (altura {low:.1f} a {high:.1f}, a {mouth:.2f} da boca e a {pile:.2f} do monte)")
    row(get("pop") == get("wantPop"), f"caiu no monte, sobe o quanto rendeu ({get('pop')}, esperado {get('wantPop')})")
    row(get("spins") is True and 0.2 < (get("bobs") or 0) < 0.45, f"a roda gira e a prensa sobe e desce ({get('bobs')})")
    blinks = get("blinks") or {}
    row(blinks.get("A", 0) > 5 and blinks.get("B", 0) > 5 and blinks.get("Both") == 0, f"as luzes piscam alternadas ({blinks})")
    row(get("signs") == 1 and get("poor") and get("rich"), f"uma placa só, a da própria base, e ela só chama quando o dinheiro dá ({get('signs')})")
    row(str(get("sign")).startswith("PRÓXIMA: IMPRESSORA") and get("price") == get("wantPrice"), f"a placa diz qual é a próxima, o que ela rende e quanto custa ({get('sign')} | {get('price')})")
    row(get("bought") and get("after") == get("wantAfter"), f"comprar pela placa é a mesma compra do painel, e o preço vira o da próxima ({get('after')})")
    grow = get("grow") or [1, 0]
    row(grow[0] < 0.9 and abs(grow[1] - 1) < 1e-3 and get("renamed"), f"a máquina nova chega crescendo e assenta no tamanho ({grow})")
    row(get("party") == "LevelUp anel", f"nível novo tem som e anel ({get('party')})")
    row(get("swap") and get("sameRate"), "trocar só o visual: ela cresce sem festa, e a renda é a mesma")
    row(get("full") == "COFRE CHEIO!" and get("fullBills") == 0, f"com o cofre cheio ela para e avisa ({get('full')}, {get('fullBills')} notas)")
    row((get("drift") if get("drift") is not None else 9) < 0.02 and get("back") == 2, f"ir e voltar cinco vezes não tira nada do lugar ({get('drift')})")
    row(get("near") == [0, 1, 0, 0], f"o miúdo some de longe e volta de perto; a nota fica ({get('near')})")
    row(get("album") and get("tiles") == 15 and get("locked") == 8 and get("using") == "5 " and get("first") == ["CHICLETE DE MOEDA", "EM USO"],
        f"o álbum abre pela placa, com as 15 e a de agora marcada ({get('tiles')}, {get('locked')} trancadas, em uso {get('using')}, {get('first')})")
    row((get("shut") or [""])[0] == "ÁRVORE DO DINHEIRO" and get("shut")[1:] == ["MELHORE ATÉ O NÍVEL 9", "TRANCADA"] and get("refused") == "Esse visual ainda está trancado", f"a trancada diz o que falta e não chama o servidor ({get('shut')}, {get('refused')})")
    row(get("can") == ["BALEIA", "USAR"] and get("used") == ["MintLook", "12"] and get("usedTag") and get("usedText") == "EM USO", f"usar uma aberta avisa o servidor e a marca muda ({get('can')}, {get('used')}, {get('usedText')})")
    row(get("follow") == ["MintLook", "0"], f"escolher a do nível volta a seguir o nível ({get('follow')})")
    row(get("baseLook") and get("fromBase"), "o painel da Base mostra a máquina em uso e abre o álbum")
    row(str(get("top")).startswith("MACHINE MAXED OUT") and get("topButton") is False and get("topLook"), f"no máximo a placa não vende mais, só troca o visual ({get('top')})")
    row(get("still") == 0 and get("stillBills") == 0, f"com menos movimento nada anda ({get('still')}, {get('stillBills')} notas)")
    row(get("gone") and get("left") == 1, f"sem a base, a placa e as notas somem (sobra a do vizinho: {get('left')})")
    count, tight = screens_check.skin_fit(result.get("shots") or {})
    row(count > 0 and not tight, f"as imagens cortadas em nove cabem ({count}) {tight[:4] if tight else ''}")
    errors = [q["text"][:220] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[Mint|\[BaseNear", q["text"])]
    row(not errors, f"nenhum erro na Saída {errors[:3] if errors else ''}")
    return lines, bad


def main():
    script = build()
    if "--script" in sys.argv:
        print(script)
        return 0
    result = game_check.run_one("da máquina de dinheiro", script, "120s")
    if result is None:
        return 1
    lines, bad = check(result)
    if "--dump" in sys.argv:
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump({"shots": result.get("shots", {})}, f, ensure_ascii=False)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
