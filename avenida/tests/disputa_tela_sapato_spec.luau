--[[
	O TÊNIS DE OURO na tela (StarterPlayerScripts/ShoeFX de verdade, com o MalaModel, o DisputeLook e o ShoeActs: tools/preview/teladisputa): já está em cima da
	esteira quando a pessoa entra, paira quieto e de vez em quando bate as asas, voa para a esteira de quem passou, levanta o nome dela, deixa pegadas douradas só
	atrás de quem está com ele, e some sem deixar nada. Nenhuma linha da tela falha.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

return function(t)
	local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
	t.env.CFrame, t.env.Vector3 = CFrame, Vector3
	local function load(name: string): any
		return t.require("ReplicatedStorage/Shared/" .. name)
	end
	local Config, Look = load("Config"), load("DisputeLook")
	local L = Config.ShoeLook
	local make = luau.load(t.readFile("avenida/tools/preview/teladisputa.luau"), { debugName = "teladisputa" })()
	local function new(spec: any?): any
		local w = make(t.readFile, load, "ShoeFX", spec)
		for n = 1, 7 do
			w.tread(n, "EsteiraNova" .. n)
		end
		return w
	end
	local function near(a: number, b: number, far: number, label: string)
		t.check(math.abs(a - b) <= far, `{label}: esperado {b}, veio {a}`)
	end
	local function clean(w: any, label: string)
		t.eq(#w.warns, 0, label .. ": " .. tostring(w.warns[1]))
	end
	local function base(name: string, model: any): (any, number)
		local part, first = model:GetChildren()[1], Look.Get(name)[1]
		local scale = part.Size.Y / first.Size[2]
		local rest = CFrame.new(first.At[1] * scale, first.At[2] * scale, first.At[3] * scale) * CFrame.Angles(math.rad(first.Turn[1]), math.rad(first.Turn[2]), math.rad(first.Turn[3]))
		return part.CFrame * rest:Inverse(), scale
	end
	local function pose(w: any): (any, any)
		local model = w.find("TenisAsa")[1]
		if not model then
			return nil, nil
		end
		return base("TenisAsa", model)
	end
	local function prints(w: any): { any } -- as pegadas que aparecem agora
		local out = {}
		for _, model in w.find("PegadaOuro") do
			if model:GetChildren()[1].Transparency < 1 then
				table.insert(out, (base("PegadaOuro", model)))
			end
		end
		return out
	end
	local function start(shoe: number, user: number?, spec: any?): any
		local w = new(spec)
		w.set({ Shoe = shoe, ShoeUser = user or 0, ShoeFrom = 0, ShoeAt = w.UTC })
		w.start()
		w.run(1)
		return w
	end

	------------------------------------------------ quem entra o acha em cima da esteira certa, na altura daquele modelo
	for n = 1, 7 do
		local w = start(n)
		local at, scale = pose(w)
		t.check(at ~= nil, "terreno " .. n .. ": está lá")
		local frame = w.tread(n, "EsteiraNova" .. n):GetAttribute("Frame")
		local rel = frame:PointToObjectSpace(at.Position)
		local want = L.Perch.EsteiraNova[n]
		near(rel.X, want[1], 0.01, "terreno " .. n .. ": em cima da cabeça dela")
		near(rel.Z, 0, 0.01, "terreno " .. n .. ": no meio")
		near(rel.Y, want[2], L.Bob[1] + 0.01, "terreno " .. n .. ": logo acima")
		near(scale, L.Size, 0.01, "terreno " .. n .. ": do tamanho certo")
		t.check(at.UpVector.Y > 0.9999, "terreno " .. n .. ": de pé")
		t.check(math.abs(at.LookVector:Dot(frame.RightVector)) < 0.45, "terreno " .. n .. ": de lado para a praça")
		t.eq(#w.sounds + #w.puffs, 0, "terreno " .. n .. ": quieto, ele já estava ali")
		clean(w, "terreno " .. n)
	end

	------------------------------------------------ parado: sem tranco, com um brilho de vez em quando; e muda de altura com a esteira nova
	local w = start(3)
	local dust = w.find("ShoeDust")[1]:GetChildren()[1]
	local before = pose(w)
	w.run(12, function()
		local at = pose(w)
		t.check((at.Position - before.Position).Magnitude < 0.12, "parado, ele não dá pulo")
		before = at
	end)
	t.check(dust.Sparks >= 3 and dust.Sparks <= 9 and dust.Rate == 0, "poucos brilhos: " .. dust.Sparks)
	w.tread(3, "EsteiraNova7")
	w.run(3)
	local frame = w.tread(3, "EsteiraNova7"):GetAttribute("Frame")
	near(frame:PointToObjectSpace(pose(w).Position).Y, L.Perch.EsteiraNova[7][2], 0.95, "a esteira cresceu: ele sobe")
	w.tread(3, nil)
	w.run(3)
	near(frame:PointToObjectSpace(pose(w).Position).X, L.Plain[1], 0.05, "sem o modelo: em cima da tela dela")
	clean(w, "parado")

	------------------------------------------------ o nome da esteira sobe para não ficar em cima dele, e volta quando ele vai embora
	w = start(2)
	local two, five = w.tread(2, "EsteiraNova2"):GetAttribute("Tag"), w.tread(5, "EsteiraNova5"):GetAttribute("Tag")
	near(two.StudsOffset.Y, L.Tag, 1e-4, "o nome subiu")
	near(five.StudsOffset.Y, 0, 1e-4, "o das outras, não")

	------------------------------------------------ alguém passou: ele voa para lá, por cima da praça
	w.set({ Shoe = 5, ShoeUser = 0, ShoeFrom = 2, ShoeAt = w.UTC + 9 })
	local top, seen, last = 0, 0, pose(w).Position
	w.run(L.Fly + 0.1, function()
		local at = pose(w).Position
		seen = math.max(seen, (at - last).Magnitude)
		top, last = math.max(top, at.Y), at
	end)
	t.check(seen < 6, `voa sem pulo: {seen}`)
	t.check(top > 20, "por cima: " .. top)
	local place = w.Screen.Seat(5)
	t.check((pose(w).Position - place).Magnitude < 0.3, "pousou na esteira nova")
	t.eq(w.heard("ShoeFly"), 1, "um som de voo")
	t.eq(w.heard("ShoeLand"), 1, "um de chegada")
	t.eq(#w.puffs, 1, "um brilho no pouso")
	t.eq(w.templates[1].name, "TenisPousa", "o efeito do dono vem antes")
	w.run(1)
	near(two.StudsOffset.Y, 0, 1e-4, "o nome da antiga desceu")
	near(five.StudsOffset.Y, L.Tag, 1e-4, "o da nova subiu")
	t.eq(#w.find("TenisAsa"), 1, "um tênis só")
	-- trocou no meio do voo: segue de onde está
	w.set({ Shoe = 1, ShoeUser = 0, ShoeFrom = 5, ShoeAt = w.UTC + 19 })
	w.run(1.2)
	last = pose(w).Position
	w.set({ Shoe = 6, ShoeUser = 0, ShoeFrom = 1, ShoeAt = w.UTC + 21 })
	w.run(L.Fly + 0.2, function()
		local at = pose(w).Position
		t.check((at - last).Magnitude < 6, "muda de rumo sem pulo")
		last = at
	end)
	t.check((last - w.Screen.Seat(6)).Magnitude < 0.3, "chega na última")
	clean(w, "voo")
	-- o efeito do dono, quando existe, entra no lugar do nosso
	w = start(2)
	w.owner = true
	w.set({ Shoe = 4, ShoeFrom = 2, ShoeAt = w.UTC + 5 })
	w.run(L.Fly + 0.2)
	t.eq(#w.puffs, 0, "sem o nosso brilho")
	-- "menos movimento": muda de lugar sem voar, e fica parado
	w = start(2)
	w.still = true
	w.set({ Shoe = 4, ShoeFrom = 2, ShoeAt = w.UTC + 5 })
	w.step(1 / 60)
	before = pose(w)
	t.check((before.Position - w.Screen.Seat(4)).Magnitude < 0.2, "já está lá")
	w.run(9, function()
		t.check((pose(w).Position - before.Position).Magnitude < 1e-3, "parado de verdade")
	end)
	clean(w, "menos movimento")

	------------------------------------------------ as pegadas: só de quem está com ele, uma de cada pé, no chão, e somem
	w = new()
	local runner = w.person("Zeca", 7, 0, 20)
	local other = w.person("Lia", 8, 4, 20)
	w.set({ Shoe = 3, ShoeUser = 7, ShoeFrom = 0, ShoeAt = w.UTC })
	w.start()
	w.run(0.5)
	local function walk(who: any, seconds: number, speed: number)
		w.run(seconds, function(dt)
			who.Root.CFrame += Vector3.new(0, 0, speed * dt)
		end)
	end
	walk(other, 2, 16)
	t.eq(#prints(w), 0, "a outra pessoa não deixa pegada")
	walk(runner, 2, 16)
	local list = prints(w)
	local expected = 2 * 16 / L.Print.Every
	t.check(#list >= expected - 3 and #list <= expected, `deixa um rastro: {#list} de {expected}`)
	for _, at in list do
		near(math.abs(at.Position.X), L.Print.Side, 0.02, "um pé de cada lado")
		near(at.Position.Y - w.floor(at.Position.X, at.Position.Z), 0.03, 0.02, "no chão")
		t.check(at.LookVector.Z > 0.99, "de bico para onde a pessoa anda")
	end
	w.run(L.Print.Stay + 0.1)
	t.eq(#prints(w), 0, "e somem")
	walk(runner, 12, 30)
	t.check(#w.find("PegadaOuro") <= L.Print.Most, "nunca mais que o combinado: " .. #w.find("PegadaOuro"))
	w.low = true
	runner.Root.CFrame = CFrame.new(0, 3, 0)
	walk(runner, 2, 30)
	t.check(#w.find("PegadaOuro") <= L.Print.Low, "nos gráficos leves, menos: " .. #w.find("PegadaOuro"))
	w.low = false
	w.run(L.Print.Stay + 0.1)
	runner.Character:SetAttribute("Skate", true)
	walk(runner, 1, 16)
	t.eq(#prints(w), 0, "de skate, não")
	runner.Character:SetAttribute("Skate", nil)
	runner.Root.CFrame += Vector3.new(0, 9, 0)
	walk(runner, 1, 16)
	t.eq(#prints(w), 0, "no ar, não")
	runner.Root.CFrame = CFrame.new(300, 3, 300)
	walk(runner, 1, 16)
	t.eq(#prints(w), 0, "longe da câmera, não")
	clean(w, "pegadas")

	------------------------------------------------ acabou (ninguém tem velocidade): some tudo
	w.set({ Shoe = 0, ShoeUser = 0, ShoeFrom = 3, ShoeAt = w.UTC + 60 })
	w.run(1)
	t.eq(#w.find("TenisAsa") + #w.find("ShoeDust"), 0, "sem tênis")
	near(w.tread(3, "EsteiraNova3"):GetAttribute("Tag").StudsOffset.Y, 0, 1e-4, "o nome voltou")
	w.set({ Shoe = 2, ShoeUser = 0, ShoeFrom = 0, ShoeAt = w.UTC + 70 })
	w.run(1)
	t.check(pose(w) ~= nil, "e volta depois")
	clean(w, "fim")

	------------------------------------------------ o modelo chegou depois: a mesma coisa, agora com ele
	local models: { [string]: any } = {}
	w = start(4, 0, { models = models })
	local still = pose(w).Position
	models.TenisAsa = { { "Tenis_FFC22E_SmoothPlastic", { 0, 1, 0 }, { 1.5, 2, 4 } }, { "AsaE_FFFFFF_SmoothPlastic", { -1, 2.6, 1.6 }, { 0.3, 2, 2 } }, { "AsaD_FFFFFF_SmoothPlastic", { 1, 2.6, 1.6 }, { 0.3, 2, 2 } } }
	w.run(1)
	local model = w.find("TenisAsa")
	t.eq(#model, 1, "um só")
	t.eq(#model[1]:GetChildren(), 3, "é o modelo")
	t.check((model[1]:GetChildren()[1].Position - still - Vector3.new(0, L.Size, 0)).Magnitude < 1.2, "no mesmo lugar")
	clean(w, "modelo novo")
end
