--[[
	DisputeKit (ModuleScript em StarterPlayer > StarterPlayerScripts): o que a coroa (CrownFX), o gato (TapFX) e o sapato de ouro (ShoeFX) usam na tela.
	  DisputeKit.Folder() -> Instance?             a pasta ReplicatedStorage.Dispute, onde o servidor escreve quem está na frente (espera ela chegar)
	  DisputeKit.Number(nome) -> number            um atributo dela (0 = ainda não há)
	  DisputeKit.Plot(terreno) -> (quadro, porta, modelo)   o CFrame do terreno (+Z = a praça), o ponto da porta nele e o Plot<n>; nil = não está no mapa
	  DisputeKit.Level(terreno) -> number          o nível da casa que está de pé ali
	  DisputeKit.Sound(nome, outro, onde?, volume?, velocidade?)   o som novo; enquanto ele não subiu (ID ""), toca `outro`, que já está no jogo, naquela velocidade
	  DisputeKit.Model(nome, look?) -> Rig?        o modelo na pasta dos efeitos; sem ele (ID 0, ou ainda não chegou), as peças do look (o Shared/DisputeLook)
	  DisputeKit.Late(rig) -> boolean              foi montado em peças e o modelo chegou depois: está na hora de trocar (uma vez só)
	  DisputeKit.Guard(módulo) -> (o quê, fn)      roda fn; se ela falhar, avisa e o resto da tela continua
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local LevelRules = require(Shared:WaitForChild("LevelRules"))
local DisputeLook = require(Shared:WaitForChild("DisputeLook"))
local FX = require(script.Parent:WaitForChild("FX"))
local MalaModel = require(script.Parent:WaitForChild("MalaModel"))

local DisputeKit = {}

local TOP = #Config.Crown.Seat -- um lugar por casa e, no fim, o do prédio
local WHOLE = 0.3 -- o modelo que acabou de aparecer pode ainda estar chegando: espera isto (s)
local folder: Instance? = nil

function DisputeKit.Folder(): Instance?
	folder = folder or ReplicatedStorage:WaitForChild("Dispute", 60)
	return folder
end

function DisputeKit.Number(name: string): number
	return if folder then tonumber(folder:GetAttribute(name)) or 0 else 0
end

function DisputeKit.Plot(index: number): (CFrame?, Vector3?, Instance?)
	local plots = Workspace:FindFirstChild("Plots")
	local plot = plots and plots:FindFirstChild("Plot" .. index)
	local anchors = plot and plot:FindFirstChild("Anchors")
	local door = anchors and anchors:FindFirstChild("Door")
	if plot and anchors and anchors:IsA("BasePart") and door and door:IsA("Attachment") then
		return anchors.CFrame, door.Position, plot
	end
	return nil, nil, nil
end

-- a casa que está de pé no terreno (Casa1 a Casa4); sem ela, o nível do salão
function DisputeKit.Level(index: number): number
	local _, _, plot = DisputeKit.Plot(index)
	local made = plot and plot:FindFirstChild("Built")
	if plot and LevelRules.IsTower(tonumber(plot:GetAttribute("BaseLevel")) or 1) then
		return TOP -- o último lugar da lista é o do prédio
	end
	for level = TOP - 1, 1, -1 do
		if made and made:FindFirstChild("Casa" .. level) then
			return level
		end
	end
	local homes = Workspace:FindFirstChild("Homes")
	local home = homes and homes:FindFirstChild("Home" .. index)
	return math.clamp(tonumber(home and home:GetAttribute("Level")) or 1, 1, TOP - 1)
end

function DisputeKit.Sound(name: string, other: string, at: Vector3?, volume: number?, speed: number?)
	local id = (Config.Sounds :: any)[name]
	if type(id) == "string" and id ~= "" then
		FX.Sound(name, at, volume)
	else
		FX.Sound(other, at, volume, speed)
	end
end

local function arrived(name: string): boolean
	local models = ReplicatedStorage:FindFirstChild("Models3D")
	return models ~= nil and models:FindFirstChild(name) ~= nil
end

function DisputeKit.Model(name: string, look: any?): any?
	local rig: any = MalaModel.New(name, FX.Folder(), look or DisputeLook)
	if rig then
		rig.Kind, rig.Whole = name, arrived(name)
	end
	return rig
end

function DisputeKit.Late(rig: any): boolean
	if not rig or rig.Whole or not arrived(rig.Kind) then
		return false
	end
	rig.Seen = rig.Seen or os.clock()
	return os.clock() - rig.Seen > WHOLE
end

function DisputeKit.Guard(module: string): (string, (...any) -> ()) -> boolean
	return function(what: string, fn: (...any) -> ()): boolean
		local ok, err = pcall(fn)
		if not ok then
			warn("[" .. module .. "]", what, err)
		end
		return ok
	end
end

return DisputeKit
