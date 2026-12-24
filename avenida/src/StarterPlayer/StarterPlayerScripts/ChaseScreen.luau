--[[
	ChaseScreen (ModuleScript em StarterPlayer > StarterPlayerScripts): a tela de quem a polícia persegue. Só na tela dele, nunca pega toque.
	Quem vem: os policiais com o atributo Target = este jogador (PoliceActs). A tensão (0 a 1, Shared/ChaseLook) é a distância do mais perto:
	  • a beirada: azul de um lado, vermelha do outro, cada batida acende um; mais perto, mais forte e mais rápida
	  • o coração (Config.Sounds.Heart) bate junto, o passo acelera um pouco e a câmera abre até Fov graus
	  • a sirene em volta do personagem, com a seta para o lado de onde ele vem, só quando ele está fora da tela (no celular não dá para olhar
	    para trás); a fala dele aparece ao lado. No aviso do bote ela vira um "!" e, nas primeiras vezes, escreve DESVIE!
	Despistou, tudo some em Ease s. "Menos movimento": beirada parada, sem câmera nem pulo. "Gráficos leves": mais fraca e mais calma.
	  • ChaseScreen.Start()     confere a cada Check s; os quadros só rodam durante a perseguição
	  • ChaseScreen.Step(dt)    um quadro (a conferência chama)
	A câmera: só mexe no FieldOfView se ele está como ela mesma deixou; no meio de uma cena ou de um soco de câmera, espera a vez dela.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local SoundService = game:GetService("SoundService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local ChaseLook = require(Shared:WaitForChild("ChaseLook"))
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local Hud = require(script.Parent:WaitForChild("Hud"))
local PoliceFX = require(script.Parent:WaitForChild("PoliceFX"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local ChaseScreen = {}

local S = Config.Police.Screen
local A = S.Arrow
local C = UI.Colors
local CHECK = 0.2 -- (s) de quanto em quanto tempo procura quem persegue
local MARGIN = 0.05 -- (fração) mais perto da beirada que isto, conta como fora da tela
local FOV = 70 -- o do jogo
local BLUE, RED = Color3.fromRGB(38, 96, 255), Color3.fromRGB(255, 38, 52)

local player = Players.LocalPlayer

type Badge = { holder: Frame, spin: Frame, ring: ImageLabel, icon: GuiObject, bang: Frame, hint: TextLabel, talk: Frame, line: TextLabel, scale: UIScale }

local gui: ScreenGui? = nil
local left: Frame? = nil
local right: Frame? = nil
local badge: Badge? = nil
local heart: Sound? = nil

local chasers: { BasePart } = {}
local tension = 0
local beat, side = 0, 1 -- a parte da batida que já passou e o lado que acende nela
local lens: number? = nil -- o FieldOfView que esta tela deixou (nil = não mexeu)
local steps: { sound: Sound, speed: number }? = nil
local hints = 0
local warned: { [Model]: number } = {} -- o aviso de bote que já contou
local talkUntil, talker = 0, nil :: Model?
local loop: RBXScriptConnection? = nil

local function lowGfx(): boolean
	return player:GetAttribute("LowGfx") == true
end

---------------------------------------------------------------------
-- As peças da tela
---------------------------------------------------------------------

local function edge(parent: Instance, name: string, x: number, turn: number): Frame
	return UI.create("Frame", {
		Name = name, AnchorPoint = Vector2.new(x, 0), Position = UDim2.fromScale(x, 0), Size = UDim2.new(0, 120, 1, 0), BackgroundColor3 = BLUE, BackgroundTransparency = 1, BorderSizePixel = 0,
		Active = false, Skin = false, Parent = parent,
	}, {
		UI.create("UIGradient", {
			Rotation = turn,
			Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(0.35, 0.5), NumberSequenceKeypoint.new(0.7, 0.86), NumberSequenceKeypoint.new(1, 1) }),
		}),
	})
end

local function centered(props: { [string]: any }, share: number): { [string]: any }
	props.AnchorPoint, props.Position, props.Size = Vector2.new(0.5, 0.5), UDim2.fromScale(0.5, 0.5), UDim2.fromScale(share, share)
	return props
end

local function build()
	local g = UI.create("ScreenGui", {
		Name = "AvenidaChase", ResetOnSpawn = false, IgnoreGuiInset = true, DisplayOrder = S.DisplayOrder, Enabled = false, Parent = player:WaitForChild("PlayerGui"),
	})
	gui = g
	left, right = edge(g, "Left", 0, 0), edge(g, "Right", 1, 180)
	-- a sirene: o prato escuro, o aro que muda de cor, o desenho no meio e a seta que gira por fora
	local holder = UI.create("Frame", { Name = "Chaser", AnchorPoint = Vector2.new(0.5, 0.5), Size = UDim2.fromOffset(A.Size, A.Size), BackgroundTransparency = 1, Visible = false, Parent = g })
	local spin = UI.create("Frame", centered({ Name = "Spin", BackgroundTransparency = 1, Parent = holder }, 1))
	Toy.Image(spin, "Tip", "toy_seta", { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, -0.16), Size = UDim2.fromScale(0.52, 0.52), ImageColor3 = C.Gold, ZIndex = 1 })
	Toy.Image(holder, "Dish", "toy_botao", centered({ ZIndex = 2 }, 1))
	local ring = Toy.Image(holder, "Ring", "toy_anel", centered({ ZIndex = 3, ImageColor3 = RED }, 1.06))
	local icon = Toy.Image(holder, "Icon", "sirene", centered({ ZIndex = 4, ScaleType = Enum.ScaleType.Fit }, 0.62))
	local bang = UI.create("Frame", centered({ Name = "Bang", BackgroundTransparency = 1, Visible = false, ZIndex = 5, Parent = holder }, 1))
	Toy.Image(bang, "Star", "kit_estouro", { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(2, 1.24), ScaleType = Enum.ScaleType.Fit, ZIndex = 5 })
	UI.label(centered({ Name = "Mark", Text = "!", Font = UI.TitleFont, TextColor3 = C.White, StrokeThickness = 5, ZIndex = 6, Parent = bang }, 0.86))
	local hint = UI.label({
		Name = "Hint", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 1.02), Size = UDim2.fromOffset(200, 34), Text = Locale.T("POLICE_DODGE"), Font = UI.TitleFont, TextColor3 = C.White,
		StrokeThickness = 4, Visible = false, ZIndex = 6, Parent = holder,
	})
	local talk = UI.create("Frame", { Name = "Talk", Size = UDim2.fromOffset(A.Say[1], A.Say[2]), BackgroundColor3 = C.White, Visible = false, Skin = false, ZIndex = 4, Parent = holder }, {
		UI.corner(16), UI.border(C.Dark, 3),
	})
	local line = UI.label({
		Name = "Line", Position = UDim2.fromOffset(10, 5), Size = UDim2.new(1, -20, 1, -10), Text = "", Font = UI.TitleFont, TextColor3 = C.Red, StrokeThickness = 0, ZIndex = 5, Parent = talk,
	})
	badge = { holder = holder, spin = spin, ring = ring, icon = icon, bang = bang, hint = hint, talk = talk, line = line, scale = UI.autoScale(holder) }

	-- o coração: um som só, que recomeça a cada batida; sem o arquivo dele, o soco bem grave faz o "tum"
	local id, speed = Config.Sounds.Heart, 1
	if type(id) ~= "string" or id == "" then
		id, speed = Config.Sounds.Hit_Soco, 0.45
	end
	local sound = Instance.new("Sound")
	sound.Name = "ChaseHeart"
	sound.SoundId = id
	sound.PlaybackSpeed = speed
	sound.Volume = 0
	sound.Parent = SoundService
	heart = sound
end

---------------------------------------------------------------------
-- O passo e a câmera
---------------------------------------------------------------------

local function pace(root: BasePart?, amount: number)
	local running = root and root:FindFirstChild("Running")
	if steps and (steps.sound ~= running or amount <= 0) then
		steps.sound.PlaybackSpeed = steps.speed
		steps = nil
	end
	if amount > 0 and running and running:IsA("Sound") then
		if not steps then
			steps = { sound = running, speed = running.PlaybackSpeed }
		end
		local mine = steps :: { sound: Sound, speed: number }
		mine.sound.PlaybackSpeed = mine.speed * (1 + S.Step * amount)
	end
end

local seen, held = 0, 0 -- a última leitura do FOV e há quantos quadros ele não muda

local function zoom(amount: number)
	local camera = Workspace.CurrentCamera
	if not camera then
		return
	end
	local now = camera.FieldOfView
	held = if math.abs(now - seen) < 1e-3 then held + 1 else 0
	seen = now
	local mine = lens
	if mine then
		-- uma cena ou um soco de câmera está mexendo: espera. (Um soco pode passar pelo FOV normal no meio do caminho: só vale parado nele.)
		if math.abs(now - mine) > 0.02 and (math.abs(now - FOV) > 0.02 or held < 3) then
			return
		end
	elseif amount <= 0 or math.abs(now - FOV) > 0.02 then
		return
	end
	local goal = FOV + S.Fov * amount
	camera.FieldOfView = goal
	lens = if amount > 0 then camera.FieldOfView else nil
end

---------------------------------------------------------------------
-- Um quadro
---------------------------------------------------------------------

local function rootOf(model: Instance?): BasePart?
	local root = model and model:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

local function scan()
	table.clear(chasers)
	local folder = Workspace:FindFirstChild("Police")
	for _, model in if folder then folder:GetChildren() else {} do
		if model:GetAttribute("Target") == player.UserId then
			local root = rootOf(model)
			if root then
				table.insert(chasers, root)
			end
		end
	end
end

local function onScreen(camera: Camera, at: Vector3): boolean
	local p = camera:WorldToViewportPoint(at)
	local size = camera.ViewportSize
	return p.Z > 0 and p.X > size.X * MARGIN and p.X < size.X * (1 - MARGIN) and p.Y > 0 and p.Y < size.Y
end

-- quem está de fora da tela e mais perto (o que avisa um bote em você passa na frente)
local function hidden(camera: Camera, me: Vector3): (BasePart?, boolean)
	local best, bestDist, diving = nil, math.huge, false
	for _, root in chasers do
		if root.Parent and not onScreen(camera, root.Position) then
			local model = root.Parent
			local act = model:GetAttribute("Act")
			local dives = (act == "Ready" or act == "Fly") and model:GetAttribute("ActFor") == player.UserId
			local dist = (root.Position - me).Magnitude
			if (dives and not diving) or (dives == diving and dist < bestDist) then
				best, bestDist, diving = root, dist, dives
			end
		end
	end
	return best, diving
end

local function point(b: Badge, camera: Camera, me: Vector3, pulse: number, still: boolean)
	local who, diving = hidden(camera, me)
	b.holder.Visible = who ~= nil
	if not who then
		return
	end
	local d = who.Position - me
	local look = camera.CFrame.LookVector
	local angle = ChaseLook.Angle(d.X, d.Z, look.X, look.Z)
	local view = UI.viewport()
	local x, y = ChaseLook.Place(angle, Hud.Screen())
	b.holder.Position = UDim2.fromOffset(x, y)
	b.spin.Rotation = angle
	b.ring.ImageColor3 = if side > 0 then BLUE else RED
	local grow = if still then 1 else 1 + 0.1 * pulse * tension
	b.icon.Size = UDim2.fromScale(0.62 * grow, 0.62 * grow)
	b.icon.Visible = not diving
	b.bang.Visible = diving
	b.bang.Rotation = if still or not diving then 0 else math.sin(os.clock() * 40) * 7
	local model = who.Parent :: Model
	if diving then
		local turn = tonumber(model:GetAttribute("ActAt")) or 0
		if model:GetAttribute("Act") == "Ready" and warned[model] ~= turn then
			warned[model] = turn
			hints += 1
		end
	end
	b.hint.Visible = diving and hints <= A.Hints
	local talking = not diving and talker == model and os.clock() < talkUntil
	b.talk.Visible = talking
	if talking then -- do lado de dentro da tela
		local toRight = x <= view.X / 2
		b.talk.AnchorPoint = Vector2.new(if toRight then 0 else 1, 0.5)
		b.talk.Position = UDim2.new(if toRight then 1 else 0, if toRight then 12 else -12, 0.5, 0)
	end
end

local function calm()
	local g = gui
	if g then
		g.Enabled = false
	end
	if badge then
		badge.holder.Visible = false
	end
	if heart then
		heart:Stop()
	end
	table.clear(warned)
	pace(nil, 0)
end

function ChaseScreen.Step(dt: number)
	local g, camera = gui, Workspace.CurrentCamera
	if not g or not camera then
		return
	end
	local root = rootOf(player.Character)
	local near: number? = nil
	for _, other in chasers do
		if root and other.Parent then
			local dist = (other.Position - root.Position).Magnitude
			near = math.min(near or math.huge, dist)
		end
	end
	local before = tension
	tension = ChaseLook.Ease(tension, ChaseLook.Tension(near), dt)
	local low, still = lowGfx(), UI.lessMotion()
	zoom(if still then 0 else tension)
	if tension <= 0 then
		if before > 0 then
			calm()
		end
		if lens == nil and #chasers == 0 and loop then
			loop:Disconnect()
			loop = nil
		end
		return
	end
	g.Enabled = true
	pace(root, if still then 0 else tension)
	beat += dt / ChaseLook.Beat(tension, low)
	if beat >= 1 then
		beat %= 1
		side = -side
		local sound = heart
		if sound then
			sound.Volume = Config.Sounds.Volume * S.Heart * (0.3 + 0.7 * tension)
			sound.TimePosition = 0
			sound:Play()
		end
	end
	local pulse = ChaseLook.Pulse(beat)
	local view = UI.viewport()
	local width = math.floor(math.min(view.X, view.Y) * S.Width + 0.5)
	for _, item in { { left, 1, BLUE }, { right, -1, RED } } do
		local frame = item[1] :: Frame
		frame.Size = UDim2.new(0, width, 1, 0)
		frame.BackgroundColor3 = item[3] :: Color3
		frame.BackgroundTransparency = ChaseLook.Edge(tension, if still then nil elseif item[2] == side then pulse else 0, low)
	end
	if root and badge then
		point(badge, camera, root.Position, pulse, still)
	elseif badge then
		badge.holder.Visible = false
	end
end

function ChaseScreen.Start()
	if gui then
		return
	end
	build()
	PoliceFX.Heard = function(model: Model, text: string)
		if badge and model:GetAttribute("Target") == player.UserId then
			talker, talkUntil = model, os.clock() + Config.Police.Say.Time
			badge.line.Text = text
		end
	end
	while true do
		scan()
		if #chasers > 0 and not loop then
			loop = RunService.RenderStepped:Connect(function(dt: number)
				local ok, err = pcall(ChaseScreen.Step, dt)
				if not ok then
					warn("[ChaseScreen]", err)
					if loop then
						loop:Disconnect() -- um erro para até a próxima perseguição: nada fica piscando para sempre
						loop = nil
					end
					pcall(calm)
				end
			end)
		end
		task.wait(CHECK)
	end
end

return ChaseScreen
