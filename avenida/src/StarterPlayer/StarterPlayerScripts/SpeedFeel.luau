--[[
	SpeedFeel (ModuleScript em StarterPlayer > StarterPlayerScripts): o que se sente correndo, só na tela de quem corre. Nada daqui muda a velocidade
	de verdade (quem escreve é o Economy.applyMovement); as contas são do Shared/SpeedLook e os números, do Config.FX.Speed:
	  • a câmera abre com a velocidade do corpo (a parte "Speed" do Lens);
	  • a partir de 90 km/h (nível 5 da esteira), riscos de vento finos na beirada, na cor da esteira: nunca no meio da tela, nem em cima dos botões e do dinheiro;
	  • o corpo inclina para a frente, e o pé levanta uma poeirinha na arrancada e na freada (os modelos Arrancada e Freada do dono, se houver);
	  • cada nível da esteira dá um empurrãozinho de 2 s na câmera e no vento; a esteira nova, um maior.
	"Menos movimento": sem câmera, sem vento e sem inclinar. "Gráficos leves": nada daqui, só o número do canto. Numa cena, com um painel aberto, dentro de
	casa ou de uma loja, escondido, no chão ou na tirolesa, o vento some.
	  • SpeedFeel.Start()         confere a cada CHECK s; os quadros só rodam com ele correndo ou no empurrãozinho
	  • SpeedFeel.Level(stage?)   subiu de nível na esteira (stage = chegou esteira nova)
	  • SpeedFeel.Update(snapshot)  o State novo (o nível da esteira: a cor do vento)
	  • SpeedFeel.Step(dt)        um quadro (a conferência chama)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BodyClips = require(Shared:WaitForChild("BodyClips"))
local Config = require(Shared:WaitForChild("Config"))
local RobberyRules = require(Shared:WaitForChild("RobberyRules"))
local ShopBook = require(Shared:WaitForChild("ShopBook"))
local SpeedLook = require(Shared:WaitForChild("SpeedLook"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local Cutscenes = require(script.Parent:WaitForChild("Cutscenes"))
local FX = require(script.Parent:WaitForChild("FX"))
local Hud = require(script.Parent:WaitForChild("Hud"))
local Lens = require(script.Parent:WaitForChild("Lens"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local ShopAlarmEdge = require(script.Parent:WaitForChild("ShopAlarmEdge"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local SpeedFeel = {}

local S = Config.FX.Speed
local W = S.Wind
local CHECK = 0.1
local LEAN = "RunLean" -- não é um clipe do dono: é o corpo de sempre, um pouco virado (BodyAnim.Live)
local FOOT = 2.9 -- da raiz até a sola (studs), no boneco padrão

type Streak = { frame: Frame, way: number, seed: number, born: number, life: number }

local player = Players.LocalPlayer
local random = Random.new()

local gui: ScreenGui? = nil
local streaks: { Streak } = {}
local ways: { number } = {}
local waysFor = "" -- a tela de quando os ângulos foram contados
local turn = 0 -- de que ângulo nasce o próximo: a volta anda pela razão de ouro, e os riscos se espalham sem amontoar
local level = 0 -- o da esteira: a cor dos riscos que nascerem
local open, wind, lean = 0, 0, 0
local quiet, lookAt = false, 0 -- o vento está calado aqui? e quando olhar de novo
local feet = SpeedLook.Feet()
local pushAt, push = -math.huge, S.Push :: any
local leaning: (() -> ())? = nil
local leanOf: Model? = nil
local loop: RBXScriptConnection? = nil

local function truthy(v: any): boolean
	return v ~= nil and v ~= false and v ~= 0 and v ~= ""
end

local function low(): boolean
	return player:GetAttribute("LowGfx") == true
end

local function body(): (Model?, BasePart?, Humanoid?)
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if character and root and root:IsA("BasePart") and humanoid and humanoid.Health > 0 then
		return character, root, humanoid
	end
	return nil, nil, nil
end

-- a velocidade de verdade do corpo pelo chão. Na esteira ele não sai do lugar; preso (cena, esconderijo), também não
local function speedOf(root: BasePart?): number
	if not root or root.Anchored or player:GetAttribute("Treading") == true then
		return 0
	end
	local v = root.AssemblyLinearVelocity
	return math.sqrt(v.X * v.X + v.Z * v.Z)
end

local function indoors(at: Vector3): boolean
	if player:GetAttribute("HomeIn") ~= nil then
		return true
	end
	for _, name in ShopBook.FOLDERS do -- as lojas, as lojinhas, o Museu e o Banco
		local folder = Workspace:FindFirstChild(name)
		for _, shop in if folder then folder:GetChildren() else {} do
			if shop:IsA("Model") and shop:FindFirstChild("Rooms") and RobberyRules.Inside(ShopAlarmEdge.Box(shop), at) then
				return true
			end
		end
	end
	return false
end

-- onde o vento não sopra
local function hushed(character: Model?, root: BasePart?): boolean
	return not (character and root)
		or Cutscenes.Busy()
		or PanelKit.IsOpen()
		or character:GetAttribute("Knocked") == true
		or truthy(character:GetAttribute("Hidden"))
		or truthy(character:GetAttribute("Zipline"))
		or indoors(root.Position)
end

---------------------------------------------------------------------
-- O vento
---------------------------------------------------------------------

local function build()
	local g = UI.create("ScreenGui", {
		Name = "AvenidaWind", ResetOnSpawn = false, IgnoreGuiInset = true, DisplayOrder = W.DisplayOrder, Enabled = false, Parent = player:WaitForChild("PlayerGui"),
	})
	gui = g
	for i = 1, W.Count do
		local frame = UI.create("Frame", {
			Name = "Streak", AnchorPoint = Vector2.new(0.5, 0.5), BackgroundTransparency = 1, BorderSizePixel = 0, Active = false, Visible = false, Skin = false, Parent = g,
		}, {
			UI.create("UIGradient", { Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(W.Tip, 0), NumberSequenceKeypoint.new(1, 0) }) }),
		})
		streaks[i] = { frame = frame, way = 0, seed = 0, born = 0, life = 0 }
	end
end

-- os ângulos livres da tela de agora (os botões mudam de lugar quando ela muda)
local function survey()
	local s = Hud.Screen()
	local key = ("%d %d %.2f %s %d"):format(s.W, s.H, s.Scale, tostring(s.Touch), s.Dock)
	if key ~= waysFor then
		waysFor, ways = key, SpeedLook.Ways(s.W, s.H, SpeedLook.Keep(s))
		for _, one in streaks do
			one.life = 0 -- virou o celular no meio da corrida: os riscos do lugar antigo podiam cair em cima de um botão
		end
	end
end

local function blow(g: ScreenGui, now: number)
	g.Enabled = wind > 0
	if wind <= 0 then
		for _, one in streaks do
			one.life = 0
			one.frame.Visible = false
		end
		return
	end
	local view = UI.viewport()
	local w, h = view.X, view.Y
	local most = if Hud.Screen().Touch then W.Touch else W.Count
	local want = if #ways == 0 then 0 else math.ceil(most * wind)
	local thick = math.clamp(math.min(w, h) / 720, 0.75, 1.6)
	for i, one in streaks do
		local fresh = one.life <= 0
		if fresh or now - one.born >= one.life then
			if i > want then
				one.life = 0
				one.frame.Visible = false
				continue
			end
			turn = (turn + 0.618034) % 1
			one.way, one.seed = ways[1 + math.floor(turn * #ways)], random:NextNumber()
			local c = SpeedLook.Tint(level, one.seed)
			one.frame.BackgroundColor3 = Color3.fromRGB(c[1], c[2], c[3])
			one.life = (W.Life[1] + (W.Life[2] - W.Life[1]) * wind) * (0.8 + 0.4 * random:NextNumber())
			one.born = now + (if fresh then random:NextNumber() * one.life * 0.6 else 0) -- os primeiros não nascem todos juntos
		end
		local u = (now - one.born) / one.life
		one.frame.Visible = u > 0
		if u > 0 then
			local x, y, long, see = SpeedLook.Streak(one.way, one.seed, u, w, h, wind)
			one.frame.Position = UDim2.fromOffset(x, y)
			one.frame.Size = UDim2.fromOffset(long, (W.Thick[1] + (W.Thick[2] - W.Thick[1]) * one.seed) * thick)
			one.frame.Rotation = math.deg(one.way)
			one.frame.BackgroundTransparency = 1 - W.Alpha * see * (0.5 + 0.5 * wind)
		end
	end
end

---------------------------------------------------------------------
-- O corpo e o pé
---------------------------------------------------------------------

BodyClips.Add({ [LEAN] = { Length = 1, Looped = true, Priority = 0.25, In = 0.12, Out = 0.2, Keys = { { T = 0, Pose = {} }, { T = 1, Pose = {} } } } })

-- soma no que o corpo já está fazendo: o tronco e o quadril para a frente, a cabeça continua olhando reto
BodyAnim.Live[LEAN] = function(): ({ [string]: CFrame }?, { [string]: number }?, { [string]: CFrame }?)
	local waist = lean * S.Lean.Waist
	return {}, nil, { Root = CFrame.Angles(waist - lean, 0, 0), Waist = CFrame.Angles(-waist, 0, 0), Neck = CFrame.Angles(lean * 0.8, 0, 0) }
end

local function tilt(character: Model?)
	local want = if lean > 0 then character else nil
	if leaning and leanOf ~= want then
		leaning()
		leaning, leanOf = nil, nil
	end
	if want and not leaning then
		leaning, leanOf = BodyAnim.Play(want, LEAN), want
	end
end

local function dust(root: BasePart, humanoid: Humanoid, speed: number, now: number)
	local full = math.max(1, humanoid.WalkSpeed)
	local what = SpeedLook.Foot(feet, speed, full, humanoid.FloorMaterial ~= Enum.Material.Air, now)
	if not what then
		return
	end
	local v = root.AssemblyLinearVelocity
	local way = Vector3.new(v.X, 0, v.Z)
	way = if way.Magnitude > 0.5 then way.Unit else Vector3.new(root.CFrame.LookVector.X, 0, root.CFrame.LookVector.Z).Unit
	local foot = root.Position - Vector3.new(0, FOOT * root.Size.Y / 2, 0)
	-- na arrancada ela sai para trás do pé; na freada, para a frente
	local out = if what == "Start" then -way else way
	local at = CFrame.lookAt(foot, foot + out + Vector3.new(0, 0.35, 0))
	local yours = if what == "Start" then FX.Template("Arrancada", at) else FX.Template("Freada", at) -- o efeito do dono, se houver
	if not yours then
		FX.Puff(at, if what == "Start" then S.Dust.Start else S.Dust.Brake)
	end
end

---------------------------------------------------------------------
-- Um quadro
---------------------------------------------------------------------

local function stop()
	open, wind, lean = 0, 0, 0
	Lens.Set("Speed", 0)
	tilt(nil)
	if gui then
		blow(gui, 0)
	end
	if loop then
		loop:Disconnect()
		loop = nil
	end
end

function SpeedFeel.Step(dt: number)
	local g = gui
	if not g then
		return
	end
	if low() then
		stop()
		return
	end
	local now = os.clock()
	local character, root, humanoid = body()
	local still = UI.lessMotion()
	local speed = speedOf(root)
	local kick = if still then 0 else SpeedLook.Push(now - pushAt)
	if now >= lookAt then
		lookAt = now + W.Check
		quiet = hushed(character, root)
		survey()
	end
	open = SpeedLook.Ease(open, if still then 0 else SpeedLook.Lens(speed), dt, S.Lens.Up, S.Lens.Down)
	Lens.Set("Speed", open + push.Open * kick)
	local blows = if still or quiet then 0 else math.max(SpeedLook.Wind(speed), push.Wind * kick)
	wind = SpeedLook.Ease(wind, blows, dt, W.Up, W.Down)
	blow(g, now)
	lean = SpeedLook.Ease(lean, if still or (humanoid and humanoid.Sit) then 0 else SpeedLook.Lean(speed), dt, S.Lean.Up, S.Lean.Down)
	tilt(character)
	if root and humanoid and not quiet then
		dust(root, humanoid, speed, now)
	end
	if speed < 1 and kick <= 0 and open <= 0 and wind <= 0 and lean <= 0 then
		stop()
	end
end

-- parado e sem empurrãozinho não há o que desenhar
local function wanted(): boolean
	if low() then
		return false
	end
	local _, root = body()
	return speedOf(root) >= 1 or SpeedLook.Push(os.clock() - pushAt) > 0
end

function SpeedFeel.Level(stage: any)
	push, pushAt = if stage then S.Push.New else S.Push, os.clock()
end

function SpeedFeel.Update(data: any)
	level = if type(data) == "table" and type(data.Treadmill) == "table" then tonumber(data.Treadmill.Level) or 0 else 0
end

function SpeedFeel.Start()
	if gui then
		return
	end
	build()
	while true do
		if not loop and wanted() then
			feet.Slow, feet.Fast = os.clock(), nil -- até agora ele estava parado: a arrancada conta daqui
			loop = RunService.RenderStepped:Connect(function(dt: number)
				local ok, err = pcall(SpeedFeel.Step, dt)
				if not ok then
					warn("[SpeedFeel]", err)
					pcall(stop) -- um erro para até a próxima corrida: nada fica preso na tela
				end
			end)
		end
		task.wait(CHECK)
	end
end

return SpeedFeel
