--[[
	Os bichos da rua na tela: o Critters DE VERDADE (com o CritterRules e o CritterRig), num mundo de mentira (tools/preview/telacao: as peças). O modelo novo de um
	bicho (BicPombo...) chega do Roblox quando pode, no meio do jogo: de um quadro para o outro ele troca de corpo, e ninguém some por causa disso.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
local SHARED = "ReplicatedStorage/Shared/"

return function(t)
	t.env.CFrame, t.env.Vector3 = CFrame, Vector3
	local source = luau.compile(t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/Critters.luau"))

	local function World(): any
		local kit = luau.load(t.readFile("avenida/tools/preview/telacao.luau"), { debugName = "telacao" })()
		local Instance, signal, Node = kit.Instance, kit.signal, kit.Node
		function Node:WaitForChild(name: string): any
			return self:FindFirstChild(name)
		end
		function Node:Clone(): any
			local own = Instance.new(rawget(self, "class"))
			for key, value in rawget(self, "props") do
				if key ~= "Parent" and key ~= "AncestryChanged" then
					rawget(own, "props")[key] = value
				end
			end
			for _, kid in rawget(self, "kids") do
				kid:Clone().Parent = own
			end
			return own
		end
		local w: any = { warns = {}, eye = Vector3.new(0, 10, 600) }
		local space, store, map, spots = Instance.new("Folder"), Instance.new("Folder"), Instance.new("Folder"), Instance.new("Folder")
		map.Name, map.Parent, spots.Name, spots.Parent = "Map", space, "Critters", map
		local pad = Instance.new("Part")
		pad.Name, pad.CFrame, pad.Size, pad.Parent = "Pombos", CFrame.new(0, 0.75, 0), Vector3.new(8, 1, 8), spots
		local models = Instance.new("Folder")
		models.Name, models.Parent = "Models3D", store
		-- o pombo feito no Blender: o pivô e as peças com o rótulo e a cor no nome
		function w.arrive()
			local m = Instance.new("Model")
			m.Name = "BicPombo"
			for _, name in { "Pivot", "Corpo_9EA6C8", "Cabeca_767EB0" } do
				local p = Instance.new("Part")
				p.Name, p.CFrame, p.Size, p.Parent = name, CFrame.new(0, if name == "Pivot" then 0 else 0.6, 0), Vector3.new(0.4, 0.4, 0.4), m
			end
			m.Parent = models
		end
		local beat, me = signal(), Instance.new("Player")
		rawset(space, "BulkMoveTo", function(_, parts, frames)
			for i, part in parts do
				part.CFrame = frames[i]
			end
		end)
		local function find(_, name: string): any
			return if name == "Shared" then { WaitForChild = function(_, k) return k end } else store:FindFirstChild(name)
		end
		local env = setmetatable({
			script = { Parent = { WaitForChild = function(_, k) return k end } },
			game = { GetService = function(_, service)
				return ({
					Workspace = space, RunService = { Heartbeat = beat }, Players = { LocalPlayer = me, GetPlayers = function() return {} end },
					ReplicatedStorage = { WaitForChild = find, FindFirstChild = find },
				} :: any)[service] or error("a tela pediu o serviço " .. service)
			end },
			Instance = Instance, CFrame = CFrame, Vector3 = Vector3, Enum = roblox.Enum, Color3 = roblox.Color3,
			Random = { new = function() return { NextNumber = function(_, a, b) return (a + b) / 2 end } end },
			warn = function(...) table.insert(w.warns, table.concat({ ... } :: any, " ")) end,
			task = { spawn = function(f, ...) f(...) end, wait = function() end, defer = function(f, ...) f(...) end, delay = function() end },
			require = function(name: string): any return t.require(SHARED .. name) end,
		}, { __index = getfenv() })
		local Critters = luau.load(source, { debugName = "Critters", environment = env })()
		function w.run(seconds: number)
			for _ = 1, math.round(seconds * 30) do
				space.CurrentCamera = { CFrame = CFrame.lookAt(w.eye, Vector3.new(0, 1, 0)) }
				beat:Fire(1 / 30 + 1e-6)
			end
		end
		function w.birds(): number
			local folder = space:FindFirstChild("Critters")
			return if folder then #folder:GetChildren() else 0
		end
		Critters.Start({ Walkers = {}, Each = function() end })
		return w
	end

	-- o modelo já estava lá quando a pessoa entrou
	local w = World()
	w.arrive()
	w.run(1.5)
	w.eye = Vector3.new(0, 10, 30)
	w.run(0.2)
	local flock = w.birds()
	t.check(flock > 0, "o bando aparece quando a câmera chega")
	t.eq(#w.warns, 0, w.warns[1])

	-- chegou entre duas trocas de corpo, e no mesmo segundo a câmera pulou para perto de um bando que ainda não tinha corpo nenhum
	w = World()
	w.run(1.5)
	w.arrive()
	w.eye = Vector3.new(0, 10, 30)
	w.run(0.2)
	t.eq(#w.warns, 0, w.warns[1])
	t.eq(w.birds(), flock, "o bando está lá")
	w.run(10)
	t.eq(w.birds(), flock, "e continua")
	t.eq(#w.warns, 0, w.warns[1])
end
