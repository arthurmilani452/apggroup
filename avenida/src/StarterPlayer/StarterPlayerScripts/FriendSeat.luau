--[[
	FriendSeat (ModuleScript em StarterPlayer > StarterPlayerScripts): o lugar do AMIGO, do lado do dinheiro (Hud.Beside). Sozinho: os dois ladrõezinhos com o
	"+" e CHAMAR. Com amigo do Roblox no servidor: a foto do último que chegou e o quanto a pessoa ganha a mais nas lojas. Tocou: a telinha do convite
	(FriendPanel). Chegou um amigo: a foto dele entra voando e senta no lugar. Só existe depois da lição. Quem decide tudo é o servidor (Game/Friends): os
	amigos vêm no State; os biscoitos do amigo novo, no Event "FriendGift".
	  FriendSeat.Start({ Host, Order, State, Gallery })  Host = a coluna dos avisos; Order() = o próximo lugar nela; State = o último que chegou; Gallery() abre
	                                                     os visuais do cachorro, onde os biscoitos se gastam
	  FriendSeat.Update(snapshot)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SocialService = game:GetService("SocialService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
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

local C = UI.Colors
local F = Config.UI.Hud.Friend
local H = Config.Friends.Hello
local TICK = 0.25 -- (s) entre as voltas do relógio
local ASK = 30 -- (s) o Roblox não respondeu se a pessoa pode convidar: pergunta de novo daqui a tanto
local CONFETTI = 45

local player = Players.LocalPlayer
local side = if UserInputService.TouchEnabled then F.Touch else F.Icon -- a figurinha e a foto
local options: any = nil
local ids: { number } = {} -- os amigos que estão aqui, na ordem em que chegaram
local waiting: { number } = {} -- os que chegaram e ainda não entraram na tela
local landing: number? = nil -- o que está voando
local notices: { any } = {}
local grown = false
local can: boolean? = nil
local seat: TextButton? = nil
local caption: TextLabel? = nil
local icon: GuiObject? = nil
local photo: GuiObject? = nil
local face: number? = nil
local shown = false
local waveAt = 0

local function build(slot: Instance)
	local button, text = UI.bare({ Name = "Friend", AnchorPoint = Vector2.new(0, 0.5), Size = UDim2.new(0, F.W, 1, 0), Visible = false, ZIndex = 3, Parent = slot }, "", FriendPanel.Open)
	local high = side + F.Name - F.Over
	icon = UI.icon({ Name = "Icon", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0.5, 0, 0.5, (side - high) / 2), Size = UDim2.fromOffset(side, side), ZIndex = 3, Parent = button }, AssetIds.amigo_mais, "+")
	text.AnchorPoint, text.Position, text.Size, text.ZIndex = Vector2.new(0.5, 0.5), UDim2.new(0.5, 0, 0.5, (high - F.Name) / 2), UDim2.new(1, 8, 0, F.Name), 6;
	(text:FindFirstChildOfClass("UIStroke") :: UIStroke).Thickness = 3.5
	seat, caption = button, text
end

local function paint()
	local button, text, sticker = seat, caption, icon
	if not (button and text and sticker) then
		return
	end
	local here = {}
	for _, id in ids do
		if id ~= landing and not table.find(waiting, id) then
			table.insert(here, id)
		end
	end
	local view = Rules.Seat({ Ids = here, Can = can, Grown = grown })
	if shown ~= (view ~= nil) then
		shown = view ~= nil
		Hud.Beside(if view then button else nil) -- quem o mostra e o esconde é o Hud: com a barra da esteira ele não cabe
		if view then
			UI.popIn(button)
		end
	end
	if not view then
		return
	end
	if view.Face ~= face or not (photo or sticker.Visible) then
		face = view.Face
		if photo then
			photo:Destroy()
			photo = nil
		end
		sticker.Visible = face == nil
		if face then
			photo = FriendPanel.Wheel(button, "Photo", sticker.Position, side - 2, 3, face)
		end
	end
	text.Text = if view.Percent > 0 then "+" .. view.Percent .. "%" else Locale.T("FRIEND_SEAT")
	text.TextColor3 = if view.Percent > 0 then C.Gain else C.White
end

-- a foto sai da direita, sobe numa curva e senta no lugar: por fora ela anda de lado; por dentro, sobe e desce
local function fly(id: number, done: () -> ())
	local gui = options.Host:FindFirstAncestorOfClass("ScreenGui")
	local target = seat :: TextButton
	if not gui or not target.Visible or target.AbsoluteSize.X < 1 or UI.lessMotion() then
		done()
		return
	end
	local area, k = UI.area(gui), UI.currentScale()
	local to = target.AbsolutePosition - gui.AbsolutePosition + target.AbsoluteSize * Vector2.new(0.5, 0.4)
	local from = Vector2.new(area.X * H.From[1], area.Y * H.From[2])
	local mover = UI.create("Frame", { Name = "FriendHello", Position = UDim2.fromOffset(from.X, 0), Size = UDim2.fromOffset(0, 0), BackgroundTransparency = 1, ZIndex = 30, Parent = gui })
	local wheel = FriendPanel.Wheel(mover, "Photo", UDim2.fromOffset(0, from.Y), H.Size * k, 30, id)
	local size = UI.create("UIScale", { Parent = wheel })
	local high = math.min(from.Y, to.Y) - area.Y * H.Rise
	TweenService:Create(mover, TweenInfo.new(H.Time, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut), { Position = UDim2.fromOffset(to.X, 0) }):Play()
	TweenService:Create(size, TweenInfo.new(H.Time, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Scale = side / H.Size }):Play()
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
		paint()
		if photo then
			UI.pulse(photo, 0.35)
		end
		if caption then
			UI.pulse(caption, 0.5)
		end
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
	-- sozinho, de vez em quando a figurinha acena
	local sticker = icon
	if sticker and sticker.Visible and os.clock() >= waveAt then
		waveAt = os.clock() + H.Wave
		if not UI.lessMotion() then
			sticker.Rotation = 0
			TweenService:Create(sticker, TweenInfo.new(0.12, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, 3, true), { Rotation = 9 }):Play()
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

-- o prêmio do amigo novo costuma chegar na entrada, antes de este lugar existir: o ClientMain o entrega aqui, e ele espera na fila
function FriendSeat.Gift(data: any)
	if type(data) == "table" then
		table.insert(notices, data)
	end
end

function FriendSeat.Start(given: any)
	local slot = Hud.Slot()
	if not (Config.Friends.On and slot) then
		return
	end
	options = given
	waveAt = os.clock() + H.Wave
	build(slot)
	FriendSeat.Update(options.State)
	local remotes = ReplicatedStorage:WaitForChild("Remotes")
	remotes:WaitForChild("State").OnClientEvent:Connect(FriendSeat.Update)
	task.spawn(function() -- algumas contas não podem convidar: para elas, sozinhas, o lugar nem aparece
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
