--[[
	Comic (ModuleScript em StarterPlayer > StarterPlayerScripts): a cena em quadrinhos do primeiro golpe grande (o Museu do Sol). Três
	quadros com os modelos 3D de verdade do jogo (ViewportFrame): o prédio, a máscara e a fuga do próprio jogador, e uma frase.
	  • Comic.Play(shopId, onEnd): boolean  toca se pode e devolve true; onEnd() é chamado uma vez quando ela acaba (sozinha, no Pular
	                                        ou interrompida). Devolve false, sem chamar nada, se não pode tocar agora: jogador
	                                        perseguido, tonto, com alarme de invasão ou com policial perto, ou se falta algum modelo
	  • Comic.Build(parent, models, rig)    só o desenho (models = { Place, Prize, Police }, rig = o corpo do jogador ou nil). O parent
	                                        já tem de estar no jogo: fora dele o Animator não carrega a corrida
	A câmera do jogador não muda e ele continua podendo andar: a cena fica por cima, com o mundo aparecendo atrás. Se a polícia chegar no
	meio, ela para na hora. Com "Reduzir movimento" ligado no Roblox os quadros já entram no lugar e nada se mexe.
]]

local ContextActionService = game:GetService("ContextActionService")
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local HeistRules = require(Shared:WaitForChild("HeistRules"))
local Locale = require(Shared:WaitForChild("Locale"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local Comic = {}

local K = Config.Comic
local C = UI.Colors
local ACTION = "AvenidaComicSkip"
local TO_CAMERA = CFrame.Angles(0, math.rad(180 + 10), 0) -- quem olha para -Z passa a olhar para a câmera, um pouco para a direita
local RAY_COLORS = { Color3.fromRGB(255, 200, 61), Color3.fromRGB(255, 159, 67) }

local playing = false

---------------------------------------------------------------------
-- Os quadros
---------------------------------------------------------------------

local function block(parent: Instance, size: Vector3, at: CFrame, color: Color3): Part
	return UI.create("Part", { Anchored = true, CanCollide = false, Size = size, CFrame = at, Color = color, Material = Enum.Material.SmoothPlastic, Parent = parent })
end

-- um quadro: moldura branca de revista, fundo em degradê e a cena 3D; devolve (a moldura, o mundo da cena)
local function panel(parent: Instance, index: number, top: Color3, bottom: Color3, from: Vector3, to: Vector3, fov: number): (Frame, WorldModel)
	local frame = UI.create("Frame", {
		Name = "Panel" .. index,
		Position = UDim2.fromOffset((index - 1) * (K.W + K.Gap), if index == 2 then 0 else 22),
		Size = UDim2.fromOffset(K.W, K.H),
		BackgroundColor3 = C.White,
		BorderSizePixel = 0,
		Parent = parent,
	}, { UI.corner(14), UI.border(C.Dark, 4) })
	local back = UI.create("Frame", {
		Name = "Back",
		Position = UDim2.fromOffset(9, 9),
		Size = UDim2.new(1, -18, 1, -18),
		BackgroundColor3 = C.White,
		BorderSizePixel = 0,
		Parent = frame,
	}, { UI.corner(8), UI.create("UIGradient", { Color = ColorSequence.new(top, bottom), Rotation = 90 }) })
	local camera = Instance.new("Camera")
	camera.FieldOfView = fov
	camera.CFrame = CFrame.lookAt(from, to)
	local view = UI.create("ViewportFrame", {
		Name = "Scene",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Ambient = Color3.fromRGB(150, 140, 160),
		LightColor = Color3.fromRGB(255, 244, 220),
		LightDirection = Vector3.new(-0.5, -1, -0.7),
		CurrentCamera = camera,
		Parent = back,
	}, { UI.corner(8) })
	camera.Parent = view
	return frame, UI.create("WorldModel", { Parent = view })
end

-- põe uma cópia com a origem do Blender (a peça Pivot: o chão, no prédio e na viatura) em `at`; o pivô dos modelos de Models3D é o
-- centro da caixa, que enterraria metade deles
local function put(template: Model, parent: Instance, at: CFrame, scale: number?): Model
	local clone = template:Clone()
	local origin = clone:FindFirstChild("Pivot", true)
	if origin and origin:IsA("BasePart") then
		clone.PrimaryPart = nil
		clone.WorldPivot = origin.CFrame
		origin:Destroy()
	end
	if scale then
		clone:ScaleTo(clone:GetScale() * scale)
	end
	clone:PivotTo(at)
	clone.Parent = parent
	return clone
end

-- o corpo do jogador correndo (a animação de corrida que o próprio personagem já usa); sem ela, fica parado
local function runner(source: Model, world: WorldModel, at: CFrame, prize: Model)
	local archivable = source.Archivable
	source.Archivable = true
	local rig = source:Clone()
	source.Archivable = archivable
	if not rig then
		return
	end
	local animate = rig:FindFirstChild("Animate")
	local run = animate and animate:FindFirstChild("run")
	local animation = run and run:FindFirstChildOfClass("Animation")
	if animation then
		animation = animation:Clone()
	end
	for _, d in rig:GetDescendants() do
		if d:IsA("LuaSourceContainer") or d:IsA("Sound") or d:IsA("BillboardGui") or d:IsA("Highlight") or d:IsA("Tool") or d.Name == "MaloteBack" then
			d:Destroy()
		end
	end
	local root = rig:FindFirstChild("HumanoidRootPart")
	local torso = rig:FindFirstChild("UpperTorso") or rig:FindFirstChild("Torso")
	if not (root and root:IsA("BasePart") and torso and torso:IsA("BasePart")) then
		rig:Destroy()
		return
	end
	root.Anchored = true
	-- em pé no chão da cena, seja qual for o tamanho do avatar
	local humanoid = rig:FindFirstChildOfClass("Humanoid")
	local height = if humanoid and humanoid.HipHeight > 0 then humanoid.HipHeight + root.Size.Y / 2 else 3
	rig:PivotTo((at + Vector3.new(0, height, 0)) * root.CFrame:Inverse() * rig:GetPivot())
	rig.Parent = world
	-- a máscara nas costas (o +Z do tronco), um pouco alta: os raios aparecem em volta da cabeça de quem foge
	local bag = put(prize, rig, torso.CFrame * CFrame.new(0, 1.05, Config.Carry.BagBackOffset + 0.25), 0.95)
	for _, d in bag:GetDescendants() do
		if d:IsA("BasePart") then
			UI.create("Weld", { Part0 = torso, Part1 = d, C0 = torso.CFrame:ToObjectSpace(d.CFrame), Parent = d })
			d.Anchored = false
		end
	end
	if humanoid and animation then
		humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
		humanoid.EvaluateStateMachine = false
		local animator = humanoid:FindFirstChildOfClass("Animator") or UI.create("Animator", { Parent = humanoid })
		local track = (animator :: Animator):LoadAnimation(animation)
		track.Looped = true
		track:Play(0)
	end
end

function Comic.Build(parent: Instance, models: { [string]: Model }, rig: Model?): any
	local width = K.W * 3 + K.Gap * 2
	local root = UI.create("Frame", {
		Name = "Comic",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.fromOffset(width, K.H + 22),
		BackgroundTransparency = 1,
		Parent = parent,
	})
	-- na tela em pé, a tira inteira cabe na largura
	UI.autoScale(root, math.min(1, UI.viewport().X * 0.96 / (width * UI.currentScale())))
	local panels: { Frame } = {}

	-- 1) o museu à noitinha
	local frame, world = panel(root, 1, Color3.fromRGB(70, 60, 160), Color3.fromRGB(255, 150, 90), Vector3.new(-26, 9, 62), Vector3.new(0, 15.5, -4), 38)
	put(models.Place, world, CFrame.new())
	block(world, Vector3.new(160, 1, 120), CFrame.new(0, -0.55, 0), Color3.fromRGB(226, 128, 62))
	panels[1] = frame

	-- 2) a máscara com os raios atrás
	frame, world = panel(root, 2, Color3.fromRGB(232, 103, 79), Color3.fromRGB(180, 50, 70), Vector3.new(1.1, 0.7, 8.4), Vector3.new(0, 0.5, 0), 36)
	put(models.Prize, world, CFrame.new())
	for i = 0, 11 do
		local turn = CFrame.new(0, 0.5, -2.4) * CFrame.Angles(0, 0, math.rad(i * 30))
		block(world, Vector3.new(0.75, 6, 0.1), turn * CFrame.new(0, 5, 0), RAY_COLORS[i % 2 + 1])
	end
	panels[2] = frame

	-- 3) a fuga: o jogador na frente, a viatura atrás e os riscos de velocidade
	frame, world = panel(root, 3, Color3.fromRGB(20, 30, 80), Color3.fromRGB(61, 139, 255), Vector3.new(1.2, 3, 12.5), Vector3.new(-0.6, 3, 0), 36)
	block(world, Vector3.new(120, 1, 90), CFrame.new(0, -0.5, -30), Color3.fromRGB(58, 62, 84))
	for i = -6, 0 do -- a faixa do meio da rua vem na direção de quem olha
		block(world, Vector3.new(0.4, 0.06, 2.6), CFrame.new(3.6, 0.02, i * 4.6), Color3.fromRGB(255, 200, 61))
	end
	put(models.Police, world, CFrame.new(-5.6, 0, -9.5) * CFrame.Angles(0, math.rad(22), 0))
	for i, line in { { -3.4, 6.2 }, { 4.2, 5.4 }, { -4.6, 5.2 }, { 3.6, 6.5 } } do
		block(world, Vector3.new(1.6 + i * 0.4, 0.08, 0.05), CFrame.new(line[1], line[2], -4), Color3.new(1, 1, 1))
	end
	if rig then
		-- um corpo que não dá para copiar não derruba a cena
		local ok, err = pcall(runner, rig, world, CFrame.new(0.3, 0, 0) * TO_CAMERA, models.Prize)
		if not ok then
			warn("[Comic] o corpo do jogador falhou:", err)
		end
	end
	panels[3] = frame

	local caption = UI.create("Frame", {
		Name = "Caption",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.new(0.5, 0, 1, -6),
		Size = UDim2.fromOffset(470, 58),
		BackgroundColor3 = C.Gold,
		BorderSizePixel = 0,
		ZIndex = 5,
		Parent = root,
	}, { UI.corner(10), UI.border(C.Dark, 4) })
	UI.label({
		Position = UDim2.fromOffset(16, 8),
		Size = UDim2.new(1, -32, 1, -16),
		Text = Locale.T("MUSEUM_COMIC"),
		ZIndex = 6,
		Parent = caption,
	})
	return { Root = root, Panels = panels, Caption = caption }
end

---------------------------------------------------------------------
-- Tocar
---------------------------------------------------------------------

local function policeNear(at: Vector3): boolean
	local folder = Workspace:FindFirstChild("Police")
	for _, officer in if folder then folder:GetChildren() else {} do
		if officer:GetAttribute("IsPolice") == true and officer:IsA("Model") then
			if (officer:GetPivot().Position - at).Magnitude < K.PoliceDistance then
				return true
			end
		end
	end
	return false
end

local function allowed(): boolean
	local player = Players.LocalPlayer
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not (character and root and root:IsA("BasePart")) then
		return false
	end
	local Alarm = require(script.Parent:WaitForChild("Alarm"))
	return HeistRules.CutsceneAllowed({
		chased = player:GetAttribute("Chased") == true,
		knocked = character:GetAttribute("Knocked") == true,
		invasionAlarm = Alarm.IsActive(),
		first = true,
	}) and not policeNear(root.Position)
end

local function modelsFor(): { [string]: Model }?
	local folder = ReplicatedStorage:FindFirstChild("Models3D")
	local found: { [string]: Model } = {}
	for slot, name in K.Models do
		local template = folder and folder:FindFirstChild(name)
		if not (template and template:IsA("Model")) then
			return nil
		end
		found[slot] = template
	end
	return found
end

function Comic.Play(shopId: string, onEnd: () -> ()): boolean
	if playing or Config.BigHeists[shopId] == nil or not allowed() then
		return false
	end
	local models = modelsFor()
	if not models then
		return false
	end
	local gui = UI.create("ScreenGui", {
		Name = "AvenidaComic",
		ResetOnSpawn = false,
		IgnoreGuiInset = true,
		DisplayOrder = K.DisplayOrder,
		ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
		Enabled = false, -- monta escondida, já dentro da PlayerGui (a corrida do boneco só carrega dentro do jogo)
		Parent = Players.LocalPlayer:WaitForChild("PlayerGui"),
	})
	local shade = UI.create("Frame", {
		Name = "Shade",
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = C.Shadow,
		BackgroundTransparency = 0.5,
		BorderSizePixel = 0,
		Parent = gui,
	})
	local built, comic = pcall(Comic.Build, gui, models, Players.LocalPlayer.Character)
	if not built then
		gui:Destroy()
		warn("[Comic] a cena não montou:", comic)
		return false
	end

	playing = true
	local over = false
	local conn: RBXScriptConnection? = nil
	local function stop()
		if over then
			return
		end
		over = true
		playing = false
		if conn then
			conn:Disconnect()
		end
		ContextActionService:UnbindAction(ACTION)
		gui:Destroy()
		onEnd()
	end

	local skip = UI.button({
		Name = "Skip",
		AnchorPoint = Vector2.new(1, 1),
		Position = UDim2.new(1, -20, 1, -10),
		Size = UDim2.fromOffset(150, 46),
		BackgroundColor3 = C.Gray,
		ZIndex = 8,
		Parent = gui,
	}, Locale.T("TITLE_SKIP"), stop)
	UI.autoScale(skip, Config.UI.Scale.SkipMul)
	ContextActionService:BindActionAtPriority(ACTION, function(_, state)
		if state == Enum.UserInputState.Begin then
			stop()
		end
		return Enum.ContextActionResult.Sink
	end, false, Enum.ContextActionPriority.High.Value + 10, Enum.KeyCode.ButtonB)

	local calmOk, calm = pcall(function()
		return GuiService.ReducedMotionEnabled
	end)
	local still = calmOk and calm == true
	local offsets = { UDim2.fromOffset(-700, 0), UDim2.fromOffset(0, 500), UDim2.fromOffset(700, 0) }
	if not still then
		for i, frame in comic.Panels do
			local home = frame.Position
			frame.Position = home + offsets[i]
			task.delay((i - 1) * K.Step, function()
				if not over then
					TweenService:Create(frame, TweenInfo.new(K.In, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Position = home }):Play()
				end
			end)
		end
		comic.Caption.Visible = false
		task.delay(3 * K.Step - 0.1, function()
			if not over then
				comic.Caption.Visible = true
				UI.popIn(comic.Caption)
			end
		end)
	end
	gui.Enabled = true

	local started = os.clock()
	local leaving = false
	local checkedAt = 0
	conn = RunService.Heartbeat:Connect(function()
		local t = os.clock() - started
		if t >= K.Seconds then
			stop()
			return
		end
		if t - checkedAt > 0.2 then
			checkedAt = t
			if not allowed() then
				stop() -- a polícia chegou, caiu ou a base foi invadida: a tela é do jogador
				return
			end
		end
		if not still and not leaving and t >= K.Seconds - K.Out then
			leaving = true
			local info = TweenInfo.new(K.Out, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
			TweenService:Create(comic.Root, info, { Position = UDim2.fromScale(0.5, -0.6) }):Play()
			TweenService:Create(shade, info, { BackgroundTransparency = 1 }):Play()
		end
	end)
	return true
end

return Comic
