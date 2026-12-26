--[[
	A arma rara aparecendo na tela (StarterPlayerScripts/RareScene, StageSpot e MalaModel de verdade, num mundo de caixas: tools/preview/telapresente): acha chão livre, não
	põe a câmera atrás de parede, toca as oito até o fim com as peças onde o Shared/RareActs diz, prende a arma na mão de quem ganhou, e devolve tudo uma vez só, acabe como acabar.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

return function(t)
	t.env.CFrame, t.env.Vector3, t.env.Color3 = roblox.CFrame, roblox.Vector3, roblox.Color3
	local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
	local function load(name: string): any
		return t.require("ReplicatedStorage/Shared/" .. name)
	end
	local Acts, Clips, Config, Mouth = load("RareActs"), load("BodyClips"), load("Config"), load("SackMouth")
	local List = Config.RareArms.List
	local World = luau.load(t.readFile("avenida/tools/preview/telapresente.luau"), { debugName = "telapresente" })()
	local BAG = { { "Bag_D6A86A", { 0, -0.06, 0 }, { 1.4, 1.59, 0.9 } }, { "Rope_AA7434", { 0, 0.47, 0 }, { 0.52, 0.11, 0.4 } }, { "Bill_5CC456", { 0, 0.8, 0 }, { 0.6, 0.3, 0.1 } },
		{ "BillBand_2E8C3C", { 0, 0.8, 0 }, { 0.3, 0.3, 0.1 } }, { "Sign_1EA046", { 0, -0.4, -0.46 }, { 0.4, 0.68, 0.12 } } }
	local FLAT = Vector3.new(1, 0, 1)

	local function field(spec: any?): any -- um gramado grande, com ela no meio olhando para -Z
		local given = spec or {}
		given.scene, given.models = "RareScene", given.models or { Malote = BAG }
		local w = World(t.readFile, load, given)
		w.box({ 0, -0.5, 0 }, { 200, 1, 200 })
		return w
	end
	local function clean(w: any, label: string)
		t.eq(#w.warns, 0, label .. ": " .. tostring(w.warns[1]))
	end
	local function free(w: any, label: string, times: number)
		clean(w, label)
		t.eq(w.done, times, label .. ": o done, uma vez")
		t.eq(w.stage(), nil, label .. ": as peças saíram do mapa")
		t.eq(w.Scene.Busy(), false, label .. ": livre para outra")
		t.check(w.controls and w.gui.TouchControlsEnabled and w.prompts.Enabled, label .. ": os controles voltaram")
		t.check(w.me.Humanoid.AutoRotate, label .. ": o corpo volta a virar sozinho")
	end
	local function named(list: { any }, key: string): string
		local out = {}
		for _, one in list do
			table.insert(out, one[key])
		end
		return table.concat(out, " ")
	end
	t.eq(#Acts.Ids, #List, "uma cena por arma")
	for n, def in List do
		t.eq(Acts.Ids[n], def.Model, "a cena " .. n .. " é a da arma " .. n)
		t.eq(Acts.Kind[n], def.Rarity, def.Id .. ": da mesma raridade")
	end

	-- as oito, no campo aberto, com e sem gráficos leves: o malote e a arma estão onde a conta diz, e no fim ela está na mão -------------------
	for n, def in List do
		for _, low in { false, true } do
			local w, label = field(), def.Id .. if low then " (leve)" else ""
			w.low = low
			local hand = w.me.Character.RightHand
			hand.CFrame = CFrame.new(-1.4, 5.2, -0.3) * CFrame.Angles(0.3, 0.8, 0.2)
			t.check(w.play(n), label .. " passa")
			t.check(w.Scene.Busy() and not w.controls and not w.me.Humanoid.AutoRotate, label .. ": os controles esperam")
			t.eq(w.play(n), false, label .. ": uma de cada vez")
			t.eq(w.film.extra.keep.AvenidaCinema, true, label .. ": as outras telas saem da frente")
			local stage, B, length = w.stage(), Acts.Beats(n), Acts.Length(n)
			local bag, arm = stage:FindFirstChild("Malote"), stage:FindFirstChild(def.Weapon)
			local frame = CFrame.lookAt(Vector3.new(0, 0, -6), Vector3.new(0, 0, 0))
			local rest = {} -- a arma no quadro dela
			do
				local model, handle = w.Builder.Weapon(def.Weapon, def.Model)
				for _, part in model:GetDescendants() do
					if part:IsA("BasePart") then
						table.insert(rest, { Label = string.match(part.Name, "^[^_]+") or part.Name, At = handle.CFrame:ToObjectSpace(part.CFrame), Size = part.Size })
					end
				end
			end
			local parts = {}
			for _, part in arm:GetDescendants() do
				if part:IsA("BasePart") then
					table.insert(parts, part)
					t.check(part.Anchored and not part.CanCollide and not part.CanQuery, label .. ": a arma da cena não segura nem é batida por raio")
				end
			end
			t.eq(#parts, #rest, label .. ": a arma inteira")
			local worst, sunk, last, widest, seen, named_, named_at = 0, 0, nil, 0, { rope = 0, folds = 0, held = 0 }, nil, 99
			while w.film do
				w.step(1 / 40)
				if not w.film then
					break
				end
				local at = w.now - w.began
				local row = Acts.At(n, at, 1)
				if last then
					widest = math.max(widest, (w.eye.Position - last).Magnitude)
				end
				last = w.eye.Position
				t.check(w.lens >= 40 and w.lens <= 95, label .. ": a lente")
				if row.Bag then
					local open = row.Bag.Open > 0
					local low_ = math.huge
					for _, part in bag:GetChildren() do
						local tag = string.match(part.Name, "^[^_]+")
						if open and Mouth.Gone[tag] == false then
							seen.rope += 1
							t.check(part.CFrame.Position.Y > 1000, label .. ": " .. tag .. " some quando a boca abre")
						else
							low_ = math.min(low_, part.CFrame.Position.Y - part.Size.Y / 2)
						end
					end
					sunk = math.min(sunk, low_)
					if open then
						seen.folds += 1
					end
				else
					t.eq(bag.Parent, nil, label .. ": o malote se foi")
				end
				if row.Arm then
					local a = row.Arm
					local place = if a.Held then frame * CFrame.new((frame:Inverse() * hand.CFrame) * Vector3.new(0, -0.15, 0)) * a.Grip else frame * a.At
					seen.held += if a.Held then 1 else 0
					for i, part in parts do
						local r = rest[i]
						local move = a.Frames[r.Label]
						if move == false then
							t.check(part.CFrame.Position.Y > 1000, label .. ": " .. r.Label .. " escondida")
						else
							local spot = CFrame.new(r.At.Position * a.Scale) * r.At.Rotation
							local want = place * (if move then CFrame.new(move.Position * a.Scale) * move.Rotation * spot else spot)
							worst = math.max(worst, (part.CFrame.Position - want.Position).Magnitude, (part.Size - r.Size * a.Scale).Magnitude)
						end
					end
				else
					for _, part in parts do
						t.check(part.CFrame.Position.Y > 1000, label .. ": antes da boca abrir ninguém vê a arma")
					end
				end
				local title = w.screenGui:FindFirstChild("ArmTitle")
				if title then
					named_ = title:FindFirstChild("Name").Text
					named_at = math.min(named_at, at)
					t.check(at > B.Fly, label .. ": o nome só quando ela voa para a mão")
				end
			end
			t.check(worst < 0.005, string.format("%s: as peças estão onde a conta diz (%.3f)", label, worst))
			t.check(sunk > -0.13, label .. ": o malote não afunda no chão: " .. sunk)
			t.check(widest < 1.6, label .. ": a câmera anda sem pular: " .. widest)
			t.check(seen.rope > 0 and seen.folds > 10 and seen.held > 10, label .. ": abriu a boca e chegou na mão")
			t.eq(named_, "ARM_" .. def.Id, label .. ": o nome dela na tela")
			t.check(length - named_at > 0.8, label .. ": dá tempo de ler: " .. length - named_at)
			local seconds = w.now - w.began
			t.check(seconds > length - 0.05 and seconds < length + 0.1, label .. ": dura o tempo dela: " .. seconds)
			free(w, label, 1)
			t.eq(named(w.sounds, "name"), (if B.Shake < B.Thud then "RareShake GiftPum" else "GiftPum RareShake") .. " RareOpen RareAct" .. n .. " GiftPremio", label .. ": os sons, na ordem")
			for _, c in w.clips do
				t.check(Clips.Get(c.clip) ~= nil, label .. ": o clipe existe: " .. c.clip)
			end
			t.eq(w.clips[1].clip .. w.clips[2].clip .. w.clips[#w.clips].clip, "GiftStartGiftBackRareCatch", label .. ": o susto, o passo para trás e a mão")
			t.eq(w.stopped[#w.stopped], "RareCatch", label .. ": no fim ela baixa o braço")
			t.eq(#w.puffs, #Acts.Dust(n), label .. ": a poeira toda")
			t.eq(#w.templates, 1, label .. ": o efeito do dono é procurado uma vez")
			t.check(w.templates[1].name == "ArmaRara" and math.abs(w.templates[1].t - B.Open) < 0.03, label .. ": com o nome combinado, na hora de abrir")
			t.check((w.me.Root.Position - Vector3.new(0, 3, 0)).Magnitude < 0.01 and w.me.Root.CFrame.LookVector:Dot(Vector3.new(0, 0, -1)) > 0.99, label .. ": ela não sai do lugar")
			w.run(5)
			t.eq(w.done, 1, label .. ": o vigia não chama de novo")
		end
	end

	-- com o efeito do dono, a nossa nuvem não sai; a arma continua na mão de verdade quando a cena acaba --------------------------------------
	do
		local w = field()
		w.owner = true
		local bag = w.new("Backpack", w.me.Player)
		for _, id in { "Chinelo", "Pistola" } do
			local tool = w.new("Tool", bag)
			tool.Name = id
			tool:SetAttribute("WeaponId", id)
		end
		t.check(w.Scene.Won({ Id = "Arara", Won = true }), "o aviso da entrega toca a cena")
		w.run(8)
		t.eq(#w.puffs, #Acts.Dust(7) - 1, "sem a nossa nuvem")
		t.eq(w.me.Character:FindFirstChildOfClass("Tool").Name, "Pistola", "a arma dela vai para a mão")
		t.eq(#bag:GetChildren(), 1, "e só ela")
		clean(w, "dono")
		t.eq(w.Scene.Won({ Id = "Nada" }), false, "uma que não existe")
		t.eq(w.Scene.Won(nil), false, "sem notícia")
	end
	do -- o malote ainda está saindo das costas quando o aviso chega: espera um pouco
		local w = field()
		w.me.Player:SetAttribute("HandsBusy", true)
		table.insert(w.later, { w.now + 0.4, function() w.me.Player:SetAttribute("HandsBusy", false) end })
		t.check(w.Scene.Won({ Id = "Pastel" }), "esperou")
		w.run(6)
		clean(w, "espera")
		w = field()
		w.calm = false
		local from = w.now
		t.eq(w.Scene.Won({ Id = "Pastel" }), false, "não espera para sempre")
		t.check(w.now - from < 0.7, "e o cartão não fica esperando")
	end

	-- quando não dá: false, e nada acontece ------------------------------------------------------------------------------------------------
	local function refuses(label: string, set: (any) -> (), spec: any?)
		local w = field(spec)
		set(w)
		t.eq(w.play(4), false, label .. ": não passa")
		t.check(w.stage() == nil and w.film == nil and w.done == 0 and w.controls and #w.sounds == 0, label .. ": e nada acontece")
		clean(w, label)
	end
	refuses("menos movimento", function(w) w.still = true end)
	refuses("sem calma", function(w) w.calm = false end)
	refuses("outra cena na tela", function(w) w.refuse = true end)
	refuses("jogando com as mãos", function(w) w.me.Player:SetAttribute("HandsBusy", true) end)
	refuses("na esteira", function(w) w.me.Player:SetAttribute("Treading", true) end)
	refuses("caída", function(w) w.me.Character:SetAttribute("Knocked", true) end)
	refuses("no skate", function(w) w.me.Character:SetAttribute("Skate", true) end)
	refuses("no ar", function(w) w.me.Humanoid.FloorMaterial = roblox.Enum.Material.Air end)
	refuses("debaixo de um teto", function(w) w.box({ 0, 11, 0 }, { 60, 1, 60 }) end)
	refuses("num corredor", function(w)
		for _, x in { -2.2, 2.2 } do
			w.box({ x, 6, 0 }, { 0.4, 12, 60 })
		end
	end)
	t.eq(field().play(9), false, "não existe a arma 9")

	-- cortada: tudo volta na mesma hora --------------------------------------------------------------------------------------------------
	for _, cut in {
		{ "pulou", function(w) w.skip() end },
		{ "caiu", function(w) w.me.Character:SetAttribute("Knocked", true) end },
		{ "foi perseguida", function(w) w.me.Player:SetAttribute("Chased", true) end },
		{ "o alarme tocou", function(w) w.alarm = true end },
		{ "a empurraram", function(w) w.me.Root.CFrame += Vector3.new(5, 0, 0) end },
		{ "morreu", function(w) w.me.Humanoid.Health = 0 end },
	} do
		for _, when in { 0.1, 1, 2.5, 4.9 } do
			local w = field()
			t.check(w.play(8), cut[1])
			w.run(when, 1 / 60)
			cut[2](w)
			w.step(1 / 60)
			w.step(1 / 60)
			free(w, cut[1] .. " aos " .. when, 1)
			if when >= 1 then
				t.check(#w.stopped > 0, cut[1] .. ": o corpo volta")
			end
			w.run(8)
			t.eq(w.done, 1, cut[1] .. ": uma vez só")
			clean(w, cut[1])
		end
	end

	-- o lugar: desvia do que tapa ----------------------------------------------------------------------------------------------------------
	local function watch(w: any, n: number, label: string): any
		t.check(w.play(n), label .. ": passa")
		local frame = w.stage():FindFirstChild("RareHost").CFrame
		local hidden, B = 0, Acts.Beats(n)
		while w.film do
			w.step(1 / 30)
			if w.film then
				local at, eye = w.now - w.began, w.eye.Position
				local goal = if at < B.Fly then frame * Vector3.new(0, 1, -0.5) else frame * Vector3.new(0, 4.6, -6)
				if at > B.Thud and w.shoot(goal, eye - goal, 0.2, { Skip = {} }) then
					hidden += 1
				end
			end
		end
		t.eq(hidden, 0, label .. ": nada na frente da câmera")
		t.check(math.abs((frame.Position * FLAT).Magnitude - 6) < 0.01, label .. ": o malote a seis passos dela")
		free(w, label, 1)
		return frame
	end
	local AHEAD = Vector3.new(0, 0, -6)
	do
		local w = field()
		w.box({ 0, 4, -5 }, { 6, 8, 0.6 })
		t.check((watch(w, 4, "muro na frente").Position - AHEAD).Magnitude > 2, "o malote cai para outro lado")
		w = field()
		w.box({ 0, 0.9, -3 }, { 1.2, 1.8, 0.5 })
		t.check((watch(w, 7, "lixeira no meio").Position - AHEAD).Magnitude > 2, "nada entre ela e o malote")
	end
	for _, side in { 1, -1 } do
		local w = field()
		w.box({ side * 3.4, 6, 0 }, { 0.6, 12, 80 })
		watch(w, 8, "parede do lado " .. side)
	end
	do
		local w = field()
		w.box({ 0, 5, -6 }, { 30, 10, 30 }, { ghost = true })
		t.check((watch(w, 1, "zona invisível").Position - AHEAD).Magnitude < 0.01, "a zona não atrapalha")
	end
	do -- no meio de paredes sorteadas
		local dice = 7
		local function luck(from: number, to: number): number
			dice = (dice * 16807) % 2147483647
			return from + (to - from) * dice / 2147483647
		end
		local function off(one: any, at: any): number
			local p, h = one.back * at, one.half
			return (p - Vector3.new(math.clamp(p.X, -h.X, h.X), math.clamp(p.Y, -h.Y, h.Y), math.clamp(p.Z, -h.Z, h.Z))).Magnitude
		end
		local played = 0
		for i = 1, 60 do
			local w, n, lens = field(), i % #List + 1, 9
			for _ = 1, 5 do
				local turn, far, high = luck(0, 2 * math.pi), luck(8, 18), luck(4, 16)
				w.box({ far * math.cos(turn), high / 2, far * math.sin(turn) }, { luck(1, 8), high, luck(1, 8) }, { yaw = luck(0, 360) })
			end
			if w.play(n) then
				played += 1
				while w.film do
					w.step(1 / 20)
					for k = 2, #w.solids do
						lens = math.min(lens, off(w.solids[k], w.eye.Position))
					end
				end
				t.check(lens > 0.1, "sorteio " .. i .. ": a câmera não entra em parede: " .. lens)
				free(w, "sorteio " .. i, 1)
			end
		end
		t.check(played > 40, "quase sempre cabe: " .. played .. " de 60")
	end

	-- quem está perto da câmera some só nesta tela, e volta
	do
		local w = field()
		local friend = w.person("amiga", -5, -3)
		w.play(5)
		w.run(2)
		t.eq(friend.Character.Head.LocalTransparencyModifier, 1, "a amiga na frente da câmera some")
		w.run(8)
		t.eq(friend.Character.Head.LocalTransparencyModifier, 0, "e volta")
		clean(w, "amiga")
	end
end
