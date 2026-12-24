--[[
	Weather (ModuleScript em StarterPlayer > StarterPlayerScripts): o clima de cada zona (Task 30, spec A.9 item 6), só na tela de cada
	jogador: folhas (Bairro e Bairro Nobre), poeira (Deserto), neve (Montanha Nevada) e cinzas (Vulcão); nada na praça, na Praia, na
	Cidade Neon e no Centro Financeiro. No Natal (o atributo Natal do Workspace, posto pelo servidor) neva em todas elas e na praça,
	menos no Vulcão (Config.Natal.Weather). De noite, no Bairro, uns vagalumes no lugar das folhas (Config.Weather.Night). Puro enfeite:
	nada colide, entra em consulta ou dispara toque, e o servidor nem sabe.
	  • Weather.Start()   liga o laço (o ClientMain chama, num pcall)
	  • Weather.Hush(sim) dentro de casa não chove, nem neva, nem cai folha: tudo para e limpa; Hush(false) devolve o clima da zona
	Como funciona:
	  - uma peça fantasma (Anchored, sem colisão, sem toque, sem consulta, Transparency 1) fica numa pasta só desta tela (Workspace.
	    WeatherClient: o que um LocalScript cria nunca vai para o servidor) e segue a câmera a cada quadro, Drop studs acima dela; os
	    emissores (um por efeito do Config) ficam nela e as partículas nascem na caixa Config.Weather.Box e ficam no mundo (não andam
	    junto com a câmera). Se a pasta ou a peça sumirem (alguém limpou o Workspace), o próximo quadro monta tudo de novo;
	  - a zona vem do ZoneLight.Current() (a conta é do Shared/WeatherRules: o clima é pelo NOME da zona, em Config.Weather.Zones);
	    só o emissor do clima da zona fica ligado, com a taxa do Config (metade com "gráficos baixos", o atributo LowGfx do jogador);
	  - um erro no laço avisa (uma vez por sequência) e tenta de novo no quadro seguinte; só desiste (e avisa) depois de MAX_FAILS erros
	    seguidos, sem derrubar a tela. A imagem das folhas e da neve é arte própria (AssetIds clima_folha e clima_floco, art/clima);
	    sem o ID, a do Roblox (WeatherRules.Texture).
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local WeatherRules = require(Shared:WaitForChild("WeatherRules"))
local AssetIds = require(Shared:WaitForChild("AssetIds"))
local ZoneLight = require(script.Parent:WaitForChild("ZoneLight"))
local NightLights = require(script.Parent:WaitForChild("NightLights"))

local Weather = {}

local W = Config.Weather
local player = Players.LocalPlayer
local CHECK_EVERY = Config.Lighting.ZoneCheck -- de quanto em quanto tempo olha a zona (s)
local MAX_FAILS = 60 -- erros seguidos até desistir (a 60 quadros por segundo, 1 s)

local started = false
local hushed = false -- dentro de casa (HomeInside)
local current = -1 -- a zona do último apply
local folder: Folder? = nil
local follower: Part? = nil
local emitters: { [any]: ParticleEmitter } = {} -- pelo efeito, não pelo tipo: a neve do Natal e a da Montanha têm números diferentes
local drop = 0 -- a altura da caixa acima da câmera (do clima ligado)
local floor: number? = nil -- ou a altura dela no mundo (os vagalumes, perto do chão)

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

local function lowGfx(): boolean
	return player:GetAttribute("LowGfx") == true
end

-- a peça que segue a câmera: nada nela colide, é tocado ou aparece em consulta
local function makeFollower(): Part
	local part = Instance.new("Part")
	part.Name = "WeatherFollower"
	part.Size = Vector3.new(W.Box[1], W.Box[2], W.Box[3])
	part.Anchored = true
	part.CanCollide = false
	part.CanTouch = false
	part.CanQuery = false
	part.CastShadow = false
	part.Transparency = 1
	return part
end

local function makeEmitter(fx: any): ParticleEmitter
	local e = Instance.new("ParticleEmitter")
	e.Name = fx.Kind
	e.Texture = WeatherRules.Texture(AssetIds, fx.Kind)
	e.Shape = Enum.ParticleEmitterShape.Box
	e.ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume
	e.ShapePartial = 1
	e.EmissionDirection = Enum.NormalId.Bottom
	e.Lifetime = NumberRange.new(fx.Life[1], fx.Life[2])
	e.Speed = NumberRange.new(fx.Speed[1], fx.Speed[2])
	e.SpreadAngle = Vector2.new(fx.Spread or 12, fx.Spread or 12)
	e.Acceleration = Vector3.new(fx.Wind, 0, 0)
	e.Size = NumberSequence.new(fx.Size[1], fx.Size[2])
	e.Rotation = NumberRange.new(0, 360)
	e.RotSpeed = NumberRange.new(-fx.Spin, fx.Spin)
	e.Color = ColorSequence.new(rgb(fx.Color))
	if fx.Blink then -- o vagalume: acende, quase apaga e acende de novo
		e.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1),
			NumberSequenceKeypoint.new(0.18, 0),
			NumberSequenceKeypoint.new(0.36, 0.9),
			NumberSequenceKeypoint.new(0.54, 0),
			NumberSequenceKeypoint.new(0.72, 0.9),
			NumberSequenceKeypoint.new(0.86, 0),
			NumberSequenceKeypoint.new(1, 1),
		})
	else
		e.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1),
			NumberSequenceKeypoint.new(0.15, 0.1),
			NumberSequenceKeypoint.new(0.85, 0.1),
			NumberSequenceKeypoint.new(1, 1),
		})
	end
	e.LightEmission = if fx.Blink then 1 elseif fx.Kind == "Cinzas" then 0.25 else 0
	e.LightInfluence = if fx.Blink then 0 else 1
	e.Rate = fx.Rate
	e.Enabled = false
	return e
end

-- liga o clima da zona (e desliga o resto), com a taxa dos gráficos de agora
local function apply(zone: number)
	current = zone
	if hushed then
		for _, e in emitters do
			e.Enabled = false
			e:Clear()
		end
		return
	end
	local fx = WeatherRules.For(Config, zone, WeatherRules.Event(Config, Workspace:GetAttribute("Natal") == true), NightLights.IsNight())
	for effect, e in emitters do
		if effect ~= fx then
			e.Enabled = false
			if WeatherRules.Wipe(effect.Kind, fx) then
				e:Clear() -- as folhas da zona que ficou para trás não passam para a próxima
			end
		end
	end
	if not fx then
		return
	end
	local e = emitters[fx]
	if not e and follower then
		e = makeEmitter(fx)
		e.Parent = follower
		emitters[fx] = e
	end
	if e then
		e.Rate = WeatherRules.Rate(Config, fx, lowGfx())
		e.Enabled = e.Rate > 0
	end
	drop, floor = fx.Drop, fx.Floor
	local box = fx.Box or W.Box
	if follower then
		follower.Size = Vector3.new(box[1], box[2], box[3])
	end
end

-- a pasta e a peça existem e estão no Workspace? Senão monta de novo (e os emissores, que morrem com a peça)
local function ensureFollower(): (Part, boolean)
	local part = follower
	local dir = folder
	if part and dir and part.Parent == dir and dir.Parent == Workspace then
		return part, false
	end
	if part then
		pcall(part.Destroy, part)
	end
	table.clear(emitters)
	if not (dir and dir.Parent == Workspace) then
		dir = Instance.new("Folder")
		dir.Name = "WeatherClient"
		dir.Parent = Workspace
		folder = dir
	end
	part = makeFollower()
	part.Parent = dir
	follower = part
	return part, true
end

function Weather.Hush(on: boolean)
	if hushed ~= on then
		hushed = on
		if current >= 0 then
			apply(current)
		end
	end
end

function Weather.Start()
	if started then
		return
	end
	started = true
	local zone = -1
	local night = false
	local sinceCheck = CHECK_EVERY -- confere a zona já no primeiro quadro
	local fails = 0
	local gaveUp = false

	-- "gráficos baixos" ou o Natal ligado ou desligado no meio do jogo: acerta na hora
	local function again()
		if zone >= 0 and not gaveUp then
			pcall(apply, zone)
		end
	end
	player:GetAttributeChangedSignal("LowGfx"):Connect(again)
	Workspace:GetAttributeChangedSignal("Natal"):Connect(again)

	local function step(dt: number)
		local camera = Workspace.CurrentCamera
		if not camera then
			return
		end
		local part, rebuilt = ensureFollower()
		if rebuilt and zone >= 0 then
			apply(zone) -- a peça foi refeita: liga o clima da zona de novo
		end
		local at = camera.CFrame.Position
		part.CFrame = CFrame.new(at.X, floor or at.Y + drop, at.Z)
		sinceCheck += dt
		if sinceCheck >= CHECK_EVERY then
			sinceCheck = 0
			local now, dark = ZoneLight.Current(), NightLights.IsNight()
			if now ~= zone or dark ~= night then -- mudou de zona, ou virou noite ou dia
				zone, night = now, dark
				apply(zone)
			end
		end
	end

	RunService.RenderStepped:Connect(function(dt: number)
		if gaveUp then
			return
		end
		local ok, err = pcall(step, dt)
		if ok then
			fails = 0
			return
		end
		fails += 1
		if fails == 1 then
			warn("[Weather] erro no clima (tenta de novo no próximo quadro):", err)
		elseif fails >= MAX_FAILS then
			gaveUp = true
			warn("[Weather] o clima falhou", fails, "vezes seguidas e foi desligado:", err)
			for _, e in emitters do
				e.Enabled = false
			end
			if follower then
				pcall(follower.Destroy, follower)
			end
		end
	end)
end

return Weather
