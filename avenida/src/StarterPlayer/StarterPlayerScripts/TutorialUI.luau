--[[
	TutorialUI (ModuleScript em StarterPlayer > StarterPlayerScripts)
	O tutorial na tela (GDD 12 e 13.3, regra 6): uma pílula no topo "n/5  texto" (no máximo 4 palavras) e uma seta no mundo
	do jogador até o alvo: uma linha fraca (Beam) com chevrons dourados andando por cima. O passo 4 troca a seta do mundo por
	uma seta de tela pulando sobre o botão Base. O passo 5 mostra o progresso "$320 / $500". Some no passo 6.
	O servidor decide o passo (Game/Tutorial): aqui só mostramos.
	  • TutorialUI.Start(onVisible)   - cria tudo; onVisible(visible, height) avisa o ClientMain para descer os avisos
	  • TutorialUI.Update(snapshot)   - recebe o State (Tutorial, Wallet, PlotIndex)
	  • TutorialUI.SetStep(step)      - recebe o Event "Tutorial"
	  • TutorialUI.SetTop(y)          - altura da pílula (o ClientMain a coloca abaixo da faixa do alarme)
	Sem emoji: a seta é feita de peças e de retângulos.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Format = require(Shared:WaitForChild("Format"))
local Locale = require(Shared:WaitForChild("Locale"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local Hud = require(script.Parent:WaitForChild("Hud"))

local TutorialUI = {}

local T = Config.Tutorial
local C = UI.Colors
local player = Players.LocalPlayer
local DONE = T.Steps + 1

local step = 0 -- 0 = ainda não sei (sem State); 1..5 passo; 6 terminou
local wallet = 0
local plotIndex = 0
local topY = UI.TOP_INSET + Config.UI.Toast.Margin
local onVisible: ((boolean, number) -> ())? = nil

local gui: ScreenGui? = nil
local pill: Frame? = nil
local mainLabel: TextLabel? = nil
local progressLabel: TextLabel? = nil
local uiArrow: Frame? = nil
local uiArrowInner: Frame? = nil
local arrowTween: Tween? = nil

-- mundo
local fxFolder: Folder? = nil
local beam: Beam? = nil
local beamStart: Attachment? = nil
local beamRoot: BasePart? = nil
local chevrons: { { Left: Part, Right: Part } } = {}
local target: Attachment? = nil
local targetStep = 0
local targetTried = -1e9

local function money(n: number): string
	return "$" .. Format.Number(n, 0, if Locale.Language() == "pt" then "." else ",")
end

local function color(rgb: { number }): Color3
	return Color3.fromRGB(rgb[1], rgb[2], rgb[3])
end

local function visible(): boolean
	return step >= 1 and step <= T.Steps
end

---------------------------------------------------------------------
-- Pílula
---------------------------------------------------------------------

local function render(popped: boolean)
	local frame, label, progress = pill, mainLabel, progressLabel
	if not (frame and label and progress) then
		return
	end
	local show = visible()
	frame.Visible = show
	if onVisible then
		onVisible(show, if show then T.PillH + T.Gap else 0)
	end
	if not show then
		return
	end
	label.Text = step .. "/" .. T.Steps .. "  " .. Locale.T("TUT_" .. step)
	local withProgress = step == T.Steps
	progress.Visible = withProgress
	if withProgress then
		local price = (Config.Weapons[T.WeaponId] or { Price = 0 }).Price
		progress.Text = money(math.min(wallet, price)) .. " / " .. money(price)
		frame.Size = UDim2.fromOffset(T.PillWProgress, T.PillH)
		label.Size = UDim2.new(1, -(T.ProgressW + 28), 1, -10)
	else
		frame.Size = UDim2.fromOffset(T.PillW, T.PillH)
		label.Size = UDim2.new(1, -24, 1, -10)
	end
	if popped then
		UI.popIn(frame)
	end
end

---------------------------------------------------------------------
-- Seta de tela (passo 4: aponta o botão Base)
---------------------------------------------------------------------

local function buildUiArrow(parent: Instance)
	local A = T.UiArrow
	local holder = UI.create("Frame", {
		Name = "BaseArrow",
		AnchorPoint = Vector2.new(0.5, 0),
		BackgroundTransparency = 1,
		Visible = false,
		Size = UDim2.fromOffset(A.W, A.H),
		Parent = parent,
	})
	-- "^" feito de duas barras inclinadas (a de baixo é só o corpo que pula)
	local inner = UI.create("Frame", {
		Name = "Inner",
		BackgroundTransparency = 1,
		Size = UDim2.fromScale(1, 1),
		Parent = holder,
	})
	local gold = color(T.Chevron.Color)
	for i, rotation in { 45, -45 } do
		UI.create("Frame", {
			Name = "Bar" .. i,
			AnchorPoint = Vector2.new(0.5, 0.5),
			BackgroundColor3 = gold,
			BorderSizePixel = 0,
			Position = UDim2.fromScale(if i == 1 then 0.3 else 0.7, 0.55),
			Rotation = rotation,
			Size = UDim2.fromOffset(A.Bar[1], A.Bar[2]),
			Parent = inner,
		}, { UI.corner(4), UI.border(C.Dark, 2) })
	end
	uiArrow = holder
	uiArrowInner = inner
end

local function updateUiArrow()
	local holder, inner = uiArrow, uiArrowInner
	if not (holder and inner) then
		return
	end
	local position, size = nil, nil
	if step == 4 and gui and gui.Enabled then
		position, size = Hud.BaseRect()
	end
	if not (position and size) then
		holder.Visible = false
		if arrowTween then
			arrowTween:Cancel()
			arrowTween = nil
		end
		return
	end
	local A = T.UiArrow
	local scale = UI.currentScale()
	holder.Size = UDim2.fromOffset(A.W * scale, A.H * scale)
	holder.Position = UDim2.fromOffset(position.X + size.X / 2, position.Y + size.Y + A.Gap * scale)
	if not holder.Visible then
		holder.Visible = true
	end
	if not arrowTween then
		inner.Position = UDim2.fromOffset(0, 0)
		arrowTween = TweenService:Create(
			inner,
			TweenInfo.new(A.BounceTime, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true),
			{ Position = UDim2.fromOffset(0, A.Bounce * scale) }
		)
		arrowTween:Play()
	end
end

---------------------------------------------------------------------
-- Seta 3D (passos 1, 2, 3 e 5)
---------------------------------------------------------------------

local function ensureFolder(): Folder
	local folder = fxFolder
	if folder and folder.Parent then
		return folder
	end
	folder = Instance.new("Folder")
	folder.Name = "AvenidaTutorialFX" -- só na tela deste jogador (criada pelo LocalScript)
	folder.Parent = Workspace
	fxFolder = folder
	return folder
end

local function chevronPart(parent: Instance): Part
	local part = Instance.new("Part")
	part.Name = "Chevron"
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.Material = Enum.Material.Neon
	part.Color = color(T.Chevron.Color)
	part.Size = Vector3.new(T.Chevron.Size[1], T.Chevron.Size[2], T.Chevron.Size[3])
	part.Transparency = 1
	part.Parent = parent
	return part
end

local function ensureChevrons()
	if #chevrons >= T.Chevron.Count then
		return
	end
	local folder = ensureFolder()
	for _ = #chevrons + 1, T.Chevron.Count do
		table.insert(chevrons, { Left = chevronPart(folder), Right = chevronPart(folder) })
	end
end

local function hideWorld()
	if beam then
		beam.Enabled = false
	end
	for _, pair in chevrons do
		pair.Left.Transparency = 1
		pair.Right.Transparency = 1
	end
end

local function clearWorld()
	hideWorld()
	if beam then
		beam:Destroy()
		beam = nil
	end
	if beamStart then
		beamStart:Destroy()
		beamStart = nil
	end
	beamRoot = nil
	for _, pair in chevrons do
		pair.Left:Destroy()
		pair.Right:Destroy()
	end
	table.clear(chevrons)
	target = nil
	targetStep = 0
end

local function ownPlot(): Instance?
	local character = player.Character
	local index = tonumber(character and character:GetAttribute("Plot")) or tonumber(player:GetAttribute("Plot")) or plotIndex
	local plots = Workspace:FindFirstChild("Plots")
	return if index and index > 0 and plots then plots:FindFirstChild("Plot" .. index) else nil
end

-- um Attachment para a seta apontar (se o alvo é uma peça, cria um na ponta dela)
local function attachmentOn(inst: Instance?, lift: number): Attachment?
	if not inst then
		return nil
	end
	if inst:IsA("Attachment") then
		return inst
	end
	if inst:IsA("BasePart") then
		local existing = inst:FindFirstChild("TutorialTarget")
		if existing and existing:IsA("Attachment") then
			return existing
		end
		local attachment = Instance.new("Attachment")
		attachment.Name = "TutorialTarget"
		attachment.Position = Vector3.new(0, lift, 0)
		attachment.Parent = inst
		return attachment
	end
	return nil
end

local function findTarget(forStep: number): Attachment?
	if forStep == 1 or forStep == 2 then
		local shops = Workspace:FindFirstChild("Shops")
		local shop = shops and shops:FindFirstChild(T.TargetShop)
		return attachmentOn(shop and shop:FindFirstChild("Register"), 2)
	elseif forStep == 3 then
		local plot = ownPlot()
		local anchors = plot and plot:FindFirstChild("Anchors")
		return attachmentOn(anchors and (anchors:FindFirstChild("Spawn") or anchors:FindFirstChild("Vault")), 0)
	elseif forStep == 5 then
		local map = Workspace:FindFirstChild("Map")
		local shop = map and map:FindFirstChild("JunkShop")
		return attachmentOn(shop and shop:FindFirstChild("PromptPoint", true), 0)
	end
	return nil
end

local function updateWorld()
	local forStep = step
	if forStep == 4 or not visible() or (gui and not gui.Enabled) then
		hideWorld() -- (gui desligado = a tela de título está aberta)
		return
	end
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not (root and root:IsA("BasePart")) then
		hideWorld()
		return
	end
	-- procura o alvo (de novo, se o passo mudou ou o alvo sumiu)
	if targetStep ~= forStep or not target or not target.Parent then
		target = nil
		if os.clock() - targetTried >= T.TargetTick or targetStep ~= forStep then
			targetTried = os.clock()
			target = findTarget(forStep)
			targetStep = forStep
		end
	end
	local goal = target
	if not goal then
		hideWorld()
		return
	end
	local toGoal = goal.WorldPosition - root.Position
	local flat = Vector3.new(toGoal.X, 0, toGoal.Z)
	if toGoal.Magnitude <= T.Arrive or flat.Magnitude < 0.5 then
		hideWorld()
		return
	end

	-- linha fraca do jogador até o alvo
	if beamRoot ~= root or not beam or not beamStart then
		if beam then
			beam:Destroy()
		end
		if beamStart then
			beamStart:Destroy()
		end
		local a0 = Instance.new("Attachment")
		a0.Name = "TutorialBeamStart"
		a0.Parent = root
		local b = Instance.new("Beam")
		b.Name = "TutorialBeam"
		b.Attachment0 = a0
		b.Width0 = T.Beam.Width
		b.Width1 = T.Beam.Width
		b.FaceCamera = true
		b.LightEmission = 1
		b.Transparency = NumberSequence.new(T.Beam.Transparency)
		b.Color = ColorSequence.new(color(T.Beam.Color))
		b.Parent = a0
		beamStart = a0
		beam = b
		beamRoot = root
	end
	local line = beam :: Beam
	line.Attachment1 = goal
	line.Enabled = true

	-- chevrons andando na direção do alvo, rente ao chão
	ensureChevrons()
	local K = T.Chevron
	local unit = flat.Unit
	local foot = root.Position - Vector3.new(0, K.FootDrop - K.Lift, 0)
	local reach = math.min(K.Range, flat.Magnitude - T.Arrive)
	local slide = (os.clock() * K.Speed) % K.Spacing
	local half = K.Arm / 2
	for i, pair in chevrons do
		local d = (i - 1) * K.Spacing + slide
		if d > reach then
			pair.Left.Transparency = 1
			pair.Right.Transparency = 1
		else
			local base = CFrame.lookAt(foot + unit * d, foot + unit * d + unit)
			local fade = 0.15 + 0.85 * math.clamp(d / math.max(reach, 1), 0, 1) ^ 2
			pair.Left.CFrame = base * CFrame.new(-half, 0, half) * CFrame.Angles(0, -math.rad(45), 0)
			pair.Right.CFrame = base * CFrame.new(half, 0, half) * CFrame.Angles(0, math.rad(45), 0)
			pair.Left.Transparency = fade
			pair.Right.Transparency = fade
		end
	end
end

---------------------------------------------------------------------
-- Entradas
---------------------------------------------------------------------

local function applyStep(newStep: number, popped: boolean)
	local changed = newStep ~= step
	step = newStep
	if changed then
		target = nil
		targetStep = 0
		if arrowTween then
			arrowTween:Cancel()
			arrowTween = nil
		end
	end
	if not visible() then
		clearWorld()
	end
	render(popped and changed and visible())
end

function TutorialUI.SetStep(newStep: any)
	local n = tonumber(newStep)
	if n then
		applyStep(math.clamp(math.floor(n), 1, DONE), true)
	end
end

function TutorialUI.Update(snapshot: any)
	if type(snapshot) ~= "table" then
		return
	end
	wallet = tonumber(snapshot.Wallet) or wallet
	plotIndex = tonumber(snapshot.PlotIndex) or plotIndex
	local n = tonumber(snapshot.Tutorial)
	if n then
		-- 0 = jogador novo = passo 1
		applyStep(math.clamp(math.floor(math.max(1, n)), 1, DONE), false)
	else
		render(false)
	end
end

function TutorialUI.SetTop(y: number)
	topY = y
	if pill then
		pill.Position = UDim2.new(0.5, 0, 0, y)
	end
end

function TutorialUI.Start(visibleCallback: ((boolean, number) -> ())?)
	onVisible = visibleCallback
	local screen = UI.create("ScreenGui", {
		Name = "AvenidaTutorial",
		ResetOnSpawn = false,
		IgnoreGuiInset = true,
		DisplayOrder = 5, -- acima do HUD (0), abaixo dos painéis (10) e dos avisos (20)
		ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
		Parent = player:WaitForChild("PlayerGui"),
	})
	gui = screen
	local frame = UI.create("Frame", {
		Name = "Pill",
		AnchorPoint = Vector2.new(0.5, 0),
		BackgroundColor3 = C.Panel,
		Position = UDim2.new(0.5, 0, 0, topY),
		Size = UDim2.fromOffset(T.PillW, T.PillH),
		Visible = false,
		Parent = screen,
	}, { UI.corner(T.PillH // 2), UI.border(color(T.Chevron.Color), 3) })
	UI.autoScale(frame)
	pill = frame
	mainLabel = UI.label({
		Name = "Text",
		Position = UDim2.fromOffset(12, 5),
		Size = UDim2.new(1, -24, 1, -10),
		Text = "",
		TextXAlignment = Enum.TextXAlignment.Left,
		StrokeThickness = 2,
		Parent = frame,
	})
	progressLabel = UI.label({
		Name = "Progress",
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.new(1, -16, 0, 5),
		Size = UDim2.new(0, T.ProgressW, 1, -10),
		Text = "",
		TextColor3 = C.Gold,
		TextXAlignment = Enum.TextXAlignment.Right,
		StrokeThickness = 2,
		Visible = false,
		Parent = frame,
	})
	buildUiArrow(screen)

	RunService.Heartbeat:Connect(function()
		local ok, err = pcall(function()
			updateWorld()
			updateUiArrow()
		end)
		if not ok then
			warn("[TutorialUI]", err)
			clearWorld() -- recomeça limpo no próximo quadro (não deixa peças soltas)
		end
	end)
	render(false)
end

return TutorialUI
