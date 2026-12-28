--[[
	EscapeFX (ModuleScript em StarterPlayer > StarterPlayerScripts): a fuga na tela (F-7). O servidor decide e avisa; aqui só anima.
	  • EscapeFX.On(data)  um aviso do servidor (Remotes.Event "EscapeAnim", pelo ClientMain): { Kind, UserId, Model, At, To?, Seconds?, Place? }
	      Smoke      o braço rola a bomba, ela estoura e a nuvem fica Seconds s
	      Banana     o braço larga a casca (a casca no chão é do servidor)
	      Slip       o policial ou segurança (Model) escorrega, fica caído e levanta em Seconds s; a casca voa
	      SkateOn / SkateOff / SkateFall   o pulo para cima dele, e a queda no golpe (o skate voa). Andar (a remada, a curva, a manobra no pulo:
	                 SkateFX) e o risco atrás seguem o atributo Skate do personagem (vale para quem entrou no meio)
	      HideIn / HideOut     o pulo para dentro da lixeira ou do arbusto (Place), que treme; e a saída
	      SewerIn / SewerOut   a tampa desliza e ele pula no buraco; na saída (To) ela salta e ele sai de braços para cima
	      Escaped    a comemoração
	      No próprio jogador, SewerIn e Escaped também tocam a cena curta (Cutscenes.Sewer e Cutscenes.Escaped).
	  • EscapeFX.Start()   liga o acompanhamento do atributo Skate
	O servidor apaga o personagem na hora de esconder: quem pula na lixeira ou no bueiro é uma cópia dele, só na tela, que some em
	seguida. O aviso pode vir sem Model, sem Place ou torto: nada quebra. Fuga dos outros longe da câmera (Config.FX.Escape.Far) não é
	desenhada. "Gráficos baixos": sem cópia, bomba, partícula nem risco. "Menos movimento": sem tombo do skate nem tremida.
]]

local Debris = game:GetService("Debris")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BodyClips = require(Shared:WaitForChild("BodyClips"))
local Config = require(Shared:WaitForChild("Config"))
local EscapeFxRules = require(Shared:WaitForChild("EscapeFxRules"))
local StoreRules = require(Shared:WaitForChild("StoreRules"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local FX = require(script.Parent:WaitForChild("FX"))
local SkateFX = require(script.Parent:WaitForChild("SkateFX"))

local EscapeFX = {}

-- quem toca as cenas (o ClientMain põe o Cutscenes aqui; sem ele, nenhuma cena)
EscapeFX.Scenes = nil :: any

type Notice = { Kind: string, At: Vector3, To: Vector3?, Seconds: number?, Place: BasePart?, Model: Model?, Mine: boolean }

local X = Config.FX.Escape
local localPlayer = Players.LocalPlayer
local riding: { [Model]: { Stop: () -> (), Ride: SkateFX.Ride? } } = {}
local warned: { [string]: boolean } = {}

local function lowGfx(): boolean
	return localPlayer:GetAttribute("LowGfx") == true
end

local function rootOf(model: Model?): BasePart?
	local root = model and model:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

-- da raiz à sola do pé
local function feetOf(model: Model?, root: BasePart): number
	local humanoid = model and model:FindFirstChildOfClass("Humanoid")
	return root.Size.Y / 2 + (if humanoid and humanoid.HipHeight > 0 then humanoid.HipHeight else 2)
end

-- o chão embaixo de `at`, sem contar personagens nem os enfeites da tela
local function groundUnder(at: Vector3): Vector3
	local ignore: { Instance } = {}
	for _, other in Players:GetPlayers() do
		if other.Character then
			table.insert(ignore, other.Character)
		end
	end
	for _, name in { "Guards", "Police", "Escape", Config.FX.Folder } do
		local folder = workspace:FindFirstChild(name)
		if folder then
			table.insert(ignore, folder)
		end
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = ignore
	params.RespectCanCollide = true
	local hit = workspace:Raycast(at + Vector3.new(0, 1, 0), Vector3.new(0, -14, 0), params)
	return if hit then hit.Position else at - Vector3.new(0, 3, 0)
end

local function flatLook(root: BasePart?): Vector3
	local look = if root then root.CFrame.LookVector else Vector3.zero
	local flat = Vector3.new(look.X, 0, look.Z)
	return if flat.Magnitude > 0.01 then flat.Unit else Vector3.new(0, 0, -1)
end

---------------------------------------------------------------------
-- A cópia que pula no esconderijo
---------------------------------------------------------------------

-- o boneco como ele era (o servidor acabou de apagá-lo), parado e só na tela; some em `life` s
local function ghostOf(model: Model?, life: number): (Model?, BasePart?)
	if not model or lowGfx() then
		return nil, nil
	end
	local was = model.Archivable
	model.Archivable = true
	local ghost = model:Clone()
	model.Archivable = was
	local root = rootOf(ghost)
	if not ghost or not root then
		return nil, nil
	end
	for _, d in ghost:GetDescendants() do
		if d:IsA("BasePart") then
			-- as peças de código que um modelo do Blender cobre (o cabo da arma) já eram invisíveis: continuam
			local covered = d.Parent ~= nil and d.Parent:FindFirstChild("Model3D") ~= nil
			d.Transparency = if d == root or covered then 1 else 0
			d.CanCollide = false
			d.CanTouch = false
			d.CanQuery = false
			d.Anchored = d == root
		elseif d:IsA("Decal") then
			d.Transparency = 0
		elseif d:IsA("LuaSourceContainer") or d:IsA("BillboardGui") or d:IsA("Sound") or d:IsA("Light") or d:IsA("ParticleEmitter") or d:IsA("Trail") or d:IsA("Highlight") then
			d:Destroy()
		end
	end
	for _, name in { "Skate", "Veiculo" } do
		local under = ghost:FindFirstChild(name)
		if under then
			under:Destroy()
		end
	end
	local humanoid = ghost:FindFirstChildOfClass("Humanoid")
	if humanoid then
		humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
		humanoid.HealthDisplayType = Enum.HumanoidHealthDisplayType.AlwaysOff
		humanoid.EvaluateStateMachine = false
	end
	for name in ghost:GetAttributes() do
		ghost:SetAttribute(name, nil)
	end
	ghost.Name = "EscapeGhost"
	ghost.Parent = FX.Folder()
	Debris:AddItem(ghost, life)
	return ghost, root
end

---------------------------------------------------------------------
-- O skate
---------------------------------------------------------------------

local function stopRide(model: Model)
	local now = riding[model]
	if now then
		riding[model] = nil
		now.Stop()
	end
end

local function startRide(model: Model)
	local root = rootOf(model)
	if riding[model] or not root then
		return
	end
	local ride = SkateFX.Ride(model) -- o boneco antigo (R6) não tem: fica a pose parada, que só tomba na curva
	-- o tombo na curva: a velocidade com que o rumo muda, alisada
	local function heading(): number
		local look = root.CFrame.LookVector
		return math.atan2(-look.X, -look.Z)
	end
	local yaw, last, lean = heading(), os.clock(), 0
	local stop = BodyAnim.Play(model, "SkateRide", {
		lean = function(): number
			if localPlayer:GetAttribute("LessMotion") == true then
				return 0
			end
			local now = os.clock()
			local dt = now - last
			if dt > 1e-3 then
				local new = heading()
				local rate = EscapeFxRules.YawTurn(yaw, new) / dt
				yaw, last = new, now
				lean = EscapeFxRules.Ease(lean, EscapeFxRules.Lean(rate, X.Skate), X.Skate.Ease, dt)
			end
			return lean
		end,
		pose = if ride then ride.Pose else nil,
	})
	FX.Play("SkateTrail", model, { on = true })
	riding[model] = {
		Ride = ride,
		Stop = function()
			if stop then
				stop()
			end
			if ride then
				ride.Stop()
			end
			FX.Play("SkateTrail", model, { on = false })
		end,
	}
end

-- joga a prancha no chão e pula em cima (o ID do dono e o boneco antigo tocam o clipe)
local function hopOn(model: Model)
	startRide(model)
	local ride = riding[model] and riding[model].Ride
	if ride and not BodyAnim.HasId("SkateOn", model) then
		ride.Mount()
	else
		BodyAnim.Play(model, "SkateOn")
	end
end

-- a prancha de mentira que voa no tombo tem as cores do estilo de quem caiu (a loja de Robux)
local function paint(board: Model, style: any)
	for _, d in board:GetDescendants() do
		local color = d:IsA("BasePart") and StoreRules.SkateColor(Config.Store, style, string.match(d.Name, "^(.-)_%x%x%x%x%x%x") or "")
		if color then
			(d :: BasePart).Color = Color3.fromHex(color)
		end
	end
end

local function flySkate(root: BasePart, ground: Vector3)
	if lowGfx() then
		return
	end
	local board = FX.Prop("Skate")
	if board then
		paint(board, root.Parent and root.Parent:GetAttribute("SkateStyle"))
		local look = flatLook(root)
		FX.Toss(board, CFrame.lookAlong(ground + Vector3.new(0, 0.5, 0), look), look * 14 + Vector3.new(0, 20, 0), Vector3.new(7, 2, 0), 1.2, ground.Y + 0.5)
	end
end

---------------------------------------------------------------------
-- Os avisos
---------------------------------------------------------------------

local kinds: { [string]: (Notice) -> () } = {}

-- uma vez por quadro até `step(t)` devolver false (some sozinho)
local function eachFrame(step: (number) -> boolean)
	local t0 = os.clock()
	local conn: RBXScriptConnection? = nil
	conn = RunService.Heartbeat:Connect(function()
		local ok, on = pcall(step, os.clock() - t0)
		if (not ok or not on) and conn then
			conn:Disconnect()
			conn = nil
		end
	end)
end

function kinds.Smoke(data)
	local seconds = data.Seconds or 6
	local root = rootOf(data.Model)
	local ground = groundUnder(data.At)
	if data.Model then
		BodyAnim.Play(data.Model, "ThrowSmoke", { speed = 1.35 })
	end
	if not root or lowGfx() then
		FX.Play("Smoke", ground, { seconds = seconds })
		return
	end
	local bomb: any = FX.Prop("BombaFumaca")
	if not bomb then
		bomb = Instance.new("Part") -- sem o modelo do Blender: uma bola escura
		bomb.Shape = Enum.PartType.Ball
		bomb.Size = Vector3.one * 1.1
		bomb.Color = Color3.fromRGB(52, 60, 112)
		bomb.Material = Enum.Material.SmoothPlastic
		bomb.Anchored, bomb.CanCollide, bomb.CanTouch, bomb.CanQuery = true, false, false, false
	end
	bomb.Parent = FX.Folder()
	Debris:AddItem(bomb, 3)
	local character = data.Model :: Model
	local hand = character:FindFirstChild("RightHand") or character:FindFirstChild("Right Arm")
	local cfg = X.Bomb
	local target = ground + flatLook(root) * cfg.Ahead + Vector3.new(0, 0.6, 0)
	local from: Vector3? = nil
	eachFrame(function(t: number): boolean
		if t < cfg.Release and hand and hand:IsA("BasePart") and hand.Parent then
			from = hand.Position - Vector3.new(0, 0.5, 0)
			bomb:PivotTo(CFrame.new(from :: Vector3))
			return true
		end
		local start = from or root.Position
		local u = math.clamp((t - cfg.Release) / cfg.Roll, 0, 1)
		bomb:PivotTo(CFrame.new(start:Lerp(target, u)) * CFrame.Angles(-u * 5, 0, 0))
		if u < 1 then
			return true
		end
		bomb:Destroy()
		FX.Play("Smoke", ground, { seconds = math.max(0.5, seconds - t) })
		return false
	end)
end

function kinds.Banana(data)
	if data.Model then
		BodyAnim.Play(data.Model, "DropBanana")
	end
end

function kinds.Slip(data)
	local seconds = data.Seconds or 2
	FX.Play("Slip", data.At)
	if data.Model then
		BodyAnim.Play(data.Model, "Slip", { seconds = seconds })
		FX.Play("Dizzy", data.Model, { seconds = seconds, body = false }) -- as estrelinhas em volta da cabeça
	end
end

function kinds.SkateOn(data)
	FX.Sound("Skate", data.At)
	if data.Model then
		hopOn(data.Model)
	end
end

function kinds.SkateOff(data)
	if data.Model then
		stopRide(data.Model)
	end
end

function kinds.SkateFall(data)
	local root = rootOf(data.Model)
	local ground = groundUnder(data.At)
	if data.Model and root then
		stopRide(data.Model)
		BodyAnim.Play(data.Model, "SkateFall") -- cai e já levanta: ele continua podendo correr
		flySkate(root, ground)
	end
	FX.Play("Slip", ground, { peel = false })
end

function kinds.HideIn(data)
	local place = data.Place or data.At
	local kind = data.Place and data.Place:GetAttribute("Kind")
	local clip = BodyClips.Get("HideJump")
	local length = if clip then clip.Length else 0.5
	local root = rootOf(data.Model)
	local ghost, body = ghostOf(data.Model, length + 0.5)
	if ghost and body and root then
		-- o servidor já o pôs no meio da lixeira: o pulo vem de trás, para onde ele olhava, com a tampa aberta até ele cair lá dentro
		local hop = if kind == "Lixeira" then X.Hide.Lixeira else X.Hide
		local look = flatLook(root)
		local to = Vector3.new(data.At.X, root.Position.Y, data.At.Z)
		local from = to - look * hop.From
		if kind == "Lixeira" then
			FX.OpenLid(place, kind, length)
		end
		local facing = CFrame.lookAlong(Vector3.zero, look).Rotation
		body.CFrame = CFrame.new(from) * facing
		BodyAnim.Play(ghost, "HideJump")
		eachFrame(function(t: number): boolean
			if not body.Parent then
				return false
			end
			local u = math.clamp((t - length * 0.3) / (length * 0.7), 0, 1)
			body.CFrame = CFrame.new(from:Lerp(to, u) + Vector3.new(0, EscapeFxRules.Hop(u, hop), 0)) * facing
			if u < 1 then
				return true
			end
			ghost:Destroy()
			FX.Sound("HideIn", data.At)
			FX.Play("HideShake", place, { kind = kind })
			return false
		end)
	else
		FX.Sound("HideIn", data.At)
		FX.Play("HideShake", place, { kind = kind })
	end
end

function kinds.HideOut(data)
	local at = if data.Place then data.Place.Position else data.At
	FX.Sound("HideIn", at)
	FX.Play("HideShake", data.Place or at, { kind = data.Place and data.Place:GetAttribute("Kind") })
	if data.Model then
		BodyAnim.Play(data.Model, "HideOut")
	end
end

function kinds.SewerIn(data)
	local seconds = data.Seconds or 2
	FX.Sound("SewerIn", data.At)
	FX.Play("SewerBurst", data.At, { slide = true, seconds = math.min(1.1, seconds) })
	local root = rootOf(data.Model)
	local ghost, body = ghostOf(data.Model, 1)
	if ghost and body and root then
		body.CFrame = CFrame.new(data.At + Vector3.new(0, feetOf(data.Model, root), 0)) * CFrame.lookAlong(Vector3.zero, flatLook(root)).Rotation
		BodyAnim.Play(ghost, "SewerDown")
		task.delay(0.72, function()
			ghost:Destroy()
		end)
	end
	if data.Mine and data.To and EscapeFX.Scenes then
		EscapeFX.Scenes.Sewer(data.At, data.To, seconds)
	end
end

function kinds.SewerOut(data)
	local at = if data.Place then data.Place.Position else groundUnder(data.At)
	FX.Sound("SewerIn", at)
	FX.Play("SewerBurst", at)
	if data.Model then
		BodyAnim.Play(data.Model, "SewerUp")
	end
end

function kinds.Escaped(data)
	FX.Sound("Escaped", if data.Mine then nil else data.At)
	if data.Model then
		BodyAnim.Play(data.Model, "Escaped")
	end
	if data.Mine and EscapeFX.Scenes then
		EscapeFX.Scenes.Escaped()
	end
end

---------------------------------------------------------------------
-- Entrada
---------------------------------------------------------------------

function EscapeFX.On(data: any)
	if type(data) ~= "table" or type(data.Kind) ~= "string" then
		return
	end
	local run = kinds[data.Kind]
	if not run then
		return
	end
	local mine = data.UserId ~= nil and data.UserId == localPlayer.UserId
	local model = if typeof(data.Model) == "Instance" and data.Model:IsA("Model") and data.Model.Parent then data.Model else nil
	if not model and type(data.UserId) == "number" then
		local who = Players:GetPlayerByUserId(data.UserId)
		model = who and who.Character
	end
	local at = if typeof(data.At) == "Vector3" then data.At else (model and model:GetPivot().Position)
	if not at then
		return
	end
	local camera = workspace.CurrentCamera
	if not mine and camera and (camera.CFrame.Position - at).Magnitude > X.Far then
		return
	end
	local seconds = data.Seconds
	local notice: Notice = {
		Kind = data.Kind,
		At = at,
		To = if typeof(data.To) == "Vector3" then data.To else nil,
		Seconds = if type(seconds) == "number" and seconds == seconds then math.clamp(seconds, 0.1, 60) else nil,
		Place = if typeof(data.Place) == "Instance" and data.Place:IsA("BasePart") then data.Place else nil,
		Model = model,
		Mine = mine,
	}
	local ok, err = pcall(run, notice)
	if not ok and not warned[data.Kind] then
		warned[data.Kind] = true
		warn("[EscapeFX]", data.Kind, err)
	end
end

function EscapeFX.Start()
	local conns: { [Player]: RBXScriptConnection } = {}
	local function watch(player: Player, character: Model)
		if conns[player] then
			conns[player]:Disconnect()
		end
		local born = false -- quem entrou no meio já está andando: não sobe de novo
		local function refresh()
			if character:GetAttribute("Skate") == true and character:GetAttribute("Ride") == nil then -- (num veículo da corrida quem anima é o RideFX)
				startRide(character)
				local ride = riding[character] and riding[character].Ride
				if ride and born then
					ride.Mount() -- depois da queda o servidor devolve o skate sem avisar: ele sobe de novo
				end
			else
				stopRide(character)
			end
		end
		conns[player] = character:GetAttributeChangedSignal("Skate"):Connect(refresh)
		character:GetAttributeChangedSignal("SkateStyle"):Connect(function()
			if riding[character] then
				FX.Play("SkateTrail", character, { on = true }) -- trocou de estilo andando: o rastro novo no lugar do velho
			end
		end)
		task.spawn(function()
			character:WaitForChild("HumanoidRootPart", 10)
			refresh()
			born = true
		end)
	end
	local function onPlayer(player: Player)
		player.CharacterAdded:Connect(function(character: Model)
			watch(player, character)
		end)
		player.CharacterRemoving:Connect(stopRide)
		if player.Character then
			watch(player, player.Character)
		end
	end
	Players.PlayerAdded:Connect(onPlayer)
	Players.PlayerRemoving:Connect(function(player: Player)
		if conns[player] then
			conns[player]:Disconnect()
			conns[player] = nil
		end
	end)
	for _, player in Players:GetPlayers() do
		task.spawn(onPlayer, player)
	end
end

return EscapeFX
