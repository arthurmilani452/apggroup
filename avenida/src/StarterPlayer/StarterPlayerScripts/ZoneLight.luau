--[[
	ZoneLight (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Luz de cada zona (GDD 13.2): ao entrar numa caixa de Workspace.Zones a luz muda em Config.Lighting.ZoneFade s
	(tom e saturação da correção de cor, Bloom, SunRays e a densidade da névoa). Praça e bases ficam fora
	das caixas = zona 0 = os números de Config.Lighting. Só na tela do jogador (o servidor não mexe na luz depois de montar).
	A ClockTime vem do ciclo de dia e noite (Shared/DayCycle, no relógio do servidor: todo jogador vê a mesma hora); a zona com
	Light.FixedClock (a Cidade Neon) fica na ClockTime dela (fim de tarde): ao entrar a hora passa do ciclo para a da zona em
	Config.Lighting.ZoneFade s, e ao sair volta.
	O céu de desenho (Task 29, art/ceu): o Sky do Lighting troca as 6 imagens pela fase da hora (DayCycle.SkyPhase: dia, tarde ou noite;
	as IDs são as ceu_<face>, ceu_tarde_<face> e ceu_noite_<face> do AssetIds), porque o Sky do Roblox não escurece sozinho à noite.
	"Gráficos baixos": desliga o Bloom e o SunRays (ligados pelo AutoGfx, o brilho vai sumindo em Config.Lighting.ZoneFade s).
	  • ZoneLight.Start()
	  • ZoneLight.Current() -> número da zona onde o jogador está agora (0 = praça)
	  • ZoneLight.Hold(hora?, segundos?) - a abertura e o título são sempre no mesmo fim de tarde: segura a ClockTime nessa hora; nil devolve ao
	    ciclo, de uma vez ou, com os segundos, andando até a hora dele pelo caminho mais curto (a luz não pula no meio de uma imagem)
	  • ZoneLight.Mood(luz?, segundos?) - o clima maluco (Config.Clima.<tipo>.Light) por cima da luz de qualquer zona; nil devolve tudo ao que era
	  • ZoneLight.Rest(true)  - dentro de casa quem manda na luz é o HomeInside: a da zona (e a do clima maluco) para onde está; Rest(false) volta
	    para a de agora lá fora
]]

local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local Config = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"))
local DayCycle = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("DayCycle"))
local AssetIds = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("AssetIds"))

local ZoneLight = {}

local L = Config.Lighting
local player = Players.LocalPlayer

local current = -1
local tweens: { Tween } = {}
local fixedClock: number? = nil -- a hora da zona com FixedClock em que o jogador está (nil: segue o ciclo)
local blend = 0 -- 0 = a hora do ciclo, 1 = a hora fixa da zona (anda em ZoneFade s)
local fixedHold = L.ClockTime -- a última hora fixa (a volta da zona ainda mistura com ela)
local held: number? = nil -- a hora da cena de abertura (nil: a do ciclo)
local letting: { from: number, time: number, at: number }? = nil -- e a volta dela ao ciclo, aos poucos
local mood: { [string]: any } = {} -- o clima maluco: só o que ele muda (vazio: nada)
local moodBlend, moodClock = 0, 0 -- a hora dele e o quanto dela já entrou (anda em Config.Clima.Fade s)
local natural: { [string]: any }? = nil -- o que só ele mexe (a sombra, a força do sol e a cor do ar), como era antes do primeiro
local SKY_FACES = { ft = "SkyboxFt", bk = "SkyboxBk", lf = "SkyboxLf", rt = "SkyboxRt", up = "SkyboxUp", dn = "SkyboxDn" }
local resting = false -- a casa por dentro tem a luz dela (HomeInside)
local skyPhase: string? = nil -- a fase do céu que está no Sky agora (nil: ainda a do arquivo do lugar, a do dia)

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

local function apply(zone: number, seconds: number?)
	for _, tw in tweens do
		tw:Cancel()
	end
	table.clear(tweens)
	local t = target(zone)
	for key, value in natural or {} do
		t[key] = value
	end
	for key, value in mood do
		t[key] = value
	end
	local info = TweenInfo.new(seconds or L.ZoneFade, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut)
	fixedClock = t.Fixed
	if resting then
		return
	end
	play(Lighting:FindFirstChildWhichIsA("ColorCorrectionEffect"), { TintColor = t.Tint, Saturation = t.Saturation }, info)
	play(Lighting:FindFirstChildWhichIsA("BloomEffect"), { Intensity = t.Bloom }, info)
	play(Lighting:FindFirstChildWhichIsA("SunRaysEffect"), { Intensity = t.SunRays }, info)
	play(Lighting:FindFirstChildWhichIsA("Atmosphere"), { Density = t.Density, Haze = t.Haze, Color = t.Air, Decay = t.Decay }, info)
	if natural then
		play(Lighting, { Ambient = t.Ambient, OutdoorAmbient = t.Outdoor, Brightness = t.Moon }, info)
	end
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

-- gráficos baixos: sem Bloom e sem SunRays. Pelo AutoGfx o brilho vai sumindo antes de desligar
local fading: { [string]: boolean } = {}
local function applyGfx()
	local want = player:GetAttribute("LowGfx") ~= true
	for class, key in { BloomEffect = "Bloom", SunRaysEffect = "SunRays" } do
		local effect: any = Lighting:FindFirstChildWhichIsA(class)
		if not effect or effect.Enabled == want or fading[class] then
			continue
		elseif want or player:GetAttribute("LowGfxAuto") ~= true then
			effect.Enabled = want
			continue
		end
		fading[class] = true
		local out = TweenService:Create(effect, TweenInfo.new(L.ZoneFade, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut), { Intensity = 0 })
		out:Play()
		task.delay(L.ZoneFade, function() -- desligado, ele volta à força da zona: quem religar nos Ajustes o vê como era
			out:Cancel()
			fading[class] = nil
			effect.Enabled = player:GetAttribute("LowGfx") ~= true
			effect.Intensity = target(math.max(current, 0))[key]
		end)
	end
end

-- as 6 imagens do céu da fase da hora (só troca quando a fase muda; sem as 6 IDs da fase, fica como está)
local function applySky(clock: number)
	local phase = DayCycle.SkyPhase(clock, Config.DayCycle)
	if phase == skyPhase then
		return
	end
	local sky = Lighting:FindFirstChildWhichIsA("Sky")
	if not sky then
		return
	end
	local prefix = if phase == "dia" then "ceu_" else "ceu_" .. phase .. "_"
	local ids: { [string]: string } = {}
	for face, prop in SKY_FACES do
		local id = AssetIds[prefix .. face]
		if not id then
			return
		end
		ids[prop] = id
	end
	skyPhase = phase
	for prop, id in ids do
		(sky :: any)[prop] = id
	end
end

-- a ClockTime a cada quadro: a hora do ciclo, misturada com a da zona fixa enquanto o jogador está nela (e na ida e na volta)
local function stepClock(dt: number)
	if held then
		Lighting.ClockTime = held
		applySky(held)
		return
	end
	local goal = if fixedClock then 1 else 0
	if fixedClock then
		fixedHold = fixedClock
	end
	if blend ~= goal then
		local step = dt / math.max(L.ZoneFade, 0.01)
		blend = if goal > blend then math.min(goal, blend + step) else math.max(goal, blend - step)
	end
	local cycle = ZoneLight.CycleClock()
	local clock = if blend > 0 then DayCycle.Mix(cycle, fixedHold, blend) else cycle
	moodClock = mood.Clock or moodClock
	moodBlend = math.clamp(moodBlend + (if mood.Clock then dt else -dt) / Config.Clima.Fade, 0, 1)
	if moodBlend > 0 then
		clock = DayCycle.Mix(clock, moodClock, moodBlend * moodBlend * (3 - 2 * moodBlend))
	end
	if letting then
		letting.at += dt
		local k = math.min(1, letting.at / letting.time)
		clock = DayCycle.Mix(letting.from, clock, k * k * (3 - 2 * k))
		if k >= 1 then
			letting = nil
		end
	end
	Lighting.ClockTime = clock
	applySky(clock)
end

function ZoneLight.Current(): number
	return math.max(current, 0)
end

function ZoneLight.Hold(clock: number?, seconds: number?)
	if clock == nil and held == nil then
		return -- já solta (ou voltando)
	end
	letting = if clock == nil and held and seconds and seconds > 0 then { from = held, time = seconds, at = 0 } else nil
	held = clock
	stepClock(0)
end

-- a luz da rua que nenhuma zona muda, guardada antes de o clima maluco ou a casa mexerem nela
local function remember()
	local air = Lighting:FindFirstChildWhichIsA("Atmosphere")
	natural = natural or {
		Ambient = Lighting.Ambient, Outdoor = Lighting.OutdoorAmbient, Moon = Lighting.Brightness,
		Haze = air and air.Haze, Air = air and air.Color, Decay = air and air.Decay,
	}
end

function ZoneLight.Rest(on: boolean)
	if resting ~= on then
		remember()
		resting = on
		apply(ZoneLight.Current())
	end
end

function ZoneLight.Mood(light: any?, seconds: number?)
	remember()
	mood = {}
	for key, value in light or {} do
		mood[key] = if type(value) == "table" then Color3.fromRGB(value[1], value[2], value[3]) else value
	end
	apply(ZoneLight.Current(), seconds or Config.Clima.Fade)
end

function ZoneLight.Start()
	Lighting.ClockTime = ZoneLight.CycleClock()
	applySky(Lighting.ClockTime)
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
