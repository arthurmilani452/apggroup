--[[
	O cachorro da casa na tela (StarterPlayerScripts/HomeDogs e MalaModel de verdade, com o servidor de verdade: tools/preview/telacao):
	ele aparece deitado, dorme, rosna, corre, morde pendurado na calça, leva um pedaço dela, volta para casa; cai tonto; chega na caixa; ganha carinho.
	Nada dá pulos de um quadro para o outro, e nenhuma linha da tela falha.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

return function(t)
	t.env.CFrame, t.env.Vector3 = roblox.CFrame, roblox.Vector3
	local function load(name: string): any
		return t.require("ReplicatedStorage/Shared/" .. name)
	end
	local function loadServer(name: string): any
		return t.require("ServerScriptService/Game/" .. name)
	end
	local Config, Rules, DogBox, DogLook, DogChange = load("Config"), load("HomeGuardRules"), load("DogBox"), load("DogLook"), load("DogChange")
	local D = Config.HomeGuards.Dog
	local Yard = luau.load(t.readFile("avenida/tools/preview/telacao.luau"), { debugName = "telacao" })().Yard
	local function new(spec: any): any
		return Yard(t.readFile, load, loadServer, spec)
	end
	local function clean(w: any, label: string)
		t.eq(#w.warns, 0, label .. ": " .. tostring(w.warns[1]))
	end
	local function heard(w: any, name: string): number
		local n = 0
		for _, s in w.sounds do
			n += if s.name == name then 1 else 0
		end
		return n
	end
	-- nenhum pulo: o corpo anda no máximo o que a velocidade dele permite, e nenhuma peça gira de repente
	local function smooth(w: any, label: string, top: number): (any) -> ()
		local last = nil
		return function()
			local dog = w.find("Cao" .. DogLook.Rigs[w.save.Dog].Kind)
			if dog then
				local head = (dog.at * dog.moves.Cabeca).Position
				if last and last.t > w.now - 0.03 then
					local step = (dog.at.Position - last.at.Position).Magnitude
					t.check(step <= top / 60 * 2.6 + 0.12, `{label}: o corpo pulou {step} em {w.now - 1000} ({w.dog.State})`)
					t.check((head - last.head).Magnitude < step + 0.75, `{label}: a cabeça pulou {(head - last.head).Magnitude} em {w.now - 1000} ({w.dog.State})`)
				end
				last = { t = w.now, at = dog.at, head = head }
			end
		end
	end

	for level, def in D.Levels do
		local label = def.Kind
		------------------------------------------------ em casa, deitado; depois dorme
		local w = new({ level = level, me = "ladrao" })
		local check = smooth(w, label, def.Speed)
		w.run(2, check)
		local dog = w.find("Cao" .. label)
		t.check(dog ~= nil, label .. ": aparece")
		local rx, rz = Rules.Rest()
		local x, y, z = w.flat(dog.at)
		t.check(math.abs(x - rx) < 0.05 and math.abs(z - rz) < 0.05 and math.abs(y) < 0.2, label .. ": deitado onde mora")
		t.eq(heard(w, "DogBark"), 0, label .. ": quieto")
		w.run(D.Sleep + 1, check)
		t.eq(w.dog.State, "sleep")

		------------------------------------------------ batem no portão: corre latir lá
		local thief = w.people.ladrao
		thief.x, thief.z, thief.fx, thief.fz = 0, 37, 0, -1
		for _ = 1, 4 do
			w.system.OnGate(1)
			w.run(0.6, check)
		end
		t.eq(w.dog.State, "bark", label .. ": no portão")
		t.check(heard(w, "DogBark") >= 2, label .. ": latindo")
		x, y, z = w.flat(w.find("Cao" .. label).at)
		t.check(math.abs(x - D.GateAt[1]) < 1 and math.abs(z - D.GateAt[2]) < 1, `{label}: do lado de dentro do portão ({x}, {z})`)

		------------------------------------------------ o ladrão entra: rosna, corre, morde, leva o pano; ele sai, o cachorro volta
		thief.z = 31
		local held, near, cloth = 0, 0, 0
		local function hunt(dt)
			check()
			local slow = if thief.slow and w.now < thief.slow then D.Slow else 1
			if thief.z > 3 then
				thief.z -= 15 * slow * dt
			end
			if w.dog.State == "hold" then
				held += 1
				local row = w.find("Cao" .. label)
				local dx, _, dz = w.flat(row.at)
				near += if w.now - w.bites[#w.bites].t < 0.2 or math.abs(dx - thief.x) < 0.4 and math.abs(dz - (thief.z + D.Show.Grip[level])) < 0.4 then 1 else 0
			end
			cloth += if w.find("PanoCalca") then 1 else 0
		end
		for _ = 1, 60 * 6 do
			w.step(1 / 60)
			hunt(1 / 60)
		end
		t.check(heard(w, "DogGrowl") == 1 and w.moods[1].kind == "Bronca" and w.moods[1].sure == true, label .. ": rosnou, com o desenhinho")
		t.check(#w.bites >= 1 and heard(w, "DogBite") == #w.bites and #w.shakes == #w.bites, label .. ": mordeu, e a tela da pessoa tremeu")
		t.check(held > 30 and near == held, `{label}: pendurado na calça ({near} de {held} quadros)`)
		t.check(#w.clips == #w.bites and w.clips[1].clip == "Panic" and w.clips[1].who == "ladrao", label .. ": a pessoa joga os braços para cima")
		t.check(cloth > 20 and w.patch and w.patch.to.Name == "LowerTorso", label .. ": saiu com o pano na boca, e a cueca aparece")
		t.check(heard(w, "DogBark") >= 1, label .. ": latiu correndo")
		thief.x, thief.z = 0, 50 -- fugiu para a rua
		w.run(D.Calm + 12, check)
		t.eq(w.dog.State, "home", label .. ": voltou para casa")
		x, y, z = w.flat(w.find("Cao" .. label).at)
		t.check(math.abs(x - rx) < 0.05 and math.abs(z - rz) < 0.05, label .. ": e deitou no lugar")
		t.check(w.find("PanoCalca") == nil, label .. ": largou o pano")

		------------------------------------------------ apanha: treme, cai tonto com as estrelinhas e levanta
		thief.x, thief.z = 0, 26
		w.run(2.4, check)
		for _ = 1, 3 do
			w.hurt(math.ceil(def.Health / 3))
			w.run(0.5, check)
		end
		t.eq(w.dog.State, "down", label .. ": caiu com três")
		thief.x, thief.z = 0, 50
		w.run(1, check)
		t.check(w.plays[1] and w.plays[1].name == "Dizzy" and w.plays[1].at:GetAttribute("Knocked") == true and w.plays[1].at:FindFirstChild("Head") ~= nil, label .. ": as estrelinhas")
		t.check(heard(w, "DogWhine") >= 1, label .. ": chorou")
		w.run(D.Down + 6, check)
		t.check(w.dog.State == "home" or w.dog.State == "back", label .. ": levantou")
		clean(w, label)

		------------------------------------------------ a chegada na caixa, com a câmera do dono
		w = new({ level = 0, me = "dono" })
		w.run(0.5)
		w.press()
		t.eq(w.opened, 1, "a casinha vazia abre o painel")
		w.buy(level)
		local box, hidden, seen = 0, 0, 0
		w.run(DogBox.Length + 1.5, function()
			local row, one = w.find("CaixaPet"), w.find("Cao" .. label)
			box += if row then 1 else 0
			if one and one.at.Position.Y > 1000 then
				hidden += 1
			elseif one then
				seen += 1
			end
		end)
		t.check(box > 150 and box < 200, label .. ": a caixa ficou " .. box .. " quadros")
		t.check(hidden > 100 and seen > 100, label .. ": escondido até ela abrir")
		t.eq(heard(w, "DogBox"), 1)
		t.eq(heard(w, "DogKnock"), 3)
		t.eq(heard(w, "DogOpen"), 1)
		t.check(heard(w, "DogBark") == 5 and #w.tossed >= 10, label .. ": late feliz, e o papelão voa")
		t.check(#w.films == 1 and w.films[1].on == false and w.films[1].frames > 280, label .. ": a câmera do dono")
		x, y, z = w.flat(w.find("Cao" .. label).at)
		t.check(math.abs(x - rx) < 0.05 and math.abs(z - rz) < 0.05 and math.abs(y) < 0.2, label .. ": termina deitado em casa")

		------------------------------------------------ o carinho
		local me = w.people.dono
		me.x, me.z = 8, 24
		w.pressed()
		w.run(1.5)
		t.eq(w.dog.State, "pet", label .. ": de barriga para cima")
		t.check(#w.clips == 1 and w.clips[1].clip == "PetDog" and w.clips[1].who == "dono", label .. ": o dono ajoelha")
		local far = math.sqrt((me.x - rx) ^ 2 + (me.z - rz) ^ 2)
		t.check(far > 1.6 and far < 3.6, `{label}: do lado dele ({far})`)
		t.check((rx - me.x) * me.fx + (rz - me.z) * me.fz > far * 0.9, label .. ": e virado para ele")
		w.run(4)
		w.pressed()
		w.run(1)
		t.check(w.dog.State == "pet" and #w.clips == 2 and #w.toasts == 0, label .. ": e de novo, se ele quiser")
		w.run(4)
		w.system.OnGate(1) -- ocupado com o portão: avisa, e a pessoa não sai andando
		w.run(0.5)
		x, z = me.x, me.z
		w.pressed()
		w.run(0.5)
		t.check(#w.toasts == 1 and w.toasts[1].key == "DOG_BUSY" and me.x == x and me.z == z, label .. ": ocupado")
		clean(w, label .. " (dono)")
	end

	-- comprar o seguinte troca o boneco; perder a base tira ele da tela; longe, ele não existe
	local w = new({ level = 1, me = "dono" })
	w.run(1)
	w.buy(2)
	w.run(DogBox.Length + 1)
	t.check(w.find("CaoSalsicha") ~= nil and w.find("CaoCaramelo") == nil, "trocou de cachorro")
	w.system.OnRelease(1)
	w.run(0.2)
	t.check(#w.shown == 0 and next(w.HomeDogs.Dogs) == nil, "a base ficou livre: ele some")
	w = new({ level = 1, me = "dono" })
	w.eye = w.frame * roblox.CFrame.new(0, 10, 400)
	w.run(0.5)
	t.check(next(w.HomeDogs.Dogs) == nil, "de longe, ele não existe")
	-- a galeria também abre longe de casa: sem ver o cachorro não há o que filmar, e o painel não sai da frente à toa
	w = new({ level = 1, me = "dono" })
	w.run(0.5)
	t.eq(w.HomeDogs.Stage(), true, "perto, dá para filmar")
	w.eye = w.frame * roblox.CFrame.new(0, 10, Config.HomeGuards.Dog.Show.Full + 60)
	w.run(0.2)
	t.check(next(w.HomeDogs.Dogs) ~= nil and w.HomeDogs.Stage() == false, "da avenida ele ainda existe, mas não há cena")
	------------------------------------------------ o visual raro: abocanha o biscoito, sobe girando e cai transformado
	for look = #D.Levels + 1, #DogLook.Rigs do
		local label = DogLook.Rigs[look].Kind
		w = new({ level = 2, me = "dono" })
		w.run(1)
		t.eq(w.HomeDogs.Stage(), true, label .. ": em casa e calmo, dá para filmar")
		w.dress(look)
		local biscuit, old, fresh, both = 0, 0, 0, 0
		w.run(DogChange.Length + 0.4, function()
			local a, b, c = w.find("CaoSalsicha"), w.find("Cao" .. label), w.find("BiscoitoOuro")
			local before, after = a ~= nil and a.at.Position.Y < 1000, b ~= nil and b.at.Position.Y < 1000
			biscuit += if c and c.at.Position.Y < 1000 then 1 else 0
			old += if before then 1 else 0
			fresh += if after then 1 else 0
			both += if before and after then 1 else 0
			if before or after then
				local _, high = w.flat((if after then b else a).at)
				t.check(high > -0.3, `{label}: não entra na grama ({high})`)
			end
		end)
		t.check(biscuit > 15, label .. ": o biscoito aparece")
		t.check(old > 60 and fresh > 60 and both == 0, `{label}: some um, aparece o outro ({old}, {fresh}, {both})`)
		t.check(heard(w, "FeraCroc") == 1 and heard(w, "FeraSobe") == 1 and heard(w, "FeraNasce") == 1, label .. ": os três sons, uma vez cada")
		t.check(#w.films == 1 and w.films[1].on == false, label .. ": a câmera do dono, e volta")
		t.check(#w.templates == 1 and w.templates[1].name == "CaoVisual" and w.templates[1].at.Position.Y > w.frame.Position.Y + 1, label .. ": o lugar do efeito do dono, uma vez, no ar")
		t.check(w.find("Cao" .. label) ~= nil and w.find("CaoSalsicha") == nil and w.find("BiscoitoOuro") == nil, label .. ": termina com o novo, sozinho")
		-- daí em diante ele vive como os outros: dorme, late no portão e cai tonto
		w.run(D.Sleep + 1)
		t.eq(w.dog.State, "sleep", label .. ": dorme")
		w.system.OnGate(1)
		w.run(1)
		t.check(heard(w, "DogBark") >= 1, label .. ": late")
		w.hurt(1000)
		w.run(1)
		t.eq(w.dog.State, "down", label .. ": cai")
		w.dress(0) -- com ele tonto, sem cena: só troca
		w.run(0.1)
		t.check(w.find("CaoSalsicha") ~= nil and w.find("Cao" .. label) == nil and #w.films == 1, label .. ": de volta ao de sempre, sem cena")
		clean(w, label)
	end
	-- o biscoito chega com ele dormindo, ou no meio de um jeito dele: a cabeça levanta, não pula
	for level = 1, #D.Levels do
		local kind, look = DogLook.Rigs[level].Kind, #D.Levels + level
		for _, wait in { 1, 3.3, D.Sleep + 2 } do
			w = new({ level = level, me = "dono" })
			w.run(wait)
			local last, far, turned = nil, 0, 0
			local function watch()
				local dog = w.find("Cao" .. kind)
				if dog and dog.at.Position.Y < 1000 then
					local head = dog.at * dog.moves.Cabeca
					if last then
						far = math.max(far, (head.Position - last.Position).Magnitude)
						turned = math.max(turned, math.deg(select(2, (last:Inverse() * head):ToAxisAngle())))
					end
					last = head
				end
			end
			watch()
			w.dress(look)
			w.run(0.5, watch)
			t.check(far < 0.3 and turned < 16, `{kind}, depois de {wait} s em casa: a cabeça pulou {far} studs e {turned} graus num quadro`)
			clean(w, kind)
		end
	end
	-- com os gráficos leves, menos faíscas: faltam sempre as mesmas (Extra), para nada piscar
	for look = #D.Levels + 1, #DogLook.Rigs do
		local label, total = DogLook.Rigs[look].Kind, {}
		for i, low in { false, true } do
			w = new({ level = 2, me = "dono" })
			w.low = low
			w.run(1)
			w.dress(look)
			w.step(1 / 60)
			local born, sum, wrong = w.now, 0, 0
			w.run(DogChange.Length - 0.1, function()
				local row = DogChange.At(2, look, w.now - born)
				local want = (if row.Glow then 1 else 0) + (if row.Ring then 1 else 0)
				for _, spark in row.Sparks do
					want += if low and spark.Extra then 0 else 1
				end
				wrong += if w.drawn == want then 0 else 1
				sum += w.drawn
			end)
			t.eq(wrong, 0, `{label}: desenha as faíscas da conta (gráficos leves: {low})`)
			total[i] = sum
		end
		t.check(total[2] < 0.8 * total[1] and total[2] > 0.3 * total[1], `{label}: com os gráficos leves, umas a menos ({total[2]} de {total[1]})`)
	end
	-- um ladrão no meio da transformação: ela acaba na hora, e quem corre já é o novo
	do
		local look = #DogLook.Rigs
		w = new({ level = 1, me = "ladrao" })
		w.run(0.5)
		w.dress(look)
		w.run(1)
		t.check(#w.films == 0, "a câmera é só do dono")
		w.people.ladrao.x, w.people.ladrao.z = 0, 28
		w.run(0.5)
		t.eq(w.dog.State, "warn", "rosnou no meio")
		t.check(w.find("Cao" .. DogLook.Rigs[look].Kind) ~= nil and w.find("CaoCaramelo") == nil, "e já é o novo")
		clean(w, "ladrão no meio")
		-- e a chegada na caixa de quem já usa um visual raro
		w = new({ level = 1, me = "dono" })
		w.run(0.5)
		w.dress(look)
		w.run(DogChange.Length + 1)
		w.buy(3)
		w.run(1)
		t.check(w.find("CaixaPet") ~= nil and w.find("Cao" .. DogLook.Rigs[look].Kind) ~= nil and w.find("CaoMarombeiro") == nil, "o cachorro novo chega vestido")
		w.run(DogBox.Length)
		clean(w, "chegada vestido")
	end
	-- o corpo saiu do mapa no meio da transformação (o dono foi embora, ou o servidor o refez): a câmera volta na hora
	w = new({ level = 2, me = "dono" })
	w.run(1)
	w.dress(#DogLook.Rigs)
	w.run(1)
	t.check(#w.films == 1 and w.films[1].on, "filmando a transformação")
	w.bodies:FindFirstChild("Cao1").Parent = nil
	w.run(0.1)
	t.check(not w.films[1].on, "sem ele, a câmera volta")
	clean(w, "sumiu no meio")
	-- "menos movimento": sem a caixa e sem a câmera
	w = new({ level = 0, me = "dono" })
	w.still = true
	w.buy(1)
	w.run(1)
	t.check(#w.films == 0 and w.find("CaixaPet") == nil and w.find("CaoCaramelo") ~= nil, "menos movimento: ele já está lá")
	w.dress(#DogLook.Rigs)
	w.run(0.1)
	t.check(#w.films == 0 and w.find("BiscoitoOuro") == nil and w.find("Cao" .. DogLook.Rigs[#DogLook.Rigs].Kind) ~= nil and w.HomeDogs.Stage() == false, "e troca de visual sem a cena")
	clean(w, "fim")
end
