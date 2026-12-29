--[[
	NameLift (ModuleScript em StarterPlayer > StarterPlayerScripts): o nome e o cargo sempre ACIMA de tudo o que há na cabeça. O servidor (Game/NameTag)
	faz a etiqueta; aqui ela sobe para cima do cabelo, do chapéu, da fantasia e da coroa da avenida, que só existe na tela (CrownFX.Worn). Olha de tempo
	em tempo, porque a roupa e a coroa trocam, e o Roblox troca a cabeça quando o visual da pessoa acaba de carregar.
	  NameLift.Start()          liga (ClientMain)
	  NameLift.Fit(player)      arruma a etiqueta de uma pessoa agora
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local HeadTop = require(Shared:WaitForChild("HeadTop"))
local CrownFX = require(script.Parent:WaitForChild("CrownFX"))

local NameLift = {}

local T = require(Shared:WaitForChild("AdminRules")).Numbers.Tag

function NameLift.Fit(player: Player)
	local character = player.Character
	local gui = character and character:FindFirstChild("NameTag")
	local head = character and character:FindFirstChild("Head")
	if not (character and gui and gui:IsA("BillboardGui") and head and head:IsA("BasePart")) then
		return
	end
	local top = HeadTop.Of(character, head, T.Tall)
	for _, part in CrownFX.Worn(player.UserId) do
		top = math.max(top, HeadTop.Reach(head.CFrame, part))
	end
	if player == Players.LocalPlayer and gui:GetAttribute("Kind") == "Plain" and gui.PlayerToHideFrom ~= player then
		gui.PlayerToHideFrom = player -- sem cargo, ninguém vê o próprio nome, como na etiqueta do Roblox
	end
	if gui.Adornee ~= head then
		gui.Adornee = head
	end
	if math.abs(gui.StudsOffsetWorldSpace.Y - top - T.Air) > 0.03 then
		gui.StudsOffsetWorldSpace = Vector3.new(0, top + T.Air, 0)
	end
end

local started = false
function NameLift.Start()
	if started then
		return
	end
	started = true
	task.spawn(function()
		while true do
			local camera = Workspace.CurrentCamera
			for _, player in Players:GetPlayers() do
				local character = player.Character
				if camera and character and (character:GetPivot().Position - camera.CFrame.Position).Magnitude < T.Far then
					local ok, err = pcall(NameLift.Fit, player)
					if not ok then
						warn("[NameLift] " .. player.Name .. ":", err)
					end
				end
			end
			task.wait(T.Check)
		end
	end)
end

return NameLift
