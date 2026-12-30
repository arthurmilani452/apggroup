#!/usr/bin/env python3
"""
Confere o guia do começo na tela (TutorialUI, com as respostas do Shared/StartRules.Guide) num servidor do Roblox de verdade (Open Cloud): a pílula
e as setas nos passos 4 e 5, da compra da máquina ao Chinelo.

    python3 avenida/tools/smoke/guia_check.py                 # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/guia_check.py --dump ui.json  # também grava a árvore das telas (a foto de estudo é desenhada dela)
    python3 avenida/tools/smoke/guia_check.py --script        # só escreve o script

Os módulos são os de avenida/src e os dublês são os do screens_check: o jogador, as teclas e o RenderStepped. O terreno, a casa e a loja são peças de
mentira com os nomes de verdade. Não exercitado: as setas desenhadas no chão do mapa, a cena da porta (casa_cena_check) e a do cofre (cenas_check).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import screens_check  # noqa: E402

BODY = r"""
local ok, err = pcall(function()
	Locale.Set("pt")
	local input = _G.Tela.UserInputService
	local T = Config.Tutorial
	player.CharacterAdded = signal()
	local function part(name, at, parent)
		local p = Instance.new("Part")
		p.Name, p.Anchored, p.Size, p.CFrame, p.Parent = name, true, Vector3.one, CFrame.new(at), parent
		return p
	end
	local function folder(name, parent)
		local old = parent:FindFirstChild(name)
		if old then old.Parent = nil end
		local f = Instance.new("Folder")
		f.Name, f.Parent = name, parent
		return f
	end
	-- o terreno e a casa por dentro, a loja do tutorial com a vitrine, e o Ferro-Velho
	local anchors, built = folder("Anchors", plot), folder("Built", plot)
	part("Spawn", Vector3.new(0, 1, 20), anchors) part("Door", Vector3.new(0, 1, 5), anchors) part("Vault", Vector3.new(10, 1, 0), anchors)
	part("Vault", Vector3.new(10, 201, 0), built)
	local homes = folder("Homes", Workspace)
	part("Exit", Vector3.new(0, 201, 12), folder("Home1", homes))
	local bakery = folder(T.TargetShop, folder("Shops", Workspace))
	part("Register", Vector3.new(300, 1, 40), bakery)
	bakery:SetAttribute("Stock", 5)
	local shelf, items = folder("LootItems", bakery), {}
	for slot, rarity in { "Comum", "Epico", "Raro" } do
		local item = Instance.new("Model")
		item.Name = "Item" .. rarity
		item:SetAttribute("Slot", slot) item:SetAttribute("Rarity", rarity)
		part("Anchor", Vector3.new(300 + slot * 3, 3, 40), item)
		item.Parent = shelf
		items[rarity] = item
	end
	local HOME, INSIDE, STREET, AWAY = CFrame.new(0, 5, 20), CFrame.new(0, 201, -6), CFrame.new(40, 5, 0), CFrame.new(300, 5, 0)
	body:SetAttribute("BaseWalkSpeed", 24)
	body:SetAttribute("MaxStamina", 100) body:SetAttribute("Stamina", 100)

	local C: any, made = nil, 0
	local function world(w, h, touch)
		if C then C.gui:Destroy() C.M:Destroy() end
		playerGui:ClearAllChildren()
		view = Vector2.new(w, h)
		local mine = table.clone(input)
		mine.TouchEnabled, mine.KeyboardEnabled, mine.MouseEnabled = touch, not touch, not touch
		mine.PreferredInput = if touch then Enum.PreferredInput.Touch else Enum.PreferredInput.KeyboardAndMouse
		_G.Tela.UserInputService = mine
		made += 1
		local M = makeFolder(ReplicatedStorage, "Tela" .. made, CLIENT_SOURCES)
		require(M.UIKit).viewport = function() return view end
		require(M.Skin).Enable()
		local gui = Instance.new("ScreenGui")
		gui.Name, gui.Parent = "AvenidaHud", playerGui
		local Hud = require(M.Hud)
		Hud.Mount(gui)
		require(M.WeaponBar).Start(gui)
		require(M.AttackInput).Start(gui)
		local Lesson = require(M.TutorialUI)
		Lesson.Start(function() end)
		Lesson.SetTop(Hud.CenterTop())
		-- o MENU de verdade: é dentro dele que mora a BASE
		require(M.PanelKit).Init(playerGui, function() end)
		local Menu = require(M.MenuPanel)
		for _, name in { "Base", "Heists", "Settings" } do Hud.On[name] = function() end end
		require(M.NextPrize).Start({ Open = function() end, Close = Menu.Close })
		Menu.Start()
		C = { M = M, gui = gui, Hud = Hud, Lesson = Lesson, Menu = Menu, Kit = require(M.UIKit) }
	end
	local function start(over)
		local s = snapshot({ Wallet = 0, Vault = 0, VaultCap = 1200, Income = 4, House = 1, Fence = 0, Farm = 2, Treadmill = { Tier = 1, Level = 0, Bar = 0 }, Stamina = 0, Parts = 0, Decoders = {}, Pistons = {},
			Weapons = { Soco = 1 }, Escape = { Smoke = 0, Banana = 0, Skate = false }, Security = 1, Tutorial = 5, Delivered = 1 })
		for k, v in over do s[k] = v end
		return s
	end
	local function frames(secs)
		local t = os.clock()
		while os.clock() - t < secs do step:Fire(1 / 60) task.wait() end
	end
	local function pill() return playerGui.AvenidaTutorial.Pill end
	-- a seta de tela: "MENU" (de cima do botão, apontando para baixo), "BASE" (por cima da janela aberta, apontando para cima, do pé do ladrilho) ou "" (não está)
	local function arrow()
		local layer = playerGui:FindFirstChild("AvenidaTutorialArrow")
		local one = layer and layer:FindFirstChild("BaseArrow")
		if not (one and one.Visible) then return "" end
		local over = layer.DisplayOrder > playerGui.AvenidaPanels.DisplayOrder
		return if one.Rotation == 90 and not over then "MENU" elseif one.Rotation == -90 and over and C.Menu.TileRect("Base") ~= nil then "BASE" else "torta"
	end
	local function read() -- o que a pílula diz, onde está o marco, e para onde vai a seta de tela
		local way = Workspace:FindFirstChild("AvenidaTutorialFX")
		local pin = way and way:FindFirstChild("Pin")
		local progress, prize = pill():FindFirstChild("Progress", true), pill():FindFirstChild("Prize", true)
		local art = ""
		for _, name in { "cofre", "chinelo" } do if prize and prize.Visible and prize.Image == AssetIds[name] then art = name end end
		return {
			pill():FindFirstChild("Text", true).Text, if pin and pin.Enabled then (if pin.Adornee.Parent.Name == "Anchor" then pin.Adornee.Parent.Parent.Name else pin.Adornee.Parent.Name) else "",
			arrow(), if progress.Visible then progress.Text else "", art,
		}
	end
	local function lesson(over, at, secs)
		root.CFrame = at
		player:SetAttribute("Tutorial", over.Tutorial)
		player:SetAttribute("HomeIn", if at == INSIDE then 1 else nil)
		body:SetAttribute("Carrying", over.Bag or 0)
		local s = start(over)
		C.Hud.Update(s)
		C.Menu.Update(s)
		C.Lesson.Update(s)
		C.Lesson.SetStep(over.Tutorial)
		frames(secs or 0.9)
		return read()
	end

	-- 1) a segunda volta inteira, na ordem em que ela acontece
	_G.Tela.At = "o caminho"
	world(812, 375, true)
	r.way = {}
	for _, s in {
		{ { Tutorial = 3, Wallet = 40, Vault = 90, Delivered = 0, Farm = 1, Bag = 60 }, AWAY }, -- o malote na mão
		{ { Tutorial = 4, Wallet = 100, Vault = 100, Farm = 1 }, HOME }, -- entregou: a máquina, na BASE, que mora no MENU
		{ { Tutorial = 5, Wallet = 0, Vault = 62 }, HOME }, -- comprou: $0, e o cofre dela tem dinheiro
		{ { Tutorial = 5, Wallet = 0, Vault = 70 }, INSIDE }, -- passou pela porta: o marco no cofre
		{ { Tutorial = 5, Wallet = 30, Vault = 4 }, INSIDE }, -- recolheu: a saída
		{ { Tutorial = 5, Wallet = 30, Vault = 40 }, STREET }, -- na rua: o item mais caro da vitrine
		{ { Tutorial = 5, Wallet = 30, Vault = 60, Bag = 60 }, AWAY },
		{ { Tutorial = 5, Wallet = 80, Vault = 90, Delivered = 2 }, HOME }, -- voltou: com o cofre já dá para o Chinelo
		{ { Tutorial = 5, Wallet = 220, Vault = 0, Delivered = 2 }, INSIDE },
		{ { Tutorial = 5, Wallet = 220, Vault = 20, Delivered = 2 }, STREET }, -- só agora o Ferro-Velho
	} do table.insert(r.way, lesson(s[1], s[2])) end
	-- com o MENU aberto a seta passa para o ladrilho BASE; fechou, ela volta para o botão
	r.menu = { lesson({ Tutorial = 4, Wallet = 100, Vault = 100, Farm = 1 }, HOME)[3] }
	for _ = 1, 2 do
		C.Hud.OnMenu() frames(0.9)
		table.insert(r.menu, arrow())
	end
	-- faltou nota no chão: a máquina também sai do cofre
	r.short = lesson({ Tutorial = 4, Wallet = 80, Vault = 90, Farm = 1 }, HOME)
	-- alguém levou o item antes: a seta vai para o seguinte, e sem nenhum volta ao caixa
	lesson({ Tutorial = 5, Wallet = 48, Vault = 0 }, STREET)
	items.Epico:SetAttribute("Taken", true)
	frames(1.2)
	r.taken = { read()[2] }
	for _, item in items do item:SetAttribute("Taken", true) end
	frames(1.6)
	table.insert(r.taken, read()[2])
	table.insert(r.taken, read()[1])
	for _, item in items do item:SetAttribute("Taken", nil) end
	-- o número do cofre sobe sozinho, sem a pílula trocar
	lesson({ Tutorial = 5, Wallet = 0, Vault = 148 }, HOME)
	C.Lesson.Update(start({ Tutorial = 5, Wallet = 0, Vault = 152.6 }))
	r.grows = read()[1]
	r.done = { pcall(lesson, { Tutorial = 6, Wallet = 198, Vault = 40, Delivered = 2, Weapons = { Soco = 1, Chinelo = 1 } }, STREET) }
	r.done = pill().Visible == false

	-- a seta em cima do botão de comprar, com o Ferro-Velho aberto; e a câmera: vira uma vez por lugar novo, parada e com a tela livre
	_G.Tela.At = "a compra"
	local Junk = require(C.M.JunkShop)
	local busy, faces = false, 0
	local function eyes()
		C.Lesson.Eye = { Busy = function() return busy end, Face = function() faces += 1 return true end, After = function() return items.Raro.Anchor:FindFirstChildWhichIsA("Attachment") or Instance.new("Attachment", items.Raro.Anchor) end,
			Buy = Junk.BuyRect }
	end
	eyes()
	local function shopArrow(wallet, act)
		local s = start({ Tutorial = 5, Wallet = wallet, Vault = 0 })
		local counter = Workspace.Map.JunkShop:FindFirstChild("PromptPoint", true)
		lesson({ Tutorial = 5, Wallet = wallet, Vault = 0 }, CFrame.new(counter.WorldPosition + Vector3.new(0, 2, 3)), 0.2)
		Junk.Open(s)
		if act then act() end
		frames(0.7)
		local layer = playerGui.AvenidaTutorialArrow
		local one, buy = layer.BaseArrow, playerGui:FindFirstChild("Primary", true)
		local at, size = buy.AbsolutePosition - layer.AbsolutePosition, buy.AbsoluteSize
		local x, y = one.Position.X.Offset, one.Position.Y.Offset
		local out = if one.Rotation == 180 then x - at.X - size.X else at.X - x -- quanto o meio dela está fora do botão, do lado para onde ela fica
		return { one.Visible, one.Rotation == 180 or one.Rotation == 0, layer.DisplayOrder > playerGui.AvenidaPanels.DisplayOrder, math.abs(y - at.Y - size.Y / 2) < 2, out > 0 and x > 0 and x < layer.AbsoluteSize.X }
	end
	r.buy = { shopArrow(100) }
	Junk.Close() frames(0.5)
	r.buy[2] = playerGui.AvenidaTutorialArrow.BaseArrow.Visible -- fechou: a seta sai
	r.buy[3] = shopArrow(99)[1] -- falta $1
	Junk.Close() frames(0.5)
	local E = Config.Route.Eye
	local hum = body:FindFirstChildOfClass("Humanoid") or Instance.new("Humanoid", body)
	lesson({ Tutorial = 5, Wallet = 30, Vault = 0 }, STREET, E.Wait + 1)
	r.eye = { faces > 0 }
	local function count(over, at, secs) faces = 0 lesson(over, at, secs) return faces end
	r.eye[2] = count({ Tutorial = 5, Wallet = 100, Vault = 0 }, STREET, E.Wait + 0.9) -- juntou o dinheiro: o lugar mudou
	r.eye[3] = count({ Tutorial = 5, Wallet = 100, Vault = 0 }, STREET, E.Wait + 0.9) -- o mesmo lugar: nada
	busy = true
	r.eye[4] = count({ Tutorial = 6, Wallet = 0, Vault = 0 }, STREET, E.Wait + 0.9) -- comprou, com a loja ainda aberta: espera
	busy = false
	faces = 0
	r.eye[5] = C.Lesson.Toward() ~= nil -- acabou a lição: o alvo da rota assume
	frames(E.Wait + 0.4)
	r.eye[6] = faces
	r.eye[7] = C.Lesson.Toward() == nil -- e depois disso ninguém mais mexe na câmera
	r.eye[8] = count({ Tutorial = 6, Wallet = 500, Vault = 0 }, HOME, E.Wait + 0.4)

	-- 2) as fotos: os quatro momentos no celular, no computador e em pé, e o que não cabe
	_G.Tela.At = "as fotos"
	local hands = Instance.new("Humanoid")
	hands.Parent = body
	r.fit = {}
	for _, s in { { "celular", 812, 375, true, "pt" }, { "pc", 1280, 720, false, "pt" }, { "empe", 390, 844, true, "pt" }, { "celular_en", 812, 375, true, "en" } } do
		world(s[2], s[3], s[4])
		Locale.Set(s[5])
		for _, m in {
			{ "1_cofre", { Tutorial = 5, Wallet = 0, Vault = 148 }, HOME },
			{ "2_vitrine", { Tutorial = 5, Wallet = 30, Vault = 40 }, STREET },
			{ "3_cofre_de_novo", { Tutorial = 5, Wallet = 80, Vault = 1161, Delivered = 2 }, HOME },
			{ "4_chinelo", { Tutorial = 5, Wallet = 220, Vault = 20, Delivered = 2 }, STREET },
		} do
			lesson(m[2], m[3], 1.1)
			for _, name in { "Text", "Progress" } do
				local label = pill():FindFirstChild(name, true)
				if label.Visible then
					-- a letra ocupa a altura do lugar dela, se couber na largura
					local high = pill().Size.Y.Offset - 18
					local room = pill().Size.X.Offset * label.Size.X.Scale + label.Size.X.Offset
					table.insert(r.fit, { s[1], m[1], label.Text, room, measure(label).whole / 100 * high, high * C.Kit.currentScale() })
				end
			end
			local list = {}
			for _, g in playerGui:GetChildren() do if g:IsA("ScreenGui") and g.Enabled then table.insert(list, g) end end
			table.sort(list, function(a, b) return a.DisplayOrder < b.DisplayOrder end)
			local tree = { class = "Folder", name = m[1], children = {} }
			for _, g in list do for _, child in round(dump(g)).children or {} do table.insert(tree.children, child) end end
			out.shots[s[1] .. "_" .. m[1]] = { w = view.X, h = view.Y, lang = s[5], tree = tree }
		end
	end
	Locale.Set("pt")
end)
r.err = if ok then false else tostring(err) .. " (em " .. tostring(_G.Tela.At) .. ")"
playerGui:Destroy() body:Destroy() map:Destroy() plots:Destroy() Client:Destroy()
return answer_(out)
"""

WAY = [
    ["2/3  Leve para casa!", "Spawn", "", "", ""],
    ["3/3  Melhore a sua base", "", "MENU", "", ""],
    ["3/3  Seu cofre tem $62: pegue!", "Door", "", "", "cofre"],
    ["3/3  Seu cofre tem $70: pegue!", "Vault", "", "", "cofre"],
    ["3/3  Roube a vitrine!", "Exit", "", "$30 / $100", "chinelo"],
    ["3/3  Roube a vitrine!", "ItemEpico", "", "$30 / $100", "chinelo"],
    ["3/3  Leve para casa!", "Spawn", "", "$30 / $100", "chinelo"],
    ["3/3  Seu cofre tem $90: pegue!", "Door", "", "", "cofre"],
    ["3/3  Compre o Chinelo", "Exit", "", "$100 / $100", "chinelo"],
    ["3/3  Compre o Chinelo", "Part", "", "$100 / $100", "chinelo"],  # o Ferro-Velho: aqui, a peça que a própria tela cria no lugar dele
]


def build_script():
    screens_check.MODULES = screens_check.with_needs(("JunkShop", "DeliveryCard", "TutorialUI", "WeaponBar", "AttackInput", "PanelKit", "MenuPanel"))
    return screens_check.build_script(BODY)


def check(result):
    lines, bad = [], 0

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    get = result["r"].get
    row(not get("err"), f"tudo roda sem erro {get('err') or ''}")
    way = get("way") or []
    for i, want in enumerate(WAY):
        got = way[i] if i < len(way) else None
        row(got == want, f"{i + 1}. {want[0]}  ->  {want[1] or 'botão MENU'}  {want[3]}" + ("" if got == want else f"   veio {got}"))
    row(get("menu") == ["MENU", "BASE", "MENU"], f"a seta da compra aponta o MENU; com ele aberto, o ladrilho BASE; fechou, o MENU de novo ({get('menu')})")
    row(get("short") == ["3/3  Seu cofre tem $90: pegue!", "Door", "", "", "cofre"], f"faltou dinheiro para a máquina: o cofre completa ({get('short')})")
    row(get("taken") == ["ItemRaro", "Register", "3/3  Roube de novo!"], f"levaram o item: a seta vai para o seguinte, e depois para o caixa ({get('taken')})")
    row(get("grows") == "3/3  Seu cofre tem $152: pegue!", f"o número do cofre sobe na pílula ({get('grows')})")
    row(get("done") is True, "comprou o Chinelo: a pílula sai")
    row(get("buy") == [[True, True, True, True, True], False, False], f"no Ferro-Velho a seta fica do lado do botão de comprar, sem sair da tela, só com o dinheiro na mão; fechou, ela sai ({get('buy')})")
    row(get("eye") == [True, 1, 0, 0, True, 1, True, 0], f"a câmera vira uma vez por lugar novo, espera a janela fechar, e no fim da lição olha para o próximo golpe ({get('eye')})")
    fit = get("fit") or []
    small = [f for f in fit if f[4] > f[3] * 1.12]
    row(len(fit) == 24 and not small, f"os textos cabem na pílula sem encolher mais que um décimo ({small or len(fit)})")
    row(all(f[5] >= 12 for f in fit), "a letra tem pelo menos 12 px na tela")
    return lines, bad


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    lines, over = game_check.sized([("guia", script)])
    print("\n".join(lines))
    if over:
        print("FALHOU o script passa do tamanho que o Open Cloud aceita")
        return 1
    result = game_check.run_one("guia", script, "240s")
    if result is None:
        return 1
    if "--dump" in sys.argv:
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump({"shots": result.get("shots")}, f, ensure_ascii=False)
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
