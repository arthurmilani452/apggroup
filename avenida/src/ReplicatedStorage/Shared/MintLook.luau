--[[
	MintLook (ModuleScript em ReplicatedStorage > Shared)
	Regras puras da cara da máquina de dinheiro da base. Sem serviços do Roblox: testadas no Lune (tests/mint_look_spec).
	Config.PlotLook.Mint.Stages = os 15 modelos (art/blender/Maquinas.py; Maquina<n>): o 1 a 10 são os níveis da máquina (profile.Farm), do 11
	em diante são visuais extras, que abrem com entregas feitas (Delivered). Quem já abriu um pode usar: a escolha fica em profile.MintLook
	(0 = segue o nível). É só a cara: a renda e o preço continuam do nível (Formulas).

	  MintLook.Stage(farm, look?, delivered?): number     qual das máquinas a base mostra (a escolhida, se já abriu; senão a do nível)
	  MintLook.Model(stage): string                       o nome do modelo
	  MintLook.Unlocked(stage, farm, delivered): boolean  já dá para usar?
	  MintLook.Need(stage): (string, number)              o que falta para abrir: "Level" (nível da máquina) ou "Delivered" (entregas)
	  MintLook.Next(farm): number?                        a máquina do próximo nível (nil no último)
	  MintLook.Every(farm): number                        de quantos em quantos segundos sai uma nota (mais rápido a cada nível)
	  MintLook.Fly(stage, u): (x, y, z)                   onde está a nota em u (0 = na boca, 1 = no monte), no frame da máquina
]]

local Config = require(script.Parent.Config)

local MintLook = {}

local STAGES = Config.PlotLook.Mint.Stages
local FX = Config.FX.Mint
local LEVELS = 10 -- as dez primeiras máquinas são as dos dez primeiros níveis da base; daí em diante fica a última (ou um visual)

local function whole(v: any, low: number, high: number): number
	if type(v) ~= "number" or v ~= v then
		return low
	end
	return math.clamp(math.floor(v), low, high)
end

function MintLook.Need(stage: number): (string, number)
	local row = STAGES[stage]
	if row and row.Delivered then
		return "Delivered", row.Delivered
	end
	return "Level", stage
end

function MintLook.Unlocked(stage: number, farm: number, delivered: number?): boolean
	if type(stage) ~= "number" or STAGES[stage] == nil then
		return false
	end
	local kind, need = MintLook.Need(stage)
	return (if kind == "Level" then whole(farm, 1, LEVELS) else whole(delivered, 0, math.huge)) >= need
end

function MintLook.Stage(farm: number, look: number?, delivered: number?): number
	if type(look) == "number" and MintLook.Unlocked(look, farm, delivered) then
		return look
	end
	return whole(farm, 1, LEVELS)
end

function MintLook.Model(stage: number): string
	return "Maquina" .. whole(stage, 1, #STAGES)
end

function MintLook.Next(farm: number): number?
	local level = whole(farm, 1, LEVELS)
	return if level < LEVELS then level + 1 else nil
end

function MintLook.Every(farm: number): number
	local k = (whole(farm, 1, LEVELS) - 1) / (LEVELS - 1)
	return FX.Every[1] + (FX.Every[2] - FX.Every[1]) * k
end

-- sai reto pela boca (Push studs) e cai em arco no monte
function MintLook.Fly(stage: number, u: number): (number, number, number)
	local row = STAGES[stage]
	local slot, out, pile = row.Slot, row.Out, row.Pile
	local long = math.sqrt(out[1] ^ 2 + out[2] ^ 2 + out[3] ^ 2)
	local px, py, pz = slot[1] + out[1] / long * FX.Push, slot[2] + out[2] / long * FX.Push, slot[3] + out[3] / long * FX.Push
	local s = math.clamp(u, 0, 1)
	if s < FX.PushPart then
		local k = s / FX.PushPart
		return slot[1] + (px - slot[1]) * k, slot[2] + (py - slot[2]) * k, slot[3] + (pz - slot[3]) * k
	end
	local k = (s - FX.PushPart) / (1 - FX.PushPart)
	local top = math.max(py, FX.PileTop) + FX.Rise
	local mx, mz = px + (pile[1] - px) * 0.45, pz + (pile[2] - pz) * 0.45
	local a, b, c = (1 - k) ^ 2, 2 * k * (1 - k), k * k
	return a * px + b * mx + c * pile[1], a * py + b * top + c * FX.PileTop, a * pz + b * mz + c * pile[2]
end

return MintLook
