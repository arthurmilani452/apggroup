--[[
	Floors (ModuleScript em StarterPlayer > StarterPlayerScripts): os ANDARES POR DENTRO da base na tela (Shared/FloorBook). Junta as partes: o elevador em 3D no salão e nos
	andares (FloorLift), o monte (FloorPile), a janela (FloorPanel) e a viagem (FloorRide). A sala em si é do HomeInside (o atributo HomeFloor), e quem leva é o servidor.
	  • o botão do elevador abre a janela; de malote nas costas, lá em cima, ele desce direto: quem está fugindo não escolhe nada
	  • escolheu: o servidor aceita, a porta de verdade abre, a pessoa entra na cabine e as folhas fecham na tela; atrás delas a sala troca; chegou, elas abrem, com a câmera
	    atrás da pessoa. Não valeu (foi derrubada, saiu da porta, a casa fechou): elas abrem onde ela está
	  • quem está na mesma sala vê a porta abrir e fechar e a luz do andar mudar
	  Floors.Start()
	  Floors.SetSnapshot(state)      cada State (Floors = { Worth, Zone })
	  Floors.Signal(sinal)           o que o Effect "Home" faz com os passos "lift", "stay", "out" e "toss" (a conferência chama)
	  Floors.Go(andar)               pede a viagem ao servidor (o que a janela faz)
]]

local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local FloorLayout = require(Shared:WaitForChild("FloorLayout"))
local Rules = require(Shared:WaitForChild("FloorRules"))
local Cutscenes = require(script.Parent:WaitForChild("Cutscenes"))
local FloorLift = require(script.Parent:WaitForChild("FloorLift"))
local FloorPanel = require(script.Parent:WaitForChild("FloorPanel"))
local FloorPile = require(script.Parent:WaitForChild("FloorPile"))
local FloorRide = require(script.Parent:WaitForChild("FloorRide"))
local HomeInside = require(script.Parent:WaitForChild("HomeInside"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))

local Floors = {}

local BODY = "AvenidaLiftBody"
local STEP_IN = 0.3 -- a porta de verdade abre e a pessoa entra: só depois as folhas fecham na tela (s)
local LATE = 1.6 -- o servidor não levou até tanto depois da hora: as folhas abrem onde a pessoa está (s)
local LEAVE = 12 -- a tantos studs da porta a janela se fecha
local SHOW = 0.9 -- a porta de verdade fica aberta tanto tempo depois que alguém passa (s)
local player = Players.LocalPlayer

local state: any = nil -- o State.Floors da pessoa
local lift: FloorLift.Lift? = nil -- o da sala que está na tela
local pile: FloorPile.Pile? = nil
local base = 0 -- a base dessa sala
local cars: { [number]: number } = {} -- em que andar está a cabine de cada base, pelo que esta tela já viu
local riding = false
local swings = 0
local started = false

local function plotOf(index: number): Instance?
	local plots = Workspace:FindFirstChild("Plots")
	return plots and plots:FindFirstChild("Plot" .. index)
end

local function homeOf(index: number): Instance?
	local homes = Workspace:FindFirstChild("Homes")
	return homes and homes:FindFirstChild("Home" .. index)
end

local function here(): (number?, number)
	return tonumber(player:GetAttribute("HomeIn")), tonumber(player:GetAttribute("HomeFloor")) or 1
end

local function guard(name: string, run: (...any) -> (), ...: any)
	local ok, err = pcall(run, ...)
	if not ok then
		warn("[Floors]", name, err)
	end
end

---------------------------------------------------------------------
-- A sala que está na tela
---------------------------------------------------------------------

local function clear()
	if lift then
		lift.Drop()
		lift = nil
	end
	if pile then
		pile.Drop()
		pile = nil
	end
end

local function mount(index: number, floor: number)
	clear()
	local home, plot = homeOf(index), plotOf(index)
	local top = home and tonumber(home:GetAttribute("Floors")) or 1
	if top < 2 or not plot then
		return -- base de madeira: não há elevador
	end
	local folder = Workspace:FindFirstChild("AvenidaFloors") or Instance.new("Folder")
	folder.Name = "AvenidaFloors"
	folder.Parent = Workspace
	base = index
	lift = FloorLift.Mount(index, floor, top, folder)
	if lift then
		lift.Light(cars[index] or floor)
		lift.Look()
	end
	if floor > 1 then
		pile = FloorPile.Mount(index, floor, plot, folder)
		if pile then
			pile.Update(state)
		end
	end
end

-- a porta de verdade abre e, um instante depois, fecha
local function pass()
	local door = lift
	if not door then
		return
	end
	swings += 1
	local mine = swings
	door.Swing(true)
	task.delay(SHOW, function()
		if mine == swings and lift == door then
			door.Swing(false)
		end
	end)
end

---------------------------------------------------------------------
-- A viagem
---------------------------------------------------------------------

-- entra na cabine: a folha da porta deixa passar só nesta tela, e o corpo anda até o meio dela (o controle do jogador não manda neste meio segundo)
local function stepIn(index: number, floor: number): () -> ()
	local home = homeOf(index)
	local room = home and home:FindFirstChild("Floor" .. floor)
	local leaf = room and room:FindFirstChild("LiftDoor")
	local character = player.Character
	local root, humanoid = character and character:FindFirstChild("HumanoidRootPart"), character and character:FindFirstChildOfClass("Humanoid")
	local door = lift
	if not (leaf and leaf:IsA("BasePart") and door and root and root:IsA("BasePart") and humanoid) then
		return function() end
	end
	leaf.CanCollide = false
	local goal = door.Frame * Vector3.new(0, 0, FloorLayout.Lift.D * 0.48)
	RunService:BindToRenderStep(BODY, Enum.RenderPriority.Input.Value + 1, function()
		local way = goal - root.Position
		way = Vector3.new(way.X, 0, way.Z)
		local far = way.Magnitude
		humanoid:Move(if far > 0.2 then way.Unit * math.min(far / 1.5, 1) else Vector3.zero, false)
	end)
	return function()
		pcall(RunService.UnbindFromRenderStep, RunService, BODY)
		leaf.CanCollide = true
	end
end

-- do outro lado, a câmera de sempre atrás da pessoa, olhando a sala
local function look()
	local camera, character = Workspace.CurrentCamera, player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if camera and root and root:IsA("BasePart") and not Cutscenes.Busy() and camera.CameraType == Enum.CameraType.Custom then
		local head = root.Position + Vector3.new(0, 1.5, 0)
		local far = math.clamp((camera.CFrame.Position - head).Magnitude, 0.5, 13)
		local ahead = root.CFrame.LookVector
		camera.CFrame = CFrame.lookAt(head - (ahead - Vector3.new(0, 0.32, 0)).Unit * far, head)
	end
end

local function trip(index: number, from: number, to: number, seconds: number)
	local t0 = os.clock()
	local out = stepIn(index, from)
	pass()
	if to > 1 then
		task.spawn(HomeInside.PrepareFloor, index, to)
	end
	task.wait(STEP_IN)
	FloorRide.Shut(from, to)
	repeat
		task.wait()
		local now, floor = here()
	until now ~= index or floor == to or os.clock() - t0 > seconds + LATE or not riding
	out()
	local now, floor = here()
	if now == index and floor == to then
		while not FloorRide.Closed() and os.clock() - t0 < seconds + LATE do -- com a rede lenta a pessoa chega antes de as folhas fecharem
			task.wait()
		end
		guard("sala", HomeInside.Tick) -- a sala nova, atrás das folhas
		look()
	end
	FloorRide.Open()
	pass()
end

function Floors.Go(to: number)
	local index, from = here()
	if riding or not index or to == from then
		return
	end
	riding = true
	local remote = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Floors") :: RemoteFunction
	local called, ok, why, seconds = pcall(function(): (boolean, string?, number?)
		return remote:InvokeServer("Ride", to)
	end)
	if called and ok == true then
		guard("viagem", trip, index, from, to, tonumber(seconds) or 2)
		FloorRide.Open()
	elseif called and type(why) == "string" then
		PanelKit.Toast(why, "bad")
	end
	riding = false
end

-- o que os outros veem (e a luz do andar de todos): { step, plot, from, to, by, time }
function Floors.Signal(e: any)
	if type(e) ~= "table" or type(e.plot) ~= "number" then
		return
	end
	local mine = e.by == player.UserId
	if e.step == "lift" and type(e.from) == "number" and type(e.to) == "number" then
		local seconds = tonumber(e.time) or 2
		if not mine and lift and base == e.plot and lift.Floor == e.from then
			pass()
		end
		task.delay(seconds, function()
			cars[e.plot] = e.to
			if lift and base == e.plot then
				lift.Light(e.to)
				if not mine and lift.Floor == e.to then
					pass()
				end
			end
		end)
	elseif mine and (e.step == "stay" or e.step == "out" or e.step == "toss") then
		riding = false -- o pedido não valeu mais: as folhas abrem aqui mesmo (a viagem vê isto)
	end
end

---------------------------------------------------------------------
-- A janela
---------------------------------------------------------------------

local function show(point: BasePart)
	local index, at = here()
	local home, plot = if index then homeOf(index) else nil, if index then plotOf(index) else nil
	if not (index and home and plot) or riding or FloorRide.Busy() then
		return
	end
	local character = player.Character
	if at > 1 and character and (tonumber(character:GetAttribute("Carrying")) or 0) > 0 then
		task.spawn(Floors.Go, 1)
		return
	end
	FloorPanel.Open({
		Plot = plot, Top = tonumber(home:GetAttribute("Floors")) or 1, At = at,
		Go = function(floor: number)
			task.spawn(Floors.Go, floor)
		end,
	})
	task.spawn(function() -- foi embora da porta (ou foi posta para fora): a janela se fecha
		while FloorPanel.Shown() do
			local root = PanelKit.RootPart()
			if not root or not point:IsDescendantOf(Workspace) or (root.Position - point.Position).Magnitude > LEAVE then
				FloorPanel.Close()
				return
			end
			task.wait(0.3)
		end
	end)
end

function Floors.SetSnapshot(snapshot: any)
	state = if type(snapshot) == "table" then snapshot.Floors else nil
	if pile then
		guard("monte", pile.Update, state)
	end
end

function Floors.Start()
	if started or not Rules.On() then
		return
	end
	started = true
	HomeInside.Changed:Connect(function(index: number, on: boolean)
		if on then
			guard("salão", mount, index, 1)
		else
			clear()
		end
	end)
	HomeInside.Upstairs:Connect(function(index: number, floor: number?)
		if floor then
			guard("andar", mount, index, floor)
		else
			clear()
		end
	end)
	local now, up = HomeInside.Now(), HomeInside.Floor()
	if now then
		guard("salão", mount, now, 1)
	elseif up then
		guard("andar", mount, tonumber(player:GetAttribute("HomeIn")) or 0, up)
	end
	ProximityPromptService.PromptTriggered:Connect(function(prompt: ProximityPrompt, who: Player)
		local point = prompt.Parent
		if who == player and prompt:GetAttribute("ObjectKey") == "LIFT" and point and point:IsA("BasePart") then
			show(point)
		end
	end)
	local remote = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Effect") :: UnreliableRemoteEvent
	remote.OnClientEvent:Connect(function(name: any, _, extra: any)
		if name == "Home" then
			guard("sinal", Floors.Signal, extra)
		end
	end)
	-- a base ganhou andares com a pessoa dentro: o elevador nasce (ou ganha a luzinha nova) na hora
	local tops: { [number]: any } = {}
	local turn = 0
	while true do
		task.wait(Config.Home.Inside.Tick)
		turn += 1
		if lift then
			guard("elevador", lift.Look)
		end
		if turn % 5 == 0 then
			if pile then
				guard("monte", pile.Update, state)
			end
			local index = HomeInside.Now()
			local home = if index then homeOf(index) else nil
			local top = home and home:GetAttribute("Floors")
			if index and tops[index] ~= top then
				tops[index] = top
				guard("salão", mount, index, 1)
			end
		end
	end
end

return Floors
