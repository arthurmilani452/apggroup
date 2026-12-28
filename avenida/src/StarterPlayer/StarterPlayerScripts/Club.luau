--[[
	Club (ModuleScript em StarterPlayer > StarterPlayerScripts): a COMUNIDADE (o grupo do Roblox do estúdio, Config.Club) na tela de quem joga. A tela olha
	primeiro se a pessoa é do grupo e conta ao servidor; ele só pergunta ao Roblox depois disso (o porquê está no alto do Game/Club). O botão ENTRAR abre a
	janela do próprio Roblox; quem confere, paga e soma o bônus é o servidor. Fechou a janela, ou a conta não pode entrar em grupos: nada a dizer, e nada
	insiste. Quem desenha é a ClubStrip (a faixa da janela PRESENTES) e o ClubCard (os dois cartõezinhos).
	  Club.Start({ Host })         começa a olhar; Host = a coluna dos avisos (o confete da festa sai na tela dela)
	  Club.SetSnapshot(snapshot)   guarda State.Club ({ Member, Paid }; só existe depois do tutorial)
	  Club.Mine()                  a pessoa é do grupo? true, false ou nil (o Roblox ainda não respondeu)
	  Club.View()                  o que a faixa mostra: { Look = "Join" | "Take" | "Got", Prize = os biscoitos ainda são para ela? }, ou nil = sem faixa
	  Club.Press()                 o botão da faixa e o do convite: ENTRAR ou PEGAR
	  Club.Changed                 função que a tela aberta põe aqui: o que o View diz mudou
]]

local GroupService = game:GetService("GroupService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Rules = require(Shared:WaitForChild("ClubRules"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local UISound = require(script.Parent:WaitForChild("UISound"))

local Club = {}

export type View = { Look: string, Prize: boolean }

Club.Changed = nil :: (() -> ())?

local G = Config.Club
local TICK = 0.5 -- (s) entre as olhadas de quem espera o primeiro State
local ASK = 30 -- (s) o Roblox não respondeu à tela: pergunta de novo daqui a tanto
local TELLS = 3 -- quantas vezes a tela conta ao servidor que a pessoa é do grupo, se ele não conseguir confirmar
local CONFETTI = 45

local player = Players.LocalPlayer
local options: any = nil
local latest: any = nil -- o último State
local club: any = nil -- State.Club
local mine: boolean? = nil
local busy = false -- a janela do Roblox aberta, ou o pedido no ar

local function changed()
	if Club.Changed then
		Club.Changed()
	end
end

-- fala com o servidor; um erro de rede vale como "não respondeu"
local function call(...: any): (any, any)
	local remote = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Club", 20) :: any
	local args = table.pack(...)
	local ok, got, more = pcall(function()
		return remote:InvokeServer(table.unpack(args, 1, args.n))
	end)
	if not ok then
		return nil, nil
	end
	return got, more
end

function Club.Mine(): boolean?
	return mine
end

function Club.View(): View?
	local look = Rules.Strip(club, mine)
	return if look then { Look = look, Prize = club.Paid ~= true } else nil
end

-- o prêmio: o servidor confere na hora. Não confirmou: um aviso calmo, e na próxima visita ele está na faixa
local function take(joined: boolean)
	local ok, got = call("Take", joined)
	if ok ~= true or type(got) ~= "table" then
		PanelKit.Toast("CLUB_LATER", "info")
		return
	end
	club = { Member = true, Paid = true } -- o State confirma logo depois
	changed()
	local cookies = tonumber(got.cookies) or 0
	PanelKit.Toast(if cookies > 0 then "CLUB_THANKS" else "CLUB_BACK", "good", { n = cookies, p = Rules.Percent() })
	UISound.Play("UiBuy")
	local gui = options and options.Host:FindFirstAncestorOfClass("ScreenGui")
	if gui then
		Juice.Confetti(gui, CONFETTI)
	end
end

local function join()
	local ok, status = pcall(function()
		return GroupService:PromptJoinAsync(G.Group)
	end)
	if not ok then
		warn("[Club] a janela do grupo falhou:", status)
		PanelKit.Toast("STORE_FAILED", "info")
	elseif status == Enum.GroupMembershipStatus.Joined or status == Enum.GroupMembershipStatus.AlreadyMember then
		mine = true
		changed()
		take(status == Enum.GroupMembershipStatus.Joined)
	elseif status == Enum.GroupMembershipStatus.JoinRequestPending then
		PanelKit.Toast("CLUB_ASKED", "info")
	end
end

function Club.Press()
	local view = Club.View()
	if busy or not view or view.Look == "Got" then
		return
	end
	busy = true
	task.spawn(function()
		local ok, err = pcall(function()
			if view.Look == "Take" then
				take(false)
			else
				join()
			end
		end)
		busy = false
		if not ok then
			warn("[Club]", err)
		end
	end)
end

-- a tela olha uma vez por visita. O servidor só fica sabendo depois do primeiro State: antes dele o save ainda não chegou lá
local function look()
	while latest == nil do
		task.wait(TICK)
	end
	while mine == nil do
		local ok, is = pcall(function()
			return player:IsInGroupAsync(G.Group)
		end)
		if ok and mine == nil then -- (entrou pela janela enquanto isso: já se sabe)
			mine = is == true
		elseif not ok then
			task.wait(ASK)
		end
	end
	changed()
	if not mine then
		call("Out")
		return
	end
	for turn = 1, TELLS do
		if call("Member") == true or turn == TELLS then
			return
		end
		task.wait(G.Again + 1)
	end
end

function Club.SetSnapshot(snapshot: any)
	if type(snapshot) == "table" then
		local before = Club.View()
		latest, club = snapshot, snapshot.Club
		local now = Club.View()
		if (before and before.Look) ~= (now and now.Look) or (before and before.Prize) ~= (now and now.Prize) then
			changed()
		end
	end
end

function Club.Start(given: any)
	if options or not G.On then
		return
	end
	options = given
	task.spawn(look)
end

return Club
