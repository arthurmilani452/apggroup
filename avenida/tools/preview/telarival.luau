--[[
	A praça com os ladrões rivais, fora do Roblox: o servidor (Game/Rivals com o Shared/RivalRules) e a tela (StarterPlayerScripts/Rivals com o Shared/RivalClips) são os
	do jogo; o relógio, a rua, as pessoas, os corpos, os sons e as partículas são de mentira e ficam anotados. Quem usa: tests/rival_tela_spec.
	  local w = isto(readFile, load, loadServer, telacao, { roll? })
	  w.step(dt)                 um quadro: o servidor pensa a cada Tick e a tela desenha
	  w.run(segundos, cada?)     quadros de 1/60 s; cada(w) devolvendo true para antes
	  w.till(k, jeito, no máximo?)   até o ladrão k ficar deste jeito
	  w.box(k), w.body(k)        a caixa que o servidor pôs e o corpo que a tela desenhou
	  w.people[1]                a pessoa desta tela: { X, Z, ... }; w.house = a casa dela, ou nil
	  w.home(k)                  até o ladrão k ter chegado em casa (saiu do bueiro, a casa levantou, descansou); w.home() = todos os que vêm
	  w.crowd(n)                 mais gente no servidor, longe de tudo: com n pessoas vêm Config.Rivals.Count[n] ladrões
	  w.sounds, w.puffs, w.plays, w.moods, w.notes, w.doors, w.clips, w.told    { t = segundo, ... }, na ordem
	  w.houses                   o que a tela pediu ao BaseUp: { plot, coming, with, off = largou }
	  w.lid, w.hole()            a tampa do mapa (as peças dela) e a que se mexe no lugar dela, com o buraco: { Lid, Pit } ou nil
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

local CFrame, Vector3 = roblox.CFrame, roblox.Vector3

return function(readFile: (string) -> string, load: (string) -> any, loadServer: (string) -> any, kit: any, spec: any): any
	local Config, Rules = load("Config"), load("RivalRules")
	local C, S, LOOK = Config.Rivals, Config.Rivals.Show, Config.RivalLook
	local Instance, signal, Node = kit.Instance, kit.signal, kit.Node
	local w: any = {
		now = 1000, sounds = {}, puffs = {}, plays = {}, moods = {}, notes = {}, doors = {}, clips = {}, told = {}, warns = {}, later = {}, roll = spec.roll or 0.5,
		still = false, low = false, busy = false, vault = 0, sirens = {}, spilled = {}, loops = {}, tracks = {}, faces = {}, houses = {},
	}
	local function note(list: { any }, row: any)
		row.t = w.now
		table.insert(list, row)
	end

	-- o que as peças de mentira ainda não sabiam: copiar, mover um modelo inteiro e o tamanho dele
	function Node:Clone(): any
		local copy = Instance.new(rawget(self, "class"))
		for key, value in rawget(self, "props") do
			if key ~= "Parent" and key ~= "AncestryChanged" then
				rawget(copy, "props")[key] = value
			end
		end
		for key, value in rawget(self, "marks") do
			rawget(copy, "marks")[key] = value
		end
		for _, kid in rawget(self, "kids") do
			kid:Clone().Parent = copy
		end
		return copy
	end
	function Node:GetPivot(): any
		local world = rawget(self, "props").WorldPivot
		if world then
			return world
		end
		for _, part in self:GetDescendants() do
			if part.Name == "Pivot" then
				return part.CFrame
			end
		end
		return self:GetDescendants()[1].CFrame
	end
	function Node:ScaleTo(k: number)
		self:SetAttribute("Scale", k)
	end
	function Node:PivotTo(at: any)
		local from = self:GetPivot():Inverse()
		for _, part in self:GetDescendants() do
			if part:IsA("BasePart") then
				part.CFrame = at * from * part.CFrame
			end
		end
		if rawget(self, "props").WorldPivot then
			self.WorldPivot = at
		end
	end
	local function part(parent: any, name: string, x: number, y: number, z: number, size: number?): any
		local p = Instance.new("Part")
		p.Name, p.CFrame, p.Size = name, CFrame.new(x, y, z), Vector3.new(size or 1, size or 1, size or 1)
		p.Parent = parent
		return p
	end

	---------------------------------------------------------------- o mundo: os sete terrenos do mapa, e trilhas retas
	local space = Instance.new("Folder")
	local effects = Instance.new("Folder")
	effects.Name, effects.Parent = "AvenidaFX", space
	local folder = Instance.new("Folder")
	folder.Name, folder.Parent = "Rivals", space
	local plots = Instance.new("Folder")
	plots.Name, plots.Parent = "Plots", space
	local map = Instance.new("Folder")
	map.Name, map.Parent = "Map", space
	local book, text = { Lines = {}, Plots = {} }, {}
	for i, degrees in Config.Map.PlotAngles do
		local a = math.rad(degrees)
		local at = Vector3.new(160 * math.cos(a), 0.2, 160 * math.sin(a))
		local plot = Instance.new("Model")
		plot.Name, plot.Parent = "Plot" .. i, plots
		local anchors = part(plot, "Anchors", 0, 0, 0)
		anchors.CFrame = CFrame.lookAt(at, at * 2) -- a frente do terreno (+Z) para o meio da praça
		book.Plots[i] = Rules.Plot(anchors.CFrame)
		local bx, bz = -math.cos(a), -math.sin(a)
		book.Lines["Casa" .. i] = { { at.X + bx * 45, 0.2, at.Z + bz * 45 }, { 54, 0.2, 0 } }
	end
	for i = 1, 7 do
		for j = 1, 7 do
			book.Lines["Casa" .. i .. "_" .. j] = if j ~= i then { book.Lines["Casa" .. i][1], book.Lines["Casa" .. j][1] } else nil
		end
	end
	for _, id in load("ShopBook").Ids() do
		local x = Config.Map.AvenueStartX + load("ShopBook").Find(id).Start
		book.Lines["Loja_" .. id] = { { 54, 0.2, 0 }, { x, 0.2, 13 }, { x, 1.2, 50 } }
	end
	book.Lines.Bueiro = { { 54, 0.2, 0 }, { 137, 0.12, -9 }, { 142, 0.12, -9 } }
	for name, line in book.Lines do
		local points = {}
		for _, p in line do
			table.insert(points, string.format("%.3f,%.3f,%.3f", p[1], p[2], p[3]))
		end
		table.insert(text, name .. "=" .. table.concat(points, " "))
	end
	local value = Instance.new("StringValue")
	value.Name, value.Value, value.Parent = "Trilhas", table.concat(text, "\n"), map
	w.book = Rules.Read(value.Value)

	-- a tampa do bueiro no mapa: a peça escondida que marca o lugar, o ferro e o porquinho
	local decor = Instance.new("Folder")
	decor.Name, decor.Parent = "AvenueDecor", map
	local manhole = Instance.new("Model")
	manhole.Name, manhole.Parent = "RoadManhole", decor
	part(manhole, "Manhole", 144.3, 0.14, -9).Transparency = 1
	w.lid = { part(manhole, "Tampa", 144.3, 0.16, -9), part(manhole, "Relevo", 144.5, 0.2, -9) }
	for _, piece in w.lid do
		piece.LocalTransparencyModifier, piece.Transparency = 0, 0
	end

	-- os corpos que o servidor teria montado, um por pessoa da ficha
	local source = Instance.new("Folder")
	source.Name = "RivalBodies"
	for k, person in LOOK.People do
		local tall = person.Scale[1]
		local body = Instance.new("Model")
		body.Name = "Rival" .. k
		local root = part(body, "HumanoidRootPart", 0, LOOK.Rig.Root * tall, 0)
		root.Size = Vector3.new(2, 2 * tall, 1)
		part(body, "Head", 0, 4.2 * tall, 0)
		part(body, "RightHand", 1, 1.8 * tall, 0, 0.4)
		part(body, "LowerTorso", 0, 2 * tall, 0)
		local wear = Instance.new("Folder")
		wear.Name, wear.Parent = "Wear", body
		for _, name in person.Wink or { "HeadPisca", "HeadPiscaRisco" } do
			part(wear, name, 0, 4.2 * tall, -0.6, 0.1)
		end
		body:SetAttribute("Outfit", k)
		body:SetAttribute("Person", person.Id)
		body:SetAttribute("HipHeight", LOOK.Rig.Root * tall - tall)
		body.Parent = source
	end

	---------------------------------------------------------------- o servidor
	local vacant = { [7] = true, [6] = true, [5] = true, [4] = true, [3] = true, [2] = true }
	w.people = { { Id = 11, X = 200, Z = 30, Speed = 24, Zone = 1, Done = true, Ready = true } }
	local character = Instance.new("Model")
	part(character, "HumanoidRootPart", 200, 3, 30)
	character.Parent = space
	local me = Instance.new("Player")
	me.UserId, me.Character = 11, character
	w.me, w.character = me, character
	local boxes: { [any]: any } = {}
	local Server = loadServer("Rivals")
	Server.Warn = function(...)
		table.insert(w.warns, table.concat({ ... }, " "))
	end
	local system
	system = Server.Make({
		Now = function() return w.now end,
		Random = function() return w.roll end,
		Book = function() return book end,
		People = function() return w.people end,
		Lodge = function(who)
			for i = 7, 1, -1 do
				if vacant[i] then
					vacant[i] = nil
					return i
				end
			end
			return nil
		end,
		Raise = function(i, who) -- como no Plots: a casa e depois o nome dele
			local plot = plots:FindFirstChild("Plot" .. i)
			local built = Instance.new("Model")
			built.Name, built.Parent = "Built", plot
			plot:SetAttribute("Rival", who.Id)
			return true
		end,
		Vacate = function(i)
			vacant[i] = true
			local plot = plots:FindFirstChild("Plot" .. i)
			plot:SetAttribute("Rival", nil)
			local built = plot:FindFirstChild("Built")
			if built then
				built.Parent = nil
			end
		end,
		Draw = function(a, x, y, z) -- como no Rivals.draw do servidor
			local box = boxes[a.Who.Id]
			if not box then
				box = Instance.new("Model")
				box.Name = "Rival_" .. a.Who.Id
				part(box, "HumanoidRootPart", x, y, z)
				box:SetAttribute("Rival", a.Who.Id)
				box:SetAttribute("Number", a.Index)
				boxes[a.Who.Id] = box
			end
			for key, v in {
				Home = a.Home, Pile = a.Pile, Health = math.max(a.Health, 0), Knocked = system.Down(a.Index),
				Leg = Rules.Say({ Key = a.Key, S = a.S, T = a.T, V = a.V, Kind = a.Kind, Bag = if not a.Bag then "" elseif a.Bag.VictimId then "casa" else "loja" }),
			} do
				if box:GetAttribute(key) ~= v then
					box:SetAttribute(key, v)
				end
			end
			box.HumanoidRootPart.CFrame = CFrame.new(x, y, z)
			if not box.Parent then
				box.Parent = folder
			end
		end,
		Remove = function(a)
			boxes[a.Who.Id].Parent = nil
			boxes[a.Who.Id] = nil
		end,
		Busy = function() return false end,
		Door = function() end,
		Alarm = function() end,
		Spill = function(m) table.insert(w.spilled, m) end,
		House = function() return w.house end,
		Siren = function(p, _, on) w.sirens[p] = on end,
		Take = function(_, amount) w.vault -= amount return amount end,
		Back = function(_, amount) w.vault += amount end,
		Tell = function(_, what, who) note(w.told, { what = what, who = who.Id }) end,
	})
	w.system = system

	---------------------------------------------------------------- a tela
	local frames = signal()
	local proxy = setmetatable({
		GetServerTimeNow = function() return w.now end,
		FindFirstChild = function(_, name) return space:FindFirstChild(name) end,
	}, { __index = function(_, key)
		return if key == "CurrentCamera" then { CFrame = CFrame.new(w.eye or Vector3.new(w.people[1].X, 12, w.people[1].Z)) } else nil
	end })
	local function thing(name: string): any
		local model = Instance.new("Model")
		model.Name = name
		part(model, "Pivot", 0, 0, 0, 0.05)
		if name == "MonteSacos" then
			for i = 1, 3 do
				part(model, "Monte" .. i, i, 0.5, 0)
			end
		else
			part(model, "Pano", 0, 0.6, 0)
		end
		return model
	end
	local fakes: { [string]: any } = {
		FX = {
			Sound = function(name, at, volume, speed) note(w.sounds, { name = name, at = at, volume = volume, speed = speed }) end,
			Puff = function(at) note(w.puffs, { at = at }) end,
			Loop = function(name, parent)
				local loop = Instance.new("Sound")
				loop.Name, loop.Parent = name, parent
				table.insert(w.loops, loop)
				return loop
			end,
			Folder = function() return effects end,
			Play = function(name, at, extra) note(w.plays, { name = name, at = at, extra = extra }) end,
			Made = function(name) return thing(name) end,
			Block = function(parent) return part(parent, "Bloco", 0, 0, 0) end,
		},
		UIKit = {
			create = function(class, props)
				local one = Instance.new(class)
				for key, v in props do
					one[key] = v
				end
				return one
			end,
			currentScale = function() return 1 end,
		},
		ClipCook = { Next = function() return nil end, Add = function(ask) ask() end }, -- os clipes já prontos
		BodyAnim = { Arrived = function() return true end, Play = function(model, clip, extra)
			local row = { who = model:GetAttribute("Person"), clip = clip, extra = extra, on = true }
			note(w.clips, row)
			return function() row.on = false end
		end },
		Pedestrians = {
			Eyes = function() end, Face = function(model, on) note(w.faces, { who = model:GetAttribute("Person"), on = on }) end, Tracks = function(model) return { model = model } end,
			Stride = function(anim, speed) if anim then w.tracks[anim.model] = speed end end,
		},
		DoorFX = { Pass = function(plot, way, seconds) note(w.doors, { plot = plot.Name, way = way, seconds = seconds }) end },
		Mood = { Pop = function(kind, where, high, chase, sure)
			note(w.moods, { kind = kind, at = if type(where) == "function" then where() else where, sure = sure })
			return true
		end },
		SceneKit = {
			Still = function() return w.still end, Busy = function() return w.busy end, Low = function() return w.low end, Calm = function() return true end,
			Notes = function(at, floor, count) note(w.notes, { at = at, count = count }) end,
		},
		AssetIds = setmetatable({ rival_saco = "rbxassetid://1" }, { __index = load("AssetIds") }),
	}
	local env = setmetatable({
		script = { Parent = { WaitForChild = function(_, k) return k end } },
		game = { GetService = function(_, service)
			return ({
				Workspace = proxy, RunService = { PreRender = frames }, Players = { LocalPlayer = me },
				ReplicatedStorage = { WaitForChild = function(_, k)
					return if k == "RivalBodies" then source else { WaitForChild = function(_, name) return name end }
				end },
			} :: any)[service] or error("a tela pediu o serviço " .. service)
		end },
		Instance = Instance, CFrame = CFrame, Vector3 = Vector3, Vector2 = roblox.Vector2, Color3 = roblox.Color3, Enum = roblox.Enum, UDim2 = roblox.UDim2,
		os = { clock = function() return w.now end },
		task = { spawn = function(f, ...) f(...) end, delay = function(seconds, fn) table.insert(w.later, { w.now + seconds, fn }) end },
		warn = function(...) table.insert(w.warns, table.concat({ ... }, " ")) end,
	}, { __index = getfenv() }) :: any
	env.require = function(name: any): any
		return fakes[name] or load(name)
	end
	source.ChildAdded = signal()
	local path = "avenida/src/StarterPlayer/StarterPlayerScripts/Rivals.luau"
	local Screen = luau.load(luau.compile(readFile(path)), { debugName = "Rivals", environment = env })()
	Screen.House = function(plot, coming, with)
		local row = { plot = plot.Name, coming = coming, with = with, off = false }
		note(w.houses, row)
		return function() row.off = true end
	end
	Screen.Start()
	w.Screen = Screen

	---------------------------------------------------------------- o que o teste faz
	function w.box(k: number): any
		return boxes[C.People[k].Id]
	end
	function w.view(k: number): any
		return Screen.Views[w.box(k)]
	end
	function w.body(k: number): any
		local view = w.view(k)
		return view and view.Body
	end
	function w.tool(k: number): any? -- onde o pé de cabra dele está: na mão (o corpo), ou guardado (nil)
		local tool = w.view(k).Tool
		return tool and tool.Parent
	end
	-- onde o nó do saco está agora: a solda leva o saco para onde a peça dele vai
	function w.sack(k: number): any
		for _, one in w.view(k).Sack:GetDescendants() do
			if one.Name == "Grip" and one.Part1.Name == "Pivot" then
				return one.Part0.CFrame * one.C0
			end
		end
		return nil
	end
	function w.plot(i: number): any
		return plots:FindFirstChild("Plot" .. i)
	end
	function w.hole(): any?
		local lid = effects:FindFirstChild("RivalLid")
		return if lid then { Lid = lid, Pit = effects:FindFirstChild("RivalPit") } else nil
	end
	-- onde o pé do corpo desenhado está; nil = escondido
	function w.at(k: number): any?
		local view = w.view(k)
		local root = view and view.Body.HumanoidRootPart
		return if root and root.Position.Y < 2000 then (root.CFrame * CFrame.new(0, -view.Lift, 0)).Position else nil
	end
	function w.clip(k: number): string? -- o clipe de baixo que está tocando
		local view = w.view(k)
		return view and view.Base
	end
	function w.heard(name: string): number
		local n = 0
		for _, s in w.sounds do
			n += if s.name == name then 1 else 0
		end
		return n
	end
	local think = w.now
	function w.step(dt: number)
		w.now += dt
		for i = #w.later, 1, -1 do
			if w.now >= w.later[i][1] then
				table.remove(w.later, i)[2]()
			end
		end
		character.HumanoidRootPart.CFrame = CFrame.new(w.people[1].X, 3, w.people[1].Z)
		while w.now - think >= C.Tick do
			think += C.Tick
			system.Step()
		end
		frames:Fire(dt)
	end
	function w.run(seconds: number, each: ((any) -> any)?): boolean
		local till = w.now + seconds
		while w.now < till - 1e-6 do
			w.step(1 / 60)
			if each and each(w) then
				return true
			end
		end
		return false
	end
	function w.till(k: number, kind: string, most: number?, each: ((any) -> ())?): boolean
		return w.run(most or 200, function()
			if each then
				each(w)
			end
			local a = system.Actor(k)
			return a ~= nil and a.Kind == kind
		end)
	end
	function w.crowd(n: number)
		for i = 2, n do
			w.people[i] = { Id = 10 + i, X = -900, Z = 0, Speed = 24, Zone = 1, Done = true, Ready = true }
		end
	end
	function w.home(k: number?, each: ((any) -> ())?): boolean
		local been = {}
		return w.run(120, function()
			if each then
				each(w)
			end
			local all = true
			for i = k or 1, k or C.Count[#w.people] do
				local a = system.Actor(i)
				been[i] = been[i] or (a ~= nil and a.Kind == "rest" and a.Built)
				all = all and been[i]
			end
			return all
		end)
	end
	w.S, w.C = S, C
	return w
end
