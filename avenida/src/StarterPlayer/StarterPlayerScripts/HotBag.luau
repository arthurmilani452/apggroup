--[[
	HotBag (ModuleScript em StarterPlayer > StarterPlayerScripts): o fogo da MÃO QUENTE no saco das costas, só na tela, para todo mundo que está à vista. O servidor põe o
	degrau no atributo Hot do personagem (Game/Haul, pelo Carry); quem chama é o BagLife, que já cuida do saco: longe, escondido ou com o saco no chão, ele some junto.
	Chamas redondas de desenho animado (o modelo FogoSaco do Blender ou, sem ele, três ovinhos de cor), sem Neon e sem luz. Contas: Shared/HotFire.
	  HotBag.Light(modelo, corpo, junta, seat, degrau, leve) -> Fire, { peças }?   junta = o quadro da BagJoint visto do corpo do saco; leve = gráficos leves: só a maior
	  HotBag.Step(fire, t, passo, parado)                    um quadro; parado = "menos movimento"
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local HotFire = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("HotFire"))
local FX = require(script.Parent:WaitForChild("FX"))

local HotBag = {}

type Flame = { weld: Weld, at: CFrame, up: CFrame }
export type Fire = { flames: { Flame }, seed: number, still: boolean? }

local COLORS = { { 232, 62, 30 }, { 255, 138, 31 }, { 255, 212, 64 } }
local EGGS = { { 0.5, 1, 0.4, 0, -0.04 }, { 0.38, 0.68, 0.32, -0.16, 0.07 }, { 0.26, 0.4, 0.26, -0.28, 0.16 } } -- sem o modelo: largura, altura, fundo, e o meio dele (para cima e para a frente)

-- uma chama de 1 stud, com o meio na origem: o modelo ou os três ovinhos
local function build(): Model
	local made = FX.Prop("FogoSaco")
	if made then
		return made
	end
	local model = Instance.new("Model")
	for i, egg in EGGS do
		local part = FX.Block(model, Vector3.new(egg[1], egg[2], egg[3]), COLORS[i])
		local round = Instance.new("SpecialMesh")
		round.MeshType = Enum.MeshType.Sphere
		round.Parent = part
		part.CFrame = CFrame.new(0, egg[4], egg[5])
	end
	return model
end

function HotBag.Light(model: Instance, body: BasePart, joint: CFrame, seat: any, step: number, low: boolean): (Fire?, { BasePart })
	local fire: Fire = { flames = {}, seed = math.random() * 9 }
	local all: { BasePart } = {}
	for i, flame in HotFire.Flames(step, seat.Size * seat.Tall, seat.Kind == "Item") do
		if low and i > 1 then
			break
		end
		local prop = build()
		local size = prop:GetExtentsSize()
		if size.Y <= 0 then
			prop:Destroy()
			break
		end
		prop:ScaleTo(prop:GetScale() * flame.Tall / size.Y)
		local at, up = joint * flame.At, CFrame.new(0, flame.Tall / 2, 0)
		prop:PivotTo(body.CFrame * at * up)
		local first: BasePart? = nil
		for _, d in prop:GetDescendants() do
			if d:IsA("BasePart") then
				d.Anchored, d.Massless, d.CanCollide, d.CanTouch, d.CanQuery, d.CastShadow = false, true, false, false, false, false
				d.Name = "Fogo"
				if first then
					local tie = Instance.new("WeldConstraint")
					tie.Part0, tie.Part1, tie.Parent = first, d, d
				else
					first = d
				end
				table.insert(all, d)
			end
		end
		local root = first
		if not root then
			prop:Destroy()
			break
		end
		-- a peça-mãe é presa pelo pé da chama: é ele que o balanço gira
		local weld = Instance.new("Weld")
		weld.Part0, weld.Part1 = body, root
		weld.C0 = at * up
		weld.C1 = root.CFrame:ToObjectSpace(body.CFrame * at * up)
		weld.Parent = root
		prop.Name = "MaoQuente"
		prop.Parent = model
		table.insert(fire.flames, { weld = weld, at = at, up = up })
	end
	return if #fire.flames > 0 then fire else nil, all
end

function HotBag.Step(fire: Fire, t: number, pace: number, still: boolean)
	if still and fire.still then
		return -- já está parada no lugar
	end
	fire.still = still
	for i, flame in fire.flames do
		flame.weld.C0 = if still then flame.at * flame.up else flame.at * HotFire.Sway(i, t, fire.seed, pace) * flame.up
	end
end

return HotBag
