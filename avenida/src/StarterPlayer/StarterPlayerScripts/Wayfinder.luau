--[[
	Wayfinder (ModuleScript em StarterPlayer > StarterPlayerScripts)
	As setas que andam no chão e o marco que flutua em cima do alvo, só na tela deste jogador. Usado pelo tutorial e pela rota
	(TutorialUI, RouteGuide). O caminho vem do Shared/RouteRules; os números, do Config.Route.
	  Wayfinder.new(nome)               - um guia (setas e marco próprios)
	  guia:Show(corpo, alvo, x)         - chamar a cada quadro. x = { Color, Icon, Arrive, Arrows, Inside? }: a menos de Arrive studs do alvo as
	                                      setas e o marco somem; Arrows = false deixa só o marco; Inside = vale dentro da casa também
	  guia:Hide()  guia:Clear()         - esconde; apaga as peças
	  Wayfinder.Veil(on)                - esconde todos enquanto uma cena passa (o marco fica por cima de tudo, até do caixa)
	  Wayfinder.Find(alvo, terreno)     - o Attachment de um golpe (o id dele), de "Base" (a minha), de "JunkShop", de "Plot3" (o portão daquela base),
	                                      ou, da minha casa, de "Vault" (o
	                                      cofre, para quem está dentro; na rua, a porta) e de "Exit" (a saída do salão); nil se não existe
	  Wayfinder.On(peça, altura)        - o Attachment do alvo em cima de uma peça qualquer
	  Wayfinder.Home(terreno)           - onde a pessoa está: "In" (dentro da própria casa), "Yard" (no próprio terreno) ou nil
	  Wayfinder.Path(de, até)           - o caminho no chão entre duas posições
	  Wayfinder.Toward(de, até)         - um ponto no chão para o lado em que o caminho segue (a câmera da lição olha para ele); nil = já chegou
	  Wayfinder.Meters(alvo, terreno)   - a quantos metros a pé o alvo está do jogador (nil sem corpo ou sem alvo)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds"))
local Config = require(Shared:WaitForChild("Config"))
local HeistBook = require(Shared:WaitForChild("HeistBook"))
local RouteRules = require(Shared:WaitForChild("RouteRules"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local Wayfinder = {}
Wayfinder.__index = Wayfinder

local C = UI.Colors
local R = Config.Route
local K = R.Chevron
local player = Players.LocalPlayer
local doors = RouteRules.AllDoors()
local veiled, indoors = false, false

---------------------------------------------------------------------
-- Onde fica cada alvo
---------------------------------------------------------------------

-- a ponta de cima da peça, com um Attachment (é o que o marco segue)
local function attachmentOn(inst: Instance?, lift: number): Attachment?
	if inst and inst:IsA("BasePart") then
		local made = inst:FindFirstChild("WayTarget")
		if not made then
			made = UI.create("Attachment", { Name = "WayTarget", Position = Vector3.new(0, lift, 0), Parent = inst })
		end
		return made :: Attachment
	end
	return if inst and inst:IsA("Attachment") then inst else nil
end

function Wayfinder.On(inst: Instance?, lift: number): Attachment?
	return attachmentOn(inst, lift)
end

local function child(root: Instance?, ...: string): Instance?
	for _, name in { ... } do
		root = root and root:FindFirstChild(name)
	end
	return root
end

local function plotOf(plotIndex: number?): (Instance?, number?)
	local character = player.Character
	local index = tonumber(character and character:GetAttribute("Plot")) or tonumber(player:GetAttribute("Plot")) or plotIndex
	return child(Workspace, "Plots", "Plot" .. tostring(index)), index
end

function Wayfinder.Home(plotIndex: number?): string?
	local plot, index = plotOf(plotIndex)
	if index and player:GetAttribute("HomeIn") == index then
		return "In"
	end
	local box, root = child(plot, "Bounds"), child(player.Character, "HumanoidRootPart")
	if not (box and box:IsA("BasePart") and root and root:IsA("BasePart")) then
		return nil
	end
	local at, half = box.CFrame:PointToObjectSpace(root.Position), box.Size / 2
	return if math.abs(at.X) <= half.X and math.abs(at.Y) <= half.Y and math.abs(at.Z) <= half.Z then "Yard" else nil
end

function Wayfinder.Find(goal: string, plotIndex: number?): Attachment?
	if goal == "Base" then
		local anchors = child(plotOf(plotIndex), "Anchors")
		return attachmentOn(child(anchors, "Spawn") or child(anchors, "Vault"), 0)
	elseif goal == "Vault" then
		local plot = plotOf(plotIndex)
		local street = Config.Home.On and Wayfinder.Home(plotIndex) ~= "In" -- o cofre fica no salão: da rua, o caminho é a porta
		return attachmentOn(if street then child(plot, "Anchors", "Door") else child(plot, "Built", "Vault"), 1)
	elseif goal == "Exit" then
		local _, index = plotOf(plotIndex)
		return attachmentOn(child(Workspace, "Homes", "Home" .. tostring(index), "Exit"), 0)
	elseif goal == "JunkShop" then
		local shop = child(Workspace, "Map", "JunkShop")
		return attachmentOn(shop and shop:FindFirstChild("PromptPoint", true), 0)
	elseif string.match(goal, "^Plot%d+$") then -- a base de quem me roubou (a vingança: RevengeFX): o portão dela
		return attachmentOn(child(Workspace, "Plots", goal, "Anchors", "Gate"), 2)
	elseif string.match(goal, "^Crown%d+$") then -- a casa onde está a coroa da avenida (DisputePanel): o portão dela
		return attachmentOn(child(Workspace, "Plots", (string.gsub(goal, "Crown", "Plot")), "Anchors", "Gate"), 2)
	end
	local heist = HeistBook.Find(goal)
	return if heist then attachmentOn(child(Workspace, heist.Folder, goal, "Register"), 2) else nil
end

function Wayfinder.Path(from: Vector3, to: Vector3): { RouteRules.Point }
	return RouteRules.Path({ X = from.X, Z = from.Z }, { X = to.X, Z = to.Z }, doors)
end

function Wayfinder.Toward(from: Vector3, to: Vector3): Vector3?
	local x, z = RouteRules.Look(Wayfinder.Path(from, to), R.Eye.Ahead)
	return if x and z then from + Vector3.new(x, 0, z) * R.Eye.Ahead else nil
end

function Wayfinder.Meters(goal: string, plotIndex: number?): number?
	local root = child(player.Character, "HumanoidRootPart")
	local at = Wayfinder.Find(goal, plotIndex)
	if not (root and root:IsA("BasePart") and at) then
		return nil
	end
	return RouteRules.Meters(RouteRules.Length(Wayfinder.Path(root.Position, at.WorldPosition)))
end

---------------------------------------------------------------------
-- As setas e o marco
---------------------------------------------------------------------

function Wayfinder.Veil(on: boolean)
	veiled = on
end

-- dentro da casa (HomeInside): lá não há para onde apontar. À parte do Veil, que a cena do roubo liga e desliga
function Wayfinder.Indoors(on: boolean)
	indoors = on
end

function Wayfinder.new(name: string)
	return setmetatable({ name = name, chevrons = {}, path = nil, pathAt = 0, pathGoal = nil }, Wayfinder)
end

function Wayfinder:folderNow(): Folder
	if not (self.folder and self.folder.Parent) then
		self.folder = UI.create("Folder", { Name = self.name, Parent = Workspace })
	end
	return self.folder
end

function Wayfinder:buildChevrons()
	local folder = self:folderNow()
	local function bar(): Part
		return UI.create("Part", {
			Name = "Chevron", Anchored = true, CanCollide = false, CanQuery = false, CanTouch = false, CastShadow = false,
			Material = Enum.Material.Neon, Size = Vector3.new(K.Size[1], K.Size[2], K.Size[3]), Transparency = 1, Parent = folder,
		})
	end
	for i = #self.chevrons + 1, K.Count do
		self.chevrons[i] = { Left = bar(), Right = bar() }
	end
end

-- o marco: um botão redondo com o desenho do alvo e uma ponta para baixo, sempre por cima dos prédios
function Wayfinder:buildPin()
	local pin = UI.create("BillboardGui", {
		Name = "Pin", AlwaysOnTop = true, LightInfluence = 0, ResetOnSpawn = false, StudsOffsetWorldSpace = Vector3.new(0, R.PinLift, 0), Parent = self:folderNow(),
	})
	local tip = UI.create("Frame", {
		Name = "Tip", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.78), Size = UDim2.fromScale(0.3, 0.3), Rotation = 45, BorderSizePixel = 0, Parent = pin,
	}, { UI.border(C.Ink, 3) })
	local face = UI.create("Frame", {
		Name = "Face", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0.04), Size = UDim2.fromScale(0.8, 0.8), ZIndex = 2, Parent = pin,
	}, { UI.corner(999), UI.border(C.Ink, 3) })
	UI.create("Frame", {
		Name = "Hole", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.82, 0.82), BackgroundColor3 = C.Night, ZIndex = 2, Parent = face,
	}, { UI.corner(999) })
	local icon = UI.create("ImageLabel", {
		Name = "Icon", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.72, 0.72), BackgroundTransparency = 1, ScaleType = Enum.ScaleType.Fit, ZIndex = 3, Parent = face,
	})
	self.pin, self.pinTip, self.pinFace, self.pinIcon = pin, tip, face, icon
end

function Wayfinder:hideArrows()
	for _, pair in self.chevrons do
		pair.Left.Transparency, pair.Right.Transparency = 1, 1
	end
end

function Wayfinder:Hide()
	self:hideArrows()
	if self.pin then
		self.pin.Enabled = false
	end
end

function Wayfinder:Clear()
	if self.folder then
		self.folder:Destroy()
	end
	self.folder, self.pin, self.path = nil, nil, nil
	table.clear(self.chevrons)
end

-- o caminho até o alvo, refeito a cada Config.Route.Tick
function Wayfinder:pathTo(root: BasePart, goal: Attachment): { RouteRules.Point }
	local now = os.clock()
	if not self.path or self.pathGoal ~= goal or now - self.pathAt >= R.Tick then
		self.path, self.pathAt, self.pathGoal = Wayfinder.Path(root.Position, goal.WorldPosition), now, goal
	end
	return self.path
end

function Wayfinder:Show(root: BasePart, goal: Attachment, x: { Color: { number }, Icon: string, Arrive: number, Arrows: boolean, Inside: boolean? })
	if veiled or (indoors and not x.Inside) then
		self:Hide()
		return
	end
	local flat = (goal.WorldPosition - root.Position) * Vector3.new(1, 0, 1)
	if flat.Magnitude <= x.Arrive then
		self:Hide()
		return
	end
	local color = Color3.fromRGB(x.Color[1], x.Color[2], x.Color[3])
	if not (self.pin and self.pin.Parent) then
		self:buildPin()
	end
	local size = R.PinSize * UI.currentScale()
	self.pin.Adornee, self.pin.Enabled, self.pin.Size = goal, true, UDim2.fromOffset(size, size * 1.15)
	self.pinTip.BackgroundColor3, self.pinFace.BackgroundColor3 = color, color
	self.pinIcon.Image = AssetIds[x.Icon] or ""
	if not x.Arrows then
		self:hideArrows()
		return
	end
	if #self.chevrons < K.Count then
		self:buildChevrons()
	end
	local path = self:pathTo(root, goal)
	local y = root.Position.Y - K.FootDrop + K.Lift
	local reach = math.min(K.Range, RouteRules.Length(path) - x.Arrive)
	local slide = if UI.lessMotion() then K.Spacing / 2 else (os.clock() * K.Speed) % K.Spacing
	local half = K.Arm / 2
	for i, pair in self.chevrons do
		local d = (i - 1) * K.Spacing + slide
		local px, pz, ux, uz = RouteRules.At(path, d)
		if d > reach or not px then
			pair.Left.Transparency, pair.Right.Transparency = 1, 1
		else
			local at = Vector3.new(px, y, pz :: number)
			local base = CFrame.lookAt(at, at + Vector3.new(ux, 0, uz :: number))
			local fade = 0.15 + 0.85 * math.clamp(d / math.max(reach, 1), 0, 1) ^ 2
			pair.Left.CFrame = base * CFrame.new(-half, 0, half) * CFrame.Angles(0, -math.rad(45), 0)
			pair.Right.CFrame = base * CFrame.new(half, 0, half) * CFrame.Angles(0, math.rad(45), 0)
			pair.Left.Transparency, pair.Right.Transparency = fade, fade
			pair.Left.Color, pair.Right.Color = color, color
		end
	end
end

return Wayfinder
