--[[
	TutorialUI (ModuleScript em StarterPlayer > StarterPlayerScripts)
	O tutorial na tela (GDD 12 e 13.3, regra 6): uma pílula no topo "n/5  texto" (no máximo 4 palavras) e uma seta no mundo
	do jogador até o alvo (Wayfinder: setas douradas andando na calçada e um marco em cima do alvo). No passo 4, em casa e com o dinheiro da
	máquina, a seta do mundo dá lugar a uma de tela: primeiro em cima do botão do MENU e, com ele aberto, no ladrilho BASE (Hud.BaseRect). O passo 5 mostra o progresso "$320 / $500" e o que se compra com ele;
	quando a seta é a do cofre, a pílula conta quanto tem lá (o número sobe sozinho) e o desenho da ponta é o cofre.
	Some no passo 6. O servidor decide o passo (Game/Tutorial); para onde a seta leva dentro dele é o StartRules.Guide: esvaziar o cofre, roubar
	a vitrine, comprar. Dentro da casa o marco fica no cofre, ou na saída.
	  • TutorialUI.Start(onVisible)   - cria tudo; onVisible(visible, height) avisa o ClientMain para descer os avisos
	  • TutorialUI.Update(snapshot)   - recebe o State (Tutorial, Wallet, Vault, Delivered, PlotIndex)
	  • TutorialUI.SetStep(step)      - recebe o Event "Tutorial"
	  • TutorialUI.SetTop(y)          - altura da pílula (o ClientMain a coloca abaixo da faixa do alarme)
	  • TutorialUI.Toward()           - um ponto do caminho para onde ela tem de ir agora (o Cutscenes.Toward): a câmera das cenas da lição volta olhando
	                                    para lá. Fora de uma cena, se o próximo lugar ficou nas costas dela e ela parou, a câmera vira sozinha, uma vez
	  • TutorialUI.Eye                - as ligações dele com o resto: Busy() = há cena ou janela na tela; Face() = vira a câmera; After() = o alvo da
	                                    rota, que assume quando a lição acaba; Buy() = o botão de comprar do Ferro-Velho, para a seta
	  • TutorialUI.Notes              - função que diz se as notas do começo mostram o caminho agora (o StartTrail): no lugar das setas do chão, e
	                                    o passo 1 vira "Siga as notas!"
	Sem emoji: a seta é feita de peças e de retângulos.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds"))
local Config = require(Shared:WaitForChild("Config"))
local Format = require(Shared:WaitForChild("Format"))
local HeistBook = require(Shared:WaitForChild("HeistBook"))
local Locale = require(Shared:WaitForChild("Locale"))
local StartRules = require(Shared:WaitForChild("StartRules"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local Hud = require(script.Parent:WaitForChild("Hud"))
local Wayfinder = require(script.Parent:WaitForChild("Wayfinder"))

local TutorialUI = {}
TutorialUI.Notes = nil :: (() -> boolean)?
TutorialUI.Eye = nil :: { Busy: () -> boolean, Face: () -> boolean, After: () -> Attachment?, Buy: () -> (Vector2?, Vector2?) }?

local T, S = Config.Tutorial, Config.Start
local C = UI.Colors
local player = Players.LocalPlayer
local DONE = T.Steps + 1
local PRIZE = "chinelo" -- o desenho do que o passo 5 compra
local ORDER = 5 -- a camada: acima do HUD (0), abaixo dos painéis (10) e dos avisos (20)

local step = 0 -- 0 = ainda não sei (sem State); 1..5 passo; 6 terminou
local wallet, vault, delivered = 0, 0, 0
local plotIndex = 0
local topY = UI.TOP_INSET + Config.UI.Toast.Margin
local onVisible: ((boolean, number) -> ())? = nil

local gui: ScreenGui? = nil
local pill: Frame? = nil
local mainLabel: TextLabel? = nil
local progressLabel: TextLabel? = nil
local prizeIcon: ImageLabel? = nil
local arrowGui: ScreenGui? = nil -- a seta tem a camada dela: por cima do MENU aberto, mas não das outras janelas
local uiArrow: Frame? = nil
local uiArrowInner: Frame? = nil
local arrowTween: Tween? = nil

-- mundo: as setas no chão e o marco (os mesmos da rota)
local guide = Wayfinder.new("AvenidaTutorialFX")
local lead: StartRules.Guide? = nil -- para onde ir agora
local memory = {} -- a do StartRules.Guide
local asked, turnedAt = -1e9, nil :: number? -- a última pergunta ao guia; e desde quando ele diz outra coisa
local place: string? = nil -- onde a pessoa está (Wayfinder.Home)
local target: Attachment? = nil
local targetGoal = ""
local targetTried = -1e9
local byNotes = false -- as notas do começo mostram o caminho
local turning, freeAt = false, nil :: number? -- o lugar mudou: falta a câmera olhar; e desde quando a tela está livre

local function money(n: number): string
	return "$" .. Format.Number(n, 0, if Locale.Language() == "pt" then "." else ",")
end

local function color(rgb: { number }): Color3
	return Color3.fromRGB(rgb[1], rgb[2], rgb[3])
end

local function visible(): boolean
	return step >= 1 and step <= T.Steps
end

---------------------------------------------------------------------
-- Pílula
---------------------------------------------------------------------

local function render(popped: boolean)
	local frame, label, progress = pill, mainLabel, progressLabel
	if not (frame and label and progress) then
		return
	end
	local show = visible()
	frame.Visible = show
	if onVisible then
		onVisible(show, if show then T.PillH + T.Gap else 0)
	end
	if not show then
		return
	end
	local key = if step == S.NoteStep and byNotes then "TUT_3_NOTES" elseif lead then lead.Text else "TUT_" .. step
	label.Text = T.Count[step] .. "/" .. T.Count[T.Steps] .. "  " .. Locale.T(key, { money = money(math.floor(vault)) })
	local toVault = lead ~= nil and lead.Goal == "Vault"
	local withProgress = step == T.Steps and not toVault
	progress.Visible = withProgress
	if prizeIcon then
		prizeIcon.Visible = withProgress or toVault
		prizeIcon.Image = AssetIds[if toVault and lead then lead.Icon else PRIZE] or ""
	end
	label.TextXAlignment = if withProgress then Enum.TextXAlignment.Left else Enum.TextXAlignment.Center
	if toVault then
		frame.Size = UDim2.fromOffset(T.PillWProgress, T.PillH)
		label.Size = UDim2.new(1, -(T.PrizeSize * 0.8 + 28), 1, -18)
	elseif withProgress then
		local price = (Config.Weapons[T.WeaponId] or { Price = 0 }).Price
		progress.Text = money(math.min(wallet, price)) .. " / " .. money(price)
		frame.Size = UDim2.fromOffset(T.PillWProgress, T.PillH)
		label.Size = UDim2.new(1, -(T.ProgressW + T.PrizeSize * 0.8 + 28), 1, -18)
	else
		frame.Size = UDim2.fromOffset(T.PillW, T.PillH)
		label.Size = UDim2.new(1, -40, 1, -18)
	end
	if popped then
		UI.popIn(frame)
	end
end

---------------------------------------------------------------------
-- Seta de tela (passo 4: aponta o botão Base)
---------------------------------------------------------------------

local function buildUiArrow()
	local A = T.UiArrow
	local layer = UI.create("ScreenGui", {
		Name = "AvenidaTutorialArrow", ResetOnSpawn = false, IgnoreGuiInset = true, DisplayOrder = ORDER, ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Parent = player:WaitForChild("PlayerGui"),
	})
	local holder = UI.create("Frame", { Name = "BaseArrow", AnchorPoint = Vector2.new(0.5, 0.5), BackgroundTransparency = 1, Visible = false, Size = UDim2.fromOffset(A.Size, A.Size), Parent = layer })
	UI.autoScale(holder)
	local inner = UI.create("Frame", { Name = "Inner", BackgroundTransparency = 1, Size = UDim2.fromScale(1, 1), Parent = holder })
	-- o desenho aponta para a direita (quem vira é o holder); sem ele, um ">" de duas barras
	if (AssetIds.mi_seta or "") ~= "" then
		Toy.Image(inner, "Arrow", "mi_seta", { Size = UDim2.fromScale(1, 1), ScaleType = Enum.ScaleType.Fit })
	else
		for i, rotation in { 45, -45 } do
			UI.create("Frame", {
				Name = "Bar" .. i, AnchorPoint = Vector2.new(0.5, 0.5), BackgroundColor3 = color(Config.Route.Color), BorderSizePixel = 0, Position = UDim2.fromScale(0.55, if i == 1 then 0.34 else 0.66), Rotation = rotation,
				Size = UDim2.fromScale(0.6, 0.24), Parent = inner,
			}, { UI.corner(4), UI.border(C.Ink, 3) })
		end
	end
	arrowGui, uiArrow, uiArrowInner = layer, holder, inner
end

local function updateUiArrow()
	local layer, holder, inner = arrowGui, uiArrow, uiArrowInner
	if not (layer and holder and inner) then
		return
	end
	local position, size, inside = nil, nil, false
	if lead and lead.Button and gui and gui.Enabled then
		position, size, inside = Hud.BaseRect()
	end
	Hud.Lead(position ~= nil)
	local buying = false
	if not position and step == T.Steps and TutorialUI.Eye then -- na loja, com o dinheiro da arma: o botão dela
		position, size = TutorialUI.Eye.Buy()
		buying = position ~= nil
	end
	if not (position and size) then
		holder.Visible = false
		if arrowTween then
			arrowTween:Cancel()
			arrowTween = nil
		end
		return
	end
	-- no MENU ela aponta para baixo, de cima dele; no ladrilho, para cima, do pé dele (a posição absoluta conta a barra do Roblox)
	local A = T.UiArrow
	local at, far = position - layer.AbsolutePosition, (A.Gap + A.Size / 2) * UI.currentScale()
	layer.DisplayOrder = if inside or buying then Config.UI.Panel.DisplayOrder + 1 else ORDER
	if buying then -- do lado do botão em que há lugar: em cima dele fica o que a arma faz
		local right = layer.AbsoluteSize.X - at.X - size.X >= 2 * far
		holder.Rotation = if right then 180 else 0
		holder.Position = UDim2.fromOffset(if right then at.X + size.X + far else at.X - far, at.Y + size.Y / 2)
	else
		holder.Rotation = if inside then -90 else 90
		holder.Position = UDim2.fromOffset(at.X + size.X / 2, if inside then at.Y + size.Y + far else at.Y - far)
	end
	holder.Visible = true
	if not arrowTween then
		inner.Position = UDim2.fromOffset(0, 0)
		arrowTween = TweenService:Create(inner, TweenInfo.new(A.BounceTime, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true), { Position = UDim2.fromOffset(A.Bounce, 0) })
		arrowTween:Play()
	end
end

---------------------------------------------------------------------
-- As setas no mundo
---------------------------------------------------------------------

local function hideWorld()
	guide:Hide()
end

local function clearWorld()
	guide:Clear()
	target = nil
	targetGoal = ""
end

-- o item da vitrine para onde a seta aponta: o que vale mais, dos que estão lá
local function lootTarget(): Attachment?
	local heist = HeistBook.Find(T.TargetShop)
	local folder = heist and Workspace:FindFirstChild(heist.Folder)
	local shop = folder and folder:FindFirstChild(T.TargetShop)
	local items = shop and shop:FindFirstChild("LootItems")
	local list, models = {}, {}
	for _, item in if items then items:GetChildren() else {} do
		local slot, rarity = item:GetAttribute("Slot"), item:GetAttribute("Rarity")
		if type(slot) == "number" and type(rarity) == "string" and item:GetAttribute("Taken") ~= true and item:GetAttribute("Absent") ~= true then
			table.insert(list, { Slot = slot, Rarity = rarity })
			models[slot] = item
		end
	end
	local best = models[StartRules.Item(list) or 0]
	return if best then Wayfinder.On(best:FindFirstChild("Anchor") or best:FindFirstChildWhichIsA("BasePart", true), 2) else nil
end

-- a resposta do guia. No mesmo passo ela só troca se durar T.Turn: o malote, o dinheiro e o passo chegam do servidor em mensagens separadas
local function think(root: BasePart?)
	local now = os.clock()
	if lead and lead.Step == step and now - asked < T.GuideTick then
		return
	end
	asked = now
	place = Wayfinder.Home(plotIndex)
	local character = player.Character
	local new: any = StartRules.Guide({
		Step = step,
		Carrying = (tonumber(character and character:GetAttribute("Carrying")) or 0) > 0,
		Wallet = wallet,
		Vault = vault,
		Home = place ~= nil,
		Away = root ~= nil and root.Position.X > Config.Route.AvenueX,
		Delivered = delivered,
		Item = lootTarget() ~= nil,
	}, memory)
	if not new then
		lead, turnedAt = nil, nil
		return
	end
	new.Step = step
	local old = lead
	if old and old.Step == step then
		if old.Goal == new.Goal and old.Text == new.Text then
			old.Button, turnedAt = new.Button, nil
			return
		end
		turnedAt = turnedAt or now
		if now - turnedAt < T.Turn then
			return
		end
	end
	turning = turning or not old or old.Goal ~= new.Goal
	lead, turnedAt, target = new, nil, nil
	render(old ~= nil and old.Step == step)
end

local function updateWorld()
	if not visible() or (gui and not gui.Enabled) then
		hideWorld() -- (gui desligado = a tela de título está aberta)
		return
	end
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not (root and root:IsA("BasePart")) then
		hideWorld()
		return
	end
	think(root)
	local now = lead
	if not now or now.Button then
		hideWorld()
		return
	end
	-- dentro da casa só há dois lugares: o cofre e a saída
	local inside = place == "In"
	local goalId = if inside and now.Goal ~= "Vault" then "Exit" else now.Goal .. (if inside then "In" else "")
	-- procura o alvo (de novo, se ele mudou, sumiu ou é da vitrine: alguém pode levar o item antes)
	if targetGoal ~= goalId or not target or not target.Parent or goalId == "Loot" then
		if os.clock() - targetTried >= T.TargetTick or targetGoal ~= goalId then
			targetTried = os.clock()
			target = if goalId == "Loot" then lootTarget() elseif goalId == "Exit" then Wayfinder.Find("Exit", plotIndex) else Wayfinder.Find(now.Goal, plotIndex)
			targetGoal = goalId
		end
	end
	local goal = target
	if not goal then
		hideWorld()
		return
	end
	local led = step == S.NoteStep and now.Goal == "Base" and TutorialUI.Notes ~= nil and TutorialUI.Notes()
	if led ~= byNotes then
		byNotes = led
		render(false)
	end
	guide:Show(root, goal, { Color = Config.Route.Color, Icon = now.Icon, Arrive = T.Arrive, Arrows = not led and not inside, Inside = inside })
end

---------------------------------------------------------------------
-- A câmera
---------------------------------------------------------------------

function TutorialUI.Toward(): Vector3?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not (root and root:IsA("BasePart")) or Wayfinder.Home(plotIndex) == "In" then
		return nil -- dentro da casa o caminho é outro: lá quem mostra é o marco
	end
	local goal: Attachment? = nil
	if visible() then
		think(root)
		local now = lead
		goal = if not now or now.Button then nil elseif now.Goal == "Loot" then lootTarget() else Wayfinder.Find(now.Goal, plotIndex)
	elseif turning and TutorialUI.Eye then
		goal = TutorialUI.Eye.After()
	end
	return if goal then Wayfinder.Toward(root.Position, goal.WorldPosition) else nil
end

-- o próximo lugar mudou. Com cena ou janela na tela, espera; andando, também: virar a câmera de quem anda vira o passo dela
local function updateEye()
	local eye = TutorialUI.Eye
	if not turning or not eye or (gui and not gui.Enabled) then
		return
	end
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not humanoid or eye.Busy() then
		freeAt = nil
		return
	end
	local now, E = os.clock(), Config.Route.Eye
	local since = freeAt or now
	freeAt = since
	if now - since < E.Wait then
		return
	elseif humanoid.MoveDirection.Magnitude < 0.1 then
		eye.Face()
	elseif now - since < E.Hold then
		return
	end
	turning, freeAt = false, nil
end

---------------------------------------------------------------------
-- Entradas
---------------------------------------------------------------------

local function applyStep(newStep: number, popped: boolean)
	local changed, before = newStep ~= step, step
	step = newStep
	if changed then
		turning, freeAt = turning or (step == DONE and before >= 1), nil -- acabou agora: a rota aponta o próximo golpe
		target = nil
		lead = nil -- o guia responde de novo no próximo quadro
		if arrowTween then
			arrowTween:Cancel()
			arrowTween = nil
		end
	end
	if not visible() then
		clearWorld()
	end
	render(popped and changed and visible())
end

function TutorialUI.SetStep(newStep: any)
	local n = tonumber(newStep)
	if n then
		applyStep(math.clamp(math.floor(n), 1, DONE), true)
	end
end

function TutorialUI.Update(snapshot: any)
	if type(snapshot) ~= "table" then
		return
	end
	wallet = tonumber(snapshot.Wallet) or wallet
	vault = tonumber(snapshot.Vault) or vault
	delivered = tonumber(snapshot.Delivered) or delivered
	plotIndex = tonumber(snapshot.PlotIndex) or plotIndex
	local n = tonumber(snapshot.Tutorial)
	if n then
		-- 0 = jogador novo = passo 1
		applyStep(math.clamp(math.floor(math.max(1, n)), 1, DONE), false)
	else
		render(false)
	end
end

-- está na lição de comprar a primeira arma?
function TutorialUI.Buying(): boolean
	return step == T.Steps
end

function TutorialUI.SetTop(y: number)
	topY = y
	if pill then
		pill.Position = UDim2.new(0.5, 0, 0, y)
	end
end

function TutorialUI.Start(visibleCallback: ((boolean, number) -> ())?)
	onVisible = visibleCallback
	local screen = UI.create("ScreenGui", {
		Name = "AvenidaTutorial",
		ResetOnSpawn = false,
		IgnoreGuiInset = true,
		DisplayOrder = ORDER,
		ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
		Parent = player:WaitForChild("PlayerGui"),
	})
	gui = screen
	local frame = UI.create("Frame", {
		Name = "Pill",
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.new(0.5, 0, 0, topY),
		Size = UDim2.fromOffset(T.PillW, T.PillH),
		Visible = false,
		Parent = screen,
	})
	Toy.Plate(frame, color(Config.Route.Color), 0.55)
	UI.autoScale(frame)
	pill = frame
	mainLabel = UI.label({
		Name = "Text",
		Position = UDim2.fromOffset(20, 9),
		Size = UDim2.new(1, -40, 1, -18),
		Text = "",
		TextXAlignment = Enum.TextXAlignment.Left,
		TextColor3 = C.Ink,
		StrokeThickness = 0,
		ZIndex = 2,
		Parent = frame,
	})
	progressLabel = UI.label({
		Name = "Progress",
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.new(1, -T.PrizeSize * 0.8, 0, 9),
		Size = UDim2.new(0, T.ProgressW, 1, -18),
		Font = UI.TitleFont,
		ZIndex = 2,
		Text = "",
		TextColor3 = C.Gold,
		TextXAlignment = Enum.TextXAlignment.Right,
		StrokeThickness = 2,
		Visible = false,
		Parent = frame,
	})
	-- o que se compra com esse dinheiro, saindo pela ponta da placa
	prizeIcon = Toy.Image(frame, "Prize", PRIZE, {
		AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(1, -T.PrizeSize * 0.3, 0.5, -3), Size = UDim2.fromOffset(T.PrizeSize, T.PrizeSize), Rotation = 8, ScaleType = Enum.ScaleType.Fit, Visible = false, ZIndex = 3,
	}) :: ImageLabel
	buildUiArrow()

	RunService.Heartbeat:Connect(function()
		local ok, err = pcall(function()
			updateWorld()
			updateUiArrow()
			updateEye()
		end)
		if not ok then
			warn("[TutorialUI]", err)
			clearWorld() -- recomeça limpo no próximo quadro (não deixa peças soltas)
		end
	end)
	render(false)
end

return TutorialUI
