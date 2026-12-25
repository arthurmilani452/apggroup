--[[
	PoliceCar (ModuleScript em ServerScriptService > Game): a viatura que fecha parte da rua na frente de quem foge.
	É a viatura que já fica parada ao lado do posto de cada zona (Workspace.Police.Viatura_<zona>, builder/police.py): nenhum carro novo.
	Quando: uma perseguição de mais de After s, ou de mais de Rich s com um malote valioso (Rarity, ou um golpe grande), a cada Rest s por zona.
	Como: escolhe um lugar na frente da pessoa (PoliceMoves.CarSpots), só se o caminho de ida, o de volta e o lugar estiverem livres agora
	(nada de atravessar carro parado, banca ou obra), chega de sirene, fica Stay s atravessada numa metade da rua e volta para a vaga. Sobra
	sempre a outra metade, a calçada e o capô (dá para pular).
	Quem anda com o carro é a tela de cada um (PoliceFX, com o PoliceMoves.CarAt), pelos atributos do Model: ParkX, ParkZ, ParkYaw (a vaga),
	RideX, RideZ, RideYaw (o lugar) e RideAt (o relógio do servidor da saída, escrito por último). O servidor só leva a Hitbox: ela não
	atropela ninguém (em movimento não colide) e só fecha a rua quando não há ninguém dentro dela.
	  PoliceCar.Init(folder)                    acha as viaturas
	  PoliceCar.Step(chased, trackOf, now)      a cada passo da IA: chased = { [player] = true }, trackOf(userId) = { X, Z, VX, VZ }
	  PoliceCar.Fits(zone, spot)                o caminho e o lugar estão livres agora?
	  PoliceCar.State(zone)                     "home" | "go" | "stay" | "back" e a Hitbox
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local PoliceMoves = require(ReplicatedStorage.Shared.PoliceMoves)
local PoliceRules = require(ReplicatedStorage.Shared.PoliceRules)
local Registry = require(script.Parent.Registry)

local PoliceCar = {}

local V = Config.Police.Car
local FORGET = 3 -- (s) sem ninguém atrás por mais que isso, a perseguição seguinte é outra
local RETRY = 4 -- (s) nenhum lugar livre: tenta de novo depois
local TRIES = 5 -- lugares conferidos por vez
local LOW, HIGH = 1, 6.2 -- (studs) a faixa de altura que precisa estar livre: acima da faixa de pedestre e do meio-fio, até o giroflex

type Spot = PoliceMoves.Spot
type Car = { model: Model, hitbox: BasePart, home: CFrame, park: Spot, plan: any?, start: number, rest: number, solid: boolean }

local cars: { [number]: Car } = {}
local chases: { [number]: { Since: number, Last: number } } = {}

local function frame(s: Spot): CFrame
	return CFrame.new(s.X, 0, s.Z) * CFrame.Angles(0, math.rad(s.Yaw), 0)
end

function PoliceCar.Init(folder: Instance)
	table.clear(cars)
	for _, model in folder:GetChildren() do
		local zone = tonumber(string.match(model.Name, "^Viatura_(%d+)$"))
		local hitbox = model:FindFirstChild("Hitbox")
		if zone and model:IsA("Model") and hitbox and hitbox:IsA("BasePart") then
			local cf = hitbox.CFrame
			local front = -cf.LookVector -- a frente do carro é o +Z
			local park = { X = cf.X, Z = cf.Z, Yaw = math.round(math.deg(math.atan2(front.X, front.Z))) }
			cars[zone] = { model = model, hitbox = hitbox, home = cf, park = park, plan = nil, start = 0, rest = 0, solid = hitbox.CanCollide }
			model:SetAttribute("ParkX", park.X)
			model:SetAttribute("ParkZ", park.Z)
			model:SetAttribute("ParkYaw", park.Yaw)
		end
	end
end

---------------------------------------------------------------------
-- O caminho está livre?
---------------------------------------------------------------------

local function boxClear(cf: CFrame, x: number, z: number, params: OverlapParams): boolean
	for _, part in Workspace:GetPartBoundsInBox(CFrame.new(0, (LOW + HIGH) / 2, 0) * cf, Vector3.new(x, HIGH - LOW, z), params) do
		if part.CanCollide or part.Transparency < 0.9 then
			return false
		end
	end
	return true
end

local function skip(): OverlapParams
	local params = OverlapParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	local list: { Instance } = {}
	for _, name in { "Police", "Guards" } do
		local folder = Workspace:FindFirstChild(name)
		if folder then
			table.insert(list, folder)
		end
	end
	for _, player in Players:GetPlayers() do
		if player.Character then
			table.insert(list, player.Character)
		end
	end
	params.FilterDescendantsInstances = list
	return params
end

local function pathClear(car: Car, plan: any, params: OverlapParams): boolean
	local size = car.hitbox.Size
	local wide, long = size.X + V.Clear, size.Z + V.Clear
	if not boxClear(frame(plan.Spot), wide, long, params) then
		return false
	end
	local x0, x1 = plan.Park.X, plan.Spot.X
	if not boxClear(CFrame.new((x0 + x1) / 2, 0, plan.Lane), math.abs(x1 - x0), wide, params) then
		return false -- a reta
	end
	for _, from in { 0, plan.Leave } do -- a saída e a chegada de cada perna, onde ela vira
		for k = 1, 5 do
			for _, t in { V.Out * k / 5, plan.Arrive - V.In * k / 5 } do
				local x, z, yaw = PoliceMoves.CarAt(plan, from + t)
				if not boxClear(frame({ X = x, Z = z, Yaw = yaw }), size.X, size.Z, params) then
					return false
				end
			end
		end
	end
	return true
end

---------------------------------------------------------------------
-- A viagem
---------------------------------------------------------------------

-- alguém dentro da caixa? (aí ela espera para fechar)
local function someone(car: Car): boolean
	local params = OverlapParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { car.model }
	for _, part in Workspace:GetPartBoundsInBox(car.hitbox.CFrame, car.hitbox.Size + Vector3.new(0.6, 0.4, 0.6), params) do
		local model = part:FindFirstAncestorOfClass("Model")
		if model and model:FindFirstChildOfClass("Humanoid") then
			return true
		end
	end
	return false
end

local function solid(car: Car, on: boolean)
	if car.solid ~= on then
		car.solid = on
		car.hitbox.CanCollide = on
	end
end

function PoliceCar.State(zone: number): (string, BasePart?)
	local car = cars[zone]
	if not car then
		return "home", nil
	end
	local phase = "home"
	if car.plan then
		phase = select(4, PoliceMoves.CarAt(car.plan, os.clock() - car.start)) :: any
	end
	return phase, car.hitbox
end

local function depart(car: Car, plan: any, now: number)
	car.plan = plan
	car.start = now
	solid(car, false)
	local model = car.model
	model:SetAttribute("RideX", plan.Spot.X)
	model:SetAttribute("RideZ", plan.Spot.Z)
	model:SetAttribute("RideYaw", plan.Spot.Yaw)
	model:SetAttribute("RideAt", Workspace:GetServerTimeNow())
end

function PoliceCar.Fits(zone: number, spot: Spot): boolean
	local car = cars[zone]
	return car ~= nil and pathClear(car, PoliceMoves.CarPlan(car.park, spot), skip())
end

local function drive(car: Car, now: number)
	local plan = car.plan
	if not plan then
		if not car.solid and not someone(car) then
			solid(car, true)
		end
		return
	end
	local _, _, _, phase = PoliceMoves.CarAt(plan, now - car.start)
	if phase == "stay" then
		local at = frame(plan.Spot) * frame(plan.Park):Inverse() * car.home
		if car.hitbox.CFrame ~= at then
			car.hitbox.CFrame = at
		end
		if not car.solid and not someone(car) then
			solid(car, true)
		end
	elseif phase == "home" then
		car.plan = nil
		car.rest = now + V.Rest
		car.hitbox.CFrame = car.home
	else
		solid(car, false)
	end
end

---------------------------------------------------------------------
-- Quando chamar
---------------------------------------------------------------------

-- o carro-forte na avenida (Game/Armored) passa pelo mesmo lugar, e a corrida (Game/Race) também: enquanto não acabam, a viatura não sai da vaga
local function truckAround(): boolean
	local truck = Registry.Armored
	return (truck ~= nil and truck.Busy ~= nil and truck.Busy()) or Workspace:GetAttribute("RaceAt") ~= nil
end

local function rich(player: any): boolean
	local carry = Registry.Carry
	if not carry then
		return false
	end
	local ok, bag = pcall(carry.Get, player)
	return ok and type(bag) == "table" and (V.Rarity[bag.Rarity] == true or Config.BigHeists[bag.ShopId] ~= nil)
end

function PoliceCar.Step(chased: { [any]: boolean }, trackOf: (number) -> any?, now: number)
	for _, car in cars do
		drive(car, now)
	end
	for player in chased do
		local id = player.UserId
		local c = chases[id]
		if not c or now - c.Last > FORGET then
			c = { Since = now, Last = now }
			chases[id] = c
		end
		c.Last = now
		local t = trackOf(id)
		local zone = if t then PoliceRules.ZoneAt(t.X, t.Z) else nil
		local car = if zone then cars[zone] else nil
		if car and not car.plan and car.solid and now >= car.rest and PoliceMoves.WantsCar(now - c.Since, rich(player)) and not truckAround() then
			local params = skip()
			car.rest = now + RETRY
			for k, spot in PoliceMoves.CarSpots(car.park, t, zone) do
				if k > TRIES then
					break
				end
				local plan = PoliceMoves.CarPlan(car.park, spot)
				if pathClear(car, plan, params) then
					depart(car, plan, now)
					break
				end
			end
		end
	end
	for id, c in chases do
		if now - c.Last > FORGET then
			chases[id] = nil
		end
	end
end

return PoliceCar
