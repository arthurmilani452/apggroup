--[[
	RateCard (ModuleScript em StarterPlayer > StarterPlayerScripts)
	A NOTA RÁPIDA (Config.UI.Rate; as contas no Shared/RateRules): um cartãozinho com a cara do ladrãozinho, "TÁ GOSTANDO?" e 5 estrelas gordinhas,
	embaixo à direita (no celular, do lado do boneco), uma vez na vida, logo depois de uma entrega boa. Quem diz que é a hora é o servidor
	(Game/Feedback, no aviso da entrega); aqui ele espera a tela ficar livre, e sai na hora se começou perseguição, roubo, cena ou painel.
	Tocou: "VALEU!" e some. Até 3 estrelas sobra um botão, "O QUE FALTA?", que abre o painel da opinião com a nota já marcada. Ninguém tocou: some
	sozinho. A nota vai para o mesmo lugar da opinião, e não dá prêmio nenhum.
	  RateCard.Start(coluna)    - a coluna dos avisos: o cartão grande da entrega sai antes de ele entrar
	  RateCard.Delivered(data)  - chegou uma entrega (o aviso "Delivered"); true = ela é a hora da nota, e a oferta da loja fica para outra
	  RateCard.Show()           - mostra agora (a conferência usa)
	  RateCard.Close()
	  RateCard.Free(tela)       - dá para pôr um cartãozinho no canto agora? tela = o nome da de quem pergunta (o Tomorrow usa)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local RateRules = require(Shared:WaitForChild("RateRules"))
local FeedbackPanel = require(script.Parent:WaitForChild("FeedbackPanel"))
local Hud = require(script.Parent:WaitForChild("Hud"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local ScreenTurn = require(script.Parent:WaitForChild("ScreenTurn"))
local Skin = require(script.Parent:WaitForChild("Skin"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local RateCard = {}

local C = UI.Colors
local R = Config.UI.Rate
local NAME = "AvenidaRate" -- (as cenas de filme escondem as telas "Avenida...", e a oferta da loja espera esta sair)
local CARDS = { NAME, "AvenidaAmanha" }
local SOCKET, HOLE = Color3.fromRGB(26, 10, 52), 0.42 -- a estrela ainda apagada: um buraco escuro no papel, no formato dela

local player = Players.LocalPlayer
local remotes = ReplicatedStorage:WaitForChild("Remotes")
local column: Instance? = nil
local waiting = false
local open: { Gui: ScreenGui, Leave: () -> () }? = nil

local function tell(what: string, stars: number?)
	local remote = remotes:FindFirstChild("Rate")
	if remote then
		(remote :: RemoteEvent):FireServer(what, stars)
	end
end

-- a tela está livre? Nada de painel, tutorial, perseguição, malote, corrida ou cartão grande (ScreenTurn), nem de cena, da oferta da loja ou do cartão
-- da corrida, que no computador mora no mesmo canto. `mine` = a tela de quem pergunta: a nota e o cartão do amanhã moram no mesmo lugar, um por vez
local function free(mine: string): boolean
	local gui = player:WaitForChild("PlayerGui")
	for _, name in CARDS do
		if name ~= mine and gui:FindFirstChild(name) then
			return false
		end
	end
	local camera = Workspace.CurrentCamera
	if not ScreenTurn.Free(column) or camera and camera.CameraType == Enum.CameraType.Scriptable then
		return false
	end
	for _, child in gui:GetChildren() do
		if child:IsA("ScreenGui") and child.Enabled and string.sub(child.Name, 1, 5) == "Scene" then
			return false
		end
	end
	local offer, race = gui:FindFirstChild("AvenidaOffer"), gui:FindFirstChild("AvenidaRace")
	local signUp = race and race:FindFirstChild("Card")
	return not (offer and offer:FindFirstChild("Offer")) and not (signUp and signUp:IsA("GuiObject") and signUp.Visible)
end

RateCard.Free = free

function RateCard.Close()
	local old = open
	open = nil
	if old then
		old.Leave()
	end
end

function RateCard.Show()
	RateCard.Close()
	local screen = Hud.Screen()
	local spot = RateRules.Spot(screen)
	local star = spot.Star
	local rest, away = UDim2.fromOffset(spot.X, spot.Y), UDim2.fromOffset(spot.Out, spot.Y)
	local gui = UI.create("ScreenGui", {
		Name = NAME, ResetOnSpawn = false, IgnoreGuiInset = true, DisplayOrder = Config.UI.Panel.DisplayOrder - 1, ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Parent = player:WaitForChild("PlayerGui"),
	})
	local frame = UI.create("Frame", { Name = "Rate", Position = rest, Size = UDim2.fromOffset(spot.W / screen.Scale, spot.H / screen.Scale), BackgroundTransparency = 1, Active = true, Parent = gui })
	UI.autoScale(frame)
	local paper = UI.create("Frame", { Name = "Paper", Position = UDim2.fromOffset(0, R.Peek), Size = UDim2.new(1, 0, 1, -R.Peek), BackgroundColor3 = C.Purple, ZIndex = 2, Parent = frame }, { UI.corner(18), UI.border(C.Ink, 3) })
	Skin.When(function()
		if paper.Parent then
			paper.BackgroundTransparency = 1;
			(paper:FindFirstChildOfClass("UIStroke") :: UIStroke).Enabled = false
			Toy.Shadow(paper, 0.55, 7)
			Toy.Slice(paper, "Art", "cartela", { ZIndex = 2 }, 0.46, C.Purple)
		end
	end)
	-- quem pergunta é o ladrãozinho, com a cabeça para fora do papel: a cara muda com a nota
	local face = PanelKit.Sticker(frame, "Face", RateRules.Faces[4], UDim2.fromOffset(R.Face / 2 - 8, R.Face / 2 - 6), R.Face, 7, -6)
	local title = UI.label({
		Name = "Title", Position = UDim2.fromOffset(R.Face - 10, R.Peek + 7), Size = UDim2.new(1, -R.Face - 6, 0, R.Head - 8), Text = Locale.T("RATE_ASK"), Font = UI.TitleFont, TextColor3 = C.White, StrokeThickness = 3.5,
		ZIndex = 6, Parent = frame,
	})
	local row = UI.create("Frame", { Name = "Stars", Position = UDim2.fromOffset(R.Pad, R.Peek + R.Head), Size = UDim2.fromOffset(5 * star, star), BackgroundTransparency = 1, ZIndex = 5, Parent = frame })

	local ready = os.clock() + R.Arm
	local over = os.clock() + R.Stay
	local voted = 0
	local leaving = false
	local pictures: { ImageLabel } = {}

	local function leave()
		if leaving then
			return
		end
		leaving = true
		ScreenTurn.Left(NAME)
		if UI.lessMotion() then
			gui:Destroy()
			return
		end
		local out = TweenService:Create(frame, TweenInfo.new(R.Out, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Position = away })
		out.Completed:Once(function()
			gui:Destroy()
		end)
		out:Play()
	end
	open = { Gui = gui, Leave = leave }

	local function thank()
		if leaving then
			return
		end
		title.Text = Locale.T("RATE_THANKS")
		UI.pulse(title, 0.2)
		if voted > R.Low then
			over = os.clock() + R.Bye
			return
		end
		over = os.clock() + R.More
		row:Destroy()
		local button = UI.button({
			Name = "More", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, R.Peek + R.Head + 2), Size = UDim2.new(1, -4 * R.Pad, 0, star - 6), BackgroundColor3 = C.Action, ZIndex = 6, Parent = frame,
		}, Locale.T("RATE_MORE"), function()
			RateCard.Close()
			FeedbackPanel.Open(voted)
		end)
		UI.popIn(button)
	end

	local function vote(n: number)
		if voted > 0 or leaving or os.clock() < ready then
			return -- (o dedo que já estava ali não vota)
		end
		voted = n
		over = math.huge
		tell("Stars", n)
		face.Image = AssetIds[RateRules.Faces[n]] or ""
		UI.pulse(face, 0.22)
		for k = 1, n do -- acendem uma depois da outra
			task.delay((k - 1) * R.Pop, function()
				if pictures[k].Parent then
					pictures[k].ImageColor3, pictures[k].ImageTransparency = C.White, 0
					UI.pulse(pictures[k], 0.35)
				end
			end)
		end
		task.delay(R.Lit + n * R.Pop, thank)
	end

	for i = 1, 5 do
		local button = UI.bare({ Name = "Star" .. i, Position = UDim2.fromOffset((i - 1) * star, 0), Size = UDim2.fromOffset(star, star), ZIndex = 5, Parent = row }, if AssetIds.kit_i_estrela then "" else "★", function()
			vote(i)
		end)
		pictures[i] = UI.create("ImageLabel", {
			Name = "Picture", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.94, 0.94), Rotation = (i - 3) * 4, BackgroundTransparency = 1, Image = AssetIds.kit_i_estrela or "",
			ImageColor3 = SOCKET, ImageTransparency = HOLE, ScaleType = Enum.ScaleType.Fit, ZIndex = 6, Parent = button,
		})
	end

	if not UI.lessMotion() then -- entra deslizando pelo lado; as estrelas dão um pulinho em fila, uma vez só, para mostrar que se toca nelas
		frame.Position = away
		TweenService:Create(frame, TweenInfo.new(R.In, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Position = rest }):Play()
		for i, picture in pictures do
			task.delay(R.In + i * R.Pop * 1.6, function()
				if picture.Parent and voted == 0 then
					UI.pulse(picture, 0.3)
				end
			end)
		end
	end
	tell("Seen")

	task.spawn(function()
		while not leaving do
			task.wait(R.Tick)
			if leaving then
				return
			end
			if os.clock() >= over or not free(NAME) then
				if open and open.Gui == gui then
					RateCard.Close()
				else
					leave()
				end
				return
			end
			local now = RateRules.Spot(Hud.Screen()) -- virou o celular: vai para o lugar novo
			if now.X ~= spot.X or now.Y ~= spot.Y then
				spot, away = now, UDim2.fromOffset(now.Out, now.Y)
				frame.Position = UDim2.fromOffset(now.X, now.Y)
			end
		end
	end)
end

function RateCard.Delivered(data: any): boolean
	if type(data) ~= "table" or data.rate ~= true or waiting or open or not ScreenTurn.Rested(NAME) then
		return false -- (com o respiro: acabou de sair outro cartãozinho, e ela fica para a próxima entrega boa)
	end
	waiting = true
	task.spawn(function()
		local till, calm = os.clock() + R.Wait, 0
		while calm < R.Settle and os.clock() < till do
			task.wait(R.Tick)
			calm = if free(NAME) and ScreenTurn.Rested(NAME) then calm + R.Tick else 0
		end
		waiting = false
		if calm >= R.Settle then -- senão, fica para a próxima entrega boa
			RateCard.Show()
		end
	end)
	return true
end

function RateCard.Start(host: Instance?)
	column = host
end

return RateCard
