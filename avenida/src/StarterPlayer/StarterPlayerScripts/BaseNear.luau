--[[
	BaseNear (ModuleScript em StarterPlayer > StarterPlayerScripts): o miúdo das esteiras e das máquinas de dinheiro (as peças que começam com
	Perto: moedas, parafusos, frisos; PertoGira_ é o miúdo que gira junto) só aparece nas bases perto da câmera. De longe ninguém distingue, e o celular desenha um terço.
	O mesmo com o miúdo das folhas do portão (o modelo Portao<n>, na peça Gate) e com o cofre e as travas da porta (Config.FX.Near.Whole), que
	somem inteiros.
	As contas são do Shared/CullRules (Near), os números do Config.FX.Near. Só esta tela muda (LocalTransparencyModifier).
	  BaseNear.Start()
	  BaseNear.Scan(eye?)   uma volta agora, olhando de `eye` (o laço chama; as conferências também)
	  BaseNear.Again(plot)  outra cena escondeu esta base e a devolveu inteira (BaseUp): a próxima volta confere o miúdo dela de novo
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local CullRules = require(Shared:WaitForChild("CullRules"))

local BaseNear = {}

local S = Config.FX.Near
local PREFIX = "Perto"

-- o modelo de cada peça da base (o clone com o atributo Stage, o cofre, cada trava) -> o miúdo dele e se aparece agora
local known: { [Instance]: { parts: { BasePart }, shown: boolean? } } = {} -- (nil: não se sabe, confere)
local started = false

local function entry(skin: Instance, whole: boolean)
	local e = known[skin]
	if not e then
		local parts = {}
		for _, part in skin:GetDescendants() do
			if part:IsA("BasePart") and (whole or string.sub(part.Name, 1, #PREFIX) == PREFIX) then
				table.insert(parts, part)
			end
		end
		e = { parts = parts, shown = true }
		known[skin] = e
	end
	return e
end

local function wholeSmall(child: Instance): boolean
	for _, prefix in S.Whole do
		if child:IsA("Model") and string.sub(child.Name, 1, #prefix) == prefix then
			return true
		end
	end
	return false
end

function BaseNear.Scan(eye: Vector3?)
	local plots = workspace:FindFirstChild("Plots")
	local camera = workspace.CurrentCamera
	local from = eye or (camera and camera.CFrame.Position)
	if not (plots and from) then
		return
	end
	local player = Players.LocalPlayer
	local low = player ~= nil and player:GetAttribute("LowGfx") == true
	local function look(skin: Model, whole: boolean)
		local e = entry(skin, whole)
		local show = CullRules.Near((skin.WorldPivot.Position - from).Magnitude, e.shown == true, S, low)
		if show ~= e.shown then
			e.shown = show
			for _, part in e.parts do
				part.LocalTransparencyModifier = if show then 0 else 1
			end
		end
	end
	for _, plot in plots:GetChildren() do
		local built = plot:FindFirstChild("Built")
		for _, group in if built then built:GetChildren() else {} do
			if wholeSmall(group) then
				look(group, true)
				continue
			end
			local gate = group.Name == "Gate"
			for _, skin in if gate or group:IsA("Model") then group:GetChildren() else {} do
				if skin:IsA("Model") and (gate or skin:GetAttribute("Stage") ~= nil) then
					look(skin, false)
				end
			end
		end
	end
	for skin in known do
		if not skin:IsDescendantOf(workspace) then
			known[skin] = nil
		end
	end
end

function BaseNear.Again(plot: Instance)
	for skin, e in known do
		if skin:IsDescendantOf(plot) then
			e.shown = nil
		end
	end
end

function BaseNear.Start()
	if started then
		return
	end
	started = true
	while true do
		local ok, err = pcall(BaseNear.Scan)
		if not ok then
			warn("[BaseNear]", err)
		end
		task.wait(S.Scan)
	end
end

return BaseNear
