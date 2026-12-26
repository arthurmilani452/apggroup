--[[
	O quintal de uma base com o cachorro de verdade, fora do Roblox: o servidor (Game/HomeGuards com o Shared/HomeGuardRules) e a tela
	(StarterPlayerScripts/HomeDogs com o MalaModel) são os do jogo; o relógio, as pessoas, os sons e as partículas são de mentira e ficam anotados.
	Quem usa: tests/cachorro_tela_spec (o que a tela faz) e guardas_filme.luau (os filmes de estudo).
	  local w = require(isto).Yard(readFile, load, loadServer, { level = 1..5, me = "dono" | "ladrao", yaw? })
	  w.step(dt)              um quadro: o servidor pensa a cada Tick e a tela desenha
	  w.person(nome, x, z)    uma pessoa no quintal (no quadro do terreno); w.people[nome] = { x, z, fx, fz, Character }
	  w.shown                 o que a tela pôs neste quadro: { nome do modelo, at = CFrame, moves, scale }
	  w.drawn                 quantas peças soltas o MalaModel.Drawer pôs neste quadro (faíscas, clarão)
	  w.sounds, w.puffs, w.templates, w.moods, w.bubbles, w.clips, w.films, w.toasts, w.plays, w.tossed     { t = segundo, ... }, na ordem
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local task = require("@lune/task")

local CFrame, Vector3, Enum = roblox.CFrame, roblox.Vector3, roblox.Enum

local function signal()
	local list: { [any]: boolean } = {}
	return {
		Connect = function(_, fn)
			list[fn] = true
			return { Disconnect = function() list[fn] = nil end }
		end,
		Once = function(_, fn)
			list[fn] = true
			return { Disconnect = function() list[fn] = nil end }
		end,
		Fire = function(_, ...)
			for fn in table.clone(list) do
				fn(...)
			end
		end,
	}
end

-- as Instances de mentira: propriedades, filhos e atributos, só o bastante para a tela rodar (as do Lune não sabem a posição de uma peça)
local Node = {}
local meta = {}
local Instance = {
	new = function(class: string, parent: any?): any
		local self = setmetatable({ class = class, kids = {}, marks = {}, props = { Name = class, ClassName = class } :: { [string]: any } }, meta)
		if class == "Part" then
			self.props.CFrame, self.props.Size, self.props.Color = CFrame.new(), Vector3.new(4, 1, 2), roblox.Color3.new(0.6, 0.6, 0.6)
			self.props.Material, self.props.Transparency = Enum.Material.Plastic, 0
		end
		self.props.AncestryChanged = signal()
		if parent then
			self.Parent = parent
		end
		return self
	end,
}
meta.__index = function(self: any, key: string): any
	if Node[key] then
		return Node[key]
	end
	local props = rawget(self, "props")
	if key == "Position" and props.CFrame then
		return props.CFrame.Position
	elseif props[key] ~= nil then
		return props[key]
	end
	return Node.FindFirstChild(self, key)
end
meta.__newindex = function(self: any, key: string, value: any)
	local props = rawget(self, "props")
	if key == "Parent" then
		local old = props.Parent
		if old then
			local kids = rawget(old, "kids")
			table.remove(kids, table.find(kids, self) :: number)
		end
		if value then
			table.insert(rawget(value, "kids"), self)
		end
	end
	props[key] = value
end
function Node:IsA(class: string): boolean
	local own = rawget(self, "class")
	return own == class or (class == "BasePart" and own == "Part")
end
function Node:GetChildren(): { any }
	return table.clone(rawget(self, "kids"))
end
function Node:GetDescendants(): { any }
	local out = {}
	for _, kid in rawget(self, "kids") do
		table.insert(out, kid)
		table.move(kid:GetDescendants(), 1, 1e4, #out + 1, out)
	end
	return out
end
function Node:FindFirstChild(name: string): any
	for _, kid in rawget(self, "kids") do
		if kid.Name == name then
			return kid
		end
	end
	return nil
end
function Node:FindFirstChildOfClass(class: string): any
	for _, kid in rawget(self, "kids") do
		if rawget(kid, "class") == class then
			return kid
		end
	end
	return nil
end
function Node:GetAttribute(key: string): any
	return rawget(self, "marks")[key]
end
function Node:SetAttribute(key: string, value: any)
	rawget(self, "marks")[key] = value
	local heard = rawget(self, "heard")
	if heard and heard[key] then
		heard[key]:Fire()
	end
end
function Node:GetAttributeChangedSignal(key: string): any
	local heard = rawget(self, "heard") or {}
	rawset(self, "heard", heard)
	heard[key] = heard[key] or signal()
	return heard[key]
end
function Node:Destroy()
	self.Parent = nil
end
function Node:Emit() end

local function Yard(readFile: (string) -> string, load: (string) -> any, loadServer: (string) -> any, spec: any): any
	local Config, Rules = load("Config"), load("HomeGuardRules")
	local C = Config.HomeGuards
	local D = C.Dog
	local w: any = {
		now = 1000, people = {}, shown = {}, drawn = 0, sounds = {}, puffs = {}, templates = {}, moods = {}, clips = {}, films = {}, toasts = {}, plays = {}, tossed = {}, shakes = {}, warns = {}, bites = {}, bubbles = {}, opened = 0,
		still = false, low = false, calm = true, save = { Dog = spec.level or 0, Guard = 0, Name = 0, Out = 0 }, house = spec.house or 1, health = 100,
	}
	local frame = CFrame.new(40, 0.1, -30) * CFrame.Angles(0, spec.yaw or 0.7, 0)
	w.frame = frame
	local function note(list: { any }, row: any)
		row.t = w.now
		table.insert(list, row)
	end

	---------------------------------------------------------------- o mundo
	local space = Instance.new("Folder")
	local effects = Instance.new("Folder")
	effects.Name, effects.Parent = "AvenidaFX", space
	local terrain = Instance.new("Folder")
	terrain.Parent = space
	local bodies = Instance.new("Folder")
	bodies.Name, bodies.Parent = "HomeGuards", space
	local plots = Instance.new("Folder")
	plots.Name, plots.Parent = "Plots", space
	local plot = Instance.new("Model")
	plot.Name, plot.Parent = "Plot1", plots
	plot:SetAttribute("Owner", 1)
	w.space, w.effects, w.bodies = space, effects, bodies
	w.eye = frame * CFrame.new(0, 10, 30)
	local proxy = setmetatable({ -- o Workspace
		Terrain = terrain,
		GetServerTimeNow = function() return w.now end,
		FindFirstChild = function(_, name) return space:FindFirstChild(name) end,
		BulkMoveTo = function(_, parts, frames)
			for i, part in parts do
				part.CFrame = frames[i]
			end
		end,
	}, { __index = function(_, key)
		return if key == "CurrentCamera" then { CFrame = w.eye } else nil
	end })

	local users: { [number]: any } = {}
	function w.person(name: string, x: number, z: number): any
		local id = if name == "dono" then 1 else 10 + #name
		local character = Instance.new("Model")
		character.Name = name
		for _, one in { { "HumanoidRootPart", 2, 2, 1, 3 }, { "LowerTorso", 2, 0.4, 1, 2.2 }, { "Head", 1.2, 1.2, 1.2, 5 } } do
			local part = Instance.new("Part")
			part.Name, part.Size = one[1], Vector3.new(one[2], one[3], one[4])
			part.CFrame = CFrame.new(0, one[5], 0)
			part.Parent = character
		end
		local humanoid = Instance.new("Humanoid")
		humanoid.Parent = character
		character.Parent = space
		local who = { UserId = id, Name = name, Character = character, x = x, z = z, fx = 0, fz = -1 }
		w.people[name], users[id] = who, who
		return who
	end
	local function place(who: any)
		local at = frame * CFrame.new(who.x, 3, who.z) * CFrame.Angles(0, math.atan2(-who.fx, -who.fz), 0)
		who.Character.HumanoidRootPart.CFrame = at
		who.Character.LowerTorso.CFrame = at * CFrame.new(0, -0.8, 0)
		who.Character.Head.CFrame = at * CFrame.new(0, 2, 0)
	end

	---------------------------------------------------------------- o servidor
	local owner = w.person("dono", 0, -10)
	local function draw(index: number, dog: any, save: any, fresh: boolean)
		local model = bodies:FindFirstChild("Cao" .. index)
		if not dog then
			if model then
				model:Destroy()
			end
			return
		end
		if not model then
			model = Instance.new("Model")
			model.Name = "Cao" .. index
			local root = Instance.new("Part")
			root.Name, root.Size = "HumanoidRootPart", Vector3.new(D.Hit[1], D.Hit[2], D.Hit[3])
			root.Parent = model
			model:SetAttribute("HomeDog", index)
		end
		local def = Rules.Def("Dog", dog.Level)
		for key, value in { Level = dog.Level, Name = save.Name, MaxHealth = def.Health, Health = dog.Health, Knocked = dog.State == "down" } do
			model:SetAttribute(key, value)
		end
		if model:GetAttribute("State") ~= dog.State then
			model:SetAttribute("Since", w.now)
			model:SetAttribute("State", dog.State)
		end
		model:SetAttribute("Prey", if dog.Target and dog.State ~= "look" then dog.Target.UserId else nil)
		if fresh then
			model:SetAttribute("New", w.now)
		end
		model.HumanoidRootPart.CFrame = frame * CFrame.new(dog.X, D.Hit[2] / 2, dog.Z) * CFrame.Angles(0, dog.Yaw, 0)
		w.dog = dog
		if not model.Parent then
			model.Parent = bodies
		end
	end
	local Server = loadServer("HomeGuards")
	Server.Warn = function(...)
		table.insert(w.warns, table.concat({ ... }, " "))
	end
	local system = Server.Make({
		Now = function() return w.now end,
		Indexes = function() return { 1 } end,
		Owner = function() return owner end,
		Save = function() return w.save end,
		House = function() return w.house end,
		Yard = function()
			local list = {}
			for name, who in w.people do
				if name ~= "dono" and not who.down and Rules.InYard(who.x, who.z) then
					table.insert(list, { Id = who, X = who.x, Z = who.z, Fx = who.fx, Fz = who.fz })
				end
			end
			return list
		end,
		Crowd = function() return false, {} end,
		Same = function() return false end,
		Draw = draw,
		Bite = function(who)
			note(w.bites, { who = who.Name })
			who.slow = w.now + D.Hold
			return true
		end,
		Hire = function() end,
		Toss = function() return true end,
		Chased = function(set) w.chased = set end,
		Done = function() end,
		Later = function() end,
	})
	w.system = system

	---------------------------------------------------------------- a tela
	local me = if spec.me == "ladrao" then w.person("ladrao", 0, 60) else owner
	local triggered, frames = signal(), signal()
	local function fakeUI(class: string, props: any): any
		return { Class = class, Props = props }
	end
	local FX = {
		Sound = function(name, at, volume, speed) note(w.sounds, { name = name, at = at, volume = volume, speed = speed }) end,
		Puff = function(at) note(w.puffs, { at = at }) end,
		Template = function(name, at) note(w.templates, { name = name, at = at }) return false end,
		Folder = function() return effects end,
		Block = function(parent, size)
			local part = Instance.new("Part")
			part.Size, part.Anchored, part.Parent = size, true, parent
			return part
		end,
		Play = function(name, at, extra) note(w.plays, { name = name, at = at, extra = extra }) end,
		Toss = function(thing, from) note(w.tossed, { from = from }); thing:Destroy() end,
		Prop = function() return nil end,
		Made = function() return nil end,
	}
	local fakes: { [string]: any } = {
		FX = FX, UIKit = { create = fakeUI, lessMotion = function() return w.still end },
		BodyAnim = { Play = function(character, clip) note(w.clips, { who = character.Name, clip = clip }) end },
		Juice = { Shake = function() note(w.shakes, {}) end },
		Mood = { Pop = function(kind, where, high, chase, sure)
			note(w.moods, { kind = kind, at = if type(where) == "function" then where() else where, sure = sure })
			return true
		end },
		PanelKit = { Toast = function(key) note(w.toasts, { key = key }) end },
		Rivals = { Body = function(user) return w.rival and w.rival.User == user and w.rival.Body or nil end },
		SceneKit = {
			Calm = function() return w.calm end, Still = function() return w.still end, Low = function() return w.low end,
			Bubble = function(at, name) note(w.bubbles, { at = at, name = name }) end,
			Body = function()
				local root = me.Character.HumanoidRootPart
				return me.Character, setmetatable({}, { __index = function(_, k) return (root :: any)[k] end, __newindex = function(_, k, v)
					if k == "CFrame" then
						local flat = frame:ToObjectSpace(v)
						me.x, me.z, me.fx, me.fz = flat.X, flat.Z, flat.LookVector.X, flat.LookVector.Z
						place(me)
					end
				end }), { MoveTo = function(_, goal) me.goal = frame:PointToObjectSpace(goal) end }
			end,
		},
		Cutscenes = { Film = function(at, extra)
			local film = { at = at, extra = extra, on = true, frames = 0 }
			note(w.films, film)
			w.film = film
			return true
		end },
	}
	local function env(name: string): any
		return setmetatable({
			script = { Parent = { WaitForChild = function(_, k) return k end } }, workspace = proxy,
			game = { GetService = function(_, service)
				return ({
					Workspace = proxy, Debris = { AddItem = function() end }, RunService = { PreRender = frames }, ProximityPromptService = { PromptTriggered = triggered },
					Players = { LocalPlayer = me, GetPlayerByUserId = function(_, id) return users[id] end },
					ReplicatedStorage = {
						WaitForChild = function() return { WaitForChild = function(_, k) return k end } end,
						FindFirstChild = function(_, k)
							return if k == "Remotes" then { FindFirstChild = function() return { InvokeServer = function()
								return system.Pet(owner)
							end } end } else nil
						end,
					},
				} :: any)[service] or error(name .. " pediu o serviço " .. service)
			end },
			Instance = Instance, CFrame = CFrame, Vector3 = Vector3, Vector2 = roblox.Vector2, Color3 = roblox.Color3, Enum = Enum, UDim2 = roblox.UDim2, UDim = roblox.UDim,
			NumberRange = roblox.NumberRange, NumberSequence = roblox.NumberSequence, NumberSequenceKeypoint = roblox.NumberSequenceKeypoint, ColorSequence = roblox.ColorSequence,
			typeof = roblox.typeof or typeof,
			os = { clock = function() return w.now end }, task = { delay = function(seconds, fn, ...)
				table.insert(w.later, { w.now + seconds, fn, ... })
			end, wait = function(seconds)
				table.insert(w.later, { w.now + (seconds or 0), coroutine.running() })
				return coroutine.yield()
			end, spawn = task.spawn },
			warn = function(...) table.insert(w.warns, table.concat({ ... }, " ")) end,
		}, { __index = getfenv() })
	end
	w.later = {}
	local loaded: { [string]: any } = {}
	local function screen(name: string): any
		if loaded[name] then
			return loaded[name]
		end
		if fakes[name] then
			return fakes[name]
		end
		if name ~= "MalaModel" and name ~= "HomeDogs" then
			return load(name)
		end
		local e = env(name)
		e.require = screen
		local module = luau.load(luau.compile(readFile("avenida/src/StarterPlayer/StarterPlayerScripts/" .. name .. ".luau")), { debugName = name, environment = e })()
		if name == "MalaModel" then
			local put, weld, drawer = module.Put, module.Weld, module.Drawer
			module = setmetatable({
				Drawer = function(parent, at, soft)
					local draw = drawer(parent, at, soft)
					local part = draw.Part
					function draw.Part(...)
						w.drawn += 1
						return part(...)
					end
					return draw
				end,
				Put = function(rig, at, moves, scale)
					table.insert(w.shown, { name = rig.Name, at = at, moves = moves or {}, scale = scale or 1, rig = rig })
					return put(rig, at, moves, scale)
				end,
				Weld = function(rig, to, offset, scale)
					w.patch = { rig = rig, to = to, offset = offset, scale = scale, t = w.now }
					return weld(rig, to, offset, scale)
				end,
			}, { __index = module })
		end
		loaded[name] = module
		return module
	end
	local HomeDogs = screen("HomeDogs")
	HomeDogs.Start(function() w.opened += 1 end)
	w.HomeDogs = HomeDogs

	---------------------------------------------------------------- o que o teste e o filme fazem
	-- o botão da casinha
	function w.press()
		triggered:Fire({ Name = "KennelPrompt", GetAttribute = function(_, k) return if k == "PlotIndex" then 1 else nil end }, me)
	end
	function w.pressed() -- com a espera do botão
		task.spawn(w.press)
	end
	function w.buy(level: number)
		w.save.Dog = level
		system.OnBought(owner, "Dog")
	end
	function w.dress(look: number) -- o visual raro (o número no DogLook; 0 = o de sempre), como o servidor avisa
		local body = bodies:FindFirstChild("Cao1")
		body:SetAttribute("Turn", w.now)
		body:SetAttribute("Skin", look)
	end
	function w.hurt(amount: number)
		system.Hurt(1, amount)
	end
	local think = w.now
	function w.step(dt: number)
		w.now += dt
		for i = #w.later, 1, -1 do
			local row = w.later[i]
			if w.now >= row[1] then
				table.remove(w.later, i)
				if type(row[2]) == "thread" then
					local ok, err = coroutine.resume(row[2])
					if not ok then
						table.insert(w.warns, tostring(err))
					end
				else
					row[2](table.unpack(row, 3))
				end
			end
		end
		for _, who in w.people do
			if who.goal then -- o Humanoid indo até onde mandaram
				local dx, dz = who.goal.X - who.x, who.goal.Z - who.z
				local far = math.sqrt(dx * dx + dz * dz)
				if far < 0.2 then
					who.goal = nil
				else
					local go = math.min(far, 24 * dt)
					who.x, who.z, who.fx, who.fz = who.x + dx / far * go, who.z + dz / far * go, dx / far, dz / far
				end
			end
			place(who)
		end
		while w.now - think >= D.Tick do
			think += D.Tick
			system.Step()
		end
		w.shown, w.drawn = {}, 0 -- os modelos e as peças soltas (MalaModel.Drawer) deste quadro
		frames:Fire(dt)
		local film = w.film
		if film and film.on then
			local cf, lens = film.at()
			film.frames += 1
			film.on, film.cf, film.lens = cf ~= nil, cf or film.cf, lens or film.lens
		end
	end
	function w.run(seconds: number, each: ((any) -> ())?)
		local till = w.now + seconds
		while w.now < till - 1e-6 do
			w.step(1 / 60)
			if each then
				each(w)
			end
		end
	end
	function w.find(prefix: string): any?
		for _, row in w.shown do
			if string.sub(row.name, 1, #prefix) == prefix then
				return row
			end
		end
		return nil
	end
	-- onde está, no quadro do terreno
	function w.flat(cf: any): (number, number, number)
		local p = frame:PointToObjectSpace(cf.Position)
		return p.X, p.Y, p.Z
	end
	for _, who in w.people do
		place(who)
	end
	if (spec.level or 0) > 0 then
		system.OnPlot(owner)
	end
	return w
end

-- Instance, signal e Node (os métodos delas): as peças de mentira, para quem monta outra cena (tests/expulso_tela_spec, telarival)
return { Yard = Yard, Instance = Instance, signal = signal, Node = Node }
