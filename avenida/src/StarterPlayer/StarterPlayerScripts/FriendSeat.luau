--[[
	FriendSeat (ModuleScript em StarterPlayer > StarterPlayerScripts): o AMIGO na tela. O lugar dele é o ladrilho AMIGOS do MENU, que abre a telinha do
	convite (FriendPanel) e, com amigo do Roblox no servidor, mostra numa plaquinha o quanto a pessoa ganha a mais nas lojas. Chegou um amigo: a foto dele
	entra voando e some dentro do botão do MENU, com um aviso. Só existe depois da lição. Quem decide tudo é o servidor (Game/Friends): os amigos vêm no
	State; os biscoitos do amigo novo, no Event "FriendGift".
	  FriendSeat.Start({ Host, Order, State, Gallery, Tag })  Host = a coluna dos avisos; Order() = o próximo lugar nela; State = o último que chegou;
	                                                          Gallery() abre os visuais do cachorro, onde os biscoitos se gastam; Tag(texto ou nil)
	                                                          escreve na plaquinha do ladrilho
	  FriendSeat.Update(snapshot)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SocialService = game:GetService("SocialService")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local NatalScreenRules = require(Shared:WaitForChild("NatalScreenRules"))
local Rules = require(Shared:WaitForChild("FriendRules"))
local FriendPanel = require(script.Parent:WaitForChild("FriendPanel"))
local Hud = require(script.Parent:WaitForChild("Hud"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local MissionBoard = require(script.Parent:WaitForChild("MissionBoard"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local ScreenTurn = require(script.Parent:WaitForChild("ScreenTurn"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local UISound = require(script.Parent:WaitForChild("UISound"))

local FriendSeat = {}

local H = Config.Friends.Hello
local TICK = 0.25 -- (s) entre as voltas do relógio
local ASK = 30 -- (s) o Roblox não respondeu se a pessoa pode convidar: pergunta de novo daqui a tanto
local CONFETTI = 45

local player = Players.LocalPlayer
local options: any = nil
local ids: { number } = {} -- os amigos que estão aqui, na ordem em que chegaram
local waiting: { number } = {} -- os que chegaram e ainda não entraram na tela
local landing: number? = nil -- o que está voando
local notices: { any } = {}
local grown = false
local can: boolean? = nil

-- o ladrilho: sem amigo aqui e sem poder convidar, ele nem aparece
local function paint()
	local view = Rules.Seat({ Ids = ids, Can = can, Grown = grown })
	Hud.On.Friends = if view then FriendPanel.Open else nil
	options.Tag(if view and view.Percent > 0 then "+" .. view.Percent .. "%" else nil)
end

-- a foto sai da direita, sobe numa curva e cai dentro do MENU: por fora ela anda de lado; por dentro, sobe e desce
local function fly(id: number, done: () -> ())
	local gui = options.Host:FindFirstAncestorOfClass("ScreenGui")
	local place, box = Hud.MenuRect()
	if not (gui and place and box) or UI.lessMotion() then
		done()
		return
	end
	local area, k = UI.area(gui), UI.currentScale()
	local to = place - gui.AbsolutePosition + box * Vector2.new(0.5, 0.4)
	local from = Vector2.new(area.X * H.From[1], area.Y * H.From[2])
	local mover = UI.create("Frame", { Name = "FriendHello", Position = UDim2.fromOffset(from.X, 0), Size = UDim2.fromOffset(0, 0), BackgroundTransparency = 1, ZIndex = 30, Parent = gui })
	local wheel = FriendPanel.Wheel(mover, "Photo", UDim2.fromOffset(0, from.Y), H.Size * k, 30, id)
	local size = UI.create("UIScale", { Parent = wheel })
	local high = math.min(from.Y, to.Y) - area.Y * H.Rise
	TweenService:Create(mover, TweenInfo.new(H.Time, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut), { Position = UDim2.fromOffset(to.X, 0) }):Play()
	TweenService:Create(size, TweenInfo.new(H.Time, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Scale = H.End }):Play()
	TweenService:Create(wheel, TweenInfo.new(H.Time * 0.42, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Position = UDim2.fromOffset(0, high), Rotation = -14 }):Play()
	task.delay(H.Time * 0.42, function()
		TweenService:Create(wheel, TweenInfo.new(H.Time * 0.58, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Position = UDim2.fromOffset(0, to.Y), Rotation = 0 }):Play()
	end)
	task.delay(H.Time, function()
		mover:Destroy()
		done()
	end)
end

local function hello(id: number)
	landing = id
	fly(id, function()
		landing = nil
		if not table.find(ids, id) then
			return -- saiu no meio do voo
		end
		Hud.Hop()
		UISound.Play("UiEquip")
		local friend = Players:GetPlayerByUserId(id)
		if friend then
			local counts = (table.find(ids, id) or 1) <= Config.Friends.Max
			PanelKit.Toast(if counts then "FRIEND_HERE" else "FRIEND_HERE_FULL", "good", { name = friend.DisplayName, p = Rules.Percent(1) })
		end
	end)
end

local function notice(data: any)
	local named = type(data.name) == "string" and data.name ~= ""
	MissionBoard.Notice(options.Host, options.Order(), {
		Icon = "amigo_mais", Title = Locale.T("FRIEND_GIFT"),
		Text = Locale.T(if not named then "FRIEND_GIFT_ANY" elseif data.host == true then "FRIEND_GIFT_HOST" else "FRIEND_GIFT_NEW", { name = data.name }),
		Items = NatalScreenRules.Items({ { kind = "Cookie", amount = data.cookies } }), Press = options.Gallery,
	})
	UISound.Play("UiBuy")
	local gui = options.Host:FindFirstAncestorOfClass("ScreenGui")
	if gui then
		Juice.Confetti(gui, CONFETTI)
	end
end

local function tick()
	if grown and landing == nil and (#waiting > 0 or #notices > 0) and ScreenTurn.Free(options.Host) then
		if #waiting > 0 then
			local id = table.remove(waiting, 1) :: number
			hello(id)
		else
			notice(table.remove(notices, 1))
		end
	end
end

function FriendSeat.Update(snapshot: any)
	if type(snapshot) ~= "table" then
		return
	end
	local got = if type(snapshot.Friends) == "table" and type(snapshot.Friends.Ids) == "table" then snapshot.Friends.Ids else {}
	for _, id in got do
		if not table.find(ids, id) then
			table.insert(waiting, id)
		end
	end
	for i = #waiting, 1, -1 do
		if not table.find(got, waiting[i]) then
			table.remove(waiting, i)
		end
	end
	ids = table.clone(got)
	grown = (tonumber(snapshot.Tutorial) or 0) > Config.Tutorial.Steps
	paint()
	FriendPanel.Update(ids, can)
end

-- o prêmio do amigo novo costuma chegar na entrada, antes de tudo aqui começar: o ClientMain o entrega aqui, e ele espera na fila
function FriendSeat.Gift(data: any)
	if type(data) == "table" then
		table.insert(notices, data)
	end
end

function FriendSeat.Start(given: any)
	if not Config.Friends.On then
		return
	end
	options = given
	FriendSeat.Update(options.State)
	local remotes = ReplicatedStorage:WaitForChild("Remotes")
	remotes:WaitForChild("State").OnClientEvent:Connect(FriendSeat.Update)
	task.spawn(function() -- algumas contas não podem convidar: para elas, sozinhas, o ladrilho nem aparece
		while true do
			local ok, allowed = pcall(function()
				return SocialService:CanSendGameInviteAsync(player)
			end)
			if ok then
				can = allowed == true
				paint()
				FriendPanel.Update(ids, can)
				return
			end
			task.wait(ASK)
		end
	end)
	task.spawn(function()
		while true do
			local ok, problem = pcall(tick)
			if not ok then
				warn("[FriendSeat]", problem)
			end
			task.wait(TICK)
		end
	end)
end

return FriendSeat
