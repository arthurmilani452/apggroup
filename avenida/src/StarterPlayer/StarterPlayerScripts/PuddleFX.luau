--[[
	PuddleFX (ModuleScript em StarterPlayer > StarterPlayerScripts): as poças da Cidade Neon na tela (Config.Puddles, Shared/PuddleRules). Quem
	decide o tombo é o servidor (Game/Puddles); aqui só se desenha:
	  • quem corre por dentro da água espirra (FX.Play "PuddleStep"), um pé de cada vez: as pessoas e os policiais;
	  • Event "Puddle" { Model, At, Seconds }: o policial escorregou. Os pés voam, ele bate de costas e a poça inteira espirra ("PuddleSplash");
	  • a poça que espirrou encolhe e volta a encher em Rest s (o atributo Dry da peça PocaNeon, no relógio do servidor: vale para quem
	    entrou no meio).
	  PuddleFX.Start()
	  PuddleFX.On(data)        o aviso do tombo (as conferências também chamam)
	  PuddleFX.Step(now, dt)   um passo de quem espirra
	Só o que está perto da câmera (Far). Os desenhos são do FX (handlers.PuddleSplash): lá valem os "gráficos baixos" (sem gotas) e o "menos
	movimento" (só o anel na água). Sem as poças no mapa, nada roda.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local PuddleRules = require(Shared:WaitForChild("PuddleRules"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local FX = require(script.Parent:WaitForChild("FX"))

local PuddleFX = {}

local P = Config.Puddles
local TICK = 0.1
local JUMP = 20 -- (studs) mais que isto entre dois passos é teleporte
local LAND = 0.4 -- (s) no clipe Slip, quando as costas batem no chão
local FOOT = 0.7 -- (studs) quanto cada pé fica para o lado

type Look = { label: ImageLabel, size: UDim2, at: UDim2, alpha: number }
type Pool = { part: BasePart, water: PuddleRules.Water, looks: { Look } }

local localPlayer = Players.LocalPlayer
local pools: { Pool } = {}
local last: { [Model]: Vector3 } = {}
local nextAt: { [Model]: number } = {}
local left: { [Model]: boolean } = {} -- o pé da vez

-- quanto do oval ainda tem água: 1 = cheia, Empty = acabou de espirrar
local function wet(level: number): number
	return P.Empty + (1 - P.Empty) * level
end

local function levelOf(part: BasePart): number
	return PuddleRules.Level(part:GetAttribute("Dry"), Workspace:GetServerTimeNow())
end

local function near(at: Vector3): boolean
	local camera = Workspace.CurrentCamera
	return camera ~= nil and (camera.CFrame.Position - at).Magnitude <= P.Far
end

---------------------------------------------------------------------
-- A poça que encolhe e enche
---------------------------------------------------------------------

-- a imagem com `level` da água (0 a 1): encolhe para o meio e clareia
local function goal(look: Look, level: number): { [string]: any }
	local k = wet(level)
	local x, y = look.at.X.Scale + look.size.X.Scale / 2, look.at.Y.Scale + look.size.Y.Scale / 2
	local w, h = look.size.X.Scale * k, look.size.Y.Scale * k
	return {
		Size = UDim2.fromScale(w, h),
		Position = UDim2.fromScale(0.5 + (x - 0.5) * k - w / 2, 0.5 + (y - 0.5) * k - h / 2),
		ImageTransparency = 1 - (1 - look.alpha) * (0.55 + 0.45 * level),
	}
end

local function refill(pool: Pool)
	local level = levelOf(pool.part)
	if #pool.looks == 0 then -- as imagens são lidas no primeiro tombo, ainda inteiras
		for _, d in pool.part:GetDescendants() do
			if d:IsA("ImageLabel") then
				table.insert(pool.looks, { label = d, size = d.Size, at = d.Position, alpha = d.ImageTransparency })
			end
		end
	end
	for _, look in pool.looks do
		local label = look.label
		if level < 0.02 then -- espirrou agora: esvazia quando ele bate no chão
			TweenService:Create(label, TweenInfo.new(0.25, Enum.EasingStyle.Quad, Enum.EasingDirection.Out, 0, false, LAND), goal(look, 0)):Play()
			task.delay(LAND + 0.3, function()
				local rest = P.Rest - LAND - 0.3
				TweenService:Create(label, TweenInfo.new(rest, Enum.EasingStyle.Linear), goal(look, 1)):Play()
			end)
		else
			for key, value in goal(look, level) do
				(label :: any)[key] = value
			end
			if level < 1 then
				TweenService:Create(label, TweenInfo.new(P.Rest * (1 - level), Enum.EasingStyle.Linear), goal(look, 1)):Play()
			end
		end
	end
end

local function addPool(part: BasePart)
	local half = part:GetAttribute("Water")
	if typeof(half) ~= "Vector3" or half.X <= 0 or half.Z <= 0 then
		return
	end
	local right = part.CFrame.RightVector
	local pool: Pool = { part = part, water = PuddleRules.Water(part.Position.X, part.Position.Z, right.X, right.Z, half.X, half.Z), looks = {} }
	table.insert(pools, pool)
	part:GetAttributeChangedSignal("Dry"):Connect(function()
		refill(pool)
	end)
	if part:GetAttribute("Dry") ~= nil then
		refill(pool)
	end
end

---------------------------------------------------------------------
-- Quem corre por dentro
---------------------------------------------------------------------

local function runners(): { Model }
	local list = {}
	for _, player in Players:GetPlayers() do
		if player.Character then
			table.insert(list, player.Character)
		end
	end
	local police = Workspace:FindFirstChild("Police")
	for _, model in if police then police:GetChildren() else {} do
		if model:IsA("Model") and model:GetAttribute("IsPolice") == true then
			table.insert(list, model)
		end
	end
	return list
end

function PuddleFX.Step(now: number, dt: number)
	local close: { Pool } = {}
	for _, pool in pools do
		if near(pool.part.Position) then
			table.insert(close, pool)
		end
	end
	if #close == 0 or localPlayer:GetAttribute("LowGfx") == true then
		table.clear(last)
		return
	end
	local seen: { [Model]: Vector3 } = {}
	for _, model in runners() do
		local root = model:FindFirstChild("HumanoidRootPart")
		if not root or not root:IsA("BasePart") then
			continue
		end
		local at, from = root.Position, last[model]
		seen[model] = at
		if not from or now < (nextAt[model] or 0) then
			continue
		end
		local move = Vector3.new(at.X - from.X, 0, at.Z - from.Z)
		if move.Magnitude < P.Run * dt or move.Magnitude > JUMP then
			continue
		end
		for _, pool in close do
			local y = pool.part.Position.Y
			if math.abs(at.Y - y) < P.Height and PuddleRules.Inside(pool.water, at.X, at.Z, wet(levelOf(pool.part))) then
				local way = move.Unit
				local side = if left[model] then -FOOT else FOOT
				left[model] = not left[model]
				nextAt[model] = now + P.Every
				FX.Play("PuddleStep", Vector3.new(at.X - way.Z * side, y, at.Z + way.X * side))
				break
			end
		end
	end
	last = seen
	for model in nextAt do
		if not seen[model] then
			nextAt[model], left[model] = nil, nil
		end
	end
end

---------------------------------------------------------------------
-- O tombo
---------------------------------------------------------------------

function PuddleFX.On(data: any)
	if type(data) ~= "table" or typeof(data.At) ~= "Vector3" or not near(data.At) then
		return
	end
	local at: Vector3 = data.At
	local seconds = math.clamp(tonumber(data.Seconds) or P.Slip, 0.5, 10)
	local model = data.Model
	if typeof(model) == "Instance" and model:IsA("Model") and model.Parent then
		nextAt[model] = os.clock() + seconds
		BodyAnim.Play(model, "Slip", { seconds = seconds })
		FX.Play("Dizzy", model, { seconds = seconds, body = false }) -- as estrelinhas em volta da cabeça
	end
	FX.Sound("Slip", at)
	FX.Play("PuddleStep", at)
	task.delay(LAND, FX.Play, "PuddleSplash", at)
end

function PuddleFX.Start()
	local remotes = ReplicatedStorage:WaitForChild("Remotes")
	remotes:WaitForChild("Event").OnClientEvent:Connect(function(kind: any, data: any)
		if kind == "Puddle" then
			PuddleFX.On(data)
		end
	end)
	local map = Workspace:WaitForChild("Map", 30)
	local home = map and map:WaitForChild("NeonChao", 30)
	if not home then
		return
	end
	local function look(part: Instance)
		if part.Name == "PocaNeon" and part:IsA("BasePart") then
			addPool(part)
		end
	end
	home.ChildAdded:Connect(look) -- num celular lento o mapa ainda está chegando
	for _, part in home:GetChildren() do
		look(part)
	end
	local warned = false
	while true do
		local dt = task.wait(TICK)
		local ok, err = pcall(PuddleFX.Step, os.clock(), dt)
		if not ok and not warned then
			warned = true
			warn("[PuddleFX]", err)
		end
	end
end

return PuddleFX
