--[[
	TreadmillRun (ModuleScript em StarterPlayer > StarterPlayerScripts): correr na própria esteira.
	Quem mexe o personagem de um jogador é a tela dele, então é aqui que a esteira o segura no lugar:
	  • a cada quadro, em cima da própria lona e andando para o painel (TreadmillLook.Faces: o direcional do celular pode estar torto), a
	    lona ganha, só nesta tela, a velocidade contrária à dele (AssemblyLinearVelocity, a esteira rolante do Roblox) e um puxão para o
	    meio: ele corre parado. Para trás ou para o lado a lona para e ele desce andando;
	  • avisa o servidor (remoto TreadmillRun): true na hora e a cada Refresh segundos, false quando para. Quem enche a barra e sobe o
	    nível é o servidor, que confere que ele está mesmo em cima da lona dele;
	  • se a animação de correr do personagem não tocar (parado no mundo, o Roblox pode achar que ele está parado), toca a dele mesmo;
	  • a barra embaixo da tela enquanto ele está na esteira: a velocidade de agora, bem grande, e a do próximo nível; o nome da esteira, o
	    nível, quanto falta e qual é a próxima esteira a liberar;
	  • a cada passo (Step.Every) sobe um "+10" com o tênis: é o que a barra encheu nesse tempo, em pontos (TreadmillLook.StepPoints);
	  • a placa de melhorar o treino ao lado da própria esteira (só o dono vê): quanto treina agora e depois, o preço e o botão, que faz a
	    mesma compra do painel da base; com dinheiro para comprar, um "!" pula em cima dela;
	  • a festa de cada nível (Level): o letreiro com a velocidade nova; quando chega uma esteira nova, maior e com confete.
	  TreadmillRun.Start(screenGui)
	  TreadmillRun.Update(snapshot)   o State novo (o dinheiro e a esteira comprada: a placa)
	  TreadmillRun.Level(data)   o Event "TreadmillLevel" { level, speed, from, stage? }
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local AssetIds = require(Shared:WaitForChild("AssetIds"))
local Format = require(Shared:WaitForChild("Format"))
local Locale = require(Shared:WaitForChild("Locale"))
local PurchaseRules = require(Shared:WaitForChild("PurchaseRules"))
local TreadmillLook = require(Shared:WaitForChild("TreadmillLook"))
local TreadmillRules = require(Shared:WaitForChild("TreadmillRules"))
local FX = require(script.Parent:WaitForChild("FX"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local TreadmillFX = require(script.Parent:WaitForChild("TreadmillFX"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local TreadmillRun = {}

local C = UI.Colors
local S = Config.FX.Treadmill
local B = S.Bar
local player = Players.LocalPlayer

type Sign = { folder: Folder, gui: SurfaceGui, title: TextLabel, gain: TextLabel, button: TextButton, alert: BillboardGui, model: Model }
type Card = { frame: Frame, title: TextLabel, level: TextLabel, speed: TextLabel, after: TextLabel, goal: TextLabel, fill: Frame, points: TextLabel }

local gui: ScreenGui? = nil
local card: Card? = nil
local remote: RemoteEvent? = nil
local belt: BasePart? = nil -- a lona da própria base
local model: Model? = nil
local running = false
local toldAt = 0
local track: AnimationTrack? = nil
local trackOf: Animator? = nil
local steppedAt = 0
local snapshot: any = nil
local sign: Sign? = nil
local random = Random.new()

local function speedText(speed: number): string
	return Format.Number(speed, if speed % 1 == 0 then 0 else 1, "", if Locale.Language() == "pt" then "," else ".")
end

local function nameOf(stage: number): string
	return Locale.T("TREAD_NAME_" .. stage)
end

-- a própria base é a que tem o atributo Owner com o número dele
local function findBelt()
	local plots = workspace:FindFirstChild("Plots")
	local found: BasePart?, owner: Model? = nil, nil
	for _, plot in if plots then plots:GetChildren() else {} do
		if plot:GetAttribute("Owner") == player.UserId then
			local built = plot:FindFirstChild("Built")
			local m = built and built:FindFirstChild("Treadmill")
			local b = m and m:FindFirstChild("Belt")
			if m and m:IsA("Model") and b and b:IsA("BasePart") then
				found, owner = b, m
			end
		end
	end
	belt, model = found, owner
end

-- onde ele está na lona (no frame dela), ou nil fora dela. No pulo continua valendo
local function spot(b: BasePart, root: BasePart): Vector3?
	local at = b.CFrame:PointToObjectSpace(root.Position)
	local half = b.Size / 2
	if math.abs(at.X) <= half.X + 0.4 and math.abs(at.Z) <= half.Z + 0.4 and at.Y > half.Y and at.Y < half.Y + 9 then
		return at
	end
	return nil
end

-- a animação de correr do próprio personagem (a do Animate), quando a do Roblox não toca sozinha
local function animate(character: Model, humanoid: Humanoid, on: boolean)
	local animator = humanoid:FindFirstChildOfClass("Animator")
	if not on or not animator then
		if track and track.IsPlaying then
			track:Stop(0.15)
		end
		return
	end
	local source = character:FindFirstChild("Animate")
	local folder = source and (source:FindFirstChild("run") or source:FindFirstChild("walk"))
	local animation = folder and folder:FindFirstChildOfClass("Animation")
	if not (animation and animation:IsA("Animation")) then
		return
	end
	if trackOf ~= animator then
		trackOf, track = animator, nil
	end
	local walk = source and source:FindFirstChild("walk")
	local walking = walk and walk:FindFirstChildOfClass("Animation")
	for _, other in animator:GetPlayingAnimationTracks() do
		local id = other.Animation and other.Animation.AnimationId
		if other ~= track and other.WeightTarget > 0.1 and (id == animation.AnimationId or (walking and walking:IsA("Animation") and id == walking.AnimationId)) then
			if track and track.IsPlaying then
				track:Stop(0.15) -- a do Roblox tocou: a nossa sai
			end
			return
		end
	end
	if not track then
		local made = animator:LoadAnimation(animation)
		made.Looped = true
		made.Priority = Enum.AnimationPriority.Movement
		track = made
	end
	local mine = track :: AnimationTrack
	if not mine.IsPlaying then
		mine:Play(0.15)
	end
	mine:AdjustSpeed(humanoid.WalkSpeed / Config.Treadmill.Base)
end

local function tell(on: boolean)
	local now = os.clock()
	if remote and (on ~= running or (on and now - toldAt >= S.Refresh)) then
		toldAt = now
		remote:FireServer(on)
	end
	running = on
end

-- um "+10" com o tênis, que pula perto do corredor e sobe
local function pop(root: BasePart, tier: number, tone: Color3)
	local P = S.Step
	local side = root.CFrame.RightVector * random:NextNumber(-P.Spread, P.Spread)
	local from = side + Vector3.new(0, random:NextNumber(P.High[1], P.High[2]), 0)
	local tag = Instance.new("BillboardGui")
	tag.Name = "StepPop"
	tag.Size = UDim2.fromOffset(P.W, P.H)
	tag.StudsOffsetWorldSpace = from
	tag.LightInfluence = 0
	tag.AlwaysOnTop = true
	tag.MaxDistance = P.Far
	tag.Adornee = root
	local icon = Instance.new("ImageLabel")
	icon.BackgroundTransparency = 1
	icon.Size = UDim2.new(0, P.H, 1, 0)
	icon.Image = AssetIds.tenis or AssetIds.esteira
	icon.ScaleType = Enum.ScaleType.Fit
	icon.Parent = tag
	local label = UI.label({
		Name = "Text", Position = UDim2.fromOffset(P.H + 4, 0), Size = UDim2.new(1, -P.H - 4, 1, 0), TextXAlignment = Enum.TextXAlignment.Left, TextColor3 = tone, StrokeThickness = 3,
		Text = "+" .. TreadmillLook.StepPoints(TreadmillRules.Rate(tier)), Parent = tag,
	})
	tag.Parent = root
	local out = TweenInfo.new(P.Life * 0.4, Enum.EasingStyle.Linear, Enum.EasingDirection.In, 0, false, P.Life * 0.6)
	local stroke = label:FindFirstChildOfClass("UIStroke")
	TweenService:Create(label, out, { TextTransparency = 1 }):Play()
	TweenService:Create(icon, out, { ImageTransparency = 1 }):Play()
	if stroke then
		TweenService:Create(stroke, out, { Transparency = 1 }):Play()
	end
	if not UI.lessMotion() then
		UI.popIn(label)
		TweenService:Create(tag, TweenInfo.new(P.Life, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { StudsOffsetWorldSpace = from + Vector3.new(0, P.Rise, 0) }):Play()
	end
	task.delay(P.Life + 0.05, tag.Destroy, tag)
end

local function dropSign()
	if sign then
		sign.gui:Destroy()
		sign.folder:Destroy()
		sign = nil
	end
end

local function paintSign()
	local s = sign
	if not s then
		return
	end
	local tier = if type(snapshot) == "table" then TreadmillRules.TierOf(snapshot) else tonumber(s.model:GetAttribute("Tier")) or 1
	local price = TreadmillRules.TierPrice(tier + 1)
	local now = TreadmillLook.StepPoints(TreadmillRules.Rate(tier))
	s.title.Text = Locale.T(if price then "TREAD_SIGN" else "TREAD_SIGN_MAX")
	s.gain.Text = if price
		then Locale.T("TREAD_SIGN_GAIN", { now = now, next = TreadmillLook.StepPoints(TreadmillRules.Rate(tier + 1)) })
		else Locale.T("TREAD_STEP", { n = now })
	s.button.Visible = price ~= nil
	local can = price ~= nil and type(snapshot) == "table" and PurchaseRules.Validate(snapshot, "Treadmill", nil) == true
	s.alert.Enabled = can
	s.button.BackgroundColor3 = if can then C.Buy else C.Track
	local caption = s.button:FindFirstChildOfClass("TextLabel")
	if caption and price and s.button:GetAttribute("Busy") ~= true then
		caption.Text = PanelKit.Money(price)
	end
end

-- a placa ao lado da própria esteira: dois pés, a chapa e a tela nela; some e volta com a base
local function buildSign(m: Model, b: BasePart)
	dropSign()
	local P = S.Sign
	local L = Config.PlotLook.Treadmill.Belt
	local frame = b.CFrame * CFrame.new(-(L.X0 + L.X1) / 2, b.Size.Y / 2 - L.Top, 0) * CFrame.new(P.X, 0, P.Z) * CFrame.Angles(0, math.rad(P.Turn + 180), 0)
	local folder = Instance.new("Folder")
	folder.Name = "TreadmillSign"
	local function block(name: string, size: Vector3, at: CFrame, tone: Color3): Part
		local p = Instance.new("Part")
		p.Name, p.Size, p.CFrame, p.Color = name, size, frame * at, tone
		p.Material = Enum.Material.SmoothPlastic
		p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery = true, false, false, false
		p.Parent = folder
		return p
	end
	for _, side in { -1, 1 } do
		local foot = block("Foot", Vector3.new(P.Up + 0.4, 0.42, 0.42), CFrame.new(side * P.W * 0.32, P.Up / 2, 0.12) * CFrame.Angles(0, 0, math.pi / 2), C.Night)
		foot.Shape = Enum.PartType.Cylinder
	end
	block("Rim", Vector3.new(P.W + 0.4, P.H + 0.4, 0.3), CFrame.new(0, P.Up + P.H / 2, 0.1), C.Action)
	local board = block("Board", Vector3.new(P.W, P.H, 0.3), CFrame.new(0, P.Up + P.H / 2, 0), C.Night)
	board.CanQuery = true -- o toque na tela da placa
	folder.Parent = FX.Folder()
	local screen = Instance.new("SurfaceGui")
	screen.Name = "TreadmillSign"
	screen.Face = Enum.NormalId.Front
	screen.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	screen.PixelsPerStud = 60
	screen.LightInfluence = 0
	screen.MaxDistance = P.Far
	screen.ResetOnSpawn = false
	screen.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	screen.Adornee = board
	local title = UI.label({ Name = "Title", Position = UDim2.fromScale(0.05, 0.06), Size = UDim2.fromScale(0.9, 0.25), Text = "", TextColor3 = C.Action, Parent = screen })
	local gain = UI.label({ Name = "Gain", Position = UDim2.fromScale(0.05, 0.33), Size = UDim2.fromScale(0.9, 0.2), Text = "", TextColor3 = C.Gain, Parent = screen })
	local button: TextButton
	button = UI.button({
		Name = "Buy", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0.58), Size = UDim2.fromScale(0.8, 0.34), BackgroundColor3 = C.Buy, Parent = screen,
	}, "", function()
		PanelKit.Buy(button, "Treadmill", nil, snapshot)
		paintSign() -- o State novo chega antes da resposta da compra: sem isto ficava o preço antigo no botão
	end)
	local alert = Instance.new("BillboardGui")
	alert.Name = "Alert"
	alert.Size = UDim2.fromScale(2, 2.6)
	alert.StudsOffsetWorldSpace = Vector3.new(0, P.H / 2 + 1.7, 0)
	alert.LightInfluence = 0
	alert.MaxDistance = P.Far
	alert.Adornee = board
	alert.Enabled = false
	UI.label({ Name = "Text", Size = UDim2.fromScale(1, 1), Text = "!", Font = UI.TitleFont, TextColor3 = C.Danger, StrokeThickness = 4, Parent = alert })
	alert.Parent = board
	if not UI.lessMotion() then
		TweenService:Create(alert, TweenInfo.new(0.45, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true), { StudsOffsetWorldSpace = Vector3.new(0, P.H / 2 + 2.3, 0) }):Play()
	end
	screen.Parent = player:WaitForChild("PlayerGui")
	sign = { folder = folder, gui = screen, title = title, gain = gain, button = button, alert = alert, model = m }
	paintSign()
end

function TreadmillRun.Update(data: any)
	snapshot = data
	paintSign()
end

local function show(standing: boolean)
	local c, m = card, model
	if not c then
		return
	end
	c.frame.Visible = standing and m ~= nil
	if not (standing and m) then
		return
	end
	local level = math.floor(tonumber(m:GetAttribute("Level")) or 0)
	local tone = Config.Treadmill.Stages[TreadmillLook.Stage(level)].Color
	local rgb = Color3.fromRGB(tone[1], tone[2], tone[3])
	c.title.Text = UI.upper(nameOf(TreadmillLook.Stage(level)))
	c.title.TextColor3 = rgb
	c.level.Text = tostring(level)
	c.speed.Text = speedText(TreadmillRules.Speed(level))
	c.after.Text = if TreadmillRules.Need(level) == nil then Locale.T("TREAD_SPEED_TOP") else Locale.T("TREAD_AFTER", { next = speedText(TreadmillRules.Speed(level + 1)) })
	local stage, at = TreadmillLook.Next(level)
	local need = TreadmillRules.Need(level)
	c.points.Text = if need then Format.Short(TreadmillLook.Points(tonumber(m:GetAttribute("Bar")) or 0)) .. " / " .. Format.Short(TreadmillLook.Points(need)) else ""
	c.goal.Text = if not running
		then Locale.T("TREAD_HINT")
		elseif stage then Locale.T("TREAD_GOAL", { name = nameOf(stage), level = at })
		else Locale.T("TREAD_MAX")
	c.goal.Text, c.after.Text = UI.upper(c.goal.Text), UI.upper(c.after.Text)
	c.goal.TextColor3 = if running then C.White else C.Action
	local progress = TreadmillRules.Progress(level, tonumber(m:GetAttribute("Bar")) or 0)
	-- a geleia usa a cor da esteira bem viva (as velhas são desbotadas)
	local hue, strong = rgb:ToHSV()
	c.fill(progress, if strong < 0.2 then C.Action else Color3.fromHSV(hue, math.max(strong, 0.86), 1), if progress >= c.last then 0.25 else nil) -- nível novo: volta do começo, sem andar para trás
	c.last = progress
end

local function build(screen: ScreenGui)
	local touch = UserInputService.TouchEnabled
	local frame = UI.create("Frame", {
		Name = "TreadmillBar", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -(if touch then B.TouchBottom else B.Bottom)), Size = UDim2.fromOffset(B.W, B.H),
		BackgroundTransparency = 1, Visible = false, Parent = screen,
	})
	UI.autoScale(frame)
	local function text(name: string, x: number, y: number, w: number, h: number, props: { [string]: any }): TextLabel
		props.Name, props.Position, props.Size, props.Parent, props.Text, props.Font, props.ZIndex = name, UDim2.fromOffset(x, y), UDim2.fromOffset(w, h), props.Parent or frame, props.Text or "", UI.TitleFont, 8
		return UI.label(props)
	end
	local x = B.Medal + 2 -- tudo que não é a medalha
	local title = text("Title", x, 0, B.W - x - 14, 28, { TextXAlignment = Enum.TextXAlignment.Left, StrokeThickness = 4 })
	local rail, fill, arrows = Toy.Bar(frame, { Name = "Rail", Position = UDim2.fromOffset(B.Medal / 2, 28), Size = UDim2.fromOffset(B.W - B.Medal / 2, B.Tube) }, C.Action, Color3.fromHex("#2F8DFF"), true)
	local points = UI.label({ Name = "Points", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.54, 0.5), Size = UDim2.new(1, -110, 0, 30), Text = "", Font = UI.TitleFont, StrokeThickness = 3.5, ZIndex = 6, Parent = rail })
	-- a medalha com o nível, na ponta do tubo
	local medal = Toy.Image(frame, "Medal", "toy_medalha", { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(B.Medal / 2, 28 + B.Tube / 2), Size = UDim2.fromOffset(B.Medal, B.Medal), ZIndex = 7 })
	local level = text("Level", 16, 24, B.Medal - 32, 40, { StrokeThickness = 4, Parent = medal })
	-- embaixo do tubo: o tênis, a velocidade de agora e a do próximo nível; do outro lado, a esteira que vem depois
	local foot = 28 + B.Tube + 2
	UI.icon({ Name = "Icon", Position = UDim2.fromOffset(x, foot - 1), Size = UDim2.fromOffset(28, 28), ZIndex = 8, Parent = frame }, AssetIds.tenis or AssetIds.esteira, "")
	local speed = text("Speed", x + 32, foot, 50, 24, { StrokeThickness = 3, TextColor3 = Color3.fromHex("#5FE1FF"), TextXAlignment = Enum.TextXAlignment.Left })
	local after = text("After", x + 84, foot, 92, 24, { TextColor3 = C.Gain, StrokeThickness = 3, TextXAlignment = Enum.TextXAlignment.Left })
	local goal = text("Goal", x + 178, foot + 1, B.W - x - 190, 22, { StrokeThickness = 3, TextXAlignment = Enum.TextXAlignment.Right })
	card = { frame = frame, title = title, level = level, medal = medal, speed = speed, after = after, goal = goal, fill = fill, arrows = arrows, points = points, last = 0 }
end

function TreadmillRun.Level(data: any)
	local level = math.floor(tonumber(data.level) or 0)
	local speed, from = tonumber(data.speed) or TreadmillRules.Speed(level), tonumber(data.from) or TreadmillRules.Speed(level - 1)
	local stage = tonumber(data.stage)
	FX.Sound(if stage then "Legendary" else "LevelUp") -- só o dono recebe o Event: sem posição
	local screen = gui
	if not screen then
		return
	end
	local old = screen:FindFirstChild("TreadmillUp")
	if old then
		old:Destroy()
	end
	local time = if stage then S.NewTime else S.UpTime
	local size = if stage then 92 else 76
	local holder, fade = UI.burst(screen, "TreadmillUp", if stage then nameOf(stage) .. "!" else Locale.T("TREAD_UP", { level = level }), size, 0.27)
	UI.label({
		Name = "Speed", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 1, math.floor(size * 0.8)), Size = UDim2.new(1, 0, 0, 44), Font = UI.TitleFont, TextColor3 = C.Gain, StrokeThickness = 4,
		Text = if stage
			then Locale.T("TREAD_NEW_SUB", { now = speedText(speed) })
			else Locale.T("TREAD_NOW_NEXT", { now = speedText(from), next = speedText(speed) }),
		Parent = holder,
	})
	Juice.Punch(if stage then S.Punch else S.Punch / 2, 0.12)
	if stage then
		local row = Config.Treadmill.Stages[stage]
		Juice.Confetti(screen, 80, row and { Color3.fromRGB(row.Color[1], row.Color[2], row.Color[3]), Color3.fromRGB(row.Belt[1], row.Belt[2], row.Belt[3]), C.White })
	end
	task.delay(time, function()
		if holder.Parent then
			fade(0.25)
			local label = holder:FindFirstChild("Speed")
			if label then
				label:Destroy()
			end
			task.wait(0.3)
			holder:Destroy()
		end
	end)
end

local function step()
	local b, m = belt, model
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not (b and m and b.Parent and character and humanoid and root and root:IsA("BasePart")) then
		if running then
			tell(false)
		end
		return
	end
	local at = if humanoid.Health > 0 then spot(b, root) else nil
	local move = humanoid.MoveDirection
	local axis, side = b.CFrame.RightVector, b.CFrame.LookVector
	local on = at ~= nil and TreadmillLook.Faces(move.Magnitude, -move:Dot(axis))
	local push = Vector3.zero
	if on and at then
		push = -move * humanoid.WalkSpeed + axis * TreadmillLook.Center(at.X) - side * TreadmillLook.Center(at.Z)
		push = Vector3.new(push.X, 0, push.Z)
	end
	if (b.AssemblyLinearVelocity - push).Magnitude > 1e-3 then
		b.AssemblyLinearVelocity = push
	end
	if on ~= running then
		TreadmillFX.Rolling(m, if on then humanoid.WalkSpeed else nil)
	elseif on then
		TreadmillFX.Rolling(m, humanoid.WalkSpeed)
	end
	-- as setas de dentro da barra correm junto com a lona
	local arrows = card and card.arrows
	if on and arrows and not UI.lessMotion() then
		local tile = arrows.TileSize.X.Offset
		arrows.Position = UDim2.fromOffset(-tile + (os.clock() * humanoid.WalkSpeed * B.Belt) % tile, 0)
	end
	tell(on)
	animate(character, humanoid, on)
	if on and os.clock() - steppedAt >= S.Step.Every then
		steppedAt = os.clock()
		if TreadmillRules.Need(tonumber(m:GetAttribute("Level")) or 0) then -- no último nível a barra não enche mais
			pop(root, tonumber(m:GetAttribute("Tier")) or 1, C.Action)
		end
	end
end

function TreadmillRun.Start(screen: ScreenGui)
	gui = screen
	build(screen)
	remote = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("TreadmillRun", 20) :: any
	RunService.PreSimulation:Connect(function()
		local ok, err = pcall(step)
		if not ok then
			warn("[TreadmillRun]", err)
			belt = nil -- procura de novo na próxima volta, sem repetir o erro a cada quadro
		end
	end)
	while true do
		findBelt()
		if belt and model and (not sign or sign.model ~= model or not sign.folder.Parent) then
			local ok, err = pcall(buildSign, model, belt)
			if not ok then
				warn("[TreadmillRun] placa:", err)
				dropSign()
			end
		elseif not belt then
			dropSign()
		end
		local character = player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart")
		show(belt ~= nil and root ~= nil and root:IsA("BasePart") and spot(belt, root) ~= nil)
		task.wait(0.2)
	end
end

return TreadmillRun
