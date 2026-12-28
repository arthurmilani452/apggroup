--[[
	A DISPUTA na tela (StarterPlayerScripts/CrownFX de verdade, com o MalaModel e o DisputeLook: tools/preview/teladisputa): a coroa já está no telhado quando a pessoa
	entra, voa de uma casa à outra sem dar pulo, pousa do tamanho certo com a máscara para a praça, vai para a cabeça de quem ganhou, deixa as notas de ouro e some sem
	deixar nada para trás. Nenhuma linha da tela falha.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

return function(t)
	local CFrame, Vector3, Color3 = roblox.CFrame, roblox.Vector3, roblox.Color3
	t.env.CFrame, t.env.Vector3 = CFrame, Vector3
	local function load(name: string): any
		return t.require("ReplicatedStorage/Shared/" .. name)
	end
	local Config, Look, Rules = load("Config"), load("DisputeLook"), load("CrownRules")
	local C, L = Config.Crown, Config.CrownLook
	local make = luau.load(t.readFile("avenida/tools/preview/teladisputa.luau"), { debugName = "teladisputa" })()
	local function new(spec: any?): any
		return make(t.readFile, load, "CrownFX", spec)
	end
	local function near(a: number, b: number, far: number, label: string?)
		t.check(math.abs(a - b) <= far, `{label or "perto"}: esperado {b}, veio {a}`)
	end
	local function clean(w: any, label: string)
		t.eq(#w.warns, 0, label .. ": " .. tostring(w.warns[1]))
	end
	-- o pé da coroa (a grande, ou a da cabeça), o tamanho e para onde ela olha, a partir da primeira peça do modelo
	local function pose(w: any, name: string?): (any, any)
		local model = w.find(name or "CoroaAvenida")[1]
		if not model then
			return nil, nil
		end
		local part, first = model:GetChildren()[1], Look.Get(name or "CoroaAvenida")[1]
		local scale = part.Size.Y / first.Size[2]
		local rest = CFrame.new(first.At[1] * scale, first.At[2] * scale, first.At[3] * scale) * CFrame.Angles(math.rad(first.Turn[1]), math.rad(first.Turn[2]), math.rad(first.Turn[3]))
		return part.CFrame * rest:Inverse(), scale
	end
	local function seat(w: any, n: number): (any, number)
		return w.Screen.Seat(n)
	end
	local function close(a: any, b: any, far: number): boolean
		return (a - b).Magnitude <= far
	end

	------------------------------------------------ quem entra acha a coroa já no telhado
	for n = 1, 7 do
		local w = new()
		w.set({ Crown = n, CrownUser = 0, CrownFrom = 0, CrownHow = "best", CrownAt = w.UTC - 90 })
		w.start()
		w.run(1)
		local at, scale = pose(w)
		local place, size = seat(w, n)
		t.check(at ~= nil, "terreno " .. n .. ": a coroa está lá")
		t.check(close(at.Position, place.Position, L.Bob[1] + 0.01), "terreno " .. n .. ": em cima do telhado")
		near(scale, size, 0.01, "terreno " .. n .. ": do tamanho da casa")
		t.check(at.UpVector.Y > 0.9999, "terreno " .. n .. ": de pé")
		-- uma das duas máscaras (a frente é -Z, e há outra atrás) olha para a praça
		local plaza = Vector3.new(-place.Position.X, 0, -place.Position.Z).Unit
		t.check(math.abs(at.LookVector:Dot(plaza)) > 0.9, "terreno " .. n .. ": de cara para a praça")
		t.eq(#w.sounds + #w.puffs, 0, "terreno " .. n .. ": quieta: ela já estava ali")
		clean(w, "terreno " .. n)
	end

	------------------------------------------------ em cima do telhado: gira devagar, balança pouco, solta um brilho de vez em quando
	local w = new()
	w.set({ Crown = 4, CrownUser = 0, CrownFrom = 0, CrownHow = "best", CrownAt = w.UTC })
	w.start()
	w.run(1)
	local dust = w.find("CrownDust")[1]:GetChildren()[1]
	local before = pose(w)
	local low, high = math.huge, -math.huge
	w.run(10, function()
		local at = pose(w)
		local turn = math.acos(math.clamp(at.LookVector:Dot(before.LookVector), -1, 1))
		t.check(turn < 0.02 and close(at.Position, before.Position, 0.03), "parada, ela não dá pulo")
		low, high, before = math.min(low, at.Position.Y), math.max(high, at.Position.Y), at
	end)
	t.check(high - low > L.Bob[1] and high - low < 2.05 * L.Bob[1], "sobe e desce " .. high - low)
	t.check(dust.Sparks >= 3 and dust.Sparks <= 10 and dust.Rate == 0, "poucas faíscas: " .. dust.Sparks)
	w.low = true
	local sparks = dust.Sparks
	w.run(8)
	t.eq(dust.Sparks, sparks, "nos gráficos leves, nenhuma")
	-- a casa sobe de nível: ela vai para o telhado novo sem pressa
	w.house(4, 1)
	w.run(0.4)
	local high4 = pose(w).Position.Y
	w.run(3)
	local at, scale = pose(w)
	t.check(high4 > at.Position.Y + 1, "não pula para lá")
	t.check(close(at.Position, seat(w, 4).Position, L.Bob[1] + 0.05) and math.abs(scale - C.Seat[1][3]) < 0.01, "e chega")
	-- sem dono: some tudo
	w.set({ Crown = 0, CrownUser = 0, CrownFrom = 4, CrownAt = w.UTC + 30 })
	w.run(0.5)
	t.eq(#w.find("CoroaAvenida") + #w.find("CrownDust") + #w.find("CoroaCabeca"), 0, "sem coroa, nada fica na tela")
	clean(w, "parada")

	------------------------------------------------ o voo: todos os pares de casas, com o modelo de verdade e com a reserva
	local made = {}
	for _, p in Look.Get("CoroaAvenida") do
		table.insert(made, { p.Label .. "_FFC634", p.At, p.Size })
	end
	for from = 1, 7 do
		for to = 1, 7 do
			if from ~= to then
				local label = from .. " para " .. to
				local v = new({ models = if (from + to) % 2 == 0 then { CoroaAvenida = made } else nil })
				v.set({ Crown = from, CrownUser = 0, CrownFrom = 0, CrownHow = "best", CrownAt = v.UTC })
				v.start()
				v.run(1.3)
				local a, b = seat(v, from), seat(v, to)
				v.set({ Crown = to, CrownUser = 0, CrownFrom = from, CrownHow = "took", CrownAt = v.UTC + 1 })
				local part = v.find("CoroaAvenida")[1]:GetChildren()[1]
				local spark = v.find("CrownDust")[1]:GetChildren()[1]
				local last, peak, rate, step, grain = part.CFrame.Position, 0, 0, 0, 0
				v.run(C.Fly + 0.1, function()
					local here = part.CFrame.Position
					step, peak, rate = math.max(step, (here - last).Magnitude), math.max(peak, here.Y), math.max(rate, spark.Rate)
					if spark.Rate > 0 then
						grain = spark.Size.Keypoints[2].Value
					end
					last = here
				end)
				-- o quadro mais rápido do arco, com a folga do giro dela
				local far = (Vector3.new(b.Position.X, 0, b.Position.Z) - Vector3.new(a.Position.X, 0, a.Position.Z)).Magnitude
				t.check(step < far / 60 * 1.3 + 3, `{label}: um quadro andou {step} (são {far})`)
				t.check(peak > math.max(a.Position.Y, b.Position.Y) + 10 and peak < 52, label .. ": passa por cima da praça, sem sair da vista de quem está nela: " .. peak)
				t.eq(rate, L.Trail.Rate, label .. ": deixa um rastro de brilho")
				t.eq(spark.Rate, 0, label .. ": e ele acaba quando ela pousa")
				t.check(math.abs(grain - L.Trail.Size) < 0.001, label .. ": com faíscas grandes, que se veem da praça")
				t.check(math.abs(spark.Size.Keypoints[2].Value - L.Spark.Size) < 0.001, label .. ": e as de parada voltam ao tamanho delas")
				if (from + to) % 2 == 1 then
					local at, scale = pose(v)
					t.check(close(at.Position, b.Position, L.Bob[1] + 0.05), label .. ": pousou no telhado")
					near(scale, C.Seat[({ 1, 2, 3, 4, 2, 3, 4 })[to]][3], 0.01, label .. ": do tamanho da casa nova")
					t.check(at.UpVector.Y > 0.999, label .. ": de pé")
					t.check(math.abs(at.LookVector:Dot(Vector3.new(-b.Position.X, 0, -b.Position.Z).Unit)) > 0.97, label .. ": com a máscara para a praça")
				end
				t.eq(v.heard("Flight") + v.heard("CrownFly"), 1, label .. ": o som do voo")
				t.eq(v.heard("Grab_Lendario") + v.heard("CrownLand"), 1, label .. ": o som do pouso")
				t.check(#v.puffs == 1 and v.puffs[1].kind == L.Land and v.templates[1].name == "CoroaPousa", label .. ": a poeira de ouro")
				t.eq(#v.films, 0, label .. ": ninguém perde a câmera")
				clean(v, label)
			end
		end
	end

	------------------------------------------------ com o efeito do dono, a nossa poeira não sai
	w = new()
	w.owner = true
	w.set({ Crown = 1, CrownUser = 0, CrownFrom = 0, CrownAt = w.UTC })
	w.start()
	w.run(0.5)
	w.set({ Crown = 5, CrownFrom = 1, CrownAt = w.UTC + 1 })
	w.run(C.Fly + 0.1)
	t.check(#w.puffs == 0 and #w.templates == 1, "o efeito do dono no lugar da nossa poeira")

	------------------------------------------------ "menos movimento": sem voo, sem giro, e um cartão parado para quem ganhou
	w = new()
	w.still = true
	w.set({ Crown = 2, CrownUser = 0, CrownFrom = 0, CrownAt = w.UTC })
	w.start()
	w.run(1)
	w.set({ Crown = 6, CrownUser = 1, CrownFrom = 2, CrownHow = "took", CrownAt = w.UTC + 1 })
	local won = nil
	w.task.spawn(function()
		won = w.Screen.Won({ From = "Bia", Count = 1 })
	end)
	w.run(0.1)
	at = pose(w)
	t.check(close(at.Position, seat(w, 6).Position, 0.01), "ela já está no telhado novo")
	w.run(2)
	local later = pose(w)
	t.check(close(at.Position, later.Position, 1e-3) and at.LookVector:Dot(later.LookVector) > 0.99999, "e não se mexe")
	t.eq(won, true, "o cartão apareceu")
	local gui = w.me.Player.PlayerGui
	local card = gui:FindFirstChild("SceneCrown")
	t.check(card ~= nil and card.CrownCard.Big.Text == "CROWN_MINE" and card.CrownCard.Why.Text == "CROWN_MINE_WHY" and card.CrownCard:FindFirstChild("Picture") ~= nil, "com a coroa e as duas linhas")
	w.run(L.Card.Stay)
	t.eq(gui:FindFirstChild("SceneCrown"), nil, "e vai embora sozinho")
	t.eq(#w.films, 0, "sem câmera nenhuma")
	clean(w, "menos movimento")

	------------------------------------------------ a cena de quem ganhou: a entrega chega antes ou depois da troca
	for _, order in { "antes", "depois" } do
		w = new()
		w.set({ Crown = 3, CrownUser = 77, CrownFrom = 0, CrownAt = w.UTC })
		w.start()
		w.run(1)
		local result = nil
		local function deliver()
			w.task.spawn(function()
				result = w.Screen.Won({ From = "Bia", Count = 1 })
			end)
		end
		local function swap()
			w.set({ Crown = 7, CrownUser = 1, CrownFrom = 3, CrownHow = "took", CrownAt = w.UTC + 1 })
		end
		if order == "antes" then
			deliver()
			w.run(0.2)
			swap()
		else
			swap()
			w.run(0.2)
			deliver()
		end
		w.run(0.1)
		t.check(w.film ~= nil and result == true, order .. ": a câmera vai atrás dela")
		local film = w.film
		t.check(film.extra.blend == 0 and film.extra.out == L.Out and film.extra.keep.AvenidaCinema == true, order .. ": corta para lá e volta")
		t.check(film.screen.CrownTitle.Big.Text == "CROWN_MINE", order .. ": com o letreiro")
		local seen, frames = 0, 0
		local part = w.find("CoroaAvenida")[1]:GetChildren()[1]
		while w.film do
			w.step(1 / 60)
			if w.film then
				frames += 1
				local way = w.eye:PointToObjectSpace(part.CFrame.Position)
				seen += if way.Z < 0 and math.abs(way.X / way.Z) < math.tan(math.rad(w.lens / 2)) * 1.5 and math.abs(way.Y / way.Z) < math.tan(math.rad(w.lens / 2)) then 1 else 0
			end
		end
		t.check(frames > 120 and seen == frames, `{order}: ela está sempre na tela ({seen} de {frames} quadros)`)
		t.check(film.ended - film.t <= C.Scene + 0.1, order .. ": até 3 segundos")
		clean(w, "a cena, " .. order)
	end
	-- outra cena está no ar, ou a troca nunca chega: fica só o aviso, e a entrega segue
	for _, why in { "ocupado", "sem voo" } do
		w = new()
		w.calm = why ~= "ocupado"
		w.set({ Crown = 3, CrownUser = 1, CrownFrom = 0, CrownAt = w.UTC })
		w.start()
		w.run(1)
		local result, t0 = nil, w.now
		w.task.spawn(function()
			result = w.Screen.Won({ From = "Bia", Count = 1 })
			t0 = w.now - t0
		end)
		w.run(1.5)
		t.check(result == false and t0 < 1 and #w.films == 0, why .. ": desiste logo")
		clean(w, why)
	end

	------------------------------------------------ a coroinha na cabeça
	w = new()
	local bia = w.person("Bia", 77, 40, 10)
	w.wear(bia, "Cabelo", 0.5, { 1.5, 1.1, 1.5 })
	w.wear(bia, "Asa", -1.6, { 5, 4, 1 })
	w.set({ Crown = 3, CrownUser = 77, CrownFrom = 0, CrownAt = w.UTC })
	w.start()
	w.run(0.6)
	local function small(): any
		local list = w.find("CoroaCabeca")
		t.check(#list <= 1, "uma coroinha só")
		return list[1]
	end
	local function foot(): number -- o pé dela acima do meio da cabeça
		return pose(w, "CoroaCabeca").Position.Y - bia.Head.CFrame.Position.Y
	end
	t.check(small() ~= nil, "a dona anda com ela")
	t.check(foot() > 0.8 and foot() < 1.05, "por cima do cabelo, sem esconder o rosto: " .. foot())
	for _, part in small():GetChildren() do
		t.check(part.Anchored == false and part.Massless == true and part:FindFirstChildOfClass("WeldConstraint").Part0 == bia.Head, "colada na cabeça, sem peso")
	end
	-- pôs um gorro alto: ela sobe junto; um chapelão de palhaço não a leva para o céu
	w.wear(bia, "Gorro", 0.9, { 1.4, 1.2, 1.4 })
	w.run(0.5)
	local hat = foot()
	t.check(hat > 1.25 and hat < 1.5, "por cima do gorro: " .. hat)
	w.wear(bia, "Cone", 3, { 1, 5, 1 })
	w.run(0.5)
	t.check(foot() <= bia.Head.Size.Y / 2 + L.Head.Tall, "tem teto: " .. foot())
	-- escondida na lixeira, a coroa some; em primeira pessoa também
	bia.Character:SetAttribute("Hidden", true)
	w.run(0.5)
	t.eq(small():GetChildren()[1].LocalTransparencyModifier, 1, "escondida, some junto")
	bia.Character:SetAttribute("Hidden", nil)
	bia.Head.LocalTransparencyModifier = 0.5
	w.run(0.5)
	t.eq(small():GetChildren()[1].LocalTransparencyModifier, 0.5, "a câmera chegando na cabeça")
	-- perdeu: a coroinha some na hora do voo e aparece na cabeça de quem ganhou só depois do pouso
	w.set({ Crown = 1, CrownUser = 1, CrownFrom = 3, CrownHow = "took", CrownAt = w.UTC + 2 })
	w.run(1)
	t.eq(small(), nil, "no voo, na cabeça de ninguém")
	w.run(C.Fly)
	t.check(small() ~= nil and small():GetChildren()[1]:FindFirstChildOfClass("WeldConstraint").Part0 == w.me.Head, "agora é minha")
	-- renasceu: o corpo é outro
	w.me.Character:Destroy()
	w.me.Player.Character = nil
	w.run(0.5)
	t.eq(small(), nil, "sem corpo, sem coroinha")
	-- na casa de um vizinho (sem gente): só a grande
	w.set({ Crown = 5, CrownUser = 0, CrownFrom = 1, CrownHow = "best", CrownAt = w.UTC + 9 })
	w.run(C.Fly + 0.6)
	t.check(small() == nil and #w.find("CoroaAvenida") == 1, "vizinho é casa: só a coroa do telhado")
	clean(w, "a coroinha")

	-- no corpo de blocos antigo a peça da cabeça mede o dobro da largura da cabeça que se vê: a coroinha tem o mesmo tamanho nos dois corpos
	w = new()
	local block = w.person("Bloco", 88, 40, 10)
	block.Head.Size = Vector3.new(2, 1, 1)
	w.set({ Crown = 3, CrownUser = 88, CrownFrom = 0, CrownAt = w.UTC })
	w.start()
	w.run(0.6)
	local _, worn = pose(w, "CoroaCabeca")
	near(worn, L.Head.Scale, 0.01, "no corpo de blocos")
	clean(w, "o corpo de blocos")

	------------------------------------------------ as notas de ouro: a hora começa, a cópia nasce dourada, a hora acaba e tudo volta à cor de sempre
	w = new()
	w.set({ Crown = 3, CrownUser = 1, CrownFrom = 0, CrownGold = w.UTC + w.now + 6, CrownAt = w.UTC })
	local green = Color3.fromHex("7CCF7A")
	local flying = w.bill(3, 1)
	local other = w.bill(5, 1)
	w.start()
	w.run(0.6)
	local function hue(part: any): number
		local h = part.Color:ToHSV()
		return h
	end
	local bill = w.plot(3).Built.Mint["Nota_7CCF7A"]
	near(hue(bill), L.Gold[1], 0.01, "a nota da máquina, dourada")
	near(hue(flying), L.Gold[1], 0.01, "e a que voa")
	t.check(hue(other) > 0.25 and hue(w.plot(5).Built.Mint["Nota_7CCF7A"]) > 0.25, "a máquina dos outros continua verde")
	local born = w.bill(3, 1) -- cópia feita de uma nota já dourada
	w.run(1)
	near(hue(born), L.Gold[1], 0.01)
	w.run(6)
	for _, part in { bill, flying, born } do
		t.eq(part.Color:ToHex(), green:ToHex(), "acabou a hora: verde outra vez")
	end
	-- e quem perde a coroa no meio da hora perde o ouro junto
	w.set({ CrownGold = w.UTC + w.now + 60 })
	w.run(0.5)
	near(hue(bill), L.Gold[1], 0.01)
	w.set({ Crown = 6, CrownUser = 0, CrownFrom = 3, CrownGold = 0, CrownAt = w.UTC + 3 })
	w.run(0.5)
	t.eq(bill.Color:ToHex(), green:ToHex(), "perdeu a coroa: verde")
	clean(w, "as notas")

	------------------------------------------------ o modelo só chega depois: a mesma coroa continua, agora com ele, sem piscar nem mudar de lugar
	do
		local little = {}
		for _, p in Look.Get("CoroaCabeca") do
			table.insert(little, { p.Label .. "_FFC634", p.At, p.Size })
		end
		local function real(v: any, name: string?): boolean -- é o modelo, e não as peças? (o do Blender traz a cor no nome)
			local model = v.find(name or "CoroaAvenida")[1]
			return model ~= nil and string.find(model:GetChildren()[1].Name, "_", 1, true) ~= nil
		end
		-- o pé e o tamanho dela, pela primeira peça do modelo (que não tem giro próprio)
		local function madePose(v: any, name: string?): (any, number)
			local part, first = v.find(name or "CoroaAvenida")[1]:GetChildren()[1], Look.Get(name or "CoroaAvenida")[1]
			local k = part.Size.Y / first.Size[2]
			return part.CFrame * CFrame.new(first.At[1] * k, first.At[2] * k, first.At[3] * k):Inverse(), k
		end
		local models: any = {}
		local v = new({ models = models })
		v.person("Bia", 77, 40, 10)
		v.set({ Crown = 4, CrownUser = 77, CrownFrom = 0, CrownHow = "best", CrownAt = v.UTC - 90 })
		v.start()
		v.run(2)
		t.check(not real(v) and not real(v, "CoroaCabeca"), "sem o modelo, as duas são de peças")
		models.CoroaAvenida, models.CoroaCabeca = made, little
		local before = pose(v)
		local worst = 0
		v.run(1, function()
			t.eq(#v.find("CoroaAvenida"), 1, "nunca duas, nunca nenhuma")
			local at, k = (if real(v) then madePose else pose)(v)
			worst = math.max(worst, (at.Position - before.Position).Magnitude)
			t.check(math.abs(k - C.Seat[4][3]) < 0.02 and at.LookVector:Dot(before.LookVector) > 0.99, "do mesmo tamanho e virada para o mesmo lado")
			before = at
		end)
		t.check(real(v), "em um segundo a coroa é a do modelo")
		t.check(real(v, "CoroaCabeca"), "a da cabeça também")
		t.check(worst < 0.1, "sem sair do lugar: " .. worst)
		t.eq(#v.find("CrownDust"), 1, "e as faíscas são as mesmas")
		local first = v.find("CoroaAvenida")[1]
		v.run(3)
		t.check(v.find("CoroaAvenida")[1] == first, "troca uma vez só")
		clean(v, "o modelo atrasado")
		-- chegou no meio de um voo: ela pousa primeiro
		models = {}
		v = new({ models = models })
		v.set({ Crown = 1, CrownUser = 0, CrownFrom = 0, CrownAt = v.UTC })
		v.start()
		v.run(1)
		v.set({ Crown = 5, CrownFrom = 1, CrownHow = "took", CrownAt = v.UTC + 1 })
		v.run(0.3)
		models.CoroaAvenida = made
		v.run(C.Fly - 0.5, function()
			t.check(not real(v), "no ar, ela não troca")
		end)
		v.run(1.4)
		t.check(real(v), "pousou: agora sim")
		t.check(close(madePose(v).Position, seat(v, 5).Position, L.Bob[1] + 0.05), "no telhado novo")
		clean(v, "o modelo atrasado, no voo")
	end

	------------------------------------------------ longe dali (no salão de uma casa) ela não gasta nada
	w = new()
	w.set({ Crown = 3, CrownUser = 0, CrownFrom = 0, CrownAt = w.UTC })
	w.start()
	w.run(0.6)
	w.eye = CFrame.new(3000, 12, 0)
	local rest = pose(w)
	w.run(1)
	t.check(close(rest.Position, pose(w).Position, 1e-6), "longe da câmera, parada")
	t.check(Rules.Fly(C.Fly) == 1, "a conta do voo termina no fim dele")
end
