--[[
	TerrainBuilder: monta o chão de terreno do Roblox quando o servidor liga (Task 21).
	O plano (TerrainPlan.Build) diz cada bloco na ordem; aqui só vira Terrain:FillBlock / FillWedge / FillCylinder.
	O plano já desconta o SurfaceLift (o Roblox desenha o sólido 2 studs acima do topo do bloco): conferido num
	servidor do Roblox por avenida/tools/smoke/terrain_check.py.
	Depois pinta os materiais (SetMaterialColor, que vale para o mapa inteiro), liga a grama animada
	e acerta a cor e as ondas da água. Tudo pelo Config.Terrain. Não espera nada (sem yield).
	O gerador deixa um chão reserva de peça (Map.FallbackGround) para o modo de edição; ele sai quando o terreno
	fica pronto sem erro (se algum bloco falhar, ele fica e segura os jogadores).

	No modo de edição do Studio o chão não aparece (ele nasce no Play). Para ver sem dar Play, cole no Command Bar:
	  require(game.ServerScriptService.Game.TerrainBuilder).Init()
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local TerrainPlan = require(ReplicatedStorage.Shared.TerrainPlan)

local TerrainBuilder = {}

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

local function material(name: string): Enum.Material?
	local ok, value = pcall(function()
		return (Enum.Material :: any)[name]
	end)
	return if ok then value else nil
end

-- Um bloco do plano no Terrain (giro só em Y)
local function fill(terrain: Terrain, item: TerrainPlan.Item, mat: Enum.Material)
	local c = item.Center
	local cf = CFrame.new(c[1], c[2], c[3]) * CFrame.Angles(0, math.rad(item.Yaw or 0), 0)
	if item.Kind == "Block" then
		local size = item.Size :: { number }
		terrain:FillBlock(cf, Vector3.new(size[1], size[2], size[3]), mat)
	elseif item.Kind == "Wedge" then
		local size = item.Size :: { number }
		terrain:FillWedge(cf, Vector3.new(size[1], size[2], size[3]), mat)
	elseif item.Kind == "Cylinder" then
		terrain:FillCylinder(cf, item.Height :: number, item.Radius :: number, mat)
	else
		error("tipo desconhecido: " .. tostring(item.Kind))
	end
end

-- Propriedade do Terrain que pode não existir em toda versão do Roblox: tenta e segue
local function setProp(terrain: Terrain, name: string, value: any)
	pcall(function()
		(terrain :: any)[name] = value
	end)
end

function TerrainBuilder.Init()
	local T = Config.Terrain
	if not T or not T.Enabled then
		return
	end
	local terrain = Workspace.Terrain
	local started = os.clock()
	local plan = TerrainPlan.Build(Config)
	terrain:Clear()
	local failed = 0
	for _, item in plan do
		local mat = material(item.Material)
		local ok = mat ~= nil and pcall(fill, terrain, item, mat :: Enum.Material)
		if not ok then
			failed += 1
		end
	end
	for name, color in T.Colors do
		local mat = material(name)
		if mat then
			pcall(terrain.SetMaterialColor, terrain, mat, rgb(color))
		end
	end
	local water = T.Water
	setProp(terrain, "WaterColor", rgb(water.Color))
	setProp(terrain, "WaterWaveSize", water.WaveSize)
	setProp(terrain, "WaterWaveSpeed", water.WaveSpeed)
	setProp(terrain, "WaterReflectance", water.Reflectance)
	setProp(terrain, "WaterTransparency", water.Transparency)
	setProp(terrain, "Decoration", T.Decoration)
	setProp(terrain, "GrassLength", T.GrassLength)
	local map = Workspace:FindFirstChild("Map")
	local fallback = map and T.Fallback and map:FindFirstChild(T.Fallback)
	if failed > 0 then
		warn(("[TerrainBuilder] %d de %d blocos do terreno falharam (o chão reserva fica)"):format(failed, #plan))
	elseif fallback then
		fallback:Destroy() -- o terreno ficou pronto: o chão reserva (só para o modo de edição) sai
	end
	print(("[TerrainBuilder] %d blocos em %d ms"):format(#plan, math.floor((os.clock() - started) * 1000 + 0.5)))
end

return TerrainBuilder
