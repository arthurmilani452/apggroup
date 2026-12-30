--[[
	A entrega do presente (GiftScene) e a arma rara aparecendo (RareScene, com spec.scene = "RareScene") na tela, fora do Roblox: a cena, o StageSpot e o MalaModel são os do jogo; as pessoas, a câmera, os sons e as partículas são de mentira
	e ficam anotados; as paredes são caixas, e os raios são de conta. Quem usa: tests/presente_tela_spec.
	  local w = require(isto)(readFile, load, { models?, icons? })   models = { [nome] = { { "Rótulo_COR_Material", centro, tamanho } } }: os modelos que "já estão no jogo"
	  w.box({ x, y, z }, { lado, altura, fundo }, { yaw?, ghost? = nem se vê nem segura, hidden? = invisível mas com colisão, water? })
	  w.play(n, items) -> true ou false     o GiftScene.Play, com o done contado em w.done
	  w.step(dt)                            um quadro · w.skip() = apertou o PULAR · w.me = { Character, Root, Humanoid, Player } · w.person(nome, x, z)
	  w.eye, w.lens                         a câmera (CFrame) e a lente · w.film = a cena está na tela
	  w.sounds, w.puffs, w.clips, w.templates, w.warns     o que tocou, na ordem, com t = o segundo · w.casts = quantos raios
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local task = require("@lune/task")

local SCREENS, SHARED = "StarterPlayer/StarterPlayerScripts/", "ReplicatedStorage/Shared/"
-- os de verdade que mexem com Instance; o resto é de mentira ou vem do `load`
local REAL: { [string]: string } = { GiftScene = SCREENS, RareScene = SCREENS, MalaModel = SCREENS, PrizeWords = SCREENS, StageSpot = SCREENS, WeaponBuilder = SHARED, ModelStore = SHARED }
local CFrame, Vector3, Vector2, Color3, Enum = roblox.CFrame, roblox.Vector3, roblox.Vector2, roblox.Color3, roblox.Enum

local function signal(): any
	local list: { [any]: boolean } = {}
	local self = {}
	function self.Connect(_, fn)
		list[fn] = true
		return { Disconnect = function() list[fn] = nil end }
	end
	function self.Once(_, fn)
		local function once(...)
			list[once] = nil
			fn(...)
		end
		return self:Connect(once)
	end
	function self.Fire(_, ...)
		for fn in table.clone(list) do
			fn(...)
		end
	end
	return self
end

-- as Instances de mentira: propriedades, filhos e atributos, só o bastante para a cena rodar
local Node = {}
local meta = {}
local function new(class: string, parent: any?): any
	local self = setmetatable({ class = class, kids = {}, marks = {}, heard = {}, props = { Name = class, ClassName = class } :: { [string]: any } }, meta)
	if class == "Part" then
		self.CFrame, self.Size, self.Color = CFrame.new(), Vector3.new(4, 1, 2), Color3.new(0.6, 0.6, 0.6)
		self.Material, self.Transparency, self.LocalTransparencyModifier, self.CanCollide = Enum.Material.Plastic, 0, 0, true
	end
	if parent then
		self.Parent = parent
	end
	return self
end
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
	local heard = rawget(self, "heard")[key]
	if heard then
		heard:Fire()
	end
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
		for _, d in kid:GetDescendants() do
			table.insert(out, d)
		end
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
function Node:EquipTool(tool: any) -- (o humanoide)
	tool.Parent = self.Parent
end
function Node:GetAttribute(key: string): any
	return rawget(self, "marks")[key]
end
function Node:SetAttribute(key: string, value: any)
	rawget(self, "marks")[key] = value
end
function Node:GetPropertyChangedSignal(key: string): any
	local heard = rawget(self, "heard")
	heard[key] = heard[key] or signal()
	return heard[key]
end
function Node:GetPivot(): any
	return CFrame.new()
end
function Node:Destroy()
	self.Parent = nil
	self.Gone = true
end

return function(readFile: (string) -> string, load: (string) -> any, spec: any?): any
	local given = spec or {}
	local w: any = {
		now = 100, sounds = {}, puffs = {}, clips = {}, templates = {}, warns = {}, solids = {}, casts = 0, done = 0, later = {}, stopped = {},
		still = false, low = false, calm = true, alarm = false, refuse = false, owner = false, screen = Vector2.new(1280, 720), eye = CFrame.new(0, 8, 14), lens = 70, controls = true,
	}
	local function note(list: { any }, row: any)
		row.t = w.now - (w.began or w.now)
		table.insert(list, row)
	end

	---------------------------------------------------------------- o mundo: caixas e raios
	local space, effects = new("Folder"), new("Folder")
	effects.Name, effects.Parent = "AvenidaFX", space
	w.effects = effects
	function w.box(at: { number }, size: { number }, opts: any?): any
		local o = opts or {}
		local part = new("Part")
		part.Name, part.Size = o.name or "Box", Vector3.new(size[1], size[2], size[3])
		part.CFrame = o.cframe or CFrame.new(at[1], at[2], at[3]) * CFrame.Angles(0, math.rad(o.yaw or 0), 0)
		part.CanCollide, part.Transparency = not (o.ghost or o.loose), if o.ghost or o.hidden then 1 else 0
		part.Material = if o.water then Enum.Material.Water else Enum.Material.Plastic
		table.insert(w.solids, { part = part, half = part.Size / 2, back = part.CFrame:Inverse(), cf = part.CFrame })
		return part
	end

	-- o raio (ou a bola de raio r) contra uma caixa: a distância e o ponto onde encosta; quem já começa dentro não conta, como no Roblox
	local function meet(one: any, from: any, way: any, r: number): number?
		local o, d, h = one.back * from, one.back:VectorToWorldSpace(way), one.half + Vector3.one * r
		local near, far = 0, 1
		local inside = math.abs(o.X) < h.X and math.abs(o.Y) < h.Y and math.abs(o.Z) < h.Z
		if inside then
			return nil
		end
		for _, axis in { "X", "Y", "Z" } do
			local p, v, half = o[axis], d[axis], h[axis]
			if math.abs(v) < 1e-9 then
				if math.abs(p) > half then
					return nil
				end
			else
				local a, b = (-half - p) / v, (half - p) / v
				near, far = math.max(near, math.min(a, b)), math.min(far, math.max(a, b))
				if near > far then
					return nil
				end
			end
		end
		return near
	end
	local function shoot(from: any, way: any, r: number, params: any): any
		w.casts += 1
		local best, who = math.huge, nil
		for _, one in w.solids do
			if not params.Skip[one.part] then
				local u = meet(one, from, way, r)
				if u and u < best then
					best, who = u, one
				end
			end
		end
		if not who then
			return nil
		end
		local at = from + way * best
		local p, h = who.back * at, who.half
		local touch = who.cf * Vector3.new(math.clamp(p.X, -h.X, h.X), math.clamp(p.Y, -h.Y, h.Y), math.clamp(p.Z, -h.Z, h.Z))
		return { Instance = who.part, Position = touch, Material = who.part.Material, Distance = way.Magnitude * best }
	end
	w.shoot = shoot
	local camera = setmetatable({}, { __index = function(_, key)
		return ({ ViewportSize = w.screen, CFrame = w.eye, FieldOfView = w.lens } :: any)[key]
	end })
	local proxy = setmetatable({
		Raycast = function(_, from, way, params) return shoot(from, way, 0, params) end,
		Spherecast = function(_, from, r, way, params) return shoot(from, way, r, params) end,
		BulkMoveTo = function(_, parts, places)
			for i, part in parts do
				if not places[i] then
					error("BulkMoveTo sem lugar para a peça " .. i)
				end
				part.CFrame = places[i]
			end
		end,
	}, { __index = function(_, key)
		return if key == "CurrentCamera" then camera else nil
	end })

	---------------------------------------------------------------- as pessoas
	local people: { any } = {}
	function w.person(name: string, x: number, z: number): any
		local character, humanoid = new("Model", space), new("Humanoid")
		character.Name = name
		for _, one in { { "HumanoidRootPart", 2, 2, 1, 3 }, { "UpperTorso", 2, 1.6, 1, 3.4 }, { "Head", 1.2, 1.2, 1.2, 4.6 }, { "RightHand", 0.8, 0.3, 0.8, 2.2 } } do
			local part = new("Part", character)
			part.Name, part.Size, part.CFrame = one[1], Vector3.new(one[2], one[3], one[4]), CFrame.new(x, one[5], z)
		end
		new("Decal", character.Head).LocalTransparencyModifier = 0
		local root = character.HumanoidRootPart
		root.Anchored, root.AssemblyLinearVelocity = false, Vector3.zero
		humanoid.Health, humanoid.AutoRotate, humanoid.FloorMaterial, humanoid.MoveDirection, humanoid.Parent = 100, true, Enum.Material.Grass, Vector3.zero, character
		local user = new("Player")
		user.Name, user.Character = name, character
		table.insert(people, user)
		return { Player = user, Character = character, Root = root, Humanoid = humanoid }
	end
	w.me = w.person("eu", 0, 0)

	---------------------------------------------------------------- o jogo em volta
	local function plain(class: string, props: any): any
		local one = new(class)
		for key, value in props do
			if key ~= "Parent" and key ~= "Skin" then
				one[key] = value
			end
		end
		one.Parent = props.Parent
		return one
	end
	local gui, prompts = { TouchControlsEnabled = true }, { Enabled = true }
	w.gui, w.prompts = gui, prompts
	local keys = {
		Enable = function() w.controls = true end,
		Disable = function() w.controls = false end,
	}
	local scripts = new("Folder", w.me.Player)
	scripts.Name = "PlayerScripts"
	new("Folder", scripts).Name = "PlayerModule"
	local fakes: { [string]: any } = {
		AssetIds = given.icons or { malote = "rbxassetid://1", pecas = "rbxassetid://2", decod_raro = "rbxassetid://3", fumaca = "rbxassetid://4", casca_banana = "" },
		Alarm = { IsActive = function() return w.alarm end },
		PanelKit = { Full = function(n) return tostring(n) end, Money = function(n) return "$" .. n end },
		Locale = { T = function(key) return key end },
		UIKit = { create = plain, label = function(props) return plain("TextLabel", props) end, lessMotion = function() return w.still end, TitleFont = "gordinha", autoScale = function() return { Scale = 1 } end, popIn = function() end,
			popOut = function(object) object:Destroy() end },
		SceneKit = {
			Calm = function() return w.calm and not w.film end, Still = function() return w.still end, Low = function() return w.low end,
			Body = function(p)
				local character = (p or w.me.Player).Character
				local humanoid = character and character:FindFirstChild("Humanoid")
				if humanoid and humanoid.Health > 0 then
					return character, character:FindFirstChild("HumanoidRootPart"), humanoid
				end
				return nil, nil, nil
			end,
		},
		BodyAnim = { Play = function(character, clip)
			note(w.clips, { who = character.Name, clip = clip })
			return function() table.insert(w.stopped, clip) end
		end },
		FX = {
			Folder = function() return effects end,
			Sound = function(name, at, volume, speed) note(w.sounds, { name = name, at = at, volume = volume, speed = speed }) end,
			Puff = function(at, kind) note(w.puffs, { at = at, kind = kind }) end,
			Template = function(name, at, seconds)
				note(w.templates, { name = name, at = at, seconds = seconds })
				return w.owner
			end,
			Block = function(parent, size)
				local part = new("Part")
				part.Size, part.Anchored, part.CanCollide, part.Parent = size, true, false, parent
				return part
			end,
			Made = function(name)
				local list = given.models and given.models[name]
				if not list then
					return nil
				end
				local model = new("Model")
				for _, p in list do
					local part = new("Part", model)
					part.Name, part.CFrame, part.Size = p[1], CFrame.new(p[2][1], p[2][2], p[2][3]), Vector3.new(p[3][1], p[3][2], p[3][3])
					part.Material = if string.find(p[1], "_Glass") then Enum.Material.Glass else Enum.Material.SmoothPlastic
				end
				return model
			end,
		},
		-- o Cutscenes.Film: a montagem e o primeiro quadro na hora, os outros a cada passo; um erro vira aviso e acaba a cena
		Cutscenes = { Film = function(at, extra)
			if w.refuse or w.film then
				return false
			end
			local film: any = { extra = extra }
			w.film, w.began = film, w.now
			function film.finish(skipped: boolean)
				w.film = nil
				if skipped and extra.skip then
					extra.skip()
				end
				local ok, err = pcall(extra.done)
				if not ok then
					table.insert(w.warns, "done: " .. tostring(err))
				end
			end
			function film.advance()
				local ok, cf, lens = pcall(at)
				if not ok then
					table.insert(w.warns, "quadro: " .. tostring(cf))
				end
				if ok and cf then
					w.eye, w.lens = cf, lens
				else
					film.finish(false)
				end
			end
			w.screenGui = new("ScreenGui")
			extra.setup(w.screenGui)
			film.advance()
			return true
		end },
	}
	local loaded: { [string]: any } = {}
	local screen
	local services: { [string]: any } = {
		Workspace = proxy, GuiService = gui, ProximityPromptService = prompts,
		Players = { LocalPlayer = w.me.Player, GetPlayers = function() return people end },
		ServerStorage = { FindFirstChild = function() return nil end },
		ReplicatedStorage = { FindFirstChild = function() return nil end, WaitForChild = function() return { WaitForChild = function(_, name) return name end } end },
	}
	screen = function(name: any): any
		if type(name) ~= "string" then
			return { GetControls = function() return keys end } -- o PlayerModule
		elseif fakes[name] then
			return fakes[name]
		elseif loaded[name] then
			return loaded[name]
		elseif not REAL[name] then
			return load(name)
		end
		local env = setmetatable({
			script = { Parent = setmetatable({ WaitForChild = function(_, k) return k end }, { __index = function(_, k) return k end }) }, workspace = proxy, require = screen, Instance = { new = new },
			game = { GetService = function(_, service) return services[service] or error(name .. " pediu o serviço " .. service) end },
			CFrame = CFrame, Vector3 = Vector3, Vector2 = Vector2, Color3 = Color3, Enum = Enum, UDim2 = roblox.UDim2, UDim = roblox.UDim, NumberRange = roblox.NumberRange,
			NumberSequence = roblox.NumberSequence, NumberSequenceKeypoint = roblox.NumberSequenceKeypoint, ColorSequence = roblox.ColorSequence,
			RaycastParams = { new = function()
				local params: any = { Skip = {} }
				function params.AddToFilter(self, one) self.Skip[one] = true end
				return params
			end },
			os = { clock = function() return w.now end },
			task = { spawn = task.spawn, wait = function(seconds) -- quem espera faz o tempo andar
				w.step(seconds or 1 / 60)
				return seconds or 1 / 60
			end, delay = function(seconds, fn, ...) table.insert(w.later, { w.now + seconds, fn, ... }) end },
			warn = function(...) table.insert(w.warns, table.concat({ ... }, " ")) end,
		}, { __index = getfenv() })
		local path = "avenida/src/" .. REAL[name] .. name .. ".luau"
		loaded[name] = luau.load(luau.compile(readFile(path)), { debugName = name, environment = env :: any })()
		return loaded[name]
	end
	w.Scene = screen(given.scene or "GiftScene")
	w.new = new
	w.Builder = screen("WeaponBuilder") -- a arma de verdade, para comparar

	---------------------------------------------------------------- o que o teste faz
	function w.play(n: number, items: any?): boolean
		local function done()
			w.done += 1
		end
		if given.scene == "RareScene" then
			return w.Scene.Play(n, done)
		end
		return w.Scene.Play(n, items or { { kind = "Money", amount = 1500 } }, done)
	end
	function w.skip()
		w.film.finish(true)
	end
	function w.step(dt: number)
		w.now += dt
		for i = #w.later, 1, -1 do
			local one = w.later[i]
			if w.now >= one[1] then
				table.remove(w.later, i)
				one[2](table.unpack(one, 3))
			end
		end
		if w.film then
			w.film.advance()
		end
	end
	function w.run(seconds: number, dt: number?)
		for _ = 1, math.ceil(seconds / (dt or 1 / 30)) do
			w.step(dt or 1 / 30)
		end
	end
	-- a pasta da cena, ou nil quando ela já foi embora
	function w.stage(): any
		return effects:FindFirstChild(given.scene or "GiftScene")
	end
	return w
end
