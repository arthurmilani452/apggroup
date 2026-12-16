--[[
	ZoneLight (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Luz de cada zona (GDD 13.2): ao entrar numa caixa de Workspace.Zones a luz muda em Config.Lighting.ZoneFade s
	(ClockTime, tom e saturação da correção de cor, Bloom, SunRays e a densidade da névoa). Praça e bases ficam fora
	das caixas = zona 0 = os números de Config.Lighting. Só na tela do jogador (o servidor não mexe na luz depois de montar).
	"Gráficos baixos": desliga o Bloom e o SunRays.
	  • ZoneLight.Start()
	  • ZoneLight.Current() -> número da zona onde o jogador está agora (0 = praça)
]]

local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Config = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"))

local ZoneLight = {}

local L = Config.Lighting
local player = Players.LocalPlayer

local current = -1
local tweens: { Tween } = {}

-- luz alvo de uma zona (0 = praça)
local function target(zone: number): { [string]: any }
	local light = if zone > 0 then Config.Zones[zone] and Config.Zones[zone].Light else nil
	if not light then
		return {
			ClockTime = L.ClockTime,
			Tint = Color3.fromRGB(L.ColorCorrection.TintColor[1], L.ColorCorrection.TintColor[2], L.ColorCorrection.TintColor[3]),
			Saturation = L.ColorCorrection.Saturation,
			Bloom = L.Bloom.Intensity,
			Density = L.Atmosphere.Density,
			SunRays = L.SunRays.Intensity,
		}
	end
	return {
		ClockTime = light.ClockTime,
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
	play(Lighting, { ClockTime = t.ClockTime }, info)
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

function ZoneLight.Current(): number
	return math.max(current, 0)
end

function ZoneLight.Start()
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
