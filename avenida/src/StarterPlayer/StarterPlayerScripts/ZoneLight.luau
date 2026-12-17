--[[
	ZoneLight (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Luz de cada zona (GDD 13.2): ao entrar numa caixa de Workspace.Zones a luz muda em Config.Lighting.ZoneFade s
	(tom e saturação da correção de cor, Bloom, SunRays e a densidade da névoa). Praça e bases ficam fora
	das caixas = zona 0 = os números de Config.Lighting. Só na tela do jogador (o servidor não mexe na luz depois de montar).
	A ClockTime vem do ciclo de dia e noite (Shared/DayCycle, no relógio do servidor: todo jogador vê a mesma hora); a zona com
	Light.FixedClock (a Cidade Neon) fica na ClockTime dela (fim de tarde): ao entrar a hora passa do ciclo para a da zona em
	Config.Lighting.ZoneFade s, e ao sair volta.
	"Gráficos baixos": desliga o Bloom e o SunRays.
	  • ZoneLight.Start()
	  • ZoneLight.Current() -> número da zona onde o jogador está agora (0 = praça)
]]

local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local Config = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"))
local DayCycle = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("DayCycle"))

local ZoneLight = {}

local L = Config.Lighting
local player = Players.LocalPlayer

local current = -1
local tweens: { Tween } = {}
local fixedClock: number? = nil -- a hora da zona com FixedClock em que o jogador está (nil: segue o ciclo)
local blend = 0 -- 0 = a hora do ciclo, 1 = a hora fixa da zona (anda em ZoneFade s)
local fixedHold = L.ClockTime -- a última hora fixa (a volta da zona ainda mistura com ela)

-- a hora do ciclo agora (o relógio do servidor)
function ZoneLight.CycleClock(): number
	return DayCycle.ClockAt(workspace:GetServerTimeNow(), Config.DayCycle)
end

-- luz alvo de uma zona (0 = praça)
local function target(zone: number): { [string]: any }
	local light = if zone > 0 then Config.Zones[zone] and Config.Zones[zone].Light else nil
	if not light then
		return {
			Tint = Color3.fromRGB(L.ColorCorrection.TintColor[1], L.ColorCorrection.TintColor[2], L.ColorCorrection.TintColor[3]),
			Saturation = L.ColorCorrection.Saturation,
			Bloom = L.Bloom.Intensity,
			Density = L.Atmosphere.Density,
			SunRays = L.SunRays.Intensity,
		}
	end
	return {
		Fixed = if light.FixedClock then light.ClockTime else nil,
		Tint = Color3.fromRGB(light.Tint[1], light.Tint[2], light.Tint[3]),
		Saturation = light.Saturation,
		Bloom = light.Bloom,
		Density = L.Atmosphere.Density * (light.Fog or 1),
		SunRays = light.SunRays or L.SunRays.Intensity,
	}
end

local function play(instance: Instance?, props: { [string]: any }, info: TweenInfo)
	if instance then
		local tw = TweenService:Create(instance, info, props)
		table.insert(tweens, tw)
		tw:Play()
	end
end

local function apply(zone: number)
	for _, tw in tweens do
		tw:Cancel()
	end
	table.clear(tweens)
	local t = target(zone)
	local info = TweenInfo.new(L.ZoneFade, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut)
	fixedClock = t.Fixed
	play(Lighting:FindFirstChildWhichIsA("ColorCorrectionEffect"), { TintColor = t.Tint, Saturation = t.Saturation }, info)
	play(Lighting:FindFirstChildWhichIsA("BloomEffect"), { Intensity = t.Bloom }, info)
	play(Lighting:FindFirstChildWhichIsA("SunRaysEffect"), { Intensity = t.SunRays }, info)
	play(Lighting:FindFirstChildWhichIsA("Atmosphere"), { Density = t.Density }, info)
end

-- em que zona está o ponto: teste de caixa no espaço local de cada peça de Workspace.Zones
local function zoneAt(position: Vector3): number
	local zones = workspace:FindFirstChild("Zones")
	if zones then
		for _, box in zones:GetChildren() do
			local n = box:GetAttribute("Zone")
			if box:IsA("BasePart") and type(n) == "number" then
				local rel = box.CFrame:PointToObjectSpace(position)
				local half = box.Size / 2
				if math.abs(rel.X) <= half.X and math.abs(rel.Y) <= half.Y and math.abs(rel.Z) <= half.Z then
					return n
				end
			end
		end
	end
	return 0
end

-- gráficos baixos: sem Bloom e sem SunRays
local function applyGfx()
	local want = player:GetAttribute("LowGfx") ~= true
	for _, class in { "BloomEffect", "SunRaysEffect" } do
		local effect = Lighting:FindFirstChildWhichIsA(class)
		if effect and (effect :: any).Enabled ~= want then
			(effect :: any).Enabled = want
		end
	end
end

-- a ClockTime a cada quadro: a hora do ciclo, misturada com a da zona fixa enquanto o jogador está nela (e na ida e na volta)
local function stepClock(dt: number)
	local goal = if fixedClock then 1 else 0
	if fixedClock then
		fixedHold = fixedClock
	end
	if blend ~= goal then
		local step = dt / math.max(L.ZoneFade, 0.01)
		blend = if goal > blend then math.min(goal, blend + step) else math.max(goal, blend - step)
	end
	local cycle = ZoneLight.CycleClock()
	Lighting.ClockTime = if blend > 0 then DayCycle.Mix(cycle, fixedHold, blend) else cycle
end

function ZoneLight.Current(): number
	return math.max(current, 0)
end

function ZoneLight.Start()
	Lighting.ClockTime = ZoneLight.CycleClock()
	RunService.Heartbeat:Connect(stepClock)
	task.spawn(function()
		while true do
			local ok, err = pcall(function()
				applyGfx()
				local character = player.Character
				local root = character and character:FindFirstChild("HumanoidRootPart")
				if root and root:IsA("BasePart") then
					local zone = zoneAt(root.Position)
					if zone ~= current then
						current = zone
						apply(zone)
					end
				end
			end)
			if not ok then
				warn("[ZoneLight]", err)
			end
			task.wait(L.ZoneCheck)
		end
	end)
end

return ZoneLight
