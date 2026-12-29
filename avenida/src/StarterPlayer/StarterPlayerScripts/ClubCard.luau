--[[
	ClubCard (ModuleScript em StarterPlayer > StarterPlayerScripts): os três cartõezinhos da comunidade (Shared/ClubLook), no canto da nota rápida:
	  "Club"  o convite: a caixa de presente com a patinha, o que vem nela e o botão ENTRAR, que abre a janela do Roblox (Club.Press);
	  "Fav"   o de favoritar o jogo: FAVORITAR abre a janela do Roblox. Sem prêmio também;
	  "Like"  o lembrete de curtir, com a mãozinha e o BELEZA!. Sem prêmio e sem pergunta: o jogo não vê quem curtiu, e vai igual para todo mundo.
	Quem diz que é a hora é o servidor (Game/Club, no aviso da entrega); aqui ele espera a tela ficar livre, como a nota rápida, e sai na hora se começou
	perseguição, roubo, cena ou painel. Fecha no X, no botão e num toque fora; ninguém tocou: some sozinho.
	  ClubCard.Delivered(data)  chegou uma entrega (o aviso "Delivered"); true = ela é a hora dele, e o bilhete do amanhã e a oferta da loja ficam para outra
	  ClubCard.Show(cartão)     mostra agora (a conferência usa)
	  ClubCard.Close()
	  ClubCard.Name             o nome da tela dele
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local ClubLook = require(Shared:WaitForChild("ClubLook"))
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local MenuRules = require(Shared:WaitForChild("MenuRules"))
local RateRules = require(Shared:WaitForChild("RateRules"))
local Rules = require(Shared:WaitForChild("ClubRules"))
local Club = require(script.Parent:WaitForChild("Club"))
local Hud = require(script.Parent:WaitForChild("Hud"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local RateCard = require(script.Parent:WaitForChild("RateCard"))
local ScreenTurn = require(script.Parent:WaitForChild("ScreenTurn"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local UISound = require(script.Parent:WaitForChild("UISound"))

local ClubCard = {}

ClubCard.Name = "AvenidaClube" -- (as cenas de filme escondem as telas "Avenida...", e os outros cartõezinhos e a oferta da loja esperam esta sair)

local C = UI.Colors
local U = ClubLook.Card
local NAME = ClubCard.Name
local LEFT = Enum.TextXAlignment.Left
local WORDS = { Club = { Title = "CLUB_ASK", Go = "CLUB_JOIN" }, Like = { Title = "LIKE_ASK", Go = "LIKE_OK", Say = "LIKE_SAY" }, Fav = { Title = "FAV_ASK", Go = "FAV_GO", Say = "FAV_SAY" } } :: { [string]: { Title: string, Go: string, Say: string? } }

local player = Players.LocalPlayer
local waiting = false
local open: { Leave: () -> () }? = nil

local function free(): boolean
	return RateCard.Free(NAME)
end

-- o convite é só para quem não é do grupo: com o Roblox calado, também não aparece
local function wanted(kind: string): boolean
	return kind ~= "Club" or (Club.Mine() == false and Club.View() ~= nil)
end

local function tell(what: string, kind: string?)
	task.spawn(pcall, function()
		(ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Club", 20) :: any):InvokeServer(what, kind)
	end)
end

-- a janela de favoritar é do Roblox (AvatarEditorService): serve para os itens e também para o lugar do jogo. Quem disse sim não vê mais o cartão
local asking = false
local function favorite()
	if asking or game.PlaceId == 0 then
		return
	end
	asking = true
	task.spawn(function()
		local ok = pcall(function()
			local service = game:GetService("AvatarEditorService")
			local answer: RBXScriptConnection
			answer = service.PromptSetFavoriteCompleted:Connect(function(result: Enum.AvatarPromptResult)
				answer:Disconnect()
				asking = false
				if result == Enum.AvatarPromptResult.Success then
					tell("Star")
				end
			end)
			service:PromptSetFavorite(game.PlaceId, Enum.AvatarItemType.Asset, true)
		end)
		if not ok then
			asking = false
		end
	end)
end

function ClubCard.Close()
	local old = open
	open = nil
	if old then
		old.Leave()
	end
end

-- o que está escrito em cada um, do lado do desenho
local function write(face: Frame, kind: string, x: number)
	local top, wide = U.Peek + 10, U.W - x - U.Pad
	local function text(name: string, words: string, y: number, w: number, h: number, props: { [string]: any })
		props.Name, props.Text, props.Position, props.Size, props.ZIndex, props.Parent = name, words, UDim2.fromOffset(x, y), UDim2.fromOffset(w, h), 6, face
		props.Font, props.TextXAlignment, props.StrokeThickness = UI.TitleFont, LEFT, props.StrokeThickness or 3.5
		return UI.label(props)
	end
	Toy.Title(face, Locale.T(WORDS[kind].Title), {
		Name = "Title", Position = UDim2.fromOffset(x, top), Size = UDim2.fromOffset(wide - U.Cross / 2, U.Head), TextXAlignment = LEFT, StrokeThickness = 4.5, ZIndex = 6,
	})
	local y = top + U.Head + 6
	local say = WORDS[kind].Say
	if say then
		text("Say", Locale.T(say), y - 3, wide, U.SayH, { TextColor3 = C.Paper, TextWrapped = true, TextYAlignment = Enum.TextYAlignment.Top, StrokeThickness = 3 })
		return
	end
	PanelKit.Sticker(face, "Cookie", "biscoito_ouro", UDim2.fromOffset(x + U.Chip / 2, y + U.Chip / 2 - 1), U.Chip + 4, 6, -8)
	local mid = y + (U.Chip - U.Letter) / 2 - 1
	text("Count", "x" .. Config.Club.Cookies, mid, 40, U.Letter, { TextColor3 = C.Action }).Position = UDim2.fromOffset(x + U.Chip + 1, mid)
	local from = x + U.Chip + 50
	text("Shops", Locale.T("CLUB_SHOPS", { p = Rules.Percent() }), mid, U.W - from - U.Pad, U.Letter, { TextColor3 = C.Gain }).Position = UDim2.fromOffset(from, mid)
end

function ClubCard.Show(kind: string)
	ClubCard.Close()
	local look = ClubLook.Looks[kind]
	local w, h = U.W, U.Peek + U.H
	local x, y, out, k = RateRules.Fit(Hud.Screen(), w, h)
	local gui = UI.create("ScreenGui", {
		Name = NAME, ResetOnSpawn = false, IgnoreGuiInset = true, DisplayOrder = Config.UI.Panel.DisplayOrder - 1, ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Parent = player:WaitForChild("PlayerGui"),
	})
	local frame = UI.create("Frame", { Name = kind, Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(w * k, h * k), BackgroundTransparency = 1, Active = true, Parent = gui }) -- (o toque no papel não passa para o mundo)
	UI.autoScale(frame)
	local small = UI.create("UIScale", { Scale = k })
	local face = UI.create("Frame", { Name = "Face", Size = UDim2.fromOffset(w, h), BackgroundTransparency = 1, Parent = frame }, { small })
	local paper = Toy.Card(face, { Name = "Paper", Position = UDim2.fromOffset(0, U.Peek), Size = UDim2.fromOffset(w, U.H), ZIndex = 2 }, look.Tone)
	Toy.Dots(paper, 60)

	local born = os.clock()
	local leaving = false
	local hooks: { RBXScriptConnection } = {}
	local function leave()
		if leaving then
			return
		end
		leaving = true
		for _, hook in hooks do
			hook:Disconnect()
		end
		ScreenTurn.Left(NAME)
		if UI.lessMotion() then
			gui:Destroy()
			return
		end
		local away = TweenService:Create(frame, TweenInfo.new(U.Out, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Position = UDim2.fromOffset(out, y) })
		away.Completed:Once(function()
			gui:Destroy()
		end)
		away:Play()
	end
	local mine = { Leave = leave }
	open = mine
	local function close()
		if open == mine then
			ClubCard.Close()
		else
			leave()
		end
	end
	local function ready(): boolean -- (o dedo que já estava ali não aperta nada, e quem está saindo já não vale)
		return not leaving and os.clock() - born >= U.Arm
	end

	local art = UI.create("ImageLabel", {
		Name = "Art", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(U.Pad + U.Art / 2 - 15, U.Peek + U.H / 2 - 14), Size = UDim2.fromOffset(U.Art, U.Art), Rotation = -5, BackgroundTransparency = 1,
		Image = MenuRules.Picture(look.Icons), ScaleType = Enum.ScaleType.Fit, ZIndex = 7, Parent = face,
	})
	local left = U.Pad + U.Art - 14
	write(face, kind, left)
	UI.button({
		Name = "Go", AnchorPoint = Vector2.new(1, 1), Position = UDim2.new(1, -U.Pad, 1, -14), Size = UDim2.fromOffset(w - left - U.Pad, U.ButtonH), BackgroundColor3 = if kind == "Club" then C.Buy else C.Action, ZIndex = 7, Parent = face,
	}, Locale.T(WORDS[kind].Go), function()
		if ready() then
			close()
			if kind == "Club" then
				Club.Press()
			elseif kind == "Fav" then
				favorite()
			end
		end
	end)
	UI.cross({ Name = "Cross", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(1, -8, 0, U.Peek + 8), Size = UDim2.fromOffset(U.Cross, U.Cross), ZIndex = 9, Parent = face }, function()
		if ready() then
			UISound.Play("UiClose")
			close()
		end
	end)
	-- um toque fora também fecha: no mundo, e não num botão nem no dedo que anda (o TouchTapInWorld só conta o toque curto)
	local function outside(taken: boolean)
		if not taken and not leaving and os.clock() - born >= U.Read then
			close()
		end
	end
	table.insert(hooks, UserInputService.TouchTapInWorld:Connect(function(_, taken)
		outside(taken)
	end))
	table.insert(hooks, UserInputService.InputBegan:Connect(function(input, taken)
		if input.UserInputType == Enum.UserInputType.MouseButton1 then
			outside(taken)
		end
	end))

	if not UI.lessMotion() then -- entra deslizando pelo lado, e o desenho dá um pulinho
		frame.Position = UDim2.fromOffset(out, y)
		TweenService:Create(frame, TweenInfo.new(U.In, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Position = UDim2.fromOffset(x, y) }):Play()
		task.delay(U.In, function()
			if art.Parent and not leaving then
				UI.pulse(art, 0.16)
			end
		end)
	end
	UISound.Play("UiOpen")
	tell("Seen", kind)

	task.spawn(function()
		while not leaving do
			task.wait(U.Tick)
			if leaving or not gui.Parent then
				return
			elseif os.clock() - born >= U.Stay or not free() then
				close()
				return
			end
			local nx, ny, no, nk = RateRules.Fit(Hud.Screen(), w, h) -- virou o celular: vai para o lugar novo
			if nx ~= x or ny ~= y then
				x, y, out, small.Scale = nx, ny, no, nk
				frame.Position, frame.Size = UDim2.fromOffset(x, y), UDim2.fromOffset(w * nk, h * nk)
			end
		end
	end)
end

function ClubCard.Delivered(data: any): boolean
	local kind = if type(data) == "table" then data.club else nil
	if type(kind) ~= "string" or not WORDS[kind] or waiting or open or not wanted(kind) or not ScreenTurn.Rested(NAME) then
		return false -- (com o respiro: acabou de sair outro cartãozinho, e ele fica para a próxima entrega boa)
	end
	waiting = true
	task.spawn(function()
		local till, calm = os.clock() + U.Wait, 0
		while calm < U.Settle and os.clock() < till do
			task.wait(U.Tick)
			calm = if free() and ScreenTurn.Rested(NAME) then calm + U.Tick else 0
		end
		waiting = false
		if calm >= U.Settle and wanted(kind) then -- senão, fica para a próxima entrega boa
			ClubCard.Show(kind)
		end
	end)
	return true
end

return ClubCard
