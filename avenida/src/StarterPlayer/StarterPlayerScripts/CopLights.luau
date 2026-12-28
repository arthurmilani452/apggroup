--!strict
--[[
	CopLights (ModuleScript em StarterPlayer > StarterPlayerScripts): o que acende nos policiais da tropa nova quando veem o ladrão: os olhos, a viseira do capacete
	e a sirene (do ombro ou do quepe), que pisca em vermelho e azul. São só as peças do boneco trocando para Neon, na tela de cada um: nenhuma luz de verdade.
	Quem é da tropa nova traz o atributo Dress (a patente); de quem é o quê e as cores, o PoliceDress e o Config.TroopLook.Glow.
	Usam o GuardLife (os da rua) e o Opening (a cena de abertura).
	  • CopLights.Of(model) -> as luzes dele, ou nil (não é da tropa nova)
	  • CopLights.Set(luzes, acesas, batida)      só mexe quando muda. batida = 0 (vermelha) ou 1 (azul); nil = as duas acesas, sem piscar
	  • CopLights.Beat(segundo) -> a batida agora; nil com "menos movimento" ou "gráficos leves"
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local PoliceDress = require(Shared:WaitForChild("PoliceDress"))

local CopLights = {}

local LOOK = Config.TroopLook
local player = Players.LocalPlayer

type Row = { Part: BasePart, Lamp: string, Color: Color3, Material: Enum.Material }
export type Lights = { Rows: { Row }, Rank: string, On: boolean, Beat: number? }

function CopLights.Of(model: Model): Lights?
	local rank, wear = model:GetAttribute("Dress"), model:FindFirstChild("Wear")
	if type(rank) ~= "string" or not wear then
		return nil
	end
	local rows: { Row } = {}
	for _, p in wear:GetChildren() do
		local lamp = if p:IsA("BasePart") then PoliceDress.Lamp(p.Name) else nil
		if lamp then
			table.insert(rows, { Part = p :: BasePart, Lamp = lamp, Color = (p :: BasePart).Color, Material = (p :: BasePart).Material })
		end
	end
	return { Rows = rows, Rank = rank, On = false, Beat = nil }
end

function CopLights.Set(lights: Lights, on: boolean, beat: number?)
	if lights.On == on and (not on or lights.Beat == beat) then
		return
	end
	lights.On, lights.Beat = on, beat
	for _, row in lights.Rows do
		local glow = PoliceDress.Glow(LOOK, lights.Rank, row.Lamp, on, beat)
		row.Part.Material = if glow then Enum.Material.Neon else row.Material
		row.Part.Color = if glow then Color3.fromRGB(glow[1], glow[2], glow[3]) else row.Color
	end
end

function CopLights.Beat(now: number): number?
	if player:GetAttribute("LessMotion") == true or player:GetAttribute("LowGfx") == true then
		return nil
	end
	return math.floor(now / LOOK.Glow.Flash) % 2
end

return CopLights
