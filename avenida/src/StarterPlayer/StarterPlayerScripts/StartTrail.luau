--[[
	StartTrail (ModuleScript em StarterPlayer > StarterPlayerScripts)
	O começo de quem é novo, na tela (Config.Start; as contas no Shared/StartRules), só para ele: as notas que caíram do saco na fuga, no caminho
	até a loja do tutorial, e o risco dourado de cada pé enquanto ele está com o turbo.
	O servidor (Game/Newcomer) decide, por dois atributos do jogador: Trail = as notas que ele já pegou (nil = não há notas no chão) e Turbo =
	ainda corre mais. A tela pega a nota na hora em que ele encosta (ela voa para o corpo, o som sobe um tom e o "+$" soma); se o servidor não
	confirmar em Config.Start.Wait segundos, ela volta para o chão. O dinheiro é sempre o do servidor.
	As notas acendem quando ele aparece no fim da cena de abertura (o atributo Landed, do Cutscenes) ou, sem a cena, quando a tela de título sai.
	Menos movimento: paradas, de frente para quem vem. Gráficos leves: sem o brilho no chão, os riscos e as estrelinhas.
	  StartTrail.Start()
	  StartTrail.Guiding()   - true = há notas perto dele mostrando o caminho (o TutorialUI troca as setas do chão por elas)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local HeistBook = require(Shared:WaitForChild("HeistBook"))
local StartRules = require(Shared:WaitForChild("StartRules"))
local FX = require(script.Parent:WaitForChild("FX"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local Wayfinder = require(script.Parent:WaitForChild("Wayfinder"))

local StartTrail = {}

local S = Config.Start
local L = S.Look
local player = Players.LocalPlayer

type Note = {
	Model: Model,
	Parts: { BasePart },
	Rel: { CFrame }, -- cada peça em relação ao meio da nota, no tamanho certo
	Size: { Vector3 },
	Glow: BasePart?,
	At: CFrame, -- o meio dela, de frente para quem vem
	Born: number, -- quando começou a crescer
	Grown: boolean,
	Taken: number?, -- a tela pegou (o relógio)
	From: CFrame?, -- de onde saiu voando
	Gone: boolean?, -- já sumiu
}

local folder: Folder? = nil
local notes: { [number]: Note } = {}
local points: { StartRules.Point } = {}
local last: Vector3? = nil -- onde ele estava no quadro anterior
local leaving: number? = nil -- o servidor recolheu as notas: encolhem e somem
local taken = 0 -- as do servidor e as que a tela acabou de pegar
local guiding = false

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

local function low(): boolean
	return player:GetAttribute("LowGfx") == true
end

local function rootNow(): BasePart?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

-- já é o jogo? (a cena de abertura mostrou o boneco, ou não há tela de título)
local function landed(): boolean
	if player:GetAttribute("Landed") == true then
		return true
	end
	local gui = player:FindFirstChildOfClass("PlayerGui")
	return gui ~= nil and gui:FindFirstChild("AvenidaTitle") == nil
end

---------------------------------------------------------------------
-- As notas no chão
---------------------------------------------------------------------

-- a nota do Blender (NotaChao); se ela ainda não foi enviada, uma de peças, do mesmo tamanho: comprida em X, de pé, de frente para Z
local function noteModel(): Model
	local made = FX.Prop("NotaChao")
	if made then
		made:ScaleTo(made:GetScale() * L.Scale)
		return made
	end
	local model = Instance.new("Model")
	model.Name = "NotaChao"
	local function piece(size: Vector3, color: { number }, neon: boolean?)
		local part = FX.Block(model, size, color)
		if neon then
			part.Material = Enum.Material.Neon
		end
		return part
	end
	piece(Vector3.new(3.3, 1.8, 0.3), L.Bill)
	piece(Vector3.new(2.9, 1.4, 0.36), L.Pale, true)
	piece(Vector3.new(2.6, 1.1, 0.42), L.Bill)
	local seal = FX.Block(model, Vector3.new(0.52, 0.95, 0.95), L.Gold, Enum.PartType.Cylinder)
	seal.CFrame = CFrame.Angles(0, math.rad(90), 0)
	model.WorldPivot = CFrame.identity
	model:ScaleTo(L.Scale)
	return model
end

-- a altura do chão embaixo do ponto (o piso da loja é mais alto que a calçada)
local function groundAt(x: number, z: number, y: number): number
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	local skip: { Instance } = {}
	for _, other in Players:GetPlayers() do
		if other.Character then
			table.insert(skip, other.Character)
		end
	end
	params.FilterDescendantsInstances = skip
	params.RespectCanCollide = true
	local hit = Workspace:Raycast(Vector3.new(x, y + L.Above, z), Vector3.new(0, -L.Above - 12, 0), params)
	return if hit then hit.Position.Y else y
end

local function clear()
	if folder then
		folder:Destroy()
	end
	folder, leaving, guiding, last = nil, nil, false, nil
	table.clear(notes)
	table.clear(points)
end

-- põe no chão as que faltam, do ponto em que ele nasce até a loja
local function build(mask: number, now: number): boolean
	local spawn, shop = Wayfinder.Find("Base"), HeistBook.Find(Config.Tutorial.TargetShop)
	if not (spawn and shop) then
		return false
	end
	clear()
	local home = spawn.WorldPosition
	points = StartRules.Trail({ X = home.X, Z = home.Z }, shop.At)
	local parent = UI.create("Folder", { Name = "AvenidaStartTrail", Parent = Workspace })
	folder = parent
	local lit = 0
	for i, p in points do
		if StartRules.Has(mask, i) then
			continue
		end
		lit += 1
		local a, b = points[math.max(i - 1, 1)], points[math.min(i + 1, #points)]
		local floor = groundAt(p.X, p.Z, home.Y)
		local at = Vector3.new(p.X, floor + L.Lift, p.Z)
		local frame = CFrame.lookAt(at, at - Vector3.new(b.X - a.X, 0, b.Z - a.Z))
		local model = noteModel()
		local note: Note = { Model = model, Parts = {}, Rel = {}, Size = {}, At = frame, Born = now + (lit - 1) * L.Wave, Grown = false }
		local pivot = model:GetPivot()
		for _, d in model:GetDescendants() do
			if d:IsA("BasePart") then
				table.insert(note.Parts, d)
				table.insert(note.Rel, pivot:ToObjectSpace(d.CFrame))
				table.insert(note.Size, d.Size)
			end
		end
		if not low() then
			local G = L.Glow
			local glow = FX.Block(parent, Vector3.new(0.08, G.Size, G.Size), G.Color, Enum.PartType.Cylinder)
			glow.Name, glow.Material, glow.Transparency = "Glow", Enum.Material.Neon, 1
			glow.CFrame = CFrame.new(p.X, floor + 0.05, p.Z) * CFrame.Angles(0, 0, math.rad(90))
			note.Glow = glow
		end
		notes[i] = note
	end
	return true
end

-- como a nota está agora: gira e flutua, cada uma um pouco depois da outra, com a cara um pouco para cima (é de lá que a câmera olha)
local function pose(i: number, note: Note, now: number, still: boolean): CFrame
	local lean = CFrame.Angles(math.rad(L.Tilt), 0, 0)
	if still then
		return note.At * lean
	end
	local lift = math.sin(now * 2 * math.pi / L.BobTime + i * 0.8) * L.Bob
	return note.At * CFrame.new(0, lift, 0) * CFrame.Angles(0, math.rad(now * L.Spin + i * 28), 0) * lean
end

-- crescendo ou encolhendo em volta do meio dela
local function scaled(note: Note, size: number, frame: CFrame)
	local k = math.max(size, 0.02)
	for n, part in note.Parts do
		local rel = note.Rel[n]
		part.Size = note.Size[n] * k
		part.CFrame = frame * CFrame.new(rel.Position * k) * rel.Rotation
	end
	if not note.Model.Parent then
		note.Model.Parent = folder
	end
end

local function gone(note: Note)
	note.Gone = true
	note.Model.Parent = nil
	if note.Glow then
		note.Glow.Transparency = 1
	end
end

---------------------------------------------------------------------
-- "+$12": soma as notas em cima da cabeça
---------------------------------------------------------------------

local sum, sumAt = 0, -1e9
local sumGui: BillboardGui? = nil
local sumLabel: TextLabel? = nil

local function addSum(root: BasePart, now: number)
	local W = S.Sum
	sum = if now - sumAt > W.Hold + W.Fade then S.Value else sum + S.Value
	sumAt = now
	local gui, label = sumGui, sumLabel
	if not (gui and label and gui.Parent) then
		gui = UI.create("BillboardGui", { Name = "AvenidaStartSum", AlwaysOnTop = true, LightInfluence = 0, ResetOnSpawn = false, StudsOffsetWorldSpace = Vector3.new(0, W.Up, 0) })
		label = UI.label({ Name = "Text", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(1, 0.8), Font = UI.TitleFont, TextColor3 = UI.Colors.Gain, StrokeThickness = 3.5, Parent = gui });
		(gui :: BillboardGui).Parent = player:FindFirstChildOfClass("PlayerGui")
		sumGui, sumLabel = gui, label
	end
	if gui and label then
		local scale = UI.currentScale()
		gui.Adornee, gui.Enabled, gui.Size = root, true, UDim2.fromOffset(W.W * scale, W.H * scale)
		label.Text = "+$" .. sum
		UI.pulse(label, 0.3)
	end
end

local function paintSum(now: number)
	local gui, label = sumGui, sumLabel
	if not (gui and label and gui.Enabled) then
		return
	end
	local k = math.clamp((now - sumAt - S.Sum.Hold) / S.Sum.Fade, 0, 1)
	label.TextTransparency = k
	local stroke = label:FindFirstChildOfClass("UIStroke")
	if stroke then
		stroke.Transparency = k
	end
	gui.Enabled = k < 1
end

---------------------------------------------------------------------
-- Os riscos dourados dos pés
---------------------------------------------------------------------

local streaks: { Trail } = {} -- um de cada pé
local streakRoot: BasePart? = nil

local function updateStreak(root: BasePart?)
	local wants = player:GetAttribute("Turbo") == true and root ~= nil and landed() and not low()
	if #streaks > 0 and (not wants or streakRoot ~= root or not streaks[1].Parent) then
		for _, streak in streaks do
			for _, end_ in { streak.Attachment0, streak.Attachment1 } do
				(end_ :: Attachment):Destroy()
			end
			streak:Destroy()
		end
		table.clear(streaks)
		streakRoot = nil
	end
	if not (wants and root) then
		return
	end
	local T = S.Streak
	if #streaks == 0 then
		local character = root.Parent
		local humanoid = character and character:FindFirstChildOfClass("Humanoid")
		local feet = root.Size.Y / 2 + (if humanoid then humanoid.HipHeight else 2)
		for _, side in { -1, 1 } do
			local ends = {}
			for k, high in { T.Up, T.Up + T.Width } do
				ends[k] = UI.create("Attachment", { Name = "TurboStreak", Position = Vector3.new(side * T.Side, high - feet, 0.5), Parent = root })
			end
			table.insert(streaks, UI.create("Trail", {
				Name = "TurboStreak", Attachment0 = ends[1], Attachment1 = ends[2], Lifetime = T.Life, MinLength = 0.2, LightEmission = 0.6, LightInfluence = 0, FaceCamera = true,
				Color = ColorSequence.new(rgb(T.Color), rgb(T.Tip)), Enabled = false, Parent = root,
				Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, T.Alpha), NumberSequenceKeypoint.new(1, 1) }),
				WidthScale = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(1, 0.2) }),
			}))
		end
		streakRoot = root
	end
	local flat = root.AssemblyLinearVelocity * Vector3.new(1, 0, 1)
	local character = root.Parent :: Instance
	for _, streak in streaks do
		streak.Enabled = flat.Magnitude > T.Least and character:GetAttribute("Skate") ~= true and character:GetAttribute("Hidden") ~= true
	end
end

---------------------------------------------------------------------
-- O quadro
---------------------------------------------------------------------

local function take(i: number, note: Note, root: BasePart, now: number)
	note.Taken, note.From = now, pose(i, note, now, UI.lessMotion())
	taken = StartRules.Add(taken, i)
	addSum(root, now)
	FX.Sound("Grab_Comum", nil, S.Volume, StartRules.Pitch(S.Notes - StartRules.Left(taken)))
	if note.Glow then
		note.Glow.Transparency = 1
	end
	if not low() then
		FX.Puff(CFrame.new(note.At.Position) * CFrame.Angles(math.rad(90), 0, 0), S.Spark)
	end
end

local function step(now: number)
	local root = rootNow()
	updateStreak(root)
	paintSum(now)
	local mask = tonumber(player:GetAttribute("Trail"))
	if not folder then
		guiding = false
		if not (mask and root and landed()) or StartRules.Left(mask) == 0 or not build(mask, now) then
			return
		end
		taken = mask
	elseif not mask and not leaving then
		leaving = now -- o malote já está na mão dele: as que sobraram encolhem
	end
	if leaving and now - leaving > L.Pop then
		clear()
		return
	end

	-- as que o servidor contou e as que a tela acabou de pegar
	if mask then
		taken = mask
		for i, note in notes do
			if note.Taken and not StartRules.Has(mask, i) then
				if now - note.Taken < S.Wait then
					taken = StartRules.Add(taken, i)
				else
					note.Taken, note.From, note.Gone, note.Grown, note.Born = nil, nil, false, false, now -- o servidor não viu: volta para o chão
				end
			end
		end
	end
	if root and mask then
		local at, before = root.Position, last or root.Position
		last = at
		if (at - before).Magnitude > S.Jump then
			before = at
		end
		local character = root.Parent :: Instance
		if character:GetAttribute("Knocked") ~= true then
			for _, i in StartRules.Sweep(points, taken, { X = before.X, Z = before.Z }, { X = at.X, Z = at.Z }, S.Reach) do
				local note = notes[i]
				if note and not note.Taken and now >= note.Born then
					take(i, note, root, now)
				end
			end
		end
		for i, note in notes do
			if not note.Taken and StartRules.Has(mask, i) then
				take(i, note, root, now) -- o servidor viu primeiro
			end
		end
		local near = StartRules.Near(points, taken, { X = at.X, Z = at.Z })
		guiding = near ~= nil and near <= S.Lost
	else
		guiding = false
	end

	local camera = Workspace.CurrentCamera
	local eye = if camera then camera.CFrame.Position else Vector3.zero
	local still = UI.lessMotion()
	local reach = if low() then L.Near / 2 else L.Near
	local parts, frames = {}, {}
	for i, note in notes do
		if note.Gone then
			continue
		end
		local grabbed = note.Taken
		if grabbed and note.From then
			-- voa para o meio do corpo, encolhendo
			local k = math.clamp((now - grabbed) / S.Look.Fly, 0, 1)
			if k >= 1 or not root then
				gone(note)
			else
				local to = root.CFrame * CFrame.new(0, 0.4, 0)
				scaled(note, 1 - 0.75 * k * k, (note.From :: CFrame):Lerp(to, k * k))
			end
		elseif leaving then
			local k = math.clamp((now - leaving) / L.Pop, 0, 1)
			scaled(note, (1 - k) ^ 2, pose(i, note, now, still))
			if note.Glow then
				note.Glow.Transparency = 1
			end
		elseif not note.Grown then
			local size = StartRules.Grow(1, now - note.Born)
			if size > 0 then
				note.Grown = now - note.Born >= L.Pop
				scaled(note, if note.Grown then 1 else size, pose(i, note, now, still))
				if note.Glow then
					note.Glow.Transparency = 1 - (1 - L.Glow.Alpha) * math.min(size, 1)
				end
			end
		elseif not still and (note.At.Position - eye).Magnitude < reach then
			local frame = pose(i, note, now, false)
			for k, part in note.Parts do
				table.insert(parts, part)
				table.insert(frames, frame * note.Rel[k])
			end
		end
	end
	if #parts > 0 then
		Workspace:BulkMoveTo(parts, frames, Enum.BulkMoveMode.FireCFrameChanged)
	end
end

function StartTrail.Guiding(): boolean
	return guiding
end

function StartTrail.Start()
	local warned = false
	local conn: RBXScriptConnection? = nil
	conn = RunService.Heartbeat:Connect(function()
		local ok, err = pcall(step, os.clock())
		if not ok and not warned then
			warned = true
			warn("[StartTrail]", err)
		end
	end)
	-- quem já passou do começo não precisa deste laço: sem turbo, sem notas e com o save carregado, ele para
	task.spawn(function()
		while conn do
			task.wait(2)
			local over = player:GetAttribute("Loaded") == true and player:GetAttribute("Turbo") == nil and player:GetAttribute("Trail") == nil
			if over and landed() and not folder and #streaks == 0 and (tonumber(player:GetAttribute("Tutorial")) or 0) > S.Steps then
				conn:Disconnect()
				conn = nil
				if sumGui then
					sumGui:Destroy()
				end
			end
		end
	end)
end

return StartTrail
