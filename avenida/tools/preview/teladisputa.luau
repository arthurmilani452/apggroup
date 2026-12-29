--[[
	A DISPUTA na tela, fora do Roblox: a coroa (CrownFX), o gato (TapFX), o tênis (ShoeFX) e a obra do próximo nível (ScaffoldFX) são os do jogo, com o MalaModel e o DisputeLook de verdade; os sete terrenos,
	as pessoas, a câmera, os sons e as partículas são de mentira e ficam anotados. Quem usa: tests/disputa_tela_spec e obra_tela_spec.
	  local w = require(isto)(readFile, load, "CrownFX", { models? = { [nome] = { { "Rótulo_COR_Material", centro, tamanho } } }, levels? = { a casa de cada terreno } })
	  w.start()                    liga o módulo (o Start dele roda como no jogo, com as esperas dele)
	  w.step(dt) · w.run(s, fn?)   um quadro · vários, chamando fn(dt) depois de cada um
	  w.set({ nome = valor })      os atributos de ReplicatedStorage.Dispute, o ...At por último, como o servidor
	  w.person(nome, id, x, z)     alguém no servidor: { Player, Character, Head, ... } · w.me = quem está jogando (id 1)
	  w.house(n, nível)            a casa do terreno n cai e sobe outra
	  w.box(n, pode) -> prompt     a caixinha do servidor (TapBox), com o botão ARRANCAR; pode = este jogador é da casa. prompt.PromptButtonHoldBegan:Fire()
	  w.skin(n, fase)              a máquina da casa n dentro do salão, desenhada nesta tela; fase = nil: o salão não aparece aqui
	  w.tread(n, modelo?)          a esteira do terreno n, com o modelo de nome tal (nil = em blocos), e a placa do nome dela, a do TreadmillFX. Sem isto, não há esteira
	  w.floor(x, z)                a altura do chão (o raio da tela acha esta)
	  w.find(nome) -> { modelo }   o que a tela pôs em cena com esse nome · w.at(modelo) = o CFrame dele (pela primeira peça)
	  w.sounds, w.puffs, w.templates, w.films, w.warns     o que tocou, na ordem, com t = o segundo
	  w.party, w.partyAt           a festa de "melhorou a base" (BaseUp.Stage): em que pé está e o segundo dela
	  w.still, w.low, w.calm, w.eye                        "menos movimento", gráficos leves, ninguém ocupado, a câmera
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

local SCREENS = "StarterPlayer/StarterPlayerScripts/"
local REAL: { [string]: string } = { CrownFX = SCREENS, TapFX = SCREENS, ShoeFX = SCREENS, ScaffoldFX = SCREENS, MalaModel = SCREENS, DisputeKit = SCREENS }
local CFrame, Vector3, Vector2, Color3, Enum = roblox.CFrame, roblox.Vector3, roblox.Vector2, roblox.Color3, roblox.Enum
local UTC = 1700000000 -- o relógio do servidor quando w.now = 0

local function signal(): any
	local list: { [any]: boolean } = {}
	local self = {}
	function self.Connect(_, fn)
		list[fn] = true
		return { Disconnect = function() list[fn] = nil end }
	end
	self.Once = self.Connect
	function self.Fire(_, ...)
		for fn in table.clone(list) do
			fn(...)
		end
	end
	return self
end

-- as Instances de mentira: propriedades, filhos, atributos e os avisos de mudança
local Node = {}
local meta = {}
local PARTS: { [string]: boolean } = { Part = true, MeshPart = true }
local function new(class: string, parent: any?): any
	local self = setmetatable({ class = class, kids = {}, marks = {}, heard = {}, props = { Name = class, ClassName = class } :: { [string]: any } }, meta)
	if PARTS[class] then
		self.CFrame, self.Size, self.Color = CFrame.new(), Vector3.new(4, 1, 2), Color3.new(0.6, 0.6, 0.6)
		self.Material, self.Transparency, self.LocalTransparencyModifier, self.CanCollide, self.Reflectance = Enum.Material.Plastic, 0, 0, true, 0
	elseif class == "ProximityPrompt" then
		self.Enabled, self.PromptButtonHoldBegan, self.PromptButtonHoldEnded = true, signal(), signal()
	elseif class == "ParticleEmitter" then
		self.Sparks = 0
		self.props.Emit = function(_, n) self.Sparks += n end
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
end
function Node:IsA(class: string): boolean
	local own = rawget(self, "class")
	return own == class or (class == "BasePart" and PARTS[own] == true)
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
Node.WaitForChild = Node.FindFirstChild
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
	local marks = rawget(self, "marks")
	if marks[key] ~= value then
		marks[key] = value
		local heard = rawget(self, "heard")[key]
		if heard then
			heard:Fire()
		end
	end
end
function Node:GetAttributeChangedSignal(key: string): any
	local heard = rawget(self, "heard")
	heard[key] = heard[key] or signal()
	return heard[key]
end
function Node:GetPivot(): any
	return CFrame.new()
end
function Node:Destroy()
	self.Parent = nil
end
function Node:ClearAllChildren()
	for _, kid in self:GetChildren() do
		kid:Destroy()
	end
end

return function(readFile: (string) -> string, load: (string) -> any, module: string, spec: any?): any
	local given = spec or {}
	local w: any = {
		now = 50, sounds = {}, puffs = {}, templates = {}, films = {}, warns = {}, still = false, low = false, calm = true, busy = false, owner = false,
		screen = Vector2.new(1280, 720), eye = CFrame.new(0, 12, 0), lens = 70,
	}
	local function note(list: { any }, row: any)
		row.t = w.now
		table.insert(list, row)
	end

	---------------------------------------------------------------- as esperas do módulo: cada uma é uma linha que volta na hora dela
	local waiting: { { At: number, Line: thread, Since: number } } = {}
	local function go(line: thread, ...)
		local ok, err = coroutine.resume(line, ...)
		if not ok then
			table.insert(w.warns, "parou: " .. tostring(err))
		end
	end
	local tasks = {
		spawn = function(fn, ...)
			local line = coroutine.create(fn)
			go(line, ...)
			return line
		end,
		delay = function(seconds, fn, ...)
			local pack = table.pack(...)
			local line = coroutine.create(function() fn(table.unpack(pack, 1, pack.n)) end)
			table.insert(waiting, { At = w.now + seconds, Line = line, Since = w.now })
			return line
		end,
		wait = function(seconds)
			table.insert(waiting, { At = w.now + (seconds or 0), Line = coroutine.running(), Since = w.now })
			return coroutine.yield()
		end,
		cancel = function(line)
			for i = #waiting, 1, -1 do
				if waiting[i].Line == line then
					table.remove(waiting, i)
				end
			end
		end,
	}

	---------------------------------------------------------------- o mundo: a praça e os sete terrenos
	local space, effects, dispute = new("Workspace"), new("Folder"), new("Folder")
	effects.Name, effects.Parent, dispute.Name = "AvenidaFX", space, "Dispute"
	w.effects, w.dispute, w.space = effects, dispute, space
	local plots = new("Folder", space)
	plots.Name = "Plots"
	local levels: { number } = given.levels or { 1, 2, 3, 4, 2, 3, 4 }
	function w.plot(n: number): any
		return plots:FindFirstChild("Plot" .. n)
	end
	function w.house(n: number, level: number)
		local built = w.plot(n).Built
		for i = 1, 4 do
			local old = built:FindFirstChild("Casa" .. i)
			if old then
				old:Destroy()
			end
		end
		new("Model", built).Name = "Casa" .. level
	end
	for n = 1, 7 do
		local a = math.rad(60 + 30 * n)
		local x, z = 160 * math.cos(a), 160 * math.sin(a)
		local plot, anchors = new("Model", plots), new("Part")
		plot.Name = "Plot" .. n
		anchors.Name, anchors.Parent = "Anchors", plot
		anchors.CFrame = CFrame.lookAt(Vector3.new(x, 0, z), Vector3.new(2 * x, 0, 2 * z)) -- o +Z do terreno é a praça
		for name, at in { Door = { 0, 0, -2 }, Farm = { -18.5, 0, 8 }, Gate = { 0, 0, 34 }, Vault = { 0, 1, -14 } } do
			local mark = new("Attachment", anchors)
			mark.Name, mark.props.Position = name, Vector3.new(at[1], at[2], at[3])
		end
		local built = new("Model", plot)
		built.Name = "Built"
		local mint = new("Model", built)
		mint.Name = "Mint"
		local base = new("Part", mint)
		base.Name, base.CFrame = "Anchor", anchors.CFrame * CFrame.new(-18.5, 0, 8)
		for i, color in { "7CCF7A", "2E8B57" } do
			local bill = new("Part", mint)
			bill.Name, bill.Color, bill.CFrame = "Nota_" .. color, Color3.fromHex(color), base.CFrame * CFrame.new(0, i, 0)
		end
		w.house(n, levels[n])
	end
	-- a esteira de cada terreno, no lugar do Config.PlotLook.Treadmill, com a lona e o painel para a praça
	local T = load("Config").PlotLook.Treadmill
	local BELT = T.Belt
	local function frameOf(belt: any): any
		return belt.CFrame * CFrame.new(-(BELT.X0 + BELT.X1) / 2, belt.Size.Y / 2 - BELT.Top, 0)
	end
	function w.tread(n: number, name: string?): any
		local built = w.plot(n).Built
		local tread = built:FindFirstChild("Treadmill")
		if not tread then
			tread = new("Model", built)
			tread.Name = "Treadmill"
			local at = w.plot(n).Anchors.CFrame * CFrame.new(T.At[1], T.Up, T.At[2]) * CFrame.Angles(0, math.rad(T.Yaw), 0)
			local belt = new("Part", tread)
			belt.Name, belt.Size = "Belt", Vector3.new(BELT.X1 - BELT.X0, 0.6, BELT.Half * 2)
			belt.CFrame = at * CFrame.new((BELT.X0 + BELT.X1) / 2, BELT.Top - 0.3, 0)
			local view = new("Folder", effects)
			view.Name = "TreadmillView"
			local shine = new("Part", view)
			shine.Name, shine.CFrame = "Shine", at * CFrame.new(0, 6, 0)
			local tag = new("BillboardGui", shine)
			tag.Name, tag.StudsOffset = "TreadmillTag", Vector3.zero
			tread:SetAttribute("Frame", at)
			tread:SetAttribute("Tag", tag)
		end
		for _, one in tread:GetChildren() do
			if one:GetAttribute("Model3D") then
				one:Destroy()
			end
		end
		if name then
			local skin = new("Model", tread)
			skin.Name = "Skin"
			skin:SetAttribute("Model3D", name)
		end
		return tread
	end
	-- os pisos do gerador: os anéis da praça, o caminho e o quintal de cada casa
	function w.floor(x: number, z: number): number
		local r = math.sqrt(x * x + z * z)
		for _, ring in { { 15, 0.3 }, { 31, 0.25 }, { 41.8, 0.2 }, { 43.2, 0.15 }, { 45, 0.1 } } do
			if r < ring[1] then
				return ring[2]
			end
		end
		for n = 1, 7 do
			local at = w.plot(n).Anchors.CFrame:PointToObjectSpace(Vector3.new(x, 0, z))
			if math.abs(at.X) < 30 and at.Z > -35 and at.Z < 35 then
				return if (math.abs(at.X) < 4 and at.Z > -1) or (math.abs(at.X) < 15 and at.Z < -2) then 0.2 else 0.1
			elseif math.abs(at.X) < 4.72 and at.Z >= 35 and at.Z < 116 then
				return if math.abs(at.X) > 4.02 then 0.29 else 0.1
			end
		end
		return 0
	end
	function w.box(n: number, mine: boolean): any
		local box = new("Part", space)
		box.Name, box.CFrame = "TapBox", w.plot(n).Anchors.CFrame * CFrame.new(-5.2, 4.9, -1.5)
		local prompt = new("ProximityPrompt", box)
		prompt.Name, prompt.Enabled = "CutPrompt", mine
		prompt:SetAttribute("PlotIndex", n)
		return prompt
	end
	function w.skin(n: number, stage: number?)
		local mint = w.plot(n).Built.Mint
		for _, one in mint:GetChildren() do
			if one:GetAttribute("Stage") then
				one:Destroy()
			end
		end
		mint:SetAttribute("Scale", 0.76)
		mint.Anchor.CFrame = w.plot(n).Anchors.CFrame * CFrame.new(18.2, 260, -5.5) * CFrame.Angles(0, math.pi, 0)
		if stage then
			local skin = new("Model", mint)
			skin.Name = "Maquina" .. stage
			skin:SetAttribute("Stage", stage)
		end
	end
	-- a cópia da nota que o MintFX faz voar: nasce com a cor que a Nota tem agora
	function w.bill(n: number, i: number): any
		local view = effects:FindFirstChild("MintView" .. n)
		if not view then
			view = new("Folder", effects)
			view.Name = "MintView" .. n
			local shine = new("Part", view)
			shine.Name, shine.CFrame = "Shine", w.plot(n).Built.Mint.Anchor.CFrame * CFrame.new(0, 5, 0)
			rawget(view, "props").Name = "MintView"
		end
		local copy = new("Part", view)
		copy.Name, copy.Color = "Bill", w.plot(n).Built.Mint:GetChildren()[1 + i].Color
		return copy
	end

	---------------------------------------------------------------- as pessoas
	local people: { any } = {}
	function w.person(name: string, id: number, x: number, z: number): any
		local character, humanoid, user = new("Model", space), new("Humanoid"), new("Player")
		character.Name = name
		for _, one in { { "HumanoidRootPart", 2, 2, 1, 3 }, { "UpperTorso", 2, 1.6, 1, 3.4 }, { "Head", 1.2, 1.2, 1.2, 4.6 } } do
			local part = new("Part", character)
			part.Name, part.Size, part.CFrame = one[1], Vector3.new(one[2], one[3], one[4]), CFrame.new(x, one[5], z)
		end
		humanoid.Health, humanoid.HipHeight, humanoid.Parent = 100, 2, character
		user.Name, user.UserId, user.Character = name, id, character
		new("PlayerGui", user).Name = "PlayerGui"
		table.insert(people, user)
		return { Player = user, Character = character, Head = character.Head, Root = character.HumanoidRootPart, Humanoid = humanoid }
	end
	-- um cabelo ou um gorro: a caixa dele, a partir do meio da cabeça
	function w.wear(who: any, name: string, y: number, size: { number }): any
		local thing = new("Accessory", who.Character)
		thing.Name = name
		local handle = new("Part", thing)
		handle.Name, handle.Size, handle.CFrame = "Handle", Vector3.new(size[1], size[2], size[3]), who.Head.CFrame * CFrame.new(0, y, 0)
		return thing
	end
	w.me = w.person("eu", 1, 0, 28)

	---------------------------------------------------------------- o jogo em volta
	local camera = setmetatable({}, { __index = function(_, key)
		return ({ ViewportSize = w.screen, CFrame = w.eye, FieldOfView = w.lens } :: any)[key]
	end })
	local proxy = setmetatable({
		BulkMoveTo = function(_, parts, places)
			for i, part in parts do
				part.CFrame = places[i] or error("BulkMoveTo sem lugar para a peça " .. i)
			end
		end,
		GetServerTimeNow = function() return UTC + w.now end,
		Raycast = function(_, from, way)
			w.rays = (w.rays or 0) + 1
			local y = w.floor(from.X, from.Z)
			return if from.Y > y and from.Y + way.Y < y then { Position = Vector3.new(from.X, y, from.Z), Normal = Vector3.yAxis } else nil
		end,
	}, { __index = function(_, key)
		if key == "CurrentCamera" then
			return camera
		end
		local value = space[key]
		return if type(value) == "function" then function(_, ...) return value(space, ...) end else value
	end })
	local function plain(class: string, props: any, kids: { any }?): any
		local one = new(class)
		for key, value in props do
			if key ~= "Parent" then
				one[key] = value
			end
		end
		for _, kid in kids or {} do
			kid.Parent = one
		end
		one.Parent = props.Parent
		return one
	end
	local frame, touched = signal(), signal()
	w.touched = touched
	local function scaler() return { Scale = 1 } end
	local fakes: { [string]: any } = {
		AssetIds = {},
		Locale = { T = function(key) return key end },
		UIKit = {
			create = plain, label = function(props) return plain("TextLabel", props) end, lessMotion = function() return w.still end, TitleFont = "gordinha", autoScale = scaler, popIn = scaler,
			corner = function() return new("UICorner") end, border = function() return new("UIStroke") end, Colors = { Gold = Color3.fromHex("#FFC634") },
		},
		SceneKit = {
			Calm = function() return w.calm and not w.film end, Busy = function() return w.busy end, Still = function() return w.still end, Low = function() return w.low end,
			Color = function(c) return Color3.fromRGB(c[1], c[2], c[3]) end,
			Body = function(p)
				local character = (p or w.me.Player).Character
				local humanoid = character and character:FindFirstChild("Humanoid")
				if humanoid and humanoid.Health > 0 then
					return character, character:FindFirstChild("HumanoidRootPart"), humanoid
				end
				return nil, nil, nil
			end,
		},
		FX = {
			Folder = function() return effects end,
			Sound = function(name, at, volume, speed) note(w.sounds, { name = name, at = at, volume = volume, speed = speed }) end,
			Puff = function(at, kind) note(w.puffs, { at = at, kind = kind }) end,
			Template = function(name, at, seconds)
				note(w.templates, { name = name, at = at, seconds = seconds })
				return w.owner
			end,
			Block = function(parent, size, color, shape)
				local part = new("Part")
				part.Shape = shape or Enum.PartType.Block
				part.Size, part.Color, part.Anchored, part.CanCollide, part.Parent = size, Color3.fromRGB(color[1], color[2], color[3]), true, false, parent
				return part
			end,
			Made = function(name)
				local list = given.models and given.models[name]
				if not list then
					return nil
				end
				local model = new("Model")
				for _, p in list do
					local part = new("MeshPart", model)
					part.Name, part.CFrame, part.Size = p[1], CFrame.new(p[2][1], p[2][2], p[2][3]), Vector3.new(p[3][1], p[3][2], p[3][3])
				end
				return model
			end,
		},
		TreadmillFX = { FrameOf = frameOf },
		BaseUp = { Stage = function() return w.party, w.partyAt end },
		Cutscenes = { Film = function(at, extra)
			if w.refuse or w.film then
				return false
			end
			local film: any = { extra = extra, frames = 0, path = {} }
			w.film = film
			note(w.films, film)
			function film.advance()
				local ok, cf, lens = pcall(at)
				if not ok then
					table.insert(w.warns, "quadro: " .. tostring(cf))
				end
				if ok and cf then
					w.eye, w.lens = cf, lens or 70
					film.frames += 1
					table.insert(film.path, cf)
				else
					w.film, film.ended = nil, w.now
					if extra.done then
						extra.done()
					end
				end
			end
			film.screen = new("ScreenGui")
			if extra.setup then
				extra.setup(film.screen)
			end
			film.advance()
			return true
		end },
	}
	local loaded: { [string]: any } = {}
	local services: { [string]: any } = {
		Workspace = proxy, UserInputService = { InputBegan = touched }, RunService = { PreRender = frame },
		Players = {
			LocalPlayer = w.me.Player, GetPlayers = function() return table.clone(people) end,
			GetPlayerByUserId = function(_, id)
				for _, user in people do
					if user.UserId == id then
						return user
					end
				end
				return nil
			end,
		},
		ReplicatedStorage = {
			WaitForChild = function(_, name)
				return if name == "Dispute" then dispute else { WaitForChild = function(_, module) return module end }
			end,
			-- os modelos que já chegaram: os mesmos que o FX.Made empresta
			FindFirstChild = function(_, name)
				return if name == "Models3D" then { FindFirstChild = function(_, model) return given.models and given.models[model] end } else nil
			end,
		},
	}
	local function screen(name: string): any
		if fakes[name] then
			return fakes[name]
		elseif loaded[name] then
			return loaded[name]
		elseif not REAL[name] then
			return load(name)
		end
		local env = setmetatable({
			script = { Parent = { WaitForChild = function(_, k) return k end } }, workspace = proxy, require = screen, Instance = { new = new },
			game = { GetService = function(_, service) return services[service] or error(name .. " pediu o serviço " .. service) end },
			RaycastParams = { new = function() return {} end },
			CFrame = CFrame, Vector3 = Vector3, Vector2 = Vector2, Color3 = Color3, Enum = Enum, UDim2 = roblox.UDim2, UDim = roblox.UDim, NumberRange = roblox.NumberRange,
			NumberSequence = roblox.NumberSequence, NumberSequenceKeypoint = roblox.NumberSequenceKeypoint, ColorSequence = roblox.ColorSequence,
			Random = { new = function() return { NextNumber = function(_, a, b) return ((a or 0) + (b or 1)) / 2 end } end },
			os = { clock = function() return w.now end }, task = tasks,
			warn = function(...)
				local words = { ... }
				for i, word in words do
					words[i] = tostring(word)
				end
				table.insert(w.warns, table.concat(words, " "))
			end,
		}, { __index = getfenv() })
		loaded[name] = luau.load(luau.compile(readFile("avenida/src/" .. REAL[name] .. name .. ".luau")), { debugName = name, environment = env :: any })()
		return loaded[name]
	end
	w.Screen, w.new, w.task = screen(module), new, tasks

	---------------------------------------------------------------- o que o teste faz
	function w.start()
		tasks.spawn(w.Screen.Start)
	end
	function w.set(values: { [string]: any })
		local last: { string } = {}
		for key, value in values do
			if string.sub(key, -2) == "At" then
				table.insert(last, key)
			else
				dispute:SetAttribute(key, value)
			end
		end
		for _, key in last do
			dispute:SetAttribute(key, values[key])
		end
	end
	function w.step(dt: number)
		w.now += dt
		local due = {}
		for i = #waiting, 1, -1 do
			if waiting[i].At <= w.now and waiting[i].Since < w.now then
				table.insert(due, 1, table.remove(waiting, i))
			end
		end
		for _, one in due do
			go(one.Line, w.now - one.Since)
		end
		if w.film then
			w.film.advance()
		end
		frame:Fire(dt)
	end
	function w.run(seconds: number, fn: ((number) -> ())?)
		for _ = 1, math.round(seconds * 60) do
			w.step(1 / 60)
			if fn then
				fn(1 / 60)
			end
		end
	end
	function w.find(name: string): { any }
		local out = {}
		for _, one in effects:GetChildren() do
			if one.Name == name then
				table.insert(out, one)
			end
		end
		return out
	end
	function w.heard(name: string): number
		local n = 0
		for _, one in w.sounds do
			n += if one.name == name then 1 else 0
		end
		return n
	end
	w.UTC = UTC
	return w
end
