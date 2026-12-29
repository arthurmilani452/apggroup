--[[
	A volta a pé (NP4, NP6): o Police.luau, o Guards.luau e o ShopDoors.luau DE VERDADE numa loja com as medidas da Eletrônicos. O mundo é de mentira: relógio, corpos que
	andam para onde o Humanoid quer ir e param nas paredes, raio, e um caminho em grade no papel do PathfindingService (a porta fechada não o segura, como no jogo).
	- o policial derrubado lá dentro sai andando, seja onde for, e empurra a porta fechada por dentro; o que só perdeu a pessoa também. De fora, sem alarme, ninguém a abre;
	- o segurança dá a volta nas paredes e nas quinas até o posto; o reforço vai embora pela porta por onde chegou;
	- de um canto sem saída, os dois vão direto para o posto, e só depois do Astray;
	- quem cai ou escorrega larga o que fazia (Arrive, Gloat); o reforço derrubado conta no MaxExtra até levantar; o contratado leva as marcas da casa para o corpo de
	  reserva, e não fica se ela o dispensou no meio.
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

local CFrame, Vector3, Enum = roblox.CFrame, roblox.Vector3, roblox.Enum
local SRC = "avenida/src/"
local FRAME = 1 / 30
local CELL = 1

-- x0, z0, x1, z1 e a altura: tudo o que segura quem anda na Eletrônicos (zona 4, do lado de z negativo; a porta fica em z = -36, de x = 947 a 963)
local WALLS = {
	{ 911, -107, 999, -105, 18 }, { 911, -105, 913, -35, 18 }, { 997, -105, 999, -35, 18 }, -- fundo e lados
	{ 913, -37, 947, -35, 18 }, { 963, -37, 997, -35, 18 }, { 914, -35, 944, -34.4, 2.6 }, { 966, -35, 996, -34.4, 2.6 }, -- a frente
	{ 913, -87.5, 932, -86.5, 18 }, { 942, -87.5, 997, -86.5, 18 }, -- a divisória da sala dos fundos (passagem de x = 932 a 942)
	{ 938.6, -66, 971.4, -60, 6.4 }, -- o balcão
	{ 913, -60.8, 916.6, -45.2, 12 }, { 993.4, -60.8, 997, -45.2, 12 }, { 955, -86.4, 970.6, -82.8, 12 }, { 935.7, -49.7, 946.3, -44.3, 6 }, { 963.7, -49.7, 974.3, -44.3, 7 },
	{ 966.9, -55.6, 971.1, -51.4, 6 }, { 913, -67, 917, -63, 9 }, { 993, -67, 997, -63, 9 }, { 922, -63.5, 932, -58.5, 5 }, { 914, -41, 917, -38, 6 }, { 993, -41, 996, -38, 6 },
	{ 975, -85.5, 985, -80.5, 5 }, { 988, -104.5, 994, -100.5, 11 }, { 913, -105, 916, -97, 9 }, { 942, -104.5, 948, -99.5, 5 }, { 960, -104.5, 966, -99.5, 5 },
	{ 978, -96, 984, -91, 5 }, { 933, -104.5, 939, -99.5, 5 }, { 916.8, -77.2, 921.2, -72.8, 10 }, { 928.8, -77.7, 933.2, -73.3, 10 }, { 952.8, -77.7, 957.2, -73.3, 10 },
	{ 982.8, -77.2, 987.2, -72.8, 10 }, { 918.6, -100.4, 925.4, -93.6, 11 },
}
-- um canto sem saída (só no teste): quatro paredes em volta de (922, -82)
local PIT = { { 918, -86.4, 926, -85.4, 18 }, { 918, -79.6, 926, -78.6, 18 }, { 917, -86.4, 918, -78.6, 18 }, { 926, -86.4, 927, -78.6, 18 } }
-- e um beco com curva (só no teste): entra-se por (932, -54.8), sobe-se até a passagem de (925.5, -46.2) e chega-se ao fundo. As duas passagens têm 2,4 studs: um corpo
-- cabe, e o caminho em grade (que quer 2,8) acha que não
local NOOK = { { 919, -57, 932, -56, 18 }, { 919, -45, 932, -44, 18 }, { 919, -57, 920, -44, 18 }, { 931, -53.6, 932, -44, 18 }, { 925, -56, 926, -47.4, 18 } }
local FAR = Vector3.new(0, 3.4, 0) -- a praça

local chunks: { [string]: any } = {} -- cada módulo compila uma vez só; cada mundo tem o seu

local function World(more: { any }?): any
	local W: any = { now = 1000, warns = {}, effects = {}, alarms = {}, bodies = {}, paths = 0, late = 0 }

	---------------------------------------------------------------- o relógio
	local asleep: { any } = {}
	local function resume(thread: any, ...: any)
		local ok, err = coroutine.resume(thread, ...)
		if not ok then
			table.insert(W.warns, "erro numa thread: " .. tostring(err))
		end
	end
	local task: any = {}
	function task.spawn(f: any, ...: any): any
		local thread = coroutine.create(f)
		resume(thread, ...)
		return thread
	end
	function task.wait(seconds: number?): number
		local since = W.now
		table.insert(asleep, { At = since + math.max(seconds or 0, FRAME), Thread = coroutine.running() })
		coroutine.yield()
		return W.now - since
	end
	function task.delay(seconds: number, f: any, ...: any): any
		local thread = coroutine.create(f)
		local args = { ... }
		table.insert(asleep, { At = W.now + seconds, Thread = coroutine.create(function()
			resume(thread, table.unpack(args))
		end) })
		return thread
	end

	---------------------------------------------------------------- as instâncias
	local kind: any, methods: any = {}, {}
	local function signal(): any
		local s: any = { List = {} }
		function s:Connect(f: any): any
			table.insert(s.List, f)
			return { Disconnect = function()
				local i = table.find(s.List, f)
				if i then
					table.remove(s.List, i)
				end
			end }
		end
		function s:Fire(...: any)
			for _, f in table.clone(s.List) do
				f(...)
			end
		end
		return s
	end
	local function new(class: string, name: string?, parent: any?, props: { [string]: any }?): any
		local own: any = { ClassName = class, Name = name or class }
		if class == "Part" then
			own.CFrame, own.Size, own.CanCollide, own.Anchored, own.Transparency = CFrame.new(), Vector3.one, false, false, 0
			own.AssemblyLinearVelocity = Vector3.zero
		elseif class == "Humanoid" then
			own.HipHeight, own.WalkSpeed = 2.2, 16
		elseif class == "NumberValue" then
			own.Value, own.Changed = 0, signal()
		end
		for key, value in props or {} do
			own[key] = value
		end
		local o = setmetatable({ Own = own, Kids = {}, Marks = {} }, kind)
		if parent then
			o.Parent = parent
		end
		return o
	end
	W.new = new
	kind.__index = function(self: any, key: string): any
		local own = rawget(self, "Own")
		if methods[key] then
			return methods[key]
		elseif key == "Position" and own.CFrame then
			return own.CFrame.Position
		elseif own[key] ~= nil then
			return own[key]
		end
		return methods.FindFirstChild(self, key)
	end
	kind.__newindex = function(self: any, key: string, value: any)
		local own = rawget(self, "Own")
		if key == "Parent" then
			assert(value == nil or not own.Dead, "peça destruída não volta")
			local i = own.Parent and table.find(own.Parent.Kids, self)
			if i then
				table.remove(own.Parent.Kids, i)
			end
			own.Parent = value
			if value then
				table.insert(value.Kids, self)
			end
			return
		end
		own[key] = value
		if key == "Value" and own.Changed then
			own.Changed:Fire(value)
		end
	end
	function methods.IsA(self: any, class: string): boolean
		local own = self.Own.ClassName
		return class == own or (class == "BasePart" and own == "Part")
	end
	function methods.GetChildren(self: any): { any }
		return table.clone(self.Kids)
	end
	function methods.GetDescendants(self: any): { any }
		local out = {}
		local function walk(node: any)
			for _, child in node.Kids do
				table.insert(out, child)
				walk(child)
			end
		end
		walk(self)
		return out
	end
	function methods.FindFirstChild(self: any, name: string): any
		for _, child in self.Kids do
			if child.Own.Name == name then
				return child
			end
		end
		return nil
	end
	methods.WaitForChild = methods.FindFirstChild
	function methods.FindFirstChildOfClass(self: any, class: string): any
		for _, child in self.Kids do
			if child.Own.ClassName == class then
				return child
			end
		end
		return nil
	end
	function methods.IsDescendantOf(self: any, other: any): boolean
		local node = self.Own.Parent
		while node and node ~= other do
			node = node.Own.Parent
		end
		return node ~= nil
	end
	function methods.SetAttribute(self: any, name: string, value: any)
		self.Marks[name] = value
	end
	function methods.GetAttribute(self: any, name: string): any
		return self.Marks[name]
	end
	function methods.Destroy(self: any)
		self.Parent = nil
		self.Own.Dead = true
		for _, child in table.clone(self.Kids) do
			child:Destroy()
		end
	end
	function methods.PivotTo(self: any, cf: any)
		self.PrimaryPart.CFrame = cf
	end
	function methods.SetNetworkOwner(self: any)
		assert(not self.Anchored, "peça ancorada não tem dono de rede")
	end
	function methods.SetStateEnabled() end
	function methods.MoveTo(self: any, at: any)
		self.Own.Goal, self.Own.GoalAt = at, W.now
	end

	---------------------------------------------------------------- o que segura, o raio e o caminho
	local boxes: { any } = {}
	for _, list in { WALLS, more or {} } do
		for _, b in list do
			table.insert(boxes, { b[1], b[2], b[3], b[4], b[5] })
		end
	end
	local panels: { any } = {} -- as folhas da porta: só seguram fechadas (o ShopDoors manda no CanCollide)
	local function solid(x: number, z: number, wide: number, through: boolean?): boolean
		for _, b in boxes do
			if x > b[1] - wide and x < b[3] + wide and z > b[2] - wide and z < b[4] + wide then
				return true
			end
		end
		for _, p in if through then {} else panels do
			local at, size = p.CFrame.Position, p.Size
			if p.CanCollide and math.abs(x - at.X) < size.X / 2 + wide and math.abs(z - at.Z) < size.Z / 2 + wide then
				return true
			end
		end
		return false
	end
	W.solid = solid
	local Workspace = new("Workspace", "Workspace")
	W.Workspace = Workspace
	function methods.Raycast(_, from: any, delta: any): any
		local best: number? = nil
		local function try(x0: number, z0: number, x1: number, z1: number, top: number)
			local lo, hi = 0, 1
			for _, axis in { { from.X, delta.X, x0, x1 }, { from.Y, delta.Y, 0.2, top }, { from.Z, delta.Z, z0, z1 } } do
				local p, d, a, b = axis[1], axis[2], axis[3], axis[4]
				if math.abs(d) < 1e-9 then
					if p < a or p > b then
						return
					end
				else
					lo, hi = math.max(lo, math.min((a - p) / d, (b - p) / d)), math.min(hi, math.max((a - p) / d, (b - p) / d))
				end
			end
			if lo <= hi and lo > 0 and (best == nil or lo < best) then -- (de dentro da peça, o raio do Roblox não a acerta)
				best = lo
			end
		end
		for _, b in boxes do
			try(b[1], b[2], b[3], b[4], b[5])
		end
		for _, p in panels do
			if p.CanCollide then
				local at, size = p.CFrame.Position, p.Size
				try(at.X - size.X / 2, at.Z - size.Z / 2, at.X + size.X / 2, at.Z + size.Z / 2, 12)
			end
		end
		return if best then { Distance = best * delta.Magnitude, Position = from + delta * best, Instance = Workspace } else nil
	end
	local free: { [number]: boolean } = {} -- (as paredes não mudam, e o caminho passa pela porta)
	local function open(x: number, z: number): boolean
		local key = x * 10000 + z
		if free[key] == nil then
			free[key] = not solid(x * CELL, z * CELL, 1.4, true)
		end
		return free[key]
	end
	local function near(x: number, z: number): (number, number) -- encostado na parede: do lugar livre mais perto, como a malha do Roblox
		for ring = 0, 4 do
			local bx, bz, best = nil, nil, math.huge
			for dx = -ring, ring do
				for dz = -ring, ring do
					if dx * dx + dz * dz < best and open(x + dx, z + dz) then
						bx, bz, best = x + dx, z + dz, dx * dx + dz * dz
					end
				end
			end
			if bx and bz then
				return bx, bz
			end
		end
		return x, z
	end
	local function route(from: any, to: any): { any }?
		local x0, z0 = near(math.round(from.X / CELL), math.round(from.Z / CELL))
		local x1, z1 = near(math.round(to.X / CELL), math.round(to.Z / CELL))
		local list, came, at = { { x0, z0 } }, { [x0 * 10000 + z0] = 0 }, 1
		while at <= #list and #list < 30000 do
			local n = list[at]
			if math.abs(n[1] - x1) <= 1 and math.abs(n[2] - z1) <= 1 then
				local back, i = { to }, at
				while i > 0 do
					table.insert(back, 1, Vector3.new(list[i][1] * CELL, to.Y, list[i][2] * CELL))
					i = came[list[i][1] * 10000 + list[i][2]]
				end
				local points = { back[1] }
				for k = 2, #back do
					local a, b, c = back[k - 1], back[k], back[k + 1]
					if not c or (b - a).Unit:Dot((c - b).Unit) < 0.99 or (b - points[#points]).Magnitude >= 8 then
						table.insert(points, b)
					end
				end
				return points
			end
			for _, d in { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 }, { 1, 1 }, { 1, -1 }, { -1, 1 }, { -1, -1 } } do
				local x, z = n[1] + d[1], n[2] + d[2]
				if came[x * 10000 + z] == nil and open(x, z) and open(x, n[2]) and open(n[1], z) then
					came[x * 10000 + z] = at
					table.insert(list, { x, z })
				end
			end
			at += 1
		end
		return nil
	end
	local Paths = { CreatePath = function(): any
		local path: any = { Status = Enum.PathStatus.NoPath }
		local points: { any }? = nil
		function path:ComputeAsync(from: any, to: any)
			W.paths += 1
			task.wait(0.08)
			points = if W.now < (W.mute or 0) then nil else route(from, to) -- W.mute = até quando o Roblox não acha caminho nenhum
			path.Status = if points then Enum.PathStatus.Success else Enum.PathStatus.NoPath
		end
		function path:GetWaypoints(): { any }
			local out = {}
			for _, p in points :: { any } do
				table.insert(out, { Position = p, Action = Enum.PathWaypointAction.Walk })
			end
			return out
		end
		return path
	end }

	---------------------------------------------------------------- gente
	local folks: { any } = {}
	local Players = new("Players", "Players")
	Players.PlayerRemoving, Players.PlayerAdded = signal(), signal()
	function methods.GetPlayers(): { any }
		return table.clone(folks)
	end
	function W.person(x: number, z: number): (any, any)
		local character = new("Model", "Pessoa", Workspace)
		local root = new("Part", "HumanoidRootPart", character, { Size = Vector3.new(2, 2, 1), CFrame = CFrame.new(x, 3.4, z) })
		character.PrimaryPart = root
		new("Humanoid", nil, character)
		local player = new("Player", "Pessoa" .. #folks, Players, { UserId = 100 + #folks, DisplayName = "Pessoa", Character = character })
		player:SetAttribute("Tutorial", 99)
		table.insert(folks, player)
		return player, root
	end
	-- o corpo é de mentira (a raiz, a cabeça e o Humanoid): W.late = quanto o Roblox demora para o entregar
	local GuardBody = {
		Build = function(name: string, _: string): any
			if W.late > 0 then
				task.wait(W.late)
			end
			local model = new("Model", name)
			model.PrimaryPart = new("Part", "HumanoidRootPart", model, { Size = Vector3.new(2, 2, 1) })
			new("Part", "Head", model)
			new("Humanoid", nil, model)
			if not W.plain then
				model:SetAttribute("Body", "Alguém") -- um dos feitos no Blender
			end
			table.insert(W.bodies, model)
			return model
		end,
		Place = function(model: any, floor: any): any
			local cf = floor * CFrame.new(0, 3.2, 0)
			model:PivotTo(cf)
			return cf
		end,
		LoadAnim = function() end, SetPose = function() end, Walked = function() end,
		OnFail = function(f: any)
			W.fail = f
		end,
	}
	local tweens = { Create = function(_, value: any, info: any, goal: any): any
		local tween: any = { Completed = signal(), Cancel = function(self: any)
			self.Off = true
		end }
		function tween:Play()
			task.delay(info.Time, function()
				if not tween.Off then
					value.Value = goal.Value
					tween.Completed:Fire(Enum.PlaybackState.Completed)
				end
			end)
		end
		return tween
	end }

	---------------------------------------------------------------- os módulos do jogo
	local services: any = { Workspace = Workspace, Players = Players, PathfindingService = Paths, TweenService = tweens }
	local tree: any = {}
	local function node(path: string): any
		tree[path] = tree[path] or setmetatable({ Path = path }, { __index = function(_, key: string): any
			return node(if key == "Parent" then string.match(path, "^(.*)/[^/]+$") :: string else path .. "/" .. key)
		end })
		return tree[path]
	end
	local cache: any = {
		["ServerScriptService/Game/GuardBody"] = GuardBody,
		["ServerScriptService/Game/PoliceCar"] = { Init = function() end, Step = function() end },
	}
	function W.require(path: string): any
		if cache[path] == nil then
			chunks[path] = chunks[path] or luau.compile(fs.readFile(SRC .. path .. ".luau"))
			cache[path] = luau.load(chunks[path], { debugName = path, environment = setmetatable({
				script = node(path), workspace = Workspace, task = task, CFrame = CFrame, Vector3 = Vector3, Vector2 = roblox.Vector2, Color3 = roblox.Color3, Enum = Enum,
				UDim2 = roblox.UDim2, UDim = roblox.UDim,
				game = { GetService = function(_, name: string): any
					return services[name] or node(name)
				end },
				require = function(target: any): any
					return W.require(target.Path)
				end,
				warn = function(...: any)
					local text = {}
					for _, v in { ... } do
						table.insert(text, tostring(v))
					end
					table.insert(W.warns, table.concat(text, " "))
				end,
				os = setmetatable({ clock = function(): number
					return W.now
				end }, { __index = os }),
				Instance = { new = function(class: string): any
					return new(class)
				end },
				RaycastParams = { new = function(): any
					return {}
				end },
				PathWaypoint = { new = function(at: any): any
					return { Position = at, Action = Enum.PathWaypointAction.Walk }
				end },
				TweenInfo = { new = function(seconds: number): any
					return { Time = seconds }
				end },
				Random = { new = function(): any
					return { NextNumber = function(_, a: number?, b: number?): number
						return (a or 0) + math.random() * ((b or 1) - (a or 0))
					end, NextInteger = function(_, a: number, b: number): number
						return math.random(a, b)
					end }
				end },
			}, { __index = _G }) :: any })()
		end
		return cache[path]
	end

	---------------------------------------------------------------- o mapa: a rua da zona 4, o posto da polícia e a loja
	local map = new("Folder", "Map", Workspace)
	local ways = new("Folder", "Walkways", map)
	for _, z in { -29, 29 } do
		local lane = new("Part", "Lane", ways, { Size = Vector3.new(220, 1, 2), CFrame = CFrame.new(885, 0.8, z) })
		lane:SetAttribute("Zone", 4)
	end
	local police = new("Folder", "Police", Workspace)
	new("Part", "Post_4", police, { Size = Vector3.new(1.5, 0.2, 1.5), CFrame = CFrame.new(904, 0.4, 29) })
	local shop = new("Model", "Eletronicos", new("Folder", "Shops", Workspace))
	shop:SetAttribute("ShopId", "Eletronicos")
	new("Part", "Register", shop, { Size = Vector3.new(8, 4.5, 5), CFrame = CFrame.new(955, 8.8, -63) })
	new("Part", "BackDoor", shop, { Size = Vector3.new(10, 14, 0.8), CFrame = CFrame.new(979, 7.3, -107.2) })
	local posts = new("Folder", "GuardPosts", shop)
	for i, at in { { 927, -51 }, { 983, -51 }, { 955, -91 } } do
		local post = new("Part", "Post" .. i, posts, { Size = Vector3.new(4, 6, 4), CFrame = CFrame.new(at[1], 3.2, at[2]) })
		post:SetAttribute("Kind", "Eletronicos")
	end
	local eyes = new("Folder", "Cameras", shop)
	new("Part", "Camera1", eyes, { Size = Vector3.new(2.8, 2.8, 4.8), CFrame = CFrame.new(931, 16.7, -55) })
	local rooms = new("Folder", "Rooms", shop) -- a loja, de parede a parede
	for name, at in { SalesFloor = { -53, 32 }, DisplayArea = { -77.8, 17.5 }, BackRoom = { -96.2, 17.5 } } do
		new("Part", name, rooms, { Size = Vector3.new(84, 18, at[2]), CFrame = CFrame.new(955, 9.2, at[1]) })
	end
	local front = new("Model", "FrontDoor", shop)
	new("Part", "Center", front, { CFrame = CFrame.lookAt(Vector3.new(955, 4.7, -36), Vector3.new(955, 4.7, 0)) })
	for i, side in { -1, 1 } do
		local leaf = new("Model", "Leaf" .. i, front)
		new("Part", "Hinge", leaf, { CFrame = CFrame.new(955 + side * 8, 6, -36) })
		table.insert(panels, new("Part", "Panel", leaf, { Size = Vector3.new(8, 11.3, 0.4), CFrame = CFrame.new(955 + side * 4, 6.2, -36), CanCollide = true }))
	end

	local Registry = W.require("ServerScriptService/Game/Registry")
	W.Registry, W.Config = Registry, W.require("ReplicatedStorage/Shared/Config")
	W.Config.Police.PerZone = { [4] = 1 }
	Registry.Shops = { AlarmOn = function(id: string): boolean
		return W.alarms[id] == true
	end, StartAlarm = function() end }
	Registry.Remotes = setmetatable({ NotifyPlayer = function() end }, { __index = function(): any
		return { FireAllClients = function(_, name: string, at: any, extra: any)
			table.insert(W.effects, { Name = name, At = at, Extra = extra })
		end, FireClient = function() end }
	end })
	Registry.Combat = { DamagePlayer = function(player: any): boolean
		if W.floor then -- quem apanha cai na hora
			player.Character:SetAttribute("Knocked", true)
		end
		return true
	end }
	Registry.ShopDoors = W.require("ServerScriptService/Game/ShopDoors")
	W.doors = Registry.ShopDoors
	W.pushed = 0 -- quantas vezes alguém abriu a porta empurrando
	local push = W.doors.PushFor
	W.doors.PushFor = function(id: string, from: any): number
		local seconds = push(id, from)
		W.pushed += if seconds > 0 then 1 else 0
		return seconds
	end
	W.doors.Init()

	-- um passo de cada corpo: para onde o Humanoid quer ir, na velocidade dele; na parede escorrega de lado
	local function walk()
		for i = #W.bodies, 1, -1 do
			local model = W.bodies[i]
			if model.Own.Dead then
				table.remove(W.bodies, i)
				continue
			end
			local root, humanoid = model.PrimaryPart, model.Humanoid
			local goal = humanoid.Goal
			local speed = Vector3.zero
			if model.Parent and not root.Anchored and goal and W.now - humanoid.GoalAt < 8 then
				local at = root.Position
				local way = Vector3.new(goal.X - at.X, 0, goal.Z - at.Z)
				if way.Magnitude > 0.5 then
					local step = way.Unit * math.min(humanoid.WalkSpeed * FRAME, way.Magnitude)
					local x = if solid(at.X + step.X, at.Z, 1) then at.X else at.X + step.X
					local z = if solid(x, at.Z + step.Z, 1) then at.Z else at.Z + step.Z
					speed = Vector3.new(x - at.X, 0, z - at.Z) / FRAME
					root.CFrame = CFrame.lookAt(Vector3.new(x, at.Y, z), Vector3.new(x + way.X, at.Y, z + way.Z))
				end
			end
			root.AssemblyLinearVelocity = speed
		end
	end
	function W.run(seconds: number, each: (() -> boolean?)?): boolean
		local till = W.now + seconds
		while W.now < till - 1e-6 do
			W.now += FRAME
			walk()
			local due = {}
			for i = #asleep, 1, -1 do
				if asleep[i].At <= W.now then
					table.insert(due, table.remove(asleep, i))
				end
			end
			table.sort(due, function(a, b)
				return a.At < b.At
			end)
			for _, one in due do
				resume(one.Thread)
			end
			if each and each() then
				return true
			end
		end
		return false
	end
	return W
end

return function(t)
	local function flat(a: any, b: any): number
		return math.sqrt((a.X - b.X) ^ 2 + (a.Z - b.Z) ^ 2)
	end
	local function inside(at: any): boolean
		return at.Z < -36.5
	end
	local function quiet(W: any, who: string)
		t.eq(table.concat(W.warns, "; "), "", who .. ": sem erro nem aviso")
	end

	---------------------------------------------------------------- a polícia
	-- o policial da zona 4, posto em (x, z); `crowd` = outra pessoa na zona (sem ninguém ele dorme)
	local function officer(x: number, z: number, crowd: boolean, more: { any }?): (any, any, any, any)
		local W = World(more)
		local Police = W.require("ServerScriptService/Game/Police")
		Police.Init()
		W.run(1)
		if crowd then
			W.person(800, 0)
		end
		local cop = W.Workspace.Police.Officer_4_1
		cop.PrimaryPart.CFrame = CFrame.new(x, 3.4, z)
		return W, Police, cop, cop.PrimaryPart
	end
	local function knock(Police: any, cop: any)
		cop:SetAttribute("Health", 0)
		Police.OnHit(cop, nil)
	end
	-- anda até sair da loja: em quantos segundos, e o maior salto entre um quadro e outro (a 33 studs/s, 1,1)
	local function out(W: any, root: any, limit: number): (number?, number)
		local since, last, leap = W.now, root.Position, 0
		local gone = W.run(limit, function(): boolean
			leap = math.max(leap, flat(root.Position, last))
			last = root.Position
			return not inside(last)
		end)
		return if gone then W.now - since else nil, leap
	end

	for _, case in {
		{ 955, -57, true, "na frente do balcão" }, { 955, -72, true, "atrás do balcão" }, { 990, -91, true, "na sala dos fundos" }, { 919, -56, true, "no canto da esquerda" },
		{ 990, -45, false, "no canto da direita, com a zona vazia" }, { 930, -96, false, "nos fundos, com a zona vazia" },
	} :: { any } do
		local W, Police, cop, root = officer(case[1], case[2], case[3])
		knock(Police, cop)
		local seconds, leap = out(W, root, 60)
		t.check(seconds ~= nil and leap < 2, ("policial derrubado %s: sai andando (%s s, maior salto %.1f)"):format(case[4], tostring(seconds), leap))
		t.check(W.pushed > 0, "policial derrubado " .. case[4] .. ": empurra a porta por dentro")
		W.run(25)
		t.check(math.abs(root.Position.Z) < 33.6, ("policial derrubado %s: volta para a rua (%.0f, %.0f)"):format(case[4], root.Position.X, root.Position.Z))
		t.check(cop:GetAttribute("Knocked") == false and cop:GetAttribute("Back") == nil, "policial derrubado " .. case[4] .. ": volta a valer")
		quiet(W, "policial derrubado " .. case[4])
	end
	do -- não caiu: perdeu a pessoa lá dentro, e a porta fechou
		local W, _, cop, root = officer(925, -53, true)
		local runner = W.person(925, -70)
		runner.Character:SetAttribute("Carrying", 500)
		t.check(W.run(3, function(): boolean
			return cop:GetAttribute("Chasing") == true
		end), "policial atrás de alguém dentro da loja")
		W.run(0.5)
		runner.Character.PrimaryPart.CFrame = CFrame.new(FAR)
		local seconds, leap = out(W, root, 40)
		t.check(seconds ~= nil and leap < 2, ("policial que perdeu a pessoa dentro da loja: sai andando (%s s, maior salto %.1f)"):format(tostring(seconds), leap))
		t.check(W.paths <= 4, ("policial que perdeu a pessoa: um caminho só, não um a cada passo (%d)"):format(W.paths))
		quiet(W, "policial que perdeu a pessoa")
	end
	-- sem ninguém para pegar, no meio da loja: o ponto do passeio muda enquanto ele sai, e ele termina o caminho que já tem (antes ia reto para o ponto novo, batia na
	-- parede e ficava no canto até o Astray)
	for _, at in { { 925, -53 }, { 925, -42 }, { 955, -57 }, { 955, -72 }, { 919, -56 }, { 990, -91 } } do
		local W, _, _, root = officer(at[1], at[2], true)
		local seconds, leap = out(W, root, W.Config.Police.Astray + 5)
		local label = ("policial à toa dentro da loja, em (%d, %d)"):format(at[1], at[2])
		t.check(seconds ~= nil and seconds < 20 and leap < 2, ("%s: sai andando (%s s, maior salto %.1f)"):format(label, tostring(seconds), leap))
		t.check(W.paths <= 3, ("%s: um caminho só (%d)"):format(label, W.paths))
		quiet(W, label)
	end
	-- e quando o Roblox não acha o caminho logo: bate na parede, mas assim que ele responde sai pela calçada em frente (a ponta da pista pode ser longe demais). O rastro
	-- de antes de o porem ali não conta: por ele a volta era através da parede, e ele ficava indo e vindo até o Astray
	for _, at in { { 925, -53 }, { 940, -42 }, { 955, -72 } } do
		local W, _, _, root = officer(at[1], at[2], true)
		W.mute = W.now + 2
		local seconds, leap = out(W, root, W.Config.Police.Astray + 5)
		local label = ("policial na loja sem caminho por 2 s, em (%d, %d)"):format(at[1], at[2])
		t.check(seconds ~= nil and seconds < 15 and leap < 2, ("%s: sai andando (%s s, maior salto %.1f)"):format(label, tostring(seconds), leap))
		quiet(W, label)
	end
	do -- atrás de quem saiu: empurra também
		local W, _, cop, root = officer(955, -45, true)
		local runner = W.person(955, -10)
		runner.Character:SetAttribute("Carrying", 500)
		local seconds = out(W, root, 6)
		t.check(seconds ~= nil and cop:GetAttribute("Chasing") == true, "policial atrás de quem saiu da loja: empurra a porta e vai")
	end
	do -- de fora, sem alarme, a porta da loja continua fechada
		local W, _, cop, root = officer(955, -30, true)
		local thief = W.person(955, -50)
		thief.Character:SetAttribute("Carrying", 500)
		local seen = false
		W.run(10, function(): boolean
			seen = seen or cop:GetAttribute("Chasing") == true
			return false
		end)
		t.check(seen, "policial com o ladrão dentro da loja fechada: vai atrás")
		t.check(W.pushed == 0 and not inside(root.Position), "policial de fora, sem alarme: não abre a porta da loja")
		W.alarms.Eletronicos = true
		W.run(6)
		t.check(W.pushed > 0, "com o alarme, abre")
	end
	do -- sem saída
		local W, Police, cop, root = officer(922, -82, true, PIT)
		knock(Police, cop)
		local P = W.Config.Police
		W.run(P.DownTime + P.Astray - 3)
		t.check(flat(root.Position, Vector3.new(922, 0, -82)) < 5, "policial num canto sem saída: ainda lá antes do Astray")
		W.run(6)
		t.check(not inside(root.Position), "policial num canto sem saída: depois do Astray, direto para o posto")
		quiet(W, "policial num canto sem saída")
	end
	do -- um beco em que ele entrou atrás de alguém e que o PathfindingService acha que não tem saída: volta por onde veio
		local W, _, cop, root = officer(940, -54.8, true, NOOK)
		local runner = W.person(936, -54.8)
		local body = runner.Character.PrimaryPart
		runner.Character:SetAttribute("Carrying", 500)
		W.run(3, function(): boolean
			return cop:GetAttribute("Chasing") == true
		end)
		for _, at in { { 928.5, -54.8 }, { 928.5, -46.2 }, { 922.5, -46.2 }, { 922.5, -54 } } do
			W.run(6, function(): boolean -- devagar: ele vem colado
				local way = Vector3.new(at[1], 3.4, at[2]) - body.Position
				body.CFrame = CFrame.new(body.Position + way.Unit * math.min(way.Magnitude, 5 / 30))
				return way.Magnitude < 0.2
			end)
		end
		t.check(root.Position.X < 925 and root.Position.Z < -45, ("policial entra no beco atrás da pessoa (%.0f, %.0f)"):format(root.Position.X, root.Position.Z))
		body.CFrame = CFrame.new(FAR)
		local seconds, leap = out(W, root, W.Config.Police.Astray - 5)
		t.check(seconds ~= nil and leap < 2, ("policial num beco: sai por onde entrou (%s s, maior salto %.1f)"):format(tostring(seconds), leap))
		quiet(W, "policial num beco")
	end
	do -- o vão da porta (16 studs, em x = 955 e z = -36, a rua do lado de z maior): atravessa-se pelo meio, e de lado primeiro se vai para a frente dele
		local W = World()
		local function way(x: number, z: number, tx: number, tz: number, y: number?, rush: boolean?): string
			local at = W.doors.Way(Vector3.new(x, y or 3.4, z), Vector3.new(tx, 3.4, tz), rush)
			return ("%.1f,%.1f"):format(at.X, at.Z)
		end
		t.eq(way(955, -70, 904, 29), "904.0,29.0", "porta: longe dela, vai para onde ia")
		t.eq(way(957, -40, 904, 29), "957.0,-32.0", "porta: em frente ao vão, reto para o outro lado")
		t.eq(way(957, -36, 904, 29), "957.0,-32.0", "porta: no meio dela, continua")
		t.eq(way(946, -39, 904, 29), "951.0,-38.5", "porta: ao lado do vão, primeiro para a frente dele")
		t.eq(way(957, -33, 904, 29), "904.0,29.0", "porta: já passou")
		t.eq(way(957, -33, 955, -60), "957.0,-40.0", "porta: entrando, a mesma coisa")
		t.eq(way(964.5, -34, 955, -60), "959.0,-33.5", "porta: entrando de lado")
		t.eq(way(957, -40, 990, -60), "990.0,-60.0", "porta: quem não vai atravessar segue o caminho dele")
		t.eq(way(957, -40, 904, 29, 21), "904.0,29.0", "porta: no telhado ela não conta")
		t.eq(way(957, -33, 955, -125), "955.0,-125.0", "porta: atrás do prédio não é dentro dele")
		t.eq(way(957, -40, 955, -125), "955.0,-125.0", "porta: nem para quem está lá dentro")
		t.eq(way(957, -33, 1004, -60), "1004.0,-60.0", "porta: ao lado do prédio também não")
		t.eq(way(957, -33, 951, -60, nil, true), "951.0,-60.0", "porta, atrás de alguém: reto já passa pelo vão, então reto")
		t.eq(way(963, -31, 955, -45, nil, true), "955.0,-45.0", "porta, atrás de alguém: em diagonal também")
		t.eq(way(964.5, -34, 960, -60, nil, true), "959.0,-33.5", "porta, atrás de alguém: reto bateria no lado do vão, então pela frente dele")
	end
	do -- travado num móvel quando a pessoa sumiu: na volta isso não conta. Ele pergunta ao Roblox, em vez de refazer a perseguição de trás para a frente
		local W, _, cop, root = officer(955, -45, true)
		local runner = W.person(955, -50)
		local body = runner.Character.PrimaryPart
		runner.Character:SetAttribute("Carrying", 500)
		W.run(3, function(): boolean
			return cop:GetAttribute("Chasing") == true
		end)
		for _, at in { { 934, -55 }, { 934, -70 }, { 978, -70 }, { 978, -62 } } do -- quase uma volta inteira em torno do balcão
			W.run(20, function(): boolean
				local way = Vector3.new(at[1], 3.4, at[2]) - body.Position
				body.CFrame = CFrame.new(body.Position + way.Unit * math.min(way.Magnitude, 12 / 30))
				return way.Magnitude < 0.5
			end)
		end
		local humanoid = cop:FindFirstChildOfClass("Humanoid")
		humanoid.Jump = false
		body.CFrame = CFrame.new(955, 3.4, -63) -- em cima do balcão: ele empurra o móvel até travar (o pulo é o sinal)
		t.check(W.run(4, function(): boolean
			return humanoid.Jump == true
		end) and root.Position.X > 971, ("policial trava no balcão (%.0f, %.0f)"):format(root.Position.X, root.Position.Z))
		body.CFrame = CFrame.new(FAR)
		local seconds = out(W, root, 30)
		t.check(seconds ~= nil and seconds < 5, ("policial que travou atrás da pessoa e a perdeu: sai pelo caminho curto (%s s)"):format(tostring(seconds)))
		quiet(W, "policial depois de travar")
	end
	do -- a pessoa saiu e foi para o lado do prédio: ele sai pela porta e dá a volta, sem ficar indo e vindo nela
		local W, _, cop, root = officer(926, -54, true)
		local runner = W.person(922, -54)
		runner.Character:SetAttribute("Carrying", 500)
		W.run(3, function(): boolean
			return cop:GetAttribute("Chasing") == true
		end)
		W.doors.Toggle("Eletronicos")
		local corner = Vector3.new(903, 3.4, -44)
		runner.Character.PrimaryPart.CFrame = CFrame.new(corner)
		local there = W.run(14, function(): boolean
			return flat(root.Position, corner) < 9
		end)
		t.check(there, ("policial atrás de quem foi para o lado da loja: chega lá (%.0f, %.0f)"):format(root.Position.X, root.Position.Z))
		quiet(W, "policial atrás de quem foi para o lado da loja")
	end
	do -- escorregou comemorando
		local W, Police, cop = officer(955, 0, true)
		cop:SetAttribute("Gloat", true)
		t.check(Police.Slip(cop, 2), "policial escorrega")
		t.eq(cop:GetAttribute("Gloat"), nil, "policial que escorrega larga a comemoração")
		W.run(3)
		quiet(W, "policial escorregando")
	end

	---------------------------------------------------------------- os seguranças
	local function shop(pit: boolean?): (any, any)
		local W = World(if pit then PIT else nil)
		local Guards = W.require("ServerScriptService/Game/Guards")
		Guards.Init()
		W.run(0.3)
		return W, Guards
	end
	local function hit(Guards: any, guard: any)
		guard:SetAttribute("Health", 0)
		Guards.OnHit(guard, nil)
	end
	for _, case in {
		{ "Post1", 955, -72, 20, "atrás do balcão" }, { "Post3", 955, -57, 20, "do outro lado da divisória" }, { "Post2", 938, -42, 26, "atrás das prateleiras" },
		{ "Post3", 989, -90, 26, "no canto da sala dos fundos" },
	} :: { any } do
		local W, Guards = shop()
		local guard = W.Workspace.Guards["Eletronicos_" .. case[1]]
		local root, post = guard.PrimaryPart, W.Workspace.Shops.Eletronicos.GuardPosts[case[1]].Position
		root.CFrame = CFrame.new(case[2], 3.4, case[3])
		hit(Guards, guard)
		local last, leap = root.Position, 0
		local home = W.run(case[4], function(): boolean
			leap = math.max(leap, flat(root.Position, last))
			last = root.Position
			return flat(last, post) < 3
		end)
		t.check(home and leap < 2, ("segurança do %s derrubado %s: volta andando em até %d s (a %.0f studs, maior salto %.1f)"):format(case[1], case[5], case[4], flat(last, post), leap))
		quiet(W, "segurança derrubado " .. case[5])
	end
	do -- sem saída
		local W, Guards = shop(true)
		local guard = W.Workspace.Guards.Eletronicos_Post1
		local root = guard.PrimaryPart
		root.CFrame = CFrame.new(922, 3.4, -82)
		hit(Guards, guard)
		local AI = W.Config.GuardAI
		W.run(AI.DownTime + AI.Astray - 3)
		t.check(flat(root.Position, Vector3.new(922, 0, -82)) < 5, "segurança num canto sem saída: ainda lá antes do Astray")
		W.run(6)
		t.check(flat(root.Position, Vector3.new(927, 0, -51)) < 10, "segurança num canto sem saída: depois do Astray, direto para o posto")
	end

	-- o reforço: a câmera vê alguém no caixa e o chama
	local function extras(W: any): { any }
		local list = {}
		for _, guard in W.Workspace.Guards:GetChildren() do
			if guard:GetAttribute("Extra") == true then
				table.insert(list, guard)
			end
		end
		return list
	end
	local function called(): (any, any, any, any)
		local W, Guards = shop()
		W.alarms.Eletronicos = true
		local thief = W.person(955, -56)
		W.run(6, function(): boolean
			return extras(W)[1] ~= nil
		end)
		return W, Guards, extras(W)[1], thief
	end
	-- some onde: a quantos studs da porta dos fundos, e se foi passando por ela
	local function exit(W: any, guard: any, limit: number): (number?, any)
		local at, leave = guard.PrimaryPart.Position, nil
		local gone = W.run(limit, function(): boolean
			if guard.Own.Dead then
				return true
			end
			at, leave = guard.PrimaryPart.Position, leave or guard:GetAttribute("Leave")
			return false
		end)
		return if gone then flat(at, Vector3.new(979, 0, -102.6)) else nil, leave
	end
	do
		local W, Guards, extra = called()
		t.check(extra ~= nil and extra:GetAttribute("Arrive") == true, "a câmera chama o reforço, que chega pela porta dos fundos")
		W.run(5)
		t.eq(extra:GetAttribute("Arrive"), nil, "o reforço chegou")
		extra.PrimaryPart.CFrame = CFrame.new(951, 3.4, -56)
		hit(Guards, extra)
		local from, leave = exit(W, extra, 18)
		t.check(from ~= nil and from < 4 and leave ~= nil, ("o reforço derrubado no caixa vai embora pela porta dos fundos (%s studs dela)"):format(tostring(from)))
	end
	do
		local W, _, extra, thief = called()
		W.run(4)
		extra.PrimaryPart.CFrame = CFrame.new(935, 3.4, -53)
		thief.Character.PrimaryPart.CFrame = CFrame.new(FAR)
		W.alarms.Eletronicos = false
		local from, leave = exit(W, extra, 18)
		t.check(from ~= nil and from < 4 and leave ~= nil, ("acabou o alarme: o reforço vai embora pela porta dos fundos (%s studs dela)"):format(tostring(from)))
	end
	do -- o derrubado conta até levantar
		local W, Guards, extra = called()
		W.run(6, function(): boolean
			return #extras(W) >= 2
		end)
		W.run(6)
		t.eq(#extras(W), W.Config.Cameras.MaxExtra, "no máximo MaxExtra de uma vez")
		hit(Guards, extra)
		local most = 0
		W.run(W.Config.GuardAI.ExtraDownDelay - 0.1, function(): boolean
			most = math.max(most, #extras(W))
			return false
		end)
		t.eq(most, W.Config.Cameras.MaxExtra, "enquanto o derrubado está no chão não vem outro no lugar")
		local another = W.run(8, function(): boolean
			return #extras(W) > 2 or extra.Own.Dead
		end)
		t.check(another, "depois que ele levanta, vem")
	end
	do -- escorregou chegando
		local W, Guards, extra = called()
		t.eq(extra:GetAttribute("Arrive"), true)
		t.check(Guards.Slip(extra, 2), "o reforço escorrega na porta")
		t.eq(extra:GetAttribute("Arrive"), nil, "quem escorrega chegando não chega de novo")
		W.run(3)
		t.eq(extra:GetAttribute("Arrive"), nil)
		quiet(W, "o reforço escorregando")
	end
	do -- escorregou comemorando
		local W, Guards = shop()
		W.floor, W.alarms.Eletronicos = true, true
		W.person(927, -48)
		local guard = W.Workspace.Guards.Eletronicos_Post1
		W.run(3, function(): boolean
			return guard:GetAttribute("Gloat") == true
		end)
		t.eq(guard:GetAttribute("Gloat"), true, "derrubou: comemora")
		Guards.Slip(guard, 2)
		t.eq(guard:GetAttribute("Gloat"), nil, "quem escorrega larga a comemoração")
	end

	---------------------------------------------------------------- o segurança da casa
	local POST, DOOR = CFrame.lookAt(Vector3.new(3006, 0.2, -26), Vector3.new(3000, 0.2, 0)), CFrame.lookAt(Vector3.new(3000, 0.2, -3), Vector3.new(3000, 0.2, -10))
	local function nobody(): { any }
		return {}
	end
	local function hired(W: any): { any }
		local list = {}
		for _, guard in W.Workspace.Guards:GetChildren() do
			if string.sub(guard.Name, 1, 5) == "Home3" then
				table.insert(list, guard)
			end
		end
		return list
	end
	local function hire(W: any, Guards: any, level: number, door: any?)
		Guards.Hire("Home3", "CasaZe", POST, nobody, { HomeGuard = 3, Level = level }, door)
	end
	do -- os bonecos novos não andaram neste servidor: volta no corpo de antes, ainda da casa
		local W, Guards = shop()
		hire(W, Guards, 2)
		W.run(0.3)
		t.eq(hired(W)[1]:GetAttribute("HomeGuard"), 3, "o contratado leva a marca da casa")
		W.plain, W.late = true, 0.5
		W.fail()
		t.eq(#hired(W), 0, "o corpo novo sai")
		W.run(1)
		local list = hired(W)
		t.eq(#list, 1, "e volta um no corpo de antes")
		t.check(list[1] and list[1]:GetAttribute("HomeGuard") == 3 and list[1]:GetAttribute("Level") == 2, "com as marcas da casa")
		quiet(W, "o contratado no corpo de antes")
	end
	do -- dispensado enquanto o corpo de antes não chega
		local W, Guards = shop()
		hire(W, Guards, 1)
		W.run(0.3)
		W.plain, W.late = true, 0.5
		W.fail()
		Guards.Fire("Home3")
		W.run(1)
		t.eq(#hired(W), 0, "dispensado no meio: não fica ninguém")
	end
	do -- trocado enquanto chegava: vai embora sem a cena de chegada
		local W, Guards = shop()
		hire(W, Guards, 1, DOOR)
		local first = hired(W)[1]
		t.eq(first:GetAttribute("Arrive"), true, "o contratado chega pela porta")
		hire(W, Guards, 2, DOOR)
		t.eq(first:GetAttribute("Arrive"), nil, "trocado enquanto chegava: larga a chegada")
		t.eq(first:GetAttribute("HomeGuard"), nil, "e já não é o da casa")
		W.plain = true
		W.fail()
		t.check(first.Own.Dead, "quem ia embora, com os bonecos novos parados, só vai")
		W.run(6)
		local list = hired(W)
		t.eq(#list, 1, "fica o novo")
		t.eq(list[1] and list[1]:GetAttribute("Level"), 2)
		quiet(W, "a troca")
	end
end
