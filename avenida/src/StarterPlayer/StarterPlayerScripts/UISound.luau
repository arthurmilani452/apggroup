--[[
	UISound (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Os sons das telas (chaves Ui… e ShutterUp do Config.Sounds; "" = mudo), só para quem toca, sem posição.
	  UISound.Play(nome)
	Cada som é um Sound só, criado na primeira vez e usado de novo: sai no aperto, sem esperar carregar a cada toque. O mesmo som toca
	no máximo uma vez a cada Config.UI.Motion.SoundGap s (no celular, o botão e a área de toque avisam juntos).
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SoundService = game:GetService("SoundService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local MotionRules = require(Shared:WaitForChild("MotionRules"))

local UISound = {}

local sounds: { [string]: Sound } = {}
local lastAt: { [string]: number } = {}

function UISound.Play(name: string)
	local id = Config.Sounds[name]
	local now = os.clock()
	if type(id) ~= "string" or id == "" or not MotionRules.Allowed(now, lastAt[name], Config.UI.Motion.SoundGap) then
		return
	end
	lastAt[name] = now
	local sound = sounds[name]
	if not sound then
		sound = Instance.new("Sound")
		sound.Name = name
		sound.SoundId = id
		sound.Volume = Config.Sounds.UiVolume
		sound.Parent = SoundService
		sounds[name] = sound
	end
	sound:Play()
end

return UISound
