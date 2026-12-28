--[[
	A cena de abertura de verdade, fora do Roblox: da tela, o Opening, o BodyAnim e o ClipCook; do servidor, o PedestrianBodies e o CraftedBody (os corpos prontos).
	De mentira são as peças (as do telacao), o relógio, o avatar, os sons e os modelos: a Pivot e um cubo em cada centro do models.json.
	Quem usa: tests/abertura_spec (os policiais da cena e a reserva).
	  local w = require(isto)(readFile, load, {
	      avatar = true,                 o avatar de quem joga chega (um R15 do Roblox)
	      ids = { nome = número },       os IDs dos policiais no lugar dos do Config.Models (0 = não foi enviado: o servidor não tem o modelo)
	      models = { nome },             os outros modelos que o servidor tem (sem isto: o corpo de todo mundo e o povo da rua inteiro)
	      late = segundos,               o servidor só monta os corpos tanto tempo depois
	      police = (w) -> (),            põe gente na pasta Police antes da cena
	      low, still, raw = true         gráficos leves; menos movimento; as contas dos clipes nunca ficam prontas
	  })
	  w.scene                            o que o Opening.Prepare devolveu; w.took = quantos segundos ele levou
	  w.officer(pessoa | nil, bagunça?)  um policial na rua: o do Blender (como estiver: bagunça(modelo)) ou o R15 de sempre
	  w.play(quadro, fn(t), passo?)      toca o quadro inteiro
	  w.where(modelo) -> { [peça] = CFrame }   onde cada peça está no mundo, pelas juntas
	  w.warns
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
local SCREEN, GAME = "avenida/src/StarterPlayer/StarterPlayerScripts/", "avenida/src/ServerScriptService/Game/"
local REAL = { Opening = SCREEN, BodyAnim = SCREEN, ClipCook = SCREEN, CopLights = SCREEN, PedestrianBodies = GAME, CraftedBody = GAME, PoliceBody = GAME }
local HEAD = Vector3.new(1.57, 1.6, 1.45) -- a Cabeca do corpo de todo mundo

return function(readFile: (string) -> string, load: (string) -> any, spec: any): any
	local kit = luau.load(readFile("avenida/tools/preview/telacao.luau"), { debugName = "telacao" })()
	local Instance, signal, Node = kit.Instance, kit.signal, kit.Node
	local Config, BodyClips, PedRig = load("Config"), load("BodyClips"), load("PedRig")
	local w: any = { now = 100, warns = {}, tracks = {} }

	---------------------------------------------------------------- o que falta nas peças do telacao
	function Node:GetDescendants(): { any }
		local out = {}
		local function walk(one: any)
			for _, kid in rawget(one, "kids") do
				table.insert(out, kid)
				walk(kid)
			end
		end
		walk(self)
		return out
	end
	local near = Node.FindFirstChild
	function Node:FindFirstChild(name: string, deep: boolean?): any
		local found = near(self, name)
		for _, d in if deep and not found then self:GetDescendants() else {} do
			if d.Name == name then
				return d
			end
		end
		return found
	end
	function Node:WaitForChild(name: string): any
		local found = near(self, name)
		if not found then
			found = Instance.new("ModuleScript", self)
			found.Name = name
		end
		return found
	end
	function Node:FindFirstChildWhichIsA(class: string, deep: boolean?): any
		for _, d in if deep then self:GetDescendants() else self:GetChildren() do
			if d:IsA(class) then
				return d
			end
		end
		return nil
	end
	function Node:GetAttributes(): { [string]: any }
		return table.clone(rawget(self, "marks"))
	end
	local LINKS = { "Part0", "Part1", "PrimaryPart" }
	function Node:Clone(): any
		local pair: { [any]: any } = {}
		local function copy(one: any): any
			local new = Instance.new(rawget(one, "class"))
			pair[one] = new
			for key, value in rawget(one, "props") do
				if key ~= "Parent" and key ~= "AncestryChanged" then
					rawget(new, "props")[key] = value
				end
			end
			for key, value in rawget(one, "marks") do
				rawget(new, "marks")[key] = value
			end
			for _, kid in rawget(one, "kids") do
				copy(kid).Parent = new
			end
			return new
		end
		local out = copy(self)
		for _, new in pair do
			local props = rawget(new, "props")
			for _, key in LINKS do
				props[key] = pair[props[key]] or props[key]
			end
		end
		return out
	end
	function Node:GetPivot(): any
		return rawget(self, "props").WorldPivot or CFrame.new()
	end
	function Node:PivotTo(to: any)
		local move = to * self:GetPivot():Inverse()
		for _, d in self:GetDescendants() do
			if d:IsA("BasePart") then
				d.CFrame = move * d.CFrame
			end
		end
		self.WorldPivot = to
	end
	function Node:GetScale(): number
		return 1
	end
	function Node:ScaleTo() end
	function Node:LoadAnimation(animation: any): any
		local track: any = { Id = animation.AnimationId, Length = 1, On = false, Speed = 1 }
		function track:Play() track.On = true end
		function track:Stop() track.On = false end
		function track:AdjustSpeed(speed: number) track.Speed = speed end
		table.insert(w.tracks, track)
		return track
	end

	---------------------------------------------------------------- o mundo
	local function folder(name: string, parent: any?): any
		local f = Instance.new("Folder", parent)
		f.Name = name
		return f
	end
	local space, rs, storage = folder("Workspace"), folder("ReplicatedStorage"), folder("ServerStorage")
	w.space, w.rs = space, rs
	function Node:IsDescendantOf(other: any): boolean
		local up = self.Parent
		while up do
			if up == other or up == space then
				return true
			end
			up = up.Parent
		end
		return false
	end
	local camera = Instance.new("Camera", space)
	camera.CFrame, camera.FieldOfView = CFrame.new(), 70
	space.CurrentCamera, space.DescendantAdded = camera, signal()
	local police = folder("Police", space)
	local plot = folder("Plot1", folder("Plots", space))
	Instance.new("Part", plot).Name = "Anchors"
	local shared, screen = folder("Shared", rs), folder("StarterPlayerScripts")
	for _, name in { "Config", "NatalRules", "PedRig", "PoliceDress" } do
		shared:WaitForChild(name)
	end
	screen:WaitForChild("CraftedBody")
	screen:WaitForChild("PoliceBody")
	local me = Instance.new("Player")
	me.UserId = 1
	me:SetAttribute("LowGfx", spec.low)
	me:SetAttribute("LessMotion", spec.still)
	me:SetAttribute("AmbienceOff", true)

	---------------------------------------------------------------- os modelos
	local rows: { [string]: any } = {}
	for _, row in serde.decode("json", readFile("avenida/art/blender/out/models.json")) do
		rows[row.name] = row
	end
	local function built(name: string): any
		local model = Instance.new("Model")
		model.Name = name
		for label, at in rows[name].part_centers do
			local p = Instance.new("Part", model)
			p.Name, p.Size, p.CFrame = label, if string.sub(label, 1, 7) == "Cabeca_" then HEAD else Vector3.one * 0.2, CFrame.new(at[1], at[2], at[3])
			local hex = string.match(label, "_(%x%x%x%x%x%x)")
			p.Color, p.Material = if hex then roblox.Color3.fromHex(hex) else roblox.Color3.new(1, 1, 1), roblox.Enum.Material.SmoothPlastic
		end
		return model
	end
	local ids = spec.ids or {}
	local store, wanted = folder("Models3D", storage), table.clone(spec.models or { Config.PedestrianLook.Body })
	for _, person in if spec.models then {} else Config.PedestrianLook.People do
		table.insert(wanted, person.Model)
	end
	for _, person in Config.PoliceLook.People do
		if (ids[person.Model] or Config.Models[person.Model] or 0) ~= 0 then
			table.insert(wanted, person.Model)
		end
	end
	for _, name in wanted do
		built(name).Parent = store
	end
	-- um modelo solto (o quepe e o saco): a Pivot e uma peça
	local function thing(name: string): any
		local model = Instance.new("Model")
		model.Name = name
		Instance.new("Part", model).Name = "Pivot"
		local p = Instance.new("Part", model)
		p.Name, p.CFrame = name .. "_1E2C5C", CFrame.new(0, 0.1, 0)
		return model
	end
	-- o R15 do Roblox: sem ficha, com Humanoid
	local function plain(): any
		local model, limbs = Instance.new("Model"), {}
		local function limb(name: string): any
			local p = Instance.new("Part", model)
			p.Name, p.Size = name, if name == "HumanoidRootPart" then Vector3.new(2, 2, 1) else Vector3.one
			limbs[name] = p
			return p
		end
		limb("HumanoidRootPart").CFrame = CFrame.new(0, 3, 0)
		for _, j in PedRig.Joints(Config.PedestrianLook.Rig) do
			local at = CFrame.new(j.at[1], j.at[2], j.at[3])
			local joint = Instance.new("Motor6D")
			joint.Name, joint.Part0, joint.Part1 = j.name, limbs[j.parent], limb(j.child)
			joint.Part1.CFrame = at
			joint.C0, joint.C1 = joint.Part0.CFrame:Inverse() * at, CFrame.new()
			joint.Parent = joint.Part1
		end
		local humanoid = Instance.new("Humanoid", model)
		humanoid.HipHeight, humanoid.Health = 2, 100
		return model
	end

	---------------------------------------------------------------- o jogo
	local clips = table.clone(BodyClips.Clips) -- a corrida dos policiais entra aqui, e não na de verdade (os outros testes a usam)
	-- e entra nova: um teste que já rodou pode ter registrado as dos policiais na de verdade, e deixado as contas prontas
	local PoliceClips = load("PoliceClips")
	for _, person in Config.PoliceLook.People do
		local prefix = PoliceClips.Name(person.Id, "")
		for name in BodyClips.Clips do
			if string.sub(name, 1, #prefix) == prefix then
				clips[name] = nil
			end
		end
	end
	local config: any = setmetatable({
		Models = setmetatable(ids, { __index = Config.Models }), Rivals = { On = false }, Counter = { On = false },
	}, { __index = Config })
	w.config, w.clips = config, clips
	local frames, before = signal(), signal()
	local function pass(seconds: number)
		w.now += seconds
		if w.build and w.now >= w.build then
			w.build = nil
			w.server.Init()
		end
		before:Fire(seconds)
		frames:Fire(seconds)
	end
	local UI = {
		create = function(class: string, props: any, kids: { any }?): any
			local one = Instance.new(class)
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
		end,
		lessMotion = function() return spec.still == true end,
		viewport = function() return roblox.Vector2.new(1280, 720) end,
	}
	local made: { [string]: any } = {
		Config = config, BodyClips = setmetatable({ Clips = clips, Get = function(name) return clips[name] end }, { __index = BodyClips }), UIKit = UI,
		FX = { Prop = function(name) return if name == "Quepe" or name == "Malote" then thing(name) else nil end, Loop = function() return nil end, Sound = function() end },
		NightLights = { Hold = function() end }, ZoneLight = { Hold = function() end },
	}
	if spec.raw then
		made.ClipCook = { Add = function() end }
	end
	local env: any
	env = setmetatable({
		script = { Parent = screen },
		game = { GetService = function(_, service)
			return ({
				Workspace = space, ReplicatedStorage = rs, ServerStorage = storage, RunService = { PreSimulation = before, RenderStepped = frames, PreRender = frames },
				Players = {
					LocalPlayer = me, GetPlayerFromCharacter = function() return nil end,
					GetHumanoidDescriptionFromUserId = function() return if spec.avatar then {} else error("o avatar não chegou") end,
					CreateHumanoidModelFromDescription = function(_, _, rig) return if spec.avatar and rig then plain() else error("aqui não tem") end,
				},
				ContentProvider = { PreloadAsync = function() end }, CollectionService = { GetTags = function() return {} end }, SoundService = folder("SoundService"),
				TweenService = {}, Debris = { AddItem = function() end },
			} :: any)[service] or error("pediram o serviço " .. service)
		end },
		workspace = space, Instance = Instance, CFrame = CFrame, Vector3 = Vector3, Vector2 = roblox.Vector2, Color3 = roblox.Color3, Enum = roblox.Enum, UDim2 = roblox.UDim2,
		NumberSequence = roblox.NumberSequence, NumberSequenceKeypoint = roblox.NumberSequenceKeypoint, ColorSequence = roblox.ColorSequence,
		os = { time = os.time, clock = function()
			w.now += 2e-5 -- as contas também gastam tempo: é por ele que a fila do ClipCook sabe a hora de parar
			return w.now
		end },
		task = { spawn = function(fn, ...) fn(...) end, wait = function(seconds: number?) pass(math.max(seconds or 0, 1 / 60)) end },
		typeof = function(v) return if type(v) == "table" and rawget(v, "kids") then "Instance" else type(v) end,
		warn = function(...) table.insert(w.warns, table.concat({ ... } :: any, " ")) end,
	}, { __index = getfenv() })
	env.require = function(node: any): any
		local name = node.Name
		if made[name] == nil then
			made[name] = if REAL[name]
				then luau.load(luau.compile(readFile(REAL[name] .. name .. ".luau")), { debugName = name, environment = env })()
				else load(name)
		end
		return made[name]
	end
	w.server = env.require({ Name = "PedestrianBodies" })

	---------------------------------------------------------------- o que o teste usa
	local wild: { [string]: any } = {} -- um corpo de cada policial, montado pelo mesmo CraftedBody
	function w.officer(id: string?, mess: ((any) -> ())?): any
		local model: any
		if id then
			local person = nil
			for _, one in Config.PoliceLook.People do
				person = if one.Id == id then one else person
			end
			if not wild[id] then
				local body, root, hip = made.CraftedBody.Assemble(Config.PoliceLook, person, built(Config.PoliceLook.Body), built(person.Model))
				local humanoid = Instance.new("Humanoid", body)
				humanoid.HipHeight, humanoid.Health = hip, 100
				body.PrimaryPart = root
				wild[id] = body
			end
			model = wild[id]:Clone()
			model:SetAttribute("Body", id)
		else
			model = plain()
			folder("Uniform", model)
		end
		model:SetAttribute("IsPolice", true)
		model.Name = "Officer_1_" .. #police:GetChildren() + 1
		if mess then
			mess(model)
		end
		model.Parent = police
		return model
	end
	function w.where(model: any): { [any]: any }
		local root = model:FindFirstChild("HumanoidRootPart")
		local out, joints = { [root] = root.CFrame }, {}
		for _, d in model:GetDescendants() do
			if d:IsA("Motor6D") or d:IsA("Weld") then
				table.insert(joints, d)
			end
		end
		local more = true
		while more do
			more = false
			for _, j in joints do
				if out[j.Part0] and not out[j.Part1] then
					out[j.Part1] = out[j.Part0] * j.C0 * (j.Transform or CFrame.new()) * (j.C1 or CFrame.new()):Inverse()
					more = true
				end
			end
		end
		return out
	end
	function w.play(index: number, fn: ((number) -> ())?, dt: number?)
		local shot, t = Config.Opening.Shots[index], 0
		while t <= shot.Time do
			w.scene.Frame(index, t, t)
			pass(dt or 1 / 30)
			if fn then
				fn(t)
			end
			t += dt or 1 / 30
		end
	end

	if spec.late then
		w.build = w.now + spec.late
	else
		w.server.Init()
	end
	if spec.police then
		spec.police(w)
	end
	local since = w.now
	w.scene = env.require({ Name = "Opening" }).Prepare(Config.Opening.Prepare)
	w.took = w.now - since
	return w
end
