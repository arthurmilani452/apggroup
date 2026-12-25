--[[
	VaultCam (ModuleScript em StarterPlayer > StarterPlayerScripts): o cofre abriu. Só enfeite; quem confere, tira e entrega o dinheiro é o servidor
	(Game/Invasion), que avisa os dois lados (Remotes.Event):
	  VaultRobbed { thief, plot }   para o dono: uma TV velha, com palha de aço na antena, aparece no canto direito por Config.VaultCam.Life s. Chuvisco,
	                                REC piscando, o relógio que ninguém acertou, e o boneco de verdade do ladrão enchendo os braços, reparando na
	                                câmera e dando tchauzinho. Não tira a câmera nem o controle. Perto do próprio cofre (ou dentro da própria casa),
	                                carregando malote ou com polícia atrás ela não aparece.
	  VaultOpened { plot }          para quem rouba e para o dono que recolhe (Game/Economy): a porta do cofre abre de verdade no mapa (só nesta
	                                tela), a luz dourada bate no rosto, saem notas e ela fecha sozinha. O cofre é o do terreno (Built.Cofre ou Safe) ou, com a casa por dentro (Config.Home), o
	                                modelo "Cofre" que a tela desenha no salão, no mesmo lugar do Built.Vault: não precisa avisar nada aqui.
	  VaultCam.Build(parent, thief) -> (a TV, a imagem, o quadro(t))   monta parada (o teste e as fotos usam)
	  VaultCam.Show(thief) -> boolean; VaultCam.Close(); VaultCam.Open(plot) -> boolean
	"Menos movimento": a TV mostra uma imagem parada (o tchau), sem chuvisco; a porta do cofre só abre e fecha.
	O efeito da luz troca pelo do dono: ReplicatedStorage/VFX/CofreAberto.
]]

local Debris = game:GetService("Debris")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BodyClips = require(Shared:WaitForChild("BodyClips"))
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local Rules = require(Shared:WaitForChild("VaultCamRules"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local Cutscenes = require(script.Parent:WaitForChild("Cutscenes"))
local FX = require(script.Parent:WaitForChild("FX"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local VaultCam = {}

local V = Config.VaultCam
local HAND = Enum.Font.PermanentMarker
local rgb = SceneKit.Color
local localPlayer = Players.LocalPlayer
local random = Random.new()
local last: number? = nil
local close: (() -> ())? = nil

-- as peças da porta do cofre: do modelo do Blender (Door_, Bolt_, Wheel_) ou do cofre de blocos (VaultDoor, VaultRim...)
local function isDoor(name: string): boolean
	for _, start in { "Door", "Bolt", "Wheel", "VaultDoor", "VaultDial", "VaultKnob", "VaultTick", "VaultLever" } do
		if string.sub(name, 1, #start) == start then
			return true
		end
	end
	return false
end

-- a porta gira na dobradiça da esquerda do cofre (a alavanca fica do outro lado); frame = o meio do cofre, com a frente em +Z
local function hinged(model: Instance, frame: CFrame): (number) -> ()
	local parts: { { BasePart | CFrame } } = {}
	local left, front = 0, 0
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") and isDoor(d.Name) then
			local at = frame:ToObjectSpace(d.CFrame)
			table.insert(parts, { d, at })
			if string.find(d.Name, "Door") then
				left, front = at.X - math.max(d.Size.X, d.Size.Y) / 2, at.Z
			end
		end
	end
	local hinge = CFrame.new(left, 0, front)
	return function(degrees: number)
		local swing = frame * hinge * CFrame.Angles(0, -math.rad(degrees), 0) * hinge:Inverse()
		for _, p in parts do
			(p[1] :: BasePart).CFrame = if degrees == 0 then frame * (p[2] :: CFrame) else swing * (p[2] :: CFrame)
		end
	end
end

-- a imagem: o canto do cofre visto de cima, com o boneco do ladrão. Devolve quem põe a cena no segundo t
local function stage(view: ViewportFrame, thief: Model): ((number) -> ())?
	local world = UI.create("WorldModel", { Parent = view })
	local statue = SceneKit.Statue(thief, world)
	if not statue then
		return nil
	end
	local function block(size: Vector3, at: CFrame, color: { number }, neon: boolean?): BasePart
		local part = FX.Block(world, size, color)
		part.CFrame = at
		if neon then
			part.Material = Enum.Material.Neon
		end
		return part
	end
	block(Vector3.new(24, 0.4, 22), CFrame.new(0, -0.2, 4), V.Floor)
	block(Vector3.new(6.4, 0.06, 5.6), CFrame.new(0, 0.03, 2.4), V.Rug)
	block(Vector3.new(24, 12, 0.4), CFrame.new(0, 6, 9), V.Wall)
	block(Vector3.new(0.4, 12, 22), CFrame.new(9, 6, 4), V.Wall)
	block(Vector3.new(24, 0.5, 0.2), CFrame.new(0, 0.25, 8.75), V.CaseDark)
	block(Vector3.new(2.6, 1.9, 0.16), CFrame.new(3.6, 5.4, 8.72) * CFrame.Angles(0, 0, math.rad(7)), V.CaseDark) -- o quadro torto da sala
	block(Vector3.new(2.2, 1.5, 0.18), CFrame.new(3.6, 5.4, 8.7) * CFrame.Angles(0, 0, math.rad(7)), V.Glow)
	local safe = FX.Prop("Cofre")
	if safe then
		safe:PivotTo(CFrame.identity)
		local box, size = safe:GetBoundingBox()
		safe:PivotTo(CFrame.new(-box.X, size.Y / 2 - box.Y, -box.Z))
		safe.Parent = world
		hinged(safe, CFrame.new(0, size.Y / 2, 0))(100)
	else
		block(Vector3.new(3.2, 3, 2.5), CFrame.new(0, 1.5, 0), { 70, 74, 88 })
	end
	block(Vector3.new(2.3, 2, 0.1), CFrame.new(0, 1.6, 1.02), V.Glow, true)
	for i = 0, 2 do -- os maços que ele ainda não pegou
		block(Vector3.new(0.7, 0.34 * (3 - i), 0.4), CFrame.new(-0.75 + i * 0.75, 0.75 + 0.17 * (3 - i), 1.2), V.Cash)
	end
	local wad = { block(Vector3.new(0.75, 0.3, 0.42), CFrame.identity, V.Cash), block(Vector3.new(0.75, 0.3, 0.42), CFrame.identity, V.Cash) }
	local eye, look = Vector3.new(V.Eye[1], V.Eye[2], V.Eye[3]), Vector3.new(V.Look[1], V.Look[2], V.Look[3])
	view.CurrentCamera = UI.create("Camera", { FieldOfView = V.Lens, CFrame = CFrame.lookAt(eye, look), Parent = view })
	local pose = {}
	local floor = CFrame.new(V.Stand[1], 0.05, V.Stand[2])
	return function(t: number)
		statue.Place(floor, BodyClips.Sample(V.Clip :: any, math.clamp(t, 0, V.Clip.Length), pose))
		for i, side in { "Right", "Left" } do
			local name = if statue.R6 then side .. " Arm" else side .. "Hand"
			local hand = statue.At[name]
			if hand then
				local away = i == 1 and t > 1.95 -- a mão do tchau vai vazia
				wad[i].CFrame = if away then CFrame.new(0, -50, 0) else hand * CFrame.new(0, -statue.Size[name].Y * 0.5, 0)
			end
		end
	end
end

function VaultCam.Build(parent: Instance, thief: Model): (Frame?, CanvasGroup?, ((number) -> ())?)
	local tv = UI.create("Frame", {
		Name = "TV", AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, -V.Margin, 0, V.Y * UI.currentScale()), Size = UDim2.fromOffset(V.W, V.H), BackgroundTransparency = 1, Parent = parent,
	})
	UI.autoScale(tv).Name = "Fit"
	-- a antena com a palha de aço
	for _, side in { -1, 1 } do
		UI.create("Frame", {
			Name = "Antenna", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromOffset(V.W / 2 + side * 26, 6), Size = UDim2.fromOffset(5, 52), Rotation = side * 42, BackgroundColor3 = rgb(V.Panel), BorderSizePixel = 0, ZIndex = 1, Parent = tv,
		}, { UI.border(UI.Colors.Shadow, 2) })
	end
	for i = 1, 5 do
		local a = i / 5 * 2 * math.pi
		UI.create("Frame", {
			Name = "Wool", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(V.W / 2 + 56 + 6 * math.cos(a), -31 + 6 * math.sin(a)), Size = UDim2.fromOffset(18, 15), Rotation = i * 37, BackgroundColor3 = Color3.fromRGB(150 + i * 9, 154 + i * 9, 164 + i * 9),
			BorderSizePixel = 0, ZIndex = 2, Parent = tv,
		}, { UI.corner(8), UI.border(Color3.fromRGB(92, 96, 108), 2) })
	end
	Toy.Shadow(tv, 0.45, 10)
	local case = UI.create("Frame", { Name = "Case", Size = UDim2.fromScale(1, 1), BackgroundColor3 = rgb(V.Case), BorderSizePixel = 0, ZIndex = 3, Parent = tv }, {
		UI.corner(22), UI.border(UI.Colors.Shadow, 5), UI.create("UIGradient", { Color = ColorSequence.new(Color3.new(1, 1, 1), Color3.fromRGB(176, 160, 150)), Rotation = 90 }),
	})
	local s = V.Screen
	local screen = UI.create("Frame", { Name = "Screen", Position = UDim2.fromOffset(s[1], s[2]), Size = UDim2.fromOffset(s[3], s[4]), BackgroundColor3 = Color3.fromRGB(14, 18, 18), BorderSizePixel = 0, ClipsDescendants = true, ZIndex = 4, Parent = case }, { UI.corner(20), UI.border(UI.Colors.Shadow, 4) })
	local picture = UI.create("CanvasGroup", { Name = "Picture", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(1, 1), BackgroundColor3 = Color3.fromRGB(34, 44, 40), BorderSizePixel = 0, ZIndex = 4, Parent = screen }, { UI.corner(18) })
	local view = UI.create("ViewportFrame", {
		Name = "Scene", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ImageColor3 = rgb(V.Tint), Ambient = Color3.fromRGB(150, 156, 152), LightColor = Color3.fromRGB(255, 240, 200), LightDirection = Vector3.new(0.25, -0.8, 0.55), ZIndex = 4, Parent = picture,
	})
	local act = stage(view, thief)
	if not act then
		tv:Destroy()
		return nil, nil, nil
	end
	-- as letras da câmera
	local function mark(name: string, props: { [string]: any }): TextLabel
		props.Name, props.BackgroundTransparency, props.Font, props.TextScaled, props.TextColor3, props.ZIndex, props.Parent = name, 1, UI.NumberFont, true, UI.Colors.White, 7, picture
		return UI.create("TextLabel", props, { UI.create("UIStroke", { Color = UI.Colors.Shadow, Thickness = 2.5 }) })
	end
	local dot = UI.create("Frame", { Name = "Dot", Position = UDim2.fromOffset(12, 14), Size = UDim2.fromOffset(16, 16), BackgroundColor3 = rgb(V.Rec), BorderSizePixel = 0, ZIndex = 7, Parent = picture }, { UI.corner(8), UI.border(UI.Colors.Shadow, 2) })
	mark("Rec", { Position = UDim2.fromOffset(33, 8), Size = UDim2.fromOffset(64, 28), Text = Locale.T("CAM_REC"), TextXAlignment = Enum.TextXAlignment.Left })
	mark("Name", { AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, -12, 0, 8), Size = UDim2.fromOffset(96, 28), Text = Locale.T("CAM_NAME"), TextXAlignment = Enum.TextXAlignment.Right })
	local date = mark("Date", { AnchorPoint = Vector2.new(0, 1), Position = UDim2.new(0, 12, 1, -7), Size = UDim2.new(1, -24, 0, 26), Text = V.Date .. "0", TextXAlignment = Enum.TextXAlignment.Left })
	-- o chuvisco: riscos que mudam de lugar, e uma faixa que desce
	local specks: { Frame } = {}
	local still = SceneKit.Still()
	if not still then
		for i = 1, if SceneKit.Low() then V.Speck.Count // 2 else V.Speck.Count do
			specks[i] = UI.create("Frame", { Name = "Speck", BackgroundColor3 = if i % 3 == 0 then Color3.fromRGB(70, 80, 76) else UI.Colors.White, BorderSizePixel = 0, ZIndex = 6, Parent = picture })
		end
	end
	local band = UI.create("Frame", { Name = "Band", Size = UDim2.new(1, 0, 0, 26), BackgroundColor3 = UI.Colors.White, BackgroundTransparency = 0.86, BorderSizePixel = 0, Visible = not still, ZIndex = 5, Parent = picture })
	-- o lado dos botões: dois de girar e o alto-falante
	local side = UI.create("Frame", { Name = "Side", Position = UDim2.fromOffset(s[1] + s[3] + 10, s[2]), Size = UDim2.fromOffset(V.W - s[1] - s[3] - 22, s[4]), BackgroundColor3 = rgb(V.Panel), BorderSizePixel = 0, ZIndex = 4, Parent = case }, { UI.corner(12), UI.border(UI.Colors.Shadow, 3) })
	for i = 0, 1 do
		UI.create("Frame", { Name = "Knob", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 10 + i * 44), Size = UDim2.fromOffset(28, 28), Rotation = 24 + i * 70, BackgroundColor3 = rgb(V.CaseDark), BorderSizePixel = 0, ZIndex = 5, Parent = side }, {
			UI.corner(16), UI.border(UI.Colors.Shadow, 3), UI.create("Frame", { Name = "Tick", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 2), Size = UDim2.fromOffset(5, 13), BackgroundColor3 = rgb(V.Panel), BorderSizePixel = 0, ZIndex = 6 }),
		})
	end
	for i = 0, 4 do
		UI.create("Frame", { Name = "Grille", Position = UDim2.fromOffset(9, 100 + i * 11), Size = UDim2.new(1, -18, 0, 5), BackgroundColor3 = rgb(V.CaseDark), BorderSizePixel = 0, ZIndex = 5, Parent = side }, { UI.corner(2) })
	end
	-- a fita crepe com a letra de canetão
	local tape = UI.create("Frame", { Name = "Tape", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(s[1] + s[3] / 2, V.H - 14), Size = UDim2.fromOffset(170, 36), Rotation = -3, BackgroundColor3 = rgb(V.Tape), BorderSizePixel = 0, ZIndex = 8, Parent = case }, { UI.border(UI.Colors.Shadow, 2) })
	UI.create("TextLabel", { Name = "Text", Position = UDim2.fromOffset(10, 3), Size = UDim2.new(1, -20, 1, -6), BackgroundTransparency = 1, Font = HAND, Text = Locale.T("CAM_BASE"), TextColor3 = rgb(V.Ink), TextScaled = true, ZIndex = 9, Parent = tape })

	local nextNoise = -1
	return tv, picture, function(t: number)
		act(if still then V.Still else t)
		dot.Visible = still or Rules.Rec(t)
		date.Text = V.Date .. tostring(math.min(9, math.floor(t)))
		local x, y = Rules.Squash(t)
		if still then
			return
		end
		picture.Size = UDim2.fromScale(x, y)
		if y < 1 then -- desligou: só o risco branco encolhendo
			view.Visible = false
			picture.BackgroundColor3 = UI.Colors.White
			for _, mute in { dot, date, picture:FindFirstChild("Rec"), picture:FindFirstChild("Name") } do
				(mute :: GuiObject).Visible = false
			end
		end
		band.Position = UDim2.new(0, 0, (t * 0.55) % 1.2 - 0.15, 0)
		if t >= nextNoise then
			nextNoise = t + V.Speck.Every
			local much = Rules.Static(t)
			for i, speck in specks do
				speck.Visible = i / #specks <= math.max(much, 0.25)
				speck.Position = UDim2.fromScale(random:NextNumber(-0.1, 0.95), random:NextNumber())
				speck.Size = UDim2.new(random:NextNumber(0.05, if much > 0.4 then 0.9 else 0.3), 0, 0, random:NextInteger(2, if much > 0.4 then 13 else 4))
				speck.BackgroundTransparency = 1 - much * random:NextNumber(0.55, 1)
			end
		end
	end
end

function VaultCam.Close()
	if close then
		close()
	end
end

function VaultCam.Show(thief: Model): boolean
	VaultCam.Close()
	local gui = UI.create("ScreenGui", { Name = "SceneVaultCam", DisplayOrder = V.DisplayOrder, IgnoreGuiInset = true, ResetOnSpawn = false, ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Parent = localPlayer:WaitForChild("PlayerGui") })
	local tv, _, frame = VaultCam.Build(gui, thief)
	if not (tv and frame) then
		gui:Destroy()
		return false
	end
	local link: RBXScriptConnection
	local function finish()
		link:Disconnect()
		close = nil
		gui:Destroy()
	end
	local t0 = os.clock()
	link = RunService.PreRender:Connect(function()
		local t = os.clock() - t0
		if t >= V.Life then
			finish()
			return
		end
		frame(t)
	end)
	close = finish
	frame(0)
	if not SceneKit.Still() then
		UI.popIn(tv)
	end
	FX.Sound("UiTab", nil, 0.7, 1.3)
	return true
end

-- o cofre que se vê: o do terreno ou, com a casa por dentro, o grande que a tela montou no salão, no lugar da peça invisível do servidor
local function shown(built: Instance, body: BasePart): Instance?
	local safe = built:FindFirstChild("Cofre") or built:FindFirstChild("Safe")
	if safe then
		return safe
	end
	for _, folder in workspace:GetChildren() do
		local model = if folder:IsA("Folder") then folder:FindFirstChild("Cofre") else nil
		if model and model:IsA("Model") and (model:GetPivot().Position - body.Position).Magnitude < body.Size.Magnitude then
			return model
		end
	end
	return nil
end

-- quem rouba, ou o dono que recolhe: a porta abre, a luz bate no rosto e ela fecha sozinha
function VaultCam.Open(index: number): boolean
	local plots = workspace:FindFirstChild("Plots")
	local plot = plots and plots:FindFirstChild("Plot" .. index)
	local built = plot and plot:FindFirstChild("Built")
	local body = built and built:FindFirstChild("Vault")
	local safe = if built and body and body:IsA("BasePart") then shown(built, body) else nil
	if not (body and body:IsA("BasePart") and safe) or safe:GetAttribute("SceneOpen") then
		return false
	end
	safe:SetAttribute("SceneOpen", true)
	local O = V.Open
	local frame, size = body.CFrame, body.Size
	local big = size.Y / Config.PlotLook.Vault.Size[2] -- o do salão é maior que o do terreno
	local swing = hinged(safe, frame)
	local face = frame * CFrame.new(0, 0.1 * big, size.Z / 2 - 0.12 * big)
	local made: { Instance } = {}
	local inside = FX.Block(FX.Folder(), Vector3.new(size.X * 0.72, size.Y * 0.66, 0.1), V.Glow)
	inside.Name, inside.Material, inside.CFrame = "SceneVault", Enum.Material.Neon, face
	table.insert(made, inside)
	for i = 0, 2 do
		local cash = FX.Block(FX.Folder(), Vector3.new(0.6, 0.3 * (3 - i), 0.34) * big, V.Cash)
		cash.Name, cash.CFrame = "SceneVault", face * CFrame.new((i - 1) * 0.68 * big, -size.Y * 0.33 + 0.15 * (3 - i) * big, 0.1 * big)
		table.insert(made, cash)
	end
	local lamp = FX.Block(FX.Folder(), Vector3.one * 0.2, V.Glow)
	lamp.Name, lamp.Transparency, lamp.CFrame = "SceneVault", 1, face * CFrame.Angles(math.rad(14), math.pi, 0) -- a frente da peça olha para fora e um pouco para cima: o rosto
	local spot = Instance.new("SpotLight")
	spot.Color, spot.Range, spot.Angle, spot.Brightness, spot.Parent = rgb(O.Light.Color), math.min(60, O.Light.Range * big), O.Light.Angle, 0, lamp
	table.insert(made, lamp)
	local yours = FX.Template("CofreAberto", face, O.Life) -- o efeito do dono, se houver, entra no lugar das notas voando
	FX.Sound("Gaveta", face.Position, 0.8, 0.75)
	local character, root = SceneKit.Body()
	if character and root and (root.Position - face.Position).Magnitude < 14 then
		BodyAnim.Play(character, "GrabCash", { seconds = O.Grab, looped = true })
	end
	SceneKit.Notes(face.Position + frame:VectorToWorldSpace(Vector3.new(0, 0, 0.6)), frame.Y - size.Y / 2 - Config.PlotLook.Vault.Feet * big, if yours or SceneKit.Still() then 0 else O.Notes, Config.BaseUp.Note)
	local t0 = os.clock()
	local link: RBXScriptConnection
	link = RunService.PreRender:Connect(function()
		local t = os.clock() - t0
		if t >= O.Life or not safe.Parent then
			link:Disconnect()
			swing(0)
			safe:SetAttribute("SceneOpen", nil)
			for _, part in made do
				part:Destroy()
			end
			return
		end
		local degrees = Rules.Door(t)
		swing(degrees)
		spot.Brightness = O.Light.Brightness * math.clamp(degrees / O.Turn, 0, 1.1)
	end)
	task.delay(O.Life - 0.06, FX.Sound, "Hit_TacoMadeira", face.Position, 0.35, 0.6)
	Debris:AddItem(lamp, O.Life + 1)
	return true
end

VaultCam.On = {}

function VaultCam.On.VaultRobbed(data: any)
	local thief = type(data) == "table" and type(data.thief) == "number" and Players:GetPlayerByUserId(data.thief)
	local character, root = SceneKit.Body()
	local other = thief and thief.Character
	if not (character and root and other and other:FindFirstChild("HumanoidRootPart")) then
		return
	end
	-- em perseguição, no chão, com malote nas costas, no meio de outra cena ou na mesma sala que o ladrão (a casa por dentro): nada na tela
	local home = localPlayer:GetAttribute("HomeIn")
	if (home ~= nil and home == data.plot) or localPlayer:GetAttribute("Chased") == true or character:GetAttribute("Knocked") == true or (tonumber(character:GetAttribute("Carrying")) or 0) > 0 or Cutscenes.Busy() then
		return
	end
	local plots = workspace:FindFirstChild("Plots")
	local plot = plots and type(data.plot) == "number" and plots:FindFirstChild("Plot" .. data.plot)
	local built = plot and plot:FindFirstChild("Built")
	local vault = built and built:FindFirstChild("Vault")
	local distance = if vault and vault:IsA("BasePart") then (vault.Position - root.Position).Magnitude else math.huge
	if Rules.May(distance, os.clock(), last) and VaultCam.Show(other) then
		last = os.clock()
	end
end

function VaultCam.On.VaultOpened(data: any)
	if type(data) == "table" and type(data.plot) == "number" then
		VaultCam.Open(data.plot)
	end
end

return VaultCam
