--[[
	HomeToss (ModuleScript em StarterPlayer > StarterPlayerScripts): o segurança da casa pôs alguém para fora. O servidor (Game/HomeGuards e Game/Home)
	decide tudo: quem caiu ganha o atributo Tossed (a base) e, Config.HomeGuards.Toss.At segundos depois, já está caído na calçada, com o Effect
	"Home" step "toss". Aqui é só o desenho, pela conta do Shared/TossActs:
	  quem levou      o segurança enche a tela (a câmera no chão, ao lado dele); corta para a rua: a porta escancara e ele sai voando
	  quem está perto vê o voo por cima do portão, o tombo, e o segurança na porta limpando as mãos (KeeperActs.Dust)
	A raiz do boneco fica onde o servidor a pôs; quem voa é o corpo desenhado (BodyAnim.Pose). Sempre termina: devolve o corpo, a porta e a câmera.
	"Menos movimento": nada disto (o HomeScene pisca, como em qualquer saída).
	  • HomeToss.Start()              liga
	  • HomeToss.Caught(boneco, base) alguém acabou de cair lá dentro (atributo Tossed)
	  • HomeToss.Out(sinal)           o Effect "Home" step "toss"
	  • HomeToss.Step()               um quadro
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local KeeperActs = require(Shared:WaitForChild("KeeperActs"))
local TossActs = require(Shared:WaitForChild("TossActs"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local Cutscenes = require(script.Parent:WaitForChild("Cutscenes"))
local DoorFX = require(script.Parent:WaitForChild("DoorFX"))
local FX = require(script.Parent:WaitForChild("FX"))
local GuardLife = require(script.Parent:WaitForChild("GuardLife"))
local HomeScene = require(script.Parent:WaitForChild("HomeScene"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local KnockFX = require(script.Parent:WaitForChild("KnockFX"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))

local player = Players.LocalPlayer
local T = Config.HomeGuards.Toss
local HomeToss = {}

type Flight = {
	Character: Model, Root: BasePart, Hip: CFrame, Frame: CFrame, T0: number, Said: number, Guard: any?, Folder: Folder?, Mine: boolean,
	Dust: (t: number) -> { [string]: { number } }, -- como ele se espana na porta: o jeito dele (GuardLife) ou o de todos
}
type Mine = { Character: Model, Index: number, T0: number, Fallen: Vector3, Guard: BasePart?, Stand: number, Tall: number, Flight: Flight?, Over: boolean }

local flights: { Flight } = {}
local mine: Mine? = nil
local started = false

local KEEP = { AvenidaCinema = true }
local BEATS = TossActs.Beats

local function plotOf(index: number): (Instance?, CFrame?)
	local plots = Workspace:FindFirstChild("Plots")
	local plot = plots and plots:FindFirstChild("Plot" .. index)
	local anchors = plot and plot:FindFirstChild("Anchors")
	return plot, if anchors and anchors:IsA("BasePart") then anchors.CFrame else nil
end

local function keeperOf(index: number): Model?
	local folder = Workspace:FindFirstChild("Guards")
	for _, model in if folder then folder:GetChildren() else {} do
		if model:GetAttribute("HomeGuard") == index and model:IsA("Model") then
			return model
		end
	end
	return nil
end

local function near(at: Vector3): boolean
	local camera = Workspace.CurrentCamera
	return camera ~= nil and (camera.CFrame.Position - at).Magnitude <= T.See
end

---------------------------------------------------------------------
-- Fora: o voo
---------------------------------------------------------------------

local function drop(flight: Flight)
	local at = table.find(flights, flight)
	if at then
		table.remove(flights, at)
	end
	BodyAnim.Pose(flight.Character, nil)
	if flight.Folder then
		flight.Folder:Destroy()
	end
end

-- { quando, som, volume, velocidade, poeira (Config.HomeGuards.Toss.Puffs), onde ("door" ou o corpo) }
local CUES: { { any } } = {
	{ 0, "Throw", 0.8, 0.62 },
	{ 0.02, "Hit_TacoMadeira", 0.5, 0.55, "Out", "door" },
	{ 0.12, "TossFly", 0.55, 1 },
	{ BEATS.Dust, "TossDust", 0.5, 1, nil, "door" },
	{ BEATS.Hit, "Hit_TacoMadeira", 0.75, 0.7, "Hit" },
	{ BEATS.Rest, "Boing", 0.35, 0.8, "Rest" },
	{ BEATS.Slam, "Hit_TacoMadeira", 0.45, 0.45, nil, "door" },
}

local function cue(flight: Flight, row: { any }, body: Vector3)
	local door = (flight.Frame * CFrame.new(TossActs.Door[1], TossActs.Door[2], TossActs.Door[3])).Position
	local at = if row[6] == "door" then door else body
	FX.Sound(row[2], at, row[3], row[4])
	if row[5] then
		FX.Puff(CFrame.new(if row[6] == "door" then door else Vector3.new(at.X, flight.Frame.Y + 0.2, at.Z)) * CFrame.Angles(math.pi / 2, 0, 0), T.Puffs[row[5]])
	end
	if row[5] == "Hit" and flight.Mine then
		Juice.Shake(T.Shake[1], T.Shake[2])
	end
end

-- a reserva de quem não tem o corpo do Blender: o KeeperActs dá graus, e o GuardLife.Act, radianos
local function dust(t: number): { [string]: { number } }
	return SceneKit.Rad(KeeperActs.Dust(t))
end

-- o segurança na porta: uma cópia dele, só nesta tela (o de verdade está no salão)
local function keeperAt(flight: Flight, index: number)
	local keeper = keeperOf(index)
	if not keeper or SceneKit.Low() then
		return
	end
	local folder = Instance.new("Folder")
	folder.Name = "Keeper"
	folder.Parent = FX.Folder()
	flight.Folder = folder
	flight.Guard = SceneKit.Statue(keeper, folder)
	flight.Dust = GuardLife.Act(keeper, "Dust") or dust
end

local function fly(character: Model, index: number, own: boolean): Flight?
	local plot, frame = plotOf(index)
	local root = character:FindFirstChild("HumanoidRootPart")
	local links = BodyAnim.Links(character, { "Root" })
	if not (plot and frame and root and root:IsA("BasePart") and links) or not near((frame * CFrame.new(0, 0, 20)).Position) and not own then
		return nil
	end
	for _, other in flights do
		if other.Character == character then
			return other -- o aviso e a troca de lugar chegaram os dois
		end
	end
	KnockFX.Stop(character) -- o nocaute do salão acaba aqui: o corpo é desta cena
	local flight: Flight = { Character = character, Root = root, Hip = links.Root.C0, Frame = frame, T0 = os.clock(), Said = 0, Guard = nil, Dust = dust, Folder = nil, Mine = own }
	table.insert(flights, flight)
	keeperAt(flight, index)
	DoorFX.Pass(plot, T.Door, BEATS.Slam - Config.Home.Scene.Shut)
	return flight
end

local function step(flight: Flight, now: number): boolean
	local t = now - flight.T0
	if t >= TossActs.Length or not flight.Character.Parent or not flight.Root.Parent or (t > 0.5 and flight.Character:GetAttribute("Knocked") ~= true) then
		return false
	end
	local waist, joints, weight = TossActs.Body(t)
	local at = flight.Frame * waist
	local pose: { [string]: CFrame } = {}
	for name, v in joints do
		pose[name] = CFrame.Angles(math.rad(v[1]), math.rad(v[2]), math.rad(v[3]))
	end
	pose.Root = flight.Hip:Inverse() * flight.Root.CFrame:ToObjectSpace(at) * flight.Hip
	BodyAnim.Pose(flight.Character, pose, weight)
	while CUES[flight.Said + 1] and t >= CUES[flight.Said + 1][1] do
		flight.Said += 1
		cue(flight, CUES[flight.Said], at.Position)
	end
	local keeper = flight.Guard
	if keeper then
		-- vem do escuro até a soleira, limpa as mãos quando a pessoa bate no chão, e entra dando tchau enquanto a porta fecha
		local come = math.clamp((t - 0.25) / 0.35, 0, 1) * (1 - math.clamp((t - BEATS.Slam + 0.52) / 0.28, 0, 1))
		keeper.Place(flight.Frame * CFrame.new(0, Config.HomeGuards.Toss.Floor, -4.6 + 3.4 * come) * CFrame.Angles(0, math.pi, 0), flight.Dust(math.max(0, t - BEATS.Dust)))
	end
	return true
end

---------------------------------------------------------------------
-- Quem levou: dentro e fora num filme só
---------------------------------------------------------------------

local function finish(m: Mine)
	m.Over = true
	if mine == m then
		mine = nil
	end
	HomeScene.Quiet = false
end

local function film(m: Mine)
	Cutscenes.Film(function(): (CFrame?, number?)
		local now = os.clock()
		local flight = m.Flight
		if m.Over or player.Character ~= m.Character then
			return nil, nil
		end
		if flight then
			local t = now - flight.T0
			if t >= TossActs.Length - 0.12 then
				return nil, nil
			end
			local eye, look, lens = TossActs.Cam(t)
			return CFrame.lookAt(flight.Frame * eye, flight.Frame * look), lens
		end
		local t = now - m.T0
		if t > T.At + T.Late or not m.Guard then
			return nil, nil
		end
		local eye, look, lens = TossActs.Inside(t, m.Fallen, m.Guard.Position - Vector3.new(0, m.Stand, 0), m.Tall)
		return CFrame.lookAt(eye, look), lens
	end, { blend = 0, out = 0.35, keep = KEEP, high = true, done = function()
		finish(m)
	end })
end

-- alguém acabou de cair lá dentro. Só a tela dele faz alguma coisa agora
function HomeToss.Caught(character: Model, index: number)
	if character ~= player.Character or mine or SceneKit.Still() then
		return
	end
	local root = character:FindFirstChild("HumanoidRootPart")
	if not (root and root:IsA("BasePart")) then
		return
	end
	local keeper = keeperOf(index)
	local body = keeper and keeper:FindFirstChild("HumanoidRootPart")
	local head = keeper and keeper:FindFirstChild("Head")
	local humanoid = keeper and keeper:FindFirstChildOfClass("Humanoid")
	local stand, tall = 3, 5.4 -- dos pés à raiz, e dos pés ao alto da cabeça
	if body and body:IsA("BasePart") and head and head:IsA("BasePart") and humanoid then
		stand = humanoid.HipHeight + body.Size.Y / 2
		tall = stand + head.Position.Y - body.Position.Y + head.Size.Y / 2
	end
	local m: Mine = {
		Character = character, Index = index, T0 = os.clock(), Fallen = root.Position, Guard = if body and body:IsA("BasePart") then body else nil,
		Stand = stand, Tall = tall, Flight = nil, Over = false,
	}
	mine = m
	HomeScene.Quiet = true
	film(m)
	task.delay(T.At + T.Late + TossActs.Length, function() -- o servidor sumiu, ou outra cena estava na frente: nada fica ligado
		if not m.Over then
			finish(m)
		end
	end)
end

function HomeToss.Out(e: any)
	if type(e) ~= "table" or type(e.plot) ~= "number" or SceneKit.Still() then
		return
	end
	local who = Players:GetPlayerByUserId(e.by)
	local character = who and who.Character
	if not character then
		return
	end
	local flight = fly(character, e.plot, who == player)
	if mine and who == player then
		mine.Flight = mine.Flight or flight
	end
end

function HomeToss.Step()
	local now = os.clock()
	for i = #flights, 1, -1 do
		local flight = flights[i]
		local ok, on = pcall(step, flight, now)
		if not ok or not on then -- um erro nunca deixa ninguém preso numa pose
			drop(flight)
			if not ok then
				warn("[HomeToss]", on)
			end
		end
	end
end

local function watch(character: Model)
	character:GetAttributeChangedSignal("Tossed"):Connect(function()
		local index = character:GetAttribute("Tossed")
		if type(index) == "number" then
			HomeToss.Caught(character, index)
		end
	end)
end

function HomeToss.Start()
	if started or not Config.HomeGuards.On then
		return
	end
	started = true
	player.CharacterAdded:Connect(watch)
	if player.Character then
		watch(player.Character)
	end
	-- a troca de lugar é confiável; o aviso pode se perder: o que chegar primeiro começa o voo
	player:GetAttributeChangedSignal("HomeIn"):Connect(function()
		local m = mine
		if m and not m.Flight and player:GetAttribute("HomeIn") == nil then
			m.Flight = fly(m.Character, m.Index, true)
		end
	end)
	ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Effect").OnClientEvent:Connect(function(name: string, _at: any, extra: any)
		if name == "Home" and type(extra) == "table" and extra.step == "toss" then
			HomeToss.Out(extra)
		end
	end)
	RunService.PreRender:Connect(HomeToss.Step)
end

return HomeToss
