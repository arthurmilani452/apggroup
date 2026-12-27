--[[
	HomeKeeper (ModuleScript em StarterPlayer > StarterPlayerScripts): o segurança da casa vivo no salão em que a pessoa está (Config.HomeGuards.Guard).
	Quem manda nele é o servidor (Game/Guards): onde está, quem persegue e quando bate. Aqui é só o corpo, pela conta do Shared/KeeperActs:
	  no posto     cada um do seu jeito (o porteiro cochila e solta uns Z, a vovó bate o chinelo na mão...)
	  Awake        viu o ladrão: um "!" e o pulo de susto; daí em diante quem anima é o Roblox (correr) e o golpe da arma dele (HomeKeeper.Swing)
	Só existe um segurança por salão, e só o do salão desta tela é desenhado: longe dele isto não custa nada.
	  • HomeKeeper.Start()              liga
	  • HomeKeeper.Step()               um quadro
	  • HomeKeeper.Swing(model) -> nome? o clipe do golpe dele (o FX toca quando o servidor avisa que ele acertou)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local KeeperActs = require(Shared:WaitForChild("KeeperActs"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local FX = require(script.Parent:WaitForChild("FX"))
local GuardLife = require(script.Parent:WaitForChild("GuardLife"))
local Mood = require(script.Parent:WaitForChild("Mood"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))

local player = Players.LocalPlayer
local G = Config.HomeGuards.Guard
local HomeKeeper = {}

type Keeper = { Model: Model, Kind: string, Head: BasePart, T0: number, Loop: number, Said: number, Woke: number?, Gloat: number?, Posed: boolean }

local keeper: Keeper? = nil
local turn = 0 -- qual golpe vem agora (cada arma tem mais de um)
local started = false

local SAY = {
	Z = function(k: Keeper)
		SceneKit.Bubble(k.Head.Position + Vector3.new(0.5, 0.9, 0), "cao_zzz", G.Zzz, 1)
	end,
	Slap = function(k: Keeper)
		FX.Sound("Hit_Chinelo", k.Head.Position, 0.22, 1.25)
	end,
	Clink = function(k: Keeper)
		FX.Sound("Hit_PeDeCabra", k.Head.Position, 0.14, 1.5)
	end,
}

local function find(index: number): Keeper?
	local folder = Workspace:FindFirstChild("Guards")
	for _, model in if folder then folder:GetChildren() else {} do
		if model:GetAttribute("HomeGuard") == index and model:IsA("Model") then
			local head, kind = model:FindFirstChild("Head"), model:GetAttribute("Kind")
			if head and head:IsA("BasePart") and type(kind) == "string" then
				return { Model = model, Kind = kind, Head = head, T0 = os.clock(), Loop = 0, Said = 0, Woke = nil, Gloat = nil, Posed = false }
			end
		end
	end
	return nil
end

local function pose(k: Keeper, acts: KeeperActs.Pose?, weight: number)
	if not acts then
		if k.Posed then
			k.Posed = false
			BodyAnim.Pose(k.Model, nil)
		end
		return
	end
	local joints: { [string]: CFrame } = {}
	for name, v in acts do
		local turned = CFrame.Angles(math.rad(v[1]), math.rad(v[2]), math.rad(v[3]))
		joints[name] = if v[4] then CFrame.new(v[4], v[5] or 0, v[6] or 0) * turned else turned
	end
	k.Posed = true
	BodyAnim.Pose(k.Model, joints, weight)
end

function HomeKeeper.Step()
	local index = player:GetAttribute("HomeIn")
	local k = keeper
	if k and (not k.Model.Parent or k.Model:GetAttribute("HomeGuard") ~= index) then
		pose(k, nil, 0)
		k = nil
		keeper = nil
	end
	if not k then
		if type(index) ~= "number" then
			return
		end
		k = find(index)
		keeper = k
		if not k then
			return
		end
	end
	local now = os.clock()
	local own, idle = GuardLife.Idle(k.Model) -- o feito no Blender se mexe sozinho: daqui só saem o "!" e, no tempo da mania dele, o Z e os barulhos
	if k.Model:GetAttribute("Knocked") == true or SceneKit.Still() then
		pose(k, nil, 0)
		return
	end
	if k.Model:GetAttribute("Gloat") == true then -- acabou de derrubar alguém
		k.Gloat = k.Gloat or now
		if own then
			return
		end
		pose(k, KeeperActs.Loom(k.Kind, now - (k.Gloat :: number)))
		return
	end
	k.Gloat = nil
	if k.Model:GetAttribute("Awake") == true then
		if not k.Woke then
			k.Woke = now
			Mood.Pop("Susto", k.Head, 1.6, true, true)
			FX.Sound("Slip", k.Head.Position, 0.3, 1.5)
		end
		local t = now - (k.Woke :: number)
		if t < KeeperActs.WakeTime and not own then
			pose(k, KeeperActs.Wake(k.Kind, t))
		else
			pose(k, nil, 0)
		end
		return
	end
	if k.Woke then -- voltou para o posto
		k.Woke, k.T0, k.Loop, k.Said = nil, now, 0, 0
	end
	local root = k.Head.Parent:FindFirstChild("HumanoidRootPart") :: BasePart?
	if k.Model:GetAttribute("Arrive") == true or k.Model:GetAttribute("Chasing") == true or (root and Vector3.new(root.AssemblyLinearVelocity.X, 0, root.AssemblyLinearVelocity.Z).Magnitude > G.Still) then
		pose(k, nil, 0) -- ainda andando de volta (ou chegando pela porta)
		k.T0 = now
		return
	end
	if own and not idle then
		k.Loop = -1
		return
	end
	local t = idle or now - k.T0
	local loop = KeeperActs.Loop[k.Kind] or 6
	local round = math.floor(t / loop)
	if round ~= k.Loop then
		k.Loop, k.Said = round, 0
	end
	local beats = KeeperActs.Beats[k.Kind] or {}
	while beats[k.Said + 1] and t % loop >= beats[k.Said + 1][1] do
		k.Said += 1
		SAY[beats[k.Said][2]](k)
	end
	if not own then
		pose(k, KeeperActs.Idle(k.Kind, t), math.min(1, t / 0.35))
	end
end

-- o golpe da arma dele; o feito no Blender tem os seus (GuardLife)
function HomeKeeper.Swing(model: Model): string?
	if GuardLife.Idle(model) then
		return nil
	end
	local kind = model:GetAttribute("Kind")
	for _, level in G.Levels do
		if level.Kind == kind then
			turn += 1
			return level.Swing .. string.char(65 + turn % 3) -- A, B ou C: um golpe diferente por vez
		end
	end
	return nil
end

function HomeKeeper.Start()
	if started or not Config.HomeGuards.On then
		return
	end
	started = true
	FX.GuardSwing = HomeKeeper.Swing
	RunService.PreRender:Connect(HomeKeeper.Step)
end

return HomeKeeper
