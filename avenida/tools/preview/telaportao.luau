--[[
	A tela do portão (StarterPlayerScripts/GateFX de verdade) fora do Roblox: a peça Gate, as peças do modelo, as pessoas e o relógio são de
	mentira, as contas e o código são os do jogo. Quem usa: tests/portao_spec (o que a tela faz) e portao.luau (as fotos e o filme de estudo).
	  local world = Tela(readFile, load, { level = 1..3, frame = CFrame, pieces = { [nome] = { pos = {x,y,z}, size = {x,y,z} } } })
	  world.step(dt)  um quadro · world.scan() · world.gate:SetAttribute("Open", true) · world.people = { { UserId, root = { Position, Velocity, Group } } }
	  world.frameOf(rótulo) → CFrame (quanto o rótulo saiu do desenho, no frame do portão) · world.sounds, world.puffs (o que tocou e soltou, com a hora)
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

local CFrame, Vector3 = roblox.CFrame, roblox.Vector3

local function signal()
	local list = {}
	return {
		Connect = function(_, fn)
			list[fn] = true
			return {
				Disconnect = function()
					list[fn] = nil
				end,
			}
		end,
		Fire = function(_, ...)
			for fn in table.clone(list) do
				fn(...)
			end
		end,
	}
end

local Node = {}
Node.__index = Node
local function node(class: string, name: string, parent: any): any
	local self = setmetatable({ ClassName = class, Name = name, Parent = parent, Kids = {}, Attributes = {}, Signals = {} }, Node)
	if parent then
		table.insert(parent.Kids, self)
	end
	return self
end
function Node:IsA(class: string)
	return self.ClassName == class or (class == "BasePart" and self.ClassName == "Part")
end
function Node:GetChildren()
	return table.clone(self.Kids)
end
function Node:GetDescendants()
	local out = {}
	for _, kid in self.Kids do
		table.insert(out, kid)
		for _, d in kid:GetDescendants() do
			table.insert(out, d)
		end
	end
	return out
end
function Node:FindFirstChild(name: string, deep: boolean?): any
	for _, kid in self.Kids do
		if kid.Name == name then
			return kid
		end
	end
	for _, kid in if deep then self.Kids else {} do
		local found = kid:FindFirstChild(name, true)
		if found then
			return found
		end
	end
	return nil
end
function Node:IsDescendantOf(other: any)
	local up = self.Parent
	while up do
		if up == other then
			return true
		end
		up = up.Parent
	end
	return false
end
function Node:GetAttribute(key: string)
	return self.Attributes[key]
end
function Node:GetAttributeChangedSignal(key: string)
	self.Signals[key] = self.Signals[key] or signal()
	return self.Signals[key]
end
function Node:SetAttribute(key: string, value: any)
	local changed = self.Attributes[key] ~= value
	self.Attributes[key] = value
	if changed and self.Signals[key] then
		self.Signals[key]:Fire()
	end
end
function Node:Destroy()
	local up = self.Parent
	if up then
		table.remove(up.Kids, table.find(up.Kids, self) :: number)
	end
	self.Parent = nil
end

return function(readFile: (string) -> string, load: (string) -> any, spec: any): any
	local Config = load("Config")
	local S = Config.FX.Gate
	local world: any = { now = 0, people = {}, sounds = {}, puffs = {}, less = false, low = false, warns = {} }
	local space = node("Workspace", "Workspace", nil)
	world.space = space
	world.plot = node("Model", "Plot1", node("Folder", "Plots", space))
	world.plot.Attributes.Owner = 1
	local frame: any = spec.frame or CFrame.new(0, 0, 0)
	space.CurrentCamera = { CFrame = frame * CFrame.new(0, 8, 20) }
	world.moved = 0 -- peças mexidas até agora
	function space:BulkMoveTo(parts, frames)
		world.moved += #parts
		for i, part in parts do
			part.CFrame = frames[i]
		end
	end

	local rest: { [any]: any } = {}
	-- monta (ou refaz, como a base melhorada) o portão com as peças do modelo no lugar do desenho
	function world.build()
		if world.built then
			world.built:Destroy()
		end
		rest = {}
		world.built = node("Model", "Built", world.plot)
		local H = Config.Fence[spec.level].Height
		local gate = node("Part", "Gate", world.built)
		gate.Size, gate.CFrame = Vector3.new(Config.PlotLook.GateWidth, H, Config.PlotLook.Wall or 1), frame * CFrame.new(0, H / 2, 0)
		gate.Attributes = { GatePlot = 1, Level = spec.level, HP = Config.Fence[spec.level].Gate, MaxHP = Config.Fence[spec.level].Gate, Open = false }
		local skin = node("Model", "Portao" .. spec.level, gate)
		for name, box in spec.pieces do
			local part = node("Part", name, skin)
			part.Size = Vector3.new(box.size[1], box.size[2], box.size[3])
			part.CFrame = frame * CFrame.new(box.pos[1], box.pos[2], box.pos[3])
			rest[part] = part.CFrame
		end
		world.gate, world.skin = gate, skin
		return gate
	end
	world.build()

	local plain = function(name)
		return setmetatable({ Name = name }, {
			__index = function(_, key)
				return if key == "WaitForChild" then function(_, child) return child end else nil
			end,
		})
	end
	local FX = {
		Sound = function(name, at, volume, speed)
			table.insert(world.sounds, { t = world.now, name = name, at = at, volume = volume, speed = speed })
		end,
		Puff = function(at, kind, share)
			table.insert(world.puffs, { t = world.now, at = at, kind = kind, share = share or 1 })
		end,
		Template = function()
			return false
		end,
	}
	local services = {
		Players = {
			LocalPlayer = {
				UserId = 1, -- o dono
				GetAttribute = function(_, key)
					return key == "LowGfx" and world.low
				end,
			},
			GetPlayers = function()
				local list = {}
				for _, one in world.people do
					local root = { Position = one.at, AssemblyLinearVelocity = one.velocity or Vector3.new(0, 0, 0), CollisionGroup = one.group or "Players",
						IsA = function(_, class) return class == "BasePart" end }
					table.insert(list, { UserId = one.UserId, Character = { FindFirstChild = function() return root end } })
				end
				return list
			end,
		},
		ReplicatedStorage = plain("ReplicatedStorage"),
		RunService = { PreRender = signal() },
	}
	services.ReplicatedStorage = { WaitForChild = function() return { WaitForChild = function(_, name) return name end } end }
	local env = setmetatable({
		game = { GetService = function(_, name) return services[name] end },
		script = { Parent = { WaitForChild = function(_, name) return name end } },
		workspace = space,
		os = { clock = function() return world.now end },
		require = function(name)
			if name == "FX" then
				return FX
			elseif name == "UIKit" then
				return { lessMotion = function() return world.less end }
			end
			return load(name)
		end,
		warn = function(...)
			table.insert(world.warns, table.concat({ ... }, " "))
		end,
		CFrame = CFrame, Vector3 = Vector3, Enum = roblox.Enum,
	}, { __index = getfenv() })
	local path = "avenida/src/StarterPlayer/StarterPlayerScripts/GateFX.luau"
	world.FX = luau.load(readFile(path), { debugName = "GateFX", environment = env :: any })()
	world.scan = world.FX.Scan
	local sinceScan = 0
	function world.step(dt: number)
		world.now += dt
		sinceScan += dt
		if sinceScan >= S.Scan then
			sinceScan = 0
			world.FX.Scan()
		end
		world.FX.Step(dt)
	end
	function world.read()
		return world.FX.Read(world.plot)
	end
	-- quanto as peças do rótulo saíram do desenho, no frame do portão
	function world.frameOf(label: string): any
		for part, home in rest do
			if string.match(part.Name, "^(%a+)_") == label then
				return frame:Inverse() * part.CFrame * home:Inverse() * frame
			end
		end
		return nil
	end
	-- toda peça no lugar do desenho?
	function world.atRest(eps: number): boolean
		for part, home in rest do
			local d = home:ToObjectSpace(part.CFrame)
			local axis = d:VectorToWorldSpace(Vector3.new(0, 0, 1))
			if d.Position.Magnitude > eps or (axis - Vector3.new(0, 0, 1)).Magnitude > eps or (d:VectorToWorldSpace(Vector3.new(0, 1, 0)) - Vector3.new(0, 1, 0)).Magnitude > eps then
				return false
			end
		end
		return true
	end
	return world
end
