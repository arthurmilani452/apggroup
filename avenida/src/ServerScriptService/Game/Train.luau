--[[
	Train (servidor): o Expresso Cochilo, o trem abandonado do Deserto (Workspace.Trem, do builder/trem.py). O servidor decide tudo; as
	contas são do Shared/TrainRules e todo número vem do Config.Train.
	- A PORTA NA CARA: quem é perseguido (o Chased do Chase) atravessa uma porta entre vagões e, assim que ele sai do vão, ela fecha atrás
	  dele, se tem policial ou segurança vindo do outro lado. Fechada ela segura (a peça Tranca), e quem persegue dá de cara nela: o mesmo
	  tombo da casca de banana (Police.Slip, Guards.Slip), por Slam.Fall s, com o baque o jogando um pouco para trás (Recoil). Abre sozinha e
	  descansa Slam.Rest s; no máximo Slam.PerChase por perseguição. Nunca fecha com alguém no vão.
	- O TREM ACORDA quando alguém perseguido entra: o servidor só escreve a hora (o atributo WakeAt da pasta) e cada tela mostra (TrainFX).
	- Atributos, com a hora do servidor (Workspace:GetServerTimeNow): SlamAt em cada Porta<n>, WakeAt na pasta Trem.
	- Aviso para a tela: Remotes.Event "TrainSlam" { Model, At, Seconds }: o policial que deu de cara.
	Os lugares são lidos do mapa: Porta<n>.Plano (o plano da porta; o -Z dele olha para a frente do trem) e Pontos.Carro<n> (o de dentro).
	O "jogador" pode ser uma tabela com Character, UserId e GetAttribute (o trem_check): só um Player de verdade recebe aviso.
	  Train.Setup(folder)          liga um trem do mapa (o Init liga o Workspace.Trem)
	  Train.Step(now)              um passo do laço
	  Train.OnPlayerRemoving(player)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local TrainRules = require(ReplicatedStorage.Shared.TrainRules)
local Registry = require(script.Parent.Registry)

local Train = {}

local S = Config.Train.Slam
local W = Config.Train.Wake
local TICK = 0.1
local AROUND = 24 -- (studs) quem está mais longe que isto do trem não conta

type Pending = { player: any, side: number, untilAt: number }
type Door = {
	model: Instance,
	plane: BasePart,
	bar: BasePart,
	rules: TrainRules.Door,
	pending: Pending?,
	side: number, -- para que lado passou quem fugiu, na última batida
	hit: { [Instance]: boolean }, -- quem já deu de cara nesta batida
}

local folder: Instance? = nil
local doors: { Door } = {}
local rooms: { BasePart } = {}
local center, radius = Vector3.zero, 0
local runs: { [any]: TrainRules.Run } = {}
local lastAt: { [any]: Vector3 } = {}
local wokeAt: number? = nil

-- quem joga agora (o trem_check troca por bonecos)
Train.Source = function(): { any }
	return Players:GetPlayers()
end

local function rootOf(player: any): BasePart?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") and character.Parent then root else nil
end

local function isPlayer(player: any): boolean
	return typeof(player) == "Instance" and player:IsA("Player")
end

-- um ponto do mundo no frame de uma peça
local function spot(part: BasePart, at: Vector3): TrainRules.Spot
	local p = part.CFrame:PointToObjectSpace(at)
	return { X = p.X, Y = p.Y, Z = p.Z }
end

local function near(at: Vector3): boolean
	local d = at - center
	return d.X * d.X + d.Z * d.Z <= radius * radius
end

local function inside(at: Vector3): boolean
	for _, room in rooms do
		local p, half = room.CFrame:PointToObjectSpace(at), room.Size / 2
		if math.abs(p.X) <= half.X and math.abs(p.Y) <= half.Y and math.abs(p.Z) <= half.Z then
			return true
		end
	end
	return false
end

-- os policiais e seguranças perto do trem: { Model, Root, Down, Harmless, System }
local function cops(): { any }
	local list = {}
	for _, name in { "Police", "Guards" } do
		local system = Registry[name]
		if system and system.Bodies then
			for _, body in system.Bodies() do
				if near(body.Root.Position) then
					table.insert(list, body)
				end
			end
		end
	end
	return list
end

local function shut(door: Door, on: boolean)
	if door.bar.CanCollide ~= on then
		door.bar.CanCollide = on
	end
end

local function slam(door: Door, pending: Pending, now: number)
	TrainRules.Slam(door.rules, runs[pending.player], now, S)
	door.side = pending.side
	door.hit = {}
	door.pending = nil
	shut(door, true)
	door.model:SetAttribute("SlamAt", Workspace:GetServerTimeNow())
	if isPlayer(pending.player) then
		if Registry.Remotes then
			Registry.Remotes.NotifyPlayer(pending.player, "TRAIN_SLAM", nil, "good")
		end
		if Registry.Analytics then
			Registry.Analytics.Log(pending.player, "porta_na_cara")
		end
	end
end

-- a pessoa passou por esta porta: bate assim que ela sai do vão, se tem alguém vindo atrás
local function stepPending(door: Door, now: number, people: { any }, bodies: { any })
	local pending = door.pending :: Pending
	local run, root = runs[pending.player], rootOf(pending.player)
	if now > pending.untilAt or not run or not root or not TrainRules.CanSlam(door.rules, run, now, S) then
		door.pending = nil
		return
	end
	local at = spot(door.plane, root.Position)
	if at.Z * pending.side < 0 then
		door.pending = nil -- voltou
		return
	end
	if not TrainRules.Through(pending.side, at, S) then
		return
	end
	local others, chasers = {}, {}
	for _, other in people do
		local r = rootOf(other)
		if r then
			table.insert(others, spot(door.plane, r.Position))
		end
	end
	for _, body in bodies do
		if not body.Down and not body.Harmless then
			table.insert(chasers, spot(door.plane, body.Root.Position))
		end
	end
	if TrainRules.Free(others, S) and TrainRules.Chaser(pending.side, chasers, S) then
		slam(door, pending, now)
	end
end

-- o baque: quem caiu já está ancorado (Slip), então vai para trás pelo CFrame, sem virar
local function shove(root: BasePart, door: Door, to: TrainRules.Spot)
	local at = door.plane.CFrame:PointToWorldSpace(Vector3.new(to.X, to.Y, to.Z))
	local info = TweenInfo.new(S.Shove, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
	TweenService:Create(root, info, { CFrame = root.CFrame - root.Position + at }):Play()
end

-- fechada: quem persegue e chega nela cai, uma vez por batida
local function stepShut(door: Door, bodies: { any })
	for _, body in bodies do
		local at = spot(door.plane, body.Root.Position)
		if not body.Down and not body.Harmless and not door.hit[body.Model] and TrainRules.Bumps(door.side, at, S) then
			if body.System.Slip(body.Model, S.Fall) then
				door.hit[body.Model] = true
				body.Down = true
				if Registry.Remotes then
					Registry.Remotes.Event:FireAllClients("TrainSlam", { Model = body.Model, At = body.Root.Position, Seconds = S.Fall })
				end
				shove(body.Root, door, TrainRules.Recoil(door.side, at, S))
			end
		end
	end
end

function Train.Step(now: number)
	if not folder then
		return
	end
	local people = {}
	for _, player in Train.Source() do
		local root = rootOf(player)
		local at = if root then root.Position else nil
		local before = lastAt[player]
		local close = at ~= nil and near(at)
		lastAt[player] = if close then at else nil
		local run = runs[player]
		if not run then
			run = TrainRules.Run()
			runs[player] = run
		end
		local chased = TrainRules.Chased(run, player:GetAttribute("Chased") == true, now, S)
		if at and close then
			table.insert(people, player)
			if chased then
				if TrainRules.Wakes(wokeAt, now, W) and inside(at) then
					wokeAt = now
					folder:SetAttribute("WakeAt", Workspace:GetServerTimeNow())
				end
				if before then
					for _, door in doors do
						local side = TrainRules.Crossed(spot(door.plane, before), spot(door.plane, at), S)
						if side and TrainRules.CanSlam(door.rules, run, now, S) then
							door.pending = { player = player, side = side, untilAt = now + S.Wait }
						end
					end
				end
			end
		end
	end
	local bodies: { any }? = nil
	for _, door in doors do
		if door.pending then
			bodies = bodies or cops()
			stepPending(door, now, people, bodies :: { any })
		end
		local closed = TrainRules.Shut(door.rules, now)
		if closed then
			bodies = bodies or cops()
			stepShut(door, bodies :: { any })
		end
		shut(door, closed)
	end
end

function Train.Setup(top: Instance): boolean
	folder, doors, rooms, wokeAt = nil, {}, {}, nil
	table.clear(runs)
	table.clear(lastAt)
	for _, model in top:GetChildren() do
		if string.match(model.Name, "^Porta%d+$") then
			local plane, bar = model:FindFirstChild("Plano"), model:FindFirstChild("Tranca")
			if plane and plane:IsA("BasePart") and bar and bar:IsA("BasePart") then
				table.insert(doors, { model = model, plane = plane, bar = bar, rules = TrainRules.Door(), pending = nil, side = 1, hit = {} })
			end
		end
	end
	local dots = top:FindFirstChild("Pontos")
	local low, high = Vector3.one * math.huge, -Vector3.one * math.huge
	for _, room in if dots then dots:GetChildren() else {} do
		if room:IsA("BasePart") and string.match(room.Name, "^Carro%d+$") then
			table.insert(rooms, room)
			low, high = low:Min(room.Position), high:Max(room.Position)
		end
	end
	if #doors == 0 or #rooms == 0 then
		return false
	end
	center = (low + high) / 2
	radius = (high - low).Magnitude / 2 + AROUND
	folder = top
	return true
end

function Train.OnPlayerRemoving(player: any)
	runs[player] = nil
	lastAt[player] = nil
	for _, door in doors do
		if door.pending and door.pending.player == player then
			door.pending = nil
		end
	end
end

function Train.Init()
	local top = Workspace:FindFirstChild("Trem")
	if not top or not Train.Setup(top) then
		return -- mapa sem o trem
	end
	task.spawn(function()
		while true do
			task.wait(TICK)
			local ok, err = pcall(Train.Step, os.clock())
			if not ok then
				warn("[Train] erro no laço:", err)
			end
		end
	end)
end

return Train
