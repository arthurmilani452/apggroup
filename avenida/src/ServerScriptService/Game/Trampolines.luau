--[[
	Trampolines: os trampolins do mapa (fase 3, Task 14).
	- O gerador põe em cada trampolim uma peça fantasma Bounce em cima da lona (CanTouch ligado, sem colisão, atributo
	  Trampoline = true). Init liga o Touched de cada uma; quem encosta é lançado (Launch).
	- Launch(player, pad) confere o intervalo (Config.Trampoline.Cooldown) e se o jogador está em cima da peça, e põe a
	  velocidade para cima de quem sobe exatamente a altura: v = raiz(2 g h), h = Config.Trampoline.Height (ou
	  CarryHeight com malote: só um pulinho, não dá para fugir por cima do muro com o dinheiro).
	- Efeitos pelo Remotes.Effect: "Bounce" para todos (a lona afunda, estrelinhas, som) e "Flip" só para quem pulou
	  (cambalhota). Quem toca é o FX da tela.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local Formulas = require(ReplicatedStorage.Shared.Formulas)
local Registry = require(script.Parent.Registry)

local Trampolines = {}

local lastLaunch: { [any]: number } = {}
local hooked: { [Instance]: boolean } = {}

local function rootOf(player: any): BasePart?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") then
		return root
	end
	return nil
end

-- o raio da peça Bounce: cilindro em pé (o diâmetro está em Y e Z), ou o menor lado em X e Z
local function radiusOf(pad: BasePart): number
	if pad:IsA("Part") and pad.Shape == Enum.PartType.Cylinder then
		return math.min(pad.Size.Y, pad.Size.Z) / 2
	end
	return math.min(pad.Size.X, pad.Size.Z) / 2
end

local function isPad(pad: any): boolean
	return typeof(pad) == "Instance" and pad:IsA("BasePart") and pad:GetAttribute("Trampoline") == true
end

-- Lança o jogador. Devolve a velocidade para cima, ou nil e o motivo ("pad", "character", "cooldown", "position").
function Trampolines.Launch(player: any, pad: any): (number?, string?)
	if not isPad(pad) then
		return nil, "pad"
	end
	local root = rootOf(player)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not root or not root.Parent or not humanoid or humanoid.Health <= 0 then
		return nil, "character"
	end
	local cfg = Config.Trampoline
	local now = os.clock()
	local last = lastLaunch[player]
	if last and now - last < cfg.Cooldown then
		return nil, "cooldown"
	end
	-- em cima: dentro do raio da peça e entre o centro e Reach acima dele (quem passa do lado ou por baixo não vale)
	local rel = root.Position - pad.Position
	local dy = rel.Y
	if math.sqrt(rel.X * rel.X + rel.Z * rel.Z) > radiusOf(pad) + 1 or dy < 0 or dy > cfg.Reach then
		return nil, "position"
	end
	lastLaunch[player] = now
	local carrying = Registry.Carry ~= nil and Registry.Carry.IsCarrying(player) == true
	local speed = Formulas.BounceSpeed(Formulas.BounceHeight(carrying), Workspace.Gravity)
	local v = root.AssemblyLinearVelocity
	root.AssemblyLinearVelocity = Vector3.new(v.X, speed, v.Z)
	local remotes = Registry.Remotes
	if remotes then
		remotes.Effect:FireAllClients("Bounce", pad, { carrying = carrying })
		if typeof(player) == "Instance" and player:IsA("Player") then
			remotes.Effect:FireClient(player, "Flip", pad, { carrying = carrying })
		end
	end
	return speed, nil
end

local function onTouched(pad: BasePart, hit: BasePart)
	local character = hit:FindFirstAncestorOfClass("Model")
	local player = character and Players:GetPlayerFromCharacter(character)
	if player then
		Trampolines.Launch(player, pad)
	end
end

local function hook(pad: Instance)
	if hooked[pad] or not isPad(pad) then
		return
	end
	hooked[pad] = true
	local part = pad :: BasePart
	part.Touched:Connect(function(hit: BasePart)
		onTouched(part, hit)
	end)
end

function Trampolines.Init()
	for _, d in Workspace:GetDescendants() do
		hook(d)
	end
	Workspace.DescendantAdded:Connect(hook)
	Players.PlayerRemoving:Connect(function(player: Player)
		lastLaunch[player] = nil
	end)
end

return Trampolines
