--[[
	GiftScreenRules: o que a tela mostra dos PRESENTES por tempo de jogo, sem Roblox (o Lune testa: gift_screen_spec). Quem decide e paga é o servidor
	(Game/Gifts, GiftRules); a tela recebe State.Gifts { Since, Got, Turn, Income, Count } e conta o tempo sozinha: agora - Since = quanto ele jogou hoje.
	  GiftScreenRules.Cells(state, agora)   os doze: { Look = "taken" | "ready" | "next" | "wait", At, Left (s), Part (0 a 1: do anterior até ele), Items }
	  GiftScreenRules.Button(state, agora)  o botão da lateral: { Ready = quantos esperam, Text = o tempo do próximo ("" se não tem), Done = pegou todos },
	                                        ou nil: sem botão (antes do fim do tutorial o servidor não manda nada)
	  GiftScreenRules.Flies(state, k, agora) acabou de pegar o k: é o pombo que traz? Com outro ainda esperando, abre ali mesmo no armário (cinco cenas
	                                        seguidas cansam); a caixa dourada vem sempre com ele
	  GiftScreenRules.First(antes, agora)   o botão acabou de aparecer para quem nunca pegou um: hora de contar que eles existem
	  GiftScreenRules.Clock(segundos)       "1:30"; GiftScreenRules.Mark(segundos): a etiqueta, "12 MIN" ou "1 H"
]]

local Config = require(script.Parent.Config)
local GiftRules = require(script.Parent.GiftRules)

local GiftScreenRules = {}

export type Cell = { Look: string, At: number, Left: number, Part: number, Items: { GiftRules.Item } }

local LIST = Config.Gifts.List

local function good(state: any): boolean
	return type(state) == "table" and type(state.Since) == "number" and type(state.Got) == "number"
end

-- quanto ele jogou hoje. Virou o dia e o State novo ainda não chegou: o tempo de ontem não abre os de hoje
local function played(state: any, now: number): number
	if type(state.Turn) == "number" and now >= state.Turn then
		return -1
	end
	return math.max(0, now - state.Since)
end

function GiftScreenRules.Cells(state: any, now: number): { Cell }
	local cells: { Cell } = {}
	if not good(state) then
		return cells
	end
	local today, income = played(state, now), tonumber(state.Income) or 0
	local save = { Day = 0, Base = 0, Got = state.Got, Count = 0 }
	local nextK = if today >= 0 then GiftRules.Next(save, today) else nil
	for k, gift in LIST do
		local before = if k > 1 then LIST[k - 1].At else 0
		cells[k] = {
			Look = if today < 0 then "wait" elseif GiftRules.Taken(save, k) then "taken" elseif today >= gift.At then "ready" elseif k == nextK then "next" else "wait",
			At = gift.At, Left = math.max(0, gift.At - math.max(0, today)),
			Part = math.clamp((today - before) / (gift.At - before), 0, 1), Items = GiftRules.What(k, income),
		}
	end
	return cells
end

function GiftScreenRules.Clock(seconds: number): string
	local s = math.max(0, math.ceil(seconds))
	return string.format("%d:%02d", s // 60, s % 60)
end

function GiftScreenRules.Mark(seconds: number): string
	return if seconds >= 3600 then (seconds // 3600) .. " H" else (seconds // 60) .. " MIN"
end

function GiftScreenRules.Button(state: any, now: number): { Ready: number, Text: string, Done: boolean }?
	if not good(state) then
		return nil
	end
	local ready, text, done = 0, "", true
	for _, cell in GiftScreenRules.Cells(state, now) do
		if cell.Look == "ready" then
			ready += 1
		elseif cell.Look == "next" then
			text = GiftScreenRules.Clock(cell.Left)
		end
		done = done and cell.Look == "taken"
	end
	return { Ready = ready, Text = text, Done = done }
end

function GiftScreenRules.Flies(state: any, k: number, now: number): boolean
	local button = GiftScreenRules.Button(state, now)
	return k == #LIST or button == nil or button.Ready == 0
end

function GiftScreenRules.First(before: any, after: any): boolean
	return not good(before) and good(after) and (tonumber(after.Count) or 0) == 0
end

return GiftScreenRules
