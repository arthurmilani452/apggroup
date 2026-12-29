--[[
	A tela dos quatro painéis de líderes (StarterPlayerScripts/RankingBoards de verdade, no telas.luau), com nomes INVENTADOS, para o lideres.py fotografar.
	  lune run avenida/tools/preview/lideres saida.json [pt|en] [cheio|poucos|vazio|carregando] [segundos]     (rode da pasta do repositório)
	saida: { <painel> = a árvore da tela }. `segundos` depois de uma troca de lugares: a foto do meio do movimento
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local out, lang, mode, when = process.args[1], process.args[2] or "pt", process.args[3] or "cheio", tonumber(process.args[4] or "")
local Telas = luau.load(fs.readFile("avenida/tools/preview/telas.luau"), { debugName = "telas" })()
local w = Telas(fs.readFile, { lang = lang, motion = when ~= nil })
w.services.HttpService = { JSONDecode = function(_, text) return serde.decode("json", text) end, JSONEncode = function(_, value) return serde.encode("json", value) end }

local WHO = { "CapitaoTrovao", "BiaDoMalote", "NinjaDaPraca", "Zeca_Turbo", "LunaVeloz", "PipocaDoce77", "ReiDaEsteira", "MestreCoxinha", "TatuSorrateiro", "Gui_Foguete", "DonaPantufa" }
local BANDS = { "Primos,Capivara,Capivara,5", "Bonde,Pastel,Pombo,1", "Turma,Bueiro,Gato,3", "Firma,Madrugada,Coroa,6", "Sindicato,Caramelo,Raio,2", "Galera,Coxinha,Coxinha,4", "Cla,Tatu,Tatu,7", "Liga,Bigode,Mascara,8", "Time,Chinelo,Porco,1", "Trupe,Soneca,Caveira,5" }
local MONEY = { 1284000000, 342700000, 98100000, 41500000, 12500000, 8730000, 2100000, 950400, 412000, 87300 }
local HEISTS = { 214, 187, 163, 98, 91, 77, 52, 40, 31, 12 }
local TIME = { 742980, 611400, 388200, 252000, 171900, 98400, 61200, 40500, 22860, 7500 }
local count = ({ cheio = 10, poucos = 4, vazio = 0, carregando = 0 })[mode]

local function people(values: { number }, from: number): { any }
	local list = {}
	for i = 1, count do
		local k = (i + from - 1) % 10 + 1
		list[i] = { Id = 100 + k, Name = WHO[k], Value = values[i] }
	end
	return list
end
local function bands(): { any }
	local list = {}
	for i = 1, count do
		list[i] = { Id = "b" .. i, Look = BANDS[i], Value = 460 - i * i * 4 }
	end
	return list
end

local map, folder, data = w.make("Model"), w.make("Folder"), w.make("Folder")
map.Name, folder.Name, data.Name = "Map", "Ranking", "Ranking"
map.Parent, folder.Parent = w.workspace, map
local storage = w.services.ReplicatedStorage
w.services.ReplicatedStorage = setmetatable({ WaitForChild = function(_, name) return if name == "Ranking" then data else storage:WaitForChild(name) end }, { __index = storage })
w.services.Workspace.CurrentCamera.CFrame = roblox.CFrame.new(0, 10, 0)
for _, name in { "Board_Now", "Board_Thieves", "Board_Time", "Board_Gangs" } do
	local board, screen, gui, status = w.make("Model"), w.make("Part"), w.make("SurfaceGui"), w.make("TextLabel")
	board.Name, screen.Name, gui.Name, status.Name = name, "Screen", "Gui", "Status"
	screen.CFrame = roblox.CFrame.new(0, 10, 20)
	status.Position, status.Size, status.BackgroundTransparency, status.TextScaled = roblox.UDim2.fromScale(0.08, 0.57), roblox.UDim2.fromScale(0.84, 0.12), 1, true
	status.Font, status.TextColor3 = roblox.Enum.Font.LuckiestGuy, roblox.Color3.fromRGB(255, 244, 214)
	board.Parent, screen.Parent, gui.Parent, status.Parent = folder, board, screen, gui
end
local function send(name: string, value: any)
	data:SetAttribute(name, serde.encode("json", value))
end
local function publish(now: { any }, thieves: { any }, time: { any }, gangs: { any })
	send("Now", now)
	send("Thieves", thieves)
	send("Time", time)
	send("Gangs", gangs)
end
-- a pessoa da foto: fora do Top nos ricos, quinta nos ladrões, fora no tempo; a quadrilha dela é a terceira
w.player.UserId = if mode == "cheio" then 105 else 777
send("Here", { [tostring(w.player.UserId)] = if mode == "cheio" then { Now = 61200, Thieves = HEISTS[5], Time = 5400 } else { Now = 0, Thieves = 0, Time = 0 } })
if mode ~= "carregando" then
	w.player:SetAttribute("Gang", if mode == "cheio" then "b3" else nil)
	send("GangsHere", { b3 = 424 })
	data:SetAttribute("Crown", "b1")
	local now, time = people(MONEY, 0), people(TIME, 6)
	if mode == "cheio" then -- fora da lista nestes dois
		now[5].Id, now[5].Name, time[9].Id, time[9].Name = 111, WHO[11], 111, WHO[11]
	end
	publish(now, people(HEISTS, 0), time, bands())
end
w.client("GangBadge") -- já lido do disco: a leitura do Lune espera, e quem monta os painéis é outra linha
local Boards = w.client("RankingBoards")
coroutine.resume(coroutine.create(Boards.Start)) -- monta um painel por quadro
w.run(0.4)
if when then
	local now, thieves = people(MONEY, 0), people(HEISTS, 0)
	now[1], now[2] = { Id = 102, Name = WHO[2], Value = 1420000000 }, now[1]
	thieves[4], thieves[7] = { Id = 107, Name = WHO[7], Value = 99 }, thieves[4]
	publish(now, thieves, people(TIME, 6), bands())
	w.run(when)
end
local said: { [string]: any } = { warns = w.warns }
w.view = roblox.Vector2.new(930, 720)
for _, name in { "Board_Now", "Board_Thieves", "Board_Time", "Board_Gangs" } do
	local gui = folder:FindFirstChild(name).Screen.Gui
	said[name] = w.dump(gui)
	local faces = {} -- os retratos, na ordem da árvore: o número de cada pessoa ("" = sem foto)
	for _, one in gui:GetDescendants() do
		if one.Name == "Face" then
			table.insert(faces, string.match(one.Image, "id=(%d+)") or "")
		end
	end
	said[name].faces = faces
end
fs.writeFile(out, serde.encode("json", said))
for _, text in w.warns do
	print("aviso: " .. text)
end
