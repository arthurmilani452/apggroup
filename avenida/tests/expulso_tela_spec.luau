--[[
	O segurança da casa na tela: o ladrão voando pela porta (HomeToss) e o segurança vivo no salão (HomeKeeper). Os dois módulos são os do jogo, com o
	TossActs e o KeeperActs de verdade; o relógio, a porta, os sons e a câmera são de mentira e ficam anotados. O desenho em si é conferido por foto.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

return function(t)
	local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
	t.env.CFrame, t.env.Vector3 = CFrame, Vector3
	local fake = luau.load(t.readFile("avenida/tools/preview/telacao.luau"), { debugName = "telacao" })()
	local Instance, signal = fake.Instance, fake.signal
	local Config, TossActs = t.require("ReplicatedStorage/Shared/Config"), t.require("ReplicatedStorage/Shared/TossActs")
	local KeeperActs = t.require("ReplicatedStorage/Shared/KeeperActs")
	local T = Config.HomeGuards.Toss
	local HIP = CFrame.new(0, -0.9, 0)
	-- a conta do SceneKit que põe em radianos uma pose em graus é a do jogo
	local kit = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/SceneKit.luau")
	local from = string.find(kit, "function SceneKit.Rad", 1, true) :: number
	local _, till = string.find(kit, "\nend\n", from, true)
	local Rad = luau.load("local SceneKit = {}\n" .. string.sub(kit, from, till) .. "\nreturn SceneKit.Rad", { debugName = "SceneKit.Rad" })()

	local function world(name: string): any
		local w: any = { now = 50, still = false, low = false, films = {}, poses = {}, sounds = {}, puffs = {}, doors = {}, bubbles = {}, moods = {}, warns = {}, later = {}, shakes = 0, stopped = 0, statues = {} }
		local function part(parent: any, called: string, size: any, cf: any): any
			local p = Instance.new("Part", parent)
			p.Name, p.Size, p.CFrame, p.AssemblyLinearVelocity = called, size, cf, Vector3.zero
			return p
		end
		local proxy = Instance.new("Folder")
		local plots, guards = Instance.new("Folder", proxy), Instance.new("Folder", proxy)
		plots.Name, guards.Name = "Plots", "Guards"
		local plot = Instance.new("Model", plots)
		plot.Name = "Plot1"
		w.frame = CFrame.new(60, 0.1, -40) * CFrame.Angles(0, 0.8, 0)
		part(plot, "Anchors", Vector3.one, w.frame)
		proxy.CurrentCamera = { CFrame = w.frame * CFrame.new(20, 10, 60) }
		w.camera = proxy.CurrentCamera
		local function body(parent: any, called: string, at: any): any
			local model = Instance.new("Model", parent)
			model.Name = called
			part(model, "HumanoidRootPart", Vector3.new(2, 2, 1), at)
			part(model, "Head", Vector3.new(1.2, 1.2, 1.2), at * CFrame.new(0, 1.6, 0))
			Instance.new("Humanoid", model).HipHeight = 2
			return model
		end
		w.body = body
		w.salon = w.frame * CFrame.new(0, 260, -20)
		function w.keeper(kind: string): any
			local model = body(guards, "Home1", w.salon * CFrame.new(6, 3, -9))
			model:SetAttribute("HomeGuard", 1)
			model:SetAttribute("Kind", kind)
			model:SetAttribute("Awake", false)
			model:SetAttribute("Chasing", false)
			return model
		end
		local people = Instance.new("Folder", proxy)
		local me, other = Instance.new("Player"), Instance.new("Player")
		me.UserId, other.UserId = 1, 2
		me.Character, other.Character = body(people, "eu", w.salon * CFrame.new(0, 3, 0)), body(people, "outro", w.salon * CFrame.new(2, 3, 0))
		me.CharacterAdded = signal()
		w.me, w.other = me, other
		local frames, effect = signal(), signal()
		w.effect = effect
		local fakes: any = {
			BodyAnim = {
				Links = function(character)
					return if character == w.stiff then nil else { Root = { C0 = HIP } }
				end,
				Pose = function(character, joints, weight)
					table.insert(w.poses, { who = character, joints = joints, weight = weight, t = w.now })
				end,
			},
			Cutscenes = { Film = function(at, extra)
				table.insert(w.films, { at = at, extra = extra })
				return true
			end },
			DoorFX = { Pass = function(which, def, seconds)
				table.insert(w.doors, { plot = which, def = def, seconds = seconds, t = w.now })
			end },
			FX = {
				Sound = function(called, at, volume) table.insert(w.sounds, { name = called, at = at, volume = volume, t = w.now }) end,
				Puff = function(at, kind) t.check(kind ~= nil, "a poeira existe"); table.insert(w.puffs, at) end,
				Folder = function() return w.effects end,
			},
			GuardLife = {
				Idle = function() return w.own == true, w.idle end,
				Act = function(_, kind) return if w.own then function(time) return { Own = { time, 0, 0 }, Kind = kind } end else nil end,
			},
			HomeScene = { Quiet = false }, Juice = { Shake = function() w.shakes += 1 end }, KnockFX = { Stop = function() w.stopped += 1 end },
			Mood = { Pop = function(kind) table.insert(w.moods, kind); return true end },
			SceneKit = {
				Still = function() return w.still end, Low = function() return w.low end, Rad = Rad,
				Bubble = function(at, called) table.insert(w.bubbles, { at = at, name = called }) end,
				Statue = function(_, folder)
					local statue = { Folder = folder, Places = {} }
					statue.Place = function(at, pose)
						table.insert(statue.Places, { at = at, pose = pose })
					end
					table.insert(w.statues, statue)
					return statue
				end,
			},
		}
		w.effects = Instance.new("Folder", proxy)
		w.scene = fakes.HomeScene
		local remotes = { WaitForChild = function() return { OnClientEvent = effect } end }
		local env = setmetatable({
			script = { Parent = { WaitForChild = function(_, k) return k end } },
			game = { GetService = function(_, service)
				return ({
					Workspace = proxy, RunService = { PreRender = frames },
					Players = { LocalPlayer = me, GetPlayerByUserId = function(_, id) return if id == 1 then me elseif id == 2 then other else nil end },
					ReplicatedStorage = { WaitForChild = function(_, k)
						return if k == "Remotes" then remotes else { WaitForChild = function(_, module) return module end }
					end },
				} :: any)[service] or error("serviço " .. service)
			end },
			require = function(k)
				return fakes[k] or t.require("ReplicatedStorage/Shared/" .. k)
			end,
			CFrame = CFrame, Vector3 = Vector3, Instance = Instance,
			os = { clock = function() return w.now end },
			task = { delay = function(seconds, fn) table.insert(w.later, { w.now + seconds, fn }) end },
			warn = function(...) table.insert(w.warns, table.concat({ ... }, " ")) end,
		}, { __index = getfenv() })
		w.module = luau.load(luau.compile(t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/" .. name .. ".luau")), { debugName = name, environment = env })()
		w.FX = fakes.FX
		w.module.Start()
		function w.step(dt: number)
			w.now += dt
			for i = #w.later, 1, -1 do
				if w.now >= w.later[i][1] then
					table.remove(w.later, i)[2]()
				end
			end
			frames:Fire(dt)
		end
		function w.run(seconds: number, each: (() -> ())?)
			for _ = 1, math.round(seconds * 60) do
				w.step(1 / 60)
				if each then
					each()
				end
			end
		end
		return w
	end
	-- onde o corpo desenhado está, pela junta da raiz que a cena escreveu
	local function drawn(w: any, who: any): any
		for i = #w.poses, 1, -1 do
			local p = w.poses[i]
			if p.who == who then
				return if p.joints then who.HumanoidRootPart.CFrame * HIP * p.joints.Root * HIP:Inverse() else nil, p
			end
		end
		return nil, nil
	end
	local function outside(w: any): any
		return w.frame * CFrame.new(T.To[1], 1.1, T.To[2]) * CFrame.Angles(0, 1, 0)
	end

	---------------------------------------------------------------- quem levou: dentro, a porta, o voo, o tombo, e tudo devolvido
	do
		local w = world("HomeToss")
		w.keeper("CasaTonhao")
		local body = w.me.Character
		body:SetAttribute("Knocked", true)
		body:SetAttribute("Tossed", 1)
		t.eq(#w.films, 1, "a cena começa no tombo")
		t.check(w.scene.Quiet, "sem o clarão de quem sai")
		local film = w.films[1]
		local cf, lens = film.at()
		local keeper = w.salon * CFrame.new(6, 3, -9)
		t.check((cf.Position - keeper.Position).Magnitude < 9 and lens > 45 and lens < 75, "a câmera está perto do segurança")
		t.check(cf.Position.Y < keeper.Position.Y and cf.LookVector.Y > 0, "de baixo para cima")
		w.run(T.At)
		t.eq(#w.doors, 0, "a porta ainda não abriu")
		-- o servidor o põe na calçada: a troca de lugar e o aviso, nesta ordem
		w.me:SetAttribute("HomeIn", 1)
		body.HumanoidRootPart.CFrame = outside(w)
		body.Head.CFrame = outside(w)
		w.me:SetAttribute("HomeIn", nil)
		body:SetAttribute("Tossed", nil)
		w.effect:Fire("Home", body, { step = "toss", plot = 1, by = 1, time = T.Fly })
		t.eq(#w.doors, 1, "uma porta só, mesmo com os dois avisos")
		t.eq(w.stopped, 1, "o nocaute do salão largou o corpo")
		local before, high, far, sawInside = nil, 0, 0, false
		local seen = nil
		w.run(TossActs.Length - 0.2, function()
			local at = drawn(w, body)
			local flat = w.frame:ToObjectSpace(at)
			high, far = math.max(high, flat.Y), math.max(far, flat.Z)
			if before then
				t.check((at.Position - before).Magnitude < 2.2, `o corpo pulou {(at.Position - before).Magnitude}`) -- a queda acelera até o chão: uns 120 studs por segundo no fim
			end
			before = at.Position
			sawInside = sawInside or (math.abs(flat.Z - 34) < 2 and flat.Y < 7) -- por cima do portão, nunca pelo meio dele
			local camera = film.at()
			t.check(camera ~= nil, "a cena segue até o fim")
			local eye = w.frame:ToObjectSpace(camera).Position
			t.check(eye.Y > 1.5, "a câmera acima do chão")
			seen = camera
		end)
		t.check(high > 12 and not sawInside, `voou por cima do portão ({high})`)
		local rest = w.frame:ToObjectSpace((drawn(w, body))).Position
		t.check(math.abs(rest.X - T.To[1]) < 0.5 and math.abs(rest.Z - T.To[2]) < 0.5, "caiu onde o servidor o pôs")
		t.check(seen ~= nil and w.shakes == 1 and #w.puffs == 3, "um tranco, três poeiras")
		local keepers = w.statues[1]
		t.check(keepers ~= nil and #keepers.Places > 60, "o segurança na porta")
		local best = -10
		for _, p in keepers.Places do
			local flat = w.frame:ToObjectSpace(p.at)
			best = math.max(best, flat.Z)
			t.check(math.abs(flat.X) < 0.1 and flat.LookVector.Z > 0.99, "no meio da porta, de frente para a rua")
		end
		t.check(best > -1.6 and best < 0, "chega até a soleira")
		w.run(0.4)
		t.check(film.at() == nil, "a câmera volta")
		film.extra.done()
		t.check(not w.scene.Quiet, "e o clarão volta a valer")
		local _, last = drawn(w, body)
		t.check(last.joints == nil and #w.effects:GetChildren() == 0, "o corpo é devolvido e a cópia some")
		local count = #w.poses
		w.run(1)
		t.eq(#w.poses, count, "nada fica ligado")
		t.eq(#w.warns, 0, tostring(w.warns[1]))
		t.eq(#w.sounds, 7, "os sons do voo, uma vez cada")
	end

	---------------------------------------------------------------- quem passa na rua: vê o outro voar; longe, nada; celular fraco, sem a cópia do segurança
	do
		local w = world("HomeToss")
		w.keeper("CasaZe")
		local function toss()
			w.other.Character:SetAttribute("Knocked", true)
			w.other.Character.HumanoidRootPart.CFrame = outside(w)
			w.effect:Fire("Home", w.other.Character, { step = "toss", plot = 1, by = 2, time = T.Fly })
		end
		w.camera.CFrame = CFrame.new(5000, 0, 0)
		toss()
		w.run(0.2)
		t.eq(#w.poses, 0, "longe demais: nada")
		w.camera.CFrame = w.frame * CFrame.new(20, 10, 60)
		w.low = true
		toss()
		w.run(0.3)
		t.check(#w.poses > 10 and #w.statues == 0 and #w.films == 0 and w.shakes == 0, "vê o voo, sem câmera e sem cópia")
		w.run(TossActs.Length)
		local _, last = drawn(w, w.other.Character)
		t.check(last.joints == nil, "devolvido")
		w.low = false
		toss()
		w.run(0.7)
		w.other.Character:SetAttribute("Knocked", false) -- levantou antes da hora
		w.run(0.05)
		_, last = drawn(w, w.other.Character)
		t.check(last.joints == nil and #w.effects:GetChildren() == 0, "levantou: larga na hora")
		w.stiff = w.other.Character -- um boneco sem as juntas novas
		local n = #w.poses
		toss()
		w.run(0.2)
		t.eq(#w.poses, n, "boneco antigo: sem voo e sem erro")
		t.eq(#w.warns, 0, tostring(w.warns[1]))
	end

	---------------------------------------------------------------- o servidor sumiu no meio; "menos movimento"
	do
		local w = world("HomeToss")
		w.keeper("CasaZe")
		w.me.Character:SetAttribute("Knocked", true)
		w.me.Character:SetAttribute("Tossed", 1)
		w.run(T.At + T.Late + 0.1)
		t.check(w.films[1].at() == nil, "a câmera não espera para sempre")
		w.run(TossActs.Length + 0.1)
		t.check(not w.scene.Quiet, "nada fica preso")
		w.still = true
		w.me.Character:SetAttribute("Tossed", nil)
		w.me.Character:SetAttribute("Tossed", 1)
		w.effect:Fire("Home", w.me.Character, { step = "toss", plot = 1, by = 1, time = T.Fly })
		w.run(0.3)
		t.check(#w.films == 1 and #w.poses == 0 and not w.scene.Quiet, "menos movimento: só o clarão de sempre")
		t.eq(#w.warns, 0, tostring(w.warns[1]))
	end

	---------------------------------------------------------------- o segurança no salão
	for _, level in Config.HomeGuards.Guard.Levels do
		local w = world("HomeKeeper")
		local model = w.keeper(level.Kind)
		w.run(0.5)
		t.eq(#w.poses, 0, "fora do salão ninguém mexe nele")
		w.me:SetAttribute("HomeIn", 1)
		local loop = KeeperActs.Loop[level.Kind]
		w.run(loop + 0.05)
		t.check(#w.poses > loop * 55, level.Kind .. " vivo no posto")
		local z, taps = 0, 0
		for _, beat in KeeperActs.Beats[level.Kind] do
			if beat[2] == "Z" then
				z += 1
			else
				taps += 1
			end
		end
		t.check(#w.bubbles == z and #w.sounds == taps, `{level.Kind}: as batidas da volta ({#w.bubbles} e {#w.sounds})`)
		model:SetAttribute("Awake", true)
		w.run(KeeperActs.WakeTime + 0.1)
		t.check(#w.moods == 1 and w.moods[1] == "Susto", "um susto só")
		t.check(w.poses[#w.poses].joints == nil, "acordado, quem anima é o Roblox")
		local n = #w.poses
		model:SetAttribute("Chasing", true)
		w.run(1)
		t.eq(#w.poses, n, "correndo, a cena não encosta nele")
		model:SetAttribute("Awake", false)
		model:SetAttribute("Chasing", false)
		model.HumanoidRootPart.AssemblyLinearVelocity = Vector3.new(9, 0, 0)
		w.run(0.5)
		t.eq(#w.poses, n, "andando de volta para o posto também não")
		model.HumanoidRootPart.AssemblyLinearVelocity = Vector3.zero
		w.run(0.5)
		t.check(#w.poses > n + 20, "voltou ao posto: o jeito de sempre")
		model:SetAttribute("Knocked", true)
		w.run(0.1)
		t.check(w.poses[#w.poses].joints == nil, "tonto: larga")
		model:SetAttribute("Knocked", false)
		w.run(0.2)
		w.me:SetAttribute("HomeIn", nil)
		w.run(0.1)
		t.check(w.poses[#w.poses].joints == nil, "saiu do salão: larga")
		-- o golpe da arma dele existe de verdade
		local Moves = t.require("ReplicatedStorage/Shared/WeaponMoves")
		for _ = 1, 3 do
			local name = w.FX.GuardSwing(model)
			t.check(Moves.Clips[name] ~= nil, `{level.Kind} bate com {name}`)
		end
		t.eq(#w.warns, 0, tostring(w.warns[1]))
	end

	-- o feito no Blender se mexe sozinho (GuardLife): daqui só o susto e, no tempo da mania dele, o Z e os barulhos
	for _, level in Config.HomeGuards.Guard.Levels do
		local w = world("HomeKeeper")
		w.own, w.idle = true, nil
		local model = w.keeper(level.Kind)
		w.me:SetAttribute("HomeIn", 1)
		w.run(0.5)
		t.check(#w.bubbles + #w.sounds == 0, "chegando pela porta: nada")
		local loop, beats = KeeperActs.Loop[level.Kind], #KeeperActs.Beats[level.Kind]
		local since = w.now
		local function idle() w.idle = w.now - since end
		w.run(loop * 2 - 0.05, idle)
		t.eq(#w.bubbles + #w.sounds, beats * 2, level.Kind .. ": duas voltas, no tempo da mania")
		w.idle = nil -- levou uma pancada no meio, e a mania recomeça
		w.run(0.3)
		since = w.now
		w.run(loop - 0.05, idle)
		t.eq(#w.bubbles + #w.sounds, beats * 3, level.Kind .. ": recomeçou do zero")
		w.idle = nil
		model:SetAttribute("Awake", true)
		w.run(1)
		model:SetAttribute("Gloat", true)
		w.run(0.5)
		t.check(#w.moods == 1 and #w.poses == 0, "o susto, e ninguém mexe no corpo dele")
		t.eq(w.FX.GuardSwing(model), nil, "o golpe é o dele")
		t.eq(#w.warns, 0, tostring(w.warns[1]))
	end

	---------------------------------------------------------------- na porta, limpando as mãos: o jeito do feito no Blender já vem em radianos (GuardLife.Act) e o da reserva em graus (KeeperActs)
	for _, own in { true, false } do
		local w = world("HomeToss")
		w.own = own
		w.keeper("CasaTonhao")
		w.me.Character:SetAttribute("Knocked", true)
		w.me.Character:SetAttribute("Tossed", 1)
		w.run(0.3)
		w.effect:Fire("Home", w.me.Character, { step = "toss", plot = 1, by = 1, time = T.Fly })
		w.run(3)
		local top = 0
		for _, place in w.statues[1].Places do
			for name, v in place.pose do
				if name ~= "Kind" then
					top = math.max(top, math.abs(v[1]), math.abs(v[2]), math.abs(v[3]))
				end
			end
		end
		t.check(top > 1 and top < math.pi, ("%s: o maior giro dele é de %.1f graus"):format(if own then "o do Blender" else "o da reserva", math.deg(top)))
		t.eq(#w.warns, 0, tostring(w.warns[1]))
	end
end
