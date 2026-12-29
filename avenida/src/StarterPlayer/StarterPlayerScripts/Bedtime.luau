--[[
	Bedtime (ModuleScript em StarterPlayer > StarterPlayerScripts): o BOA NOITE, LADRÃO na tela (Shared/BedtimeBook). Aqui se escolhe a hora de cada coisa: a cena é do
	BedtimeScene, os desenhos do BedtimeCard, e os números do servidor (Game/Bedtime).
	  Bedtime.Start()   liga o convite do canto: um por dia, calmo, quando a pessoa chega em casa em paz depois de uns 25 minutos jogados hoje (quem sabe é o servidor)
	  Bedtime.Open()    a plaquinha do MENU, ou o VER do convite: a cena e o cartão; se agora não dá, uma linha diz por quê
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Book = require(Shared:WaitForChild("BedtimeBook"))
local Config = require(Shared:WaitForChild("Config"))
local Rules = require(Shared:WaitForChild("BedtimeRules"))
local BedtimeCard = require(script.Parent:WaitForChild("BedtimeCard"))
local BedtimeScene = require(script.Parent:WaitForChild("BedtimeScene"))
local Cutscenes = require(script.Parent:WaitForChild("Cutscenes"))
local HomeInside = require(script.Parent:WaitForChild("HomeInside"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local RateCard = require(script.Parent:WaitForChild("RateCard"))
local ScreenTurn = require(script.Parent:WaitForChild("ScreenTurn"))
local TomorrowCard = require(script.Parent:WaitForChild("TomorrowCard"))
local Wayfinder = require(script.Parent:WaitForChild("Wayfinder"))

local Bedtime = {}

local player = Players.LocalPlayer
local started, asking = false, false
local card: any = nil

local function plot(): number?
	local character = player.Character
	return tonumber(character and character:GetAttribute("Plot")) or tonumber(player:GetAttribute("Plot"))
end

-- a tela de agora, para o BedtimeRules.Why
local function screen(): { [string]: any }
	local now: { [string]: any } = table.clone(ScreenTurn.Busy() :: any)
	local character, home = player.Character, tonumber(player:GetAttribute("HomeIn"))
	now.Scene = Cutscenes.Busy() or BedtimeScene.Busy() or card ~= nil
	now.Hands = player:GetAttribute("HandsBusy") == true and player:GetAttribute("Treading") ~= true
	now.Jailed = character ~= nil and character:GetAttribute("Jailed") == true
	now.Raiding = home ~= nil and home ~= plot()
	return now
end

local function ask(what: string): any
	local ok, answer = pcall(function()
		return (ReplicatedStorage:WaitForChild("Remotes"):FindFirstChild("Bedtime") :: RemoteFunction):InvokeServer(what)
	end)
	return if ok then answer else nil
end

local function drop()
	if card then
		card.Drop()
		card = nil
	end
	local left = player:WaitForChild("PlayerGui"):FindFirstChild(BedtimeCard.Name) -- um cartão que falhou no meio não fica preso na tela
	if left then
		left:Destroy()
	end
end

function Bedtime.Open()
	local why = Rules.Why(screen())
	if why or asking then
		if why then
			PanelKit.Toast(why, "bad")
		end
		return
	end
	asking = true
	local index = plot()
	if index and player:GetAttribute("HomeIn") == nil then
		pcall(HomeInside.Prepare, index) -- o salão se monta escondido enquanto o servidor responde
	end
	local info = ask("Open")
	asking = false
	why = Rules.Why(screen()) -- (a resposta demora um pouco: pode ter começado uma perseguição)
	if why or type(info) ~= "table" or type(info.Lines) ~= "table" then
		PanelKit.Toast(why or "MENU_LATER", "bad")
		return
	end
	local function show(alone: boolean?)
		drop()
		card = BedtimeCard.Open(info, if alone then drop else BedtimeScene.Close, alone)
		if alone then
			task.spawn(function() -- sem a cena para vigiar, o cartão sai sozinho se começar uma perseguição
				local mine = card
				while card == mine do
					task.wait(0.25)
					local now = ScreenTurn.Busy()
					if card == mine and (now.Chased or now.Knocked or now.Alarm or now.Dead or now.Carrying) then
						drop()
					end
				end
			end)
		end
	end
	if not index or not BedtimeScene.Play(index, info.Size, { Card = show, Done = drop }) then
		show(true)
	end
end

---------------------------------------------------------------------
-- O convite
---------------------------------------------------------------------

-- a tela livre, e o respiro depois do último cartãozinho (o RateCard.Free não conta os do amanhã, que moram na mesma tela)
local function clearNow(): boolean
	return RateCard.Free(TomorrowCard.Name) and card == nil and not BedtimeScene.Busy()
end
local function free(): boolean
	return clearNow() and ScreenTurn.Rested() and not player:WaitForChild("PlayerGui"):FindFirstChild(TomorrowCard.Name)
end

function Bedtime.Start()
	if started or not Book.On then
		return
	end
	started = true
	local I = Book.Invite
	task.spawn(function()
		local calm, away, wait = 0, false, 0 -- (quem acabou de entrar no jogo já está em casa: não é uma chegada)
		while true do
			task.wait(I.Tick)
			local home = Wayfinder.Home(nil) ~= nil
			-- só na chegada: quem já estava em casa quando a hora bateu espera a próxima volta
			away = away or not home
			local clear = home and away and os.clock() >= wait and free()
			calm = if clear then calm + I.Tick else 0
			if calm >= I.Settle then
				calm, away = 0, false
				if ask("Ask") == true and free() then
					local ok, err = pcall(BedtimeCard.Ask, { Free = clearNow, Stay = I.Stay }, function()
						task.spawn(Bedtime.Open)
					end)
					if not ok then
						warn("[Bedtime] o convite falhou:", err)
					end
				end
				wait = os.clock() + Config.Tomorrow.Note.Apart
			end
		end
	end)
end

return Bedtime
