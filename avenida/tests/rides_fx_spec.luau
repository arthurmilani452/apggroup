--[[
	Os veículos da corrida andando na tela (StarterPlayerScripts/RideFX, de verdade, num palco de mentira): a fumaça do jato do carrinho sai do bico do extintor,
	para trás, só com o jato ligado, só de perto e só nos gráficos altos; e a poeira do galope sai das patas da capivara, e não do pé no estribo.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

return function(t)
	local rigOf = select(2, luau.load(t.readFile("avenida/tests/veiculo_prova.luau"), { debugName = "veiculo_prova" })()(t, {}))
	local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
	local Shared = "ReplicatedStorage/Shared/"
	local Config = t.require(Shared .. "Config")
	local Shapes = t.require(Shared .. "RideMovesKit").Shape
	local X = Config.FX.Rides
	local rig = rigOf(1, 1)

	-- o palco: só o que o RideFX usa de um Instance
	local all: { any } = {}
	local Thing = {}
	Thing.__index = Thing
	local function make(class: string, props: { [string]: any }?): any
		local thing = setmetatable(props or {}, Thing) :: any
		thing.ClassName, thing.Emitted = class, 0
		table.insert(all, thing)
		return thing
	end
	function Thing.IsA(self: any, class: string): boolean
		return self.ClassName == class or (class == "BasePart" and self.ClassName == "Part")
	end
	function Thing.IsDescendantOf(self: any, other: any): boolean
		local up = self.Parent
		while up and up ~= other do
			up = up.Parent
		end
		return up ~= nil
	end
	function Thing.GetDescendants(self: any): { any }
		local out = {}
		for _, thing in all do
			if thing:IsDescendantOf(self) then
				table.insert(out, thing)
			end
		end
		return out
	end
	function Thing.FindFirstChild(self: any, name: string): any
		for _, thing in all do
			if thing.Parent == self and thing.Name == name then
				return thing
			end
		end
		return nil
	end
	function Thing.FindFirstChildOfClass(self: any, class: string): any
		for _, thing in all do
			if thing.Parent == self and thing.ClassName == class then
				return thing
			end
		end
		return nil
	end
	function Thing.GetAttribute(self: any, name: string): any
		return (self.Attributes or {})[name]
	end
	function Thing.Destroy(self: any)
		for _, thing in self:GetDescendants() do
			thing.Parent = nil
		end
		self.Parent = nil
	end
	function Thing.Emit(self: any, count: number)
		self.Emitted += count
	end

	local me = make("Player", { UserId = 1, Attributes = {} })
	local camera = { CFrame = CFrame.new() }
	local world = make("Workspace", { CurrentCamera = camera, Gravity = 196.2, Raycast = function() return { Distance = rig.Feet } end })
	local puffs: { any } = {}
	local pose: ((number) -> any)? = nil
	local FAKE = {
		FX = { Folder = function() return world end, Sound = function() end, Play = function() end, Loop = function() return nil end, Puff = function(at, kind) table.insert(puffs, { At = at, Kind = kind }) end },
		BodyAnim = {
			Links = function() return rig.Links end, Whole = function() return true end, Taken = function() return false end,
			Play = function(_, clip, how) if clip == "VeicAnda" and how then pose = how.pose end return function() end end,
		},
		SoundFX = { Hush = function() end },
		RideModel = { NAME = "Veiculo", Label = function(part) return string.match(part.Name, "^(.-)_") or part.Name end },
	}
	local function place(names: any): any -- as pastas, que só servem para o require achar o módulo
		return { WaitForChild = function(_, name) return names[name] or { Module = name } end }
	end
	local services = { Players = { LocalPlayer = me }, ReplicatedStorage = place({ Shared = place({}) }), RunService = {} }
	local function kind(v: any): string
		return if type(v) == "table" and v.ClassName then "Instance" else typeof(v)
	end
	local warns: { string } = {}
	local env: { [string]: any } = {
		warn = function(...) table.insert(warns, table.concat({ ... }, " ")) end,
		game = { GetService = function(_, name) return services[name] end }, script = { Parent = place({}) }, workspace = world, typeof = kind, CFrame = CFrame, Vector3 = Vector3,
		Instance = { new = function(class) return make(class) end }, RaycastParams = { new = function() return {} end },
		require = function(at) return FAKE[at.Module] or t.require(Shared .. at.Module) end,
	}
	for _, name in { "Enum", "Color3", "ColorSequence", "NumberSequence", "NumberRange", "Vector2" } do
		env[name] = (roblox :: any)[name]
	end
	local RideFX = luau.load(t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/RideFX.luau"), { debugName = "RideFX", environment = env })()

	-- sobe num veículo; go(segundos, velocidade, look) anda com ele, um quadro por vez
	local clock = os.clock() + 1
	local function ride(id: string): (any, any, (number, number, (() -> ())?) -> ())
		local model = make("Model", { Parent = world, Attributes = {} })
		local root = make("Part", { Name = "HumanoidRootPart", Parent = model, Size = Vector3.new(2, 2, 1), CFrame = CFrame.new(0, rig.Feet, 0), AssemblyLinearVelocity = Vector3.zero })
		root.Position = root.CFrame.Position
		make("Humanoid", { Parent = model, RigType = roblox.Enum.HumanoidRigType.R15, HipHeight = rig.Feet - 1 })
		local own = make("Model", { Name = "Veiculo", Parent = model })
		for _, j in Shapes(id).Joints do -- cada junta é uma peça, num lugar qualquer do desenho e virada: a fumaça tem de achar o bico assim mesmo
			local part = make("Part", { Name = j.Label .. "_FFFFFF", Parent = own })
			local at = CFrame.new(j.At[1] + 0.3, j.At[2] - rig.Feet, j.At[3]) * CFrame.Angles(0.4, 1.1, -0.6)
			make("Weld", { Name = "Weld", Parent = part, Part0 = root, Part1 = part, C0 = at * CFrame.new(0, 0.2, 0), C1 = CFrame.new(0, 0.2, 0) })
		end
		pose = nil
		RideFX.On("RideOn", { Ride = id, At = root.Position, Model = model, UserId = 1 })
		t.check(pose ~= nil, id .. ": o boneco não começou a andar")
		return model, root, function(seconds: number, speed: number, look: (() -> ())?)
			for _ = 1, math.floor(seconds * 60 + 0.5) do
				clock += 1 / 60
				root.CFrame *= CFrame.new(0, 0, -speed / 60)
				root.Position, root.AssemblyLinearVelocity = root.CFrame.Position, root.CFrame.LookVector * speed
				camera.CFrame = root.CFrame * CFrame.new(0, 6, 14)
				local step = pose :: any
				step(clock)
				if look then
					look()
				end
			end
		end
	end
	local function smokeOf(model: any): any
		for _, thing in model:GetDescendants() do
			if thing.ClassName == "ParticleEmitter" then
				return thing
			end
		end
		return nil
	end

	---------------------------------------------------------------- o carrinho a jato
	local model, root, go = ride("Carrinho")
	go(1.2, 0)
	go(0.5, 40)
	local smoke = smokeOf(model)
	t.check(smoke ~= nil and smoke.Rate < 3 and smoke.Emitted == 0, "carrinho: empurrando na corrida, ainda não sai fumaça")
	local weld = nil
	for _, thing in model:GetDescendants() do
		if thing.ClassName == "Weld" and thing.Part1 == smoke.Parent.Parent then
			weld = thing
		end
	end
	t.eq(weld.Part1.Name, "Extintor_FFFFFF", "a fumaça anda com o extintor")
	local far, back = 0, 1
	go(3, 40, function()
		local spot = root.CFrame * weld.C0 * weld.C1:Inverse() * smoke.Parent.CFrame
		-- o bico, pela conta do desenho: a junta parada, levada pelo mesmo movimento da peça
		local still = CFrame.new(0.3, 0.42 - rig.Feet, -0.45) * CFrame.Angles(0.4, 1.1, -0.6) * CFrame.new(0, 0.2, 0)
		local mouth = root.CFrame * weld.C0 * still:Inverse() * Vector3.new(0, 0.42 - rig.Feet, 1.36)
		far, back = math.max(far, (spot.Position - mouth).Magnitude), math.min(back, spot.LookVector:Dot(-root.CFrame.LookVector))
	end)
	t.check(far < 0.01, string.format("carrinho: a fumaça sai a %.3f studs do bico", far))
	t.check(back > 0.7, "carrinho: a fumaça sai para trás")
	t.check(smoke.Rate > X.Jet.Rate * 0.9, "carrinho: no jato, a fumaça vai na força toda")
	t.eq(smoke.Emitted, X.Jet.Burst, "carrinho: um estouro só na saída")
	go(2, 0)
	t.check(smoke.Rate < 2, "carrinho: parou, a fumaça acaba")
	go(2, 40)
	me.Attributes.LowGfx = true
	go(0.2, 40)
	t.check(smokeOf(model) == nil, "carrinho: nos gráficos leves, sem fumaça")
	me.Attributes.LowGfx = nil
	go(0.2, 40)
	t.check(smokeOf(model) ~= nil, "carrinho: voltou para os gráficos altos, a fumaça volta")
	me.Attributes.LessMotion = true
	go(0.2, 40)
	t.check(smokeOf(model) == nil, "carrinho: no menos movimento, sem fumaça")
	me.Attributes.LessMotion = nil
	go(0.2, 40)
	t.check(smokeOf(model) ~= nil, "carrinho: a fumaça voltou")
	me.Attributes.LowGfx = true -- o tombo sem a cópia que voa
	RideFX.On("RideFall", { Ride = "Carrinho", At = root.Position, Model = model, UserId = 1 })
	me.Attributes.LowGfx = nil
	t.check(smokeOf(model) == nil, "carrinho: caiu, a fumaça some")

	---------------------------------------------------------------- os outros: sem jato; e de onde sai a poeira de quem pisa
	for _, id in Config.Rides.Order do
		if id ~= "Carrinho" then
			model, root, go = ride(id)
			go(1, 0)
			puffs = {}
			local hoof = id == "Capivara"
			go(4, 40, function()
				for _, puff in puffs do
					if puff.Kind == X.Dust then
						local at = root.CFrame:PointToObjectSpace(puff.At.Position)
						t.check(not hoof or math.abs(at.X) < 0.01 and at.Z > 1.5, string.format("%s: a poeira do galope sai das patas de trás (%.2f, %.2f)", id, at.X, at.Z))
					end
				end
				puffs = {}
			end)
			t.check(smokeOf(model) == nil, id .. ": não tem jato")
		end
	end
	t.eq(#warns, 0, warns[1])
end
