--[[
	Ninguém passa por cima do muro da base (dono do jogo, 29/12): nem pulando, nem de cima de um amigo, nem o dono da base no próprio muro.
	Monta as bases DE VERDADE (PlotBuilder, pelo tools/preview/plotshim) nos sete terrenos do lugar, nos trinta níveis, e tenta atravessar a linha do cercado
	em todo canto e em toda altura, do chão até Config.Plots.Sky. Só o dono e quem já está dentro passam, e só pelo vão do portão. A altura cobre o trampolim.
	Com o portão arrombado, a passagem abre só no vão. Na tela de ninguém essa parede some (GateFX).
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

local PLACE = "avenida/place/AvenidaDoAssalto.rbxlx"
local SHARED = "avenida/src/ReplicatedStorage/Shared"
local STEP, RISE = 0.5, 1 -- de quanto em quanto se tenta passar (studs): a pessoa mais magra tem 1 de largura

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local LevelRules = t.require("ReplicatedStorage/Shared/LevelRules")
	local Shim = luau.load(fs.readFile("avenida/tools/preview/plotshim.luau"), { debugName = "plotshim" })()
	local sources = { PlotBuilder = fs.readFile("avenida/src/ServerScriptService/Game/PlotBuilder.luau") }
	for _, entry in fs.readDir(SHARED) do
		if string.sub(entry, -5) == ".luau" then
			sources[string.sub(entry, 1, -6)] = fs.readFile(SHARED .. "/" .. entry)
		end
	end
	local builder = Shim.Load(sources)
	local plots = {}
	for _, plot in roblox.deserializePlace(fs.readFile(PLACE)):GetService("Workspace"):FindFirstChild("Plots"):GetChildren() do
		plots[plot:GetAttribute("Index")] = plot
	end
	t.eq(#plots, Config.Map.PlotCount, "todos os terrenos no lugar")

	local W, D, T, TOP = Config.Map.PlotWidth, Config.Map.PlotDepth, Config.PlotLook.Wall, Config.Plots.Sky
	t.check(TOP > 2 * Config.Trampoline.Height + 7, "mais alta que qualquer pulo: nem o trampolim em cima do ponto mais alto passa")

	-- as caixas que seguram alguém desse grupo, no frame do terreno
	local function walls(built: any, base: any, index: number, passes: boolean): { any }
		local list = {}
		for _, part in Shim.Parts(built) do
			local fence = part.Name == "Gate" or string.sub(part.Name, 1, 5) == "Fence" or string.sub(part.Name, 1, 3) == "Sky"
			if fence and part.CanCollide and not (passes and part.CollisionGroup == Config.Plots.Groups.Gate .. index) then
				local rel = base:ToObjectSpace(part.CFrame)
				local s = part.Size
				local x = math.abs(rel.RightVector.X) * s.X + math.abs(rel.LookVector.X) * s.Z
				local z = math.abs(rel.RightVector.Z) * s.X + math.abs(rel.LookVector.Z) * s.Z
				table.insert(list, { rel.X - x / 2, rel.X + x / 2, rel.Y - s.Y / 2, rel.Y + s.Y / 2, rel.Z - z / 2, rel.Z + z / 2 })
			end
		end
		return list
	end
	local function held(list: { any }, x: number, y: number, z: number): boolean
		for _, b in list do
			if x >= b[1] - 0.01 and x <= b[2] + 0.01 and y >= b[3] - 0.01 and y <= b[4] + 0.01 and z >= b[5] - 0.01 and z <= b[6] + 0.01 then
				return true
			end
		end
		return false
	end

	local tried = 0
	for level = 1, 30 do
		for index = 1, Config.Map.PlotCount do
			if index ~= (level - 1) % Config.Map.PlotCount + 1 and level ~= 1 and level ~= 30 then
				continue -- a base é a mesma nos sete; cada nível em um terreno, o primeiro e o último em todos
			end
			local ore, fence = LevelRules.Ore(level)
			t.check(ore ~= nil, "nível " .. level)
			local built = Shim.Build(builder, plots[index], index, { House = 1, Fence = fence, Farm = level, Pistons = {} })
			local base = plots[index]:FindFirstChild("Anchors").CFrame
			local gate = built:FindFirstChild("Gate")
			local door = base:ToObjectSpace(gate.CFrame).Position
			local half = gate.Size.X / 2
			local label = ("nível %d, terreno %d"):format(level, index)
			for _, passes in { false, true } do -- false = quem é de fora (e o dono de outra base); true = o dono e quem está dentro
				local list = walls(built, base, index, passes)
				local leaks, where = 0, ""
				local function cross(x: number, z: number, gap: boolean)
					local y = 0.5
					while y < TOP do
						tried += 1
						if held(list, x, y, z) == (gap and passes) then
							leaks += 1
							where = ("x %.1f, y %.1f, z %.1f"):format(x, y, z)
						end
						y += RISE
					end
				end
				for z = -D / 2 + T / 2, D / 2 - T / 2, STEP do
					cross(-W / 2 + T / 2, z, false)
					cross(W / 2 - T / 2, z, false)
				end
				for x = -W / 2 + T / 2, W / 2 - T / 2, STEP do
					cross(x, -D / 2 + T / 2, false)
					if math.abs(math.abs(x - door.X) - half) > 0.05 then
						cross(x, door.Z, math.abs(x - door.X) < half)
					end
				end
				t.eq(leaks, 0, label .. (if passes then ", o dono" else ", quem é de fora") .. ": passou em " .. where)
			end
		end
	end
	t.check(tried > 1e6, "tentou em " .. tried .. " pontos")
	t.check(not string.find(t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/GateFX.luau"), "Sky"), "a tela não mexe na parede de cima do muro")
end
