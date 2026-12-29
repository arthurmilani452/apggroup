--[[
	Pace (ModuleScript em ServerScriptService > Game): um empurrãozinho ou um tropeço, por um instante, na velocidade de alguém.
	Hoje quem usa é a perseguição da polícia (PoliceActs): o bote que pega faz tropeçar, o que passa raspando dá um arranque.
	- O atributo Pace do personagem é um multiplicador (sem ele, 1). Quem escreve a velocidade continua sendo o Economy.applyMovement e o
	  passo do Carry, que perguntam aqui. A velocidade BASE (BaseWalkSpeed) não muda: o velocímetro, a conferência de teleporte do
	  malote e o tempo mínimo da entrega seguem na de sempre.
	  Pace.Set(player, mult, seconds)   vale por `seconds`; um novo no meio troca o de antes
	  Pace.Of(character) -> number      quanto vale agora. Preso na rede (o atributo Netted, do Combat) é 0
	  Pace.Refresh(player)              refaz a velocidade (a rede pegou, ou soltou)
]]

local Registry = require(script.Parent.Registry)

local Pace = {}

local MIN, MAX = 0.3, 1.5

local serials: { [any]: number } = setmetatable({}, { __mode = "k" }) :: any

function Pace.Of(character: Instance): number
	if character:GetAttribute("Netted") ~= nil then
		return 0
	end
	local mult = character:GetAttribute("Pace")
	return if type(mult) == "number" and mult == mult then math.clamp(mult, MIN, MAX) else 1
end

local function refresh(player: any)
	local economy = Registry.Economy
	if economy and economy.RefreshSpeed then
		local ok, err = pcall(economy.RefreshSpeed, player)
		if not ok then
			warn("[Pace] velocidade falhou:", err)
		end
	end
end

Pace.Refresh = refresh

function Pace.Set(player: any, mult: number, seconds: number)
	local character = player.Character
	if not character then
		return
	end
	local serial = (serials[character] or 0) + 1
	serials[character] = serial
	character:SetAttribute("Pace", math.clamp(mult, MIN, MAX))
	refresh(player)
	task.delay(seconds, function()
		if serials[character] == serial then
			serials[character] = nil
			character:SetAttribute("Pace", nil)
			if player.Character == character then
				refresh(player)
			end
		end
	end)
end

return Pace
