--[[
	Os atendentes dos balcões na tela: o Clerks e o BodyAnim DE VERDADE (com o CounterRules e o BodyClips), num mundo de mentira (tools/preview/telacao: as peças
	e o relógio). Os clipes também são de mentira: um dente por tipo no pescoço, para saber quem está mandando.
	- cada um no balcão da loja dele, no chão, virado para a rua, com o estrado parado embaixo;
	- só existe perto da câmera, nunca nos gráficos leves, e longe não custa nada;
	- a mania, o cumprimento, o susto, o esconderijo, a espiada e a volta, pelo que o servidor diz do caixa, dos itens e do alarme;
	- a peça que só aparece num trecho, o som e a poeirinha na hora certa; a boca aberta no susto; a cabeça acompanha quem está perto;
	- o Ladrão Noel fica no lugar da estátua dele, que some só desta tela, e entrega o presente quando pedem (Act).
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
local SHARED, SCREEN = "ReplicatedStorage/Shared/", "avenida/src/StarterPlayer/StarterPlayerScripts/"
local KINDS = { "Idle", "Greet", "Scare", "Hide", "Peek", "Rise", "Give" }
local TIME = { Idle = 6, Greet = 1.4, Scare = 0.5, Hide = 1, Peek = 2.2, Rise = 0.9, Give = 1.5 }

return function(t)
	local kit = luau.load(t.readFile("avenida/tools/preview/telacao.luau"), { debugName = "telacao" })()
	local Instance, signal, Node = kit.Instance, kit.signal, kit.Node
	local Config, BodyClips = t.require(SHARED .. "Config"), t.require(SHARED .. "BodyClips")
	local C = Config.Counter

	-- `late` = de quem é o corpo que chega na tela aos pedaços: o resto dele só com w.rest()
	local function World(party: boolean?, late: string?): any
		local w: any = { now = 500, later = {}, asleep = {}, warns = {}, faces = {}, sounds = {}, puffs = {}, eye = Vector3.new(715, 9, 50), low = false, still = false, film = false }
		w.space, w.store = Instance.new("Folder"), Instance.new("Folder")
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
		function Node:WaitForChild(name: string): any
			return self:FindFirstChild(name)
		end
		function Node:FindFirstAncestorWhichIsA(_: string): any
			local up = self.Parent
			while up and up.ClassName ~= "Model" do
				up = up.Parent
			end
			return up
		end
		function Node:PivotTo(cf: any)
			self.at = cf
		end
		function Node:GetPivot(): any
			return self.at
		end
		-- a cópia de um boneco: peças, atributos e filhos
		function Node:Clone(): any
			local own = Instance.new(rawget(self, "class"))
			for key, value in rawget(self, "props") do
				if key ~= "Parent" and key ~= "AncestryChanged" then
					rawget(own, "props")[key] = value
				end
			end
			for key, value in rawget(self, "marks") do
				own:SetAttribute(key, value)
			end
			for _, kid in rawget(self, "kids") do
				kid:Clone().Parent = own
			end
			return own
		end
		local config: any = setmetatable({
			ClerkLook = { People = { { Id = "Padaria", Kind = "Padaria", Spot = { U = 2.6, Back = 1.6, Up = 0 } } } },
			VendorLook = { People = {
				{ Id = "Posto", Kind = "Posto", Spot = { U = 8, Back = 1.6, Up = 2.2 }, Props = { { Label = "HeadBola", Kind = "Idle", From = 2, To = 3, Grow = true },
						{ Label = "HeadPalito", Kind = "Idle", From = 3, To = 4 }, { Label = "HeadPalito", Kind = "Idle", From = 2, To = 3, Grow = true },
						{ Label = "HeadTopete", Kind = "Idle", From = 0, To = 1 }, { Label = "HeadTopete", Kind = "Greet", From = 0.6, To = 99 } },
					Beats = { { Kind = "Idle", At = 3, Sound = "Pop", Volume = 0.3, Speed = 1.2 }, { Kind = "Idle", At = 4, Puff = "RightHand", Color = { 1, 2, 3 } } } },
				{ Id = "SemLoja", Kind = "Nada", Spot = { U = 0, Back = 0, Up = 0 } },
			} },
			WorksLook = { People = { { Id = "Pedreiro", Kind = "Obra", Place = { 1477.3, 0.3, 26.6, 90 } } } },
			NoelLook = { People = { { Id = "Noel", Kind = "Noel", Twin = { "Natal", "LadraoNoel" }, Hand = 0.9 } } },
		}, { __index = Config })
		local clips = table.clone(BodyClips.Clips)
		w.clips = clips
		local mine: any = setmetatable({ Clips = clips, Get = function(name) return clips[name] end, Add = function(more) for k, v in more do clips[k] = v end end }, { __index = BodyClips })
		local function crew(prefix: string): any
			local m: any = { Kinds = {} }
			m.Name = function(id, kind) return prefix .. id .. kind end
			m.Register = function(into, look)
				for _, who in look.People do
					for n, kind in KINDS do
						local pose = { Waist = { n, 0, 0 }, Neck = { 0, 0, 0 } }
						into[m.Name(who.Id, kind)] = {
							Length = TIME[kind], Looped = kind == "Idle" or kind == "Hide", Priority = if kind == "Idle" then 0.5 else 3, In = 0.05, Out = 0.05,
							Keys = { { T = 0, Pose = pose }, { T = TIME[kind], Pose = pose } },
						}
					end
				end
			end
			return m
		end
		local me = Instance.new("Player")
		w.people = {}
		local frames, before = signal(), signal()
		w.effect = Instance.new("RemoteEvent")
		w.effect.Name, w.effect.OnClientEvent = "Effect", signal()
		local remotes = Instance.new("Folder")
		remotes.Name, remotes.Parent = "Remotes", w.store
		w.effect.Parent = remotes
		-- as lojas: o balcão, o caixa, a porta, um item e o alarme
		local function shop(place: string, id: string, at: any, size: any, door: any)
			local home = w.space:FindFirstChild(place) or Instance.new("Folder")
			home.Name, home.Parent = place, w.space
			local m = Instance.new("Model")
			m.Name, m.Parent = id, home
			local function part(name: string, parent: any, where: any, big: any): any
				local p = Instance.new("Part")
				p.Name, p.CFrame, p.Size, p.Parent = name, CFrame.new(where), big, parent
				return p
			end
			part("Counter", m, at, size)
			part("Register", m, at + Vector3.new(0, 5, 0), Vector3.new(8, 4, 5)):SetAttribute("HeldBy", 0)
			part("Alarm", m, at + Vector3.new(0, 9, 0), Vector3.one)
			local front = Instance.new("Folder")
			front.Name, front.Parent = "FrontDoor", m
			part("Center", front, door, Vector3.one)
			local items = Instance.new("Folder")
			items.Name, items.Parent = "LootItems", m
			local item = Instance.new("Model")
			item.Name, item.Parent = "Comum", items
			item:SetAttribute("HeldBy", 0)
			return m
		end
		w.posto = shop("Shops", "Posto", Vector3.new(715, 3.31, 63), Vector3.new(28, 6.22, 6), Vector3.new(715, 4.7, 36))
		w.padaria = shop("SmallShops", "Padaria", Vector3.new(113.5, 1.65, -54), Vector3.new(8, 2.9, 3), Vector3.new(113.5, 3.2, -37))
		-- os corpos que o servidor montou
		local function body(home: string, k: number, id: string, stand: boolean?)
			local f = w.store:FindFirstChild(home) or Instance.new("Folder")
			f.Name, f.ChildAdded, f.Parent = home, f.ChildAdded or signal(), w.store
			local m = Instance.new("Model")
			m.Name = "Clerk" .. k
			m:SetAttribute("Outfit", k); m:SetAttribute("Person", id); m:SetAttribute("HipHeight", 2.4)
			local function part(name: string, parent: any): any
				local p = Instance.new("Part")
				p.Name, p.Size, p.CFrame, p.Transparency, p.Parent = name, Vector3.new(2, 2, 1), CFrame.new(0, 3, 0), 0, parent
				return p
			end
			part("HumanoidRootPart", m); part("Head", m); part("RightHand", m)
			for _, joint in { "Neck", "Waist" } do
				local j = Instance.new("Motor6D")
				j.Name, j.Transform, j.Parent = joint, CFrame.identity, m
			end
			local wear = Instance.new("Folder")
			wear.Name, wear.Parent = "Wear", m
			part("HeadBola", wear).Size = Vector3.new(1, 1, 1)
			part("HeadPalito", wear).Size = Vector3.new(1, 1, 1)
			part("HeadTopete", wear).Size = Vector3.new(1, 1, 1)
			if stand then
				local s = Instance.new("Model")
				s.Name, s.Parent = "Stand", m
			end
			m:SetAttribute("Whole", #m:GetDescendants())
			if id == late then
				local head = m:FindFirstChild("Head")
				head.Parent, wear.Parent = nil, nil
				function w.rest()
					head.Parent, wear.Parent = m, m
				end
			end
			m.Parent = f
		end
		body("ClerkBodies", 1, "Padaria")
		body("VendorBodies", 1, "Posto", true)
		body("VendorBodies", 2, "SemLoja")
		body("WorksBodies", 1, "Pedreiro", true)
		if party then -- a praça no Natal: o Ladrão Noel do mapa, com a colisão dele, e outro enfeite
			body("NoelBodies", 1, "Noel")
			local map, natal = Instance.new("Folder"), Instance.new("Folder")
			map.Name, map.Parent, natal.Name, natal.Parent = "Map", w.space, "Natal", map
			for _, name in { "BonecoNeve", "LadraoNoel" } do
				local m = Instance.new("Model")
				m.Name, m.DescendantAdded, m.Parent = "Enfeite", signal(), natal
				m:SetAttribute("Model3D", name)
				for _, piece in { "Anchor", "Casaco", "Pele" } do
					local q = Instance.new("Part")
					q.Name, q.CFrame, q.CastShadow, q.LocalTransparencyModifier, q.Parent = piece, CFrame.new(0, 1.3, 8.2) * CFrame.Angles(0, math.pi, 0), piece ~= "Anchor", 0, m
				end
				w[name] = m
			end
		end

		local made: { [string]: any } = {
			Config = config, BodyClips = mine, ClerkClips = crew("Atd"), VendorClips = crew("Ven"), WorksClips = crew("Obr"), NoelClips = crew("Noe"),
			FX = { Sound = function(name, _, volume, speed) table.insert(w.sounds, { name, volume, speed, w.now }) end, Puff = function(_, kind) table.insert(w.puffs, { kind.Color[1], w.now }) end },
			Pedestrians = { Face = function(_, on) table.insert(w.faces, on) end, Eyes = function() end },
			Cutscenes = { Busy = function() return w.film end },
			SceneKit = { Low = function() return w.low end, Still = function() return w.still end, Body = function(p) return p, p.root end },
		}
		local env: any
		env = setmetatable({
			script = { Parent = { WaitForChild = function(_, k) return k end } },
			game = { GetService = function(_, service)
				return ({
					Workspace = w.space, RunService = { PreRender = frames, PreSimulation = before }, ContentProvider = {},
					Players = { LocalPlayer = me, GetPlayers = function() return w.people end, GetPlayerFromCharacter = function() return nil end, PlayerAdded = signal() },
					ReplicatedStorage = { WaitForChild = function(_, name) return if name == "Shared" then { WaitForChild = function(_, k) return k end } else w.store:FindFirstChild(name) end },
				} :: any)[service] or error("a tela pediu o serviço " .. service)
			end },
			workspace = w.space, Instance = Instance, CFrame = CFrame, Vector3 = Vector3, Enum = roblox.Enum,
			os = { clock = function() return w.now end },
			math = setmetatable({ random = function() return 0 end }, { __index = math }),
			task = {
				spawn = function(f, ...)
					local ok, err = coroutine.resume(coroutine.create(f), ...)
					t.check(ok, tostring(err))
				end,
				wait = function() -- quem espera volta no fim do quadro
					table.insert(w.asleep, coroutine.running())
					coroutine.yield()
				end,
				defer = function(f, ...) f(...) end, delay = function(s, fn) table.insert(w.later, { w.now + s, fn }) end,
			},
			typeof = function(v) return if type(v) == "table" and rawget(v, "kids") then "Instance" else type(v) end,
			warn = function(...) table.insert(w.warns, table.concat({ ... } :: any, " ")) end,
		}, { __index = getfenv() })
		env.require = function(name: string): any
			if made[name] == nil then
				local path = SCREEN .. name .. ".luau"
				made[name] = if name == "BodyAnim" or name == "Clerks" or name == "ClipCook" then luau.load(luau.compile(t.readFile(path)), { debugName = name, environment = env })() else t.require(SHARED .. name)
			end
			return made[name]
		end
		w.space.CurrentCamera = { CFrame = CFrame.new(w.eye) }
		function w.run(seconds: number)
			for _ = 1, math.round(seconds * 60) do
				w.now += 1 / 60
				w.space.CurrentCamera = { CFrame = CFrame.new(w.eye) }
				for i = #w.later, 1, -1 do
					if w.now >= w.later[i][1] then
						table.remove(w.later, i)[2]()
					end
				end
				before:Fire()
				frames:Fire(1 / 60)
				local awake = w.asleep
				w.asleep = {}
				for _, thread in awake do
					local ok, err = coroutine.resume(thread)
					t.check(ok, tostring(err))
				end
			end
		end
		function w.player(id: number, at: any): any
			local p = { UserId = id, root = Instance.new("Part") }
			p.root.CFrame, p.root.Parent = CFrame.new(at), w.space
			table.insert(w.people, p)
			return p
		end
		w.Clerks, w.env = env.require("Clerks"), env
		w.Clerks.Start()
		function w.says(id: string): string
			local m = w.Clerks.Lives[id].Model
			local x = m:FindFirstChild("Waist").Transform:ToOrientation()
			return KINDS[math.round(math.deg(x))] or "nada"
		end
		return w
	end

	-- cada um no seu balcão; quem não tem loja fica de fora
	local w = World()
	local posto, padaria = w.Clerks.Lives.Posto, w.Clerks.Lives.Padaria
	t.check(posto ~= nil and padaria ~= nil and w.Clerks.Lives.Nada == nil, "um por loja, e só onde a loja existe")
	local at = posto.Root.CFrame.Position
	t.check(math.abs(at.X - 723) < 0.01 and math.abs(at.Z - 67.6) < 0.01 and math.abs(at.Y - (2.4 + 3.4)) < 0.01, "atrás do balcão, em cima do estrado: " .. tostring(at))
	t.check(posto.Root.CFrame.LookVector.Z < -0.99 and padaria.Root.CFrame.LookVector.Z > 0.99, "virado para a rua")
	t.check(posto.Stand ~= nil and math.abs(posto.Stand.at.Position.Y - 2.4) < 0.01 and posto.Model:FindFirstChild("Stand") == nil, "o estrado fica fora do corpo, no pé dele")

	-- só perto da câmera, e nunca nos gráficos leves
	w.run(0.2)
	t.check(posto.Shown and posto.Model.Parent ~= nil and posto.Stand.Parent ~= nil, "perto: aparece")
	t.check(not padaria.Shown and padaria.Model.Parent == nil and padaria.Kind == nil, "longe: nem existe, nem se mexe")
	t.eq(w.says("Posto"), "Idle", "na mania dele")
	w.low = true; w.run(0.1)
	t.check(posto.Model.Parent == nil and posto.Stand.Parent == nil and posto.Kind == nil, "gráficos leves: ninguém")
	t.eq(w.Clerks.Head(w.posto), nil, "e o grito do alarme procura outra pessoa")
	w.low = false; w.run(0.1)
	t.check(posto.Model.Parent ~= nil and w.Clerks.Head(w.posto) == posto.Head, "voltou")

	-- a bola de chiclete: aparece, cresce e some; o estouro e a poeirinha na hora
	w = World(); posto = w.Clerks.Lives.Posto
	local ball, stick = posto.Model:FindFirstChild("Wear"):FindFirstChild("HeadBola"), posto.Model:FindFirstChild("Wear"):FindFirstChild("HeadPalito")
	t.eq(ball.Transparency, 1, "nasce escondida")
	w.run(2.1)
	local small = ball.Size.X
	t.check(ball.Transparency == 0 and small < 0.6, ("no trecho dela aparece, pequena (%.2f)"):format(small))
	w.run(0.8)
	t.check(ball.Size.X > small + 0.2 and ball.Size.X <= 1.001, "e cresce")
	t.check(stick.Transparency == 0 and stick.Size.X < 1, "a peça de dois trechos, no primeiro")
	w.run(0.3)
	t.check(stick.Transparency == 0 and stick.Size.X == 1, "e no segundo, que vem antes na ficha: não some, e do tamanho dela")
	t.check(ball.Transparency == 1 and #w.sounds == 1 and w.sounds[1][1] == "Pop" and math.abs(w.sounds[1][4] - 503) < 0.06, "estoura na hora, com o som")
	w.run(1)
	t.check(#w.puffs == 1 and w.puffs[1][1] == 1, "e a poeirinha da mão")
	w.run(6)
	t.check(#w.sounds == 2 and #w.puffs == 2, ("a volta seguinte repete, uma vez só (%d, %d)"):format(#w.sounds, #w.puffs))

	-- alguém chega: cumprimenta; a cabeça acompanha
	w = World(); posto = w.Clerks.Lives.Posto
	w.run(0.2)
	local p = w.player(7, Vector3.new(730, 3, 58))
	w.run(0.4)
	t.eq(w.says("Posto"), "Greet", "cumprimenta quem chega")
	w.run(1.5)
	t.eq(w.says("Posto"), "Idle", "e volta")
	t.check(posto.Turn.Y < -0.1 and posto.Turn.Y > -math.rad(C.Gaze.Turn), ("a cabeça vira para quem está ali (%.2f)"):format(posto.Turn.Y))
	local _, yaw = posto.Model:FindFirstChild("Neck").Transform:ToOrientation()
	t.check(math.abs(yaw - posto.Turn.Y) < 0.02, "e é o pescoço que vira")

	-- o assalto, pelo caixa: susto, encolhe, espia; a pessoa vai embora: levanta
	w.posto:FindFirstChild("Register"):SetAttribute("HeldBy", 7)
	w.run(0.3)
	t.eq(w.says("Posto"), "Scare"); t.eq(w.faces[#w.faces], true, "de boca aberta")
	w.run(0.6)
	t.eq(w.says("Posto"), "Hide")
	w.film = true; w.run(8)
	t.eq(w.says("Posto"), "Hide", "durante a cena do roubo não aparece por cima do balcão")
	w.film = false
	w.posto:FindFirstChild("Register"):SetAttribute("HeldBy", 0)
	w.effect.OnClientEvent:Fire("Siren", w.posto:FindFirstChild("Alarm"), { duration = 30 })
	w.run(0.4)
	t.eq(w.says("Posto"), "Peek", "acabou a cena: espia")
	p.root.CFrame = CFrame.new(500, 3, 0)
	w.run(C.Alarm - 2)
	t.check(w.says("Posto") ~= "Idle", "com o alarme tocando continua escondido")
	w.run(12)
	t.eq(w.says("Posto"), "Idle", "tudo calmo: de volta à mania"); t.eq(w.faces[#w.faces], false, "e a cara também")
	-- pelo item da vitrine também
	w.posto:FindFirstChild("LootItems"):FindFirstChild("Comum"):SetAttribute("HeldBy", 9)
	w.run(0.3)
	t.eq(w.says("Posto"), "Scare", "a mão num item também assusta")
	w.effect.OnClientEvent:Fire("Siren", w.padaria:FindFirstChild("Alarm"), {})
	t.check(w.Clerks.Lives.Padaria.Alarm > w.now and posto.Alarm < w.now, "cada alarme é da sua loja")

	-- um ladrão rival enchendo o saco nesta loja também é assalto; passando na rua, não
	w = World(); posto = w.Clerks.Lives.Posto
	local rivals, thief = Instance.new("Folder"), Instance.new("Model")
	rivals.Name, rivals.Parent = "Rivals", w.space
	thief.Name, thief.Parent = "Rival_Fumaca", rivals
	thief:PivotTo(CFrame.new(715, 3, 52)); thief:SetAttribute("Leg", "loja|10.0|0.0|24.0|jog|")
	w.run(0.5)
	t.eq(w.says("Posto"), "Idle", "o rival entrando: ainda nada")
	thief:SetAttribute("Leg", "loja|10.0|1.0|0.0|grab|")
	w.run(0.3)
	t.eq(w.says("Posto"), "Scare", "o rival enchendo o saco: assalto")
	w = World(); thief:PivotTo(CFrame.new(195, 3, 52))
	rivals.Parent = nil; rivals.Parent = w.space
	w.run(0.5)
	t.eq(w.says("Posto"), "Idle", "o que rouba outra loja não o assusta")

	-- o pedreiro do fim da avenida: sem loja, no lugar da ficha dele, virado para quem vem; cumprimenta, e assalto nenhum é com ele
	w = World()
	local obra = w.Clerks.Lives.Obra
	t.check((obra.Root.CFrame.Position - Vector3.new(1477.3, 0.3 + 3.4, 26.6)).Magnitude < 0.01 and obra.Root.CFrame.LookVector.X < -0.99, "no lugar dele, olhando para a avenida")
	t.check((obra.Stand.at.Position - Vector3.new(1477.3, 0.3, 26.6)).Magnitude < 0.01, "o balde no chão")
	w.eye = Vector3.new(1450, 9, 20)
	w.run(0.2)
	t.eq(w.says("Obra"), "Idle")
	local visitor = w.player(8, Vector3.new(1467, 3, 24))
	w.run(0.4)
	t.eq(w.says("Obra"), "Greet", "chegou alguém: finge que trabalha")
	w.run(1.5)
	w.effect.OnClientEvent:Fire("Siren", w.posto:FindFirstChild("Alarm"), {})
	w.posto:FindFirstChild("Register"):SetAttribute("HeldBy", 8)
	rivals.Parent = nil; rivals.Parent = w.space
	thief:PivotTo(CFrame.new(1470, 3, 20)); thief:SetAttribute("Leg", "loja|10.0|1.0|0.0|grab|")
	w.run(1)
	t.eq(w.says("Obra"), "Idle", "assalto nenhum é com ele")
	visitor.root.CFrame = CFrame.new(0, 3, 0)
	t.eq(#w.warns, 0, w.warns[1])
	w = World()

	-- o Ladrão Noel da praça: vivo no lugar da estátua dele
	t.eq(w.Clerks.Lives.Noel, nil, "fora do Natal, ninguém")
	w = World(true)
	local noel, statue = w.Clerks.Lives.Noel, w.LadraoNoel
	t.check((noel.Root.CFrame.Position - Vector3.new(0, 1.3 + 3.4, 8.2)).Magnitude < 0.01 and noel.Root.CFrame.LookVector.Z > 0.99, "no pé da estátua, olhando para onde ela olha")
	w.eye = Vector3.new(0, 9, 40)
	local made = w.clips.NoeNoelIdle
	w.clips.NoeNoelIdle = { Cook = true, Make = function() end, Length = 6, Looped = true, Priority = 0.5 }
	w.run(0.3)
	t.check(not noel.Shown and statue.Casaco.LocalTransparencyModifier == 0, "sem as contas da mania prontas, fica a estátua: ninguém aparece de braço duro")
	w.clips.NoeNoelIdle = made
	w.run(0.1)
	t.check(noel.Shown and w.says("Noel") == "Idle" and noel.Clock.at < 0.2, "ele entra no lugar dela, na pose dela")
	t.check(statue.Casaco.LocalTransparencyModifier == 1 and statue.Casaco.CastShadow == false and statue.Parent ~= nil, "a estátua some desta tela, com a sombra")
	t.check(w.BonecoNeve.Casaco.LocalTransparencyModifier == 0, "os outros enfeites, não")
	-- entrega o presente quando pedem, e volta à mania
	t.eq(w.Clerks.Act("Noel", "Give"), 0.9, "diz em que segundo o presente chega na mão")
	w.run(0.5)
	t.eq(w.says("Noel"), "Give")
	w.run(1.3)
	t.eq(w.says("Noel"), "Idle", "e volta")
	w.player(9, Vector3.new(0, 3, 16)); w.run(0.4)
	t.eq(w.says("Noel"), "Greet", "cumprimenta quem chega")
	-- gráficos leves, ou longe: a estátua de volta, com a sombra, e ninguém entrega nada
	w.low = true; w.run(0.1)
	t.check(not noel.Shown and statue.Casaco.LocalTransparencyModifier == 0 and statue.Casaco.CastShadow == true and statue.Anchor.CastShadow == false, "gráficos leves: a estátua")
	t.eq(w.Clerks.Act("Noel", "Give"), nil, "ele não está à vista: o cartão abre na hora")
	t.eq(w.Clerks.Act("Ninguem", "Give"), nil)
	w.low = false; w.run(0.1)
	local late = Instance.new("Part")
	late.Name, late.CastShadow, late.LocalTransparencyModifier, late.Parent = "Barba", true, 0, statue
	statue.DescendantAdded:Fire(late)
	t.eq(late.LocalTransparencyModifier, 1, "a peça da estátua que chega depois também some")
	statue.Parent = nil; w.run(0.1)
	t.check(not noel.Shown and noel.Model.Parent == nil, "tiraram a estátua do mapa: ele vai junto")
	t.eq(#w.warns, 0, w.warns[1])
	w = World()

	-- longe, no meio de tudo: solta o corpo; e nada disso avisou erro
	posto = w.Clerks.Lives.Posto
	w.eye = Vector3.new(0, 9, 0); w.run(0.2)
	t.check(posto.Kind == nil and posto.Model.Parent == nil)
	t.eq(#w.warns, 0, w.warns[1])

	-- quem já fica virado para um lado (o Monsieur Quilate): a cabeça desconta o que o corpo virou
	w = World(); posto = w.Clerks.Lives.Posto
	posto.Person.Face = -math.deg(math.atan2(7, 9.6))
	w.run(0.2)
	w.player(7, Vector3.new(730, 3, 58))
	w.run(2)
	t.check(math.abs(posto.Turn.Y) < 0.03, ("o corpo já está de frente para a pessoa: o pescoço fica reto (%.2f)"):format(posto.Turn.Y))
	posto.Person.Face = nil

	-- "menos movimento": a mania fica parada no primeiro instante dela, com as peças desse instante à mostra (a bandeja na mão, a barba no rosto); o que passa uma vez só, passa; e nada estoura
	w = World(); posto = w.Clerks.Lives.Posto
	w.still = true
	local things = posto.Model:FindFirstChild("Wear")
	local tray = things:FindFirstChild("HeadTopete")
	w.run(2.5)
	t.check(w.says("Posto") == "Idle" and tray.Transparency == 0, "menos movimento: a peça do começo da mania aparece")
	t.check(things:FindFirstChild("HeadBola").Transparency == 1 and #w.sounds == 0 and #w.puffs == 0, "a do meio não, e nada estoura: a mania não anda")
	w.player(7, Vector3.new(730, 3, 58))
	w.run(0.4)
	t.check(w.says("Posto") == "Greet" and tray.Transparency == 1, "o cumprimento anda: a peça dele ainda não chegou")
	w.run(0.5)
	t.check(w.says("Posto") == "Greet" and tray.Transparency == 0, "e chega na hora dela")
	t.eq(#w.warns, 0, w.warns[1])

	-- as contas do susto ainda na fila (ClipCook) quando o assalto começa: ele segue na mania dele, vivo, e se encolhe assim que ficam prontas
	w = World(); posto = w.Clerks.Lives.Posto
	w.run(0.3)
	local cooking = {}
	for _, kind in { "Scare", "Hide", "Peek" } do
		local clip = w.clips["VenPosto" .. kind]
		clip.Cook, clip.Make = true, function() end
		table.insert(cooking, clip)
	end
	w.posto:FindFirstChild("Register"):SetAttribute("HeldBy", 7)
	local stiff = 0
	for _ = 1, 120 do
		w.run(1 / 60)
		stiff += if w.says("Posto") == "Idle" then 0 else 1
	end
	t.eq(stiff, 0, "nenhum quadro duro, sem clipe nenhum")
	for _, clip in cooking do
		clip.Make = nil
	end
	w.run(0.1)
	t.eq(w.says("Posto"), "Hide", "ficaram prontas: encolhido")
	-- e o cartão do presente não espera pelo gesto que não está pronto
	w = World(true)
	w.eye = Vector3.new(0, 9, 30); w.run(0.5)
	w.clips.NoeNoelGive.Make = function() end
	t.eq(w.Clerks.Act("Noel", "Give"), nil)
	t.eq(w.says("Noel"), "Idle", "e ele continua na mania dele")

	-- a câmera balançando na beira dos 85 studs: ele não pisca
	w = World(); posto = w.Clerks.Lives.Posto
	local flips, was = 0, nil
	for k = 1, 120 do
		w.eye = posto.At + Vector3.new(0, 0, -(C.Far + (if k % 2 == 0 then 0.5 else -0.5)))
		w.run(1 / 60)
		flips += if was ~= nil and posto.Shown ~= was then 1 else 0
		was = posto.Shown
	end
	t.check(flips <= 1 and posto.Shown, ("trocas na beira: %d"):format(flips))
	w.eye = posto.At + Vector3.new(0, 0, -(C.Far + C.Slack + 1)); w.run(0.1)
	t.check(not posto.Shown, "mais longe que isso, some")

	-- o corpo que chega na tela em pedaços: a cópia só sai dele inteiro
	w = World(false, "Posto")
	w.run(0.2)
	t.check(w.Clerks.Lives.Posto == nil and w.Clerks.Lives.Padaria ~= nil, "o do Posto ainda está chegando")
	w.rest(); w.run(0.2)
	posto = w.Clerks.Lives.Posto
	t.check(posto ~= nil and posto.Head ~= nil and posto.Model:FindFirstChild("Wear") ~= nil and w.says("Posto") == "Idle", "chegou o resto: está no balcão, completo")
	t.eq(#w.warns, 0, w.warns[1])

	-- o alarme com a câmera longe demais para o atendente aparecer: ninguém da rua sobe no balcão dele (o Crowd de verdade)
	do
		w = World()
		local env, fx = w.env, Instance.new("Folder")
		fx.Parent = w.space
		local people, someone = Instance.new("Folder"), Instance.new("Model")
		people.Name, people.Parent = "PedestrianBodies", w.store
		someone:SetAttribute("Outfit", 1); someone:SetAttribute("HipHeight", 2.4)
		for _, name in { "HumanoidRootPart", "Head" } do
			local p = Instance.new("Part")
			p.Name, p.Parent = name, someone
		end
		someone.Parent = people
		rawset(w.space, "Raycast", function(_, from) return { Position = Vector3.new(from.X, 0.3, from.Z) } end)
		rawset(w.space, "GetPartBoundsInBox", function() return {} end)
		local FX = env.require("FX")
		FX.Folder = function() return fx end
		FX.Block = function(parent, size)
			local p = Instance.new("Part")
			p.Size, p.Parent = size, parent
			return p
		end
		local crowd = setmetatable(table.clone(env), nil) :: any
		for key, value in {
			RaycastParams = { new = function() return {} end }, OverlapParams = { new = function() return {} end },
			task = { delay = function() end, wait = function() end, spawn = function() end },
			game = { GetService = function(_, service)
				if service ~= "ReplicatedStorage" then
					return env.game:GetService(service)
				end
				local function find(_, name)
					return if name == "Shared" then { WaitForChild = function(_, k) return k end } else w.store:FindFirstChild(name)
				end
				return { WaitForChild = find, FindFirstChild = find }
			end },
			require = function(name) return if name == "Mood" then { Pop = function() return true end } else env.require(name) end,
			setmetatable = function(a) return a end, -- (as tabelas fracas dele)
		} :: { [string]: any } do
			crowd[key] = value
		end
		local Crowd = luau.load(luau.compile(t.readFile(SCREEN .. "Crowd.luau")), { debugName = "Crowd", environment = crowd })()
		w.eye = w.Clerks.Lives.Posto.At + Vector3.new(0, 0, -(C.Far + 5))
		w.run(0.2)
		t.check(not w.Clerks.Lives.Posto.Shown and w.Clerks.Head(w.posto) == nil, "longe demais para ele aparecer")
		t.eq(Crowd.Clerk(w.posto), true)
		t.eq(fx:FindFirstChild("CrowdClerk"), nil, "e ninguém da rua no lugar dele")
		w.Clerks.Lives.Posto = nil -- (a loja sem atendente: aí sim, sobe alguém)
		t.eq(Crowd.Clerk(w.posto), true)
		t.check(fx:FindFirstChild("CrowdClerk") ~= nil, "a loja sem atendente continua com o povo da rua")
	end
end
