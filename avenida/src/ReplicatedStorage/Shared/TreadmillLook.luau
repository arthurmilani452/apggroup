--[[
	TreadmillLook (ModuleScript em ReplicatedStorage > Shared)
	Regras puras da cara da esteira e da corrida na tela. Sem serviços do Roblox: testadas no Lune (tests/treadmill_look_spec).
	Config.Treadmill.Stages = as 15 esteiras do visual ({ Level = o nível em que aparece, Color, Belt }), uma nova a cada 5 ou 6 níveis; o modelo
	da esteira n é o Esteira<n> do Blender (art/blender/Esteiras.py) e o nome é o texto TREAD_NAME_<n>. Nada aqui muda a velocidade, a
	barra ou o preço (isso é do TreadmillRules).

	  TreadmillLook.Stage(level): number          qual das esteiras o nível mostra (1 a #Stages)
	  TreadmillLook.Model(stage): string          o nome do modelo
	  TreadmillLook.Next(level): (number?, number?)  a próxima esteira e o nível em que ela chega (nil na última)
	  TreadmillLook.Lit(level): number            quantas luzes dos trilhos acendem: uma a cada nível; na última esteira, todas
	  TreadmillLook.Lamps(): { { x, y, z, n } }   as luzes no frame da esteira (n = a ordem em que acende, de trás para o painel)
	  TreadmillLook.Arrows(shift): { { x, alpha } }  as setas que rolam na lona: onde está cada uma depois de `shift` studs rolados e a
	                                              transparência (somem nas duas pontas)
	  TreadmillLook.Faces(size, toward): boolean  o jogador corre para o painel? size = o tamanho do MoveDirection, toward = quanto dele
	                                              aponta para o painel. Para trás ou para o lado ele sai andando da esteira
	  TreadmillLook.Points(bar): number           a barra em pontos para mostrar (× Step.Points)
	  TreadmillLook.StepPoints(rate): number      os pontos de um passo na esteira de treino `rate`: o que a barra enche em Step.Every
	  TreadmillLook.Center(offset): number        a velocidade que traz o corredor de volta ao meio da lona (studs/s), por eixo
]]

local Config = require(script.Parent.Config)

local TreadmillLook = {}

local T = Config.Treadmill
local BELT = Config.PlotLook.Treadmill.Belt
local FX = Config.FX.Treadmill

local function clean(level: any): number
	if type(level) ~= "number" or level ~= level then
		return 0
	end
	return math.clamp(math.floor(level), 0, T.MaxLevel)
end

function TreadmillLook.Stage(level: number): number
	local l, stage = clean(level), 1
	for i, row in T.Stages do
		if l >= row.Level then
			stage = i
		end
	end
	return stage
end

function TreadmillLook.Model(stage: number): string
	return "Esteira" .. math.clamp(math.floor(stage), 1, #T.Stages)
end

function TreadmillLook.Next(level: number): (number?, number?)
	local stage = TreadmillLook.Stage(level) + 1
	local row = T.Stages[stage]
	if row then
		return stage, row.Level
	end
	return nil, nil
end

function TreadmillLook.Lit(level: number): number
	local stage = TreadmillLook.Stage(level)
	if stage == #T.Stages then
		return FX.Lamps
	end
	return math.min(FX.Lamps, clean(level) - T.Stages[stage].Level)
end

function TreadmillLook.Lamps(): { { x: number, y: number, z: number, n: number } }
	local list = {}
	local first, last = BELT.X1 - FX.LampEdge, BELT.X0 + FX.LampEdge
	for n = 1, FX.Lamps do
		local x = first + (last - first) * (n - 1) / (FX.Lamps - 1)
		for _, side in { -1, 1 } do
			table.insert(list, { x = x, y = BELT.Top + FX.LampUp, z = side * (BELT.Half - FX.LampIn), n = n })
		end
	end
	return list
end

function TreadmillLook.Arrows(shift: number): { { x: number, alpha: number } }
	local list = {}
	local lo, hi = BELT.X0 + FX.ArrowEdge, BELT.X1 - FX.ArrowEdge
	local span = hi - lo
	for i = 1, FX.Arrows do
		local along = ((i - 1) * span / FX.Arrows + shift) % span
		local edge = math.min(along, span - along) -- a que distância da ponta mais perto
		table.insert(list, { x = lo + along, alpha = FX.ArrowAlpha + (1 - FX.ArrowAlpha) * (1 - math.min(1, edge / FX.ArrowFade)) })
	end
	return list
end

function TreadmillLook.Faces(size: number, toward: number): boolean
	return size == size and toward == toward and size >= T.MinMove and toward >= size * FX.Toward
end

function TreadmillLook.Points(bar: number): number
	return if type(bar) == "number" and bar == bar and bar > 0 then math.floor(bar * FX.Step.Points + 0.5) else 0
end

function TreadmillLook.StepPoints(rate: number): number
	return TreadmillLook.Points(T.FillPerSecond * rate * FX.Step.Every)
end

function TreadmillLook.Center(offset: number): number
	return math.clamp(-offset * FX.Pull, -FX.PullMax, FX.PullMax)
end

return TreadmillLook
