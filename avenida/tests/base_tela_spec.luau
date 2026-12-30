--[[
	A janela MINHA BASE na tela (StarterPlayerScripts/BasePanel, de verdade, em tools/preview/telas) e o que ela conta de cada nível (Shared/LevelNews): um botão só
	sobe a base inteira. Abre, acompanha o State, compra, diz o que o próximo nível traz, marca o lugar na escada dos 30, para no último que está aberto, e cabe no
	computador e no celular deitado e em pé, nas três línguas, com os números de quem está no começo e de quem está no fim. O desenho em si é conferido por foto.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

return function(t)
	local Telas = luau.load(t.readFile("avenida/tools/preview/telas.luau"), { debugName = "telas" })()
	local Book, Config = t.require("ReplicatedStorage/Shared/LevelBook"), t.require("ReplicatedStorage/Shared/Config")
	local News, Rules = t.require("ReplicatedStorage/Shared/LevelNews"), t.require("ReplicatedStorage/Shared/LevelRules")
	local LAST = Config.Farm.MaxLevel
	local PC, PHONE, TALL = roblox.Vector2.new(1280, 720), roblox.Vector2.new(812, 375), roblox.Vector2.new(390, 844)

	---------------------------------------------------------------- o que cada nível traz
	local function told(level: number): string
		local ids = {}
		for _, one in News.Of(level) do
			table.insert(ids, one.Id .. (if one.Id == "Belt" then tostring(one.N) else ""))
		end
		return table.concat(ids, " ")
	end
	t.eq(told(2), "Shed Income Life", "o puxadinho da madeira")
	t.eq(told(3), "Storey Income Life")
	t.eq(told(4), "Storey Wall Income Life", "a pedra: andar e muro novos")
	t.eq(told(5), "Back Income Life", "a pedra cresce para trás no segundo passo (o anexo)")
	t.eq(told(6), "Roof Belt2 Income Life", "o último da pedra: o telhado, e a segunda esteira")
	t.eq(told(7), "Storey Wall Income Life")
	t.eq(told(8), "Balcony Belt3 Income Life")
	t.eq(told(9), "Back Income Life")
	t.eq(told(10), "Roof Belt4 Income Life")
	t.eq(told(11), "Storey Wall Income Loot", "(a vida, só onde sobra lugar) do 11 em diante, o roubo também vale mais")
	t.eq(told(13), "Back Belt5 Income Loot")
	t.eq(told(LAST), "Roof Income Loot Life")
	for n = 1, LAST do
		local list = News.Of(n)
		t.check(#list >= 1 and #list <= 4, n .. ": no máximo quatro novidades (" .. told(n) .. ")")
		t.check(list[1].Id ~= "Income" or n == 1, n .. ": todo nível tem uma obra que se vê")
		t.eq(string.find(told(n), "Wall", 1, true) ~= nil, n > 1 and Rules.Gives(n).Fence ~= Rules.Gives(n - 1).Fence, n .. ": o muro é o do minério")
		local ore = News.NextOre(n)
		t.eq(ore and ore.From or 0, if n >= Book.Ores[#Book.Ores].From then 0 else (ore :: any).From, n .. ": o próximo minério")
		t.check(ore == nil or (ore :: any).From > n, n .. ": o próximo minério ainda não chegou")
	end
	t.eq(#News.Has(5), 1, "no começo a base só dá a máquina")
	for n = 2, LAST do -- quem comprou a esteira separada, antes dos níveis (LevelRules.Migrate), já tem a que o nível daria
		for tier = 1, #Config.Treadmill.Tiers do
			for _, one in News.Of(n, tier) do
				t.check(one.Id ~= "Belt" or (one.N :: number) > tier, n .. ": não promete a esteira " .. tostring(one.N) .. " a quem já tem a " .. tier)
			end
		end
		t.eq(#News.Of(n, Rules.Gives(n - 1).Tier), #News.Of(n), n .. ": e a quem não tem, sim")
	end
	t.eq(News.Has(20)[2].N, Rules.Loot(20), "e, num nível alto, o roubo que vale mais")

	---------------------------------------------------------------- a janela
	local function state(level: number, more: any?): any
		local gives = Rules.Gives(level)
		local income = Config.Farm.Income[level]
		local snap: any = {
			PlotIndex = 1, House = gives.House, Fence = gives.Fence, Farm = level, Treadmill = { Tier = gives.Tier, Level = 3, Bar = 0 }, Stamina = 1, Wallet = 0, Parts = 0, Vault = income * 1500,
			VaultCap = income * 3000, Income = income, Security = 64, Delivered = 0, MintLook = 0,
		}
		for key, value in more or {} do
			snap[key] = value
		end
		return snap
	end
	local function new(spec: any?): any
		local s = spec or {}
		local w = Telas(t.readFile, { lang = s.lang or "pt", pictures = if s.sheet then { "toy_niveis" } else nil })
		w.view = s.view or PC
		if s.open then
			w.shared("LevelBook").Open = s.open
		end
		w.player:SetAttribute("HomeIn", 1)
		w.P = w.client("BasePanel")
		return w
	end
	local function clean(w: any, label: string)
		t.eq(#w.warns, 0, label .. ": " .. tostring(w.warns[1]))
	end
	local function seen(thing: any): boolean
		while thing and thing.Name ~= "BasePanel" do
			if thing.Visible == false then
				return false
			end
			thing = thing.Parent
		end
		return thing ~= nil
	end
	local function chips(w: any): { any }
		local out = {}
		for i = 1, 4 do
			local one = w.find("News" .. i)
			if one.Visible then
				table.insert(out, one)
			end
		end
		return out
	end
	local function news(w: any): string
		local words = {}
		for _, one in chips(w) do
			table.insert(words, one.Text.Text)
		end
		return table.concat(words, " | ")
	end

	local w = new()
	w.player:SetAttribute("HomeIn", nil)
	w.P.Open(state(6))
	t.check(w.find("BasePanel") == nil and #w.toasts == 1, "longe de casa ela não abre: avisa")
	w = new()
	w.P.Open(state(6, { Wallet = 125000 }))
	w.run(1)
	clean(w, "abrir")
	local hero = w.find("Hero")
	t.eq(w.find("Level", w.find("Now")).Text .. " " .. w.find("Ore", w.find("Now")).Text, "NÍVEL 6 PEDRA", "a base de hoje")
	t.eq(w.find("Level", w.find("Next")).Text, "NÍVEL 7 · FERRO", "e a que vem")
	t.eq(news(w), "ANDAR NOVO | MURO NOVO | +$100/s | +10 DE VIDA", "o que ela traz")
	t.eq(w.find("Price").Text, "$250K")
	t.eq(w.find("Upgrade"):GetAttribute("State"), "gray", "falta dinheiro")
	t.check(w.find("Saved").Visible or w.find("Saved") ~= nil, "a barra do que já tem")
	t.check(math.abs(w.find("Fill", w.find("Saved")).Size.X.Scale - 0.5) < 1e-6, "metade do preço na carteira: o botão está pela metade")
	t.check(not seen(w.find("Top")), "e ainda há o que subir")
	t.eq(w.find("Value", w.find("Income")).Text .. " " .. w.find("Value", w.find("Security")).Text .. " " .. w.find("Value", w.find("Vault")).Text, "+$55/s 64 $82.500 / $165K", "o muro: a renda, a segurança e o cofre")

	w.P.Open(state(5, { Treadmill = { Tier = 2, Level = 9, Bar = 0 } }))
	w.run(1)
	t.eq(news(w), "PRÊMIO NO TOPO | +$55/s | +10 DE VIDA", "o jogador antigo, no nível 5 com a esteira do 6 já comprada")
	w.P.Open(state(6, { Wallet = 125000 }))
	w.run(1)

	-- a escada: a casinha no degrau 6, o 7 contornado, o nome do ferro em cima dele e um cadeado em cada minério que ainda não abriu
	t.eq(w.find("Goal").Text, "FERRO")
	local WHITE = roblox.Color3.new(1, 1, 1)
	for n = 1, LAST do
		local edge = w.find("Step" .. n):FindFirstChildOfClass("UIStroke")
		t.eq(edge.Color == WHITE, n == 7, n .. ": só o próximo é contornado de branco")
	end
	local step = w.find("Step6")
	t.check(math.abs(w.find("Here").Position.X.Offset - (step.Position.X.Offset + step.Size.X.Offset / 2)) < 3, "a casinha está em cima do degrau dela")
	for i, ore in Book.Ores do
		t.eq(w.find("Lock" .. i).Visible, (if i == #Book.Ores then LAST else Book.Ores[i + 1].From - 1) > Book.Open, ore.Id .. ": o cadeado do que não abriu")
	end

	-- sem dinheiro, o servidor nem é chamado; com ele, um pedido só, do nível inteiro
	w.press(w.find("Upgrade"))
	w.run(0.2)
	t.check(#w.calls == 0 and w.toasts[1].kind == "bad", "falta dinheiro: avisa e não pede nada")
	w.P.Update(state(6, { Wallet = 300000 }))
	t.eq(w.find("Upgrade"):GetAttribute("State"), "green", "chegou o dinheiro: verde")
	t.check(not w.find("Fill", w.find("Saved")).Visible or not w.find("Saved").Visible, "e o botão já não é uma barra")
	w.run(1)
	w.press(w.find("Upgrade"))
	w.run(0.5)
	t.eq(#w.calls, 1)
	t.eq(w.calls[1][1] .. " " .. w.calls[1][2] .. " " .. tostring(w.calls[1][3]), "Buy Level nil", "comprou o nível, e só ele")
	w.P.Update(state(7, { Wallet = 50000 }))
	t.eq(w.find("Level", w.find("Now")).Text .. " " .. w.find("Level", w.find("Next")).Text, "NÍVEL 7 NÍVEL 8 · FERRO", "o State novo: a janela sobe junto")
	t.eq(news(w), "SACADA | ESTEIRA NOVA | +$190/s | +10 DE VIDA")
	t.eq(w.find("Goal").Text, "AÇO")

	-- o bônus dele entra na conta da máquina, como na placa dela
	w.P.Update(state(6, { Bonus = { Farm = 2 } }))
	t.check(string.find(news(w), "+$200/s", 1, true) ~= nil, "com o dobro: " .. news(w))

	-- o fôlego compra o dele; os três álbuns abrem os deles
	w.P.Update(state(6, { Wallet = 1e9 }))
	w.run(1)
	w.press(w.find("Stamina"))
	w.run(0.5)
	t.eq(w.calls[2][2], "Stamina")
	for name, opens in { Look = "MintPanel", Guards = "GuardPanel" } do
		w = new()
		w.P.Open(state(6))
		w.press(w.find(name))
		w.run(0.4)
		t.check(w.find(opens) ~= nil and w.find("BasePanel") == nil, name .. " abre o " .. opens)
		clean(w, name)
	end

	---------------------------------------------------------------- o último nível que está aberto (se um dia houver mais do que se vende), e o último de todos
	w = new({ open = 10 })
	w.P.Open(state(10, { Wallet = 1e12 }))
	w.run(1)
	clean(w, "o último aberto")
	t.check(not seen(w.find("Upgrade")) and seen(w.find("Top")) and seen(w.find("Soon")), "não há o que comprar: ela diz que vem mais")
	t.check(not seen(w.find("Next")) and not seen(w.find("Arrow")) and seen(w.find("Now")), "e fica só a base dele")
	t.eq(news(w), "+$650/s", "com o que ela rende")
	w = new({ open = LAST })
	w.P.Open(state(LAST, { Wallet = 1e21 }))
	w.run(1)
	clean(w, "o último de todos")
	t.check(seen(w.find("Top")) and not seen(w.find("Soon")), "no 30 não há mais nada por vir")
	t.eq(news(w), "+$88Qa/s | ROUBO x70.4T")
	t.check(not w.find("Goal").Visible, "nem próximo minério")

	---------------------------------------------------------------- a folha com os 30 retratos
	w = new({ sheet = true, open = LAST })
	w.P.Open(state(14))
	w.run(1)
	local L = w.shared("Config").UI.Panel.Base.Levels
	t.eq(w.P.Offset(1), roblox.Vector2.new(0, 0))
	t.eq(w.P.Offset(L.Cols + 2), roblox.Vector2.new(L.Cell, L.Cell), "da esquerda para a direita, de cima para baixo")
	t.eq(w.find("Picture", w.find("Next")).ImageRectOffset, w.P.Offset(15), "o retrato do próximo")
	t.eq(w.find("Picture", w.find("Now")).ImageRectOffset, w.P.Offset(14), "e o de hoje")
	t.check(L.Cell * L.Cols <= 1024 and L.Cell * math.ceil(LAST / L.Cols) <= 1024, "a folha cabe numa imagem do Roblox")

	---------------------------------------------------------------- cabe em toda tela: nada passa da beira, nada encosta, e a letra se lê
	type Box = { X: number, Y: number, W: number, H: number }
	local function box(thing: any, root: any): Box
		if thing == root then
			return { X = 0, Y = 0, W = thing.Size.X.Offset, H = thing.Size.Y.Offset }
		end
		local up = box(thing.Parent, root)
		local pad = thing.Parent:FindFirstChildOfClass("UIPadding")
		if pad and thing.Parent:IsA("ScrollingFrame") then
			local l, top = pad.PaddingLeft.Offset, pad.PaddingTop.Offset
			up = { X = up.X + l, Y = up.Y + top, W = up.W - l - pad.PaddingRight.Offset, H = up.H - top - pad.PaddingBottom.Offset }
		end
		local size, at, anchor = thing.Size, thing.Position, thing.AnchorPoint
		local width, height = up.W * size.X.Scale + size.X.Offset, up.H * size.Y.Scale + size.Y.Offset
		return { X = up.X + up.W * at.X.Scale + at.X.Offset - anchor.X * width, Y = up.Y + up.H * at.Y.Scale + at.Y.Offset - anchor.Y * height, W = width, H = height }
	end
	local function inside(a: Box, b: Box, slack: number): boolean
		return a.X >= b.X - slack and a.Y >= b.Y - slack and a.X + a.W <= b.X + b.W + slack and a.Y + a.H <= b.Y + b.H + slack
	end
	local function apart(a: Box, b: Box): boolean
		return a.X + a.W <= b.X + 0.5 or b.X + b.W <= a.X + 0.5 or a.Y + a.H <= b.Y + 0.5 or b.Y + b.H <= a.Y + 0.5
	end
	for name, view in { pc = PC, celular = PHONE, pe = TALL } do
		for _, lang in { "pt", "en", "es" } do
			local v = new({ view = view, lang = lang, open = LAST })
			for _, level in if name == "celular" then { 1, 3, 6, 9, 10, 12, 17, 18, 20, 22, 26, 29, LAST } else { 1, 12, 21, LAST } do
				local label = name .. " " .. lang .. " " .. level
				if v.find("BasePanel") then
					v.P.Update(state(level, { Wallet = 1e21 }))
				else
					v.P.Open(state(level, { Wallet = 1e21 }))
				end
				v.run(0.6)
				clean(v, label)
				local root = v.find("BasePanel")
				local scale = v.client("UIKit").currentScale()
				local rows = v.find("Rows")
				local groups = { { "Hero", "Stairs", "Stamina", "Shelf", "Look", "Guards", "Stats" }, { "Now", "Next", "Arrow", "News1", "News2", "News3", "News4", "Upgrade", "Top" }, { "Here", "Goal" } }
				for i, names in groups do
					local host = if i == 1 then root else v.find(if i == 2 then "Hero" else "Stairs")
					local boxes = {}
					for _, one in names do
						local thing = v.find(one, if i == 1 and one ~= "Stats" then rows else host)
						if seen(thing) then
							local b = box(thing, root)
							t.check(inside(b, box(host, root), 0.6), label .. ": " .. one .. " passa de " .. host.Name)
							for other, c in boxes do
								if not (one == "Arrow" or other == "Arrow") then -- (a seta fica no vão entre os dois desenhos, por cima da beira deles)
									t.check(apart(b, c), label .. ": " .. one .. " encosta em " .. other)
								end
							end
							boxes[one] = b
						end
					end
				end
				t.check(inside(box(v.find("Hero"), root), box(rows, root), 0.6) and box(v.find("Guards"), root).Y + box(v.find("Guards"), root).H <= box(rows, root).Y + box(rows, root).H, label .. ": o miolo não precisa rolar")
				for _, one in chips(v) do -- a novidade cabe ao lado do desenho dela, numa linha ou em duas (0,86: o que a letra da Cartoon deixa livre em cima)
					local b, long = box(one.Text, root), v.services.TextService:GetTextSize(one.Text.Text, one.Text.TextSize).X
					t.check(long <= b.W or (long <= b.W * 1.8 and one.Text.TextSize * 2 <= b.H * 0.86), label .. ": não cabe: " .. one.Text.Text .. " em " .. one.Text.TextSize)
				end
				for _, one in { "Upgrade", "Stamina", "Shelf", "Look", "Guards" } do -- 44 px no dedo, sem contar a área invisível
					local b = box(v.find(one), root)
					t.check(math.min(b.W, b.H) * scale >= 44, label .. ": " .. one .. " tem " .. math.floor(math.min(b.W, b.H) * scale) .. " px")
				end
				for _, one in root:GetDescendants() do
					if one:IsA("TextLabel") and one.Text ~= "" and seen(one) then
						local b = box(one, root)
						local size = if one.TextScaled then b.H else one.TextSize
						t.check(size * scale >= 12, label .. ": " .. one:GetFullName() .. " tem letra de " .. size * scale .. " px")
						t.check(string.find(one.Text, "e+", 1, true) == nil and string.find(one.Text, "$-", 1, true) == nil and string.find(one.Text, "{", 1, true) == nil and not string.match(one.Text, "%u_"), label .. ": texto estragado: " .. one.Text)
						t.check(utf8.len(one.Text) :: number <= 26, label .. ": texto comprido: " .. one.Text)
					end
				end
			end
			-- quem lê em espanhol vê o jogo em inglês, como nas outras telas
			t.eq(v.find("Level", v.find("Now")).Text, if lang == "pt" then "NÍVEL 30" else "LEVEL 30", lang)
		end
	end

	-- virar o celular com a janela aberta: tudo muda de lugar e continua dentro
	w = new({ view = PHONE })
	w.P.Open(state(6))
	w.run(0.6)
	w.view = TALL
	w.services.Workspace.CurrentCamera.ViewportSize = TALL
	w.run(0.2)
	local root = w.find("BasePanel")
	t.check(box(w.find("Shelf"), root).Y == box(w.find("Guards"), root).Y and box(w.find("Stairs"), root).Y > box(w.find("Hero"), root).Y, "em pé, os botões do lado viram uma fileira")
	t.check(inside(box(w.find("Upgrade"), root), box(w.find("Hero"), root), 0.6), "e o preço fica dentro do cartão")
	clean(w, "virou")
end
