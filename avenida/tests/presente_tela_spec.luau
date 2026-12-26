--[[
	A entrega do presente na tela (StarterPlayerScripts/GiftScene e MalaModel de verdade, num mundo de caixas: tools/preview/telapresente): acha chão livre sem teto, põe a câmera
	onde nenhuma parede tapa, toca as doze até o fim, e devolve tudo (os controles, o corpo, a tela) uma vez só, acabe como acabar.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

return function(t)
	t.env.CFrame, t.env.Vector3 = roblox.CFrame, roblox.Vector3
	local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
	local function load(name: string): any
		return t.require("ReplicatedStorage/Shared/" .. name)
	end
	local Acts, Look, Clips = load("GiftActs"), load("GiftLook"), load("BodyClips")
	local World = luau.load(t.readFile("avenida/tools/preview/telapresente.luau"), { debugName = "telapresente" })()
	local B = Acts.Beats(1)
	local FLAT = Vector3.new(1, 0, 1)

	local function field(spec: any?): any -- um gramado grande, com ela no meio olhando para -Z
		local w = World(t.readFile, load, spec)
		w.box({ 0, -0.5, 0 }, { 200, 1, 200 })
		return w
	end
	local function clean(w: any, label: string)
		t.eq(#w.warns, 0, label .. ": " .. tostring(w.warns[1]))
	end
	-- acabou: nada ficou para trás
	local function free(w: any, label: string, times: number)
		clean(w, label)
		t.eq(w.done, times, label .. ": o done, uma vez")
		t.eq(w.stage(), nil, label .. ": as peças saíram do mapa")
		t.eq(w.Scene.Busy(), false, label .. ": livre para outra")
		t.check(w.controls and w.gui.TouchControlsEnabled and w.prompts.Enabled, label .. ": os controles voltaram")
		t.check(w.me.Humanoid.AutoRotate, label .. ": o corpo volta a virar sozinho")
	end
	local function heard(w: any, name: string): { any }
		local out = {}
		for _, s in w.sounds do
			if s.name == name then
				table.insert(out, s)
			end
		end
		return out
	end

	-- no campo aberto: a cena inteira ------------------------------------------------------------------------------------------
	do
		local w = field()
		t.check(w.play(12, { { kind = "Decoder", id = "Raro", amount = 1 }, { kind = "Parts", amount = 10 } }), "no campo aberto ela passa")
		t.check(w.Scene.Busy() and w.stage() ~= nil and not w.controls and not w.me.Humanoid.AutoRotate, "os controles esperam")
		t.eq(w.play(1), false, "uma de cada vez")
		t.eq(w.film.extra.keep.AvenidaCinema, true, "as outras telas do jogo saem da frente")
		local seen, last, widest = {}, nil, 0
		local prize = w.stage().GiftHost.GiftPrize
		t.eq(#prize:GetChildren(), 3, "os dois desenhos, e a quantidade só de quem veio mais de um")
		t.eq(prize:FindFirstChild("Amount").Text, "+10", "a quantidade")
		local shown = false
		while w.film do
			w.step(1 / 60)
			local at = w.now - w.began
			if w.film then
				if last then
					widest = math.max(widest, (w.eye.Position - last).Magnitude)
				end
				last = w.eye.Position
				t.check(w.lens >= 40 and w.lens <= 95, "a lente")
				if prize.Enabled then
					shown = true
					t.check(at >= B.Prize - 0.05 and at <= B.Catch + 0.05, "o prêmio só na hora dele")
					seen.wide = math.max(seen.wide or 0, prize.Size.X.Scale)
				end
			end
		end
		t.check(shown and seen.wide > 4, "o prêmio aparece grande: " .. tostring(seen.wide))
		t.check(widest < 1.1, "a câmera anda sem pular: " .. widest)
		local seconds = w.now - w.began
		t.check(seconds > Acts.Length(12) - 0.05 and seconds < Acts.Length(12) + 0.1, "dura o tempo dela: " .. seconds)
		free(w, "campo", 1)
		w.run(5)
		t.eq(w.done, 1, "o vigia não chama de novo")
		-- a pessoa ficou onde estava, virada para onde o pacote caiu
		local face, spot = w.me.Root.CFrame.LookVector, w.puffs[1].at.Position * FLAT
		t.check((w.me.Root.Position - Vector3.new(0, 3, 0)).Magnitude < 0.01, "ela não sai do lugar")
		t.check((spot - Vector3.new(0, 0, -6)).Magnitude < 1.5 and face:Dot(Vector3.new(0, 0, -1)) > 0.99, "o pacote cai na frente dela")
		-- os sons, os clipes e a poeira, na ordem e na hora
		local order, clips = {}, {}
		for _, s in w.sounds do
			table.insert(order, s.name)
		end
		for _, c in w.clips do
			table.insert(clips, c.clip)
			t.check(Clips.Get(c.clip) ~= nil, "o clipe existe: " .. c.clip)
		end
		t.eq(table.concat(order, " "), "GiftAsas GiftPru GiftAsas GiftPum GiftPru GiftPum GiftPremio GiftPru GiftAsas", "os sons, na ordem (na dourada ele só grita depois da carona)")
		t.eq(table.concat(clips, " "), "GiftSee GiftStart GiftBack CheerPunch", "o corpo dela")
		t.eq(#w.stopped, 0, "no fim ela acaba de comemorar")
		local pum = heard(w, "GiftPum")
		t.check(math.abs(pum[1].t - B.Thud) < 0.03 and pum[1].speed < 0.8 and math.abs(pum[2].t - B.Burst) < 0.03, "a batida grave e o estouro, na hora")
		t.eq(#w.puffs, 11, "a poeira em roda, a do estouro, o brilho e a nuvem do fim")
		local left = Acts.Length(12) - w.puffs[11].t
		t.check(left > 0.08 and left < 0.17, "a nuvem do fim nasce com a embalagem ainda encolhendo dentro dela: " .. left)
		t.eq(#w.templates, 1, "o efeito do dono é procurado uma vez")
		t.eq(w.templates[1].name, "PresenteEstouro", "com o nome combinado")
		t.check(math.abs(w.templates[1].at.Position.Y - Look.Packs[12].Mouth[2]) < 0.01 and w.templates[1].seconds == 1.5, "na boca da embalagem")
		-- saiu andando: a festa para
		w.me.Humanoid.MoveDirection = Vector3.new(1, 0, 0)
		t.eq(#w.stopped, 0, "depois de um segundo ninguém mais espera ela andar")
	end
	do
		local w = field()
		w.play(3)
		while w.film do
			w.step(1 / 60)
		end
		w.me.Humanoid.MoveDirection = Vector3.new(1, 0, 0)
		t.eq(w.stopped[1], "CheerPunch", "saiu andando no fim: a festa para")
	end

	-- as doze, de uma ponta à outra, com e sem gráficos leves, e o desenho é o das contas -------------------------------------------
	local function corner(size, x, y, z)
		return Vector3.new(size.X * x / 2, size.Y * y / 2, size.Z * z / 2)
	end
	for n, look in Look.Packs do
		for _, low in { false, true } do
			local w = field()
			w.low = low
			local rest = {}
			for i, p in Look.Get(look.Name) do
				rest[i] = p
			end
			t.check(w.play(n), look.Name .. " passa")
			local stage = w.stage()
			local model = stage:FindFirstChild(look.Name)
			local parts = model:GetChildren()
			t.eq(#parts, #rest, look.Name .. ": as peças dela")
			local frame = stage.GiftHost.CFrame
			local worst, sunk, step = 0, 0, 1 / 40
			while w.film do
				w.step(step)
				local at = w.now - w.began
				if w.film and w.stage() then
					local pack = Acts.At(n, at, Acts.Stages[1]).Pack
					for i, part in parts do
						local p = rest[i]
						local label, size, middle = p.Label, Vector3.new(p.Size[1], p.Size[2], p.Size[3]), Vector3.new(p.At[1], p.At[2], p.At[3])
						local move, k, joint = pack.Frames[label], pack.Stretch[label] or Vector3.one, look.Joints[label]
						if move == false then
							t.check(part.CFrame.Position.Y > 1000, look.Name .. ": " .. label .. " escondida")
						elseif p.Turn[1] == 0 and p.Turn[2] == 0 and p.Turn[3] == 0 then
							-- cada canto da peça onde a conta diz: estica pela junta, gira, amassa pelo chão (a peça girada amassa pelo lado: aí só o meio dela)
							local whole, turned = pack.Scale, move and (move:VectorToWorldSpace(Vector3.yAxis) - Vector3.yAxis).Magnitude > 0.01
							for _, c in { { 0, 0, 0 }, { 1, 1, 1 }, { -1, 1, 1 }, { 1, -1, 1 }, { 1, 1, -1 } } do
								if not turned or c[1] == 0 then
									local v = middle + corner(size, c[1], c[2], c[3])
									if joint then
										local j = Vector3.new(joint[1], joint[2], joint[3])
										v = j + (v - j) * k
									end
									v = if move then move * v else v
									local want = frame * pack.At * (v * whole)
									worst = math.max(worst, (part.CFrame * corner(part.Size, c[1], c[2], c[3]) - want).Magnitude)
								end
							end
							t.check(math.min(part.Size.X, part.Size.Y, part.Size.Z) > 0, look.Name .. ": nenhuma peça some de tão fina")
						end
						if move ~= false then
							sunk = math.min(sunk, part.CFrame.Position.Y)
						end
					end
				end
			end
			t.check(worst < 0.08, string.format("%s: as peças estão onde a conta diz (%.3f)", look.Name, worst))
			t.check(sunk > -0.05, look.Name .. ": nada afunda no chão: " .. sunk)
			free(w, look.Name, 1)
		end
	end

	-- quando não dá: false, e nada acontece ----------------------------------------------------------------------------------------
	local function refuses(label: string, set: (any) -> ())
		local w = field()
		set(w)
		t.eq(w.play(12), false, label .. ": não passa")
		t.check(w.stage() == nil and w.film == nil and w.done == 0 and w.controls and #w.sounds == 0, label .. ": e nada acontece")
		clean(w, label)
	end
	refuses("menos movimento", function(w) w.still = true end)
	refuses("sem calma", function(w) w.calm = false end)
	refuses("outra cena na tela", function(w) w.refuse = true end)
	refuses("jogando com as mãos", function(w) w.me.Player:SetAttribute("HandsBusy", true) end)
	refuses("na esteira", function(w) w.me.Player:SetAttribute("Treading", true) end)
	for _, key in { "Knocked", "Hidden", "Skate", "Zipline", "Wheel", "Parasol" } do
		refuses(key, function(w) w.me.Character:SetAttribute(key, true) end)
	end
	refuses("sentada", function(w) w.me.Humanoid.SeatPart = w.me.Root end)
	refuses("no ar", function(w) w.me.Humanoid.FloorMaterial = roblox.Enum.Material.Air end)
	refuses("presa em outra cena", function(w) w.me.Root.Anchored = true end)
	refuses("debaixo de um teto", function(w) w.box({ 0, 12, 0 }, { 60, 1, 60 }) end)
	refuses("num quarto sem teto", function(w)
		for i = 0, 3 do
			local a = math.rad(90 * i)
			w.box({ 5 * math.sin(a), 6, 5 * math.cos(a) }, { 11, 12, 0.4 }, { yaw = 90 * i })
		end
	end)
	refuses("num píer estreito", function(w)
		w.solids = {}
		w.box({ 0, -0.5, 0 }, { 5, 1, 5 })
	end)
	refuses("na beira d'água", function(w)
		w.solids = {}
		w.box({ 0, -0.5, 0 }, { 5, 1, 5 })
		w.box({ 0, -0.6, 0 }, { 200, 1, 200 }, { water = true })
	end)
	t.eq(field().play(13), false, "não existe a embalagem 13")

	-- o lugar: desvia do que tapa ------------------------------------------------------------------------------------------------
	-- onde o pacote caiu, e a menor folga entre a linha da câmera e as caixas em toda a cena
	local function watch(w: any, n: number, label: string): any
		t.check(w.play(n), label .. ": passa")
		local frame = w.stage().GiftHost.CFrame
		local hidden = 0
		while w.film do
			w.step(1 / 30)
			if w.film then
				local at, eye = w.now - w.began, w.eye.Position
				local goal = frame * Vector3.new(0, 1, 0)
				if at > B.Thud and w.shoot(goal, eye - goal, 0.2, { Skip = {} }) then
					hidden += 1
				end
			end
		end
		t.eq(hidden, 0, label .. ": nada na frente da câmera")
		t.check(math.abs((frame.Position * FLAT).Magnitude - 6) < 0.01, label .. ": o pacote a seis passos dela")
		t.check(w.me.Root.CFrame.LookVector:Dot((frame.Position * FLAT).Unit) > 0.999, label .. ": ela se vira para ele")
		free(w, label, 1)
		return frame
	end
	local AHEAD = Vector3.new(0, 0, -6) -- onde ele cai quando nada atrapalha
	do
		local w = field()
		w.box({ 0, 4, -5 }, { 6, 8, 0.6 }) -- um muro em cima do lugar
		t.check((watch(w, 12, "muro na frente").Position - AHEAD).Magnitude > 2, "o pacote cai para outro lado")
		w = field()
		w.box({ 0, 0.9, -3 }, { 1.2, 1.8, 0.5 }) -- uma lixeira entre ela e o lugar
		t.check((watch(w, 12, "lixeira no meio").Position - AHEAD).Magnitude > 2, "nada entre ela e o pacote")
	end
	do
		local w = field()
		w.box({ 0.9, 0.45, -6.9 }, { 0.5, 0.9, 0.5 }) -- um hidrante baixinho, bem do lado do lugar
		t.check((watch(w, 3, "hidrante").Position - AHEAD).Magnitude > 1, "o pacote não cai encostado no hidrante")
	end
	do
		local w = field()
		w.solids = {}
		w.box({ 0, -0.5, 0 }, { 14, 1, 2.2 }) -- uma tábua estreita na frente, larga dos lados
		w.box({ 0, -0.5, -6 }, { 2.2, 1, 12 })
		w.box({ -6, -0.5, 0 }, { 5, 1, 6 })
		t.check(watch(w, 6, "tábua").Position.X < -5, "nem metade fora da beirada")
	end
	for _, side in { 1, -1 } do
		local w = field()
		w.box({ side * 4, 6, 0 }, { 0.6, 12, 80 }) -- a parede da casa de um lado: a câmera vai para o outro
		local frame = watch(w, 7, "parede do lado " .. side)
		t.check(frame ~= nil, "achou lugar")
	end
	do
		local w = field()
		w.box({ 0, 12, -14 }, { 60, 1, 24 }) -- um telhado na frente (de z = -2 para lá): ela se vira
		local frame = watch(w, 4, "telhado na frente")
		t.check(frame.Position.Z > -0.5, "o pacote cai fora do telhado: " .. frame.Position.Z)
	end
	do
		local w = field()
		w.box({ 0, 1, -6 }, { 1, 2, 1 }, { hidden = true }) -- a caixa invisível de um banco: segura
		local frame = watch(w, 5, "banco na frente")
		t.check((frame.Position - AHEAD).Magnitude > 2, "o pacote não cai em cima do banco")
	end
	do
		local w = field()
		w.box({ 0, 5, -6 }, { 30, 10, 30 }, { ghost = true }) -- uma zona que ninguém vê
		local frame = watch(w, 9, "zona invisível")
		t.check((frame.Position - AHEAD).Magnitude < 0.01, "a zona não atrapalha")
	end
	do
		local w = field()
		w.box({ 0, 0.25, -10 }, { 40, 0.5, 12 }) -- a calçada, meio passo mais alta
		local frame = watch(w, 1, "calçada")
		t.check(math.abs(frame.Position.Y - 0.5) < 0.01, "o pacote fica em cima da calçada: " .. frame.Position.Y)
	end
	do
		local w = field()
		w.casts = 0
		for i = 0, 3 do
			w.box({ 20 * math.sin(math.rad(90 * i)), 0, 20 * math.cos(math.rad(90 * i)) }, { 41, 30, 0.4 }, { yaw = 90 * i })
		end
		watch(w, 10, "quintal com muro")
		t.check(w.casts < 900, "procura sem gastar demais: " .. w.casts)
	end

	-- no meio de paredes sorteadas: a câmera e o pombo não encostam em nenhuma, da chegada à passada torta lá atrás. Sem espaço para a passada, ela não acontece --
	do
		local dice = 11
		local function luck(from: number, to: number): number
			dice = (dice * 16807) % 2147483647
			return from + (to - from) * dice / 2147483647
		end
		local function off(one: any, at: any): number -- a distância até a caixa
			local p, h = one.back * at, one.half
			return (p - Vector3.new(math.clamp(p.X, -h.X, h.X), math.clamp(p.Y, -h.Y, h.Y), math.clamp(p.Z, -h.Z, h.Z))).Magnitude
		end
		local played, passed, wings = 0, 0, 0
		for i = 1, 70 do
			local w, n = field(), i % #Look.Packs + 1
			for _ = 1, 5 do
				local turn, far, high = luck(0, 2 * math.pi), luck(9, 21), luck(4, 20)
				w.box({ far * math.cos(turn), high / 2, far * math.sin(turn) }, { luck(1, 9), high, luck(1, 9) }, { yaw = luck(0, 360) })
			end
			if w.play(n) then
				local beats, late, bird, lens = Acts.Beats(n), false, 9, 9
				played += 1
				while w.film do
					w.step(1 / 20)
					local stage = w.stage()
					local model = stage and stage:FindFirstChild(Look.Bird.Name)
					local at = model and model:FindFirstChild("Corpo").Position
					if w.film and at and at.Y < 1000 then
						late = late or w.now - w.began > beats.Pass + 0.2 -- (na dourada ele é jogado até o Pass e pouco)
						for k = 2, #w.solids do -- (a primeira é o gramado)
							bird, lens = math.min(bird, off(w.solids[k], at)), math.min(lens, off(w.solids[k], w.eye.Position))
						end
					end
				end
				t.check(bird > 0.8, `paredes {i}: o pombo passa a {bird} de uma delas`)
				t.check(lens > 0.3, `paredes {i}: a câmera passa a {lens} de uma delas`)
				passed += if late then 1 else 0
				wings += if (#heard(w, "GiftAsas") == 3) == late then 0 else 1
				free(w, "paredes " .. i, 1)
			end
		end
		t.check(played > 45 and passed > 20 and passed < played, `cabe quase sempre, e às vezes sem a passada ({played}, {passed})`)
		t.eq(wings, 0, "sem a passada, sem o som das asas dela")
	end

	-- cortada no meio: tudo volta na hora, com um done só ------------------------------------------------------------------------------
	local function cut(label: string, set: (any) -> (), at: number?)
		local w = field()
		w.play(12)
		w.run(at or 2)
		t.check(w.film ~= nil, label .. ": estava passando")
		local clouds = #w.puffs
		set(w)
		w.step(1 / 30)
		t.eq(#w.puffs, clouds + 1, label .. ": a embalagem some numa nuvem")
		t.eq(w.film, nil, label .. ": acabou na hora")
		free(w, label, 1)
		t.check(#w.stopped == 1, label .. ": o corpo é dela de novo")
		w.run(9)
		t.eq(w.done, 1, label .. ": um done só")
	end
	cut("perseguida", function(w) w.me.Player:SetAttribute("Chased", true) end)
	cut("a corrida começou", function(w) w.me.Player:SetAttribute("Racing", true) end)
	cut("entrou em casa", function(w) w.me.Player:SetAttribute("HomeIn", 3) end)
	cut("caiu", function(w) w.me.Character:SetAttribute("Knocked", true) end)
	cut("pegou o malote", function(w) w.me.Character:SetAttribute("Carrying", 2) end, 3.4)
	cut("o alarme tocou", function(w) w.alarm = true end)
	cut("morreu", function(w) w.me.Humanoid.Health = 0 end)
	cut("trocou de boneco", function(w) w.me.Player.Character = nil end)
	cut("levada embora", function(w) w.me.Root.CFrame = CFrame.new(30, 3, 0) end)
	cut("pulou", function(w) w.skip() end)
	do -- a tela travou: o vigia solta
		local w = field()
		w.play(2)
		w.run(1)
		w.film.advance = function() end
		w.run(9)
		free(w, "vigia", 1)
		w.film = nil
	end
	do -- um erro no meio vira aviso, e solta
		local w = field()
		w.play(2)
		w.run(1)
		local at = w.film.advance
		w.stage().GiftHost.Parent = nil
		local pack = w.stage():FindFirstChild("PacSapato")
		pack:Destroy()
		at()
		w.run(9)
		t.eq(w.done, 1, "com as peças fora do lugar o done ainda vem uma vez")
	end

	-- a máquina engasgada: nada se perde ------------------------------------------------------------------------------------------------
	do
		local w = field()
		w.play(6)
		for _ = 1, 400 do
			if w.film then
				w.step(0.4)
			end
		end
		free(w, "engasgada", 1)
		t.check(#w.clips >= 1, "o vigia não deixa ela presa")
		w = field()
		w.play(6)
		while w.film do
			w.step(0.1)
		end
		t.eq(#w.sounds, 9, "aos trancos, todos os sons tocam")
		t.eq(#w.clips, 4, "e o corpo faz tudo")
		w = field()
		w.play(6)
		w.run(2.9)
		w.step(1.5) -- um engasgo só, bem em cima do estouro
		t.eq(w.stage().GiftHost.GiftPrize.Enabled, false, "a cena não pula por cima do estouro")
		w.run(6)
		free(w, "um engasgo", 1)
	end

	-- o efeito do dono no lugar do nosso estouro -------------------------------------------------------------------------------------------
	do
		local function count(owner: boolean): (number, number, number)
			local w = field()
			w.owner = owner
			w.play(12)
			local most, beams = 0, 0
			while w.film do
				w.step(1 / 30)
				local at = w.now - w.began
				if w.film and at > B.Burst + 0.1 and at < B.Prize - 0.1 then
					local n = 0
					for _, part in w.stage():GetChildren() do
						n += if part.Name == "MalaBit" and part.CFrame.Position.Y < 1000 then 1 else 0
					end
					most = math.max(most, n)
					for _, d in w.stage():GetDescendants() do
						beams += if d:IsA("Beam") and d.Enabled then 1 else 0
					end
				end
			end
			free(w, "efeito do dono", 1)
			return most, beams, #w.puffs
		end
		local ours, light, dust = count(false)
		local theirs, dark, less = count(true)
		t.check(ours > 30 and light > 0, "sem ele, o nosso papel picado e a coluna de luz: " .. ours)
		t.check(theirs < 13 and dark == 0, "com ele, só as penas: " .. theirs)
		t.eq(less, dust - 1, "e a nossa nuvem do estouro não sai")
	end

	-- quem está em volta, e quem joga em primeira pessoa --------------------------------------------------------------------------------------
	do
		local w = field()
		local close, far = w.person("perto", 0.5, -7), w.person("longe", 60, 60)
		for _, part in w.me.Character:GetChildren() do
			if part:IsA("BasePart") then
				part.LocalTransparencyModifier = 1
			end
		end
		w.play(8)
		w.run(1)
		t.eq(close.Character.Head.LocalTransparencyModifier, 1, "quem está em cima do pacote some")
		t.eq(far.Character.Head.LocalTransparencyModifier, 0, "quem está longe, não")
		t.eq(w.me.Character.Head.LocalTransparencyModifier, 0, "ela aparece, mesmo em primeira pessoa")
		w.skip()
		t.eq(close.Character.Head.LocalTransparencyModifier, 0, "e no fim ele volta")
		free(w, "gente em volta", 1)
	end

	-- o prêmio sem desenho no jogo, e o que a tela não conhece ----------------------------------------------------------------------------------
	do
		local w = field()
		t.check(w.play(6, { { kind = "Banana", amount = 2 }, { kind = "Marte", amount = 1 } }), "sem desenho ela passa do mesmo jeito")
		t.eq(w.stage().GiftHost:FindFirstChild("GiftPrize"), nil, "e não põe nada no lugar")
		w.run(6)
		free(w, "sem desenho", 1)
		w = field()
		t.check(w.play(6, nil) and w.stage() ~= nil, "sem lista também")
		w = field()
		w.play(1, { { kind = "Money", amount = 1573 } })
		local plate = w.stage().GiftHost.GiftPrize
		t.eq(plate:FindFirstChild("Amount").Text, "$1573", "o dinheiro")
		t.eq(plate:FindFirstChild("Picture").Image, "rbxassetid://1", "o malote")
	end

	-- com o modelo de verdade no jogo: o vidro vira a fumaça que deixa ver, e a corda some ------------------------------------------------------------
	do
		local w = field({ models = { PacSapato = {
			{ "Corpo_12A79E", { 0, 0.5, 0 }, { 2, 1, 1.4 } }, { "Tampa_FF7A2F", { 0, 1.1, 0 }, { 2.1, 0.3, 1.5 } }, { "Corda_EBCF8E", { 0, 1.5, 0 }, { 0.3, 0.8, 0.3 } },
			{ "Dentro_A6E34B_Glass", { 0, 1.5, 0 }, { 1, 1, 0.4 } },
		} } })
		w.play(2)
		local kids = w.stage():FindFirstChild("PacSapato"):GetChildren()
		t.check(kids[4].Transparency > 0.3 and kids[4].Material == roblox.Enum.Material.SmoothPlastic, "a fumaça deixa ver")
		t.eq(kids[3].Transparency, 0, "a corda segura o pacote")
		w.run(2.2)
		t.eq(kids[3].Transparency, 1, "e some depois que ele cai")
		t.check(kids[4].CFrame.Position.Y > 1000, "a piada escondida")
		w.run(1.2)
		t.check(kids[4].CFrame.Position.Y < 5, "e aparece no estouro")
		w.run(3)
		free(w, "modelo", 1)
	end
end
