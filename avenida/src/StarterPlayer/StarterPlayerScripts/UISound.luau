local Shared = game:GetService("ReplicatedStorage"):WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Rules = require(Shared:WaitForChild("MotionRules"))
local last: { [string]: number } = {}
local UISound = {}

function UISound.Play(name: string)
	local id = Config.Sounds[name]
	local now = os.clock()
	if type(id) ~= "string" or id == "" or not Rules.Allowed(now, last[name], Config.UI.Motion.SoundGap) then
		return
	end
	last[name] = now
	-- FX também usa UIKit. Carregar aqui evita um ciclo durante a inicialização.
	local FX = require(script.Parent.FX)
	FX.Sound(name)
end

return UISound
