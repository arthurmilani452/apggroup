--[[
	ClipCook: a fila de quem precisa das contas dos clipes. Os corpos novos (ladrões, policiais, seguranças, atendentes) se mexem por clipes calculados (ClipRig):
	são milhares de poses, e um celular fraco sente. Aqui há uma fila só para todo mundo: trabalha Config.BodyAnim.Cook segundos por quadro e faz primeiro o que
	vai ser visto primeiro (quem está perto da câmera; de cada um, os clipes de todo dia antes dos raros).
	  ClipCook.Add(ask)   ask() -> clipe, pressa: o próximo clipe que falta a quem pede e a pressa dele (a menor ganha); nil = não falta mais nada, e sai da fila.
	                      É chamada de novo a cada clipe: a pressa pode mudar com o jogador andando
	  ClipCook.Next(list, at)   da lista de clipes, a posição do primeiro que ainda não foi feito, a partir de `at` (ou nil)
	  ClipCook.Busy()     ainda há contas a fazer
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Shared = ReplicatedStorage:WaitForChild("Shared")
local BodyClips = require(Shared:WaitForChild("BodyClips"))
local ClipRig = require(Shared:WaitForChild("ClipRig"))
local Config = require(Shared:WaitForChild("Config"))

local ClipCook = {}

export type Ask = () -> (any, number?)

local asks: { Ask } = {}
local cooking = false
local warned = false

function ClipCook.Next(list: { any }, at: number): number?
	for i = at, #list do
		if list[i].Make then
			return i
		end
	end
	return nil
end

-- quem tem mais pressa agora; quem não precisa de mais nada (ou deu erro) sai da fila
local function pick(): any
	local best, least = nil, math.huge
	for i = #asks, 1, -1 do
		local ok, clip, score = pcall(asks[i])
		if not ok or not clip then
			table.remove(asks, i)
			if not ok and not warned then
				warned = true
				warn("[ClipCook]", clip)
			end
		elseif (score or 0) <= least then
			best, least = clip, score or 0
		end
	end
	return best
end

local function cook()
	local since = os.clock()
	local function pause()
		if os.clock() - since > Config.BodyAnim.Cook then
			task.wait()
			since = os.clock()
		end
	end
	local clip = pick()
	while clip do
		local ok, err = pcall(function()
			ClipRig.Warm(clip, pause)
			BodyClips.Pack(clip)
		end)
		if not ok then
			clip.Make, clip.Keys = nil, clip.Keys or {} -- um clipe com defeito não segura a fila: quem o toca fica parado
			if not warned then
				warned = true
				warn("[ClipCook]", err)
			end
		end
		pause()
		clip = pick()
	end
	cooking = false
end

function ClipCook.Add(ask: Ask)
	table.insert(asks, ask)
	if not cooking then
		cooking = true
		task.spawn(cook)
	end
end

function ClipCook.Busy(): boolean
	return cooking
end

return ClipCook
