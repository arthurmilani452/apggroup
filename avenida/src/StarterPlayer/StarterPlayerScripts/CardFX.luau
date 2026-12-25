--[[
	CardFX (ModuleScript em StarterPlayer > StarterPlayerScripts): o CARTÃO DO LADRÃO na rua, só na tela de cada um (Config.Card).
	  • a plaquinha de cada uma das 12 portas: a madeira (o modelo PlacaCartao que o Swaps põe no ponto do mapa; sem ele, os blocos redondos do
	    Config.Card.Blocks) e, em cima, o cartão de quem roubou por último. Ela só existe perto da câmera (Look.Near) e não tem colisão;
	  • o arremesso: quem saiu da loja puxa o cartão e joga; ele voa girando e gruda na hora que o servidor marcou (o atributo Stick), com o "tac", e a
	    plaquinha balança no prego. Todos por perto veem. Quem entra depois vê só o cartão no lugar. Não toma a câmera nem o controle;
	  • o botão de perto (um prompt): o nome de quem marcou, ou "Quem vai ser o primeiro?"; abre MEU CARTÃO no celular;
	  • os recados do servidor (Event "Card"): SUA MARCA: 4 DE 12 PORTAS, VOCÊ É DONO DO BAIRRO!, FULANO COBRIU e CARTÃO NOVO.
	  CardFX.Start({ Host, Order, Open })   Host = a coluna dos avisos; Order() = o próximo lugar nela; Open(desenho?) abre MEU CARTÃO
	  CardFX.Owners()                       quem tem cada porta agora: { [porta] = { UserId, Name, Style } } (o CardPanel usa)
	  CardFX.King()                         o UserId de quem tem as 12 (0 = ninguém)
	  CardFX.Target(portas)                 a porta para onde a rota leva: a primeira que está aberta agora; sem nenhuma aberta, a primeira
	  CardFX.Prize(x)                       o papelzinho para a linha do próximo prêmio: NextPrize.Source("Cartao", CardFX.Prize). x = { Snapshot, Pace }
	  CardFX.Shows()                        o que está na rua agora: { { Id, Drawn, Flying, Visible, Parts } } (as conferências usam)
	Gráficos leves: sem risco de luz nem poeira, e a plaquinha some mais cedo. Menos movimento: o cartão aparece no lugar, sem voar nem balançar.
	Quem decide de quem é a porta é o servidor (Game/Cards); aqui só se mostra.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TextService = game:GetService("TextService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BodyClips = require(Shared:WaitForChild("BodyClips"))
local CardRules = require(Shared:WaitForChild("CardRules"))
local Config = require(Shared:WaitForChild("Config"))
local Formulas = require(Shared:WaitForChild("Formulas"))
local HeistBook = require(Shared:WaitForChild("HeistBook"))
local Locale = require(Shared:WaitForChild("Locale"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local CardArt = require(script.Parent:WaitForChild("CardArt"))
local FX = require(script.Parent:WaitForChild("FX"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local RouteGuide = require(script.Parent:WaitForChild("RouteGuide"))
local ScreenTurn = require(script.Parent:WaitForChild("ScreenTurn"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local UISound = require(script.Parent:WaitForChild("UISound"))

local CardFX = {}

local K = Config.Card
local BOARD, LOOK = K.Board, K.Look
local C = UI.Colors
local player = Players.LocalPlayer

-- o braço: a mão sai do bolso, cruza o peito e solta o cartão de lado, como figurinha. As pernas continuam correndo
BodyClips.Add({
	CardThrow = {
		Length = 0.52, Priority = 3, In = 0.04, Out = 0.16,
		Keys = {
			{ T = 0, Pose = { Waist = { 0, 8, 0 }, Neck = { 0, -6, 0 }, RightShoulder = { 14, 0, 12 }, RightElbow = { 44, 0, 0 }, RightWrist = { 0, 0, 0 } } },
			{ T = 0.09, Ease = "Out", Pose = { Waist = { -4, 30, 0 }, Neck = { 2, -24, 0 }, RightShoulder = { 78, 0, -44 }, RightElbow = { 92, 0, 0 }, RightWrist = { 18, 0, 0 } } },
			{ T = 0.18, Ease = "In", Pose = { Waist = { -6, -22, 0 }, Neck = { 4, 18, 0 }, RightShoulder = { 92, 0, 30 }, RightElbow = { 8, 0, 0 }, RightWrist = { -26, 0, 0 } } },
			{ T = 0.28, Ease = "Out", Pose = { Waist = { -4, -30, 0 }, Neck = { 2, 24, 0 }, RightShoulder = { 82, 0, 54 }, RightElbow = { 6, 0, 0 }, RightWrist = { -18, 0, 0 } } },
			{ T = 0.52, Ease = "InOut", Pose = { Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, RightShoulder = { 30, 0, 4 }, RightElbow = { 14, 0, 0 }, RightWrist = { 0, 0, 0 } } },
		},
	} :: any,
})

type Who = { UserId: number, Name: string, Style: string }
type Plaque = {
	Door: CardRules.Door,
	Spot: Instance, -- o Model do mapa, com os atributos do servidor
	Frame: CFrame, -- o meio das costas da plaquinha, com a frente (-Z) para a rua
	Model: Model?, -- o que esta tela montou
	Real: boolean, -- em volta do modelo de verdade (PlacaCartao), e não dos blocos
	Card: BasePart?,
	Gui: SurfaceGui?,
	Prompt: ProximityPrompt?,
	Rest: { [BasePart]: CFrame }, -- as peças paradas, para o balanço
	Drawn: string?, -- o que está desenhado
	Stick: number,
	Flying: boolean,
	Visible: boolean,
}

local plaques: { Plaque } = {}
local spots: Instance? = nil
local folder: Folder? = nil
local open: (string?) -> () = function(_) end

local function low(): boolean
	return player:GetAttribute("LowGfx") == true
end

local function learning(): boolean
	return (tonumber(player:GetAttribute("Tutorial")) or 0) <= Config.Tutorial.Steps
end

---------------------------------------------------------------------
-- O que se mexe: um laço só, que existe enquanto há algum
---------------------------------------------------------------------
type Loop = { T0: number, Step: (number) -> boolean, Done: (() -> ())? }
local loops: { Loop } = {}
local beat: RBXScriptConnection? = nil

local function animate(step: (number) -> boolean, done: (() -> ())?)
	table.insert(loops, { T0 = os.clock(), Step = step, Done = done })
	if beat then
		return
	end
	beat = RunService.Heartbeat:Connect(function()
		for i = #loops, 1, -1 do
			local loop = loops[i]
			local ok, on = pcall(loop.Step, os.clock() - loop.T0)
			if not ok then
				warn("[CardFX] o cartão voando falhou:", on)
			end
			if not ok or not on then
				table.remove(loops, i)
				if loop.Done then
					loop.Done() -- mesmo com erro, o cartão acaba no lugar
				end
			end
		end
		if #loops == 0 and beat then
			beat:Disconnect()
			beat = nil
		end
	end)
end

---------------------------------------------------------------------
-- Quem tem cada porta: os atributos que o servidor põe no mapa
---------------------------------------------------------------------
local function ownerOf(spot: Instance): Who?
	local id = tonumber(spot:GetAttribute("Owner"))
	if not id or id == 0 then
		return nil
	end
	return { UserId = id, Name = tostring(spot:GetAttribute("OwnerName") or ""), Style = tostring(spot:GetAttribute("Style") or K.Styles[1].Id) }
end

function CardFX.Owners(): { [string]: Who }
	local owners = {}
	for _, p in plaques do
		local who = ownerOf(p.Spot)
		if who then
			owners[p.Door.Id] = who
		end
	end
	return owners
end

function CardFX.King(): number
	return if spots then tonumber(spots:GetAttribute("King")) or 0 else 0
end

function CardFX.Target(ids: { string }): string
	for _, id in ids do
		local heist = HeistBook.Find(id)
		if heist and RouteGuide.StateOf(heist) == "open" then
			return id
		end
	end
	return ids[1]
end

function CardFX.Prize(x: any): any
	local snap = x.Snapshot
	local income = Formulas.FarmIncome(if type(snap) == "table" then snap.Farm or 1 else 1)
	local prize = CardRules.Line(CardFX.Owners(), player.UserId, snap, CardRules.Day(os.time()), income, x.Pace.Trip)
	if prize then
		prize.Icon = RouteGuide.Icon(CardFX.Target(prize.Ids)) -- o desenho da loja que falta
	end
	return prize
end

---------------------------------------------------------------------
-- A plaquinha
---------------------------------------------------------------------

-- a madeira em blocos redondos, enquanto o modelo não vem
local function wood(p: Plaque, parent: Instance)
	local s = p.Door.Scale
	for i, block in K.Blocks do
		local at, size, disc = block[2], block[3], block[1] == "Disc"
		local part = FX.Block(parent, (if disc then Vector3.new(size[3], size[2], size[1]) else Vector3.new(size[1], size[2], size[3])) * s, block[5], if disc then Enum.PartType.Cylinder else nil)
		part.Name = "Madeira" .. i
		part.Material = if i <= 6 then Enum.Material.Wood else Enum.Material.Metal
		part.CFrame = p.Frame * CFrame.new(at[1] * s, at[2] * s, at[3] * s) * CFrame.Angles(0, 0, math.rad(block[4])) * (if disc then CFrame.Angles(0, math.rad(90), 0) else CFrame.identity)
	end
end

-- onde fica a face lisa: a peça "Cartao" do modelo, se houver, ou a medida do Config
local function face(p: Plaque): CFrame
	local model = p.Spot:FindFirstChild("Model3D")
	if model then
		for _, d in model:GetDescendants() do
			if d:IsA("BasePart") and string.find(d.Name, "^Cartao") then
				local at = p.Frame:ToObjectSpace(d.CFrame)
				local half = math.abs(at.XVector.Z) * d.Size.X / 2 + math.abs(at.YVector.Z) * d.Size.Y / 2 + math.abs(at.ZVector.Z) * d.Size.Z / 2
				return p.Frame * CFrame.new(at.X, at.Y, at.Z - half - 0.03)
			end
		end
	end
	return p.Frame * CFrame.new(0, 0, -(BOARD.D + 0.03) * p.Door.Scale)
end

local function sign(p: Plaque)
	local prompt = p.Prompt
	if prompt then
		local who = ownerOf(p.Spot)
		prompt.ObjectText = if who then who.Name else Locale.T("MARK_FIRST")
	end
end

local function paint(p: Plaque)
	local gui = p.Gui
	if not gui then
		return
	end
	local who = ownerOf(p.Spot)
	local gold = who ~= nil and CardFX.King() == who.UserId
	local key = if who then `{who.UserId} {who.Style} {gold} {who.Name}` else "vazia"
	if p.Drawn ~= key then
		p.Drawn = key
		gui:ClearAllChildren()
		if who then
			CardArt.Card(gui, { Style = who.Style, Name = who.Name, Gold = gold })
		else
			CardArt.Empty(gui)
		end
	end
	sign(p)
end

local function build(p: Plaque)
	if p.Model then
		p.Model:Destroy()
	end
	local model = Instance.new("Model")
	model.Name = p.Door.Id
	p.Real = p.Spot:FindFirstChild("Model3D") ~= nil
	if not p.Real then
		wood(p, model)
	end
	local s = p.Door.Scale
	local card = FX.Block(model, Vector3.new(BOARD.Face[1] * s, BOARD.Face[2] * s, 0.05), { 255, 255, 255 })
	card.Name, card.Transparency, card.CFrame = "Cartao", 1, face(p)
	p.Gui = CardArt.Gui(card, Enum.NormalId.Front, LOOK.Light, if low() then LOOK.Low else LOOK.Read)
	local holder = Instance.new("Attachment")
	holder.Name = "Botao"
	holder.Parent = card
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "CardPrompt"
	prompt:SetAttribute("ActionKey", "PROMPT_MARK") -- o PromptFilter escreve no idioma da pessoa
	prompt:SetAttribute("For", "All")
	prompt.ActionText = Locale.T("PROMPT_MARK")
	prompt.HoldDuration = 0
	prompt.MaxActivationDistance = LOOK.Prompt
	prompt.RequiresLineOfSight = false
	prompt.Style = Enum.ProximityPromptStyle.Custom
	prompt.Triggered:Connect(function(who)
		if who == player then
			open()
		end
	end)
	p.Model, p.Card, p.Prompt, p.Drawn = model, card, prompt, nil
	table.clear(p.Rest)
	for _, from in { model, p.Spot:FindFirstChild("Model3D") } :: { Instance? } do
		for _, d in if from then from:GetDescendants() else {} do
			if d:IsA("BasePart") then
				p.Rest[d] = d.CFrame
			end
		end
	end
	paint(p)
	model.Parent = if p.Visible then folder else nil
end

-- só o que está perto existe; o botão, só depois do tutorial
local function show()
	local camera = Workspace.CurrentCamera
	if not camera then
		return
	end
	local eye, near, late = camera.CFrame.Position, if low() then LOOK.Low else LOOK.Near, not learning()
	for _, p in plaques do
		local visible = (p.Frame.Position - eye).Magnitude < near
		if visible ~= p.Visible then
			p.Visible = visible
			if p.Model then
				p.Model.Parent = if visible then folder else nil
			end
		end
		if visible and not p.Flying and (not p.Model or p.Real ~= (p.Spot:FindFirstChild("Model3D") ~= nil)) then
			build(p) -- a primeira vez, ou o modelo de verdade chegou
		end
		local prompt = p.Prompt
		if prompt and p.Card then
			local holder = if late then p.Card:FindFirstChild("Botao") else nil
			if prompt.Parent ~= holder then
				prompt.Parent = holder
			end
		end
	end
end

---------------------------------------------------------------------
-- O arremesso
---------------------------------------------------------------------

-- balança no prego
local function swing(p: Plaque)
	if UI.lessMotion() then
		return
	end
	local s, W = p.Door.Scale, LOOK.Swing
	local nail = p.Frame * CFrame.new(K.Nail[1] * s, K.Nail[2] * s, 0)
	local function turn(angle: number)
		local move = nail * CFrame.Angles(0, 0, angle) * nail:Inverse()
		for part, rest in p.Rest do
			part.CFrame = move * rest
		end
	end
	animate(function(t: number): boolean
		if t >= W[3] or not p.Visible then
			return false
		end
		turn(math.rad(W[1]) * math.exp(-3.4 * t) * math.sin(2 * math.pi * W[2] * t))
		return true
	end, function()
		turn(0)
	end)
end

-- o "tac": o cartão grudou
local function land(p: Plaque)
	p.Flying = false
	paint(p)
	if not p.Visible then
		return
	end
	local at = face(p)
	local tac = K.Sounds.Stick
	FX.Sound(tac[1], at.Position, tac[2], tac[3])
	if not FX.Template("CartaoTac", at, 1) and not low() then
		FX.Puff(at, K.Puff)
	end
	swing(p)
end

local function handOf(userId: number): (Model?, BasePart?)
	local who = Players:GetPlayerByUserId(userId)
	local character = who and who.Character
	local hand = character and (character:FindFirstChild("RightHand") or character:FindFirstChild("Right Arm") or character:FindFirstChild("HumanoidRootPart"))
	return character, if hand and hand:IsA("BasePart") then hand else nil
end

-- o cartão no ar: a mesma cartinha, com frente e verso, e o risco de luz na cor dela
local function flyer(who: Who, size: Vector3): (Part, Trail?)
	local part = FX.Block(FX.Folder(), size, { 255, 255, 255 })
	part.Name, part.Transparency = "CartaoVoando", 1
	CardArt.Card(CardArt.Gui(part, Enum.NormalId.Front, LOOK.Light, LOOK.Near), { Style = who.Style, Name = who.Name })
	CardArt.Back(CardArt.Gui(part, Enum.NormalId.Back, LOOK.Light, LOOK.Near), who.Style)
	if low() then
		return part, nil
	end
	local ends = {}
	for i, y in { 0.42, -0.42 } do
		local a = Instance.new("Attachment")
		a.Name, a.Position, a.Parent = "Ponta" .. i, Vector3.new(0, y * size.Y, 0), part
		ends[i] = a
	end
	local trail = Instance.new("Trail")
	trail.Attachment0, trail.Attachment1 = ends[1], ends[2]
	trail.Lifetime = LOOK.Trail
	trail.LightEmission = 0.7
	trail.LightInfluence = 0
	trail.FaceCamera = true
	trail.Color = ColorSequence.new(Color3.new(1, 1, 1), CardArt.Color(who.Style))
	-- nasce apagado e acende logo atrás: o risco não passa por cima do desenho
	trail.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.14, 1), NumberSequenceKeypoint.new(0.34, 0.25), NumberSequenceKeypoint.new(1, 1) })
	trail.WidthScale = NumberSequence.new(1, 0.2)
	trail.Enabled = false
	trail.Parent = part
	return part, trail
end

-- faltam `left` segundos para grudar
local function fly(p: Plaque, left: number)
	local who = ownerOf(p.Spot) :: Who
	local character, hand = handOf(who.UserId)
	local goal = face(p)
	if not (character and hand) or (hand.Position - goal.Position).Magnitude > K.Throw.Reach * 2 or UI.lessMotion() then
		task.delay(left, land, p)
		return
	end
	local grip = hand :: BasePart
	local hold = math.min(LOOK.Hand, left * 0.3)
	local s = p.Door.Scale
	local part, trail = flyer(who, Vector3.new(BOARD.Face[1] * s, BOARD.Face[2] * s, 0.05))
	local small = 0.45 -- na mão ele é do tamanho de um cartão; no ar, cresce até o da plaquinha
	local full = part.Size
	local from: Vector3? = nil
	local arc = 0
	BodyAnim.Play(character :: Model, "CardThrow", { speed = LOOK.Hand / math.max(hold, 0.05) })
	animate(function(t: number): boolean
		if t >= left or not p.Visible then
			return false
		end
		if t < hold and grip.Parent then
			part.Size = full * small
			part.CFrame = grip.CFrame * CFrame.new(0, -0.35, -0.3) * CFrame.Angles(math.rad(-90), 0, 0)
			return true
		end
		local start = from
		if not start then
			start = part.Position
			from = start
			arc = math.clamp((goal.Position - (start :: Vector3)).Magnitude * 0.12, LOOK.Arc[1], LOOK.Arc[2])
			local whoosh = K.Sounds.Throw
			FX.Sound(whoosh[1], start, whoosh[2], whoosh[3])
			if trail then
				trail.Enabled = true
			end
		end
		local q = math.clamp((t - hold) / (left - hold), 0, 1)
		local e = 1 - (1 - q) ^ 1.5
		part.Size = full * (small + (1 - small) * math.min(1, q * 1.6))
		local at = (start :: Vector3):Lerp(goal.Position, e) + Vector3.new(0, arc * 4 * q * (1 - q), 0)
		part.CFrame = CFrame.new(at) * goal.Rotation * CFrame.Angles(0, (1 - e) * LOOK.Spin * 2 * math.pi, math.rad(24) * (1 - e))
		return true
	end, function()
		part:Destroy()
		land(p)
	end)
end

-- os atributos chegam um depois do outro (o Stick por último): olha uma vez só, no fim
local function changed(p: Plaque)
	local stick = tonumber(p.Spot:GetAttribute("Stick")) or 0
	if stick == p.Stick then
		if not p.Flying then
			paint(p) -- só trocou o desenho
		end
		return
	end
	p.Stick = stick
	local left = stick - Workspace:GetServerTimeNow()
	if left <= 0.1 or not p.Visible or not ownerOf(p.Spot) then
		p.Flying = false
		paint(p)
		return
	end
	p.Flying = true
	local ok, err = pcall(fly, p, math.min(left, K.Throw.Time * 2))
	if not ok then
		warn("[CardFX] o arremesso falhou:", err)
		p.Flying = false
		paint(p)
	end
end

local function watch(p: Plaque)
	local waiting = false
	for _, name in { "Owner", "OwnerName", "Style", "Stick" } do
		p.Spot:GetAttributeChangedSignal(name):Connect(function()
			if not waiting then
				waiting = true
				task.defer(function()
					waiting = false
					changed(p)
				end)
			end
		end)
	end
end

---------------------------------------------------------------------
-- Os recados
---------------------------------------------------------------------
local N = Config.UI.Missions.Notice
local CARDS = { "Delivery", "NatalCall", "MissionCall" } -- os cartões grandes da coluna dos avisos (os do ScreenTurn)
local WAIT = 0.25
local PATIENCE = { Stuck = 12, Prize = 90, Covered = 40 } -- por quanto tempo cada recado espera a tela ficar livre (s); o do cartão novo espera sempre

local host: GuiObject? = nil
local order: () -> number = function()
	return 0
end
local queue: { any } = {}
local pumping = false

local function short(name: string): string
	local count = utf8.len(name)
	if count and count > 14 then
		return string.sub(name, 1, (utf8.offset(name, 14) :: number) - 1) .. "…"
	end
	return name
end

-- o aviso: o cartão de lado, o título e uma linha. n = { Style, Name, Title, Text, Money?, Color, Press? }
local function notice(n: any)
	local card = UI.create("TextButton", { Name = "MissionCall", LayoutOrder = order(), Text = "", AutoButtonColor = false, Selectable = false, Skin = false, Size = UDim2.fromOffset(N.W, N.H), Parent = host })
	Toy.Plate(card, n.Color, 0.62)
	local tall = N.H + 2
	local x = tall * 512 / 352 + 14
	CardArt.Card(card, { Style = n.Style, Name = n.Name, Gold = n.Gold, Props = { AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, 2, 0.5, -3), Size = UDim2.fromOffset(tall * 512 / 352, tall), Rotation = -5, ZIndex = 4 } })
	local function wide(text: string, size: number, font: Enum.Font): number
		return TextService:GetTextSize(text, size, font, Vector2.new(4000, 400)).X + 6
	end
	local head, line = wide(n.Title, 33 * 0.8, UI.TitleFont), wide(n.Text, 27, UI.NumberFont)
	local money = if n.Money then "+" .. "$" .. PanelKit.Full(n.Money) else nil
	local cash = if money then wide(money, 27, UI.TitleFont) + 10 else 0
	local room = math.clamp(math.max(head, line + cash), N.W - x - 18, LOOK.NoticeMax - x - 18)
	local k = math.min(1, room / (line + cash)) -- um nome muito comprido encolhe a linha inteira
	card.Size = UDim2.fromOffset(x + room + 18, N.H)
	UI.label({ Name = "Title", Position = UDim2.fromOffset(x, 11), Size = UDim2.fromOffset(room, 35), Text = n.Title, Font = UI.TitleFont, TextColor3 = n.Color, StrokeThickness = 3, TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 2, Parent = card })
	UI.label({ Name = "Text", Position = UDim2.fromOffset(x, 48), Size = UDim2.fromOffset(line * k, 27), Text = n.Text, Font = UI.NumberFont, TextColor3 = C.Ink, StrokeThickness = 0, TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 2, Parent = card })
	if money then
		UI.label({ Name = "Money", Position = UDim2.fromOffset(x + line * k + 8, 46), Size = UDim2.fromOffset(cash * k, 31), Text = money, Font = UI.TitleFont, TextColor3 = C.Buy, StrokeThickness = 3, TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 2, Parent = card })
	end
	UI.popIn(card)
	local gone = false
	local function close()
		if not gone then
			gone = true
			UI.popOut(card, Config.UI.Motion.CloseTime)
		end
	end
	card.Activated:Connect(function()
		if not gone and n.Press then
			n.Press()
		end
		close()
	end)
	task.delay(n.Life or N.Life, close)
end

local function party(count: number)
	UISound.Play("LevelUp")
	local gui = host and host:FindFirstAncestorOfClass("ScreenGui")
	if gui then
		Juice.Confetti(gui, count)
	end
end

local function route(id: string): () -> ()
	return function()
		if RouteGuide.Playing() then
			RouteGuide.Mark(id)
		end
	end
end

local function styleNow(): string
	for _, who in CardFX.Owners() do
		if who.UserId == player.UserId then
			return who.Style
		end
	end
	return K.Styles[1].Id
end

local says: { [string]: (any) -> () } = {}

function says.Stuck(data)
	local count = Locale.T("MARK_COUNT", { n = data.Marks, total = data.Total })
	local mine = { Style = styleNow(), Name = player.DisplayName, Color = C.Blue, Title = count, Text = RouteGuide.Name(data.Shop), Gold = CardFX.King() == player.UserId, Life = LOOK.Life } :: any
	local next = data.Next
	if data.Avenue or data.Zone then
		mine.Title = Locale.T("MARK_OWNER", { where = Locale.T("MARK_ZONE_" .. tostring(if data.Avenue then 0 else data.Zone)) })
		mine.Text, mine.Color, mine.Life = count, C.Buy, nil
		local money = (tonumber(data.ZoneMoney) or 0) + (tonumber(data.AvenueMoney) or 0)
		mine.Money = if money > 0 then money else nil
		party(if data.Avenue then 90 else 45)
	elseif next then
		mine.Text = if next.Left == 1
			then Locale.T("MARK_NEXT_ONE", { shop = RouteGuide.Name(next.Ids[1]) })
			else Locale.T("MARK_NEXT_MANY", { where = Locale.T("MARK_ZONE_" .. tostring(next.Zone or 0)), n = next.Left })
		mine.Money = next.Money -- nil = os prêmios de hoje já vieram: mostra o que falta, sem prometer dinheiro
	elseif data.Marks >= data.Total then
		mine.Text = Locale.T("MARK_ALL_YOURS")
	end
	mine.Press = if next then route(CardFX.Target(next.Ids)) else open
	notice(mine)
end

function says.Covered(data)
	local at = CardFX.Owners()[data.Shop]
	notice({
		Style = if at then at.Style else K.Styles[1].Id, Name = tostring(data.Name), Color = C.Orange, Title = Locale.T("MARK_COVERED", { name = short(tostring(data.Name)) }),
		Text = Locale.T("MARK_COVERED_AT", { at = Locale.T("MARK_AT_" .. tostring(data.Shop)) }), Press = route(data.Shop),
	})
	UISound.Play("UiEquip")
end

function says.Style(data)
	local id = data.Ids[#data.Ids]
	local name = Locale.T("MARK_STYLE_" .. id)
	notice({
		Style = id, Name = name, Color = C.Purple, Title = if #data.Ids == 1 then Locale.T("MARK_NEW_ONE", { style = name }) else Locale.T("MARK_NEW_MANY", { n = #data.Ids }),
		Text = Locale.T("MARK_NEW_TAP"), Press = function()
			open(id)
		end,
	})
	party(45)
end

-- pode aparecer agora? O da marca e o do dono vêm logo depois do "tac", mesmo com a polícia atrás; os outros esperam a tela livre
local function free(what: string): boolean
	local column = host :: GuiObject
	if what ~= "Stuck" then
		return ScreenTurn.Free(column)
	end
	local busy = ScreenTurn.Busy()
	for _, name in { "Title", "Cinema", "Comic", "Museum", "Tutorial", "Knocked", "Racing", "Dead" } do
		if busy[name] then
			return false
		end
	end
	for _, name in CARDS do
		if column:FindFirstChild(name) then
			return false
		end
	end
	return true
end

local function pump()
	if pumping or not host then
		return
	end
	pumping = true
	task.spawn(function()
		while #queue > 0 do
			for i, entry in queue do
				local late = entry.Until ~= nil and os.clock() > entry.Until
				if late or free(entry.Data.What) then
					table.remove(queue, i)
					if not late then
						local ok, err = pcall(says[entry.Data.What], entry.Data)
						if not ok then
							warn("[CardFX] o aviso falhou:", err)
						end
					end
					break
				end
			end
			task.wait(WAIT)
		end
		pumping = false
	end)
end

function CardFX.On(data: any)
	if type(data) ~= "table" or not says[data.What] or data.Quiet then
		return
	end
	if data.What == "Style" and (type(data.Ids) ~= "table" or #data.Ids == 0) then
		return
	end
	local patience = if data.What == "Stuck" and (data.Zone or data.Avenue) then PATIENCE.Prize else PATIENCE[data.What]
	table.insert(queue, { Data = data, Until = if patience then os.clock() + patience else nil })
	pump()
end

---------------------------------------------------------------------
-- Começo
---------------------------------------------------------------------
function CardFX.Shows(): { any }
	local list = {}
	for _, p in plaques do
		local count = 0
		for _ in p.Rest do
			count += 1
		end
		table.insert(list, { Id = p.Door.Id, Drawn = p.Drawn, Flying = p.Flying, Visible = p.Visible, Parts = count })
	end
	return list
end

function CardFX.Start(opts: any)
	host, order, open = opts.Host, opts.Order, opts.Open
	local remotes = ReplicatedStorage:WaitForChild("Remotes")
	local event = remotes:WaitForChild("Event") :: RemoteEvent
	event.OnClientEvent:Connect(function(kind: any, data: any)
		if kind == "Card" then
			CardFX.On(data)
		end
	end)
	local map = Workspace:WaitForChild("Map")
	local found = map:WaitForChild("CardSpots", 60)
	if not found then
		return -- um servidor de antes do cartão
	end
	spots = found
	local made = Instance.new("Folder")
	made.Name = "Cartoes"
	made.Parent = Workspace
	folder = made
	for _, door in CardRules.Doors() do
		local spot = found:WaitForChild(door.Id, 10)
		if spot then
			local p: Plaque = {
				Door = door, Spot = spot, Frame = CFrame.new(door.X, door.Y, door.Z) * CFrame.Angles(0, math.rad(door.Turn), 0), Rest = {}, Stick = tonumber(spot:GetAttribute("Stick")) or 0, Flying = false, Visible = false,
				Real = false, Model = nil, Card = nil, Gui = nil, Prompt = nil, Drawn = nil,
			}
			table.insert(plaques, p)
			watch(p)
		end
	end
	found:GetAttributeChangedSignal("King"):Connect(function() -- a moldura dourada entra ou sai de todos os cartões da pessoa
		for _, p in plaques do
			if not p.Flying then
				paint(p)
			end
		end
	end)
	while made.Parent do
		local ok, err = pcall(show)
		if not ok then
			warn("[CardFX] as plaquinhas falharam:", err)
			task.wait(5)
		end
		task.wait(LOOK.Tick)
	end
end

return CardFX
