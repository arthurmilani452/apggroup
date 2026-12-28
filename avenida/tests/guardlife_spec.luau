--[[
	A vida dos policiais e dos seguranças feitos no Blender, na tela: o GuardLife e o BodyAnim DE VERDADE (com o Shared/Crew e o BodyClips), num mundo de mentira
	(tools/preview/telacao: as peças e o relógio). Os clipes também são de mentira: um dente por tipo, para saber quem está mandando em cada junta.
	- parado, andando e correndo pela velocidade no chão; o susto e o golpe não param as pernas de quem corre;
	- bravo, boca aberta e olho fechado na hora certa, e a cara volta ao normal;
	- cai do jeito dele, fica sentado, levanta quando o servidor diz (Back) e volta a pé; quem chegou depois do tombo já o encontra sentado;
	- escorregou: levanta antes de o servidor o soltar; longe da câmera, nada disso custa nada; com "menos movimento" ele continua andando;
	- o chapéu pula no susto, no pânico e na corrida, e volta exatamente para o lugar dele;
	- quem dorme na mania dorme de olho fechado, e acorda quando vê alguém.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
local SHARED, SCREEN = "ReplicatedStorage/Shared/", "avenida/src/StarterPlayer/StarterPlayerScripts/"
local KINDS = { "Idle", "Walk", "Run", "Alert", "SwingA", "SwingB", "Hit", "Fall", "Up", "Tired", "Gloat", "Ready", "Arrive", "Panic" }
local LOOPS = { Idle = true, Walk = true, Run = true, Tired = true, Panic = true }
local OVER = { Alert = 3, SwingA = 3, SwingB = 3, Hit = 3, Gloat = 3, Ready = 3, Arrive = 3, Panic = 3, Up = 4, Fall = 4 }
local TIME = { Alert = 0.55, SwingA = 0.5, SwingB = 0.5, Hit = 0.35, Up = 0.9, Gloat = 1.6, Ready = 0.45, Arrive = 0.9, Fall = 1.6 }

return function(t)
	local kit = luau.load(t.readFile("avenida/tools/preview/telacao.luau"), { debugName = "telacao" })()
	local Instance, signal, Node = kit.Instance, kit.signal, kit.Node
	local Config, BodyClips = t.require(SHARED .. "Config"), t.require(SHARED .. "BodyClips")
	local L = Config.GuardLook.Life

	local function World(spec: any?): any
		local w: any = { now = 500, later = {}, asleep = {}, warns = {}, faces = {}, eyes = {}, sounds = {}, eye = Vector3.new(0, 10, 0), space = Instance.new("Folder") }
		function Node:IsDescendantOf(other: any): boolean
			local up = self.Parent
			while up do
				if up == other or up == w.space then
					return true
				end
				up = up.Parent
			end
			return false
		end
		local function person(id: string): any
			return { Id = id, Kind = "Novato", Scale = { 1, 1 }, Wink = { "HeadPisca" }, Calm = { "HeadSobra" }, Angry = { "HeadBrava" }, Scream = "HeadBoca", Swing = { Sound = "Hit_Chinelo", Volume = 0.5, Speed = 1.2 }, Wear = {} }
		end
		local config: any = setmetatable({ PoliceLook = { People = { person("Um") } }, StaffLook = { People = { person("Dois") } }, -- (o de chapéu)
			 EliteLook = { People = {} }, KeeperLook = { People = {} } }, { __index = Config })
		w.person = config.PoliceLook.People[1]
		config.StaffLook.People[1].Hat = { "HeadGorro" }
		config.EliteLook.People[1] = person("Tres") -- (o que dorme em pé)
		-- cada tipo põe um número só dele no pescoço e no quadril: 1 grau = o primeiro da lista
		local clips = table.clone(BodyClips.Clips)
		w.clips = clips
		local mine: any = setmetatable({ Clips = clips, Get = function(name) return clips[name] end }, { __index = BodyClips })
		local function crew(prefix: string): any
			local m: any = { Kinds = {} }
			for _, kind in KINDS do
				m.Kinds[kind] = true
			end
			m.Name = function(id, kind) return prefix .. id .. kind end
			if prefix == "Seg" then
				m.Hat = function(_, kind, u)
					w.phase = u
					return if kind == "Alert" then 0.5 elseif kind == "Panic" then 0.6 elseif kind == "Run" then 0.1 else 0, 0
				end
			end
			if prefix == "Eli" then -- dorme na primeira metade da mania
				m.Eyes = function(_, kind, u) return if kind == "Idle" and u < 0.5 then 0 else 1 end
			end
			m.Rate = function(_, kind, speed) return if kind == "Walk" then speed / 4 elseif kind == "Run" then speed / 8 else 1 end
			m.Register = function(into, look)
				for _, who in look.People do
					for n, kind in KINDS do
						local pose = { Neck = { n, 0, 0 }, RightHip = { n, 0, 0 }, Waist = { 0, 0, 0 }, Root = { 0, 0, 0 } }
						local last = { Neck = pose.Neck, RightHip = pose.RightHip, Waist = { 40, 0, 0 }, Root = pose.Root } -- a cintura mexe: dá para ver se o clipe corre
						into[m.Name(who.Id, kind)] = {
							Length = TIME[kind] or 1, Looped = LOOPS[kind], Priority = OVER[kind] or if kind == "Idle" then 0.5 else 1, In = 0.05, Out = 0.05,
							HoldAt = if kind == "Fall" then 1.2 else nil, Keys = { { T = 0, Pose = pose }, { T = TIME[kind] or 1, Pose = last } },
						}
					end
				end
			end
			return m
		end
		local me = Instance.new("Player")
		w.me = me
		me.PlayerAdded = signal()
		local frames, before = signal(), signal()
		local proxy = setmetatable({
			WaitForChild = function(_, name) return w.space:FindFirstChild(name) end, FindFirstChild = function(_, name) return w.space:FindFirstChild(name) end,
		}, { __index = function(_, key) return if key == "CurrentCamera" then { CFrame = CFrame.new(w.eye) } else nil end, __eq = function() return false end })
		for _, name in { "Guards", "Police" } do
			local folder = Instance.new("Folder")
			folder.Name, folder.ChildAdded, folder.Parent = name, signal(), w.space
		end
		local made: { [string]: any } = {
			Config = config, BodyClips = mine, PoliceClips = crew("Pol"), StaffClips = crew("Seg"), EliteClips = crew("Eli"), KeeperClips = crew("Cas"),
			FX = { Sound = function(name) table.insert(w.sounds, name) end },
			Pedestrians = {
				Face = function(model, on) table.insert(w.faces, { model = model, on = on }) end,
				Eyes = function(_, k) table.insert(w.eyes, k) end,
			},
		}
		w.FX = made.FX
		local env: any
		env = setmetatable({
			script = { Parent = { WaitForChild = function(_, k) return k end } },
			game = { GetService = function(_, service)
				return ({
					Workspace = w.space, RunService = { PreRender = frames, PreSimulation = before }, ContentProvider = {},
					Players = { LocalPlayer = me, GetPlayerFromCharacter = function() return nil end },
					ReplicatedStorage = { WaitForChild = function() return { WaitForChild = function(_, name) return name end } end },
				} :: any)[service] or error("a tela pediu o serviço " .. service)
			end },
			workspace = proxy, Instance = Instance, CFrame = CFrame, Vector3 = Vector3, Enum = roblox.Enum, Color3 = roblox.Color3,
			os = { clock = function() return w.now end },
			math = setmetatable({ random = function() return 0.5 end }, { __index = math }),
			task = {
				spawn = function(f, ...) f(...) end,
				wait = function() -- quem espera volta no fim do quadro; fora dos testes de quem chega em pedaços, ninguém espera
					if w.slow then
						table.insert(w.asleep, coroutine.running())
						coroutine.yield()
					end
				end,
				delay = function(seconds, fn) table.insert(w.later, { w.now + seconds, fn }) end,
			},
			typeof = function(v) return if type(v) == "table" and rawget(v, "kids") then "Instance" else type(v) end,
			warn = function(...) table.insert(w.warns, table.concat({ ... } :: any, " ")) end,
		}, { __index = getfenv() })
		env.require = function(name: string): any
			if made[name] == nil then
				local path = SCREEN .. name .. ".luau"
				made[name] = if name == "BodyAnim" or name == "GuardLife" or name == "ClipCook" or name == "CopLights" then luau.load(luau.compile(t.readFile(path)), { debugName = name, environment = env })() else t.require(SHARED .. name)
			end
			return made[name]
		end
		-- o Workspace da tela é a própria pasta do mundo: a câmera vai junto
		w.space.CurrentCamera = { CFrame = CFrame.new(w.eye) }
		w.space.WaitForChild = nil
		function Node:WaitForChild(name: string): any
			return self:FindFirstChild(name)
		end

		-- um boneco: raiz, cabeça, as duas juntas que os clipes mexem e a cara. O que estiver em `late` só chega quando chamarem a segunda função; `more` = outras peças; `joints` = outras juntas
		function w.new(folder: string, body: string?, x: number?, late: { string }?, marks: { [string]: any }?, more: { string }?, joints: { string }?): (any, () -> ())
			local m = Instance.new("Model")
			local function part(name: string, parent: any): any
				local p = Instance.new("Part")
				p.Name, p.Parent = name, parent
				return p
			end
			local root = part("HumanoidRootPart", m)
			root.Size, root.CFrame = Vector3.new(2, 2, 1), CFrame.new(x or 0, 3, 0)
			part("Head", m)
			for _, joint in joints or { "Neck", "RightHip", "Waist", "Root" } do
				local j = Instance.new("Motor6D")
				j.Name, j.Transform, j.Parent = joint, CFrame.identity, m
			end
			local wear = Instance.new("Folder")
			wear.Name, wear.Parent = "Wear", m
			for _, label in { "HeadPisca", "HeadSobra", "HeadBrava" } do
				part(label, wear).Transparency = if label == "HeadSobra" then 0 else 1
			end
			for _, label in more or {} do
				local p = part(label, wear)
				p.Material, p.Color = roblox.Enum.Material.SmoothPlastic, roblox.Color3.new(0.2, 0.3, 0.4)
			end
			local weld = Instance.new("Weld")
			weld.C0, weld.Parent = CFrame.new(0, 1, 0), part("HeadGorro", wear)
			m:SetAttribute("Body", body)
			m:SetAttribute("Health", 100)
			m:SetAttribute("Whole", #m:GetDescendants())
			for key, value in marks or {} do
				m:SetAttribute(key, value)
			end
			m.DescendantAdded = signal()
			local rest = {}
			for _, name in late or {} do
				local piece = m:FindFirstChild(name)
				piece.Parent = nil
				table.insert(rest, piece)
			end
			m.Parent = w.space:FindFirstChild(folder)
			coroutine.wrap(function()
				w.space:FindFirstChild(folder).ChildAdded:Fire(m)
			end)()
			return m, function()
				for _, piece in rest do
					piece.Parent = m
					m.DescendantAdded:Fire(piece)
				end
			end
		end
		w.speed = {} :: { [any]: number }
		function w.run(seconds: number)
			local dt = 1 / 60
			for _ = 1, math.round(seconds / dt) do
				w.now += dt
				w.space.CurrentCamera = { CFrame = CFrame.new(w.eye) }
				for m, v in w.speed do
					m.HumanoidRootPart.CFrame += Vector3.new(v * dt, 0, 0)
				end
				for i = #w.later, 1, -1 do
					if w.now >= w.later[i][1] then
						table.remove(w.later, i)[2]()
					end
				end
				before:Fire()
				frames:Fire(dt)
				local awake = w.asleep
				w.asleep = {}
				for _, thread in awake do
					local ok, err = coroutine.resume(thread)
					t.check(ok, tostring(err))
				end
			end
		end
		-- quem manda na junta: o tipo do clipe (o ângulo é o número dele)
		function w.says(m: any, joint: string): string
			local x = m:FindFirstChild(joint).Transform:ToOrientation()
			return KINDS[math.round(math.deg(x))] or "nada"
		end
		w.Life = env.require("GuardLife")
		w.Anim = env.require("BodyAnim")
		w.Life.Start()
		return w
	end

	---------------------------------------------------------------- parado, andando, correndo
	local w = World()
	local cop = w.new("Police", "Um")
	w.run(0.3)
	t.eq(w.says(cop, "Neck"), "Idle", "no posto, a mania dele")
	t.check(cop.Wear.HeadSobra.Transparency == 0 and cop.Wear.HeadBrava.Transparency == 1, "de cara calma")
	w.speed[cop] = 6.5
	w.run(0.6)
	t.eq(w.says(cop, "Neck"), "Walk")
	t.eq(w.says(cop, "RightHip"), "Walk")
	local walk = w.Life.Lives[cop].Walk
	local at = walk.at
	w.run(1)
	t.check(math.abs(walk.at - at - 6.5 / 4) < 0.05, ("a passada anda com o chão (%.2f)"):format(walk.at - at))
	w.speed[cop] = nil
	w.run(0.6)
	t.eq(w.says(cop, "Neck"), "Idle", "parou")
	-- a conta de um clipe é feita aos poucos (Start): antes da vez dele ninguém a pede de uma vez, que engasga o jogo
	local slow = w.clips.PolUmWalk
	slow.Make = function()
		error("a conta do clipe inteira, num quadro só")
	end
	w.speed[cop] = 6.5
	w.run(0.4)
	t.check(w.Life.Lives[cop].Kind == nil, "sem a conta pronta, espera parado")
	slow.Make = nil
	w.run(0.6)
	t.eq(w.says(cop, "Neck"), "Walk", "ficou pronta: anda")
	w.speed[cop] = nil
	w.run(0.6)

	---------------------------------------------------------------- viu o ladrão
	cop:SetAttribute("Chasing", true)
	w.run(0.2)
	t.eq(w.says(cop, "Neck"), "Alert", "o susto")
	t.eq(w.says(cop, "RightHip"), "Alert", "parado, com o corpo inteiro")
	t.check(cop.Wear.HeadBrava.Transparency == 0 and cop.Wear.HeadSobra.Transparency == 1, "a sobrancelha de bravo")
	t.check(#w.faces == 1 and w.faces[1].on == true, "a boca aberta")
	w.speed[cop] = 24
	w.run(1)
	t.eq(w.says(cop, "Neck"), "Run")
	t.check(#w.faces == 2 and w.faces[2].on == false, "e fecha")
	-- o golpe: os braços batem e as pernas continuam correndo; um de cada jeito, com o som da arma dele
	t.eq(w.FX.GuardSound(cop), w.person.Swing)
	t.eq(w.FX.GuardSound(nil), nil)
	w.Anim.Play(cop, "Punch")
	w.run(0.2)
	t.eq(w.says(cop, "Neck"), "SwingA")
	t.eq(w.says(cop, "RightHip"), "Run", "as pernas são de quem corre")
	w.run(0.6)
	w.Anim.Play(cop, "Punch")
	w.run(0.2)
	t.eq(w.says(cop, "Neck"), "SwingB", "o outro golpe")
	w.run(1)
	-- perdeu e achou de novo logo depois: não se assusta a cada vez
	cop:SetAttribute("Chasing", false)
	w.run(0.1)
	cop:SetAttribute("Chasing", true)
	w.run(0.2)
	t.eq(w.says(cop, "Neck"), "Run")
	-- levou uma
	cop:SetAttribute("Health", 60)
	w.run(0.15)
	t.eq(w.says(cop, "Neck"), "Hit")
	t.eq(cop.Wear.HeadPisca.Transparency, 0, "fecha o olho")
	w.run(0.6)
	t.eq(cop.Wear.HeadPisca.Transparency, 1)

	---------------------------------------------------------------- nocaute: cai, senta, levanta e volta a pé
	w.speed[cop] = nil
	cop:SetAttribute("Chasing", false)
	cop:SetAttribute("Health", 0)
	cop:SetAttribute("Knocked", true)
	w.Anim.Play(cop, "Dizzy", { seconds = 20 }) -- (o efeito Dizzy do servidor)
	w.run(0.3)
	t.eq(w.says(cop, "Neck"), "Fall")
	t.eq(cop.Wear.HeadBrava.Transparency, 1, "ninguém fica bravo tonto")
	w.run(6)
	t.eq(w.says(cop, "Neck"), "Fall", "sentado")
	w.Anim.Play(cop, "Punch")
	w.run(0.2)
	t.eq(w.says(cop, "Neck"), "Fall", "no chão ninguém bate")
	cop:SetAttribute("Back", true)
	w.run(0.3)
	t.eq(w.says(cop, "Neck"), "Up", "levanta")
	w.speed[cop] = 7
	w.run(1.2)
	t.eq(w.says(cop, "Neck"), "Walk", "e volta a pé, ainda nocauteado para o servidor")
	cop:SetAttribute("Back", nil)
	cop:SetAttribute("Knocked", false)
	cop:SetAttribute("Health", 100)
	w.run(0.3)
	t.eq(w.says(cop, "Neck"), "Walk")

	---------------------------------------------------------------- escorregou na banana: levanta antes de o servidor o soltar
	w.speed[cop] = nil
	w.run(0.5)
	w.Anim.Play(cop, "Slip", { seconds = 2 })
	w.run(0.8)
	t.eq(w.says(cop, "Neck"), "Fall")
	w.run(2 - 0.8 - L.Up + 0.25)
	t.eq(w.says(cop, "Neck"), "Up")
	w.run(1.5)
	t.eq(w.says(cop, "Neck"), "Idle")

	---------------------------------------------------------------- comemora, bufa, e o bote sai do jeito dele
	cop:SetAttribute("Gloat", true)
	w.run(0.3)
	t.eq(w.says(cop, "Neck"), "Gloat")
	cop:SetAttribute("Gloat", nil)
	w.run(2)
	cop:SetAttribute("Tired", true)
	w.run(0.3)
	t.eq(w.says(cop, "Neck"), "Tired")
	cop:SetAttribute("Tired", nil)
	local stop = w.Anim.Play(cop, "DiveReady", { seconds = 0.45 })
	w.run(0.2)
	t.eq(w.says(cop, "Neck"), "Ready")
	t.check(stop ~= nil, "e quem pediu pode parar")
	w.run(1)
	t.eq(w.says(cop, "Neck"), "Idle")
	t.eq(#w.warns, 0, table.concat(w.warns, "\n"))

	---------------------------------------------------------------- quem chegou depois do tombo
	local late = w.new("Guards", "Dois", 10)
	late:SetAttribute("Knocked", true)
	w.run(1)
	t.eq(w.says(late, "Neck"), "Fall", "já sentado, sem o aviso do servidor")
	late:SetAttribute("Back", true)
	w.run(0.3)
	t.eq(w.says(late, "Neck"), "Up")

	---------------------------------------------------------------- o reforço vai embora: nocauteado e de pé no mesmo instante, sem cair
	local extra = w.new("Guards", "Dois", 14)
	w.run(0.3)
	extra:SetAttribute("Knocked", true)
	extra:SetAttribute("Back", true)
	w.speed[extra] = 6
	w.run(0.5)
	t.eq(w.says(extra, "Neck"), "Walk")

	---------------------------------------------------------------- a porta dos fundos: o servidor o põe em frente a ela; quem sai de dentro (e volta para dentro) é o desenho
	local X, AI = Config.GuardAI.Extra, Config.GuardAI
	local function off(m: any): number -- quantos studs o desenho está para trás do lugar dele (+Z = as costas dele, a porta)
		return m:FindFirstChild("Root").Transform.Position.Z
	end
	local fresh = w.new("Guards", "Dois", 18)
	fresh:SetAttribute("Arrive", true)
	w.run(1 / 60)
	t.check(off(fresh) > X.Deep * 0.7, ("nasce lá dentro (%.2f)"):format(off(fresh)))
	local before, most = off(fresh), 0
	for _ = 1, math.round(X.In * 60) do
		w.run(1 / 60)
		t.check(off(fresh) <= before + 1e-6, "só vem para a frente")
		most = math.max(most, before - off(fresh)); before = off(fresh)
	end
	t.check(most < 0.7, ("sem salto (%.2f studs num quadro)"):format(most))
	t.check(math.abs(off(fresh)) < 0.02, "e para no lugar dele")
	t.eq(w.says(fresh, "Neck"), "Arrive")
	w.run(1)
	t.eq(w.says(fresh, "Neck"), "Idle")
	-- viu alguém no meio do tropeço: o susto por cima não o puxa de volta para o lugar
	local hasty = w.new("Guards", "Dois", 22)
	hasty:SetAttribute("Arrive", true)
	w.run(0.1)
	local inside = off(hasty)
	hasty:SetAttribute("Chasing", true)
	w.run(1 / 60)
	t.check(inside > 1 and inside - off(hasty) < 0.7, ("o susto o acompanha (%.2f → %.2f)"):format(inside, off(hasty)))
	w.run(X.In)
	t.check(math.abs(off(hasty)) < 0.02)
	-- a volta: parado no lugar (o servidor o prendeu), anda para dentro da parede
	fresh:SetAttribute("Arrive", nil)
	fresh:SetAttribute("Leave", 6)
	w.run(0.5)
	t.eq(w.says(fresh, "Neck"), "Walk", "indo embora, com o passo de quem anda")
	t.check(math.abs(off(fresh) + 0.5 * AI.Back.Speed) < 0.3, ("na velocidade de volta (%.2f)"):format(off(fresh)))
	w.run(2)
	t.check(math.abs(off(fresh) + 6) < 0.02, ("e some no fundo, sem passar dele (%.2f)"):format(off(fresh)))
	fresh.Parent = nil
	t.eq(#w.warns, 0, table.concat(w.warns, "\n"))

	---------------------------------------------------------------- o chapéu pula na cabeça, e volta para o lugar
	local capped = w.new("Guards", "Dois", 26)
	local function up(): number
		return capped.Wear.HeadGorro:FindFirstChildOfClass("Weld").C0.Position.Y - 1
	end
	w.run(0.5)
	t.eq(up(), 0, "no posto, quieto")
	capped:SetAttribute("Chasing", true)
	w.run(0.1)
	t.check(math.abs(up() - 0.5) < 1e-6, ("o susto o faz pular (%.2f)"):format(up()))
	w.run(TIME.Alert)
	t.eq(up(), 0, "acabou o susto: no lugar")
	w.speed[capped] = 24
	w.run(0.6)
	local phase = w.phase
	w.run(0.1)
	t.check(math.abs(up() - 0.1) < 1e-6 and w.phase > phase, "correndo, quica com a passada")
	w.speed[capped] = nil
	capped:SetAttribute("Chasing", false)
	w.run(1)
	t.eq(up(), 0, "parou")
	w.Anim.Play(capped, "Panic", { seconds = 2 })
	w.run(1.9)
	t.eq(w.says(capped, "Neck"), "Panic")
	t.check(math.abs(up() - 0.6) < 1e-6, "o pânico inteiro")
	w.run(0.4)
	t.eq(up(), 0)
	w.Anim.Play(capped, "Panic", { seconds = 5 })
	w.run(0.3)
	capped:SetAttribute("Knocked", true)
	w.run(0.1)
	t.eq(up(), 0, "caiu: quem o faz voar agora é o nocaute")
	t.eq(#w.warns, 0, table.concat(w.warns, "\n"))

	---------------------------------------------------------------- longe não custa nada; o corpo de sempre fica com o soco de sempre
	w.eye = Vector3.new(0, 10, Config.BodyAnim.Far + 60)
	w.run(0.5)
	t.eq(w.Life.Lives[cop].Kind, nil)
	t.eq(w.says(cop, "Neck"), "nada")
	w.eye = Vector3.new(0, 10, 0)
	w.run(0.5)
	t.eq(w.says(cop, "Neck"), "Idle", "voltou para perto")
	local plain = w.new("Police", nil, -8)
	w.run(0.2)
	t.eq(w.Life.Lives[plain], nil)
	t.check(w.Anim.Play(plain, "Punch") ~= nil, "o de blocos bate como sempre")
	cop.Parent = nil
	w.run(0.1)
	t.eq(w.Life.Lives[cop], nil, "sumiu: esquece")

	---------------------------------------------------------------- "menos movimento": a mania para, o andar não
	local calm = World()
	calm.me:SetAttribute("LessMotion", true)
	local guard = calm.new("Guards", "Dois")
	calm.speed[guard] = 6.5
	calm.run(0.6)
	t.eq(calm.says(guard, "Neck"), "Walk")
	local function waist(): number
		return (guard:FindFirstChild("Waist").Transform:ToOrientation())
	end
	local one = waist()
	calm.run(0.1)
	t.check(math.abs(waist() - one) > 0.01, "o passo não congela")
	calm.speed[guard] = nil
	calm.run(1)
	one = waist()
	calm.run(0.1)
	t.check(calm.says(guard, "Neck") == "Idle" and math.abs(waist() - one) < 1e-4, "a mania, sim")
	t.eq(#calm.warns, 0, table.concat(calm.warns, "\n"))

	---------------------------------------------------------------- quem dorme na mania dorme de olho fechado, sem piscar; viu alguém, abre
	do
		local v = World()
		local zzz = v.new("Guards", "Tres")
		zzz:SetAttribute("Health", 4)
		v.run(3.2)
		local shut, awake = 0, 0
		for i, k in v.eyes do
			shut += if k == 0.12 then 1 else 0
			awake += if k == 1 then 1 else 0
			t.check(i == 1 or v.eyes[i - 1] ~= k, "a tela mexeu no olho à toa")
		end
		t.check(shut >= 3 and shut <= 4 and awake >= 3 and awake <= 4, ("fecha e abre uma vez por volta (%d e %d)"):format(shut, awake))
		zzz:SetAttribute("Chasing", true)
		v.run(0.2)
		table.clear(v.eyes)
		v.run(2)
		t.eq(table.find(v.eyes, 0.12) ~= nil and #v.eyes > 6, false, "correndo atrás de alguém não cochila")
		local still = World()
		still.me:SetAttribute("LessMotion", true)
		still.new("Guards", "Tres")
		still.run(3)
		t.eq(#still.eyes, 1, "com menos movimento o corpo fica parado dormindo, e o olho também")
		t.eq(still.eyes[1], 0.12)
	end

	---------------------------------------------------------------- longe, menos desenhos; mas quem tem animação do Roblox tocando é desenhado sempre
	do
		local function draws(away: number, playing: boolean?): number
			local v = World()
			local m = v.new("Police", "Um", away)
			local h = Instance.new("Humanoid")
			h.Health, h.Parent = 100, m
			local animator = Instance.new("Animator")
			animator.Parent = h
			function animator.GetPlayingAnimationTracks()
				return if playing then { {} } else {}
			end
			v.run(1)
			local joint = m:FindFirstChild("Waist")
			local before, count = nil :: any, 0
			for _ = 1, 60 do
				v.run(1 / 60)
				local x = select(1, joint.Transform:ToOrientation())
				count += if before and math.abs(x - before) > 1e-6 then 1 else 0
				before = x
			end
			return count
		end
		local near, far, farther = draws(10), draws(70), draws(110)
		t.check(near >= 58, ("de perto, todos os quadros (%d)"):format(near))
		t.check(far >= 28 and far <= 32, ("a 70 studs, um sim, outro não (%d)"):format(far))
		t.check(farther >= 13 and farther <= 17, ("a 110, um em cada quatro (%d)"):format(farther))
		t.check(draws(70, true) >= 58, "com uma animação do Roblox por baixo, todos")
	end

	---------------------------------------------------------------- o boneco novo chega na tela em pedaços: só entra na conta inteiro
	do
		local v = World()
		v.slow = true
		local late, rest = v.new("Police", "Um", 0, { "HumanoidRootPart", "Neck", "Wear" })
		v.run(3 / 60)
		t.check(v.Life.Lives[late] == nil, "pela metade, ainda não")
		rest()
		v.speed[late] = 24
		v.run(1)
		t.eq(v.says(late, "Neck"), "Run", "chegou o resto: corre com as pernas dele, em vez de deslizar duro até ser apagado")
		-- o reforço nasce parado em frente à porta: pela metade, escondido; inteiro, já aparece lá dentro
		local spare, more = v.new("Guards", "Dois", 18, { "Head", "Root" }, { Arrive = true })
		v.run(3 / 60)
		t.check(v.Life.Lives[spare] == nil and spare.HumanoidRootPart.LocalTransparencyModifier == 1, "o reforço pela metade: escondido")
		more()
		t.eq(spare.Head.LocalTransparencyModifier, 1, "e a peça que chega depois também")
		v.run(1 / 60)
		t.eq(spare.Head.LocalTransparencyModifier, 0, "inteiro: aparece")
		t.check(off(spare) > X.Deep * 0.7, ("e já lá dentro (%.2f)"):format(off(spare)))
		-- a peça que nunca chega não o deixa de fora para sempre
		local torn = v.new("Police", "Um", 40, { "Head" })
		v.run(Config.BodyAnim.Arrive - 0.2)
		t.check(v.Life.Lives[torn] == nil)
		v.run(0.4)
		t.eq(v.says(torn, "Neck"), "Idle", "passou o prazo: vai com o que tem")
		t.eq(#v.warns, 0, table.concat(v.warns, "\n"))
	end

	---------------------------------------------------------------- caiu ou se levantou longe da câmera: de perto ele está como o servidor diz
	do
		local far, near = Vector3.new(0, 10, Config.BodyAnim.Far + 60), Vector3.new(0, 10, 0)
		local function knock(v: any, m: any, told: boolean)
			m:SetAttribute("Health", 0)
			m:SetAttribute("Knocked", true)
			if told then
				v.Anim.Play(m, "Dizzy", { seconds = 20 })
			end
		end
		local function heal(m: any)
			m:SetAttribute("Knocked", false)
			m:SetAttribute("Health", 100)
		end
		-- caiu de perto, a câmera foi embora e ele se levantou: na volta já está de pé, em vez de se levantar do chão outra vez
		local v = World()
		local m = v.new("Police", "Um")
		v.run(0.5)
		knock(v, m, true)
		v.run(1.5)
		t.eq(v.says(m, "Neck"), "Fall")
		v.eye = far
		v.run(1)
		heal(m)
		v.run(3)
		v.eye = near
		v.run(0.3)
		t.eq(v.says(m, "Neck"), "Idle", "a câmera voltou: de pé")
		-- caiu e se levantou longe; depois cai de perto e o aviso da queda se perde: a tela o senta do mesmo jeito
		v = World()
		m = v.new("Police", "Um")
		v.run(0.5)
		v.eye = far
		v.run(0.5)
		knock(v, m, true)
		v.run(3)
		heal(m)
		v.run(1)
		v.eye = near
		v.run(1)
		knock(v, m, false)
		v.run(1)
		t.eq(v.says(m, "Neck"), "Fall", "sem o aviso, senta")
		t.eq(#v.warns, 0, table.concat(v.warns, "\n"))
	end

	---------------------------------------------------------------- o que acende na tropa nova: o olho e a sirene, só de quem está vendo o ladrão
	do
		local NEON, flash = roblox.Enum.Material.Neon, Config.TroopLook.Glow.Flash
		local v = World()
		local m = v.new("Police", "Um", 0, nil, { Dress = "Rua" }, { "HeadOlho", "HeadPupila", "TorsoSirene", "TorsoGiro" })
		local plain = v.new("Police", "Um", 4, nil, nil, { "HeadOlho" })
		local wear = m.Wear
		local function lit(label: string): boolean
			return wear:FindFirstChild(label).Material == NEON
		end
		-- quantas vezes a vermelha acende em tantos segundos
		local function blinks(seconds: number): number
			local n, was = 0, lit("TorsoSirene")
			for _ = 1, math.round(seconds * 60) do
				v.run(1 / 60)
				local is = lit("TorsoSirene")
				n += if is and not was then 1 else 0
				t.check(is or lit("TorsoGiro"), "uma das duas está sempre acesa")
				was = is
			end
			return n
		end
		v.run(0.5)
		t.check(not lit("HeadOlho") and not lit("TorsoSirene") and not lit("TorsoGiro"), "na ronda, tudo apagado")
		m:SetAttribute("Chasing", true)
		plain:SetAttribute("Chasing", true)
		v.run(0.1)
		t.check(lit("HeadOlho") and not lit("HeadPupila"), "viu o ladrão: o olho acende, a pupila não")
		t.check(plain.Wear.HeadOlho.Material ~= NEON, "quem não é da tropa nova não acende")
		local n = blinks(3)
		t.check(n >= 4 and n / 3 < 3 and math.abs(n - 3 / (2 * flash)) <= 1, `a sirene alterna, e são menos de três piscadas por segundo ({n} em 3 s)`)
		for _, mark in { "LessMotion", "LowGfx" } do
			v.me:SetAttribute(mark, true)
			v.run(0.05)
			t.check(blinks(1.5) == 0 and lit("TorsoSirene") and lit("TorsoGiro") and lit("HeadOlho"), mark .. ": acesa, sem piscar")
			v.me:SetAttribute(mark, nil)
		end
		v.eye = Vector3.new(0, 10, Config.BodyAnim.Far + 60)
		v.run(0.05)
		t.check(blinks(1) == 0 and lit("HeadOlho") and lit("TorsoSirene") and lit("TorsoGiro"), "de longe, acesa sem piscar: a tela não gasta com ela")
		v.eye = Vector3.new(0, 10, 0)
		m:SetAttribute("Health", 0)
		m:SetAttribute("Knocked", true)
		v.run(0.2)
		t.check(not lit("HeadOlho") and not lit("TorsoSirene") and not lit("TorsoGiro"), "caiu: apaga")
		m:SetAttribute("Knocked", false)
		m:SetAttribute("Health", 100)
		v.run(0.2)
		t.check(lit("HeadOlho"), "levantou e ainda o vê: acende de novo")
		m:SetAttribute("Chasing", false)
		v.run(0.1)
		t.check(not lit("HeadOlho") and not lit("TorsoSirene") and not lit("TorsoGiro"), "perdeu o ladrão: apaga")
		t.check(wear.HeadOlho.Material == roblox.Enum.Material.SmoothPlastic and math.abs(wear.HeadOlho.Color.R - 0.2) < 0.01, "e volta ao que era")
		t.eq(#v.warns, 0, table.concat(v.warns, "\n"))
	end

	---------------------------------------------------------------- a fera da polícia: o mesmo GuardLife, com a ficha, as juntas e os clipes DE VERDADE dela
	do
		local ONCA, GAIT = Config.BeastLook.People[1], t.require(SHARED .. "BeastClips").Gaits
		local names = {}
		for _, j in t.require(SHARED .. "BeastRig").Joints(Config.BeastLook.Rig) do
			table.insert(names, j.name)
		end
		local v = World()
		local m = v.new("Police", ONCA.Id, 0, nil, { Dress = ONCA.Id }, { "HeadOlho", "HeadIris", "HeadPupila", "HeadLuz", "TorsoSirene", "TorsoGiro" }, names)
		local function turn(joint: string): (number, number)
			local x, y = m:FindFirstChild(joint).Transform:ToOrientation()
			return math.deg(x), math.deg(y)
		end
		-- a junta que mais virou num tempo, e quanto
		local function swing(joint: string, seconds: number): number
			local low, high = math.huge, -math.huge
			for _ = 1, math.round(seconds * 30) do
				v.run(1 / 30)
				local x = turn(joint)
				low, high = math.min(low, x), math.max(high, x)
			end
			return high - low
		end
		v.run(0.5)
		t.check(swing("Spine", 3) < 12 and m.Wear.HeadOlho.Material ~= roblox.Enum.Material.Neon, "na ronda, em pé: respira, de olhos apagados")
		v.speed[m] = GAIT.Walk.Step * 2
		v.run(0.8)
		t.check(swing("FrontR", 1.2) > 14 and swing("HindL", 1.2) > 14, "anda com as quatro")
		-- viu o ladrão: ruge (abre a boca), os olhos acendem, e sai correndo
		m:SetAttribute("Chasing", true)
		local jaw = 0
		for _ = 1, 20 do
			v.run(1 / 30)
			jaw = math.max(jaw, math.abs((turn("Jaw"))))
		end
		t.check(jaw > 12, `ruge: a boca abre ({math.round(jaw)} graus)`)
		t.check(m.Wear.HeadOlho.Material == roblox.Enum.Material.Neon and m.Wear.HeadLuz.Material == roblox.Enum.Material.Neon, "de olhos acesos")
		v.speed[m] = 45
		v.run(0.6)
		local run = swing("FrontL", 0.8)
		t.check(run > 40, `no galope a pata da frente vai longe ({math.round(run)} graus)`)
		-- a patada no meio da corrida não para as pernas
		m:SetAttribute("Swing", (m:GetAttribute("Swing") or 0) + 1)
		v.Anim.Play(m, "SwingA", {})
		local both = swing("HindR", 0.4)
		t.check(both > 25, `a patada não para as pernas de quem corre ({math.round(both)} graus)`)
		-- caiu: fica no chão, apagada; e levanta quando o servidor diz
		v.speed[m] = nil
		m:SetAttribute("Health", 0)
		m:SetAttribute("Knocked", true)
		v.Anim.Play(m, "Dizzy", { seconds = 20 })
		v.run(1.5)
		t.check(m.Wear.HeadOlho.Material ~= roblox.Enum.Material.Neon, "tonta, os olhos apagam")
		t.check(math.abs((turn("FrontR"))) + math.abs((turn("Spine"))) > 5, "e ela cai do jeito dela")
		m:SetAttribute("Back", true)
		v.run(1.2)
		m:SetAttribute("Knocked", false)
		m:SetAttribute("Back", nil)
		m:SetAttribute("Health", 100)
		m:SetAttribute("Chasing", false)
		v.run(1)
		t.check(swing("Spine", 1) < 12, "de pé de novo")
		t.eq(#v.warns, 0, table.concat(v.warns, "\n"))
	end
end
