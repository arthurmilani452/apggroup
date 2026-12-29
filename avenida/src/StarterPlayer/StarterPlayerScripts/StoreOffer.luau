--[[
	StoreOffer (ModuleScript em StarterPlayer > StarterPlayerScripts)
	O cartão pequeno do lado, um por vez (à direita; no celular deitado, à esquerda):
	  • a oferta na hora certa (Shared/OfferRules): depois de uma entrega boa, na esteira e parado na própria base. Diz o que dá, por quanto
	    tempo e o preço em Robux; fecha no X, some sozinha e tem "não mostrar mais hoje". Sem relógio de promoção, sem tapar o meio da tela;
	  • o "Provando": a dança, a fantasia ou o rastro no próprio boneco, por Config.Store.Try segundos, só nesta tela.
	Começou perseguição, pegou o malote, abriu painel ou entrou uma cena: o cartão sai na hora. Nunca fica em cima nem embaixo de uma festa ou de um prêmio
	(ScreenTurn.Prize): espera acabar e, se já estava aberto, sai da frente, porque o X tem de estar sempre livre. Se acabou de sair outro cartãozinho (o
	bilhete ou a mala do amanhã, a nota rápida), a oferta espera o respiro (ScreenTurn.Rested).
	  StoreOffer.Start()            - liga (chamar uma vez)
	  StoreOffer.Update(snapshot)   - recebe o State: o que foi comprado sai da frente
	  StoreOffer.Delivered(amount)  - o malote chegou na base com esse valor
	  StoreOffer.Try(chave)         - prova no próprio boneco, com o cartão do preço
	  StoreOffer.Show(chave)        - mostra a oferta dessa chave agora (a conferência usa)
	  StoreOffer.Close()
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextService = game:GetService("TextService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local OfferRules = require(Shared:WaitForChild("OfferRules"))
local Doll = require(script.Parent:WaitForChild("Doll"))
local Hud = require(script.Parent:WaitForChild("Hud"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local ScreenTurn = require(script.Parent:WaitForChild("ScreenTurn"))
local StoreFX = require(script.Parent:WaitForChild("StoreFX"))
local StorePanel = require(script.Parent:WaitForChild("StorePanel"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local StoreOffer = {}

local player = Players.LocalPlayer
local C = UI.Colors
local L = Config.UI.Offer
local S = Config.Store
local O = S.Offer
local TICK = 0.5
local LOOK = 0.1 -- com o cartão aberto olha mais vezes (s): a festa que chega não fica por cima dele
local REST = 1 -- s desde a última olhada que viu festa ou prêmio (ela é a cada TICK): quem está na fila (o álbum, a missão, o baú) passa na frente
local AFTER = 5 -- a oferta da entrega espera o cartão da entrega sair
local ARM = 0.7 -- (s) o dedo que já estava ali não compra: o botão do preço só vale depois que o cartão chegou

local NAME = "AvenidaOffer"

type Card = { Key: string, Frame: Frame, Trying: boolean, Away: UDim2, Stop: (() -> ())? }

local gui: ScreenGui? = nil
local card: Card? = nil
local memory = OfferRules.New(os.clock())
local due: { Moment: string, At: number }? = nil -- a hora que já veio e espera a calma
local treadFor, homeFor = 0, 0
local prizeAt = -REST -- quando se viu a última festa ou prêmio na tela
local plotIndex: number? = nil

local function busy(): { [string]: any }
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local camera = Workspace.CurrentCamera
	local step = player:GetAttribute("Tutorial")
	local screens = player:WaitForChild("PlayerGui")
	local function on(name: string): boolean
		local value = character and character:GetAttribute(name)
		return value ~= nil and value ~= false and value ~= 0
	end
	return {
		Chased = player:GetAttribute("Chased") == true, Carrying = on("Carrying"), Knocked = on("Knocked"), Hidden = on("Hidden"),
		Scene = camera ~= nil and camera.CameraType == Enum.CameraType.Scriptable or on("Hacking"),
		Panel = PanelKit.IsOpen() or screens:FindFirstChild("AvenidaRate") ~= nil or screens:FindFirstChild("AvenidaAmanha") ~= nil or screens:FindFirstChild("AvenidaClube") ~= nil, -- (a nota rápida, o amanhã e a comunidade: um cartão por vez)
		Tutorial = type(step) ~= "number" or step <= Config.Tutorial.Steps, -- ainda sem o atributo: carregando
		Prize = ScreenTurn.Prize(),
		Dead = not humanoid or humanoid.Health <= 0,
	}
end

---------------------------------------------------------------------
-- O cartão
---------------------------------------------------------------------
-- onde ele para e por onde entra e sai
local function spot(height: number): (UDim2, UDim2)
	local x, y, out = OfferRules.Spot(Hud.Screen(), height)
	return UDim2.fromOffset(x, y), UDim2.fromOffset(out, y)
end

function StoreOffer.Close()
	local old = card
	if not old then
		return
	end
	card = nil
	ScreenTurn.Left(NAME)
	if old.Stop then
		old.Stop()
	end
	local frame = old.Frame
	if UI.lessMotion() then
		frame:Destroy()
	else
		local out = TweenService:Create(frame, TweenInfo.new(0.22, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Position = old.Away })
		out.Completed:Once(function()
			frame:Destroy()
		end)
		out:Play()
	end
end

local ICONS = { Money = "malote", Money4 = "malote", Train = "esteira", Train4 = "esteira", Turbo = "tenis", Party = "festa" }

-- monta o cartão; `trying`: a prova (com a barrinha do tempo), em vez da oferta
local function build(key: string, trying: string?): Card?
	local screen = gui
	if not screen then
		return nil
	end
	StoreOffer.Close()
	local height = if trying then L.TryH else L.H
	local rest, away = spot(height)
	local frame = UI.create("Frame", { Name = "Offer", AnchorPoint = Vector2.new(1, 0.5), Position = rest, Size = UDim2.fromOffset(L.W, height), BackgroundTransparency = 1, Active = true, Parent = screen })
	UI.autoScale(frame)
	local paper = Toy.Card(frame, { Name = "Paper", Size = UDim2.fromScale(1, 1), ZIndex = 2 }, Config.UI.Store.Tones[key] or "Evento")
	Toy.Rays(paper, 0.16)
	Toy.Dots(paper, 76)
	local function text(name: string, words: string, x: number, y: number, h: number, props: { [string]: any }): TextLabel
		props.Name, props.Text, props.Position, props.Size, props.ZIndex, props.Parent = name, words, UDim2.fromOffset(x, y), UDim2.new(1, -x - (props.Right or 14), 0, h), 6, frame
		props.Right = nil
		props.TextXAlignment = props.TextXAlignment or Enum.TextXAlignment.Left
		props.StrokeThickness = props.StrokeThickness or 3
		return UI.label(props)
	end
	-- a chamada: uma tarja torta na beirada de cima, da largura do texto
	local function call(words: string)
		local size = L.CallH * 0.66
		local wide = math.min(L.W - L.Close / 2 - 6, TextService:GetTextSize(words, size, UI.TitleFont, Vector2.new(4000, 200)).X + 34)
		local say = UI.label({
			Name = "Say", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.fromOffset(-10, 4), Size = UDim2.fromOffset(wide, L.CallH), Rotation = -2, BackgroundColor3 = C.Ink, BackgroundTransparency = 0, Text = words, Font = UI.TitleFont,
			TextScaled = false, TextSize = size, TextColor3 = C.Action, StrokeThickness = 0, ZIndex = 7, Parent = frame,
		})
		UI.corner(10).Parent = say
	end
	local item = S.Items[key]
	local left = 14
	if not trying then -- o desenho, passando da quina
		local pic = UI.create("Frame", { Name = "Picture", Position = UDim2.fromOffset(-16, 28), Size = UDim2.fromOffset(L.Pic + 8, L.Pic + 12), BackgroundTransparency = 1, ZIndex = 5, Parent = frame })
		local look: Doll.Look? = nil
		if key == "Kit" then
			look = { Costume = item.Gives[1], Clip = "Dance_" .. item.Gives[3] }
		elseif key == "Vip" then
			look = { Clip = "VipPose" }
		elseif S.Groups[key] then
			look = StorePanel.LookOf(S.Groups[key][1])
		end
		if not look or not Doll.New(pic, look) then
			PanelKit.Sticker(pic, "Icon", ICONS[key] or "presente", UDim2.fromScale(0.5, 0.5), L.Pic, 6, -6)
		end
		left = L.Pic - 4
	end
	local shown: string = trying or key
	local ready = os.clock() + ARM
	local buy: TextButton, price: TextLabel
	local function priceNow(): string
		return if S.Groups[key] then Locale.T("STORE_LOOK") else StorePanel.Price(key)
	end
	if trying then
		call(UI.upper(Locale.T("STORE_TRYING")))
		text("Item", Locale.T("STORE_" .. shown), left, 30, 40, { Font = UI.TitleFont, StrokeThickness = 4, Right = 30 })
		local note = if S.Items[shown].Type == "Trail" then "STORE_TRY_RUN" else if key ~= shown then "STORE_TRY_IN" else "STORE_ONCE"
		text("Term", Locale.T(note, { name = Locale.T("STORE_" .. key) }), left, 73, 27, { TextColor3 = C.Paper })
	else
		call(Locale.T("OFFER_" .. key))
		text("Item", Locale.T("STORE_" .. key), left, 28, 36, { Font = UI.TitleFont, StrokeThickness = 4, Right = 30 })
		local gives = if key == "Kit" then "OFFER_Kit_WHAT" else "STORE_" .. key .. "_WHAT" -- o kit, com o nome de cada coisa, não cabe aqui
		local tells = text("What", Locale.T(gives), left, 66, 78, { TextColor3 = C.Paper, TextWrapped = true, TextYAlignment = Enum.TextYAlignment.Top })
		UI.create("UITextSizeConstraint", { MaxTextSize = math.ceil(25 * math.max(1, UI.currentScale())), Parent = tells })
		local term = text("Term", Locale.T("OFFER_TERM", { term = if S.Groups[key] then Locale.T("STORE_ONCE") else StorePanel.Term(key) }), 16, 150, 34, {
			TextColor3 = C.Action, TextXAlignment = Enum.TextXAlignment.Center, Right = 16, StrokeThickness = 0, TextScaled = false, TextSize = 23, Font = UI.NumberFont, BackgroundColor3 = C.Ink, BackgroundTransparency = 0.35,
		})
		UI.corner(10).Parent = term
	end
	buy, price = UI.button({
		Name = "Buy", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, 14), Size = UDim2.new(1, -24, 0, L.ButtonH), BackgroundColor3 = C.Buy, ZIndex = 7, Parent = frame,
	}, priceNow(), function()
		if os.clock() < ready or not (card and card.Frame == frame) then -- (o que está saindo da tela já não vende)
			return
		end
		if S.Groups[key] then
			StoreOffer.Close()
			StorePanel.Open(key)
		else
			StorePanel.Ask(buy, "Buy", key)
		end
	end)
	if not S.Groups[key] then
		StorePanel.Price(key, function()
			if price.Parent then
				price.Text = priceNow()
			end
		end)
	end
	-- o X é do tamanho do X dos painéis, mas o dedo tem folga em volta: fechar tem de ser fácil no celular
	local cross = UI.button({
		Name = "Close", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(1, -8, 0, 8), Size = UDim2.fromOffset(L.Close, L.Close), BackgroundTransparency = 1, Skin = false, Radius = 99, ZIndex = 9, Parent = frame,
	}, "X", StoreOffer.Close);
	(cross:FindFirstChildOfClass("UIStroke") :: UIStroke).Enabled = false
	Toy.Card(cross, { Name = "Cross", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromOffset(L.Cross, L.Cross), Radius = 13, ZIndex = 9 }, "Perigo")
	local letter = cross:FindFirstChildOfClass("TextLabel") :: TextLabel
	letter.AnchorPoint, letter.Position, letter.Size, letter.ZIndex = Vector2.new(0.5, 0.5), UDim2.new(0.5, 0, 0.5, -2), UDim2.fromOffset(L.Cross, L.Cross * 0.7), 10
	if not trying then
		local hide = UI.bare({ Name = "Hide", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 1, L.HideY), Size = UDim2.fromOffset(L.HideW, L.HideH), ZIndex = 7, Parent = frame }, Locale.T("OFFER_HIDE"), function()
			StoreOffer.Close()
			StorePanel.Own().Quiet = true -- o State confirma logo depois
			StorePanel.Ask(nil, "Quiet")
		end)
		local words = hide:FindFirstChildOfClass("TextLabel") :: TextLabel
		words.Font, words.TextSize, words.TextScaled = UI.Font, 24, false
	end
	local made: Card = { Key = key, Frame = frame, Trying = trying ~= nil, Away = away, Stop = nil }
	card = made
	if not UI.lessMotion() then -- entra deslizando do lado, sem pulo nem barulho de susto
		frame.Position = away
		TweenService:Create(frame, TweenInfo.new(0.35, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Position = rest }):Play()
	end
	return made
end

function StoreOffer.Show(key: string)
	local made = build(key, nil)
	if made then
		task.delay(O.Stay, function()
			if card == made then
				StoreOffer.Close()
			end
		end)
	end
end

function StoreOffer.Try(key: string)
	StoreOffer.Close()
	local from = busy()
	if from.Prize then
		PanelKit.Toast("STORE_FAILED", "info")
		return
	end
	from.Tutorial, from.Panel, from.Chased = nil, nil, nil
	local stop = if OfferRules.Calm(from) then StoreFX.Try(key) else nil
	if not stop then
		PanelKit.Toast("DANCE_NOT_NOW", "info")
		return
	end
	local sold = OfferRules.For(S, key)
	local made = build(sold, key)
	if not made then
		stop()
		return
	end
	made.Stop = stop
	-- a barrinha: quanto falta da prova
	local track = UI.create("Frame", { Name = "Left", Position = UDim2.fromOffset(16, 110), Size = UDim2.new(1, -32, 0, 16), BackgroundColor3 = C.Ink, Skin = false, ZIndex = 5, Parent = made.Frame }, { UI.corner(8), UI.border(C.Ink, 3) })
	local fill = UI.create("Frame", { Name = "Fill", Size = UDim2.fromScale(1, 1), BackgroundColor3 = C.Action, Skin = false, ZIndex = 6, Parent = track }, { UI.corner(8) })
	TweenService:Create(fill, TweenInfo.new(S.Try, Enum.EasingStyle.Linear), { Size = UDim2.fromScale(0, 1) }):Play()
	task.delay(S.Try, function()
		if made.Stop then
			made.Stop = nil
			stop()
		end
		task.wait(3) -- o preço fica mais um pouco para quem gostou
		if card == made then
			StoreOffer.Close()
		end
	end)
end

---------------------------------------------------------------------
-- A hora certa
---------------------------------------------------------------------
local function skips(): { [string]: boolean }
	local ends = tonumber(Workspace:GetAttribute("PartyUntil"))
	return {
		Turbo = player:GetAttribute("TurboLeft") ~= nil or player:GetAttribute("Turbo") ~= nil,
		Party = #Players:GetPlayers() < 3 or ends ~= nil and ends > Workspace:GetServerTimeNow(), -- festa é para a rua cheia
	}
end

local function atHome(root: BasePart?): boolean
	if root ~= nil and plotIndex ~= nil and player:GetAttribute("HomeIn") == plotIndex then
		return true -- dentro da casa dele (o salão fica fora da caixa do terreno)
	end
	local plots = Workspace:FindFirstChild("Plots")
	local plot = plotIndex and plots and plots:FindFirstChild("Plot" .. plotIndex)
	local box = plot and plot:FindFirstChild("Bounds")
	return root ~= nil and box ~= nil and box:IsA("BasePart") and PanelKit.Inside(box, root.Position)
end

local function tick()
	local now = busy()
	if now.Prize then
		prizeAt = os.clock()
	end
	if card then
		if card.Trying then
			now.Tutorial = nil -- provar pode sempre: foi a pessoa que pediu
		end
		if not OfferRules.Calm(now) then
			StoreOffer.Close()
		end
		return
	end
	local calm = OfferRules.Calm(now)
	local root = PanelKit.RootPart()
	local still = root ~= nil and root.AssemblyLinearVelocity.Magnitude < 1.5
	local treading = player:GetAttribute("Treading") == true
	treadFor = if treading then treadFor + TICK else math.max(0, treadFor - TICK / 4) -- desceu um pouco e voltou: continua contando
	homeFor = if still and not treading and atHome(root) then homeFor + TICK else 0
	if not calm or os.clock() - prizeAt < REST or not ScreenTurn.Rested(NAME) or StorePanel.Own().Quiet == true then
		return
	end
	local moment: string? = nil
	local clock = os.clock()
	if due and clock >= due.At then
		moment, due = due.Moment, nil
	elseif treading and treadFor >= O.Tread then
		moment = "Tread"
	elseif homeFor >= O.Home then
		moment = "Home"
	end
	local key = if moment then OfferRules.Pick(S, memory, StorePanel.Own().Own, moment, clock, skips()) else nil
	if key then
		OfferRules.Show(memory, key, clock)
		treadFor, homeFor = 0, 0
		StoreOffer.Show(key)
	end
end

function StoreOffer.Delivered(amount: any)
	if OfferRules.Delivered(S, memory, amount) then
		due = { Moment = "Delivery", At = os.clock() + AFTER }
	end
end

function StoreOffer.Update(snapshot: any)
	if type(snapshot) ~= "table" then
		return
	end
	plotIndex = tonumber(snapshot.PlotIndex) or plotIndex
	if card and not OfferRules.Wants(S, StorePanel.Own().Own, card.Key) then
		StoreOffer.Close() -- comprou: já está valendo
	end
end

function StoreOffer.Start()
	gui = UI.create("ScreenGui", {
		Name = NAME, ResetOnSpawn = false, IgnoreGuiInset = true, DisplayOrder = Config.UI.Panel.DisplayOrder - 1, ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Parent = player:WaitForChild("PlayerGui"),
	})
	StorePanel.OnTry = StoreOffer.Try
	while true do
		task.wait(if card then LOOK else TICK)
		local ok, err = pcall(tick)
		if not ok then
			warn("[StoreOffer]", err)
			task.wait(10) -- sem repetir o erro a cada volta
		end
	end
end

return StoreOffer
