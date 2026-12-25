--[[
	MalaHand (ModuleScript em StarterPlayer > StarterPlayerScripts): a mala trancada de quem a leva (Config.Malas), vista por todos, só desenho.
	O servidor escreve a mala no atributo Mala do personagem (Game/Carry), e de onde ela saiu no MalaFrom:
	  • ela salta de trás do balcão com um brilho e um tlim, dá uma volta no ar e vai para a mão ESQUERDA (a direita é a da arma). Se o corpo está numa
	    cena (o roubo), ela espera a cena soltar a mão; quem a ganhou lê o nome dela num aviso pequeno;
	  • na mão ela fica pendurada pela alça: sempre em pé, balançando com o passo;
	  • malote no chão com mala (o atributo Mala do MaloteDrop): ela fica do lado dele;
	  • a mala chegou em casa: pula da mão para dentro da porta.
	Menos movimento: sem voo nem balanço. Um efeito do dono em ReplicatedStorage/VFX/MalaPop entra na hora do salto.
	  MalaHand.Start(said)      said(mala): a mala desta pessoa chegou na mão dela
	  MalaHand.Home(mala)       a entrega: a que estava na mão voa para a casa
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local HomeLayout = require(Shared:WaitForChild("HomeLayout"))
local MalaActs = require(Shared:WaitForChild("MalaActs"))
local MalaPose = require(Shared:WaitForChild("MalaPose"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local FX = require(script.Parent:WaitForChild("FX"))
local MalaModel = require(script.Parent:WaitForChild("MalaModel"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local MalaHand = {}

local SIZE, TINY = 0.62, 0.2 -- o tamanho dela na mão (a da bancada é 1) e o de quando salta
local WAIT, POP, HOME = 4, 0.75, 0.6 -- s: até quanto ela espera a cena do roubo, o salto até a mão e o pulo para dentro de casa (e mais 1 s a cada 60 studs)
local FAR = 170 -- além disso ninguém vê
local AWAY = CFrame.new(0, 4000, 0)
local SPARKLE = "rbxasset://textures/particles/sparkles_main.dds"
local player = Players.LocalPlayer

type Held = { kind: string, rig: MalaModel.Rig, seen: number, begin: number?, from: Vector3?, landed: boolean, last: CFrame, shown: boolean }
type Loose = { rig: MalaModel.Rig, kind: string, from: CFrame, to: Vector3, begin: number, time: number }

local held: { [Model]: Held } = {}
local lying: { [Instance]: MalaModel.Rig } = {}
local flights: { Loose } = {}
local folder: Folder? = nil
local said: (string) -> () = function(_: string) end
local started = false

local function host(): Folder
	local old = folder
	if old and old.Parent then
		return old
	end
	local new = Instance.new("Folder")
	new.Name = "AvenidaMalaNaMao"
	new.Parent = Workspace
	folder = new
	return new
end

local function sparkle(at: Vector3, kind: string, count: number)
	if player:GetAttribute("LowGfx") ~= true and not UI.lessMotion() then
		local light = MalaModel.Color(MalaActs.Light[kind])
		FX.Puff(CFrame.new(at), {
			Texture = SPARKLE, Count = count, Life = 0.6, Speed = 7, Spread = 180, Size = { 0.5, 0.05 }, Alpha = 0, Color = { math.floor(light.R * 255), math.floor(light.G * 255), math.floor(light.B * 255) }, Glow = 1, Rise = -2, Drag = 4,
		})
	end
end

-- o punho da mão esquerda no mundo, com a mala em pé embaixo dele e de lado para quem anda; `swing` = quanto ela balança
local function grip(character: Model, still: boolean): CFrame?
	local hand, root = character:FindFirstChild("LeftHand") or character:FindFirstChild("Left Arm"), character:FindFirstChild("HumanoidRootPart")
	if not (hand and root and hand:IsA("BasePart") and root:IsA("BasePart")) then
		return nil
	end
	local palm = hand.CFrame * Vector3.new(0, if hand.Name == "LeftHand" then -0.1 else -hand.Size.Y / 2, 0)
	local look = root.CFrame.LookVector * Vector3.new(1, 0, 1)
	if look.Magnitude < 0.05 then
		look = Vector3.new(0, 0, -1)
	end
	local ahead = -root.CFrame:PointToObjectSpace(palm).Z -- a mão na frente do corpo: a mala fica um pouco para trás dela
	return CFrame.lookAt(palm, palm + look) * CFrame.Angles(0, math.pi / 2, 0) * CFrame.Angles(0, 0, if still then 0 else math.clamp(ahead * 0.22, -0.45, 0.45))
end

local function drop(character: Model)
	local one = held[character]
	if one then
		held[character] = nil
		MalaModel.Drop(one.rig)
	end
end

local function take(character: Model)
	local kind = character:GetAttribute("Mala")
	local one = held[character]
	if one and one.kind == kind then
		return
	end
	drop(character)
	if type(kind) == "string" and Config.Malas.Kinds[kind] then
		local rig = MalaModel.New("Mala" .. kind, host())
		if rig then
			held[character] = { kind = kind, rig = rig, seen = os.clock(), begin = nil, from = nil, landed = false, last = AWAY, shown = false }
		end
	end
end

local function carry(character: Model, one: Held, now: number, eye: Vector3, still: boolean)
	local at = grip(character, still)
	if not at or (at.Position - eye).Magnitude > FAR then
		if one.shown then
			one.shown = false
			MalaModel.Put(one.rig, AWAY)
		end
		return
	end
	local waited = now - one.seen
	if not one.begin and waited > WAIT + 1 then
		one.begin, one.landed = 0, true -- quem só chegou perto agora já a vê na mão
	elseif not one.begin then
		if BodyAnim.Taken(character) and waited < WAIT then
			return -- a cena do roubo está com as mãos dele
		end
		one.begin = now
		local from = character:GetAttribute("MalaFrom")
		one.from = if typeof(from) == "Vector3" and (from - at.Position).Magnitude < 30 then from + Vector3.new(0, 1, 0) else at.Position + at.RightVector * -3 + Vector3.new(0, 1, 0)
		if not FX.Template("MalaPop", CFrame.new(one.from :: Vector3)) then
			sparkle(one.from :: Vector3, one.kind, 14)
		end
		FX.Sound("Throw", one.from, 0.5, 1.2)
	end
	local u = if still then 1 else math.min(1, (now - one.begin :: number) / POP)
	local k = SIZE
	if u < 1 then
		local w = MalaPose.Smooth(u)
		local from = one.from :: Vector3
		at = CFrame.new(from:Lerp(at.Position, w) + Vector3.new(0, 2.6 * math.sin(math.pi * u), 0)) * at.Rotation * CFrame.Angles(0, (1 - w) * 2 * math.pi, 0)
		k = TINY + (SIZE - TINY) * math.min(1, u * 2.2)
	elseif not one.landed then
		one.landed = true
		sparkle(at.Position, one.kind, 9)
		FX.Sound("Glass_Pop", at.Position, 0.7, 1.5) -- o tlim
		FX.Sound("Grab_Raro", at.Position, 0.5, 1.3)
		if character == player.Character then
			said(one.kind)
		end
	end
	one.shown, one.last = true, at
	MalaModel.Put(one.rig, at * CFrame.new(0, -MalaPose.Grip[one.kind] * k, 0), nil, k)
end

local function step()
	local camera = Workspace.CurrentCamera
	if not camera or (next(held) == nil and #flights == 0) then
		return
	end
	local now, still = os.clock(), UI.lessMotion()
	for character, one in held do
		if character.Parent then
			carry(character, one, now, camera.CFrame.Position, still)
		else
			drop(character)
		end
	end
	for i = #flights, 1, -1 do
		local one = flights[i]
		local u = (now - one.begin) / one.time
		if u >= 1 then
			table.remove(flights, i)
			sparkle(one.to, one.kind, 8)
			MalaModel.Drop(one.rig)
		else
			local w = MalaPose.Smooth(u)
			MalaModel.Put(one.rig, CFrame.new(one.from.Position:Lerp(one.to, w) + Vector3.new(0, 3.2 * math.sin(math.pi * u), 0)) * one.from.Rotation * CFrame.Angles(0, 2 * math.pi * w, 0), nil, SIZE * (1 - 0.45 * w))
		end
	end
	MalaModel.Flush()
end

-- a do malote que caiu: em pé no chão, encostada nele
local function lay(bag: Instance)
	local kind = bag:GetAttribute("Mala")
	if lying[bag] or type(kind) ~= "string" or not Config.Malas.Kinds[kind] or not bag:IsA("Model") then
		return
	end
	local rig = MalaModel.New("Mala" .. kind, host())
	if rig then
		lying[bag] = rig
		local box, size = bag:GetBoundingBox()
		MalaModel.Put(rig, CFrame.new(box.Position.X, box.Position.Y - size.Y / 2, box.Position.Z) * CFrame.Angles(0, 0.5, 0) * CFrame.new(-size.X / 2 - 0.9, 0, 0), nil, SIZE)
		MalaModel.Flush()
	end
end

function MalaHand.Home(kind: string)
	local character = player.Character
	local one = if character then held[character] else nil
	local plots = Workspace:FindFirstChild("Plots")
	local from = if one and one.shown then one.last else nil
	if UI.lessMotion() or not (from and plots) then
		return
	end
	for _, plot in plots:GetChildren() do
		local base = plot:FindFirstChild("Anchors")
		if plot:GetAttribute("Owner") == player.UserId and base and base:IsA("BasePart") then
			local door = base.CFrame * Vector3.new(0, 3.5, HomeLayout.DoorZ)
			local rig = MalaModel.New("Mala" .. kind, host())
			if rig then
				table.insert(flights, { rig = rig, kind = kind, from = from, to = door, begin = os.clock(), time = HOME + (door - from.Position).Magnitude / 60 })
			end
			return
		end
	end
end

function MalaHand.Start(onSaid: ((string) -> ())?)
	if started then
		return
	end
	started = true
	said = onSaid or said
	local function watch(character: Model)
		character:GetAttributeChangedSignal("Mala"):Connect(function()
			task.defer(take, character) -- o MalaFrom vem logo depois
		end)
		take(character)
	end
	local function join(who: Player)
		who.CharacterAdded:Connect(watch)
		who.CharacterRemoving:Connect(drop)
		if who.Character then
			watch(who.Character)
		end
	end
	Players.PlayerAdded:Connect(join)
	for _, who in Players:GetPlayers() do
		join(who)
	end
	task.spawn(function()
		local drops = Workspace:WaitForChild("Drops", 60)
		if drops then
			drops.ChildAdded:Connect(lay)
			drops.ChildRemoved:Connect(function(bag)
				MalaModel.Drop(lying[bag])
				lying[bag] = nil
			end)
			for _, bag in drops:GetChildren() do
				lay(bag)
			end
		end
	end)
	local warned = false
	RunService.PreRender:Connect(function()
		local ok, err = pcall(step)
		if not ok and not warned then
			warned = true
			warn("[MalaHand]", err)
		end
	end)
end

return MalaHand
