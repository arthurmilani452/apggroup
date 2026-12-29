--[[
	MugShot (ModuleScript em StarterPlayer > StarterPlayerScripts): a foto da delegacia. Caiu com o malote pela mão da polícia ou do segurança: um
	clarão, e a foto cai na tela com o boneco da própria pessoa segurando um papelão escrito à mão (o CRIME e o PREJUÍZO), uma pilha de coxinhas
	medindo a altura dela na parede e o carimbo batendo. Dura Config.MugShot.Life s (menos que o tempo no chão), sai com um toque em qualquer
	lugar (o toque continua valendo para o resto da tela) e aparece no máximo uma vez a cada Every s. A câmera não muda e nada fica bloqueado.
	  MugShot.Show(bag)      mostra a ficha desse malote { Kind, ShopId?, Item?, Amount }; devolve false se não dá agora
	  MugShot.Close()        tira na hora
	  MugShot.Brief(data, s) preso (Config.Jail): a ficha sai no escuro, antes da cela, e fica s segundos (JailScene); devolve false se não é a vez dela
	  MugShot.On.Knocked     o aviso do servidor { seconds, by, bag } (Combat.Knock)
	"Menos movimento": sem clarão, sem queda e sem batida; a foto só aparece e some.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local LevelRules = require(Shared:WaitForChild("LevelRules"))
local Locale = require(Shared:WaitForChild("Locale"))
local MugRules = require(Shared:WaitForChild("MugRules"))
local FX = require(script.Parent:WaitForChild("FX"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local MugShot = {}

local M = Config.MugShot
local HAND = Enum.Font.PermanentMarker -- a letra de canetão, com acento
local T = Locale.T
local rgb = SceneKit.Color

local localPlayer = Players.LocalPlayer
local last: number? = nil -- quando a última foto saiu
local current: { gui: ScreenGui, close: () -> () }? = nil

local function hand(props: { [string]: any }): TextLabel
	props.BackgroundTransparency, props.Font, props.TextScaled, props.BorderSizePixel = 1, HAND, true, 0
	return UI.create("TextLabel", props)
end

-- o boneco com o papelão, de frente, e a pilha de coxinhas que mede a altura; devolve onde o papelão ficou na foto (0 a 1) e a altura da pessoa
local function pose(view: ViewportFrame, aspect: number): ({ x: number, y: number, w: number, h: number }?, number)
	local character = localPlayer.Character
	local world = UI.create("WorldModel", { Parent = view })
	local statue = character and SceneKit.Statue(character, world)
	if not statue then
		return nil, 5.5
	end
	statue.Place(CFrame.identity, SceneKit.Rad(M.Pose))
	local function palm(side: string): Vector3
		local name = if statue.R6 then side .. " Arm" else side .. "Hand"
		local at, size = statue.At[name], statue.Size[name]
		if not at then
			return statue.Root.Position + Vector3.new(if side == "Right" then 1.2 else -1.2, 0, -1.4)
		end
		return at * Vector3.new(0, -size.Y * (if statue.R6 then 0.42 else 0.1), 0)
	end
	local right, left = palm("Right"), palm("Left")
	local mid = (right + left) / 2
	local wide = math.clamp(math.abs(right.X - left.X), 1.4, 5) + 2 * M.Plate.Wide
	local tall = wide * M.Plate.Tall
	-- pendurado nas duas mãos, pela beirada de cima: a ponta de cada mão aparece na frente dele
	local plate = CFrame.new(mid.X, mid.Y - tall * M.Plate.Grip, math.min(right.Z, left.Z) - M.Plate.In) * CFrame.Angles(0, 0, math.rad(M.Plate.Lean))
	local card = FX.Block(world, Vector3.new(wide, tall, 0.1), M.Card)
	card.CFrame = plate
	local under = FX.Block(world, Vector3.new(wide - 0.1, tall - 0.06, 0.08), { M.Card[1] * 0.8, M.Card[2] * 0.78, M.Card[3] * 0.72 }) -- a segunda folha: papelão de caixa
	under.CFrame = plate * CFrame.new(0.05, -0.07, 0.07)
	local head = statue.At.Head
	local crown = (if head then head.Y + statue.Size.Head.Y / 2 else statue.Tall) + M.Top
	local foot = plate.Y - tall / 2 - M.Foot
	local depth = (crown - foot) / 2 / math.tan(math.rad(M.Lens) / 2)
	-- o papelão inteiro também tem de caber dos lados
	depth = math.max(depth, wide * 1.12 / 2 / (math.tan(math.rad(M.Lens) / 2) * aspect))
	local eye = Vector3.new(mid.X * 0.4, foot + depth * math.tan(math.rad(M.Lens) / 2), plate.Z - depth)
	local camera = UI.create("Camera", { FieldOfView = M.Lens, CFrame = CFrame.lookAt(eye, eye + Vector3.zAxis), Parent = view })
	view.CurrentCamera = camera
	-- a régua: coxinhas empilhadas atrás da pessoa, do chão até passar da cabeça (só as que aparecem)
	local side = eye.X + (depth + 1.6) * math.tan(math.rad(M.Lens) / 2) * aspect * 0.76 -- a câmera olha para o +Z: a esquerda da foto é o +X
	for i = math.floor(foot / M.Coxinha), math.ceil(crown / M.Coxinha) do
		local model = FX.Prop("ItemCoxinha")
		if not model then
			break
		end
		local size = model:GetExtentsSize()
		model:ScaleTo(model:GetScale() * M.Coxinha / math.max(0.05, size.Y))
		model:PivotTo(CFrame.new(side, (i + 0.5) * M.Coxinha, plate.Z + 1.6) * CFrame.Angles(0, i * 1.3, math.rad(if i % 2 == 0 then 5 else -5)))
		model.Parent = world
	end
	local x, y = MugRules.Project(eye.X - plate.X, plate.Y - eye.Y, plate.Z - eye.Z, M.Lens, aspect)
	local span = 2 * (plate.Z - eye.Z) * math.tan(math.rad(M.Lens) / 2)
	return { x = x, y = y, w = wide / (span * aspect), h = tall / span }, statue.Tall
end

-- a foto inteira, parada; quem anima é o Show. Devolve (a foto, o carimbo, o visor)
function MugShot.Build(parent: Instance, bag: any): (Frame, Frame, ViewportFrame)
	local photo = UI.create("Frame", {
		Name = "Photo", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, M.Y), Size = UDim2.fromOffset(M.W, M.H), Rotation = M.Tilt, BackgroundTransparency = 1, Parent = parent,
	})
	local scale = UI.autoScale(photo)
	scale.Name = "Fit"
	Toy.Shadow(photo, 0.5, 16)
	local w = M.Window
	local window = UI.create("Frame", {
		Name = "Window", Position = UDim2.fromOffset(w[1] - 4, w[2] - 4), Size = UDim2.fromOffset(w[3] + 8, w[4] + 8), BackgroundColor3 = UI.Colors.White, BorderSizePixel = 0, ClipsDescendants = true, ZIndex = 1, Parent = photo,
	}, { UI.create("UIGradient", { Color = ColorSequence.new(rgb(M.Wall[1]), rgb(M.Wall[2])), Rotation = 90 }) })
	for i = 1, 5 do -- as linhas da parede da delegacia
		UI.create("Frame", { Name = "Line" .. i, Position = UDim2.new(0, 0, i / 5.5, 0), Size = UDim2.new(1, 0, 0, 3), BackgroundColor3 = UI.Colors.White, BackgroundTransparency = 0.45, BorderSizePixel = 0, Parent = window })
	end
	local view = UI.create("ViewportFrame", {
		Name = "Scene", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 2, Ambient = Color3.fromRGB(168, 160, 172), LightColor = Color3.fromRGB(255, 246, 226), LightDirection = Vector3.new(0.35, -0.7, 1), Parent = window,
	})
	local plate, tall = pose(view, (w[3] + 8) / (w[4] + 8))
	local at = plate or { x = 0.5, y = 0.72, w = 0.9, h = 0.5 }
	local note = UI.create("Frame", {
		Name = "Plate", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(at.x, at.y), Size = UDim2.fromScale(at.w * 0.9, at.h * 0.9), Rotation = -M.Plate.Lean, BackgroundTransparency = if plate then 1 else 0,
		BackgroundColor3 = rgb(M.Card), BorderSizePixel = 0, ZIndex = 3, Parent = window,
	})
	hand({ Name = "Head", Position = UDim2.fromScale(0.2, 0.01), Size = UDim2.fromScale(0.6, 0.22), Text = T("MUG_CRIME"), TextColor3 = rgb(M.Ink), ZIndex = 3, Parent = note })
	hand({ Name = "Crime", Position = UDim2.fromScale(0.01, 0.24), Size = UDim2.fromScale(0.98, 0.49), Text = T(MugRules.Crime(bag)), TextColor3 = rgb(M.Ink), TextWrapped = true, ZIndex = 3, Parent = note })
	hand({ Name = "Loss", Position = UDim2.fromScale(0.01, 0.75), Size = UDim2.fromScale(0.98, 0.25), Text = T("MUG_LOSS", { amount = SceneKit.Money(LevelRules.Bag(bag, LevelRules.Level({ Farm = localPlayer:GetAttribute("BaseLevel") }))) }), TextColor3 = rgb(M.Loss), ZIndex = 3, Parent = note })
	-- a fita crepe que segura a foto, a moldura branca por cima e a letra de caneta embaixo
	if AssetIds.toy_foto then
		Toy.Image(photo, "Paper", "toy_foto", { Size = UDim2.fromScale(1, 1), ZIndex = 4 })
	else
		UI.create("Frame", { Name = "Paper", Position = UDim2.fromOffset(0, w[2] + w[4]), Size = UDim2.new(1, 0, 1, -(w[2] + w[4])), BackgroundColor3 = UI.Colors.White, BorderSizePixel = 0, ZIndex = 4, Parent = photo })
	end
	UI.create("Frame", {
		Name = "Tape", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(M.W / 2, 8), Size = UDim2.fromOffset(120, 34), Rotation = 3, BackgroundColor3 = rgb(M.Tape), BackgroundTransparency = 0.2, BorderSizePixel = 0, ZIndex = 5, Parent = photo,
	})
	local below = w[2] + w[4] + 8
	hand({ Name = "Place", Position = UDim2.fromOffset(28, below + 8), Size = UDim2.fromOffset(M.W - 56, 40), Text = T("MUG_PLACE"), TextColor3 = rgb(M.Pen), TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 5, Parent = photo })
	hand({ Name = "Tall", Position = UDim2.fromOffset(28, below + 50), Size = UDim2.fromOffset(M.W - 56, 30), Text = T("MUG_TALL", { n = MugRules.Tall(tall) }), TextColor3 = rgb(M.Pen), TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 5, Parent = photo })
	local stamp = UI.create("Frame", {
		Name = "Stamp", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(M.W - 134, M.H - 50), Size = UDim2.fromOffset(222, 58), Rotation = -7, BackgroundTransparency = 1, ZIndex = 6, Parent = photo,
	}, { UI.corner(10), UI.border(rgb(M.Loss), 5), UI.create("UIScale", { Name = "Hit" }) })
	UI.create("TextLabel", { Name = "Text", Position = UDim2.fromOffset(12, 6), Size = UDim2.new(1, -24, 1, -12), BackgroundTransparency = 1, Font = UI.TitleFont, Text = T("MUG_STAMP"), TextColor3 = rgb(M.Loss), TextScaled = true, ZIndex = 6, Parent = stamp })
	return photo, stamp, view
end

function MugShot.Close()
	if current then
		current.close()
	end
end

function MugShot.Show(bag: any): boolean
	if current then
		return false
	end
	local still = SceneKit.Still()
	local gui = UI.create("ScreenGui", { Name = "SceneMugShot", DisplayOrder = M.DisplayOrder, IgnoreGuiInset = true, ResetOnSpawn = false, ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Parent = localPlayer:WaitForChild("PlayerGui") })
	local photo, stamp, view = MugShot.Build(gui, bag)
	local links: { RBXScriptConnection } = {}
	local alive, t0 = true, os.clock()
	local function finish(quick: boolean?)
		if not alive then
			return
		end
		alive = false
		current = nil
		for _, link in links do
			link:Disconnect()
		end
		if still or quick then
			gui:Destroy()
			return
		end
		TweenService:Create(photo, TweenInfo.new(M.Out, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Position = UDim2.fromScale(0.5, 1.5), Rotation = M.Tilt - 16 }):Play()
		task.delay(M.Out + 0.05, gui.Destroy, gui)
	end
	current = { gui = gui, close = finish }
	table.insert(links, UserInputService.InputBegan:Connect(function(input)
		local kind = input.UserInputType
		if os.clock() - t0 > M.Grace and (kind == Enum.UserInputType.Touch or kind == Enum.UserInputType.MouseButton1 or input.KeyCode == Enum.KeyCode.ButtonB or input.KeyCode == Enum.KeyCode.ButtonA or input.KeyCode == Enum.KeyCode.Space) then
			finish()
		end
	end))
	if not still then
		local flash = UI.create("Frame", { Name = "Flash", Size = UDim2.fromScale(1, 1), BackgroundColor3 = UI.Colors.White, BackgroundTransparency = 0.1, BorderSizePixel = 0, ZIndex = 20, Parent = gui })
		TweenService:Create(flash, TweenInfo.new(M.Flash, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { BackgroundTransparency = 1 }):Play()
		-- a foto cai na tela girando, como quem joga em cima da mesa
		photo.Position, photo.Rotation = UDim2.fromScale(0.5, M.Y - 0.16), M.Tilt + 15
		TweenService:Create(photo, TweenInfo.new(0.32, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Position = UDim2.fromScale(0.5, M.Y), Rotation = M.Tilt }):Play()
		local soft = view.Ambient
		view.Ambient = Color3.new(1, 1, 1)
		TweenService:Create(view, TweenInfo.new(M.Flash + 0.2), { Ambient = soft }):Play()
	end
	FX.Sound("UiTab", nil, 0.7, 0.7)
	stamp.Visible = still
	task.delay(M.Stamp, function()
		if not alive or still then
			return
		end
		stamp.Visible = true
		local hit = stamp:FindFirstChild("Hit") :: UIScale
		hit.Scale = 2.1
		TweenService:Create(hit, TweenInfo.new(0.13, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Scale = 1 }):Play()
		task.wait(0.13)
		if alive then
			FX.Sound("Hit_Chinelo", nil, 0.5, 0.8)
			photo.Rotation = M.Tilt - 3
			TweenService:Create(photo, TweenInfo.new(0.3, Enum.EasingStyle.Elastic, Enum.EasingDirection.Out), { Rotation = M.Tilt }):Play()
		end
	end)
	task.delay(M.Life, finish)
	return true
end

function MugShot.Brief(data: any, seconds: number): boolean
	if type(data) ~= "table" or not MugRules.May(data.by, data.bag, os.clock(), last) or not MugShot.Show(data.bag) then
		return false
	end
	last = os.clock()
	task.delay(seconds, MugShot.Close)
	return true
end

MugShot.On = {}

function MugShot.On.Knocked(data: any)
	if type(data) == "table" and data.jail == true then
		return -- foi para a cadeia: quem mostra a ficha é o JailScene
	end
	if type(data) ~= "table" or not MugRules.May(data.by, data.bag, os.clock(), last) then
		return
	end
	local character = localPlayer.Character
	task.wait(M.Wait)
	-- no chão ainda, sem alarme na própria base e sem outra tela por cima
	if localPlayer.Character ~= character or not (character and character:GetAttribute("Knocked") == true) or SceneKit.Busy() then
		return
	end
	if MugShot.Show(data.bag) then
		last = os.clock()
	end
end

return MugShot
