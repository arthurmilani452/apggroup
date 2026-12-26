--[[
	Os ladrões rivais na tela (StarterPlayerScripts/Rivals de verdade, com o servidor de verdade: tools/preview/telarival): saem de casa, roubam, fogem com o saco no
	ombro, apanham, caem, somem na fumaça, entram na casa da pessoa, são jogados de lá. Ninguém pula de um quadro para o outro, ninguém fica sem clipe, e nenhuma linha
	da tela falha.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

return function(t)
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

	-- a volta inteira de um roubo, do sofá ao monte -----------------------------------------------------------------------------------
	local w = new()
	local check = smooth(w, "roubo")
	w.run(1, check)
	for k, who in C.People do
		t.check(w.body(k) ~= nil and w.at(k) ~= nil, who.Id .. ": aparece")
		t.eq(w.body(k):GetAttribute("Carrying"), nil, who.Id .. ": de mãos vazias")
		t.check(w.view(k).Sack.Parent == nil and w.tool(k) == nil, who.Id .. ": sem nada na mão")
	end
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
				if one.system.Actor(k).Kind == "pry" then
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
	t.check(w.till(k, "down", 2, check), "e se espatifa")
	w.run(0.1, check)
	t.eq(w.clip(k), "Dizzy", "já no chão, tonto")
	t.check(base ~= nil, "saiu pela porta")
	clean(w, "segurança")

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
	w.still = true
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
	w.people[2], w.people[3], w.people[4] = { Id = 12, X = 0, Z = 0, Speed = 24, Zone = 1, Ready = true }, { Id = 13, X = 0, Z = 0, Speed = 24, Zone = 1, Ready = true },
		{ Id = 14, X = 0, Z = 0, Speed = 24, Zone = 1, Ready = true }
	w.run(200)
	t.eq(next(w.Screen.Views), nil, "servidor cheio: a praça é só das pessoas")
	t.eq(#w.Screen.Bodies(), 0)
	clean(w, "mudança")
end
