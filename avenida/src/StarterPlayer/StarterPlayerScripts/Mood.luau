--[[
	Mood (ModuleScript em StarterPlayer > StarterPlayerScripts): o desenhinho em cima da cabeça de quem é da cidade: policial, segurança, o cachorro do
	carro-forte, atendente, pedestre e bicho. Pedido do dono (24/12/2026): ninguém da rua fala com texto na tela, que ela fica cheia; só um desenho
	pequeno, sem balão, quando acontece alguma coisa.
	  • Mood.Pop(kind, where, high?, chase?, sure?) -> boolean   o desenho `kind` (Config.Mood.Icons), `high` studs acima de `where` (uma peça, ou uma função que
	                                                      dá o lugar). Um de cada vez na tela inteira, Gap segundos entre dois, até Far studs e nunca no
	                                                      meio de uma cena; durante a fuga, só com `chase` (quem persegue). `sure` = passa na frente
	                                                      do que está na tela e do respiro (o "?" de quem se perdeu no labirinto). true = apareceu
	  • Mood.Clear()                                      tira o que está na tela
	Sem a imagem enviada (AssetIds), nada aparece: nunca um texto no lugar dela. As contas: Shared/MoodRules.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: any
local Config = require(Shared:WaitForChild("Config"))
local MoodRules = require(Shared:WaitForChild("MoodRules"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local Mood = {}

local M = Config.Mood
local player = Players.LocalPlayer
local quiet = 0
local spot: Attachment? = nil
local link: RBXScriptConnection? = nil

function Mood.Clear()
	local l, s = link, spot
	link, spot = nil, nil
	if l then
		l:Disconnect()
	end
	if s then
		s:Destroy()
	end
end

function Mood.Pop(kind: string, where: BasePart | (() -> Vector3?), high: number?, chase: boolean?, sure: boolean?): boolean
	local image = AssetIds[M.Icons[kind] or ""]
	local camera = Workspace.CurrentCamera
	if type(image) ~= "string" or image == "" or not camera then
		return false
	end
	local function place(): Vector3?
		if type(where) == "function" then
			return where()
		end
		local part = where :: BasePart
		return if part.Parent then part.Position else nil
	end
	local at = place()
	local now = os.clock()
	if not at or not MoodRules.Can({
		Now = now,
		Quiet = quiet,
		Showing = spot ~= nil,
		Dist = (camera.CFrame.Position - at).Magnitude,
		Busy = SceneKit.Busy(),
		Chased = player:GetAttribute("Chased") == true,
		Chase = chase,
		Sure = sure,
	}, M) then
		return false
	end
	Mood.Clear()
	quiet = now + M.Time + M.Gap
	local up = Vector3.new(0, high or M.High, 0)
	local point = Instance.new("Attachment")
	point.Name = "MoodSpot"
	point.Parent = Workspace.Terrain
	point.WorldPosition = at + up
	spot = point
	local side = MoodRules.Pixels(UI.currentScale(), M)
	local gui = UI.create("BillboardGui", {
		Name = "Mood", Adornee = point, Size = UDim2.fromOffset(side * 2, side * 2), LightInfluence = 0, AlwaysOnTop = false, MaxDistance = M.Far * 1.5, Parent = point,
	})
	local picture = UI.create("ImageLabel", {
		Name = kind, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromOffset(side, side), BackgroundTransparency = 1, Image = image,
		ScaleType = Enum.ScaleType.Fit, Parent = gui,
	}) :: ImageLabel
	local still = UI.lessMotion()
	link = RunService.PreRender:Connect(function()
		local t = os.clock() - now
		local here = place()
		if t >= M.Time or not here or point.Parent == nil or SceneKit.Busy() then
			Mood.Clear()
			return
		end
		local size, rise, alpha = MoodRules.Look(t, M, still)
		point.WorldPosition = here + up + Vector3.new(0, M.Rise * rise, 0)
		picture.Size = UDim2.fromOffset(side * size, side * size)
		picture.ImageTransparency = alpha
	end)
	return true
end

return Mood
