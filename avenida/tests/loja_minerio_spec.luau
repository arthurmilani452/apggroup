--[[
	A loja das armas e o cinto com os oito minérios (JunkShop e WeaponBar de verdade, em tools/preview/telas): a escada mostra o próximo grande, o preço no
	botão e o cadeado no que o jogo ainda não abriu; subir de degrau dá a festa e o ímã traz o seguinte; o cinto cabe em toda tela com as dez armas, e a
	fivela de cada uma é da cor do minério dela.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

return function(t)
	local Telas = luau.load(t.readFile("avenida/tools/preview/telas.luau"), { debugName = "telas" })()
	local V2 = roblox.Vector2
	local TEN = { "Soco", "Chinelo", "TacoMadeira", "PeDeCabra", "Estilingue", "TacoAluminio", "Pistola", "LancaRede", "EscopetaEspuma", "BazucaGrana" }
	local SCREENS = { { 1280, 720 }, { 812, 375 }, { 667, 375 }, { 375, 812 } }

	local function all(star: number, but: string?, other: number?): { [string]: number }
		local out = {}
		for _, id in TEN do
			out[id] = if id == but then other :: number else star
		end
		return out
	end
	local function snap(over: any): any
		local s: any = { Wallet = 0, Parts = 0, Delivered = 60, Farm = 9, House = 3, Weapons = { Soco = 1 }, Blueprints = {}, Pistons = {}, Decoders = {}, Arms = {}, Escape = {} }
		for key, value in over do
			s[key] = value
		end
		return s
	end
	local function new(size: { number }, open: number, lang: string?): any
		local w = Telas(t.readFile, { lang = lang or "pt" })
		w.view = V2.new(size[1], size[2])
		w.services.Workspace.CurrentCamera.ViewportSize = w.view
		w.services.UserInputService.GetFocusedTextBox = function() return nil end
		w.services.UserInputService.TouchEnabled, w.services.UserInputService.KeyboardEnabled = size[1] < 1000, size[1] >= 1000
		w.shared("LevelBook").Open = open
		-- o modelo da arma é do WeaponBuilder (arma_minerio_spec) e a foto, do ArmPhoto (a conferência no Roblox): aqui só interessa qual foi pedida
		w.built = {}
		w.fakes.WeaponBuilder = {
			Name = function(id, star) return "Arma" .. id .. star end,
			Weapon = function(id, look, star)
				table.insert(w.built, { Id = id, Look = look, Star = star })
				local model = w.make("Model")
				model.WorldPivot = roblox.CFrame.new()
				model.GetBoundingBox = function() return roblox.CFrame.new(), roblox.Vector3.one end
				model.GetPivot = function() return roblox.CFrame.new() end
				model.PivotTo = function() end
				return model
			end,
		}
		return w
	end
	local function clean(w: any, where: string)
		local bad = {}
		for _, one in w.warns do
			if not string.find(one, "PromptPoint", 1, true) then -- (não há mapa aqui)
				table.insert(bad, one)
			end
		end
		t.eq(table.concat(bad, " | "), "", where .. ": nenhum erro")
	end
	local function shop(size: { number }, open: number, state: any, lang: string?): any
		local w = new(size, open, lang)
		w.client("PanelKit").Stage = function(area)
			local one = w.make("Frame", area)
			one.Name = "Weapon"
			return one
		end
		w.Shop = w.client("JunkShop")
		w.Shop.Watch = function(what) return what == "Open" end -- sem a porta de aço
		w.Shop.Open(state)
		w.run(0.4)
		function w.pick(id: string)
			w.press(w.find(id, w.panels))
			w.run(0.2)
		end
		function w.gem(i: number): any
			return w.find("Gem" .. i, w.panels)
		end
		function w.text(name: string): string
			local one = w.find(name, w.find("Card", w.panels))
			return if one:IsA("TextLabel") then one.Text else (one:FindFirstChildWhichIsA("TextLabel", true) :: any).Text
		end
		return w
	end

	for _, size in SCREENS do
		for _, open in { 10, 30 } do
			local where = size[1] .. " x " .. size[2] .. " até o nível " .. open
			local w = shop(size, open, snap({ Weapons = all(3), Wallet = 9e17, Parts = 5000 }))
			for _, id in TEN do
				w.pick(id)
				local big = 0
				for i = 1, 8 do
					local gem = w.gem(i)
					local lock = gem:FindFirstChild("Lock", true)
					big += if i == 4 then 0 elseif gem.Stone.Size.X.Offset >= w.gem(4).Stone.Size.X.Offset then 1 else 0
					t.check(not lock.Visible or open == 10, where .. ", " .. id .. ": sem cadeado no que está à venda")
				end
				t.eq(big, 0, where .. ", " .. id .. ": o próximo é o maior da escada")
				t.eq(w.gem(4):FindFirstChild("Lock", true).Visible, open == 10, where .. ", " .. id .. ": o próximo no cadeado só quando ainda não abriu")
				local button = w.text("Primary")
				if open == 10 then
					t.eq(button, "AÇO: EM BREVE", where .. ", " .. id .. ": o botão diz o minério que falta")
				else
					t.check(string.sub(button, 1, 1) == "$" and #button <= 10, where .. ", " .. id .. ": o botão é o preço (" .. button .. ")")
					t.eq(w.text("Left"), "SUBIR PARA AÇO", where .. ", " .. id .. ": e a linha de cima, o que ele compra")
				end
				local last = w.built[#w.built]
				t.check(last.Id == id and last.Star == (if open == 10 then 3 else 4), where .. ", " .. id .. ": o ímã traz a do próximo minério, ou a dele quando ainda não abriu")
			end
			-- as dez na parede, cada uma dentro dela e sem uma em cima da outra
			local wall = w.find("Soco", w.panels).Parent
			local boxes = {}
			for _, id in TEN do
				local cell = wall:FindFirstChild(id)
				table.insert(boxes, { cell.Position.X.Offset, cell.Position.Y.Offset, cell.Size.X.Offset, cell.Size.Y.Offset })
			end
			for i, a in boxes do
				t.check(a[3] >= 90 and a[4] >= 90, where .. ": o cartão " .. i .. " tem tamanho para o dedo")
				for j = i + 1, #boxes do
					local b = boxes[j]
					t.check(a[1] + a[3] <= b[1] + 0.5 or b[1] + b[3] <= a[1] + 0.5 or a[2] + a[4] <= b[2] + 0.5 or b[2] + b[4] <= a[2] + 0.5, where .. ": os cartões " .. i .. " e " .. j .. " não se cobrem")
				end
			end
			clean(w, where)
		end
	end

	-- o que o degrau dá: até o Ferro, o dano; do Aço em diante, também a espera, numa segunda barra. Tudo cabe em cima da linha do que falta, e a barra continua uma barra
	for _, size in SCREENS do
		for _, lang in { "pt", "en" } do
			for star = 1, 8 do
				local where = ("%d x %d, %s, no degrau %d"):format(size[1], size[2], lang, star)
				local w = shop(size, 30, snap({ Weapons = all(star), Wallet = 9e17, Parts = 5000 }), lang)
				for _, id in TEN do
					w.pick(id)
					local card = w.find("Card", w.panels)
					local ladder, one, two, three, left = card.Ladder, card.Row1, card.Row2, card.Row3, card.Left
					local quick = star >= 3 and star < 8
					t.check(ladder.Visible and one.Visible and not two.Visible and three.Visible == quick, where .. ", " .. id .. ": as barras certas")
					local last = if quick then three else one
					t.check(ladder.Position.Y.Offset + ladder.Size.Y.Offset <= one.Position.Y.Offset + 0.5 and last.Position.Y.Offset + last.Size.Y.Offset <= left.Position.Y.Offset, where .. ", " .. id .. ": uma embaixo da outra")
					if quick then
						t.check(three.Position.Y.Offset >= one.Position.Y.Offset + one.Size.Y.Offset, where .. ", " .. id .. ": a espera embaixo do dano")
						local wait = string.gsub(string.gsub(three.Value.Text, ",", "."), "s$", "")
						t.check(math.abs(tonumber(wait) :: number - w.shared("Formulas").WeaponWait(id, star + 1)) <= 0.0051, where .. ", " .. id .. ": a espera do próximo degrau (" .. three.Value.Text .. ")")
					end
					for _, row in if quick then { one, three } else { one } do
						t.check(row.Track.Size.X.Offset >= 40, where .. ", " .. id .. ": a barra tem tamanho (" .. row.Track.Size.X.Offset .. ")")
					end
				end
				clean(w, where)
			end
		end
	end

	-- subir: a festa diz o minério novo e, quando ela acaba, o ímã traz o seguinte
	local state = snap({ Weapons = { Soco = 1, TacoMadeira = 2 }, Wallet = 9000, Parts = 40 })
	local w = shop({ 812, 375 }, 10, state)
	w.pick("TacoMadeira")
	t.check(w.built[#w.built].Star == 3 and w.find("Ore", w.find("TacoMadeira", w.panels)).Visible, "o de Ferro no ímã, e o disco de Pedra atrás da foto")
	w.answer = function(key, kind, id)
		if key == "Buy" then
			t.eq(kind .. " " .. id, "Star TacoMadeira", "pede ao servidor o degrau, e só o nome da arma")
			state = snap({ Weapons = { Soco = 1, TacoMadeira = 3 }, Wallet = 9000, Parts = 28 }) -- (a carteira parada: o contador dela é outro teste)
			w.Shop.Update(state)
			return true
		end
		return false
	end
	w.run(3)
	w.press(w.find("Primary", w.panels))
	w.run(0.2)
	t.check(w.find("Stamp", w.panels).Visible and w.text("Stamp") == "FERRO!", "a festa curta: " .. w.text("Stamp") .. " " .. (if #w.toasts > 0 then w.toasts[#w.toasts].text else ""))
	w.run(3)
	t.eq(w.find("Stamp", w.panels).Visible, false, "e ela acaba")
	t.eq(w.text("Primary"), "AÇO: EM BREVE", "o próximo entra no lugar")
	-- espiar um minério de lá da frente, e voltar sozinho
	w.pick("TacoMadeira")
	w.press(w.gem(8))
	t.check(w.built[#w.built].Star == 8 and w.text("Title") == "Diamante" or w.text("Title") == "DIAMANTE", "tocar na pedra mostra a arma daquele minério: " .. w.text("Title"))
	w.run(3)
	t.check(w.built[#w.built].Star == 3 and w.text("Title") == "TACO DE MADEIRA", "e a dele volta")
	clean(w, "subir de degrau")

	local en = shop({ 812, 375 }, 30, snap({ Weapons = all(4), Wallet = 9e17, Parts = 5000 }), "en")
	en.pick("Pistola")
	t.eq(en.text("Left"), "UPGRADE TO GOLD", "em inglês também")

	---------------------------------------------------------------- o cinto
	local function belt(size: { number }, owned: { [string]: number }, hand: string): any
		local v = new(size, 30)
		local none = function() end
		v.services.StarterGui = { SetCoreGuiEnabled = none, SetCore = none }
		v.fakes.Cutscenes, v.fakes.RouteGuide = { Busy = function() return false end }, { Mark = none, Marked = none }
		v.fakes.ScreenTurn = { Busy = function() return false end, Start = none, PanelOpen = function() return false end }
		v.fakes.PhonePanel = { Show = none }
		v.photos = {}
		v.fakes.ArmPhoto = { Set = function(_, id, star) v.photos[id] = star end }
		local body, bag = v.make("Model"), v.make("Folder")
		v.make("Part", body).Name = "HumanoidRootPart"
		local human = v.make("Humanoid", body)
		body:SetAttribute("Fist", owned.Soco)
		for id, star in owned do
			if id ~= "Soco" then
				local tool = v.make("Tool", if id == hand then body else bag)
				tool.Name = id
				tool:SetAttribute("WeaponId", id)
				tool:SetAttribute("Star", star)
			end
		end
		human.UnequipTools = function()
			for _, tool in body:GetChildren() do
				if tool:IsA("Tool") then
					tool.Parent = bag
					body.ChildRemoved:Fire(tool)
				end
			end
		end
		human.EquipTool = function(_, tool)
			human.UnequipTools()
			tool.Parent = body
			body.ChildAdded:Fire(tool)
		end
		local me = v.services.Players.LocalPlayer
		me.Character = body
		me.FindFirstChildOfClass = function(_, class) return if class == "Backpack" then bag else nil end
		me.WaitForChild = function() return bag end
		local gui = v.make("ScreenGui", v.panels.Parent)
		gui.Name, gui.AbsoluteSize = "AvenidaHud", v.view
		v.client("Hud").Mount(gui)
		v.Bar = v.client("WeaponBar")
		v.Bar.OnChange(function(id, _, star) v.hand, v.star = id, star end)
		v.Bar.Start(gui)
		v.run(0.3)
		v.host = v.find("WeaponBar", gui)
		function v.shown(): { string }
			local list = {}
			for _, id in TEN do
				if v.host:FindFirstChild(id) then
					table.insert(list, id)
				end
			end
			return list
		end
		return v
	end
	local mixed = {}
	for i, id in TEN do
		mixed[id] = (i - 1) % 8 + 1
	end
	for _, size in SCREENS do
		local where = "o cinto em " .. size[1] .. " x " .. size[2]
		local v = belt(size, mixed, "BazucaGrana")
		local View = v.shared("ShopView")
		t.check(table.find(v.shown(), "BazucaGrana") ~= nil, where .. ": a da mão está nele, mesmo sendo a última")
		local met = {}
		for _ = 1, 3 do
			for _, id in v.shown() do
				met[id] = true
				t.eq("#" .. v.host[id].Loop.Gem.BackgroundColor3:ToHex():upper(), View.Tone(mixed[id])[1], where .. ": a fivela de " .. id .. " é do minério dela")
				t.eq(v.photos[id], mixed[id], where .. ": e a foto também")
			end
			local more = v.host:FindFirstChild("More")
			if more then
				v.press(more)
				v.run(0.2)
			end
		end
		for _, id in TEN do
			t.check(met[id], where .. ": dá para chegar em " .. id)
		end
		t.check(v.hand == "BazucaGrana" and v.star == mixed.BazucaGrana, where .. ": virar a página não troca a arma da mão")
		clean(v, where)
	end
	-- a tecla e o Soco que sobe de degrau
	local v = belt({ 1280, 720 }, mixed, "Chinelo")
	t.eq(#v.shown(), 10, "no computador cabem as dez")
	for _, row in { { "Eight", "LancaRede" }, { "Nine", "EscopetaEspuma" }, { "Zero", "BazucaGrana" }, { "Two", "Chinelo" }, { "One", "Soco" }, { "ButtonL1", "BazucaGrana" }, { "ButtonR1", "Soco" } } do
		v.services.UserInputService.InputBegan:Fire({ KeyCode = roblox.Enum.KeyCode[row[1]] }, false)
		v.run(0.2)
		t.eq(v.hand, row[2], "a tecla " .. row[1])
	end
	v.services.Players.LocalPlayer.Character:SetAttribute("Fist", 5)
	v.run(0.2)
	t.eq(v.star, 5, "o Soco subiu: a barra fica sabendo na hora")
	clean(v, "as teclas")

	---------------------------------------------------------------- o modelo do degrau que chega depois: a mesma arma no cinto e no botão de atacar, e o servidor dizendo "depressa demais"
	local p = new({ 844, 390 }, 10)
	local real, list = p.services.ReplicatedStorage, p.make("Folder")
	local function find(_, key) return if key == "Models3D" then list else real:FindFirstChild(key) end
	p.services.ReplicatedStorage = setmetatable({ FindFirstChild = find, WaitForChild = function(_, key) return if key == "Models3D" then list else real:WaitForChild(key) end }, { __index = find })
	local asks = 0
	p.answer = function(_, id, star)
		asks += 1
		if asks == 1 then
			return nil
		end
		p.make("Model", list).Name = "Arma" .. id .. star
		return true
	end
	local Photo = p.client("ArmPhoto")
	local icons, first = { p.make("ImageLabel"), p.make("ImageLabel") }, {}
	for i, icon in icons do
		Photo.Set(icon, "LancaRede", 3, nil)
		first[i] = icon:FindFirstChild("Photo")
	end
	p.run(4)
	for i, icon in icons do
		local now = icon:FindFirstChild("Photo")
		t.check(now ~= nil and now ~= first[i], "o modelo de verdade entra na foto " .. i)
	end
	t.eq(asks, 2, "um pedido só para as duas fotos, repetido porque o primeiro foi depressa demais")
	clean(p, "a foto da arma")
end
