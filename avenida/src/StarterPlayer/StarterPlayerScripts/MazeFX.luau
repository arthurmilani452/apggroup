--[[
	MazeFX (ModuleScript em StarterPlayer > StarterPlayerScripts): o Jardim da Madame, o labirinto do Bairro Nobre, na tela de cada um (Config.MazeLook,
	Shared/MazeRules; o desenho vem do mapa, Workspace.Map.Labirinto). Quem decide o policial que se perde é o servidor (Game/Maze); aqui só se desenha:
	  • alguém atravessa uma cerca falsa: ela treme, solta folhas e faz barulho, na tela de todos que estão perto (FX.Play "HedgeShake");
	  • a peça alta que fica entre a câmera e quem joga nesta tela fica quase transparente, só nela: dá para correr lá dentro com a câmera do celular, que
	    fica atrás e um pouco acima do boneco.
	  MazeFX.Load(model) -> boolean              lê o labirinto do mapa
	  MazeFX.Step(dt, character?, eye?, people?) um passo: quem passa pela cerca falsa (people: os bonecos; sem a lista, os de todos os jogadores) e o que
	                                             tapa a vista de `character` para quem olha de `eye`
	  MazeFX.Start()
	Longe do labirinto o laço quase para. "Gráficos leves" e "menos movimento" valem no FX (sem folhas, sem tremor); a transparência não é enfeite: fica.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local MazeRules = require(Shared:WaitForChild("MazeRules"))
local FX = require(script.Parent:WaitForChild("FX"))

local MazeFX = {}

local L = Config.MazeLook

-- uma peça alta: o Model dela no mapa, o quanto está transparente agora e as peças que ficam (guardadas quando começa: o modelo pode chegar depois)
type Tall = { holder: Model, alpha: number, parts: { BasePart } }

local frame = CFrame.identity -- o frame da peça Centro: X e Z dela são o u e o w das contas
local reach = 0 -- (studs) até onde vale olhar, do meio para fora
local talls: { Tall } = {}
local screens: { MazeRules.Screen } = {} -- as caixas delas
local owners: { Tall } = {} -- de quem é cada caixa (o arco tem três)
local gates: { { part: BasePart, inside: { [Model]: boolean } } } = {} -- as Passagens das cercas falsas

-- uma caixa de `tall`: o meio, a direção do comprido, a meia medida de cada lado e a altura
local function screen(tall: Tall, u: number, w: number, along: Vector3, long: number, wide: number, low: number, top: number)
	local du, dw = math.abs(along.X) * long + math.abs(along.Z) * wide, math.abs(along.Z) * long + math.abs(along.X) * wide
	table.insert(screens, { U0 = u - du, U1 = u + du, W0 = w - dw, W1 = w + dw, Low = low, Top = top })
	table.insert(owners, tall)
	reach = math.max(reach, math.abs(u) + L.Near, math.abs(w) + L.Near)
end

function MazeFX.Load(model: Instance?): boolean
	table.clear(talls)
	table.clear(screens)
	table.clear(owners)
	table.clear(gates)
	reach = 0
	local center = model and model:FindFirstChild("Centro")
	local pitch, thick, high = model and model:GetAttribute("Passo"), model and model:GetAttribute("Grossa"), model and model:GetAttribute("Alta")
	if not model or not center or not center:IsA("BasePart") or type(pitch) ~= "number" or type(thick) ~= "number" or type(high) ~= "number" then
		return false
	end
	frame = center.CFrame
	for _, holder in model:GetChildren() do
		local anchor = holder:IsA("Model") and holder:FindFirstChild("Anchor")
		local shape = L.Tall[tostring(holder:GetAttribute("Model3D"))]
		if anchor and anchor:IsA("BasePart") and shape then
			local at = frame:ToObjectSpace(anchor.CFrame)
			local along = at.RightVector -- o comprido do modelo é o X dele
			local tall: Tall = { holder = holder :: Model, alpha = 0, parts = {} }
			local long, wide = (shape.Long or 0) * pitch / 2 + (shape.Extra or 0), shape.Wide or thick / 2 + L.Leaves
			table.insert(talls, tall)
			for _, side in shape.Posts or { 0 } do -- o arco: um pilar em cada ponta
				screen(tall, at.X + along.X * side * pitch, at.Z + along.Z * side * pitch, along, long, wide, shape.Low or 0, shape.Top or high + L.Leaves)
			end
			if shape.Bow then
				screen(tall, at.X, at.Z, along, pitch / 2, wide, shape.Bow[1], shape.Bow[2])
			end
		end
		local gate = holder:FindFirstChild("Passagem")
		if gate and gate:IsA("BasePart") then
			table.insert(gates, { part = gate, inside = {} })
		end
	end
	return #talls > 0
end

---------------------------------------------------------------------
-- A cerca falsa
---------------------------------------------------------------------

local function everyone(): { Model }
	local list = {}
	for _, player in Players:GetPlayers() do
		if player.Character then
			table.insert(list, player.Character)
		end
	end
	return list
end

local function rustle(people: { Model })
	local seen: { [Model]: BasePart } = {}
	for _, character in people do
		local root = character:FindFirstChild("HumanoidRootPart")
		if root and root:IsA("BasePart") then
			seen[character] = root
		end
	end
	for _, gate in gates do
		local half = gate.part.Size / 2
		for character, root in seen do
			local at = gate.part.CFrame:PointToObjectSpace(root.Position)
			local pad = L.Brush[if gate.inside[character] then 2 else 1]
			local inside = math.abs(at.X) < half.X + pad and math.abs(at.Z) < half.Z + pad and math.abs(at.Y) < half.Y
			if inside and not gate.inside[character] then
				FX.Play("HedgeShake", gate.part, { At = root.Position })
			end
			gate.inside[character] = inside or nil
		end
		for character in gate.inside do
			if not seen[character] then
				gate.inside[character] = nil
			end
		end
	end
end

---------------------------------------------------------------------
-- O que tapa a vista
---------------------------------------------------------------------

local function paint(tall: Tall, alpha: number)
	if tall.alpha == 0 then
		table.clear(tall.parts)
		for _, d in tall.holder:GetDescendants() do
			if d:IsA("BasePart") and d.Transparency < 1 then
				table.insert(tall.parts, d)
			end
		end
	end
	tall.alpha = alpha
	for _, part in tall.parts do
		part.LocalTransparencyModifier = alpha
	end
end

function MazeFX.Step(dt: number, character: Model?, eye: Vector3?, people: { Model }?)
	if eye then
		rustle(people or everyone())
	end
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local hidden: { [Tall]: boolean } = {}
	if root and root:IsA("BasePart") and eye then
		local me, from = frame:PointToObjectSpace(root.Position), frame:PointToObjectSpace(eye)
		for _, i in MazeRules.Hides(screens, me.X, me.Z, me.Y, from.X, from.Z, from.Y) do
			hidden[owners[i]] = true
		end
	end
	local ease = 1 - math.exp(-L.Rate * dt)
	for _, tall in talls do
		local goal = if hidden[tall] then L.Fade else 0
		if tall.alpha ~= goal then
			local alpha = tall.alpha + (goal - tall.alpha) * ease
			paint(tall, if math.abs(alpha - goal) < 0.02 then goal else alpha)
		end
	end
end

function MazeFX.Start()
	if not game:IsLoaded() then
		game.Loaded:Wait() -- o Load lê o Model inteiro de uma vez: tudo dele já tem de ter chegado
	end
	local map = Workspace:WaitForChild("Map", 30)
	if not map or not MazeFX.Load(map:FindFirstChild("Labirinto")) then
		return -- sem o labirinto no mapa, nada roda
	end
	local localPlayer = Players.LocalPlayer
	local warned = false
	while true do
		local dt = RunService.Heartbeat:Wait()
		local camera = Workspace.CurrentCamera
		local eye = if camera then camera.CFrame.Position else nil
		if not eye or (eye - frame.Position).Magnitude > reach then
			local ok, err = pcall(MazeFX.Step, 1) -- longe: volta tudo ao normal e só olha de vez em quando
			if not ok and not warned then
				warned = true
				warn("[MazeFX]", err)
			end
			task.wait(L.Rest)
			continue
		end
		local character = localPlayer.Character
		local humanoid = character and character:FindFirstChildOfClass("Humanoid")
		local mine = humanoid ~= nil and (camera :: Camera).CameraSubject == humanoid -- numa cena a câmera olha outra coisa
		local ok, err = pcall(MazeFX.Step, dt, if mine then character else nil, eye)
		if not ok and not warned then
			warned = true
			warn("[MazeFX]", err)
		end
	end
end

return MazeFX
