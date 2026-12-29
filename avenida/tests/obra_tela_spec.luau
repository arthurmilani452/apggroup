--[[
	PRÓXIMO ANDAR À VISTA na tela (StarterPlayerScripts/ScaffoldFX de verdade, com o MalaModel, o DisputeKit e o ScaffoldLook: tools/preview/teladisputa): a obra nasce em cima
	do prédio, enche uma fileira de cada vez, ganha a fita com o dinheiro todo, volta de etapa quieta, espera a festa da base, some com o terreno vago e nunca fica dobrada.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

return function(t)
	local CFrame, Vector3, Color3 = roblox.CFrame, roblox.Vector3, roblox.Color3
	t.env.CFrame, t.env.Vector3 = CFrame, Vector3
	local function load(name: string): any
		return t.require("ReplicatedStorage/Shared/" .. name)
	end
	local Config, Look, Rules = load("Config"), load("ScaffoldLook"), load("ScaffoldRules")
	local F, N = Rules.Fall, Rules.Steps
	local make = luau.load(t.readFile("avenida/tools/preview/teladisputa.luau"), { debugName = "teladisputa" })()
	local NAMES = Look.Names()

	-- um mundo com as bases pedidas: { [terreno] = { nível, etapa, dono? } }
	local function new(bases: any, spec: any?): any
		local w = make(t.readFile, load, "ScaffoldFX", spec)
		function w.base(n: number, level: number?, stage: number?, owner: number?)
			local plot = w.plot(n)
			plot:SetAttribute("BaseLevel", level)
			plot:SetAttribute("NextFloor", stage)
			plot:SetAttribute("Owner", if level then owner or 100 + n else nil)
		end
		for n, one in bases do
			w.base(n, one[1], one[2], one[3])
		end
		return w
	end
	local function count(w: any): { [string]: number }
		local out = {}
		for _, name in NAMES do
			out[name] = #w.find(name)
		end
		return out
	end
	local function has(w: any, base: number, rows: number, bows: number, pallets: number, label: string)
		local c = count(w)
		t.eq(("%d %d %d %d"):format(c.AndaimeBase, c.AndaimeFileira, c.AndaimeLaco, c.AndaimePalete), ("%d %d %d %d"):format(base, rows, bows, pallets), label .. ": andaimes, fileiras, laços e paletes")
	end
	local function clean(w: any, label: string)
		t.eq(#w.warns, 0, label .. ": " .. tostring(w.warns[1]))
	end
	-- o quadro de um boneco, pela primeira peça dele
	local function frame(model: any): any
		local first, part = Look.Get(model.Name)[1], model:GetChildren()[1]
		local k = part.Size.Y / first.Size[2]
		return part.CFrame * (CFrame.new(first.At[1] * k, first.At[2] * k, first.At[3] * k) * CFrame.Angles(math.rad(first.Turn[1]), math.rad(first.Turn[2]), math.rad(first.Turn[3]))):Inverse(), k
	end
	local function top(w: any, n: number, level: number): any
		local at = Rules.Place(level)
		return w.plot(n).Anchors.CFrame * CFrame.new(at.X, at.Y, at.Z), at.Scale
	end
	local function shown(part: any): boolean
		return part.CFrame.Position.Y < 1000 and part.LocalTransparencyModifier < 1
	end

	------------------------------------------------ quem entra acha tudo no lugar, sem barulho; em cada nível, em cima do que já está de pé
	for level = 1, 29 do
		local w = new({ [3] = { level, 4 } })
		w.start()
		local at, k = top(w, 3, level)
		local base = w.find("AndaimeBase")[1]
		local here, size = frame(base)
		t.check((here.Position - at.Position).Magnitude < 0.01 and math.abs(size - k) < 1e-3, "nível " .. level .. ": em cima da base, do tamanho dela")
		t.check(here.LookVector:Dot(at.LookVector) > 0.999, "nível " .. level .. ": de frente para a praça")
		has(w, if level == 1 then 2 else 1, 4, 0, 0, "nível " .. level)
		for i, model in w.find("AndaimeFileira") do
			local row = frame(model)
			t.check(math.abs(row.Position.Y - at.Position.Y - (i - 1) * Rules.High * k) < 0.01, "nível " .. level .. ": a fileira " .. i .. " no lugar")
			t.check((row.LookVector:Dot(at.LookVector) > 0) == (i % 2 == 1), "uma sim, outra não de costas")
		end
		for _, part in base:GetChildren() do
			t.check(part.CanCollide == false and part.Anchored, "nada segura ninguém")
			if part.Name == "Tijolo" then
				local tone = Rules.Tones(level).Body
				t.check(part.Color:ToHex() == Color3.fromRGB(tone[1], tone[2], tone[3]):ToHex(), "nível " .. level .. ": a cor do minério que vem")
			end
		end
		t.eq(#w.sounds, 0, "calada")
		w.run(1)
		has(w, if level == 1 then 2 else 1, 4, 0, 0, "nível " .. level .. " depois")
		clean(w, "nível " .. level)
	end

	------------------------------------------------ sem obra: terreno vago, o último nível, quem está fora do jogo, a base ainda sem o Built
	local w = new({ [1] = { 30, nil }, [2] = { 12, nil }, [4] = { 9, 3 } })
	w.plot(4):FindFirstChild("Built"):Destroy()
	w.start()
	w.run(1)
	has(w, 0, 0, 0, 0, "nada")
	clean(w, "sem obra")

	------------------------------------------------ as sete, e a do dono com o palete; refazer a base não dobra nada
	local all = {}
	for n = 1, 7 do
		all[n] = { 3 * n + 1, n % 7, if n == 2 then 1 else nil }
	end
	w = new(all)
	w.start()
	has(w, 7, 21, 1, 1, "sete bases")
	for _ = 1, 4 do -- Plots.Rebuild: um Built novo no lugar do outro, e os mesmos atributos
		for n = 1, 7 do
			w.plot(n):FindFirstChild("Built"):Destroy()
			w.new("Model", w.plot(n)).Name = "Built"
		end
		w.run(0.6)
	end
	has(w, 7, 21, 1, 1, "refeitas quatro vezes")
	clean(w, "sete bases")

	------------------------------------------------ etapa nova: cai, dá um pulinho e assenta; o palete junto; o barulhinho é só do dono e baixo
	w = new({ [2] = { 8, 1, 1 }, [5] = { 8, 1 } })
	w.start()
	w.run(0.5)
	w.base(2, 8, 2, 1)
	w.base(5, 8, 2)
	w.run(0.3)
	local at = top(w, 2, 8)
	local rows = w.find("AndaimeFileira")
	t.eq(#rows, 4, "duas em cada")
	local mine
	for _, row in rows do
		local y = frame(row).Position.Y - at.Position.Y
		mine = if (frame(row).Position - at.Position).Magnitude < 20 and y > 1 then row else mine
	end
	local high, low, last, jump = 0, math.huge, nil, 0
	w.run(F.Time + F.Rest + 0.3, function()
		local y = frame(mine).Position.Y - at.Position.Y - Rules.High
		high, low, jump, last = math.max(high, y), math.min(low, y), math.max(jump, math.abs(y - (last or y))), y
	end)
	t.check(high > 0.3 and high <= F.High and low > -0.01 and jump < 0.5, ("caiu e pulou: de %.2f, sem furar (%.2f)"):format(high, low))
	t.check(math.abs(last) < 0.01, "assentou")
	t.eq(w.heard("Boing"), 1, "só a do dono faz barulho")
	t.check(w.sounds[1].volume <= 0.2 and (w.sounds[1].at - w.plot(2).Anchors.Position).Magnitude < 20, "baixinho, e do lado da porta dele")
	local pallet = w.find("AndaimePalete")[1]
	local function layers(): number
		local n = 0
		for i = 1, N do
			local part = pallet:FindFirstChild("Tijolo" .. i)
			n += if shown(part) then 1 else 0
			t.eq(shown(part), shown(pallet:FindFirstChild("Claro" .. i)), "a camada inteira")
		end
		return n
	end
	t.eq(layers(), 2, "o palete tem as mesmas duas camadas")
	t.check(not shown(pallet:FindFirstChild("Fita")), "e nenhuma fita ainda")
	-- parada, ela não gasta quadro nenhum: a peça não é nem tocada
	local first = mine:GetChildren()[1]
	local kept = first.CFrame
	w.run(1)
	t.check(first.CFrame == kept, "parada")

	------------------------------------------------ de uma vez até o fim: uma depois da outra, e no fim a fita com o laço
	w.base(2, 8, N, 1)
	w.run(0.3)
	t.check(layers() < N, "não chegam todas juntas")
	t.eq(w.heard("Letter"), 0, "a fita é a última")
	w.run(N * F.Gap + F.Time + F.Rest + Rules.Grow + 0.2)
	has(w, 2, N + 2, 1, 1, "pronta")
	t.eq(layers(), N, "o palete cheio")
	t.check(shown(pallet:FindFirstChild("Fita")), "com a fita de presente")
	t.eq(w.heard("Letter"), 1, "um toque só")
	local bow, scale = frame(w.find("AndaimeLaco")[1])
	t.check((bow.Position - at.Position).Magnitude < 0.01 and math.abs(scale - 1) < 1e-3, "o laço no lugar e do tamanho certo")

	------------------------------------------------ gastou: as de cima se apagam, sem barulho
	local before = #w.sounds
	w.base(2, 8, 3, 1)
	w.run(0.3)
	t.check(count(w).AndaimeFileira > 5, "não somem de repente")
	w.run(0.6)
	has(w, 2, 5, 0, 1, "gastou")
	t.eq(layers(), 3, "o palete também")
	t.eq(#w.sounds, before, "sem alarde")
	clean(w, "as etapas")

	------------------------------------------------ melhorou a base: a obra espera a festa, some com o telhado antigo e a nova aparece quando ela acaba
	w.base(2, 8, N, 1)
	w.run(3)
	w.party = "asked"
	w.run(0.3)
	w.base(2, 9, 0, 1) -- o servidor já trocou tudo
	w.run(0.5)
	has(w, 2, N + 2, 1, 1, "a antiga fica até a festa começar")
	w.party, w.partyAt = "playing", 0.05
	w.run(0.3)
	has(w, 2, N + 2, 1, 1, "enquanto o telhado treme, também")
	w.partyAt = Config.BaseUp.Shake + 0.02
	w.run(0.7)
	has(w, 1, 2, 0, 0, "some com ele, e o andar novo cai com o lugar livre")
	w.run(1)
	has(w, 1, 2, 0, 0, "nada aparece no meio da festa")
	w.party, w.partyAt = nil, nil
	local small, big = math.huge, 0
	w.run(1.3, function()
		local one = w.find("AndaimePalete")[1]
		local k = if one then select(2, frame(one)) / Rules.Pallet.Scale else 1
		small, big = math.min(small, k), math.max(big, k)
	end)
	t.check(small < 0.3 and big > 1.02 and big < 1.2, "nasce crescendo: " .. small .. " a " .. big)
	has(w, 2, 2, 0, 1, "a do nível 10")
	local new9 = top(w, 2, 9)
	local ok = false
	for _, model in w.find("AndaimeBase") do
		ok = ok or (frame(model).Position - new9.Position).Magnitude < 0.01
	end
	t.check(ok, "em cima do andar novo")
	-- a dos outros não espera festa nenhuma
	w.party = "playing"
	w.partyAt = 0
	w.base(5, 9, 0)
	w.run(1.2)
	has(w, 2, 0, 0, 1, "a do vizinho troca na hora")
	w.party = nil
	-- a festa de outra coisa não segura as etapas
	w.party = "later"
	w.base(2, 9, 1, 1)
	w.run(1.2)
	has(w, 2, 1, 0, 1, "a máquina esperando a pessoa entrar em casa não para a obra")
	w.party = nil
	-- o último nível, e o dono indo embora
	w.base(2, 30, nil, 1)
	w.base(5, nil, nil)
	w.run(0.6)
	has(w, 0, 0, 0, 0, "acabou")
	clean(w, "a festa")

	------------------------------------------------ de longe, nada; nos gráficos leves, mais simples; com "menos movimento", tudo já no lugar
	w = new({ [4] = { 16, 2, 1 } })
	w.eye = CFrame.new(1400, 12, 0)
	w.start()
	w.run(0.5)
	has(w, 0, 0, 0, 0, "do outro bairro não se vê")
	w.eye = CFrame.new(0, 12, 0)
	w.run(0.5)
	has(w, 1, 2, 0, 1, "da praça, sim")
	w.low = true
	w.run(0.5)
	has(w, 1, 2, 0, 1, "nos gráficos leves, uma só")
	local base = w.find("AndaimeBase")[1]
	for _, label in { "Balde", "Corda", "Ferro", "Junta", "Listra" } do
		t.check(not shown(base:FindFirstChild(label)), "sem " .. label)
	end
	t.check(shown(base:FindFirstChild("Tubo")) and shown(base:FindFirstChild("Tabua")), "com o andaime")
	w.low, w.still = false, true
	w.base(4, 16, N, 1)
	w.run(0.3)
	has(w, 1, N, 1, 1, "menos movimento")
	for i, model in w.find("AndaimeFileira") do
		t.check(math.abs(frame(model).Position.Y - top(w, 4, 16).Position.Y - (i - 1) * Rules.High) < 0.01, "a fileira " .. i .. " já no lugar")
	end
	t.eq(#w.sounds, 0, "e calada")
	clean(w, "longe e leve")

	------------------------------------------------ o modelo chega depois: a mesma obra, agora com ele, sem dobrar
	local models: any = {}
	w = new({ [4] = { 16, 3, 1 } }, { models = models })
	w.start()
	w.run(0.5)
	for _, name in NAMES do
		local list = {}
		for _, p in Look.Get(name) do
			table.insert(list, { p.Label .. "_123456", p.At, p.Size })
		end
		models[name] = list
	end
	w.run(1.5)
	has(w, 1, 3, 0, 1, "com o modelo")
	t.eq(w.find("AndaimeBase")[1]:GetChildren()[1].Name, "Tubo_123456", "é o modelo")
	t.eq(w.find("AndaimeFileira")[1]:GetChildren()[1].Color:ToHex(), Color3.fromRGB(table.unpack(Rules.Tones(16).Body)):ToHex(), "pintado do minério")
	clean(w, "o modelo")

	------------------------------------------------ um erro aqui não sobra para ninguém: tira tudo, tenta de novo, e desliga se continuar
	w = new({ [4] = { 16, 3, 1 } })
	w.start()
	w.run(0.5)
	local real = Rules.Place
	Rules.Place = function()
		error("de propósito")
	end
	w.run(3)
	Rules.Place = real
	has(w, 0, 0, 0, 0, "com erro")
	t.check(#w.warns >= 1 and #w.warns <= 5, "avisa poucas vezes: " .. #w.warns)
end
