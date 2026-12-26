--[[
	Highlights (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Contorno nos personagens para ler a cena de longe (GDD 13.2): preto em todos, dourado em quem carrega malote
	(Carrying > 0) e vermelho nos seguranças que perseguem (Chasing). Fundo transparente, só o contorno, Occluded.
	No máximo Config.FX.Highlights.Max ao mesmo tempo (MaxLow em "gráficos baixos"), os mais perto primeiro,
	reavaliado a cada Tick. Os Highlight são reaproveitados (um pool), nada é criado a cada rodada.
	  • Highlights.Start()
]]

local Players = game:GetService("Players")

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"))
local Rivals = require(script.Parent:WaitForChild("Rivals"))

local Highlights = {}

local H = Config.FX.Highlights
local player = Players.LocalPlayer

local BLACK = Color3.fromRGB(H.Black[1], H.Black[2], H.Black[3])
local GOLD = Color3.fromRGB(H.Gold[1], H.Gold[2], H.Gold[3])
local RED = Color3.fromRGB(H.Red[1], H.Red[2], H.Red[3])

local host: Folder? = nil
local pool: { Highlight } = {}
local active: { [Model]: Highlight } = {}

local function acquire(): Highlight
	local h = table.remove(pool)
	if h then
		return h
	end
	h = Instance.new("Highlight")
	h.Name = "AvenidaOutline"
	h.FillTransparency = 1
	h.OutlineTransparency = 0
	h.DepthMode = Enum.HighlightDepthMode.Occluded
	h.Parent = host
	return h :: Highlight
end

local function release(model: Model)
	local h = active[model]
	if not h then
		return
	end
	active[model] = nil
	h.Adornee = nil
	h.Enabled = false
	table.insert(pool, h)
end

local function colorOf(model: Model): Color3
	if model:GetAttribute("IsGuard") == true then
		return if model:GetAttribute("Chasing") == true then RED else BLACK
	end
	return if (tonumber(model:GetAttribute("Carrying")) or 0) > 0 then GOLD else BLACK
end

local function refresh()
	local cam = workspace.CurrentCamera
	local mine = player.Character
	local root = mine and mine:FindFirstChild("HumanoidRootPart")
	local origin = if root and root:IsA("BasePart") then root.Position elseif cam then cam.CFrame.Position else Vector3.zero

	-- candidatos: personagens dos jogadores e seguranças
	local list: { { Model: Model, Dist: number } } = {}
	local function consider(model: Instance?)
		if model and model:IsA("Model") and model.Parent and model:GetAttribute("Hidden") ~= true then -- escondido não tem contorno
			local ok, cf = pcall(model.GetPivot, model)
			if ok then
				table.insert(list, { Model = model, Dist = (cf.Position - origin).Magnitude })
			end
		end
	end
	for _, p in Players:GetPlayers() do
		consider(p.Character)
	end
	local guards = workspace:FindFirstChild("Guards")
	if guards then
		for _, g in guards:GetChildren() do
			consider(g)
		end
	end
	-- os policiais (parte C) moram em Workspace.Police, junto dos postos e das viaturas: só os que são "seguranças"
	local police = workspace:FindFirstChild("Police")
	if police then
		for _, g in police:GetChildren() do
			if g:GetAttribute("IsGuard") == true then
				consider(g)
			end
		end
	end
	for _, body in Rivals.Bodies() do -- os ladrões rivais, no corpo que esta tela desenha
		consider(body)
	end
	table.sort(list, function(a, b)
		return a.Dist < b.Dist
	end)

	local cap = if player:GetAttribute("LowGfx") == true then H.MaxLow else H.Max
	local keep: { [Model]: boolean } = {}
	for i = 1, math.min(cap, #list) do
		local model = list[i].Model
		keep[model] = true
		local h = active[model]
		if not h then
			h = acquire()
			active[model] = h
			h.Adornee = model
			h.Enabled = true
		end
		local color = colorOf(model)
		if h.OutlineColor ~= color then
			h.OutlineColor = color
		end
	end
	for model in active do
		if not keep[model] or not model.Parent then
			release(model)
		end
	end
end

function Highlights.Start()
	if host then
		return
	end
	host = Instance.new("Folder")
	host.Name = "AvenidaHighlights"
	host.Parent = workspace
	task.spawn(function()
		while true do
			local ok, err = pcall(refresh)
			if not ok then
				warn("[Highlights]", err)
			end
			task.wait(H.Tick)
		end
	end)
end

return Highlights
