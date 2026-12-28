--[[
	Os ladrões rivais na tela (StarterPlayerScripts/Rivals de verdade, com o servidor de verdade: tools/preview/telarival): saem de casa, roubam, fogem com o saco no
	ombro, apanham, caem, somem na fumaça, entram na casa da pessoa, são jogados de lá. Ninguém pula de um quadro para o outro, ninguém fica sem clipe, e nenhuma linha
	da tela falha.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

local function spec(t)
	local Vector3 = roblox.Vector3
	t.env.CFrame, t.env.Vector3 = roblox.CFrame, Vector3
	local function load(name: string): any
		return t.require("ReplicatedStorage/Shared/" .. name)
	end
	local function loadServer(name: string): any
		return t.require("ServerScriptService/Game/" .. name)
	end
	local Config, Clips = load("Config"), load("RivalClips")
	local C = Config.Rivals
	local S = C.Show
	local kit = luau.load(t.readFile("avenida/tools/preview/telacao.luau"), { debugName = "telacao" })()
	local make = luau.load(t.readFile("avenida/tools/preview/telarival.luau"), { debugName = "telarival" })()
	local function new(spec: any?): any
		return make(t.readFile, load, loadServer, kit, spec or {})
	end
	local function clean(w: any, label: string)
		t.eq(#w.warns, 0, label .. ": " .. tostring(w.warns[1]))
	end
	-- nenhum pulo: de um quadro para o outro o corpo anda o que a velocidade dele permite (e o acerto do Slide), e gira no máximo Turn
	local function smooth(w: any, label: string): (any) -> ()
		local last = {}
		return function()
			for k in C.People do
				local view, at = w.box(k) and w.view(k), w.box(k) and w.at(k)
				if at then
					local before = last[k]
					if before and before.t > w.now - 0.03 and math.abs(before.at.Y - at.Y) < 100 then -- (o salão fica lá no alto: a porta leva)
						local far = Vector3.new(at.X - before.at.X, 0, at.Z - before.at.Z).Magnitude
						local top = C.Speed.Max / 60 * 1.6 + S.Leap / (S.Slide * 60) * 1.05
						t.check(far <= top, `{label}: {C.People[k].Id} pulou {far} em {w.now - 1000} ({view.Leg.Kind})`)
						local turn = math.abs(math.atan2(math.sin(view.Yaw - before.yaw), math.cos(view.Yaw - before.yaw)))
						t.check(turn <= S.Turn / 60 + 1e-4, `{label}: {C.People[k].Id} girou {turn} de uma vez`)
					end
					if view.Leg.Kind ~= "inside" then
						t.check(view.Base ~= nil or (at - (w.eye or Vector3.new(w.people[1].X, 12, w.people[1].Z))).Magnitude > S.Far - 3, `{label}: {C.People[k].Id} sem clipe ({view.Leg.Kind})`)
					end
				end
				last[k] = if at then { at = at, yaw = view.Yaw, t = w.now } else nil :: any
			end
		end
	end
	local function clip(k: number, kind: string): string
		return Clips.Name(C.People[k].Id, kind)
	end
	local function played(w: any, k: number, kind: string, since: number?): number
		local n = 0
		for _, row in w.clips do
			n += if row.clip == clip(k, kind) and row.t >= (since or 0) then 1 else 0
		end
		return n
	end

	-- ninguém aparece do nada: sai do bueiro, com a tampa de verdade se mexendo, e a casa cai quando ele chega ------------------------------
	local A = C.Arrive
	local w = new()
	local check = smooth(w, "chegada")
	t.eq(w.run(A.First - 0.5, function()
		check()
		return next(w.Screen.Views) ~= nil
	end), false, "antes da hora, ninguém")
	t.check(w.till(1, "rise", 2, check), "o primeiro sai do bueiro")
	t.check((w.at(1) - Vector3.new(142, 0.12, -9)).Magnitude < 0.01, "do lado do bueiro")
	t.check(math.abs(math.atan2(math.sin(w.view(1).Yaw - math.pi / 2), math.cos(w.view(1).Yaw - math.pi / 2))) < 0.01, "de costas para ele, virado para a praça")
	local row = w.clips[#w.clips]
	t.check(row.clip == clip(1, "Rise") and row.extra.seconds == A.Rise and row.extra.from < 0.12, "o jeito dele de sair, desde o começo")
	t.check(w.hole() ~= nil and w.lid[1].LocalTransparencyModifier == 1 and w.lid[2].LocalTransparencyModifier == 1, "a tampa do mapa some, e uma igual fica no lugar")
	t.check((w.hole().Lid.Tampa.Position - w.lid[1].Position).Magnitude < 0.3, "exatamente onde ela estava")
	local seen, high = false, 0
	w.run(A.Rise - 0.3, function()
		check()
		local h = w.hole()
		seen = seen or h.Pit ~= nil
		high = math.max(high, h.Lid.Tampa.Position.Y)
	end)
	t.check(seen and high > 3, "ela voa, e aparece o buraco: " .. high)
	t.check(w.heard("Boing") == 1 and w.heard("RivalTampa") >= 2, "com os sons dele")
	t.eq(w.houses[1] and w.houses[1].coming, true, "a tela espera a casa dele cair")
	t.eq(w.houses[1].plot, "Plot7")
	t.check(w.till(1, "come", 2, check), "e corre para o terreno")
	w.run(0.1, check)
	t.eq(w.clip(1), "Jog")
	t.check(w.hole() == nil and w.lid[1].LocalTransparencyModifier == 0, "a tampa do mapa voltou")
	t.eq(w.plot(7):GetAttribute("Rival"), nil, "o terreno ainda está vago")
	t.check(w.till(2, "rise", 20, check), "depois o segundo")
	w.run(0.2, check)
	t.check(w.plays[#w.plays].name == "Smoke" and (w.plays[#w.plays].at - Vector3.new(144.3, 0.12, -9)).Magnitude < 0.3, "na fumaça dela, que sai do buraco")
	t.check(w.home(nil, check), "os três chegam em casa")
	for k, who in C.People do
		t.eq(w.plot(w.system.Actor(k).Home):GetAttribute("Rival"), who.Id, who.Id .. ": na casa dele")
		t.eq(played(w, k, "Rise"), 1, who.Id .. ": saiu uma vez só")
	end
	t.eq(#w.houses, 3, "três casas caíram")
	clean(w, "chegada")

	-- a volta inteira de um roubo, do sofá ao monte (com três pessoas no servidor vem um só) ----------------------------------------------
	w = new()
	w.crowd(3)
	check = smooth(w, "roubo")
	t.check(w.home(1, check), "chega em casa")
	w.run(0.1, check)
	t.check(w.body(1) ~= nil and w.at(1) ~= nil, "aparece")
	t.eq(w.body(1):GetAttribute("Carrying"), nil, "de mãos vazias")
	t.check(w.view(1).Sack.Parent == nil and w.tool(1) == nil, "sem nada na mão")
	t.eq(w.system.Actor(2), nil, "e só ele")
	local at = w.at(1)
	w.people[1].X, w.people[1].Z = at.X, at.Z + 6 -- do lado dele: o clipe toca
	w.run(0.2, check)
	t.eq(w.clip(1), "Rest", "em casa, folgado")
	t.check(w.till(1, "jog", 60, check), "sai de casa")
	w.run(0.1, check)
	t.check(w.view(1).Grip == "Empty" and w.view(1).Sack.Parent == w.body(1), "com o saco vazio na mão")
	w.people[1].X, w.people[1].Z = 200, 30
	t.check(w.till(1, "sneak", 60, check), "chega na loja")
	w.run(0.1, check)
	t.eq(w.clip(1), "Sneak", "na ponta do pé")
	t.eq(w.view(1).Steps ~= nil, true, "com os passinhos")
	t.check(w.till(1, "grab", 30, check), "no caixa")
	w.run(0.1, check)
	t.eq(w.clip(1), "Grab")
	t.eq(w.view(1).Steps, nil, "os passinhos param")
	t.check(w.view(1).Grip == "Floor" and w.view(1).Sack.Parent == w.body(1), "o saco no chão, do lado dele, enchendo")
	local foot = roblox.CFrame.new(w.at(1)) * roblox.CFrame.Angles(0, w.view(1).Yaw, 0)
	local spot, floor = foot:PointToObjectSpace(w.sack(1).Position), Config.RivalLook.People[1].Bag.Floor
	t.check((spot - Vector3.new(floor[1], floor[2], floor[3])).Magnitude < 0.02, "no lugar da ficha: " .. tostring(spot))
	t.eq(w.body(1):GetAttribute("Carrying"), nil, "mas ainda não é roubo")
	t.check(w.till(1, "haul", 30, check), "foge")
	w.run(0.1, check)
	t.eq(w.clip(1), "Haul")
	t.eq(w.body(1):GetAttribute("Carrying"), 1, "com o contorno dourado")
	t.check(w.view(1).Grip == "Hand" and (w.sack(1).Position - w.body(1).RightHand.Position).Magnitude < 1, "o saco cheio na mão, no ombro")
	clean(w, "fugindo")
	t.check(w.view(1).Mark ~= nil and w.view(1).Mark.Gui.Enabled == true, "e a figurinha do saco")
	t.eq(w.heard("RivalRi1"), 1, "rindo")
	w.busy = true
	w.run(0.1, check)
	t.eq(w.view(1).Mark.Gui.Enabled, false, "numa cena, a figurinha some")
	w.busy = false
	t.check(w.till(1, "won", 60, check), "chegou em casa")
	w.run(0.1, check)
	t.eq(w.clip(1), "Laugh")
	t.eq(w.view(1).Grip, "Floor", "pôs o saco no chão")
	t.eq(w.view(1).Mark.Gui.Enabled, false, "sem figurinha")
	t.eq(w.view(1).Pile, 1, "o monte cresceu")
	local heap = w.view(1).Heap
	t.check(heap ~= nil and heap.Monte1.Transparency == 0 and heap.Monte2.Transparency == 1, "e aparece no quintal, com um saco")
	clean(w, "roubo")

	-- apanha até cair: a pancada, o tombo, as notas, a birra e a volta ------------------------------------------------------------------
	w = new()
	w.crowd(3)
	check = smooth(w, "queda")
	w.till(1, "haul", 200, check)
	w.run(1, check)
	local t0 = w.now
	w.system.Hurt(1, 5, 11)
	w.run(0.2, check)
	t.eq(w.clip(1), "Haul", "as pernas continuam")
	t.eq(played(w, 1, "Hit", t0), 1, "com a pancada por cima")
	t.eq(w.heard("RivalUi"), 1, "ui")
	t.check(#w.spilled == 0, "ainda com o saco")
	w.till(1, "haul", 3, check)
	w.system.Hurt(1, 5, 11)
	w.run(0.2, check)
	t.eq(w.clip(1), "Fall", "na segunda, cai")
	t.check(w.view(1).Sack.Parent == nil, "o saco voou")
	w.run(S.Land + 0.1, check)
	t.eq(w.heard("RivalCai"), 1, "bate no chão uma vez")
	t.eq(#w.notes, 1, "e voam notas")
	t.check(w.plays[#w.plays].name == "Dizzy" and w.plays[#w.plays].at == w.body(1), "tonto")
	t.check(w.till(1, "up", 6, check), "levanta")
	w.run(0.1, check)
	t.eq(w.clip(1), "Up")
	t.check(w.till(1, "angry", 3, check), "bravo")
	w.run(0.1, check)
	t.eq(w.clip(1), "Angry")
	t.eq(w.moods[#w.moods].kind, "Bravo", "com o desenhinho")
	t.check(w.till(1, "run", 3, check), "vai embora")
	w.run(0.1, check)
	t.eq(w.clip(1), "Run")
	clean(w, "queda")

	-- a Dona Fumaça some e aparece mais adiante, sem pulo na tela -------------------------------------------------------------------------
	w = new({ roll = 0.3 })
	w.crowd(2)
	check = smooth(w, "fumaça")
	t.check(w.till(2, "haul", 260, check), "a Dona Fumaça foge")
	w.run(1, check)
	local from = w.at(2)
	w.people[1].X, w.people[1].Z = from.X + 4, from.Z
	t.check(w.till(2, "smoke", 3, check), "chegou perto: some")
	w.run(0.1, check)
	t.eq(w.at(2), nil, "não aparece")
	t.eq(w.Screen.Body(C.People[2].User), nil, "nem para o cachorro")
	local cloud = w.plays[#w.plays]
	t.check(cloud.name == "Smoke" and cloud.extra.sound == "RivalFumaca" and cloud.extra.colors == S.Cloud.Colors, "na nuvem roxa")
	t.check((cloud.at - from).Magnitude < 4, "onde ela estava")
	t.check(w.till(2, "haul", 3, check), "aparece adiante")
	w.run(0.1, check)
	t.check(w.at(2) ~= nil and (w.at(2) - from).Magnitude > C.Smoke.Jump * 0.6, "longe")
	t.eq(w.plays[#w.plays].name, "Smoke", "noutra nuvem, menor")
	clean(w, "fumaça")

	-- a casa da pessoa: a porta, o segurança que joga, o cachorro, e a dona dentro ---------------------------------------------------------
	local function house(extra: any): any
		local one = { Plot = 1, Fence = 1, Vault = 1e6, Income = 100, Security = 0, Dog = 0, Guard = 0, Inside = false }
		for key, value in extra do
			one[key] = value
		end
		return one
	end
	local function raid(extra: any): (any, (any) -> (), number)
		local one = new({ roll = 0.01 })
		local look = smooth(one, "casa")
		one.crowd(3)
		one.home(1, look)
		one.house = house(extra)
		one.run(1, look)
		one.system.Due(11)
		for k = 1, 3 do -- quem for à casa primeiro
			local a = one.system.Actor(k)
			if a then
				a.Till = one.now
			end
		end
		local who = 0
		one.run(120, function()
			look()
			for k = 1, 3 do
				if one.system.Actor(k) and one.system.Actor(k).Kind == "pry" then
					who = k
					return true
				end
			end
			return false
		end)
		return one, look, who
	end
	local k
	w, check, k = raid({ Guard = 1 })
	t.check(k > 0, "alguém foi à casa")
	w.run(0.1, check)
	t.eq(w.clip(k), "Pry", "forçando a porta")
	t.check(w.tool(k) == w.body(k), "com o pé de cabra")
	t.check(w.till(k, "inside", 20, check), "entrou")
	w.run(0.1, check)
	t.eq(w.at(k), nil, "sumiu lá dentro")
	t.check(#w.doors == 1 and w.doors[1].plot == "Plot1", "a porta da pessoa abriu")
	t.eq(w.tool(k), nil, "guardou o pé de cabra")
	t.check(w.till(k, "thrown", 10, check), "o segurança pegou")
	local top, base = -math.huge, w.at(k)
	w.run(C.Raid.Thrown * 0.98, function()
		check()
		top = math.max(top, w.at(k).Y)
	end)
	t.check(top > S.Flight * 0.8, "voa pela porta: " .. top)
	t.eq(#w.doors, 2, "que abriu de novo")
	top = -math.huge
	t.check(w.till(k, "down", 2, function()
		check()
		top = math.max(top, w.at(k).Y)
	end), "e se espatifa")
	w.run(0.1, function()
		check()
		top = math.max(top, w.at(k).Y)
	end)
	t.check(top < 1, "no chão, sem subir de novo pelo portão: " .. top)
	t.eq(w.clip(k), "Dizzy", "já no chão, tonto")
	t.check(base ~= nil, "saiu pela porta")
	clean(w, "segurança")

	w, check, k = raid({ Fence = 3 }) -- derrubado bem em cima do portão: despenca até o chão, sem pular de um quadro para o outro
	w.system.Actor(k).Health = 1
	w.till(k, "inside", 20, check)
	t.check(w.till(k, "haul", 10, check), "saiu com o saco")
	t.check(w.run(20, function() check() return w.at(k).Y > 13 end), "vai pulando o portão")
	local peak = w.at(k).Y
	t.eq(w.system.Hurt(k, 5, 11), true, "uma pancada lá no alto")
	w.step(1 / 60)
	t.check(math.abs(w.at(k).Y - peak) < 1.5, `ainda lá em cima: {peak}, {w.at(k).Y}`)
	local was, leap = w.at(k).Y, 0
	w.run(S.Land + 0.03, function()
		leap = math.max(leap, math.abs(w.at(k).Y - was))
		was = w.at(k).Y
	end)
	t.check(was < 0.6, "no chão: " .. was)
	t.check(leap < 1.8, "caindo, e não de um pulo só: " .. leap)
	clean(w, "caiu do portão")

	w, check, k = raid({ Inside = true }) -- a dona está no salão
	w.me:SetAttribute("HomeIn", 1)
	w.plot(1):SetAttribute("Owner", 11)
	w.eye = (w.plot(1).Anchors.CFrame * roblox.CFrame.new(0, load("HomeLayout").Up + 8, 0)).Position -- a câmera dela, no salão
	t.check(w.till(k, "inside", 20, check), "entrou com ela lá")
	w.run(0.3)
	local hall = w.at(k)
	t.check(hall ~= nil and hall.Y > 200, "ela o vê entrar no salão")
	t.eq(w.clip(k), "Sneak")
	w.run(S.Peek.Walk + 0.1)
	t.eq(w.moods[#w.moods].kind, "Susto", "dá de cara com ela")
	t.check(#w.faces == 1 and w.faces[1].on == true, "de boca aberta")
	t.check(w.till(k, "scare", 10), "e foge")
	w.eye = w.view(k).At
	w.run(0.1)
	t.check(w.at(k) ~= nil and w.at(k).Y < 60, "de volta na rua")
	t.eq(w.clip(k), "Run")
	clean(w, "a dona em casa")

	w, check, k = raid({ Dog = 1 }) -- o cachorro
	t.eq(w.system.Actor(k).Prey, true, "o cachorro vai nele")
	t.check(w.Screen.Body(C.People[k].User) == w.body(k), "e a tela do cachorro sabe quem morder")
	w.system.Bitten(C.People[k].User)
	w.run(0.1, check)
	t.eq(w.clip(k), "Bitten")
	t.check(w.till(k, "run", 5, check), "e vai embora")
	clean(w, "cachorro")

	-- com menos movimento: o andar do Roblox, e nada voa -----------------------------------------------------------------------------------
	w = new()
	w.crowd(3)
	w.still = true
	t.check(w.till(1, "rise", 20), "sai do bueiro também assim")
	local low = w.at(1).Y
	w.run(A.Rise * 0.3)
	local mid = w.at(1).Y
	w.run(A.Rise * 0.6)
	t.check(low < -7 and mid > low and mid < -0.5 and math.abs(w.at(1).Y - 0.12) < 0.05, `sobe devagar, sem salto: {low}, {mid}, {w.at(1).Y}`)
	t.check((w.at(1) - Vector3.new(142, 0.12, -9)).Magnitude < 0.3, "e dá um passo para fora")
	t.check(w.heard("Boing") == 0 and w.heard("SewerIn") == 1, "só o som da tampa")
	w.till(1, "haul", 200)
	w.run(1)
	t.eq(w.clip(1), nil, "nenhum clipe nosso")
	t.check((w.tracks[w.body(1)] or 0) > 10, "no passo dele")
	w.system.Hurt(1, 50, 11)
	w.run(1)
	t.eq(#w.notes, 0, "sem notas voando")
	w.still = false
	w.run(0.2)
	t.check(w.clip(1) ~= nil, "desligou: volta ao jeito dele")
	clean(w, "menos movimento")

	-- quem se muda leva tudo -----------------------------------------------------------------------------------------------------------------
	w = new()
	t.check(w.home(), "os três em casa")
	w.crowd(4)
	local before, dived = #w.houses, {}
	w.run(260, function()
		for k in C.People do
			if w.clip(k) == "Dive" and not dived[k] then
				dived[k] = true
				local leave = w.clips[#w.clips]
				t.check(leave.clip == clip(k, "Dive") and leave.extra.seconds > A.Dive + 1, "mergulha, e fica lá embaixo")
				t.check(w.hole() ~= nil, "com a tampa aberta")
			end
		end
	end)
	t.eq(next(w.Screen.Views), nil, "servidor cheio: a praça é só das pessoas")
	t.eq(#w.Screen.Bodies(), 0)
	t.check(dived[1] and dived[2] and dived[3], "os três voltaram para o bueiro")
	t.eq(#w.houses - before, 3, "e as três casas sumiram atrás deles")
	for i = before + 1, #w.houses do
		t.check(w.houses[i].coming == false and w.houses[i].off == false, "cada uma até o fim do efeito dela")
	end
	t.check(w.hole() == nil and w.lid[1].LocalTransparencyModifier == 0, "a tampa ficou no lugar")
	for i = 1, 7 do
		t.eq(w.plot(i):GetAttribute("Rival"), nil, "terreno " .. i .. " vago")
	end
	clean(w, "mudança")

	-- de longe (fora do alcance dos clipes) ele também sai do chão, sem aparecer do nada ----------------------------------------------------
	w = new()
	w.people[1].X, w.people[1].Z = 0, -10
	w.eye = Vector3.new(0, 12, -10)
	t.check(w.till(1, "rise", 20), "sai do bueiro")
	w.run(0.1)
	t.check(w.clip(1) == nil and w.at(1).Y < -7, "lá embaixo, sem clipe")
	w.run(A.Rise * 0.9)
	t.check(math.abs(w.at(1).Y - 0.12) < 0.05, "e em pé no fim")
	clean(w, "de longe")
end

-- desligados no jogo (rivais_desligados_spec.luau): aqui eles ligam só durante o teste, para as regras continuarem inteiras se um dia voltarem
return function(t)
	local C = t.require("ReplicatedStorage/Shared/Config").Rivals
	local was = C.On
	C.On = true
	local ok, err = pcall(spec, t)
	C.On = was
	if not ok then
		error(err, 0)
	end
end
