--[[
	Stride (ModuleScript em StarterPlayer > StarterPlayerScripts): o passo de quem corre (números em Config.FX.Speed.Legs e .Steps; contas no
	Shared/SpeedLook).
	  • as pernas: o Roblox toca a corrida na conta da velocidade, e a 240 km/h elas giravam como ventilador. Aqui o ritmo cresce devagar e tem teto,
	    no boneco de todo mundo que esta tela mostra;
	  • o pé: a cada 10 níveis da esteira ele ganha um efeito novo (poeira, faísca, fagulha azul, fogo...), e quem está perto vê. O nível vem do
	    atributo SpeedLevel do personagem, que o servidor escreve. O dono troca cada um em ReplicatedStorage/VFX, pelo nome. Com "gráficos leves",
	    nenhum; quem anda de skate ou usa um rastro da loja mostra só o dele.
	  Stride.Start()
	  Stride.Step()           uma olhada em todo mundo (a cada Tick s)
	  Stride.Legs()           a cada quadro, antes das animações: as pernas
	  Stride.Burst(level)     quem joga chegou nesse nível: se ele traz um efeito novo, sai um punhado na hora, ainda em cima da esteira
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local SpeedLook = require(Shared:WaitForChild("SpeedLook"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local Stride = {}

local S = Config.FX.Speed.Steps
local SHOW = 1.6 -- (s) o efeito novo fica ligado este tanto, com ele parado na esteira
local QUIET = { "Hidden", "Knocked", "Skate", "Zipline", "RunTrail" } -- com um destes no personagem, o pé não solta nada

local player = Players.LocalPlayer

type Runner = {
	humanoid: Humanoid,
	root: BasePart,
	tracks: { [AnimationTrack]: boolean }, -- as de andar e de correr que estão tocando nele
	played: RBXScriptConnection?,
	step: number?,
	spot: Attachment?,
	emitters: { ParticleEmitter },
	on: boolean,
	till: number, -- até quando fica ligado mesmo parado (Burst)
	ray: RaycastParams,
}
local runners: { [Model]: Runner } = {}

---------------------------------------------------------------------
-- As pernas
---------------------------------------------------------------------

-- é a corrida (ou a caminhada) do próprio boneco? A do Roblox ou a que a pessoa usa no perfil dela
local function runs(model: Model, track: AnimationTrack): boolean
	local id = track.Animation and track.Animation.AnimationId
	local source = model:FindFirstChild("Animate")
	for _, name in { "run", "walk" } do
		local folder = source and source:FindFirstChild(name)
		for _, one in if folder then folder:GetChildren() else {} do
			if one:IsA("Animation") and one.AnimationId == id then
				return true
			end
		end
	end
	return false
end

local function listen(model: Model, r: Runner)
	local animator = r.humanoid:FindFirstChildOfClass("Animator")
	if r.played or not animator then
		return
	end
	local function add(track: AnimationTrack)
		if runs(model, track) then
			r.tracks[track] = true
		end
	end
	r.played = animator.AnimationPlayed:Connect(add)
	for _, track in animator:GetPlayingAnimationTracks() do
		add(track)
	end
end

function Stride.Legs()
	for _, r in runners do
		local most = SpeedLook.Legs(r.humanoid.WalkSpeed)
		for track in r.tracks do
			if track.Speed > most + 0.01 then -- o Roblox escreve de novo a cada mudança de velocidade
				track:AdjustSpeed(most)
			end
		end
	end
end

---------------------------------------------------------------------
-- O pé
---------------------------------------------------------------------

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

local function clear(r: Runner)
	if r.spot then
		r.spot:Destroy()
	end
	r.spot, r.step, r.on = nil, nil, false
	table.clear(r.emitters)
end

local function ours(def: any): ParticleEmitter
	local e = Instance.new("ParticleEmitter")
	e.Texture = def.Texture
	e.Rate = def.Rate * (if UI.lessMotion() then 0.5 else 1)
	e.EmissionDirection = Enum.NormalId.Back
	e.Lifetime = NumberRange.new(def.Life * 0.6, def.Life)
	e.Speed = NumberRange.new(def.Speed * 0.5, def.Speed)
	e.SpreadAngle = Vector2.new(def.Spread, def.Spread)
	e.Size = NumberSequence.new(def.Size[1], def.Size[2])
	e.Transparency = NumberSequence.new(def.Alpha, 1)
	e.Color = ColorSequence.new(rgb(def.Color[1]), rgb(def.Color[2]))
	e.LightEmission = def.Glow
	e.Acceleration = Vector3.new(0, def.Rise, 0)
	e.Drag = def.Drag
	e.Rotation = NumberRange.new(-(def.Turn or 180), def.Turn or 180)
	return e
end

local function build(r: Runner, step: number)
	clear(r)
	local def = S.List[step]
	local spot = Instance.new("Attachment")
	spot.Name = "Passo"
	spot.Position = Vector3.new(0, 0.2 - r.root.Size.Y / 2 - r.humanoid.HipHeight, 0.5)
	local vfx = ReplicatedStorage:FindFirstChild("VFX")
	local yours = vfx and vfx:FindFirstChild(def.Name) -- o efeito do dono
	if yours then
		local all = yours:GetDescendants()
		table.insert(all, yours)
		for _, one in all do
			if one:IsA("ParticleEmitter") and #r.emitters < S.Most then
				table.insert(r.emitters, one:Clone())
			end
		end
	end
	if #r.emitters == 0 then
		table.insert(r.emitters, ours(def))
	end
	for _, e in r.emitters do
		e.Enabled = false
		e.Parent = spot
	end
	spot.Parent = r.root
	r.spot, r.step = spot, step
end

-- correndo mesmo, com o pé no chão, e sem outro efeito no lugar deste
local function going(model: Model, r: Runner): boolean
	local v = r.root.AssemblyLinearVelocity
	if r.root.Anchored or v.X * v.X + v.Z * v.Z < S.Min * S.Min then
		return false
	end
	for _, name in QUIET do
		local value = model:GetAttribute(name)
		if value ~= nil and value ~= false and value ~= 0 and value ~= "" then
			return false
		end
	end
	return Workspace:Raycast(r.root.Position, Vector3.new(0, -(r.root.Size.Y / 2 + r.humanoid.HipHeight + 0.8), 0), r.ray) ~= nil
end

local function switch(r: Runner, on: boolean)
	if on ~= r.on then
		r.on = on
		for _, e in r.emitters do
			e.Enabled = on
		end
	end
end

local function low(): boolean
	return player:GetAttribute("LowGfx") == true
end

---------------------------------------------------------------------
-- Todo mundo
---------------------------------------------------------------------

local function leave(model: Model, r: Runner)
	runners[model] = nil
	if r.played then
		r.played:Disconnect()
	end
	clear(r)
end

function Stride.Step()
	local now, plain = os.clock(), low()
	local camera = Workspace.CurrentCamera
	local seen: { [Model]: boolean } = {}
	for _, who in Players:GetPlayers() do
		local model = who.Character
		local root = model and model:FindFirstChild("HumanoidRootPart")
		local humanoid = model and model:FindFirstChildOfClass("Humanoid")
		if not (model and humanoid and root and root:IsA("BasePart")) then
			continue
		end
		seen[model] = true
		local r = runners[model]
		if not r then
			local ray = RaycastParams.new()
			ray.FilterDescendantsInstances = { model }
			ray.RespectCanCollide = true
			r = { humanoid = humanoid, root = root, tracks = {}, emitters = {}, on = false, till = 0, ray = ray }
			runners[model] = r
		end
		listen(model, r)
		for track in r.tracks do
			if not track.IsPlaying then
				r.tracks[track] = nil -- tocou de novo, o AnimationPlayed avisa
			end
		end
		if now >= r.till or plain then
			local near = camera ~= nil and (camera.CFrame.Position - root.Position).Magnitude <= S.Far
			local step = if plain or not near then nil else SpeedLook.Step(model:GetAttribute("SpeedLevel"))
			if step ~= r.step then
				if step then
					build(r, step)
				else
					clear(r)
				end
			end
			switch(r, step ~= nil and going(model, r))
		end
	end
	for model, r in runners do
		if not seen[model] then
			leave(model, r)
		end
	end
end

function Stride.Burst(level: number)
	local character = player.Character
	local r = if character then runners[character] else nil
	local step = SpeedLook.Step(level)
	if not r or not step or level % S.Every ~= 0 or low() then
		return
	end
	build(r, step)
	r.till = os.clock() + SHOW
	switch(r, true)
	for _, e in r.emitters do
		e:Emit(S.Burst)
	end
end

local started = false

function Stride.Start()
	if started then
		return
	end
	started = true
	local event = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Event") :: RemoteEvent
	event.OnClientEvent:Connect(function(name: string, data: any)
		if name == "TreadmillLevel" and type(data) == "table" then
			local ok, err = pcall(Stride.Burst, tonumber(data.level) or 0)
			if not ok then
				warn("[Stride]", err)
			end
		end
	end)
	RunService.PreAnimation:Connect(Stride.Legs)
	while true do
		local ok, err = pcall(Stride.Step)
		if not ok then
			warn("[Stride]", err)
		end
		task.wait(S.Tick)
	end
end

return Stride
