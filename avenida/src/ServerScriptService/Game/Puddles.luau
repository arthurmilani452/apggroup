--[[
	Puddles (ModuleScript em ServerScriptService > Game): as poças da Cidade Neon em que o policial escorrega (Config.Puddles; as contas no
	Shared/PuddleRules). O gerador (builder/neon_chao.py) põe as peças PocaNeon em Workspace.Map.NeonChao: a folha da água deitada no chão, com
	o atributo Water (os meios-eixos da água no X e no Z da peça). Nada de lugar escrito aqui: se o mapa mudar, a poça vai junto.
	- A cada TICK, quem está atrás de alguém (os atributos Chasing e Target do policial) e passa pela água cai pelo tempo da casca de banana
	  (Police.Slip): ele continua atrás da mesma pessoa quando levanta. Em patrulha ele anda pela água sem cair.
	- Cada poça derruba um e espirra toda a água: descansa Rest s (o atributo Dry da peça, no relógio do servidor, que a tela usa para encher
	  ela de novo). No máximo PerChase tombos na mesma perseguição, somando todos os policiais atrás daquela pessoa.
	- O tombo vai para todos: Event "Puddle" { Model, At, Seconds } (StarterPlayerScripts/PuddleFX). A pessoa só espirra água: isso é da tela.
	  Puddles.Make(deps)   o miolo, sem serviços do Roblox (testado no Lune com um mundo falso)
	  Puddles.Read(part)   uma peça PocaNeon vira { Id, Water, Y } (nil se ela não tem o tamanho da água)
	  Puddles.Step(now)    um passo (as conferências também chamam)
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local PuddleRules = require(ReplicatedStorage.Shared.PuddleRules)
local Registry = require(script.Parent.Registry)

local Puddles = {}

local P = Config.Puddles
local TICK = 0.1
local JUMP = 20 -- (studs) mais que isto entre dois passos é teleporte (voltou ao posto), não corrida

export type Pool = { Id: any, Water: PuddleRules.Water, Y: number, Ready: number? }

function Puddles.Read(part: any): Pool?
	local half = part:GetAttribute("Water")
	if half == nil or not (half.X > 0 and half.Z > 0) then
		return nil
	end
	local at, right = part.Position, part.CFrame.RightVector
	return { Id = part, Water = PuddleRules.Water(at.X, at.Z, right.X, right.Z, half.X, half.Z), Y = at.Y }
end

-- deps: Bodies() = a lista do Police.Bodies; Prey(model) = o UserId de quem ele persegue (nil = ninguém); Fell(pool, model) = caiu
function Puddles.Make(deps: any): any
	local pools: { Pool } = {}
	local book: PuddleRules.Book = {}
	local last: { [any]: any } = setmetatable({}, { __mode = "k" }) :: any -- o ponto de cada policial no passo de antes
	local sys = {}

	function sys.Add(pool: Pool)
		table.insert(pools, pool)
	end

	local function poolUnder(from: any, at: any, now: number): Pool?
		for _, pool in pools do
			if now >= (pool.Ready or 0) and math.abs(at.Y - pool.Y) < P.Height and PuddleRules.Crossed(pool.Water, from.X, from.Z, at.X, at.Z, P.Grip) then
				return pool
			end
		end
		return nil
	end

	function sys.Step(now: number)
		local bodies = deps.Bodies()
		local chased = {}
		for _, body in bodies do
			local prey = deps.Prey(body.Model)
			if prey ~= nil then
				chased[prey] = true
			end
		end
		PuddleRules.Track(book, chased, now)
		for _, body in bodies do
			local at = body.Root.Position
			local from = last[body.Model] or at
			last[body.Model] = at
			local prey = deps.Prey(body.Model)
			if prey == nil or body.Down or not PuddleRules.MayFall(book, prey) then
				continue
			end
			if math.abs(at.X - from.X) + math.abs(at.Z - from.Z) > JUMP then
				from = at
			end
			local pool = poolUnder(from, at, now)
			if pool and body.System.Slip(body.Model, P.Slip) then
				pool.Ready = now + P.Rest
				PuddleRules.Fell(book, prey)
				deps.Fell(pool, body.Model)
			end
		end
	end

	return sys
end

local system = Puddles.Make({
	Bodies = function()
		local police = Registry.Police
		return if police and police.Bodies then police.Bodies() else {}
	end,
	Prey = function(model: Model): number?
		-- no meio do bote ele está no ar: cai do jeito dele
		if model:GetAttribute("Chasing") ~= true or model:GetAttribute("Act") == "Fly" then
			return nil
		end
		return model:GetAttribute("Target") :: any
	end,
	Fell = function(pool: Pool, model: Model)
		local part = pool.Id :: BasePart
		part:SetAttribute("Dry", Workspace:GetServerTimeNow())
		if Registry.Remotes then
			local root = model:FindFirstChild("HumanoidRootPart") :: BasePart?
			local at = if root then root.Position else part.Position
			Registry.Remotes.Event:FireAllClients("Puddle", { Model = model, At = Vector3.new(at.X, pool.Y, at.Z), Seconds = P.Slip })
		end
	end,
})

Puddles.Step = system.Step

function Puddles.Init()
	local map = Workspace:FindFirstChild("Map")
	local home = map and map:FindFirstChild("NeonChao")
	local found = 0
	for _, part in if home then home:GetChildren() else {} do
		if part.Name == "PocaNeon" and part:IsA("BasePart") then
			local pool = Puddles.Read(part)
			if pool then
				system.Add(pool)
				found += 1
			end
		end
	end
	if found == 0 then
		return -- mapa sem as poças: nada a conferir
	end
	task.spawn(function()
		while true do
			task.wait(TICK)
			local ok, err = pcall(system.Step, os.clock())
			if not ok then
				warn("[Puddles] erro no laço:", err)
			end
		end
	end)
end

return Puddles
