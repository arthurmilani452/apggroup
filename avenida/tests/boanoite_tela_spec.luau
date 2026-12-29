--[[
	BOA NOITE, LADRÃO na tela (StarterPlayerScripts/Bedtime, BedtimeScene, BedtimeCard e a plaquinha do MenuPanel, de verdade, em tools/preview/telas; a câmera das cenas, o salão
	e o boneco são dublês). O que se cobra: o cartão cabe em toda tela e só diz o que o servidor mandou, a cena sai da frente na hora em que a pessoa corre perigo e devolve tudo, o
	PULAR leva ao cartão, "menos movimento" não tem cena, e o convite é calmo.
]]
return function(t)
	local luau = require("@lune/luau")
	local roblox = require("@lune/roblox")
	local V2, V3, CFrame = roblox.Vector2, roblox.Vector3, roblox.CFrame
	local Telas = luau.load(t.readFile("avenida/tools/preview/telas.luau"), { debugName = "telas" })()
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Book = t.require("ReplicatedStorage/Shared/BedtimeBook")
	local function none() end
	local NOW = 1798592400

	local function info(now: number): any
		return {
			Runs = 7, Money = 48600, From = 4, To = 6, Size = 3, Hours = 8,
			Lines = { { Id = "Mala", Kind = "Epica", At = now + 36000 }, { Id = "Night", Money = 21400 }, { Id = "Code", At = now + 7200 } },
		}
	end
	local function new(x: any?): any
		local o = x or {}
		local w = Telas(t.readFile, { lang = o.lang or "pt", motion = true, pictures = { "toy_boanoite", "toy_niveis", "malote", "mi_dinheiro", "cofre", "celular" } })
		w.now = NOW
		w.view = V2.new(table.unpack(o.size or { 844, 390 }))
		w.services.Workspace.CurrentCamera.ViewportSize = w.view
		w.services.Workspace.CurrentCamera.CFrame, w.services.Workspace.CurrentCamera.FieldOfView = CFrame.new(1, 2, 3), 70
		w.player:SetAttribute("LessMotion", o.motion == false)
		w.services.StarterGui = { SetCoreGuiEnabled = none, SetCore = none }
		w.busy, w.log, w.dim, w.salon, w.free, w.rested, w.home = {}, {}, 0, false, true, true, nil
		local function note(text) table.insert(w.log, text) end
		w.fakes.ScreenTurn = { Busy = function() return w.busy end, Rested = function() return w.rested end, Left = none, Free = function() return w.free end, PanelOpen = function() return false end, Start = none }
		w.fakes.RateCard = { Free = function() return w.free end }
		w.fakes.RouteGuide = { Mark = none, Marked = none }
		w.fakes.Wayfinder = { Home = function() return w.home end, Find = none, On = none, new = function() return { Clear = none, Hide = none, Show = none } end }
		w.fakes.Alarm = { IsActive = function() return w.busy.Alarm == true end }
		w.fakes.Hud = { Screen = function() return { W = w.view.X, H = w.view.Y, Touch = true, Scale = 0.55, Inset = 58, Dock = 90, DockW = 200 } end, On = {} }
		w.fakes.HomeInside = {
			Prepare = none, Keep = function() note("fica") end, Frame = function() return CFrame.new(0, 260, 0) end, Dim = function(k) w.dim = k end,
			Show = function() w.salon = not o.upstairs return w.salon end, Hide = function() if w.salon then note("salao fora") end w.salon = false end,
		}
		local function doll() -- um modelo que só guarda o lugar
			return { Name = "", Parent = nil, ScaleTo = none, PivotTo = none }
		end
		w.fakes.FX = { Folder = function() return w.panels end, Made = doll, Sound = function(name) note("som " .. name) end, Block = function(parent) return w.make("Part", parent) end }
		w.fakes.SceneKit = {
			Low = function() return false end, Color = function() return roblox.Color3.new() end, Rad = function(p) return p end, Bubble = function() note("zzz") end, Notes = function() note("notas") end,
			Statue = function()
				return { Model = w.make("Model"), Root = { Size = V3.new(2, 2, 1) }, At = { Head = CFrame.new(0, 5, 0), HumanoidRootPart = CFrame.new(0, 3, 0) }, Size = { Head = V3.one * 1.2 }, Place = none }
			end,
		}
		w.fakes.Cutscenes = {
			Busy = function() return w.film ~= nil end, Calm = function() return w.film == nil and not w.busy.Chased end,
			Film = function(at, extra)
				if w.film then
					return false
				end
				w.film = { at, extra }
				note(if extra.bare then "descanso" else "cena")
				if extra.setup then
					extra.setup(w.make("ScreenGui", w.gui))
				end
				return true
			end,
		}
		w.body = w.make("Model")
		w.make("Part", w.body).Name = "HumanoidRootPart"
		w.human = w.make("Humanoid", w.body)
		w.human.Health = 100
		w.body:SetAttribute("Plot", 2)
		w.player.Character = w.body
		w.player:SetAttribute("Tutorial", 99)
		w.answer = function(key, what)
			note(key .. " " .. what)
			if what == "Open" then
				return if o.info == nil then info(w.now) else o.info
			end
			return w.invite == true
		end
		function w.cut() -- a cena de agora acabou (ou a pessoa pulou)
			local film = w.film
			w.film = nil
			film[2].done()
		end
		function w.go(seconds: number)
			local till = w.now + seconds
			while w.now < till do
				w.step(1 / 30)
				if w.film and w.film[1]() == nil then
					w.cut()
				end
			end
		end
		function w.card(): any
			return w.gui:FindFirstChild("AvenidaBoaNoite")
		end
		function w.said(text: string): number
			local n = 0
			for _, line in w.log do
				n += if line == text then 1 else 0
			end
			return n
		end
		return w
	end
	local function clean(w: any, where: string)
		t.eq(table.concat(w.warns, " | "), "", where .. ": nenhum erro")
	end

	---------------------------------------------------------------- o cartão, em cada tela e nas duas línguas
	for _, size in { { 844, 390 }, { 390, 844 }, { 667, 375 }, { 1280, 720 }, { 1920, 1080 } } do
		for _, lang in { "pt", "en" } do
			local w = new({ size = size, lang = lang })
			local where = ("%d x %d %s"):format(size[1], size[2], lang)
			local shut = 0
			local card = w.client("BedtimeCard").Open(info(w.now), function() shut += 1 end)
			w.run(2)
			local face = card.Gui.Card
			local k = math.min(1, (size[2] - 20) / ((face.Size.Y.Offset + Book.Card.Out) * w.client("UIKit").currentScale()), (size[1] - 20) / (Book.Card.W * w.client("UIKit").currentScale())) * w.client("UIKit").currentScale()
			local W, H = face.Size.X.Offset * k, face.Size.Y.Offset * k
			local p, a = face.Position, face.AnchorPoint
			local x, y = p.X.Scale * size[1] + p.X.Offset - a.X * W, p.Y.Scale * size[2] + p.Y.Offset - a.Y * H
			t.check(x >= 4 and x + W <= size[1] - 4 and y - Book.Card.Out * k >= 4 and y + H <= size[2] - 4, where .. ": o cartão cabe, com a lua de fora")
			t.check(if size[1] > size[2] then x > size[1] * 0.45 else y > size[2] * 0.4, where .. ": e deixa a cama à vista")
			local plate = face.Today
			t.eq(plate.Runs.Text .. " " .. plate.Money.Text, "7 " .. (if lang == "pt" then "$48.600" else "$48,600"), where .. ": o que ela fez hoje")
			t.eq(plate.LevelSay.Text, if lang == "pt" then "subiu 2 hoje" else "up 2 today", where .. ": o prédio")
			t.eq(face.RowNight.Title.Text, if lang == "pt" then "$21.400 no cofre" else "$21,400 in the vault", where .. ": o cofre da noite")
			t.check(face.RowMala ~= nil and face.RowCode ~= nil and face:FindFirstChild("RowDouble") == nil, where .. ": as três que o servidor mandou, e só elas")
			w.press(face.Go)
			w.press(face.Go)
			w.run(0.2)
			t.eq(shut, 1, where .. ": CONTINUAR JOGANDO fecha uma vez")
			card.Drop()
			t.check(w.card() == nil, where .. ": e a tela some")
			clean(w, where)
		end
	end

	---------------------------------------------------------------- a cena inteira, e o PULAR
	local w = new()
	local street = w.services.Workspace.CurrentCamera.CFrame
	w.client("Bedtime").Open()
	t.eq(w.log[1] .. ", " .. w.log[2], "Bedtime Open, cena", "pergunta ao servidor e passa a cena")
	t.check(w.card() == nil and w.services.ProximityPromptService.Enabled == false, "sem cartão ainda, e sem botão do mundo")
	w.go(6)
	t.check(w.salon and w.dim > 0.6 and w.card() == nil, "no salão, com a noite caindo")
	t.check(w.said("notas") == 1 and w.said("som Hit_Chinelo") == 1 and w.said("zzz") >= 1, "caiu na cama uma vez, e ronca")
	w.go(8)
	t.check(w.card() ~= nil and w.said("descanso") == 1, "o cartão entra, com ele dormindo atrás")
	w.go(40)
	t.check(w.card() ~= nil and w.said("fica") >= 6, "o cartão fica até a pessoa fechar, e o salão emprestado não some")
	t.check(w.said("som Pistons") <= 6, "o ronco não fica enchendo: " .. w.said("som Pistons"))
	w.press(w.card().Card.Go)
	w.go(2)
	t.check(w.card() == nil and w.film == nil and not w.salon and w.dim == 0 and w.services.ProximityPromptService.Enabled == true, "fechou: tudo volta")
	t.eq(tostring(w.services.Workspace.CurrentCamera.CFrame), tostring(street), "a câmera volta para onde olhava")
	t.check(w.panels:FindFirstChild("BedtimeRig") == nil and w.gui:FindFirstChild("BedtimeLids") == nil, "e não fica peça nem pálpebra")
	clean(w, "a cena")
	w.client("Bedtime").Open()
	w.go(0.2)
	w.cut() -- pulou antes de o quarto aparecer
	w.go(0.5)
	t.check(w.card() ~= nil and w.salon, "PULAR cedo: vai para o cartão, com ele já dormindo")
	w.press(w.card().Card.Go)
	w.go(1)
	w.client("Bedtime").Open()
	w.go(4)
	w.cut()
	w.go(0.3)
	t.check(w.card() ~= nil and w.said("notas") == 1, "PULAR no meio: o cartão")
	clean(w, "o PULAR")

	---------------------------------------------------------------- o perigo tira tudo da frente, na cena e no cartão
	for _, when in { 0.2, 5, 16 } do
		for name, bad in {
			Chased = function(x) x.player:SetAttribute("Chased", true) end, Alarm = function(x) x.busy.Alarm = true end, Knocked = function(x) x.body:SetAttribute("Knocked", true) end,
			dano = function(x) x.human.Health = 60 end, reset = function(x) x.player.Character = x.make("Model") end, casa = function(x) x.player:SetAttribute("HomeIn", 5) end,
		} do
			local d = new()
			d.client("Bedtime").Open()
			d.go(when)
			bad(d)
			d.go(0.7)
			t.check(d.film == nil and d.card() == nil and not d.salon and d.dim == 0 and d.services.ProximityPromptService.Enabled == true, name .. " aos " .. when .. " s: some tudo e a pessoa volta a mandar")
			t.check(d.panels:FindFirstChild("BedtimeRig") == nil, name .. " aos " .. when .. " s: sem sobra")
			clean(d, name .. " " .. when)
		end
	end

	---------------------------------------------------------------- menos movimento, outro andar, e quem não pode
	w = new({ motion = false })
	w.client("Bedtime").Open()
	w.go(0.2)
	t.check(w.card() ~= nil and w.said("cena") == 0 and w.said("descanso") == 1, "menos movimento: direto ao cartão")
	w.go(20)
	t.check(w.said("zzz") == 0 and w.said("notas") == 0 and w.said("som Pistons") == 0, "e nada se mexe nem faz barulho atrás")
	w.press(w.card().Card.Go)
	w.go(0.3)
	t.check(w.card() == nil and w.film == nil and not w.salon, "fechou")
	clean(w, "menos movimento")
	w = new({ upstairs = true })
	w.client("Bedtime").Open()
	w.go(2)
	t.check(w.card() ~= nil and w.card():FindFirstChild("Shade") ~= nil and w.film == nil and w.services.ProximityPromptService.Enabled == true, "noutro andar: só o cartão, com o fundo escuro")
	w.busy.Chased = true
	w.go(0.6)
	t.check(w.card() == nil, "e ele também sai da frente")
	clean(w, "outro andar")
	for reason, said in { Carrying = "Entregue o malote antes de dormir!", Chased = "Dormir com a polícia atrás? Fuja primeiro!", Racing = "Termine a corrida antes de dormir!" } do
		w = new()
		w.busy[reason] = true
		w.client("Bedtime").Open()
		w.go(0.2)
		t.check(#w.log == 0 and w.film == nil and #w.toasts == 1 and w.toasts[1].text == said, reason .. ": uma linha diz por quê")
	end
	w = new()
	w.player:SetAttribute("HomeIn", 7)
	w.client("Bedtime").Open()
	t.check(#w.log == 0 and w.toasts[1].text == "Essa casa não é sua! Durma na sua.", "na casa dos outros, não")
	w = new({ info = false })
	w.client("Bedtime").Open()
	t.check(w.film == nil and #w.toasts == 1, "o servidor não respondeu: um aviso, e nada trava")

	---------------------------------------------------------------- o convite: calmo, na chegada, um só
	local function asks(x) return x.said("Bedtime Ask") end
	w = new()
	w.invite, w.home = true, "Yard"
	w.client("Bedtime").Start()
	w.go(30)
	t.eq(asks(w), 0, "quem já estava em casa não é uma chegada")
	w.home = nil
	w.go(10)
	w.home, w.free = "Yard", false
	w.go(10)
	t.eq(asks(w), 0, "com a tela ocupada, espera")
	w.free, w.rested = true, false
	w.go(10)
	t.eq(asks(w), 0, "e respeita o respiro entre os cartõezinhos")
	w.rested = true
	w.go(3)
	local invite = w.gui:FindFirstChild("AvenidaAmanha")
	t.check(asks(w) == 1 and invite ~= nil, "a tela acalmou: o convite")
	t.check(w.film == nil and w.card() == nil, "ele não abre nada sozinho")
	w.go(Book.Invite.Stay + 2)
	t.check(w.gui:FindFirstChild("AvenidaAmanha") == nil, "e sai sozinho")
	w.home = nil
	w.go(70)
	w.home = "In"
	w.go(4)
	w.press(w.find("Go", w.gui:FindFirstChild("AvenidaAmanha")))
	w.go(1)
	t.check(w.gui:FindFirstChild("AvenidaAmanha") == nil and w.film ~= nil, "VER abre o boa noite")
	clean(w, "o convite")
	w = new()
	w.home = nil
	w.client("Bedtime").Start()
	w.go(3)
	w.home = "Yard"
	w.go(60)
	t.check(asks(w) == 1 and w.gui:FindFirstChild("AvenidaAmanha") == nil, "o servidor disse que não: pergunta uma vez por chegada")

	---------------------------------------------------------------- as ligações
	local main = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/ClientMain.client.luau")
	t.check(string.find(main, "Hud.On.Night =", 1, true) ~= nil and string.find(main, 'WaitForChild("Bedtime")', 1, true) ~= nil, "o ClientMain liga o botão e o convite")
	t.check(Config.UI.Menu.Night.W > Config.UI.Menu.Night.Low, "a plaquinha do MENU tem as duas larguras")
end
