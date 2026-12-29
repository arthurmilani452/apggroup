--[[
	As telas do jogo fora do Roblox: os módulos de StarterPlayerScripts são os de verdade; os objetos de tela, o relógio e os serviços são de mentira (só o
	bastante para elas rodarem). Serve para conferir uma tela nova num spec do Lune e para desenhar o estudo de composição dela, sem servidor.
	  local w = Telas(readFile, { lang = "pt" })    lang: "pt", "en" ou "es" (quem lê em espanhol vê o jogo em inglês: Locale); com motion = true os TweenService andam com o relógio (sem isso o objeto já chega no fim): para ver o movimento quadro a quadro
	  w.client(nome) / w.shared(nome)   o módulo de verdade (w.fakes[nome] = {...} antes disso: o dublê dele)
	  w.view = Vector2                  o tamanho da tela; w.step(dt) / w.run(segundos): o tempo
	  w.panels                          o ScreenGui dos painéis (PanelKit.Init já foi chamado); w.make(classe, dentro de quem?): um objeto de tela
	  w.press(botão)                    o dedo no botão (a função que ele recebeu do UIKit); w.find(nome, dentro de quem?)
	  w.toasts, w.sounds, w.calls, w.warns    avisos, sons, pedidos ao servidor (w.answer decide a resposta) e erros
	  w.hold() / w.flush()              entre um e outro os sinais esperam, e saem na ordem com tudo já mudado, como no Roblox com os sinais adiados
	  w.dump(objeto)                    a árvore, no formato do estudo de composição (sem a largura dos textos: telas.py mede)
	Não prova o desenho do Roblox: a prova é no servidor (tools/smoke) e no jogo.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local task = require("@lune/task")

local Vector2, UDim2, Enum = roblox.Vector2, roblox.UDim2, roblox.Enum

-- as curvas do TweenService, no jeito In; Out e InOut saem delas
local function bounce(u: number): number
	u = 1 - u
	local v = if u < 1 / 2.75 then 7.5625 * u * u elseif u < 2 / 2.75 then 7.5625 * (u - 1.5 / 2.75) ^ 2 + 0.75 elseif u < 2.5 / 2.75 then 7.5625 * (u - 2.25 / 2.75) ^ 2 + 0.9375 else 7.5625 * (u - 2.625 / 2.75) ^ 2 + 0.984375
	return 1 - v
end
local CURVES: { [string]: (number) -> number } = {
	Linear = function(u) return u end, Quad = function(u) return u ^ 2 end, Cubic = function(u) return u ^ 3 end, Quart = function(u) return u ^ 4 end, Quint = function(u) return u ^ 5 end,
	Sine = function(u) return 1 - math.cos(u * math.pi / 2) end, Back = function(u) return u * u * (2.70158 * u - 1.70158) end, Bounce = bounce,
	Exponential = function(u) return if u <= 0 then 0 else 2 ^ (10 * (u - 1)) end, Circular = function(u) return 1 - math.sqrt(math.max(0, 1 - u * u)) end,
	Elastic = function(u) return if u <= 0 or u >= 1 then u else -(2 ^ (10 * (u - 1))) * math.sin((u - 1.075) * 2 * math.pi / 0.3) end,
}
local function curve(info: { any }, u: number): number
	local f = CURVES[if info[2] then info[2].Name else "Quad"]
	local way = if info[3] then info[3].Name else "Out"
	return if way == "In" then f(u) elseif way == "Out" then 1 - f(1 - u) elseif u < 0.5 then f(2 * u) / 2 else 1 - f(2 - 2 * u) / 2
end
local function mix(a: any, b: any, e: number): any
	if type(a) == "number" then
		return a + (b - a) * e
	elseif type(a) == "boolean" then
		return if e >= 1 then b else a
	end
	local kind = roblox.UDim2
	if typeof(a) == "UDim2" then
		return kind.new(mix(a.X.Scale, b.X.Scale, e), mix(a.X.Offset, b.X.Offset, e), mix(a.Y.Scale, b.Y.Scale, e), mix(a.Y.Offset, b.Y.Offset, e))
	elseif typeof(a) == "UDim" then
		return roblox.UDim.new(mix(a.Scale, b.Scale, e), mix(a.Offset, b.Offset, e))
	end
	return a:Lerp(b, math.clamp(e, 0, 1))
end
-- um movimento que anda com o relógio de w: w.tweens guarda os que estão correndo (w.step os empurra)
local function moving(w: any, tween: any, object: any, info: { any }, goals: { [string]: any }): any
	local long = math.max(1e-3, info[1] or 1)
	function tween:Play()
		local from = {}
		for other, row in table.clone(w.tweens) do -- o último a mexer na mesma coisa cancela o de antes, como no Roblox
			for key in goals do
				if row.Object == object and row.From[key] ~= nil and other ~= self then
					other:Cancel()
					break
				end
			end
		end
		for key in goals do
			from[key] = object[key]
		end
		local at = w.now + (info[6] or 0)
		w.tweens[self] = { Object = object, From = from, Step = function()
			local turns = (w.now - at) / long
			if turns < 0 then
				return
			end
			local each = if info[5] then 2 else 1
			local rounds = info[4] or 0
			local over = rounds >= 0 and turns >= each * (rounds + 1)
			local u = if over then (if info[5] then 0 else 1) else turns % each
			local e = curve(info, if u > 1 then 2 - u else u)
			for key, value in from do
				object[key] = mix(value, goals[key], e)
			end
			if over then
				w.tweens[self] = nil
				self.Completed:Fire(Enum.PlaybackState.Completed)
			end
		end }
	end
	function tween:Cancel()
		if w.tweens[self] then
			w.tweens[self] = nil
			self.Completed:Fire(Enum.PlaybackState.Cancelled)
		end
	end
	return tween
end

local held: { () -> () }? = nil -- os sinais que esperam o w.flush
local function signal()
	local list: { [any]: boolean } = {}
	local self = {}
	function self:Connect(fn)
		list[fn] = true
		return { Connected = true, Disconnect = function() list[fn] = nil end }
	end
	function self:Once(fn)
		local wrap
		wrap = function(...)
			list[wrap] = nil
			fn(...)
		end
		list[wrap] = true
		return { Disconnect = function() list[wrap] = nil end }
	end
	function self:Wait()
		local thread = coroutine.running()
		self:Once(function(...)
			coroutine.resume(thread, ...)
		end)
		return coroutine.yield()
	end
	function self:Fire(...)
		for fn in table.clone(list) do
			if held then
				local args = table.pack(...)
				table.insert(held, function()
					if list[fn] then
						fn(table.unpack(args, 1, args.n))
					end
				end)
			else
				fn(...)
			end
		end
	end
	return self
end

local EVENTS = { Activated = true, Destroying = true, Changed = true, AncestryChanged = true, ChildAdded = true, ChildRemoved = true, DescendantAdded = true, InputBegan = true, InputEnded = true, InputChanged = true,
	MouseEnter = true, MouseLeave = true, SelectionGained = true, SelectionLost = true, FocusLost = true, Focused = true, Event = true, MouseButton1Down = true, MouseButton1Up = true, Triggered = true }

return function(readFile: (string) -> string, spec: any): any
	local w: any = { now = 100, view = Vector2.new(1280, 720), toasts = {}, sounds = {}, calls = {}, warns = {}, fakes = {}, later = {}, tweens = {}, answer = function() return true end }

	---------------------------------------------------------------- os objetos de tela
	local plain: { [string]: any } = {} -- um de cada classe, para os valores de fábrica
	local Node, meta = {}, {}
	w.methods = Node -- o spec que precisa de mais um método nos objetos (o GetBoundingBox de um modelo) põe aqui
	local function make(class: string, parent: any?): any
		if not plain[class] then
			plain[class] = roblox.Instance.new(class)
		end
		local self = setmetatable({ class = class, kids = {}, marks = {}, events = {}, props = { Name = class, ClassName = class } :: { [string]: any } }, meta)
		if parent then
			self.Parent = parent
		end
		return self
	end
	local function raw(self: any, key: string): any
		return rawget(self, key)
	end
	local function absolute(self: any): any -- sem o UIScale: só para quem pergunta o tamanho
		local up = raw(self, "props").Parent
		if not up or raw(self, "class") == "ScreenGui" or not raw(self, "props").Size then
			return w.view
		end
		local room, size = absolute(up), self.Size
		return Vector2.new(room.X * size.X.Scale + size.X.Offset, room.Y * size.Y.Scale + size.Y.Offset)
	end
	meta.__index = function(self: any, key: string): any
		if Node[key] then
			return Node[key]
		end
		local props = raw(self, "props")
		if props[key] ~= nil then
			return props[key]
		elseif EVENTS[key] then
			local events = raw(self, "events")
			events[key] = events[key] or signal()
			return events[key]
		elseif key == "AbsoluteSize" then
			return absolute(self)
		elseif key == "AbsolutePosition" then
			return Vector2.new(0, 0)
		elseif key == "ContentText" then
			return (string.gsub(string.gsub(self.Text, "<br%s*/>", "\n"), "<[^<>]->", ""))
		elseif key == "Font" then
			return Enum.Font.FredokaOne
		elseif key == "Position" and props.CFrame then
			return props.CFrame.Position
		end
		local ok, value = pcall(function()
			return plain[raw(self, "class")][key]
		end)
		if ok and value ~= nil then
			return value
		end
		return Node.FindFirstChild(self, key)
	end
	meta.__newindex = function(self: any, key: string, value: any)
		local props = raw(self, "props")
		if key == "Parent" then
			value = if value ~= nil and value == w.space then w.workspace else value -- o workspace dos módulos é um embrulho da pasta que segura tudo
			local old = props.Parent
			if old then
				local kids = raw(old, "kids")
				table.remove(kids, table.find(kids, self) :: number)
			end
			if value then
				table.insert(raw(value, "kids"), self)
			end
			props.Parent = value
			return
		end
		local before = props[key]
		props[key] = value
		local events = raw(self, "events")
		if before ~= value then
			if events["p" .. key] then
				events["p" .. key]:Fire()
			end
			if events.Changed then
				events.Changed:Fire(if raw(self, "class") == "NumberValue" then value else key) -- (o de um NumberValue passa o valor, como no Roblox)
			end
		end
	end
	function Node:IsA(class: string): boolean
		return plain[raw(self, "class")]:IsA(class)
	end
	function Node:GetChildren(): { any }
		return table.clone(raw(self, "kids"))
	end
	function Node:GetDescendants(): { any }
		local out = {}
		for _, kid in raw(self, "kids") do
			table.insert(out, kid)
			for _, one in kid:GetDescendants() do
				table.insert(out, one)
			end
		end
		return out
	end
	local function search(self: any, deep: boolean?, fits: (any) -> boolean): any
		for _, kid in raw(self, "kids") do
			if fits(kid) then
				return kid
			end
			local below = if deep then search(kid, true, fits) else nil
			if below then
				return below
			end
		end
		return nil
	end
	function Node:FindFirstChild(name: string, deep: boolean?): any
		return search(self, deep, function(kid) return kid.Name == name end)
	end
	function Node:WaitForChild(name: string): any
		return Node.FindFirstChild(self, name)
	end
	function Node:FindFirstChildOfClass(class: string): any
		return search(self, false, function(kid) return raw(kid, "class") == class end)
	end
	function Node:FindFirstChildWhichIsA(class: string, deep: boolean?): any
		return search(self, deep, function(kid) return kid:IsA(class) end)
	end
	function Node:FindFirstAncestorOfClass(class: string): any
		local up = raw(self, "props").Parent
		while up and raw(up, "class") ~= class do
			up = raw(up, "props").Parent
		end
		return up
	end
	function Node:IsDescendantOf(other: any): boolean
		local up = raw(self, "props").Parent
		while up do
			if up == other then
				return true
			end
			up = raw(up, "props").Parent
		end
		return false
	end
	function Node:GetFullName(): string
		local up = raw(self, "props").Parent
		return if up then up:GetFullName() .. "." .. self.Name else self.Name
	end
	function Node:GetAttribute(key: string): any
		return raw(self, "marks")[key]
	end
	function Node:SetAttribute(key: string, value: any)
		local marks, events = raw(self, "marks"), raw(self, "events")
		local before = marks[key]
		marks[key] = value
		if before ~= value and events["a" .. key] then
			events["a" .. key]:Fire()
		end
	end
	function Node:GetAttributeChangedSignal(key: string): any
		local events = raw(self, "events")
		events["a" .. key] = events["a" .. key] or signal()
		return events["a" .. key]
	end
	function Node:GetPropertyChangedSignal(key: string): any
		local events = raw(self, "events")
		events["p" .. key] = events["p" .. key] or signal()
		return events["p" .. key]
	end
	function Node:Destroy()
		for _, kid in table.clone(raw(self, "kids")) do
			kid:Destroy()
		end
		local events = raw(self, "events")
		if events.Destroying then
			events.Destroying:Fire()
		end
		self.Parent = nil
	end
	function Node:ClearAllChildren()
		for _, kid in table.clone(raw(self, "kids")) do
			kid:Destroy()
		end
	end
	function Node:Clone(): any
		local copy = make(raw(self, "class"))
		for key, value in raw(self, "props") do
			if key ~= "Parent" then
				raw(copy, "props")[key] = value
			end
		end
		for key, value in raw(self, "marks") do
			raw(copy, "marks")[key] = value
		end
		for _, kid in raw(self, "kids") do
			kid:Clone().Parent = copy
		end
		return copy
	end
	function Node:Fire(...) -- BindableEvent
		self.Event:Fire(...)
	end
	function Node:Play() end
	function Node:Stop() end
	w.new = make

	---------------------------------------------------------------- os serviços
	local gui, spaceNode, marks = make("Folder"), make("Folder"), make("Folder")
	w.gui, w.workspace = gui, spaceNode
	local player = setmetatable({ UserId = 1, Name = "Bia", DisplayName = "Bia_Relampago", Character = nil, CharacterAdded = signal(), WaitForChild = function() return gui end, FindFirstChild = function() return gui end }, {
		__index = function(_, key)
			return if key == "GetAttribute" or key == "SetAttribute" or key == "GetAttributeChangedSignal" then function(_, ...)
				return (marks :: any)[key](marks, ...)
			end else nil
		end,
	}) :: any
	w.player = player
	local frames = signal()
	local camera = make("Camera")
	local services: { [string]: any } = {
		Players = { LocalPlayer = player, PlayerRemoving = signal(), GetPlayers = function() return { player } end },
		GuiService = { ReducedMotionEnabled = false, GetGuiInset = function() return Vector2.new(0, 58), Vector2.new(0, 0) end, IsTenFootInterface = function() return false end, GetPropertyChangedSignal = signal },
		UserInputService = { TouchEnabled = true, KeyboardEnabled = false, GamepadEnabled = false, PreferredInput = Enum.PreferredInput.Touch, InputBegan = signal(), InputEnded = signal(), InputChanged = signal(), TouchTapInWorld = signal(),
			GetLastInputType = function() return Enum.UserInputType.Touch end, GetPropertyChangedSignal = signal, LastInputTypeChanged = signal() },
		GroupService = { PromptJoinAsync = function() return Enum.GroupMembershipStatus.None end }, -- a janela do grupo: fechada sem entrar (o spec da comunidade troca)
		ContextActionService = { BindActionAtPriority = function() end, BindAction = function() end, UnbindAction = function() end },
		RunService = { RenderStepped = frames, PreRender = frames, Heartbeat = frames, PreSimulation = frames, IsClient = function() return true end },
		ContentProvider = { PreloadAsync = function(_, list, done)
			for _, id in list do
				if done then
					done(id, Enum.AssetFetchStatus.Success)
				end
			end
		end },
		TweenService = { Create = function(_, object, info, goals)
			local tween = { Completed = signal(), Cancel = function() end }
			if spec and spec.motion then
				return moving(w, tween, object, info, goals)
			end
			function tween:Play()
				for key, value in if info[5] then {} else goals do -- o que vai e volta acaba onde começou
					object[key] = value
				end
				table.insert(w.later, { w.now, function() self.Completed:Fire(Enum.PlaybackState.Completed) end })
			end
			return tween
		end, GetValue = function(_, a) return a end },
		TextService = { GetTextSize = function(_, text, size) return Vector2.new(utf8.len(text) * size * 0.6, size) end }, -- quem precisa do número de verdade troca (telas.py)
		LocalizationService = { RobloxLocaleId = if spec and spec.lang == "en" then "en-us" elseif spec and spec.lang == "es" then "es-es" else "pt-br" }, SoundService = make("Folder"), Lighting = make("Folder"), Workspace = nil :: any, ProximityPromptService = { PromptTriggered = signal(), PromptShown = signal(), PromptHidden = signal() },
	}
	w.triggered = services.ProximityPromptService.PromptTriggered
	function w.hold()
		held = {}
	end
	function w.flush()
		while held and #held > 0 do
			table.remove(held, 1)()
		end
		held = nil
	end
	local space = setmetatable({ CurrentCamera = camera, GetServerTimeNow = function() return w.now end }, { __index = function(_, key)
		local value = (spaceNode :: any)[key]
		return if type(value) == "function" then function(_, ...) return value(spaceNode, ...) end else value
	end, __newindex = function(_, key, value)
		(spaceNode :: any)[key] = value
	end })
	services.Workspace, w.space = space, space
	local under = Node.IsDescendantOf
	function Node:IsDescendantOf(other: any): boolean -- o workspace dos módulos é um embrulho da pasta que segura tudo
		return under(self, if other == space then spaceNode else other)
	end
	-- uma pasta: folder.X, folder:WaitForChild("X") e folder:FindFirstChild("X") dão a mesma coisa
	local function folder(get: (string) -> any): any
		local function ask(_, key: string)
			return get(key)
		end
		return setmetatable({ WaitForChild = ask, FindFirstChild = ask }, { __index = ask })
	end
	local remotes: { [string]: any } = {}
	local storage = { Shared = folder(function(key) return "Shared/" .. key end), Remotes = folder(function(key)
		remotes[key] = remotes[key] or { Name = key, InvokeServer = function(_, ...)
			table.insert(w.calls, { key, ... })
			return w.answer(key, ...)
		end, FireServer = function(_, ...) table.insert(w.calls, { key, ... }) end, OnClientEvent = signal() }
		return remotes[key]
	end) }
	services.ReplicatedStorage = folder(function(key) return storage[key] end)

	---------------------------------------------------------------- o tempo e o carregamento
	local function resume(thread: thread, ...)
		local ok, err = coroutine.resume(thread, ...)
		if not ok then
			table.insert(w.warns, tostring(err))
		end
	end
	local clock = {
		spawn = function(fn, ...)
			local thread = if type(fn) == "thread" then fn else coroutine.create(fn)
			resume(thread, ...)
			return thread
		end,
		defer = function(fn, ...) table.insert(w.later, { w.now, fn, ... }) end,
		delay = function(seconds, fn, ...) table.insert(w.later, { w.now + (seconds or 0), fn, ... }) end,
		wait = function(seconds)
			table.insert(w.later, { w.now + (seconds or 0), coroutine.running() })
			return coroutine.yield()
		end,
		cancel = function() end,
	}
	function w.step(dt: number)
		w.now += dt
		for _, run in table.clone(w.tweens) do
			run.Step()
		end
		local due = {}
		for i = #w.later, 1, -1 do
			if w.now >= w.later[i][1] then
				table.insert(due, 1, table.remove(w.later, i))
			end
		end
		for _, row in due do
			resume(if type(row[2]) == "thread" then row[2] else coroutine.create(row[2]), table.unpack(row, 3))
		end
		frames:Fire(dt)
	end
	function w.run(seconds: number)
		local till = w.now + seconds
		while w.now < till do
			w.step(1 / 30)
		end
	end
	local loaded: { [string]: any } = {}
	local envs: { [string]: any } = {}
	local function load(path: string): any
		local name = string.match(path, "[^/]+$") :: string
		if w.fakes[name] then
			return w.fakes[name]
		end
		if loaded[path] == nil then
			local shared = string.sub(path, 1, 7) == "Shared/"
			local source = readFile("avenida/src/" .. (if shared then "ReplicatedStorage/" else "StarterPlayer/StarterPlayerScripts/") .. path .. ".luau")
			loaded[path] = luau.load(luau.compile(source), { debugName = name, environment = envs[if shared then "Shared/" else ""] })()
		end
		return loaded[path]
	end
	-- o relógio de quem está em Brasília (três horas atrás do servidor)
	local function moment(at: number): any
		local function split(when: number)
			local d = os.date("!*t", when)
			return { Year = d.year, Month = d.month, Day = d.day, Hour = d.hour, Minute = d.min, Second = d.sec }
		end
		return { UnixTimestamp = at, ToLocalTime = function() return split(at - 10800) end, ToUniversalTime = function() return split(at) end }
	end
	local world = {
		game = { GetService = function(_, name) return services[name] or error("o serviço " .. name .. " não tem dublê") end }, workspace = space,
		Instance = { new = make }, Vector2 = Vector2, Vector3 = roblox.Vector3, UDim2 = UDim2, UDim = roblox.UDim, Enum = Enum, Color3 = roblox.Color3, Rect = roblox.Rect, CFrame = roblox.CFrame,
		ColorSequence = roblox.ColorSequence, ColorSequenceKeypoint = roblox.ColorSequenceKeypoint, NumberSequence = roblox.NumberSequence, NumberSequenceKeypoint = roblox.NumberSequenceKeypoint, NumberRange = roblox.NumberRange,
		Random = { new = function() return { NextNumber = function(_, a, b) return ((a or 0) + (b or 1)) / 2 end, NextInteger = function(_, a, b) return (a + b) // 2 end } end }, -- o meio, sempre
		RaycastParams = { new = function() return { FilterDescendantsInstances = {}, AddToFilter = function(self, one) table.insert(self.FilterDescendantsInstances, one) end } end }, -- (quem precisa do raio põe o w.space.Raycast)
		DateTime = { fromUnixTimestamp = moment, fromUniversalTime = function(year, month, day) return moment(os.time({ year = year, month = month, day = day, hour = 0 })) end },
		TweenInfo = { new = function(...) return { ... } end }, task = clock, os = { clock = function() return w.now end, time = os.time, date = os.date }, tick = function() return w.now end,
		require = load, warn = function(...)
			local said = {}
			for _, one in { ... } do
				table.insert(said, tostring(one))
			end
			table.insert(w.warns, table.concat(said, " "))
		end,
	}
	for _, where in { "Shared/", "" } do
		local env = table.clone(world) :: any
		env.script = { Parent = folder(function(name) return where .. name end) }
		envs[where] = setmetatable(env, { __index = getfenv() })
	end
	w.services = services
	w.make = make
	function w.shared(name: string): any
		return load("Shared/" .. name)
	end
	function w.client(name: string): any
		return load(name)
	end

	---------------------------------------------------------------- a tela pronta
	w.fakes.UISound = { Play = function(name) table.insert(w.sounds, name) end }
	local Locale = w.shared("Locale")
	local AssetIds = w.shared("AssetIds")
	for _, name in spec and spec.pictures or {} do -- desenhos que ainda não têm número do Roblox
		AssetIds[name] = if (AssetIds[name] or "") == "" then "estudo://" .. name else AssetIds[name]
	end
	local images: { [string]: string } = {}
	for name, id in AssetIds do
		if id ~= "" then
			images[id] = name
		end
	end
	local UIKit = w.client("UIKit")
	UIKit.viewport = function() return w.view end
	local press: { [any]: () -> () } = setmetatable({}, { __mode = "k" }) :: any
	for _, name in { "button", "bare" } do
		local real = UIKit[name]
		UIKit[name] = function(props, text, fn)
			local b, t = real(props, text, fn)
			press[b] = fn
			return b, t
		end
	end
	w.client("Skin").Enable()
	local PanelKit = w.client("PanelKit")
	PanelKit.Init(gui, function(text, kind) table.insert(w.toasts, { text = text, kind = kind }) end)
	w.panels = gui:FindFirstChild("AvenidaPanels")
	function w.press(button: any)
		assert(press[button], "este botão não tem função")
		clock.spawn(press[button])
	end
	function w.find(name: string, inside: any?): any
		return (inside or w.panels):FindFirstChild(name, true)
	end

	---------------------------------------------------------------- a árvore, como a do tools/smoke/screens_check.py
	local USUAL: { [string]: any } = { bgT = 1, rot = 0, z = 1, order = 0, visible = true, clip = false, square = false, button = false, imageT = 0, wrap = false, fit = "Stretch" }
	local function round(v: any): any
		if type(v) == "number" then
			return math.floor(v * 1000 + 0.5) / 1000
		elseif type(v) == "table" then
			local small = {}
			for k, x in v do
				if USUAL[k] ~= x and not (k == "bg" and v.bgT == 1) and not (k == "children" and #x == 0) and not (k == "anchor" and x[1] == 0 and x[2] == 0) then
					small[k] = round(x)
				end
			end
			return small
		end
		return v
	end
	local function hex(c: any): string
		return c:ToHex()
	end
	local function u2(v: any): { number }
		return { v.X.Scale, v.X.Offset, v.Y.Scale, v.Y.Offset }
	end
	local function dump(o: any): any
		local n: any = { class = o.ClassName, name = o.Name, children = {} }
		if o:IsA("GuiObject") then
			n.pos, n.size, n.anchor, n.square = u2(o.Position), u2(o.Size), { o.AnchorPoint.X, o.AnchorPoint.Y }, o.SizeConstraint == Enum.SizeConstraint.RelativeYY
			n.bg, n.bgT, n.rot, n.z, n.visible, n.order, n.clip = hex(o.BackgroundColor3), o.BackgroundTransparency, o.Rotation, o.ZIndex, o.Visible, o.LayoutOrder, o.ClipsDescendants
			n.button = press[o] ~= nil
			if o:IsA("TextLabel") or o:IsA("TextButton") or o:IsA("TextBox") then
				n.text, n.color, n.font, n.scaled, n.textSize = o.ContentText, hex(o.TextColor3), o.Font.Name, o.TextScaled, o.TextSize
				n.ax, n.ay, n.wrap = o.TextXAlignment.Name, o.TextYAlignment.Name, o.TextWrapped or o.TextScaled
			elseif o:IsA("ImageLabel") then
				n.image, n.imageT, n.imageC, n.fit = images[o.Image], o.ImageTransparency, hex(o.ImageColor3), o.ScaleType.Name
				if o.ScaleType == Enum.ScaleType.Slice then
					local c = o.SliceCenter
					n.slice = { c.Min.X, c.Min.Y, c.Max.X, c.Max.Y, o.SliceScale }
				elseif o.ImageRectSize.X > 0 then
					n.rect = { o.ImageRectOffset.X, o.ImageRectOffset.Y, o.ImageRectSize.X, o.ImageRectSize.Y }
				elseif o.ScaleType == Enum.ScaleType.Tile then
					n.tile = u2(o.TileSize)
				end
			elseif o:IsA("ScrollingFrame") then
				n.scroll = { o.CanvasPosition.X, o.CanvasPosition.Y }
			end
		elseif o:IsA("UICorner") then
			n.r = { o.CornerRadius.Scale, o.CornerRadius.Offset }
		elseif o:IsA("UIStroke") then
			n.color, n.w, n.mode, n.on = hex(o.Color), o.Thickness, o.ApplyStrokeMode.Name, o.Enabled and o.Transparency < 1
		elseif o:IsA("UIScale") then
			n.scale = o.Scale
		elseif o:IsA("UIPadding") then
			n.padding = { o.PaddingLeft.Offset, o.PaddingTop.Offset, o.PaddingRight.Offset, o.PaddingBottom.Offset }
			n.level = if o.PaddingTop.Scale ~= 0 then o.PaddingTop.Scale else nil
		elseif o:IsA("UITextSizeConstraint") then
			n.max, n.min = o.MaxTextSize, o.MinTextSize
		elseif o:IsA("UIGradient") then
			n.rot, n.colors, n.alphas, n.offset = o.Rotation, {}, {}, { o.Offset.X, o.Offset.Y }
			for _, k in o.Color.Keypoints do
				table.insert(n.colors, { k.Time, hex(k.Value) })
			end
			for _, k in o.Transparency.Keypoints do
				table.insert(n.alphas, { k.Time, k.Value })
			end
		elseif o:IsA("UIAspectRatioConstraint") then
			n.ratio = o.AspectRatio
		elseif o:IsA("UIListLayout") then
			n.pad, n.dir, n.halign, n.valign = o.Padding.Offset, o.FillDirection.Name, o.HorizontalAlignment.Name, o.VerticalAlignment.Name
		end
		for _, c in o:GetChildren() do
			if c:IsA("GuiObject") or (c:IsA("UIComponent") and not (c:IsA("UIStroke") and (not c.Enabled or c.Transparency >= 1))) then
				table.insert(n.children, dump(c))
			end
		end
		return n
	end
	function w.dump(tree: any): any
		return { w = w.view.X, h = w.view.Y, lang = Locale.Language(), tree = round(dump(tree)) }
	end
	w.task = task
	return w
end
