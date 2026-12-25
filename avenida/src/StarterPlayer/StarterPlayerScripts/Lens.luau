--[[
	Lens (ModuleScript em StarterPlayer > StarterPlayerScripts): quanto a câmera do jogo abre, num lugar só. Quem quer abrir diz a parte dele, em
	graus, e a câmera fica em 70 + a soma (até o teto do Shared/SpeedLook.Sum). Cada um cuida da própria subida e descida: a perseguição (ChaseScreen)
	e a corrida (SpeedFeel).
	  • Lens.Set(name, degrees)   a parte de `name`; 0 = nada. Pode chamar a cada quadro
	  • Lens.Step(dt)             um quadro (o laço chama; a conferência também)
	A câmera de uma cena ou de um soco (Cutscenes, HomeScene, Opening, TreadmillGames, Juice) é deles: aqui só se mexe no FieldOfView se ele está como
	ficou da última vez, ou parado no do jogo. Com tudo em 0 ela volta a 70 certinho e o laço para.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local SpeedLook = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("SpeedLook"))

local Lens = {}

local FOV = 70 -- o do jogo
local RATE = 60 -- graus por segundo, no máximo: o que mudou no meio de uma cena não vira um pulo quando ela acaba

local shares: { [string]: number } = {}
local mine: number? = nil -- o FieldOfView que ficou daqui (nil = não mexeu)
local seen, held = 0, 0 -- a última leitura do FOV e há quantos quadros ele não muda
local loop: RBXScriptConnection? = nil

function Lens.Step(dt: number)
	local camera = Workspace.CurrentCamera
	if not camera then
		return
	end
	local sum = SpeedLook.Sum(shares)
	local now = camera.FieldOfView
	held = if math.abs(now - seen) < 1e-3 then held + 1 else 0
	seen = now
	-- uma cena ou um soco de câmera está mexendo: espera. (Um soco pode passar pelo FOV normal no meio do caminho: só vale parado nele.)
	local free = math.abs(now - FOV) <= 0.02 and (mine == nil or held >= 3)
	if mine and math.abs(now - mine) <= 0.02 then
		free = true
	end
	if free then
		local step = RATE * math.max(0, dt)
		local goal = math.clamp(FOV + sum, now - step, now + step)
		if goal ~= now then
			camera.FieldOfView = goal
		end
		mine = if sum > 0 or goal ~= FOV then camera.FieldOfView else nil
	end
	if sum <= 0 and mine == nil and loop then
		loop:Disconnect()
		loop = nil
	end
end

function Lens.Set(name: string, degrees: number)
	shares[name] = if degrees > 0 then degrees else nil
	if degrees > 0 and not loop then
		loop = RunService.RenderStepped:Connect(Lens.Step)
	end
end

return Lens
