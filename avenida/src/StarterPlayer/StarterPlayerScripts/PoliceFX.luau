--[[
	PoliceFX (ModuleScript em StarterPlayer > StarterPlayerScripts): a perseguição da polícia na tela. O servidor decide (PoliceActs) e a tela só
	desenha; as contas e os números são do Config.Police.
	  • Cada policial (Workspace > Police) diz no atributo Act o que faz agora, com ActFor (de quem é), ActTime (s) e ActAt (a mudança
	    dele é que avisa):
	      Ready   apita, "!" em cima da cabeça, braços para cima e abaixa o corpo     Fly    voa de barriga
	      Down    cai de cara, levanta poeira e vê estrelas (se caiu em cima de alguém, só levanta)
	      Brace   fecha a rua de braços abertos                                       Pant   mãos no joelho, bufando
	  • PoliceFX.On(data)  Remotes.Event "PoliceMove": Say (o balão, no idioma de cada um), Trip (tropeçou) e Almost ("QUASE!", um
	    instante de câmera lenta: as animações dele e as suas quase param, a cor some e a câmera fecha um pouco)
	  • O atributo Pace do personagem de qualquer jogador (Game/Pace): abaixo de 1 = tropeça; acima = sai disparado, com poeira no pé
	  • PoliceFX.Heard = function(model, text)   quem quiser ouvir as falas (o ChaseScreen, para quem está fora da tela)
	  • A viatura que fecha a rua (PoliceCar): o atributo RideAt do Model Viatura_<zona> diz que ela saiu; a tela leva as peças dela pelo
	    PoliceMoves.CarAt (o focinho afunda na freada, fumaça nos pneus, a sirene no ar) e devolve cada uma no lugar. A Hitbox é do servidor
	"Menos movimento": sem câmera lenta nem tremida; os laços viram pose parada (BodyAnim). "Gráficos leves": sem estrelas, menos poeira.
]]

local Debris = game:GetService("Debris")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local PoliceMoves = require(Shared:WaitForChild("PoliceMoves"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local FX = require(script.Parent:WaitForChild("FX"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local PoliceFX = {}

PoliceFX.Heard = nil :: ((Model, string) -> ())?

local P = Config.Police
local S = P.Say
local X = P.FX
local C = UI.Colors
local player = Players.LocalPlayer

type Seen = { act: string?, turn: number, stop: (() -> ())?, bubble: BillboardGui?, bang: BillboardGui?, conns: { RBXScriptConnection } }

local officers: { [Model]: Seen } = {}
local gui: ScreenGui? = nil
local shout: Instance? = nil
local turns = 0

local function lowGfx(): boolean
	return player:GetAttribute("LowGfx") == true
end

local function partOf(model: Instance?, name: string): BasePart?
	local p = model and model:FindFirstChild(name)
	return if p and p:IsA("BasePart") then p else nil
end

local function near(part: BasePart, far: number): boolean
	local camera = Workspace.CurrentCamera
	return camera ~= nil and (camera.CFrame.Position - part.Position).Magnitude <= far
end

-- a sola do pé de quem está de pé
local function feet(model: Instance?): Vector3?
	local root = partOf(model, "HumanoidRootPart")
	local humanoid = model and model:FindFirstChildOfClass("Humanoid")
	if not root then
		return nil
	end
	return root.Position - Vector3.new(0, root.Size.Y / 2 + (if humanoid and humanoid.HipHeight > 0 then humanoid.HipHeight else 2) - 0.2, 0)
end

local UP = CFrame.Angles(math.pi / 2, 0, 0) -- a frente (-Z) para cima

---------------------------------------------------------------------
-- O balão e o "!"
---------------------------------------------------------------------

local function board(name: string, part: BasePart, w: number, h: number, up: number, scale: number): BillboardGui
	return UI.create("BillboardGui", {
		Name = name, Adornee = part, Size = UDim2.fromOffset(math.ceil(w * scale), math.ceil(h * scale)), StudsOffsetWorldSpace = Vector3.new(0, up, 0),
		LightInfluence = 0, AlwaysOnTop = false, MaxDistance = S.Far, Parent = part,
	})
end

-- o mesmo balão branco do segurança, no tamanho da tela de cada um
local function say(model: Model, text: string)
	local seen = officers[model]
	local head = partOf(model, "Head")
	if not (seen and head and near(head, S.Far)) then
		return
	end
	if seen.bubble then
		seen.bubble:Destroy()
	end
	local k = math.clamp(UI.currentScale() * X.Bubble, 0.7, 1.1)
	local bubble = board("PoliceBubble", head, S.W, S.H, S.Up, k)
	seen.bubble = bubble
	local card = UI.create("Frame", { Size = UDim2.fromScale(1, 1), BackgroundColor3 = C.White, Skin = false, Parent = bubble }, {
		UI.corner(math.ceil(16 * k)),
		UI.border(C.Dark, 3),
		UI.label({
			Size = UDim2.new(1, -16 * k, 1, -10 * k), Position = UDim2.fromOffset(8 * k, 5 * k), Text = text, Font = UI.TitleFont, TextColor3 = C.Red, StrokeThickness = 0,
		}),
	})
	UI.popIn(card)
	Debris:AddItem(bubble, S.Time)
end

local function bang(seen: Seen, model: Model, seconds: number)
	local head = partOf(model, "Head")
	if not head then
		return
	end
	local mark = board("PoliceBang", head, X.Bang, X.Bang, S.Up + 0.6, math.clamp(UI.currentScale() * X.Bubble, 0.7, 1.1))
	mark.AlwaysOnTop = true
	seen.bang = mark
	UI.popIn(UI.label({
		AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(1, 1), Text = "!", Font = UI.TitleFont, TextColor3 = C.Gold, StrokeThickness = 5,
		Parent = mark,
	}))
	Debris:AddItem(mark, seconds + 0.2)
end

---------------------------------------------------------------------
-- O que cada policial faz
---------------------------------------------------------------------

-- bufa enquanto está com as mãos no joelho: uma nuvenzinha na boca e um pingo de suor
local function pant(seen: Seen, model: Model)
	local turn = seen.turn
	task.spawn(function()
		while seen.turn == turn and model.Parent do
			local head = partOf(model, "Head")
			if head and near(head, S.Far) then
				FX.Puff(head.CFrame * CFrame.new(0, -0.2, -0.8), X.Breath)
				if not lowGfx() then
					FX.Puff(CFrame.new(head.Position + Vector3.new(0, 0.5, 0)) * UP, X.Sweat)
				end
			end
			task.wait(X.BreathEvery)
		end
	end)
end

local acts: { [string]: (Seen, Model, number) -> () } = {
	Ready = function(seen, model, seconds)
		seen.stop = BodyAnim.Play(model, "DiveReady", { seconds = seconds })
		bang(seen, model, seconds)
		local root = partOf(model, "HumanoidRootPart")
		if root then
			FX.Sound("Whistle", root.Position, X.Whistle)
		end
	end,
	Fly = function(seen, model, seconds)
		seen.stop = BodyAnim.Play(model, "Dive", { seconds = seconds })
		local at = feet(model)
		if at then
			FX.Sound("Throw", at, 0.7, 0.8)
			FX.Puff(CFrame.new(at) * UP, X.Dust, 0.6)
		end
	end,
	Down = function(seen, model, seconds)
		seen.stop = BodyAnim.Play(model, "DiveDown", { seconds = seconds })
		local at = feet(model)
		if at then
			FX.Sound("Hit_Soco", at, 0.8, 0.8)
			FX.Puff(CFrame.new(at) * UP, X.Dust)
		end
		if seconds >= P.Dive.Down then
			FX.Sound("Slip", at, 0.6)
			if not lowGfx() then
				FX.Play("Dizzy", model, { seconds = seconds - 0.5, body = false })
			end
		end
	end,
	Brace = function(seen, model)
		seen.stop = BodyAnim.Play(model, "Brace")
	end,
	Pant = function(seen, model)
		seen.stop = BodyAnim.Play(model, "Pant")
		pant(seen, model)
	end,
}

local function refresh(model: Model)
	local seen = officers[model]
	if not seen then
		return
	end
	local act = model:GetAttribute("Act")
	seen.act = if type(act) == "string" then act else nil
	seen.turn += 1
	if seen.stop then
		seen.stop()
		seen.stop = nil
	end
	local run = if seen.act then acts[seen.act] else nil
	if run then
		run(seen, model, tonumber(model:GetAttribute("ActTime")) or 1)
	end
end

local function watch(model: Instance)
	if not model:IsA("Model") or model:GetAttribute("IsPolice") ~= true or officers[model] then
		return
	end
	local seen: Seen = { act = nil, turn = 0, stop = nil, bubble = nil, bang = nil, conns = {} }
	officers[model] = seen
	table.insert(seen.conns, model:GetAttributeChangedSignal("ActAt"):Connect(function()
		refresh(model)
	end))
	table.insert(seen.conns, model.AncestryChanged:Connect(function()
		if not model:IsDescendantOf(Workspace) then
			officers[model] = nil
			seen.turn += 1
			for _, c in seen.conns do
				c:Disconnect()
			end
		end
	end))
	if model:GetAttribute("Act") == "Brace" or model:GetAttribute("Act") == "Pant" then
		refresh(model) -- quem entrou no meio
	end
end

---------------------------------------------------------------------
-- A viatura
---------------------------------------------------------------------

type Car = { rest: { [BasePart]: CFrame }, ride: RBXScriptConnection?, siren: Sound? }
local cars: { [Model]: Car } = {}

local function spotOf(model: Model, name: string): PoliceMoves.Spot
	local function n(key: string): number
		return tonumber(model:GetAttribute(name .. key)) or 0
	end
	return { X = n("X"), Z = n("Z"), Yaw = n("Yaw") }
end

local function frame(x: number, z: number, yaw: number): CFrame
	return CFrame.new(x, 0, z) * CFrame.Angles(0, math.rad(yaw), 0)
end

-- o passeio acaba (ou outro começa por cima): o laço para e a sirene some junto
local function hush(car: Car)
	if car.ride then
		car.ride:Disconnect()
		car.ride = nil
	end
	if car.siren then
		car.siren:Destroy()
		car.siren = nil
	end
end

local function ride(model: Model, car: Car)
	local started = tonumber(model:GetAttribute("RideAt"))
	if not started then
		return
	end
	local plan = PoliceMoves.CarPlan(spotOf(model, "Park"), spotOf(model, "Ride"))
	if Workspace:GetServerTimeNow() - started >= plan.Home then
		return -- chegou agora e ela já voltou
	end
	hush(car)
	-- onde cada peça fica no carro parado (o servidor nunca as move: quem chegou no meio também acha a vaga)
	local home = frame(plan.Park.X, plan.Park.Z, plan.Park.Yaw):Inverse()
	local k = P.Post.Scale -- a poeira sai das rodas de trás, no tamanho do carro
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") and part.Name ~= "Hitbox" then
			if not car.rest[part] then
				car.rest[part] = part.CFrame
			end
			if not car.siren then
				car.siren = FX.Loop("Siren", part)
			end
		end
	end
	local puffAt = 0
	car.ride = RunService.RenderStepped:Connect(function()
		local t = Workspace:GetServerTimeNow() - started
		local x, z, yaw, phase, push = PoliceMoves.CarAt(plan, t)
		local over = phase == "home"
		local at = frame(x, z, yaw)
		local tilt = at * CFrame.Angles(math.rad(-X.CarTilt * push), 0, 0) * home
		for part, rest in car.rest do
			if part.Parent then
				part.CFrame = if over then rest else tilt * rest
			else
				car.rest[part] = nil
			end
		end
		if math.abs(push) > 0.25 and t >= puffAt then
			puffAt = t + 0.07
			for _, side in { -1.9, 1.9 } do
				FX.Puff(at * CFrame.new(side * k, 0.4, -3 * k) * UP, X.Dust, 0.25)
			end
		end
		if over then
			hush(car)
		end
	end)
end

local function watchCar(model: Instance)
	if not (model:IsA("Model") and string.match(model.Name, "^Viatura_%d+$")) or cars[model] then
		return
	end
	local car: Car = { rest = {}, ride = nil, siren = nil }
	cars[model] = car
	model:GetAttributeChangedSignal("RideAt"):Connect(function()
		ride(model, car)
	end)
	ride(model, car)
end

---------------------------------------------------------------------
-- Quem foge
---------------------------------------------------------------------

local function paceOf(character: Model)
	local pace = character:GetAttribute("Pace")
	if type(pace) ~= "number" or pace == 1 then
		return
	end
	local at = feet(character)
	if pace < 1 then
		BodyAnim.Play(character, "Stumble", { seconds = P.Dive.Trip.Time })
		if at then
			FX.Puff(CFrame.new(at) * UP, X.Dust, 0.6)
		end
	else
		local root = partOf(character, "HumanoidRootPart")
		if at and root then
			FX.Puff(CFrame.lookAt(at, at - root.CFrame.LookVector + Vector3.new(0, 0.5, 0)), X.Dash)
		end
	end
end

local function watchPlayer(who: Player)
	local function onCharacter(character: Model)
		character:GetAttributeChangedSignal("Pace"):Connect(function()
			paceOf(character)
		end)
	end
	who.CharacterAdded:Connect(onCharacter)
	if who.Character then
		onCharacter(who.Character)
	end
end

-- uma palavra grande por vez, no alto do meio da tela, que entra e some depressa
local function word(text: string, size: number)
	local g = gui
	if not g then
		return
	end
	if shout then
		shout:Destroy()
	end
	turns += 1
	local mine = turns
	local burst, fade = UI.burst(g, "ChaseWord", text, size, X.WordY)
	shout = burst
	task.delay(X.WordHold, function()
		if turns == mine then
			fade(0.25)
		end
	end)
	task.delay(X.WordHold + 0.3, function()
		if turns == mine then
			burst:Destroy()
			shout = nil
		end
	end)
end

-- a câmera lenta: o Roblox não segura a física, então quem para são as animações (as dele e as suas), e a cor vai embora por um instante
local function slow(model: Model?)
	if UI.lessMotion() then
		return
	end
	local list: { { track: AnimationTrack, was: number, now: number } } = {}
	for _, who in { player.Character, model } do
		local humanoid = who and who:FindFirstChildOfClass("Humanoid")
		local animator = humanoid and humanoid:FindFirstChildOfClass("Animator")
		for _, track in if animator then animator:GetPlayingAnimationTracks() else {} do
			local was = track.Speed
			track:AdjustSpeed(was * X.Slow)
			table.insert(list, { track = track, was = was, now = track.Speed })
		end
	end
	Juice.Punch(-X.SlowFov, X.SlowTime / 2)
	local camera = Workspace.CurrentCamera
	local tint: ColorCorrectionEffect? = nil
	if camera and not lowGfx() then
		local effect = Instance.new("ColorCorrectionEffect")
		effect.Saturation = -0.55
		effect.Contrast = 0.12
		effect.Parent = camera
		tint = effect
	end
	task.delay(X.SlowTime, function()
		for _, item in list do
			if math.abs(item.track.Speed - item.now) < 1e-3 then
				item.track:AdjustSpeed(item.was) -- quem mudou no meio (parou, trocou de passo) fica como está
			end
		end
		if tint then
			tint:Destroy()
		end
	end)
end

function PoliceFX.On(data: any)
	if type(data) ~= "table" then
		return
	end
	local model = if typeof(data.Model) == "Instance" and data.Model:IsA("Model") then data.Model else nil
	if data.Move == "Say" and model and type(data.Key) == "string" then
		local text = Locale.T(data.Key)
		say(model, text)
		if PoliceFX.Heard then
			PoliceFX.Heard(model, text)
		end
	elseif data.Move == "Trip" then
		word(Locale.T("POLICE_TRIP"), X.TripSize)
		Juice.Shake(X.Shake, 0.35)
	elseif data.Move == "Almost" then
		word(Locale.T("POLICE_ALMOST"), X.AlmostSize)
		slow(model)
	end
end

function PoliceFX.Start()
	if gui then
		return
	end
	gui = UI.create("ScreenGui", {
		Name = "AvenidaChaseWord", ResetOnSpawn = false, DisplayOrder = X.DisplayOrder, Parent = player:WaitForChild("PlayerGui"),
	})
	for _, who in Players:GetPlayers() do
		watchPlayer(who)
	end
	Players.PlayerAdded:Connect(watchPlayer)
	local folder = Workspace:WaitForChild("Police", 60)
	if not folder then
		return
	end
	local function add(child: Instance)
		watch(child)
		watchCar(child)
	end
	folder.ChildAdded:Connect(function(child)
		task.wait() -- os atributos chegam com o boneco
		add(child)
	end)
	for _, child in folder:GetChildren() do
		add(child)
	end
end

return PoliceFX
