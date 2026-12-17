--[[
	Weather (ModuleScript em StarterPlayer > StarterPlayerScripts): o clima de cada zona (Task 30, spec A.9 item 6), só na tela de cada
	jogador: folhas (Bairro e Bairro Nobre), poeira (Deserto), neve (Montanha Nevada) e cinzas (Vulcão); nada na praça, na Praia, na
	Cidade Neon e no Centro Financeiro. Puro enfeite: nada colide, entra em consulta ou dispara toque, e o servidor nem sabe.
	  • Weather.Start()   liga o laço (o ClientMain chama, num pcall)
	Como funciona:
	  - uma peça fantasma (Anchored, sem colisão, sem toque, sem consulta, Transparency 1) fica debaixo da câmera (client-only: o que
	    está na Camera não vai para o servidor) e segue a câmera a cada quadro, Drop studs acima dela; os emissores (um por tipo de
	    clima) ficam nela e as partículas nascem na caixa Config.Weather.Box e ficam no mundo (não andam junto com a câmera);
	  - a zona vem do ZoneLight.Current() (a conta é do Shared/WeatherRules: o clima é pelo NOME da zona, em Config.Weather.Zones);
	    só o emissor do clima da zona fica ligado, com a taxa do Config (metade com "gráficos baixos", o atributo LowGfx do jogador);
	  - um erro no laço avisa uma vez e desliga o clima, sem derrubar a tela.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local WeatherRules = require(Shared:WaitForChild("WeatherRules"))
local ZoneLight = require(script.Parent:WaitForChild("ZoneLight"))

local Weather = {}

local W = Config.Weather
local player = Players.LocalPlayer
local CHECK_EVERY = Config.Lighting.ZoneCheck -- de quanto em quanto tempo olha a zona (s)

-- a imagem de cada clima (os números ficam no Config.Weather)
local TEXTURES: { [string]: string } = {
	Folhas = "rbxasset://textures/particles/sparkles_main.dds",
	Poeira = "rbxasset://textures/particles/smoke_main.dds",
	Neve = "rbxasset://textures/particles/sparkles_main.dds",
	Cinzas = "rbxasset://textures/particles/smoke_main.dds",
}

local started = false
local follower: Part? = nil
local emitters: { [string]: ParticleEmitter } = {}
local drop = 0 -- a altura da caixa acima da câmera (do clima ligado)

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
	e.Texture = TEXTURES[fx.Kind] or TEXTURES.Neve
	e.Shape = Enum.ParticleEmitterShape.Box
	e.ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume
	e.ShapePartial = 1
	e.EmissionDirection = Enum.NormalId.Bottom
	e.Lifetime = NumberRange.new(fx.Life[1], fx.Life[2])
	e.Speed = NumberRange.new(fx.Speed[1], fx.Speed[2])
	e.SpreadAngle = Vector2.new(12, 12)
	e.Acceleration = Vector3.new(fx.Wind, 0, 0)
	e.Size = NumberSequence.new(fx.Size[1], fx.Size[2])
	e.Rotation = NumberRange.new(0, 360)
	e.RotSpeed = NumberRange.new(-fx.Spin, fx.Spin)
	e.Color = ColorSequence.new(rgb(fx.Color))
	e.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.15, 0.1),
		NumberSequenceKeypoint.new(0.85, 0.1),
		NumberSequenceKeypoint.new(1, 1),
	})
	e.LightEmission = if fx.Kind == "Cinzas" then 0.25 else 0
	e.LightInfluence = 1
	e.Rate = fx.Rate
	e.Enabled = false
	return e
end

-- liga o clima da zona (e desliga o resto), com a taxa dos gráficos de agora
local function apply(zone: number)
	local fx = WeatherRules.For(Config, zone)
	for kind, e in emitters do
		if not fx or kind ~= fx.Kind then
			e.Enabled = false
		end
	end
	if not fx then
		return
	end
	local e = emitters[fx.Kind]
	if not e and follower then
		e = makeEmitter(fx)
		e.Parent = follower
		emitters[fx.Kind] = e
	end
	if e then
		e.Rate = WeatherRules.Rate(Config, fx, lowGfx())
		e.Enabled = e.Rate > 0
	end
	drop = fx.Drop
end

function Weather.Start()
	if started then
		return
	end
	started = true
	local part = makeFollower()
	follower = part
	local zone = -1
	local sinceCheck = CHECK_EVERY -- confere a zona já no primeiro quadro
	local failed = false

	-- "gráficos baixos" ligado ou desligado no meio do jogo: acerta a taxa na hora
	player:GetAttributeChangedSignal("LowGfx"):Connect(function()
		if zone >= 0 and not failed then
			apply(zone)
		end
	end)

	RunService.RenderStepped:Connect(function(dt: number)
		if failed then
			return
		end
		local ok, err = pcall(function()
			local camera = Workspace.CurrentCamera
			if not camera then
				return
			end
			if part.Parent ~= camera then
				part.Parent = camera
			end
			part.CFrame = CFrame.new(camera.CFrame.Position + Vector3.new(0, drop, 0))
			sinceCheck += dt
			if sinceCheck >= CHECK_EVERY then
				sinceCheck = 0
				local now = ZoneLight.Current()
				if now ~= zone then
					zone = now
					apply(zone)
				end
			end
		end)
		if not ok then
			failed = true
			warn("[Weather] o clima falhou e foi desligado:", err)
			for _, e in emitters do
				e.Enabled = false
			end
			part:Destroy()
		end
	end)
end

return Weather
