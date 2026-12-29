--[[
	Armored (servidor): o carro-forte (Config.Armored; as contas no Shared/ArmoredRules). A cada 10 minutos ele sai do portão das NOVAS ZONAS, desce a
	avenida, para na praça "pro pastel" e o servidor inteiro bate junto. Quem bateu ganha uma viagem de roubo da zona dele, em notas que só ele vê
	(Game/NoteRain); quem mais bateu leva umas douradas a mais e a coroa. Ele não derruba nem machuca ninguém, e sem jogador no servidor não sai.
	No sábado, uma em cada três saídas é do DELEGADO ROBÔ (Game/Robo): nessas ele não vem (RoboRules.Truck).
	  Armored.Hitbox(): BasePart?                  - onde bater nele agora (nil = não está na rua, já estourou ou está indo embora). O Combat pergunta
	  Armored.Hit(player, weaponId, damage): boolean - uma pancada que o Combat já conferiu
	  Armored.Behind(from, vector): RaycastResult? - o tiro que passou por alguém da turma acerta nele?
	  Armored.Busy(): boolean                      - ele está na avenida ou na praça, ou o aviso já saiu? (quem fecha a rua espera)
	  Armored.Step(dt, now)                        - um passo (o laço chama; a conferência ao vivo também)
	A tela desenha pelos atributos do Workspace.CarroForte: Phase, Motion (quanto andou, a velocidade, segundos desde Start), Start, Life, Until e Top.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local ArmoredRules = require(ReplicatedStorage.Shared.ArmoredRules)
local RoboRules = require(ReplicatedStorage.Shared.RoboRules)
local GameFolder = script.Parent
local Registry = require(GameFolder.Registry)

local Armored = {}

local C = Config.Armored
local TICK = 0.1

local run: ArmoredRules.Run? = nil
local start = 0 -- a hora em que esta saída começou
local model: Model? = nil
local hitbox: BasePart? = nil
local nextAt = 0
local warnedFor = 0 -- a saída que já foi avisada
local clock = 0 -- a hora do último passo

local function rootOf(player: Player): BasePart?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

local function dataOf(player: Player): any
	local profile = Registry.Data and Registry.Data.Get(player)
	return if profile then profile.Data else nil
end

-- quem ainda está na lição não é chamado (se bater nele por conta própria, ganha como todo mundo)
local function learning(player: Player): boolean
	local data = dataOf(player)
	return data == nil or (tonumber(data.Tutorial) or 0) <= Config.Tutorial.Steps
end

local function tell(player: Player, key: string, kind: string)
	if player.Parent and Registry.Remotes then
		Registry.Remotes.NotifyPlayer(player, key, {}, kind)
	end
end

local function frameAt(s: number): CFrame
	local x, z, ux, uz = ArmoredRules.At(s)
	local at = Vector3.new(x, C.Size.High / 2 + 0.2, z)
	return CFrame.lookAt(at, at + Vector3.new(ux, 0, uz))
end

local function show(r: ArmoredRules.Run, now: number)
	local m = model
	if m then
		m:SetAttribute("Motion", Vector3.new(r.S, r.V, now - start))
		if m:GetAttribute("Life") ~= r.Life then
			m:SetAttribute("Life", r.Life)
		end
	end
end

local function phase(r: ArmoredRules.Run)
	local m = model
	if m then
		local stay = if r.Phase == "parked" then C.Stay elseif r.Phase == "cash" then C.Cash else nil
		m:SetAttribute("Until", if stay then r.Since + stay else nil)
		m:SetAttribute("Phase", r.Phase)
	end
end

local function begin(now: number)
	local r = ArmoredRules.New(now)
	local m = Instance.new("Model")
	m.Name = "CarroForte"
	local box = Instance.new("Part")
	box.Name = "Hitbox"
	box.Size = Vector3.new(C.Size.Wide, C.Size.High, C.Size.Long)
	box.Anchored, box.CanCollide, box.CanTouch, box.CastShadow = true, false, false, false
	box.Transparency = 1
	box:SetAttribute("ArmoredTruck", true) -- o CombatRules.SeeThrough: a pancada e o tiro param nele
	box.CFrame = frameAt(0)
	box.Parent = m
	m.PrimaryPart = box
	run, start, model, hitbox = r, now, m, box
	m:SetAttribute("Start", now)
	phase(r)
	show(r, now)
	m.Parent = Workspace
end

local function finish()
	if model then
		model:Destroy()
	end
	run, model, hitbox = nil, nil, nil
end

-- a quantos studs do para-choque está a pessoa (ou o policial) mais perto na mão dele; nil = caminho livre
local function gapAhead(s: number): number?
	local least = math.huge
	for _, player in Players:GetPlayers() do
		local root = rootOf(player)
		if root and root.Position.Y < C.Size.High then
			least = math.min(least, ArmoredRules.Gap(s, root.Position.X, root.Position.Z) or math.huge)
		end
	end
	local police = Workspace:FindFirstChild("Police")
	for _, body in if police then police:GetChildren() else {} do
		local root = if body:IsA("Model") and body:GetAttribute("IsGuard") == true then body.PrimaryPart else nil
		if root then
			least = math.min(least, ArmoredRules.Gap(s, root.Position.X, root.Position.Z) or math.huge)
		end
	end
	return if least < math.huge then least else nil
end

-- estourou: as notas de cada um que bateu, saindo das portas de trás
local function burst(r: ArmoredRules.Run)
	local top = ArmoredRules.Top(r)
	local count = 0
	for _ in r.Hits do
		count += 1
	end
	if model then
		model:SetAttribute("Top", top) -- antes do Phase: a tela lê os dois juntos
	end
	local doors = frameAt(r.S) * CFrame.new(0, 0.4, C.Size.Long / 2)
	for _, player in Players:GetPlayers() do
		if not r.Hits[player.UserId] then
			continue
		end
		local best = player.UserId == top
		local data = dataOf(player)
		local prize = ArmoredRules.Prize(data and data.Weapons, best)
		local dropped = Registry.NoteRain and Registry.NoteRain.Drop(player, {
			Points = ArmoredRules.Spots(player.UserId % 1000 + math.floor(start) % 97, #prize.Values),
			Values = prize.Values, Gold = prize.Gold, Kind = "Rob", From = doors.Position, Keep = true,
		})
		if not dropped then
			warn("[Armored] as notas não caíram para um jogador")
		end
		if Registry.Gangs then
			Registry.Gangs.Score(player, "Armored")
		end
		tell(player, if best and count > 1 then "ARMORED_TOP" else "ARMORED_BROKE", "good")
		if Registry.Analytics then
			Registry.Analytics.Log(player, C.Event, count, { broke = "yes", zone = tostring(ArmoredRules.Zone(data and data.Weapons)) })
		end
	end
end

function Armored.Hitbox(): BasePart?
	local r = run
	return if r and (r.Phase == "roll" or r.Phase == "parked") and r.Life > 0 then hitbox else nil
end

-- desde o aviso: a viatura que já estava atravessada na rua tem Warn segundos para voltar à vaga antes de ele sair
function Armored.Busy(): boolean
	return run ~= nil or clock >= nextAt - C.Warn or (Registry.Robo ~= nil and Registry.Robo.Busy())
end

function Armored.Behind(from: Vector3, vector: Vector3): RaycastResult?
	local box = Armored.Hitbox()
	if not box then
		return nil
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { box }
	return Workspace:Raycast(from, vector, params)
end

function Armored.Hit(player: Player, weaponId: string, damage: number, part: number?): boolean
	local r = run
	if not r then
		return false
	end
	local now = Workspace:GetServerTimeNow()
	local counted, broke = ArmoredRules.Strike(r, player.UserId, weaponId, damage, now, part)
	if not counted then
		return false
	end
	show(r, now)
	if broke then
		burst(r)
		phase(r)
	end
	return true
end

function Armored.Step(dt: number, now: number)
	clock = now
	local r = run
	if not r then
		if #Players:GetPlayers() == 0 then
			nextAt = RoboRules.Truck(now) -- servidor vazio: esta saída não acontece
			return
		end
		if now >= nextAt then
			nextAt = RoboRules.Truck(now)
			begin(now)
		elseif now >= nextAt - C.Warn and warnedFor ~= nextAt then
			warnedFor = nextAt
			for _, player in Players:GetPlayers() do
				if not learning(player) then
					tell(player, "ARMORED_SOON", "info")
				end
			end
		end
		return
	end
	if #Players:GetPlayers() == 0 then
		finish()
		return
	end
	local moving = r.Phase == "roll" or r.Phase == "leave"
	local what = ArmoredRules.Tick(r, dt, now, if moving then gapAhead(r.S) else nil)
	if what == "gone" then
		finish()
		return
	end
	if what == "leave" and r.Life > 0 then
		for _, player in Players:GetPlayers() do
			if r.Hits[player.UserId] then
				tell(player, "ARMORED_GONE", "info")
			end
		end
	end
	if moving and hitbox then
		hitbox.CFrame = frameAt(r.S)
	end
	if moving or what then
		show(r, now)
	end
	if what then
		phase(r)
	end
end

-- (a conferência ao vivo e o Studio: começa agora, sem esperar a hora)
function Armored.Now()
	nextAt = 0
end

function Armored.Init()
	nextAt = RoboRules.Truck(Workspace:GetServerTimeNow())
	task.spawn(function()
		while true do
			local dt = math.min(task.wait(TICK), 0.5)
			local ok, err = pcall(Armored.Step, dt, Workspace:GetServerTimeNow())
			if not ok then
				warn("[Armored]", err)
			end
		end
	end)
end

return Armored
