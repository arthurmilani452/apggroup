--[[
	Crowd (ModuleScript em StarterPlayer > StarterPlayerScripts): o povo reage ao alarme de uma loja. O atendente pula atrás do balcão de mãos para o
	alto, tremendo; quem passa na calçada foge gritando a fala dele; o cachorro de quem passeia pula latindo. Só nesta tela, com os bonecos que já
	existem (os do Pedestrians e do Critters), e tudo some sozinho. Os tamanhos e tempos são do Config.Crowd; as contas, do Shared/CrowdRules.
	  Crowd.Start()        escuta o Remotes.Effect "Siren" (o Scenes chama)
	  Crowd.Alarm(peça)    o alarme daquela loja tocou (a peça Alarm dela)
	  Crowd.Clerk(loja)    só o atendente: true se ele achou lugar
	  Crowd.Say(fala, onde)  um balão que segue onde() (nil = acabou): true se apareceu (só um de cada vez)
	A cena de roubo da Pastelaria continua igual: lá não aparece atendente nenhum, e o pasteleiro só corre de braço para cima depois da cena.
	Os movimentos são clipes do corpo (HandsUp e Panic): o ID do dono no Config.Animations entra no lugar.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local Rules = require(Shared:WaitForChild("CrowdRules"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local Cutscenes = require(script.Parent:WaitForChild("Cutscenes"))
local FX = require(script.Parent:WaitForChild("FX"))
local Pedestrians = require(script.Parent:WaitForChild("Pedestrians"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local Crowd = {}

local W = Config.Crowd
local localPlayer = Players.LocalPlayer
local random = Random.new()
local started = false
local again: { [Instance]: number } = setmetatable({}, { __mode = "k" }) :: any -- quando cada loja pode fazer tudo de novo
local spoke: { [string]: number } = {} -- a última fala de cada um
local quiet = 0 -- ninguém fala antes disto
local clerkWaits = false -- o atendente está esperando a vez de falar (o cachorro deixa)
local talking: BasePart? = nil

local function eye(): Vector3
	local camera = Workspace.CurrentCamera
	return if camera then camera.CFrame.Position else Vector3.zero
end

local function chased(): boolean
	return localPlayer:GetAttribute("Chased") == true
end

---------------------------------------------------------------------
-- O balão
---------------------------------------------------------------------

function Crowd.Say(text: string, where: () -> Vector3?): boolean
	local S = W.Say
	local at = where()
	if not at or talking or os.clock() < quiet or chased() or SceneKit.Busy() or (at - eye()).Magnitude > S.MaxDistance then
		return false
	end
	quiet = os.clock() + S.Time + S.Every
	local spot = FX.Block(FX.Folder(), Vector3.one * 0.2, { 255, 255, 255 })
	spot.Name, spot.Transparency, spot.CFrame = "CrowdSpot", 1, CFrame.new(at)
	talking = spot
	local k = math.max(0.8, UI.currentScale())
	local gui = UI.create("BillboardGui", {
		Name = "CrowdSay", Adornee = spot, Size = UDim2.fromOffset(S.W * k, (S.H + 34) * k), StudsOffsetWorldSpace = Vector3.new(0, S.Rise, 0), SizeOffset = Vector2.new(0, 0.5), LightInfluence = 0, AlwaysOnTop = true,
		MaxDistance = S.MaxDistance, Parent = spot,
	})
	local group = UI.create("Frame", { Name = "Bubble", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromScale(0.5, 1), Size = UDim2.fromOffset(S.W, S.H + 34), Rotation = random:NextNumber(-4, 4), BackgroundTransparency = 1, Parent = gui })
	local scale = UI.create("UIScale", { Scale = 0.2 * k, Parent = group })
	-- o balão de fala do kit desenhado, com a ponta dele (o mesmo da tela de Opinião)
	local paper = UI.create("Frame", { Name = "Paper", Size = UDim2.fromOffset(S.W, S.H), BackgroundColor3 = UI.Colors.Paper, BorderSizePixel = 0, Skin = false, ZIndex = 2, Parent = group }, { UI.corner(22), UI.border(UI.Colors.Ink, 4) })
	UI.dress(paper, { Kind = "balao" })
	UI.create("TextLabel", {
		Name = "Text", Position = UDim2.fromOffset(14, 6), Size = UDim2.new(1, -28, 1, -12), BackgroundTransparency = 1, Font = UI.TitleFont, Text = text, TextSize = S.Text, TextWrapped = true, TextColor3 = UI.Colors.Ink, ZIndex = 4, Parent = paper,
	})
	TweenService:Create(scale, TweenInfo.new(if SceneKit.Still() then 0 else 0.2, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = k }):Play()
	local t0 = os.clock()
	local link: RBXScriptConnection
	link = RunService.PreRender:Connect(function()
		local now = where()
		if not now or not spot.Parent or os.clock() - t0 > S.Time or chased() or SceneKit.Busy() then
			link:Disconnect()
			spot:Destroy()
			talking = nil
			return
		end
		spot.CFrame = CFrame.new(now)
	end)
	return true
end

-- o número da fala da vez: a de agora não repete a última de quem fala
local function line(who: string, count: number): number
	local pick = Rules.Phrase(count, random:NextNumber(), spoke[who])
	spoke[who] = pick
	return pick
end

---------------------------------------------------------------------
-- O atendente
---------------------------------------------------------------------

local function doorOf(shop: Instance): Vector3?
	local door = shop:FindFirstChild("FrontDoor")
	local center = door and door:FindFirstChild("Center")
	return if center and center:IsA("BasePart") then center.Position else nil
end

-- o chão da loja debaixo de um ponto (só o que está parado no mapa)
local rayParams = RaycastParams.new()
rayParams.FilterType = Enum.RaycastFilterType.Include
local overlap = OverlapParams.new()
overlap.FilterType = Enum.RaycastFilterType.Include

-- onde ele aparece: { chão, subida } do primeiro lugar vazio atrás do balcão
local function spotOf(shop: Instance): (CFrame?, number)
	local register, counter, door = shop:FindFirstChild("Register"), shop:FindFirstChild("Counter"), doorOf(shop)
	if not (register and register:IsA("BasePart") and counter and counter:IsA("BasePart") and door) then
		return nil, 0
	end
	rayParams.FilterDescendantsInstances = { shop }
	overlap.FilterDescendantsInstances = { shop }
	local flat = CFrame.new(counter.Position) * CFrame.Angles(0, math.atan2(-counter.CFrame.LookVector.X, -counter.CFrame.LookVector.Z), 0)
	local rel = flat:PointToObjectSpace(register.Position)
	local away = flat:VectorToObjectSpace(register.Position - door)
	local size, box = counter.Size, W.Clerk.Box
	local spots = Rules.Spots({ size.X, size.Y, size.Z }, { rel.X, rel.Z, register.Size.X, register.Size.Z }, { away.X, away.Z }, -size.Y / 2, W.Clerk)
	for _, s in spots do
		local above = (flat * CFrame.new(s.x, 0, s.z)).Position
		local hit = Workspace:Raycast(above, Vector3.new(0, -size.Y / 2 - 3, 0), rayParams)
		if hit then
			local lift = math.max(0, counter.Position.Y + size.Y / 2 - hit.Position.Y - W.Clerk.Show)
			local floor = CFrame.new(above.X, hit.Position.Y, above.Z) * flat.Rotation * CFrame.Angles(0, s.yaw, 0)
			local tall = lift + box[2]
			if #Workspace:GetPartBoundsInBox(floor * CFrame.new(0, 0.3 + tall / 2, 0), Vector3.new(box[1], tall, box[3]), overlap) == 0 then
				return floor, lift
			end
		end
	end
	return nil, 0
end

local function crate(parent: Instance, height: number, i: number): Model
	local C = W.Crate
	local model = Instance.new("Model")
	model.Name = "Crate"
	local body = FX.Block(model, Vector3.new(C.W, height, C.D), C.Colors[(i - 1) % #C.Colors + 1])
	body.CFrame = CFrame.new(0, height / 2, 0)
	for x = -1, 1 do -- as garrafas aparecendo por cima da grade
		local bottle = FX.Block(model, Vector3.new(0.5, 0.5, 0.5), C.Bottle, Enum.PartType.Cylinder)
		bottle.CFrame = CFrame.new(x * 0.8, height - 0.2, -C.D / 2 - 0.02) * CFrame.Angles(0, math.pi / 2, 0)
	end
	model.PrimaryPart = body
	model.Parent = parent
	return model
end

function Crowd.Clerk(shop: Instance): boolean
	local bodies = ReplicatedStorage:FindFirstChild("PedestrianBodies")
	local list = if bodies then bodies:GetChildren() else {}
	if #list == 0 or SceneKit.Low() then
		return false
	end
	local floor, lift = spotOf(shop)
	if not floor then
		return false
	end
	local staff = {} -- quem também atende em loja (sem ninguém marcado, qualquer um)
	for _, body in list do
		local person = Config.PedestrianLook.People[tonumber(body:GetAttribute("Outfit")) or 0]
		if person and person.Clerk then
			table.insert(staff, body)
		end
	end
	if #staff > 0 then
		list = staff
	end
	local source = list[#shop.Name % #list + 1] -- cada loja com o seu, sempre o mesmo
	local archivable = source.Archivable
	source.Archivable = true
	local model = source:Clone() :: Model
	source.Archivable = archivable
	local root = model:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not root then
		return false
	end
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			d.CanCollide, d.CanQuery, d.CanTouch, d.Anchored = false, false, false, d == root
		end
	end
	model.Name = "CrowdClerk"
	local wear = model:FindFirstChild("Wear")
	for _, d in if wear then wear:GetChildren() else {} do -- mãos para o alto: o que estava nelas (e a bola) fica de fora
		if string.sub(d.Name, 1, 4) == "Hand" or string.sub(d.Name, 1, 4) == "Root" then
			d:Destroy()
		end
	end
	Pedestrians.Face(model, true)
	local n, height = Rules.Crates(lift, W.Crate.H)
	local stand = (tonumber(model:GetAttribute("HipHeight")) or 2) + root.Size.Y / 2
	local tall = stand + 2.4 -- da sola ao alto dos braços, com folga: abaixado, nada aparece por cima do balcão
	root.CFrame = floor * CFrame.new(0, stand + lift - tall, 0)
	model.Parent = FX.Folder()
	local crates: { Model } = {}
	for i = 1, n do
		crates[i] = crate(FX.Folder(), height, i)
		crates[i]:PivotTo(floor * CFrame.new(0, height * (i - 0.5), 0) * CFrame.Angles(0, (i % 2 * 2 - 1) * 0.06, 0))
	end
	local stopClip = BodyAnim.Play(model, "HandsUp", { seconds = W.Clerk.Time })
	FX.Sound("Boing", floor.Position, 0.35, 1.5)
	local t0 = os.clock()
	local link: RBXScriptConnection
	link = RunService.PreRender:Connect(function()
		local t = os.clock() - t0
		if t >= W.Clerk.Time or not model.Parent then
			link:Disconnect()
			if stopClip then
				stopClip()
			end
			model:Destroy()
			for _, c in crates do
				c:Destroy()
			end
			return
		end
		local up = if SceneKit.Still() then 1 else Rules.Up(t, W.Clerk)
		root.CFrame = floor * CFrame.new(0, stand + lift - tall * (1 - up), 0)
	end)
	task.delay(W.Clerk.Rise + 0.15, function()
		local text = Locale.T("CROWD_CLERK_" .. line("clerk", W.Clerks))
		clerkWaits = true
		-- o balão é um só: ele espera a vez enquanto está de pé
		while model.Parent and os.clock() - t0 < W.Clerk.Time - 1.2 do
			local said = Crowd.Say(text, function()
				return if model.Parent then root.Position + Vector3.new(0, 3.6, 0) else nil
			end)
			if said then
				break
			end
			task.wait(0.1)
		end
		clerkWaits = false
	end)
	return true
end

-- o pasteleiro da Pastelaria: o mesmo de sempre, correndo de braço para cima
local function baker(shop: Instance): boolean
	local guards, center = Workspace:FindFirstChild("Guards"), doorOf(shop)
	for _, g in if guards then guards:GetChildren() else {} do
		local root = g:FindFirstChild("HumanoidRootPart")
		if g:IsA("Model") and g:GetAttribute("Kind") == "Pasteleiro" and root and root:IsA("BasePart") and center and (root.Position - center).Magnitude < 90 then
			if g:GetAttribute("Knocked") ~= true then
				BodyAnim.Play(g, "Panic", { seconds = W.Clerk.Time })
				Crowd.Say(Locale.T("CROWD_CLERK_" .. line("clerk", W.Clerks)), function()
					return if root.Parent then root.Position + Vector3.new(0, 3.8, 0) else nil
				end)
			end
			return true
		end
	end
	return false
end

---------------------------------------------------------------------
-- Quem passa e o cachorro
---------------------------------------------------------------------

local function street()
	local okPets, Critters = pcall(function()
		return require(script.Parent:WaitForChild("Critters", 5))
	end)
	local waving: { [Model]: () -> () } = {}
	local jumping: { [any]: boolean } = {}
	local t0, still = os.clock(), SceneKit.Still()
	local spoken, barked = false, false
	local nextLook = 0
	local function walkerNow(_: any, walker: any, _: any, awake: boolean, model: Model, acting: boolean?)
		local fleeing = awake and (walker.FleeLeft or 0) > 0
		if fleeing then
			-- quem já corre do jeito dele (Pedestrians, os clipes do PedClips) não precisa do Panic
			waving[model] = waving[model] or (if acting then nil else BodyAnim.Play(model, "Panic", { seconds = W.Walker.Time })) or function() end
			local root = model:FindFirstChild("HumanoidRootPart")
			if not spoken and not clerkWaits and root then
				-- a fala da própria pessoa quase sempre; às vezes, uma de qualquer um
				local who = model:GetAttribute("Person")
				local own = type(who) == "string" and random:NextNumber() < W.Walker.Own
				spoken = Crowd.Say(if own then Locale.T("CROWD_PED_" .. string.upper(who)) else Locale.T("CROWD_WALK_" .. line("walk", W.Walkers)), function()
					return if root.Parent then (root :: BasePart).Position + Vector3.new(0, 3.4, 0) else nil
				end)
			end
		elseif waving[model] then
			waving[model]()
			waving[model] = nil
		end
	end
	while os.clock() - t0 < W.Walker.Time do
		local t = os.clock() - t0
		if t >= nextLook then
			nextLook = t + W.Walker.Tick
			Pedestrians.Each(walkerNow)
		end
		if okPets and Critters.Pets then
			Critters.Pets(function(pet)
				if pet.kind == "Cachorro" and (jumping[pet] or (Vector3.new(pet.x, pet.y, pet.z) - eye()).Magnitude < W.Dog.Near) then
					jumping[pet] = true
					pet.jump = if still then 0 else Rules.Jump(t, W.Dog)
					if not barked and not clerkWaits and t > 1 then
						barked = Crowd.Say(Locale.T("CROWD_DOG"), function()
							return Vector3.new(pet.x, pet.y + 2.2, pet.z)
						end)
					end
				end
			end)
		end
		RunService.PreRender:Wait()
	end
	for _, stop in waving do
		stop()
	end
	for pet in jumping do
		pet.jump = 0
	end
end

---------------------------------------------------------------------

local running = false

function Crowd.Alarm(alarm: BasePart)
	local shop = alarm:FindFirstAncestorWhichIsA("Model")
	if not shop then
		return
	end
	local center = doorOf(shop) or alarm.Position
	if (center - eye()).Magnitude > W.Near or os.clock() < (again[shop] or 0) then
		return
	end
	again[shop] = os.clock() + W.Every
	if not running then
		running = true
		task.spawn(function()
			local ok, err = pcall(street)
			running = false
			if not ok then
				warn("[Crowd]", err)
			end
		end)
	end
	-- a cena de quem rouba passa primeiro (o corpo fica preso no lugar enquanto ela dura), sem ninguém novo na foto
	local t0 = os.clock()
	task.wait(0.6)
	local function filming(): boolean
		local _, root = SceneKit.Body()
		return Cutscenes.Busy() or (root ~= nil and root.Anchored)
	end
	while filming() and os.clock() - t0 < W.Wait do
		task.wait(0.1)
	end
	if filming() or (center - eye()).Magnitude > W.Near then
		return
	end
	if not baker(shop) then
		Crowd.Clerk(shop)
	end
end

function Crowd.Start()
	if started then
		return
	end
	started = true
	local remotes = ReplicatedStorage:WaitForChild("Remotes", 30)
	local effect: any = remotes and remotes:WaitForChild("Effect", 30)
	if effect then
		effect.OnClientEvent:Connect(function(name: any, at: any, extra: any)
			local stopping = type(extra) == "table" and (extra.stop == true or extra.on == false)
			if name == "Siren" and not stopping and typeof(at) == "Instance" and at:IsA("BasePart") then
				Crowd.Alarm(at)
			end
		end)
	end
end

return Crowd
