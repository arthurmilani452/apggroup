--[[
	O GATO DA MÁQUINA na tela (StarterPlayerScripts/TapFX de verdade, com o MalaModel, o DisputeLook, o TapRules e o TapActs: tools/preview/teladisputa): o fio sai da
	caixinha, acompanha o piso e entra na parede do ladrão sem buraco; o gatinho espia, tem medo de quem pode arrancar o fio, foge até o bueiro e morde a máquina dentro
	da casa. Quem entra acha tudo pronto e quieto, e quando acaba não sobra nada. Nenhuma linha da tela falha.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

return function(t)
	local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
	t.env.CFrame, t.env.Vector3 = CFrame, Vector3
	local function load(name: string): any
		return t.require("ReplicatedStorage/Shared/" .. name)
	end
	local Config, Look, Rules, Acts = load("Config"), load("DisputeLook"), load("TapRules"), load("TapActs")
	local C, L = Config.Tap, Config.TapLook
	local W = C.Wire
	local make = luau.load(t.readFile("avenida/tools/preview/teladisputa.luau"), { debugName = "teladisputa" })()
	local function new(spec: any?): any
		return make(t.readFile, load, "TapFX", spec)
	end
	local function near(a: number, b: number, far: number, label: string?)
		t.check(math.abs(a - b) <= far, `{label or "perto"}: esperado {b}, veio {a}`)
	end
	local function clean(w: any, label: string)
		t.eq(#w.warns, 0, label .. ": " .. tostring(w.warns[1]))
	end
	-- os gatos ligados, como o servidor escreve; ago = há quantos segundos cada um entrou
	local function tap(w: any, plot: number, from: number, ago: number?): any
		local at = w.UTC + w.now - (ago or 0)
		return { Plot = plot, From = from, At = at, Until = at + C.Last }
	end
	local function show(w: any, list: { any })
		w.dispute:SetAttribute("Taps", Rules.Encode(list))
	end
	local function ended(w: any, plot: number, from: number, how: string)
		w.Screen.Ended({ plot = plot, from = from, how = how })
	end
	-- o quadro e o tamanho de um modelo, pela primeira peça daquele rótulo (com a junta dele, se ela mexeu)
	local function frame(model: any, name: string, label: string): (any, any)
		for _, piece in Look.Get(name) do
			if piece.Label == label then
				local part = model:FindFirstChild(label)
				if not part then
					return nil, nil
				end
				local k = part.Size.Y / piece.Size[2]
				local rest = CFrame.new(piece.At[1] * k, piece.At[2] * k, piece.At[3] * k) * CFrame.Angles(math.rad(piece.Turn[1]), math.rad(piece.Turn[2]), math.rad(piece.Turn[3]))
				return part.CFrame * rest:Inverse(), k
			end
		end
		return nil, nil
	end
	local function parts(w: any): number
		local n = 0
		for _, one in w.effects:GetDescendants() do
			n += if one:IsA("BasePart") then 1 else 0
		end
		return n
	end
	local function ends(part: any): (any, any)
		local half = part.CFrame.RightVector * ((part.Size.X - W.Radius * 0.5) / 2)
		return part.CFrame.Position - half, part.CFrame.Position + half
	end
	-- os pedaços do fio que aparecem, na ordem do dinheiro
	local function wire(w: any): { any }
		local out = {}
		local folder = w.find("FioGato")[1]
		for _, part in if folder then folder:GetChildren() else {} do
			if part.Name == "Fio" and part.Transparency < 1 then
				table.insert(out, part)
			end
		end
		return out
	end
	-- a bolinha em cada emenda que dobra: as que aparecem
	local function knees(w: any): { any }
		local out = {}
		local folder = w.find("FioGato")[1]
		for _, part in if folder then folder:GetChildren() else {} do
			if part.Name == "Dobra" and part.Transparency < 1 then
				table.insert(out, part)
			end
		end
		return out
	end
	local function length(w: any): number
		local size = 0
		for _, part in wire(w) do
			size += part.Size.X - W.Radius * 0.5
		end
		return size
	end
	local function plot(w: any, n: number): any
		return w.plot(n).Anchors.CFrame
	end
	local function boxAt(w: any, n: number, level: number): any
		return plot(w, n) * CFrame.new(C.Box[level][1], C.Box[level][2], -2) * CFrame.Angles(0, math.pi, 0)
	end
	local LEVELS = { 1, 2, 3, 4, 2, 3, 4 }
	-- alguém olhando para a caixinha da casa n
	local function watch(w: any, n: number, away: number?)
		local at = (plot(w, n) * CFrame.new(0, 6, away or 20)).Position
		w.eye = CFrame.lookAt(at, (plot(w, n) * CFrame.new(-5, 5, -2)).Position)
	end

	------------------------------------------------ quem entra acha tudo pronto (o caminho entre todos os pares de casas é do tap_spec)
	for from = 1, 7 do
		for to = 1, 7 do
			if from ~= to and (from + 2 * to) % 5 == 0 then
				local label = from .. " para " .. to
				local w = new()
				watch(w, from)
				show(w, { tap(w, from, to, 60) })
				w.start()
				w.run(0.2)
				local box, paw = w.find("CaixaGato")[1], w.find("PataGato")[1]
				local face = w.find("GatoMaquina")[1]
				t.check(box ~= nil and paw ~= nil and face ~= nil, label .. ": a caixinha, o gatinho e a patinha")
				local at, k = frame(box, "CaixaGato", "Caixa")
				local want = boxAt(w, from, LEVELS[from])
				t.check((at.Position - want.Position).Magnitude < 0.01 and at.LookVector:Dot(want.LookVector) > 0.999, label .. ": a caixinha na parede, virada para a rua")
				near(k, 1, 0.001, label .. ": do tamanho certo")
				t.check(face:FindFirstChild("Corpo") == nil and face:FindFirstChild("Cabeca") ~= nil, label .. ": na caixinha, só a cara dele")
				local head, hk = frame(face, "GatoMaquina", "Cabeca")
				near(hk, L.HeadScale, 0.001, label .. ": a cara cabe no buraco")
				t.check((head * Vector3.new(0, 1.5 * hk, -0.66 * hk) - (want * Vector3.new(0, L.HoleUp, -0.4))).Magnitude < 0.8, label .. ": a cara está no buraco")
				local hole = frame(paw, "PataGato", "Pata") * Vector3.new(0, -0.2, 0)
				local list = wire(w)
				t.check(#list > 20 and #list <= 130, label .. ": o fio em " .. #list .. " pedaços")
				local first, last = ends(list[1]), select(2, ends(list[#list]))
				t.check((first - want * Vector3.new(1.16, -0.5, -0.35)).Magnitude < 0.5, `{label}: o fio sai da bucha da caixinha ({first - want * Vector3.new(1.16, -0.5, -0.35)})`)
				t.check((last - hole).Magnitude < 0.6, `{label}: e entra na patinha ({last - hole})`)
				local before = nil
				for i, part in list do
					local a, b = ends(part)
					if before then
						t.check((a - before).Magnitude < 0.02, `{label}: sem buraco no pedaço {i} ({(a - before).Magnitude})`)
					end
					before = b
					local home, thief = plot(w, from):PointToObjectSpace(b), plot(w, to):PointToObjectSpace(b)
					if home.Z > 0 and thief.Z > 0 then
						local high = b.Y - W.Radius - w.floor(b.X, b.Z)
						t.check(high > -0.09 and high < 0.2, `{label}: rente ao chão no pedaço {i} ({high})`)
					end
					t.check(part.CanCollide == false and part.CanTouch ~= true and part.CastShadow ~= true, label .. ": o fio não atrapalha ninguém")
				end
				t.eq(#w.sounds + #w.puffs + #w.templates, 0, label .. ": quieto: já estava ali")
				clean(w, label)
			end
		end
	end

	------------------------------------------------ um gato novo: a caixinha salta, o fio corre até a casa do ladrão e o dinheiro começa a andar
	local function fresh(spec: any?, before: ((any) -> ())?): any
		local w = new(spec)
		watch(w, 2)
		show(w, {})
		w.start()
		w.run(0.5)
		if before then
			before(w)
		end
		show(w, { tap(w, 2, 5) })
		return w
	end
	local w = fresh()
	w.run(1 / 60)
	t.eq(w.heard("DogBite") + w.heard("TapBite"), 1, "um estalo só")
	t.eq(#w.puffs, 1, "uma faísca só")
	t.check(select(2, frame(w.find("CaixaGato")[1], "CaixaGato", "Caixa")) < 0.7, "a caixinha nasce pequena")
	local long, grew = 0, 0
	local arrived = nil
	w.run(L.Grow - 0.05, function()
		local now = length(w)
		t.check(now >= long - 0.01, "o fio só cresce")
		grew = math.max(grew, now - long)
		long = now
		arrived = arrived or w.find("PataGato")[1]:FindFirstChild("Pata").CFrame.Position.Y < 1000
	end)
	t.check(not arrived, "a patinha espera o fio chegar")
	local whole = Rules.Route({ X = plot(w, 2).Position.X, Z = plot(w, 2).Position.Z, Fx = -plot(w, 2).LookVector.X, Fz = -plot(w, 2).LookVector.Z },
		{ X = plot(w, 5).Position.X, Z = plot(w, 5).Position.Z, Fx = -plot(w, 5).LookVector.X, Fz = -plot(w, 5).LookVector.Z }, 2, 2)
	t.check(grew < whole.Length / L.Grow * 1.6 / 60 + 1, "sem dar pulo: " .. grew)
	w.eye = CFrame.lookAt((plot(w, 5) * CFrame.new(0, 6, 20)).Position, plot(w, 5).Position)
	w.run(0.6)
	near(length(w), whole.Length, 1.5, "o fio inteiro")
	local tubes, balls = wire(w), knees(w)
	local bent = 0
	for i = 2, #tubes do
		local _, stop = ends(tubes[i - 1])
		local start = ends(tubes[i])
		near((stop - start).Magnitude, 0, 0.02, "um pedaço começa onde o outro acaba")
		if math.deg(math.acos(math.clamp(tubes[i - 1].CFrame.RightVector:Dot(tubes[i].CFrame.RightVector), -1, 1))) > W.Knee + 0.5 then
			bent += 1
			local found = false
			for _, ball in balls do
				found = found or ((ball.CFrame.Position - start).Magnitude < 0.03 and ball.Size.X >= 2 * W.Radius and ball.Size.X < 2.15 * W.Radius)
			end
			t.check(found, "dobrou, tem bolinha na emenda: sem quina aberta")
		end
	end
	t.check(bent >= 6 and #balls >= bent and #balls < 40, `as dobras: {bent} de {#balls}`)
	t.check(select(2, frame(w.find("PataGato")[1], "PataGato", "Pata")) > 0.95, "a patinha apareceu na parede do ladrão")
	t.eq(#w.puffs, 2, "e o dinheiro chegou com um brilho")

	-- as notinhas: andam da vítima para o ladrão, sem pulo, dentro do fio, e só começam a entrar depois que ele chegou
	local function notes(world: any): { any }
		local out = {}
		for _, model in world.find("NotaFio") do
			local at, k = frame(model, "NotaFio", "Nota")
			if at.Position.Y < 1000 and k > 0.02 then
				table.insert(out, { At = at, K = k, Model = model })
			end
		end
		return out
	end
	t.check(#notes(w) <= 1, "no começo ainda não há dinheiro no fio: " .. #notes(w))
	w.eye = CFrame.new(0, 60, 0)
	w.run(whole.Length / L.Notes[2] + 1)
	local many = notes(w)
	t.check(#many >= 6 and #many <= math.ceil(whole.Length / L.Notes[1]), "as notinhas no fio: " .. #many)
	local old: { [any]: any } = {}
	local function gap(p: any): number -- a distância até o fio
		local best = math.huge
		for _, part in wire(w) do
			local a, b = ends(part)
			local way = b - a
			local u = math.clamp((p - a):Dot(way) / way:Dot(way), 0, 1)
			best = math.min(best, (a + way * u - p).Magnitude)
		end
		return best
	end
	local moved = 0
	w.run(1.5, function()
		for _, note in notes(w) do
			local was = old[note.Model]
			if was then
				local step = note.At.Position - was.Position
				if step.Magnitude < 5 then -- a que chegou recomeça na outra ponta
					t.check(step.Magnitude < L.Notes[2] / 60 * 1.3, "a notinha não pula: " .. step.Magnitude)
					t.check(step:Dot(note.At.LookVector) > 0, "e anda para onde está virada")
					moved += step.Magnitude
				end
			end
			old[note.Model] = note.At
		end
	end)
	t.check(moved > 100, "elas andam")
	for _, note in notes(w) do
		t.check(gap(note.At.Position) < 0.12, "dentro do fio: " .. gap(note.At.Position))
		t.check(note.At.UpVector.Y > 0.6 or w.floor(note.At.X, note.At.Z) < 0.21, "de pé")
	end
	clean(w, "um gato novo")

	------------------------------------------------ na caixinha: espia, tem medo de quem pode arrancar o fio, e grita quando puxam
	local function out(world: any): number -- quanto a cara está para fora do buraco
		local head = frame(world.find("GatoMaquina")[1], "GatoMaquina", "Cabeca")
		local at = boxAt(world, 2, 2):ToObjectSpace(head)
		return -(at * Vector3.new(0, 1.06 * L.HeadScale, -0.5 * L.HeadScale)).Z
	end
	w = new()
	watch(w, 2)
	show(w, { tap(w, 2, 5, 60) })
	w.start()
	local low, high = math.huge, -math.huge
	w.run(9, function()
		low, high = math.min(low, out(w)), math.max(high, out(w))
	end)
	t.check(high - low > 0.2, `ele entra e sai do buraco ({low} a {high})`)
	local prompt = w.box(2, true)
	w.run(1)
	w.me.Root.CFrame = plot(w, 2) * CFrame.new(-4, 3, 6)
	w.run(1)
	local most = -math.huge
	w.run(9, function()
		most = math.max(most, out(w))
	end)
	t.check(most < low + 0.08, `com o dono por perto ele fica no fundo ({most}, e o fundo é {low})`)
	-- quem não pode arrancar não assusta
	prompt.Enabled = false
	w.run(1)
	most = -math.huge
	w.run(9, function()
		most = math.max(most, out(w))
	end)
	t.check(most > high - 0.05, "de quem não pode ele ri")
	-- puxando: a cara sai à força e a caixa sacode; soltou, volta
	prompt.Enabled = true
	w.run(1)
	prompt.PromptButtonHoldBegan:Fire(w.me.Player)
	local home = boxAt(w, 2, 2).Position
	local shook = 0
	w.run(0.95, function()
		shook = math.max(shook, (frame(w.find("CaixaGato")[1], "CaixaGato", "Caixa").Position - home).Magnitude)
	end)
	t.check(out(w) > high - 0.08, `puxando, a cara vem junto: {out(w)} (o máximo é {high})`)
	t.check(shook > 0.01 and shook <= L.Pull * 1.6, "a caixinha sacode: " .. shook)
	prompt.PromptButtonHoldEnded:Fire(w.me.Player)
	w.run(0.8)
	t.check(out(w) < low + 0.1, "soltou, ele volta para o fundo")
	near((frame(w.find("CaixaGato")[1], "CaixaGato", "Caixa").Position - home).Magnitude, 0, 0.001, "e a caixinha para")
	clean(w, "na caixinha")

	------------------------------------------------ arrancaram: a fuga até o bueiro, nas quatro casas, com o aviso antes ou depois da lista
	for n = 1, 4 do
		for _, early in { n % 2 == 0 } do
			local label = `fuga na casa {n}, aviso {if early then "antes" else "depois"}`
			local v = new()
			watch(v, n)
			show(v, { tap(v, n, 7, 60) })
			v.start()
			v.run(0.5)
			v.me.Root.CFrame = plot(v, n) * CFrame.new(-4, 3, 6)
			v.run(0.5)
			if early then
				ended(v, n, 7, "cut")
				v.run(0.1)
				show(v, {})
			else
				show(v, {})
				v.run(0.2)
				ended(v, n, 7, "cut")
			end
			local lowest, body, last, pit, door, jump = math.huge, false, nil, false, 0, 0
			local open = 0 -- por quantos quadros o buraco ficou aberto, sem nada da tampa em cima
			local sizes = {}
			local start = v.now
			v.run(Acts.EscapeTime + 0.1, function()
				local cat = v.find("GatoMaquina")[1]
				local trunk = cat and cat:FindFirstChild("Corpo")
				pit = pit or #v.find("RuaBueiro") > 0 or #v.find("Bueiro") > 0
				if trunk and trunk.CFrame.Position.Y < 100 and trunk.CFrame.Position.Y > -5 then
					body = true
					local p = trunk.CFrame.Position
					if v.now - start < Acts.EscapeBeats.Dive then
						lowest = math.min(lowest, p.Y - v.floor(p.X, p.Z))
					end
					if last then
						jump = math.max(jump, (p - last).Magnitude)
					end
					last = p
				end
				local step = Acts.Escape(v.now - start, C.Box[n], 180)
				local hole = v.find("Bueiro")[1]
				if hole and hole.Transparency < 1 and step and step.Lid > 0.99 then
					open += 1
					t.check(string.find(tostring(hole.Material), "Neon") ~= nil, label .. ": preto de buraco")
					local cover = v.find("RuaBueiro")[1]
					for _, part in cover and cover:GetChildren() or {} do
						local far = (part.CFrame.Position - hole.CFrame.Position) * Vector3.new(1, 0, 1)
						t.check(far.Magnitude > 2, `{label}: {part.Name} saiu com a tampa ({far.Magnitude})`)
					end
					t.check(#v.find("Beira") == 1 and v.find("Beira")[1].Size.Y > hole.Size.Y, label .. ": a beira em volta do buraco")
				end
				local box = v.find("CaixaGato")[1]
				if box then
					local hinge = frame(box, "CaixaGato", "Porta")
					door = math.max(door, math.deg(math.acos(math.clamp(hinge.LookVector:Dot(boxAt(v, n, n).LookVector), -1, 1))))
				end
				table.insert(sizes, length(v))
			end)
			t.check(body, label .. ": o gatinho inteiro aparece")
			t.check(lowest > 0.35, `{label}: ele não afunda ({lowest})`)
			t.check(jump < 40 / 60 + 0.05, `{label}: ele não dá pulo ({jump} por quadro)`)
			t.check(pit and open > 30, label .. ": o bueiro abre: " .. open)
			t.check(door > 100, `{label}: a portinha escancara ({door})`)
			for i = 2, #sizes do
				t.check(sizes[i] <= sizes[i - 1] + 0.01, label .. ": o fio só recolhe")
			end
			t.eq(sizes[#sizes], 0, label .. ": o fio foi embora")
			t.eq(v.heard("Boing") + v.heard("TapCut"), 1, label .. ": o estalo da mola")
			t.eq(v.heard("DogWhine") + v.heard("TapMeow"), 1, label .. ": mia uma vez")
			t.check(v.heard("RivalTampa") >= 1, label .. ": a tampa do bueiro")
			v.run(1)
			t.eq(parts(v), 0, label .. ": não sobra nada")
			clean(v, label)
		end
	end

	------------------------------------------------ acabou o tempo, ou alguém saiu: ele se esconde, a caixinha some numa fumacinha, sem fuga nenhuma
	for _, how in { "time", "gone", "nada" } do
		local v = new()
		watch(v, 3)
		show(v, { tap(v, 3, 1, 60) })
		v.start()
		v.run(1)
		show(v, {})
		if how ~= "nada" then -- "nada": o aviso não chegou
			ended(v, 3, 1, how)
		end
		local ran = false
		v.run(2.6, function()
			local cat = v.find("GatoMaquina")[1]
			ran = ran or (cat ~= nil and cat:FindFirstChild("Corpo") ~= nil) or #v.find("RuaBueiro") > 0
		end)
		t.check(not ran, how .. ": ninguém foge")
		t.eq(#v.puffs, 1, how .. ": uma fumacinha")
		t.eq(parts(v), 0, how .. ": não sobra nada")
		clean(v, how)
	end

	------------------------------------------------ "menos movimento" e gráficos leves
	w = new()
	w.still = true
	watch(w, 2)
	show(w, {})
	w.start()
	w.run(0.4)
	show(w, { tap(w, 2, 5) })
	w.run(0.1)
	near(length(w), whole.Length, 1.5, "parado: o fio já está inteiro")
	local pose = frame(w.find("GatoMaquina")[1], "GatoMaquina", "Cabeca")
	local spots = notes(w)
	t.check(#spots > 0, "parado: as notinhas aparecem")
	w.run(3)
	t.check((frame(w.find("GatoMaquina")[1], "GatoMaquina", "Cabeca").Position - pose.Position).Magnitude < 1e-4, "parado: o gatinho não se mexe")
	for i, note in notes(w) do
		t.check((note.At.Position - spots[i].At.Position).Magnitude < 1e-4, "parado: as notinhas não andam")
	end
	ended(w, 2, 5, "cut")
	show(w, {})
	w.run(0.5)
	t.eq(parts(w), 0, "parado: some tudo de uma vez")
	t.eq(#w.find("RuaBueiro"), 0, "parado: sem fuga")
	clean(w, "menos movimento")
	w = new()
	w.low = true
	w.eye = CFrame.new(0, 40, 0)
	show(w, { tap(w, 2, 5, 60) })
	w.start()
	w.run(0.5)
	local full = new()
	show(full, { tap(full, 2, 5, 60) })
	full.start()
	full.run(0.5)
	t.check(#wire(w) < 0.8 * #wire(full), `nos gráficos leves o fio tem menos pedaços ({#wire(w)} e {#wire(full)})`)
	t.eq(#w.find("NotaFio"), 1, "nos gráficos leves, uma notinha")
	clean(w, "gráficos leves")

	------------------------------------------------ a casa da vítima sobe de nível: a caixinha e o fio vão para a parede nova, sem barulho
	w = new()
	watch(w, 1)
	show(w, { tap(w, 1, 4, 60) })
	w.start()
	w.run(0.5)
	w.house(1, 3)
	w.run(1.2)
	t.check((frame(w.find("CaixaGato")[1], "CaixaGato", "Caixa").Position - boxAt(w, 1, 3).Position).Magnitude < 0.01, "a caixinha na parede nova")
	t.eq(#w.find("CaixaGato") + #w.find("FioGato") + #w.find("PataGato"), 3, "uma de cada")
	t.check((ends(wire(w)[1]) - boxAt(w, 1, 3) * Vector3.new(1.16, -0.5, -0.35)).Magnitude < 0.5, "e o fio sai dela")
	t.eq(#w.sounds + #w.puffs, 0, "sem barulho")
	clean(w, "casa nova")

	------------------------------------------------ todo mundo com um gato: cabe no celular
	w = new()
	w.eye = CFrame.new(0, 40, 0)
	local list = {}
	for n = 1, 7 do
		table.insert(list, tap(w, n, n % 7 + 1, 60))
	end
	show(w, list)
	w.start()
	w.run(1)
	t.check(#w.find("CaixaGato") == 7 and #w.find("FioGato") == 7, "sete gatos")
	local tubes = 0
	for _, folder in w.find("FioGato") do
		tubes += #folder:GetChildren()
	end
	t.check(tubes < 700, "os sete fios juntos: " .. tubes .. " peças")
	t.check(w.rays < 7 * (315 / W.Step + 20), "o chão se mede uma vez só, um raio por ponto do fio: " .. w.rays .. " raios")
	local rays = w.rays
	w.run(2)
	t.eq(w.rays, rays, "e não a cada quadro")
	show(w, {})
	w.run(3)
	t.eq(parts(w), 0, "acabaram todos: não sobra nada")
	clean(w, "sete gatos")

	------------------------------------------------ dentro da casa: o gatinho pula da mão do ladrão, morde a máquina com as presas no lugar e o rabo dele vira o fio até a parede
	local machine = function(world: any, n: number): any
		return world.plot(n).Built.Mint.Anchor.CFrame
	end
	local function biter(world: any): any -- o gatinho de dentro (o que tem corpo)
		for _, model in world.find("GatoMaquina") do
			if model:FindFirstChild("Corpo") then
				return model
			end
		end
		return nil
	end
	local function fangs(world: any): any
		local head = frame(biter(world), "GatoMaquina", "Cabeca")
		return head * (Vector3.new(0, 1.055, -1.265) * L.Size)
	end
	for _, stage in { 1, 4, 7, 12, 15 } do
		local label = "máquina " .. stage
		local v = new()
		v.skin(2, stage)
		local anchor = machine(v, 2)
		v.eye = CFrame.lookAt((anchor * CFrame.new(3, 6, -14)).Position, anchor.Position)
		v.me.Root.CFrame = anchor * CFrame.new(5, 3, -7)
		show(v, {})
		v.start()
		v.run(0.5)
		show(v, { { Plot = 2, From = 5, At = v.UTC + v.now, Until = v.UTC + v.now + C.Last } })
		v.run(1 / 60)
		local cat = biter(v)
		t.check(cat ~= nil, label .. ": o gatinho aparece")
		local trunk = cat:FindFirstChild("Corpo")
		local last, jump, floor = trunk.CFrame.Position, 0, math.huge
		v.run(0.7, function()
			local p = trunk.CFrame.Position
			jump, floor, last = math.max(jump, (p - last).Magnitude), math.min(floor, p.Y - 260), p
		end)
		t.check(jump < 0.8 and floor > 0.3, `{label}: chega voando, sem pulo e sem afundar ({jump}, {floor})`)
		local row = L.Bite[stage]
		local want = anchor * Vector3.new(row[1], row[2], row[3])
		t.check((fangs(v) - want).Magnitude < 0.2, `{label}: morde no lugar ({fangs(v) - want})`)
		t.check(#v.find("RaboFio") == 1 and #v.find("RaboFio")[1]:GetChildren() < 60, label .. ": o rabo vira o fio")
		t.check(trunk.Parent:FindFirstChild("Rabo") == nil or trunk.Parent:FindFirstChild("Rabo").CFrame.Position.Y > 1000, label .. ": e o rabo curto some")
		local plate = v.find("PataGato")
		local onWall = false
		for _, model in plate do
			local at = frame(model, "PataGato", "Pata")
			onWall = onWall or (at * Vector3.new(0, -0.2, 0) - anchor * Vector3.new(L.Cord.At[1], L.Cord.At[2], L.Cord.At[3])).Magnitude < 0.05
		end
		t.check(onWall, label .. ": a patinha na parede do salão")
		local sparks = #v.puffs
		v.run(5, function()
			local p = trunk.CFrame.Position
			jump, last = math.max(jump, (p - last).Magnitude), p
		end)
		t.check(#v.puffs - sparks >= 1 and #v.puffs - sparks <= 4, label .. ": poucas faíscas: " .. #v.puffs - sparks)
		-- o tempo acabou: larga a máquina e some
		show(v, {})
		ended(v, 2, 5, "time")
		v.run(2.6)
		t.eq(parts(v), 0, label .. ": não sobra nada")
		clean(v, label)
	end
	local function bites(world: any, n: number, stage: number): number -- o mais perto que as presas chegam do lugar delas (de vez em quando ele larga e olha para quem chegou)
		local best, want = math.huge, machine(world, n) * Vector3.new(L.Bite[stage][1], L.Bite[stage][2], L.Bite[stage][3])
		world.run(2.5, function()
			best = math.min(best, (fangs(world) - want).Magnitude)
		end)
		return best
	end
	-- quem entra na casa depois acha ele já mordendo; saiu da casa, o gatinho de dentro sai da tela; a máquina trocou, ele muda de lugar
	w = new()
	w.eye = CFrame.new(0, 262, 0)
	show(w, { tap(w, 2, 5, 60) })
	w.start()
	w.run(0.6)
	t.check(biter(w) == nil, "de fora não se vê o de dentro")
	w.skin(2, 3)
	w.eye = CFrame.lookAt((machine(w, 2) * CFrame.new(3, 6, -14)).Position, machine(w, 2).Position)
	w.run(0.6)
	t.check(bites(w, 2, 3) < 0.2, "já está mordendo")
	t.eq(w.heard("DogBite") + w.heard("TapBite"), 0, "sem o barulho de quem chega")
	w.skin(2, 8)
	w.run(0.6)
	t.check(bites(w, 2, 8) < 0.2, "a máquina trocou, ele também")
	w.skin(2, nil)
	w.run(0.6)
	t.check(biter(w) == nil and #w.find("RaboFio") == 0, "saiu da casa, ele sai da tela")
	clean(w, "dentro da casa")

	------------------------------------------------ o efeito do dono (VFX) troca os nossos
	w = fresh(nil, function(v)
		v.owner = true
	end)
	w.run(0.2)
	t.eq(#w.puffs, 0, "com o efeito do dono, a nossa faísca não sai")
	t.eq(w.templates[1] and w.templates[1].name, "GatoChega", "o nome dele")

	------------------------------------------------ os modelos chegam depois: o mesmo gato continua, agora com eles
	do
		local models: any = {}
		local v = new({ models = models })
		watch(v, 2)
		v.skin(2, 4)
		show(v, { tap(v, 2, 5, 60) })
		v.start()
		v.run(1)
		local place = v.find("CaixaGato")[1]:GetChildren()[1].CFrame.Position
		for _, name in { "GatoMaquina", "CaixaGato", "PataGato", "NotaFio" } do
			local list = {}
			for _, piece in Look.Get(name) do
				table.insert(list, { piece.Label .. "_FFC634", piece.At, piece.Size })
			end
			models[name] = list
		end
		v.run(1.5)
		for name, count in { GatoMaquina = 2, CaixaGato = 1, PataGato = 1 } do -- a cara na caixinha e o bicho na máquina (visto da rua: a patinha de dentro ainda não existe)
			local found = v.find(name)
			t.eq(#found, count, "modelo atrasado: quantos " .. name)
			for _, model in found do
				t.check(string.find(model:GetChildren()[1].Name, "_", 1, true) ~= nil, "modelo atrasado: " .. name .. " agora é o de verdade")
			end
		end
		t.check((v.find("CaixaGato")[1]:GetChildren()[1].CFrame.Position - place).Magnitude < 0.05, "modelo atrasado: a caixinha no mesmo lugar")
		t.eq(#v.sounds + #v.puffs, 0, "modelo atrasado: sem barulho")
		local first = v.find("CaixaGato")[1]
		v.run(2)
		t.check(v.find("CaixaGato")[1] == first, "modelo atrasado: troca uma vez só")
		show(v, {})
		v.run(3)
		t.eq(parts(v), 0, "modelo atrasado: e no fim não sobra nada")
		clean(v, "modelo atrasado")
	end

	------------------------------------------------ um tropeço não repete a cada quadro, e a tela volta sozinha
	w = new()
	watch(w, 2)
	show(w, { tap(w, 2, 5, 60) })
	w.start()
	w.run(0.5)
	w.find("CaixaGato")[1]:Destroy() -- alguém limpou a pasta dos efeitos
	w.run(8)
	t.check(#w.warns <= 1, "no máximo um aviso: " .. #w.warns)
	t.eq(#w.find("CaixaGato"), 1, "a caixinha volta")
end
